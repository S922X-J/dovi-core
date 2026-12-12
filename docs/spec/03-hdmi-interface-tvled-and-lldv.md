# Part 3: HDMI Interface — VSVDB, VSIF/VSEM, TV-LED Tunneling, LLDV, and HDR10

**Provenance Key:** `[VERIFIED-HW]` live-verified on Ugoos AM6B+ (`S922X-J` / `G12B`) + LG OLED; `[OBSERVED-KO]` directly observed in `dovi.ko` (`5.15_2.6_dovi_patched_fix_fel.ko`) disassembly and `amdv_hw.c`; `[INFERRED]` clean-room reconstruction or silicon hypothesis.

---

## 3.1 Sink EDID VSVDB Parsing (Versions 0, 1, and 2) `[VERIFIED-HW]` / `[OBSERVED-KO]`

Dolby Vision sinks advertise capabilities in a CTA-861 Extended Vendor-Specific Video Data Block (VSVDB):
- **Header (`buf[0..4]`):**
  - `buf[0]`: `(tag=7 << 5) | (blk_len - 1)` -> `(buf[0] & 0xe0) == 0xe0`, `blk_len = (buf[0] & 0x1f) + 1` (`12 <= blk_len <= 32`).
  - `buf[1]`: `0x01` (Extended Tag Code: Vendor-Specific Video Data Block).
  - `buf[2..4]`: `0x46, 0xd0, 0x00` (Dolby Laboratories IEEE OUI `0x00D046`, little-endian).
- **Common Byte `buf[5]`:**
  - `version = (buf[5] >> 5) & 0x07` (`0`, `1`, or `2`).
  - `dm_raw = (buf[5] >> 2) & 0x07` -> `dm_version = (dm_raw == 0) ? 2 : (dm_raw == 1) ? 3 : 4`.
  - `supports_2160p60 = (version == 2) ? true : ((buf[5] & 0x01) != 0)`.

### Per-Version Capability, PQ Luminance, and Q26 Primary Decoding (`commit_reg` `0x12bc..0x15a4`) `[VERIFIED-HW]` / `[OBSERVED-KO]`

Display chromaticity coordinates are decoded into signed **Q26** fixed-point (`1.0 = 2^26 = 0x04000000`), defaulting to D65 white (`wx = 0x0140346e`, `wy = 0x0150e560`) and BT.2020 primaries when unparsed:

| Version & Size | Transport & Capability Flags | `t_min_pq` / `t_max_pq` (`0..4095`) | Q26 Primaries (`rx, ry, gx, gy, bx, by, wx, wy`) | Provenance |
| --- | --- | --- | --- | --- |
| **v2 (`12 B`)** | `yuv422_12b = buf[5].0`<br/>`backlight_ctrl = buf[5].1`<br/>`global_dimming = buf[6].2`<br/>`v2_interface = buf[7][1:0]`<br/>`10b_12b_444 = (buf[8].0<<1)\|buf[9].0`<br/>`std_mode = v2_interface in {2,3}`<br/>`low_latency = true` | `t_min_pq = ((buf[6] >> 3) & 0x1f) * 20`<br/>`t_max_pq = 2055 + ((buf[7] >> 3) & 0x1f) * 65` | `rx = (((buf[10]>>3)&0x1f)<<18) \| 0x02800000`<br/>`ry = (((buf[11]>>3)&0x1f)<<18) \| 0x01000000`<br/>`gx = ((buf[8]>>1)&0x7f) << 18`<br/>`gy = (((buf[9]>>1)&0x7f)<<18) \| 0x02000000`<br/>`bx = ((buf[10]&0x07)<<18) \| 0x00800000`<br/>`by = ((buf[11]&0x07)<<18) \| 0x00200000`<br/>`wx, wy = D65` | `[VERIFIED-HW]` |
| **v1 (`12 B`)** | `yuv422_12b = buf[5].0`<br/>`global_dimming = buf[6].0`<br/>`std_mode = true`<br/>`low_latency = buf[8].0` | `tmin_c = (buf[7]>>1)&0x7f`<br/>`tmax_c = (buf[6]>>1)&0x7f`<br/>`Tmax = min(100 + 50*tmax_c, 10000)` nits -> `l_to_pq12(Tmax<<18)`<br/>`Tmin_q18 = (tmin_c^2 * 2^18) / 127^2` -> `l_to_pq12(Tmin_q18)` | `ry_b = ((buf[11]&7)<<2) \| ((buf[10]&1)<<1) \| (buf[9]&1)`<br/>`rx = (((buf[11]>>3)&0x1f)<<18) \| 0x02800000`<br/>`ry = (ry_b << 18) \| 0x01000000`<br/>`gx = ((buf[9]>>1)&0x7f) << 18`<br/>`gy = (((buf[10]>>1)&0x7f)<<18) \| 0x02000000`<br/>`bx = (((buf[8]>>5)&7)<<18) \| 0x00800000`<br/>`by = (((buf[8]>>2)&7)<<18) \| 0x00200000` | `[OBSERVED-KO]` |
| **v1 (`15 B`)** | Same as v1 `12 B`, except `low_latency = false` | Same `Tmin` / `Tmax` nit formulas as v1 `12 B` | `rx..by = round(buf[9..14] * 2^26 / 256)`<br/>`wx, wy = D65` | `[OBSERVED-KO]` |
| **v0 (`22 B`)** | `yuv422_12b = buf[5].0`<br/>`global_dimming = buf[5].2`<br/>`std_mode = true`<br/>`low_latency = false` | `t_min_pq = (buf[18]>>4) \| (buf[19]<<4)`<br/>`t_max_pq = (buf[18]&0xf) \| (buf[20]<<4)` | `4` groups `(k = 0..3 -> R, G, B, W)` at `b = 6 + 3k`:<br/>`x = ((buf[b]>>4)<<14) \| (buf[b+1]<<18)`<br/>`y = ((buf[b]&0xf)<<14) \| (buf[b+2]<<18)` | `[OBSERVED-KO]` |

*(VSVDB v2 `v2_interface` codes: `0` = LLDV YUV422 only; `1` = LLDV YUV422 + 10/12b RGB/YUV444; `2` = Standard TV-LED + LLDV YUV422; `3` = Standard TV-LED + LLDV YUV422 + 10/12b 4:4:4.)*

---

## 3.2 HDMI Vendor-Specific InfoFrames (31B Dolby VSIF & 28B HDMI 1.4b VSIF) `[VERIFIED-HW]` / `[OBSERVED-KO]`

### VSIF Format Selection and `PB4..PB6` Field Rules (`get_dolby_control_data` `0xec8..0xf08`) `[OBSERVED-KO]`

`dovi_build_vsif()` emits the **31-byte Dolby OUI VSIF** whenever:
```text
param.lowlatency != 0
|| (vsvdb.valid && (vsvdb.version == 2
                    || (vsvdb.version == 1 && vsvdb.length == 12 && vsvdb.low_latency)))
```
Otherwise (VSVDB v0 22-byte, VSVDB v1 15-byte, VSVDB v1 12-byte with `low_latency == 0`, or missing VSVDB in TV-LED mode), it emits the **28-byte legacy HDMI 1.4b VSIF** (`OUI 0x000C03`).

Critical `dovi.ko` (`0xf04`/`0xf08`) + vendor `amdv.c:6810-6812` + `hdmi_tx_main.c:1161-1167` contract (`[OBSERVED-KO]`):
- `dovi.ko` always sets **`src_dm_version = 0`**, **`backlight_ctrl_md_present = 0`**, and **`eff_tmax_pq = 0`** in `vsif_param`. Copying `vsvdb.dm_version` (`4` on VSVDB v2 sinks) into `PB4[7:5]` emits reserved/invalid `PB4 = 0x82` (`4 << 5 = 0x80`).
- `eff_tmax_pq` (`PB5[3:0]` and `PB6`) **must be `0`** whenever `backlight_ctrl_md_present == 0` (`PB5.bit7 == 0`); it is populated strictly when `backlight_ctrl_md_present != 0`.
- Consequently, standard Dolby VSIF v2 (`OUI 0x00D046`) encodes **`PB4 = 0x02, PB5 = 0x00, PB6 = 0x00`** for **TV-LED (`low_latency = 0`)** and **`PB4 = 0x03, PB5 = 0x00, PB6 = 0x00`** for **LLDV (`low_latency = 1`)**.

### Exact VSIF Wire Packet Layout `[VERIFIED-HW]` / `[OBSERVED-KO]`

| Byte | InfoFrame Slot | 31-Byte Dolby VSIF (`OUI 0x00D046`) | 28-Byte Legacy HDMI 1.4b VSIF (`OUI 0x000C03`) |
| ---: | --- | --- | --- |
| `0` | `HB0` | `0x81` (Vendor-Specific InfoFrame) | `0x81` |
| `1` | `HB1` | `0x01` (Version `1`) | `0x01` |
| `2` | `HB2` | `0x1b` (Payload length `= 27`) | `0x18` (Payload length `= 24`) |
| `3` | `PB0` (Checksum) | `0 - (sum(byte[0..30 \ {3}]) & 0xff)` (`0x4b` TV-LED, `0x4a` LLDV) | `0 - (sum(byte[0..27 \ {3}]) & 0xff)` (`0x57` when `PB4..24 == 0`) |
| `4..6` | `PB1..PB3` (OUI) | `0x46, 0xd0, 0x00` (`0x00D046` LE) | `0x03, 0x0c, 0x00` (`0x000C03` LE) |
| `7` | `PB4` | `[7:5] = src_dm_version & 7` (**`0`** per `dovi.ko` `0xf04`)<br/>`bit 1 = dolby_vision_signal` (`1`)<br/>`bit 0 = low_latency` (`0`=TV-LED -> **`0x02`**, `1`=LLDV -> **`0x03`**) | `0x00` (`HDMI_Video_Format = 0`) |
| `8` | `PB5` | `bit 7 = backlight_ctrl_md_present` (`0` default)<br/>`bit 6 = auxi_md_present` (`L255`)<br/>`bit 5 = l11_md_present` (`L11`)<br/>`[3:0] = backlight_ctrl ? ((eff_tmax_pq >> 8) & 0x0f) : 0` | `0x00` |
| `9` | `PB6` | `backlight_ctrl ? (eff_tmax_pq & 0xff) : 0` (`0x00` when `PB5.bit7 == 0`) | `0x00` |
| `10..12` | `PB7..PB9` | `L255`: `auxi_runmode, auxi_runversion, auxi_debug0` (`0` if absent) | `0x00, 0x00, 0x00` |
| `13..16` | `PB10..PB13` | `L11`: `content_type, intended_white_point, l11_byte2, l11_byte3` (`0` if absent) | `0x00 .. 0x00` |
| `17..end` | `PB14..PB27/24` | `0x00` reserved padding through byte `30` | `0x00` reserved padding through byte `27` |

- **Live Hardware Status (`[VERIFIED-HW]` Full LG OLED Visual Pass):** All HDMI output modes—**TV-LED Standard Mode CMv2.9 (`IMG_0704.jpg`)**, **TV-LED Standard Mode CMv4.0 (`IMG_0705.jpg`)**, **LLDV-YUV422 4K60 (`IMG_0694.jpg`/`IMG_0695.jpg`)**, **Profile 7 Dual-Layer FEL**, **DV->HDR10**, and **SDR**—are live-verified end-to-end on Ugoos AM6B+ (`v7.2.11`) + LG OLED with zero proprietary `dovi.ko`. Optional `LLDV_RGB444` (`0x03`) and HDMI 2.1 `VSEM` EMP framing remain `[OBSERVED-KO]`.

### HDMI InfoFrame Coordination & G12A/G12B `dw-hdmi` Auto-Transmission (`0xff600000`) `[VERIFIED-HW]`

1. **Direct Byte MMIO on G12A/G12B (`[VERIFIED-HW]`, `meson_dw_hdmi.c:246-273`):**
   - Unlike GXBB/GXL (which use indirect `ADDR_PORT`/`DATA_PORT` bridges), G12A/G12B map `dw-hdmi` registers as **direct 8-bit MMIO bytes at `0xff600000 + reg_offset`** (`readb`/`writeb`):
     - `HDMI_TX_INVID0` (`0x0200` / `0xff600200`), `HDMI_TX_INSTUFFING` (`0x0201` / `0xff600201`), `HDMI_VP_PR_CD` (`0x0800` / `0xff600800`), `HDMI_VP_REMAP` (`0x0801` / `0xff600801`), `HDMI_VP_STUFF` (`0x0802` / `0xff600802`), `HDMI_VP_CONF` (`0x0804` / `0xff600804`), `HDMI_MC_FLOWCTRL` (`0x4004` / `0xff604004`), `HDMI_CSC_CFG` (`0x4100` / `0xff604100`), `HDMI_A_VIDPOLCFG` (`0x5009` / `0xff605009`)
     - `HDMI_FC_AVICONF3` (`0x1017` / `0xff601017`), `HDMI_FC_AVICONF0..2` (`0x1019..0x101b` / `0xff601019..0xff60101b`), `HDMI_FC_AVIVID` (`0x101c` / `0xff60101c`)
     - `HDMI_FC_VSDIEEEID0` (`0x1029` / `0xff601029`, `PB1 = 0x46`), `HDMI_FC_VSDSIZE` (`0x102a` / `0xff60102a`, `HB2 = 0x1b`), `HDMI_FC_VSDIEEEID1..2` (`0x1030..0x1031` / `0xff601030..0xff601031`, `PB2 = 0xd0, PB3 = 0x00`; `0x102b..0x102f` reserved), `HDMI_FC_VSDPAYLOAD0..23` (`0x1032..0x1049` / `0xff601032..0xff601049`)
     - `HDMI_FC_DATAUTO0..2` (`0x10b3..0x10b5` / `0xff6010b3..0xff6010b5`)
     - `HDMI_FC_PACKET_TX_EN` (`0x10e3` / `0xff6010e3`: `BIT(4) = VSD_ENABLE [0x10]`, `BIT(7) = DRM_ENABLE [0x80]`)
2. **Every-Frame Dynamic VSIF Scheduling (`[OBSERVED-KO]`, `hdmi_tx_hw.c:2548-2552`):**
   - Standard HDMI 1.4b 4K/3D VSI configures `FC_DATAUTO1 = 1`, `FC_DATAUTO2 = 0x11` (periodic multi-frame interpolation).
   - Dynamic Dolby Vision VSIF (`31B` `OUI 0x00D046` or `28B` TV-LED `OUI 0x000C03`) requires **continuous every-frame transmission**:
     - `HDMI_FC_DATAUTO1` (`0x10b4`) = **`0x00`** (`0` frame interpolation offset)
     - `HDMI_FC_DATAUTO2` (`0x10b5`) = **`0x10`** (`1` packet every frame, `0` line spacing)
     - `HDMI_FC_PACKET_TX_EN` (`0x10e3`) |= **`0x10`** (`BIT(4)`, `VSD_ENABLE`)
     - `HDMI_FC_DATAUTO0` (`0x10b3`) |= **`0x08`** (`BIT(3)`, `VSD_MASK` auto-scheduler enable)
3. **In-Place VSD Payload Updates and CRTC VSIF Caching (`[OBSERVED-KO]` / `[INFERRED]`):**
   - Clearing `FC_DATAUTO0[3]` and rewriting `AVI`/`DRM` InfoFrames on every `atomic_flush()` interrupts steady-state VSI transmission (`[INFERRED]` root cause, together with missing leading `L1` in `md_reg3`, of the LG OLED displaying raw un-detunneled RGB8 container pixels without HDR10 flap in `IMG_0692.HEIC`).
   - The CRTC **must** cache `last_vsi[32]` / `last_vsi_len` (invalidated on `meson_dovi_hw_disable()`, CRTC disable, and HPD connect/disconnect) and invoke `dw-hdmi` only when the VSIF bytes change.
   - When a custom VSIF is already active (`was_custom && (FC_DATAUTO0 & BIT(3))`), `dw-hdmi` updates `FC_VSDIEEEID0` / `FC_VSDSIZE` / `FC_VSDIEEEID1..2` / `FC_VSDPAYLOAD0..23` **in place** without clearing `FC_DATAUTO0[3]`, and reconfigures `AVI` or suppresses/restores `DRM` InfoFrames strictly on mode transitions (non-Dolby <-> Dolby or TV-LED `low_latency=0` <-> LLDV `low_latency=1`).
4. **DRM InfoFrame Mutual Exclusion, AVI Quantization Range, & CTA-861 VIC Fallback (`[VERIFIED-HW]` / `[OBSERVED-KO]`):**
   - When Dolby Vision VSIF transmission is active (`TV-LED` or `LLDV`), the CTA-861.3 HDR10 DRM InfoFrame (`0x87`, `FC_PACKET_TX_EN[7]`) **must be disabled/suppressed** (`[VERIFIED-HW]`: sending both causes LG/Sony/Panasonic sinks to flap between HDR10 and Dolby Vision).
   - **G12A/G12B YUV444-Hardwired VPU -> `dw-hdmi` Bus (`yuv_input_bus_wired`) & AVI Colorimetry/Quantization (`hdmi_tx_hw.c:145, 6880-6918`, `hdmi_tx_main.c:1188-1243`, `[VERIFIED-HW]`):**
     - Amlogic G12A/G12B wires the 36-bit VPU -> `dw-hdmi` bus **exclusively to `dw-hdmi`'s YUV input mapping** (`TX_INVID0 = 0x09` 8b YUV444, `0x0b` 10b YUV444, `0x0d` 12b YUV444, `0x0f` 16b YUV444; `0x12/0x14/0x16` YUV422)—**never** `dw-hdmi` RGB (`0x01/0x03/0x05`, whose pins read tied-off `0x000000` black on G12B `[VERIFIED-HW]` in Gate-4 Test 1!).
     - Mainline `meson_dw_hdmi` sets `dw_hdmi_plat_data.yuv_input_bus_wired = true` so **TV-LED (`low_latency = 0`)** negotiates `MEDIA_BUS_FMT_RGB888_1X24 -> RGB888_1X24` (`MC_FLOWCTRL = 0x00` zero-CSC, `RGB 4:4:4` `FC_AVICONF0 = 0x60`, `ITU-R BT.2020` `FC_AVICONF1 = 0xe8`, **`FULL` RGB Quantization Range** `FC_AVICONF2 = 0x68`, and `ycc_quantization_range = LIMITED` `FC_AVICONF3 = 0x00`), while `dw-hdmi` programs **`TX_INVID0 = 0x09`**, **`VP_PR_CD = 0x00`** (`CD = 0`), **`VP_CONF = 0x46`** (`OUTPUT_SELECTOR_BYPASS = 2`), **`VP_STUFF = 0x00`**, **`TX_INSTUFFING = 0x00`**, **`FC_DATAUTO3` `GCP_AUTO` (`BIT(2) = 1`, signaling `CD = 0` GCP when transitioning out of 36-bit `fbcon`)**, and **`HDMI_A_VIDPOLCFG = 0x1a`** (active-high 4K `HSYNCPOL`/`VSYNCPOL`, `hdmi_tx_hw.c:6616-6626`) (`[VERIFIED-HW]` in `IMG_0704.jpg`/`IMG_0705.jpg`). Likewise, `LLDV_RGB444` (`RGB101010_1X30` / `RGB121212_1X36`) maps to **`TX_INVID0 = 0x0b / 0x0d`** with `MC_FLOWCTRL = 0x00` and RGB `LIMITED` AVI.
     - **LLDV (`low_latency = 1`)** sets `ITU-R BT.2020` (`FC_AVICONF1 = 0xe8`) and **`LIMITED` Quantization Range** (`FC_AVICONF3 = 0x00`, `[VERIFIED-HW]` in `lldv-yuv422.json`).
   - When `dw-hdmi` emits a driver HDR10 DRM InfoFrame (`0x87`, `custom_hdr_drm_active` or `hdr_output_metadata`) with `colorspace == DEFAULT` and no Dolby VSIF active, `AVI` InfoFrame **must** likewise default to `ITU-R BT.2020` (`FC_AVICONF1 = 0xe8, FC_AVICONF2 = 0x60`) rather than falling back to BT.709.
   - Because custom Dolby VSIF occupies the single `dw-hdmi` VSD slot at 4K24/25/30 (displacing the HDMI 1.4b `HDMI_VIC` VSIF), `AVI` InfoFrame **must** populate the CTA-861 `VIC` via `drm_match_cea_mode()` (e.g. VIC `93/94/95/98`).

---

## 3.3 TV-LED `mode=5` RGB8 Tunneling, `GenerateOutputMd`, and `md_reg3` `[VERIFIED-HW]` / `[OBSERVED-KO]`

### Hardware RGB8 Tunneling Architecture `[VERIFIED-HW]` / `[OBSERVED-KO]`

In Standard ("TV-LED") Dolby Vision (`CORE3_REG_START + 1 = 5`, `CORE3_SWAP_CTRL6 = 0x10000000`, `[VERIFIED-HW]`):
- **Pixel Payload (`[11:4]` Bus Placement & Raw Tunnel Channel Mapping `[VERIFIED-HW]`):** Core 3 OMap converts blended 12-bit `4%`-CT `ICtCp_DM` into **12-bit 4:2:2 full-range `2%`-crosstalk IPT** (`rgb2yuv = k_lms_to_ipt_q12`, `off = 0, 0x800, 0x800`) tunneled inside 24-bit RGB8 bytes placed in the **upper 8 bits `[11:4]`** of each 12-bit VPP component lane (`[3:0] = 0`): `G = I[11:4]`, `R = C[11:4]` (`0x80` neutral chroma -> `(128, 0, 0)` red on black when viewed un-detunneled with VSIF off, `IMG_0699.jpg`), and `B = {I[3:0], C[3:1], C[0]/MD}` (carrying the 1-pixel bright-red Line-0 metadata carrier across `y = 0`). On Amlogic G12A/G12B (`yuv_input_bus_wired = true`), `MEDIA_BUS_FMT_RGB888_1X24` samples those 24 tunnel bits via **`TX_INVID0 = 0x09`** (`VP_PR_CD = 0x00`, `VP_CONF = 0x46`, `MC_FLOWCTRL = 0x00`, `GCP_AUTO = 1`, `A_VIDPOLCFG = 0x1a`) while AVI advertises **8-bit full-range RGB 4:4:4** (`FC_AVICONF0..3 = 0x60, 0xe8, 0x68, 0x00`).
- **Silicon Metadata Embedding & Mandatory Per-VSYNC FIFO Re-Arm (`[VERIFIED-HW]`):** Core 3 hardware takes the unpacked DM byte sequence from `md_reg3` (`0x3624..`), computes the HDMI baseband DM packetization, CRC, scrambling, and `B[0]` Line-0 embedding directly in RTL. Core 3's metadata scrambler **must** be re-armed on **every VSYNC** (`+5 = 7`, `+4 = 4 -> 2`, `+2 = 1`, `+1 = 5` ×2, `md_reg3`, `+3 = 1` in `< 6 µs`; see Part 4 §4.3) so `CORE3_REG4` (`0x3604`) stays at healthy **`0x00000004`** rather than faulting to **`0x00000006`** (which causes the sink to mute video when VSIF `LL = 0` is active!).
- **8-Bit VPU Tunnel Pin-Shift Rule (`[VERIFIED-HW]` in `IMG_0704.jpg`/`IMG_0705.jpg`):** Because Core 3 `OPMODE = 5` places each 8-bit tunnel byte `B` in `[11:4]` with `[3:0] = 0`, VPU **must** use the normal **8-bit HDMI formatter path** (`VPU_HDMI_SETTING = 0x8e`, `VPU_HDMI_FMT_CTRL = 0x408` [`BIT(10) = 1`], **`VPU_HDMI_DITH_CNTL = 0x10` [`BIT(4) = 1`]**) with `VPP_MATRIX_CTRL = 0`, `VPP_VLTI_CTRL` (`0x1d99`) = `0`, and `dw-hdmi` CSC bypassed (`MC_FLOWCTRL = 0x00`). When `[3:0] == 0`, `12->10` rounding and `2x2` Bayer dithering (`((B << 2) + d) >> 2 == B` for `d in {0..3}`) are **100% bit-exact identity**, and `VPU_HDMI_DITH_CNTL` `BIT(4) = 1` shifts `[9:2]` onto `dw-hdmi`'s 8-bit `TX_INVID0 = 0x09` pins!

### Why `GenerateOutputMd` (`dovi_build_output_dm`), Inverse `CT(0.02)^{-1}`, and Leading `L1` Are Mandatory `[VERIFIED-HW]` / `[OBSERVED-KO]` / `[INFERRED]`

In `dovi.ko` v2.6 (`GenerateOutputMd` at `0x7878..0x7e8c`, `CommitSigEnv2KsOMap` `0xfbd0..0xfc34`), `md_reg3` **never** transmits an input Profile 7/8 RPU's `dm_data` header verbatim:
- An input Profile 7/8 RPU advertises `signal_color_space = 0` (`YCbCr`), `10-bit`, `SMPTE` range, and BT.2020 `ycc_to_rgb_coef`.
- Because Core 3 `mode=5` has *already* converted blended video + OSD1 into **12-bit full-range `2%`-CT IPT**, `md_reg3` must advertise the **inverse** matrices that allow the TV sink to recover `0%`-CT HPE LMS (`IPT -> LMS_ct02` via `ycc_to_rgb_coef`, followed by `LMS_ct02 -> LMS_0` via **`rgb_to_lms_coef = CT(0.02)^{-1}`**).

`dovi_build_output_dm(in_dm, out_dm)` synthesizes the output IPT DM record (`<= 509` serialized bytes):
1. **Preserve Dynamic Scene Metadata:** If `in_dm != NULL`, copy `affected_dm_metadata_id`, `current_dm_metadata_id`, `scene_refresh_flag`, `source_min_pq`, `source_max_pq`, `source_diagonal`, and `ext_blocks[0..num_ext_blocks-1]`; if `in_dm == NULL` (e.g. OSD-only console), initialize `source_min_pq = 0`, `source_max_pq = 3079`, `source_diagonal = 42`, `num_ext_blocks = 0`.
2. **Override Wire Signal Descriptor to 12-Bit 4:2:2 Full-Range `2%`-CT IPT (`[VERIFIED-HW]` in `coreelec-golden/tv-led.json` & `tv-led-fel.json`):**
   - `signal_eotf = 0xffff`, `signal_eotf_param0 = 0`, `signal_eotf_param1 = 0`, `signal_eotf_param2 = 0`
   - `signal_bit_depth = 12`, `signal_color_space = 2` (`IPT`), **`signal_chroma_format = 1` (`4:2:2`**, `dm_bytes[62] = 0x01` per `GenerateOutputMd` `0x7bd8..0x7bf4` -> `md_reg3[16] = 0x00010102`; writing `0` = `4:2:0` is invalid on the HDMI 12-bit 4:2:2-in-RGB8 tunnel!), `signal_full_range_flag = 1`
   - `ycc_to_rgb_coef[0..8]` = **`{8194, 799, 1681, 8194, -933, 1091, 8194, 267, -5545}`** (`Q13` `InvM33(k_lms_to_ipt_q12)`; column 0 is `8194 = 0x2002` because row 0 of `k_lms_to_ipt_q12` sums to `4095`)
   - `ycc_to_rgb_offset[0..2]` = `{0x00000000, 0x08000000, 0x08000000}` (`Q28`)
   - `rgb_to_lms_coef[0..8]` = **`{17080, -348, -348, -348, 17080, -348, -348, -348, 17080}`** (`Q14` **`CT(655/32768)^{-1}`**, `0x42b8` / `0xfea4` — **negative** off-diagonals inverting the wire's `2%` crosstalk!)
3. **Ensure Leading Level 1 Extension Block (`GenerateOutputMd` `0x7d70..0x7e8c`, `[OBSERVED-KO]` + `[INFERRED]` `avg_pq`):**
   - `GenerateOutputMd` **always** places a Level 1 block (`BE32 length = 6`, `level = 1`, `3 * BE16` `{min_pq, max_pq, avg_pq}`, `11` TLV bytes) at `ext_blocks[0]` ahead of all other extension blocks and `L254`:
     - If `ext_blocks[]` already contains a `level == 1` block at `l1_idx > 0`, rotate it to `ext_blocks[0]` (`memmove(&ext_blocks[1], &ext_blocks[0], l1_idx * sizeof(ext_blocks[0]))`); if `l1_idx == 0`, keep it in place.
     - If no `level == 1` block is present and `num_ext_blocks < 64`, shift `ext_blocks[0..num_ext_blocks-1]` right by `1` and synthesize `ext_blocks[0] = { level = 1, length = 6, payload = { BE16(source_min_pq), BE16(source_max_pq), BE16(avg_pq) } }`, where fallback **`avg_pq = (source_min_pq + source_max_pq) / 2` is `[INFERRED]`** (`dovi.ko` reads `x26 + 0x1a0..0x1a8` from an untraced internal signal-environment state).
4. **Preserve Native CMv4.0 `L254` Without Unsolicited CMv2.9 Synthesis & Enforce 509-Byte Cap (`[VERIFIED-HW]` in `IMG_0704.jpg` CMv2.9 & `IMG_0705.jpg` CMv4.0):**
   - **Do NOT synthesize an unsolicited `L254` block** onto CMv2.9 RPUs (or `in_dm == NULL` default output DM), matching `dovi.ko` `GenerateOutputMd` and CoreELEC Golden `tv-led{,-fel}.json`. Native `L254` blocks already present in CMv4.0 RPUs are preserved in `ext_blocks[]` after the leading `L1` block.
   - Serialize with `dovi_rpu_to_dm_bytes(&out_dm, dm_bytes, 509)` enforcing Core 3's **509-byte** (`0x1fd`) metadata ceiling.

### Core 3 `md_reg3` Word Framing (`dovi_pack_md_core3`, `dmKs2dmreg_core3` `0x3918..0x3950`) `[VERIFIED-HW]`

Given serialized `dm_bytes[0 .. dm_len - 1]` from `dovi_rpu_to_dm_bytes(&out_dm)` (`1 <= dm_len <= 509`):
- `raw_metadata[0] = ((uint32_t)dm_len << 8) | (uint32_t)dm_bytes[0]`
- For `w = 0 .. ceil((dm_len - 1) / 4) - 1`:
  - `raw_metadata[1 + w]` packs `dm_bytes[1 + 4w .. 1 + 4w + 3]` in **little-endian** byte order (`byte[1+4w]` in bits `[7:0]`, zero-padded past `dm_len - 1`).
- `md_reg3.size = 1 + ((dm_len - 1 + 3) / 4)`.
- Hardware commit writes `raw_metadata[0 .. size - 1]` to `DOLBY_CORE3_REG_START + 0x24 + i` (`0x3624 + i`, `0xff90d890 + 4*i`) and zero-fills trailing words up to `i = 128` (`129` words minimum) before strobing `0x3603 = 1` (`[VERIFIED-HW]` via live `/dev/mem` readback of `0xff90d890..0xff90d8e0`).

---

## 3.4 Low-Latency Dolby Vision (LLDV YUV422 and LLDV RGB444) `[OBSERVED-KO]`

> **Live Hardware Status (`[VERIFIED-HW]` Live LG OLED Visual Pass):** `LLDV_YUV422` 4K60 (`IMG_0694.jpg`/`IMG_0695.jpg`) and dual-layer Profile 7 FEL (`4K` BL + `1080p` `VD2` FEL + Core 2A OSD, 721/721 frames @ 60 Hz) passed live visual verification on Ugoos AM6B+ (`v7.2.11`) + LG OLED, matching CoreELEC Golden `lldv-yuv422.json` bit-for-bit across all HDMI, VPU, VPP, and Core 3 registers. Optional `LLDV_RGB444` (`0x03`) is `[OBSERVED-KO]`.

In LLDV, source hardware performs FEL composition, tone mapping (`dm_lut1` mapped to `vsvdb.t_min_pq .. vsvdb.t_max_pq` with `L1/L2/L3/L8` trims, plus Core 3 `eotf_param1/2 = (pq12_to_l(t_min_pq), pq12_to_l(t_max_pq))` luminance clamp), and **target-display primary gamut mapping** (`dm_reg3.b2a` derived from the sink's 8 VSVDB Q26 coordinates + `DE_CT2LEFT_rounded(1311)`), while signaling Dolby Vision via the 31-byte Dolby VSIF (`PB4 = 0x03`, `PB5 = 0x00`, `PB6 = 0x00`) with **no `md_reg3` pixel-LSB tunneling**:

| LLDV Sub-Mode | Sink VSVDB Gate | HDMI Bus Format | Core 3 Mode & `DIAG_CTRL` | VPP Post-Matrix |
| --- | --- | --- | --- | --- |
| **LLDV YUV422** (Standard) | `vsvdb.low_latency == true` | `MEDIA_BUS_FMT_UYVY12_1X24` (12-bit YCbCr 4:2:2, `1.0x` TMDS = `594 MHz` @ 4K60) | `0x3601 = 2`, `0x36f8 = 0x20`, `ipt_scale = 0x0db0`, `ipt_off1 = 0x0100`, Q15 BT.2020 `rgb2yuv` | **Enabled** (`VPP_DOLBY_CTRL = (old & ~0xce) \| BIT(14) \| 0xca` [`0x40ca`], `VPP_MATRIX_CTRL = 1`, **`VPP_MATRIX_CLIP 0x1dde = 0x40`**, GBR->YUV Q12) |
| **LLDV RGB444** (Optional) | `v2_interface in {1,3}` and `supports_10b_12b_444 != 0` | `MEDIA_BUS_FMT_RGB101010_1X30` / `RGB121212_1X36` (`yuv_input_bus_wired` -> `TX_INVID0 = 0x0b/0x0d`, `MC_FLOWCTRL = 0x00`, RGB Limited AVI) | `0x3601 = 2`, `0x36f8 = 0x03`, `ipt_scale = 0x0fff`, `ipt_off1 = 0`, Q0 identity `rgb2yuv` | **Bypassed** (`VPP_DOLBY_CTRL = (old & ~0xce) \| BIT(14) \| 0x08` [`0x4008`], `VPP_MATRIX_CTRL = 0`) |

- **TMDS Bandwidth & `dw-hdmi` 12-Bit 4:2:2 Passthrough (`UYVY12_1X24`):**
  - 12-bit YCbCr 4:2:2 (`MEDIA_BUS_FMT_UYVY12_1X24`) carries 24 bits per pixel clock (`1.0x` TMDS character rate = `594 MHz` at `3840x2160p60`, fitting inside HDMI 2.0's `600 MHz` limit), whereas 12-bit 4:4:4 (`MEDIA_BUS_FMT_YUV12_1X36` / `RGB121212_1X36`) requires `1.5x = 891 MHz > 600 MHz` and cannot run at 4K60 over HDMI 2.0.
  - Inside `dw-hdmi`, `UYVY12_1X24 -> UYVY12_1X24` configures the Video Packetizer (`HDMI_VP_CONF` / `HDMI_VP_REMAP`) in **YCC422 24-bit (12-bit 4:2:2) remapper passthrough** mode with **`HDMI_MC_FLOWCTRL = 0x00`** (`0xff604004`, CSC feed-through OFF / bypassed) and **Limited** AVI YCC quantization range (`hdmi_tx_main.c:1188-1243`, `[OBSERVED-KO]`).

---

## 3.5 HDMI 2.1 Dolby Vision VSEM (31-Byte EMP Packetization) `[OBSERVED-KO]`

For HDMI 2.1 Extended Metadata Packet (EMP) transport (`dovi_vsem_pack` / `dovi_vsem_unpack`, verified against `vsem_unpack` at `0x9cc..0xae8`), a Data Set `ds_payload[0 .. ds_len - 1]` (`6 <= ds_len <= 3900`, consisting of a 6-byte Data Set header followed by DM bytes) is appended with a 4-byte big-endian **MPEG-2 CRC-32 computed strictly over `ds_payload[6 .. ds_len - 1]`** (`total_ds = ds_len + 4`) and segmented into `N = 1 + ceil(max(total_ds - 21, 0) / 28)` 31-byte packets (`N <= 255`):

| Packet | Bytes `0..2` (`HB0..HB2`) | Bytes `3..9` (`PB0..PB6`) | Bytes `10..30` (`PB7..PB27`) |
| --- | --- | --- | --- |
| **First (`p = 0`)** | `0x7f`, `0x80 \| (N==1 ? 0x40 : 0)`, `0x00` | `0x84` (`New=1, VFR=1`), `0x00`, `0x00` (`Org_ID=0`), `0x00, 0x00` (`Tag=0`), `BE16(total_ds)` | First `min(total_ds, 21)` bytes of `full_ds` (`0`-padded) |
| **Cont. (`p >= 1`)** | `0x7f`, `(p+1==N ? 0x40 : 0)`, `p` | Next `min(rem, 28)` bytes of `full_ds` across bytes `3..30` (`PB0..PB27`, `0`-padded) | *(included in `PB0..PB27`)* |

On unpack, `dovi_rpu_crc32(full_ds + 6, total_ds - 6, 0)` **must** evaluate to `0x00000000`.

---

## 3.6 HDR10 Fallback and CTA-861.3 DRM InfoFrame `[VERIFIED-HW]` / `[OBSERVED-KO]`

When `dst_format == DOVI_FORMAT_HDR10` (`MESON_DOVI_MODE_HDR10` DV-to-HDR10 conversion via Core 1A/2A/3 `OPMODE = 2, DIAG_CTRL = 0, DOLBY_PATH_CTRL = 0x0a`, distinct from native static HDR10 passthrough where `DOLBY_PATH_CTRL = 0x0f`), `dovi_build_hdr10_infoframe()` (`get_info_frame` at `0x055c..0x0650`) synthesizes the 29-byte CTA-861.3 payload (`30` wire bytes once the InfoFrame checksum is inserted at byte `3` by `dw-hdmi`):
- **Header:** `type_code = 0x87`, `version = 0x01`, `length = 0x1a` (`26`), `data_byte1 = 0x02` (`SMPTE ST 2084`), `data_byte2 = 0x00` (Static Metadata Descriptor Type 1).
- **Primaries (`0.00002` chromaticity units, `0..50000`, `[VERIFIED-HW]` in `coreelec-golden/hdr10.json`):** Taken from `hdr10_in` if explicitly provided, else **always ITU-R BT.2020 + D65** (`R=(35400,14600), G=(8500,39850), B=(6550,2300), W=(15635,16450)`) packed in **CTA-861.3 `G, B, R, W` order** (`LE16` each). Because `MESON_DOVI_MODE_HDR10` maps output video to BT.2020 + D65 (`set_default_target_param(HDR10)` `0x43d4`), sink `vsvdb` primaries **must never** be written into the HDR10 DRM InfoFrame!
- **Mastering Luminance & Light Levels (`LE16` each):**
  - Derived from DM `source_max_pq` / `source_min_pq`: `max_lum = pq12_to_l(source_max_pq) >> 18` (`1` cd/m² units), `min_lum = (pq12_to_l(source_min_pq) * 10000) >> 18` (`0.0001` cd/m² units).
  - Overridden by DM **Level 6** (`max_lum, min_lum, MaxCLL, MaxFALL`) whenever present and non-zero.

---

## 3.7 Concrete HDMI Byte and Word Test Vectors `[VERIFIED-HW]` / `[OBSERVED-KO]`

### Vector 3A: Live LG OLED EDID VSVDB v2 (`12 Bytes`) `[VERIFIED-HW]`

Captured live from an LG OLED connected to Ugoos AM6B+:
- **Raw Bytes:** `eb 01 46 d0 00 48 0a 7e 86 60 76 94`
- **Decoded Fields:** `version = 2`, `length = 12`, `dm_version = 4`, `v2_interface = 2` (`std_mode = true`, `low_latency = true`), `supports_2160p60 = true`, `supports_yuv422_12bit = false`, `supports_backlight_ctrl = false`, `supports_global_dimming = false`, `supports_10b_12b_444 = 0`, `t_min_pq = 20`, `t_max_pq = 3030` (`0x0bd6`).
- **Decoded Q26 Primaries:** `rx = 0x02b80000` (`0.6796875`), `ry = 0x01480000` (`0.3203125`), `gx = 0x010c0000` (`0.26171875`), `gy = 0x02c00000` (`0.6875`), `bx = 0x00980000` (`0.1484375`), `by = 0x00300000` (`0.046875`), `wx = 0x0140346e`, `wy = 0x0150e560`.

### Vector 3B: VSIF Wire Packets (`src_dm_version = 0, backlight_ctrl = 0, eff_tmax_pq = 0`) `[OBSERVED-KO]`

- **31-Byte TV-LED Dolby VSIF (`[OBSERVED-KO]` `dovi.ko` `0xf04`/`0xf08`: `PB4 = 0x02, PB5 = 0x00, PB6 = 0x00`, checksum `PB0 = 0x4b`):**
  ```text
  81 01 1b 4b 46 d0 00 02 00 00 00 00 00 00 00 00
  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
  ```
- **31-Byte LLDV Dolby VSIF (`[OBSERVED-KO]`, `PB4 = 0x03, PB5 = 0x00, PB6 = 0x00`, checksum `PB0 = 0x4a`):**
  ```text
  81 01 1b 4a 46 d0 00 03 00 00 00 00 00 00 00 00
  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
  ```
- **31-Byte LLDV Dolby VSIF with Active Backlight Control (`[OBSERVED-KO]` `amdv.c:6810`: `backlight_ctrl_md_present = 1, eff_tmax_pq = 3030 [0x0bd6]` -> `PB4 = 0x03, PB5 = 0x8b, PB6 = 0xd6`, checksum `PB0 = 0xe9`):**
  ```text
  81 01 1b e9 46 d0 00 03 8b d6 00 00 00 00 00 00
  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
  ```
- **28-Byte Legacy HDMI 1.4b TV-LED VSIF (`[OBSERVED-KO]`, for VSVDB v0 / non-LL v1):**
  ```text
  81 01 18 57 03 0c 00 00 00 00 00 00 00 00 00 00
  00 00 00 00 00 00 00 00 00 00 00 00
  ```

### Vector 3C: Synthesized 82-Byte TV-LED Output IPT DM (Inverse `CT(0.02)^{-1}` + Single Leading `L1`, No Unsolicited `L254`) and 22-Word `md_reg3` `[VERIFIED-HW]` / `[INFERRED]`

Default TV-LED output IPT DM (`in_dm = NULL` or CMv2.9 without native `L254`: `min_pq = 0, max_pq = 3079 [0x0c07], avg_pq = 1539 [0x0603], diag = 42 [0x002a]`, `ycc_to_rgb_coef` col-0 `8194 [0x2002]`, `rgb_to_lms_coef = CT(0.02)^{-1}` `{17080 [0x42b8], -348 [0xfea4]}`, `signal_chroma_format = 1` [`4:2:2`, `dm_bytes[62] = 0x01`], `num_ext_blocks = 1` synthesized leading `L1 {0x0000, 0x0c07, 0x0603}`; `[0..19]` framing `[VERIFIED-HW]` on AM6B+ + LG OLED `IMG_0704.jpg`, fallback `avg_pq = (min_pq + max_pq)/2` `[INFERRED]`):
- **`dm_bytes[0..81]` (`82` bytes = `0x52`):**
  ```text
  00 00 20 02 03 1f 06 91 20 02 fc 5b 04 43 20 02
  01 0b ea 57 00 00 00 00 08 00 00 00 08 00 00 00
  42 b8 fe a4 fe a4 fe a4 42 b8 fe a4 fe a4 fe a4
  42 b8 ff ff 00 00 00 00 00 00 00 00 0c 02 01 01
  00 00 0c 07 00 2a 01 00 00 00 06 01 00 00 0c 07
  06 03
  ```
- **`md_reg3.raw_metadata[0..21]` (`size = 22`, written to `0x3624..0x3639`):**
  ```text
  [0]  0x00005200  [1]  0x03022000  [2]  0x2091061f  [3]  0x045bfc02
  [4]  0x01022043  [5]  0x0057ea0b  [6]  0x08000000  [7]  0x08000000
  [8]  0x42000000  [9]  0xfea4feb8  [10] 0x42a4fea4  [11] 0xfea4feb8
  [12] 0x42a4fea4  [13] 0x00ffffb8  [14] 0x00000000  [15] 0x0c000000
  [16] 0x00010102  [17] 0x00070c00  [18] 0x0000012a  [19] 0x00010600
  [20] 0x06070c00  [21] 0x00000003  (zero-filled up to prev_md_words / 129 on 1st commit)
  ```
- *(CMv4.0 variant when input DM carries native `L254 {0x00, 0x02}`, `[VERIFIED-HW]` in `IMG_0705.jpg`: `dm_len = 89 [0x59]`, `dm_bytes[70] = 0x02`, trailing `00 00 00 02 fe 00 02` -> `size = 23` with `[0] = 0x00005900`, `[18] = 0x0000022a`, `[21] = 0x00000003`, `[22] = 0x0200fe02`.)*
