/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
/*
 * Clean-room Dolby Vision RPU bitstream parser, MEL detector, composer
 * configuration serializer, and DM metadata byte-sequence serializer.
 */

#include "dovi_rpu.h"

#include <string.h>

#define DOVI_RPU_MAX_WORK_BYTES 4096u

/* -------------------------------------------------------------------------
 * MPEG-2 CRC-32 (polynomial 0x04c11db7, MSB-first, init ~seed, no final XOR)
 * ------------------------------------------------------------------------- */
uint32_t dovi_rpu_crc32(const uint8_t *data, size_t len, uint32_t seed)
{
	uint32_t crc = ~seed;

	if (!data && len > 0)
		return 0;

	for (size_t i = 0; i < len; i++) {
		crc ^= (uint32_t)data[i] << 24;
		for (int bit = 0; bit < 8; bit++) {
			if (crc & 0x80000000u)
				crc = (crc << 1) ^ 0x04c11db7u;
			else
				crc <<= 1;
		}
	}
	return crc;
}

/* -------------------------------------------------------------------------
 * H.265 / HEVC emulation prevention (0x00 0x00 0x03) removal
 * ------------------------------------------------------------------------- */
int dovi_rpu_strip_emulation(const uint8_t *src, size_t src_len,
			     uint8_t *dst, size_t dst_cap)
{
	if (!src || !dst)
		return DOVI_RPU_ERR_ARGS;

	size_t out = 0;
	int zeros = 0;

	for (size_t i = 0; i < src_len; i++) {
		uint8_t b = src[i];
		if (zeros == 2 && b == 0x03u) {
			zeros = 0;
			continue;
		}
		if (out >= dst_cap)
			return DOVI_RPU_ERR_OVERFLOW;
		dst[out++] = b;
		if (b == 0x00u) {
			if (zeros < 2)
				zeros++;
		} else {
			zeros = 0;
		}
	}
	return (int)out;
}

/* -------------------------------------------------------------------------
 * Bounds-checked MSB-first bitstream reader
 * ------------------------------------------------------------------------- */
struct dovi_bs {
	const uint8_t *data;
	size_t bit_len;
	size_t bit_pos;
	bool   error;
};

static void bs_init(struct dovi_bs *bs, const uint8_t *data, size_t bit_len)
{
	bs->data = data;
	bs->bit_len = bit_len;
	bs->bit_pos = 0;
	bs->error = false;
}

static size_t bs_bits_left(const struct dovi_bs *bs)
{
	return (bs->bit_pos < bs->bit_len) ? (bs->bit_len - bs->bit_pos) : 0;
}

static uint32_t bs_read_u(struct dovi_bs *bs, unsigned int n)
{
	if (n == 0)
		return 0;
	if (n > 32 || bs->error || bs->bit_pos + n > bs->bit_len) {
		bs->error = true;
		return 0;
	}

	uint32_t val = 0;
	for (unsigned int i = 0; i < n; i++) {
		size_t byte_idx = bs->bit_pos >> 3;
		unsigned int bit_idx = 7u - (unsigned int)(bs->bit_pos & 7u);
		val = (val << 1) | ((bs->data[byte_idx] >> bit_idx) & 1u);
		bs->bit_pos++;
	}
	return val;
}

static bool bs_read_bool(struct dovi_bs *bs)
{
	return bs_read_u(bs, 1) != 0;
}

static uint32_t bs_read_ue(struct dovi_bs *bs)
{
	unsigned int leading_zeros = 0;

	while (!bs->error) {
		if (bs->bit_pos >= bs->bit_len) {
			bs->error = true;
			return 0;
		}
		if (bs_read_u(bs, 1) != 0)
			break;
		leading_zeros++;
		if (leading_zeros > 31) {
			bs->error = true;
			return 0;
		}
	}

	if (leading_zeros == 0)
		return 0;
	if (leading_zeros == 31) {
		/* Avoid 1u << 31 overflow when adding suffix */
		uint32_t suffix = bs_read_u(bs, 31);
		if (suffix > 0) {
			bs->error = true;
			return 0;
		}
		return 0x7fffffffu;
	}

	uint32_t suffix = bs_read_u(bs, leading_zeros);
	return ((1u << leading_zeros) - 1u) + suffix;
}

static int32_t bs_read_se(struct dovi_bs *bs)
{
	uint32_t code = bs_read_ue(bs);
	if (bs->error)
		return 0;
	if (code == 0)
		return 0;
	int32_t mag = (int32_t)((code + 1u) >> 1);
	return (code & 1u) ? mag : -mag;
}

static void bs_skip(struct dovi_bs *bs, size_t n)
{
	if (bs->error || bs->bit_pos + n > bs->bit_len) {
		bs->error = true;
		return;
	}
	bs->bit_pos += n;
}

static void bs_align_byte(struct dovi_bs *bs)
{
	size_t rem = bs->bit_pos & 7u;
	if (rem != 0)
		bs_skip(bs, 8u - rem);
}

/* -------------------------------------------------------------------------
 * Parser context management
 * ------------------------------------------------------------------------- */
void dovi_rpu_parser_init(struct dovi_rpu_parser *ctx)
{
	if (ctx)
		memset(ctx, 0, sizeof(*ctx));
}

void dovi_rpu_parser_reset(struct dovi_rpu_parser *ctx)
{
	if (ctx)
		memset(ctx, 0, sizeof(*ctx));
}

/* -------------------------------------------------------------------------
 * MEL detection (exact rule observed in detect_MEL)
 * ------------------------------------------------------------------------- */
bool dovi_rpu_detect_mel(const struct dovi_rpu_mapping *m)
{
	if (!m)
		return false;

	for (int c = 0; c < 3; c++) {
		if (m->nlq_offset[c] != 0 ||
		    m->vdr_in_max_int[c] != 1 ||
		    m->vdr_in_max[c] != 0 ||
		    m->linear_deadzone_slope_int[c] != 0 ||
		    m->linear_deadzone_slope[c] != 0 ||
		    m->linear_deadzone_threshold_int[c] != 0 ||
		    m->linear_deadzone_threshold[c] != 0) {
			return false;
		}
	}
	return true;
}

/* -------------------------------------------------------------------------
 * Big-endian helpers for DM serialization
 * ------------------------------------------------------------------------- */
static void put_be16(uint8_t *p, uint16_t v)
{
	p[0] = (uint8_t)(v >> 8);
	p[1] = (uint8_t)(v & 0xffu);
}

static void put_be32(uint8_t *p, uint32_t v)
{
	p[0] = (uint8_t)(v >> 24);
	p[1] = (uint8_t)((v >> 16) & 0xffu);
	p[2] = (uint8_t)((v >> 8) & 0xffu);
	p[3] = (uint8_t)(v & 0xffu);
}

/* -------------------------------------------------------------------------
 * Parse DM extension block list (CMv2.9 or CMv4.0)
 * ------------------------------------------------------------------------- */
static int parse_ext_blocks(struct dovi_bs *bs, struct dovi_dm_data *dm)
{
	uint32_t count = bs_read_ue(bs);
	if (bs->error)
		return DOVI_RPU_ERR_TRUNCATED;

	if (count > 0)
		bs_align_byte(bs);
	if (bs->error)
		return DOVI_RPU_ERR_TRUNCATED;

	for (uint32_t i = 0; i < count; i++) {
		uint32_t ext_len = bs_read_ue(bs);
		uint8_t ext_level = (uint8_t)bs_read_u(bs, 8);
		if (bs->error)
			return DOVI_RPU_ERR_TRUNCATED;

		if (ext_len > bs_bits_left(bs) / 8u)
			return DOVI_RPU_ERR_TRUNCATED;
		size_t ext_bits = (size_t)ext_len * 8u;

		size_t start_pos = bs->bit_pos;
		struct dovi_dm_ext_block blk;
		memset(&blk, 0, sizeof(blk));
		blk.level = ext_level;

		/*
		 * Decode structured extension blocks into big-endian byte
		 * payload matching dm_rpu_payload_2_byte_sequence.
		 */
		switch (ext_level) {
		case 1: /* L1: min/max/avg PQ (3 x 12-bit -> 3 x BE u16) */
			if (ext_len >= 5) {
				uint16_t min_pq = (uint16_t)bs_read_u(bs, 12);
				uint16_t max_pq = (uint16_t)bs_read_u(bs, 12);
				uint16_t avg_pq = (uint16_t)bs_read_u(bs, 12);
				put_be16(&blk.payload[0], min_pq);
				put_be16(&blk.payload[2], max_pq);
				put_be16(&blk.payload[4], avg_pq);
				blk.length = 6;
			}
			break;
		case 2: /* L2: target trim (7 x 12-bit -> 7 x BE u16) */
			if (ext_len >= 11) {
				for (int k = 0; k < 7; k++) {
					uint16_t v = (uint16_t)bs_read_u(bs, 12);
					put_be16(&blk.payload[k * 2], v);
				}
				blk.length = 14;
			}
			break;
		case 3: /* L3: L1 offset (3 x 12-bit -> 3 x BE u16) */
			if (ext_len >= 5) {
				for (int k = 0; k < 3; k++) {
					uint16_t v = (uint16_t)bs_read_u(bs, 12);
					put_be16(&blk.payload[k * 2], v);
				}
				blk.length = 6;
			}
			break;
		case 4: /* L4: anchor PQ & power (2 x 12-bit -> 2 x BE u16) */
			if (ext_len >= 3) {
				uint16_t a_pq = (uint16_t)bs_read_u(bs, 12);
				uint16_t a_pw = (uint16_t)bs_read_u(bs, 12);
				put_be16(&blk.payload[0], a_pq);
				put_be16(&blk.payload[2], a_pw);
				blk.length = 4;
			}
			break;
		case 5: /* L5: active area offsets (4 x 13-bit -> 4 x BE u16) */
			if (ext_len >= 7) {
				for (int k = 0; k < 4; k++) {
					uint16_t v = (uint16_t)bs_read_u(bs, 13);
					put_be16(&blk.payload[k * 2], v);
				}
				blk.length = 8;
			}
			break;
		case 6: /* L6: HDR10 static metadata (4 x 16-bit -> 4 x BE u16) */
			if (ext_len >= 8) {
				for (int k = 0; k < 4; k++) {
					uint16_t v = (uint16_t)bs_read_u(bs, 16);
					put_be16(&blk.payload[k * 2], v);
				}
				blk.length = 8;
			}
			break;
		case 8: /* L8: CMv4.0 target display trim (10/12/13/19/25 B -> 13/15/17/23/29 B) */
			if (ext_len >= 10) {
				blk.payload[0] = (uint8_t)bs_read_u(bs, 8); /* target_display_index */
				for (int k = 0; k < 6; k++) {
					uint16_t v = (uint16_t)bs_read_u(bs, 12);
					put_be16(&blk.payload[1 + k * 2], v);
				}
				blk.length = 13;
				if (ext_len >= 12) {
					put_be16(&blk.payload[13], (uint16_t)bs_read_u(bs, 12));
					blk.length = 15;
				}
				if (ext_len >= 13) {
					put_be16(&blk.payload[15], (uint16_t)bs_read_u(bs, 12));
					blk.length = 17;
				}
				if (ext_len >= 19) {
					for (int k = 0; k < 6; k++)
						blk.payload[17 + k] = (uint8_t)bs_read_u(bs, 8);
					blk.length = 23;
				}
				if (ext_len >= 25) {
					for (int k = 0; k < 6; k++)
						blk.payload[23 + k] = (uint8_t)bs_read_u(bs, 8);
					blk.length = 29;
				}
			}
			break;
		case 9: /* L9: source primary index (1 B) + optional 8 x u16 primaries (17 B) */
			if (ext_len >= 1) {
				blk.payload[0] = (uint8_t)bs_read_u(bs, 8);
				blk.length = 1;
				if (ext_len >= 17) {
					for (int k = 0; k < 8; k++) {
						uint16_t v = (uint16_t)bs_read_u(bs, 16);
						put_be16(&blk.payload[1 + k * 2], v);
					}
					blk.length = 17;
				}
			}
			break;
		case 11: /* L11: content type / white point (4 x u8) */
			if (ext_len >= 4) {
				for (int k = 0; k < 4; k++)
					blk.payload[k] = (uint8_t)bs_read_u(bs, 8);
				blk.length = 4;
			}
			break;
		case 254: /* L254: DMv4 mode / version (2 x u8) */
			if (ext_len >= 2) {
				blk.payload[0] = (uint8_t)bs_read_u(bs, 8);
				blk.payload[1] = (uint8_t)bs_read_u(bs, 8);
				blk.length = 2;
			}
			break;
		case 255: /* L255: DM run mode / debug (6 x u8) */
			if (ext_len >= 6) {
				for (int k = 0; k < 6; k++)
					blk.payload[k] = (uint8_t)bs_read_u(bs, 8);
				blk.length = 6;
			}
			break;
		default:
			/* Raw copy for L8, L9, L10 and future levels */
			if (ext_len <= DOVI_RPU_MAX_EXT_PAYLOAD) {
				for (uint32_t b = 0; b < ext_len; b++)
					blk.payload[b] = (uint8_t)bs_read_u(bs, 8);
				blk.length = ext_len;
			}
			break;
		}

		if (bs->error)
			return DOVI_RPU_ERR_TRUNCATED;

		/* Advance to exact end of ext_block_length bytes */
		size_t consumed = bs->bit_pos - start_pos;
		if (consumed > ext_bits)
			return DOVI_RPU_ERR_RANGE;
		bs_skip(bs, ext_bits - consumed);
		if (bs->error)
			return DOVI_RPU_ERR_TRUNCATED;

		if (blk.length > 0 && dm->num_ext_blocks < DOVI_RPU_MAX_EXT_BLOCKS)
			dm->ext_blocks[dm->num_ext_blocks++] = blk;
	}

	return DOVI_RPU_OK;
}

/* -------------------------------------------------------------------------
 * Main RPU parser
 * ------------------------------------------------------------------------- */
int dovi_rpu_parse(struct dovi_rpu_parser *ctx,
		   const uint8_t *buf, size_t len,
		   uint32_t options,
		   struct dovi_rpu_parsed *out)
{
	if (!buf || !out || len < 6)
		return DOVI_RPU_ERR_ARGS;

	memset(out, 0, sizeof(*out));

	/* 1. Strip optional Annex-B start code and HEVC UNSPEC62 header */
	size_t off = 0;
	if (len >= 4 && buf[0] == 0x00u && buf[1] == 0x00u &&
	    buf[2] == 0x00u && buf[3] == 0x01u) {
		off = 4;
	} else if (len >= 3 && buf[0] == 0x00u && buf[1] == 0x00u &&
		   buf[2] == 0x01u) {
		off = 3;
	}

	if (off + 2 < len && buf[off] == 0x7cu && buf[off + 1] == 0x01u)
		off += 2;

	if (off >= len || buf[off] != 0x19u)
		return DOVI_RPU_ERR_FRAMING;

	out->header.rpu_nal_prefix = buf[off];
	off++;

	/* 2. Remove H.265 00 00 03 emulation prevention bytes */
	uint8_t work[DOVI_RPU_MAX_WORK_BYTES];
	int stripped_len = dovi_rpu_strip_emulation(buf + off, len - off,
						    work, sizeof(work));
	if (stripped_len < 0)
		return stripped_len;

	/* 3. Trim trailing zero bytes and RBSP stop bit (0x80) */
	size_t wlen = (size_t)stripped_len;
	while (wlen > 0 && work[wlen - 1] == 0x00u)
		wlen--;
	if (wlen < 5)
		return DOVI_RPU_ERR_TRUNCATED;

	/* Standard RPU ends with 4-byte CRC32 followed by 0x80 RBSP stop byte */
	if (work[wlen - 1] != 0x80u)
		return DOVI_RPU_ERR_FRAMING;
	wlen--; /* drop RBSP stop byte */

	if (wlen < 5)
		return DOVI_RPU_ERR_TRUNCATED;

	/* 4. Extract and verify trailing 32-bit MPEG-2 CRC */
	size_t payload_bytes = wlen - 4u;
	uint32_t stored_crc = ((uint32_t)work[payload_bytes] << 24) |
			      ((uint32_t)work[payload_bytes + 1] << 16) |
			      ((uint32_t)work[payload_bytes + 2] << 8) |
			      ((uint32_t)work[payload_bytes + 3]);
	uint32_t computed_crc = dovi_rpu_crc32(work, payload_bytes, 0);

	out->crc32_stored = stored_crc;
	out->crc32_computed = computed_crc;
	out->crc32_valid = (stored_crc == computed_crc);

	if ((options & DOVI_RPU_OPT_VERIFY_CRC) && !out->crc32_valid)
		return DOVI_RPU_ERR_CRC;

	/* 5. Parse rpu_data_header */
	struct dovi_bs bs;
	bs_init(&bs, work, payload_bytes * 8u);

	struct dovi_rpu_header *hdr = &out->header;
	hdr->rpu_type = (uint8_t)bs_read_u(&bs, 6);
	hdr->rpu_format = (uint16_t)bs_read_u(&bs, 11);
	if (bs.error)
		return DOVI_RPU_ERR_TRUNCATED;
	if (hdr->rpu_type != 2)
		return DOVI_RPU_ERR_RANGE;

	hdr->vdr_rpu_profile = (uint8_t)bs_read_u(&bs, 4);
	hdr->vdr_rpu_level = (uint8_t)bs_read_u(&bs, 4);
	hdr->vdr_seq_info_present_flag = bs_read_bool(&bs);

	if (hdr->vdr_seq_info_present_flag) {
		hdr->chroma_resampling_explicit_filter_flag = bs_read_bool(&bs);
		hdr->coefficient_data_type = (uint8_t)bs_read_u(&bs, 2);
		if (hdr->coefficient_data_type == 0) {
			hdr->coefficient_log2_denom = bs_read_ue(&bs);
			if (hdr->coefficient_log2_denom > 23)
				return DOVI_RPU_ERR_RANGE;
		} else {
			/* Float coefficients not supported by hardware ABI */
			return DOVI_RPU_ERR_RANGE;
		}

		hdr->vdr_rpu_normalized_idc = (uint8_t)bs_read_u(&bs, 2);
		hdr->bl_video_full_range_flag = bs_read_bool(&bs);

		if ((hdr->rpu_format & 0x700u) == 0) {
			uint32_t bl_m8 = bs_read_ue(&bs);
			uint32_t el_m8 = bs_read_ue(&bs);
			uint32_t vdr_m8 = bs_read_ue(&bs);
			if (bl_m8 > 8 || el_m8 > 8 || vdr_m8 > 8)
				return DOVI_RPU_ERR_RANGE;
			hdr->bl_bit_depth_minus8 = (uint8_t)bl_m8;
			hdr->el_bit_depth_minus8 = (uint8_t)el_m8;
			hdr->vdr_bit_depth_minus8 = (uint8_t)vdr_m8;
			hdr->spatial_resampling_filter_flag = bs_read_bool(&bs);
			hdr->reserved_zero_3bits = (uint8_t)bs_read_u(&bs, 3);
			hdr->el_spatial_resampling_filter_flag = bs_read_bool(&bs);
			hdr->disable_residual_flag = bs_read_bool(&bs);
		}
	}

	hdr->vdr_dm_metadata_present_flag = bs_read_bool(&bs);
	hdr->use_prev_vdr_rpu_flag = bs_read_bool(&bs);
	if (bs.error)
		return DOVI_RPU_ERR_TRUNCATED;

	unsigned int bl_bits = (unsigned int)hdr->bl_bit_depth_minus8 + 8u;
	unsigned int el_bits = (unsigned int)hdr->el_bit_depth_minus8 + 8u;
	unsigned int coef_bits = hdr->coefficient_log2_denom;

	/* 6. Parse or restore rpu_data_mapping + rpu_data_nlq */
	if (hdr->use_prev_vdr_rpu_flag) {
		hdr->prev_vdr_rpu_id = bs_read_ue(&bs);
		if (bs.error)
			return DOVI_RPU_ERR_TRUNCATED;
		if (!ctx || hdr->prev_vdr_rpu_id >= DOVI_RPU_MAX_CACHE_SLOTS ||
		    !ctx->slot_valid[hdr->prev_vdr_rpu_id])
			return DOVI_RPU_ERR_NO_PREV;

		out->mapping = ctx->slot_mapping[hdr->prev_vdr_rpu_id];
		out->has_mapping = true;
	} else {
		struct dovi_rpu_mapping *m = &out->mapping;
		m->vdr_rpu_id = bs_read_ue(&bs);
		m->mapping_color_space = bs_read_ue(&bs);
		m->mapping_chroma_format_idc = bs_read_ue(&bs);
		if (bs.error)
			return DOVI_RPU_ERR_TRUNCATED;

		for (int cmp = 0; cmp < 3; cmp++) {
			uint32_t np_m2 = bs_read_ue(&bs);
			if (bs.error)
				return DOVI_RPU_ERR_TRUNCATED;
			uint32_t np = np_m2 + 2u;
			if (np > DOVI_RPU_MAX_PIVOTS)
				return DOVI_RPU_ERR_RANGE;
			m->num_pivots[cmp] = np;

			uint32_t acc = 0;
			for (uint32_t p = 0; p < np; p++) {
				uint32_t delta = bs_read_u(&bs, bl_bits);
				if (bs.error)
					return DOVI_RPU_ERR_TRUNCATED;
				acc += delta;
				m->pred_pivot_value[cmp][p] = acc;
			}
		}

		if ((hdr->rpu_format & 0x700u) == 0 && !hdr->disable_residual_flag) {
			m->nlq_method_idc = bs_read_u(&bs, 3);
			m->nlq_num_pivots = 2;
			uint32_t p0 = bs_read_u(&bs, bl_bits);
			uint32_t p1 = bs_read_u(&bs, bl_bits);
			m->nlq_pred_pivot_value[0] = p0;
			m->nlq_pred_pivot_value[1] = p0 + p1;
		}

		uint32_t num_x_part = bs_read_ue(&bs) + 1u;
		uint32_t num_y_part = bs_read_ue(&bs) + 1u;
		if (bs.error)
			return DOVI_RPU_ERR_TRUNCATED;
		if (num_x_part > 1 || num_y_part > 1)
			(void)bs_read_u(&bs, 1); /* overlapped_prediction_method */

		/* rpu_data_mapping_param (single partition supported cleanly) */
		if (num_x_part != 1 || num_y_part != 1)
			return DOVI_RPU_ERR_RANGE;

		for (int cmp = 0; cmp < 3; cmp++) {
			uint32_t pieces = m->num_pivots[cmp] - 1u;
			for (uint32_t pi = 0; pi < pieces; pi++) {
				uint32_t midc = bs_read_ue(&bs);
				if (bs.error)
					return DOVI_RPU_ERR_TRUNCATED;
				if (pi == 0)
					m->mapping_idc[cmp] = midc;

				if (midc == 0) { /* Polynomial */
					uint32_t order_m1 = bs_read_ue(&bs);
					if (bs.error)
						return DOVI_RPU_ERR_TRUNCATED;
					uint32_t order = order_m1 + 1u;
					if (order > DOVI_RPU_MAX_POLY_ORDER)
						return DOVI_RPU_ERR_RANGE;
					m->poly_order[cmp][pi] = order;

					bool linear_interp = false;
					if (order == 1)
						linear_interp = bs_read_bool(&bs);

					if (linear_interp) {
						/*
						 * Linear interpolation piece: read
						 * coefficient_log2_denom_length diff?
						 * Standard RPU uses direct poly coefs
						 * when linear_interp_flag == 0.
						 */
						int32_t c0i = bs_read_se(&bs);
						uint32_t c0f = bs_read_u(&bs, coef_bits);
						int32_t c1i = bs_read_se(&bs);
						uint32_t c1f = bs_read_u(&bs, coef_bits);
						m->poly_coef_int[cmp][pi][0] = c0i;
						m->poly_coef[cmp][pi][0] = c0f;
						m->poly_coef_int[cmp][pi][1] = c1i;
						m->poly_coef[cmp][pi][1] = c1f;
					} else {
						for (uint32_t k = 0; k <= order; k++) {
							m->poly_coef_int[cmp][pi][k] = bs_read_se(&bs);
							m->poly_coef[cmp][pi][k] = bs_read_u(&bs, coef_bits);
						}
					}
				} else if (midc == 1) { /* MMR (U/V only) */
					if (cmp == 0)
						return DOVI_RPU_ERR_RANGE;
					uint32_t mmr_ord = bs_read_u(&bs, 2) + 1u;
					if (mmr_ord > 3)
						return DOVI_RPU_ERR_RANGE;
					m->mmr_order[cmp - 1] = mmr_ord;
					m->mmr_coef_int[cmp - 1][0] = bs_read_se(&bs);
					m->mmr_coef[cmp - 1][0] = bs_read_u(&bs, coef_bits);
					uint32_t idx = 1;
					for (uint32_t ord = 1; ord <= mmr_ord; ord++) {
						for (uint32_t j = 0; j < 7; j++) {
							m->mmr_coef_int[cmp - 1][idx] = bs_read_se(&bs);
							m->mmr_coef[cmp - 1][idx] = bs_read_u(&bs, coef_bits);
							idx++;
						}
					}
				} else {
					return DOVI_RPU_ERR_RANGE;
				}
				if (bs.error)
					return DOVI_RPU_ERR_TRUNCATED;
			}
		}

		/* rpu_data_nlq_param */
		if (!hdr->disable_residual_flag) {
			for (int cmp = 0; cmp < 3; cmp++) {
				m->nlq_offset[cmp] = bs_read_u(&bs, el_bits);
				m->vdr_in_max_int[cmp] = bs_read_se(&bs);
				m->vdr_in_max[cmp] = bs_read_u(&bs, coef_bits);
				if (m->nlq_method_idc == 0) {
					m->linear_deadzone_slope_int[cmp] = bs_read_se(&bs);
					m->linear_deadzone_slope[cmp] = bs_read_u(&bs, coef_bits);
					m->linear_deadzone_threshold_int[cmp] = bs_read_se(&bs);
					m->linear_deadzone_threshold[cmp] = bs_read_u(&bs, coef_bits);
				}
				if (bs.error)
					return DOVI_RPU_ERR_TRUNCATED;
			}
		}

		out->has_mapping = true;

		if (ctx && m->vdr_rpu_id < DOVI_RPU_MAX_CACHE_SLOTS) {
			ctx->slot_mapping[m->vdr_rpu_id] = *m;
			ctx->slot_valid[m->vdr_rpu_id] = true;
		}
	}

	/* 7. MEL auto-detection (mirrors detect_MEL in rpu_decoder_process_buffer) */
	if (!hdr->disable_residual_flag && out->has_mapping &&
	    dovi_rpu_detect_mel(&out->mapping)) {
		out->mel_detected = true;
		if (options & DOVI_RPU_OPT_DETECT_MEL)
			hdr->disable_residual_flag = true;
	}

	/* 8. Parse vdr_dm_data_payload */
	if (hdr->vdr_dm_metadata_present_flag) {
		struct dovi_dm_data *dm = &out->dm;

		dm->affected_dm_metadata_id = bs_read_ue(&bs);
		dm->current_dm_metadata_id = bs_read_ue(&bs);
		dm->scene_refresh_flag = bs_read_ue(&bs);

		for (int i = 0; i < 9; i++)
			dm->ycc_to_rgb_coef[i] = (int16_t)bs_read_u(&bs, 16);
		for (int i = 0; i < 3; i++)
			dm->ycc_to_rgb_offset[i] = bs_read_u(&bs, 32);
		for (int i = 0; i < 9; i++)
			dm->rgb_to_lms_coef[i] = (int16_t)bs_read_u(&bs, 16);

		dm->signal_eotf = (uint16_t)bs_read_u(&bs, 16);
		dm->signal_eotf_param0 = (uint16_t)bs_read_u(&bs, 16);
		dm->signal_eotf_param1 = (uint16_t)bs_read_u(&bs, 16);
		dm->signal_eotf_param2 = bs_read_u(&bs, 32);

		dm->signal_bit_depth = (uint8_t)bs_read_u(&bs, 5);
		dm->signal_color_space = (uint8_t)bs_read_u(&bs, 2);
		dm->signal_chroma_format = (uint8_t)bs_read_u(&bs, 2);
		dm->signal_full_range_flag = (uint8_t)bs_read_u(&bs, 2);

		dm->source_min_pq = (uint16_t)bs_read_u(&bs, 12);
		dm->source_max_pq = (uint16_t)bs_read_u(&bs, 12);
		dm->source_diagonal = (uint16_t)bs_read_u(&bs, 10);

		if (bs.error)
			return DOVI_RPU_ERR_TRUNCATED;

		/* CMv2.9 extension blocks */
		int rc = parse_ext_blocks(&bs, dm);
		if (rc != DOVI_RPU_OK)
			return rc;

		/*
		 * Optional CMv4.0 extension blocks: num_ext_blocks follows
		 * immediately after CMv2.9 without prior byte alignment
		 * (alignment happens inside parse_ext_blocks after num_ext_blocks).
		 * Only parse if at least 8 bits remain and not all-zero padding.
		 */
		if (bs_bits_left(&bs) >= 8) {
			bool has_nonzero = false;
			for (size_t p = bs.bit_pos; p < bs.bit_len; p++) {
				if ((bs.data[p >> 3] >> (7u - (unsigned int)(p & 7u))) & 1u) {
					has_nonzero = true;
					break;
				}
			}
			if (has_nonzero) {
				rc = parse_ext_blocks(&bs, dm);
				if (rc != DOVI_RPU_OK)
					return rc;
			}
		}

		out->has_dm = true;
	}

	return DOVI_RPU_OK;
}

/* -------------------------------------------------------------------------
 * Serialize parsed RPU to exact 1,800-byte composer config ABI struct
 * (matches comp_rpu_2_main_cfg at 0x2010c)
 * ------------------------------------------------------------------------- */
int dovi_rpu_to_comp_cfg(const struct dovi_rpu_parsed *rpu,
			 struct dovi_rpu_ext_config_fixpt_main *cfg)
{
	if (!rpu || !cfg || !rpu->has_mapping)
		return DOVI_RPU_ERR_ARGS;

	memset(cfg, 0, sizeof(*cfg));

	const struct dovi_rpu_header *hdr = &rpu->header;
	const struct dovi_rpu_mapping *m = &rpu->mapping;

	cfg->rpu_vdr_bit_depth = (uint32_t)hdr->vdr_bit_depth_minus8 + 8u;
	cfg->rpu_bl_bit_depth = (uint32_t)hdr->bl_bit_depth_minus8 + 8u;
	cfg->rpu_el_bit_depth = (uint32_t)hdr->el_bit_depth_minus8 + 8u;
	cfg->coefficient_log2_denom = hdr->coefficient_log2_denom;

	for (int cmp = 0; cmp < 3; cmp++) {
		uint32_t np = m->num_pivots[cmp];
		if (m->mapping_idc[cmp] == 0 && np <= 1)
			np = 2;
		if (np > DOVI_RPU_MAX_PIVOTS)
			return DOVI_RPU_ERR_RANGE;

		cfg->num_pivots[cmp] = np;
		cfg->mapping_idc[cmp] = m->mapping_idc[cmp];

		for (uint32_t p = 0; p < np; p++)
			cfg->pivot_value[cmp][p] = m->pred_pivot_value[cmp][p];

		if (m->mapping_idc[cmp] == 0) {
			uint32_t pieces = (np > 0) ? (np - 1u) : 0u;
			for (uint32_t pi = 0; pi < pieces && pi < DOVI_RPU_MAX_POLY_PIECES; pi++) {
				cfg->poly_order[cmp][pi] = m->poly_order[cmp][pi];
				for (int k = 0; k < 3; k++) {
					cfg->poly_coef_int[cmp][pi][k] = m->poly_coef_int[cmp][pi][k];
					cfg->poly_coef[cmp][pi][k] = m->poly_coef[cmp][pi][k];
				}
			}
		} else if (m->mapping_idc[cmp] == 1 && cmp > 0) {
			int uv = cmp - 1;
			cfg->mmr_order[uv] = m->mmr_order[uv];
			for (int k = 0; k < DOVI_RPU_MAX_MMR_COEFFS; k++) {
				cfg->mmr_coef_int[uv][k] = m->mmr_coef_int[uv][k];
				cfg->mmr_coef[uv][k] = m->mmr_coef[uv][k];
			}
		}
	}

	cfg->nlq_method_idc = (uint8_t)m->nlq_method_idc;
	cfg->disable_residual_flag = hdr->disable_residual_flag ? 1u : 0u;
	cfg->el_spatial_resampling_filter_flag = hdr->el_spatial_resampling_filter_flag ? 1u : 0u;
	cfg->bl_video_full_range_flag = hdr->bl_video_full_range_flag ? 1u : 0u;

	if (!hdr->disable_residual_flag) {
		for (int cmp = 0; cmp < 3; cmp++) {
			cfg->nlq_offset[cmp] = m->nlq_offset[cmp];
			/* Exact order in ABI: [0]=slope, [1]=vdr_in_max, [2]=threshold */
			cfg->nlq_coeff_int[cmp][0] = m->linear_deadzone_slope_int[cmp];
			cfg->nlq_coeff[cmp][0]     = m->linear_deadzone_slope[cmp];
			cfg->nlq_coeff_int[cmp][1] = m->vdr_in_max_int[cmp];
			cfg->nlq_coeff[cmp][1]     = m->vdr_in_max[cmp];
			cfg->nlq_coeff_int[cmp][2] = m->linear_deadzone_threshold_int[cmp];
			cfg->nlq_coeff[cmp][2]     = m->linear_deadzone_threshold[cmp];
		}
	}

	cfg->spatial_resampling_filter_flag = hdr->spatial_resampling_filter_flag ? 1u : 0u;
	cfg->spatial_resampling_explicit_filter_flag =
		hdr->chroma_resampling_explicit_filter_flag ? 1u : 0u;

	return DOVI_RPU_OK;
}

/* -------------------------------------------------------------------------
 * Serialize DM payload to exact 71-byte big-endian fixed header + TLV blocks
 * (matches dm_rpu_payload_2_byte_sequence at 0x1db64)
 * ------------------------------------------------------------------------- */
int dovi_rpu_to_dm_bytes(const struct dovi_dm_data *dm,
			 uint8_t *out, size_t out_cap)
{
	if (!dm || !out)
		return DOVI_RPU_ERR_ARGS;
	if (out_cap < 71u)
		return DOVI_RPU_ERR_OVERFLOW;

	size_t pos = 0;
	out[pos++] = (uint8_t)(((dm->affected_dm_metadata_id & 0x0fu) << 4) |
			       (dm->current_dm_metadata_id & 0x0fu));
	out[pos++] = (uint8_t)(dm->scene_refresh_flag & 0xffu);

	for (int i = 0; i < 9; i++) {
		put_be16(&out[pos], (uint16_t)dm->ycc_to_rgb_coef[i]);
		pos += 2;
	}
	for (int i = 0; i < 3; i++) {
		put_be32(&out[pos], dm->ycc_to_rgb_offset[i]);
		pos += 4;
	}
	for (int i = 0; i < 9; i++) {
		put_be16(&out[pos], (uint16_t)dm->rgb_to_lms_coef[i]);
		pos += 2;
	}

	put_be16(&out[pos], dm->signal_eotf);        pos += 2;
	put_be16(&out[pos], dm->signal_eotf_param0); pos += 2;
	put_be16(&out[pos], dm->signal_eotf_param1); pos += 2;
	put_be32(&out[pos], dm->signal_eotf_param2); pos += 4;

	out[pos++] = dm->signal_bit_depth;
	out[pos++] = dm->signal_color_space;
	out[pos++] = dm->signal_chroma_format;
	out[pos++] = dm->signal_full_range_flag;

	put_be16(&out[pos], dm->source_min_pq);   pos += 2;
	put_be16(&out[pos], dm->source_max_pq);   pos += 2;
	put_be16(&out[pos], dm->source_diagonal); pos += 2;

	uint32_t nblk = dm->num_ext_blocks;
	if (nblk > DOVI_RPU_MAX_EXT_BLOCKS)
		nblk = DOVI_RPU_MAX_EXT_BLOCKS;
	out[pos++] = (uint8_t)(nblk & 0xffu); /* pos == 71 */

	for (uint32_t i = 0; i < nblk; i++) {
		const struct dovi_dm_ext_block *blk = &dm->ext_blocks[i];
		if (blk->length > DOVI_RPU_MAX_EXT_PAYLOAD)
			return DOVI_RPU_ERR_RANGE;
		if (pos + 5u + blk->length > out_cap)
			return DOVI_RPU_ERR_OVERFLOW;

		put_be32(&out[pos], blk->length);
		pos += 4;
		out[pos++] = blk->level;
		if (blk->length > 0) {
			memcpy(&out[pos], blk->payload, blk->length);
			pos += blk->length;
		}
	}

	return (int)pos;
}
