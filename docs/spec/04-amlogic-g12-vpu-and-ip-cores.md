# Part 4: Amlogic G12A/G12B VPU and Dolby IP Core 1A / 2A / 3 Hardware Programming Guide

**Provenance Key:** `[VERIFIED-HW]` live-verified on Ugoos AM6B+ (`Amlogic S922X-J` / `G12B`) + LG OLED; `[OBSERVED-KO]` directly observed in Amlogic GPL `amdv_hw.c` / `amcsc.c` / `set_hdr2_v0.c` / `video.c` and `dovi.ko` disassembly; `[INFERRED]` silicon hypothesis pending readback verification.

---

## 4.1 G12A/G12B VCBUS Address Space and VPU Pipeline Topology `[VERIFIED-HW]` / `[OBSERVED-KO]`

On Amlogic G12A/G12B (`S905X2`, `S922X`, `S922X-J`, `A311D`), all VPU and Dolby Vision IP registers reside on **VCBUS** (`io_base = 0xff900000`), indexed by 32-bit word number (`phys_addr = 0xff900000 + (vcbus_reg << 2)`), while the Synopsys `dw-hdmi` controller uses **direct 8-bit byte MMIO** at `0xff600000 + byte_offset`:

| Hardware Block | VCBUS / Byte Offset | Physical MMIO Range | Role in Pipeline | Live Status |
| --- | --- | --- | --- | --- |
| VIU Reset & DV Path Mux | `0x1a01`, `0x1a0c` | `0xff906804`, `0xff906830` | Per-core soft reset (`VIU_SW_RESET`) & active-low plane bypass (`DOLBY_PATH_CTRL`) | `[VERIFIED-HW]` |
| VD1/VD2/OSD1 HDR2, MIF & AFBC | `0x1aeb`, `0x318b`, `0x3216`, `0x3236`, `0x3800..0x38dc` | `0xff906bac`, `c62c`, `c858`, `c8d8`, `e000..e370` | `AFBC_VD_CFMT_CTRL` (`0x10310c11`), `G12_VD1/VD2_IF0_GEN_REG3`, `VD1/VD2/OSD1_HDR2_CTRL` (`0x0001c040`) + `MATRIXI/O` (`0x383b/c, 0x388b/c, 0x38db/c = 0`) | `[VERIFIED-HW]` |
| **Dolby Core 1A** | `0x3300 .. 0x33ff` | `0xff90cc00 .. 0xff90cffc` | Video BL (`VD1`) + FEL EL (`VD2`) Composer (`comp_reg`) + Input DM (`dm_reg1`, `dm_lut1`) -> 12b 4%-CT `ICtCp_DM` | `[VERIFIED-HW]` (BL & Dual-Layer FEL Visual PASS) |
| **Dolby Core 2A** | `0x3400 .. 0x343f` | `0xff90d000 .. 0xff90d0fc` | Graphics (`OSD1`) Input DM (`dm_reg2`, `dm_lut2`) -> 12-bit 4%-CT `ICtCp_DM` | `[VERIFIED-HW]` (4K & 1080p OSD Visual PASS) |
| OSD1 Matrix & VPP Blend | `0x3d60..0x3d6d`, `0x3968` | `0xff90f580..f5b4`, `0xff90e5a0` | Pre-Core 2A OSD1 RGB->YUV bypass (`0x3d6d`) & G12B `ICtCp_DM` postblend dummy (`0x3968`) | `[VERIFIED-HW]` |
| **Dolby Core 3** | `0x3600 .. 0x36f8` | `0xff90d800 .. 0xff90dbe0` | Output DM (`dm_reg3`), per-VSYNC `< 6 µs` TV-LED `[11:4]` RGB8 tunneling (`md_reg3`, `0x3604=0x4`), LLDV `DIAG_CTRL` tap | `[VERIFIED-HW]` (TV-LED CMv2.9/v4.0, LLDV, HDR10 Visual PASS) |
| VPP Post-Matrix, Clip & DV Ctrl | `0x1d40..0x1d6a`, `0x1d93`, `0x1dd9..0x1dda`, **`0x1dde`** | `0xff907500..75a8`, `764c`, `7764..7768`, **`7778`** | VADJ/GainOff bypass, Core 3 enable + `BIT(14)` (`VPP_DOLBY_CTRL`), `VPP_CLIP_MISC0/1` (`0x1dd9/0x1dda`; `0x1d99=0` `VLTI`!), LLDV `0x1dde` | `[VERIFIED-HW]` |
| VPU HDMI Formatter | `0x271b`, `0x2743`, `0x27fc` | `0xff909c6c`, `9d0c`, `9ff0` | 8-bit TV-LED `[11:4]->[9:2]` tunnel shift (`0x8e/0x408/0x10`) vs `>8b` zero-dither (`0x27fc = 0x0c`) | `[VERIFIED-HW]` |
| `dw-hdmi` Direct Byte MMIO | byte `0x0200 .. 0x5009` | `0xff600200 .. 0xff605009` | Direct `readb`/`writeb` `TX_INVID0=0x09`, `VP_CONF=0x46`, `GCP_AUTO=1`, `A_VIDPOLCFG=0x1a`, `DATAUTO0..2`, VSD/AVI/DRM | `[VERIFIED-HW]` |

---

## 4.2 Global VIU, VPP, and Path-Routing Registers `[VERIFIED-HW]` / `[OBSERVED-KO]`

### Complete Mode-by-Mode VPU Register Table `[VERIFIED-HW]` / `[OBSERVED-KO]`

| Register | VCBUS | Phys Addr | TV-LED (`mode=5`)<br/>`[VERIFIED-HW]`† | LLDV YUV422<br/>`[VERIFIED-HW]`† | LLDV RGB444<br/>`[OBSERVED-KO]` | HDR10 (`mode=2`)<br/>`[VERIFIED-HW]`† | SDR8 (`mode=4`)<br/>`[OBSERVED-KO]` | DV Off (SDR Teardown)<br/>`[VERIFIED-HW]`‡ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `VIU_SW_RESET` | `0x1a01` | `0xff906804` | RMW pulse `BIT(1)` (C1A), `BIT(2)` (C2A) on 1st 2 VSYNCs | same | same | same | same | `0` |
| `DOLBY_PATH_CTRL` `[3:0]` | `0x1a0c` | `0xff906830` | `0x8 \| ((!vd1 \|\| !el)<<1) \| (!osd1<<2) \| !vd1` (`0xb` OSD, `0xa` VD1+OSD, `0x8` FEL+OSD; **before** LUT DMA!) | same | same | same | same | `0xf` (all bypass) |
| `VPP_WRAP_OSD1_MATRIX_EN_CTRL` | `0x3d6d` | `0xff90f5b4` | **`0x00000000`** | **`0x00000000`** | **`0x00000000`** | **`0x00000000`** | **`0x00000000`** | **`saved \| BIT(0)`** (`0x1`, unconditional!) |
| `VPP_POST_BLEND_BLEND_DUMMY_DATA` | `0x3968` | `0xff90e5a0` | **`0x00008080`** (3×8b) | **`0x00008080`** | **`0x00008080`** | **`0x00008080`** | **`0x00008080`** | **`0x00108080`** (3×8b SDR YUV black) |
| `VPP_DUMMY_DATA1` | `0x1d69` | `0xff9075a4` | `0x00080200` (3×10b) | `0x00080200` | `0x00080200` | `0x00080200` | `0x00080200` | **`0x04080200`** (3×10b SDR YUV black!) |
| `VPP_VADJ_CTRL` | `0x1d40` | `0xff907500` | `0x00000000` | `0x00000000` | `0x00000000` | `0x00000000` | `0x00000000` | **`0x00000002`** (`BIT(1)`) |
| `VPP_VADJ1_MISC` (`[INFERRED]`) | `0x3280` | `0xff90ca00` | `0x00000000` | `0x00000000` | `0x00000000` | `0x00000000` | `0x00000000` | save/restore |
| `VD1/VD2/OSD1_HDR2_CTRL` + `MTXI/O` | `0x3800`, `3850`, `38a0` | `0xff90e000..e370` | **`0x0001c040`** (`BIT(16)` `REG_ONLY_MAT`) & **`0x383b/c, 0x388b/c, 0x38db/c = 0`**! | same | same | same | same | save/restore (`0xd05f`/`0xc04f` idle) |
| `VPP_CLIP_MISC0` / `VPP_CLIP_MISC1` | **`0x1dd9`**, **`0x1dda`** | `0xff907764`, `7768` | **`0x3fffffff`** / **`0x00000000`** (`0x1d99` `VLTI_CTRL` **MUST stay `0`**!) | **`0x3fffffff`** / `0` | **`0x3fffffff`** / `0` | **`0x3fffffff`** / `0` | **`0x3fffffff`** / `0` | save/restore |
| `VPP_GAINOFF_CTRL0` | `0x1d6a` | `0xff9075a8` | `0x00000000` | `0x00000000` | `0x00000000` | `0x00000000` | `0x00000000` | save/restore (`0`) |
| `VPP_DOLBY_CTRL` | `0x1d93` | `0xff90764c` | **`(old & ~0xce) \| BIT(14) \| 0x08`** (`0x4008`) | **`... \| BIT(14) \| 0xca`** (`0x40ca`) | **`0x00004008`** | **`0x00004008`** | **`0x00004008`** | **`(saved & ~0xff) \| BIT(14)`** (`0x4000`) |
| `VPP_MATRIX_CTRL` | `0x1d5f` | `0xff90757c` | **`0x00000000`** | **`0x00000000`** (`[10:8]=0` bank first) -> **`0x00000001`** | **`0x00000000`** | **`0x00000000`** | **`0x00000000`** | **`0x00000000`** |
| `VPP_MATRIX_CLIP` | **`0x1dde`** | **`0xff907778`** | unchanged | `(old & ~0xf8) \| 0x40` (write-only on G12B!) | unchanged | unchanged | unchanged | save/restore |
| `G12_VD1/VD2_IF0_GEN_REG3` | `0x3216`, `0x3236` | `0xff90c858`, `c8d8` | RMW `GENMASK(9,8)=0` (`0x35` linear 8b; `0x135` AFBC) | same | same | same | same | `0x00000035` (`[7:0]` preserved) |
| `AFBC_VD_CFMT_CTRL` (`VD1`/`VD2`) | `0x1aeb`, `0x318b` | `0xff906bac`, `c62c` | **`0x10310c11`** (`BIT(28)=1, BIT(23)=0` on AFBC 4:2:0) | **`0x10310c11`** | **`0x10310c11`** | **`0x10310c11`** | **`0x10310c11`** | `0x10310c11` (when AFBC active) |
| `VPU_HDMI_SETTING` | `0x271b` | `0xff909c6c` | **`0x0000008e`** (8b RGB tunnel, `[3:2]=hs_flag`) | **`0x00000002`** (4:2:2) | `0x00000082` (`>8b` RGB) | `0x00000082` (`10/12b` YUV) | `0x0000008e` (`8b`) | mode-dependent |
| `VPU_HDMI_FMT_CTRL` | `0x2743` | `0xff909d0c` | **`0x00000408`** (`BIT(10)=1` 12->10 round ON!) | **`0x00000009`** (`BIT(10)=0`) | `0x00000008` (`BIT(10)=0`) | `0x00000008` (`BIT(10)=0`) | `0x00000408` (`8b`) | mode-dependent |
| `VPU_HDMI_DITH_CNTL` | `0x27fc` | `0xff909ff0` | **`0x00000010`** (`BIT(4)=1` `[9:2]->[7:0]` shift!) | **`0x0000000c`** (`BIT(4)=0`) | `0x0000000c` (`BIT(4)=0`) | `0x0000000c` (`BIT(4)=0`) | `0x00000010` (`8b`) | mode-dependent |

*†Live-verified end-to-end on Ugoos AM6B+ (`v7.2.11`) + LG OLED (`[VERIFIED-HW]`): TV-LED CMv2.9 (`IMG_0704.jpg`), TV-LED CMv4.0 (`IMG_0705.jpg`), LLDV YUV422 4K60 (`IMG_0694.jpg`/`IMG_0695.jpg`), Dual-Layer Profile 7 FEL, and DV->HDR10 (`AFBC_VD_CFMT_CTRL = 0x10310c11` `[VERIFIED-HW]` in all 4 CoreELEC Golden video JSONs, source-verified in `0063`).*
*‡Live-verified on AM6B+ + LG OLED (`IMG_0692.HEIC`, `[VERIFIED-HW]`): exiting TV-LED returned cleanly to a pitch-black SDR console with crisp text, zero `dmesg` errors, and post-exit `/dev/mem` readback `0x1d93=0x4000`, `0x3301=0x70`, `0x3968=0x00108080`, `0x1d69=0x04080200`, `0x3216=0x00000035` (note: `0x3d6d` always reads back `0` on G12B).*

### Critical Silicon Quirks Uncovered During G12B Hardware Bring-Up `[VERIFIED-HW]` / `[INFERRED]`

1. **`VPP_DOLBY_CTRL` (`0x1d93` / `0xff90764c`) `BIT(14)` Truncation Mode (`[VERIFIED-HW]`):**
   - Live G12B boot/idle readback of `0x1d93` is **`0x00004000`** (`BIT(14) = 1`). Per Amlogic `bitdepth.c:102, 187-200`, `BIT(14)` selects Core 1 VPP 12->10-bit `dither_mode`: `1` = cut low 2 bits (`U12[11:2] -> U10`), whereas **`0` = cut high 2 bits (`U12[11:10]`, keeping `[9:0]`)**!
   - Overwriting `0x1d93` with `0x00000008` (clearing `BIT(14)`) caused the blurred `VD1` video and `4x` MSB chroma/grayscale wrap observed in `IMG_0691.HEIC`; preserving `BIT(14) = 1` via RMW (`(old & ~0xceu) | BIT(14) | 0x08` -> `0x4008`, or `| 0xca` -> `0x40ca` for LLDV YUV422) immediately restored razor-sharp SMPTE bars and neutral chroma across the grayscale ramp (`[VERIFIED-HW]` in `IMG_0692.HEIC`).
   - `BIT(3)` (`0x08`) enables Core 3 on the VPP output path; `BIT(1) | (3 << 6)` (`0xc2`, combined `0x40ca`) routes Core 3's diagnostic `(G, B, R)` bus through VPP's post-matrix and **must be set strictly for `LLDV YUV422` (`core3_diag_ctrl == 0x20`)**—never for `LLDV RGB444` (`0x03`), `TV-LED`, `HDR10`, or `SDR`.
2. **`VPP_WRAP_OSD1_MATRIX_EN_CTRL` (`0x3d6d` / `0xff90f5b4`) Reads-As-Zero on G12B (`[VERIFIED-HW]` Readback & Teardown Fix; `[INFERRED]` RTL Cause):**
   - Mainline `meson_viu_init()` writes `BIT(0) = 1` to `0x3d6d` so SDR `OSD1` (`XRGB8888`) converts from `RGB709 -> YUV709` limited (`+16, +128, +128`) before VPP blending; when Core 2A is active, `0x3d6d` **must** be cleared to `0` so raw sRGB feeds Core 2A (`dm_reg2.y2rgb = Identity`).
   - **Silicon Trap:** On G12B (`S922X-J`), live `/dev/mem` reads across the entire `VPP_WRAP_OSD1_MATRIX_*` block (`0x3d60..0x3d6d`) **always return `0x00000000`** even immediately after writing `BIT(0) = 1` (`[VERIFIED-HW]`; whether the RTL implements `0x3d60..0x3d6d` as write-only or gates readback behind a shadow/clock domain is `[INFERRED]`, as vendor `osd_hw.c` still lists `0x3d6d` in its register dump array). Saving `readl(0x3d6d)` (`0`) and restoring `0` left `OSD1` RGB->YUV disabled in SDR mode (`IMG_0689.HEIC` green console); unconditionally writing `saved_osd1_mtx_en | BIT(0)` on teardown restored a clean SDR console (`[VERIFIED-HW]` in `IMG_0692.HEIC`).
3. **3×8-Bit `0x3968` vs 3×10-Bit `0x1d69` Postblend Dummy Black Registers (`[VERIFIED-HW]`):**
   - On G12A/G12B (`!legacy_vpp`), `VPP_POST_BLEND_BLEND_DUMMY_DATA` (`0x3968` / `0xff90e5a0`) is **3×8-bit** `[23:16]=Y/I, [15:8]=Cb/Ct, [7:0]=Cr/Cp`: DV `ICtCp_DM` neutral black is **`0x00008080`**, and SDR limited-range YUV black is **`0x00108080`**.
   - By contrast, `VPP_DUMMY_DATA1` (`0x1d69` / `0xff9075a4`) is **3×10-bit** `[29:20]=Y/I, [19:10]=Cb/Ct, [9:0]=Cr/Cp`: DV `ICtCp_DM` neutral black is **`0x00080200`** (`0, 512, 512`), and SDR limited-range YUV black is **`0x04080200`** (`64, 512, 512` = `16<<2, 128<<2, 128<<2`, **never** 8-bit `0x00108080`!). Because mainline `meson_vpp_init()` leaves both uninitialized at boot, DV teardown **must** fall back to `0x3968 = 0x00108080` and `0x1d69 = 0x04080200` (`[VERIFIED-HW]` post-exit readback) alongside `VPP_VADJ_CTRL` (`0x1d40`) `BIT(1)`.
4. **`G12_VD1/VD2_IF0_GEN_REG3` (`0x3216` / `0x3236`), `AFBC_VD_CFMT_CTRL` (`0x1aeb` / `0x318b`), & Pre-Core 1A Blocks (`[VERIFIED-HW]`):**
   - Live G12B readbacks of `G12_VD1_IF0_GEN_REG3` (`0x3216` / `0xff90c858`) and `G12_VD2_IF0_GEN_REG3` (`0x3236` / `0xff90c8d8`) are **`0x00000035`** on linear 8-bit MIF planes (`0x00000135` on AFBC planes, `[VERIFIED-HW]` in `tv-led-fel.json`). Linear 8-bit `VD1` (`!vd1_afbc`) and `VD2` (`el_active && !vd2_afbc`) commits **must** RMW `GENMASK(9, 8)` (`vd_if_bits_mode`) to `0` rather than zeroing the register, preserving `[7:0] = 0x35`.
   - Across all 4 CoreELEC Golden active-video captures (`[VERIFIED-HW]`), `AFBC_VD_CFMT_CTRL` (`0x1aeb` / `0xff906bac`) and `VD2_AFBC_VD_CFMT_CTRL` (`0x318b` / `0xff90c62c`) equal **`0x10310c11`** (`BIT(28) = 1` `CVFMT_PHASE0_ALWAYS_EN`, `BIT(23) = 0` `HFORMATTER_RPT_PIXEL0`); writing `0x00b10c11` (`BIT(28) = 0, BIT(23) = 1`) shifts 4:2:0 horizontal chroma phase by half a pixel on BL and FEL.
   - **G12B `VD1/VD2/OSD1_HDR2_CTRL` (`0x0001c040`) & `OSD1_HDR2_MATRIXI/O_EN_CTRL` (`0x38db`/`0x38dc = 0`) Trap (`[VERIFIED-HW]`):** On DV entry, `VD1_HDR2_CTRL` (`0x3800`), `VD2_HDR2_CTRL` (`0x3850`), and `OSD1_HDR2_CTRL` (`0x38a0`) are written to **`0x0001c040`** (`BIT(16)` `REG_ONLY_MAT = 1`, `BIT(13)` `TOP_EN = 0`, matching `hdr_vd1_off()`/`hdr_osd_off()` and clearing U-Boot's active low sub-enables `0xd05f`/`0xc04f`), **and** all six matrix-enable registers **`0x383b`/`0x383c` (`VD1`), `0x388b`/`0x388c` (`VD2`), and `0x38db`/`0x38dc` (`OSD1_HDR2_MATRIXI/O_EN_CTRL`, `0xff90e36c`/`0xff90e370`) MUST be zeroed (`0`)**! Vendor U-Boot leaves an RGB->YUV matrix enabled inside `0x38db`; setting `OSD1_HDR2_CTRL = 0x0001c040` (`REG_ONLY_MAT = 1`) without zeroing `0x38db`/`0x38dc` re-enables U-Boot's RGB->YUV matrix ahead of Core 2A and causes green/pink OSD distortion (`meson_viu.c:431-434`).
   - **G12B `VPP_CLIP_MISC0/1` (`0x1dd9`/`0x1dda`) vs `VPP_VLTI_CTRL` (`0x1d99`) Address Trap (`[VERIFIED-HW]`):** On G12A/G12B, `VPP_CLIP_MISC0/1` reside at **`0x1dd9` / `0x1dda`** (`0xff907764`/`0xff907768`, programmed to `0x3fffffff` / `0x00000000`). VCBUS **`0x1d99` / `0x1d9a`** (`0xff907664`/`0xff907668`) are **`VPP_VLTI_CTRL` / `VPP_HLTI_CTRL`** (`meson_registers.h:545-546`)—writing `0x3fffffff` to `0x1d99` turns ON VPP vertical LTI sharpening across the Line-0 -> Line-1 boundary and corrupts `B[0]` TV-LED tunnel metadata (`0x1d99` **must stay `0`**)! TXLX-only `VPP_DAT_CONV_PARA0/1` (`0x1d94`/`0x1d95`) are unused/read-as-zero on G12A/G12B and must not be written.
   - Live G12B readbacks also confirmed `VPP_POST_MATRIX_EN_CTRL` (`0x32bd`) = `VPP_POST2_MATRIX_EN_CTRL` (`0x39ad`) = `0`, and `HHI_VPU_MEM_PD_REG2` = `0x3f3c000c` (all Dolby SRAM domains powered on, `[VERIFIED-HW]`).
5. **`DOLBY_PATH_CTRL` (`0x1a0c` / `0xff906830`) Active-Low Bypass Bits (`[VERIFIED-HW]`):**
   - Bits `[3:0]` control path bypass (`1 = bypass core`, `0 = route plane through core`):
     - `BIT(0)`: `VD1` Base Layer -> Core 1A (`MUST be 1` whenever `!vd1_enabled` so an unclocked/idle Core 1A does not stall VPP!).
     - `BIT(1)`: `VD2` Enhancement Layer -> Core 1A composer (`0` only when FEL `el_active == true`; `1` otherwise).
     - `BIT(2)`: `OSD1` Graphics -> Core 2A (`0` when `osd1_enabled == true`; `1` otherwise).
     - `BIT(3)`: Unused Core 1B (`always 1` on G12A/G12B).

---

## 4.3 Core 1A, Core 2A, and Core 3 `SWAP_CTRL`, Latch, and LUT DMA Sequences `[VERIFIED-HW]` / `[OBSERVED-KO]`

### Timing & `SWAP_CTRL` Parameter Comparison Across All Three Cores

| Core | Sizing Source | `SWAP_CTRL1` (HTotal / VTotal) | `SWAP_CTRL2` (Active W / H) | `SWAP_CTRL3` (`hwidth<<16 \| vwidth`) | `SWAP_CTRL4` (`hpotch<<16 \| vpotch`) | `SWAP_CTRL5` | `SWAP_CTRL6` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Core 1A** (`0x3300`) `[VERIFIED-HW]` | **VD1 BL source** `bl_w x bl_h` (never CRTC size!) | `((bl_w + 0x80) << 16) \| (bl_h + 0x40)` (`0x0f8008b0` @ 4K) | `(bl_w << 16) \| bl_h` (`0x0f000870` @ 4K) | `0x00080008` (`0x33f6`) | `0x00080010` (`0x33f7`) | `0x0000000a` (`0x33f8`) | — |
| **Core 2A** (`0x3400`) `[VERIFIED-HW]` | **`VIU_OSD_BLEND0` stream `osb_blend0_size`** (`gw x gh`, clamped `>= 1920x1080` if `<1080p`) | `((gw + 0x40) << 16) \| (gh + 0x80)` (`0x0f4008f0` @ 4K, `0x07c004b8` @ 1080p) | `(gw << 16) \| gh` (`0x0f000870` @ 4K, `0x07800438` @ 1080p) | **`0x00100018`** (`0x3436`) | **`(gh > 1440) ? 0x00100010 : 0x00100020`** (`0x3437`!) | **`0xa8000000`** (`0x3438`, G12!) | — |
| **Core 3** (`0x3600`) `[VERIFIED-HW]` | **CRTC display** `w x h` (`ht = w>1920 ? 0xc0 : 0x140`) | `((w + ht) << 16) \| (h + 0x60)` (`0x0fc008d0` @ 4K) | `(w << 16) \| h` (`0x0f000870` @ 4K) | **`0x00800010`** (`0x36f4`) | **`0x00040010`** (`0x36f5`) | `0x00000000` (`0x36f6`) | `tv_led ? 0x10000000 : 0` (`0x36f7`) |

*(Note three G12A/G12B Core 2A / Core 3 silicon rules:
1. **Post-`VIU_OSD_BLEND0` Core 2A Placement & 4K `g_vpotch` VBLANK Limit (`osd_hw.c:12701-12739`, `amdv_hw.c:221-222`, `[VERIFIED-HW]`):** On G12A/G12B (`!s5_display`), `VPP_OSD_SC` (`0x1dc8`) scales `OSD1` **before** `VIU_OSD_BLEND0` (`0x39b0`) and **Core 2A sits after `VIU_OSD_BLEND0`**, sized to `osb_blend0_size` (`3840x2160` -> `0x0f4008f0 / 0x0f000870 / 0x010e0f00` on mainline 4K; `1920x1080` -> `0x07c004b8 / 0x07800438 / 0x00870780` on CoreELEC Kodi's 1080p blend buffer). Crucially, `adjust_vpotch()` drops `g_vpotch` from `0x20` to **`0x10` (`CORE2A_SWAP_CTRL4 = 0x00100010`) whenever `gh > 1440`** because `31 + 4 + 24 + 32 = 91 lines > 90-line 2160p60 VBLANK`!
2. `DOLBY_CORE2A_SWAP_CTRL5` at `0x3438` is **`0xa8000000`** on G12A/G12B vs `0xf8000000` on older TXLX; and `DOLBY_CORE3_SWAP_CTRL6` is **`0x36f7`**, not `0x36e6`.)*

### LUT DMA 4-Word Reverse-Endian Streaming & `DMA_CTRL = 0x1401` Retention (`dovi_write_lut`) `[VERIFIED-HW]`

Core 1A (`DMA_CTRL = 0x33f9`, `DMA_PORT = 0x33ff`) and Core 2A (`DMA_CTRL = 0x3439`, `DMA_PORT = 0x343f`) require the 1,280-word (`5 * 256`) `dm_lut_ipcore` struct to be streamed **after** `DOLBY_PATH_CTRL` unbypasses the core and **after** strobing `REG_START + 3 = 1`, in **4-word reverse-endian groups**:

```c
dovi_wr(DMA_CTRL, 0x1401);
for (unsigned int i = 0; i < 1280; i += 4) {
    dovi_wr(DMA_PORT, words[i + 3]);
    dovi_wr(DMA_PORT, words[i + 2]);
    dovi_wr(DMA_PORT, words[i + 1]);
    dovi_wr(DMA_PORT, words[i + 0]);
}
```

- **Critical `DMA_CTRL` Retention Rule (`amdv_hw.c:2818`, Golden `tv-led.json` `[VERIFIED-HW]`):** Never write `0` to `DOLBY_CORE1A_DMA_CTRL` (`0x33f9`) or `DOLBY_CORE2A_DMA_CTRL` (`0x3439`) on steady-state VSYNC commits (`!load_lut`)! Both registers **must remain at `0x00001401`** (`DMA_STATUS = 0x00000140`) across active frames.

### Ordered Hardware Programming, 1st-Frame `DOLBY_PATH_CTRL` Unbypass, & Latch Sequences

0. **Step 0 — Unbypass `DOLBY_PATH_CTRL` (`0x1a0c`) BEFORE Core 1A / Core 2A Reset & LUT DMA (`amdv_hw.c:1580-1607`, `[VERIFIED-HW]` / `[OBSERVED-KO]`):**
   - On G12A/G12B, `DOLBY_PATH_CTRL` active-low bypass bits (`0x0b` OSD-only, `0x0a` VD1+OSD1, `0x08` VD1+VD2 FEL+OSD1) **must be written BEFORE** `dovi_commit_core1a()` and `dovi_commit_core2a()` pulse `VIU_SW_RESET` and stream LUTs! Streaming `dm_lut1` / `dm_lut2` while `DOLBY_PATH_CTRL == 0x0f` (bypassed) fails to latch LUT SRAM on VSYNC #1.
   - **2-VSYNC Reconfiguration Window (`DV_CORE1_RECONFIG_CNT = 2`):** Force Core 1A and Core 2A `VIU_SW_RESET` pulse + LUT DMA upload for the **first 2 VSYNCs** (`reconfig_cnt < 2`) after enabling a core so LUT SRAM is guaranteed latched even when the RPU is static (`luts_changed == false`).
1. **Core 1A Commit (`0x3300`, `[VERIFIED-HW]`):**
   - During the initial 2-VSYNC activation window (`reconfig_cnt < 2`), RMW-pulse `VIU_SW_RESET` (`0x1a01`) `BIT(1)` (`1 -> 0`).
   - Write `0x33f2` (`CLKGATE_CTRL`) = `0`, `0x33f4..0x33f8` (`SWAP_CTRL1..5`), `0x3304` = `4`, `0x3302` = `1` (do **not** zero `0x33f9` `DMA_CTRL`!).
   - Compute `bypass_flag` (`0x70` `G_PRIORITY` mode):
     - `BIT(0)`: `!has_comp` (bypass composer for non-DV HDR10/SDR/HLG inputs)
     - `BIT(1)`: `core1_bypass_imap` (`false` in `mode=5` OMap; `true` only in legacy `mode=1`)
     - `BIT(2)`: `core1_bypass_imap` (`FLAG_BYPASS_CVM`; in `G_PRIORITY` `0x70`, setting `BIT(2)` bypasses IMap CSC/OETF as well as tone mapping, so TV-LED `mode=5` keeps `BIT(2) = 0` -> `0x3301 = 0x70` `[VERIFIED-HW]` and uses the identity bypass LUT in `dm_lut1`)
     - `BIT(3)`: `el_active && el_halfsize` (`el_41_mode` 1:2 spatial upsampler for 1080p EL on 4K BL -> `0x3301 = 0x78` `[VERIFIED-HW]`)
   - Write `0x3301` (`REG_START + 1`) = `0x70 | bypass_flag` **twice** (hardware timing delay).
   - Write `0x3306..0x3320` <- `dm_reg1[0..26]` (`27` words) and `0x3332..0x33de` <- `comp_reg[0..172]` (`173` words).
   - **Latch:** Write `0x3303` (`REG_START + 3`) = `1` *before* LUT DMA.
   - Stream `dm_lut1` (`0x33f9 = 0x1401`, `1280` words to `0x33ff`, leaving `0x33f9 = 0x1401`) when `reconfig_cnt < 2` or LUTs changed.
   - Write `0x33f3` (`SWAP_CTRL0`) = `BIT(0) | (el_active ? BIT(1) : 0) | (el_active && el_halfsize ? (BIT(2) | (0x3 << 4)) : 0)` (`0x01` BL-only, `0x03` 1:1 FEL, `0x37` 1:2 half-size FEL).
2. **Core 2A Commit (`0x3400`, `[VERIFIED-HW]`):**
   - Size `gw x gh` from `VIU_OSD_BLEND0` `osb_blend0_size` (clamping sub-1080p `< 1920x1080 -> 1920x1080`); RMW-pulse `VIU_SW_RESET` `BIT(2)` during `reconfig_cnt < 2`.
   - Write `0x3432 = 0`, `0x3433 = 0`, `0x3434..0x3438` (`SWAP_CTRL1..5`) (do **not** zero `0x3439` `DMA_CTRL`!).
   - Execute exact aliased handshake: `0x3402 = 1` (×2), `0x3401 = 2` (×2), `0x3401 = 0` (×2).
   - Write `0x3406..0x341d` <- `dm_reg2[0..23]` (`24` words).
   - **Latch:** Write `0x3403` = `1`, stream `dm_lut2` (`0x3439 = 0x1401`, `1280` words to `0x343f` when `reconfig_cnt < 2` or first enable, leaving `0x3439 = 0x1401`), then enable `0x3433` (`SWAP_CTRL0`) = `1`.
3. **Core 3 Commit & Mandatory Per-VSYNC `< 6 µs` Tunnel FIFO Re-Arm (`0x3600`, `[VERIFIED-HW]` in `IMG_0704.jpg`/`IMG_0705.jpg`):**
   - **Full Commit (`dovi_commit_core3()`, `amdv_hw.c:3217-3307`):**
     - Write `0x36f0 = 0`; when geometry/mode changes (`core3_reconfig`), write `0x36f2..0x36f7` (`SWAP_CTRL1..6`).
     - **Unconditional Transaction Header (NEVER skip when writing `md_reg3` / `+3 = 1`!):** Write `0x3605 = 7`, `0x3604 = 4`, `0x3604 = 2` (scrambler reset), **`0x3602 = 1` (`md_program_start`)**, and `0x3601 = core3_op_mode` **twice**. Skipping `+4 = 4->2` and `+2 = 1` before `md_reg3` + `+3 = 1` faults Core 3's scrambler, latching **`CORE3_REG4` (`0x3604`) = `0x00000006`** instead of healthy **`0x00000004`** (`[VERIFIED-HW]`; note `0x36fa` reads `0x01f80000` on full-height `3840x2160` TV-LED even when healthy, so `0x3604 == 0x4` is the authoritative scrambler status!).
     - Write `0x3606..0x361f` <- `dm_reg3[0..25]` (`26` words, when changed).
     - If `tv_led`, write `0x3624 .. 0x3624 + md_reg3.size - 1` <- `md_reg3.raw_metadata[]` and zero-fill through `max(prev_md_words, 129 on 1st commit)`.
     - **Mandatory Shadow Latch (`md_program_done`):** Write `0x3603` (`0xff90d80c`) = `1`.
     - Write `0x36f8` (`CORE3_DIAG_CTRL`) = `core3_diag_ctrl` (`0x00`, `0x20`, or `0x03`) and `0x36f1` (`SWAP_CTRL0`) = `1`.
   - **Steady-State Per-VSYNC `< 6 µs` Tunnel Re-Arm (`dovi_rearm_core3_md()`):**
     - While TV-LED tunneling (`core3_op_mode == 5`) is active, hold a CRTC vblank reference (`dovi_vblank_ref`) and run `dovi_rearm_core3_md()` at the **very top of every VSYNC ISR** (even when Core 1A, Core 2A, and `dm_reg3` are unchanged and skipped): `0x36f0 = 0`, `0x3605 = 7`, `0x3604 = 4`, `0x3604 = 2`, `0x3602 = 1`, `0x3601 = 5` (×2), `md_reg3[0..md_words-1]` (zero-filling only up to `prev_md_words`), `0x3603 = 1`, `0x36f1 = 1` (~28 VCBUS writes, `< 6 µs`, finishing ~36 scanlines before Active Line 0 inside the `281 µs` 2160p60 VBLANK window).

---

## 4.4 VPP GBR->YUV Post-Matrix (`VPP_MATRIX_CLIP 0x1dde`) for LLDV YUV422 `[OBSERVED-KO]` / `[VERIFIED-HW]`

When `CORE3_DIAG_CTRL == 0x20` (`LLDV YUV422`), Core 3 bypasses its internal `rgb2yuv` block and places diagnostic **`(G, B, R)`** channels onto VPP `(ch0, ch1, ch2)`. Software must convert `(G, B, R)` to 12-bit BT.2020 YCbCr using the VPP post-matrix (`amcsc.c` `enable_rgb_to_yuv_matrix_for_dvll` + CoreELEC `recovered-kernel.elf` `set_vpp_matrix`):

1. **Dynamic Scale Extraction to Q12:** Unpack signed `int16_t raw[0..8]` from `dm_reg3.rgb2yuv_coeff_reg1..5` and `scale = (rgb2yuv_coeff_reg5 >> 16) & 0x0f` (`15` for `k_bt2020_rgb_to_ycc_q15`). Round-shift each entry to Q12:
   - `scale > 12`: `sh = scale - 12`, `v[i] = (raw[i] + (1 << (sh - 1))) >> sh`
   - `scale <= 12`: `v[i] = raw[i] << (12 - scale)`
2. **GBR Column Permutation & Zero-Chroma Enforcement:**
   - Luma row (even sum): `c00 = v[1]` (G), `c01 = v[2]` (B), `c02 = ((c00 + c01 + v[0]) & ~1) - c00 - c01` (R).
   - Cb row (exact zero on D65 neutral): `c10 = v[4]`, `c11 = v[5]`, `c12 = -c10 - c11`.
   - Cr row (exact zero on D65 neutral): `c20 = v[7]`, `c21 = v[8]`, `c22 = -c20 - c21`.
   - Luma post-offset compensation: `off0 = (dm_reg3.rgb2yuv_off0 - ((0x1000 - (c00 + c01 + c02)) >> 1)) & 0xfff`.
3. **Register Programming & `POST` Bank-Selector Ordering (`VPP_MATRIX_CLIP` = **`0x1dde`**, NOT `0x1d58` or `0x1d64`!):**
   - **Exact G12B Address & Write-Only Readback (`[OBSERVED-KO]` / `[VERIFIED-HW]`):** CoreELEC `recovered-kernel.elf` `set_vpp_matrix` (`0xffffffc008f335b0: mov w0, #0x1dde`, `[OBSERVED-KO]`) proves G12A/G12B `VPP_MATRIX_CLIP` is VCBUS **`0x1dde`** (`0xff907778`). Legacy GX/GXL `0x1d58` (`0xff907560`) and the bank-addressed `VPP_MATRIX_COEF*` / `OFFSET*` / `CLIP` registers (`0x1d60..0x1d68`, `0x1dde`) **always read back `0x00000000` on G12B silicon** (`[VERIFIED-HW]` across all 5 CoreELEC Golden JSONs), while `0x1d64` (`0xff907590`) is `VPP_MATRIX_COEF22`!
   - **Mandatory `VPP_MATRIX_CTRL` (`0x1d5f`) Bank Selection (`[OBSERVED-KO]`):** `VPP_MATRIX_CTRL` bits `[10:8]` select which VPP matrix bank (`0 = POST`) receives writes to `0x1d60..0x1d68` and `0x1dde`. Software **must** select `[10:8] = 0` (`VPP_MATRIX_CTRL` &= `~GENMASK(10, 8)`) **before** writing `VPP_MATRIX_COEF*` and `VPP_MATRIX_CLIP`.
   - Pack 13-bit signed (`& 0x1fff`) coefficients into `VPP_MATRIX_COEF00_01..COEF22` (`0x1d60..0x1d64`), write `VPP_MATRIX_OFFSET0_1` (`0x1d65`) = `off0 << 16`, clear `0x1d66..0x1d68` = `0`, set `VPP_MATRIX_CLIP` (**`0x1dde`** / `0xff907778`) bits `[7:5] = 2` (`>> 12`), `[4:3] = 0` (`(old & ~0xf8) | 0x40`), and enable `VPP_MATRIX_CTRL` (`0x1d5f`) `BIT(0) = 1` (keeping `[10:8] = 0`).

---

## 4.5 VPU HDMI Formatter, VD2 FEL Plane Routing, and DRM Lifecycle `[VERIFIED-HW]` / `[OBSERVED-KO]`

### VPU HDMI Formatter (8-Bit TV-LED Tunnel Pin Shift vs `>8b` Deep-Color Zero-Dither) & `dw-hdmi` Direct Byte MMIO `[VERIFIED-HW]`

CoreELEC Golden readbacks (`tv-led.json`, `tv-led-fel.json`, `lldv-yuv422.json`, `hdr10.json`) prove two **mutually exclusive** VPU HDMI formatter configurations depending on output wire bit depth:

1. **8-Bit TV-LED RGB8 Tunneling (`MEDIA_BUS_FMT_RGB888_1X24` + `yuv_input_bus_wired` -> `TX_INVID0 = 0x09`, `depth == 8`, `[VERIFIED-HW]`):**
   - Core 3 `OPMODE = 5` places each 8-bit tunnel byte `B` in bits **`[11:4]`** of the 12-bit VPP lane with **`[3:0] = 0`**.
   - Must use the **standard 8-bit VPU formatter path** (do **NOT** enter the `depth > 8` zero-dither branch!):
     - `VPU_HDMI_SETTING` (`0x271b` / `0xff909c6c`) = **`0x0000008e`** (`[7:5] = 4` `CbYCr`/direct channel mux, `[3:2] = 0x3` positive HSYNC/VSYNC polarity kept in `0x271b`!).
     - `VPU_HDMI_FMT_CTRL` (`0x2743` / `0xff909d0c`) = **`0x00000408`** (`BIT(10) = 1` 12->10 rounding ON, `[3:2] = 2`, `fmt = 0` 4:4:4).
     - `VPU_HDMI_DITH_CNTL` (`0x27fc` / `0xff909ff0`) = **`0x00000010`** (**`BIT(4) = 1`** 10->8 dither/shift ON, `[3:2] = 0`).
   - **Bit-Exact Identity Proof:** Because `[3:0] == 0`, 12->10 rounding yields `B << 2` and `2x2` Bayer dithering computes `((B << 2) + d) >> 2 == B` for all `d in {0, 1, 2, 3}`, while **`BIT(4) = 1` shifts `[9:2]` onto `dw-hdmi`'s 8-bit `TX_INVID0 = 0x09` pins**! Clearing `BIT(4)` outputs unshifted `[7:0] = (B << 2) & 0xff`, shifting every tunnel byte left by 2 bits and destroying the HDMI metadata CRC.
2. **Deep-Color (`> 8` bpc) & 12-Bit 4:2:2 Outputs (`LLDV_YUV422`, `LLDV_RGB444`, `HDR10` 10/12b, `[VERIFIED-HW]`):**
   - Uses the zero-dither `depth > 8` path so full 10/12-bit components reach `dw-hdmi` without 10->8 shifting:
     - `VPU_HDMI_SETTING` (`0x271b`): **`0x00000002`** for `UYVY12_1X24` (`LLDV_YUV422`, `[VERIFIED-HW]`) or **`0x00000082`** for `10/12b` 4:4:4 (`[3:2] = 0` moved to `0x27fc`).
     - `VPU_HDMI_FMT_CTRL` (`0x2743`): **`0x00000009`** (`4:2:2`) or **`0x00000008`** (`4:4:4`), with `BIT(10) = 0` (12->10 rounding OFF).
     - `VPU_HDMI_DITH_CNTL` (`0x27fc`): **`0x0000000c`** (`BIT(4) = 0` 10->8 dither OFF, `[3:2] = hs_flag = 0x3`, `[VERIFIED-HW]`).
3. **`dw-hdmi` (`0xff600000 + byte_offset` direct `readb`/`writeb` on G12A/G12B `[VERIFIED-HW]`):**
   - **TV-LED RGB8 Tunneling (`MEDIA_BUS_FMT_RGB888_1X24` with `yuv_input_bus_wired = true` -> `TX_INVID0 = 0x09`!):** Amlogic G12A/G12B hardwires the 36-bit VPU -> `dw-hdmi` bus strictly to `dw-hdmi`'s **YUV444/YUV422** input pin mapping (`0x09/0x0b/0x0d/0x0f`, `0x12/0x14/0x16`), **never** RGB (`0x01/0x03/0x05`, which samples tied-off `0x000000` black `[VERIFIED-HW]`!). Setting `dw_hdmi_plat_data.yuv_input_bus_wired = true` in `meson_dw_hdmi` maps `RGB{888,101010,121212,161616}_1X*` to **`TX_INVID0 = 0x09 / 0x0b / 0x0d / 0x0f`** (`0xff600200`) and programs **`VP_PR_CD = 0x00`** (`0xff600800`, `CD = 0`), **`VP_CONF = 0x46`** (`0xff600804`, 8-bit packetizer bypass), **`VP_STUFF = 0x00`** (`0xff600802`), **`TX_INSTUFFING = 0x00`** (`0xff600201`), **`FC_DATAUTO3` `GCP_AUTO = BIT(2)`** (`0xff6010b6`, sending `CD = 0` GCP after 36-bit `fbcon`), **`HDMI_A_VIDPOLCFG = 0x1a`** (`0xff605009`, active-high 4K `HSYNCPOL`/`VSYNCPOL`), `MC_FLOWCTRL = 0x00` (`0xff604004`), and `RGB 4:4:4` Full-Range AVI (`FC_AVICONF0..3 = 0x60, 0xe8, 0x68, 0x00`, `[VERIFIED-HW]` in `IMG_0704.jpg`/`IMG_0705.jpg`).
   - **LLDV YUV422 (`UYVY12_1X24`):** runs at **1.0× pixel-clock TMDS** (`594 MHz` at `4K60`, within HDMI 2.0 `600 MHz`, whereas 12-bit 4:4:4 `YUV12_1X36` requires `891 MHz > 600 MHz`), verified bit-for-bit against Golden `lldv-yuv422.json` (`TX_INVID0 = 0x12`, `VP_PR_CD = 0x00`, `VP_REMAP = 0x02` 24-bit YCC422, `VP_CONF = 0x0d`, `MC_FLOWCTRL = 0x00`, `FC_AVICONF0..3 = 0x61, 0xe8, 0x60, 0x00` limited-range AVI, `[VERIFIED-HW]`).
   - **Dynamic Dolby VSIF Auto-TX:** schedule every-frame VSD transmission via `FC_DATAUTO1 = 0` (`0xff6010b4`), `FC_DATAUTO2 = 0x10` (`0xff6010b5`), `FC_PACKET_TX_EN |= 0x10` (`0xff6010e3`), `FC_DATAUTO0 |= 0x08` (`0xff6010b3`) (`[VERIFIED-HW]`), and update `FC_VSDIEEEID0` / `FC_VSDSIZE` (`0xff601029..0xff60102a`) and `FC_VSDIEEEID1..2` / `FC_VSDPAYLOAD0..23` (`0xff601030..0xff601049`) in place on cached VSIF changes (see Part 3 §3.2).

### VD2 Profile 7 FEL Enhancement-Layer Plane (`0061`/`0063`) `[VERIFIED-HW]` / `[OBSERVED-KO]`

> **Live Hardware Status (`[VERIFIED-HW]` Dual-Layer FEL Visual Pass):** Live 4K BL (`VD1`) + 1080p half-resolution EL (`VD2`) + Core 2A OSD playback (`DOLBY_PATH_CTRL = 0x08`, `CORE1A_REG_START+1 = 0x78`, `CORE1A_SWAP_CTRL0 = 0x37`, `G12_VD2_IF0_GEN_REG3 = 0x35`, deterministic `CORE3_IN_CSC_CRC` delta `0x5a -> 0x44`, 721/721 frames @ 60 Hz) passed visual verification on Ugoos AM6B+ (`v7.2.11`) + LG OLED; `AFBC_VD_CFMT_CTRL = 0x10310c11` is `[VERIFIED-HW]` in all 4 CoreELEC Golden video JSONs and source-verified in `0063`.

- Allocates 3 dedicated canvas IDs (`canvas_id_vd2_0..2`) and programs `VD2_IF0_*` / `VIU_VD2_FMT_*` independently of `VD1` (disabling mainline's legacy `VD1 -> VD2` register mirroring), RMW-clearing `GENMASK(9, 8)` in **`G12_VD2_IF0_GEN_REG3` (`0x3236`)** on linear 8-bit `VD2` (`0x00000035`) and writing **`0x10310c11`** to **`VD2_AFBC_VD_CFMT_CTRL` (`0x318b`)** on AFBC `VD2`.
- Validates `VD2` source dimensions `src_w x src_h` against **active `VD1` BL `src_w x src_h`** (allowing exact `1:1` or `1:2` half-resolution EL, never comparing against CRTC `hdisplay x vdisplay`).
- Sets `VPP_BLEND_VD2_H_START_END = src_w - 1` and `VPP_BLEND_VD2_V_START_END = src_h - 1`, while keeping **`VD2_BLEND_SRC_CTRL = 0`** so raw EL residual pixels feed Core 1A composer (`DOLBY_PATH_CTRL` `BIT(1) = 0`) without double-blending onto VPP postblend.

### DRM Atomic / VSYNC Ordering `[VERIFIED-HW]` / `[OBSERVED-KO]`

1. **`DRM_MODE_ATOMIC_TEST_ONLY` Isolation:** `atomic_check()` validates RPU blobs using dedicated scratch (`val_parser`, `val_parsed`, `val_comp_scratch`) so `TEST_ONLY` probes never mutate live 16-slot RPU history or staged register slots.
2. **Wire-Format Modeset Promotion:** Crossing `MESON_DOVI_MODE_*` boundaries sets `new_crtc_state->mode_changed = true` and re-runs `drm_atomic_helper_check_modeset()` so `dw-hdmi` renegotiates bus formats (`RGB888_1X24` with `yuv_input_bus_wired` `TX_INVID0 = 0x09` for TV-LED vs `UYVY12_1X24` for LLDV YUV422 vs YUV).
3. **Commit, TV-LED Vblank Reference, & Teardown Ordering:** `dw_hdmi_setup()` runs during `commit_modeset_enables`, *before* `meson_crtc_atomic_flush()` writes VSIF / HDR10 InfoFrames, acquires `dovi_vblank_ref` whenever `meson_dovi_needs_vsync_rearm()` (`TV-LED` `core3_op_mode == 5`) is active, and stages the VSYNC slot committed by `meson_dovi_hw_commit_vsync()`. On TV-LED exit or CRTC disable/unbind, `dovi_vblank_ref` is released under `event_lock` before `drm_crtc_vblank_off()`, and `meson_dovi_hw_disable()` clears `tunnel_active`/`hw_enabled` under `commit_lock` + `synchronize_irq(vsync_irq)` before executing `dovi_hw_bypass()`.

---

## 4.6 Concrete G12B Silicon-Verified Register Vectors (`3840x2160`) `[VERIFIED-HW]`

### Snapshot 4A: 4K (`3840x2160`) TV-LED `mode=5` Register Vector (VD1 + OSD1 + Core 1A/2A/3 + 8-Bit VPU/DWC Tunnel) `[VERIFIED-HW]`

Live-verified on Ugoos AM6B+ (`v7.2.11`) + LG OLED (`IMG_0704.jpg` CMv2.9 & `IMG_0705.jpg` CMv4.0, `[VERIFIED-HW]`; note `0x3d6d` always reads back `0` on G12B):

```text
# VPP / VIU / Path Mux (MUST unbypass DOLBY_PATH_CTRL BEFORE Core 1A/2A reset + LUT DMA!)
0xff906830 (0x1a0c DOLBY_PATH_CTRL)                 = 0x0000000a  (VD1+OSD1; 0x0b OSD-only; 0x08 FEL+OSD1)
0xff90f5b4 (0x3d6d VPP_WRAP_OSD1_MATRIX_EN_CTRL)    = 0x00000000  (write; readback is always 0)
0xff90e000/e140/e280 (0x3800/3850/38a0 *_HDR2_CTRL) = 0x0001c040  (REG_ONLY_MAT=1; 0x383b/c,388b/c,38db/c = 0!)
0xff90e5a0 (0x3968 VPP_POST_BLEND_BLEND_DUMMY_DATA) = 0x00008080  (3x8b ICtCp_DM black; 0x00108080 on SDR exit)
0xff9075a4 (0x1d69 VPP_DUMMY_DATA1)                 = 0x00080200  (3x10b ICtCp_DM black; 0x04080200 on SDR exit)
0xff907500 (0x1d40 VPP_VADJ_CTRL)                   = 0x00000000
0xff9075a8 (0x1d6a VPP_GAINOFF_CTRL0)               = 0x00000000
0xff90757c (0x1d5f VPP_MATRIX_CTRL)                 = 0x00000000
0xff907664 (0x1d99 VPP_VLTI_CTRL)                   = 0x00000000  (MUST stay 0! Real CLIP_MISC0/1 = 0x1dd9/0x1dda)
0xff907764 (0x1dd9 VPP_CLIP_MISC0)                  = 0x3fffffff  (0x1dda VPP_CLIP_MISC1 = 0x00000000)
0xff90764c (0x1d93 VPP_DOLBY_CTRL)                  = 0x00004008  (RMW preserving BIT(14)=1!)

# VPU 8-Bit Tunnel Shift & dw-hdmi yuv_input_bus_wired TX_INVID0=0x09 Passthrough ([VERIFIED-HW])
0xff909c6c (0x271b VPU_HDMI_SETTING)                = 0x0000008e  ([7:5]=4, [3:2]=3 +HSYNC/+VSYNC)
0xff909d0c (0x2743 VPU_HDMI_FMT_CTRL)               = 0x00000408  (BIT(10)=1 12->10 round ON!)
0xff909ff0 (0x27fc VPU_HDMI_DITH_CNTL)              = 0x00000010  (BIT(4)=1 [9:2]->[7:0] tunnel shift!)
0xff600200 (0x0200 HDMI_TX_INVID0)                  = 0x09        (8b YUV444 VPU->DWC wiring! NEVER 0x01!)
0xff600800 (0x0800 HDMI_VP_PR_CD)                   = 0x00        (CD=0; VP_STUFF=0x00, TX_INSTUFFING=0x00)
0xff600804 (0x0804 HDMI_VP_CONF)                    = 0x46        (8b packetizer bypass)
0xff6010b6 (0x10b6 HDMI_FC_DATAUTO3)                |= 0x04       (GCP_AUTO=1 sends CD=0 GCP!)
0xff604004 (0x4004 HDMI_MC_FLOWCTRL)                = 0x00        (CSC bypassed)
0xff605009 (0x5009 HDMI_A_VIDPOLCFG)                = 0x1a        (active-high 4K HSYNCPOL/VSYNCPOL)
0xff601019..1b/17  (FC_AVICONF0..2 / FC_AVICONF3)   = 60 e8 68 / 00 (RGB 4:4:4, BT.2020, Full RGB, YCC Lim)

# Core 2A (Post-VIU_OSD_BLEND0 osb_blend0_size = 3840x2160 -> g_vpotch = 0x10; 0x00100020 when gh <= 1440)
0xff90d0d0 (0x3434 CORE2A_SWAP_CTRL1) = 0x0f4008f0  (3840+0x40 x 2160+0x80)
0xff90d0d4 (0x3435 CORE2A_SWAP_CTRL2) = 0x0f000870  (3840 x 2160 osb_blend0_size)
0xff90d0d8 (0x3436 CORE2A_SWAP_CTRL3) = 0x00100018
0xff90d0dc (0x3437 CORE2A_SWAP_CTRL4) = 0x00100010  (g_vpotch=0x10 for gh > 1440; 0x00100020 for <= 1440)
0xff90d0e0 (0x3438 CORE2A_SWAP_CTRL5) = 0xa8000000
0xff90d0e4 (0x3439 CORE2A_DMA_CTRL)   = 0x00001401  (retained across VSYNCs; NEVER zeroed!)
0xff90d0cc (0x3433 CORE2A_SWAP_CTRL0) = 0x00000001

# Core 3 (3840x2160 TV-LED mode=5; re-armed < 6 us EVERY VSYNC: +5=7, +4=4->2, +2=1, +1=5x2, md_reg3, +3=1)
0xff90dbc8 (0x36f2 CORE3_SWAP_CTRL1)  = 0x0fc008d0
0xff90dbcc (0x36f3 CORE3_SWAP_CTRL2)  = 0x0f000870
0xff90dbd0 (0x36f4 CORE3_SWAP_CTRL3)  = 0x00800010
0xff90dbd4 (0x36f5 CORE3_SWAP_CTRL4)  = 0x00040010
0xff90dbd8 (0x36f6 CORE3_SWAP_CTRL5)  = 0x00000000
0xff90dbdc (0x36f7 CORE3_SWAP_CTRL6)  = 0x10000000
0xff90dbe0 (0x36f8 CORE3_DIAG_CTRL)   = 0x00000000
0xff90d814 (0x3605 CORE3_REG_START+5) = 0x00000007  (every VSYNC)
0xff90d810 (0x3604 CORE3_REG_START+4) = 0x4 -> 0x2  (every VSYNC; reads back 0x00000004 healthy, 0x6 faulted!)
0xff90d808 (0x3602 CORE3_REG_START+2) = 0x00000001  (md_program_start, every VSYNC)
0xff90d804 (0x3601 CORE3_REG_START+1) = 0x00000005  (written twice, every VSYNC)
0xff90d80c (0x3603 CORE3_REG_START+3) = 0x00000001  (md_program_done strobe, every VSYNC after md_reg3)
0xff90dbc4 (0x36f1 CORE3_SWAP_CTRL0)  = 0x00000001
```

### Snapshot 4B: 4K (`3840x2160`) LLDV YUV422 VPP GBR->YUV Post-Matrix, Core 3 Tap, & `dw-hdmi` 4:2:2 Passthrough `[VERIFIED-HW]` / `[OBSERVED-KO]`

Derived from `k_bt2020_rgb_to_ycc_q15` (`0x4a411cc5 .. 0x000ffb7e`, `off0 = 0x0100`) via `compute_vpp_gbr_post_matrix` (`0x1d60..0x1d68` and `0x1dde` writes `[OBSERVED-KO]`, write-only / read-as-zero on G12B `[VERIFIED-HW]`; `0x1d5f`, `0x1d93`, VPU formatter, Core 3, and `dw-hdmi` bytes `[VERIFIED-HW]` bit-for-bit against CoreELEC Golden `lldv-yuv422.json`):

```text
# VPP Post-Matrix (GBR -> BT.2020 YCbCr Q12, right-shift 12; select POST bank [10:8]=0 first!)
0xff90757c (0x1d5f VPP_MATRIX_CTRL)         = 0x00000000  (select POST bank [10:8]=0 before COEF/CLIP)
0xff907580 (0x1d60 VPP_MATRIX_COEF00_01)    = 0x094800d0  (c00=+2376 G, c01=+208 B; write-only)
0xff907584 (0x1d61 VPP_MATRIX_COEF02_10)    = 0x03981af4  (c02=+920 R,  c10=-1292 G; write-only)
0xff907588 (0x1d62 VPP_MATRIX_COEF11_12)    = 0x07001e0c  (c11=+1792 B, c12=-500 R; write-only)
0xff90758c (0x1d63 VPP_MATRIX_COEF20_21)    = 0x19901f70  (c20=-1648 G, c21=-144 B; write-only)
0xff907590 (0x1d64 VPP_MATRIX_COEF22)       = 0x00000700  (c22=+1792 R; write-only)
0xff907594 (0x1d65 VPP_MATRIX_OFFSET0_1)    = 0x0fd80000  (off0=0x0fd8=-40, off1=0; write-only)
0xff907598..a0 (0x1d66..68 OFFSET2/PRE_OFF) = 0x00000000
0xff907778 (0x1dde VPP_MATRIX_CLIP)         = 0x00000040  (G12B 0x1dde! write-only / reads 0 on G12B)
0xff90757c (0x1d5f VPP_MATRIX_CTRL)         = 0x00000001  (enable POST matrix, [10:8]=0; [VERIFIED-HW])
0xff90764c (0x1d93 VPP_DOLBY_CTRL)          = 0x000040ca  (RMW preserving BIT(14)=1; [VERIFIED-HW])

# VPU Deep-Color Zero-Dither Formatter & dw-hdmi 24-Bit YCC422 Passthrough ([VERIFIED-HW])
0xff909c6c (0x271b VPU_HDMI_SETTING)        = 0x00000002
0xff909d0c (0x2743 VPU_HDMI_FMT_CTRL)       = 0x00000009  (4:2:2, BIT(10)=0)
0xff909ff0 (0x27fc VPU_HDMI_DITH_CNTL)      = 0x0000000c  (BIT(4)=0, [3:2]=3 +HSYNC/+VSYNC)
0xff600200 (0x0200 HDMI_TX_INVID0)          = 0x12
0xff600800 (0x0800 HDMI_VP_PR_CD)           = 0x00
0xff600801 (0x0801 HDMI_VP_REMAP)           = 0x02        (24-bit YCC422 / 12-bit 4:2:2)
0xff600804 (0x0804 HDMI_VP_CONF)            = 0x0d
0xff604004 (0x4004 HDMI_MC_FLOWCTRL)        = 0x00        (CSC bypassed)

# Core 3 LLDV YUV422 Diagnostic Tap ([VERIFIED-HW])
0xff90dbdc (0x36f7 CORE3_SWAP_CTRL6)        = 0x00000000
0xff90d804 (0x3601 CORE3_REG_START+1)       = 0x00000002
0xff90dbe0 (0x36f8 CORE3_DIAG_CTRL)         = 0x00000020
0xff90d80c (0x3603 CORE3_REG_START+3)       = 0x00000001  (strobe latch)
```
