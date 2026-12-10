/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
/*
 * Clean-room Dolby Vision hardware register and metadata ABI definitions
 * targeting Amlogic G12B / S922X-J (Core 1 / Core 2 / Core 3).
 *
 * Register layouts match the public Amlogic GPL dolby_vision.h / amdv.h
 * definitions and directly observed binary ABI sizes.
 */

#ifndef DOVI_ABI_H
#define DOVI_ABI_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Signal format identifiers (matches Amlogic enum signal_format_enum) */
enum dovi_signal_format {
	DOVI_FORMAT_INVALID   = -1,
	DOVI_FORMAT_DOVI      = 0,
	DOVI_FORMAT_HDR10     = 1,
	DOVI_FORMAT_SDR       = 2,
	DOVI_FORMAT_DOVI_LL   = 3,
	DOVI_FORMAT_HLG       = 4,
	DOVI_FORMAT_HDR10PLUS = 5,
	DOVI_FORMAT_SDR_2020  = 6,
	DOVI_FORMAT_SDR10     = 8,
};

/* Core 3 hardware output operating modes (CORE3_REG_START + 1) */
enum dovi_core3_op_mode {
	DOVI_CORE3_MODE_IPT_12B_444     = 0, /* IPT 12-bit 4:4:4 bypass */
	DOVI_CORE3_MODE_IPT_TUNNEL_RGB8 = 1, /* IPT 12-bit tunneled over RGB 8-bit */
	DOVI_CORE3_MODE_HDR10_RGB10     = 2, /* HDR10 RGB 10-bit PQ */
	DOVI_CORE3_MODE_SDR_RGB10       = 3, /* Deep color SDR RGB 10-bit */
	DOVI_CORE3_MODE_SDR_RGB8        = 4, /* SDR RGB 8-bit */
	DOVI_CORE3_MODE_YCC_TUNNEL_RGB8 = 5, /* YCC 12-bit tunneled over RGB 8-bit */
};

enum dovi_color_space {
	DOVI_CS_YUV = 0,
	DOVI_CS_RGB = 1,
	DOVI_CS_IPT = 2,
};

enum dovi_signal_range {
	DOVI_RANGE_SMPTE = 0,
	DOVI_RANGE_FULL  = 1,
	DOVI_RANGE_SDI   = 2,
};

enum dovi_ctrl_data_type {
	DOVI_CTRL_INVALID = -1,
	DOVI_CTRL_VSIF    = 0,
	DOVI_CTRL_VSEM    = 1,
};

/*
 * Exact 1,800-byte (0x708) fixed-point composer configuration emitted by the
 * RPU parser and consumed by composer register packing.
 */
struct dovi_rpu_ext_config_fixpt_main {
	uint32_t rpu_vdr_bit_depth;                      /* 0x000 */
	uint32_t rpu_bl_bit_depth;                       /* 0x004 */
	uint32_t rpu_el_bit_depth;                       /* 0x008 */
	uint32_t coefficient_log2_denom;                 /* 0x00c */
	uint32_t num_pivots[3];                          /* 0x010 */
	uint32_t pivot_value[3][9];                      /* 0x01c */
	uint32_t mapping_idc[3];                         /* 0x088 */
	uint32_t poly_order[3][8];                       /* 0x094 */
	int32_t  poly_coef_int[3][8][3];                 /* 0x0f4 */
	uint32_t poly_coef[3][8][3];                     /* 0x214 */
	uint32_t mmr_order[2];                           /* 0x334 */
	int32_t  mmr_coef_int[2][22];                    /* 0x33c */
	uint32_t mmr_coef[2][22];                        /* 0x3ec */
	uint8_t  nlq_method_idc;                         /* 0x49c */
	uint8_t  disable_residual_flag;                  /* 0x49d */
	uint8_t  el_spatial_resampling_filter_flag;      /* 0x49e */
	uint8_t  bl_video_full_range_flag;               /* 0x49f */
	uint32_t nlq_offset[3];                          /* 0x4a0 */
	/* Per component: [0]=slope, [1]=vdr_in_max, [2]=threshold */
	int32_t  nlq_coeff_int[3][3];                    /* 0x4ac */
	uint32_t nlq_coeff[3][3];                        /* 0x4d0 */
	uint32_t spatial_resampling_filter_flag;         /* 0x4f4 */
	uint32_t spatial_resampling_explicit_filter_flag;/* 0x4f8 */
	uint32_t spatial_filter_reserved;                /* 0x4fc */
	uint32_t spatial_filter_mode[8];                 /* 0x500 */
	uint32_t spatial_filter_extra[2];                /* 0x520 */
	int32_t  spatial_filter_coeff[120];              /* 0x528 */
};

/* Core 1 Composer hardware registers (692 bytes / 0x2b4, 173 u32s) */
struct dovi_composer_reg_ipcore {
	uint32_t composer_mode;
	uint32_t vdr_resolution;
	uint32_t bit_depth;
	uint32_t coefficient_log2_denominator;
	uint32_t bl_num_pivots_y;
	uint32_t bl_pivot[5];
	uint32_t bl_order;
	uint32_t bl_coefficient_y[8][3];
	uint32_t el_nlq_offset_y;
	uint32_t el_coefficient_y[3];
	uint32_t mapping_idc_u;
	uint32_t bl_num_pivots_u;
	uint32_t bl_pivot_u[3];
	uint32_t bl_order_u;
	uint32_t bl_coefficient_u[4][3];
	uint32_t mmr_coefficient_u[22][2];
	uint32_t mmr_order_u;
	uint32_t el_nlq_offset_u;
	uint32_t el_coefficient_u[3];
	uint32_t mapping_idc_v;
	uint32_t bl_num_pivots_v;
	uint32_t bl_pivot_v[3];
	uint32_t bl_order_v;
	uint32_t bl_coefficient_v[4][3];
	uint32_t mmr_coefficient_v[22][2];
	uint32_t mmr_order_v;
	uint32_t el_nlq_off_v;
	uint32_t el_coefficient_v[3];
};

/* Core 1 DM registers (108 bytes / 0x6c, 27 u32s) */
struct dovi_dm_reg_ipcore1 {
	uint32_t s_range;
	uint32_t s_range_inverse;
	uint32_t frame_fmt1;
	uint32_t frame_fmt2;
	uint32_t frame_pixel_def;
	uint32_t y2rgb_coeff1;
	uint32_t y2rgb_coeff2;
	uint32_t y2rgb_coeff3;
	uint32_t y2rgb_coeff4;
	uint32_t y2rgb_coeff5;
	uint32_t y2rgb_off1;
	uint32_t y2rgb_off2;
	uint32_t y2rgb_off3;
	uint32_t eotf;
	uint32_t a2b_coeff1;
	uint32_t a2b_coeff2;
	uint32_t a2b_coeff3;
	uint32_t a2b_coeff4;
	uint32_t a2b_coeff5;
	uint32_t c2d_coeff1;
	uint32_t c2d_coeff2;
	uint32_t c2d_coeff3;
	uint32_t c2d_coeff4;
	uint32_t c2d_coeff5;
	uint32_t c2d_off;
	uint32_t active_left_top;
	uint32_t active_bottom_right;
};

/* Core 2 (OSD/Graphics) DM registers (96 bytes / 0x60, 24 u32s) */
struct dovi_dm_reg_ipcore2 {
	uint32_t s_range;
	uint32_t s_range_inverse;
	uint32_t y2rgb_coeff1;
	uint32_t y2rgb_coeff2;
	uint32_t y2rgb_coeff3;
	uint32_t y2rgb_coeff4;
	uint32_t y2rgb_coeff5;
	uint32_t y2rgb_off1;
	uint32_t y2rgb_off2;
	uint32_t y2rgb_off3;
	uint32_t frame_fmt;
	uint32_t eotf;
	uint32_t a2b_coeff1;
	uint32_t a2b_coeff2;
	uint32_t a2b_coeff3;
	uint32_t a2b_coeff4;
	uint32_t a2b_coeff5;
	uint32_t c2d_coeff1;
	uint32_t c2d_coeff2;
	uint32_t c2d_coeff3;
	uint32_t c2d_coeff4;
	uint32_t c2d_coeff5;
	uint32_t c2d_off;
	uint32_t vdr_res;
};

/* Core 3 Output DM registers (104 bytes / 0x68, 26 u32s) */
struct dovi_dm_reg_ipcore3 {
	uint32_t d2c_coeff1;
	uint32_t d2c_coeff2;
	uint32_t d2c_coeff3;
	uint32_t d2c_coeff4;
	uint32_t d2c_coeff5;
	uint32_t b2a_coeff1;
	uint32_t b2a_coeff2;
	uint32_t b2a_coeff3;
	uint32_t b2a_coeff4;
	uint32_t b2a_coeff5;
	uint32_t eotf_param1;
	uint32_t eotf_param2;
	uint32_t ipt_scale;
	uint32_t ipt_off1;
	uint32_t ipt_off2;
	uint32_t ipt_off3;
	uint32_t output_range1;
	uint32_t output_range2;
	uint32_t rgb2yuv_coeff_reg1;
	uint32_t rgb2yuv_coeff_reg2;
	uint32_t rgb2yuv_coeff_reg3;
	uint32_t rgb2yuv_coeff_reg4;
	uint32_t rgb2yuv_coeff_reg5;
	uint32_t rgb2yuv_off0;
	uint32_t rgb2yuv_off1;
	uint32_t rgb2yuv_off2;
};

/* DM LUTs for Core 1 and Core 2 (5,120 bytes / 0x1400) */
struct dovi_dm_lut_ipcore {
	uint32_t tm_lut_i[256];
	uint32_t tm_lut_s[256];
	uint32_t sm_lut_i[256];
	uint32_t sm_lut_s[256];
	uint32_t g_2_l[256];
};

/* Core 3 HDMI metadata words (2,052 bytes / 0x804) */
struct dovi_md_reg_ipcore3 {
	uint32_t raw_metadata[512];
	uint32_t size;
};

/* CTA-861.3 Dynamic Range and Mastering InfoFrame (29 bytes) */
struct dovi_hdr10_infoframe {
	uint8_t type_code;
	uint8_t version_number;
	uint8_t len_of_info_frame;
	uint8_t data_byte1;
	uint8_t data_byte2;
	uint8_t primaries_x_0_lsb;
	uint8_t primaries_x_0_msb;
	uint8_t primaries_y_0_lsb;
	uint8_t primaries_y_0_msb;
	uint8_t primaries_x_1_lsb;
	uint8_t primaries_x_1_msb;
	uint8_t primaries_y_1_lsb;
	uint8_t primaries_y_1_msb;
	uint8_t primaries_x_2_lsb;
	uint8_t primaries_x_2_msb;
	uint8_t primaries_y_2_lsb;
	uint8_t primaries_y_2_msb;
	uint8_t white_point_x_lsb;
	uint8_t white_point_x_msb;
	uint8_t white_point_y_lsb;
	uint8_t white_point_y_msb;
	uint8_t max_display_mastering_lum_lsb;
	uint8_t max_display_mastering_lum_msb;
	uint8_t min_display_mastering_lum_lsb;
	uint8_t min_display_mastering_lum_msb;
	uint8_t max_content_light_level_lsb;
	uint8_t max_content_light_level_msb;
	uint8_t max_frame_avg_light_level_lsb;
	uint8_t max_frame_avg_light_level_msb;
};

/* Static HDR10 mastering metadata input */
struct dovi_hdr10_param {
	uint32_t min_display_mastering_lum;
	uint32_t max_display_mastering_lum;
	uint16_t r_x;
	uint16_t r_y;
	uint16_t g_x;
	uint16_t g_y;
	uint16_t b_x;
	uint16_t b_y;
	uint16_t w_x;
	uint16_t w_y;
	uint16_t max_content_light_level;
	uint16_t max_frame_avg_light_level;
};

/* Parsed/generated Dolby Vision HDMI VSIF parameters */
struct dovi_vsif_param {
	int lowlatency;
	int backlight_ctrl_md_present;
	int src_dm_version;
	int eff_tmax_pq;
	int dolby_vision_signal;
	int auxi_md_present;
	int l11_md_present;
	uint8_t auxi_runmode;
	uint8_t auxi_runversion;
	uint8_t auxi_debug0;
	uint8_t content_type;
	uint8_t intended_white_point;
	uint8_t l11_byte2;
	uint8_t l11_byte3;
	int bt2020_container;
};

/* Compile-time ABI size verification */
#if defined(__STDC_VERSION__) && __STDC_VERSION__ >= 201112L
_Static_assert(sizeof(struct dovi_rpu_ext_config_fixpt_main) == 0x708,
	       "rpu_ext_config_fixpt_main must be 1800 bytes");
_Static_assert(offsetof(struct dovi_rpu_ext_config_fixpt_main, nlq_method_idc) == 0x49c,
	       "nlq_method_idc offset mismatch");
_Static_assert(offsetof(struct dovi_rpu_ext_config_fixpt_main, nlq_offset) == 0x4a0,
	       "nlq_offset offset mismatch");
_Static_assert(offsetof(struct dovi_rpu_ext_config_fixpt_main, nlq_coeff_int) == 0x4ac,
	       "nlq_coeff_int offset mismatch");
_Static_assert(offsetof(struct dovi_rpu_ext_config_fixpt_main, nlq_coeff) == 0x4d0,
	       "nlq_coeff offset mismatch");
_Static_assert(sizeof(struct dovi_composer_reg_ipcore) == 0x2b4,
	       "composer_reg_ipcore must be 692 bytes");
_Static_assert(sizeof(struct dovi_dm_reg_ipcore1) == 0x6c,
	       "dm_reg_ipcore1 must be 108 bytes");
_Static_assert(sizeof(struct dovi_dm_reg_ipcore2) == 0x60,
	       "dm_reg_ipcore2 must be 96 bytes");
_Static_assert(sizeof(struct dovi_dm_reg_ipcore3) == 0x68,
	       "dm_reg_ipcore3 must be 104 bytes");
_Static_assert(sizeof(struct dovi_dm_lut_ipcore) == 0x1400,
	       "dm_lut_ipcore must be 5120 bytes");
_Static_assert(sizeof(struct dovi_md_reg_ipcore3) == 0x804,
	       "md_reg_ipcore3 must be 2052 bytes");
_Static_assert(sizeof(struct dovi_hdr10_infoframe) == 29,
	       "hdr10_infoframe must be 29 bytes");
#endif

#ifdef __cplusplus
}
#endif

#endif /* DOVI_ABI_H */
