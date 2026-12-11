# Part 2: Fixed-Point Display Management, LMS Crosstalk, and LUTs

**Provenance Key:** `[VERIFIED-HW]` live-verified on Ugoos AM6B+ (`S922X-J` / `G12B`) + LG OLED; `[OBSERVED-KO]` directly observed in `dovi.ko` (`5.15_2.6_dovi_patched_fix_fel.ko`) disassembly and `amdv_hw.c`; `[INFERRED]` clean-room algorithmic reconstruction or silicon hypothesis.

---

## 2.1 Unified 4%-Crosstalk VPP IPT Blending Architecture `[VERIFIED-HW]` / `[OBSERVED-KO]`

On Amlogic G12A/G12B, video (`VD1` + optional `VD2` EL through **Core 1A**) and graphics (`OSD1` through **Core 2A**) are converted independently into a **common 12-bit PQ-encoded IPT blending domain with 4% LMS crosstalk (`CT(0.04)`)** before VPP postblend, and then mapped to the wire format by **Core 3**:

```mermaid
flowchart LR
    VD["VD1 BL (+ VD2 EL)"] --> C1["Core 1A: Composer + IMap<br/>(dm_reg1 + dm_lut1)"]
    OSD["OSD1 Raw sRGB<br/>(0x3d6d = 0)"] --> C2["Core 2A: Graphics IMap<br/>(dm_reg2 + dm_lut2)"]
    C1 -->|"12b IPT (4% CT)"| VPP["VPP Postblend<br/>(Dummy = 0x00008080)"]
    C2 -->|"12b IPT (4% CT)"| VPP
    VPP --> C3["Core 3: OMap + Tunnel<br/>(dm_reg3 + md_reg3)"]
    C3 -->|"mode=5: 12b IPT (2% CT)<br/>tunneled in RGB8"| TV["TV-LED HDMI"]
    C3 -->|"mode=2, DIAG=0x20: (G,B,R)<br/>-> VPP Post-Matrix"| LL422["LLDV YUV422 HDMI"]
    C3 -->|"mode=2, DIAG=0x03: RGB"| LL444["LLDV RGB444 HDMI"]
    C3 -->|"mode=2/4/3, DIAG=0:<br/>internal 12b rgb2yuv"| HDR["HDR10 / SDR YUV HDMI"]
```

- **Live Verification Status:** Core 3 TV-LED `mode=5` register/latch retention (`0x3601 = 5`, `0x36f7 = 0x10000000`, `0x36f8 = 0`, `dm_reg3[0..25]`, and `md_reg3` via `/dev/mem`), `VD1 -> Core 1A` `VPP_DOLBY_CTRL` `BIT(14)` sharpness + neutral chroma (`0x3301 = 0x70`), and SDR teardown (`0x3d6d |= BIT(0)`, `0x3968 = 0x00108080`, `0x1d69 = 0x04080200`) are **`[VERIFIED-HW]`** on AM6B+ + LG OLED (`IMG_0692.HEIC`). Live LG OLED TV-LED RGB8 de-tunneling (with `FC_DATAUTO2 = 0x10` every-frame VSIF + leading-`L1` `md_reg3`) and Core 3 LLDV / HDR10 / SDR output modes are **`[OBSERVED-KO]`** pending live TV test.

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

### The 2% (`CT(0.02)`) vs 4% (`CT(0.04)`) LMS Crosstalk Contract `[VERIFIED-HW]` / `[OBSERVED-KO]`

Dolby Vision uses two distinct LMS crosstalk matrices `CT(c) = (1 - 2c) * I + c * 11^T`:
1. **VPP Internal Domain (`4%` crosstalk, `c = 0.04`):**
   - Standard Profile 7 / Profile 8 RPUs supply `dm->rgb_to_lms_coef` with `c = 0.04` baked into `RGB -> LMS` (e.g. BT.2020 `{7222, 8771, 390; 2654, 12430, 1300; 0, 422, 15962}` Q14).
   - Core 2A OSD maps BT.709 sRGB into the exact same `4%`-crosstalk LMS space via `k_bt709_rgb_to_lms_q14`.
   - Core 3's `k_lms_to_bt2020_rgb_q12` (LLDV/HDR10) and `k_lms_to_bt709_rgb_q12` (SDR) invert `4%`-crosstalk LMS directly back to D65-balanced RGB.
2. **Profile 5 `IPTPQc2` Input & TV-LED `mode=5` Output (`2%` crosstalk, `c = 0.02`):**
   - Profile 5 (`signal_color_space == 2`) encodes input pixels with `2%` crosstalk (`CT(0.02)` = `{15729, 328, 328}` in Q14).
   - **Critical Core 1A Rule (`CommitMds2KsIMap` `0xebb0..0xece8`, `CommitIptRgb2LmsM33` `0xef74`):** When Core 3 runs `mode=5` OMap (or LLDV/HDR10/SDR), Core 1A **must not** bypass IMap (`core1_bypass_imap = false`) on Profile 5. Instead, Core 1A converts `IPT -> LMS_0.02` via `y2rgb = dm->ycc_to_rgb_coef`, then applies **`a2b = CT(0.04) * inv(CT(0.02))`** (`{15686, 349, 349}` Q14) and `c2d = k_lms_to_ipt_q12` so Profile 5 video blends with Core 2A OSD in `4%`-crosstalk VPP IPT. Bypassing Core 1A IMap would double-apply `CT(0.02) * inv(CT(0.04))` in Core 3!
   - **Critical Core 3 TV-LED `mode=5` Rule (`CommitSigEnv2KsOMap` `0xf9d0..0x10024`):** Core 3 converts blended VPP `4%`-CT IPT -> LMS via `d2c = k_ipt_to_lms_q15`, applies **`b2a = CT(0.02) * inv(CT(0.04))`** (`{17129, -373, -373}` Q14), and re-encodes 12-bit full-range `2%`-CT IPT via `rgb2yuv = k_lms_to_ipt_q12`, matching `rgb_to_lms_coef = CT(0.02)` advertised to the TV in `md_reg3`.

### Canonical Fixed-Point Matrices `[OBSERVED-KO]`

All D65-preserving matrices satisfy per-row sum `= 2^shift` (`±1` LSB rounding) for white/neutral preservation (preventing red/green tint errors). Individual matrix coefficients are `[OBSERVED-KO]` (or `[INFERRED]` for the clean-room D65 `k_bt709_rgb_to_lms_q14` preset); the packed TV-LED Core 3 `dm_reg3` and `md_reg3` matrices marked `†` are **`[VERIFIED-HW]`** for Core 3 register/latch retention via live `/dev/mem` readback on AM6B+ (`0xff90d818..0xff90d8e0`), while visual TV-LED de-tunneling on the LG OLED awaits live re-test:

| Matrix Symbol | Stage / Mode | Shift | Row-Major `int16_t[9]` Coefficients | Packed `u32[0..4]` (Hex) | Provenance |
| --- | --- | :---: | --- | --- | --- |
| `k_lms_to_ipt_q12` | Core 1A/2A `c2d`, Core 3 TV-LED `rgb2yuv` | `12` | `1638, 1638, 819,`<br/>`18248, -19870, 1622,`<br/>`3300, 1463, -4763` | `0x06660666, 0x47480333,`<br/>`0x0656b262, 0x05b70ce4,`<br/>`0x000ced65` | `[OBSERVED-KO]`† |
| `k_ipt_to_lms_q15` | Core 3 `d2c` (all active OMap modes) | `15` | `32767, 3196, 6725,`<br/>`32767, -3731, 4365,`<br/>`32767, 1069, -22180` | `0x0c7c7fff, 0x7fff1a45,`<br/>`0x110df16d, 0x042d7fff,`<br/>`0x000fa95c` | `[OBSERVED-KO]`† |
| `k_lms_ct_ratio_q14` | Core 3 TV-LED `mode=5` `b2a` (`CT(0.02)*inv(CT(0.04))`) | `14` | `17129, -373, -373,`<br/>`-373, 17129, -373,`<br/>`-373, -373, 17129` | `0xfe8b42e9, 0xfe8bfe8b,`<br/>`0xfe8b42e9, 0xfe8bfe8b,`<br/>`0x000e42e9` | `[OBSERVED-KO]`† |
| `k_lms_inv_ct_ratio_q14` | Core 1A Profile 5 `a2b` (`CT(0.04)*inv(CT(0.02))`) | `14` | `15686, 349, 349,`<br/>`349, 15686, 349,`<br/>`349, 349, 15686` | `0x015d3d46, 0x015d015d,`<br/>`0x015d3d46, 0x015d015d,`<br/>`0x000e3d46` | `[OBSERVED-KO]` |
| `k_bt709_rgb_to_lms_q14` | Core 2A OSD `a2b` (BT.709 -> 4%-CT LMS) | `14` | `5638, 9601, 1145,`<br/>`2736, 11761, 1887,`<br/>`279, 1491, 14614` | `0x25811606, 0x0ab00479,`<br/>`0x075f2df1, 0x05d30117,`<br/>`0x000e3916` | `[INFERRED]` |
| `k_lms_to_bt2020_rgb_q12` | Core 3 LLDV / HDR10 `b2a` (D65 row sum `4096`) | `12` | `14084, -10855, 867,`<br/>`-3071, 7378, -211,`<br/>`100, -416, 4412` | `0xd5993704, 0xf4010363,`<br/>`0xff2d1cd2, 0xfe600064,`<br/>`0x000c113c` | `[OBSERVED-KO]` |
| `k_bt2020_rgb_to_ycc_q15` | Core 3 LLDV YUV422 / HDR10 `rgb2yuv` | `15` | `7365, 19010, 1662,`<br/>`-4005, -10336, 14339,`<br/>`14339, -13187, -1154` | `0x4a421cc5, 0xf05b067e,`<br/>`0x3803d7a0, 0xcc7d3803,`<br/>`0x000ffb7e` | `[OBSERVED-KO]` |
| `k_lms_to_bt709_rgb_q12` | Core 3 SDR8 / SDR10 `b2a` | `12` | `19723, -16169, 543,`<br/>`-4603, 9575, -876,`<br/>`93, -668, 4671` | `0xc0d74d0b, 0xee05021f,`<br/>`0xfc942567, 0xfd64005d,`<br/>`0x000c123f` | `[OBSERVED-KO]` |
| `k_bt709_rgb_to_ycc_q15` | Core 3 SDR8 / SDR10 `rgb2yuv` | `15` | `5961, 20051, 2023,`<br/>`-3288, -11054, 14339,`<br/>`14339, -13026, -1316` | `0x4e531749, 0xf32807e7,`<br/>`0x3803d4d2, 0xcd1e3803,`<br/>`0x000ffadc` | `[OBSERVED-KO]` |
| `k_identity_q0` | Core 3 LLDV RGB444 `rgb2yuv` | `0` | `1, 0, 0, 0, 1, 0, 0, 0, 1` | `0x00000001, 0x00000000,`<br/>`0x00000001, 0x00000000,`<br/>`0x00000001` | `[OBSERVED-KO]` |
| `k_out_dm_ipt_to_lms_q13` | TV-LED Output DM `ycc_to_rgb_coef` (`Inv(LMS->IPT)`) | `13` | `8192, 799, 1681,`<br/>`8192, -933, 1091,`<br/>`8192, 267, -5545` | Serialized as `9 * BE16` in `md_reg3` | `[OBSERVED-KO]`† |
| `k_out_dm_ct02_q14` | TV-LED Output DM `rgb_to_lms_coef` (`CT(0.02)`) | `14` | `15729, 328, 328,`<br/>`328, 15729, 328,`<br/>`328, 328, 15729` | Serialized as `9 * BE16` in `md_reg3` | `[OBSERVED-KO]`† |

*†Packed words verified bit-for-bit in Core 3 silicon via live `/dev/mem` readback (`0xff90d818..0xff90d8e0`, `[VERIFIED-HW]`); visual sink de-tunneling on LG OLED awaits live re-test with every-frame VSIF + leading-`L1` `md_reg3`. Vendor `dovi.ko` uses a slightly different BT.709 OSD preset `0x21ef1442..0x000e3c78` (`[OBSERVED-KO]`) vs the clean-room D65 `{5638, 9601, 1145; ...}` preset (`[INFERRED]`) programmed in `0056`.*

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

### Core 1A Video DM Layout (`dm_reg_ipcore1`, `108 B` / `27 * u32`, VCBUS `0x3306..0x3320`) `[OBSERVED-KO]`

| Word | VCBUS | Field | Formula / Value |
| ---: | --- | --- | --- |
| `0..1` | `0x3306..0x3307` | `s_range`, `s_range_inverse` | From `dm->signal_bit_depth` (default `12`) and `dm->signal_full_range_flag` |
| `2..4` | `0x3308..0x330a` | `frame_fmt1`, `frame_fmt2`, `frame_pixel_def` | CVM bypass normalization scale and `{Y, U, V}` offsets |
| `5..9` | `0x330b..0x330f` | `y2rgb_coeff1..5` | `pack_m33_regs(dm->ycc_to_rgb_coef, 13)` (fallback BT.2020 YCC->RGB Q13) |
| `10..12` | `0x3310..0x3312` | `y2rgb_off1..3` | `compute_yuv2rgb_offsets(y2rgb, off_y, off_uv)` |
| `13` | `0x3313` | `eotf` | `1` = Hardware PQ EOTF (`DOVI`/`HDR10`); `0` = `dm_lut1.g_2_l` (`SDR`/`HLG`) |
| `14..18` | `0x3314..0x3318` | `a2b_coeff1..5` | `k_lms_inv_ct_ratio_q14` (shift `14`) if Profile 5 IPT; else `dm->rgb_to_lms_coef` (shift `14`) |
| `19..23` | `0x3319..0x331d` | `c2d_coeff1..5` | `pack_m33_regs(k_lms_to_ipt_q12, 12)` |
| `24` | `0x331e` | `c2d_off` | `0x00000000` |
| `25..26` | `0x331f..0x3320` | `active_left_top`, `active_bottom_right` | L5 `((top << 16) \| left)`, `((bot << 16) \| right)` (`0` if L5 absent) |

### Core 2A Graphics DM Layout (`dm_reg_ipcore2`, `96 B` / `24 * u32`, VCBUS `0x3406..0x341d`) `[OBSERVED-KO]`

Programmed identically across all DV/HDR10/SDR modes for 8-bit full-range sRGB `OSD1` (with `VPP_WRAP_OSD1_MATRIX_EN_CTRL = 0`):

| Word | VCBUS | Field | Exact Value (`3840x2160` OSD) | Notes |
| ---: | --- | --- | --- | --- |
| `0` | `0x3406` | `s_range` | `0x000000ff` | `min = 0, span = 255` |
| `1` | `0x3407` | `s_range_inverse` | `0x00010101` | `0xffffffff / (255 << 8)` |
| `2..6` | `0x3408..0x340c` | `y2rgb_coeff1..5` | `0x00002000, 0x00000000, 0x20000000, 0x00000000, 0x000d2000` | Q13 `3x3` Identity (`8192` diag, shift `13`) |
| `7..9` | `0x340d..0x340f` | `y2rgb_off1..3` | `0x00000000, 0x00000000, 0x00000000` | Raw sRGB has zero YUV offset |
| `10` | `0x3410` | `frame_fmt` | `0x00000000` | Graphics format `0` |
| `11` | `0x3411` | `eotf` | `0x00000000` | Use `dm_lut2.g_2_l` (`BT.1886` `0.005..100` nits) |
| `12..16` | `0x3412..0x3416` | `a2b_coeff1..5` | `0x25811606, 0x0ab00479, 0x075f2df1, 0x05d30117, 0x000e3916` | `k_bt709_rgb_to_lms_q14` (shift `14`) |
| `17..21` | `0x3417..0x341b` | `c2d_coeff1..5` | `0x06660666, 0x47480333, 0x0656b262, 0x05b70ce4, 0x000ced65` | `k_lms_to_ipt_q12` (shift `12`) |
| `22` | `0x341c` | `c2d_off` | `0x00000000` | Zero IPT offset |
| `23` | `0x341d` | `vdr_res` | `0x010e0f00` (`3840x2160`) / `0x00870780` (`1920x1080`) | `(gw & 0x1fff) \| ((gh & 0x1fff) << 13)` |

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

### Exact Identity / Bypass LUT (`CreateToneCurve` `0x11968..0x11a98`) `[OBSERVED-KO]`

Used for Core 1A in TV-LED mode (`tv_led == true`, where tone mapping occurs in the TV) and Core 2A OSD:
- For `k = 0 .. 511` (`i = k >> 1`):
  - `t = (k * 0x00080400u) + 0x2000u`
  - `e_k = ((t & 0xffff0000u) < 0x10000000u) ? (uint16_t)(t >> 16) : 0x0fffu` (`e_0 = 0`, `e_1 = 8`, ..., `e_510 = 0x0ffc`, `e_511 = 0x0fff`)
  - `tm_lut_i[i] = pack_lut_pair(e_{2i}, e_{2i+1})`
- `tm_lut_s[0..255] = sm_lut_i[0..255] = sm_lut_s[0..255] = 0x08001000`
- `g_2_l[0..255] = 0` (overwritten with `BT.1886` on Core 2A OSD or SDR video, or `HLG_1000` on HLG video).

### Clean-Room ST 2084 Q18, `g_2_l`, and Trim-Aware Hermite Tone Mapping `[INFERRED]`

To avoid copying proprietary `dovi.ko` `CreateToneCurve` float/fixed tables while matching hardware register units:
- **ST 2084 PQ12 <-> Q18 (`dovi_pq12_to_l`, `dovi_l_to_pq12`):** Piecewise linear interpolation over 65 exact ST 2084 Q18 anchors (`idx = pq12 >> 6`, span `64` for segments `0..62` and `63` for segment `63`, mapping `0 -> 0` and `4095 -> 0x9c400000`; round-trip error `<= 1` PQ12 LSB across `0..4095`).
- **`g_2_l[256]` Presets (`dovi_fill_g2l_lut`):** Linear interpolation across 33 Q18 anchors:
  - `DOVI_G2L_SDR_BT1886`: `0.005 .. 100.0` nits (`g_2_l[0] = 1311`, `g_2_l[255] = 26,214,400 = 0x01900000`).
  - `DOVI_G2L_HLG_1000`: ITU-R BT.2100 HLG (`0 .. 1,000.0` nits, system gamma `1.2`, `g_2_l[0] = 0`, `g_2_l[255] = 262,144,000 = 0x0fa00000`).
- **Source-Side Tone Mapping (`LLDV`, `HDR10`, `SDR`):**
  1. **Trim Extraction (`dovi_extract_trim_params`):** Start from `dm->source_min_pq` / `source_max_pq`, override with `L1` (`min, max, avg`), add signed `L3` deltas (`val - 2048`), and select the `L2` or `L8` (`1->2081, 18->2851, 27->3079, 37->3388, 48->3696`) block closest to sink `target_max_pq` (preferring `L8` on ties; neutral defaults `= 2048`).
  2. **BT.2390-Style Cubic Hermite Knee (`dovi_fill_tm_lut`):** Identity when `src_max <= tgt_max && src_min >= tgt_min`; otherwise 1:1 up to `knee = tgt_min + 0.75 * (tgt_max - tgt_min)`, rolling off smoothly via cubic Hermite (`m_0 = 1, m_1 = 0` in Q12) to `tgt_max` at `src_max`, with chroma scale `tm_s = min((y << 12) / x, 0x1000)`.
  3. **Creative Trim Adjustment (`dovi_fill_tm_lut_ext`):** Applies midpoint slope `4096 + (trim_slope - 2048)/2`, PQ offset `(trim_offset - 2048)/8`, parabolic midtone bow `u(1-u) * (trim_power - 2048)`, and saturation multiplier `clamp(4096 + (trim_sat_gain - 2048)/2, 1024, 6144)`.

---

## 2.5 Core 3 Output DM (`dm_reg3[26]`, `0x68`) Across All Operating Modes `[VERIFIED-HW]` / `[OBSERVED-KO]`

Core 3 (`DOLBY_CORE3_REG_START = 0x3600`) converts blended 12-bit 4%-CT VPP IPT into the output wire domain. Two architectural facts from `dovi.ko` (`0x1618`, `0x19cc..0x1aa4`, `CommitSigEnv2KsOMap` `0xf9d0..0x10024`) and `amdv_hw.c` govern `dm_reg3`:
1. **TV-LED always runs `mode=5` (`YCC_TUNNEL_RGB8`) with active IPT OMap** (`core3_bypass_omap = false`, `SWAP_CTRL6 = 0x10000000`, `DIAG_CTRL = 0`). Legacy `mode=1` (`IPT_TUNNEL_RGB8`, OMap bypassed) never appears in `dovi.ko` v2.6 writes to `CORE3_REG_START + 1`.
2. **HDR10 (`mode=2`), SDR10 (`mode=3`), SDR8 (`mode=4`), and LLDV (`mode=2`) all run 12-bit internal Core 3 arithmetic:**
   - `[OBSERVED-KO]` (`amdv.c:1756-1770` `get_mute_type`, `amdv_hw.c:4877-4903`, `hdmi_tx_hw.c:145`): Vendor G12B runs `mode=2/3/4` with `CORE3_DIAG_CTRL = 0`, `VPP_MATRIX_CTRL = 0`, and `VPP_DOLBY_CTRL = (old & ~0xce) | BIT(14) | 0x08` (`0x4008`) while feeding YUV-only `hdmitx`, and classifies modes `2/3/4` as `MUTE_TYPE_YUV` (muted by zeroing `dm_reg3[16..17]`). From this it is **`[INFERRED]`** that Core 3 executes its internal 12-bit `rgb2yuv` stage (`dm_reg3[18..25]`) in RTL when `CORE3_DIAG_CTRL == 0` and outputs YUV directly to VENC.
   - `[OBSERVED-KO]` (`amdv_hw.c:3087-3132`, `amcsc.c:2952-3010`): When `CORE3_DIAG_CTRL == 0x20` (`LLDV YUV422`) or `0x03` (`LLDV RGB444`), Core 3 taps its diagnostic `(G, B, R)` bus *before* internal `rgb2yuv`; `LLDV RGB444` sends RGB straight to HDMI, whereas `LLDV YUV422` converts `(G, B, R) -> YUV` in VPP's post-matrix (`VPP_DOLBY_CTRL = (old & ~0xce) | BIT(14) | 0xca` [`0x40ca`], `VPP_MATRIX_CTRL = 1`; see Part 4 §4.4).

### Bit-Exact Core 3 Mode and `dm_reg3[0..25]` Register Table `[VERIFIED-HW]` / `[OBSERVED-KO]`

| Idx | VCBUS | Field | TV-LED `mode=5`<br/>`[VERIFIED-HW]`† | Legacy `mode=1`<br/>`[OBSERVED-KO]` | LLDV YUV422<br/>`[OBSERVED-KO]` | LLDV RGB444<br/>`[OBSERVED-KO]` | HDR10 `mode=2`<br/>`[OBSERVED-KO]` | SDR8 `mode=4` (`3`=10b)<br/>`[OBSERVED-KO]` |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| — | `0x3601` | `CORE3_REG_START+1` | **`0x00000005`** | `0x00000001` | **`0x00000002`** | **`0x00000002`** | **`0x00000002`** | **`0x00000004`** (`3`) |
| — | `0x36f7` | `CORE3_SWAP_CTRL6` | **`0x10000000`** | `0x10000000` | `0x00000000` | `0x00000000` | `0x00000000` | `0x00000000` |
| — | `0x36f8` | `CORE3_DIAG_CTRL` | `0x00000000` | `0x00000000` | **`0x00000020`** | **`0x00000003`** | `0x00000000` | `0x00000000` |
| `0` | `0x3606` | `d2c_coeff1` | `0x0c7c7fff` | `0x00000000` | `0x0c7c7fff` | `0x0c7c7fff` | `0x0c7c7fff` | `0x0c7c7fff` |
| `1` | `0x3607` | `d2c_coeff2` | `0x7fff1a45` | `0x00000000` | `0x7fff1a45` | `0x7fff1a45` | `0x7fff1a45` | `0x7fff1a45` |
| `2` | `0x3608` | `d2c_coeff3` | `0x110df16d` | `0x00000000` | `0x110df16d` | `0x110df16d` | `0x110df16d` | `0x110df16d` |
| `3` | `0x3609` | `d2c_coeff4` | `0x042d7fff` | `0x00000000` | `0x042d7fff` | `0x042d7fff` | `0x042d7fff` | `0x042d7fff` |
| `4` | `0x360a` | `d2c_coeff5` | `0x000fa95c` | `0x00000000` | `0x000fa95c` | `0x000fa95c` | `0x000fa95c` | `0x000fa95c` |
| `5` | `0x360b` | `b2a_coeff1` | **`0xfe8b42e9`** | `0x00000000` | `0xd5993704` | `0xd5993704` | `0xd5993704` | `0xc0d74d0b` |
| `6` | `0x360c` | `b2a_coeff2` | **`0xfe8bfe8b`** | `0x00000000` | `0xf4010363` | `0xf4010363` | `0xf4010363` | `0xee05021f` |
| `7` | `0x360d` | `b2a_coeff3` | **`0xfe8b42e9`** | `0x00000000` | `0xff2d1cd2` | `0xff2d1cd2` | `0xff2d1cd2` | `0xfc942567` |
| `8` | `0x360e` | `b2a_coeff4` | **`0xfe8bfe8b`** | `0x00000000` | `0xfe600064` | `0xfe600064` | `0xfe600064` | `0xfd64005d` |
| `9` | `0x360f` | `b2a_coeff5` | **`0x000e42e9`** | `0x00000000` | `0x000c113c` | `0x000c113c` | `0x000c113c` | `0x000c123f` |
| `10` | `0x3610` | `eotf_param1` | `0x00000000` | `0x00000000` | `0x00000000` | `0x00000000` | `0x00000000` | `0x00000000` |
| `11` | `0x3611` | `eotf_param2` | `0x9c400000` | `0x00000000` | `0x9c400000` | `0x9c400000` | `0x9c400000` | **`0x01900000`** |
| `12` | `0x3612` | `ipt_scale` | **`0x00000fff`** | `0x00000fff` | **`0x00000db0`** | **`0x00000fff`** | **`0x00000db0`** | **`0x00000db0`** |
| `13` | `0x3613` | `ipt_off1` | **`0x00000000`** | `0x00000000` | **`0x00000100`** | **`0x00000000`** | **`0x00000100`** | **`0x00000100`** |
| `14` | `0x3614` | `ipt_off2` | `0x00000800` | `0x00000000` | `0x00000800` | `0x00000800` | `0x00000800` | `0x00000800` |
| `15` | `0x3615` | `ipt_off3` | `0x00000800` | `0x00000000` | `0x00000800` | `0x00000800` | `0x00000800` | `0x00000800` |
| `16` | `0x3616` | `output_range1` | **`0x0000fff0`** | `0x00000000` | **`0x00010000`**\* | **`0x00010000`**\* | **`0x00010000`**\* | **`0x00010000`**\* |
| `17` | `0x3617` | `output_range2` | `0x00000000` | `0x00000000` | `0x00000000` | `0x00000000` | `0x00000000` | `0x00000000` |
| `18` | `0x3618` | `rgb2yuv_coeff_reg1` | **`0x06660666`** | `0x00000000` | **`0x4a421cc5`** | **`0x00000001`** | **`0x4a421cc5`** | **`0x4e531749`** |
| `19` | `0x3619` | `rgb2yuv_coeff_reg2` | **`0x47480333`** | `0x00000000` | **`0xf05b067e`** | **`0x00000000`** | **`0xf05b067e`** | **`0xf32807e7`** |
| `20` | `0x361a` | `rgb2yuv_coeff_reg3` | **`0x0656b262`** | `0x00000000` | **`0x3803d7a0`** | **`0x00000001`** | **`0x3803d7a0`** | **`0x3803d4d2`** |
| `21` | `0x361b` | `rgb2yuv_coeff_reg4` | **`0x05b70ce4`** | `0x00000000` | **`0xcc7d3803`** | **`0x00000000`** | **`0xcc7d3803`** | **`0xcd1e3803`** |
| `22` | `0x361c` | `rgb2yuv_coeff_reg5` | **`0x000ced65`** | `0x00000000` | **`0x000ffb7e`** | **`0x00000001`** | **`0x000ffb7e`** | **`0x000ffadc`** |
| `23` | `0x361d` | `rgb2yuv_off0` | **`0x00000000`** | `0x00000000` | **`0x00000100`** | **`0x00000000`** | **`0x00000100`** | **`0x00000100`** |
| `24` | `0x361e` | `rgb2yuv_off1` | `0x00000800` | `0x00000000` | `0x00000800` | `0x00000000` | `0x00000800` | `0x00000800` |
| `25` | `0x361f` | `rgb2yuv_off2` | `0x00000800` | `0x00000000` | `0x00000800` | `0x00000000` | `0x00000800` | `0x00000800` |

*†Every word in the `TV-LED mode=5` column (`0x3601 = 0x5`, `0x36f7 = 0x10000000`, `0x36f8 = 0x0`, and `dm_reg3[0..25]` at `0xff90d818..0xff90d87c`, including `0x3616 = 0x0000fff0`) was read back bit-for-bit on live Ugoos AM6B+ silicon via `/dev/mem` (`[VERIFIED-HW]`); visual TV-LED de-tunneling on the LG OLED awaits live re-test with every-frame VSIF (`FC_DATAUTO2 = 0x10`) and leading-`L1` `md_reg3`.*

*\*`[INFERRED]` RTL Width Check on `0x3616` (`0xff90d858`): `dovi.ko` (`0xfe64..0xfeb0`) computes `output_range1 = (span << 16) / ((1 << bd) - 1) = 0x00010000` for full-range Core 3 RGB (`0x0000fff0` only on TV-LED IPT `0xfc4c`). During live LLDV/HDR10 bring-up, verify `devmem 0xff90d858` readback: if G12B RTL implements `0x3616` as 16-bit `[15:0]`, `0x10000` wraps to `0` (which mutes Core 3 YUV) and must be clamped to `0x0000ffff`.*
