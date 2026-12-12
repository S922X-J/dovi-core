# Part 2: Fixed-Point Display Management, LMS Crosstalk, and LUTs

**Provenance Key:** `[VERIFIED-HW]` live-verified on Ugoos AM6B+ (`S922X-J` / `G12B`) + LG OLED; `[OBSERVED-KO]` directly observed in `dovi.ko` (`5.15_2.6_dovi_patched_fix_fel.ko`) disassembly and `amdv_hw.c`; `[INFERRED]` clean-room algorithmic reconstruction or silicon hypothesis.

---

## 2.1 Unified 4%-Crosstalk `ICtCp_DM` VPP Blending Architecture `[VERIFIED-HW]` / `[OBSERVED-KO]`

On Amlogic G12A/G12B, video (`VD1` + optional `VD2` EL through **Core 1A**) and graphics (`OSD1` through **Core 2A**) are converted independently into a **common 12-bit PQ-encoded `ICtCp_DM` blending domain with 4% HPE LMS crosstalk (`c = 1311/32768 ≈ 0.0400085`)** before VPP postblend (`InitDm` `0x5514..0x5528`), and then inverted back to `4%`-crosstalk LMS and mapped to the wire format by **Core 3**:

```mermaid
flowchart LR
    VD["VD1 BL (+ VD2 EL)"] --> C1["Core 1A: Composer + IMap<br/>(dm_reg1 + dm_lut1)"]
    OSD["OSD1 Raw sRGB<br/>(0x3d6d = 0)"] --> C2["Core 2A: Graphics IMap<br/>(dm_reg2 + dm_lut2)"]
    C1 -->|"12b ICtCp_DM (4% CT)"| VPP["VPP Postblend<br/>(Dummy = 0x00008080)"]
    C2 -->|"12b ICtCp_DM (4% CT)"| VPP
    VPP --> C3["Core 3: OMap + Tunnel<br/>(dm_reg3 + md_reg3)"]
    C3 -->|"mode=5: 12b IPT (2% CT)<br/>in [11:4] -> RGB8 [9:2]"| TV["TV-LED HDMI"]
    C3 -->|"mode=2, DIAG=0x20: (G,B,R)<br/>-> VPP 0x1dde Post-Matrix"| LL422["LLDV YUV422 HDMI"]
    C3 -->|"mode=2, DIAG=0x03: RGB"| LL444["LLDV RGB444 HDMI"]
    C3 -->|"mode=2/4/3, DIAG=0:<br/>internal 12b rgb2yuv"| HDR["HDR10 / SDR YUV HDMI"]
```

- **Live Verification Status (`[VERIFIED-HW]` Full LG OLED Visual Pass):** Core 1A (`dm_reg1`), Core 2A (`dm_reg2`), and Core 3 (`dm_reg3`) passed live end-to-end visual and 682-register Golden-Oracle verification on Ugoos AM6B+ (`v7.2.11`) + LG OLED across **TV-LED CMv2.9 (`IMG_0704.jpg`)**, **TV-LED CMv4.0 (`IMG_0705.jpg`)**, **LLDV-YUV422 4K60 (`IMG_0694.jpg`/`IMG_0695.jpg`)**, **Dual-Layer Profile 7 FEL**, **DV->HDR10**, and **SDR** (`LLDV_RGB444` and `SDR8/10` Core 3 output modes remain `[OBSERVED-KO]`).

---

## 2.2 Fixed-Point Matrix Packing and 2% vs 4% LMS Crosstalk `[VERIFIED-HW]` / `[OBSERVED-KO]`

### 5-Register `3x3` Matrix Packing (`pack_m33_regs`) `[OBSERVED-KO]`

Every `3x3` color matrix `m[0..8]` (row-major `int16_t` two's-complement) with fractional right-shift `shift` (`0..15`) packs into 5 consecutive 32-bit hardware registers:

```c
out[0] = ((uint16_t)m[0]) | ((uint32_t)(uint16_t)m[1] << 16);
out[1] = ((uint16_t)m[2]) | ((uint32_t)(uint16_t)m[3] << 16);
out[2] = ((uint16_t)m[4]) | ((uint32_t)(uint16_t)m[5] << 16);
out[3] = ((uint16_t)m[6]) | ((uint32_t)(uint16_t)m[7] << 16);
out[4] = ((uint16_t)m[8]) | ((uint32_t)shift << 16);
```

### `ICtCp_DM` vs `IPT`, 0% / 2% / 4% LMS Crosstalk, and VSVDB Target Gamut `[VERIFIED-HW]` / `[OBSERVED-KO]`

Dolby Vision on G12A/G12B separates the **internal VPP blending space (`ICtCp_DM` at `4%` crosstalk)** from the **TV-LED wire space (`IPT` at `2%` crosstalk)** using exact Q15 crosstalk constants `c_4 = 0x51f = 1311/32768` (`32768 - 3*1311 = 28835`) and `c_2 = 0x28f = 655/32768` (`32768 - 3*655 = 30803`):
1. **RPU `0%`-CT HPE LMS -> VPP `4%`-CT `ICtCp_DM` (Core 1A & Core 2A):**
   - **Profile 7 / 8.1 / HDR10 / SDR Video (`signal_color_space != 2`):** RPU `dm->rgb_to_lms_coef` (Q14) is **0%-crosstalk** Hunt-Pointer-Estevez (HPE) LMS. `GetRgb2LmsCtWpM33Fxp` (`0x1693c..0x16a1c`) left-multiplies `m[0..8]` by `CT(1311/32768)` using **column** sums (`col_sum[j] = m[j] + m[3+j] + m[6+j]`, `out64[3*i+j] = 28835*m[3*i+j] + 1311*col_sum[j]`) and normalizes via `Adjust64M33ScaleTo16M33Rounded` (`0x14ce0`, signed half-away-from-zero `±8192`, `>> 14`) into **Q15 (`shift = 15`)** for `dm_reg1.a2b` (yielding `{13501, 17167, 2099, 5461, 23606, 3700, 790, 2473, 29505}` = `0x430f34bd..0x000f7341` on BT.2020 RPU `[VERIFIED-HW]`).
   - **Profile 5 `IPTPQc2` Video (`signal_color_space == 2`):** Core 1A **never** bypasses IMap (`core1_bypass_imap = false`); `dm_reg1.y2rgb` maps `IPT -> LMS_ct02` and `dm_reg1.a2b` applies `k_lms_inv_ct_ratio_q14` (`CT(1311/32768) * CT(655/32768)^{-1}` = `{15686, 349, 349}` Q14).
   - **Core 2A SDR OSD1:** Maps BT.709 sRGB directly into `4%`-CT HPE LMS via **Q15** `k_bt709_rgb_to_lms_ct_q15` (`0x4fc025db..0x000f6775`, `[VERIFIED-HW]` in `coreelec-golden/hdr10.json`).
   - **Unconditional `ICtCp_DM` Encode (`c2d`) & Decode (`d2c`):** Both Core 1A (`dm_reg1.c2d`) and Core 2A (`dm_reg2.c2d`) **always** use `GetLms2IctcpDmM33` (`k_lms_to_ictcp_dm_q12`, `0x178e0`), and Core 3 (`dm_reg3.d2c`) **always** inverts blended `ICtCp_DM` back to `4%`-CT LMS via `GetIctcpDm2LmsM33` (`k_ictcp_dm_to_lms_q14`, `0x17914`).
2. **Core 3 Output Mapping (`b2a` & `rgb2yuv`) and Embedded `md_reg3` Inverse `CT(0.02)^{-1}`:**
   - **TV-LED (`mode=5`):** `dm_reg3.b2a` applies `RE_CT2RIGHT_M33(1311, 655)` (`{17128, -373, -373; -373, 17129, -373; -373, -373, 17129}` Q14 `[VERIFIED-HW]`) to convert `4%`-CT LMS -> `2%`-CT LMS, and `dm_reg3.rgb2yuv` encodes 12-bit `2%`-CT **IPT** via `k_lms_to_ipt_q12`. Conversely, the embedded HDMI Output DM (`md_reg3`, `GenerateOutputMd` `0x78ac..0x795c`) tells the TV sink how to **invert** the wire format: `ycc_to_rgb_coef` = `InvM33(k_lms_to_ipt_q12)` (`{8194, 799, 1681; ...}` Q13) and `rgb_to_lms_coef` = **`CT(655/32768)^{-1}` (`{17080, -348, -348}` Q14, negative off-diagonals!)**.
   - **Non-IPT Modes (`LLDV`, `HDR10`, `SDR`):** `CommitSigEnv2KsOMap` (`0xfd5c..0xfdf4`) removes `4%` crosstalk on the right of target Q12 `0%`-CT HPE `LMS -> RGB` matrix `M` via **`DE_CT2LEFT_rounded(M, s_in=12, c=1311)`** (`0x15654`): for row `i` (`row_sum = M[3*i]+M[3*i+1]+M[3*i+2]`), `num = ((int64_t)M[3*i+j] << 15) - (int64_t)row_sum * 1311`, `q64[3*i+j] = sdiv((num << 12) + (num > 0 ? 14418 : -14418), 28835)`, normalized via `Adjust64M33ScaleTo16M33Rounded(q64, 24, out)` (`shift = 12`).
   - **LLDV VSVDB Target-Primary Gamut (`GetLms2RgbByV8PrimsM33Fxp` `0x16de4`):** When `vsvdb.valid`, `dovi.ko` builds `M` from the sink's **8 VSVDB Q26 coordinates `(rx..wy)`** (`GetRgb2XyzM33ByPrims` `0x15e58` Q26 -> HPE D65 `XYZ->LMS` Q28 `{0x06676031, 0x0b524d33, -0x014afacb; -0x039eeac2, 0x12a521f6, 0x00bb30bc; 0, 0, 0x0eb10ca5}` `0x167ac` -> `InvM33` `0x14f98` Q12 -> `DE_CT2LEFT_rounded(1311)`), reproducing Golden LG OLED `0xc1e54cec..0x000c127d` (`[VERIFIED-HW]`).

### Canonical Fixed-Point Matrices `[VERIFIED-HW]` / `[OBSERVED-KO]`

| Matrix Symbol | Stage / Mode | Shift | Row-Major `int16_t[9]` Coefficients | Packed `u32[0..4]` (Hex) | Provenance |
| --- | --- | :---: | --- | --- | --- |
| `k_lms_to_ictcp_dm_q12` | Core 1A & Core 2A `c2d` (all modes!) | `12` | `2048, 2048, 0,`<br/>`3305, -6806, 3501,`<br/>`17933, -17390, -543` | `0x08000800, 0x0ce90000,`<br/>`0x0dade56a, 0xbc12460d,`<br/>`0x000cfde1` | `[VERIFIED-HW]` |
| `k_ictcp_dm_to_lms_q14` | Core 3 `d2c` (all active OMap modes!) | `14` | `16384, 282, 1819,`<br/>`16384, -282, -1819,`<br/>`16384, 18351, -5253` | `0x011a4000, 0x4000071b,`<br/>`0xf8e5fee6, 0x47af4000,`<br/>`0x000eeb7b` | `[VERIFIED-HW]` |
| `k_lms_to_ipt_q12` | Core 3 TV-LED `mode=5` `rgb2yuv` **only** | `12` | `1638, 1638, 819,`<br/>`18248, -19870, 1622,`<br/>`3300, 1463, -4763` | `0x06660666, 0x47480333,`<br/>`0x0656b262, 0x05b70ce4,`<br/>`0x000ced65` | `[VERIFIED-HW]` |
| `k_lms_ct_ratio_q14` | Core 3 TV-LED `mode=5` `b2a` (`RE_CT2RIGHT(1311,655)`) | `14` | `17128, -373, -373,`<br/>`-373, 17129, -373,`<br/>`-373, -373, 17129` | `0xfe8b42e8, 0xfe8bfe8b,`<br/>`0xfe8b42e9, 0xfe8bfe8b,`<br/>`0x000e42e9` | `[VERIFIED-HW]` |
| `k_lms_inv_ct_ratio_q14` | Core 1A Profile 5 `a2b` (`CT(0.04)*CT(0.02)^{-1}`) | `14` | `15686, 349, 349,`<br/>`349, 15686, 349,`<br/>`349, 349, 15686` | `0x015d3d46, 0x015d015d,`<br/>`0x015d3d46, 0x015d015d,`<br/>`0x000e3d46` | `[OBSERVED-KO]` |
| `k_bt2020_rgb_to_lms_ct_q15` | Core 1A BT.2020 RPU `a2b` (`CT(0.04) * dm->rgb_to_lms`) | `15` | `13501, 17167, 2099,`<br/>`5461, 23606, 3700,`<br/>`790, 2473, 29505` | `0x430f34bd, 0x15550833,`<br/>`0x0e745c36, 0x09a90316,`<br/>`0x000f7341` | `[VERIFIED-HW]` |
| `k_bt709_rgb_to_lms_ct_q15` | Core 2A SDR OSD `a2b` (BT.709 HPE * `CT(0.04)`) | `15` | `9691, 20416, 2660,`<br/>`5118, 23830, 3819,`<br/>`1150, 5131, 26485` | `0x4fc025db, 0x13fe0a64,`<br/>`0x0eeb5d16, 0x140b047e,`<br/>`0x000f6775` | `[VERIFIED-HW]` |
| `LG OLED VSVDB b2a` | Core 3 LLDV `b2a` (`vsvdb` primaries + `DE_CT2LEFT`) | `12` | `19692, -15899, 301,`<br/>`-4299, 9158, -765,`<br/>`21, -659, 4733` | `0xc1e54cec, 0xef35012d,`<br/>`0xfd0323c6, 0xfd6d0015,`<br/>`0x000c127d` | `[VERIFIED-HW]` |
| `k_lms_ct_to_bt2020_rgb_q12` | Core 3 HDR10 (or `!vsvdb` LLDV) `b2a` | `12` | `14078, -10268, 286,`<br/>`-3240, 8125, -788,`<br/>`-105, -406, 4607` | `0xd7e436fe, 0xf358011e,`<br/>`0xfcec1fbd, 0xfe6aff97,`<br/>`0x000c11ff` | `[VERIFIED-HW]` |
| `k_bt2020_rgb_to_ycc_q15` | Core 3 LLDV YUV422 / HDR10 `rgb2yuv` (`19009`!) | `15` | `7365, 19009, 1662,`<br/>`-4005, -10336, 14339,`<br/>`14339, -13187, -1154` | `0x4a411cc5, 0xf05b067e,`<br/>`0x3803d7a0, 0xcc7d3803,`<br/>`0x000ffb7e` | `[VERIFIED-HW]` |
| `k_lms_ct_to_bt709_rgb_q12` | Core 3 SDR8 / SDR10 `b2a` (`DE_CT2LEFT(1311)`) | `12` | `25289, -21796, 603,`<br/>`-5424, 10487, -967,`<br/>`-47, -1085, 5229` | `0xaadc62c9, 0xead0025b,`<br/>`0xfc3928f7, 0xfbc3ffd1,`<br/>`0x000c146d` | `[OBSERVED-KO]` |
| `k_bt709_rgb_to_ycc_q15` | Core 3 SDR8 / SDR10 `rgb2yuv` | `15` | `5961, 20051, 2023,`<br/>`-3288, -11054, 14339,`<br/>`14339, -13026, -1316` | `0x4e531749, 0xf32807e7,`<br/>`0x3803d4d2, 0xcd1e3803,`<br/>`0x000ffadc` | `[OBSERVED-KO]` |
| `k_identity_q0` | Core 3 LLDV RGB444 `rgb2yuv` | `0` | `1, 0, 0, 0, 1, 0, 0, 0, 1` | `0x00000001, 0x00000000,`<br/>`0x00000001, 0x00000000,`<br/>`0x00000001` | `[OBSERVED-KO]` |
| `k_out_dm_ipt_to_lms_q13` | TV-LED Output DM `ycc_to_rgb_coef` (`col0 = 8194`) | `13` | `8194, 799, 1681,`<br/>`8194, -933, 1091,`<br/>`8194, 267, -5545` | Serialized as `9 * BE16` in `md_reg3` | `[VERIFIED-HW]` |
| `k_out_dm_ct02_inv_q14` | TV-LED Output DM `rgb_to_lms_coef` (`CT(0.02)^{-1}`) | `14` | `17080, -348, -348,`<br/>`-348, 17080, -348,`<br/>`-348, -348, 17080` | Serialized as `9 * BE16` in `md_reg3` | `[VERIFIED-HW]` |

---

## 2.3 Input DM Registers: Core 1A (`dm_reg1[27]`) and Core 2A (`dm_reg2[24]`) `[VERIFIED-HW]` / `[OBSERVED-KO]`

### Signal Range and Offset Arithmetic `[OBSERVED-KO]`

Given container bit depth `bd` (clamped to `8..16`) and range type:
- **SMPTE (`0`):** `r_min = 16 << (bd - 8)`, `r_span = 219 << (bd - 8)`
- **Full (`1`):** `r_min = 0`, `r_span = (1 << bd) - 1`
- **SDI (`2`):** `r_min = 1 << (bd - 8)`, `r_max = (bd >= 10) ? (1019 << (bd - 10)) : 254`, `r_span = r_max - r_min`

Derived registers:
- `s_range = ((uint32_t)r_min << 16) | r_span`
- `s_range_inverse = 0xffffffffu / ((uint32_t)r_span << (16 - bd))`
- `y2rgb_off[r] = (uint32_t)(((int64_t)m[3*r + 0] * off_y + (int64_t)(m[3*r + 1] + m[3*r + 2]) * off_uv) >> 16)` (converting Q13 matrix × Q28 DM offsets into Q25 signed hardware post-multiply offsets)
- `compute_cvm_bypass_norm(bd, full)`: `off = { full ? 0 : (1 << (bd - 4)), 1 << (bd - 1), 1 << (bd - 1) }`, `frame_fmt1 = 0xffffffffu / (full ? ((1 << bd) - 1) : (219 << (bd - 8)))`, `frame_fmt2 = off[0] | (off[1] << 16)`, `frame_pixel_def = off[2]`.

### Core 1A Video DM Layout (`dm_reg_ipcore1`, `108 B` / `27 * u32`, VCBUS `0x3306..0x3320`) `[VERIFIED-HW]` / `[OBSERVED-KO]`

- **Critical `s_range` vs `frame_fmt` Split (`CommitMds2KsIMap` `0xed24..0xed44` vs `0xedbc..0xedd4`, `[VERIFIED-HW]`):**
  - `dm_reg1[0..1]` (`s_range`, `s_range_inverse`) maps **`dm->signal_full_range_flag`** (`0 -> SMPTE`, `1 -> FULL`, `>=2 -> SDI`; `FULL` when `dm == NULL` via `CommitSigEnv2KsIMap` `0xf6c8..0xf6e0`).
  - `dm_reg1[2..4]` (`frame_fmt1`, `frame_fmt2`, `frame_pixel_def` via `GetCvmBypassNormParam`) does **not** test `signal_full_range_flag`; it tests **`is_full_range = (off_y == 0)`** (`dm->ycc_to_rgb_offset[0] == 0`)!
  - Studio Profile 7 (`Dune`) and Profile 8.1 (`Swan.Song`) RPUs carry `signal_full_range_flag = 1` (since `y2rgb` + `y2rgb_off` outputs full-range `[0, 4095]` RGB) together with `ycc_to_rgb_offset[0] = 0x01000000 != 0` (`16 << 20`), producing **`s_range = 0x00000fff, s_range_inverse = 0x00010010`** alongside SMPTE **`frame_fmt1 = 0x0012b404, frame_fmt2 = 0x08000100, frame_pixel_def = 0x00000800`** (`[VERIFIED-HW]` in `coreelec-golden/tv-led.json` & `tv-led-fel.json`). On Profile 5 `IPTPQc2`, `signal_full_range_flag = 1` and `ycc_to_rgb_offset[0] = 0`, making both full-range.

| Word | VCBUS | Field | Formula / Value |
| ---: | --- | --- | --- |
| `0..1` | `0x3306..0x3307` | `s_range`, `s_range_inverse` | From `bd` (`12` default) and `dm->signal_full_range_flag` (`FULL` when `dm == NULL`; `0x00000fff, 0x00010010` on studio P5/P7/P8.1) |
| `2..4` | `0x3308..0x330a` | `frame_fmt1`, `frame_fmt2`, `frame_pixel_def` | `compute_cvm_bypass_norm(bd, /*is_full=*/(off_y == 0))` (`0x0012b404, 0x08000100, 0x800` when `off_y != 0`) |
| `5..9` | `0x330b..0x330f` | `y2rgb_coeff1..5` | `pack_m33_regs(dm->ycc_to_rgb_coef, 13)` (fallback BT.2020 YCC->RGB Q13) |
| `10..12` | `0x3310..0x3312` | `y2rgb_off1..3` | `compute_yuv2rgb_offsets(y2rgb, off_y, off_uv)` |
| `13` | `0x3313` | `eotf` | `1` = Hardware PQ EOTF (`DOVI`/`HDR10`); `0` = `dm_lut1.g_2_l` (`SDR`/`HLG`) |
| `14..18` | `0x3314..0x3318` | `a2b_coeff1..5` | `k_lms_inv_ct_ratio_q14` (shift `14`) if Profile 5 IPT; else **`CT(0.04) * dm->rgb_to_lms_coef` in Q15 (`shift = 15`)** |
| `19..23` | `0x3319..0x331d` | `c2d_coeff1..5` | `pack_m33_regs(k_lms_to_ictcp_dm_q12, 12)` (`0x08000800 .. 0x000cfde1`) |
| `24` | `0x331e` | `c2d_off` | `0x00000000` |
| `25..26` | `0x331f..0x3320` | `active_left_top`, `active_bottom_right` | L5 `((top << 16) \| left)`, `((bot << 16) \| right)` (`0` if L5 absent) |

### Core 2A Graphics DM Layout (`dm_reg_ipcore2`, `96 B` / `24 * u32`, VCBUS `0x3406..0x341d`) `[VERIFIED-HW]`

Programmed identically across all DV/HDR10/SDR modes for 8-bit full-range sRGB `OSD1` (`VPP_WRAP_OSD1_MATRIX_EN_CTRL = 0`, `[VERIFIED-HW]` against `coreelec-golden/hdr10.json` `graphic: FORMAT_SDR`; note CoreELEC switches Kodi's GUI to `FORMAT_HDR10` `eotf = 1` + BT.2020 Q15 during video playback, whereas KMS sRGB `OSD1` stays `FORMAT_SDR`):

| Word | VCBUS | Field | Exact Value (`3840x2160` OSD) | Notes |
| ---: | --- | --- | --- | --- |
| `0` | `0x3406` | `s_range` | `0x000000ff` | `min = 0, span = 255` |
| `1` | `0x3407` | `s_range_inverse` | `0x00010101` | `0xffffffff / (255 << 8)` |
| `2..6` | `0x3408..0x340c` | `y2rgb_coeff1..5` | `0x00002000, 0x00000000, 0x20000000, 0x00000000, 0x000d2000` | Q13 `3x3` Identity (`8192` diag, shift `13`) |
| `7..9` | `0x340d..0x340f` | `y2rgb_off1..3` | `0x00000000, 0x00000000, 0x00000000` | Raw sRGB has zero YUV offset |
| `10` | `0x3410` | `frame_fmt` | `0x00000000` | Graphics format `0` |
| `11` | `0x3411` | `eotf` | `0x00000000` | Use `dm_lut2.g_2_l` (`BT.1886` `0.005..100` nits) |
| `12..16` | `0x3412..0x3416` | `a2b_coeff1..5` | `0x4fc025db, 0x13fe0a64, 0x0eeb5d16, 0x140b047e, 0x000f6775` | `k_bt709_rgb_to_lms_ct_q15` (shift `15`) |
| `17..21` | `0x3417..0x341b` | `c2d_coeff1..5` | `0x08000800, 0x0ce90000, 0x0dade56a, 0xbc12460d, 0x000cfde1` | `k_lms_to_ictcp_dm_q12` (shift `12`) |
| `22` | `0x341c` | `c2d_off` | `0x00000000` | Zero `ICtCp_DM` offset |
| `23` | `0x341d` | `vdr_res` | `0x010e0f00` (`3840x2160`) / `0x00870780` (`1920x1080`) | `VIU_OSD_BLEND0` stream `(gw & 0x1fff) \| ((gh & 0x1fff) << 13)` entering Core 2A |

---

## 2.4 ST 2084 Q18 Conversions and DM LUTs (`dm_lut_ipcore`, `0x1400`) `[OBSERVED-KO]` / `[INFERRED]`

### `dovi_dm_lut_ipcore` Memory Layout (`5,120 B` / `1,280 * u32`) `[OBSERVED-KO]`

Core 1A and Core 2A each hold five 256-word LUT tables (`u32[256]` each, streamed via `DMA_PORT` in 4-word reverse-endian groups—see Part 4 §4.3):
1. `tm_lut_i[256]`: Intensity tone-mapping curve (`512` × 12-bit PQ output samples packed two per `u32`).
2. `tm_lut_s[256]`: Intensity-indexed saturation gain (`512` × Q12 scale samples packed two per `u32`).
3. `sm_lut_i[256]`: Saturation-indexed intensity adjustment (`512` × Q12 samples).
4. `sm_lut_s[256]`: Saturation-indexed saturation adjustment (`512` × Q12 samples).
5. `g_2_l[256]`: Gamma-to-Linear EOTF table (`256` × `u32` linear luminance values in **Q18 nits**, where `1.0 nit = 2^18 = 262,144` and `10,000 nits = 2,621,440,000 = 0x9c400000`).

Dual-sample 15-bit packing helper (`tm_lut_i`, `tm_lut_s`, `sm_lut_i`, `sm_lut_s`):
```c
pack_lut_pair(a, b) = ((uint32_t)(a & 0x7fffu)) | (((uint32_t)(b & 0x7fffu)) << 15);
```
Thus Q12 unity `(1.0 = 0x1000)` in both lanes encodes as `0x1000 | (0x1000 << 15) = 0x08001000`.

### Exact Identity / Bypass LUT (`InitDm` `0x5630..0x5644`, `CreateToneCurve` `0x11968`) `[VERIFIED-HW]`

Used for Core 1A in TV-LED mode (`tv_led == true`, where tone mapping occurs in the TV) and Core 2A SDR OSD (verified bit-for-bit against CoreELEC Golden `tv-led-dv-dump.txt:207-270`):
- For `i = 0 .. 255`:
  - `e_{2i} = (uint16_t)(16u * i)` (`(2*i) << 3`)
  - `e_{2i+1} = (uint16_t)(16u * i + 8u)` (`(2*i + 1) << 3`)
  - `tm_lut_i[i] = pack_lut_pair(e_{2i}, e_{2i+1})` (`tm_lut_i[0] = 0x00040000`, ..., **`tm_lut_i[255] = 0x07fc0ff0`**)
- `tm_lut_s[0..255] = sm_lut_i[0..255] = sm_lut_s[0..255] = 0x08001000`
- `g_2_l[0..255] = 0` (overwritten with `BT.1886` on Core 2A SDR OSD or SDR video, or `HLG_1000` on HLG video).

### Clean-Room ST 2084 Q18, `g_2_l`, and Trim-Aware Hermite Tone Mapping `[INFERRED]`

To avoid copying proprietary `dovi.ko` `CreateToneCurve` float/fixed tables while matching hardware register units:
- **ST 2084 PQ12 <-> Q18 (`dovi_pq12_to_l`, `dovi_l_to_pq12`):** Exact ST 2084 `/4095` Q18 evaluation (with sub-anchors in `[0..64]`) mapping `0 -> 0`, `20 -> 0x000000a7` (`0.000637` nits Q18), `3030 -> 0x0dfc4017` (`895.06` nits Q18, matching Golden `lldv-yuv422.json` `DM_REG3_10..11` bit-for-bit), and `4095 -> 0x9c400000` (`10,000` nits Q18).
- **`g_2_l[256]` Presets (`dovi_fill_g2l_lut`):** Linear interpolation across 33 Q18 anchors:
  - `DOVI_G2L_SDR_BT1886`: `0.005 .. 100.0` nits (`g_2_l[0] = 1311`, `g_2_l[255] = 26,214,400 = 0x01900000`).
  - `DOVI_G2L_HLG_1000`: ITU-R BT.2100 HLG (`0 .. 1,000.0` nits, system gamma `1.2`, `g_2_l[0] = 0`, `g_2_l[255] = 262,144,000 = 0x0fa00000`).
- **Source-Side Tone Mapping (`LLDV`, `HDR10`, `SDR`):**
  1. **Trim Extraction (`dovi_extract_trim_params`):** Start from `dm->source_min_pq` / `source_max_pq`, override with `L1` (`min, max, avg`), add signed `L3` deltas (`val - 2048`), and select the `L2` or `L8` (`1->2081, 18->2851, 27->3079, 37->3388, 48->3696`) block closest to sink `target_max_pq` (preferring `L8` on ties; neutral defaults `= 2048`).
  2. **BT.2390-Style Cubic Hermite Knee (`dovi_fill_tm_lut`):** Identity when `src_max <= tgt_max && src_min >= tgt_min`; otherwise 1:1 up to `knee = tgt_min + 0.75 * (tgt_max - tgt_min)`, rolling off smoothly via cubic Hermite (`m_0 = 1, m_1 = 0` in Q12) to `tgt_max` at `src_max`, with chroma scale `tm_s = min((y << 12) / x, 0x1000)`.
  3. **Creative Trim Adjustment (`dovi_fill_tm_lut_ext`):** Applies midpoint slope `4096 + (trim_slope - 2048)/2`, PQ offset `(trim_offset - 2048)/8`, parabolic midtone bow `u(1-u) * (trim_power - 2048)`, and saturation multiplier `clamp(4096 + (trim_sat_gain - 2048)/2, 1024, 6144)`.

---

## 2.5 Core 3 Output DM (`dm_reg3[26]`, `0x68`) Across All Operating Modes `[VERIFIED-HW]` / `[OBSERVED-KO]`

Core 3 (`DOLBY_CORE3_REG_START = 0x3600`) converts blended 12-bit 4%-CT VPP `ICtCp_DM` into the output wire domain. Two architectural facts from `dovi.ko` (`0x1618`, `0x19cc..0x1aa4`, `CommitSigEnv2KsOMap` `0xf9d0..0x10024`) and `amdv_hw.c` govern `dm_reg3`:
1. **TV-LED always runs `mode=5` (`YCC_TUNNEL_RGB8`) with active IPT OMap** (`core3_bypass_omap = false`, `SWAP_CTRL6 = 0x10000000`, `DIAG_CTRL = 0`). Legacy `mode=1` (`IPT_TUNNEL_RGB8`, OMap bypassed) never appears in `dovi.ko` v2.6 writes to `CORE3_REG_START + 1`.
2. **HDR10 (`mode=2`), SDR10 (`mode=3`), SDR8 (`mode=4`), and LLDV (`mode=2`) all run 12-bit internal Core 3 arithmetic:**
   - `[OBSERVED-KO]` (`amdv.c:1756-1770` `get_mute_type`, `amdv_hw.c:4877-4903`, `hdmi_tx_hw.c:145`): Vendor G12B runs `mode=2/3/4` with `CORE3_DIAG_CTRL = 0`, `VPP_MATRIX_CTRL = 0`, and `VPP_DOLBY_CTRL = (old & ~0xce) | BIT(14) | 0x08` (`0x4008`) while feeding YUV-only `hdmitx`, and classifies modes `2/3/4` as `MUTE_TYPE_YUV` (muted by zeroing `dm_reg3[16..17]`). From this it is **`[INFERRED]`** that Core 3 executes its internal 12-bit `rgb2yuv` stage (`dm_reg3[18..25]`) in RTL when `CORE3_DIAG_CTRL == 0` and outputs YUV directly to VENC.
   - `[OBSERVED-KO]` (`amdv_hw.c:3087-3132`, `amcsc.c:2952-3010`): When `CORE3_DIAG_CTRL == 0x20` (`LLDV YUV422`) or `0x03` (`LLDV RGB444`), Core 3 taps its diagnostic `(G, B, R)` bus *before* internal `rgb2yuv`; `LLDV RGB444` sends RGB straight to HDMI, whereas `LLDV YUV422` converts `(G, B, R) -> YUV` in VPP's post-matrix (`VPP_DOLBY_CTRL = (old & ~0xce) | BIT(14) | 0xca` [`0x40ca`], `VPP_MATRIX_CTRL = 1`; see Part 4 §4.4).

### Bit-Exact Core 3 Mode and `dm_reg3[0..25]` Register Table `[VERIFIED-HW]` / `[OBSERVED-KO]`

| Idx | VCBUS | Field | TV-LED `mode=5`<br/>`[VERIFIED-HW]` | Legacy `mode=1`<br/>`[OBSERVED-KO]` | LLDV YUV422 (LG OLED)<br/>`[VERIFIED-HW]`‡ | LLDV RGB444 (LG OLED)<br/>`[OBSERVED-KO]`‡ | HDR10 `mode=2`<br/>`[VERIFIED-HW]` | SDR8 `mode=4` (`3`=10b)<br/>`[OBSERVED-KO]` |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| — | `0x3601` | `CORE3_REG_START+1` | **`0x00000005`** | `0x00000001` | **`0x00000002`** | **`0x00000002`** | **`0x00000002`** | **`0x00000004`** (`3`) |
| — | `0x36f7` | `CORE3_SWAP_CTRL6` | **`0x10000000`** | `0x10000000` | `0x00000000` | `0x00000000` | `0x00000000` | `0x00000000` |
| — | `0x36f8` | `CORE3_DIAG_CTRL` | `0x00000000` | `0x00000000` | **`0x00000020`** | **`0x00000003`** | `0x00000000` | `0x00000000` |
| `0` | `0x3606` | `d2c_coeff1` | **`0x011a4000`** | `0x00000000` | **`0x011a4000`** | **`0x011a4000`** | **`0x011a4000`** | **`0x011a4000`** |
| `1` | `0x3607` | `d2c_coeff2` | **`0x4000071b`** | `0x00000000` | **`0x4000071b`** | **`0x4000071b`** | **`0x4000071b`** | **`0x4000071b`** |
| `2` | `0x3608` | `d2c_coeff3` | **`0xf8e5fee6`** | `0x00000000` | **`0xf8e5fee6`** | **`0xf8e5fee6`** | **`0xf8e5fee6`** | **`0xf8e5fee6`** |
| `3` | `0x3609` | `d2c_coeff4` | **`0x47af4000`** | `0x00000000` | **`0x47af4000`** | **`0x47af4000`** | **`0x47af4000`** | **`0x47af4000`** |
| `4` | `0x360a` | `d2c_coeff5` | **`0x000eeb7b`** | `0x00000000` | **`0x000eeb7b`** | **`0x000eeb7b`** | **`0x000eeb7b`** | **`0x000eeb7b`** |
| `5` | `0x360b` | `b2a_coeff1` | **`0xfe8b42e8`** | `0x00000000` | **`0xc1e54cec`** | **`0xc1e54cec`** | **`0xd7e436fe`** | **`0xaadc62c9`** |
| `6` | `0x360c` | `b2a_coeff2` | **`0xfe8bfe8b`** | `0x00000000` | **`0xef35012d`** | **`0xef35012d`** | **`0xf358011e`** | **`0xead0025b`** |
| `7` | `0x360d` | `b2a_coeff3` | **`0xfe8b42e9`** | `0x00000000` | **`0xfd0323c6`** | **`0xfd0323c6`** | **`0xfcec1fbd`** | **`0xfc3928f7`** |
| `8` | `0x360e` | `b2a_coeff4` | **`0xfe8bfe8b`** | `0x00000000` | **`0xfd6d0015`** | **`0xfd6d0015`** | **`0xfe6aff97`** | **`0xfbc3ffd1`** |
| `9` | `0x360f` | `b2a_coeff5` | **`0x000e42e9`** | `0x00000000` | **`0x000c127d`** | **`0x000c127d`** | **`0x000c11ff`** | **`0x000c146d`** |
| `10` | `0x3610` | `eotf_param1` | `0x00000000` | `0x00000000` | **`0x000000a7`** | **`0x000000a7`** | `0x00000000` | **`0x0000999a`** |
| `11` | `0x3611` | `eotf_param2` | `0x9c400000` | `0x00000000` | **`0x0dfc4017`** | **`0x0dfc4017`** | **`0x0fa00000`** | **`0x01900000`** |
| `12` | `0x3612` | `ipt_scale` | **`0x00000fff`** | `0x00000fff` | **`0x00000db0`** | **`0x00000fff`** | **`0x00000db0`** | **`0x00000db0`** |
| `13` | `0x3613` | `ipt_off1` | **`0x00000000`** | `0x00000000` | **`0x00000100`** | **`0x00000000`** | **`0x00000100`** | **`0x00000100`** |
| `14` | `0x3614` | `ipt_off2` | `0x00000800` | `0x00000000` | `0x00000800` | `0x00000800` | `0x00000800` | `0x00000800` |
| `15` | `0x3615` | `ipt_off3` | `0x00000800` | `0x00000000` | `0x00000800` | `0x00000800` | `0x00000800` | `0x00000800` |
| `16` | `0x3616` | `output_range1` | **`0x0000fff0`** | `0x00000000` | **`0x00010000`** | **`0x00010000`** | **`0x00010000`** | **`0x00010000`** |
| `17` | `0x3617` | `output_range2` | `0x00000000` | `0x00000000` | `0x00000000` | `0x00000000` | `0x00000000` | `0x00000000` |
| `18` | `0x3618` | `rgb2yuv_coeff_reg1` | **`0x06660666`** | `0x00000000` | **`0x4a411cc5`** | **`0x00000001`** | **`0x4a411cc5`** | **`0x4e531749`** |
| `19` | `0x3619` | `rgb2yuv_coeff_reg2` | **`0x47480333`** | `0x00000000` | **`0xf05b067e`** | **`0x00000000`** | **`0xf05b067e`** | **`0xf32807e7`** |
| `20` | `0x361a` | `rgb2yuv_coeff_reg3` | **`0x0656b262`** | `0x00000000` | **`0x3803d7a0`** | **`0x00000001`** | **`0x3803d7a0`** | **`0x3803d4d2`** |
| `21` | `0x361b` | `rgb2yuv_coeff_reg4` | **`0x05b70ce4`** | `0x00000000` | **`0xcc7d3803`** | **`0x00000000`** | **`0xcc7d3803`** | **`0xcd1e3803`** |
| `22` | `0x361c` | `rgb2yuv_coeff_reg5` | **`0x000ced65`** | `0x00000000` | **`0x000ffb7e`** | **`0x00000001`** | **`0x000ffb7e`** | **`0x000ffadc`** |
| `23` | `0x361d` | `rgb2yuv_off0` | **`0x00000000`** | `0x00000000` | **`0x00000100`** | **`0x00000000`** | **`0x00000100`** | **`0x00000100`** |
| `24` | `0x361e` | `rgb2yuv_off1` | `0x00000800` | `0x00000000` | `0x00000800` | `0x00000000` | `0x00000800` | `0x00000800` |
| `25` | `0x361f` | `rgb2yuv_off2` | `0x00000800` | `0x00000000` | `0x00000800` | `0x00000000` | `0x00000800` | `0x00000800` |

*‡Every word of `TV-LED mode=5` and `LLDV YUV422 (LG OLED)` (including `0x3616 = 0x00010000` without 16-bit wrap!) is `[VERIFIED-HW]` against CoreELEC Golden `tv-led.json` and `lldv-yuv422.json` on Ugoos AM6B+. In `LLDV`, `b2a` (`0x360b..0x360f`) and `eotf_param1/2` (`0x3610..0x3611` = `(pq12_to_l(t_min_pq), pq12_to_l(t_max_pq))`) depend on the connected sink's VSVDB (shown above for LG OLED `eb0146d000480a7e86607694`, `t_min_pq = 20, t_max_pq = 3030`; when `!vsvdb.valid`, `LLDV` falls back to HDR10's `0xd7e436fe..0x000c11ff` and `(0, 0x0fa00000)`).*
