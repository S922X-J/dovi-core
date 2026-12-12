/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
/*
 * Clean-room integer-only SMPTE ST 2094-40 (HDR10+) parser and
 * Dolby Vision Profile 8.1 (CMv2.9) RPU synthesizer.
 */

#ifndef DOVI_HDR10PLUS_H
#define DOVI_HDR10PLUS_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define DOVI_HDR10PLUS_MAX_DIST       15u
#define DOVI_HDR10PLUS_MAX_ANCHORS    15u
#define DOVI_HDR10PLUS_VSIF27_LEN     27u
#define DOVI_HDR10PLUS_MAX_RPU_BYTES  384u

/* Parsed Window-0 ST 2094-40 metadata (from ITU-T T.35 SEI or 27-byte VSIF) */
struct dovi_hdr10plus_md {
	uint32_t target_display_max_lum_0001; /* 0.0001-nit units (27-bit) */
	uint32_t maxscl_01[3];                /* 0.1-nit units (17-bit) */
	uint32_t avg_maxrgb_01;               /* 0.1-nit units (17-bit) */
	uint8_t  num_dist;                    /* 0..15 */
	uint8_t  dist_pct[DOVI_HDR10PLUS_MAX_DIST];    /* 0..100 */
	uint32_t dist_val_01[DOVI_HDR10PLUS_MAX_DIST]; /* 0.1-nit units */
	bool     tone_mapping_flag;
	uint16_t knee_x_12;                   /* 0..4095 */
	uint16_t knee_y_12;                   /* 0..4095 */
	uint8_t  num_anchors;                 /* 0..15 */
	uint16_t anchors_10[DOVI_HDR10PLUS_MAX_ANCHORS]; /* 0..1023 */
	bool     color_sat_flag;
	uint8_t  color_sat_weight;            /* 0..63 (units of 1/8) */

	/* Optional static HDR10 mastering/CLL metadata (SEI 137 / SEI 144) */
	bool     has_mdcv;
	bool     has_cll;
	uint16_t source_min_pq;               /* 0..4095 */
	uint16_t source_max_pq;               /* 0..4095 */
	uint16_t max_cll;                     /* nits */
	uint16_t max_fall;                    /* nits */
	uint16_t min_lum_10000;               /* 0.0001-nit units (L6) */
	uint16_t max_lum;                     /* nits (L6) */
};

/* Stateful shot-hysteresis and intra-shot EMA smoothing context */
struct dovi_hdr10plus_ctx {
	bool     valid;
	uint16_t prev_min_pq;
	uint16_t prev_max_pq;
	uint16_t prev_avg_pq;
	uint16_t ema_avg_pq;
	uint16_t ema_max_pq;
	uint8_t  prev_num_anchors;
	uint16_t prev_anchors_10[DOVI_HDR10PLUS_MAX_ANCHORS];
};

void dovi_hdr10plus_ctx_init(struct dovi_hdr10plus_ctx *ctx);

/* Parse raw ITU-T T.35 ST 2094-40 payload (starting with B5 00 3C 00 01 04) */
int dovi_hdr10plus_parse_t35(const uint8_t *buf, size_t len,
			     struct dovi_hdr10plus_md *out);

/* Parse 27-byte CTA-861 HDR10+ VSIF payload (OUI 8B 84 90 App Ver 1) */
int dovi_hdr10plus_parse_vsif27(const uint8_t buf[DOVI_HDR10PLUS_VSIF27_LEN],
				struct dovi_hdr10plus_md *out);

/* Pack 27-byte CTA-861 HDR10+ VSIF payload for native HDR10+ sinks */
int dovi_hdr10plus_pack_vsif27(const struct dovi_hdr10plus_md *md,
			       uint8_t out[DOVI_HDR10PLUS_VSIF27_LEN]);

/*
 * Synthesize a CMv2.9 Dolby Vision Profile 8.1 RPU (0x19 .. CRC32 .. 0x80 with
 * H.265 00 00 03 emulation prevention). Returns encoded byte length or < 0.
 */
int dovi_hdr10plus_to_rpu(struct dovi_hdr10plus_ctx *ctx,
			  const struct dovi_hdr10plus_md *md,
			  uint8_t *out, size_t out_cap);

#ifdef __cplusplus
}
#endif

#endif /* DOVI_HDR10PLUS_H */
