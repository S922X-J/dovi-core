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
   - TV-LED `mode=5` `[11:4]->[9:2]` RGB8 pixel-LSB tunneling over G12A/G12B's YUV444-wired VPU->`dw-hdmi` bus (`yuv_input_bus_wired`: `RGB888_1X24` -> `TX_INVID0 = 0x09`, `MC_FLOWCTRL = 0x00`, RGB Full AVI), `GenerateOutputMd` (`dovi_build_output_dm`) 12-bit 4:2:2 (`dm_bytes[62] = 1`) full-range IPT + inverse `CT(0.02)^{-1}` (`{17080, -348}`) + leading-`L1` + trailing-`L254` synthesis (`<= 509 B`), `md_reg3` LE32 framing, LLDV YUV422/RGB444, HDMI 2.1 31-byte VSEM EMP framing, and BT.2020+D65 CTA-861.3 HDR10 InfoFrame generation.
4. **[04-amlogic-g12-vpu-and-ip-cores.md](04-amlogic-g12-vpu-and-ip-cores.md) — Amlogic G12A/G12B VPU & Dolby IP Core 1A / 2A / 3 Programming Guide**
   - VCBUS/physical register map (`0xff900000`), `VIU_SW_RESET`, 1st-frame `DOLBY_PATH_CTRL` unbypass before LUT DMA + 2-VSYNC reload, `CORE1A/2A_DMA_CTRL = 0x1401` retention, `VPP_DOLBY_CTRL` (`0x1d93` `BIT(14)` 12->10 truncation quirk), `G12_VD1/VD2_IF0_GEN_REG3` (`0x3216`/`0x3236` `[9:8]` RMW), `AFBC_VD_CFMT_CTRL` (`0x1aeb`/`0x318b = 0x10310c11`), G12B write-only `VPP_WRAP_OSD1_MATRIX_EN_CTRL` (`0x3d6d`) & `VPP_MATRIX_CLIP` (`0x1dde`), and 3×8-bit `0x3968` vs 3×10-bit `0x1d69` postblend dummy black registers.
   - Post-`VIU_OSD_BLEND0` (`osb_blend0_size`) Core 2A sizing (`osd_hw.c:12701`), Core 1A/2A/3 `SWAP_CTRL0..6`, shadow latches (`REG_START + 3 = 1`), 4-word reverse-endian LUT DMA streaming, LLDV YUV422 VPP GBR->YUV post-matrix (`VPP_MATRIX_CLIP 0x1dde`, `VPP_MATRIX_CTRL` `[10:8]=0` bank select), 8-bit TV-LED VPU tunnel pin-shift (`0x271b=0x8e, 0x2743=0x408, 0x27fc=0x10`) vs `>8b` zero-dither (`0x27fc=0x0c`), and `VD2` FEL plane routing.

---

## 2. Provenance Taxonomy and Live Silicon Verification Matrix

Every section and table in Parts 1–4 carries an explicit provenance tag:
- **`[VERIFIED-HW]`:** Directly verified on live Ugoos AM6B+ (`S922X-J` / `G12B`) hardware driving an LG OLED TV (`root@10.11.0.22`, 677-register CoreELEC Golden-Oracle + mainline `7.2.11` `/dev/mem` snapshots `tv-led.json`, `tv-led-fel.json`, `lldv-yuv422.json`, `hdr10.json`, `sdr.json`, `0x70` `dm_lut`/`dm_reg` dumps, and `IMG_0691.HEIC` / `IMG_0692.HEIC` captures).
- **`[OBSERVED-KO]`:** Directly observed in ARM64 disassembly of `5.15_2.6_dovi_patched_fix_fel.ko`, CoreELEC `recovered-kernel.elf`, and/or Amlogic GPL kernel sources, and verified bit-exact across C11 (`include/`, `src/`), `#![no_std]` Rust (`rust/dovi-core/`), and `drm/meson` (`patches/linux/0055..0064`) unit/differential tests.
- **`[INFERRED]`:** Clean-room mathematical reconstruction (e.g., 33-pt BT.1886 / HLG anchor tables, cubic Hermite PQ roll-off replacing proprietary `CreateToneCurve`, and fallback `avg_pq = (min_pq + max_pq)/2` when synthesizing output DM `L1`) or RTL write-only/clocking hypothesis.

### Current Subsystem Verification Status (`Ugoos AM6B+` + `LG OLED`)

| Subsystem / Path | Provenance | Verification Evidence & Current Status |
| --- | --- | --- |
| Sink EDID VSVDB v2, G12B `dw-hdmi` Direct Byte MMIO (`0xff600000`), & 31B Dolby VSIF (`PB4=0x02/0x03`) | **`[VERIFIED-HW]`** | Live LG OLED VSVDB (`eb0146d000480a7e86607694`), direct byte MMIO (`0xff600000 + off`), `PB4..PB6 = 02/03 00 00`, `FC_DATAUTO0..2 = 08 00 10`, and `FC_AVICONF3 = 0x00` verified against CoreELEC Golden `tv-led.json` & `lldv-yuv422.json`. |
| TV-LED `mode=5` (`ICtCp_DM` -> `2%`-CT 4:2:2 IPT OMap, `CT(0.02)^{-1}` `md_reg3`, `[11:4]->[9:2]` VPU `0x8e/0x408/0x10` + `TX_INVID0=0x09` Tunnel) | **`[VERIFIED-HW]`** | Gate-4 Test 1 triggered the LG OLED Dolby Vision logo via `0x8e/0x408/0x10` + `PB4=0x02` (`[VERIFIED-HW]`), and isolated G12B's YUV444-wired VPU->DWC bus (`yuv_input_bus_wired`: `TX_INVID0 = 0x09`, `MC_FLOWCTRL = 0x00`, RGB Full AVI), `dm_bytes[62] = 1` (`md_reg3[16] = 0x00010102`), and 1st-frame `DOLBY_PATH_CTRL` unbypass + `DMA_CTRL = 0x1401` against Golden `tv-led.json`. |
| G12B Write-Only VPP Matrices (`0x3d60..0x3d6d`, `0x1dde`), `0x3968`/`0x1d69` Dummy Black, & SDR Teardown | **`[VERIFIED-HW]`** | `0x3d60..0x3d6d` and `0x1d60..0x1d68`/`0x1dde` read back `0` across all 5 Golden JSONs (`[VERIFIED-HW]`); unconditional `0x3d6d \|= BIT(0)`, `0x3968=0x00108080`, `0x1d69=0x04080200`, and `0x1d93=0x4000` exited cleanly to a black SDR console (`IMG_0692.HEIC`). |
| RPU Parser, CRC-32, Extension Blocks, `comp_reg[173]`, `detect_MEL` | **`[OBSERVED-KO]`** / **`[VERIFIED-HW]`** | Bit-exact match against `dovi.ko`, `libdovi 3.4.0`, and live CoreELEC Golden `tv-led{,-fel}-dv-dump.txt` across C11 & `#![no_std]` Rust. |
| Core 1A (`dm_reg1`: Q15 `CT(0.04)` `a2b`, `ICtCp_DM` `c2d`, `s_range` vs `off_y==0` split) & Core 2A (`dm_reg2` Q15 BT.709) | **`[VERIFIED-HW]`** (Golden regs) | Verified bit-for-bit against CoreELEC Golden `tv-led.json`, `tv-led-fel.json`, and `hdr10.json` (`0x430f34bd..`, `0x4fc025db..`, `0x08000800..`, `tm_lut_i[255]=0x07fc0ff0`, `0x1d93` `BIT(14)=1`). |
| LLDV YUV422 (`mode=2`, `DIAG_CTRL=0x20`, VSVDB `b2a` + `DE_CT2LEFT`, `eotf_param1/2`, VPP `0x1dde`, `UYVY12_1X24` `1.0x` TMDS) | **`[VERIFIED-HW]`** (Golden regs) | Every HDMI, VPU (`0x02/0x09/0x0c`), VPP (`0x1d5f=1, 0x1d93=0x40ca`), and Core 3 (`0xc1e54cec..`, `0xa7/0x0dfc4017`, `0x4a411cc5`, `0x3616=0x10000`) register verified bit-for-bit against Golden `lldv-yuv422.json`; `LLDV RGB444` (`0x03`) `[OBSERVED-KO]`. |
| Dual-Plane Profile 7 FEL (`VD1` BL + `VD2` EL -> Core 1A, `0x3236`, `AFBC_VD_CFMT_CTRL = 0x10310c11`) | **`[VERIFIED-HW]`** (Golden + Gate-3 linear regs) | `DOLBY_PATH_CTRL=0x8`, `0x3301=0x78`, `0x33f3=0x37`, `0x3236=0x35`, and `CORE3_IN_CSC_CRC` `0x5a -> 0x44` verified live on mainline Gate 3 (`tv-led-fel.json`); `0x1aeb/0x318b=0x10310c11` `[VERIFIED-HW]` in Golden JSONs (live mainline V4L2 AFBC scanout check in Gate 4). |
| HDR10 Output (`mode=2`, `DIAG_CTRL=0`, BT.2020+D65 CTA-861.3 DRM InfoFrame, BT.2020 AVI) & VSEM EMP | **`[VERIFIED-HW]`** (InfoFrame) / **`[OBSERVED-KO]`** | BT.2020+D65 DRM InfoFrame primaries verified in Golden `hdr10.json` & `get_info_frame` (`0x55c`); VSEM EMP verified against `vsem_unpack` (`0x9cc`). |
| 33-pt BT.1886/HLG `g_2_l` & Hermite + L2/L8 Trim Tone-Mapping Curve | **`[INFERRED]`** | Clean-room fixed-point curves matching `dovi.ko` Q18/PQ12 hardware units (`pq12_to_l(20)=0xa7, pq12_to_l(3030)=0x0dfc4017` `[VERIFIED-HW]`); Gate-3 live visual verification next. |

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
