/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
/*
 * Clean-room integer-only SMPTE ST 2094-40 (HDR10+) parser and
 * Dolby Vision Profile 8.1 (CMv2.9, 2-L2) RPU synthesizer.
 *
 * Uses zero floating-point arithmetic and <512 B stack so the exact same
 * implementation compiles in C11 userspace, #![no_std] Rust, and kernel ring-0.
 */

#include "dovi_hdr10plus.h"
#include "dovi_ctrl.h"
#include "dovi_rpu.h"

#include <string.h>

/* -------------------------------------------------------------------------
 * Compile-time Q16 3x15 pseudoinverse (A^T A)^-1 A^T for basis
 * {1, u - 1/2, u*(1 - u)} at fixed nodes u_k = k / 16 (k = 1..15).
 * ------------------------------------------------------------------------- */
static const int32_t k_l2_pinv_offset_q16[15] = {
	26214, 16852, 8930, 2449, -2593, -6194, -8354, -9074,
	-8354, -6194, -2593, 2449, 8930, 16852, 26214
};

static const int32_t k_l2_pinv_slope_q16[15] = {
	-26214, -22469, -18725, -14980, -11235, -7490, -3745, 0,
	3745, 7490, 11235, 14980, 18725, 22469, 26214
};

static const int32_t k_l2_pinv_power_q16[15] = {
	-123362, -70493, -25757, 10845, 39313, 59648, 71848, 75915,
	71848, 59648, 39313, 10845, -25757, -70493, -123362
};

/* Standard BT.2020 limited-range Profile 8.1 DM matrices */
static const int16_t k_p81_ycc_to_rgb_q13[9] = {
	9574, 0, 13802,
	9574, -1540, -5348,
	9574, 17610, 0
};

static const uint32_t k_p81_ycc_to_rgb_off[3] = {
	1u << 24, 1u << 27, 1u << 27
};

static const int16_t k_p81_rgb_to_lms_q14[9] = {
	7222, 8771, 390,
	2654, 12430, 1300,
	0, 422, 15962
};

static const uint8_t k_vsif27_pcts[9] = {
	1u, 5u, 10u, 25u, 50u, 75u, 90u, 95u, 99u
};

/* -------------------------------------------------------------------------
 * Bit reader / writer helpers
 * ------------------------------------------------------------------------- */
struct h10p_br {
	const uint8_t *data;
	size_t bit_len;
	size_t bit_pos;
	bool error;
};

static uint32_t br_read_u(struct h10p_br *br, unsigned int n)
{
	uint32_t val = 0;

	if (n == 0u)
		return 0u;
	if (n > 32u || br->bit_pos + n > br->bit_len) {
		br->error = true;
		return 0u;
	}
	for (unsigned int i = 0; i < n; i++) {
		size_t p = br->bit_pos++;
		uint8_t bit = (uint8_t)((br->data[p >> 3] >> (7u - (p & 7u))) & 1u);

		val = (val << 1) | bit;
	}
	return val;
}

static void br_skip(struct h10p_br *br, size_t n)
{
	if (br->bit_pos + n > br->bit_len) {
		br->error = true;
		br->bit_pos = br->bit_len;
		return;
	}
	br->bit_pos += n;
}

struct h10p_bw {
	uint8_t *data;
	size_t cap_bytes;
	size_t bit_pos;
	bool error;
};

static void bw_write_bit(struct h10p_bw *bw, unsigned int bit)
{
	size_t byte_idx = bw->bit_pos >> 3;
	unsigned int shift = 7u - (unsigned int)(bw->bit_pos & 7u);

	if (byte_idx >= bw->cap_bytes) {
		bw->error = true;
		return;
	}
	if (bit)
		bw->data[byte_idx] |= (uint8_t)(1u << shift);
	bw->bit_pos++;
}

static void bw_write_u(struct h10p_bw *bw, uint32_t val, unsigned int n)
{
	for (unsigned int i = 0; i < n; i++)
		bw_write_bit(bw, (val >> (n - 1u - i)) & 1u);
}

static void bw_write_ue(struct h10p_bw *bw, uint32_t val)
{
	uint32_t code = val + 1u;
	unsigned int bits = 0;
	uint32_t tmp = code;

	while (tmp > 1u) {
		tmp >>= 1;
		bits++;
	}
	for (unsigned int i = 0; i < bits; i++)
		bw_write_bit(bw, 0u);
	bw_write_u(bw, code, bits + 1u);
}

static void bw_write_se(struct h10p_bw *bw, int32_t val)
{
	uint32_t mapped;

	if (val <= 0)
		mapped = (uint32_t)(-2 * (int64_t)val);
	else
		mapped = (uint32_t)(2 * (int64_t)val - 1);
	bw_write_ue(bw, mapped);
}

static void bw_align_byte(struct h10p_bw *bw)
{
	while (bw->bit_pos & 7u)
		bw_write_bit(bw, 0u);
}

/* -------------------------------------------------------------------------
 * Integer luminance -> PQ12 helpers (reusing dovi_l_to_pq12)
 * ------------------------------------------------------------------------- */
static uint16_t pq12_from_01_nits(uint32_t nits_01)
{
	uint64_t q18;

	if (nits_01 == 0u)
		return 0u;
	if (nits_01 >= 100000u)
		return 4095u;
	q18 = ((uint64_t)nits_01 * 262144ull + 5ull) / 10ull;
	return dovi_l_to_pq12((uint32_t)q18);
}

static uint16_t pq12_from_0001_nits(uint32_t nits_0001)
{
	uint64_t q18;

	if (nits_0001 == 0u)
		return 0u;
	if (nits_0001 >= 100000000u)
		return 4095u;
	q18 = ((uint64_t)nits_0001 * 262144ull + 5000ull) / 10000ull;
	return dovi_l_to_pq12((uint32_t)q18);
}

static int32_t clamp_s32(int32_t v, int32_t lo, int32_t hi)
{
	if (v < lo)
		return lo;
	if (v > hi)
		return hi;
	return v;
}

static uint16_t u16_abs_diff(uint16_t a, uint16_t b)
{
	return (a > b) ? (uint16_t)(a - b) : (uint16_t)(b - a);
}

/* -------------------------------------------------------------------------
 * Public API: context init & parsers
 * ------------------------------------------------------------------------- */
void dovi_hdr10plus_ctx_init(struct dovi_hdr10plus_ctx *ctx)
{
	if (ctx)
		memset(ctx, 0, sizeof(*ctx));
}

int dovi_hdr10plus_parse_t35(const uint8_t *buf, size_t len,
			     struct dovi_hdr10plus_md *out)
{
	struct h10p_br br;
	uint32_t country, provider, oriented, app_id, app_ver, num_win;
	uint32_t w, i;

	if (!buf || !out || len < 16u)
		return DOVI_RPU_ERR_ARGS;

	memset(out, 0, sizeof(*out));
	br.data = buf;
	br.bit_len = len * 8u;
	br.bit_pos = 0u;
	br.error = false;

	country = br_read_u(&br, 8);
	provider = br_read_u(&br, 16);
	oriented = br_read_u(&br, 16);
	app_id = br_read_u(&br, 8);
	app_ver = br_read_u(&br, 8);
	if (br.error)
		return DOVI_RPU_ERR_TRUNCATED;
	if (country != 0xb5u || provider != 0x003cu || oriented != 0x0001u ||
	    app_id != 0x04u || app_ver > 1u)
		return DOVI_RPU_ERR_FRAMING;

	num_win = br_read_u(&br, 2);
	if (br.error)
		return DOVI_RPU_ERR_TRUNCATED;
	if (num_win < 1u || num_win > 3u)
		return DOVI_RPU_ERR_RANGE;

	/* Skip optional extra window geometry headers (ST 2094-40 Table 1: 153 bits each) */
	for (w = 1u; w < num_win; w++) {
		br_skip(&br, 153u);
		if (br.error)
			return DOVI_RPU_ERR_TRUNCATED;
	}

	out->target_display_max_lum_0001 = br_read_u(&br, 27);
	/* Normalize encoders emitting 1 cd/m^2 units (e.g. 400/1000) to 0.0001 cd/m^2 */
	if (out->target_display_max_lum_0001 > 0u &&
	    out->target_display_max_lum_0001 <= 10000u)
		out->target_display_max_lum_0001 *= 10000u;
	if (br_read_u(&br, 1)) {
		uint32_t rows = br_read_u(&br, 5);
		uint32_t cols = br_read_u(&br, 5);

		br_skip(&br, (size_t)rows * (size_t)cols * 4u);
	}
	if (br.error)
		return DOVI_RPU_ERR_TRUNCATED;

	/* Luminance distributions per window (retain Window 0) */
	for (w = 0u; w < num_win; w++) {
		uint32_t maxscl[3], avg, ndist;

		maxscl[0] = br_read_u(&br, 17);
		maxscl[1] = br_read_u(&br, 17);
		maxscl[2] = br_read_u(&br, 17);
		avg = br_read_u(&br, 17);
		ndist = br_read_u(&br, 4);
		if (br.error)
			return DOVI_RPU_ERR_TRUNCATED;

		if (w == 0u) {
			out->maxscl_01[0] = maxscl[0];
			out->maxscl_01[1] = maxscl[1];
			out->maxscl_01[2] = maxscl[2];
			out->avg_maxrgb_01 = avg;
			out->num_dist = (ndist > DOVI_HDR10PLUS_MAX_DIST)
					? (uint8_t)DOVI_HDR10PLUS_MAX_DIST
					: (uint8_t)ndist;
		}
		for (i = 0u; i < ndist; i++) {
			uint32_t pct = br_read_u(&br, 7);
			uint32_t val = br_read_u(&br, 17);

			if (w == 0u && i < DOVI_HDR10PLUS_MAX_DIST) {
				out->dist_pct[i] = (uint8_t)pct;
				out->dist_val_01[i] = val;
			}
		}
		br_skip(&br, 10u); /* fraction_bright_pixels */
		if (br.error)
			return DOVI_RPU_ERR_TRUNCATED;
	}

	if (br_read_u(&br, 1)) {
		uint32_t rows = br_read_u(&br, 5);
		uint32_t cols = br_read_u(&br, 5);

		br_skip(&br, (size_t)rows * (size_t)cols * 4u);
	}
	if (br.error)
		return DOVI_RPU_ERR_TRUNCATED;

	/* Tone-mapping Bezier curves per window (retain Window 0) */
	for (w = 0u; w < num_win; w++) {
		uint32_t tm_flag = br_read_u(&br, 1);

		if (tm_flag) {
			uint32_t kx = br_read_u(&br, 12);
			uint32_t ky = br_read_u(&br, 12);
			uint32_t nanc = br_read_u(&br, 4);

			if (w == 0u) {
				out->tone_mapping_flag = true;
				out->knee_x_12 = (uint16_t)kx;
				out->knee_y_12 = (uint16_t)ky;
				out->num_anchors =
					(nanc > DOVI_HDR10PLUS_MAX_ANCHORS)
					? (uint8_t)DOVI_HDR10PLUS_MAX_ANCHORS
					: (uint8_t)nanc;
			}
			for (i = 0u; i < nanc; i++) {
				uint32_t a = br_read_u(&br, 10);

				if (w == 0u && i < DOVI_HDR10PLUS_MAX_ANCHORS)
					out->anchors_10[i] = (uint16_t)a;
			}
		}
		if (br_read_u(&br, 1)) {
			uint32_t wgt = br_read_u(&br, 6);

			if (w == 0u) {
				out->color_sat_flag = true;
				out->color_sat_weight = (uint8_t)wgt;
			}
		}
		if (br.error)
			return DOVI_RPU_ERR_TRUNCATED;
	}

	return DOVI_RPU_OK;
}

int dovi_hdr10plus_parse_vsif27(const uint8_t buf[DOVI_HDR10PLUS_VSIF27_LEN],
				struct dovi_hdr10plus_md *out)
{
	uint32_t app_ver, tgt_nits, nanc, kx, ky;
	uint32_t max_val = 0u;

	if (!buf || !out)
		return DOVI_RPU_ERR_ARGS;
	/* IEEE OUI 0x90848b LSB-first */
	if (buf[0] != 0x8bu || buf[1] != 0x84u || buf[2] != 0x90u)
		return DOVI_RPU_ERR_FRAMING;

	app_ver = (buf[3] >> 6) & 0x03u;
	if (app_ver != 1u)
		return DOVI_RPU_ERR_RANGE;

	memset(out, 0, sizeof(*out));
	tgt_nits = ((uint32_t)(buf[3] >> 1) & 0x1fu) * 32u;
	out->target_display_max_lum_0001 = tgt_nits * 10000u;
	out->avg_maxrgb_01 = (uint32_t)buf[4] * 160u;

	out->num_dist = 9u;
	for (uint32_t i = 0u; i < 9u; i++) {
		uint32_t v01 = (uint32_t)buf[5u + i] * 160u;

		out->dist_pct[i] = k_vsif27_pcts[i];
		out->dist_val_01[i] = v01;
		if (v01 > max_val)
			max_val = v01;
	}
	out->maxscl_01[0] = max_val;
	out->maxscl_01[1] = max_val;
	out->maxscl_01[2] = max_val;

	nanc = (buf[14] >> 4) & 0x0fu;
	if (nanc > 9u)
		nanc = 9u;
	kx = (((uint32_t)(buf[14] & 0x0fu) << 6) | ((uint32_t)buf[15] >> 2));
	ky = (((uint32_t)(buf[15] & 0x03u) << 8) | (uint32_t)buf[16]);

	out->tone_mapping_flag = (nanc > 0u);
	out->knee_x_12 = (uint16_t)(kx << 2);
	out->knee_y_12 = (uint16_t)(ky << 2);
	out->num_anchors = (uint8_t)nanc;
	for (uint32_t i = 0u; i < nanc; i++)
		out->anchors_10[i] = (uint16_t)((uint32_t)buf[17u + i] << 2);

	return DOVI_RPU_OK;
}

int dovi_hdr10plus_pack_vsif27(const struct dovi_hdr10plus_md *md,
			       uint8_t out[DOVI_HDR10PLUS_VSIF27_LEN])
{
	uint32_t tgt32, avg16, nanc, kx10, ky10;

	if (!md || !out)
		return DOVI_RPU_ERR_ARGS;

	memset(out, 0, DOVI_HDR10PLUS_VSIF27_LEN);
	out[0] = 0x8bu;
	out[1] = 0x84u;
	out[2] = 0x90u;

	tgt32 = (md->target_display_max_lum_0001 + 160000u) / 320000u;
	if (tgt32 > 31u)
		tgt32 = 31u;
	out[3] = (uint8_t)((1u << 6) | (tgt32 << 1));

	avg16 = (md->avg_maxrgb_01 + 80u) / 160u;
	if (avg16 > 255u)
		avg16 = 255u;
	out[4] = (uint8_t)avg16;

	for (uint32_t i = 0u; i < 9u; i++) {
		uint32_t v01 = (i < md->num_dist) ? md->dist_val_01[i] : md->avg_maxrgb_01;
		uint32_t q = (v01 + 80u) / 160u;

		if (q > 255u)
			q = 255u;
		out[5u + i] = (uint8_t)q;
	}

	nanc = md->tone_mapping_flag ? md->num_anchors : 0u;
	if (nanc > 9u)
		nanc = 9u;
	kx10 = (md->knee_x_12 + 2u) >> 2;
	ky10 = (md->knee_y_12 + 2u) >> 2;
	if (kx10 > 1023u)
		kx10 = 1023u;
	if (ky10 > 1023u)
		ky10 = 1023u;

	out[14] = (uint8_t)((nanc << 4) | ((kx10 >> 6) & 0x0fu));
	out[15] = (uint8_t)(((kx10 & 0x3fu) << 2) | ((ky10 >> 8) & 0x03u));
	out[16] = (uint8_t)(ky10 & 0xffu);

	for (uint32_t i = 0u; i < nanc; i++) {
		uint32_t a8 = (md->anchors_10[i] + 2u) >> 2;

		if (a8 > 255u)
			a8 = 255u;
		out[17u + i] = (uint8_t)a8;
	}

	return DOVI_RPU_OK;
}

/* -------------------------------------------------------------------------
 * L1 PQ12 trapezoidal quadrature & L2 Q16 integer De Casteljau curve fit
 * ------------------------------------------------------------------------- */
static void compute_l1_pq12(const struct dovi_hdr10plus_md *md,
			    uint16_t src_min_pq,
			    uint16_t *out_min, uint16_t *out_max,
			    uint16_t *out_avg)
{
	uint32_t peak_01 = md->maxscl_01[0];
	uint16_t min_pq = src_min_pq;
	uint16_t max_pq, avg_pq;
	bool have_p99 = false;

	if (md->maxscl_01[1] > peak_01)
		peak_01 = md->maxscl_01[1];
	if (md->maxscl_01[2] > peak_01)
		peak_01 = md->maxscl_01[2];

	for (uint8_t i = 0u; i < md->num_dist; i++) {
		uint16_t pq = pq12_from_01_nits(md->dist_val_01[i]);

		if (md->dist_pct[i] <= 1u && pq < min_pq)
			min_pq = pq;
		if (md->dist_pct[i] >= 99u) {
			peak_01 = md->dist_val_01[i];
			have_p99 = true;
		}
	}
	(void)have_p99;

	max_pq = pq12_from_01_nits(peak_01);
	if (max_pq < 2081u)
		max_pq = 2081u; /* Dolby CM 100-nit L1 floor */

	if (md->num_dist >= 2u) {
		uint64_t area = 0ull;
		uint32_t w_sum = 0u;
		uint8_t prev_p = 0u;
		uint16_t prev_pq = min_pq;

		for (uint8_t i = 0u; i < md->num_dist; i++) {
			uint8_t cur_p = md->dist_pct[i];
			uint16_t cur_pq = pq12_from_01_nits(md->dist_val_01[i]);

			if (cur_p > 100u)
				cur_p = 100u;
			if (cur_p > prev_p) {
				uint32_t dp = (uint32_t)(cur_p - prev_p);

				area += (uint64_t)dp * ((uint32_t)prev_pq + cur_pq);
				w_sum += dp * 2u;
				prev_p = cur_p;
				prev_pq = cur_pq;
			}
		}
		if (prev_p < 100u) {
			uint32_t dp = (uint32_t)(100u - prev_p);

			area += (uint64_t)dp * ((uint32_t)prev_pq + max_pq);
			w_sum += dp * 2u;
		}
		avg_pq = (w_sum > 0u) ? (uint16_t)((area + w_sum / 2u) / w_sum)
				      : pq12_from_01_nits(md->avg_maxrgb_01);
	} else {
		avg_pq = pq12_from_01_nits(md->avg_maxrgb_01);
	}

	if (min_pq >= max_pq)
		min_pq = (max_pq > 2u) ? (uint16_t)(max_pq - 2u) : 0u;
	if (avg_pq <= min_pq)
		avg_pq = (uint16_t)(min_pq + 1u);
	if (avg_pq >= max_pq)
		avg_pq = (uint16_t)(max_pq - 1u);

	*out_min = min_pq;
	*out_max = max_pq;
	*out_avg = avg_pq;
}

struct l2_trim_out {
	uint16_t target_max_pq;
	uint16_t slope;
	uint16_t offset;
	uint16_t power;
	uint16_t chroma_wt;
	uint16_t sat_gain;
	uint16_t ms_weight;
};

/*
 * Evaluate ST 2094-40 Bezier curve via Q16 integer De Casteljau at t_j = j/16
 * and fit (offset, slope, power) via compile-time 3x15 Q16 pseudoinverse.
 */
static void fit_bezier_to_l2(const struct dovi_hdr10plus_md *md,
			     uint16_t target_max_pq,
			     struct l2_trim_out *out)
{
	int32_t ctrl[DOVI_HDR10PLUS_MAX_ANCHORS + 2u];
	int32_t b[DOVI_HDR10PLUS_MAX_ANCHORS + 2u];
	int32_t curve_y[17];
	int32_t dy[15];
	int64_t acc_off = 0, acc_slp = 0, acc_pwr = 0;
	int32_t off_q16, slp_q16, pwr_q16;
	int32_t kx_q16, ky_q16, span_x, span_y;
	unsigned int deg;

	out->target_max_pq = target_max_pq;
	out->slope = 2048u;
	out->offset = 2048u;
	out->power = 2048u;
	out->chroma_wt = 2048u;
	out->sat_gain = 2048u;
	out->ms_weight = 2048u;

	if (md->color_sat_flag) {
		/* Map 6-bit saturation weight (8 = 1.0) around neutral 2048 */
		int32_t ds = ((int32_t)md->color_sat_weight - 8) * 128;

		out->sat_gain = (uint16_t)clamp_s32(2048 + ds, 0, 4095);
	}

	if (!md->tone_mapping_flag)
		return;

	deg = (unsigned int)md->num_anchors + 1u; /* endpoints 0 and 1 + anchors */
	ctrl[0] = 0;
	for (unsigned int i = 0u; i < md->num_anchors; i++)
		ctrl[i + 1u] = ((int32_t)md->anchors_10[i] << 16) / 1023;
	ctrl[deg] = 65536;

	/* Q16 integer De Casteljau at t_j = j / 16 (j = 0..16), pure shifts */
	for (unsigned int j = 0u; j <= 16u; j++) {
		for (unsigned int p = 0u; p <= deg; p++)
			b[p] = ctrl[p];
		for (unsigned int r = deg; r > 0u; r--) {
			for (unsigned int p = 0u; p < r; p++)
				b[p] = ((int32_t)(16u - j) * b[p] +
					(int32_t)j * b[p + 1u] + 8) >> 4;
		}
		curve_y[j] = b[0];
	}

	/* Compose knee + Bezier curve in normalized [0, 65536] coordinates */
	kx_q16 = ((int32_t)md->knee_x_12 << 16) / 4095;
	ky_q16 = ((int32_t)md->knee_y_12 << 16) / 4095;
	span_x = 65536 - kx_q16;
	span_y = 65536 - ky_q16;

	for (unsigned int k = 1u; k <= 15u; k++) {
		int32_t u = (int32_t)(k << 12); /* k / 16 in Q16 */
		int32_t y_bez;

		if (u <= kx_q16) {
			if (kx_q16 > 0)
				y_bez = (int32_t)(((int64_t)u * ky_q16) / kx_q16);
			else
				y_bez = u;
		} else if (span_x > 0) {
			/* Linear interpolation into 17-node Bezier table */
			int32_t t_q16 = (int32_t)(((int64_t)(u - kx_q16) << 16) / span_x);
			int32_t idx = t_q16 >> 12; /* 0..16 */
			int32_t frac = t_q16 & 0xfff;
			int32_t bz;

			if (idx >= 16)
				bz = curve_y[16];
			else
				bz = curve_y[idx] +
				     (((curve_y[idx + 1] - curve_y[idx]) * frac + 2048) >> 12);
			y_bez = ky_q16 + (int32_t)(((int64_t)span_y * bz + 32768) >> 16);
		} else {
			y_bez = 65536;
		}

		/* Residual dy_k = y_bezier(u_k) - y_base(u_k) in Q16 */
		dy[k - 1u] = y_bez - u;
	}

	/* 3x15 integer dot products against compile-time Q16 pseudoinverse */
	for (unsigned int k = 0u; k < 15u; k++) {
		acc_off += (int64_t)k_l2_pinv_offset_q16[k] * dy[k];
		acc_slp += (int64_t)k_l2_pinv_slope_q16[k] * dy[k];
		acc_pwr += (int64_t)k_l2_pinv_power_q16[k] * dy[k];
	}

	off_q16 = (int32_t)((acc_off + 32768) >> 16);
	slp_q16 = (int32_t)((acc_slp + 32768) >> 16);
	pwr_q16 = (int32_t)((acc_pwr + 32768) >> 16);

	/* Map fitted Q16 deltas onto 12-bit CM L2 trim range [0..4095], neutral 2048 */
	out->offset = (uint16_t)clamp_s32(2048 + ((off_q16 * 2048) >> 16), 0, 4095);
	out->slope = (uint16_t)clamp_s32(2048 + ((slp_q16 * 2048) >> 16), 0, 4095);
	out->power = (uint16_t)clamp_s32(2048 + ((pwr_q16 * 1024) >> 16), 0, 4095);
}

/* -------------------------------------------------------------------------
 * CMv2.9 Profile 8.1 RPU bit-packer with H.265 00 00 03 emulation prevention
 * ------------------------------------------------------------------------- */
int dovi_hdr10plus_to_rpu(struct dovi_hdr10plus_ctx *ctx,
			  const struct dovi_hdr10plus_md *md,
			  uint8_t *out, size_t out_cap)
{
	uint8_t raw[256];
	struct h10p_bw bw;
	uint16_t src_min_pq, src_max_pq;
	uint16_t min_pq, max_pq, avg_pq;
	uint16_t tgt_pq;
	uint32_t scene_refresh = 0u;
	struct l2_trim_out l2_disp, l2_1000;
	bool emit_l6;
	uint32_t nblk;
	size_t payload_bytes, pos;
	uint32_t crc;
	unsigned int zero_run;

	if (!md || !out || out_cap < 32u)
		return DOVI_RPU_ERR_ARGS;

	if (md->has_mdcv) {
		src_min_pq = md->source_min_pq;
		if (src_min_pq == 0u && md->min_lum_10000 > 0u)
			src_min_pq = pq12_from_0001_nits(md->min_lum_10000);

		src_max_pq = md->source_max_pq;
		if (src_max_pq < 2081u && md->max_lum > 0u) {
			uint16_t derived = pq12_from_01_nits((uint32_t)md->max_lum * 10u);

			src_max_pq = (derived > 2081u) ? derived : 2081u;
		}
		if (src_max_pq < 2081u)
			src_max_pq = 3079u;
	} else {
		src_min_pq = 62u;   /* ~0.005 nit */
		src_max_pq = 3079u; /* 1000 nit */
	}

	compute_l1_pq12(md, src_min_pq, &min_pq, &max_pq, &avg_pq);

	/* Shot-boundary hysteresis and intra-shot EMA smoothing */
	if (ctx) {
		bool anchor_changed = (md->num_anchors != ctx->prev_num_anchors);

		if (!anchor_changed) {
			for (uint8_t i = 0u; i < md->num_anchors; i++) {
				if (md->anchors_10[i] != ctx->prev_anchors_10[i]) {
					anchor_changed = true;
					break;
				}
			}
		}

		if (!ctx->valid || anchor_changed ||
		    u16_abs_diff(avg_pq, ctx->prev_avg_pq) > 128u ||
		    u16_abs_diff(max_pq, ctx->prev_max_pq) > 256u) {
			scene_refresh = 1u;
			ctx->ema_avg_pq = avg_pq;
			ctx->ema_max_pq = max_pq;
		} else {
			/* 3/4 prev + 1/4 current intra-shot EMA */
			ctx->ema_avg_pq = (uint16_t)(((uint32_t)ctx->ema_avg_pq * 3u +
						      (uint32_t)avg_pq + 2u) >> 2);
			ctx->ema_max_pq = (uint16_t)(((uint32_t)ctx->ema_max_pq * 3u +
						      (uint32_t)max_pq + 2u) >> 2);
			avg_pq = ctx->ema_avg_pq;
			max_pq = ctx->ema_max_pq;
			if (max_pq < 2081u)
				max_pq = 2081u;
			if (avg_pq <= min_pq)
				avg_pq = (uint16_t)(min_pq + 1u);
			if (avg_pq >= max_pq)
				avg_pq = (uint16_t)(max_pq - 1u);
		}

		ctx->valid = true;
		ctx->prev_min_pq = min_pq;
		ctx->prev_max_pq = max_pq;
		ctx->prev_avg_pq = avg_pq;
		ctx->prev_num_anchors = md->num_anchors;
		for (uint8_t i = 0u; i < md->num_anchors; i++)
			ctx->prev_anchors_10[i] = md->anchors_10[i];
	}

	tgt_pq = pq12_from_0001_nits(md->target_display_max_lum_0001);
	if (tgt_pq < 2081u || tgt_pq > 3696u)
		tgt_pq = 2667u; /* 400-nit HDR10+ reference target fallback */

	fit_bezier_to_l2(md, tgt_pq, &l2_disp);
	fit_bezier_to_l2(md, 3079u, &l2_1000);
	/* Scale 1000-nit L2 trims mildly toward neutral if target < 1000 nits */
	if (tgt_pq < 3079u) {
		l2_1000.slope = (uint16_t)((l2_disp.slope + 2048u) >> 1);
		l2_1000.offset = (uint16_t)((l2_disp.offset + 2048u) >> 1);
		l2_1000.power = (uint16_t)((l2_disp.power + 2048u) >> 1);
	}

	emit_l6 = md->has_mdcv || md->has_cll;
	nblk = 3u + (emit_l6 ? 1u : 0u); /* L1 + 2x L2 + optional L6 (CMv2.9) */

	memset(raw, 0, sizeof(raw));
	bw.data = raw;
	bw.cap_bytes = sizeof(raw) - 5u;
	bw.bit_pos = 0u;
	bw.error = false;

	/* rpu_data_header: Profile 8.1, 10b BL -> 12b VDR, no residual/EL */
	bw_write_u(&bw, 2u, 6);    /* rpu_type = 2 */
	bw_write_u(&bw, 18u, 11);  /* rpu_format = 18 */
	bw_write_u(&bw, 1u, 4);    /* vdr_rpu_profile = 1 (P8) */
	bw_write_u(&bw, 0u, 4);    /* vdr_rpu_level = 0 */
	bw_write_bit(&bw, 1u);     /* vdr_seq_info_present_flag */
	bw_write_bit(&bw, 0u);     /* chroma_resampling_explicit_filter_flag */
	bw_write_u(&bw, 0u, 2);    /* coefficient_data_type = fixed-point */
	bw_write_ue(&bw, 13u);     /* coefficient_log2_denom = 13 */
	bw_write_u(&bw, 1u, 2);    /* vdr_rpu_normalized_idc = 1 */
	bw_write_bit(&bw, 0u);     /* bl_video_full_range_flag = 0 (limited) */
	bw_write_ue(&bw, 2u);      /* bl_bit_depth_minus8 = 2 (10b) */
	bw_write_ue(&bw, 2u);      /* el_bit_depth_minus8 = 2 (10b) */
	bw_write_ue(&bw, 4u);      /* vdr_bit_depth_minus8 = 4 (12b) */
	bw_write_bit(&bw, 0u);     /* spatial_resampling_filter_flag */
	bw_write_u(&bw, 0u, 3);    /* reserved_zero_3bits */
	bw_write_bit(&bw, 0u);     /* el_spatial_resampling_filter_flag */
	bw_write_bit(&bw, 1u);     /* disable_residual_flag = 1 (P8.1) */
	bw_write_bit(&bw, 1u);     /* vdr_dm_metadata_present_flag = 1 */
	bw_write_bit(&bw, 0u);     /* use_prev_vdr_rpu_flag = 0 */

	/* rpu_data_mapping: 2-pivot [0, 1023] order-1 identity across Y/Cb/Cr */
	bw_write_ue(&bw, 0u);      /* vdr_rpu_id = 0 */
	bw_write_ue(&bw, 0u);      /* mapping_color_space = 0 */
	bw_write_ue(&bw, 0u);      /* mapping_chroma_format_idc = 0 */
	for (unsigned int cmp = 0u; cmp < 3u; cmp++) {
		bw_write_ue(&bw, 0u);        /* num_pivots_minus2 = 0 (2 pivots) */
		bw_write_u(&bw, 0u, 10);     /* pivot[0] = 0 */
		bw_write_u(&bw, 1023u, 10);  /* pivot[1] = 1023 */
	}
	bw_write_ue(&bw, 0u);      /* num_x_partitions_minus1 = 0 */
	bw_write_ue(&bw, 0u);      /* num_y_partitions_minus1 = 0 */
	for (unsigned int cmp = 0u; cmp < 3u; cmp++) {
		bw_write_ue(&bw, 0u);        /* mapping_idc = 0 (polynomial) */
		bw_write_ue(&bw, 0u);        /* poly_order_minus1 = 0 (order 1) */
		bw_write_bit(&bw, 0u);       /* linear_interp_flag = 0 */
		bw_write_se(&bw, 0);         /* c0_int = 0 */
		bw_write_u(&bw, 0u, 13);     /* c0_frac = 0 */
		bw_write_se(&bw, 1);         /* c1_int = 1 */
		bw_write_u(&bw, 0u, 13);     /* c1_frac = 0 */
	}

	/* vdr_dm_data_payload: BT.2020 NCLS limited-range 12-bit PQ */
	bw_write_ue(&bw, 0u);            /* affected_dm_metadata_id */
	bw_write_ue(&bw, 0u);            /* current_dm_metadata_id */
	bw_write_ue(&bw, scene_refresh); /* scene_refresh_flag */
	for (unsigned int i = 0u; i < 9u; i++)
		bw_write_u(&bw, (uint16_t)k_p81_ycc_to_rgb_q13[i], 16);
	for (unsigned int i = 0u; i < 3u; i++)
		bw_write_u(&bw, k_p81_ycc_to_rgb_off[i], 32);
	for (unsigned int i = 0u; i < 9u; i++)
		bw_write_u(&bw, (uint16_t)k_p81_rgb_to_lms_q14[i], 16);

	bw_write_u(&bw, 65535u, 16); /* signal_eotf = PQ */
	bw_write_u(&bw, 0u, 16);     /* signal_eotf_param0 */
	bw_write_u(&bw, 0u, 16);     /* signal_eotf_param1 */
	bw_write_u(&bw, 0u, 32);     /* signal_eotf_param2 */
	bw_write_u(&bw, 12u, 5);     /* signal_bit_depth = 12 */
	bw_write_u(&bw, 0u, 2);      /* signal_color_space = YCbCr */
	bw_write_u(&bw, 0u, 2);      /* signal_chroma_format = 4:2:0 */
	bw_write_u(&bw, 0u, 2);      /* signal_full_range_flag = limited */
	bw_write_u(&bw, src_min_pq, 12);
	bw_write_u(&bw, src_max_pq, 12);
	bw_write_u(&bw, 42u, 10);    /* source_diagonal */

	/* CMv2.9 extension blocks (no unsolicited L254) */
	bw_write_ue(&bw, nblk);
	bw_align_byte(&bw);

	/* Block 0: L1 (ext_len = 5 bytes = 40 bits: 3x12 + 4 pad) */
	bw_write_ue(&bw, 5u);
	bw_write_u(&bw, 1u, 8);
	bw_write_u(&bw, min_pq, 12);
	bw_write_u(&bw, max_pq, 12);
	bw_write_u(&bw, avg_pq, 12);
	bw_write_u(&bw, 0u, 4);

	/* Block 1: L2 for ST 2094-40 target display (ext_len = 11 bytes = 88 bits) */
	bw_write_ue(&bw, 11u);
	bw_write_u(&bw, 2u, 8);
	bw_write_u(&bw, l2_disp.target_max_pq, 12);
	bw_write_u(&bw, l2_disp.slope, 12);
	bw_write_u(&bw, l2_disp.offset, 12);
	bw_write_u(&bw, l2_disp.power, 12);
	bw_write_u(&bw, l2_disp.chroma_wt, 12);
	bw_write_u(&bw, l2_disp.sat_gain, 12);
	bw_write_u(&bw, l2_disp.ms_weight, 12);
	bw_write_u(&bw, 0u, 4);

	/* Block 2: L2 for 1000-nit reference target (ext_len = 11 bytes = 88 bits) */
	bw_write_ue(&bw, 11u);
	bw_write_u(&bw, 2u, 8);
	bw_write_u(&bw, l2_1000.target_max_pq, 12);
	bw_write_u(&bw, l2_1000.slope, 12);
	bw_write_u(&bw, l2_1000.offset, 12);
	bw_write_u(&bw, l2_1000.power, 12);
	bw_write_u(&bw, l2_1000.chroma_wt, 12);
	bw_write_u(&bw, l2_1000.sat_gain, 12);
	bw_write_u(&bw, l2_1000.ms_weight, 12);
	bw_write_u(&bw, 0u, 4);

	/* Optional Block 3: L6 HDR10 static mastering/CLL (ext_len = 8 bytes) */
	if (emit_l6) {
		bw_write_ue(&bw, 8u);
		bw_write_u(&bw, 6u, 8);
		bw_write_u(&bw, md->max_lum ? md->max_lum : 1000u, 16);
		bw_write_u(&bw, md->min_lum_10000 ? md->min_lum_10000 : 50u, 16);
		bw_write_u(&bw, md->max_cll, 16);
		bw_write_u(&bw, md->max_fall, 16);
	}

	bw_align_byte(&bw);
	if (bw.error)
		return DOVI_RPU_ERR_OVERFLOW;

	payload_bytes = bw.bit_pos >> 3;
	crc = dovi_rpu_crc32(raw, payload_bytes, 0u);
	raw[payload_bytes] = (uint8_t)((crc >> 24) & 0xffu);
	raw[payload_bytes + 1u] = (uint8_t)((crc >> 16) & 0xffu);
	raw[payload_bytes + 2u] = (uint8_t)((crc >> 8) & 0xffu);
	raw[payload_bytes + 3u] = (uint8_t)(crc & 0xffu);
	raw[payload_bytes + 4u] = 0x80u;

	/* Emit 0x19 RPU prefix + H.265 00 00 03 EPB-escaped payload+CRC+0x80 */
	pos = 0u;
	out[pos++] = 0x19u;
	zero_run = 0u;
	for (size_t i = 0u; i < payload_bytes + 5u; i++) {
		uint8_t byte = raw[i];

		if (zero_run == 2u && byte <= 0x03u) {
			if (pos >= out_cap)
				return DOVI_RPU_ERR_OVERFLOW;
			out[pos++] = 0x03u;
			zero_run = 0u;
		}
		if (pos >= out_cap)
			return DOVI_RPU_ERR_OVERFLOW;
		out[pos++] = byte;
		if (byte == 0x00u)
			zero_run++;
		else
			zero_run = 0u;
	}

	return (int)pos;
}
