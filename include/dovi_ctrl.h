/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
/*
 * Clean-room Dolby Vision control path, VSVDB/VSIF/HDR10 InfoFrame
 * generation, and Amlogic G12B/S922X-J hardware register synthesizer.
 */

#ifndef DOVI_CTRL_H
#define DOVI_CTRL_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "dovi_abi.h"
#include "dovi_rpu.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Parsed EDID Dolby Vision Vendor-Specific Video Data Block (VSVDB) */
struct dovi_vsvdb_info {
	bool     valid;
	uint8_t  version;                /* 0, 1, or 2 */
	uint8_t  length;                 /* total bytes including tag byte */
	uint8_t  dm_version;             /* 2, 3, or 4 */
	uint8_t  v2_interface;           /* v2: 0=YUV422, 1=YUV422+LL, 2=Std+LL, 3=Std+LL+444 */
	uint8_t  supports_10b_12b_444;   /* v2: 0=none, 1=10b, 2=12b */
	bool     supports_2160p60;
	bool     supports_yuv422_12bit;
	bool     supports_global_dimming;
	bool     supports_backlight_ctrl;
	bool     low_latency;            /* supports LLDV */
	bool     std_mode;               /* supports standard TV-led RGB8 tunnel */
	uint16_t t_min_pq;               /* 12-bit PQ [0..4095] */
	uint16_t t_max_pq;               /* 12-bit PQ [0..4095] */
	/* Display primaries in Q26 fixed-point [0..1<<26] */
	int32_t  rx, ry;
	int32_t  gx, gy;
	int32_t  bx, by;
	int32_t  wx, wy;
};

/* Control path input parameters for a single video frame */
struct dovi_ctrl_input {
	enum dovi_signal_format src_format;
	enum dovi_signal_format dst_format;
	uint32_t video_width;
	uint32_t video_height;
	uint32_t vout_width;
	uint32_t vout_height;
	bool     use_ll_flag;            /* Low-Latency DV output requested */
	bool     ll_rgb_desired;         /* LLDV RGB 4:4:4 vs YCbCr 4:2:2 */
	bool     el_enabled;             /* Dual-layer EL present and active */
	bool     el_halfsize;            /* Half-resolution EL (e.g. 1080p EL on 4K BL) */
	bool     dovi2hdr10_nomapping;   /* Disable tone mapping on DV->HDR10 */
	const struct dovi_rpu_parsed *rpu; /* NULL for non-DV sources */
	const struct dovi_hdr10_param *hdr10_in; /* Optional static HDR10 input */
	const uint8_t *vsvdb;
	size_t   vsvdb_len;
	/* Optional OSD / Core 2 graphic layer dimensions (0 = inactive) */
	uint32_t osd_width;
	uint32_t osd_height;
};

/* Synthesized hardware register set + HDMI signaling output */
struct dovi_ctrl_output {
	struct dovi_composer_reg_ipcore comp_reg;
	struct dovi_dm_reg_ipcore1      dm_reg1;
	struct dovi_dm_lut_ipcore       dm_lut1;
	struct dovi_dm_reg_ipcore2      dm_reg2;
	struct dovi_dm_lut_ipcore       dm_lut2;
	struct dovi_dm_reg_ipcore3      dm_reg3;
	struct dovi_md_reg_ipcore3      md_reg3;
	struct dovi_hdr10_infoframe     hdr_info;
	struct dovi_vsvdb_info          vsvdb;
	struct dovi_vsif_param          vsif_param;
	enum dovi_core3_op_mode         core3_op_mode;
	enum dovi_ctrl_data_type        ctrl_data_type;
	uint8_t  vsif_buf[32];
	uint32_t vsif_len;
	uint8_t  dm_bytes[512];
	uint32_t dm_bytes_len;
	bool     dovi_ll_enable;
	bool     el_active;
	bool     core1_bypass_imap;
	bool     core3_bypass_omap;
	uint32_t core3_diag_ctrl;
};

/* Clean-room SMPTE ST 2084 Q18 (10000 * 2^18 = 0x9c400000) conversions */
uint32_t dovi_pq12_to_l(uint16_t pq12);
uint16_t dovi_l_to_pq12(uint32_t lum_q18);

/* Parse EDID VSVDB (v0 22B, v1 12B/15B, v2 12B); returns 0 on success */
int dovi_parse_vsvdb(const uint8_t *buf, size_t len, struct dovi_vsvdb_info *out);

/* Build HDMI VSIF (31B Dolby OUI or 28B HDMI 1.4b OUI); returns byte len or <0 */
int dovi_build_vsif(const struct dovi_vsvdb_info *vsvdb,
		    const struct dovi_vsif_param *param,
		    uint8_t *out, size_t out_cap);

/* Build 29-byte CTA-861.3 HDR10 InfoFrame from display primaries and DM/HDR10 */
int dovi_build_hdr10_infoframe(const struct dovi_vsvdb_info *vsvdb,
			       const struct dovi_dm_data *dm,
			       const struct dovi_hdr10_param *hdr10_in,
			       struct dovi_hdr10_infoframe *out);

/* Pack composer config into Core 1 composer hardware registers */
int dovi_pack_composer_regs(const struct dovi_rpu_ext_config_fixpt_main *cfg,
			    uint32_t width, uint32_t height,
			    struct dovi_composer_reg_ipcore *reg);

/* Pack DM byte sequence into Core 3 HDMI metadata words */
int dovi_pack_md_core3(const uint8_t *dm_bytes, size_t dm_len,
		       struct dovi_md_reg_ipcore3 *md_reg);

/* Synthesize TV-LED mode=5 output IPT DM metadata from input DM (or defaults) */
void dovi_build_output_dm(const struct dovi_dm_data *in_dm,
			  struct dovi_dm_data *out_dm);

/* Gamma-to-linear LUT presets (Q18 nits) */
enum dovi_g2l_mode {
	DOVI_G2L_NONE       = 0,
	DOVI_G2L_SDR_BT1886 = 1, /* ITU-R BT.1886 (0.005..100 nits) */
	DOVI_G2L_HLG_1000   = 2, /* ITU-R BT.2100 HLG (0..1000 nits, gamma 1.2) */
};

/* Extracted DMv2.9 / DMv4.0 dynamic trim parameters (12-bit neutral = 2048) */
struct dovi_trim_params {
	uint16_t src_min_pq;
	uint16_t src_max_pq;
	uint16_t src_avg_pq;
	uint16_t trim_slope;       /* 2048 = 1.0 */
	uint16_t trim_offset;      /* 2048 = 0.0 */
	uint16_t trim_power;       /* 2048 = 1.0 */
	uint16_t trim_chroma_wt;   /* 2048 = 0.0 */
	uint16_t trim_sat_gain;    /* 2048 = 0.0 */
	bool     has_trim;
};

/* Fill identity/bypass DM LUT (exact CreateToneCurve bypass output) */
void dovi_fill_identity_lut(struct dovi_dm_lut_ipcore *lut);

/* Fill 256-entry gamma-to-linear LUT (Q18 nits) */
void dovi_fill_g2l_lut(enum dovi_g2l_mode mode, uint32_t g_2_l[256]);

/* Extract L1 + L3 offset + closest L2/L8 trim for target_max_pq from DM */
void dovi_extract_trim_params(const struct dovi_dm_data *dm,
			      uint16_t target_max_pq,
			      struct dovi_trim_params *out);

/* Fill clean-room Hermite tone-mapping DM LUT from source PQ to target PQ */
void dovi_fill_tm_lut(uint16_t src_min_pq, uint16_t src_max_pq,
		      uint16_t tgt_min_pq, uint16_t tgt_max_pq,
		      struct dovi_dm_lut_ipcore *lut);

/* Fill trim-aware DM LUT (applies L2/L8 slope, offset, power, sat gain) */
void dovi_fill_tm_lut_ext(const struct dovi_trim_params *trim,
			  uint16_t tgt_min_pq, uint16_t tgt_max_pq,
			  struct dovi_dm_lut_ipcore *lut);

/*
 * Pack/unpack HDMI 2.1 Dolby Vision VSEM (Vendor-Specific Extended Metadata)
 * 31-byte EMP packets (matching vsem_unpack at 0x9cc):
 *   - payload_in: Data Set starting with 6-byte header + DM payload (CRC-32 is
 *     appended automatically by pack and verified over DS[6..len-1] by unpack).
 *   - Returns total byte length written (multiple of 31 for pack, or unpacked
 *     Data Set length excluding 7-byte EMP header for unpack), or <0 on error.
 */
int dovi_vsem_pack(const uint8_t *ds_payload, size_t ds_len,
		   uint8_t *emp_out, size_t emp_cap);
int dovi_vsem_unpack(const uint8_t *emp_in, size_t emp_len,
		     uint8_t *ds_out, size_t ds_cap);

/* Run full Dolby Vision control path and synthesize all Core 1/2/3 registers */
int dovi_control_path(const struct dovi_ctrl_input *in,
		      struct dovi_ctrl_output *out);

#ifdef __cplusplus
}
#endif

#endif /* DOVI_CTRL_H */
