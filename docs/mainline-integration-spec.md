# Clean-Room Dolby Vision Engine & Mainline Linux Integration Spec

## 1. Scope & Provenance

This document records the directly observed behavior of `dovi.ko`
(`5.15_2.6_dovi_patched_fix_fel.ko`, SHA-256
`f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`) and the
Amlogic GPL display driver (`amdv_hw.c`, `amdv.h`, `dolby_vision.h`), maps
those findings to the clean-room C11 implementation in `include/` and `src/`,
and specifies the mainline Linux (`../linux-ugoos-am6b`) integration boundary
for the Ugoos AM6B+ (Amlogic S922X-J / G12B).

Directly observed facts (disassembly, GPL kernel driver, test vectors) are kept
separate from open integration items and hypotheses.

## 2. Clean-Room C Engine (`include/`, `src/`)

| File | Responsibility | Verified ABI / Invariants |
| --- | --- | --- |
| `include/dovi_abi.h` | Hardware register & composer ABI structs | `_Static_assert`: `rpu_ext_config_fixpt_main` = `0x708`, `composer_reg_ipcore` = `0x2b4`, `dm_reg_ipcore1` = `0x6c`, `dm_reg_ipcore2` = `0x60`, `dm_reg_ipcore3` = `0x68`, `dm_lut_ipcore` = `0x1400`, `md_reg_ipcore3` = `0x804`, `hdr10_infoframe` = `29` |
| `include/dovi_rpu.h`, `src/dovi_rpu.c` | Framing, H.265 `00 00 03` strip, MPEG-2 CRC-32 (`0x04c11db7`), RPU header/mapping/NLQ/DM parser, `detect_MEL`, 1,800-byte composer config & 71-byte+TLV DM serializers | Exact match on all fields of retained 140-byte Profile 7 FEL vector (`SHA-256 bc4b8e80...`, CRC `0xfa8325a0`, `libdovi 3.4.0` `observed.json`), MEL auto-detection, Profile 5 MMR+IPT, L1/L2/L3/L4/L5/L6/L11/L254/L255, `use_prev_vdr_rpu_flag` cache, bounds-checked against truncation/overflow |
| `include/dovi_ctrl.h`, `src/dovi_ctrl.c` | ST 2084 PQ12↔Q18 (`10000 * 2^18`), VSVDB v0/v1/v2 parser, 31B Dolby & 28B HDMI 1.4b VSIF builder, CTA-861.3 HDR10 InfoFrame builder, Core 1/2/3 register & LUT synthesis | 8→10 bit BL/EL promotion, 30-bit poly / 40-bit MMR / 24-bit FEL NLQ packing, exact `CreateToneCurve` identity LUT (`0x08001000` + linear ramp), clean-room Hermite LLDV/HDR10 tone curve, exact `md_reg_ipcore3` LE word packing |

Build and test:

```sh
nix develop --command make all test
nix develop --command uv run --locked python -m unittest discover -s tests -v
```

## 3. Observed Amlogic S922X-J / G12B Hardware Pipeline

Directly observed from `amdv_hw.c` and `dovi.ko` (`commit_reg`, `dmKs2dmreg_core3`):

1. **Core 1A (Video Composer + Input DM):**
   - `AMDV_CORE1A_REG_START + 1` = `0x70 | bypass_flag`
     (`bit 0`: bypass composer, `bit 1`: bypass CSC, `bit 2`: bypass CVM,
     `bit 3`: `el_41_mode` for half-resolution EL such as 1080p EL + 4K BL).
   - `AMDV_CORE1A_REG_START + 6 + [0..26]` ← `dm_reg_ipcore1` (27 × `u32`).
   - `AMDV_CORE1A_REG_START + 6 + 44 + [0..172]` ← `composer_reg_ipcore` (173 × `u32`).
   - `AMDV_CORE1A_REG_START + 3` = `1` (latch registers).
   - `AMDV_CORE1A_DMA_CTRL` / `AMDV_CORE1A_DMA_PORT` ← `dm_lut_ipcore` (1,280 × `u32`,
     four-word reverse-endian when `lut_endian` is set).
2. **Core 2 (OSD / Graphics DM):**
   - Programs `dm_reg_ipcore2` (24 × `u32`) and `dm_lut2` (1,280 × `u32`) to map
     SDR/HDR OSD graphics into the blended IPT/VPP domain.
3. **Core 3 (Output DM + HDMI Metadata Tunneling):**
   - `CORE3_SWAP_CTRL6` = `0x10000000` (UV swap) for TV-led tunneling modes; `0` otherwise.
   - `CORE3_REG_START + 1` = operating mode:
     - `5`: YCC 12-bit tunneled over RGB 8-bit 4:4:4 (TV-led Profile 7 / 8.1)
     - `1`: IPT 12-bit tunneled over RGB 8-bit 4:4:4 (TV-led Profile 5)
     - `0`: IPT 12-bit 4:4:4 bypass (LLDV)
     - `2`: HDR10 RGB 10-bit 4:4:4 PQ
     - `3` / `4`: SDR RGB 10-bit / 8-bit
   - `CORE3_REG_START + 6 + [0..25]` ← `dm_reg_ipcore3` (26 × `u32`).
   - `CORE3_REG_START + 0x24 + [0..md_reg3.size - 1]` ← `md_reg_ipcore3.raw_metadata[]`,
     zero-padded through `MAX_CORE3_MD_SIZE + 1`.
   - **Key silicon property:** Core 3 hardware performs the HDMI metadata
     packetization, CRC, scrambling, and RGB8 pixel-LSB embedding in silicon.
     Software supplies only the unpacked DM byte sequence via `md_reg3`.
   - `CORE3_REG_START + 3` = `1` (metadata program done); `CORE3_SWAP_CTRL0` = `1` (enable).
4. **VPP Routing & HDMI Signaling:**
   - `VPP_AMDV_CTRL` & `VPP_MATRIX_CTRL`: post-matrix bypassed for TV-led RGB8
     tunneling; enabled with `dm_reg3.rgb2yuv_*` for LLDV YCbCr 4:2:2.
   - HDMI TX (`dw-hdmi`): emits 8-bit full-range RGB 4:4:4 wire format with
     Dolby 31-byte VSIF (OUI `0x00D046`) or legacy 28-byte HDMI 1.4b VSIF
     (OUI `0x000C03`) for TV-led; or 12-bit YCbCr 4:2:2 / RGB with Dolby VSIF
     (`PB4.bit1 = 1`) for LLDV.

## 4. Mainline Linux Integration Architecture (`../linux-ugoos-am6b`)

To bring clean-room TV-led Dolby Vision and Profile 7 FEL onto mainline Linux
(`v7.2.11`+ in `../linux-ugoos-am6b`), the kernel work splits cleanly into four
bounded layers:

1. **VDEC RPU Extraction (`drivers/staging/media/meson/vdec/`):**
   - Extract HEVC `NAL_UNIT_UNSPEC62` (`0x7c 0x01 0x19`) RPU packets from the
     bitstream (and dual-layer EL HEVC stream for Profile 7) and attach them as
     per-frame sideband metadata (or V4L2/DRM blob) synchronized by PTS/frame ID.
   - Preserve 10-bit BL and 10-bit EL decoded planes (VD1 + VD2) without 8-bit
     truncation.
2. **DRM/KMS Dolby Vision Plane & Connector Properties (`drivers/gpu/drm/meson/`):**
   - Parse sink EDID VSVDB (`dovi_parse_vsvdb`) in `meson_dw_hdmi` / `dw-hdmi`
     to advertise TV-led and LLDV capabilities.
   - Expose per-frame RPU metadata blob + DV output mode property (TV-led /
     LLDV / HDR10) on the video plane / CRTC.
   - On atomic commit / VSYNC, invoke `dovi_rpu_parse()` + `dovi_control_path()`
     to synthesize `comp_reg`, `dm_reg1`, `dm_lut1`, `dm_reg3`, `md_reg3`, and
     `vsif_buf`, and write them atomically via G12B RDMA/VSYNC registers.
3. **VD1 + VD2 Dual-Layer FEL Blending (`drivers/gpu/drm/meson/meson_viu.c`):**
   - Program VD1 (BL) and VD2 (EL, with `el_41_mode` when half-res) into
     Core 1A composer inputs (`AMDV_PATH_SWAP_CTRL1/2`, `VPP_AMDV_CTRL`).
4. **HDMI TX Signaling (`drivers/gpu/drm/bridge/synopsys/dw-hdmi.c`):**
   - Transmit the generated Dolby VSIF (31B) or HDMI 1.4b VSIF (28B) in the
     VSI InfoFrame slot without triggering a mode-set flicker, and switch the
     HDMI CSC/bus format to 8-bit RGB 4:4:4 (TV-led) or 12-bit YCbCr 4:2:2 (LLDV).

## 5. Open Work Tracker

Tracked items remaining across both repositories (no work lost; ready to tackle
incrementally):

### A. `dovi-ko-reverse-eng` (Clean-Room Engine & Hardware Verification)
- [x] **Real-world studio RPU & live EDID VSVDB cross-check (read-only SSH):**
      Verified against live LG OLED EDID VSVDB (`eb0146d000480a7e86607694`) and
      7 studio streams (Profile 7 MEL, Profile 8.1, Profile 5 with 9-pivot
      curves + CMv4.0 L3/L8/L9/L11/L254) field-for-field against `libdovi 3.4.0`.
- [x] **DMv2.9 / DMv4.0 trims & SDR/HLG `g_2_l` LUTs:** Added L1 + L3 offset +
      L2/L8 trim extraction (`dovi_extract_trim_params`, `dovi_fill_tm_lut_ext`)
      and ITU-R BT.1886 SDR + BT.2100 HLG `g_2_l` LUTs (`dovi_fill_g2l_lut`).
- [x] **VSEM (HDMI 2.1 EMP) packetizer/unpacker:** Implemented `dovi_vsem_pack`
      and `dovi_vsem_unpack` matching `vsem_unpack` (31-byte EMP packets,
      MPEG-2 CRC-32 check).
- [ ] **Live CoreELEC single-frame register dump cross-check:** Capture live
      Core 1 / Core 3 register dumps during brief playback (`debug_dolby_frame=5`,
      `debug_dolby=0x50`) once TV wake via CEC is convenient, and diff
      word-for-word against `dovi_control_path()`.
- [ ] **Profile 7 explicit spatial resampling filters & differential
      `linear_interp_flag`:** Add if encountered in real streams.

### B. `../linux-ugoos-am6b` (Mainline Linux Port & Boot Bring-Up)
- [x] **Kernel-side G12B Dolby Vision driver, VD2 FEL plane & VDEC prep (Patches `0055`–`0061`):**
      Integrated clean-room `meson_dovi_rpu.c`, `meson_dovi_ctrl.c`, and
      `meson_dovi_hw.c` (`CONFIG_DRM_MESON_DOVI`) into `drivers/gpu/drm/meson/`
      with G12A/G12B Core 1A/2A/3 VCBUS programming, Core 1A soft reset,
      `DOVI_OUTPUT_MODE` and `DOVI_RPU_METADATA` CRTC properties, EDID VSVDB
      parsing (v0/v1/v2 for any sink), VSYNC commit, zero-CSC/zero-dither
      TV-LED `RGB888_1X24` and LLDV `UYVY12_1X24` HDMI bus negotiation,
      `dw-hdmi` raw VSI + AVI/DRM InfoFrame coordination (`0055`, `0058`),
      `meson-vdec` `HEVC_SEI_DAT` + per-frame `HEVC_AUX_DATA_SIZE` reset
      (`0060`), and G12A/G12B `meson_vd2_el_plane` VD2 overlay plane routing
      Profile 7 FEL enhancement-layer buffers directly into Core 1A composer
      (`0061`). Verified with `checkpatch.pl --strict`, `W=1` (`=y` and `=n`),
      `--fuzz=0` apply (61 patches), host bit-exact `memcmp` parity
      (`tests/test-meson-dovi.py`, 19 vectors), ARM64 smoke-test tool
      (`tools/dovi-drm-test.c`), boot-readiness `.config` hardening
      (`STMMAC_PLATFORM=y`, `PSTORE_RAM/CONSOLE=y`, SquashFS LZ4/LZO/XZ/ZSTD),
      and full ARM64 kernel + module + `CHECK_DTBS=y` build.
- [ ] **First boot test on real Ugoos AM6B+ hardware** (currently built and
      verified in Colima with 61-patch series, awaiting user approval / SD or
      USB boot plan — never touch live CoreELEC boot files without explicit
      approval).
- [ ] **Userspace/VDEC dual-layer FEL playback & RDMA refinement:** Add
      optional 10-bit AFBC / P010 support on VD2 if dual-instance `meson-vdec`
      delivers compressed/10-bit EL surfaces, optional kernel-side UNSPEC62
      RPU extraction if players don't supply `DOVI_RPU_METADATA` from
      demuxer, and RDMA-assisted VSYNC register writes if hardware testing
      shows timing sensitivity.
- [ ] **Upstream submission polish:** Verify `meson-g12b-ugoos-am6b-plus.dts`,
      `dw-hdmi` deep color / flicker-free HDR InfoFrame patches, and
      `meson-vdec` 10-bit HEVC patches against latest `linux-next` once
      hardware boot logs are collected.
