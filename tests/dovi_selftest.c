/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
/*
 * Self-contained C unit tests for clean-room Dolby Vision RPU parser and
 * control path hardware register synthesizer.
 */

#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "dovi_abi.h"
#include "dovi_ctrl.h"
#include "dovi_hdr10plus.h"
#include "dovi_rpu.h"

/* Helper MSB-first bitstream writer for constructing clean-room RPU vectors */
struct bsw {
	uint8_t buf[1024];
	size_t  bit_pos;
};

static void bsw_init(struct bsw *w)
{
	memset(w, 0, sizeof(*w));
}

static void bsw_u(struct bsw *w, uint32_t val, unsigned int n)
{
	for (unsigned int i = 0; i < n; i++) {
		unsigned int bit = (val >> (n - 1u - i)) & 1u;
		if (bit)
			w->buf[w->bit_pos >> 3] |= (uint8_t)(1u << (7u - (w->bit_pos & 7u)));
		w->bit_pos++;
	}
}

static void bsw_ue(struct bsw *w, uint32_t val)
{
	uint32_t code = val + 1u;
	unsigned int bits = 0;
	for (uint32_t t = code; t > 0; t >>= 1)
		bits++;
	bsw_u(w, 0, bits - 1u);
	bsw_u(w, code, bits);
}

static void bsw_se(struct bsw *w, int32_t val)
{
	uint32_t code = (val <= 0) ? (uint32_t)(-2 * val) : (uint32_t)(2 * val - 1);
	bsw_ue(w, code);
}

static void bsw_align(struct bsw *w)
{
	size_t rem = w->bit_pos & 7u;
	if (rem != 0)
		bsw_u(w, 0, (unsigned int)(8u - rem));
}

/* Finalize bitstream into raw 0x19 + payload + CRC32 + 0x80 packet */
static size_t bsw_finalize_rpu(struct bsw *w, uint8_t *out, size_t cap)
{
	bsw_align(w);
	size_t payload_len = w->bit_pos >> 3;
	assert(1u + payload_len + 5u <= cap);

	out[0] = 0x19u;
	memcpy(out + 1, w->buf, payload_len);
	uint32_t crc = dovi_rpu_crc32(w->buf, payload_len, 0);
	out[1 + payload_len + 0] = (uint8_t)(crc >> 24);
	out[1 + payload_len + 1] = (uint8_t)((crc >> 16) & 0xffu);
	out[1 + payload_len + 2] = (uint8_t)((crc >> 8) & 0xffu);
	out[1 + payload_len + 3] = (uint8_t)(crc & 0xffu);
	out[1 + payload_len + 4] = 0x80u;
	return 1u + payload_len + 5u;
}

static void write_common_dm(struct bsw *w, uint8_t cs, uint16_t max_pq,
			    uint32_t num_ext)
{
	bsw_ue(w, 0); /* affected_dm_metadata_id */
	bsw_ue(w, 0); /* current_dm_metadata_id */
	bsw_ue(w, 1); /* scene_refresh_flag */

	static const int16_t y2r[9] = { 9574, 0, 13802, 9574, -1540, -5348, 9574, 17610, 0 };
	static const uint32_t off[3] = { 16777216u, 134217728u, 134217728u };
	static const int16_t r2l[9] = { 7222, 8771, 390, 2654, 12430, 1300, 0, 422, 15962 };
	for (int i = 0; i < 9; i++)
		bsw_u(w, (uint16_t)y2r[i], 16);
	for (int i = 0; i < 3; i++)
		bsw_u(w, off[i], 32);
	for (int i = 0; i < 9; i++)
		bsw_u(w, (uint16_t)r2l[i], 16);

	bsw_u(w, 65535u, 16); /* signal_eotf = PQ */
	bsw_u(w, 0u, 16);
	bsw_u(w, 0u, 16);
	bsw_u(w, 0u, 32);

	bsw_u(w, 12u, 5);     /* signal_bit_depth */
	bsw_u(w, cs, 2);      /* signal_color_space */
	bsw_u(w, 0u, 2);      /* signal_chroma_format */
	bsw_u(w, 1u, 2);      /* signal_full_range_flag */
	bsw_u(w, 0u, 12);     /* source_min_pq */
	bsw_u(w, max_pq, 12); /* source_max_pq */
	bsw_u(w, 42u, 10);    /* source_diagonal */
	bsw_ue(w, num_ext);
}

static void test_mel_and_caching(void)
{
	struct bsw w;
	bsw_init(&w);

	/* Profile 7 MEL header */
	bsw_u(&w, 2, 6);    /* rpu_type */
	bsw_u(&w, 18, 11);  /* rpu_format */
	bsw_u(&w, 1, 4);    /* vdr_rpu_profile = 1 (P7) */
	bsw_u(&w, 0, 4);    /* vdr_rpu_level */
	bsw_u(&w, 1, 1);    /* vdr_seq_info_present_flag */
	bsw_u(&w, 0, 1);    /* chroma_resampling_explicit_filter_flag */
	bsw_u(&w, 0, 2);    /* coefficient_data_type = fixed */
	bsw_ue(&w, 14);     /* coefficient_log2_denom = 14 */
	bsw_u(&w, 1, 2);    /* vdr_rpu_normalized_idc */
	bsw_u(&w, 0, 1);    /* bl_video_full_range_flag */
	bsw_ue(&w, 2);      /* bl_bit_depth_minus8 = 2 (10b) */
	bsw_ue(&w, 2);      /* el_bit_depth_minus8 = 2 (10b) */
	bsw_ue(&w, 4);      /* vdr_bit_depth_minus8 = 4 (12b) */
	bsw_u(&w, 0, 1);    /* spatial_resampling_filter_flag */
	bsw_u(&w, 0, 3);    /* reserved */
	bsw_u(&w, 1, 1);    /* el_spatial_resampling_filter_flag */
	bsw_u(&w, 0, 1);    /* disable_residual_flag = 0 (MEL auto-detected) */
	bsw_u(&w, 1, 1);    /* vdr_dm_metadata_present_flag */
	bsw_u(&w, 0, 1);    /* use_prev_vdr_rpu_flag */

	bsw_ue(&w, 3);      /* vdr_rpu_id = 3 */
	bsw_ue(&w, 0);      /* mapping_color_space */
	bsw_ue(&w, 0);      /* mapping_chroma_format_idc */
	for (int c = 0; c < 3; c++) {
		bsw_ue(&w, 0);        /* num_pivots_minus2 = 0 */
		bsw_u(&w, 0, 10);     /* pivot 0 */
		bsw_u(&w, 1023, 10);  /* pivot 1 delta */
	}
	bsw_u(&w, 0, 3);    /* nlq_method_idc = LinearDeadzone */
	bsw_u(&w, 0, 10);   /* nlq pivot 0 */
	bsw_u(&w, 1023, 10);/* nlq pivot 1 */
	bsw_ue(&w, 0);      /* num_x_partitions_minus1 */
	bsw_ue(&w, 0);      /* num_y_partitions_minus1 */

	for (int c = 0; c < 3; c++) {
		bsw_ue(&w, 0); /* Polynomial */
		bsw_ue(&w, 0); /* order 1 */
		bsw_u(&w, 0, 1);
		bsw_se(&w, 0); bsw_u(&w, 0, 14);
		bsw_se(&w, 1); bsw_u(&w, 0, 14);
	}
	/* MEL NLQ: offset=0, vdr_in_max=1.0, slope=0, threshold=0 */
	for (int c = 0; c < 3; c++) {
		bsw_u(&w, 0, 10);
		bsw_se(&w, 1); bsw_u(&w, 0, 14);
		bsw_se(&w, 0); bsw_u(&w, 0, 14);
		bsw_se(&w, 0); bsw_u(&w, 0, 14);
	}
	write_common_dm(&w, DOVI_CS_YUV, 3079, 0);

	uint8_t pkt[512];
	size_t plen = bsw_finalize_rpu(&w, pkt, sizeof(pkt));

	struct dovi_rpu_parser ctx;
	dovi_rpu_parser_init(&ctx);

	struct dovi_rpu_parsed parsed;
	int rc = dovi_rpu_parse(&ctx, pkt, plen,
				DOVI_RPU_OPT_VERIFY_CRC | DOVI_RPU_OPT_DETECT_MEL,
				&parsed);
	assert(rc == DOVI_RPU_OK);
	assert(parsed.crc32_valid);
	assert(parsed.mel_detected);
	assert(parsed.header.disable_residual_flag == true);

	/* Second RPU referencing prev_vdr_rpu_id = 3 */
	struct bsw w2;
	bsw_init(&w2);
	bsw_u(&w2, 2, 6);
	bsw_u(&w2, 18, 11);
	bsw_u(&w2, 1, 4);
	bsw_u(&w2, 0, 4);
	bsw_u(&w2, 0, 1); /* seq_info not present */
	bsw_u(&w2, 1, 1); /* dm present */
	bsw_u(&w2, 1, 1); /* use_prev_vdr_rpu_flag = 1 */
	bsw_ue(&w2, 3);   /* prev_vdr_rpu_id = 3 */
	write_common_dm(&w2, DOVI_CS_YUV, 3079, 0);
	size_t plen2 = bsw_finalize_rpu(&w2, pkt, sizeof(pkt));

	struct dovi_rpu_parsed parsed2;
	rc = dovi_rpu_parse(&ctx, pkt, plen2, DOVI_RPU_OPT_VERIFY_CRC, &parsed2);
	assert(rc == DOVI_RPU_OK);
	assert(parsed2.has_mapping);
	assert(parsed2.mapping.vdr_rpu_id == 3);
	assert(parsed2.mapping.pred_pivot_value[0][1] == 1023);
}

static void test_profile5_mmr_and_ext_blocks(void)
{
	struct bsw w;
	bsw_init(&w);

	/* Profile 5 (IPT, MMR on U/V, no residual) + L1/L5/L6/L11/L255 */
	bsw_u(&w, 2, 6);
	bsw_u(&w, 18, 11);
	bsw_u(&w, 0, 4);    /* vdr_rpu_profile = 0 */
	bsw_u(&w, 0, 4);
	bsw_u(&w, 1, 1);
	bsw_u(&w, 0, 1);
	bsw_u(&w, 0, 2);
	bsw_ue(&w, 14);     /* denom = 14 */
	bsw_u(&w, 1, 2);
	bsw_u(&w, 1, 1);    /* full range */
	bsw_ue(&w, 2);      /* BL 10-bit */
	bsw_ue(&w, 2);      /* EL 10-bit */
	bsw_ue(&w, 4);      /* VDR 12-bit */
	bsw_u(&w, 0, 1);
	bsw_u(&w, 0, 3);
	bsw_u(&w, 0, 1);
	bsw_u(&w, 1, 1);    /* disable_residual_flag = 1 */
	bsw_u(&w, 1, 1);    /* dm present */
	bsw_u(&w, 0, 1);    /* use_prev = 0 */

	bsw_ue(&w, 0);      /* vdr_rpu_id */
	bsw_ue(&w, 0);
	bsw_ue(&w, 0);
	for (int c = 0; c < 3; c++) {
		bsw_ue(&w, 0);
		bsw_u(&w, 0, 10);
		bsw_u(&w, 1023, 10);
	}
	bsw_ue(&w, 0);
	bsw_ue(&w, 0);

	/* Y: Polynomial */
	bsw_ue(&w, 0);
	bsw_ue(&w, 0);
	bsw_u(&w, 0, 1);
	bsw_se(&w, 0); bsw_u(&w, 0, 14);
	bsw_se(&w, 1); bsw_u(&w, 0, 14);

	/* U & V: MMR order 1 with negative constant */
	for (int uv = 0; uv < 2; uv++) {
		bsw_ue(&w, 1);  /* MMR */
		bsw_u(&w, 0, 2);/* mmr_order_minus1 = 0 -> order 1 */
		bsw_se(&w, -1); bsw_u(&w, 100, 14);
		for (int j = 0; j < 7; j++) {
			bsw_se(&w, (j == uv + 1) ? 1 : 0);
			bsw_u(&w, 0, 14);
		}
	}

	/* DM with 5 ext blocks: L1, L5, L6, L11, L255 */
	write_common_dm(&w, DOVI_CS_IPT, 3696, 5);
	bsw_align(&w);

	/* L1: len 5, level 1 */
	bsw_ue(&w, 5); bsw_u(&w, 1, 8);
	bsw_u(&w, 7, 12); bsw_u(&w, 3500, 12); bsw_u(&w, 1400, 12); bsw_u(&w, 0, 4);

	/* L5: len 7, level 5 */
	bsw_ue(&w, 7); bsw_u(&w, 5, 8);
	bsw_u(&w, 0, 13); bsw_u(&w, 0, 13); bsw_u(&w, 276, 13); bsw_u(&w, 276, 13); bsw_u(&w, 0, 4);

	/* L6: len 8, level 6 */
	bsw_ue(&w, 8); bsw_u(&w, 6, 8);
	bsw_u(&w, 4000, 16); bsw_u(&w, 50, 16); bsw_u(&w, 1234, 16); bsw_u(&w, 456, 16);

	/* L11: len 4, level 11 */
	bsw_ue(&w, 4); bsw_u(&w, 11, 8);
	bsw_u(&w, 0x01, 8); bsw_u(&w, 0x02, 8); bsw_u(&w, 0x03, 8); bsw_u(&w, 0x04, 8);

	/* L255: len 6, level 255 */
	bsw_ue(&w, 6); bsw_u(&w, 255, 8);
	bsw_u(&w, 0x01, 8); bsw_u(&w, 0x02, 8); bsw_u(&w, 0x03, 8);
	bsw_u(&w, 0x04, 8); bsw_u(&w, 0x05, 8); bsw_u(&w, 0x06, 8);

	/* CMv4.0 immediately following CMv2.9 (no prior byte alignment): 2 blocks (L8 25B + L9 1B) */
	bsw_ue(&w, 2);
	bsw_align(&w);
	/* L8: len 25 -> 29 bytes BE */
	bsw_ue(&w, 25); bsw_u(&w, 8, 8);
	bsw_u(&w, 1, 8); /* target_display_index */
	for (int k = 0; k < 8; k++)
		bsw_u(&w, 2048u + (uint32_t)k, 12); /* 8 x 12-bit trims = 96 bits = 12 bytes */
	for (int k = 0; k < 6; k++)
		bsw_u(&w, 160u + (uint32_t)k, 8);   /* saturation vector */
	for (int k = 0; k < 6; k++)
		bsw_u(&w, 128u + (uint32_t)k, 8);   /* hue vector */
	/* L9: len 1 -> 1 byte */
	bsw_ue(&w, 1); bsw_u(&w, 9, 8);
	bsw_u(&w, 0, 8);
	/* Add 2 trailing zero padding bytes before CRC (matches real CMv4.0 streams) */
	bsw_align(&w);
	bsw_u(&w, 0, 16);

	uint8_t pkt[512];
	size_t plen = bsw_finalize_rpu(&w, pkt, sizeof(pkt));

	struct dovi_rpu_parsed parsed;
	int rc = dovi_rpu_parse(NULL, pkt, plen, DOVI_RPU_OPT_VERIFY_CRC, &parsed);
	assert(rc == DOVI_RPU_OK);
	assert(parsed.dm.num_ext_blocks == 7);
	assert(parsed.dm.ext_blocks[5].level == 8 && parsed.dm.ext_blocks[5].length == 29);
	assert(parsed.dm.ext_blocks[5].payload[0] == 1);
	assert(parsed.dm.ext_blocks[5].payload[17] == 160);
	assert(parsed.dm.ext_blocks[5].payload[28] == 133);
	assert(parsed.dm.ext_blocks[6].level == 9 && parsed.dm.ext_blocks[6].length == 1);
	assert(parsed.mapping.mapping_idc[1] == 1);
	assert(parsed.mapping.mmr_order[0] == 1);
	assert(parsed.mapping.mmr_coef_int[0][0] == -1);
	assert(parsed.mapping.mmr_coef[0][0] == 100);

	/* Verify DM byte serialization */
	uint8_t dm_bytes[512];
	int dm_len = dovi_rpu_to_dm_bytes(&parsed.dm, dm_bytes, sizeof(dm_bytes));
	/* 71 + (5+6) + (5+8) + (5+8) + (5+4) + (5+6) + (5+29) + (5+1) = 128 + 34 + 6 = 168 */
	assert(dm_len == 168);
	assert(dm_bytes[70] == 7);

	/* Run control path in TV-led mode with VSVDB v2 */
	uint8_t vsvdb_v2[12] = {
		0xeb, 0x01, 0x46, 0xd0, 0x00, 0x45, 0x02, 0x7a, 0x5c, 0x80, 0xa8, 0x35
	};
	struct dovi_ctrl_input in;
	memset(&in, 0, sizeof(in));
	in.src_format = DOVI_FORMAT_DOVI;
	in.dst_format = DOVI_FORMAT_DOVI;
	in.video_width = 3840;
	in.video_height = 2160;
	in.rpu = &parsed;
	in.vsvdb = vsvdb_v2;
	in.vsvdb_len = sizeof(vsvdb_v2);

	struct dovi_ctrl_output out;
	assert(dovi_control_path(&in, &out) == 0);
	assert(out.vsvdb.valid && out.vsvdb.version == 2);
	assert(out.core1_bypass_imap == false);
	assert(out.dm_reg1.a2b_coeff1 == 0x015d3d46u);
	assert(out.dm_reg1.a2b_coeff5 == 0x000e3d46u);
	assert(out.dm_reg1.c2d_coeff1 == 0x08000800u);
	assert(out.dm_reg1.c2d_coeff5 == 0x000cfde1u);
	assert(out.dm_reg2.a2b_coeff1 == 0x4fc025dbu);
	assert(out.dm_reg2.a2b_coeff5 == 0x000f6775u);
	assert(out.dm_reg2.c2d_coeff1 == 0x08000800u);
	assert(out.dm_reg2.c2d_coeff5 == 0x000cfde1u);
	assert(out.core3_bypass_omap == false);
	assert(out.core3_op_mode == DOVI_CORE3_MODE_YCC_TUNNEL_RGB8);
	assert(out.core3_diag_ctrl == 0u);
	assert(out.dm_reg3.d2c_coeff1 == 0x011a4000u);
	assert(out.dm_reg3.d2c_coeff5 == 0x000eeb7bu);
	assert(out.dm_reg3.b2a_coeff1 == 0xfe8b42e8u);
	assert(out.dm_reg3.b2a_coeff5 == 0x000e42e9u);
	assert(out.dm_reg3.eotf_param1 == 0u);
	assert(out.dm_reg3.eotf_param2 == 0x9c400000u);
	assert(out.dm_lut1.tm_lut_i[255] == 0x07fc0ff0u);
	assert(out.md_reg3.raw_metadata[8] == 0x42000000u);
	assert(out.md_reg3.raw_metadata[9] == 0xfea4feb8u);
	assert(out.md_reg3.raw_metadata[10] == 0x42a4fea4u);
	assert(out.md_reg3.raw_metadata[11] == 0xfea4feb8u);
	assert(out.md_reg3.raw_metadata[12] == 0x42a4fea4u);
	assert(out.md_reg3.raw_metadata[13] == 0x00ffffb8u);
	assert(out.dm_reg3.ipt_scale == 0x00000fffu);
	assert(out.dm_reg3.ipt_off1 == 0u && out.dm_reg3.ipt_off2 == 0x800u &&
	       out.dm_reg3.ipt_off3 == 0x800u);
	assert(out.dm_reg3.output_range1 == 0x0000fff0u);
	assert(out.dm_reg3.rgb2yuv_coeff_reg1 == 0x06660666u);
	assert(out.dm_reg3.rgb2yuv_coeff_reg5 == 0x000ced65u);
	assert(out.dm_reg3.rgb2yuv_off0 == 0u && out.dm_reg3.rgb2yuv_off1 == 0x800u &&
	       out.dm_reg3.rgb2yuv_off2 == 0x800u);
	assert(out.dm_reg1.active_left_top == (276u << 16));
	assert(out.dm_reg1.active_bottom_right == (276u << 16));
	/* TV-LED output IPT DM keeps input L1 first without unsolicited synthetic L254 -> 168 bytes */
	assert(out.dm_bytes_len == 168u);
	assert(out.dm_bytes[61] == 2u); /* signal_color_space = IPT */
	assert(out.dm_bytes[60] == 12u && out.dm_bytes[62] == 1u &&
	       out.dm_bytes[63] == 1u); /* 12-bit 4:2:2 full-range */
	assert(out.md_reg3.raw_metadata[16] == 0x00010102u);
	assert(out.dm_bytes[75] == 1u); /* leading L1 block preserved */
	assert(out.md_reg3.size == (uint32_t)((168u + 2u) / 4u + 1u));

	/* Verify TV-LED synthesizes leading L1 (len=6) without unsolicited L254 when input has no L1 */
	{
		struct dovi_dm_data no_l1_dm = parsed.dm;
		struct dovi_dm_data synth_dm;
		no_l1_dm.num_ext_blocks = 0;
		no_l1_dm.source_min_pq = 20u;
		no_l1_dm.source_max_pq = 3080u;
		dovi_build_output_dm(&no_l1_dm, &synth_dm);
		assert(synth_dm.num_ext_blocks == 1u);
		assert(synth_dm.ext_blocks[0].level == 1u && synth_dm.ext_blocks[0].length == 6u);
		assert(((uint16_t)synth_dm.ext_blocks[0].payload[0] << 8 | synth_dm.ext_blocks[0].payload[1]) == 20u);
		assert(((uint16_t)synth_dm.ext_blocks[0].payload[2] << 8 | synth_dm.ext_blocks[0].payload[3]) == 3080u);
		assert(((uint16_t)synth_dm.ext_blocks[0].payload[4] << 8 | synth_dm.ext_blocks[0].payload[5]) == 1550u);
	}
	assert(out.vsif_len == 31u);
	/* PB4: [7:5]=src_dm_version(0), bit1=DV_signal(1), bit0=low_latency(0) -> 0x02 */
	assert(out.vsif_buf[7] == 0x02u);
	/* PB5: auxi(0x40) | l11(0x20), backlight_ctrl_md_present=0 -> low nibble & PB6 zero */
	assert(out.vsif_buf[8] == 0x60u && out.vsif_buf[9] == 0x00u);
	assert(out.vsif_buf[13] == 0x01u && out.vsif_buf[16] == 0x04u);

	/* Verify InfoFrame checksum = 0 mod 256 */
	uint32_t cksum = 0;
	for (uint32_t i = 0; i < out.vsif_len; i++)
		cksum += out.vsif_buf[i];
	assert((cksum & 0xffu) == 0u);

	/* Verify LLDV YUV422: mode=2, DIAG_CTRL=0x20, Q15 BT.2020 rgb2yuv, PB4=0x03 */
	in.dst_format = DOVI_FORMAT_DOVI_LL;
	in.use_ll_flag = true;
	in.ll_rgb_desired = false;
	assert(dovi_control_path(&in, &out) == 0);
	assert(out.core3_op_mode == DOVI_CORE3_MODE_HDR10_RGB10);
	assert(out.core3_diag_ctrl == 0x20u);
	assert(out.dm_reg3.ipt_scale == 0x00000db0u);
	assert(out.dm_reg3.ipt_off1 == 0x0100u && out.dm_reg3.ipt_off2 == 0x0800u &&
	       out.dm_reg3.ipt_off3 == 0x0800u);
	assert(out.dm_reg3.d2c_coeff1 == 0x011a4000u);
	assert(out.dm_reg3.d2c_coeff5 == 0x000eeb7bu);
	assert(out.dm_reg3.output_range1 == 0x00010000u);
	assert(out.dm_reg3.rgb2yuv_coeff_reg1 == 0x4a411cc5u);
	assert(out.dm_reg3.rgb2yuv_coeff_reg5 == 0x000ffb7eu);
	assert(out.dm_reg3.rgb2yuv_off0 == 0x0100u && out.dm_reg3.rgb2yuv_off1 == 0x0800u &&
	       out.dm_reg3.rgb2yuv_off2 == 0x0800u);
	assert(out.vsif_len == 31u);
	assert(out.vsif_buf[7] == 0x03u);
	assert(out.vsif_buf[8] == 0x60u && out.vsif_buf[9] == 0x00u);
	cksum = 0;
	for (uint32_t i = 0; i < out.vsif_len; i++)
		cksum += out.vsif_buf[i];
	assert((cksum & 0xffu) == 0u);

	/* Verify LG OLED VSVDB (eb0146d000480a7e86607694) LLDV gamut & eotf_param1/2 */
	{
		uint8_t lg_vsvdb[12] = {
			0xeb, 0x01, 0x46, 0xd0, 0x00, 0x48, 0x0a, 0x7e, 0x86, 0x60, 0x76, 0x94
		};
		struct dovi_ctrl_input lg_in = in;
		struct dovi_ctrl_output lg_out;
		lg_in.vsvdb = lg_vsvdb;
		lg_in.vsvdb_len = sizeof(lg_vsvdb);
		assert(dovi_control_path(&lg_in, &lg_out) == 0);
		assert(lg_out.dm_reg3.b2a_coeff2 == 0xef35012du);
		assert(lg_out.dm_reg3.b2a_coeff3 == 0xfd0323c6u);
		assert(lg_out.dm_reg3.b2a_coeff5 == 0x000c127du);
		assert(lg_out.dm_reg3.eotf_param1 == 0x000000a7u);
		assert(lg_out.dm_reg3.eotf_param2 == 0x0dfc4017u);
	}

	/* Verify LLDV RGB444: mode=2, DIAG_CTRL=0x03, Q0 identity rgb2yuv, output_range1=0x10000 */
	in.ll_rgb_desired = true;
	assert(dovi_control_path(&in, &out) == 0);
	assert(out.core3_op_mode == DOVI_CORE3_MODE_HDR10_RGB10);
	assert(out.core3_diag_ctrl == 0x03u);
	assert(out.dm_reg3.ipt_scale == 0x00000fffu);
	assert(out.dm_reg3.ipt_off1 == 0u && out.dm_reg3.ipt_off2 == 0x0800u);
	assert(out.dm_reg3.output_range1 == 0x00010000u);
	assert(out.dm_reg3.rgb2yuv_coeff_reg1 == 0x00000001u);
	assert(out.dm_reg3.rgb2yuv_coeff_reg2 == 0x00000000u);
	assert(out.dm_reg3.rgb2yuv_coeff_reg3 == 0x00000001u);
	assert(out.dm_reg3.rgb2yuv_coeff_reg4 == 0x00000000u);
	assert(out.dm_reg3.rgb2yuv_coeff_reg5 == 0x00000001u);
	assert(out.dm_reg3.rgb2yuv_off0 == 0u && out.dm_reg3.rgb2yuv_off1 == 0u &&
	       out.dm_reg3.rgb2yuv_off2 == 0u);

	/* Verify HDR10 output mode builds valid InfoFrame from L6 + Q15 BT.2020 rgb2yuv */
	in.use_ll_flag = false;
	in.ll_rgb_desired = false;
	in.dst_format = DOVI_FORMAT_HDR10;
	assert(dovi_control_path(&in, &out) == 0);
	assert(out.core3_op_mode == DOVI_CORE3_MODE_HDR10_RGB10);
	assert(out.core3_diag_ctrl == 0u);
	assert(out.dm_reg3.ipt_scale == 0x00000db0u);
	assert(out.dm_reg3.b2a_coeff1 == 0xd7e436feu);
	assert(out.dm_reg3.b2a_coeff5 == 0x000c11ffu);
	assert(out.dm_reg3.eotf_param1 == 0u);
	assert(out.dm_reg3.eotf_param2 == 0x0fa00000u);
	assert(out.dm_reg3.output_range1 == 0x00010000u);
	assert(out.dm_reg3.rgb2yuv_coeff_reg1 == 0x4a411cc5u);
	assert(out.dm_reg3.rgb2yuv_coeff_reg5 == 0x000ffb7eu);
	assert(out.hdr_info.type_code == 0x87u);
	/* HDR10 CTA-861.3 mastering primaries must be BT.2020 + D65, never VSVDB */
	assert((out.hdr_info.primaries_x_0_lsb |
		(out.hdr_info.primaries_x_0_msb << 8)) == 8500u);
	assert((out.hdr_info.primaries_y_0_lsb |
		(out.hdr_info.primaries_y_0_msb << 8)) == 39850u);
	assert((out.hdr_info.primaries_x_2_lsb |
		(out.hdr_info.primaries_x_2_msb << 8)) == 35400u);
	assert((out.hdr_info.primaries_y_2_lsb |
		(out.hdr_info.primaries_y_2_msb << 8)) == 14600u);
	assert((out.hdr_info.white_point_x_lsb |
		(out.hdr_info.white_point_x_msb << 8)) == 15635u);
	assert((out.hdr_info.white_point_y_lsb |
		(out.hdr_info.white_point_y_msb << 8)) == 16450u);
	assert((out.hdr_info.max_display_mastering_lum_lsb |
		(out.hdr_info.max_display_mastering_lum_msb << 8)) == 4000u);
	assert((out.hdr_info.max_content_light_level_lsb |
		(out.hdr_info.max_content_light_level_msb << 8)) == 1234u);
	assert((out.hdr_info.max_frame_avg_light_level_lsb |
		(out.hdr_info.max_frame_avg_light_level_msb << 8)) == 456u);

	/* Verify SDR8 & SDR10 output modes use BT.709 b2a + Q15 BT.709 rgb2yuv */
	in.dst_format = DOVI_FORMAT_SDR;
	assert(dovi_control_path(&in, &out) == 0);
	assert(out.core3_op_mode == DOVI_CORE3_MODE_SDR_RGB8);
	assert(out.core3_diag_ctrl == 0u);
	assert(out.dm_reg3.b2a_coeff1 == 0xaadc62c9u);
	assert(out.dm_reg3.b2a_coeff5 == 0x000c146du);
	assert(out.dm_reg3.eotf_param1 == 0x0000999au);
	assert(out.dm_reg3.eotf_param2 == 0x01900000u);
	assert(out.dm_reg3.ipt_scale == 0x00000db0u);
	assert(out.dm_reg3.output_range1 == 0x00010000u);
	assert(out.dm_reg3.rgb2yuv_coeff_reg1 == 0x4e531749u);
	assert(out.dm_reg3.rgb2yuv_coeff_reg5 == 0x000ffadcu);

	in.dst_format = DOVI_FORMAT_SDR10;
	assert(dovi_control_path(&in, &out) == 0);
	assert(out.core3_op_mode == DOVI_CORE3_MODE_SDR_RGB10);
	assert(out.core3_diag_ctrl == 0u);
	assert(out.dm_reg3.rgb2yuv_coeff_reg1 == 0x4e531749u);
}

static void test_pq_and_8bit_promotion(void)
{
	/* PQ12 <-> Q18 roundtrip checks */
	assert(dovi_pq12_to_l(0) == 0u);
	assert(dovi_pq12_to_l(20) == 0x000000a7u);
	assert(dovi_pq12_to_l(3030) == 0x0dfc4017u);
	assert(dovi_pq12_to_l(4095) == 2621440000u);
	assert(dovi_l_to_pq12(0) == 0u);
	assert(dovi_l_to_pq12(2621440000u) == 4095u);
	uint32_t l_mid = dovi_pq12_to_l(2048);
	uint16_t pq_rt = dovi_l_to_pq12(l_mid);
	assert(pq_rt == 2048u);

	/* 8-bit BL & EL promotion in composer register packing */
	struct dovi_rpu_ext_config_fixpt_main cfg;
	memset(&cfg, 0, sizeof(cfg));
	cfg.rpu_vdr_bit_depth = 12;
	cfg.rpu_bl_bit_depth = 8;
	cfg.rpu_el_bit_depth = 8;
	cfg.coefficient_log2_denom = 14;
	for (int c = 0; c < 3; c++) {
		cfg.num_pivots[c] = 2;
		cfg.pivot_value[c][0] = 0;
		cfg.pivot_value[c][1] = 255;
		cfg.poly_order[c][0] = 1;
		cfg.poly_coef_int[c][0][1] = 1;
		cfg.nlq_offset[c] = 128;
		cfg.nlq_coeff_int[c][0] = 0;
		cfg.nlq_coeff[c][0] = 4096;
	}
	/* Negative EL slope on U channel (-1.0 in Q14 -> -0.25 = -4096 = 0x00fff000) */
	cfg.nlq_coeff_int[1][0] = -1;
	cfg.nlq_coeff[1][0] = 0;
	/* Negative fractional EL slope on V channel (-1.75 in Q14 -> -0.4375 = -7168 = 0x00ffe400) */
	cfg.nlq_coeff_int[2][0] = -2;
	cfg.nlq_coeff[2][0] = 4096;
	struct dovi_composer_reg_ipcore reg;
	assert(dovi_pack_composer_regs(&cfg, 1920, 1080, &reg) == 0);
	assert(reg.bit_depth == (10u | (10u << 4) | (12u << 8)));
	assert(reg.bl_pivot[0] == (0u | (1023u << 10)));
	assert(reg.el_nlq_offset_y == 512u);
	assert(reg.el_coefficient_y[0] == 1024u);
	assert(reg.el_coefficient_u[0] == 0x00fff000u);
	assert(reg.el_coefficient_v[0] == 0x00ffe400u);
	/* Ensure caller's cfg was not mutated */
	assert(cfg.rpu_bl_bit_depth == 8);
	assert(cfg.rpu_el_bit_depth == 8);

	/* Chroma num_pivots[1..2] must be capped to 5 (4 hardware pieces) */
	cfg.rpu_bl_bit_depth = 10;
	cfg.rpu_el_bit_depth = 10;
	cfg.num_pivots[0] = 9;
	cfg.num_pivots[1] = 8;
	cfg.num_pivots[2] = 7;
	assert(dovi_pack_composer_regs(&cfg, 1920, 1080, &reg) == 0);
	assert(reg.bl_num_pivots_y == 9u);
	assert(reg.bl_num_pivots_u == 5u);
	assert(reg.bl_num_pivots_v == 5u);
}

static void test_ctrl_edge_cases(void)
{
	/* 1. signal_bit_depth=31 clamp safety (must not underflow 16-src_bits or yield r_span=0) */
	struct dovi_rpu_parsed parsed;
	memset(&parsed, 0, sizeof(parsed));
	parsed.has_dm = true;
	parsed.dm.signal_color_space = DOVI_CS_YUV;
	parsed.dm.signal_bit_depth = 31u;
	parsed.dm.signal_full_range_flag = 0u; /* SMPTE */
	parsed.dm.source_max_pq = 3079u;

	struct dovi_ctrl_input in;
	memset(&in, 0, sizeof(in));
	in.src_format = DOVI_FORMAT_DOVI;
	in.dst_format = DOVI_FORMAT_DOVI;
	in.video_width = 1920;
	in.video_height = 1080;
	in.rpu = &parsed;

	struct dovi_ctrl_output out;
	assert(dovi_control_path(&in, &out) == 0);
	assert((out.dm_reg1.s_range & 0xffffu) == (219u << 8));
	assert((out.dm_reg1.s_range >> 16) == (16u << 8));
	assert(out.dm_reg1.s_range_inverse == (0xffffffffu / (219u << 8)));

	parsed.dm.signal_full_range_flag = 1u; /* FULL */
	assert(dovi_control_path(&in, &out) == 0);
	assert(out.dm_reg1.s_range == 65535u);
	assert(out.dm_reg1.s_range_inverse == (0xffffffffu / 65535u));

	parsed.dm.signal_color_space = DOVI_CS_IPT; /* Profile 5 TV-LED mode=5 uses CT(0.04)*inv(CT(0.02)) */
	assert(dovi_control_path(&in, &out) == 0);
	assert(!out.core1_bypass_imap);
	assert(out.dm_reg1.a2b_coeff1 == 0x015d3d46u);
	assert(out.dm_reg1.frame_fmt1 == (0xffffffffu / 65535u));

	/* 1b. Real P7/P8.1 YCbCr RPU: signal_full_range_flag=1 with SMPTE off_y=0x01000000
	 * must set s_range=FULL (0x00000fff) while frame_fmt1/2 uses limited norm (0x0012b404/0x08000100),
	 * and CT(0.04) left-multiply on BT.2020 HPE rgb_to_lms yields exact Golden Q15 a2b_coeff1..5. */
	memset(&parsed, 0, sizeof(parsed));
	parsed.has_dm = true;
	parsed.dm.signal_color_space = DOVI_CS_YUV;
	parsed.dm.signal_bit_depth = 12u;
	parsed.dm.signal_full_range_flag = 1u;
	parsed.dm.source_max_pq = 3079u;
	parsed.dm.ycc_to_rgb_offset[0] = 0x01000000u;
	parsed.dm.ycc_to_rgb_offset[1] = 0x08000000u;
	parsed.dm.ycc_to_rgb_offset[2] = 0x08000000u;
	parsed.dm.rgb_to_lms_coef[0] = 7222;
	parsed.dm.rgb_to_lms_coef[1] = 8771;
	parsed.dm.rgb_to_lms_coef[2] = 390;
	parsed.dm.rgb_to_lms_coef[3] = 2654;
	parsed.dm.rgb_to_lms_coef[4] = 12430;
	parsed.dm.rgb_to_lms_coef[5] = 1300;
	parsed.dm.rgb_to_lms_coef[6] = 0;
	parsed.dm.rgb_to_lms_coef[7] = 422;
	parsed.dm.rgb_to_lms_coef[8] = 15962;
	assert(dovi_control_path(&in, &out) == 0);
	assert(out.dm_reg1.s_range == 0x00000fffu);
	assert(out.dm_reg1.frame_fmt1 == 0x0012b404u);
	assert(out.dm_reg1.frame_fmt2 == 0x08000100u);
	assert(out.dm_reg1.a2b_coeff1 == 0x430f34bdu);
	assert(out.dm_reg1.a2b_coeff2 == 0x15550833u);
	assert(out.dm_reg1.a2b_coeff3 == 0x0e745c36u);
	assert(out.dm_reg1.a2b_coeff4 == 0x09a90316u);
	assert(out.dm_reg1.a2b_coeff5 == 0x000f7341u);

	/* 2. VSVDB v1 12-byte low_latency=0 -> legacy 28B HDMI 1.4b VSIF; low_latency=1 -> 31B Dolby VSIF */
	uint8_t v1_12_noll[12] = {
		0xeb, 0x01, 0x46, 0xd0, 0x00, 0x25, 0x12, 0x04, 0x00, 0x00, 0x00, 0x00
	};
	memset(&in, 0, sizeof(in));
	in.src_format = DOVI_FORMAT_DOVI;
	in.dst_format = DOVI_FORMAT_DOVI;
	in.video_width = 1920;
	in.video_height = 1080;
	in.vsvdb = v1_12_noll;
	in.vsvdb_len = sizeof(v1_12_noll);
	assert(dovi_control_path(&in, &out) == 0);
	assert(out.vsvdb.valid && out.vsvdb.version == 1 && out.vsvdb.length == 12);
	assert(!out.vsvdb.low_latency);
	assert(out.vsif_len == 28u);
	assert(out.vsif_buf[4] == 0x03u && out.vsif_buf[5] == 0x0cu && out.vsif_buf[6] == 0x00u);

	uint8_t v1_12_ll[12] = {
		0xeb, 0x01, 0x46, 0xd0, 0x00, 0x25, 0x12, 0x04, 0x01, 0x00, 0x00, 0x00
	};
	in.vsvdb = v1_12_ll;
	in.vsvdb_len = sizeof(v1_12_ll);
	assert(dovi_control_path(&in, &out) == 0);
	assert(out.vsvdb.valid && out.vsvdb.version == 1 && out.vsvdb.low_latency);
	assert(out.vsif_len == 31u);
	assert(out.vsif_buf[4] == 0x46u && out.vsif_buf[5] == 0xd0u && out.vsif_buf[6] == 0x00u);
	assert(out.vsif_buf[7] == 0x02u && out.vsif_buf[8] == 0x00u && out.vsif_buf[9] == 0x00u);

	/* Direct dovi_build_vsif(): eff_tmax_pq packed only when backlight_ctrl_md_present != 0 */
	{
		struct dovi_vsif_param vp;
		uint8_t vbuf[32];
		memset(&vp, 0, sizeof(vp));
		vp.dolby_vision_signal = 1;
		vp.eff_tmax_pq = 0x0bd6;
		vp.backlight_ctrl_md_present = 0;
		assert(dovi_build_vsif(&out.vsvdb, &vp, vbuf, sizeof(vbuf)) == 31);
		assert(vbuf[7] == 0x02u && vbuf[8] == 0x00u && vbuf[9] == 0x00u);

		vp.backlight_ctrl_md_present = 1;
		assert(dovi_build_vsif(&out.vsvdb, &vp, vbuf, sizeof(vbuf)) == 31);
		assert(vbuf[7] == 0x02u && vbuf[8] == 0x8bu && vbuf[9] == 0xd6u);
	}

	/* 3. parse_ext_blocks overflow-prone ext_len (0x20000000) rejected cleanly */
	struct bsw w;
	bsw_init(&w);
	bsw_u(&w, 2, 6);    /* rpu_type */
	bsw_u(&w, 18, 11);  /* rpu_format */
	bsw_u(&w, 0, 4);    /* vdr_rpu_profile */
	bsw_u(&w, 0, 4);    /* vdr_rpu_level */
	bsw_u(&w, 1, 1);    /* seq_info_present */
	bsw_u(&w, 0, 1);    /* chroma_resampling_explicit_filter */
	bsw_u(&w, 0, 2);    /* fixed */
	bsw_ue(&w, 14);     /* denom */
	bsw_u(&w, 1, 2);    /* normalized_idc */
	bsw_u(&w, 0, 1);    /* full_range */
	bsw_ue(&w, 2);      /* BL 10b */
	bsw_ue(&w, 2);      /* EL 10b */
	bsw_ue(&w, 4);      /* VDR 12b */
	bsw_u(&w, 0, 1);
	bsw_u(&w, 0, 3);
	bsw_u(&w, 0, 1);
	bsw_u(&w, 1, 1);    /* disable_residual */
	bsw_u(&w, 1, 1);    /* dm_present */
	bsw_u(&w, 0, 1);    /* use_prev */
	bsw_ue(&w, 0); bsw_ue(&w, 0); bsw_ue(&w, 0);
	for (int c = 0; c < 3; c++) {
		bsw_ue(&w, 0);
		bsw_u(&w, 0, 10);
		bsw_u(&w, 1023, 10);
	}
	bsw_ue(&w, 0); bsw_ue(&w, 0);
	for (int c = 0; c < 3; c++) {
		bsw_ue(&w, 0); bsw_ue(&w, 0); bsw_u(&w, 0, 1);
		bsw_se(&w, 0); bsw_u(&w, 0, 14);
		bsw_se(&w, 1); bsw_u(&w, 0, 14);
	}
	write_common_dm(&w, DOVI_CS_YUV, 3079, 1);
	bsw_align(&w);
	bsw_ue(&w, 0x20000000u); /* ext_len = 512M bytes (wraps 32-bit *8 to 0) */
	bsw_u(&w, 1, 8);         /* ext_level = 1 */

	uint8_t pkt[512];
	size_t plen = bsw_finalize_rpu(&w, pkt, sizeof(pkt));
	assert(dovi_rpu_parse(NULL, pkt, plen, DOVI_RPU_OPT_VERIFY_CRC, &parsed) ==
	       DOVI_RPU_ERR_TRUNCATED);
}

static void test_vsem_trims_and_g2l(void)
{
	/* 1. BT.1886 and HLG g_2_l LUT checks */
	uint32_t g2l[256];
	dovi_fill_g2l_lut(DOVI_G2L_SDR_BT1886, g2l);
	assert(g2l[0] == 1311u);
	assert(g2l[255] == 26214400u);
	for (int i = 0; i < 255; i++)
		assert(g2l[i] <= g2l[i + 1]);

	dovi_fill_g2l_lut(DOVI_G2L_HLG_1000, g2l);
	assert(g2l[0] == 0u);
	assert(g2l[255] == 262144000u);
	for (int i = 0; i < 255; i++)
		assert(g2l[i] <= g2l[i + 1]);

	/* 2. HDMI 2.1 VSEM / EMP multi-packet pack + unpack + CRC rejection */
	uint8_t ds[80];
	ds[0] = 0x46u; ds[1] = 0xd0u; ds[2] = 0x00u; /* Dolby OUI */
	ds[3] = 0x01u; ds[4] = 0x00u; ds[5] = 0x00u;
	for (size_t i = 6; i < sizeof(ds); i++)
		ds[i] = (uint8_t)(i * 7u + 3u);

	uint8_t emp[31 * 8];
	int emp_len = dovi_vsem_pack(ds, sizeof(ds), emp, sizeof(emp));
	/* total_ds = 84 -> pkt0(21) + pkt1(28) + pkt2(28) + pkt3(7) = 4 packets = 124 bytes */
	assert(emp_len == 4 * 31);
	assert(emp[0] == 0x7fu && emp[1] == 0x80u && emp[2] == 0);
	assert(emp[3 * 31 + 1] == 0x40u && emp[3 * 31 + 2] == 3);

	uint8_t ds_rt[128];
	int rt_len = dovi_vsem_unpack(emp, (size_t)emp_len, ds_rt, sizeof(ds_rt));
	assert(rt_len == (int)sizeof(ds));
	assert(memcmp(ds, ds_rt, sizeof(ds)) == 0);

	/* Corrupt 1 payload byte -> unpack must reject CRC */
	emp[31 + 10] ^= 0x01u;
	assert(dovi_vsem_unpack(emp, (size_t)emp_len, ds_rt, sizeof(ds_rt)) < 0);

	/* 3. L1 + L3 offset + L8 creative trim extraction & LUT modulation */
	struct dovi_dm_data dm;
	memset(&dm, 0, sizeof(dm));
	dm.source_min_pq = 0;
	dm.source_max_pq = 3696;
	dm.num_ext_blocks = 3;
	/* L1: min=10, max=3500, avg=1500 */
	dm.ext_blocks[0].level = 1; dm.ext_blocks[0].length = 6;
	dm.ext_blocks[0].payload[1] = 10;
	dm.ext_blocks[0].payload[2] = (uint8_t)(3500 >> 8); dm.ext_blocks[0].payload[3] = (uint8_t)(3500 & 0xff);
	dm.ext_blocks[0].payload[4] = (uint8_t)(1500 >> 8); dm.ext_blocks[0].payload[5] = (uint8_t)(1500 & 0xff);
	/* L3: min_off=+5 (2053), max_off=-100 (1948), avg_off=0 (2048) */
	dm.ext_blocks[1].level = 3; dm.ext_blocks[1].length = 6;
	dm.ext_blocks[1].payload[0] = (uint8_t)(2053 >> 8); dm.ext_blocks[1].payload[1] = (uint8_t)(2053 & 0xff);
	dm.ext_blocks[1].payload[2] = (uint8_t)(1948 >> 8); dm.ext_blocks[1].payload[3] = (uint8_t)(1948 & 0xff);
	dm.ext_blocks[1].payload[4] = (uint8_t)(2048 >> 8); dm.ext_blocks[1].payload[5] = (uint8_t)(2048 & 0xff);
	/* L8: idx=27 (1000 nits), slope=2300, offset=2128, power=2200, sat_gain=1600 */
	dm.ext_blocks[2].level = 8; dm.ext_blocks[2].length = 13;
	dm.ext_blocks[2].payload[0] = 27;
	dm.ext_blocks[2].payload[1] = (uint8_t)(2300 >> 8); dm.ext_blocks[2].payload[2] = (uint8_t)(2300 & 0xff);
	dm.ext_blocks[2].payload[3] = (uint8_t)(2128 >> 8); dm.ext_blocks[2].payload[4] = (uint8_t)(2128 & 0xff);
	dm.ext_blocks[2].payload[5] = (uint8_t)(2200 >> 8); dm.ext_blocks[2].payload[6] = (uint8_t)(2200 & 0xff);
	dm.ext_blocks[2].payload[7] = (uint8_t)(2048 >> 8); dm.ext_blocks[2].payload[8] = (uint8_t)(2048 & 0xff);
	dm.ext_blocks[2].payload[9] = (uint8_t)(1600 >> 8); dm.ext_blocks[2].payload[10] = (uint8_t)(1600 & 0xff);

	struct dovi_trim_params trim;
	dovi_extract_trim_params(&dm, 3030, &trim);
	assert(trim.has_trim);
	assert(trim.src_min_pq == 15);
	assert(trim.src_max_pq == 3400);
	assert(trim.trim_slope == 2300);
	assert(trim.trim_sat_gain == 1600);

	struct dovi_dm_lut_ipcore lut_base, lut_trim;
	dovi_fill_tm_lut(trim.src_min_pq, trim.src_max_pq, 20, 3030, &lut_base);
	dovi_fill_tm_lut_ext(&trim, 20, 3030, &lut_trim);
	/* Trims must alter midtone I and chroma scale S relative to untrimmed curve */
	assert(lut_trim.tm_lut_i[128] != lut_base.tm_lut_i[128]);
	assert(lut_trim.tm_lut_s[128] != lut_base.tm_lut_s[128]);

	/* 4. TM LUT edge cases: fits+neutral trim, degenerate+trim, knee>t_max, s_max<=knee */
	{
		struct dovi_dm_lut_ipcore lut_id, lut_edge;
		struct dovi_trim_params t;
		dovi_fill_identity_lut(&lut_id);

		/* Source fits target (62..3079 inside 62..3696) + neutral trim stays identity in range */
		memset(&t, 0, sizeof(t));
		t.src_min_pq = 62;
		t.src_max_pq = 3079;
		t.trim_slope = 2048;
		t.trim_offset = 2048;
		t.trim_power = 2048;
		t.trim_chroma_wt = 2048;
		t.trim_sat_gain = 2048;
		t.has_trim = true;
		dovi_fill_tm_lut_ext(&t, 62, 3696, &lut_edge);
		/* Exact identity ramp: i=374 (16*187=2992) -> word 187 low 15 bits; i=408 (16*204=3264) -> word 204 low 15 bits */
		assert((lut_edge.tm_lut_i[187] & 0x7fffu) == 2992u);
		assert((lut_edge.tm_lut_i[204] & 0x7fffu) == 3264u);
		assert(lut_edge.tm_lut_s[187] == 0x08001000u);

		/* Degenerate range + trim must return exact identity LUT */
		t.src_min_pq = 3000;
		t.src_max_pq = 3000;
		t.trim_slope = 2500;
		dovi_fill_tm_lut_ext(&t, 62, 3696, &lut_edge);
		assert(memcmp(&lut_edge, &lut_id, sizeof(lut_id)) == 0);
		t.src_min_pq = 62;
		t.src_max_pq = 3079;
		dovi_fill_tm_lut_ext(&t, 3000, 2000, &lut_edge);
		assert(memcmp(&lut_edge, &lut_id, sizeof(lut_id)) == 0);

		/* knee (= s_min) > t_max must clamp at t_max (never exceed t_max) */
		dovi_fill_tm_lut(2500, 3500, 62, 2000, &lut_edge);
		for (uint32_t i = 0; i < 256u; i++) {
			uint16_t a = (uint16_t)(lut_edge.tm_lut_i[i] & 0x7fffu);
			uint16_t b = (uint16_t)((lut_edge.tm_lut_i[i] >> 15) & 0x7fffu);
			assert(a <= 2000u && b <= 2000u);
		}

		/* s_max <= knee with s_min < t_min must smoothly follow min(x, t_max), no jump */
		dovi_fill_tm_lut(10, 2000, 100, 3000, &lut_edge);
		for (uint32_t i = 0; i < 512u; i++) {
			uint32_t x = (i * 4095u + 255u) / 511u;
			uint32_t exp_y = (x <= 100u) ? 100u : ((x < 3000u) ? x : 3000u);
			uint32_t word = lut_edge.tm_lut_i[i >> 1];
			uint32_t got_y = (i & 1u) ? ((word >> 15) & 0x7fffu) : (word & 0x7fffu);
			assert(got_y == exp_y);
		}
	}
	/* 5. Inactive EL must force disable_residual_flag and zero EL NLQ regs */
	{
		struct dovi_rpu_parsed fel;
		memset(&fel, 0, sizeof(fel));
		fel.has_mapping = true;
		fel.has_dm = true;
		fel.header.coefficient_log2_denom = 14u;
		fel.header.bl_bit_depth_minus8 = 2u;
		fel.header.el_bit_depth_minus8 = 2u;
		fel.header.vdr_bit_depth_minus8 = 4u;
		fel.header.disable_residual_flag = false;
		for (int c = 0; c < 3; c++) {
			fel.mapping.num_pivots[c] = 2u;
			fel.mapping.pred_pivot_value[c][0] = 0u;
			fel.mapping.pred_pivot_value[c][1] = 1023u;
			fel.mapping.poly_order[c][0] = 1u;
			fel.mapping.poly_coef_int[c][0][1] = 1;
			fel.mapping.nlq_offset[c] = 512u;
			fel.mapping.vdr_in_max_int[c] = 1;
			fel.mapping.linear_deadzone_slope[c] = 8192u;
		}
		fel.dm.signal_bit_depth = 12u;
		fel.dm.signal_color_space = DOVI_CS_YUV;
		fel.dm.source_max_pq = 3079u;

		struct dovi_ctrl_input cin;
		struct dovi_ctrl_output out_el, out_noel;
		memset(&cin, 0, sizeof(cin));
		cin.src_format = DOVI_FORMAT_DOVI;
		cin.dst_format = DOVI_FORMAT_DOVI;
		cin.video_width = 3840u;
		cin.video_height = 2160u;
		cin.rpu = &fel;

		cin.el_enabled = true;
		assert(dovi_control_path(&cin, &out_el) == 0);
		assert(out_el.el_active);
		assert(out_el.comp_reg.el_nlq_offset_y == 512u);
		assert(out_el.comp_reg.el_coefficient_y[0] == 8192u);

		cin.el_enabled = false;
		assert(dovi_control_path(&cin, &out_noel) == 0);
		assert(!out_noel.el_active);
		assert(out_noel.comp_reg.el_nlq_offset_y == 0u);
		assert(out_noel.comp_reg.el_nlq_offset_u == 0u);
		assert(out_noel.comp_reg.el_nlq_off_v == 0u);
		for (int k = 0; k < 3; k++) {
			assert(out_noel.comp_reg.el_coefficient_y[k] == 0u);
			assert(out_noel.comp_reg.el_coefficient_u[k] == 0u);
			assert(out_noel.comp_reg.el_coefficient_v[k] == 0u);
		}
	}
}

static void test_hdr10plus_to_p81_rpu(void)
{
	/*
	 * Construct a real-precision ST 2094-40 ITU-T T.35 payload (Window 0,
	 * 400-nit target display, 1000-nit maxscl, 9 percentiles, 6 Bezier
	 * anchors + saturation weight) and verify round-trip parse -> P8.1 RPU
	 * -> dovi_rpu_parse(VERIFY_CRC) -> dovi_control_path(TV-LED + LLDV).
	 */
	struct dovi_hdr10plus_md md, md_vsif;
	struct dovi_hdr10plus_ctx hctx;
	uint8_t vsif27[DOVI_HDR10PLUS_VSIF27_LEN];
	uint8_t rpu1[DOVI_HDR10PLUS_MAX_RPU_BYTES];
	uint8_t rpu2[DOVI_HDR10PLUS_MAX_RPU_BYTES];
	uint8_t rpu3[DOVI_HDR10PLUS_MAX_RPU_BYTES];
	struct dovi_rpu_parser parser;
	struct dovi_rpu_parsed parsed;
	struct dovi_ctrl_input cin;
	struct dovi_ctrl_output cout;

	/* Synthetic T.35 bitstream: B5 00 3C 00 01 04 01 + num_win=1 + 400nit */
	uint8_t t35[64];
	memset(t35, 0, sizeof(t35));
	{
		size_t bp = 0u;
		uint32_t dist_pct[9] = { 1, 5, 10, 25, 50, 75, 90, 95, 99 };
		uint32_t dist_val[9] = { 10, 50, 120, 400, 1200, 3500, 6500, 8500, 10000 };
		uint32_t anc[6] = { 180, 340, 510, 680, 820, 930 };

#define PUT_BITS(val, nbits) do { \
		for (unsigned int _i = 0; _i < (nbits); _i++) { \
			if (((uint32_t)(val) >> ((nbits) - 1u - _i)) & 1u) \
				t35[bp >> 3] |= (uint8_t)(1u << (7u - (bp & 7u))); \
			bp++; \
		} \
	} while (0)
		PUT_BITS(0xb5u, 8);
		PUT_BITS(0x003cu, 16);
		PUT_BITS(0x0001u, 16);
		PUT_BITS(0x04u, 8);
		PUT_BITS(0x01u, 8);        /* app_ver = 1 */
		PUT_BITS(1u, 2);           /* num_windows = 1 */
		PUT_BITS(4000000u, 27);    /* 400 nits in 0.0001-nit units */
		PUT_BITS(0u, 1);           /* targeted_actual_peak_flag = 0 */
		PUT_BITS(10000u, 17);      /* maxscl R = 1000 nits */
		PUT_BITS(9500u, 17);       /* maxscl G */
		PUT_BITS(8000u, 17);       /* maxscl B */
		PUT_BITS(1800u, 17);       /* average_maxrgb = 180 nits */
		PUT_BITS(9u, 4);           /* num_distributions = 9 */
		for (unsigned int i = 0; i < 9; i++) {
			PUT_BITS(dist_pct[i], 7);
			PUT_BITS(dist_val[i], 17);
		}
		PUT_BITS(128u, 10);        /* fraction_bright_pixels */
		PUT_BITS(0u, 1);           /* mastering_actual_peak_flag = 0 */
		PUT_BITS(1u, 1);           /* tone_mapping_flag = 1 */
		PUT_BITS(400u, 12);        /* knee_x */
		PUT_BITS(360u, 12);        /* knee_y */
		PUT_BITS(6u, 4);           /* num_anchors = 6 */
		for (unsigned int i = 0; i < 6; i++)
			PUT_BITS(anc[i], 10);
		PUT_BITS(1u, 1);           /* color_sat_flag = 1 */
		PUT_BITS(10u, 6);          /* color_sat_weight = 1.25 */
#undef PUT_BITS
		assert(dovi_hdr10plus_parse_t35(t35, (bp + 7u) >> 3, &md) == 0);
	}

	assert(md.target_display_max_lum_0001 == 4000000u);
	assert(md.maxscl_01[0] == 10000u && md.avg_maxrgb_01 == 1800u);
	assert(md.num_dist == 9u && md.dist_pct[8] == 99u && md.dist_val_01[8] == 10000u);
	assert(md.tone_mapping_flag && md.knee_x_12 == 400u && md.knee_y_12 == 360u);
	assert(md.num_anchors == 6u && md.anchors_10[0] == 180u && md.anchors_10[5] == 930u);
	assert(md.color_sat_flag && md.color_sat_weight == 10u);

	/* Attach static MDCV/CLL metadata and verify 27-byte VSIF pack/parse */
	md.has_mdcv = true;
	md.has_cll = true;
	md.source_min_pq = 62u;
	md.source_max_pq = 3696u; /* 4000 nits */
	md.max_lum = 4000u;
	md.min_lum_10000 = 50u;
	md.max_cll = 1200u;
	md.max_fall = 320u;

	assert(dovi_hdr10plus_pack_vsif27(&md, vsif27) == 0);
	assert(vsif27[0] == 0x8bu && vsif27[1] == 0x84u && vsif27[2] == 0x90u);
	assert(dovi_hdr10plus_parse_vsif27(vsif27, &md_vsif) == 0);
	assert(md_vsif.tone_mapping_flag && md_vsif.num_anchors == 6u);

	/* Convert to Profile 8.1 CMv2.9 RPU and round-trip parse with CRC check */
	dovi_hdr10plus_ctx_init(&hctx);
	int rlen1 = dovi_hdr10plus_to_rpu(&hctx, &md, rpu1, sizeof(rpu1));
	assert(rlen1 > 40 && rpu1[0] == 0x19u);

	dovi_rpu_parser_init(&parser);
	assert(dovi_rpu_parse(&parser, rpu1, (size_t)rlen1,
			      DOVI_RPU_OPT_VERIFY_CRC | DOVI_RPU_OPT_DETECT_MEL,
			      &parsed) == DOVI_RPU_OK);
	assert(parsed.crc32_valid);
	assert(parsed.header.vdr_rpu_profile == 1u); /* Profile 8.1 */
	assert(parsed.header.disable_residual_flag);
	assert(parsed.dm.scene_refresh_flag == 1u);  /* first frame = shot cut */
	assert(parsed.dm.num_ext_blocks == 4u);      /* L1 + 2xL2 + L6 (no L254!) */
	assert(parsed.dm.ext_blocks[0].level == 1u);
	assert(parsed.dm.ext_blocks[1].level == 2u);
	assert(parsed.dm.ext_blocks[2].level == 2u);
	assert(parsed.dm.ext_blocks[3].level == 6u);

	/* Feed synthesized P8.1 RPU through TV-LED & LLDV control path */
	memset(&cin, 0, sizeof(cin));
	cin.src_format = DOVI_FORMAT_DOVI;
	cin.dst_format = DOVI_FORMAT_DOVI;
	cin.video_width = 3840u;
	cin.video_height = 2160u;
	cin.rpu = &parsed;
	assert(dovi_control_path(&cin, &cout) == 0);
	assert(cout.core3_op_mode == DOVI_CORE3_MODE_YCC_TUNNEL_RGB8);
	assert(cout.dm_bytes[70] == 4u); /* L1 + 2xL2 + L6, zero unsolicited L254 */

	cin.dst_format = DOVI_FORMAT_DOVI_LL;
	cin.use_ll_flag = true;
	assert(dovi_control_path(&cin, &cout) == 0);
	assert(cout.core3_op_mode == DOVI_CORE3_MODE_HDR10_RGB10);

	/* Intra-shot frame: scene_refresh_flag must drop to 0 */
	int rlen2 = dovi_hdr10plus_to_rpu(&hctx, &md, rpu2, sizeof(rpu2));
	assert(rlen2 > 40);
	assert(dovi_rpu_parse(&parser, rpu2, (size_t)rlen2,
			      DOVI_RPU_OPT_VERIFY_CRC, &parsed) == DOVI_RPU_OK);
	assert(parsed.dm.scene_refresh_flag == 0u);

	/* Hard scene cut (anchors changed + peak jump): scene_refresh_flag == 1 */
	md.anchors_10[2] = 750u;
	md.dist_val_01[8] = 40000u;
	int rlen3 = dovi_hdr10plus_to_rpu(&hctx, &md, rpu3, sizeof(rpu3));
	assert(rlen3 > 40);
	assert(dovi_rpu_parse(&parser, rpu3, (size_t)rlen3,
			      DOVI_RPU_OPT_VERIFY_CRC, &parsed) == DOVI_RPU_OK);
	assert(parsed.dm.scene_refresh_flag == 1u);

	/* 27-byte VSIF -> P8.1 RPU conversion (no L6) */
	dovi_hdr10plus_ctx_init(&hctx);
	int rlen_v = dovi_hdr10plus_to_rpu(&hctx, &md_vsif, rpu1, sizeof(rpu1));
	assert(rlen_v > 40);
	assert(dovi_rpu_parse(&parser, rpu1, (size_t)rlen_v,
			      DOVI_RPU_OPT_VERIFY_CRC, &parsed) == DOVI_RPU_OK);
	assert(parsed.dm.num_ext_blocks == 3u); /* L1 + 2xL2 */

	/*
	 * 2-window T.35 (153-bit secondary window geometry per ST 2094-40
	 * Table 1), 1-nit target scaling (1000 -> 10000000), 0-anchor knee
	 * (piecewise linear deg=1), and MDCV source_min/max_pq derivation
	 * from min_lum_10000 / max_lum when source_{min,max}_pq == 0.
	 */
	{
		uint8_t t35_2w[96];
		struct dovi_hdr10plus_md md2w;
		size_t bp = 0u;

		memset(t35_2w, 0, sizeof(t35_2w));
#define PUT_BITS(val, nbits) do { \
		for (unsigned int _i = 0; _i < (nbits); _i++) { \
			if (((uint32_t)(val) >> ((nbits) - 1u - _i)) & 1u) \
				t35_2w[bp >> 3] |= (uint8_t)(1u << (7u - (bp & 7u))); \
			bp++; \
		} \
	} while (0)
		PUT_BITS(0xb5u, 8);
		PUT_BITS(0x003cu, 16);
		PUT_BITS(0x0001u, 16);
		PUT_BITS(0x04u, 8);
		PUT_BITS(0x01u, 8);        /* app_ver = 1 */
		PUT_BITS(2u, 2);           /* num_windows = 2 */
		/* Window 1 geometry: exactly 153 bits (4*16+2*16+8+3*16+1) */
		for (unsigned int i = 0; i < 9u; i++)
			PUT_BITS(0x1234u, 16);
		PUT_BITS(0x55u, 8);
		PUT_BITS(1u, 1);
		PUT_BITS(1000u, 27);       /* 1000 nits in 1-nit units -> 10000000 */
		PUT_BITS(0u, 1);           /* targeted_actual_peak_flag = 0 */
		/* Window 0 luminance */
		PUT_BITS(40000u, 17);      /* 4000 nits */
		PUT_BITS(38000u, 17);
		PUT_BITS(36000u, 17);
		PUT_BITS(5000u, 17);       /* avg = 500 nits */
		PUT_BITS(1u, 4);           /* 1 distribution entry */
		PUT_BITS(99u, 7);
		PUT_BITS(40000u, 17);
		PUT_BITS(0u, 10);          /* fraction_bright_pixels */
		/* Window 1 luminance */
		PUT_BITS(20000u, 17);
		PUT_BITS(20000u, 17);
		PUT_BITS(20000u, 17);
		PUT_BITS(2000u, 17);
		PUT_BITS(0u, 4);
		PUT_BITS(0u, 10);
		PUT_BITS(0u, 1);           /* mastering_actual_peak_flag = 0 */
		/* Window 0 tone mapping: 0-anchor knee (deg=1) */
		PUT_BITS(1u, 1);           /* tone_mapping_flag = 1 */
		PUT_BITS(1200u, 12);       /* knee_x */
		PUT_BITS(600u, 12);        /* knee_y (non-identity slope!) */
		PUT_BITS(0u, 4);           /* num_anchors = 0 */
		PUT_BITS(0u, 1);           /* color_sat_flag = 0 */
		/* Window 1 tone mapping */
		PUT_BITS(0u, 1);
		PUT_BITS(0u, 1);
#undef PUT_BITS
		assert(dovi_hdr10plus_parse_t35(t35_2w, (bp + 7u) >> 3, &md2w) == 0);
		assert(md2w.target_display_max_lum_0001 == 10000000u);
		assert(md2w.maxscl_01[0] == 40000u && md2w.avg_maxrgb_01 == 5000u);
		assert(md2w.tone_mapping_flag && md2w.num_anchors == 0u);
		assert(md2w.knee_x_12 == 1200u && md2w.knee_y_12 == 600u);

		/* Only SEI 137 min_lum_10000 / max_lum populated (source_*_pq = 0) */
		md2w.has_mdcv = true;
		md2w.min_lum_10000 = 50u;   /* 0.005 nit -> ~62 PQ12 */
		md2w.max_lum = 4000u;       /* 4000 nit -> ~3696 PQ12 */
		dovi_hdr10plus_ctx_init(&hctx);
		int rlen_2w = dovi_hdr10plus_to_rpu(&hctx, &md2w, rpu1, sizeof(rpu1));
		assert(rlen_2w > 40);
		assert(dovi_rpu_parse(&parser, rpu1, (size_t)rlen_2w,
				      DOVI_RPU_OPT_VERIFY_CRC, &parsed) == DOVI_RPU_OK);
		/* Derived source_min_pq (~62) and source_max_pq (~3696) */
		assert(parsed.dm.source_min_pq >= 55u && parsed.dm.source_min_pq <= 70u);
		assert(parsed.dm.source_max_pq >= 3690u && parsed.dm.source_max_pq <= 3705u);
		/* 0-anchor knee must produce non-neutral L2 trim */
		assert(parsed.dm.ext_blocks[1].level == 2u);
		uint16_t l2_slope = ((uint16_t)parsed.dm.ext_blocks[1].payload[2] << 8) |
				    parsed.dm.ext_blocks[1].payload[3];
		uint16_t l2_offset = ((uint16_t)parsed.dm.ext_blocks[1].payload[4] << 8) |
				     parsed.dm.ext_blocks[1].payload[5];
		assert(l2_slope != 2048u || l2_offset != 2048u);
	}
}

int main(void)
{
	test_mel_and_caching();
	test_profile5_mmr_and_ext_blocks();
	test_pq_and_8bit_promotion();
	test_ctrl_edge_cases();
	test_vsem_trims_and_g2l();
	test_hdr10plus_to_p81_rpu();
	printf("dovi_selftest: all checks passed\n");
	return 0;
}
