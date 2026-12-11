/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
/*
 * Clean-room Dolby Vision control path, VSVDB/VSIF/HDR10 InfoFrame builder,
 * and Amlogic G12B/S922X-J Core 1 / Core 2 / Core 3 register synthesizer.
 */

#include "dovi_ctrl.h"

#include <limits.h>
#include <string.h>

/* D65 white point in Q26 (0.3127, 0.3290) */
#define DOVI_D65_WX_Q26  0x0140346e
#define DOVI_D65_WY_Q26  0x0150e560

/* Rec.2020 default primaries in Q26 (0.708, 0.292; 0.170, 0.797; 0.131, 0.046) */
#define DOVI_BT2020_RX_Q26 0x02d4fdf4
#define DOVI_BT2020_RY_Q26 0x012b020c
#define DOVI_BT2020_GX_Q26 0x00ae147b
#define DOVI_BT2020_GY_Q26 0x033020c5
#define DOVI_BT2020_BX_Q26 0x008624dd
#define DOVI_BT2020_BY_Q26 0x002f1a9f

/*
 * Clean-room 65-point SMPTE ST 2084 EOTF anchor table in Q18 (10000 * 2^18).
 * Entry i corresponds to PQ = (i * 64) / 4096 for i=0..63, and 1.0 for i=64.
 */
static const uint32_t st2084_q18_anchors[65] = {
	0u, 1404u, 5644u, 13598u, 26377u,
	45295u, 71896u, 107989u, 155685u, 217445u,
	296130u, 395060u, 518083u, 669650u, 854906u,
	1079786u, 1351136u, 1676840u, 2065973u, 2528971u,
	3077834u, 3726344u, 4490334u, 5387978u, 6440135u,
	7670742u, 9107266u, 10781216u, 12728746u, 14991336u,
	17616586u, 20659123u, 24181659u, 28256200u, 32965452u,
	38404449u, 44682429u, 51925020u, 60276768u, 69904081u,
	80998645u, 93781409u, 108507220u, 125470247u, 145010299u,
	167520237u, 193454641u, 223339989u, 257786605u, 297502725u,
	343311065u, 396168374u, 457188546u, 527669978u, 609128031u,
	703333575u, 812358882u, 938632343u, 1085003850u, 1254823060u,
	1452033292u, 1681284410u, 1948068827u, 2258885751u, 2621440000u,
};

uint32_t dovi_pq12_to_l(uint16_t pq12)
{
	if (pq12 >= 4095u)
		return st2084_q18_anchors[64];

	uint32_t idx = pq12 >> 6;
	uint32_t frac = pq12 & 63u;
	uint32_t a = st2084_q18_anchors[idx];
	uint32_t b = st2084_q18_anchors[idx + 1u];
	uint32_t span = (idx == 63u) ? 63u : 64u;
	return a + (uint32_t)(((uint64_t)(b - a) * frac) / span);
}

uint16_t dovi_l_to_pq12(uint32_t lum_q18)
{
	if (lum_q18 == 0u)
		return 0u;
	if (lum_q18 >= st2084_q18_anchors[64])
		return 4095u;

	uint32_t lo = 0, hi = 64;
	while (lo + 1u < hi) {
		uint32_t mid = (lo + hi) >> 1;
		if (st2084_q18_anchors[mid] <= lum_q18)
			lo = mid;
		else
			hi = mid;
	}

	uint32_t a = st2084_q18_anchors[lo];
	uint32_t b = st2084_q18_anchors[lo + 1u];
	uint32_t span = (lo == 63u) ? 63u : 64u;
	uint32_t frac = (b > a)
		? (uint32_t)(((uint64_t)(lum_q18 - a) * span + (b - a) / 2u) / (b - a))
		: 0u;
	uint32_t pq = (lo << 6) + frac;
	return (pq > 4095u) ? 4095u : (uint16_t)pq;
}

/* -------------------------------------------------------------------------
 * Fixed-point helpers matching hardware register arithmetic
 * ------------------------------------------------------------------------- */
static int32_t dovi_sdiv(int64_t num, int32_t den)
{
	if (den == 0)
		return INT32_MAX;
	int64_t q = num / (int64_t)den;
	if (q > (int64_t)INT32_MAX)
		return INT32_MAX;
	if (q < (int64_t)INT32_MIN)
		return INT32_MIN;
	return (int32_t)q;
}

static void pack_m33_regs(const int16_t m[9], uint16_t shift, uint32_t out[5])
{
	out[0] = ((uint32_t)(uint16_t)m[0]) | ((uint32_t)(uint16_t)m[1] << 16);
	out[1] = ((uint32_t)(uint16_t)m[2]) | ((uint32_t)(uint16_t)m[3] << 16);
	out[2] = ((uint32_t)(uint16_t)m[4]) | ((uint32_t)(uint16_t)m[5] << 16);
	out[3] = ((uint32_t)(uint16_t)m[6]) | ((uint32_t)(uint16_t)m[7] << 16);
	out[4] = ((uint32_t)(uint16_t)m[8]) | ((uint32_t)shift << 16);
}

static void compute_yuv2rgb_offsets(const int16_t m[9],
				    uint32_t off_y, uint32_t off_uv,
				    uint32_t out[3])
{
	for (int r = 0; r < 3; r++) {
		int64_t acc = (int64_t)m[3 * r + 0] * (int64_t)off_y +
			      (int64_t)(m[3 * r + 1] + m[3 * r + 2]) * (int64_t)off_uv;
		out[r] = (uint32_t)((uint64_t)acc >> 16);
	}
}

static void get_signal_range(uint32_t bit_depth, uint32_t range_type,
			     uint16_t *out_min, uint16_t *out_span)
{
	if (bit_depth < 8u)
		bit_depth = 8u;
	if (bit_depth > 16u)
		bit_depth = 16u;

	switch (range_type) {
	case DOVI_RANGE_SMPTE:
		*out_min = (uint16_t)(16u << (bit_depth - 8u));
		*out_span = (uint16_t)(219u << (bit_depth - 8u));
		break;
	case DOVI_RANGE_FULL:
		*out_min = 0u;
		*out_span = (uint16_t)((1u << bit_depth) - 1u);
		break;
	case DOVI_RANGE_SDI: {
		uint32_t mn = 1u << (bit_depth - 8u);
		uint32_t mx = (bit_depth >= 10u) ? (1019u << (bit_depth - 10u)) : 254u;
		*out_min = (uint16_t)mn;
		*out_span = (uint16_t)(mx - mn);
		break;
	}
	default: {
		uint32_t mn = 16u << (bit_depth - 8u);
		*out_min = (uint16_t)mn;
		*out_span = (uint16_t)(((1u << bit_depth) - 1u) - mn);
		break;
	}
	}
}

static void compute_cvm_bypass_norm(uint32_t bit_depth, bool is_full_range,
				    uint32_t off_out[3], uint32_t *scale_out)
{
	if (bit_depth == 0u) {
		off_out[0] = off_out[1] = off_out[2] = 0u;
		*scale_out = INT32_MAX;
		return;
	}
	if (bit_depth > 16u)
		bit_depth = 16u;

	off_out[0] = is_full_range ? 0u : ((bit_depth >= 4u) ? (1u << (bit_depth - 4u)) : 0u);
	off_out[1] = 1u << (bit_depth - 1u);
	off_out[2] = 1u << (bit_depth - 1u);

	int32_t denom;
	if (is_full_range) {
		denom = (int32_t)((1u << bit_depth) - 1u);
	} else {
		uint32_t b = (bit_depth > 8u) ? bit_depth : 8u;
		denom = (int32_t)(219u << (b - 8u));
	}
	*scale_out = (uint32_t)dovi_sdiv((int64_t)0xffffffffu, denom);
}

/* Standard Dolby Vision fixed-point color matrices */
/* LMS -> IPT (Q12, matches GetLms2IptM33Fxp) */
static const int16_t k_lms_to_ipt_q12[9] = {
	1638,   1638,   819,
	18248, -19870,  1622,
	3300,   1463,  -4763,
};

/* IPT -> LMS (Q15, exact inverse of k_lms_to_ipt_q12) */
static const int16_t k_ipt_to_lms_q15[9] = {
	32767,   3196,   6725,
	32767,  -3731,   4365,
	32767,   1069, -22180,
};

/* LMS -> LMS inverse crosstalk ratio CT(0.04) * inv(CT(0.02)) (Q14) for Profile 5 Core 1A */
static const int16_t k_lms_inv_ct_ratio_q14[9] = {
	15686,   349,   349,
	  349, 15686,   349,
	  349,   349, 15686,
};

/* LMS -> LMS crosstalk ratio CT(0.02) * inv(CT(0.04)) (Q14) for TV-LED mode 5 */
static const int16_t k_lms_ct_ratio_q14[9] = {
	17129,  -373,  -373,
	 -373, 17129,  -373,
	 -373,  -373, 17129,
};

/* LMS -> Rec.2020 RGB (Q12, D65 white-balanced) */
static const int16_t k_lms_to_bt2020_rgb_q12[9] = {
	14084, -10855,   867,
	-3071,   7378,  -211,
	  100,   -416,  4412,
};

/* LMS -> Rec.709 RGB (Q12, exact inverse of k_bt709_rgb_to_lms_q14) */
static const int16_t k_lms_to_bt709_rgb_q12[9] = {
	19723, -16169,   543,
	-4603,   9575,  -876,
	   93,   -668,  4671,
};

/* Rec.2020 RGB -> YCbCr SMPTE (Q15) */
static const int16_t k_bt2020_rgb_to_ycc_q15[9] = {
	  7365,  19010,   1662,
	 -4005, -10336,  14339,
	 14339, -13187,  -1154,
};

/* Rec.709 RGB -> YCbCr SMPTE (Q15) */
static const int16_t k_bt709_rgb_to_ycc_q15[9] = {
	  5961,  20051,   2023,
	 -3288, -11054,  14339,
	 14339, -13026,  -1316,
};

/* Q0 identity matrix for LLDV RGB444 Core 3 rgb2yuv pass-through */
static const int16_t k_identity_q0[9] = {
	1, 0, 0,
	0, 1, 0,
	0, 0, 1,
};

/* TV-LED output DM IPT -> LMS (Q13) and CT(0.02) (Q14) */
static const int16_t k_out_dm_ipt_to_lms_q13[9] = {
	8192,   799,  1681,
	8192,  -933,  1091,
	8192,   267, -5545,
};

static const int16_t k_out_dm_ct02_q14[9] = {
	15729,   328,   328,
	  328, 15729,   328,
	  328,   328, 15729,
};

/* Rec.709 RGB -> LMS (Q14) for SDR OSD / Core 2 */
static const int16_t k_bt709_rgb_to_lms_q14[9] = {
	 5638,   9601,   1145,
	 2736,  11761,   1887,
	  279,   1491,  14614,
};

/* -------------------------------------------------------------------------
 * VSVDB parser (v0 22B, v1 12B/15B, v2 12B)
 * ------------------------------------------------------------------------- */
static void vsvdb_set_default_primaries(struct dovi_vsvdb_info *out)
{
	out->rx = DOVI_BT2020_RX_Q26;
	out->ry = DOVI_BT2020_RY_Q26;
	out->gx = DOVI_BT2020_GX_Q26;
	out->gy = DOVI_BT2020_GY_Q26;
	out->bx = DOVI_BT2020_BX_Q26;
	out->by = DOVI_BT2020_BY_Q26;
	out->wx = DOVI_D65_WX_Q26;
	out->wy = DOVI_D65_WY_Q26;
}

static int32_t q26_from_f(int64_t num, int64_t den)
{
	return (int32_t)((num * (1LL << 26) + den / 2) / den);
}

int dovi_parse_vsvdb(const uint8_t *buf, size_t len, struct dovi_vsvdb_info *out)
{
	if (!out)
		return -1;

	memset(out, 0, sizeof(*out));
	vsvdb_set_default_primaries(out);
	out->t_min_pq = 0;
	out->t_max_pq = 3079; /* ~1000 nits fallback */

	if (!buf || len < 12)
		return -1;

	/* Tag byte: extended video block (0xe0 | (len-1)), extended tag 0x01, OUI 00-d0-46 LE */
	if ((buf[0] & 0xe0u) != 0xe0u)
		return -1;
	uint8_t blk_len = (uint8_t)((buf[0] & 0x1fu) + 1u);
	if (blk_len > len || blk_len < 12)
		return -1;
	if (buf[1] != 0x01u || buf[2] != 0x46u || buf[3] != 0xd0u || buf[4] != 0x00u)
		return -1;

	out->valid = true;
	out->length = blk_len;
	out->version = (uint8_t)((buf[5] >> 5) & 0x07u);

	uint8_t dm_raw = (uint8_t)((buf[5] >> 2) & 0x07u);
	if (dm_raw == 0)
		out->dm_version = 2;
	else if (dm_raw == 1)
		out->dm_version = 3;
	else
		out->dm_version = 4;

	out->supports_2160p60 = (buf[5] & 0x01u) != 0;

	if (out->version == 2 && blk_len >= 12) {
		/* VSVDB v2 always supports 2160p60 (matches amhdmitx dv_cap) */
		out->supports_2160p60 = true;
		out->supports_yuv422_12bit = (buf[5] & 0x01u) != 0;
		out->supports_backlight_ctrl = (buf[5] & 0x02u) != 0;
		out->supports_global_dimming = (buf[6] & 0x04u) != 0;
		out->v2_interface = (uint8_t)(buf[7] & 0x03u);
		out->supports_10b_12b_444 = (uint8_t)(((buf[8] & 0x01u) << 1) | (buf[9] & 0x01u));
		out->std_mode = (out->v2_interface == 2 || out->v2_interface == 3);
		out->low_latency = true;

		out->t_min_pq = (uint16_t)(((buf[6] >> 3) & 0x1fu) * 20u);
		out->t_max_pq = (uint16_t)(2055u + ((buf[7] >> 3) & 0x1fu) * 65u);

		/* Exact VSVDB v2 Q26 primaries (matches commit_reg 0x1420..0x1490) */
		out->rx = (int32_t)((((uint32_t)(buf[10] >> 3) & 0x1fu) << 18) | 0x02800000u);
		out->ry = (int32_t)((((uint32_t)(buf[11] >> 3) & 0x1fu) << 18) | 0x01000000u);
		out->gx = (int32_t)(((uint32_t)(buf[8] >> 1) & 0x7fu) << 18);
		out->gy = (int32_t)((((uint32_t)(buf[9] >> 1) & 0x7fu) << 18) | 0x02000000u);
		out->bx = (int32_t)((((uint32_t)buf[10] & 0x07u) << 18) | 0x00800000u);
		out->by = (int32_t)((((uint32_t)buf[11] & 0x07u) << 18) | 0x00200000u);
		out->wx = DOVI_D65_WX_Q26;
		out->wy = DOVI_D65_WY_Q26;
	} else if (out->version == 1 && blk_len >= 12) {
		out->supports_2160p60 = (buf[5] & 0x01u) != 0;
		out->supports_yuv422_12bit = (buf[5] & 0x01u) != 0;
		out->supports_global_dimming = (buf[6] & 0x01u) != 0;
		out->std_mode = true;
		out->low_latency = (blk_len == 12) ? ((buf[8] & 0x01u) != 0) : false;

		uint32_t tmin_code = (buf[7] >> 1) & 0x7fu;
		uint32_t tmax_code = (buf[6] >> 1) & 0x7fu;
		/* v1 Tmin = (code / 127)^2, Tmax = 50 * code + 100 nits */
		uint32_t tmax_nits = 100u + tmax_code * 50u;
		if (tmax_nits > 10000u)
			tmax_nits = 10000u;
		out->t_max_pq = dovi_l_to_pq12(tmax_nits * (1u << 18));
		uint32_t tmin_q18 = (uint32_t)(((uint64_t)tmin_code * tmin_code * (1u << 18)) / (127u * 127u));
		out->t_min_pq = dovi_l_to_pq12(tmin_q18);

		if (blk_len >= 15) {
			out->rx = q26_from_f(buf[9], 256);
			out->ry = q26_from_f(buf[10], 256);
			out->gx = q26_from_f(buf[11], 256);
			out->gy = q26_from_f(buf[12], 256);
			out->bx = q26_from_f(buf[13], 256);
			out->by = q26_from_f(buf[14], 256);
		} else {
			/* Exact VSVDB v1 12-byte Q26 primaries (matches commit_reg 0x1524..0x15a4) */
			uint32_t ry_bits = (((uint32_t)buf[11] & 0x07u) << 2) |
					   (((uint32_t)buf[10] & 0x01u) << 1) |
					   ((uint32_t)buf[9] & 0x01u);
			out->rx = (int32_t)((((uint32_t)(buf[11] >> 3) & 0x1fu) << 18) | 0x02800000u);
			out->ry = (int32_t)((ry_bits << 18) | 0x01000000u);
			out->gx = (int32_t)(((uint32_t)(buf[9] >> 1) & 0x7fu) << 18);
			out->gy = (int32_t)((((uint32_t)(buf[10] >> 1) & 0x7fu) << 18) | 0x02000000u);
			out->bx = (int32_t)(((((uint32_t)buf[8] >> 5) & 0x07u) << 18) | 0x00800000u);
			out->by = (int32_t)(((((uint32_t)buf[8] >> 2) & 0x07u) << 18) | 0x00200000u);
		}
		out->wx = DOVI_D65_WX_Q26;
		out->wy = DOVI_D65_WY_Q26;
	} else if (out->version == 0 && blk_len >= 22) {
		out->supports_2160p60 = (buf[5] & 0x01u) != 0;
		out->supports_yuv422_12bit = (buf[5] & 0x01u) != 0;
		out->supports_global_dimming = (buf[5] & 0x04u) != 0;
		out->std_mode = true;
		out->low_latency = false;

		/* Exact VSVDB v0 decoding (matches commit_reg 0x12bc..0x13b0) */
		out->t_min_pq = (uint16_t)(((uint32_t)buf[18] >> 4) | ((uint32_t)buf[19] << 4));
		out->t_max_pq = (uint16_t)(((uint32_t)buf[18] & 0x0fu) | ((uint32_t)buf[20] << 4));

		out->rx = (int32_t)((((uint32_t)buf[6] >> 4) << 14) | ((uint32_t)buf[7] << 18));
		out->ry = (int32_t)((((uint32_t)buf[6] & 0x0fu) << 14) | ((uint32_t)buf[8] << 18));
		out->gx = (int32_t)((((uint32_t)buf[9] >> 4) << 14) | ((uint32_t)buf[10] << 18));
		out->gy = (int32_t)((((uint32_t)buf[9] & 0x0fu) << 14) | ((uint32_t)buf[11] << 18));
		out->bx = (int32_t)((((uint32_t)buf[12] >> 4) << 14) | ((uint32_t)buf[13] << 18));
		out->by = (int32_t)((((uint32_t)buf[12] & 0x0fu) << 14) | ((uint32_t)buf[14] << 18));
		out->wx = (int32_t)((((uint32_t)buf[15] >> 4) << 14) | ((uint32_t)buf[16] << 18));
		out->wy = (int32_t)((((uint32_t)buf[15] & 0x0fu) << 14) | ((uint32_t)buf[17] << 18));
	} else {
		out->valid = false;
		return -1;
	}

	return 0;
}

/* -------------------------------------------------------------------------
 * HDMI VSIF generator (matches get_dolby_control_data at 0xec8)
 * ------------------------------------------------------------------------- */
int dovi_build_vsif(const struct dovi_vsvdb_info *vsvdb,
		    const struct dovi_vsif_param *param,
		    uint8_t *out, size_t out_cap)
{
	if (!param || !out)
		return -1;

	bool use_dolby_vsif = param->lowlatency ||
			      (vsvdb && vsvdb->valid &&
			       (vsvdb->version == 2 ||
				(vsvdb->version == 1 && vsvdb->length == 12 &&
				 vsvdb->low_latency)));

	size_t pkt_len = use_dolby_vsif ? 31u : 28u;
	if (out_cap < pkt_len)
		return -1;

	memset(out, 0, pkt_len);
	out[0] = 0x81u; /* Vendor-Specific InfoFrame */
	out[1] = 0x01u; /* Version 1 */

	if (use_dolby_vsif) {
		out[2] = 0x1bu; /* Length = 27 */
		/* Dolby IEEE OUI 0x00D046 (little-endian) */
		out[4] = 0x46u;
		out[5] = 0xd0u;
		out[6] = 0x00u;

		/* PB4: [7:5]=src_dm_version, bit1=DV_signal, bit0=low_latency */
		uint8_t pb4 = (uint8_t)(((uint32_t)param->src_dm_version & 0x7u) << 5);
		if (param->lowlatency)
			pb4 |= 0x01u;
		if (param->dolby_vision_signal != 0)
			pb4 |= 0x02u;
		out[7] = pb4;

		/* PB5: bit7=backlight_ctrl_md, bit6=auxi_md, bit5=l11_md, [3:0]=eff_tmax_pq[11:8] */
		uint8_t pb5 = (uint8_t)((param->eff_tmax_pq >> 8) & 0x0fu);
		if (param->backlight_ctrl_md_present)
			pb5 |= 0x80u;
		if (param->auxi_md_present)
			pb5 |= 0x40u;
		if (param->l11_md_present)
			pb5 |= 0x20u;
		out[8] = pb5;

		/* PB6: eff_tmax_pq[7:0] */
		out[9] = (uint8_t)(param->eff_tmax_pq & 0xffu);

		/* PB7..PB9: auxi (L255) metadata */
		if (param->auxi_md_present) {
			out[10] = param->auxi_runmode;
			out[11] = param->auxi_runversion;
			out[12] = param->auxi_debug0;
		}

		/* PB10..PB13: L11 metadata */
		if (param->l11_md_present) {
			out[13] = param->content_type;
			out[14] = param->intended_white_point;
			out[15] = param->l11_byte2;
			out[16] = param->l11_byte3;
		}
	} else {
		/* Legacy HDMI 1.4b VSIF (28 bytes, OUI 0x000C03) */
		out[2] = 0x18u; /* Length = 24 */
		out[4] = 0x03u;
		out[5] = 0x0cu;
		out[6] = 0x00u;
	}

	/* 8-bit 2's complement InfoFrame checksum in byte 3 */
	uint32_t sum = 0;
	for (size_t i = 0; i < pkt_len; i++)
		sum += out[i];
	out[3] = (uint8_t)(0u - (sum & 0xffu));

	return (int)pkt_len;
}

/* -------------------------------------------------------------------------
 * CTA-861.3 HDR10 InfoFrame generator (matches get_info_frame at 0x55c)
 * ------------------------------------------------------------------------- */
static uint16_t scale_q26_to_50000(int32_t q26)
{
	int64_t v = ((int64_t)q26 * 50000LL + (1LL << 25)) >> 26;
	if (v < 0)
		return 0;
	if (v > 50000)
		return 50000;
	return (uint16_t)v;
}

static uint16_t get_be16(const uint8_t *p)
{
	return (uint16_t)(((uint16_t)p[0] << 8) | p[1]);
}

int dovi_build_hdr10_infoframe(const struct dovi_vsvdb_info *vsvdb,
			       const struct dovi_dm_data *dm,
			       const struct dovi_hdr10_param *hdr10_in,
			       struct dovi_hdr10_infoframe *out)
{
	if (!out)
		return -1;

	memset(out, 0, sizeof(*out));
	out->type_code = 0x87u;
	out->version_number = 0x01u;
	out->len_of_info_frame = 0x1au;
	out->data_byte1 = 0x02u; /* SMPTE ST 2084 */
	out->data_byte2 = 0x00u;

	uint16_t rx, ry, gx, gy, bx, by, wx, wy;
	if (hdr10_in && hdr10_in->r_x > 0) {
		rx = hdr10_in->r_x; ry = hdr10_in->r_y;
		gx = hdr10_in->g_x; gy = hdr10_in->g_y;
		bx = hdr10_in->b_x; by = hdr10_in->b_y;
		wx = hdr10_in->w_x; wy = hdr10_in->w_y;
	} else if (vsvdb && vsvdb->valid) {
		rx = scale_q26_to_50000(vsvdb->rx);
		ry = scale_q26_to_50000(vsvdb->ry);
		gx = scale_q26_to_50000(vsvdb->gx);
		gy = scale_q26_to_50000(vsvdb->gy);
		bx = scale_q26_to_50000(vsvdb->bx);
		by = scale_q26_to_50000(vsvdb->by);
		wx = scale_q26_to_50000(vsvdb->wx);
		wy = scale_q26_to_50000(vsvdb->wy);
	} else {
		/* BT.2020 + D65 */
		rx = 35400; ry = 14600;
		gx = 8500;  gy = 39850;
		bx = 6550;  by = 2300;
		wx = 15635; wy = 16450;
	}

	/* CTA-861.3 ordering: G, B, R, W (matching get_info_frame) */
	out->primaries_x_0_lsb = (uint8_t)(gx & 0xffu);
	out->primaries_x_0_msb = (uint8_t)(gx >> 8);
	out->primaries_y_0_lsb = (uint8_t)(gy & 0xffu);
	out->primaries_y_0_msb = (uint8_t)(gy >> 8);
	out->primaries_x_1_lsb = (uint8_t)(bx & 0xffu);
	out->primaries_x_1_msb = (uint8_t)(bx >> 8);
	out->primaries_y_1_lsb = (uint8_t)(by & 0xffu);
	out->primaries_y_1_msb = (uint8_t)(by >> 8);
	out->primaries_x_2_lsb = (uint8_t)(rx & 0xffu);
	out->primaries_x_2_msb = (uint8_t)(rx >> 8);
	out->primaries_y_2_lsb = (uint8_t)(ry & 0xffu);
	out->primaries_y_2_msb = (uint8_t)(ry >> 8);
	out->white_point_x_lsb = (uint8_t)(wx & 0xffu);
	out->white_point_x_msb = (uint8_t)(wx >> 8);
	out->white_point_y_lsb = (uint8_t)(wy & 0xffu);
	out->white_point_y_msb = (uint8_t)(wy >> 8);

	uint16_t max_lum = 1000u;
	uint16_t min_lum = 50u; /* 0.005 nits in 0.0001 cd/m^2 */
	uint16_t max_cll = 0u;
	uint16_t max_fall = 0u;

	if (dm) {
		uint32_t lmax = dovi_pq12_to_l(dm->source_max_pq);
		uint32_t lmin = dovi_pq12_to_l(dm->source_min_pq);
		max_lum = (uint16_t)(lmax >> 18);
		min_lum = (uint16_t)(((uint64_t)lmin * 10000ULL) >> 18);

		/* Override from Level 6 extension block if present */
		for (uint32_t i = 0; i < dm->num_ext_blocks; i++) {
			if (dm->ext_blocks[i].level == 6 && dm->ext_blocks[i].length >= 8) {
				const uint8_t *p = dm->ext_blocks[i].payload;
				uint16_t l6_max = get_be16(&p[0]);
				uint16_t l6_min = get_be16(&p[2]);
				if (l6_max != 0 || l6_min != 0) {
					max_lum = l6_max;
					min_lum = l6_min;
				}
				max_cll = get_be16(&p[4]);
				max_fall = get_be16(&p[6]);
				break;
			}
		}
	} else if (hdr10_in) {
		max_lum = (uint16_t)hdr10_in->max_display_mastering_lum;
		min_lum = (uint16_t)hdr10_in->min_display_mastering_lum;
		max_cll = hdr10_in->max_content_light_level;
		max_fall = hdr10_in->max_frame_avg_light_level;
	}

	out->max_display_mastering_lum_lsb = (uint8_t)(max_lum & 0xffu);
	out->max_display_mastering_lum_msb = (uint8_t)(max_lum >> 8);
	out->min_display_mastering_lum_lsb = (uint8_t)(min_lum & 0xffu);
	out->min_display_mastering_lum_msb = (uint8_t)(min_lum >> 8);
	out->max_content_light_level_lsb   = (uint8_t)(max_cll & 0xffu);
	out->max_content_light_level_msb   = (uint8_t)(max_cll >> 8);
	out->max_frame_avg_light_level_lsb = (uint8_t)(max_fall & 0xffu);
	out->max_frame_avg_light_level_msb = (uint8_t)(max_fall >> 8);

	return 0;
}

/* -------------------------------------------------------------------------
 * Composer register packing (matches commit_reg 0x2880..0x2e7c, 0x32b4..0x34d0)
 * ------------------------------------------------------------------------- */
static uint32_t pack_fixed_30(int32_t int_part, uint32_t frac_part, uint32_t denom)
{
	uint64_t val = (((uint64_t)(int64_t)int_part) << denom) | (uint64_t)frac_part;
	return (uint32_t)(val & 0x3fffffffULL);
}

static uint32_t pack_fixed_24(int32_t int_part, uint32_t frac_part, uint32_t denom)
{
	uint64_t val = (((uint64_t)(int64_t)int_part) << denom) | (uint64_t)frac_part;
	return (uint32_t)(val & 0x00ffffffULL);
}

static void pack_fixed_40(int32_t int_part, uint32_t frac_part, uint32_t denom,
			  uint32_t out[2])
{
	uint64_t val = (((uint64_t)(int64_t)int_part) << denom) | (uint64_t)frac_part;
	out[0] = (uint32_t)(val & 0xffffffffULL);
	out[1] = (uint32_t)((val >> 32) & 0xffULL);
}

int dovi_pack_composer_regs(const struct dovi_rpu_ext_config_fixpt_main *in_cfg,
			    uint32_t width, uint32_t height,
			    struct dovi_composer_reg_ipcore *reg)
{
	if (!in_cfg || !reg)
		return -1;

	/* Work on a local copy so 8->10 bit promotion never mutates caller state */
	struct dovi_rpu_ext_config_fixpt_main cfg = *in_cfg;
	uint32_t denom = cfg.coefficient_log2_denom;
	if (denom > 23u)
		return -1;

	/* Hardware composer holds at most 9 Y pivots (8 pieces) and 5 U/V pivots (4 pieces) */
	if (cfg.num_pivots[0] > 9u)
		cfg.num_pivots[0] = 9u;
	if (cfg.num_pivots[1] > 5u)
		cfg.num_pivots[1] = 5u;
	if (cfg.num_pivots[2] > 5u)
		cfg.num_pivots[2] = 5u;

	/* Promote 8-bit BL to 10-bit (pivots <<= 2, last pivot += 3) */
	if (cfg.rpu_bl_bit_depth == 8u) {
		cfg.rpu_bl_bit_depth = 10u;
		for (int c = 0; c < 3; c++) {
			uint32_t np = cfg.num_pivots[c];
			if (np == 0 || np > 9u)
				return -1;
			for (uint32_t p = 0; p < np; p++)
				cfg.pivot_value[c][p] <<= 2;
			cfg.pivot_value[c][np - 1u] += 3u;
		}
	}

	/* Promote 8-bit EL to 10-bit (nlq_offset <<= 2, arithmetic slope >>= 2) */
	if (cfg.rpu_el_bit_depth == 8u) {
		cfg.rpu_el_bit_depth = 10u;
		uint64_t frac_mask = (denom < 32u) ? ((1ULL << denom) - 1ULL) : 0xffffffffULL;
		for (int c = 0; c < 3; c++) {
			cfg.nlq_offset[c] <<= 2;
			uint64_t raw = (((uint64_t)(int64_t)cfg.nlq_coeff_int[c][0]) << denom) |
				       ((uint64_t)cfg.nlq_coeff[c][0] & frac_mask);
			bool neg = ((int64_t)raw) < 0;
			uint64_t shifted = (raw >> 2) | (neg ? 0xc000000000000000ULL : 0ULL);
			uint64_t i_part = shifted >> denom;
			if (denom > 0u && neg)
				i_part |= ~0ULL << (64u - denom);
			cfg.nlq_coeff_int[c][0] = (int32_t)(int64_t)i_part;
			cfg.nlq_coeff[c][0] = (uint32_t)(shifted & frac_mask);
		}
	}

	memset(reg, 0, sizeof(*reg));
	reg->composer_mode = 0u;
	reg->vdr_resolution = (width & 0x1fffu) | ((height & 0x1fffu) << 13);
	reg->bit_depth = (cfg.rpu_bl_bit_depth & 0xfu) |
			 ((cfg.rpu_el_bit_depth & 0xfu) << 4) |
			 ((cfg.rpu_vdr_bit_depth & 0xfu) << 8);
	reg->coefficient_log2_denominator = denom;

	/* Y component */
	reg->bl_num_pivots_y = cfg.num_pivots[0];
	for (int i = 0; i < 4; i++) {
		reg->bl_pivot[i] = (cfg.pivot_value[0][2 * i] & 0x3ffu) |
				   ((cfg.pivot_value[0][2 * i + 1] & 0x3ffu) << 10);
	}
	reg->bl_pivot[4] = cfg.pivot_value[0][8] & 0x3ffu;

	uint32_t y_order = 0;
	for (int pi = 0; pi < 8; pi++) {
		y_order |= (cfg.poly_order[0][pi] & 0x3u) << (2 * pi);
		for (int k = 0; k < 3; k++) {
			reg->bl_coefficient_y[pi][k] =
				pack_fixed_30(cfg.poly_coef_int[0][pi][k],
					      cfg.poly_coef[0][pi][k], denom);
		}
	}
	reg->bl_order = y_order;

	/* U component */
	reg->mapping_idc_u = cfg.mapping_idc[1];
	reg->bl_num_pivots_u = cfg.num_pivots[1];
	for (int i = 0; i < 2; i++) {
		reg->bl_pivot_u[i] = (cfg.pivot_value[1][2 * i] & 0x3ffu) |
				     ((cfg.pivot_value[1][2 * i + 1] & 0x3ffu) << 10);
	}
	reg->bl_pivot_u[2] = cfg.pivot_value[1][4] & 0x3ffu;

	uint32_t u_order = 0;
	for (int pi = 0; pi < 4; pi++) {
		u_order |= (cfg.poly_order[1][pi] & 0x3u) << (2 * pi);
		for (int k = 0; k < 3; k++) {
			reg->bl_coefficient_u[pi][k] =
				pack_fixed_30(cfg.poly_coef_int[1][pi][k],
					      cfg.poly_coef[1][pi][k], denom);
		}
	}
	reg->bl_order_u = u_order;
	reg->mmr_order_u = cfg.mmr_order[0];
	for (int k = 0; k < 22; k++) {
		pack_fixed_40(cfg.mmr_coef_int[0][k], cfg.mmr_coef[0][k],
			      denom, reg->mmr_coefficient_u[k]);
	}

	/* V component */
	reg->mapping_idc_v = cfg.mapping_idc[2];
	reg->bl_num_pivots_v = cfg.num_pivots[2];
	for (int i = 0; i < 2; i++) {
		reg->bl_pivot_v[i] = (cfg.pivot_value[2][2 * i] & 0x3ffu) |
				     ((cfg.pivot_value[2][2 * i + 1] & 0x3ffu) << 10);
	}
	reg->bl_pivot_v[2] = cfg.pivot_value[2][4] & 0x3ffu;

	uint32_t v_order = 0;
	for (int pi = 0; pi < 4; pi++) {
		v_order |= (cfg.poly_order[2][pi] & 0x3u) << (2 * pi);
		for (int k = 0; k < 3; k++) {
			reg->bl_coefficient_v[pi][k] =
				pack_fixed_30(cfg.poly_coef_int[2][pi][k],
					      cfg.poly_coef[2][pi][k], denom);
		}
	}
	reg->bl_order_v = v_order;
	reg->mmr_order_v = cfg.mmr_order[1];
	for (int k = 0; k < 22; k++) {
		pack_fixed_40(cfg.mmr_coef_int[1][k], cfg.mmr_coef[1][k],
			      denom, reg->mmr_coefficient_v[k]);
	}

	/* EL NLQ registers */
	if (!cfg.disable_residual_flag) {
		reg->el_nlq_offset_y = cfg.nlq_offset[0];
		reg->el_nlq_offset_u = cfg.nlq_offset[1];
		reg->el_nlq_off_v    = cfg.nlq_offset[2];
		for (int k = 0; k < 3; k++) {
			reg->el_coefficient_y[k] = pack_fixed_24(cfg.nlq_coeff_int[0][k],
								 cfg.nlq_coeff[0][k], denom);
			reg->el_coefficient_u[k] = pack_fixed_24(cfg.nlq_coeff_int[1][k],
								 cfg.nlq_coeff[1][k], denom);
			reg->el_coefficient_v[k] = pack_fixed_24(cfg.nlq_coeff_int[2][k],
								 cfg.nlq_coeff[2][k], denom);
		}
	}

	return 0;
}

/* -------------------------------------------------------------------------
 * Core 3 HDMI metadata packing (matches dmKs2dmreg_core3 + amdv_hw.c)
 * ------------------------------------------------------------------------- */
int dovi_pack_md_core3(const uint8_t *dm_bytes, size_t dm_len,
		       struct dovi_md_reg_ipcore3 *md_reg)
{
	if (!md_reg)
		return -1;
	memset(md_reg, 0, sizeof(*md_reg));

	if (!dm_bytes || dm_len == 0)
		return 0;

	/* Max capacity: raw_metadata[0] holds byte 0, raw_metadata[1..511] hold 2044 bytes */
	if (dm_len > 509u)
		return -1;

	md_reg->raw_metadata[0] = ((uint32_t)dm_len << 8) | (uint32_t)dm_bytes[0];

	size_t rem = dm_len - 1u;
	size_t words = (rem + 3u) / 4u;
	for (size_t w = 0; w < words; w++) {
		uint32_t word = 0;
		for (size_t b = 0; b < 4u; b++) {
			size_t idx = 1u + w * 4u + b;
			if (idx < dm_len)
				word |= (uint32_t)dm_bytes[idx] << (8u * b);
		}
		md_reg->raw_metadata[1u + w] = word;
	}
	md_reg->size = (uint32_t)(words + 1u);
	return 0;
}

void dovi_build_output_dm(const struct dovi_dm_data *in_dm,
			  struct dovi_dm_data *out_dm)
{
	if (!out_dm)
		return;

	if (in_dm) {
		*out_dm = *in_dm;
		if (out_dm->num_ext_blocks > DOVI_RPU_MAX_EXT_BLOCKS)
			out_dm->num_ext_blocks = DOVI_RPU_MAX_EXT_BLOCKS;
	} else {
		memset(out_dm, 0, sizeof(*out_dm));
		out_dm->source_min_pq = 0u;
		out_dm->source_max_pq = 3079u;
		out_dm->source_diagonal = 42u;
	}

	/* Core 3 mode=5 outputs 12-bit full-range IPT with CT(0.02) */
	memcpy(out_dm->ycc_to_rgb_coef, k_out_dm_ipt_to_lms_q13,
	       sizeof(out_dm->ycc_to_rgb_coef));
	out_dm->ycc_to_rgb_offset[0] = 0x00000000u;
	out_dm->ycc_to_rgb_offset[1] = 0x08000000u;
	out_dm->ycc_to_rgb_offset[2] = 0x08000000u;
	memcpy(out_dm->rgb_to_lms_coef, k_out_dm_ct02_q14,
	       sizeof(out_dm->rgb_to_lms_coef));

	out_dm->signal_eotf = 0xffffu;
	out_dm->signal_eotf_param0 = 0u;
	out_dm->signal_eotf_param1 = 0u;
	out_dm->signal_eotf_param2 = 0u;
	out_dm->signal_bit_depth = 12u;
	out_dm->signal_color_space = DOVI_CS_IPT;
	out_dm->signal_chroma_format = 0u;
	out_dm->signal_full_range_flag = 1u;

	int l1_idx = -1;
	bool has_l254 = false;
	for (uint32_t i = 0; i < out_dm->num_ext_blocks; i++) {
		if (out_dm->ext_blocks[i].level == 1u && l1_idx < 0)
			l1_idx = (int)i;
		if (out_dm->ext_blocks[i].level == 254u)
			has_l254 = true;
	}
	if (l1_idx > 0) {
		struct dovi_dm_ext_block l1 = out_dm->ext_blocks[l1_idx];
		memmove(&out_dm->ext_blocks[1], &out_dm->ext_blocks[0],
			(size_t)l1_idx * sizeof(out_dm->ext_blocks[0]));
		out_dm->ext_blocks[0] = l1;
	} else if (l1_idx < 0 && out_dm->num_ext_blocks < DOVI_RPU_MAX_EXT_BLOCKS) {
		/*
		 * Synthesize a leading L1 block (len=6: min_pq, max_pq, avg_pq)
		 * when input metadata carries none, matching GenerateOutputMd
		 * (0x7d70..0x7e8c); exact avg_pq source is inferred.
		 */
		uint16_t min_pq = out_dm->source_min_pq;
		uint16_t max_pq = out_dm->source_max_pq;
		uint16_t avg_pq = (uint16_t)(((uint32_t)min_pq + (uint32_t)max_pq) / 2u);
		if (out_dm->num_ext_blocks > 0) {
			memmove(&out_dm->ext_blocks[1], &out_dm->ext_blocks[0],
				(size_t)out_dm->num_ext_blocks * sizeof(out_dm->ext_blocks[0]));
		}
		out_dm->num_ext_blocks++;
		struct dovi_dm_ext_block *l1 = &out_dm->ext_blocks[0];
		memset(l1, 0, sizeof(*l1));
		l1->level = 1u;
		l1->length = 6u;
		l1->payload[0] = (uint8_t)(min_pq >> 8);
		l1->payload[1] = (uint8_t)(min_pq & 0xffu);
		l1->payload[2] = (uint8_t)(max_pq >> 8);
		l1->payload[3] = (uint8_t)(max_pq & 0xffu);
		l1->payload[4] = (uint8_t)(avg_pq >> 8);
		l1->payload[5] = (uint8_t)(avg_pq & 0xffu);
	}
	if (!has_l254 && out_dm->num_ext_blocks < DOVI_RPU_MAX_EXT_BLOCKS) {
		struct dovi_dm_ext_block *blk = &out_dm->ext_blocks[out_dm->num_ext_blocks++];
		memset(blk, 0, sizeof(*blk));
		blk->level = 254u;
		blk->length = 2u;
		blk->payload[0] = 0x00u; /* dm_mode = 0 */
		blk->payload[1] = 0x02u; /* dm_version_index = 2 */
	}
}

/* -------------------------------------------------------------------------
 * LUT generators (identity bypass & clean-room Hermite tone mapping)
 * ------------------------------------------------------------------------- */
static uint32_t pack_lut_pair(uint16_t a, uint16_t b)
{
	return ((uint32_t)(a & 0x7fffu)) | (((uint32_t)(b & 0x7fffu)) << 15);
}

void dovi_fill_identity_lut(struct dovi_dm_lut_ipcore *lut)
{
	if (!lut)
		return;

	/* Exact identity ramp matching CreateToneCurve bypass (0x11968..0x11a98) */
	for (uint32_t i = 0; i < 256u; i++) {
		uint32_t i0 = 2u * i;
		uint32_t i1 = 2u * i + 1u;

		uint32_t t0 = (i0 * 0x00080400u) + 0x2000u;
		uint16_t e0 = ((t0 & 0xffff0000u) < 0x10000000u)
			      ? (uint16_t)(t0 >> 16) : 0x0fffu;
		uint32_t t1 = (i1 * 0x00080400u) + 0x2000u;
		uint16_t e1 = ((t1 & 0xffff0000u) < 0x10000000u)
			      ? (uint16_t)(t1 >> 16) : 0x0fffu;

		lut->tm_lut_i[i] = pack_lut_pair(e0, e1);
		/* Q12 1.0 = 0x1000 packed twice -> 0x08001000 */
		lut->tm_lut_s[i] = 0x08001000u;
		lut->sm_lut_i[i] = 0x08001000u;
		lut->sm_lut_s[i] = 0x08001000u;
		lut->g_2_l[i]    = 0u;
	}
}

void dovi_fill_tm_lut(uint16_t src_min_pq, uint16_t src_max_pq,
		      uint16_t tgt_min_pq, uint16_t tgt_max_pq,
		      struct dovi_dm_lut_ipcore *lut)
{
	if (!lut)
		return;

	if (src_max_pq <= src_min_pq || tgt_max_pq <= tgt_min_pq) {
		dovi_fill_identity_lut(lut);
		return;
	}

	/* If source fits inside target range, use identity mapping */
	if (src_max_pq <= tgt_max_pq && src_min_pq >= tgt_min_pq) {
		dovi_fill_identity_lut(lut);
		return;
	}

	/*
	 * Clean-room smooth roll-off (BT.2390-style Hermite knee in PQ domain):
	 * Linear 1:1 from tgt_min up to knee_start, then smooth cubic roll-off
	 * to tgt_max at src_max_pq.
	 */
	uint32_t s_min = src_min_pq;
	uint32_t s_max = src_max_pq;
	uint32_t t_min = tgt_min_pq;
	uint32_t t_max = tgt_max_pq;

	/* Knee starts at 75% of target range */
	uint32_t knee = t_min + ((t_max - t_min) * 3u) / 4u;
	if (knee < s_min)
		knee = s_min;

	uint16_t tm_i[512];
	uint16_t tm_s[512];

	for (uint32_t i = 0; i < 512u; i++) {
		uint32_t x = (i * 4095u + 255u) / 511u;
		uint32_t y;

		if (x <= t_min) {
			y = t_min;
		} else if (x <= knee || s_max <= knee) {
			y = (x < t_max) ? x : t_max;
		} else if (x >= s_max) {
			y = t_max;
		} else {
			/* Cubic Hermite from (knee, knee, m=1) to (s_max, t_max, m=0) */
			uint64_t dx = s_max - knee;
			uint64_t u_q12 = ((uint64_t)(x - knee) << 12) / dx;
			uint64_t u2 = (u_q12 * u_q12) >> 12;
			uint64_t u3 = (u2 * u_q12) >> 12;

			/* h00 = 2u^3 - 3u^2 + 1, h10 = u^3 - 2u^2 + u, h01 = -2u^3 + 3u^2 */
			int64_t h00 = (int64_t)(2u * u3) - (int64_t)(3u * u2) + 4096LL;
			int64_t h10 = (int64_t)u3 - (int64_t)(2u * u2) + (int64_t)u_q12;
			int64_t h01 = (int64_t)(3u * u2) - (int64_t)(2u * u3);

			int64_t val = (h00 * (int64_t)knee +
				       h10 * (int64_t)dx +
				       h01 * (int64_t)t_max + 2048LL) >> 12;
			if (val < (int64_t)t_min)
				val = (int64_t)t_min;
			if (val > (int64_t)t_max)
				val = (int64_t)t_max;
			y = (uint32_t)val;
		}

		tm_i[i] = (uint16_t)(y & 0x0fffu);
		/* Chroma scale proportional to tone-mapping gain in Q12 (clamped <= 1.0) */
		if (x > 0 && y < x) {
			uint32_t gain = (uint32_t)(((uint64_t)y << 12) / x);
			tm_s[i] = (gain > 0x1000u) ? 0x1000u : (uint16_t)gain;
		} else {
			tm_s[i] = 0x1000u;
		}
	}

	for (uint32_t i = 0; i < 256u; i++) {
		lut->tm_lut_i[i] = pack_lut_pair(tm_i[2u * i], tm_i[2u * i + 1u]);
		lut->tm_lut_s[i] = pack_lut_pair(tm_s[2u * i], tm_s[2u * i + 1u]);
		lut->sm_lut_i[i] = 0x08001000u;
		lut->sm_lut_s[i] = 0x08001000u;
		lut->g_2_l[i]    = 0u;
	}
}

/*
 * Clean-room 33-point ITU-R BT.1886 (0.005..100 nits, gamma 2.4) and
 * ITU-R BT.2100 HLG (0..1000 nits, system gamma 1.2) Q18 anchor tables.
 */
static const uint32_t bt1886_q18_anchors[33] = {
	1311u, 16945u, 56837u, 126587u, 230512u, 372228u,
	554888u, 781320u, 1054097u, 1375596u, 1748028u, 2173471u,
	2653888u, 3191139u, 3787000u, 4443167u, 5161269u, 5942872u,
	6789487u, 7702574u, 8683546u, 9733773u, 10854586u, 12047278u,
	13313111u, 14653312u, 16069079u, 17561585u, 19131972u, 20781362u,
	22510851u, 24321512u, 26214400u,
};

static const uint32_t hlg_1000_q18_anchors[33] = {
	0u, 17125u, 90387u, 239180u, 477066u, 815009u,
	1262401u, 1827552u, 2517969u, 3340539u, 4301644u, 5407256u,
	6662995u, 8074182u, 9645878u, 11382915u, 13289922u, 15496920u,
	18195118u, 21497451u, 25543196u, 30504126u, 36592085u, 44068342u,
	53255116u, 64549793u, 78442460u, 95537529u, 116580401u, 142490359u,
	174401126u, 213710893u, 262144000u,
};

void dovi_fill_g2l_lut(enum dovi_g2l_mode mode, uint32_t g_2_l[256])
{
	if (!g_2_l)
		return;

	const uint32_t *anchors = NULL;
	if (mode == DOVI_G2L_SDR_BT1886)
		anchors = bt1886_q18_anchors;
	else if (mode == DOVI_G2L_HLG_1000)
		anchors = hlg_1000_q18_anchors;

	if (!anchors) {
		memset(g_2_l, 0, 256u * sizeof(uint32_t));
		return;
	}

	for (uint32_t i = 0; i < 256u; i++) {
		/* Map i in [0..255] onto 32 segments [0..32] */
		uint32_t scaled = i * 32u;
		uint32_t idx = scaled / 255u;
		uint32_t rem = scaled % 255u;
		if (idx >= 32u) {
			g_2_l[i] = anchors[32];
		} else {
			uint32_t a = anchors[idx];
			uint32_t b = anchors[idx + 1u];
			g_2_l[i] = a + (uint32_t)(((uint64_t)(b - a) * rem + 127u) / 255u);
		}
	}
}

static uint16_t clamp_pq12(int32_t v)
{
	if (v < 0)
		return 0u;
	if (v > 4095)
		return 4095u;
	return (uint16_t)v;
}

/* Map CMv4.0 L8 target_display_index to approximate 12-bit target max PQ */
static uint16_t l8_target_idx_to_pq(uint8_t idx)
{
	switch (idx) {
	case 1:  return 2081u; /* 100 nits */
	case 18: return 2851u; /* 600 nits */
	case 27: return 3079u; /* 1000 nits */
	case 37: return 3388u; /* 2000 nits */
	case 48: return 3696u; /* 4000 nits */
	default: return 3079u;
	}
}

void dovi_extract_trim_params(const struct dovi_dm_data *dm,
			      uint16_t target_max_pq,
			      struct dovi_trim_params *out)
{
	if (!out)
		return;

	memset(out, 0, sizeof(*out));
	out->src_min_pq = dm ? dm->source_min_pq : 0u;
	out->src_max_pq = dm ? dm->source_max_pq : 3079u;
	out->src_avg_pq = (uint16_t)((out->src_min_pq + out->src_max_pq) / 2u);
	out->trim_slope = 2048u;
	out->trim_offset = 2048u;
	out->trim_power = 2048u;
	out->trim_chroma_wt = 2048u;
	out->trim_sat_gain = 2048u;
	out->has_trim = false;

	if (!dm)
		return;

	/* Pass 1: L1 dynamic range and L3 offset */
	int32_t l3_min_off = 0, l3_max_off = 0, l3_avg_off = 0;
	for (uint32_t i = 0; i < dm->num_ext_blocks; i++) {
		const struct dovi_dm_ext_block *blk = &dm->ext_blocks[i];
		if (blk->level == 1 && blk->length >= 6) {
			out->src_min_pq = get_be16(&blk->payload[0]);
			out->src_max_pq = get_be16(&blk->payload[2]);
			out->src_avg_pq = get_be16(&blk->payload[4]);
		} else if (blk->level == 3 && blk->length >= 6) {
			l3_min_off = (int32_t)get_be16(&blk->payload[0]) - 2048;
			l3_max_off = (int32_t)get_be16(&blk->payload[2]) - 2048;
			l3_avg_off = (int32_t)get_be16(&blk->payload[4]) - 2048;
		}
	}
	out->src_min_pq = clamp_pq12((int32_t)out->src_min_pq + l3_min_off);
	out->src_max_pq = clamp_pq12((int32_t)out->src_max_pq + l3_max_off);
	out->src_avg_pq = clamp_pq12((int32_t)out->src_avg_pq + l3_avg_off);

	/* Pass 2: Choose closest L2 or L8 trim to target_max_pq (preferring L8 if equidistant) */
	uint32_t best_dist = UINT32_MAX;
	for (uint32_t i = 0; i < dm->num_ext_blocks; i++) {
		const struct dovi_dm_ext_block *blk = &dm->ext_blocks[i];
		if (blk->level == 2 && blk->length >= 14) {
			uint16_t tpq = get_be16(&blk->payload[0]);
			uint32_t dist = (tpq > target_max_pq) ? (tpq - target_max_pq)
							      : (target_max_pq - tpq);
			if (dist < best_dist) {
				best_dist = dist;
				out->trim_slope     = get_be16(&blk->payload[2]);
				out->trim_offset    = get_be16(&blk->payload[4]);
				out->trim_power     = get_be16(&blk->payload[6]);
				out->trim_chroma_wt = get_be16(&blk->payload[8]);
				out->trim_sat_gain  = get_be16(&blk->payload[10]);
				out->has_trim = true;
			}
		} else if (blk->level == 8 && blk->length >= 13) {
			uint16_t tpq = l8_target_idx_to_pq(blk->payload[0]);
			uint32_t dist = (tpq > target_max_pq) ? (tpq - target_max_pq)
							      : (target_max_pq - tpq);
			if (dist <= best_dist) {
				best_dist = dist;
				out->trim_slope     = get_be16(&blk->payload[1]);
				out->trim_offset    = get_be16(&blk->payload[3]);
				out->trim_power     = get_be16(&blk->payload[5]);
				out->trim_chroma_wt = get_be16(&blk->payload[7]);
				out->trim_sat_gain  = get_be16(&blk->payload[9]);
				out->has_trim = true;
			}
		}
	}
}

void dovi_fill_tm_lut_ext(const struct dovi_trim_params *trim,
			  uint16_t tgt_min_pq, uint16_t tgt_max_pq,
			  struct dovi_dm_lut_ipcore *lut)
{
	if (!lut)
		return;
	if (!trim || trim->src_max_pq <= trim->src_min_pq ||
	    tgt_max_pq <= tgt_min_pq) {
		dovi_fill_identity_lut(lut);
		return;
	}

	dovi_fill_tm_lut(trim->src_min_pq, trim->src_max_pq,
			 tgt_min_pq, tgt_max_pq, lut);

	if (!trim->has_trim)
		return;

	/*
	 * Apply bounded L2/L8 creative trims in PQ domain:
	 *   - slope_q12: 2048 -> 1.0 (±25% range around midpoint)
	 *   - off_pq:    (trim_offset - 2048) / 8 PQ units
	 *   - power_k:   midtone gamma bow around midpoint
	 *   - sat_q12:   chroma scale multiplier from trim_sat_gain
	 */
	int32_t slope_delta = (int32_t)trim->trim_slope - 2048;   /* [-2048..2047] */
	int32_t off_pq      = ((int32_t)trim->trim_offset - 2048) / 8;
	int32_t power_delta = (int32_t)trim->trim_power - 2048;
	int32_t sat_delta   = (int32_t)trim->trim_sat_gain - 2048;

	int32_t slope_q12 = 4096 + (slope_delta / 2);             /* [0.75..1.25] */
	int32_t sat_q12   = 4096 + (sat_delta / 2);
	if (sat_q12 < 1024)
		sat_q12 = 1024;
	if (sat_q12 > 6144)
		sat_q12 = 6144;

	int32_t mid = ((int32_t)tgt_min_pq + (int32_t)tgt_max_pq) / 2;
	int32_t span = (int32_t)tgt_max_pq - (int32_t)tgt_min_pq;
	if (span <= 0)
		span = 1;

	for (uint32_t i = 0; i < 256u; i++) {
		uint16_t y_pair[2] = {
			(uint16_t)(lut->tm_lut_i[i] & 0x7fffu),
			(uint16_t)((lut->tm_lut_i[i] >> 15) & 0x7fffu),
		};
		uint16_t s_pair[2] = {
			(uint16_t)(lut->tm_lut_s[i] & 0x7fffu),
			(uint16_t)((lut->tm_lut_s[i] >> 15) & 0x7fffu),
		};

		for (int k = 0; k < 2; k++) {
			int32_t y = (int32_t)y_pair[k];
			/* Slope + offset around midpoint */
			int32_t adj = mid + (int32_t)(((int64_t)(y - mid) * slope_q12) >> 12) + off_pq;
			/* Parabolic midtone power lift/dip: u*(1-u) peaks at 0.25 at midtone */
			if (power_delta != 0 && y > (int32_t)tgt_min_pq && y < (int32_t)tgt_max_pq) {
				int64_t u_q10 = ((int64_t)(y - (int32_t)tgt_min_pq) << 10) / span;
				int64_t bow_q10 = (u_q10 * (1024LL - u_q10)) >> 10; /* [0..256] */
				adj += (int32_t)((bow_q10 * power_delta) >> 12);
			}
			if (adj < (int32_t)tgt_min_pq)
				adj = (int32_t)tgt_min_pq;
			if (adj > (int32_t)tgt_max_pq)
				adj = (int32_t)tgt_max_pq;
			y_pair[k] = (uint16_t)adj;

			uint32_t sc = (uint32_t)(((uint64_t)s_pair[k] * (uint32_t)sat_q12) >> 12);
			if (sc > 0x1fffu)
				sc = 0x1fffu;
			s_pair[k] = (uint16_t)sc;
		}
		lut->tm_lut_i[i] = pack_lut_pair(y_pair[0], y_pair[1]);
		lut->tm_lut_s[i] = pack_lut_pair(s_pair[0], s_pair[1]);
	}
}

/* -------------------------------------------------------------------------
 * HDMI 2.1 Dolby Vision VSEM / EMP packetizer & unpacker
 * (exact wire format verified against vsem_unpack at 0x9cc..0xae8)
 * ------------------------------------------------------------------------- */
int dovi_vsem_pack(const uint8_t *ds_payload, size_t ds_len,
		   uint8_t *emp_out, size_t emp_cap)
{
	if (!ds_payload || !emp_out || ds_len < 6u || ds_len > 3900u)
		return -1;

	/* Append 4-byte BE MPEG-2 CRC-32 over ds_payload[6..ds_len-1] */
	size_t total_ds = ds_len + 4u;
	uint32_t crc = dovi_rpu_crc32(ds_payload + 6u, ds_len - 6u, 0u);

	/* First packet carries 21 data-set bytes; each continuation packet carries 28 */
	size_t num_pkts = 1u;
	if (total_ds > 21u)
		num_pkts += (total_ds - 21u + 27u) / 28u;
	if (num_pkts > 255u || num_pkts * 31u > emp_cap)
		return -1;

	/* Linearize data set + CRC into temporary scratch */
	uint8_t full_ds[4096];
	memcpy(full_ds, ds_payload, ds_len);
	full_ds[ds_len + 0u] = (uint8_t)(crc >> 24);
	full_ds[ds_len + 1u] = (uint8_t)((crc >> 16) & 0xffu);
	full_ds[ds_len + 2u] = (uint8_t)((crc >> 8) & 0xffu);
	full_ds[ds_len + 3u] = (uint8_t)(crc & 0xffu);

	size_t ds_off = 0u;
	for (size_t p = 0; p < num_pkts; p++) {
		uint8_t *pkt = emp_out + p * 31u;
		memset(pkt, 0, 31u);
		pkt[0] = 0x7fu; /* HDMI EMP packet type */
		pkt[1] = (uint8_t)(((p == 0u) ? 0x80u : 0x00u) |
				   ((p + 1u == num_pkts) ? 0x40u : 0x00u));
		pkt[2] = (uint8_t)p;

		if (p == 0u) {
			/* PB0..PB6: 7-byte EMP header */
			pkt[3] = 0x84u; /* New=1, VFR=1 */
			pkt[4] = 0x00u;
			pkt[5] = 0x00u; /* Organization_ID = 0 (Vendor-Specific) */
			pkt[6] = 0x00u; /* Data_Set_Tag MSB */
			pkt[7] = 0x00u; /* Data_Set_Tag LSB */
			pkt[8] = (uint8_t)(total_ds >> 8);
			pkt[9] = (uint8_t)(total_ds & 0xffu);

			size_t chunk = (total_ds < 21u) ? total_ds : 21u;
			memcpy(pkt + 10u, full_ds, chunk);
			ds_off = chunk;
		} else {
			size_t rem = total_ds - ds_off;
			size_t chunk = (rem < 28u) ? rem : 28u;
			memcpy(pkt + 3u, full_ds + ds_off, chunk);
			ds_off += chunk;
		}
	}

	return (int)(num_pkts * 31u);
}

int dovi_vsem_unpack(const uint8_t *emp_in, size_t emp_len,
		     uint8_t *ds_out, size_t ds_cap)
{
	if (!emp_in || !ds_out || emp_len < 31u)
		return -1;

	/* First packet must have First bit (0x80) set in HB1 */
	if ((emp_in[1] & 0x80u) == 0u)
		return -1;

	uint16_t total_ds = (uint16_t)(((uint16_t)emp_in[8] << 8) | emp_in[9]);
	if (total_ds < 10u || total_ds > 4040u)
		return -1;
	size_t payload_len = (size_t)total_ds - 4u;
	if (payload_len > ds_cap)
		return -1;

	uint8_t full_ds[4096];
	size_t copied = (total_ds < 21u) ? (size_t)total_ds : 21u;
	memcpy(full_ds, emp_in + 10u, copied);

	bool found_last = (emp_in[1] & 0x40u) != 0u;
	size_t pkt_idx = 1u;

	while (!found_last && copied < total_ds) {
		if ((pkt_idx + 1u) * 31u > emp_len)
			return -1;
		const uint8_t *pkt = emp_in + pkt_idx * 31u;
		found_last = (pkt[1] & 0x40u) != 0u;
		size_t rem = (size_t)total_ds - copied;
		size_t chunk = (rem < 28u) ? rem : 28u;
		memcpy(full_ds + copied, pkt + 3u, chunk);
		copied += chunk;
		pkt_idx++;
	}

	if (!found_last || copied < total_ds)
		return -1;

	/* Verify MPEG-2 CRC-32 over full_ds[6..total_ds-1] == 0 (matches 0xa78..0xab4) */
	uint32_t rem_crc = dovi_rpu_crc32(full_ds + 6u, (size_t)total_ds - 6u, 0u);
	if (rem_crc != 0u)
		return -1;

	memcpy(ds_out, full_ds, payload_len);
	return (int)payload_len;
}

/* -------------------------------------------------------------------------
 * End-to-end Dolby Vision control path
 * ------------------------------------------------------------------------- */
int dovi_control_path(const struct dovi_ctrl_input *in,
		      struct dovi_ctrl_output *out)
{
	if (!in || !out)
		return -1;

	memset(out, 0, sizeof(*out));

	/* 1. Parse VSVDB if provided */
	if (in->vsvdb && in->vsvdb_len > 0)
		(void)dovi_parse_vsvdb(in->vsvdb, in->vsvdb_len, &out->vsvdb);

	uint32_t width = in->video_width ? in->video_width : 3840u;
	uint32_t height = in->video_height ? in->video_height : 2160u;

	const struct dovi_dm_data *dm = (in->rpu && in->rpu->has_dm) ? &in->rpu->dm : NULL;
	bool is_profile5_ipt = (dm && dm->signal_color_space == DOVI_CS_IPT);

	/* 2. Pack Core 1 Composer registers if RPU mapping is present */
	if (in->rpu && in->rpu->has_mapping) {
		struct dovi_rpu_ext_config_fixpt_main comp_cfg;
		if (dovi_rpu_to_comp_cfg(in->rpu, &comp_cfg) != DOVI_RPU_OK)
			return -1;
		if (!in->el_enabled)
			comp_cfg.disable_residual_flag = 1u;
		if (dovi_pack_composer_regs(&comp_cfg, width, height, &out->comp_reg) != 0)
			return -1;
		out->el_active = in->el_enabled && !comp_cfg.disable_residual_flag;
	}

	/* 3. Determine output mode (TV-led vs LLDV vs HDR10 vs SDR) */
	bool dst_is_dv = (in->dst_format == DOVI_FORMAT_DOVI ||
			  in->dst_format == DOVI_FORMAT_DOVI_LL);
	bool ll_mode = (in->dst_format == DOVI_FORMAT_DOVI_LL) ||
		       (in->dst_format == DOVI_FORMAT_DOVI && in->use_ll_flag);
	bool tv_led = dst_is_dv && !ll_mode;

	out->dovi_ll_enable = ll_mode;

	/* 4. Serialize DM byte sequence & pack Core 3 metadata if TV-led DV */
	if (tv_led) {
		struct dovi_dm_data out_dm;
		dovi_build_output_dm(dm, &out_dm);
		int dm_len = dovi_rpu_to_dm_bytes(&out_dm, out->dm_bytes, 509u);
		if (dm_len < 0)
			return -1;
		out->dm_bytes_len = (uint32_t)dm_len;
		if (dovi_pack_md_core3(out->dm_bytes, out->dm_bytes_len, &out->md_reg3) != 0)
			return -1;
	} else if (dm) {
		int dm_len = dovi_rpu_to_dm_bytes(dm, out->dm_bytes, sizeof(out->dm_bytes));
		if (dm_len < 0)
			return -1;
		out->dm_bytes_len = (uint32_t)dm_len;
	}

	/* 5. Synthesize Core 1 DM registers (dm_reg_ipcore1) */
	uint32_t src_bits = (dm && dm->signal_bit_depth >= 8u) ? dm->signal_bit_depth : 12u;
	if (src_bits > 16u)
		src_bits = 16u;
	uint32_t src_range_type = (dm && dm->signal_full_range_flag == 1u)
				  ? DOVI_RANGE_FULL : DOVI_RANGE_SMPTE;

	{
		uint16_t r_min = 0, r_span = 0;
		get_signal_range(src_bits, src_range_type, &r_min, &r_span);
		out->dm_reg1.s_range = ((uint32_t)r_min << 16) | (uint32_t)r_span;
		out->dm_reg1.s_range_inverse = (uint32_t)dovi_sdiv(
			(int64_t)0xffffffffu,
			(int32_t)((uint32_t)r_span << (16u - src_bits)));

		uint32_t norm_off[3];
		uint32_t norm_scale = 0;
		compute_cvm_bypass_norm(src_bits, src_range_type == DOVI_RANGE_FULL,
					norm_off, &norm_scale);
		out->dm_reg1.frame_fmt1 = norm_scale;
		out->dm_reg1.frame_fmt2 = (norm_off[0] & 0xffffu) | ((norm_off[1] & 0xffffu) << 16);
		out->dm_reg1.frame_pixel_def = norm_off[2];

		/* YCC->RGB (or Profile 5 IPT->LMS) matrix & offsets */
		int16_t y2rgb[9] = { 9574, 0, 13802, 9574, -1540, -5348, 9574, 17610, 0 };
		uint32_t off_y = 16777216u, off_uv = 134217728u;
		if (dm) {
			memcpy(y2rgb, dm->ycc_to_rgb_coef, sizeof(y2rgb));
			off_y = dm->ycc_to_rgb_offset[0];
			off_uv = dm->ycc_to_rgb_offset[1];
		}
		uint32_t packed[5];
		pack_m33_regs(y2rgb, 13u, packed);
		out->dm_reg1.y2rgb_coeff1 = packed[0];
		out->dm_reg1.y2rgb_coeff2 = packed[1];
		out->dm_reg1.y2rgb_coeff3 = packed[2];
		out->dm_reg1.y2rgb_coeff4 = packed[3];
		out->dm_reg1.y2rgb_coeff5 = packed[4];

		uint32_t rgb_off[3];
		compute_yuv2rgb_offsets(y2rgb, off_y, off_uv, rgb_off);
		out->dm_reg1.y2rgb_off1 = rgb_off[0];
		out->dm_reg1.y2rgb_off2 = rgb_off[1];
		out->dm_reg1.y2rgb_off3 = rgb_off[2];

		out->dm_reg1.eotf = 1u; /* Hardware PQ EOTF */

		/*
		 * RGB->LMS matrix (shift 14). For Profile 5 IPTPQc2 (2% CT),
		 * convert 2% CT -> 4% VPP CT via CT(0.04)*inv(CT(0.02)) so
		 * video and Core 2A OSD blend in a common 4%-CT VPP IPT domain
		 * before Core 3 mode=5 / LLDV / HDR10 OMap.
		 */
		int16_t rgb2lms[9] = { 7222, 8771, 390, 2654, 12430, 1300, 0, 422, 15962 };
		if (is_profile5_ipt)
			memcpy(rgb2lms, k_lms_inv_ct_ratio_q14, sizeof(rgb2lms));
		else if (dm)
			memcpy(rgb2lms, dm->rgb_to_lms_coef, sizeof(rgb2lms));
		pack_m33_regs(rgb2lms, 14u, packed);
		out->dm_reg1.a2b_coeff1 = packed[0];
		out->dm_reg1.a2b_coeff2 = packed[1];
		out->dm_reg1.a2b_coeff3 = packed[2];
		out->dm_reg1.a2b_coeff4 = packed[3];
		out->dm_reg1.a2b_coeff5 = packed[4];

		/* LMS->IPT matrix (shift 12) */
		pack_m33_regs(k_lms_to_ipt_q12, 12u, packed);
		out->dm_reg1.c2d_coeff1 = packed[0];
		out->dm_reg1.c2d_coeff2 = packed[1];
		out->dm_reg1.c2d_coeff3 = packed[2];
		out->dm_reg1.c2d_coeff4 = packed[3];
		out->dm_reg1.c2d_coeff5 = packed[4];
		out->dm_reg1.c2d_off = 0u;
	}

	/* Populate L5 active area if present */
	if (dm) {
		for (uint32_t i = 0; i < dm->num_ext_blocks; i++) {
			if (dm->ext_blocks[i].level == 5 && dm->ext_blocks[i].length >= 8) {
				const uint8_t *p = dm->ext_blocks[i].payload;
				uint16_t left = get_be16(&p[0]);
				uint16_t right = get_be16(&p[2]);
				uint16_t top = get_be16(&p[4]);
				uint16_t bot = get_be16(&p[6]);
				out->dm_reg1.active_left_top = ((uint32_t)top << 16) | left;
				out->dm_reg1.active_bottom_right = ((uint32_t)bot << 16) | right;
				break;
			}
		}
	}

	/* 6. Synthesize Core 1 DM LUT (+ g_2_l for SDR/HLG inputs) */
	if (tv_led || (in->dst_format == DOVI_FORMAT_HDR10 && in->dovi2hdr10_nomapping)) {
		dovi_fill_identity_lut(&out->dm_lut1);
	} else {
		uint16_t t_min = out->vsvdb.valid ? out->vsvdb.t_min_pq : 0u;
		uint16_t t_max;
		if (in->dst_format == DOVI_FORMAT_SDR || in->dst_format == DOVI_FORMAT_SDR10)
			t_max = 2081u; /* ~100 nits */
		else
			t_max = out->vsvdb.valid ? out->vsvdb.t_max_pq : 3079u;

		struct dovi_trim_params trim;
		dovi_extract_trim_params(dm, t_max, &trim);
		dovi_fill_tm_lut_ext(&trim, t_min, t_max, &out->dm_lut1);
	}

	if (in->src_format == DOVI_FORMAT_SDR || in->src_format == DOVI_FORMAT_SDR10 ||
	    in->src_format == DOVI_FORMAT_SDR_2020) {
		out->dm_reg1.eotf = 0u; /* Gamma LUT */
		dovi_fill_g2l_lut(DOVI_G2L_SDR_BT1886, out->dm_lut1.g_2_l);
	} else if (in->src_format == DOVI_FORMAT_HLG) {
		out->dm_reg1.eotf = 0u; /* Gamma LUT */
		dovi_fill_g2l_lut(DOVI_G2L_HLG_1000, out->dm_lut1.g_2_l);
	}

	/* 7. Synthesize Core 2 (OSD/Graphics) DM defaults */
	{
		uint32_t gw = in->osd_width ? in->osd_width : 1920u;
		uint32_t gh = in->osd_height ? in->osd_height : 1080u;
		uint16_t g_min = 0, g_span = 255;
		out->dm_reg2.s_range = ((uint32_t)g_min << 16) | g_span;
		out->dm_reg2.s_range_inverse = (uint32_t)dovi_sdiv((int64_t)0xffffffffu,
								   (int32_t)(g_span << 8));
		int16_t id_q13[9] = { 8192, 0, 0, 0, 8192, 0, 0, 0, 8192 };
		uint32_t packed[5];
		pack_m33_regs(id_q13, 13u, packed);
		out->dm_reg2.y2rgb_coeff1 = packed[0];
		out->dm_reg2.y2rgb_coeff2 = packed[1];
		out->dm_reg2.y2rgb_coeff3 = packed[2];
		out->dm_reg2.y2rgb_coeff4 = packed[3];
		out->dm_reg2.y2rgb_coeff5 = packed[4];
		out->dm_reg2.eotf = 0u; /* Gamma LUT */
		pack_m33_regs(k_bt709_rgb_to_lms_q14, 14u, packed);
		out->dm_reg2.a2b_coeff1 = packed[0];
		out->dm_reg2.a2b_coeff2 = packed[1];
		out->dm_reg2.a2b_coeff3 = packed[2];
		out->dm_reg2.a2b_coeff4 = packed[3];
		out->dm_reg2.a2b_coeff5 = packed[4];
		pack_m33_regs(k_lms_to_ipt_q12, 12u, packed);
		out->dm_reg2.c2d_coeff1 = packed[0];
		out->dm_reg2.c2d_coeff2 = packed[1];
		out->dm_reg2.c2d_coeff3 = packed[2];
		out->dm_reg2.c2d_coeff4 = packed[3];
		out->dm_reg2.c2d_coeff5 = packed[4];
		out->dm_reg2.vdr_res = (gw & 0x1fffu) | ((gh & 0x1fffu) << 13);
		dovi_fill_identity_lut(&out->dm_lut2);
		dovi_fill_g2l_lut(DOVI_G2L_SDR_BT1886, out->dm_lut2.g_2_l);
	}

	/* 8. Synthesize Core 3 DM registers (dm_reg_ipcore3) & operating mode */
	{
		uint32_t packed[5];
		pack_m33_regs(k_ipt_to_lms_q15, 15u, packed);
		out->dm_reg3.d2c_coeff1 = packed[0];
		out->dm_reg3.d2c_coeff2 = packed[1];
		out->dm_reg3.d2c_coeff3 = packed[2];
		out->dm_reg3.d2c_coeff4 = packed[3];
		out->dm_reg3.d2c_coeff5 = packed[4];

		out->dm_reg3.eotf_param1 = 0x00000000u;
		out->dm_reg3.eotf_param2 = 0x9c400000u; /* 10000 * 2^18 */
		out->dm_reg3.output_range2 = 0x00000000u;

		if (tv_led) {
			out->core3_bypass_omap = false;
			out->core3_op_mode = DOVI_CORE3_MODE_YCC_TUNNEL_RGB8;
			out->core3_diag_ctrl = 0u;

			pack_m33_regs(k_lms_ct_ratio_q14, 14u, packed);
			out->dm_reg3.b2a_coeff1 = packed[0];
			out->dm_reg3.b2a_coeff2 = packed[1];
			out->dm_reg3.b2a_coeff3 = packed[2];
			out->dm_reg3.b2a_coeff4 = packed[3];
			out->dm_reg3.b2a_coeff5 = packed[4];

			out->dm_reg3.ipt_scale = 0x00000fffu;
			out->dm_reg3.ipt_off1 = 0x00000000u;
			out->dm_reg3.ipt_off2 = 0x00000800u;
			out->dm_reg3.ipt_off3 = 0x00000800u;
			out->dm_reg3.output_range1 = 0x0000fff0u;

			pack_m33_regs(k_lms_to_ipt_q12, 12u, packed);
			out->dm_reg3.rgb2yuv_coeff_reg1 = packed[0];
			out->dm_reg3.rgb2yuv_coeff_reg2 = packed[1];
			out->dm_reg3.rgb2yuv_coeff_reg3 = packed[2];
			out->dm_reg3.rgb2yuv_coeff_reg4 = packed[3];
			out->dm_reg3.rgb2yuv_coeff_reg5 = packed[4];
			out->dm_reg3.rgb2yuv_off0 = 0x00000000u;
			out->dm_reg3.rgb2yuv_off1 = 0x00000800u;
			out->dm_reg3.rgb2yuv_off2 = 0x00000800u;
		} else if (ll_mode) {
			out->core3_op_mode = DOVI_CORE3_MODE_HDR10_RGB10;
			out->dm_reg3.output_range1 = 0x00010000u;

			pack_m33_regs(k_lms_to_bt2020_rgb_q12, 12u, packed);
			out->dm_reg3.b2a_coeff1 = packed[0];
			out->dm_reg3.b2a_coeff2 = packed[1];
			out->dm_reg3.b2a_coeff3 = packed[2];
			out->dm_reg3.b2a_coeff4 = packed[3];
			out->dm_reg3.b2a_coeff5 = packed[4];

			if (!in->ll_rgb_desired) {
				/* LLDV 12-bit YCbCr 4:2:2: Core 3 DIAG_CTRL=0x20 + VPP GBR->YUV */
				out->core3_diag_ctrl = 0x20u;
				out->dm_reg3.ipt_scale = 0x00000db0u;
				out->dm_reg3.ipt_off1 = 0x00000100u;
				out->dm_reg3.ipt_off2 = 0x00000800u;
				out->dm_reg3.ipt_off3 = 0x00000800u;
				pack_m33_regs(k_bt2020_rgb_to_ycc_q15, 15u, packed);
				out->dm_reg3.rgb2yuv_coeff_reg1 = packed[0];
				out->dm_reg3.rgb2yuv_coeff_reg2 = packed[1];
				out->dm_reg3.rgb2yuv_coeff_reg3 = packed[2];
				out->dm_reg3.rgb2yuv_coeff_reg4 = packed[3];
				out->dm_reg3.rgb2yuv_coeff_reg5 = packed[4];
				out->dm_reg3.rgb2yuv_off0 = 0x00000100u;
				out->dm_reg3.rgb2yuv_off1 = 0x00000800u;
				out->dm_reg3.rgb2yuv_off2 = 0x00000800u;
			} else {
				/* LLDV RGB 4:4:4: Core 3 DIAG_CTRL=0x03 + Q0 identity */
				out->core3_diag_ctrl = 0x03u;
				out->dm_reg3.ipt_scale = 0x00000fffu;
				out->dm_reg3.ipt_off1 = 0x00000000u;
				out->dm_reg3.ipt_off2 = 0x00000800u;
				out->dm_reg3.ipt_off3 = 0x00000800u;
				pack_m33_regs(k_identity_q0, 0u, packed);
				out->dm_reg3.rgb2yuv_coeff_reg1 = packed[0];
				out->dm_reg3.rgb2yuv_coeff_reg2 = packed[1];
				out->dm_reg3.rgb2yuv_coeff_reg3 = packed[2];
				out->dm_reg3.rgb2yuv_coeff_reg4 = packed[3];
				out->dm_reg3.rgb2yuv_coeff_reg5 = packed[4];
				out->dm_reg3.rgb2yuv_off0 = 0x00000000u;
				out->dm_reg3.rgb2yuv_off1 = 0x00000000u;
				out->dm_reg3.rgb2yuv_off2 = 0x00000000u;
			}
		} else if (in->dst_format == DOVI_FORMAT_HDR10) {
			out->core3_op_mode = DOVI_CORE3_MODE_HDR10_RGB10;
			out->core3_diag_ctrl = 0u;

			pack_m33_regs(k_lms_to_bt2020_rgb_q12, 12u, packed);
			out->dm_reg3.b2a_coeff1 = packed[0];
			out->dm_reg3.b2a_coeff2 = packed[1];
			out->dm_reg3.b2a_coeff3 = packed[2];
			out->dm_reg3.b2a_coeff4 = packed[3];
			out->dm_reg3.b2a_coeff5 = packed[4];

			out->dm_reg3.ipt_scale = 0x00000db0u;
			out->dm_reg3.ipt_off1 = 0x00000100u;
			out->dm_reg3.ipt_off2 = 0x00000800u;
			out->dm_reg3.ipt_off3 = 0x00000800u;
			out->dm_reg3.output_range1 = 0x00010000u;

			pack_m33_regs(k_bt2020_rgb_to_ycc_q15, 15u, packed);
			out->dm_reg3.rgb2yuv_coeff_reg1 = packed[0];
			out->dm_reg3.rgb2yuv_coeff_reg2 = packed[1];
			out->dm_reg3.rgb2yuv_coeff_reg3 = packed[2];
			out->dm_reg3.rgb2yuv_coeff_reg4 = packed[3];
			out->dm_reg3.rgb2yuv_coeff_reg5 = packed[4];
			out->dm_reg3.rgb2yuv_off0 = 0x00000100u;
			out->dm_reg3.rgb2yuv_off1 = 0x00000800u;
			out->dm_reg3.rgb2yuv_off2 = 0x00000800u;
		} else {
			out->core3_op_mode = (in->dst_format == DOVI_FORMAT_SDR10)
				? DOVI_CORE3_MODE_SDR_RGB10
				: DOVI_CORE3_MODE_SDR_RGB8;
			out->core3_diag_ctrl = 0u;
			out->dm_reg3.eotf_param2 = 0x01900000u; /* 100 * 2^18 */

			pack_m33_regs(k_lms_to_bt709_rgb_q12, 12u, packed);
			out->dm_reg3.b2a_coeff1 = packed[0];
			out->dm_reg3.b2a_coeff2 = packed[1];
			out->dm_reg3.b2a_coeff3 = packed[2];
			out->dm_reg3.b2a_coeff4 = packed[3];
			out->dm_reg3.b2a_coeff5 = packed[4];

			out->dm_reg3.ipt_scale = 0x00000db0u;
			out->dm_reg3.ipt_off1 = 0x00000100u;
			out->dm_reg3.ipt_off2 = 0x00000800u;
			out->dm_reg3.ipt_off3 = 0x00000800u;
			out->dm_reg3.output_range1 = 0x00010000u;

			pack_m33_regs(k_bt709_rgb_to_ycc_q15, 15u, packed);
			out->dm_reg3.rgb2yuv_coeff_reg1 = packed[0];
			out->dm_reg3.rgb2yuv_coeff_reg2 = packed[1];
			out->dm_reg3.rgb2yuv_coeff_reg3 = packed[2];
			out->dm_reg3.rgb2yuv_coeff_reg4 = packed[3];
			out->dm_reg3.rgb2yuv_coeff_reg5 = packed[4];
			out->dm_reg3.rgb2yuv_off0 = 0x00000100u;
			out->dm_reg3.rgb2yuv_off1 = 0x00000800u;
			out->dm_reg3.rgb2yuv_off2 = 0x00000800u;
		}
	}

	/* 9. Build HDMI VSIF (for DV output) or HDR10 InfoFrame (for HDR10 output) */
	if (dst_is_dv) {
		out->vsif_param.dolby_vision_signal = 1;
		out->vsif_param.lowlatency = ll_mode ? 1 : 0;
		out->vsif_param.src_dm_version = out->vsvdb.valid ? out->vsvdb.dm_version : 3;
		out->vsif_param.eff_tmax_pq = out->vsvdb.valid ? out->vsvdb.t_max_pq : 3079;
		out->vsif_param.bt2020_container = 1;

		/* Extract L11 & L255 from DM if present */
		if (dm) {
			for (uint32_t i = 0; i < dm->num_ext_blocks; i++) {
				const struct dovi_dm_ext_block *blk = &dm->ext_blocks[i];
				if (blk->level == 11 && blk->length >= 4) {
					out->vsif_param.l11_md_present = 1;
					out->vsif_param.content_type = blk->payload[0];
					out->vsif_param.intended_white_point = blk->payload[1];
					out->vsif_param.l11_byte2 = blk->payload[2];
					out->vsif_param.l11_byte3 = blk->payload[3];
				} else if (blk->level == 255 && blk->length >= 3) {
					out->vsif_param.auxi_md_present = 1;
					out->vsif_param.auxi_runmode = blk->payload[0];
					out->vsif_param.auxi_runversion = blk->payload[1];
					out->vsif_param.auxi_debug0 = blk->payload[2];
				}
			}
		}

		out->ctrl_data_type = DOVI_CTRL_VSIF;
		int vlen = dovi_build_vsif(&out->vsvdb, &out->vsif_param,
					   out->vsif_buf, sizeof(out->vsif_buf));
		if (vlen < 0)
			return -1;
		out->vsif_len = (uint32_t)vlen;
	} else if (in->dst_format == DOVI_FORMAT_HDR10) {
		out->ctrl_data_type = DOVI_CTRL_INVALID;
		(void)dovi_build_hdr10_infoframe(&out->vsvdb, dm, in->hdr10_in, &out->hdr_info);
	}

	return 0;
}
