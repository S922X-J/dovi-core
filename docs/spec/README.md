# Clean-Room Dolby Vision & Amlogic G12A/G12B Open Technical Specification

This 4-part specification documents the undocumented hardware, fixed-point color-management, bitstream, and HDMI signaling contracts recovered via clean-room reverse engineering of `dovi.ko` (`5.15_2.6_dovi_patched_fix_fel.ko`, SHA-256 `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`), public Amlogic GPL display sources (`amdv_hw.c`, `amcsc.c`, `set_hdr2_v0.c`, `video.c`, `hdmi_tx_hw.c`), and live MMIO/HDMI hardware bring-up on the **Ugoos AM6B+** (`Amlogic S922X-J` / `G12B`) connected to an **LG OLED** display.

---

## 1. Specification Parts

1. **[01-rpu-bitstream-and-composer.md](01-rpu-bitstream-and-composer.md) — RPU Bitstream, DM Extension Blocks, and Composer Hardware Model**
   - HEVC `UNSPEC62` / Amlogic framing, `0x00 0x00 0x03` emulation-prevention stripping, RBSP stop bit, and MPEG-2 CRC-32 (`0x04c11db7`).
   - Bit-exact `rpu_data_header()`, 16-slot `use_prev_vdr_rpu_flag` history cache, polynomial/MMR mapping, FEL NLQ, and `detect_MEL`.
   - `vdr_dm_data_payload()`, CMv2.9/CMv4.0 extension block alignment rules (`L1..L6, L8, L9, L11, L254, L255`), 71-byte+TLV DM serializer, 1,800-byte composer ABI (`0x708`), 8->10-bit BL/EL promotion, and 173-word Core 1A `comp_reg` (`0x2b4`).
2. **[02-display-management-and-luts.md](02-display-management-and-luts.md) — Fixed-Point Display Management, LMS Crosstalk, and LUTs**
   - Unified 12-bit **4%-crosstalk (`CT(0.04)`)** VPP IPT blending architecture across Video (Core 1A) and Graphics (Core 2A).
   - Profile 5 `IPTPQc2` `CT(0.04)*inv(CT(0.02))` Core 1A input conversion and TV-LED `mode=5` `CT(0.02)*inv(CT(0.04))` Core 3 output conversion.
   - Canonical fixed-point `3x3` matrices (Q15 `d2c`, Q14 crosstalk/OSD, Q12 `LMS->IPT` & `LMS->RGB`, Q15 `RGB->YCbCr`), `dm_reg1[27]`, `dm_reg2[24]`, ST 2084 PQ12<->Q18, `CreateToneCurve` bypass LUT, `BT.1886`/`HLG` `g_2_l` LUTs, trim-aware Hermite tone mapping, and all 6 modes of `dm_reg3[26]`.
3. **[03-hdmi-interface-tvled-and-lldv.md](03-hdmi-interface-tvled-and-lldv.md) — HDMI Interface: VSVDB, VSIF/VSEM, TV-LED Tunneling, LLDV, and HDR10**
   - EDID VSVDB v0 (`22 B`), v1 (`12 B` / `15 B`), and v2 (`12 B`) capability, PQ luminance, and Q26 primary decoding.
   - 31-byte Dolby OUI (`0x00D046`) vs 28-byte legacy HDMI 1.4b (`0x000C03`) VSIF construction, G12A/G12B direct byte `dw-hdmi` MMIO (`0xff600000`), every-frame `FC_DATAUTO1=0, FC_DATAUTO2=0x10` in-place VSIF scheduling, and AVI/DRM InfoFrame coordination.
   - TV-LED `mode=5` RGB8 pixel-LSB tunneling, `GenerateOutputMd` (`dovi_build_output_dm`) 12-bit full-range IPT + leading-`L1` + trailing-`L254` synthesis (`<= 509 B`), `md_reg3` LE32 framing, LLDV YUV422/RGB444, HDMI 2.1 31-byte VSEM EMP framing, and CTA-861.3 HDR10 InfoFrame generation.
4. **[04-amlogic-g12-vpu-and-ip-cores.md](04-amlogic-g12-vpu-and-ip-cores.md) — Amlogic G12A/G12B VPU & Dolby IP Core 1A / 2A / 3 Programming Guide**
   - VCBUS/physical register map (`0xff900000`), `VIU_SW_RESET`, `DOLBY_PATH_CTRL`, `VPP_DOLBY_CTRL` (`0x1d93` `BIT(14)` 12->10 truncation quirk), `G12_VD1_IF0_GEN_REG3` (`0x3216` `[9:8]` RMW), G12B read-as-zero `VPP_WRAP_OSD1_MATRIX_EN_CTRL` (`0x3d6d`), and 3×8-bit `0x3968` (`0x00008080` / `0x00108080`) vs 3×10-bit `0x1d69` (`0x00080200` / `0x04080200`) postblend dummy black registers.
   - Core 1A/2A/3 `SWAP_CTRL0..6`, shadow latches (`REG_START + 3 = 1`), 4-word reverse-endian LUT DMA streaming, LLDV YUV422 VPP GBR->YUV post-matrix (`VPP_MATRIX_CLIP 0x1dde`, `VPP_MATRIX_CTRL` `[10:8]=0` bank select), zero-dither VPU HDMI formatter (`0x27fc = 0x0c`), and `VD2` FEL plane routing.

---

## 2. Provenance Taxonomy and Live Silicon Verification Matrix

Every section and table in Parts 1–4 carries an explicit provenance tag:
- **`[VERIFIED-HW]`:** Directly verified on live Ugoos AM6B+ (`S922X-J` / `G12B`) hardware driving an LG OLED TV (`root@10.11.0.22`, live EDID/`/dev/mem` register readbacks and `IMG_0691.HEIC` / `IMG_0692.HEIC` optical captures).
- **`[OBSERVED-KO]`:** Directly observed in ARM64 disassembly of `5.15_2.6_dovi_patched_fix_fel.ko` and/or Amlogic GPL kernel sources, and verified bit-exact across C11 (`include/`, `src/`), `#![no_std]` Rust (`rust/dovi-core/`), and `drm/meson` (`patches/linux/0055..0061`) unit/differential tests.
- **`[INFERRED]`:** Clean-room mathematical reconstruction (e.g., ST 2084 / BT.1886 / HLG anchor tables, cubic Hermite PQ roll-off replacing proprietary `CreateToneCurve`, and fallback `avg_pq = (min_pq + max_pq)/2` when synthesizing output DM `L1`) or RTL bit-width/clocking hypothesis.

### Current Subsystem Verification Status (`Ugoos AM6B+` + `LG OLED`)

| Subsystem / Path | Provenance | Verification Evidence & Current Status |
| --- | --- | --- |
| Sink EDID VSVDB v2, G12B `dw-hdmi` Direct Byte MMIO (`0xff600000`), & 31B Dolby VSIF (`PB4=0x02/0x03`) | **`[VERIFIED-HW]`** / **`[OBSERVED-KO]`** | Live LG OLED VSVDB (`eb0146d000480a7e86607694`) and direct byte MMIO (`0xff600000 + off`) `[VERIFIED-HW]`; `dovi.ko` `0xf04`/`0xf08` `PB4=0x02/0x03, PB5=0, PB6=0` + every-frame `FC_DATAUTO1=0, FC_DATAUTO2=0x10` in-place schedule `[OBSERVED-KO]`. |
| Core 3 TV-LED `mode=5` IPT OMap (`dm_reg3[26]`, `GenerateOutputMd`, `md_reg3`) & RGB8 Tunnel | **`[VERIFIED-HW]`** (reg retention) / **`[OBSERVED-KO]`** | Live `/dev/mem` readback (`0xff90d804..0xff90dbe0`) verified `0x3601=5, 0x36f7=0x10000000, 0x36f8=0`, all 26 `dm_reg3` words, and all 21 words of 78B `md_reg3` bit-for-bit (`[VERIFIED-HW]`). Leading-`L1` 89B `md_reg3` (`[OBSERVED-KO]`, `avg_pq` fallback `[INFERRED]`) + every-frame VSIF pending live LG OLED de-tunneling re-test (`IMG_0692.HEIC` showed raw RGB8 container pixels). |
| G12B `VPP_WRAP_OSD1_MATRIX_*` (`0x3d60..0x3d6d`), `0x3968`/`0x1d69` Dummy Black, & SDR Teardown | **`[VERIFIED-HW]`** | Live `/dev/mem` confirmed `0x3d60..0x3d6d` reads back `0` (`[VERIFIED-HW]`, RTL cause `[INFERRED]`); unconditional `0x3d6d \|= BIT(0)`, 3×8b `0x3968=0x00108080`, 3×10b `0x1d69=0x04080200`, and `0x1d93=0x4000` exited cleanly to a pitch-black SDR console (`IMG_0692.HEIC`, `[VERIFIED-HW]`). |
| RPU Parser, CRC-32, Extension Blocks, `comp_reg[173]`, `detect_MEL` | **`[OBSERVED-KO]`** | Bit-exact match against `dovi.ko`, `libdovi 3.4.0`, 140B Profile 7 FEL vector, and 7 studio streams (P5/P7/P8.1, CMv2.9 & CMv4.0) across C11 & Rust. |
| VD1 Base Layer -> Core 1A Video Path & `VPP_DOLBY_CTRL` `BIT(14)` (`0x1d93`) | **`[VERIFIED-HW]`** (`BIT(14)` / `0x3301`) / **`[OBSERVED-KO]`** | Preserving `0x1d93` `BIT(14)=1` (`0x4008`) and `0x3216` `[7:0]=0x35` fixed `IMG_0691.HEIC` `VD1` blur and `4x` MSB grayscale wrap (`IMG_0692.HEIC` razor-sharp SMPTE bars + neutral ramp, `0x3301=0x70` `[VERIFIED-HW]`); sink-detunneled video color awaits TV-LED re-test. |
| LLDV YUV422 (`mode=2`, `DIAG_CTRL=0x20`, VPP `0x1dde` GBR->YUV, `UYVY12_1X24` `1.0x` TMDS) & LLDV RGB444 (`0x03`) | **`[OBSERVED-KO]`** | Bit-exact against `dovi.ko`, `amcsc.c`, and CoreELEC `recovered-kernel.elf` `set_vpp_matrix` (`0x1dde` `[OBSERVED-KO]`, `0x1d58` reads `0` `[VERIFIED-HW]`); **pending live AM6B+ -> LG OLED display test** (including `0x3616` `0x10000` vs `0xffff` readback check). |
| Dual-Plane Profile 7 FEL (`VD1` BL + `VD2` EL -> Core 1A Composer) | **`[OBSERVED-KO]`** | Implemented in `0061` (`VD2_BLEND_SRC_CTRL=0`, 1:1/1:2 BL geometry check); **pending live hardware playback test**. |
| HDR10 Output (`mode=2`, `DIAG_CTRL=0`, CTA-861.3 DRM InfoFrame) & VSEM EMP | **`[OBSERVED-KO]`** | Bit-exact against `get_info_frame` (`0x55c`) and `vsem_unpack` (`0x9cc`); **pending live TV verification**. |
| 65-pt ST 2084 Q18, 33-pt BT.1886/HLG `g_2_l`, Hermite + L2/L8 Trim LUT | **`[INFERRED]`** | Clean-room fixed-point curves matching `dovi.ko` Q18/PQ12 hardware units; pending live sink-detunneled TV-LED / LLDV / HDR10 visual verification. |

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
