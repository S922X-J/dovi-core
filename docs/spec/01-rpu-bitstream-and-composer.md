# Part 1: RPU Bitstream, DM Extension Blocks, and Composer Hardware Model

**Provenance Key:** `[VERIFIED-HW]` live-verified on Ugoos AM6B+ (`S922X-J` / `G12B`) + LG OLED; `[OBSERVED-KO]` directly observed in `dovi.ko` (`5.15_2.6_dovi_patched_fix_fel.ko`, SHA-256 `f6c26659a2554476...`) disassembly, Amlogic GPL `amdv_hw.c`, and differential C11/Rust test suites; `[INFERRED]` clean-room reconstruction or silicon hypothesis.

---

## 1.1 NAL Framing, Emulation Prevention, and CRC-32 Envelope `[OBSERVED-KO]`

Dolby Vision Reference Processing Unit (RPU) metadata is carried per video frame inside HEVC `NAL_UNIT_UNSPEC62` (`nal_unit_type = 62`) or passed via demuxer/VDEC sideband buffers.

### Accepted Input Framing `[OBSERVED-KO]`

An RPU packet parser targeting both demuxed and raw VDEC buffers accepts four byte-prefix forms leading to the mandatory `0x19` `rpu_nal_prefix`:

| Framing Variant | Leading Bytes (Hex) | Prefix Length Stripped Before RBSP |
| --- | --- | --- |
| Annex-B 4-byte HEVC `UNSPEC62` | `00 00 00 01 7c 01 19` | 7 bytes (`0x19` consumed as `rpu_nal_prefix`) |
| Annex-B 3-byte HEVC `UNSPEC62` | `00 00 01 7c 01 19` | 6 bytes |
| Amlogic VDEC 5-byte sideband | `00 00 00 01 19` | 5 bytes |
| Bare `UNSPEC62` or bare RPU | `7c 01 19` or `19` | 3 bytes or 1 byte |

*(Note: `0x7c 0x01` is the 2-byte HEVC NAL header `(nal_unit_type=62 << 1) = 0x7c`, `nuh_layer_id=0, nuh_temporal_id_plus1=1 = 0x01`.)*

### H.265 Emulation Prevention Removal and RBSP Trailer `[OBSERVED-KO]`

1. **EPB Strip:** Over all bytes *after* `rpu_nal_prefix` (`0x19`), every `0x00 0x00 0x03` sequence is unescaped to `0x00 0x00` (`0x03` dropped and consecutive-zero counter reset to `0`).
2. **Trailing Zero Trim:** Trailing `0x00` padding bytes are stripped from the unescaped buffer (`wlen`). At least 5 bytes (`4B CRC-32 + 1B stop`) must remain.
3. **RBSP Stop Byte:** The final non-zero byte `work[wlen - 1]` **must** equal `0x80` (a single `1` stop bit followed by seven `0` alignment bits). Dropping `0x80` leaves `wlen - 1` bytes, which must still be `>= 5` (at least 1 payload byte + 4 CRC bytes).
4. **MPEG-2 CRC-32:** Let `payload_bytes = (wlen - 1) - 4`. Bytes `work[payload_bytes .. payload_bytes + 3]` store a big-endian 32-bit MPEG-2 CRC computed over `work[0 .. payload_bytes - 1]` (note that `0x19` is **excluded** from the CRC):
   - Polynomial: `0x04c11db7` (MSB-first, left-shifting)
   - Initial register: `~seed` (`0xffffffff` for `seed = 0`)
   - Final XOR: `0x00000000` (none)

### Bitstream Primitives `[OBSERVED-KO]`

Bits within `work[0 .. payload_bytes - 1]` are read MSB-first (`bit 7` down to `bit 0` of each byte):
- `u(n)`: `n`-bit unsigned integer (`1 <= n <= 32`).
- `ue(v)`: Unsigned Exp-Golomb code. Count `z` leading `0` bits up to the terminating `1` bit (`z <= 31`; `z > 31` or `z == 31` with non-zero suffix is rejected to prevent 32-bit shift overflow), read `suffix = u(z)`, return `((1 << z) - 1) + suffix`.
- `se(v)`: Signed Exp-Golomb code from `k = ue(v)`: `0` if `k == 0`, else `+((k + 1) >> 1)` when `k` is odd and `-((k + 1) >> 1)` when `k` is even.
- `align_byte()`: Advance `bit_pos` to the next multiple of 8 if `(bit_pos & 7) != 0`.

---

## 1.2 `rpu_data_header()` Grammar and Mapping History Cache `[OBSERVED-KO]`

Public ETSI GS CCM 001 V1.1.1 defines composing-metadata semantics and baseband DM tables, **not** `rpu_data_header()` bit syntax (which is cross-checked against US10701399B2 Annex A.1.3 and `dovi.ko` `rpu_decoder_process_buffer`).

### `rpu_data_header()` Bitstream Layout `[OBSERVED-KO]`

| Field | Coding | Condition / Constraint | Observed Semantics |
| --- | --- | --- | --- |
| `rpu_type` | `u(6)` | Must equal `2` | RPU syntax type (`!= 2` rejected) |
| `rpu_format` | `u(11)` | `(rpu_format & 0x700) == 0` for depth block | `0x000` (BDA Option-A) or `0x012` (`18`, Profile 5/7/8) |
| `vdr_rpu_profile` | `u(4)` | Always present | `0` (P5), `1` (P7/P8.x), `2` (P4/P8.x) |
| `vdr_rpu_level` | `u(4)` | Always present | Usually `0` |
| `vdr_seq_info_present_flag` | `u(1)` | Gates sequence group | `1` on key/frame-self-contained RPUs |
| `chroma_resampling_explicit_filter_flag` | `u(1)` | `if (vdr_seq_info_present_flag)` | Explicit chroma filter flag |
| `coefficient_data_type` | `u(2)` | `if (vdr_seq_info_present_flag)` | Must equal `0` (fixed-point); `1` (float) unsupported by HW ABI |
| `coefficient_log2_denom` | `ue(v)` | `if (seq_info && coef_type == 0)` | Fractional bit width `denom` (`0 .. 23`) |
| `vdr_rpu_normalized_idc` | `u(2)` | `if (vdr_seq_info_present_flag)` | Normalization indicator (commonly `1`) |
| `bl_video_full_range_flag` | `u(1)` | `if (vdr_seq_info_present_flag)` | `1` = full range (P5), `0` = SMPTE (P7/P8) |
| `bl_bit_depth_minus8` | `ue(v)` | `if (seq_info && (rpu_format & 0x700) == 0)` | `0..8` (`bl_bits = val + 8`, typically `10`) |
| `el_bit_depth_minus8` | `ue(v)` | `if (seq_info && (rpu_format & 0x700) == 0)` | `0..8` (`el_bits = val + 8`, typically `10`) |
| `vdr_bit_depth_minus8` | `ue(v)` | `if (seq_info && (rpu_format & 0x700) == 0)` | `0..8` (`vdr_bits = val + 8`, typically `12`) |
| `spatial_resampling_filter_flag` | `u(1)` | `if (seq_info && (rpu_format & 0x700) == 0)` | Spatial resampling flag |
| `reserved_zero_3bits` | `u(3)` | `if (seq_info && (rpu_format & 0x700) == 0)` | `0` (or DM compression extension bits) |
| `el_spatial_resampling_filter_flag` | `u(1)` | `if (seq_info && (rpu_format & 0x700) == 0)` | EL spatial filter flag (`1` on Profile 7) |
| `disable_residual_flag` | `u(1)` | `if (seq_info && (rpu_format & 0x700) == 0)` | `1` = BL-only (P5/P8), `0` = EL NLQ present (P7 FEL/MEL) |
| `vdr_dm_metadata_present_flag` | `u(1)` | Always present | Gates `vdr_dm_data_payload()` |
| `use_prev_vdr_rpu_flag` | `u(1)` | Always present | `1` = reuse cached mapping slot; `0` = parse new mapping |
| `prev_vdr_rpu_id` | `ue(v)` | `if (use_prev_vdr_rpu_flag)` | Cache slot index `0 .. 15` |

### 16-Slot Mapping History Cache `[OBSERVED-KO]`

The stateful parser maintains `16` mapping slots (`slot_mapping[0..15]`, `slot_valid[0..15]`):
- When `use_prev_vdr_rpu_flag == 0`, the newly parsed `rpu_data_mapping` + `rpu_data_nlq` record is stored at `slot_mapping[vdr_rpu_id]` if `vdr_rpu_id < 16`.
- When `use_prev_vdr_rpu_flag == 1`, `mapping` is restored directly from `slot_mapping[prev_vdr_rpu_id]` (returning `DOVI_RPU_ERR_NO_PREV` if `prev_vdr_rpu_id >= 16` or `!slot_valid[prev_vdr_rpu_id]`).
- On mode disable or stream seek/reset, all `slot_valid[]` entries **must** be cleared so stale curve state never leaks across streams.

---

## 1.3 `rpu_data_mapping()`, `rpu_data_nlq()`, and `detect_MEL` `[OBSERVED-KO]`

Parsed when `use_prev_vdr_rpu_flag == 0`, with `bl_bits = bl_bit_depth_minus8 + 8`, `el_bits = el_bit_depth_minus8 + 8`, and `coef_bits = coefficient_log2_denom`.

### Pivot and Mapping Curve Syntax `[OBSERVED-KO]`

1. **Header IDs:** `vdr_rpu_id = ue(v)`, `mapping_color_space = ue(v)`, `mapping_chroma_format_idc = ue(v)`.
2. **Differential Pivots (`cmp = 0..2` for Y, Cb/P, Cr/T):**
   - `num_pivots[cmp] = ue(v) + 2` (must be `2 .. 9`).
   - Accumulate `acc = 0`; for `p = 0 .. num_pivots[cmp] - 1`: `acc += u(bl_bits)`, `pred_pivot_value[cmp][p] = acc`.
3. **NLQ Header (only if `(rpu_format & 0x700) == 0 && !disable_residual_flag`):**
   - `nlq_method_idc = u(3)` (hardware supports `0` = linear deadzone).
   - Two `bl_bits` differential NLQ pivots: `p0 = u(bl_bits)`, `p1 = u(bl_bits)` -> `[p0, p0 + p1]`.
4. **Partition Grid:**
   - `num_x_partitions = ue(v) + 1`, `num_y_partitions = ue(v) + 1`.
   - If `num_x_partitions > 1 || num_y_partitions > 1`, read `overlapped_prediction_method = u(1)` and reject (`DOVI_RPU_ERR_RANGE`; Core 1A hardware supports single-partition `1x1` frames).
5. **Per-Piece Mapping Parameters (`cmp = 0..2`, `pi = 0 .. num_pivots[cmp] - 2`):**
   - `mapping_idc = ue(v)` (`mapping_idc[cmp]` recorded from `pi == 0`).
   - **Polynomial (`mapping_idc == 0`):**
     - `poly_order[cmp][pi] = ue(v) + 1` (must be `1` or `2`).
     - If `poly_order == 1`, read `linear_interp_flag = u(1)`.
     - Read `(poly_coef_int[cmp][pi][k] = se(v), poly_coef[cmp][pi][k] = u(coef_bits))` for `k = 0 .. poly_order` (or `k = 0..1` if `linear_interp_flag == 1`).
   - **Multivariate Multiple Regression / MMR (`mapping_idc == 1`, valid only for chroma `cmp in {1, 2}`):**
     - `mmr_order[cmp - 1] = u(2) + 1` (must be `1 .. 3`).
     - Read constant term `(mmr_coef_int[0] = se(v), mmr_coef[0] = u(coef_bits))`, followed by `mmr_order` groups of `7` cross-channel terms (`1 + 7 * mmr_order` coefficients total: `8`, `15`, or `22`).
6. **Enhancement-Layer NLQ Parameters (`if (!disable_residual_flag)`):**
   - For `cmp = 0..2`, read in **bitstream order**:
     1. `nlq_offset[cmp] = u(el_bits)`
     2. `vdr_in_max_int[cmp] = se(v)`, `vdr_in_max[cmp] = u(coef_bits)`
     3. If `nlq_method_idc == 0`:
        - `linear_deadzone_slope_int[cmp] = se(v)`, `linear_deadzone_slope[cmp] = u(coef_bits)`
        - `linear_deadzone_threshold_int[cmp] = se(v)`, `linear_deadzone_threshold[cmp] = u(coef_bits)`

### Minimal Enhancement Layer (`detect_MEL`) Rule `[OBSERVED-KO]`

Profile 7 streams encode `disable_residual_flag = 0` for both Full Enhancement Layer (FEL, carrying active 10/12-bit residual video) and Minimal Enhancement Layer (MEL, carrying a zero-residual EL). `dovi.ko` (`detect_MEL`) identifies MEL when **every** component `c in {0, 1, 2}` satisfies:

```text
nlq_offset[c] == 0
&& vdr_in_max_int[c] == 1 && vdr_in_max[c] == 0
&& linear_deadzone_slope_int[c] == 0 && linear_deadzone_slope[c] == 0
&& linear_deadzone_threshold_int[c] == 0 && linear_deadzone_threshold[c] == 0
```

When `detect_MEL` returns `true` (and `DOVI_RPU_OPT_DETECT_MEL` is enabled), `mel_detected` is set and `header.disable_residual_flag` is promoted to `true`, allowing single-decoder BL-only playback without opening a second HEVC instance or VD2 EL plane.

---

## 1.4 `vdr_dm_data_payload()`, Extension Blocks, and 71-Byte+TLV Serializer `[OBSERVED-KO]`

### Bitstream Fields of `vdr_dm_data_payload()` `[OBSERVED-KO]`

When `vdr_dm_metadata_present_flag == 1`, the fixed DM payload is read immediately (not byte-aligned at entry):

| Field | Coding | Fixed-Point / Units |
| --- | --- | --- |
| `affected_dm_metadata_id` | `ue(v)` | Low 4 bits serialized into `dm_bytes[0][7:4]` |
| `current_dm_metadata_id` | `ue(v)` | Low 4 bits serialized into `dm_bytes[0][3:0]` |
| `scene_refresh_flag` | `ue(v)` | Scene-cut flag (`0` or `1`) -> `dm_bytes[1]` |
| `ycc_to_rgb_coef[0..8]` | `9 * i(16)` | Signed Q13 `3x3` input CSC matrix |
| `ycc_to_rgb_offset[0..2]` | `3 * u(32)` | Unsigned Q28 pre-offsets (e.g. `16<<20`, `128<<20`) |
| `rgb_to_lms_coef[0..8]` | `9 * i(16)` | Signed Q14 `3x3` RGB-to-LMS (or `CT(0.02)` for P5) |
| `signal_eotf` | `u(16)` | `0xffff` = PQ (`ST 2084`); otherwise gamma code |
| `signal_eotf_param0..1` | `2 * u(16)` | EOTF parameters 0 and 1 (`0` for PQ) |
| `signal_eotf_param2` | `u(32)` | EOTF parameter 2 (`0` in RPU DM) |
| `signal_bit_depth` | `u(5)` | Source container bit depth (`10` or `12`) |
| `signal_color_space` | `u(2)` | `0` = YCbCr, `1` = RGB, `2` = IPT (`IPTPQc2` P5 / TV-LED tunnel) |
| `signal_chroma_format` | `u(2)` | `0` = 4:2:0, `1` = 4:2:2 (used on HDMI TV-LED RGB8 tunnel), `2` = 4:4:4 |
| `signal_full_range_flag` | `u(2)` | `0` = SMPTE narrow, `1` = Full, `2` = SDI |
| `source_min_pq` | `u(12)` | 12-bit PQ mastering minimum `[0..4095]` |
| `source_max_pq` | `u(12)` | 12-bit PQ mastering maximum `[0..4095]` |
| `source_diagonal` | `u(10)` | Mastering display diagonal in inches (default `42`) |

### CMv2.9 and CMv4.0 Extension Block Lists (`parse_ext_blocks`) `[OBSERVED-KO]`

Two subtle alignment rules govern DM extension blocks in `dovi.ko`:
1. **CMv2.9 list:** Read `num_ext_blocks = ue(v)` **before** byte-aligning; call `align_byte()` **only if `num_ext_blocks > 0`**.
2. **CMv4.0 list (L3/L8/L9/L11/L254):** Immediately after the CMv2.9 loop finishes—**without** prior byte alignment—if at least `8` bits remain before the CRC-32 and *any* remaining bit is `1`, invoke `parse_ext_blocks()` a second time (which reads `num_ext_blocks_v4 = ue(v)` and then byte-aligns if `> 0`) and append blocks into `dm->ext_blocks[]`.

For each block `i`, read `ext_len = ue(v)` (byte length) and `ext_level = u(8)`. Sub-byte fields are unpacked from `ext_len` bitstream bytes into big-endian byte-aligned payloads matching `dm_rpu_payload_2_byte_sequence` (`0x1db64`), and any remaining `ext_len * 8 - consumed_bits` bits in the block are skipped:

| Level | Version | Bitstream Payload (`ext_len`) | Expanded BE Payload (`blk.length`) | Field Semantics |
| ---: | --- | --- | --- | --- |
| `1` | CMv2.9 | `3 * u(12)` + 4b pad (`5 B`) | `6 B` (`3 * BE16`) | Scene `min_pq`, `max_pq`, `avg_pq` |
| `2` | CMv2.9 | `7 * u(12)` + 4b pad (`11 B`) | `14 B` (`7 * BE16`) | `target_max_pq`, `slope`, `offset`, `power`, `chroma_wt`, `sat_gain`, `ms_wt` |
| `3` | CMv4.0 | `3 * u(12)` + 4b pad (`5 B`) | `6 B` (`3 * BE16`) | Signed L1 PQ offsets (`val - 2048`) for `min`, `max`, `avg` |
| `4` | CMv2.9 | `2 * u(12)` (`3 B`) | `4 B` (`2 * BE16`) | Temporal stability `anchor_pq`, `anchor_power` |
| `5` | CMv2.9 | `4 * u(13)` + 4b pad (`7 B`) | `8 B` (`4 * BE16`) | Active area crop: `left`, `right`, `top`, `bottom` |
| `6` | CMv2.9 | `4 * u(16)` (`8 B`) | `8 B` (`4 * BE16`) | HDR10 `max_lum`, `min_lum` (`0.0001` nits), `MaxCLL`, `MaxFALL` |
| `8` | CMv4.0 | `u(8) + 6*u(12)` (`10 B`) + opt fields (`12/13/19/25 B`) | `13 / 15 / 17 / 23 / 29 B` | `target_display_index` (`u8`) + 6×`BE16` trims + optional mid-contrast/clip/hue vectors |
| `9` | CMv4.0 | `u(8)` (`1 B`) or `u(8) + 8*u(16)` (`17 B`) | `1 B` or `17 B` | `source_primary_index` + optional custom R/G/B/W primaries |
| `11` | CMv4.0 | `4 * u(8)` (`4 B`) | `4 B` | `content_type`, `intended_white_point`, `l11_byte2`, `l11_byte3` -> VSIF `PB10..13` |
| `254` | CMv4.0 | `2 * u(8)` (`2 B`) | `2 B` | `dm_mode`, `dm_version_index` (e.g. `{0x00, 0x02}`) |
| `255` | CMv2.9 | `6 * u(8)` (`6 B`) | `6 B` | `dm_run_mode`, `dm_run_version`, `debug0..3` -> VSIF `PB7..9` |

### 71-Byte Fixed Header + TLV Byte Sequence (`dovi_rpu_to_dm_bytes`) `[OBSERVED-KO]`

Core 3 (`md_reg3`) and VSEM transport consume the serialized big-endian DM byte sequence:

| Byte Offset | Size | Encoding | Field |
| --- | ---: | --- | --- |
| `0x00` (`0`) | `1` | `u8` | `((affected_dm_metadata_id & 0xf) << 4) \| (current_dm_metadata_id & 0xf)` |
| `0x01` (`1`) | `1` | `u8` | `scene_refresh_flag & 0xff` |
| `0x02..0x13` (`2..19`) | `18` | `9 * BE16` | `ycc_to_rgb_coef[0..8]` |
| `0x14..0x1f` (`20..31`) | `12` | `3 * BE32` | `ycc_to_rgb_offset[0..2]` |
| `0x20..0x31` (`32..49`) | `18` | `9 * BE16` | `rgb_to_lms_coef[0..8]` |
| `0x32..0x37` (`50..55`) | `6` | `3 * BE16` | `signal_eotf`, `signal_eotf_param0`, `signal_eotf_param1` |
| `0x38..0x3b` (`56..59`) | `4` | `BE32` | `signal_eotf_param2` |
| `0x3c..0x3f` (`60..63`) | `4` | `4 * u8` | `signal_bit_depth`, `signal_color_space`, `signal_chroma_format`, `signal_full_range_flag` |
| `0x40..0x45` (`64..69`) | `6` | `3 * BE16` | `source_min_pq`, `source_max_pq`, `source_diagonal` |
| `0x46` (`70`) | `1` | `u8` | `num_ext_blocks` (completes 71-byte fixed header) |
| `0x47 + ...` (`71+`) | `5 + L` | `BE32(L) + u8(level) + payload[L]` | Repeated `num_ext_blocks` times |

---

## 1.5 Composer ABI (`0x708`) and Core 1A Register Model (`comp_reg[173]`, `0x2b4`) `[OBSERVED-KO]`

> **Live Hardware Status (`[VERIFIED-HW]` BL & Dual-Layer FEL Visual Pass):** `dovi_rpu_to_comp_cfg` and `dovi_pack_composer_regs` are verified bit-exact against `dovi.ko` (`comp_rpu_2_main_cfg` at `0x2010c` and `commit_reg` at `0x2880..0x34d0`), `libdovi 3.4.0`, and CoreELEC Golden `tv-led{,-fel}.json`, and passed live visual verification on Ugoos AM6B+ (`v7.2.11`) + LG OLED across TV-LED CMv2.9 (`IMG_0704.jpg`), TV-LED CMv4.0 (`IMG_0705.jpg`), LLDV-YUV422 4K60, and dual-plane 4K BL + 1080p `VD2` Profile 7 FEL playback (`0x3301 = 0x70`/`0x78`, `0x33f3 = 0x01`/`0x37`, `0x1d93` `BIT(14) = 1`, `0x3216`/`0x3236` `[7:0] = 0x35`).

### Intermediate 1,800-Byte Composer Configuration (`struct dovi_rpu_ext_config_fixpt_main`) `[OBSERVED-KO]`

| Byte Offset | Type | Field | Critical ABI Contract |
| --- | --- | --- | --- |
| `0x000..0x00f` | `4 * u32` | `rpu_vdr/bl/el_bit_depth`, `coefficient_log2_denom` | Full bit depths (`8..16`), `denom <= 23` |
| `0x010..0x087` | `u32[3]`, `u32[3][9]` | `num_pivots`, `pivot_value` | Minimum 2 pivots enforced when `mapping_idc == 0` |
| `0x088..0x333` | `u32`/`s32` arrays | `mapping_idc[3]`, `poly_order[3][8]`, `poly_coef_int[3][8][3]`, `poly_coef[3][8][3]` | Split signed integer + unsigned `denom`-bit fraction |
| `0x334..0x49b` | `u32`/`s32` arrays | `mmr_order[2]`, `mmr_coef_int[2][22]`, `mmr_coef[2][22]` | Chroma U/V MMR coefficients |
| `0x49c..0x49f` | `4 * u8` | `nlq_method_idc`, `disable_residual_flag`, `el_spatial_resampling_filter_flag`, `bl_video_full_range_flag` | Single-byte flags at `0x49c` |
| `0x4a0..0x4f3` | `u32[3]`, `s32[3][3]`, `u32[3][3]` | `nlq_offset`, `nlq_coeff_int`, `nlq_coeff` | **Reordered vs bitstream:** `[c][0] = slope`, `[c][1] = vdr_in_max`, `[c][2] = threshold` |
| `0x4f4..0x707` | `u32`/`s32` | `spatial_resampling_*`, `spatial_filter_coeff[120]` | Total size = **`1,800` bytes (`0x708`)** |

### 8-Bit to 10-Bit BL/EL Hardware Promotion (`dovi_pack_composer_regs`) `[OBSERVED-KO]`

Core 1A composer datapaths operate on 10-bit inputs. Before packing registers on a local copy of `cfg`:
0. **Single-Layer EL Residual Suppression:** Whenever the hardware EL plane (`VD2`) is inactive (`!el_enabled`), the control path forces `cfg.disable_residual_flag = 1` before packing `comp_reg` so single-layer BL playback of a Profile 7 FEL RPU zeroes `el_nlq_offset_*` and `el_coefficient_*`.
1. **Pivot cap:** Hardware holds at most `9` Y pivots (`8` pieces) and `5` U/V pivots (`4` pieces).
2. **8-bit BL promotion (`rpu_bl_bit_depth == 8 -> 10`):** Every `pivot_value[c][p]` is shifted left by 2 (`<<= 2`), and the final pivot `pivot_value[c][np - 1]` is incremented by `+ 3` (mapping `255 -> 1023`).
3. **8-bit EL promotion (`rpu_el_bit_depth == 8 -> 10`):** For each component `c`, `nlq_offset[c] <<= 2`, and the signed fixed-point slope `raw = (nlq_coeff_int[c][0] << denom) | nlq_coeff[c][0]` undergoes a **signed arithmetic right shift by 2** (`raw >>= 2`) before re-splitting into `(int, frac)`.

### Core 1A Composer Hardware Register Map (`comp_reg[0..172]`, VCBUS `0x3332..0x33de`) `[OBSERVED-KO]`

Fixed-point helper encodings (`val = ((int64_t)int_part << denom) | frac_part`):
- `pack_fixed_30(int, frac, denom)`: `val & 0x3fffffff` (30-bit two's-complement polynomial coefficient).
- `pack_fixed_24(int, frac, denom)`: `val & 0x00ffffff` (24-bit two's-complement EL NLQ coefficient).
- `pack_fixed_40(int, frac, denom)`: `out[0] = val & 0xffffffff`, `out[1] = (val >> 32) & 0xff` (40-bit signed MMR coefficient across 2 `u32` words).

| Word Index | VCBUS Addr | Field | Bit Packing |
| --- | --- | --- | --- |
| `0` | `0x3332` | `composer_mode` | `0x00000000` |
| `1` | `0x3333` | `vdr_resolution` | `(width & 0x1fff) \| ((height & 0x1fff) << 13)` |
| `2` | `0x3334` | `bit_depth` | `(bl_depth & 0xf) \| ((el_depth & 0xf) << 4) \| ((vdr_depth & 0xf) << 8)` |
| `3` | `0x3335` | `coefficient_log2_denominator` | `denom` (`0 .. 23`) |
| `4` | `0x3336` | `bl_num_pivots_y` | `num_pivots[0]` (`2 .. 9`) |
| `5..9` | `0x3337..0x333b` | `bl_pivot[0..4]` | `bl_pivot[i] = (piv[2i] & 0x3ff) \| ((piv[2i+1] & 0x3ff) << 10)`; `bl_pivot[4] = piv[8] & 0x3ff` |
| `10` | `0x333c` | `bl_order` | `sum_{pi=0..7} ((poly_order[0][pi] & 3) << (2 * pi))` |
| `11..34` | `0x333d..0x3354` | `bl_coefficient_y[0..7][0..2]` | `24` words of `pack_fixed_30` |
| `35` | `0x3355` | `el_nlq_offset_y` | `nlq_offset[0]` (`0` when `disable_residual_flag == 1`) |
| `36..38` | `0x3356..0x3358` | `el_coefficient_y[0..2]` | `[0]=slope, [1]=vdr_in_max, [2]=threshold` via `pack_fixed_24` |
| `39..40` | `0x3359..0x335a` | `mapping_idc_u`, `bl_num_pivots_u` | `mapping_idc[1]`, `num_pivots[1]` (`2 .. 5`) |
| `41..43` | `0x335b..0x335d` | `bl_pivot_u[0..2]` | 10-bit pairs `(piv[0], piv[1])`, `(piv[2], piv[3])`, `piv[4]` |
| `44` | `0x335e` | `bl_order_u` | `sum_{pi=0..3} ((poly_order[1][pi] & 3) << (2 * pi))` |
| `45..56` | `0x335f..0x336a` | `bl_coefficient_u[0..3][0..2]` | `12` words of `pack_fixed_30` |
| `57..100` | `0x336b..0x3396` | `mmr_coefficient_u[0..21][0..1]` | `44` words (`22 * 2`) of `pack_fixed_40` |
| `101..105` | `0x3397..0x339b` | `mmr_order_u`, `el_nlq_offset_u`, `el_coefficient_u[0..2]` | `mmr_order[0]`, `nlq_offset[1]`, `3 * pack_fixed_24` |
| `106..172` | `0x339c..0x33de` | V-channel block (`*_v`) | Identical layout to words `39..105` for `cmp = 2` (`173` words = `692` bytes) |

---

## 1.6 Concrete RPU and Composer Test Vectors `[OBSERVED-KO]`

### Vector 1A: Emulation Prevention, Exp-Golomb, and MPEG-2 CRC-32 `[OBSERVED-KO]`

- **MPEG-2 CRC-32:**
  - `dovi_rpu_crc32("", 0, 0)` -> `0xffffffff`
  - `dovi_rpu_crc32("123456789", 9, 0)` -> `0x0376e6e7`
- **EPB Removal:**
  - Input (`8 B`): `00 00 03 00 00 03 01 aa`
  - Output (`6 B`): `00 00 00 00 01 aa`
- **Exp-Golomb `ue(v)`:**
  - Bytes `a6 40` (`0b1_010_011_00100_0000`) decode sequentially to `0, 1, 2, 3`.

### Vector 1B: Retained 140-Byte Profile 7 FEL Frame (`3840x2160`) `[OBSERVED-KO]`

Verified field-for-field against `libdovi 3.4.0` and `dovi.ko` (`tests/test_clean_dovi.py`):
- **Packet & CRC:** `140` bytes (`rpu_nal_prefix = 0x19`), stored & computed MPEG-2 CRC-32 = `0xfa8325a0`, `mel_detected = false`.
- **Parsed Header:** `rpu_type = 2`, `rpu_format = 18` (`0x012`), `vdr_rpu_profile = 1`, `vdr_rpu_level = 0`, `coefficient_log2_denom = 22`, `bl/el/vdr` depths = `10 / 10 / 12`, `el_spatial_resampling_filter_flag = 1`, `disable_residual_flag = 0`.
- **Parsed Mapping & FEL NLQ (`c = 0..2`):**
  - Identity 2-pivot BL polynomial: `num_pivots = 2`, `pivots = [0, 1023]`, `poly_order = 1`, `c0 = (0, 0)`, `c1 = (1, 0)`.
  - FEL NLQ (`nlq_method_idc = 0`): `nlq_offset = 512` (`0x200`), `linear_deadzone_slope = (0, 8192)` (`0x002000`), `vdr_in_max = (1, 0)` -> packed 24-bit `(1 << 22) = 4194304` (`0x400000`), `linear_deadzone_threshold = (0, 4096)` (`0x001000`).
- **Packed `comp_reg` Key Words (`3840x2160`):**
  - `comp_reg.composer_mode` (`0x3332`) = `0x00000000`
  - `comp_reg.vdr_resolution` (`0x3333`) = `3840 | (2160 << 13)` = `0x010e0f00`
  - `comp_reg.bit_depth` (`0x3334`) = `10 | (10 << 4) | (12 << 8)` = `0x00000caa`
  - `comp_reg.coefficient_log2_denominator` (`0x3335`) = `0x00000016` (`22`)
  - `comp_reg.bl_num_pivots_y` (`0x3336`) = `0x00000002`
  - `comp_reg.bl_pivot[0]` (`0x3337`) = `0 | (1023 << 10)` = `0x000ffc00`
  - `comp_reg.bl_order` (`0x333c`) = `0x00000001`
  - `comp_reg.bl_coefficient_y[0][0..2]` (`0x333d..0x333f`) = `0x00000000, 0x00400000, 0x00000000`
  - `comp_reg.el_nlq_offset_y` (`0x3355`) = `0x00000200` (`512`)
  - `comp_reg.el_coefficient_y[0..2]` (`0x3356..0x3358`) = `0x00002000, 0x00400000, 0x00001000`
