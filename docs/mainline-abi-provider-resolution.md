# Selected-module ABI and provider resolution

Bead: `dovi-ko-reverse-eng-c54.2`. Checked: 2026-10-16 UTC.

## Result and scope

**Follow-up:** [Control settings access and bounds](control-settings-access-bounds.md),
`c54.7`, now maps all declared settings fields and direct output spans, including
reserved L11 inputs and unwritten VSIF tail. Fixed copies fit locally; unchecked
serializer failure, signed TLV lengths and stale-output paths prevent a total
bounds/ABI pass. The original `c54.2` findings and next-work table below retain
their historical scope.

**Host follow-up:** [Enforcing module host ABI](enforcing-module-host-abi.md),
`c54.8`, recovers all ten accepted CFI slots and 152 slowpaths/147 BLRs, compares
pinned compiler-source protocols, and audits allocation/CPU/string requirements.
It corrects I10 below: rc1 stack failure warns/returns, target panics. No as-is
enforcing integration route is established; exact generated/compiler identities
remain with `c54.6`/`c54.17`.

**Lifetime follow-up:** [Parser/control ordering](parser-control-lifetime.md),
`c54.9`, now closes selected VSYNC/composer/V4L/VFM/loader/device-core paths.
Late map and preemptible control remain source-admitted teardown counterexamples.
Ordinary video lanes serialize control, hard-IRQ regions have implicit RCU
protection, and seed-built-in `__exit_p` excludes the modular remove witness.
These qualify the historical local hazards below; no safe-unload claim follows.

**Parser follow-up:** [Framing, output and history preconditions](parser-framing-history-contract.md),
`c54.10`, now proves a sufficient local trim predicate and conditional serializer
scratch bound, narrows ordinary-only event cardinality, and distinguishes reset
from fresh initialization. Failed-record reuse, full syntax validation and
pre-validation converter safety retain exact resolving slices. Historical
M01–M10 below remain partial contracts, not a safety pass.

**Several source-level gaps are resolved; unchanged-module compatibility is not.**
The pinned target has concrete providers for most ordinary kernel operations,
but its allocation entry point is `vmalloc_noprof`, not the blob's `vmalloc`
import. rc1's disabled-CFI configuration is reconciled with its imports: the
vendor kernel supplies **empty fallback CFI exports**. Those are not an enforcing
bridge to the target's KCFI. The module also embeds a per-task stack-canary offset,
not merely a dependency on `__stack_chk_fail`.

First clean G12 registration fits the selected callback prefix. A repeated
registration can instead evaluate an out-of-object slot and change existing
mode state before rejection. Source-layout arithmetic now agrees with several
actual nested module accesses, including the output-control pointer. This is
partial byte-ABI recovery, not full serializer or lifecycle safety.

[Port-planning NO-GO](mainline-integration-feasibility.md) remains. New resolving
Beads `c54.7`–`c54.10` own the bounded work below; NO-GO is not a stop to research.
Decode/display remain with `c54.3`/`c54.4`; generated-build identity with `c54.6`.

Recovery used only `bd show dovi-ko-reverse-eng-c54.1`,
`bd show dovi-ko-reverse-eng-c54.2` and referenced artifacts. No prior transcripts or
unrelated Bead history were recovered. [Related source retrieval authority](mainline-source-intake.md)
and normal local authored-report commits continue. This task changes only this
report and current documentation pointers: no kernel shim, product code, callers,
tests, fixtures, config, exports or dependencies. Private check worksheets are
nonexecuting evidence checks, not a vendor harness. No build/install, compiler
or vendor execution, binary acquisition, module load, device, deployment or push.
Pictures and VDIN remain deferred.

## Frozen sources and evidence coordinates

The [baseline](mainline-target-baseline.md) remains Linux v7.2.11, unchanged ARM64
defconfig and `meson-g12b-ugoos-am6.dts`, same S922X-J, Profile 7 FEL,
3840×2160 at 24000/1001 fps, standard TV-led output. Supported valid-input vendor
correctness is a premise, not measured rc1 behavior.

| Key | Exact source or artifact |
| --- | --- |
| T | `gregkh/linux` mirror of selected stable commit `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea` |
| K | rc1 `CoreELEC/linux-amlogic` `968a93c28223f72ff94e706eabb0277292bac878` |
| C | rc1 `CoreELEC/common_drivers` `4dbe1c27ae176fde4c1cbef7506618fd7f62b976` |
| CE | rc1 `75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af`; selection/patch/config rules in [effective-source stack](rc1-effective-source-stack.md) |
| B | `artifacts/8wj/module/5.15_2.6_dovi_patched_fix_fel.ko`, 471896 bytes, SHA-256 `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7` |
| S / H | C `drivers/media/enhancement/amdolby_vision/amdv.c` / `amdv.h`; rc1 bodies retained by `c54.1`, byte-equal to historical nightly anchors |
| D | C `include/linux/amlogic/media/amdolbyvision/dolby_vision.h`, newly acquired definitions of composer, core1 DM and LUT |
| CPU | C `include/linux/amlogic/media/registers/cpu_version.h`, retained by `c54.1` |

Private root **O** is `artifacts/dovi-ko-reverse-eng-c54.2/oracle/`.
New files map to `O/<T|K|C>-<source path with / replaced by __>.body`.
`acquisitions.json` records requested/final URL, UTC times, exact curl command,
status, bytes and SHA-256. `container_member: null` means a direct response.
`evidence-checks.json` rechecks those bodies, C Git blobs, five contents-API
cross-checks and five reused anchors. S/H/CPU map to `c54.1/oracle/rc1-c-...body`;
K's previously acquired ARM64 Makefile is `c54.1/oracle/kernel-arch__arm64__Makefile.body`.

`O/module-disassembly.txt` is fresh local LLVM objdump output from B, including
relocations. Instruction addresses below are ELF **`.text` offsets**, file offset
`+0x28000`, except explicitly named `.init.text`/`.exit.text`. `readelf.txt` in
`artifacts/8wj/evidence/elf-inventory/` supplies symbols/sections/relocations.
Parent checks bind 26 selected instruction words to B. Existing parser worksheets
also recheck retained bytes/arithmetic. Static observations are not execution.

## I01–I16 and L01: named providers and differences

Coordinates describe exact source bodies, **not generated exports or CRCs**.
Generic fallback C implementations are not silently substituted for ARM64
assembly. Actual config/toolchain/export filtering remains `c54.6`; remaining
binary caller and enforcing-host obligations are `c54.8`, with parser/control
bounds in `c54.7`/`c54.10`.

| Edge | rc1 provider / export | Pinned target provider / finding |
| --- | --- | --- |
| I01 `memcpy` | K `arch/arm64/lib/memcpy.S:246` | T same path:261–263, `__memcpy`/`memcpy` exports. Same pointer/count calling shape; no overlap guarantee or cure for negative counts converted to size_t |
| I02 `memset` | K `arch/arm64/lib/memset.S:206` | T same path:225–228. Preserve exact selected-state clearing and byte counts, not whole-context reset |
| I03 `strlen` | K `arch/arm64/lib/strlen.S:213`, `EXPORT_SYMBOL_NOKASAN` | T same path:213, same export macro. Requires readable NUL-terminated storage; B init references `dv_sign` and `.data+0x200`, not arbitrary userspace strings |
| I04 `sprintf` | K `lib/vsprintf.c:2995–3018` | T `lib/vsprintf.c:3094–3117`. Variadic formatting provider exists; destination capacity and all blob formats still require caller audit, not a name-only pass |
| I05 `snprintf` | K `lib/vsprintf.c:2926–2949` | T `lib/vsprintf.c:3025–3048`. B `.init.text+0x7c,+0xd0` uses bounded append calls; preserve size and would-have-written return semantics |
| I06 `vmalloc` | K `mm/vmalloc.c:3187–3203` | **Different binary name:** T `mm/vmalloc.c:4186–4203` exports `vmalloc_noprof`; T `include/linux/vmalloc.h:150–151` makes `vmalloc(...)` an `alloc_hooks` macro. A binary relocation cannot expand a source macro |
| I07 `vfree` | K `mm/vmalloc.c:2708–2749` | T `mm/vmalloc.c:3467–3514` exports `vfree`; NULL no-op, owned allocation base required, may sleep outside interrupt context, NMI forbidden. Does not drain blob users |
| I08 `_printk` | K `kernel/printk/printk.c:2317–2327` | T same path:2495–2509. Variadic logging provider exists; malformed source-byte reads before formatting remain caller defects |
| I09 `dump_stack` | K `lib/dump_stack.c:111–115` | T same path:127–131. Diagnostic provider exists, not an error-recovery or synchronization primitive |
| I10 `__stack_chk_fail` | K `kernel/panic.c:755–765` **warns and returns** | T `kernel/panic.c:1198–1212` **panics**. Failure semantics differ; matching name does not reconcile embedded `SP_EL0+0x648` canary access |
| I11 `__cfi_slowpath_diag` | K `kernel/module.c:108–117` when !CFI_CLANG; K `kernel/cfi.c:333–355` otherwise | T `kernel/cfi.c:12–28,64–115` implements KCFI failure/traps, not this legacy slowpath export. No enforcing equivalent established |
| I12 `__ubsan_handle_cfi_check_fail_abort` | K same fallback block; K `kernel/cfi.c:24–43,359–363` CFI branches | No legacy abort-handler export in inspected T CFI/provider files. KCFI failure handling is not the same compiler protocol |
| I13 `get_meson_cpu_version` | **C `drivers/cpu_info/cpu_info.c:50–62`**, unsigned-char result, level selector | T `drivers/soc/amlogic/meson-gx-socinfo.c:98–223` is a concrete related identity provider, but publishes SoC attributes, not this export or secure-monitor byte-array API |
| I14 `get_cpu_type_from_media` | **Same C CPU file:32–48**, int media-ID cache; setter supplied by codec I/O probe | T SoC-info file has no media-ID cache/export. Genuine identity translation and readiness are required; constant CPU spoofing is not adaptation |
| I15 `register_dv_functions` | S:14759–15177; branch/state behavior below | No target callback consumer established. This transitive policy/parser/platform service cannot be replaced by an exported success stub |
| I16 `unregister_dv_functions` | S:15179–15277; parser drain plus unproved control lifetime | No target counterpart established; `c54.9` must close whole-consumer exclusion, not merely implement free |
| L01 `module_layout` | K `kernel/module.c:4984–4991`; version record, not named undefined function | T `kernel/module/version.c:75–94,139–146` checks/exports layout when applicable. T `kernel/module/main.c:2138–2165` also checks exact module-section count, flags and **sizeof(struct module)** |

These are bounded provider searches, not an exhaustive claim that the entire
Linux repository contains no alternative export. T ARM64 `lib/Makefile:6–10`
selects the string assembly; T/K source definitions and build/config conditions
must still be joined to actual artifacts. B has 16 named imports plus the L01
version record. Its `.gnu.linkonce.this_module` section is **0x400 bytes**
(readelf:56); no target compiled structure size is inferred here.

### Allocation and identity semantics

T `vmalloc_noprof` uses `GFP_KERNEL`, returns NULL on failure and provides virtual,
not necessarily physical, contiguity. It is a candidate semantic allocator,
not an ABI match for `vmalloc`. A later lawful host design must preserve allocation
context, ownership, failure and target allocation accounting, and meet all other
loader/compiler gates. This task implements no alias or shim.

C CPU provider: `cpuinfo_probe:119–170` reads `cpuinfo_cmd`, invokes the secure
monitor under its mutex, requires response version 2 and copies `CHIPID_LEN`
bytes before setting `init_done`. Early `get_meson_cpu_version` logs/dumps and
returns **0xff** (unsigned-char conversion of -1); invalid selector returns 0.
CPU:77–97 defines major/minor/package/misc = 0/1/2/3 and media-first major lookup.
C `drivers/media/common/arch/registers/register_map.c:67–77,839–899` selects DT
match data and publishes its CPU ID after codec I/O setup. G12B is 0x29.

T SoC-info instead reads AO secure syscon state, extracts major/package/minor/misc
bitfields and publishes attributes; its table includes G12B 0x29 and S922X
package 0x40/mask0xf0 (T:22–25,41,81). Same numeric major is useful correspondence,
not proof that every provider byte or initialization failure has the same meaning.

B's two CPU call relocations are `.text+0x5114/+0x5128`. Zero media-ID falls
through to major selector 0; returned byte is masked. In these **selected patched
bytes**, comparisons with 0x48 are followed by NOP/unconditional branches to the
same epilogue (`0x511c–0x5134`); flags are overwritten by the canary comparison
before return of saved `w21`. This slice does not make CPU result an operative
success predicate. Calls and provider side effects remain. Neither this existing
binary observation nor matching chip identity authorizes bypassing any check.

## Compiler and loader: source contradiction resolved, safety gate remains

The [rc1 stack](rc1-effective-source-stack.md) establishes Android Clang 17.0.2
metadata and seed `CONFIG_LTO_NONE=y`, not an installed compiler/config. K
[the module loader](https://raw.githubusercontent.com/CoreELEC/linux-amlogic/968a93c28223f72ff94e706eabb0277292bac878/kernel/module.c):108–117
explicitly defines empty I11/I12 functions under `#ifndef CONFIG_CFI_CLANG`.
Its `cfi_init:4654–4679` also finds `__cfi_jt_init_module` and
`__cfi_jt_cleanup_module`, dereferences those pointer objects and substitutes
module init/exit pointers. B contains both eight-byte objects and relocations
(readelf:3311–3317,4388–4389). Thus the seed/import combination has a concrete
source explanation, **not proof of enforced indirect-call safety**.

Even the other K CFI branch has qualifications: `kernel/cfi.c:19–43` uses
`cfi_no_warn=1` under AMLOGIC_MODIFY and returns early from failure handling;
its permissive branch exports an empty abort function. R5 enables AMLOGIC_MODIFY.
K `kernel/module.c:1268–1320` additionally initializes `ignore_check_version=1`
and returns it for a version mismatch. These explain vendor acceptance
mechanisms; **none is an acceptable port technique**. Do not copy them, disable
checks or use the working-stack premise as evidence of enforcement.

T [KCFI source](https://raw.githubusercontent.com/gregkh/linux/a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea/kernel/cfi.c)
uses u32 type reporting and trap metadata. T `arch/Kconfig:918–957` selects
`-fsanitize=kcfi`; `kernel/Makefile:128` builds `cfi.o` under CONFIG_CFI. B has
legacy `__cfi_check`, diagnostic slowpath calls and jump-table entries. Enabling
KCFI or matching an import spelling does not translate this protocol. Disabling
KCFI would not create the missing legacy providers either. Complete type-ID,
call-site and fail-closed boundary recovery is `c54.8`.

B `multi_control_path+0x24/+0x28` (`.text+0x3b14/+0x3b18`) reads `SP_EL0`, then
loads its canary at **+0x648**; epilogue `0x5148–0x5158` repeats and checks it.
T/K ARM64 Makefiles derive `-mstack-protector-guard-offset` from generated
`TSK_STACK_CANARY`; respective `arch/arm64/kernel/asm-offsets.c:41/43` defines
that as `offsetof(struct task_struct, stack_canary)`. An exported panic routine
cannot fix a wrong embedded offset. `c54.6` must bind generated offsets; `c54.8`
accounts for this dependency, PAC prologues and remaining compiler assumptions.
No numerical target offset or reproducible build follows from a version banner.

T version checking returns failure on a recorded CRC mismatch
(`kernel/module/version.c:70–72`); the exact checks depend on generated config.
Do not force-load, override CRCs, patch module layout or substitute return-success
CFI routines. Historical nightly 15/17 CRC equality remains historical, not rc1
or target verification.

## Callback extent and G12 registration

B `DV_func` occupies `.rodata+0x20..+0x7f`: **96 bytes**. Six ABS64 relocations
supply version, multi control and four multi parser callbacks. The six legacy
slots are zero. Immediately following bytes at file `0x18a0` are ASCII
`extLen =`, not NULL extension slots. H:1088–1138 declares 14 LP64 pointers,
**112 bytes**, including HW5 pointers at +0x60/+0x68 outside B's object.

S distinguishes two authorities:

- `is_aml_g12:703–709` uses `dv_meson_dev.cpu_id`. G12A/G12B/SM1 DT entries share
  the G12 driver class (S:17954–17956,18017–18028,18094–18103).
- CPU `is_meson_g12b_cpu:218–220` compares the media-first major against G12B.
  It is not registration's predicate. `chip_support_dv:14745–14756` accepts
  the driver's G12 class; `is_aml_hw5:857–871` means T3X.

| Registration state | Source-derived outcome |
| --- | --- |
| Probe incomplete | S:14772–14775 returns -ENOMEM before table access |
| First supported G12, STB table empty, selected B | NULL legacy slots lead to multi branch S:14888; four parser pointers checked at 14908–14914. Branch avoids HW5 access; G12 disables unsupported multi-core1 at 14891–14895 |
| STB occupied, TV empty, selected B offered again | Outer `(!p_funcs_stb || !p_funcs_tv)` remains true. Multi branch fails occupied-STB test. S:14975 evaluates `func->tv_hw5_control_path` **before** `!p_funcs_tv` and HW5 identity: out-of-object +0x60 read |
| Both tables occupied | Outer body skipped; initial -1 survives, but S:15174 still sets `module_installed=true` |

`multi_dv_mode=false` occurs at S:14776 **before** supported-chip/duplicate
handling; successful multi branch restores it at 14966. Rejected repeated
registration therefore is not state-neutral. Unregister chooses its parser and
output-buffer cleanup branch using this flag (S:15228–15255). That is a concrete
state-transition hazard even without assuming how the out-of-object bytes behave.

B `.init.text+0xf0` makes one registration call and returns its status; ordinary
single initialization does not establish a duplicate call. Exported registration
has the unsafe source path, but an externally reachable repeated/mixed load
schedule has not been proved. **Conditional hazard, not observed runtime defect.**
No +0x68 read is inferred from the +0x60 condition. `c54.9` must prove admission
and exclusion; any future consumer must validate table extent and reject duplicate
state before mutation/access, not pretend this prefix is a universal HW5 table.

### Parser calling convention

- H:1118–1132 and B `.text+0x28ce8,+0x28cfc,+0x28d14`: SP decreases 0x50,
  FP becomes SP+0x10, then format loads at FP+0x40 = **entry SP**. Ninth process
  argument is u32 stack data; first eight use argument registers. Format 1/2
  takes alternate path, other values ordinary path: this is not input validation.
- B `.text+0x28df8` masks EOS from w7 to one bit. Existing ordinary caller
  S:6035–6043 supplies true and format 0. Length pointers are outputs, not
  caller-provided capacities.
- B release `.text+0x28c2c` dereferences x0 before checking the loaded context;
  `0x28c6c` clears caller storage. Valid `&NULL` is a no-op; NULL storage or
  passing a context instead of `void **` is invalid. S teardown passes addresses
  of snapshots; aliases and concurrent use still need exclusion.

## Nested settings: arithmetic joined to real accesses

Missing definitions are now retained: D:70–139 supplies composer/core1-DM/LUT,
C `amdv_pq_config.h` is also acquired. It does **not** itself define those three
register/LUT types. S includes D before H. No fabricated register definitions or
legacy `dovi_setting_s` substitution is needed.

`O/check_static.py` is an explicit source-arithmetic worksheet, **not a C parser,
compiler sizeof/offsetof result or full module ABI proof**. Assumptions: LP64
pointers aligned 8, int/enum/u32 aligned 4, bool/u8 one byte, ordinary layout for
these structs. H's PQ header uses paired pack push/pop in separate types.
`private_info_s` is 0x68; composer is 173 u32 (0x2b4), DM1 27 u32 (0x6c), LUT
1280 u32 (0x1400); one `dovi_setting_video_s` is 0x1720.

| Settings member / source | Arithmetic offset / size | Module anchor |
| --- | --- | --- |
| Input header H:523–543 | num_input +0, num_video +4, enable_debug +0x10 | `0x3b80,+0x3b94,+0x3b9c` u32 loads |
| input[3], H:455–483,546 | +0x60, stride 0x68, total 0x138 | `0x3f70–0x3fb0` stride and valid load |
| input[i] composer pointer/count | +0x88/+0x90 + i×0x68 | `0x3e78–0x3f5c` three pointer/count pairs |
| input[i] metadata pointer/count | +0x98/+0xa0 + i×0x68 | Same instruction slice |
| input[i].p_hdr10_param | +0xc0 + i×0x68 | `0x4078` pointer load; `0x407c–0x40bc` u16 primaries and u32 maximum-luminance reads |
| core1[2], H:552 | +0x1a8, 0x2e40 bytes | `0x441c`, second core base `0x4434–0x4438`; clear size at `0x5140` |
| dm_reg2 / dm_reg3 / dm_lut2 | +0x2fe8 / +0x3048 / +0x30b0 | `0x4424,0x4450–0x4468` address formation |
| md_reg3 / hdr_info | +0x44b0 / +0x4cb4 | Metadata data address derived through saved base; HDR address `0x448c–0x4494`; complete metadata write proof remains open |
| ext_md / output_vsif | +0x4ce0 (52 bytes) / +0x4d14 (40 bytes) | `0x3b90–0x3ba0`, `0x44a4–0x44ac` |
| output_ctrl_data / length / type | +0x4d40 / +0x4d48 / +0x4d4c | Pointer load `0x4c74`; length store via ext_md base+0x68 at `0x4c88`; type address `0x4498–0x44a0` |
| content_info / reserved[128] | +0x4d50 / +0x4d54 | Source arithmetic only; full reserved access map assigned `c54.7` |
| Complete source structure | **0x4f58 = 20312 bytes**, alignment 8 | Conditional source result, not a claim every byte is consumed identically |

The HDR10 branch reads through `p_hdr10_param` without an intervening NULL check.
S:11063 supplies `&dv_inst[id].hdr10_param` for its populated video input; this is
an ownership/precondition obligation, not evidence that the normal rc1 caller
passes NULL. A new consumer must preserve it and validated instance indices.

`get_dolby_control_data:0xec8–0x116c` takes the output pointer from
`0x4c74`, checks it before its packet stores, and returns 28 or 31 for its two
explicit packet encodings (`0x110c/0x1120`), or -1 on missing output storage.
Those explicit stores/readback stay within 31 bytes, below S's 4096-byte output
allocation. **Narrow local bound only:** the helper first calls `GetMdsOutput`
with 2048 and traverses variable-length metadata records at `0xf9c–0xfc8`;
that internal traversal and all other output paths remain unproved. Return -1
is stored through the caller's u32 length field; no capacity negotiation or
universal successful-output bound follows. `c54.7` owns the full closure.

## Lifecycle and callback obligations

The [prior contract](mainline-module-contract.md) remains the detailed M01–M10
static parser account, now joined to exact rc1 S/H rather than nightly by name.
The table below covers every earlier settings/lifecycle edge and its next owner.

| Edges | New resolution / retained obligation | Owner |
| --- | --- | --- |
| C01 policy inputs, C02 per-input metadata | Header/stride/pointer anchors above; HDR pointee source and module widths agree locally. Range, unit, enum, all pointer lengths and frame association remain required | `c54.7`; frame join `c54.3` |
| C03 hardware tables, C04 output policy | Register definitions and several output bases resolved; no full commit_reg/serializer/reserved-field access proof or latch result | `c54.7`, hardware/HDMI `c54.4` |
| C05 output storage | Exact +0x4d40 pointer, 4096-byte allocation, narrow 28/31-byte helper result; internal metadata traversal still open | `c54.7`, lifetime `c54.9` |
| C06 reset/result | B branches on num_input=0 at 0x3b8c to distinct shared-state reset path; S:11109–11164 reset-then-control and 11221–11248 -2 retry remain. Not full rollback or fresh parser init | `c54.7`, `c54.10` |
| C07 frame/decode/display join | No module ABI proof substitutes for paired surfaces, latch or retire/drain | `c54.3` / `c54.4` |
| M01 allocations, M02 opaque fields | Existing byte checks pass: 1904+66626+334042 = 402572 requested bytes/context; owned bases versus borrowed pointers unchanged. Target allocation name differs; context readiness is not allocation success alone | `c54.8`, failure closure `c54.10` |
| M03 registration | S:14916 publishes table before allocations complete; 14941 publishes each parser before reset. NULL init/reset failure need not fail registration | `c54.9` |
| M04 map/unmap | S:2556–2583 replacement resets before publication; unmap:2632–2651 and force-unmap:2665–2707 use mutex/unpublish/RCU/release. Map's admission lacks module_installed test | `c54.9` |
| M05 reset/reuse | Fixed reset flag1 is not fresh init; EOS and selected stale state remain from prior instruction evidence. Source-only history witnesses needed | `c54.10` |
| M06 processing/borrows | S:6023–6044,6238–6259 holds RCU over callback. Stored input/output pointers survive in opaque context after return; no whole-callgraph asynchronous lifetime proof | `c54.9` / `c54.10` |
| M07 serialization | Parser frame_nr global plain accesses remain. New control evidence clears shared src_param (640), src_comp_metadata (3600), dm_metadata_buf (8192), cli_param (7468) at 0x3bbc/3bd0/3be4/3bf8 | `c54.9` |
| M08 unload/release | Unregister unpublishes parser snapshots and waits, but unlocks at S:15250 **before** freeing output buffer/clearing tables. Control calls are not covered by that parser RCU proof | `c54.9` |
| M09 malformed framing | Existing byte/arithmetic checks reproduce caller-constructible negative post-trim count and unsafe short/all-zero scans without executing the copy | `c54.10` |
| M10 outputs/errors | Composer8192/metadata1024 bounds remain conditional on internal serialization; caller rejects metadata==1024 after copy. Partial writes/statuses and output counts are not rollback | `c54.10`; control serialization `c54.7` |

S `amdv_control_path:10861–10908,11109–11155` checks ordinary state/table flags,
mutates shared settings and calls control without local parser RCU or
`dv_inst_lock`. Clearing `module_installed` cannot drain a call already admitted.
Unregister's unlocked tail also needs exclusion from remapping. Platform remove
S:18247–18266 snapshots parser pointers with raw dereference and no matching local
mutex. C `drivers/media/media_main.c:126–134` exits only videotunnel/vdetect/msync,
not Dolby. The [c54.9 follow-up](parser-control-lifetime.md) now resolves selected callers
and seed built-in selection, rejects simplistic IRQ-after-grace/remove witnesses,
and demonstrates conditional late-map/task-control histories. Effective runtime
identity and whole-consumer safety remain separate gates.

**Minimum safety requirements, not implemented architecture:** validated short-table
admission; rejection without mode mutation; initialize/reset before publication;
serialize same-context mutation and shared control globals; block new users and
drain parser **and control** calls before buffers/tables/code disappear. RCU is
reader-lifetime protection, not mutual exclusion or hardware completion.

## Precise resolving work

All four new tasks depend on `c54.2` and retain the original pins and source-only
execution boundary. They contain concrete evidence paths and acceptance criteria.

| Bead | Bounded work / completion evidence |
| --- | --- |
| `dovi-ko-reverse-eng-c54.7` | Complete settings-derived access map for multi_control_path 0x3af0–0x51fc and named commit_reg/init/update/control-data callees; close nested widths, reserved semantics, metadata/TLV/serializer bounds and partial-result handling |
| `dovi-ko-reverse-eng-c54.8` | Recover legacy CFI IDs/call sites/failure semantics, target KCFI and hardcoded canary/loader/PAC dependencies; complete target export/CPU-provider and ordinary-import caller audit. Establish lawful enforcing reconstruction/rebuild prerequisites or concrete incompatibility, never a bypass shim |
| `dovi-ko-reverse-eng-c54.9` | Complete scheduler/admission/removal callgraph and event-order proof for parser/control/global state; distinguish reachable repeated registration/remapping/unload schedules from local hazards; synthetic history checks |
| `dovi-ko-reverse-eng-c54.10` | Resolve exact ordinary-DOVI framing, safe read/copy preconditions, reset/EOS histories and parser serializer/partial-output limits using static slices and synthetic checks, never live-kernel malformed-input tests |

`c54.6` must supply generated config, `TSK_STACK_CANARY`, module/export identities
and compiler correspondence; this report does not trigger a build or device
attestation. `c54.5` can reconcile these findings with decode/display and queue
remaining work; it must not interpret this task's research closeout as a safety
or playback pass. Public source availability establishes neither vendor binary
redistribution rights nor a license for a reconstruction.

## Verification and limitations

O retains **57 successful source/API responses**, two retained 404 probes excluded
from source evidence, exact provenance and tool versions. Guessed K CPU/arm64ksyms
paths returned 404; discovery switched to retained tree/source references, not
alternate pins. Read-only `agnt doctor --json` recorded environment status; no
configuration repair or install followed. API and raw-body equality establish
server-reported correspondence/integrity, not independent signature authenticity.

`check_static.py` / `static-checks.json` verify module hash/table bytes, 26 literal
instruction words, entry-SP arithmetic and conditional nested-layout arithmetic,
with synthetic byte-order/alignment positive and negative checks.
`check_evidence.py` / `evidence-checks.json` verify all acquisitions, five critical
contents responses, C tree blobs and reused source anchors; a known empty Git
blob digest checks object hashing. Existing 4mk/w0i assertions retain their
bounded provenance. Two read-only peers supplied leads; report claims were
checked against primary source and fresh disassembly, not accepted by consensus.

`verification.md`, `final-checks.txt`, `report-checks.json` and independent review
retain final regression, link/hash/diff results and adjudication. No product tool
or public interface changed, so CONTRIBUTING's workflow remains unchanged.
Nix/uv build-install, compiled layouts/config/exports, whole-repository absence,
complete algorithm/CFI/serializer recovery and runtime/picture correctness were
not checked. Matching partial offsets and ordinary provider names cannot discharge
those remaining gates.
