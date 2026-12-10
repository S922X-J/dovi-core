/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
/*
 * Clean-room Dolby Vision RPU parser and metadata serializer API.
 */

#ifndef DOVI_RPU_H
#define DOVI_RPU_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "dovi_abi.h"

#ifdef __cplusplus
extern "C" {
#endif

#define DOVI_RPU_MAX_PIVOTS          9
#define DOVI_RPU_MAX_POLY_PIECES     8
#define DOVI_RPU_MAX_POLY_ORDER      2
#define DOVI_RPU_MAX_MMR_COEFFS      22
#define DOVI_RPU_MAX_EXT_BLOCKS      64
#define DOVI_RPU_MAX_EXT_PAYLOAD     64
#define DOVI_RPU_MAX_CACHE_SLOTS     16

/* Error codes returned by parser functions */
enum dovi_rpu_status {
	DOVI_RPU_OK            = 0,
	DOVI_RPU_ERR_ARGS      = -1,
	DOVI_RPU_ERR_FRAMING   = -2,
	DOVI_RPU_ERR_TRUNCATED = -3,
	DOVI_RPU_ERR_RANGE     = -4,
	DOVI_RPU_ERR_CRC       = -5,
	DOVI_RPU_ERR_NO_PREV   = -6,
	DOVI_RPU_ERR_OVERFLOW  = -7,
};

/* Parse option flags */
#define DOVI_RPU_OPT_VERIFY_CRC  (1u << 0)
#define DOVI_RPU_OPT_DETECT_MEL  (1u << 1)

struct dovi_rpu_header {
	uint8_t  rpu_nal_prefix;
	uint8_t  rpu_type;
	uint16_t rpu_format;
	uint8_t  vdr_rpu_profile;
	uint8_t  vdr_rpu_level;
	bool     vdr_seq_info_present_flag;
	bool     chroma_resampling_explicit_filter_flag;
	uint8_t  coefficient_data_type;
	uint32_t coefficient_log2_denom;
	uint8_t  vdr_rpu_normalized_idc;
	bool     bl_video_full_range_flag;
	uint8_t  bl_bit_depth_minus8;
	uint8_t  el_bit_depth_minus8;
	uint8_t  vdr_bit_depth_minus8;
	bool     spatial_resampling_filter_flag;
	uint8_t  reserved_zero_3bits;
	bool     el_spatial_resampling_filter_flag;
	bool     disable_residual_flag;
	bool     vdr_dm_metadata_present_flag;
	bool     use_prev_vdr_rpu_flag;
	uint32_t prev_vdr_rpu_id;
};

struct dovi_rpu_mapping {
	uint32_t vdr_rpu_id;
	uint32_t mapping_color_space;
	uint32_t mapping_chroma_format_idc;
	uint32_t num_pivots[3];
	uint32_t pred_pivot_value[3][DOVI_RPU_MAX_PIVOTS];
	uint32_t mapping_idc[3];
	uint32_t poly_order[3][DOVI_RPU_MAX_POLY_PIECES];
	int32_t  poly_coef_int[3][DOVI_RPU_MAX_POLY_PIECES][3];
	uint32_t poly_coef[3][DOVI_RPU_MAX_POLY_PIECES][3];
	uint32_t mmr_order[2];
	int32_t  mmr_coef_int[2][DOVI_RPU_MAX_MMR_COEFFS];
	uint32_t mmr_coef[2][DOVI_RPU_MAX_MMR_COEFFS];
	uint32_t nlq_method_idc;
	uint32_t nlq_num_pivots;
	uint32_t nlq_pred_pivot_value[2];
	uint32_t nlq_offset[3];
	int32_t  vdr_in_max_int[3];
	uint32_t vdr_in_max[3];
	int32_t  linear_deadzone_slope_int[3];
	uint32_t linear_deadzone_slope[3];
	int32_t  linear_deadzone_threshold_int[3];
	uint32_t linear_deadzone_threshold[3];
};

struct dovi_dm_ext_block {
	uint32_t length;
	uint8_t  level;
	uint8_t  payload[DOVI_RPU_MAX_EXT_PAYLOAD];
};

struct dovi_dm_data {
	uint32_t affected_dm_metadata_id;
	uint32_t current_dm_metadata_id;
	uint32_t scene_refresh_flag;
	int16_t  ycc_to_rgb_coef[9];
	uint32_t ycc_to_rgb_offset[3];
	int16_t  rgb_to_lms_coef[9];
	uint16_t signal_eotf;
	uint16_t signal_eotf_param0;
	uint16_t signal_eotf_param1;
	uint32_t signal_eotf_param2;
	uint8_t  signal_bit_depth;
	uint8_t  signal_color_space;
	uint8_t  signal_chroma_format;
	uint8_t  signal_full_range_flag;
	uint16_t source_min_pq;
	uint16_t source_max_pq;
	uint16_t source_diagonal;
	uint32_t num_ext_blocks;
	struct dovi_dm_ext_block ext_blocks[DOVI_RPU_MAX_EXT_BLOCKS];
};

struct dovi_rpu_parsed {
	struct dovi_rpu_header  header;
	struct dovi_rpu_mapping mapping;
	struct dovi_dm_data     dm;
	bool     has_mapping;
	bool     has_dm;
	bool     mel_detected;
	uint32_t crc32_stored;
	uint32_t crc32_computed;
	bool     crc32_valid;
};

/* Stateful parser context (caches previous RPU mapping slots for use_prev_vdr_rpu_flag) */
struct dovi_rpu_parser {
	bool                    slot_valid[DOVI_RPU_MAX_CACHE_SLOTS];
	struct dovi_rpu_mapping slot_mapping[DOVI_RPU_MAX_CACHE_SLOTS];
};

void dovi_rpu_parser_init(struct dovi_rpu_parser *ctx);
void dovi_rpu_parser_reset(struct dovi_rpu_parser *ctx);

/* Standard MPEG-2 CRC-32 (poly 0x04c11db7, MSB-first, init ~seed, no final XOR) */
uint32_t dovi_rpu_crc32(const uint8_t *data, size_t len, uint32_t seed);

/* Remove H.265 emulation prevention 0x00 0x00 0x03 bytes; returns decoded length or <0 */
int dovi_rpu_strip_emulation(const uint8_t *src, size_t src_len,
			     uint8_t *dst, size_t dst_cap);

/*
 * Parse a Dolby Vision RPU packet.
 * Accepts:
 *   - Annex-B HEVC UNSPEC62 NAL: 00 00 00 01 7c 01 19 ...
 *   - Amlogic 5-byte framed:     00 00 00 01 19 ...
 *   - Bare RPU starting with:    19 ... (or 7c 01 19 ...)
 * `ctx` may be NULL if use_prev_vdr_rpu_flag caching is not needed.
 */
int dovi_rpu_parse(struct dovi_rpu_parser *ctx,
		   const uint8_t *buf, size_t len,
		   uint32_t options,
		   struct dovi_rpu_parsed *out);

/* Detect MEL (trivial NLQ residual); returns true if MEL */
bool dovi_rpu_detect_mel(const struct dovi_rpu_mapping *m);

/* Convert parsed RPU into the exact 1,800-byte composer config ABI struct */
int dovi_rpu_to_comp_cfg(const struct dovi_rpu_parsed *rpu,
			 struct dovi_rpu_ext_config_fixpt_main *cfg);

/*
 * Serialize DM payload into the exact 71-byte big-endian fixed header plus
 * big-endian TLV extension blocks expected by the control path and Core 3.
 * Returns number of bytes written, or negative dovi_rpu_status on error.
 */
int dovi_rpu_to_dm_bytes(const struct dovi_dm_data *dm,
			 uint8_t *out, size_t out_cap);

#ifdef __cplusplus
}
#endif

#endif /* DOVI_RPU_H */
