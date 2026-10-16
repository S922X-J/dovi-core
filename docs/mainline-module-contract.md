# Selected module ABI and metadata lifecycle contract

Bead: `dovi-ko-reverse-eng-jd2.3`. Checked: 2026-10-16 UTC.

## Current resolution — 2026-10-16

[ABI/provider resolution `c54.2`](mainline-abi-provider-resolution.md) joins exact
rc1 sources to target providers, resolves the disabled-CFI/import discrepancy as
vendor fallback stubs, and records allocator/KCFI/canary differences. It adds
registration-state witnesses and partial nested instruction/layout matches.
`c54.7`–`c54.10` own full bounds, enforcing host ABI, serialization and parser
safety closure. The original bounded gap inventory below is preserved; its
historical missing-source/retrieval-gate statements are not current authority.
No compatibility, build or runtime pass follows.

## Historical result and identity boundary

**Bounded contract/gap report, not a compatibility pass.** All 16 named direct
imports, the separate `module_layout` record, callback extent, settings and
metadata lifecycle obligations are accounted for below. No selected-target
provider has been verified: target source/config/toolchain and installed rc1
source correspondence remain missing in the [source inventory](mainline-source-inventory.md).
Missing evidence is not evidence of missing target capability.

The [approved baseline](mainline-target-baseline.md) selects Linux v7.2.11,
commit `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`, unchanged ARM64 defconfig
and `meson-g12b-ugoos-am6.dts`. Operating point is same S922X-J, Profile 7 FEL,
3840×2160 at 24000/1001 fps, standard TV-led DV. Supported matching vendor-stack
correctness is a premise, not measured equivalence.

Selected retained module: `artifacts/8wj/module/5.15_2.6_dovi_patched_fix_fel.ko`,
471896 bytes, SHA-256
`f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`.
User-reported installed Piers rc1 build
`75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af`, kernel 5.15.196, has the same
on-disk module hash; loaded bytes remain unattested. Retained driver source C
is common_drivers `8a89a9aae1cb7c7993cc20b943491af435b31801`, associated with
acquired nightly `cce45f9617843a3b5a1a6bcc748ed1b81ed9a614`, **not verified rc1
source**. Historical installed 4.9 evidence does not describe this selection.

Scope: retained reports, static evidence and C source; no retrieval, vendor
execution, build/install, module load, device access, shim, patch or push.
Recovery used only `jd2.2`, `jd2.3` and referenced artifacts, not prior transcripts
or other Bead history. Shared pointers remain assigned to `jd2.7`.

## Evidence keys

- **E1**: [lrs ABI report](lrs-image-abi.md), retained
  `artifacts/8wj/evidence/elf-inventory/readelf.txt` (symbol lines 4387–4750,
  relocations 3279–3286), `artifacts/lrs/evidence/parser-disassembly.txt`.
- **E2**: [4mk lifecycle](4mk-parser-lifecycle.md),
  `artifacts/4mk/evidence/helpers-disassembly.txt` and `derived-manifest.json`.
- **E3**: [w0i process](w0i-process-contract.md),
  `artifacts/w0i/evidence/{process,decoder}-disassembly.txt` and
  `derived-manifest.json`. Its ordinary DOVI scope excludes ATSC/DVB and complete
  bitstream/serializer/control algorithm recovery.
- **C**: `artifacts/dovi-ko-reverse-eng-c4t/oracle/sources/common_drivers/`.
  **H** and **S** below mean C
  `drivers/media/enhancement/amdolby_vision/amdv.h` and `amdv.c`.
  H SHA-256: `db036012e394c66be4ce1c0c17684fe6b3e697b2f665ce501db7d04ead248167`;
  S: `9b31935c5152fdda6c9263a505ee919b3a5b18b6ad547830a3719627c4306ffe`.
  Both freshly match exact members of the pinned C archive; provenance/URL/time
  remain in [8wj](8wj-acquisition.md) and the source inventory.

Instruction addresses in E2/E3 are ELF `.text` offsets, not live addresses;
file offset adds `0x28000`. Source observations and retained instruction-derived
observations are not execution results. This report rechecks selected hashes,
source coordinates and existing byte/arithmetic assertions, not every earlier
disassembly conclusion or image-derived claim.

## Direct imports and loader/compiler boundary

For **every row**, selected-target provider/file/export and compatible semantics
are **unresolved** at the pinned commit. Candidate responsibility below is an
investigation boundary, not a guessed mainline file path. Installed rc1 provider
correspondence is also unresolved. E1 is the complete retained named-undefined
inventory: 16 imports, plus one additional version record, not 17 functions.

| Edge / exact symbol | Retained evidence / candidate responsibility | Required proof or adaptation boundary |
| --- | --- | --- |
| I01 `memcpy` | E1 import; E3 output/payload copies | Exact calling ABI and copy extents; matching provider cannot cure negative post-trim copy counts |
| I02 `memset` | E1; E2 init/reset uses | Preserve lengths and selected-state clearing, not whole-context reset substitution |
| I03 `strlen` | E1 import | Kernel string provider/export and all caller preconditions unverified |
| I04 `sprintf` | E1 import | Kernel formatting ABI, destination extents and format semantics unverified |
| I05 `snprintf` | E1 import | Kernel formatting ABI, size/return semantics unverified |
| I06 `vmalloc` | E1; E2 three owned allocations | Kernel allocator, allowed call context, alignment, NULL failure and lifetime; no userspace/DMA equivalence implied |
| I07 `vfree` | E1; E2 unwind/release | Matching owned allocation bases, teardown context and reader drain |
| I08 `_printk` | E1; E2/E3 error paths | Variadic ABI and logging context; logging itself can read short source bytes |
| I09 `dump_stack` | E1 import | Diagnostic provider/export and call context unverified |
| I10 `__stack_chk_fail` | E1 version mismatch in acquired nightly | Actual compiler stack-protector failure ABI; never return success to bypass it |
| I11 `__cfi_slowpath_diag` | E1 import and CFI jump-table callbacks | Exact compiler CFI protocol/type identities and indirect-call enforcement, not name-only stub |
| I12 `__ubsan_handle_cfi_check_fail_abort` | E1 import | Compatible diagnostic/failure behavior; no success-return replacement |
| I13 `get_meson_cpu_version` | E1 import; acquired packaging names `amlogic-cpuinfo` | CPU version selector/return meanings and provider file unknown here; do not spoof hardware |
| I14 `get_cpu_type_from_media` | E1 import; acquired packaging names `aml_media` | Media CPU classification/branch meanings and provider file unknown here |
| I15 `register_dv_functions` | C S:14888–14975 multi branch | Stateful table consumer, allocation/publication and full callback-mediated stack, not symbol-only adapter |
| I16 `unregister_dv_functions` | C S:15228–15280 | Unpublish/drain/free and table lifetime, including control callers beyond parser RCU |
| L01 `module_layout` | E1 additional version record, not named undefined function | Exact module-loader structures/config/compiler/export checks; no CRC override/force-load |

E1 records 15/17 CRC matches **only against the acquired nightly image**.
`module_layout` differs (`4bcc9336` module / `ab95d40c` image), as does
`__stack_chk_fail` (`c2c193d2` / `7972ccf0`). Matching CRCs do not validate nested
layouts or runtime behavior; the image's mismatch override is not a port route.
No rc1 or selected-target CRC comparison was made here.

The embedded Android Clang 17.0.2 label is not a reproducible build recipe.
E1's acquired config lacks `CONFIG_CFI_CLANG=y`; that does not establish a safe
CFI bridge for this module, rc1 or target. Generated headers, effective config,
compiler options, CFI type checks, calling convention and `Module.symvers` remain
gates. Absence of named decoder/DRM/HDMI imports says nothing about transitive
requirements below.

## Callback extent and signatures

E1: `DV_func` is `.rodata+0x20`, **96 bytes**. Six ABS64 relocations fill its
nonzero slots; remaining object bytes are zero. H:1088–1138 declares 14 pointers,
**112 bytes under AArch64 LP64**. The module passes a pointer without size/copy
argument to registration; the driver retains it.

| Object offset | Module slot / selected signature | Compatibility obligation |
| --- | --- | --- |
| `+0x00` | `version_info = dv_sign + 0xd` | String validity/lifetime |
| `+0x08,+0x10,+0x18,+0x20` | Legacy parser init/reset/process/release all NULL | Legacy reset takes only `int`; process has seven args, no context/format; release takes no args. Never substitute by callback name |
| `+0x28,+0x30` | Legacy `control_path`, `tv_control_path` NULL | Their expanded parameter lists are not the multi setting ABI |
| `+0x38` | `multi_control_path(struct m_dovi_setting_s *) -> int` | Complete nested layout, input/output ownership and result semantics unresolved at byte level |
| `+0x40` | `multi_mp_init(int) -> void *` | Module ignores flag; returns context or NULL |
| `+0x48` | `multi_mp_reset(void *, int) -> int` | Module ignores caller flag and forces inner flag 1 |
| `+0x50` | `multi_mp_process(ctx, src, int len, comp, int *comp_len, md, int *md_len, bool eos, enum dv_type_enum format) -> int` | Ninth argument on entry stack, first eight in x0–x7/w registers; lengths are outputs, not capacities |
| `+0x58` | `multi_mp_release(void **) -> void` | Non-NULL pointer storage required, not a context value |
| `+0x60,+0x68` | HW5 callbacks **outside object** | Must not read these slots from this object |

C S:14888–14975 selects STB2.6 when multi control exists and `p_funcs_stb` is
unset; checks all four parser callbacks. Expected first registration avoids HW5,
but alternate branch tests `func->tv_hw5_control_path` **before** `is_aml_hw5()`.
E1 corroborates the +0x60 read in acquired image registration. Same S922X-J does
not make repeated/mixed registration safe. Any future consumer must prove table
extent and every reachable registration state; do not expose this prefix as a
universal 112-byte object or silently invent HW5 slots.

## Nested settings and callback-mediated edges

H:449–577 defines the source-side contract below. These are member declarations,
**not recovered module byte offsets**. No compiled `sizeof`/`offsetof`, packing,
enum-width or CFI type equivalence has been established for selected target or
rc1. Complete H include closure is not retained in the inspected source subset
(`amdv_pq_config.h` is absent there); do not synthesize missing register/LUT
layouts or treat legacy `dovi_setting_s` as interchangeable.

| Edge | Retained owner/file/symbol and contract | Target provider / remaining obligation |
| --- | --- | --- |
| C01 driver → control policy | H:523–550 `m_dovi_setting_s`: input/video counts, primary/priority, multi/debug flags, LL/output geometry, 32-byte VSVDB plus length/change flags, destination format, graphic/target luminance | Unknown provider/file/symbol; validate ranges, units, enums, padding and selected TV-led policy |
| C02 driver → per-input metadata | H:455–483 `private_info_s input[3]` (2 core1 + 1 core2): valid/source, EL/halfsize, geometry, bit depth/chroma/range/color, `in_comp`, `in_md`, `vsem_if` pointer/length pairs, input mode, primaries and `hdr10_parameter *` | Unknown; prove pointer bounds/ownership/duration, frame identity and metadata association, HDR layout H:305–321; not decoded pixel planes |
| C03 control → hardware tables | H:449–453,552–557: `core1[2]` composer/DM/LUT, core2/3 DM, core2 LUT, `md_reg3` (`raw_metadata[512]` u32 plus size, H:268–271) | Unknown; complete composer/core1/LUT definitions and blob access offsets missing. Selected hardware writer/latch contract belongs to `jd2.5` |
| C04 control → output policy | H:273–304,389–397,559–575: HDR infoframe, diagnostics/LL, extended metadata, VSIF fields, output control pointer/length/type, content info, `reserved[128]` | Unknown; nested field packing, limits, enum semantics and sink transport. Reserved words are used for ALLM/L11 at S:11094–11107, not inert padding |
| C05 driver-owned output buffer | H:441 `OUTPUT_CONTROL_DATA_SIZE=0x1000`; S:14925–14933 allocates `new_m_dovi_setting.output_ctrl_data`; S:15251–15254 frees/nulls it | Unknown; 4096 allocated bytes do not prove module write bounds or meaning of returned length. Do not infer capacity negotiation from a length field |
| C06 control reset/result | S:11109–11164 passes `invalid_m_dovi_setting` on policy changes, then populated setting; S:11221–11248 retries -2 as SDR under stated conditions, accepts nonnegative flag, marks failure otherwise | Unknown; reset sentinel (`num_input=0`, invalid source formats at S:14923,14948–14952) is source convention, not proven full reset/rollback. Standard TV-led path also runs `source_meta_copy` after control: final metadata is not solely blob output |
| C07 metadata → decode/display integration | S source joins parser/control with frame/policy state; [responsibility map](mainline-adaptation-map.md) S3–S5 | Unknown; `jd2.4` owns BL/EL/RPU association and buffer lifetimes; `jd2.5` owns applicable G12B programming/VSYNC/HDMI. Generic DMA-BUF/DRM availability cannot discharge these edges |

No full `multi_control_path` algorithm, serializer or internal hardware dependency
audit was performed here. Source-backed candidate: preserve metadata computation
and control semantics behind an exact validated ABI; platform ownership remains
outside the blob. This is not yet evidence that such a boundary is portable.

## Lifecycle, concurrency and errors

All target providers/files/symbols for the following obligations remain unknown.
E2/E3 establish selected module static behavior; C establishes nightly caller
behavior only. RCU lifetime protection is not mutation serialization. In field
expressions below, `C` means parser context base and `D` its decoder base, as in
E2/E3; these are not source-root abbreviations.

| Edge | Observed contract and source coordinates | Required adaptation/validation |
| --- | --- | --- |
| M01 allocation/init | E2 `.text+0x288f8`: three allocations, context 1904 + scratch 66626 + arena 334042 = **402572 requested bytes/context**, excluding overhead. Normal allocation/inner-init failures unwind to NULL, not ERR_PTR | Preserve ownership/failure behavior and valid execution context; no partial context publication. Other decoder configs/traps not covered |
| M02 context fields | E2: borrowed src/comp/md at C+0/+8/+0x10; scratch C+0x720; callback/self C+0x728/+0x730; arena C+0x760; output counts C+0x768/+0x76c | Opaque state, not a public structure to recreate; interior arena pointers are not independent allocations |
| M03 registration/publication | S:14936–14946 creates two contexts, publishes before reset, skips reset for NULL and ignores reset return. Context init failure need not fail registration | Prove initial reader exclusion; successful registration is not parser readiness. Table and control buffer lifetime must also be protected |
| M04 map/unmap | E2 cites S:2556–2583 reset-before-publish replacement; 2636–2646 unpublish/RCU wait/release; 2655–2678 snapshots and one wait under mutex | Preserve aliases/readers and failure behavior; replacement may be NULL, ignored reset error is not readiness proof |
| M05 reset/reuse | E2 `.text+0x28c80`: NULL → -1; forced flag 1, selected decoder spans cleared, global `frame_nr` cleared on success; no whole context/scratch/count zeroing. E3 push latches EOS true; fixed reset does not clear D+0x28 | Reset is not fresh init; test seek/drop/sequence histories, EOS true→false and output state, not flag names alone |
| M06 process/borrows | E3 `.text+0x28ce4`: NULL context → -1 with caller lengths unchanged; otherwise saves borrowed pointers/counts. S:6023–6044 and 6239–6258 hold RCU across callback | Buffers valid for writes and callback duration; stored pointers remain afterward. No async scheduling in inspected bodies is not global lifetime proof |
| M07 serialization/shared state | E2 callback/reset use plain accesses to global `.bss+0x337a4`; same-context calls overwrite borrowed pointers/counts | Prove same-context and cross-context scheduling, reset/process exclusion and shared counter semantics; no measured race claimed |
| M08 release/unload | E2 `.text+0x28c1c`: dereference pointer storage before NULL check; valid storage holding NULL is no-op; live release frees owned bases and nulls storage. S:15228–15270 unpublishes, waits, releases then clears tables | `release(NULL)` unsafe; stale aliases unsafe. Drain all parser **and control** users before callback/table unload. S:18247–18266 removal's local block lacks `dv_inst_lock`; global exclusion unproved |
| M09 malformed framing | E3 ordinary path skips five bytes without start-code validation; two backward-zero scans lack input-start bounds. Short input can underread; size-98 caller example leads to post-trim -1, sign-extended into `memcpy` size `2^64-1` | No safe malformed-input contract or live-kernel fuzzing. Resolve framing and decoder bounds before execution; valid-input premise does not erase trust-boundary risk |
| M10 outputs/partial failure | E3 fixed bounds: composer 8192, metadata 1024, conditional on valid serializer lengths/counts. Caller storage 8196/1024; S:6047–6075 rejects metadata exactly 1024 **after copy**. Callback metadata failure can leave composer-only success; decoder error can leave writes but unchanged caller lengths | Length pointers are not capacity inputs. Preserve status domains, canaries, counts and partial state; no rollback/unchanged-output assumption. Full serializer bounds remain unknown |

Ordinary DOVI caller uses EOS true and format 0 at S:6035–6043. Maximum framed
HEVC length 1023 does not prevent the negative post-trim count; minimum accepted
record size can yield a three-byte unsafe wrapper input. Other formats/signatures
must not inherit this bounded process conclusion. E3's vector matrix is a static
test specification, not an independent byte oracle or measured runtime result.

## Blocking obligations and next gate

1. **Identity/providers:** resolve target full source/config/DT/toolchain and rc1
   recipe correspondence before naming target files/exports. The source inventory's
   seven-file, 896 KiB text intake is proposed, **not approved or performed**.
   Later include/provider closure needs its own exact bounded manifest; no
   recursive acquisition authority follows from the first intake.
2. **Byte ABI:** complete nested settings, pointer/enum/alignment/packing and CFI
   validation against module bytes; resolve loader/stack-protector differences;
   prove short-table bounds across registration states. No bypass stubs.
3. **State/safety:** establish scheduler/unload exclusion, allocation context,
   reset/EOS histories, safe input bounds and serializer/output limits. Separate
   static inference from approved isolated differential observations; never test
   malformed cases by loading this module into a live kernel under this scope.
4. **Whole pipeline:** join C02/C07 frame identity with `jd2.4`, C03/C04/C07 output
   ownership with `jd2.5`, then synthesize in `jd2.6`. No module-only pass can
   establish same-chip playback or FEL contribution.

**Next resolving gate:** separately approve bounded source-identity intake, or
retain this explicit gap report for synthesis. No implementation/build/runtime
approval is requested or implied here. Pictures and VDIN remain deferred.

## Verification and handoff

Private `artifacts/dovi-ko-reverse-eng-jd2.3/oracle/verified-inputs.json` records
fresh selected module/source/evidence hashes and archive member equality.
Existing E2/E3 static assertion scripts were inspected before rerunning; they
check immutable bytes and arithmetic, not vendor execution. `verification.md`
records commands, import/table/link checks and results; `final-tests.txt` records
the offline regression suite. No new tool, dependency, fixture or public API was
needed. Nix/uv build-install and hardware gates remain excluded by approved scope.

Report coverage is complete as a **bounded gap inventory**, not full ABI recovery
or release readiness. Missing target providers, rc1 correspondence, nested byte
layouts and runtime obligations remain mandatory blockers for compatibility.
