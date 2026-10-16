# Control settings access and output bounds

Bead: `dovi-ko-reverse-eng-c54.7`. Checked: 2026-10-16 UTC.

Follow-up [producer invariants and failure closure](control-producer-invariants.md)
(`c54.18`) narrows U1–U5 below: configured clear-size containment, initialized
level-2 width14, selected-entry progress, partial publication and source-rewrite
packing. Remaining supported-path and transitive proof gates are preserved there.

## Result

**Declared settings fields and direct output spans are mapped; total ABI and
end-to-end memory safety are not proved.** The conditional source layout remains
`0x4f58` bytes, with three `0x68`-byte inputs. Fixed composer/DM/LUT copies fit
those declared output members. Reserved words 0–4 are real L11 override inputs;
`output_vsif.bt2020_container` is not written by the output helper.

The previous 28/31-byte packet bound is valid locally, but insufficient:

- Metadata generation can fail after writes; callers still consume its buffers.
- One raw-core3 helper interprets `-1` as an unsigned length and can read beyond
  its caller's 509-byte local buffer.
- Extension-copy limits use a signed minimum, then sign-extend into `size_t`.
  Negative lengths defeat the nominal field limits.
- Header guards admit offsets 505–507 in a 509-byte buffer, and do not bound
  payloads or join traversal to the returned length.
- Reset clears selected shared state, not the caller's settings. Final callback
  status does not aggregate serializer failures or certify fresh outputs.

These are **static conditional hazards**, not observed failures, exploitability,
or proof that supported rc1 inputs produce malformed internal state. The valid-input
vendor-correctness premise remains separate from an arbitrary-input safety proof.
[Port-planning NO-GO](mainline-integration-feasibility.md) remains.

## Scope, pins and evidence

Recovery used only `bd show dovi-ko-reverse-eng-c54.6`,
`bd show dovi-ko-reverse-eng-c54.7` and their referenced evidence. No prior
transcript or other Bead history was read. Existing local binary bytes were read,
never executed. No downloads, compiler/build/install, module load, mount, device,
shim, deployment or push. Only this authored report and documentation pointers
change; product interfaces, callers, tests, fixtures, config, exports and
packages remain unchanged. Pictures/VDIN remain deferred.

Pins remain Linux `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`, rc1
`75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af`, common_drivers
`4dbe1c27ae176fde4c1cbef7506618fd7f62b976`. Build/on-disk/loaded identities remain
separate under [rc1 build provenance](rc1-build-provenance.md).

| Key | Exact evidence |
| --- | --- |
| B | `artifacts/8wj/module/5.15_2.6_dovi_patched_fix_fel.ko`; 471896 bytes; SHA-256 `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7` |
| A | `artifacts/dovi-ko-reverse-eng-c54.2/oracle/module-disassembly.txt`, LLVM disassembly with relocations |
| R | `artifacts/8wj/evidence/elf-inventory/readelf.txt`, sections and symbol extents |
| S | [Pinned amdv.c](https://raw.githubusercontent.com/CoreELEC/common_drivers/4dbe1c27ae176fde4c1cbef7506618fd7f62b976/drivers/media/enhancement/amdolby_vision/amdv.c), retained at `artifacts/dovi-ko-reverse-eng-c54.1/oracle/rc1-c-drivers__media__enhancement__amdolby_vision__amdv.c.body` |
| H | [Pinned amdv.h](https://raw.githubusercontent.com/CoreELEC/common_drivers/4dbe1c27ae176fde4c1cbef7506618fd7f62b976/drivers/media/enhancement/amdolby_vision/amdv.h), same retained prefix ending `amdv.h.body` |
| D | [Pinned dolby_vision.h](https://raw.githubusercontent.com/CoreELEC/common_drivers/4dbe1c27ae176fde4c1cbef7506618fd7f62b976/include/linux/amlogic/media/amdolbyvision/dolby_vision.h), retained at `artifacts/dovi-ko-reverse-eng-c54.2/oracle/C-include__linux__amlogic__media__amdolbyvision__dolby_vision.h.body` |

Private evidence root **O** is `artifacts/dovi-ko-reverse-eng-c54.7/oracle/`.
`check_control.py` / `control-checks.json` preserve fresh hashes, selected original
provenance records and arithmetic. Original URL/time/hash records remain in
`c54.1/oracle/source-inventory.json` and `c54.2/oracle/acquisitions.json`.
REA tools/CLI were unavailable; these are ordinary static-tool observations,
not REA Evidence IDs. No installation or registration repair was attempted.

Instruction coordinates below are ELF **`.text` offsets**, file base `0x28000`.
`multi_control_path` occupies `[0x3af0,0x51fc)`; `0x51fc` starts another function.
Named callees: `init_cp` `[0x29c,0x4b4)`, `init_cp_mmg` `[0x4bc,0x540)`,
`update_src_param` `[0xb2c,0xc18)`, `get_dolby_control_data` `[0xec8,0x1170)`,
`commit_reg` `[0x1170,0x3790)`, `cb_content_info` `[0x3a48,0x3af0)`,
`GetMdsOutput` `[0x7470,0x7530)`. Bounded extensions are named below.

## Layout assumptions and ledger notation

This is explicit declaration arithmetic, **not compiler `sizeof`/`offsetof`**:
LP64 pointers size/alignment 8; int/enum/u32 4; u16 2; bool/u8 1; ordinary
structure layout. Missing register types are supplied by D, not invented or
borrowed from legacy `dovi_setting_s`. Instruction addresses, offset/capacity
columns, masks, cp/bss/internal offsets and raw-register spans are hexadecimal.
Byte counts, array indices, TLV lengths/cursors, VSVDB byte positions and
HDR-infoframe byte positions are decimal. HDR-pointee offsets are hexadecimal;
its readable extent is 28 bytes.

`P` = settings base; `I(i)=P+0x60+i*0x68`; `E=P+0x4ce0`.
R8/R16/R32/R64 and W8/W16/W32/W64 describe actual access width. `A` means address
formation/handoff. `N` means **no direct access observed in the selected settings
path**, not global proof of non-use. Half-open spans exclude their end.

### C01: every header/policy field

Source H:523–550. Unless marked otherwise, fields are 4 bytes; no direct writes
to these inputs were observed.

| Field | P offset | Access / instruction anchors / admission limits |
| --- | --- | --- |
| num_input | `0000` | R32 `3b80,3e44,452c,4554`; zero selects reset, positive signed loop gates |
| num_video | `0004` | R32 `3b94`; stride product `3f70–3f80`; graphics count is 32-bit `num_input-num_video` |
| pri_input | `0008` | R32 `3c34/3d08`; writeback creates **P+8** alias. Effective primary becomes 0 outside two-video branch; raw field reread `4b30–4b40`, unsigned >2 traps |
| enable_multi_core1 | `000c` | R32 `3bfc`; combines with validity of inputs 0/1, not just num_video |
| enable_debug | `0010` | R32 `3b9c`; saved global. Bits 0/1/2 logging, 3 suppresses HDR override, 4 enables HDR primary conversion; not validation |
| set_priority | `0014` | R32 `3d38`, copied into internal state; no enum-range check here |
| dovi2hdr10_nomapping | `0018` | R32 `3d40`; nonzero clears cp+144c (`3ddc–3de4`); zero does not visibly restore it on initialized context |
| use_ll_flag / ll_rgb_desired | `001c/0020` | Paired R32 `43e4`, internal target stores `43fc–4400` |
| vout_width / vout_height | `0024/0028` | R32 `43e8/4408`; if either zero, both default 1920×1080 (`4410–4418`); no upper bound |
| vsvdb_tbl[32] | `002c`, 32 bytes | A `43a0–43b0,488c` only for dst_format=0; bounded callee reads below |
| vsvdb_len / vsvdb_changed / mode_changed | `004c/0050/0054` | N; no source length accompanies VSVDB pointer |
| dst_format | `0058` | R32 `439c`; 0 DOVI, 1 HDR output branches; default-target setup for 1/2/8 via mask106 (`43ac–43d4`), not general rejection |
| padding | `005c–0060` | N |
| set_graphic_min_lum / set_graphic_max_lum | `0198/019c` | R32 `42f4/4300`, signed-extended max read `4340`; both signed-positive gates, fixed-point conversion `430c–4350` |
| set_target_min_lum / set_target_max_lum | `01a0/01a4` | N |

**VSVDB:** `commit_reg:1234–15b8,18bc–1924` validates bytes 1–4 against
`01 46 d0 00`, byte0 high bits against `e0`, then branches on byte5 version.
Version0 reads through byte20; version2 through byte11; version1 uses byte0's
low-five-bit length, accepts 14 (reads through byte14) or 11 (through byte11).
Unsupported header/version/length returns -8. All those direct byte accesses fit
the 32-byte source array; advertised length and initialized-byte validity remain
separate. H's `vsvdb_len` is not that admission check. There are no table writes
in this slice.

### C02: every private input field

H:455–483; three slots, stride **0x68**, observed at `3f70,3f98,442c,456c`.
Internal packed source records instead use stride **0xa0**. No writes to input
members themselves were observed.

| Member | I-relative offset / source width | Actual use |
| --- | --- | --- |
| valid | `00/4` | R32 `3c04,3c0c,3ce4,3fb0,4280,4570`; nonzero valid |
| src_format | `04/4` | R32 `3e68,3ec8,3f18,3fc0,4064,42a4,45b4,4b44`; no universal enum check |
| el_flag / el_halfsize_flag | `08/1,09/1` | N; source assignment is not proof of module consumption |
| video_width / video_height | `0c/4,10/4` | R32 `41f0–4204`; both nonzero or video default1920×1080. Graphics R32 `42e4/42ec`, no same fallback |
| set_bit_depth / set_chroma_format | `14/4,18/4` | R32 `4000/4008,42c4/42cc`; internal +58/+5c |
| set_yuv_range / color_format | `1c/4,20/4` | R32 `4010/4020,42d4/4358`; internal +74/+60 |
| in_comp / in_comp_size | `28/8,30/4` | R64/R32 pairs `3e78–3e7c,3ed8–3edc,3f28–3f2c`; positive count and pointer gate, fixed1800-byte copy later |
| in_md / in_md_size | `38/8,40/4` | R64/R32 `3e80–3e98,3ee0–3ee8,3f30–3f38`; positive count and pointer gate, metadata/TLV copies later |
| vsem_if / vsem_if_size | `48/8,50/4` | R64 `4810`, conditional R32 `481c`; pointer retained in internal +50 when non-NULL/count>0. Count not forwarded alongside it |
| input_mode | `54/4` | R32 `4018,4290,42dc,45d8`; graphics setup requires2, composer copy requires0 |
| use_primaries_for_dv | `58/4` | R32 `41e8` → internal +10; not the debug-bit4 HDR-primary gate |
| p_hdr10_param | `60/8` | R64 `4078,40f8–4184,41b4,4210,4244,4b64`; no NULL guard before HDR pointee reads |
| padding | `0a–0c,24–28,34–38,44–48,5c–60` | N |

Slot0's format comparison ends in NOP (`3e74`); slots1/2 require format0 or3
for composer/metadata staging. Staging precedes validity filtering. The later
all-input format branch also ends in NOP (`45c0`). Do not reconstruct absent
checks from source expectations. Video default/update selects 1/2/4/8 via
mask116. `update_src_param:b54–be8` acts only for range1; it calls
`GetYuvRgbOffFxp` before rejecting unsupported formats, accepts 1/2/4/8/9, and
writes internal +78..+89 and +98..+99 using mixed W32/W16. Its caller at4040
does not inspect its return. Numeric helper correctness remains transitive.

**HDR pointee, H:305–318:** min/max mastering luminance are R32 at offsets0/4
(`4188,41b8`; output `4bbc–4bec`); r/g/b/w x/y are R16 at8,a,c,e,10,12,14,16
(`407c–40b4`, conversion `40d4–4180`). Output reads r_x/r_y together as R32
(`4b68`), others as R16 (`4b6c–4ba0`). CLL/FALL at18/1a are each read as two
bytes (`4bf4–4c0c`). Highest direct byte read is1b: **28 readable bytes** required.
S:11063 supplies `&dv_inst[id].hdr10_param`; valid instance/lifetime remains
necessary. No pointee writes were observed.

### Input copies, counts and preconditions

- No clean front-door proof of `0<=num_video<=2`, `0<=num_input<=3` or their
  relationship. Video displacement138 and all-input index3 trap
  (`3fa4–3fa8,4564–4568`); they do not return a clean validation error.
  Count disagreements at4264,4390,4858 log and continue through51a4,51bc,4a74.
- Composer copies **0x708=1800 bytes** from `in_comp+consumed` (`45e0–4634`).
  Positive size is not remaining-size validation. Destination is
  `src_comp_metadata + original_slot*1800`, not packed valid-slot index.
  R:3719 gives actual extent3600: slot2 copy would exceed it. S:10737–10750
  gives ordinary graphics slot2 input_mode2 and NULL composer, excluding that
  local path for that initialized configuration, not all possible consumers.
- Metadata uses `dm_metadata_buf + original_slot*4096`, actual extent8192
  (R:3720). Initial header copies up to71 bytes (`4668–46d4`), then reads count
  at70. Slot2 header writes precede the global scratch-index trap at46e0–46e4.
  H has three input slots, but that does not create a third scratch slot.
- Input TLVs at470c–47dc copy a five-byte header when signed remaining>=5;
  subsequent source/destination checks are not a complete record containment
  proof. High length byte is sign-extended (`47a0–47b0`), compared signed with
  remaining, then passed as x2 to memcpy (`47c4–47c8`). Nonnegative length,
  source payload containment, per-slot destination extent and progress must be
  proved before copying. Tests below model unsafe arithmetic without copying.
- Source S:11043–11062 supplies parser buffers/counts, zeroes count for a NULL
  pointer and for non-DOVI source. That does not prove count covers every1800-byte
  chunk or full nested metadata traversal.
- VSEM: `commit_reg:20fc` calls `vsem_unpack:9cc–ae8` without the caller's size.
  It checks input byte1 high bit; then reads packed length at8 and fixed data
  through byte30, examines continuation byte32, copies 28-byte chunks with
  31-byte source stride, and uses `u32(length-progress)` for final memcpy at a74.
  Too-small embedded length can underflow; logging at ac8/ad0 is not rollback.
  CRC scanning at a78–aac also depends on `length-6`. Actual packet bytes,
  chunk termination and destination extent must be proved independently of
  `vsem_if_size>0`; this is not a VSEM safety pass.

## Initialization, reserved words and reset

`init_cp_mmg` calls `InitMmg:1357c–13598`, whose constants resolve the clear size:

```text
0x2cd0 + zero_extend32(0x1f938 + n * (0x2bc + 0x1608))
```

For n=4 this equals166168, actual `cp` symbol size (R:4450); for n=5 it is172508.
`multi_control_path:3d8c–3d98` uses that length in memset **before** `init_cp`
rejects signed n>4 (`2c4–2cc`). Negative counts are not rejected by that comparison.
The effective n depends on validity/count arithmetic, not just `num_input`.
This is a local ordering/capacity obligation, not proof normal source supplies5.

`init_cp` stores a borrowed caller-stack pointer at cp+d18 (`2e8`, caller
`3da0`), initializes fixed subcontext pointers (`308–398`) and calls InitDmCfg,
InitDmKs, InitDm, InitMdsExt and InitTmCtrl. Some failures return -1 after mutation.
Its internal pointer layout, whole transitive initialization and retained-stack
pointer lifetime are not validated by the clear-size equality.

H:575–578 declares 128 reserved u32s. Their resolved accesses are:

| Field | P offset | Access / meaning |
| --- | --- | --- |
| reserved[0] | `4d54` | R32 `3d50`; nonzero enables setter at `3df4–3e20` |
| reserved[1..4] | `4d58,4d5c,4d60,4d64` | R32 `3d58,3d60,3d68,3d70`; narrowed to four bytes, content type / white point / byte2 / byte3 |
| reserved[5..127] | `[4d68,4f54)` | N; no direct read/write/handoff into this range observed |
| tail padding | `[4f54,4f58)` | N |

`set_L11_hdmi_tx:aec–b18` receives constant mode2, not reserved[0], and writes
cp+7c/80/84/8c/90/94. Zero reserved[0] skips the setter; no matching disable call
appears here. S:11094–11106 sets `{1,2,8,0,0}` for ALLM, otherwise zeros. That
source intent alone does not prove stale internal override state is cleared.

`cb_content_info:3a88–3a94` narrows its four arguments into global bytes at
.bss+c/10/14/18. DOVI output copies these into `content_info` at P+4d50..4d53
with W8 (`4efc,4f08,4f14,4f1c`); callback does not receive P.
`commit_reg:3624–36a8` can find first type11 through another unbounded TLV walk
(count at70, records at71), read four payload bytes and call the callback.
Other paths clear callback state conditionally (`3554–359c`), not on every call.
This source-side TLV walk also needs full framing and minimum-four-byte payload
invariants; output-helper traversal instead uses the **last** type11 match.
A separate `commit_reg:2668–26c8` walk selects the last type255 and reads its
first three payload bytes into auxiliary state, also without endpoint or minimum
payload validation. The six-byte source level255 definition does not supply
those missing checks.

| Entry/state | Observed effect |
| --- | --- |
| P=NULL | Returns0 (`3c48`), no reset |
| P non-NULL, num_input=0 | Clears reg1 1936, reg2 344, reg3 1024, LUT20480; initialized flag and four callback bytes (`3c58–3ccc`); returns0; no settings-output clear, parser reset or callback unregister |
| Normal nonzero entry | Clears src_param640, composer3600, metadata8192, cli_param7468 (`3bbc,3bd0,3be4,3bf8`), not every output/global |
| Init failure | Logs and returns-1 (`51dc–51ec`), no rollback |
| Core1 clear at5138–5144 | Present bytes, but no incoming direct branch found in selected function; patched CPU branches go to5148. Not an operative reset/failure guarantee |

## C03: output pointer and fixed-span ledger

`commit_reg` receives internal scratch, **not settings output addresses**:
x0=cp, x1=stack control header, x2=src_param, x3=stack target,
x4=optional VSVDB, x5=reg1, x6=reg2, x7=reg3; ninth argument=dst_dm_lut
(`4878–48b4`, callee `26f4`). It retains the target stack pointer internally
(`1228`); asynchronous use/lifetime is not established.

Actual ELF scratch extents (R:3722–3725): reg1=2×3c8=1936;
reg2=2×ac=344; reg3=400=1024; dst_dm_lut=4×1400=20480.
The following copy-out bounds assume live, nonconflicting storage and successful
arrival at each branch, **not success of commit_reg**. Its return is saved at48b8
without gating the copies.

| Settings member | P base / source capacity | Actual transfer / guard |
| --- | --- | --- |
| core1[0].comp_reg | `1a8 / 2b4` | memcpy692 from reg1+c8 (`48f4–4940`) |
| core1[0].dm_reg | `45c / 6c` | Fixed paired/single R64/W64 and final R32/W32 (`4900–493c`), reg1+18 |
| core1[0].dm_lut | `4c8 / 1400` | memcpy5120 from LUT slot0 (`4a44–4a50,4ab4–4ac0`); one- or two-video branch only |
| core1[1].comp_reg | `18c8 / 2b4` | memcpy692 from reg1+490 (`494c–49a4`); two-video branch only |
| core1[1].dm_reg | `1b7c / 6c` | Fixed R64/W64 and R32/W32 (`4964–49a0`), reg1+3e0; same guard |
| core1[1].dm_lut | `1be8 / 1400` | memcpy5120 from LUT slot1 (`4a54–4a64`); same guard |
| dm_reg2 | `2fe8 / 60` | Six paired64 transfers from reg2+18 (`49b4–49ec`), even if producer absent |
| dm_reg3 | `3048 / 68` | Fixed64 transfers from reg3+18 (`49e8–4a2c`); not raw metadata/flags |
| dm_lut2 | `30b0 / 1400` | memcpy5120 at4ae4; source slot2/1/0 for two/one/no-video branches |
| md_reg3.raw_metadata[512] | `44b0 / 800` | W32 header and byte-to-word packing `4cbc–4d64`; variable result described below |
| md_reg3.size | `4cb0 / 4` | W32 at4cb0; **word count**, not bytes |
| hdr_info | `4cb4 / 1d` | HDR-only; paired W64 at +0x0..0xf, W64 +0x10..0x17, overlapping W64 +0x15..0x1c (`4c18–4c34`), exactly 29 bytes |
| diagnostic_enable / diagnostic_mux_select / dovi_ll_enable | `4cd4/4cd8/4cdc`, 4 each | DOVI-only W32 `48d4/48dc/48e4` from cp+1454/1458/1cc8 |
| ext_md | `4ce0 / 34` | DOVI-only mask W32, variable member copies below; not whole-object clear |
| output_vsif | `4d14 / 28` | DOVI-only helper writes bytes[0,35); padding35 and last int36..39 untouched |
| output_ctrl_data | `4d40 / 8` | R64 `4c74`; pointer retained by caller, no pointer replacement |
| output_ctrl_data_len / ctrl_data_type | `4d48/4d4c`, 4 each | W32 helper result `4c88`; type W32 `efc` |
| content_info | `4d50 / 4` | Four W8 from callback globals; DOVI-only |

Two-video means multi-core enabled **and both first inputs valid** (`3c08–3c44`),
not `num_video==2`. Fields outside their write branch remain unchanged. Padding
between hdr_info/diagnostics, VSIF/pointer and structure tail has no direct
settings access observed.

### Nested register fields: exhaustive declaration-to-copy rule

D:70–144 and H:211–271 define sequential u32 members. **Every word** of each
composer/DM/LUT object is included in the fixed copies above; this maps access
and width, not physical register meaning or numeric algorithm equivalence.

Composer member offsets below are relative to comp_reg, all elements u32;
multidimensional arrays are row-major (inner element stride4).

| Members in declaration order | Relative start; bytes |
| --- | --- |
| composer_mode, vdr_resolution, bit_depth, coefficient_log2_denominator, bl_num_pivots_y | `0,4,8,c,10`; 4 each |
| bl_pivot[5], bl_order, bl_coefficient_y[8][3] | `14/14,28/4,2c/60` |
| el_nlq_offset_y, el_coefficient_y[3], mapping_idc_u, bl_num_pivots_u | `8c/4,90/c,9c/4,a0/4` |
| bl_pivot_u[3], bl_order_u, bl_coefficient_u[4][3], mmr_coefficient_u[22][2] | `a4/c,b0/4,b4/30,e4/b0` |
| mmr_order_u, el_nlq_offset_u, el_coefficient_u[3], mapping_idc_v, bl_num_pivots_v | `194/4,198/4,19c/c,1a8/4,1ac/4` |
| bl_pivot_v[3], bl_order_v, bl_coefficient_v[4][3], mmr_coefficient_v[22][2] | `1b0/c,1bc/4,1c0/30,1f0/b0` |
| mmr_order_v, el_nlq_off_v, el_coefficient_v[3] | `2a0/4,2a4/4,2a8/c` |

For each list below, zero-based position j means member byte offset `4*j`.
Numbered coefficient ranges expand in increasing order, no omitted members:

- **DM1, 27 words:** s_range, s_range_inverse, frame_fmt1, frame_fmt2,
  frame_pixel_def, y2rgb_coeff1..5, y2rgb_off1..3, eotf, a2b_coeff1..5,
  c2d_coeff1..5, c2d_off, active_left_top, active_bottom_right.
- **DM2, 24 words:** s_range, s_range_inverse, y2rgb_coeff1..5, y2rgb_off1..3,
  frame_fmt, eotf, a2b_coeff1..5, c2d_coeff1..5, c2d_off, vdr_res.
- **DM3, 26 words:** d2c_coeff1..5, b2a_coeff1..5, eotf_param1..2, ipt_scale,
  ipt_off1..3, output_range1..2, rgb2yuv_coeff_reg1..5, rgb2yuv_off0..2.
- **Each LUT, 1280 words:** tm_lut_i[256], tm_lut_s[256], sm_lut_i[256],
  sm_lut_s[256], g_2_l[256], bases0/400/800/c00/1000, element stride4.
- **Metadata:** raw_metadata[j] at4*j for j=0..511; size at800. Only returned
  prefix is written; array capacity does not mean all512 words are refreshed.

`commit_reg` produces composer raw span[c8,37c) via fixed W32/paired W32,
including bounded 8×3 and22×2 loops (`2880–2e7c`); DM1 raw[18,84)
(`2f60–3094,31c8`), DM2[18,78) (`30a8–31c8`). LUT loops at31cc–3288 emit
5×256 u32 per slot, first four combining u16 source values and fifth readingu32.
`dmKs2dmreg_core3:3790–395c` produces DM3 raw[18,80), control word+4,
metadata header+90, 843 bytes[94,3df), flags[3e0,3e4): locally within1024 bytes.
Its source read bound is **not** closed by that destination bound.

Producer cardinality remains conditional: input-index traps through3 at2744,
2f60,30a8 do not directly enforce independent video/graphics output counters<2.
Four LUT slots fit four internal inputs; reg1/reg2 each fit only two records.
Source's ordinary two-video/one-graphics setup is evidence, not a universal
invariant for every accepted call or transitive state producer.

## C04–C05: HDR, VSIF, packet and metadata output

### HDR and VSIF members

H:273–303 defines29 consecutive HDR u8 fields: type/version/length at0/1/2,
data_byte1/2 at3/4; primaries x/y for indices0/1/2 at5..16; white x/y at17..20;
max/min mastering luminance at21..24; CLL/FALL at25..28. Each two-byte value is
LSB then MSB. `get_info_frame:55c–7ac` writes exactly[0,29), but its optional
metadata source walks count-at70/TLVs-at71 and reads selected type6 payload
through+7 (`6b4–740`) without total-length or payload-minimum checks.
HDR-source override `4b5c–4c10` uses the 28-byte HDR pointee described above.

H:498–515 VSIF layout, offsets relative to output_vsif:

| Members | Offset / width | Helper effect |
| --- | --- | --- |
| lowlatency | `0/4` | W32 cp+143c (`f00–f0c`) |
| backlight_ctrl_md_present / src_dm_version | `4/4,8/4` | One unaligned W64 zero atf04 |
| eff_tmax_pq | `c/4` | W32 zero atf08 |
| dobly_vision_signal | `10/4` | W32 `f1c/f44`, selected from internal source format |
| auxi_md_present / l11_md_present | `14/4,18/4` | W32 `f4c,fdc/1010` |
| auxi_runmode / auxi_runversion / auxi_debug0 | `1c/1,1d/1,1e/1` | W8 or W16 zero `f54–f70` |
| content_type / intended_white_point / l11_byte2 / l11_byte3 | `1f/1,20/1,21/1,22/1` | W8 `fe4–1000` or unaligned W32 zero1014 |
| padding / bt2020_container | `23/1,24/4` | N in this output helper |

`parse_vsif_from_PB4:3980–3a44` does write +24 of an **internal** VSIF object.
That is not evidence output_vsif+24 is written: the output helper uses a different
pointer. Type/VSIF pointers are dereferenced without NULL checks; packet pointer
is tested only after those mutations and metadata generation/traversal.

### Packet allocation, stores and ownership

H:441 defines OUTPUT_CONTROL_DATA_SIZE=4096; S:14925–14932 allocates it and
checks allocation failure. `get_dolby_control_data` takes no capacity argument.
For live, non-NULL storage, explicit stores/checksum reads fit exactly:

- 31 bytes when cp+147c is2, or is1 with cp+1478 equal12 (`1024–1118`).
- 28 bytes otherwise (`111c–1134`).
- Checksum reads that exact span and writes offset3 (`1138–1158`).

NULL packet pointer returns-1 after other mutations (`1004–1018`). Caller stores
it into u32 length as `0xffffffff` (`4c88`). Type is written earlier as
`(cp[1484]==3)` (`efc`), corresponding to H's VSIF0/VSEM1 enum, but actual
encoding branch above is separate. No successful-output guarantee follows from
the enum alone.

The module neither allocates nor frees the packet pointer here. S:15251–15253
frees it after the parser mutex unlock at15250. These slices do not prove control
calls are drained. Source settings and instance buffers are borrowed; persistent
internal copies/pointers and shared globals require serialization and lifetime
proof under `c54.9`, not inferred ownership transfer.

### GetMdsOutput and serializer obligations

There are **three calls**, not one capacity:

| Call | Destination / requested cap / result use |
| --- | --- |
| commit_reg:350c | Stack buffer SP+70, zeroed509 bytes at34e4–34f0; result forwarded unchecked as w4 to dmKs2dmreg_core3 at3544 |
| multi_control_path:4c64 | Global md_hdmi_buf, actual symbol size509; cap509; result N saved in w24 |
| packet helper:f90 | cp+14c0, cap2048; signed result>=1 gates traversal, not full framing |

`GetMdsOutput:7488–7514` rejects NULL context/zero context+4, uses a supplied
positive cap, substitutes context+30 for nonpositive cap, and passes it to
`GenerateOutputMd:7530–9630`. NULL destination is sizing mode. A preliminary
sizing call can choose mode by comparing result to **context+30**, not509/2048.
Sizing failure is not separately propagated. Actual generator result passes
through. The2048 requested window fits within the whole cp symbol, but that
does not independently establish a dedicated subobject contract.

Generator has real capacity checks; saying it ignores every cap would be wrong.
Fixed71-byte header and fixed TLVs use progressive writes/checks
(`7848–7d70,7df8–7e88,8250–8368`), returning-1 at94ac on insufficient space.
Earlier writes remain. Successful finalization publishes count at destination70
and returns total minus remaining (`9538–9548`). A failure can leave old count
with partially replaced bytes.

Concrete unresolved variable branches:

1. Level2 payload is twice the internal word width (`8054–81c4`). Optional
   `MemCpyByte` at8128 copies into the14-byte-initialized scratch SP+68..75.
   [c54.18](control-producer-invariants.md) traces initialized width7, hence
   14 bytes, separately from the eight-record cardinality bound. Intact record
   provenance and filtered source-index validity remain necessary.
2. Raw append reads signed count from context+16e8, source context+16ed
   (`9474–9534`). If its gates hold, remaining>=0 and count=-1, signed comparisons
   accept it. `MemCpyByte:136b8–136d0` sign-extends w2 and only tests zero:
   abstract decrement-to-zero length is `2^64-1`. No unsafe copy was executed.
3. `FindTrimIdxUsed` output selection, inverse-matrix/math helpers and internal
   metadata producers have further source/state invariants. Whole
   `GenerateOutputMd` success-range and producer-reachability proofs remain open.

**Raw-core3 failure witness:** `dmKs2dmreg_core3:390c–3940` zero-extends w4 and
for i=0..842 reads src[i+1] iff unsigned `(i+1)<length`, otherwise emits zero.
With n=-1 from350c, all843 reads occur; bytes509..843 are335 bytes beyond the
509-byte local buffer. NULL check at3944 comes after the loop. With n in1..509,
reads stay within bytes1..508. This distinguishes local error-path hazard from
normal-input reachability and from any external disclosure claim.

### Word-oriented core3 metadata

H:268–271 supplies512 u32 words plus size. Caller writes first word as
`buf[0] | (N<<8)` and size as signed-truncating `(N+2)/4+1`, using 32-bit
arithmetic (`4c7c–4cbc`). For **1<=N<=509**, count is
`1+ceil((N-1)/4)`, at most128 words; packed output at most512 bytes, below2048.
That conditional bound does not prove N lies in range. For N=-1, size becomes1,
first word is still written, packing is skipped, but the TLV-count read remains.
No whole-array clear occurs.

S:11157–11161 can subsequently invoke `source_meta_copy` **before final status
handling**. Its reverse/copy/prepare path (S:10817–10855) is another variable-length
serializer boundary; module md_reg3 is not necessarily the final hardware data.
[c54.18](control-producer-invariants.md) resolves its local capacities and
finds a reverse/pack word-count mismatch; source-length, freshness and final
hardware acceptance remain explicit unresolved edges.

### Both output TLV walks and every ext_md member

Packet helper uses unsigned BE32 length, count byte70, first header71
(`f9c–fc8`); last type11 wins. No endpoint comparison with returned length or2048.
When enabled, four bytes are read regardless of declared payload length
(`fcc–1000`). HDR helper and commit callback have analogous walks noted above.

Settings ext_md path reads count byte70 regardless of N (`4d68–4d70`). Header
checks `4db8–4de8` admit precisely offsets0..507. A five-byte header in the actual
509-byte object requires offset<=504. Length decode is **signed BE32**
(`4e08–4e1c`); recognized types set the mask before copying
`sign_extend64(min_signed32(length,limit))`. Next cursor advances by the full
signed length, not clipped length (`4dac`).

H:320–397 defines byte-only level payloads. Each listed field is one byte,
sequential in its payload; the following table covers every ext_md member.
Jump-table bytes `.rodata+2b10 = 32 44 0c 4c 54 00` verify dispatch.

| Type / member / P base | Limit; mask; handler | Payload fields in order |
| --- | --- | --- |
| avail_level_mask / `4ce0` | W32 zero4c98; R/W32 handlers | Bit mask, not payload freshness proof |
| 1 / level_1 / `4ce4` | 6;1;4e44 | min_pq_h/l, max_pq_h/l, avg_pq_h/l |
| 2 / level_2 / `4cea` | 14;2;4e8c | target_max_pq_h/l, trim_slope_h/l, trim_off_h/l, trim_power_h/l, trim_chroma_weight_h/l, trim_sat_gain_h/l, ms_weight_h/l |
| 4 / level_4 / `4cf8` | 4;4;4eac | anchor_pq_h/l, anchor_power_h/l |
| 5 / level_5 / `4cfc` | 8;8;4ecc | active_area_left_off_h/l, right_off_h/l, top_off_h/l, bot_off_h/l (all names prefixed active_area_) |
| 6 / level_6 / `4d04` | 8;10;4d7c | max_display_mastering_lum_h/l, min_display_mastering_lum_h/l, max_content_light_level_h/l, max_frame_avg_light_level_h/l |
| 255 / level_255 / `4d0c` | 6;80000000;4e64 | run_mode, run_version, dm_debug_0..3 |

Types3/others skip copying. Level254 exists as a type in H but is **not a member
of ext_md_s**. For nonnegative length the destination clips fit52-byte ext_md;
short/zero length still sets mask and leaves payload tails stale. Source payload
containment is never supplied by destination clipping.

Synthetic witnesses, **not upstream constructibility claims**:

| Local state | Consequence |
| --- | --- |
| First ignored type3 length429, count2 | Next header=71+5+429=505; accepted, reads through509 beyond final byte508 |
| First ignored type3 length428; second type1 length6 | Header at504 fits; payload509..514 does not; no payload endpoint check |
| Recognized lengthffffffff | Signed -1; min(-1,limit)=-1; memcpy sizeffffffffffffffff |
| Recognized length80000000 | Copy countffffffff80000000, not the nominal4/6/8/14 |
| Packet count2, first length2048 | Next header2124 lies outside requested2048-byte window (not necessarily outside entire cp) |
| Packet type11 length0 and enabled | Reads four payload bytes despite declared length0 |

Safe framing requires extent>=71; for each header p, `p+5<=extent`,
`length<=extent-(p+5)`, nonnegative lengths where signed, no arithmetic wrap,
and minimum payload 4 for type11, 8 for type6, or 3 for commit_reg's type255
auxiliary read when consumed. These are proof obligations, **not a proposed
bypass shim or checks implemented by this task**.

## C06: status, partial output and source acceptance

Normal return is saved commit status (`48b8,515c`). Neither output GetMdsOutput
status nor packet-helper status replaces it. `commit_reg` has -8 VSVDB errors,
-5 VSEM/VSIF errors (`365c,3720,3734`) and a -2 branch at2660; source retry
semantics are not a promise that every -2 has one universally valid cause.
Bounds failures at373c/3740 and51f0/51f4 trap, not clean negative returns.

Source S:11109–11129 resets on selected priority/count changes; S:11221–11225
retries -2 by changing input0 format to SDR under its conditions. S:11228–11253
accepts flag>=0; negative flag clears selected dimensions, not all settings.
Thus the following conjunction is **not proved**:

```text
callback_status >= 0
  => every output family fresh
  && all serializers succeeded
  && lengths usable as capacities
  && buffers live until final hardware consumption
```

Consumers need output-family validity, error/freshness propagation, input/frame
association and lifetime exclusion. A bounded store or nonnegative status is
not rollback, successful HDMI transmission, physical latch, or picture proof.

## Remaining proof obligations and ownership

This report completes the **declared-field/direct-access ledger**, not all
transitive algorithms. The following table records c54.7's outgoing obligations;
[c54.18's producer report](control-producer-invariants.md) now supplies conditional
closures and the narrower remaining U1–U5 gates for c54.5 reconciliation.

| Edge | Missing proof / exact next evidence | Owner boundary |
| --- | --- | --- |
| U1 admitted settings | Count/primary/mode invariants before3d98 and scratch copies; coherent packed/original indices, repeated-consumption progress at4f28–4f88; establish supported-path exclusions rather than manufacture malformed calls | c54.18 |
| U2 input/VSEM | Composer1800 chunk extent; metadata71+TLV payload/source and8192 scratch containment; VSEM embedded-length/chunk/CRC extent; caller's size lost at handoff | c54.18; parser producers c54.10 |
| U3 state/serializer | `Commit2DmKs:b690`, `ParseMds:637c`, `CommitFinalized:e424`, init chain, `GenerateOutputMd:7530–9630`: source extents, signed-count provenance,14-byte scratch count, success/error consistency and legal count cardinalities | c54.18 |
| U4 framing/outputs | Prove TLV producers satisfy packet, ext_md, HDR, callback and auxiliary consumers; propagate generation failure; preserve type/length/freshness; raw-core3 error reads | c54.18 |
| U5 source rewrite | S:10817–10855 source_meta_copy → reverse_dv_meta/prepare_dv_meta, actual scratch and md_reg3 capacities, source length before/after rewrite | c54.18; display consumer c54.14 |
| U6 lifetime/reset | Borrowed stack pointers cp+d18/cp+1470, retained VSEM/context data, sticky mapping/L11 state, shared globals, concurrent reset/control and output free after unlock | c54.9; parser reset c54.10 |
| U7 generated ABI/hardware | Compiled layout, enforcing compiler/host, installed identity, exact register semantics and latch/drain | c54.8/c54.17 and display follow-ups; not solved by byte agreement |

A lawful enforcing reconstruction still needs these invariants or documented
incompatibility. No caller admission bypass, binary patch, CFI stub or compatibility
shim is proposed. Public source availability grants no vendor-binary license.

## Verification and limits

`O/check_control.py` checks **7121 instruction words** across named functions,
selected generator range and byte-copy/size helpers against B, plus jump-table
bytes, original S/H/D hashes and explicit layout arithmetic. This binds retained
disassembly to bytes; it is not an independent decoder or proof every instruction
was semantically modeled. All metadata witnesses are bounded arithmetic only:
no unsafe copies, module calls or vendor instructions execute.

Synthetic checks cover positive/negative alignment, endian interpretation,
header admission vs physical containment, signed-min/sign-extension, append
negative count, conditional metadata word counts for1..509, raw-core3 -1 read
extent, fixed register/HDR spans and pre-init clear-size ordering. No production
code changed; these are assertion worksheets, not a TDD implementation claim.

`O/peer-0.md` through `peer-2.md` retain advisory investigations. Parent checked
claims against primary source/instruction slices and retained explicit transitive
gaps; consensus was not treated as proof. `verification.md`, `final-checks.txt`,
`report-checks.json` and `independent-review.json` retain final checks/review.
Offline unit tests and shell/TOML/diff checks are separate from binary assertions.
Nix/uv build-install matrix, compiled layouts, full producer/serializer closure,
valid-input hazard reachability, concurrency and hardware behavior remain
**NOT VERIFIED**. Research closeout is not a safety or playback pass.
