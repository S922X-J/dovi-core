# Part 4: Amlogic G12A/G12B VPU and Dolby IP Core 1A / 2A / 3 Hardware Programming Guide

**Provenance Key:** `[VERIFIED-HW]` live-verified on Ugoos AM6B+ (`Amlogic S922X-J` / `G12B`) + LG OLED; `[OBSERVED-KO]` directly observed in Amlogic GPL `amdv_hw.c` / `amcsc.c` / `set_hdr2_v0.c` / `video.c` and `dovi.ko` disassembly; `[INFERRED]` silicon hypothesis pending readback verification.

---

## 4.1 G12A/G12B VCBUS Address Space and VPU Pipeline Topology `[VERIFIED-HW]` / `[OBSERVED-KO]`

On Amlogic G12A/G12B (`S905X2`, `S922X`, `S922X-J`, `A311D`), all VPU and Dolby Vision IP registers reside on **VCBUS** (`io_base = 0xff900000`), indexed by 32-bit word number (`phys_addr = 0xff900000 + (vcbus_reg << 2)`):

| Hardware Block | VCBUS Word Range | Physical MMIO Range | Role in Pipeline | Live Status |
| --- | --- | --- | --- | --- |
| VIU Reset & DV Path Mux | `0x1a01`, `0x1a0c` | `0xff906804`, `0xff906830` | Per-core soft reset (`VIU_SW_RESET`) & active-low plane bypass (`DOLBY_PATH_CTRL`) | `[VERIFIED-HW]` |
| **Dolby Core 1A** | `0x3300 .. 0x33ff` | `0xff90cc00 .. 0xff90cffc` | Video BL (`VD1`) + FEL EL (`VD2`) Composer (`comp_reg`) + Input DM (`dm_reg1`, `dm_lut1`) | `[OBSERVED-KO]` (under live `VD1` debug) |
| **Dolby Core 2A** | `0x3400 .. 0x343f` | `0xff90d000 .. 0xff90d0fc` | Graphics (`OSD1`) Input DM (`dm_reg2`, `dm_lut2`) -> 12-bit 4%-CT IPT | `[VERIFIED-HW]` |
| OSD1 Matrix & VPP Blend | `0x3d60..0x3d6d`, `0x3968` | `0xff90f580..f5b4`, `0xff90e5a0` | Pre-Core 2A OSD1 RGB->YUV bypass (`0x3d6d`) & G12B IPT postblend dummy (`0x3968`) | `[VERIFIED-HW]` |
| **Dolby Core 3** | `0x3600 .. 0x36f8` | `0xff90d800 .. 0xff90dbe0` | Output DM (`dm_reg3`), TV-LED RGB8 metadata tunneling (`md_reg3`), LLDV `DIAG_CTRL` tap | `[VERIFIED-HW]` (TV-LED); `[OBSERVED-KO]` (LLDV/HDR10) |
| VPP Post-Matrix & DV Ctrl | `0x1d40..0x1d6a`, `0x1d93` | `0xff907500..75a8`, `0xff90764c` | VADJ/GainOff bypass, Core 3 enable (`VPP_DOLBY_CTRL`), LLDV YUV422 GBR->YUV post-matrix | `[VERIFIED-HW]` (`0x08`); `[OBSERVED-KO]` (`0xca`) |
| VPU HDMI Formatter | `0x271b`, `0x2743`, `0x27fc` | `0xff909c6c`, `9d0c`, `9ff0` | Channel order, 12->10 rounding bypass, 10->8 dither bypass -> `dw-hdmi` | `[VERIFIED-HW]` |

---

## 4.2 Global VIU, VPP, and Path-Routing Registers `[VERIFIED-HW]` / `[OBSERVED-KO]`

### Complete Mode-by-Mode VPU Register Table `[OBSERVED-KO]` / `[INFERRED]`

| Register | VCBUS | Phys Addr | TV-LED (`mode=5`)<br/>`[OBSERVED-KO]`† | LLDV YUV422<br/>`[OBSERVED-KO]` | LLDV RGB444<br/>`[OBSERVED-KO]` | HDR10 (`mode=2`)<br/>`[OBSERVED-KO]` | SDR8 (`mode=4`)<br/>`[OBSERVED-KO]` | DV Off (SDR Teardown)<br/>`[INFERRED]`‡ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `VIU_SW_RESET` | `0x1a01` | `0xff906804` | RMW pulse `BIT(1)` (C1A), `BIT(2)` (C2A) on 1st enable | same | same | same | same | `0` |
| `DOLBY_PATH_CTRL` `[3:0]` | `0x1a0c` | `0xff906830` | `0x8 \| ((!vd1 \|\| !el)<<1) \| (!osd1<<2) \| !vd1` (`0xb` OSD, `0xa` VD1+OSD, `0x8` FEL+OSD) | same | same | same | same | `0xf` (all bypass) |
| `VPP_WRAP_OSD1_MATRIX_EN_CTRL` | `0x3d6d` | `0xff90f5b4` | **`0x00000000`** | **`0x00000000`** | **`0x00000000`** | **`0x00000000`** | **`0x00000000`** | **`0x00000001`** (unconditional!) |
| `VPP_POST_BLEND_BLEND_DUMMY_DATA` | `0x3968` | `0xff90e5a0` | **`0x00008080`** | **`0x00008080`** | **`0x00008080`** | **`0x00008080`** | **`0x00008080`** | **`0x00108080`** (fallback) |
| `VPP_DUMMY_DATA1` | `0x1d69` | `0xff9075a4` | `0x00080200` | `0x00080200` | `0x00080200` | `0x00080200` | `0x00080200` | `0x00108080` (fallback) |
| `VPP_VADJ_CTRL` | `0x1d40` | `0xff907500` | `0x00000000` | `0x00000000` | `0x00000000` | `0x00000000` | `0x00000000` | **`0x00000002`** (`BIT(1)`) |
| `VPP_GAINOFF_CTRL0` | `0x1d6a` | `0xff9075a8` | `0x00000000` | `0x00000000` | `0x00000000` | `0x00000000` | `0x00000000` | save/restore (`0`) |
| `VPP_DOLBY_CTRL` | `0x1d93` | `0xff90764c` | **`0x00000008`** | **`0x000000ca`** | **`0x00000008`** | **`0x00000008`** | **`0x00000008`** | **`0x00000000`** |
| `VPP_MATRIX_CTRL` | `0x1d5f` | `0xff90757c` | **`0x00000000`** | **`0x00000001`** | **`0x00000000`** | **`0x00000000`** | **`0x00000000`** | **`0x00000000`** |
| `VPP_MATRIX_CLIP` | **`0x1d58`** | **`0xff907560`** | unchanged | `(old & ~0xf8) \| 0x40` | unchanged | unchanged | unchanged | save/restore |

*†Programmed values `[OBSERVED-KO]`; end-to-end Core 2A -> Core 3 TV-LED visual output is `[VERIFIED-HW]` (`IMG_0691.HEIC`).*
*‡Planned SDR teardown restore values `[INFERRED]`, pending `meson-drm.ko` rebuild and live verification. In the initial live teardown test (`IMG_0689.HEIC`, `[VERIFIED-HW]`), naive save/restore left the SDR console bright green with observed post-exit `/dev/mem` readback `0x3d6d=0x0`, `0x3968=0x8080`, `0x1d69=0x80200`, `0x1d40=0x0`, `0x1d6a=0x0`, `0x1d5f=0x0`, `0x1d58=0x0` (while `0x1d93=0x0`, `0x1a0c=0xf`).*

### Critical Silicon Quirks Uncovered During G12B Hardware Bring-Up `[VERIFIED-HW]` / `[INFERRED]`

1. **`VPP_WRAP_OSD1_MATRIX_EN_CTRL` (`0x3d6d` / `0xff90f5b4`) Reads-As-Zero on G12B (`[VERIFIED-HW]` Readback; `[INFERRED]` Cause & Planned Fix):**
   - Mainline `meson_viu_init()` writes `BIT(0) = 1` to `0x3d6d` so SDR `OSD1` (`XRGB8888`) converts from `RGB709 -> YUV709` limited (`+16, +128, +128`) before VPP blending.
   - When Core 2A is active, `0x3d6d` **must** be cleared to `0` so raw sRGB feeds Core 2A (`dm_reg2.y2rgb = Identity`). Leaving `0x3d6d = 1` feeds `(16, 128, 128)` black into Core 2A, turning the entire screen background bright green/cyan.
   - **Silicon Trap:** On G12B (`S922X-J`), live `/dev/mem` reads across the entire `VPP_WRAP_OSD1_MATRIX_*` block (`0x3d60..0x3d6d`) **always return `0x00000000`** even immediately after writing `BIT(0) = 1` (`[VERIFIED-HW]`; whether the RTL implements `0x3d60..0x3d6d` as write-only or gates readback behind a shadow/clock domain is `[INFERRED]`, as vendor `osd_hw.c` still lists `0x3d6d` in its register dump array). Saving `readl(0x3d6d)` (`0`) and restoring `0` on DV exit left `OSD1` RGB->YUV disabled in SDR mode (`IMG_0689.HEIC` green SDR console, `[VERIFIED-HW]`). The planned teardown fix (`[INFERRED]`, pending rebuild and live test) unconditionally writes `BIT(0) = 1` to `0x3d6d`.
2. **G12B Postblend Neutral Background (`VPP_POST_BLEND_BLEND_DUMMY_DATA` `0x3968` / `0xff90e5a0`, `[VERIFIED-HW]` Active / `[INFERRED]` Teardown Fallback):**
   - On G12A/G12B (`!legacy_vpp`), the active VPP postblend background register is `0x3968` (`VPP_DUMMY_DATA1` `0x1d69` is legacy GX/GXL VPP).
   - During DV/IPT operation, `0x3968` **must** be `0x00008080` (`I = 0x00, P = 0x80, T = 0x80` neutral IPT black; `0x00000000` corresponds to `P = -0.5, T = -0.5` saturated green).
   - Because mainline `meson_vpp_init()` leaves `0x3968` and `0x1d69` uninitialized at boot, live post-exit `/dev/mem` readback (`[VERIFIED-HW]`) observed stale `0x3968 = 0x8080`, `0x1d69 = 0x80200`, and `0x1d40 = 0x0`. The planned teardown fix (`[INFERRED]`, pending rebuild and live test) falls back to `0x00108080` (`Y = 0x10, Cb = 0x80, Cr = 0x80` SDR YUV black) whenever saved values are `0` or DV-active (`0x8080`/`0x80200`), and restores `VPP_VADJ_CTRL` (`0x1d40`) `BIT(1)` (`VPP_MINUS_BLACK_LVL_VADJ1_ENABLE`).
3. **`DOLBY_PATH_CTRL` (`0x1a0c` / `0xff906830`) Active-Low Bypass Bits (`[VERIFIED-HW]`):**
   - Bits `[3:0]` control path bypass (`1 = bypass core`, `0 = route plane through core`):
     - `BIT(0)`: `VD1` Base Layer -> Core 1A (`MUST be 1` whenever `!vd1_enabled` so an unclocked/idle Core 1A does not stall VPP!).
     - `BIT(1)`: `VD2` Enhancement Layer -> Core 1A composer (`0` only when FEL `el_active == true`; `1` otherwise).
     - `BIT(2)`: `OSD1` Graphics -> Core 2A (`0` when `osd1_enabled == true`; `1` otherwise).
     - `BIT(3)`: Unused Core 1B (`always 1` on G12A/G12B).
4. **`VPP_DOLBY_CTRL` (`0x1d93` / `0xff90764c`, `[VERIFIED-HW]` / `[OBSERVED-KO]`):**
   - `BIT(3)` (`0x08`) enables Core 3 on the VPP output path.
   - `BIT(1) | (3 << 6)` (`0xc2`, combined `0xca`) routes Core 3's diagnostic `(G, B, R)` bus through VPP's post-matrix and **must be set strictly for `LLDV YUV422` (`core3_diag_ctrl == 0x20`)**—never for `LLDV RGB444` (`0x03`), `TV-LED`, `HDR10`, or `SDR`!

---

## 4.3 Core 1A, Core 2A, and Core 3 `SWAP_CTRL`, Latch, and LUT DMA Sequences `[VERIFIED-HW]` / `[OBSERVED-KO]`

### Timing & `SWAP_CTRL` Parameter Comparison Across All Three Cores

| Core | Sizing Source | `SWAP_CTRL1` (HTotal / VTotal) | `SWAP_CTRL2` (Active W / H) | `SWAP_CTRL3` (`hwidth<<16 \| vwidth`) | `SWAP_CTRL4` (`hpotch<<16 \| vpotch`) | `SWAP_CTRL5` | `SWAP_CTRL6` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Core 1A** (`0x3300`) `[OBSERVED-KO]` | **VD1 BL source** `bl_w x bl_h` (never CRTC size!) | `((bl_w + 0x80) << 16) \| (bl_h + 0x40)` (`0x0f8008b0` @ 4K) | `(bl_w << 16) \| bl_h` (`0x0f000870` @ 4K) | `0x00080008` (`0x33f6`) | `0x00080010` (`0x33f7`) | `0x0000000a` (`0x33f8`) | — |
| **Core 2A** (`0x3400`) `[VERIFIED-HW]` | OSD `gw x gh` (clamped `>= 1920x1080` if `<1080p`) | `((gw + 0x40) << 16) \| (gh + 0x80)` (`0x0f4008f0` @ 4K) | `(gw << 16) \| gh` (`0x0f000870` @ 4K) | **`0x00100018`** (`0x3436`) | `(0x10 << 16) \| (gh > 1440 ? 0x10 : 0x20)` (`0x3437`) | **`0xa8000000`** (`0x3438`, G12!) | — |
| **Core 3** (`0x3600`) `[VERIFIED-HW]` | **CRTC display** `w x h` (`ht = w>1920 ? 0xc0 : 0x140`) | `((w + ht) << 16) \| (h + 0x60)` (`0x0fc008d0` @ 4K) | `(w << 16) \| h` (`0x0f000870` @ 4K) | **`0x00800010`** (`0x36f4`) | **`0x00040010`** (`0x36f5`) | `0x00000000` (`0x36f6`) | `tv_led ? 0x10000000 : 0` (`0x36f7`) |

*(Note two G12A/G12B register traps: `DOLBY_CORE2A_SWAP_CTRL5` at `0x3438` is **`0xa8000000`** on G12A/G12B vs `0xf8000000` on older TXLX; and `DOLBY_CORE3_SWAP_CTRL6` is **`0x36f7`**, not `0x36e6`.)*

### LUT DMA 4-Word Reverse-Endian Streaming (`dovi_write_lut`) `[VERIFIED-HW]`

Core 1A (`DMA_CTRL = 0x33f9`, `DMA_PORT = 0x33ff`) and Core 2A (`DMA_CTRL = 0x3439`, `DMA_PORT = 0x343f`) require the 1,280-word (`5 * 256`) `dm_lut_ipcore` struct to be streamed **after** strobing `REG_START + 3 = 1`, in **4-word reverse-endian groups**:

```c
dovi_wr(DMA_CTRL, 0x1401);
for (unsigned int i = 0; i < 1280; i += 4) {
    dovi_wr(DMA_PORT, words[i + 3]);
    dovi_wr(DMA_PORT, words[i + 2]);
    dovi_wr(DMA_PORT, words[i + 1]);
    dovi_wr(DMA_PORT, words[i + 0]);
}
```

### Ordered Hardware Programming & Latch Sequences

1. **Core 1A Commit (`0x3300`, `[OBSERVED-KO]`, currently under live `VD1` debug in `IMG_0691.HEIC`):**
   - On first activation, RMW-pulse `VIU_SW_RESET` (`0x1a01`) `BIT(1)` (`1 -> 0`).
   - Write `0x33f2` (`CLKGATE_CTRL`) = `0`, `0x33f4..0x33f8` (`SWAP_CTRL1..5`), `0x33f9` (`DMA_CTRL`) = `0`, `0x3304` = `4`, `0x3302` = `1`.
   - Compute `bypass_flag`:
     - `BIT(0)`: `!has_comp` (bypass composer for non-DV HDR10/SDR/HLG inputs)
     - `BIT(1)`: `core1_bypass_imap` (`false` in `mode=5` OMap; `true` only in legacy `mode=1`)
     - `BIT(2)`: `core1_bypass_imap || (core3_op_mode == 5)` (skip CVM tone-mapping LUT in TV-LED)
     - `BIT(3)`: `el_active && el_halfsize` (`el_41_mode` 1:2 spatial upsampler for 1080p EL on 4K BL)
   - Write `0x3301` (`REG_START + 1`) = `0x70 | bypass_flag` **twice** (hardware timing delay).
   - Write `0x3306..0x3320` <- `dm_reg1[0..26]` (`27` words) and `0x3332..0x33de` <- `comp_reg[0..172]` (`173` words).
   - **Latch:** Write `0x3303` (`REG_START + 3`) = `1` *before* LUT DMA.
   - Stream `dm_lut1` (`0x33f9 = 0x1401`, `1280` words to `0x33ff`) when dirty or first enable.
   - Write `0x33f3` (`SWAP_CTRL0`) = `BIT(0) | (el_active ? BIT(1) : 0) | (el_active && el_halfsize ? (BIT(2) | (0x3 << 4)) : 0)` (`0x01` BL-only, `0x03` 1:1 FEL, `0x37` 1:2 half-size FEL).
2. **Core 2A Commit (`0x3400`, `[VERIFIED-HW]`):**
   - Clamp sub-1080p OSD dimensions (`gw < 1920 && gh < 1080 -> 1920x1080`); RMW-pulse `VIU_SW_RESET` `BIT(2)` on first activation.
   - Write `0x3432 = 0`, `0x3433 = 0`, `0x3434..0x3438` (`SWAP_CTRL1..5`), `0x3439 = 0`.
   - Execute exact aliased handshake: `0x3402 = 1` (×2), `0x3401 = 2` (×2), `0x3401 = 0` (×2).
   - Write `0x3406..0x341d` <- `dm_reg2[0..23]` (`24` words).
   - **Latch:** Write `0x3403` = `1`, stream `dm_lut2` (`0x3439 = 0x1401`, `1280` words to `0x343f`), then enable `0x3433` (`SWAP_CTRL0`) = `1`.
3. **Core 3 Commit (`0x3600`, `[VERIFIED-HW]`):**
   - Write `0x36f0 = 0`, `0x36f2..0x36f7` (`SWAP_CTRL1..6`), `0x3605 = 7`, `0x3604 = 4`, `0x3604 = 2`, `0x3602 = 1`.
   - Write `0x3601` (`CORE3_REG_START + 1`) = `core3_op_mode` **twice**.
   - Write `0x3606..0x361f` <- `dm_reg3[0..25]` (`26` words).
   - If `tv_led`, write `0x3624 .. 0x3624 + md_reg3.size - 1` <- `md_reg3.raw_metadata[]` and zero-fill through `0x3624 + 128`.
   - **Mandatory Shadow Latch:** Write `0x3603` (`0xff90d80c`) = `1` (without strobing `0x3603 = 1`, `dm_reg3` and `md_reg3` remain unlatched!).
   - Write `0x36f8` (`CORE3_DIAG_CTRL`) = `core3_diag_ctrl` (`0x00`, `0x20`, or `0x03`) and `0x36f1` (`SWAP_CTRL0`) = `1`.

---

## 4.4 VPP GBR->YUV Post-Matrix (`VPP_MATRIX_CLIP 0x1d58`) for LLDV YUV422 `[OBSERVED-KO]`

When `CORE3_DIAG_CTRL == 0x20` (`LLDV YUV422`), Core 3 bypasses its internal `rgb2yuv` block and places diagnostic **`(G, B, R)`** channels onto VPP `(ch0, ch1, ch2)`. Software must convert `(G, B, R)` to 12-bit BT.2020 YCbCr using the VPP post-matrix (`amcsc.c` `enable_rgb_to_yuv_matrix_for_dvll`):

1. **Dynamic Scale Extraction to Q12:** Unpack signed `int16_t raw[0..8]` from `dm_reg3.rgb2yuv_coeff_reg1..5` and `scale = (rgb2yuv_coeff_reg5 >> 16) & 0x0f` (`15` for `k_bt2020_rgb_to_ycc_q15`). Round-shift each entry to Q12:
   - `scale > 12`: `sh = scale - 12`, `v[i] = (raw[i] + (1 << (sh - 1))) >> sh`
   - `scale <= 12`: `v[i] = raw[i] << (12 - scale)`
2. **GBR Column Permutation & Zero-Chroma Enforcement:**
   - Luma row (even sum): `c00 = v[1]` (G), `c01 = v[2]` (B), `c02 = ((c00 + c01 + v[0]) & ~1) - c00 - c01` (R).
   - Cb row (exact zero on D65 neutral): `c10 = v[4]`, `c11 = v[5]`, `c12 = -c10 - c11`.
   - Cr row (exact zero on D65 neutral): `c20 = v[7]`, `c21 = v[8]`, `c22 = -c20 - c21`.
   - Luma post-offset compensation: `off0 = (dm_reg3.rgb2yuv_off0 - ((0x1000 - (c00 + c01 + c02)) >> 1)) & 0xfff`.
3. **Register Programming (`VPP_MATRIX_CLIP` = **`0x1d58`**, NOT `0x1d64`!):**
   - **Critical Address Warning:** `VPP_MATRIX_CLIP` is VCBUS **`0x1d58`** (`0xff907560`, missing from upstream `meson_registers.h`); `0x1d64` (`0xff907590`) is `VPP_MATRIX_COEF22`! Writing `0x40` to `0x1d64` corrupts `c22` and leaves `0x1d58` at right-shift `10` (4× gain clipping!).
   - Set `VPP_MATRIX_CLIP` (`0x1d58`) bits `[7:5] = 2` (`>> 12`), `[4:3] = 0` (`(old & ~0xf8) | 0x40`).
   - Pack 13-bit signed (`& 0x1fff`) coefficients into `VPP_MATRIX_COEF00_01..COEF22` (`0x1d60..0x1d64`), write `VPP_MATRIX_OFFSET0_1` (`0x1d65`) = `off0 << 16`, clear `0x1d66..0x1d68` = `0`, and enable `VPP_MATRIX_CTRL` (`0x1d5f`) = `1`.

---

## 4.5 VPU HDMI Formatter, VD2 FEL Plane Routing, and DRM Lifecycle `[VERIFIED-HW]` / `[OBSERVED-KO]`

### Zero-Dither VPU HDMI Formatter (`meson_encoder_hdmi.c`) `[VERIFIED-HW]`

For deep-color (>8b) **and** 8-bit TV-LED RGB tunneling (`MEDIA_BUS_FMT_RGB888_1X24`):
- `VPU_HDMI_SETTING` (`0x271b` / `0xff909c6c`): channel mux `[7:5] = 4` (`CbYCr` / direct RGB 1:1 pin mapping to `dw-hdmi`), rate `[3:2] = 0`.
- `VPU_HDMI_FMT_CTRL` (`0x2743` / `0xff909d0c`): `fmt | (2 << 2)` (`0x08` for 4:4:4 RGB8/RGB10, `0x09` for 4:2:2 `UYVY12_1X24`), disabling 12->10 rounding.
- `VPU_HDMI_DITH_CNTL` (`0x27fc` / `0xff909ff0`): clear `BIT(4)` (10->8 dithering OFF) and copy sync polarity `hs_flag = (VPU_HDMI_SETTING >> 2) & 0x3` into bits `[3:2]`.

### VD2 Profile 7 FEL Enhancement-Layer Plane (`0061`) `[OBSERVED-KO]`

> **Live Hardware Status:** Verified via ARM64 `W=1` build and atomic plane checks; live dual-plane FEL video playback is pending verification after VD1 -> Core 1A debug completes.

- Allocates 3 dedicated canvas IDs (`canvas_id_vd2_0..2`) and programs `VD2_IF0_*` / `VIU_VD2_FMT_*` independently of `VD1` (disabling mainline's legacy `VD1 -> VD2` register mirroring).
- Validates `VD2` source dimensions `src_w x src_h` against **active `VD1` BL `src_w x src_h`** (allowing exact `1:1` or `1:2` half-resolution EL, never comparing against CRTC `hdisplay x vdisplay`).
- Sets `VPP_BLEND_VD2_H_START_END = src_w - 1` and `VPP_BLEND_VD2_V_START_END = src_h - 1`, while keeping **`VD2_BLEND_SRC_CTRL = 0`** so raw EL residual pixels feed Core 1A composer (`DOLBY_PATH_CTRL` `BIT(1) = 0`) without double-blending onto VPP postblend.

### DRM Atomic / VSYNC Ordering `[VERIFIED-HW]` / `[OBSERVED-KO]`

1. **`DRM_MODE_ATOMIC_TEST_ONLY` Isolation:** `atomic_check()` validates RPU blobs using dedicated scratch (`val_parser`, `val_parsed`, `val_comp_scratch`) so `TEST_ONLY` probes never mutate live 16-slot RPU history or staged register slots.
2. **Wire-Format Modeset Promotion:** Crossing `MESON_DOVI_MODE_*` boundaries sets `new_crtc_state->mode_changed = true` and re-runs `drm_atomic_helper_check_modeset()` so `dw-hdmi` renegotiates bus formats (`RGB888_1X24` vs `UYVY12_1X24` vs YUV).
3. **Commit & Teardown Ordering:** `dw_hdmi_setup()` runs during `commit_modeset_enables`, *before* `meson_crtc_atomic_flush()` writes VSIF / HDR10 InfoFrames and stages the VSYNC slot committed by `meson_dovi_hw_commit_vsync()`. On CRTC disable/unbind, `meson_dovi_hw_disable()` calls `synchronize_irq(vsync_irq)` outside `commit_lock` before executing `dovi_hw_bypass()`.

---

## 4.6 Concrete G12B Programmed Register Vectors (`3840x2160`) `[OBSERVED-KO]`

### Snapshot 4A: 4K (`3840x2160`) TV-LED `mode=5` Expected Programmed Registers (OSD1 + Core 2A + Core 3) `[OBSERVED-KO]`

Expected register values programmed by `meson_dovi_hw.c` (`[OBSERVED-KO]`; no live `/dev/mem` register dump was captured *during* active TV-LED—live `/dev/mem` readback was only captured post-exit). The resulting end-to-end visual output on Ugoos AM6B+ + LG OLED is `[VERIFIED-HW]` (`IMG_0691.HEIC`: active LG Dolby Vision badge, pitch-black background, crisp white console text, and accurate ARGB8888 OSD swatches):

```text
# VPP / VIU / Path Mux (OSD1 active, VD1 idle/bypassed -> DOLBY_PATH_CTRL = 0x0b)
# Note: 0x3d6d always reads back 0x00000000 on G12B, so 0x00000000 is the
# software-programmed write, never readback evidence.
0xff90f5b4 (0x3d6d VPP_WRAP_OSD1_MATRIX_EN_CTRL)    = 0x00000000  (write; readback is always 0)
0xff90e5a0 (0x3968 VPP_POST_BLEND_BLEND_DUMMY_DATA) = 0x00008080
0xff907500 (0x1d40 VPP_VADJ_CTRL)                   = 0x00000000
0xff9075a8 (0x1d6a VPP_GAINOFF_CTRL0)               = 0x00000000
0xff90757c (0x1d5f VPP_MATRIX_CTRL)                 = 0x00000000
0xff90764c (0x1d93 VPP_DOLBY_CTRL)                  = 0x00000008
0xff906830 (0x1a0c DOLBY_PATH_CTRL)                 = 0x0000000b

# Core 2A (3840x2160 OSD1)
0xff90d0d0 (0x3434 CORE2A_SWAP_CTRL1) = 0x0f4008f0
0xff90d0d4 (0x3435 CORE2A_SWAP_CTRL2) = 0x0f000870
0xff90d0d8 (0x3436 CORE2A_SWAP_CTRL3) = 0x00100018
0xff90d0dc (0x3437 CORE2A_SWAP_CTRL4) = 0x00100010
0xff90d0e0 (0x3438 CORE2A_SWAP_CTRL5) = 0xa8000000
0xff90d0cc (0x3433 CORE2A_SWAP_CTRL0) = 0x00000001

# Core 3 (3840x2160 TV-LED mode=5 IPT OMap + Tunneling)
0xff90dbc8 (0x36f2 CORE3_SWAP_CTRL1)  = 0x0fc008d0
0xff90dbcc (0x36f3 CORE3_SWAP_CTRL2)  = 0x0f000870
0xff90dbd0 (0x36f4 CORE3_SWAP_CTRL3)  = 0x00800010
0xff90dbd4 (0x36f5 CORE3_SWAP_CTRL4)  = 0x00040010
0xff90dbd8 (0x36f6 CORE3_SWAP_CTRL5)  = 0x00000000
0xff90dbdc (0x36f7 CORE3_SWAP_CTRL6)  = 0x10000000
0xff90dbe0 (0x36f8 CORE3_DIAG_CTRL)   = 0x00000000
0xff90d804 (0x3601 CORE3_REG_START+1) = 0x00000005
0xff90d80c (0x3603 CORE3_REG_START+3) = 0x00000001  (strobe latch)
0xff90dbc4 (0x36f1 CORE3_SWAP_CTRL0)  = 0x00000001
```

### Snapshot 4B: 4K (`3840x2160`) LLDV YUV422 VPP GBR->YUV Post-Matrix & Core 3 Tap `[OBSERVED-KO]`

Derived from `k_bt2020_rgb_to_ycc_q15` (`0x4a421cc5 .. 0x000ffb7e`, `off0 = 0x0100`) via `compute_vpp_gbr_post_matrix`:

```text
# VPP Post-Matrix (GBR -> BT.2020 YCbCr Q12, right-shift 12)
0xff907560 (0x1d58 VPP_MATRIX_CLIP)         = 0x00000040
0xff907580 (0x1d60 VPP_MATRIX_COEF00_01)    = 0x094800d0  (c00=+2376 G, c01=+208 B)
0xff907584 (0x1d61 VPP_MATRIX_COEF02_10)    = 0x03981af4  (c02=+920 R,  c10=-1292 G)
0xff907588 (0x1d62 VPP_MATRIX_COEF11_12)    = 0x07001e0c  (c11=+1792 B, c12=-500 R)
0xff90758c (0x1d63 VPP_MATRIX_COEF20_21)    = 0x19901f70  (c20=-1648 G, c21=-144 B)
0xff907590 (0x1d64 VPP_MATRIX_COEF22)       = 0x00000700  (c22=+1792 R)
0xff907594 (0x1d65 VPP_MATRIX_OFFSET0_1)    = 0x0fd80000  (off0=0x0fd8=-40, off1=0)
0xff907598..a0 (0x1d66..68 OFFSET2/PRE_OFF) = 0x00000000
0xff90757c (0x1d5f VPP_MATRIX_CTRL)         = 0x00000001
0xff90764c (0x1d93 VPP_DOLBY_CTRL)          = 0x000000ca

# Core 3 LLDV YUV422 Diagnostic Tap
0xff90dbdc (0x36f7 CORE3_SWAP_CTRL6)        = 0x00000000
0xff90d804 (0x3601 CORE3_REG_START+1)       = 0x00000002
0xff90dbe0 (0x36f8 CORE3_DIAG_CTRL)         = 0x00000020
0xff90d80c (0x3603 CORE3_REG_START+3)       = 0x00000001  (strobe latch)
```
