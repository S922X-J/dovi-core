# Enforcing module host ABI and compiler boundary

Bead: `dovi-ko-reverse-eng-c54.8`. Checked: 2026-10-16 UTC.

## Current follow-up

[Compatibility/identity ledger](enforcing-host-compatibility-ledger.md), `c54.20`,
now reproduces nine accepted type-ID candidates, selects multi-parser signatures,
and joins packaged protection switches to source conditions. It separates
retained target-build evidence from missing generated ABI and resident identity,
with exact unexecuted requests G1–G5. Historical ownership/next-action rows below
remain provenance, not permission to repeat consumed acquisition/device passes.

## Result and scope

**No as-is enforcing integration route is established for the selected object.**
Its legacy CFI protocol is not target KCFI; its `vmalloc` relocation cannot invoke
an allocation macro; its canary access embeds `SP_EL0+0x648`. Generated target
layout, exports, type tags and compiler identity remain unavailable. Resolving
ordinary symbol names would not resolve these independent byte-host contracts.
This is a concrete incompatibility ledger, not proof that all possible lawful
reimplementations are impossible. [Port-planning NO-GO](mainline-integration-feasibility.md)
remains; no implementation or safety bypass is proposed.

New static closure: all ten accepted CFI IDs/jump slots, all 152 legacy slowpath
sites and their 147 indirect-call instructions, four caller type classes, fifteen
computed branches, and every direct string-format import. Two corrections to
[the parent report](mainline-abi-provider-resolution.md) matter:

- rc1 `__stack_chk_fail` **warns and returns**; target implementation panics.
- First init `snprintf` advertises 499 bytes where only eight remain in
  `chip_name`. The retained constant append fits; its size argument is not a
  generally valid capacity contract.

Recovery used only the requested `bd show c54.7` / `bd show c54.8` (full project
prefix implied) and referenced artifacts, not prior transcripts. Pins, device
and operating point remain unchanged. Only this report and documentation pointers
change; no product code, callers, tests, fixtures, config, exports or dependencies.
Private worksheets inspect bytes/source and synthetic arithmetic, never execute
the module. No build, compiler/install, binary acquisition, module load, firmware
execution, device, mount, deployment or push. Pictures and VDIN remain deferred.

## Evidence coordinates

| Key | Immutable identity / location |
| --- | --- |
| T | Linux `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`, `gregkh/linux` mirror |
| K | rc1 kernel `CoreELEC/linux-amlogic` `968a93c28223f72ff94e706eabb0277292bac878` |
| C | rc1 common_drivers `4dbe1c27ae176fde4c1cbef7506618fd7f62b976` |
| CE | rc1 `75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af` |
| B | `artifacts/8wj/module/5.15_2.6_dovi_patched_fix_fel.ko`, 471896 bytes; SHA-256 `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7` |
| A | Android metadata-named LLVM source `d9f89f4d16663d5012e5c09495f3b30ece3d2362`, **not attested effective compiler source** |
| P | `artifacts/dovi-ko-reverse-eng-c54.2/oracle/`; retained disassembly, source and acquisition manifest |
| Q | `artifacts/dovi-ko-reverse-eng-c54.1/oracle/`; rc1 source/config/toolchain metadata referenced by parent |
| O | `artifacts/dovi-ko-reverse-eng-c54.8/oracle/`; this task's acquisitions, worksheet and evidence |

T/K/C source coordinates below use paths inside those pinned repositories.
Retained bodies are `P/<key>-<path with / replaced by __>.body`; new T/A files
are in O, Android base64 responses have independently checked `.decoded` copies.
Q uses `kernel-` and `rc1-c-` prefixes. `O/acquisitions.json` records exact URL,
final URL/status, retrieval UTC, bytes, SHA-256, command and direct-response
`container_member: null`. Reused provenance remains in its original manifest.
`artifacts/8wj/evidence/elf-inventory/readelf.txt` supplies retained ELF coordinates;
worksheet independently parses B's sections, symbols and RELA entries.

Unless qualified, instruction addresses are **`.text` offsets**, file base
`0x28000`. Init/exit file bases are `0x54548`/`0x54654`; `.rodata` is `0x1820`,
`.data` is `0x40`. Static instructions are not observations of execution.

## Legacy CFI: exact accepted entries and failure behavior

`__cfi_check`, `0x0–0x1bc`, compares a 64-bit x0 ID, then requires x1 to equal
one singleton jump-slot address. Unknown ID or unequal address tail-branches to
`__cfi_check_fail`, moving diagnostic x2 to x0. IDs used only as signed search
pivots are not additional accepted types. Each slot is a four-byte relocated
branch, not a KCFI type record.

| Accepted ID (hex u64) | Slot | Branch target / body offset |
| --- | --- | --- |
| `f5d57d915c360469` | `0x1c4` | `cb_content_info`, `0x3a48` |
| `7e04a0fb7ad8bcd5` | `0x1c8` | `cleanup_module`, `.exit.text+0` |
| `02b3a43e29242445` | `0x1cc` | `init_module`, `.init.text+0` |
| `7b5a69ddf10aeff9` | `0x1d0` | `multi_control_path`, `0x3af0` |
| `1d2e516d94828ddf` | `0x1d4` | `metadata_parser_init`, `0x288f8` |
| `84f2748d3e3cd4d3` | `0x1d8` | `metadata_parser_process`, `0x28ce4` |
| `34d1c2fe15049aef` | `0x1dc` | `MemAssignCbFunFc`, `0x13680` |
| `a22e3a02efa19cb4` | `0x1e0` | `metadata_parser_release`, `0x28c1c` |
| `f18e3b0fcc3d3246` | `0x1e4` | `metadata_parser_reset`, `0x28c80` |
| `f7247573865c0423` | `0x1e8` | `md_parser_evt_handler_cb.7eb25838787e554b25c80c289215fd35`, `0x28a6c` |

At `0x1ec–0x234`, NULL diagnostic traps (`brk #0x5502`). Non-NULL diagnostic
byte greater than four returns. Bytes 0–4 index five zero bytes at `.rodata+0`,
so all select `0x22c`: pass zero vtable argument, call imported
`__ubsan_handle_cfi_check_fail_abort`, then **trap even if it returns**.
Thus an empty abort handler is not equivalent to every failure succeeding.
Conversely, empty **slowpath** handling can return directly to a caller's BLR.

### Every indirect caller, not only exported callbacks

`O/host-checks.json` contains each slowpath offset, literal ID, function, x1 target
register, setup instructions and continuation to BLR. All **147 BLRs** are covered
by **152 slowpath sites**; shared continuations explain the unequal totals.
This is coverage and local continuation recovery, not a whole-program dominance
proof, proof of reachability or proof that pointers cannot change concurrently.

| Caller ID | Slowpath sites | B diagnostic type spelling / role |
| --- | ---: | --- |
| `f5d57d915c360469` | 2 | `void (unsigned char, unsigned char, unsigned char, unsigned char)`; content callback |
| `f7247573865c0423` | 6 | `void (void *, enum _dv_md_parser_evt_e_, struct _timestamp_s_ *, struct rpu_data_header_s *, struct vdr_rpu_data_payload_s *, int, struct vdr_dm_data_payload_s *, int, int)`; parser event callback |
| `69cb7240b75618e2` | 136 | `int (const char *, ...)`; diagnostic callback |
| `789936d4dd313e00` | 8 | `void (rpu_print_severity_t, unsigned int, char *)`; diagnostic callback |

The last two IDs have **no accepted target in B's ten-entry checker**. An active
call needs a correctly typed externally supplied target and an enforcing lookup,
not an unchecked return. Null-guarded or normally unused diagnostics still count
as compiled edges. No claim that all are reached through ordinary rc1 inputs.

Content calls `0x3590/0x36a8` first compare the target against the local
`__typeid__ZTSFvhhhhE_global_addr` slot; mismatch invokes slowpaths
`0x3764/0x3788`, whose return branches resume argument setup. Event calls similarly
use the local long-form type symbol or slowpath. Diagnostic-only external classes
use slowpath checks before calls. All site pairs appear in the appendix.

Of 152 sites, 122 have a diagnostic-object relocation within the literal-ID setup;
worksheet checks their kind byte is four and extracts their type descriptor.
Thirty carry diagnostics through registers or earlier setup; their instruction
slices are retained, **not promoted to fully recovered diagnostic locations**.
All four type classes have directly recovered descriptors. A typedef spelling
alone does not recover its underlying type or hash input.

The other fifteen register branches are table-based local dispatch, not additional
BLR calls: `0x228,0xdf0,0x186c,0x4e40,0x677c,0x1cdec,0x1d5e4,0x1dee0,0x1f604,
0x1f6d4,0x20abc,0x23d9c,0x23dcc,0x23e80,0x24a60`.
`O/branch-slices.txt` retains index/load/ADR/add/BR evidence. This classification
does not prove surrounding parser bounds; those remain separate obligations.

## Compiler/type lowering: observed protocol versus build identity

The [rc1 source stack](rc1-effective-source-stack.md) identifies Android prebuilt
metadata 10087095/Clang17.0.2, manifest LLVM revision A and build-scripts revision
`8443a75fcd5c80245b194f6510b98a11098fe7fe`. B's `.comment` matches that banner.
Its source-info file also lists an upstream base plus patches. **Neither banner
nor metadata proves the exact effective patched compiler or module invocation.**
No target compiler revision is bound; assigning Android's compiler to T would
fabricate evidence.

New pinned source narrows the protocol comparison:

| Boundary | Exact source observation | Consequence |
| --- | --- | --- |
| Legacy type ID | A [CodeGenModule.cpp](https://android.googlesource.com/toolchain/llvm-project/+/d9f89f4d16663d5012e5c09495f3b30ece3d2362/clang/lib/CodeGen/CodeGenModule.cpp?format=TEXT):1714–1719,6931–6959; `llvm/Support/MD5.h:46–48,109–117` | Strip exception specification, canonical-type metadata, externally visible mangled type name; little-endian low64 of MD5. Nonexternally-visible metadata may instead be distinct |
| Call-site options | A `clang/lib/CodeGen/CGExpr.cpp:5367–5402`; `CodeGenModule.cpp:6966–7001` | Optional pointer generalization changes metadata. Diagnostic kind/location/type and 64-bit ID are passed to cross-DSO path; do not guess flags from source signatures |
| Checker lowering | A `llvm/lib/Transforms/IPO/CrossDSOCFI.cpp:61–152`; `LowerTypeTests.cpp:1181–1204` | i64 type collection, aligned4096 checker, per-ID type test and fail call; ARM64 jump entries four bytes, eight with relevant BTI attribute |
| Candidate KCFI hash | A `CodeGenModule.cpp:1721–1733,2355–2403` | u32 from xxHash64 of mangled type, emitted `kcfi_type` and `__kcfi_typeid_*`; not legacy MD5 truncation |
| Candidate ARM64 KCFI call | A `llvm/lib/Target/AArch64/AArch64AsmPrinter.cpp:326–424` | Load target tag at `-(4 + 4×prefix_nops)`, compare expected u32, BRK immediate encodes expected-type and target registers on mismatch |
| Target selection/flags | T `arch/Kconfig:918–996`; [Makefile](https://raw.githubusercontent.com/gregkh/linux/a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea/Makefile):1120–1137 | `-fsanitize=kcfi`, conditional integer normalization and arity flags. Normalization explicitly changes ABI; `CFI_CLANG` is transitional config, not legacy runtime support |
| Target trap behavior | T `kernel/cfi.c:12–29`; `arch/arm64/kernel/traps.c:1021–1045`; `arch/arm64/include/asm/brk-imm.h:34–40` | u32 type and target extracted from registers; nonpermissive BUG path versus permissive WARN/continuation. Legacy `brk #0x5502` is not this KCFI protocol |

Two retained `__typeid_*_global_addr` mangled symbols independently reproduce
content/event IDs via MD5; this joins bytes to A's source rule without running a
compiler. It does **not** reconstruct all ten mangled inputs or newer target
normalization/arity lowering. Exact effective producer/consumer compiler sources,
flags and emitted tags are missing artifacts assigned below, not silently
replaced by this metadata-candidate comparison.

K `Makefile:1061–1075` requests legacy CFI, cross-DSO, noncanonical jump tables
and diagnostic failure mode when configured; `arch/Kconfig:739–772` requires
Clang LTO. Seed LTO_NONE and disabled CFI are explained by K
`kernel/module.c:108–117` empty legacy exports. With CFI enabled, K
`kernel/cfi.c:285–363` performs kernel/module checker lookup (shadow optional),
but `:19–43` includes `cfi_no_warn=1` under AMLOGIC_MODIFY and a permissive abort
stub. These are explanations, **not allowed port mechanisms**. An enforcing
host must reject unknown targets/mismatched types and keep checker/code lifetimes
valid across unload; returning unchecked fails that requirement.

A target KCFI caller cannot interpret B's branch slots as compiler-emitted tag
prefixes. Except the first slot, the preceding word is another branch instruction;
the first is preceded by `brk #1`. Direct entry at a body instead also changes the
legacy accepted address. Numeric coincidence would not constitute a type ABI.
No relabeling, CRC override, force-load, CFI disabling or permissive replacement
resolves both directions of this boundary.

## Loader, task canary and return protection

| Dependency | B / pinned-source evidence | Required evidence or constraint |
| --- | --- | --- |
| Module object layout | B `.gnu.linkonce.this_module` size `0x400`; init relocation `+0x178`, exit `+0x3d0`; T `kernel/module/main.c:2135–2169` | One allocated content-bearing module section of exact built `sizeof(struct module)`, plus correct member offsets. No target size inferred from source |
| Init/exit indirection | B eight-byte `__cfi_jt_init_module` / `__cfi_jt_cleanup_module` objects; K `kernel/module.c:4654–4711` | K dereferences pointer objects and substitutes slot addresses. T `include/linux/module.h:130–144`, `arch/arm64/kernel/module.c:484–519` do not supply that legacy translation |
| CRC/version | B17 version records; `module_layout=0x4bcc9336`; T `kernel/module/version.c:13–104` | Recorded mismatch fails; absent provider CRC or named version can be accepted. Release prefix may be ignored when CRCs apply. Neither equal version banners nor loader acceptance proves ABI |
| Vendor mismatch tolerance | K `kernel/module.c:1268–1323` | `ignore_check_version=1` is gated by CONFIG_AMLOGIC_BGKI_DEBUG_MISC, enabled in retained seed. Not a permitted compatibility solution |
| Task identity / canary | B `0x3b14–0x3b1c,0x5148–0x5158`; T `arch/arm64/include/asm/current.h:17–24` | SP_EL0 must refer to current task with initialized live canary at **0x648**. Wrong offset may silently undermine checking, not necessarily fault immediately |
| Generated offset | T/K `arch/arm64/kernel/asm-offsets.c:41/43`; T `arch/arm64/Makefile:71–79`, K same:56–64 | `TSK_STACK_CANARY=offsetof(task_struct,stack_canary)` feeds compiler flag. Need effective generated value, task layout and switches; no source-only numeric target assertion |
| Stack failure | K `kernel/panic.c:752–765`; T same:1193–1212; B50 call relocations | K warns/returns, T panics. Compiler expects failure path not to resume normal execution; never copy returning handler as adaptation |
| PAC | B `PACIASP/AUTIASP`, e.g. `0x3af0/0x517c`; T/K ARM64 Makefiles; T `arch/arm64/include/asm/pointer_auth.h:51–70,143–152` | Actual CPU capability, key initialization/switching and selected signing policy required; instruction presence alone is not effective protection |
| BTI/relocations | Four-byte branch slots; T ARM64 module relocation/finalization source | Entry landing-pad policy, page attributes, branch range/PLT handling and linker-produced relocations must agree. No BTI enable/disable recommendation from these bytes |

K Makefile:849–856 additionally gates ordinary stack-protector flag selection with
`!CONFIG_AMLOGIC_STACKPROTECTOR`. Seed `STACKPROTECTOR_STRONG=y` alone therefore
cannot establish effective compile flags. ELF AArch64 identity, LP64 arguments,
endianness, enum/typedef widths, ninth parser argument at entry SP and callback
extent remain ABI conditions, not conclusions from an image filename.

## I01–I16: providers and caller requirements

Parent report retains exact provider source coordinates. This table adds a full
ELF imported-branch census; counts include direct CALL26/JUMP26 relocations only,
not all possible asynchronous or indirect use. L01 is the version/layout edge
above, not a seventeenth undefined function.

| Edge / import | Sites | Concrete requirement |
| --- | ---: | --- |
| I01 `memcpy` | 27 | Readable source, writable destination, nonoverlap and representable unsigned count; kernel provider cannot repair signed-length errors |
| I02 `memset` | 38 | Exact live writable span; selected clearing is not whole-state reset |
| I03 `strlen` | 2 | NUL within live storage; both init strings recovered below |
| I04 `sprintf` | 7 | Explicit output bounds below; no capacity argument |
| I05 `snprintf` | 2 | Correct remaining capacity and would-have-written return handling; first size overstates object |
| I06 `vmalloc` | 3 | T exports **`vmalloc_noprof`**, not binary-name `vmalloc`; source hook expansion and GFP_KERNEL/sleep/NULL semantics required |
| I07 `vfree` | 6 | Owned base, not borrowed/interior pointer; NULL no-op; NMI forbidden; possible sleeping; separate user drain |
| I08 `_printk` | 68 | Valid format and variadic arguments; logging cannot validate preceding reads or recover execution |
| I09 `dump_stack` | 25 | Diagnostic only, not synchronization/recovery |
| I10 `__stack_chk_fail` | 50 | Fail closed, correct task canary; vendor and target failure semantics differ |
| I11 `__cfi_slowpath_diag` | 152 | Enforcing legacy checker lookup/type/lifetime protocol, absent from inspected target providers |
| I12 `__ubsan_handle_cfi_check_fail_abort` | 1 | Legacy diagnostic contract; returning still reaches local trap in B |
| I13 `get_meson_cpu_version` | 1 | Actual initialized identity byte, selector/readiness/error semantics |
| I14 `get_cpu_type_from_media` | 1 | Genuine media-ID publication; zero means unavailable, not forged G12B |
| I15 `register_dv_functions` | 1 | Full consumer, validated table extent, initialize before publication |
| I16 `unregister_dv_functions` | 1 | Close admission, serialize/drain parser and control users before freeing code/data |

### Allocation and ordinary-memory calls

T `mm/vmalloc.c:4198–4203`, `include/linux/vmalloc.h:150–151` and new
`include/linux/alloc_tag.h:254–271` close the source-macro distinction:
`alloc_hooks` supplies a call-site allocation tag, conditionally saves/restores
accounting context around the allocation, and returns the allocation result.
A precompiled relocation cannot expand this macro. Required allocator semantics
remain virtually contiguous, GFP_KERNEL, sleepable context, failure handling and
ownership; neither an alias nor a wrapper is implemented here.

B `0x28910,0x28944,0x28994` requests1904+66626+334042=402572 bytes/context,
checks each result before clear/use, and has failure cleanup at
`0x289c0,0x289d8,0x289e4`; normal release frees at `0x28c40,0x28c58,0x28c68`.
Release requires valid `void **`: `0x28c2c` dereferences storage before checking
its contents. `&NULL` and NULL storage are not equivalent. Neither allocator
success nor `vfree` supplies consumer serialization (`c54.9`).

No global copy-safety pass: [control bounds](control-settings-access-bounds.md)
retain the fixed1800-byte composer-copy precondition (`0x4614`), signed TLV copies
(`0x47c8/0x4da0`), and prevalidation clear (`0x3d98`). Parser push `0x1f5ac` and
output copies `0x28b30/0x28b9c` require framing/producer-length proofs (`c54.10`).
Control producer/serializer closure remains `c54.18`. Matching memory-operation
calling shapes does not discharge any of them.

### All string-format imports

B init `+0x20/+0x34` calls `strlen` on `dv_sign` (512-byte symbol, initial
length13) and `chip_name` (20-byte symbol, initial length12). Init `+0x7c`
passes `chip_name+12`, size499, format `%s`, literal `s6`: actual append is three
bytes including NUL, final object use15/20. **Constant-dependent containment,
not capacity-correct API use.** Init `+0xd0` appends to `dv_sign+13`, size498,
format ` %s %s%s`; retained chip/version/stamp yield final length106 plus NUL.
Both formatting returns are ignored. Only this initial retained-content case is
proved, not arbitrary mutation or repeated initialization.

All seven `sprintf` formats contain one `%d`. The first three use byte-derived
level0–255; next three constants8/4/5; last a byte-derived RPU ID. Recovered
256-byte stack spans contain these writes, including NUL:

| Call | Format | Maximum bytes |
| --- | --- | ---: |
| `0x23de8` | `Found level %d extension in payload 1` | 39 |
| `0x23e24` | `Found level %d extension in payload 2` | 39 |
| `0x23ee8` | `Found more than one L%d extension level` | 41 |
| `0x25b20` | `Found more than %d L2 trims\n` | 28 |
| `0x265f8` | `Found more than %d L10 trims\n` | 29 |
| `0x26c08` | `Found more than %d L8 trims\n` | 28 |
| `0x278c4` | `RPU ID %d not available` | 25 |

Span anchors: `0x23b54–0x23be8` SP+0x30..0x12f; `0x249c4–0x24a44` and
`0x27874–0x278c0` SP+8..0x107. Surrounding bitstream reads and subsequent callback
lifetimes remain separate. `_printk`'s complete formatting/read provenance is not
claimed from these seven bounded `sprintf` calls.

### Genuine CPU identity and bounded export search

C `drivers/cpu_info/cpu_info.c:30–62` exposes a zero-initialized media cache and
an unsigned-byte getter. Before initialization the latter logs/dumps and returns
`0xff`; invalid selector returns0. Its probe `:119–170` requires `cpuinfo_cmd`,
SMC output shared memory, mutex-protected successful SMC response/version2, copies
16 bytes, then sets readiness. CPU levels major/minor/package/misc are0/1/2/3
(C media `cpu_version.h:75–96`).

C `drivers/media/common/arch/registers/register_map.c:71–73,218–219,839–899`
selects G12B DT match data and publishes **0x29** after codec-I/O setup. That
publication is not proof of successful mapping of every resource; source error
paths/resource invariants and real probe ordering still matter.

T `drivers/soc/amlogic/meson-gx-socinfo.c:19–25,41,81,98–115,158–223` instead reads
AO-secure syscon register0xe0: major bits31:24, package23:16, minor15:8,
misc7:0. It rejects missing/disabled/no-chip-ID nodes, syscon/read failures and
zero ID, then publishes SoC attributes at device initcall. Table major0x29 and
package0x40/mask0xf0 identify **G12B/S922X**, not S922X-J entitlement or byte-for-byte
SMC equivalence. `MESON_GX_SOCINFO` selection is in new T Kconfig:21–28/Makefile:4.
Selected board includes w400→g12b→g12→g12-common; common `:2047–2051` declares the
compatible syscon and `amlogic,has-chip-id`. These are source prerequisites, not
observed register values or installed DT identity.

B `0x5114–0x5134` calls media getter, falls back to byte getter selector0 on zero,
and compares to **0x48 (S6)**. Selected patched bytes NOP/branch both routes to
`0x5148`; canary comparison overwrites flags before return of saved w21. CPU result
is not an operative success predicate in this slice. Provider calls/side effects
remain; neither this patch nor string `s6` authorizes spoofing CPU identity.

The bounded search covers all successfully retained non-API T bodies in P and O,
including allocator, CFI, loader, ARM64 libraries, export macros, Amlogic SoC
provider/Kconfig/Makefile and selected identity DT chain. No direct legacy CFI,
CPU-cache or Dolby consumer export was found there; allocation source exports
`vmalloc_noprof`. This is a reproducible bounded negative, **not whole-Linux-tree
absence or generated export availability**. The source file manifest and exact
search matches are retained in `O/provider-search.json`.

## Lawful route prerequisites and missing-artifact ownership

A lawful rebuild/reconstruction is only a **conditional future route**, not an
available deliverable. It needs authorized source or independently lawful
reconstruction inputs, correct target-generated ABI and compiler lowering,
fail-closed type checking, real CPU identity, correct memory/lifetime contracts
and all decode/display gates. Public source access or possession of B does not
grant vendor-source/rebuild/redistribution rights. Do not label B open source.

| Missing artifact / proof | Owner and exact next evidence |
| --- | --- |
| Effective rc1 and target config, generated task/module offsets, export/CRC tables, installed kernel/DT/module identities | `c54.6` build-provenance lineage; `c54.17` approved-record acquisition. Obtain `.config`, generated asm offsets/headers, `Module.symvers`, linked ELF/maps and identity joins; no build fabricated here |
| Exact module producer, effective patched LLVM sources, build flags/wrappers/linker; actual target compiler and emitted tags | Same `c54.6`/`c54.17`. Bind compiler/member digests and invocation records, Android patch composition; compare ten accepted signatures and four caller classes under actual mangling/normalization/arity rules. Metadata candidate A is not a substitute |
| Lawful complete source/rebuild or reconstruction-input authorization | `c54.6`/`c54.17` record acquisition, `c54.5` integration gate. Obtain explicit rights and provenance; absent authorization means no implemented route |
| Genuine SMC/AO identity correspondence and readiness at selected board | `c54.17` identity records; `c54.9` admission/probe order; retain exact CPU-provider/DT sources above. No S922X-J inference from generic S922X label |
| Consumer callback types/extent, incoming and outgoing enforcing call coverage, unload/code lifetime | `c54.9`; compare complete caller declarations/emitted boundary and prove admission/exclusion/drain. B's147-BLR census is not caller-side build proof |
| Parser framing/borrowed buffers and control producer/serializer safety | `c54.10` / `c54.18`, using referenced bounds report; no allocator or symbol shim can satisfy these |
| Effective PAC/BTI/canary/runtime enforcement and device behavior | `c54.6`/`c54.17` generated/capability records, then separately approved verification under `c54.5`; no device test authorized here |

No unchanged-object route is supplied: source-name adaptation alone fails the
compiler/loader boundary. No universal impossibility claim is made about future
authorized redesigned hosts, nor is such a host approved. An actual target-native
rebuild would be a new object, requiring fresh evidence rather than inheriting
this object's hash-bound conclusions.

## Verification and limits

`O/check_host.py` / `host-checks.json` bind all41995 retained instruction words to
B, parse actual ELF relocations, enumerate ten accepted slots,152 slowpaths/147
BLRs/four caller IDs and all16 imports. They check two symbol-spelled MD5 IDs,
all string bounds above, and synthetic positive/negative endian/literal/string
cases. This is a fixed research worksheet, not a general ELF/disassembly parser,
compiler, vendor harness or formal CFI verifier. Register-carried diagnostic
locations, all source typedef encodings and whole-program reachability remain
explicit limits. Worksheet development caught ELF section-symbol naming and
nonlocal diagnostic-setup assumptions; neither was hidden as a successful proof.

`O/acquisitions.json` retains26 new public source responses, including7 Android
encoded source/header bodies; checks rehash57 reused plus26 new responses and
recheck decoded equality. This establishes retained integrity/server correspondence,
not independent signature authenticity. Two read-only peers supplied leads;
stack-failure, format-capacity and type/loader claims were checked against primary
bytes/source. REA was unavailable; evidence is ordinary static tooling, not REA
runtime output. `verification.md` records final checks and review adjudication.

Offline tests and local evidence checks cannot establish generated ABI, effective
CFI/PAC/BTI, safe concurrency, valid-input reachability, playback or release
readiness. Nix/uv build-install and all vendor/device execution remain NOT VERIFIED.

## Appendix: complete slowpath → BLR ledger

All offsets below are hexadecimal `.text` coordinates. Each pair is one slowpath
relocation and its recovered returning continuation. Full setup/type/diagnostic
records remain in `O/host-checks.json`; multiple slowpaths may share one BLR.

**`commit_reg` (2 sites)**

`3764→3590`, `3788→36a8`.

**`dv_md_parser_init` (2 sites)**

`18c98→18ca4`, `18ce0→18cf8`.

**`dv_md_parser_process_user_data_registered_itu_t_t35` (3 sites)**

`18e70→18e7c`, `18f84→18f30`, `19030→18fd8`.

**`dv_md_parser_process` (4 sites)**

`192f0→19230`, `19314→192c8`, `1933c→19114`, `19360→1918c`.

**`validate_spatial_filter` (2 sites)**

`197b8→197c0`, `197dc→197f4`.

**`validate_level` (6 sites)**

`198dc→19940`, `1992c→19940`, `199cc→199e4`, `19a3c→19940`, `19a8c→19940`, `19ad8→19940`.

**`validate_profile` (1 site)**

`19f68→19f70`.

**`validate_dm_payload` (17 sites)**

`1a078→1a098`, `1a0e4→1a104`, `1a144→1a164`, `1a1bc→1a1e8`, `1a234→1a254`, `1a290→1a2b0`,
`1a2ec→1a30c`, `1a354→1a378`, `1a3c4→1a3e8`, `1a438→1a464`, `1a4a8→1a4cc`, `1a518→1a524`,
`1a564→1a584`, `1a5d4→1a5f8`, `1a63c→1a660`, `1a6a0→1a6c0`, `1a754→1a770`.

**`validate_composer_config` (78 sites)**

`1a810→1a834`, `1a880→1a8a4`, `1a8f0→1a914`, `1a964→1a988`, `1a9cc→1a9f0`, `1aa3c→1aa5c`,
`1aa9c→1aac0`, `1ab0c→1ab2c`, `1ab6c→1ab90`, `1ac10→1ac2c`, `1ac9c→1acb8`, `1ad28→1ad44`,
`1ad84→1ada4`, `1addc→1adfc`, `1ae38→1ae58`, `1aeb8→1aed0`, `1af34→1af4c`, `1afb0→1afc8`,
`1b05c→1b07c`, `1b0bc→1b0e0`, `1b120→1b140`, `1b180→1b1a4`, `1b1e4→1b204`, `1b244→1b268`,
`1b2a8→1b2c8`, `1b300→1b320`, `1b394→1b3b0`, `1b3f0→1b418`, `1b490→1b4ac`, `1b4ec→1b514`,
`1b558→1b578`, `1b5b8→1b5d8`, `1b618→1b638`, `1b678→1b69c`, `1b6e0→1b70c`, `1b74c→1b778`,
`1b7bc→1b7e8`, `1b84c→1b864`, `1b8a8→1b8cc`, `1b904→1b920`, `1b964→1b988`, `1b9c0→1b9dc`,
`1ba20→1ba44`, `1ba8c→1baac`, `1baec→1bb0c`, `1bb54→1bb78`, `1bbb8→1bbd8`, `1bc18→1bc38`,
`1bc7c→1bca0`, `1bcdc→1bcfc`, `1bd38→1bd58`, `1bdb0→1bdd4`, `1be14→1be34`, `1beb0→1bed4`,
`1bf10→1bf30`, `1bf98→1bfb8`, `1bff4→1c014`, `1c058→1c078`, `1c0bc→1c0e8`, `1c12c→1c158`,
`1c1cc→1c1e8`, `1c228→1c250`, `1c2c8→1c2e4`, `1c324→1c34c`, `1c3c4→1c3e0`, `1c420→1c448`,
`1c4c0→1c4dc`, `1c51c→1c544`, `1c5bc→1c5d8`, `1c618→1c640`, `1c6b8→1c6d4`, `1c714→1c73c`,
`1c7b4→1c7d0`, `1c810→1c838`, `1c8b0→1c8cc`, `1c90c→1c934`, `1c9ac→1c9c8`, `1ca08→1ca30`.

**`dump_rpu_buffer_info` (7 sites)**

`1f884→1f890`, `1f8b4→1f8c0`, `1f8fc→1f90c`, `1f940→1f94c`, `1f970→1f97c`, `1f9b8→1f9c4`,
`1f9f8→1fa04`.

**`rpu_decoder_process_buffer` (5 sites)**

`1fafc→1fb1c`, `1fb4c→1fb70`, `1fca0→1fcc4`, `1fd64→1fd70`, `1fda4→1fdc8`.

**`rpu_payload_read` (8 sites)**

`22008→22028`, `22064→22084`, `220b8→220dc`, `22114→22138`, `22170→22190`, `221c8→221ec`,
`22248→2226c`, `222a4→222c8`.

**`dm_data_payload_read` (6 sites)**

`223ac→223c0`, `225b0→225d4`, `23604→23618`, `23650→23674`, `236ac→236d0`, `23728→2374c`.

**`ext_blocks_read` (4 sites)**

`23e48→23e58`, `23f0c→23f1c`, `24094→240f0`, `240d8→240f0`.

**`ext_block_payload_read` (2 sites)**

`25b44→25b54`, `26c2c→26c3c`.

**`rpu_header_read` (4 sites)**

`27234→27244`, `2749c→274b0`, `2760c→27618`, `278e8→278f8`.

**`rpu_data_chroma_resampling_filter_1D_exp_read` (1 site)**

`288cc→288ec`.
