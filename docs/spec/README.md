# Clean-Room Dolby Vision & Amlogic G12A/G12B Open Technical Specification

This 4-part specification documents the undocumented hardware, fixed-point color-management, bitstream, and HDMI signaling contracts recovered via clean-room reverse engineering of `dovi.ko` (`5.15_2.6_dovi_patched_fix_fel.ko`, SHA-256 `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`), public Amlogic GPL display sources (`amdv_hw.c`, `amcsc.c`, `set_hdr2_v0.c`, `video.c`, `hdmi_tx_hw.c`), and live MMIO/HDMI hardware bring-up on the **Ugoos AM6B+** (`Amlogic S922X-J` / `G12B`) connected to an **LG OLED** display.

---

## 1. Specification Parts

1. **[01-rpu-bitstream-and-composer.md](01-rpu-bitstream-and-composer.md) — RPU Bitstream, DM Extension Blocks, and Composer Hardware Model**
   - HEVC `UNSPEC62` / Amlogic framing, `0x00 0x00 0x03` emulation-prevention stripping, RBSP stop bit, and MPEG-2 CRC-32 (`0x04c11db7`).
   - Bit-exact `rpu_data_header()`, 16-slot `use_prev_vdr_rpu_flag` history cache, polynomial/MMR mapping, FEL NLQ, and `detect_MEL`.
   - `vdr_dm_data_payload()`, CMv2.9/CMv4.0 extension block alignment rules (`L1..L6, L8, L9, L11, L254, L255`), 71-byte+TLV DM serializer, 1,800-byte composer ABI (`0x708`), 8->10-bit BL/EL promotion, and 173-word Core 1A `comp_reg` (`0x2b4`).
2. **[02-display-management-and-luts.md](02-display-management-and-luts.md) — Fixed-Point Display Management, LMS Crosstalk, and LUTs**
   - Unified 12-bit **4%-crosstalk (`c = 1311/32768`) `ICtCp_DM`** VPP blending architecture across Video (Core 1A) and Graphics (Core 2A).
   - RPU `0%`-CT HPE LMS -> Q15 `CT(0.04)` Core 1A `a2b`, Profile 5 `IPTPQc2` `CT(0.04)*CT(0.02)^{-1}` conversion, Core 2A Q15 BT.709 `a2b`, TV-LED `mode=5` `RE_CT2RIGHT(1311,655)` -> `2%`-CT IPT Core 3 output, and `DE_CT2LEFT(1311)` + VSVDB target-primary gamut derivation for LLDV/HDR10/SDR.
   - Canonical fixed-point `3x3` matrices, `dm_reg1[27]` (`s_range` `signal_full_range_flag` vs `frame_fmt` `off_y == 0` split), `dm_reg2[24]`, ST 2084 PQ12<->Q18, exact `16*i` identity `tm_lut_i` (`word[255] = 0x07fc0ff0`), `BT.1886`/`HLG` `g_2_l` LUTs, trim-aware Hermite tone mapping, and per-mode `eotf_param1/2` across `dm_reg3[26]`.
3. **[03-hdmi-interface-tvled-and-lldv.md](03-hdmi-interface-tvled-and-lldv.md) — HDMI Interface: VSVDB, VSIF/VSEM, TV-LED Tunneling, LLDV, and HDR10**
   - EDID VSVDB v0 (`22 B`), v1 (`12 B` / `15 B`), and v2 (`12 B`) capability, PQ luminance, and Q26 primary decoding.
   - 31-byte Dolby OUI (`0x00D046`, `PB4=0x02/0x03, PB5=0, PB6=0`) vs 28-byte legacy HDMI 1.4b (`0x000C03`) VSIF construction, G12A/G12B direct byte `dw-hdmi` MMIO (`0xff600000`), every-frame `FC_DATAUTO1=0, FC_DATAUTO2=0x10` in-place VSIF scheduling, and AVI (`FC_AVICONF3=0x00`) / DRM InfoFrame coordination.
   - TV-LED `mode=5` `[11:4]->[9:2]` RGB8 pixel-LSB tunneling over G12A/G12B's YUV444-wired VPU->`dw-hdmi` bus (`yuv_input_bus_wired`: `TX_INVID0 = 0x09`, `VP_PR_CD = 0x00`, `VP_CONF = 0x46`, `GCP_AUTO = 1`, `A_VIDPOLCFG = 0x1a`, `MC_FLOWCTRL = 0x00`, RGB Full AVI), `GenerateOutputMd` (`dovi_build_output_dm`) 12-bit 4:2:2 (`dm_bytes[62] = 1`) full-range IPT + inverse `CT(0.02)^{-1}` (`{17080, -348}`) + leading-`L1` synthesis without unsolicited CMv2.9 `L254` (`<= 509 B`), `md_reg3` LE32 framing, LLDV YUV422/RGB444, HDMI 2.1 31-byte VSEM EMP framing, and BT.2020+D65 CTA-861.3 HDR10 InfoFrame generation.
4. **[04-amlogic-g12-vpu-and-ip-cores.md](04-amlogic-g12-vpu-and-ip-cores.md) — Amlogic G12A/G12B VPU & Dolby IP Core 1A / 2A / 3 Programming Guide**
   - VCBUS/physical register map (`0xff900000`), `VIU_SW_RESET`, 1st-frame `DOLBY_PATH_CTRL` unbypass before LUT DMA + 2-VSYNC reload, `CORE1A/2A_DMA_CTRL = 0x1401` retention, `VPP_DOLBY_CTRL` (`0x1d93` `BIT(14)` 12->10 truncation quirk), `VPP_CLIP_MISC0/1` (`0x1dd9`/`0x1dda` vs `VPP_VLTI_CTRL` `0x1d99 = 0`), `VD1/VD2/OSD1_HDR2_CTRL` (`0x0001c040` + `0x383b/c, 0x388b/c, 0x38db/c = 0`), `G12_VD1/VD2_IF0_GEN_REG3` (`0x3216`/`0x3236`), `AFBC_VD_CFMT_CTRL` (`0x1aeb`/`0x318b = 0x10310c11`), write-only `0x3d6d` & `0x1dde`, and 3×8-bit `0x3968` vs 3×10-bit `0x1d69` dummy black registers.
   - Post-`VIU_OSD_BLEND0` (`osb_blend0_size`) Core 2A sizing (`CORE2A_SWAP_CTRL4 = 0x00100010` for `gh > 1440`), per-VSYNC `< 6 µs` Core 3 TV-LED tunnel FIFO re-arm (`+5=7/+4=4->2/+2=1 ... +3=1`, `CORE3_REG4 = 0x4` vs `0x6`), 4-word reverse-endian LUT DMA streaming, LLDV YUV422 VPP GBR->YUV post-matrix (`VPP_MATRIX_CLIP 0x1dde`, `VPP_MATRIX_CTRL` `[10:8]=0` bank select), 8-bit TV-LED VPU tunnel pin-shift (`0x271b=0x8e, 0x2743=0x408, 0x27fc=0x10`) vs `>8b` zero-dither (`0x27fc=0x0c`), and `VD2` FEL plane routing.

---

## 2. Provenance Taxonomy and Live Silicon Verification Matrix

Every section and table in Parts 1–4 carries an explicit provenance tag:
- **`[VERIFIED-HW]`:** Directly verified on live Ugoos AM6B+ (`S922X-J` / `G12B`) running mainline Linux `v7.2.11` (zero proprietary `dovi.ko`) driving an LG OLED TV (`root@10.11.0.22`: 682-register CoreELEC Golden-Oracle + mainline `/dev/mem` snapshots, `0x70` `dm_lut`/`dm_reg` dumps, and live optical captures `IMG_0694.jpg`, `IMG_0695.jpg`, `IMG_0699.jpg`, `IMG_0704.jpg`, `IMG_0705.jpg`).
- **`[OBSERVED-KO]`:** Directly observed in ARM64 disassembly of `5.15_2.6_dovi_patched_fix_fel.ko`, CoreELEC `recovered-kernel.elf`, and/or Amlogic GPL kernel sources, and verified bit-exact across C11 (`include/`, `src/`), `#![no_std]` Rust (`rust/dovi-core/`), and `drm/meson` (`patches/linux/0055..0066`) unit/differential tests.
- **`[INFERRED]`:** Clean-room mathematical reconstruction (e.g., 33-pt BT.1886 / HLG anchor tables, cubic Hermite PQ roll-off replacing proprietary `CreateToneCurve`, and fallback `avg_pq = (min_pq + max_pq)/2` when synthesizing output DM `L1`) or RTL write-only/clocking hypothesis.

### Current Subsystem Verification Status (`Ugoos AM6B+` `v7.2.11` + `LG OLED`)

| Subsystem / Path | Provenance | Verification Evidence & Current Status |
| --- | --- | --- |
| Sink EDID VSVDB v2, G12B `dw-hdmi` Direct Byte MMIO (`0xff600000`), & 31B Dolby VSIF (`PB4=0x02/0x03`) | **`[VERIFIED-HW]`** | **LIVE LG OLED VISUAL PASS:** `eb0146d000480a7e86607694`, `TX_INVID0=0x09`, `VP_PR_CD=0x00`, `VP_CONF=0x46`, `GCP_AUTO=1`, `A_VIDPOLCFG=0x1a`, `PB4..PB6 = 02/03 00 00`, `FC_DATAUTO0..2 = 08 00 10`, and `FC_AVICONF3 = 0x00`. |
| TV-LED Standard Mode (`mode=5`, CMv2.9 & CMv4.0: `ICtCp_DM` -> `2%`-CT 4:2:2 IPT, `CT(0.02)^{-1}` `md_reg3`, `< 6 µs` per-VSYNC Core 3 re-arm, `0x8e/0x408/0x10` + `TX_INVID0=0x09`) | **`[VERIFIED-HW]`** | **LIVE LG OLED VISUAL PASS (`IMG_0704.jpg` CMv2.9 & `IMG_0705.jpg` CMv4.0):** Crisp LG `[Dolby Vision]` badge, accurate SMPTE color bars, smooth 8-step PQ ramp, razor-sharp 4K Core 2A OSD (`CORE3_REG4 = 0x4`, `VPP_VLTI_CTRL 0x1d99 = 0`, `OSD1_HDR2_MATRIXI/O 0x38db/c = 0`). |
| LLDV YUV422 4K60 (`mode=2`, `DIAG_CTRL=0x20`, VSVDB `b2a` + `DE_CT2LEFT`, `eotf_param1/2`, VPP `0x1dde`, `UYVY12_1X24` `1.0x` TMDS) | **`[VERIFIED-HW]`** | **LIVE LG OLED VISUAL PASS (`IMG_0694.jpg`/`IMG_0695.jpg`):** Bit-exact match with Golden `lldv-yuv422.json` across HDMI, VPU (`0x02/0x09/0x0c`), VPP (`0x1d5f=1, 0x1d93=0x40ca`), and Core 3 (`0xa7/0x0dfc4017`, `0x4a411cc5`, `0x3616=0x10000`). Optional `LLDV RGB444` (`0x03`) is `[OBSERVED-KO]`. |
| Dual-Plane Profile 7 FEL (`4K` `VD1` BL + `1080p` `VD2` EL -> Core 1A Composer + Core 2A OSD) | **`[VERIFIED-HW]`** | **LIVE LG OLED VISUAL PASS:** 721/721 frames @ 60 Hz (`DOLBY_PATH_CTRL=0x8`, `0x3301=0x78`, `0x33f3=0x37`, `0x3236=0x35`, `CORE3_IN_CSC_CRC` `0x5a -> 0x44`); `AFBC_VD_CFMT_CTRL = 0x10310c11` `[VERIFIED-HW]` in Golden JSONs & source-verified in `0063`. |
| DV -> HDR10 Output (`mode=2`, `DIAG_CTRL=0`, BT.2020+D65 CTA-861.3 DRM InfoFrame, BT.2020 AVI) & VSEM EMP | **`[VERIFIED-HW]`** / **`[OBSERVED-KO]`** | **LIVE LG OLED VISUAL PASS** for DV->HDR10 (LG `[HDR]` badge, BT.2020 PQ bars, Core 2A OSD, 18/18 DRM primary bytes bit-exact); HDMI 2.1 VSEM EMP framing `[OBSERVED-KO]`. |
| Core 1A (`dm_reg1`), Core 2A (`dm_reg2`, `CORE2A_SWAP_CTRL4 = 0x100010` @ 4K), Write-Only VPP Matrices, & SDR Teardown | **`[VERIFIED-HW]`** | **LIVE LG OLED VISUAL PASS:** 27/27 `dm_reg1`, 23/23 `dm_reg2`, `tm_lut_i[255]=0x07fc0ff0`, `DMA_CTRL=0x1401`, `VPP_CLIP_MISC0/1 = 0x1dd9/0x1dda`, and clean SDR teardown (`0x3d6d \|= BIT(0)`, `0x3968=0x00108080`, `0x1d69=0x04080200`, `0x1d93=0x4000`). |
| RPU Parser, CRC-32, Extension Blocks, `comp_reg[173]`, `detect_MEL` | **`[VERIFIED-HW]`** / **`[OBSERVED-KO]`** | Bit-exact match against `dovi.ko`, `libdovi 3.4.0`, Golden `tv-led{,-fel}-dv-dump.txt`, and live CMv2.9 / CMv4.0 / P7 FEL playback on AM6B+ across C11, `#![no_std]` Rust, and `drm/meson`. |
| 33-pt BT.1886/HLG `g_2_l` & Hermite + L2/L8 Trim Tone-Mapping Curve | **`[INFERRED]`** (math) / **`[VERIFIED-HW]`** (visual) | Clean-room fixed-point curves (`pq12_to_l(20)=0xa7, pq12_to_l(3030)=0x0dfc4017` `[VERIFIED-HW]`) visually verified end-to-end on LG OLED across TV-LED (Core 2A OSD), LLDV-YUV422, and DV->HDR10. |

---

## 3. Verified Hardware & Software ABI Struct Sizes

All three implementations—userspace C11 (`include/dovi_abi.h`), `#![no_std]` Rust (`rust/dovi-core/`), and mainline Linux `drm/meson` (`drivers/gpu/drm/meson/meson_dovi.h`)—enforce identical compile-time `_Static_assert` / `const assert!` layout invariants:

| ABI Structure | Byte Size (Hex / Dec) | Word Count | Hardware Target / Consumer | Spec Reference |
| --- | --- | ---: | --- | --- |
| `dovi_rpu_ext_config_fixpt_main` | `0x0708` (`1,800 B`) | — | RPU parser -> composer packer (`nlq_method_idc` @ `0x49c`) | Part 1 §1.5 |
| `dovi_composer_reg_ipcore` | `0x02b4` (`692 B`) | `173 * u32` | Core 1A `0x3332 .. 0x33de` | Part 1 §1.5 |
| `dovi_dm_reg_ipcore1` | `0x006c` (`108 B`) | `27 * u32` | Core 1A `0x3306 .. 0x3320` | Part 2 §2.3 |
| `dovi_dm_reg_ipcore2` | `0x0060` (`96 B`) | `24 * u32` | Core 2A `0x3406 .. 0x341d` | Part 2 §2.3 |
| `dovi_dm_reg_ipcore3` | `0x0068` (`104 B`) | `26 * u32` | Core 3 `0x3606 .. 0x361f` | Part 2 §2.5 |
| `dovi_dm_lut_ipcore` | `0x1400` (`5,120 B`) | `1,280 * u32` | Core 1A `0x33ff` / Core 2A `0x343f` (4-word reverse DMA) | Part 2 §2.4, Part 4 §4.3 |
| `dovi_md_reg_ipcore3` | `0x0804` (`2,052 B`) | `512 + 1 u32` | Core 3 `0x3624 ..` (zero-padded through `129` words) | Part 3 §3.3, Part 4 §4.3 |
| `dovi_hdr10_infoframe` | `0x001d` (`29 B`) | `29 * u8` | `dw-hdmi` DRM InfoFrame (`30 B` on wire with checksum) | Part 3 §3.6 |

---

## 4. Public Standards Boundary

Per [../dzh-etsi-applicability.md](../dzh-etsi-applicability.md), public **ETSI GS CCM 001 V1.1.1 (2017-02)** is retained strictly as a composing-metadata and baseband DM semantic cross-check (Clauses 5.3–6.4), **not** as an RPU wire-header grammar (`rpu_data_header()` bit syntax is grounded in `dovi.ko` disassembly and US10701399B2 Annex A.1.3). All vendor binaries and media captures remain isolated in git-ignored `artifacts/`.
