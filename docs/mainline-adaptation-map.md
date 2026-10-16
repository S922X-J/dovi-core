# Same S922X-J, new mainline kernel: responsibility map

Bead: `dovi-ko-reverse-eng-9px`. Date: 2026-10-15.

## Current decision — 2026-10-16

[Independent readiness review](mainline-feasibility-readiness.md) upholds
**NO-GO for port planning**. The bounded source-only dossier is complete, not a
feasible or measured playback port. [Approved baseline](mainline-target-baseline.md)
selects Linux v7.2.11 at `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`, ARM64
defconfig and AM6 DTS seeds, and the user-reported installed 5.15 Piers rc1
reference. Acquired nightly sources and historical 4.9 evidence remain separate.
[Current contract reconciliation](mainline-contract-reconciliation.md) joins all
seven rows and six DB boundaries; concrete provider findings replace blanket
unknowns. Enforcing ABI, producer/failure safety, paired surfaces, physical
completion, transport and generated/resident identity still block integration.

[Source-identity intake `ujf`](mainline-source-intake.md) now verifies all seven
files and corroborates the original pins under broad related-retrieval approval.
rc1 common_drivers differs from retained nightly; media_modules-aml shares its
base pin, not proven build/runtime identity. Source composition and provider
comparison have since advanced; the reconciliation assigns exact residual slices
to c54.20–c54.29 and existing c54.19. No new per-file source retrieval approval
is needed; binary/device gates remain separate. No implementation backlog, build
or runtime work follows. Pictures and VDIN remain deferred.

Sections below preserve the 9px historical map and its then-unselected baseline
and proposed next gate; current selection and readiness above supersede those
status statements, not source observations.

## Historical decision and scope

**First integration milestone: the same S922X-J hardware on one named mainline
kernel.** Retain the user's working premise that supported valid inputs on the
matching vendor stack receive correct Dolby behavior. Defer reference pictures
and VDIN work; their unresolved gates do not prevent this offline dependency map,
but still prevent a claim of demonstrated FEL equivalence.

The smallest credible route is to preserve the hardware-backed pipeline and
its metadata/control semantics, adapting only the interfaces required by the
selected target. **A replacement for 16 imported symbols is not a playback port.**
The callback provider owns a much wider decoder, buffer, display and hardware
integration. Whether its reusable subset is small remains unproved.

This is a source-backed responsibility map and proposed integration route, not
kernel patches, a recovered C implementation, a safe binary-loading recipe or a
mainline capability audit. No exact mainline revision/config is selected, so no
mainline feature is labelled absent or usable here. No downloads, vendor execution,
device actions, builds/install or push occurred.

## Keep three identities separate

| Evidence set | Identity | Permitted inference |
| --- | --- | --- |
| Acquired module/image | AArch64 `5.15_2.6_dovi_patched_fix_fel.ko`, SHA-256 `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`; image Linux 5.15.196, CoreELEC `cce45f9617843a3b5a1a6bcc748ed1b81ed9a614` | Static imports, relocations and callback prefix apply to these bytes, not the installed module [E1–E2] |
| Installed reference inventory | Reported AM6B+/G12B, CoreELEC 21.3 nightly `ae568d46f2c86d346294f4527cdde022acdcb7a0`, kernel 4.9.269; on-disk `/flash/dovi.ko` SHA-256 `5ffe2348b2e12d682543d275f7282fb43aedfdcc7aaa8339d229ddca6abd130b` | File hash is not loaded-byte attestation. Module was not acquired; its imports, ELF layout and callback table have not been inspected [E3] |
| Proposed target | Same physical S922X-J; mainline commit/config/DT, firmware and output mode unselected | Hardware identity narrows the problem; it does not establish driver, firmware, ABI or access compatibility |

5.15 source pins: common_drivers `8a89a9aae1cb7c7993cc20b943491af435b31801`
(C), media_modules-aml `c15aebb1ac93028d0aceadf8f35dda2204d33424` (M).
Installed-build recipe source: linux-amlogic
`0241805fd0dc6ef5d0ab17d5dcd58e1eb75a0d13` (K), media_modules-aml
`60561618f2bf154c1438d3c790b625ff01f215c3`. Recipe correspondence is not a
reproducible build or running-byte proof [E3–E4].

## Direct binary boundary versus transitive stack

The retained complete ELF inventory has **16 named undefined symbols**. Its
17 version records additionally include `module_layout`, a loader ABI record,
not a seventeenth named undefined function [E1–E2].

| Direct import group | Exact symbols | Port obligation |
| --- | --- | --- |
| Memory, strings, diagnostics | `memcpy`, `memset`, `strlen`, `sprintf`, `snprintf`, `vmalloc`, `vfree`, `_printk`, `dump_stack` | Preserve allocation, error and calling semantics; names alone do not establish context/lifetime safety |
| Toolchain/runtime | `__stack_chk_fail`, `__cfi_slowpath_diag`, `__ubsan_handle_cfi_check_fail_abort` | Resolve actual compiler/CFI ABI; no success-return stubs or safety-check bypass |
| Platform identity | `get_meson_cpu_version`, `get_cpu_type_from_media` | Preserve the applicable hardware selection semantics; do not spoof another chip |
| Driver registration | `register_dv_functions`, `unregister_dv_functions` | Supply the correct table consumer, state/lifetime contract and full downstream pipeline |

`.modinfo` names `amlogic-cpuinfo,aml_media`; the acquired image lists their
providers as built in [E1–E2]. These are packaging/provider observations, not two
portable libraries that exhaust the dependencies. No named decoder, firmware,
DMA-BUF, V4L2, DRM or HDMI function appears in this undefined-symbol list. That
bounded negative observation does **not** imply those services are unnecessary:
frame and hardware responsibilities enter through the registered driver.
It also does not prove absence of all hardware-specific logic inside the blob.

`DV_func` is 96 bytes, with `multi_control_path` at +0x38 and parser
init/reset/process/release at +0x40/+0x48/+0x50/+0x58. Legacy parser/control slots
are null. The C header is 112 bytes; HW5 fields +0x60/+0x68 lie outside the object.
The expected first STB2.6 branch avoids them, but an alternate registration path
reads +0x60 before testing HW5 hardware. Preserve the short-table hazard [E2].
The ninth process argument, pointer-to-pointer release and nested
`m_dovi_setting_s` layout require exact ABI validation, not legacy-name matching.

K's retained 4.9 `register_dv_functions` selects `control_path` or
`tv_control_path` [S6]. It does not implement the acquired blob's multi branch.
This source distinction rules out treating the same registration symbol name as
an interchangeable interface; it does not recover the unacquired 4.9 blob's ABI.
In the 5.15 image 15/17 CRCs match; `module_layout` and `__stack_chk_fail` differ.
The observed mismatch override is not compatibility evidence or a recommended
porting mechanism. Full nested layouts, toolchain behavior and callback lifetime
remain open even where CRCs agree [E2].

## Responsibility and adaptation map

Arrows describe source interfaces, not measured frame timing:

```text
player/demux -> coded BL/EL + metadata -> decoder driver/firmware/hardware
                                            -> paired decoded surfaces
RPU -> dovi parser -> composer/DM bytes -> control callback -> settings
                    vendor frame/policy driver joins both paths
                    -> VSYNC register/LUT programming -> Dolby cores
                    -> VPP/output/HDMI -> sink
```

| Responsibility | Evidence-backed owner and boundary | Same-hardware adaptation classification |
| --- | --- | --- |
| Metadata/state computation | Module parser produces composer/DM bytes, lengths and status; lifecycle/framing limits are retained, not pixel buffers [E5] | **Portable candidate**, not proven portable C: retain input framing, reset/reuse, instance ownership, errors and output bounds. Kernel allocation/CPU dependencies and shared state must be separated explicitly |
| Control-table generation | `multi_control_path` receives metadata, geometry, EL flags, sink/output policy; setting contains core1 composer/DM/LUT, core2/3 DM, HDR info and VSIF/VSEM fields [S1–S2] | **Mixed computation/platform contract**: preserve algorithms initially if a lawful compatible module boundary can be established. Tables encode target hardware; do not call the whole callback hardware-neutral |
| Demux, decode and firmware | Player supplies ordered coded layers/metadata (installed player path unpinned). M HEVC driver loads microcode and publishes compressed/scatter or double-write surfaces [S4] | **Platform plus hardware**: map coded-layer submission, auxiliary metadata and dual-layer scheduling to target interfaces. Microcode service, memory formats and decoder access need their own providers; they are not module imports |
| Pairing, buffers and lifecycle | C driver obtains EL frames from provider, checks PTS conditionally, associates BL/EL and derives EL/half-size flags; decoder exposes addresses, canvas, crop, handles and bit-depth [S3–S4] | **Platform**: explicit frame identity, retention/return, memory layout, DMA/cache/fence ordering, drop/seek/reset and failure handling. No automatic vframe-to-mainline buffer equivalence; no screenshot/copy route assumed lossless |
| Hardware programming | Driver consumes returned settings, controls composer bypass, writes DM/composer words and LUT ports via VSYNC macros [S5]; K separately wires settings into core1/2/3 [S7] | **Hardware-specific driver**: preserve G12B applicable register sequence, enable/reset, geometry, latch timing, clocks/power/resource access. Resolve target register/IRQ/VSYNC and display ownership; renaming helpers is insufficient |
| Pixel reconstruction/display mapping | Source programs hardware composer and DM controls, rather than passing paired pixel planes to module callback [S1,S5,S7] | **Hardware**: keep existing blocks for first milestone; exact internal arithmetic/precision/order remain unmeasured. Software/GPU reconstruction is a different, larger project |
| Output and sink policy | Control inputs/outputs include output format, sink data, HDR info and VSIF/VSEM; core3 programming consumes output settings [S1,S7; E6 S3] | **Platform plus hardware**: bind one output mode, colorimetry/precision and metadata transport to target display/HDMI APIs. Generic HDR output or DV indicator is not full DV/FEL proof |

These rows are obligations, not claims that a chosen mainline subsystem already
provides them. DMA-BUF/fences and DRM/KMS are potential target interface families,
not established replacements for vendor vframe, canvas or VSYNC conventions.
Register-DMA completion is not proof that decoder/display buffer access completed.
No VDIN implementation is part of the playback integration route.

### Same-hardware invariants and non-invariants

Keeping the same physical SoC retains its physical video blocks and provisioned
state; it does not establish that a new OS can lawfully access or initialize them.
Preserve BL/EL/RPU association, geometry/crop, compressed layout, component precision,
metadata state, control generation and latch order, buffer ownership, sink policy
and output signaling. The new kernel must establish these contracts independently
of vendor helper names. Same chip does not preserve kernel ABI, CFI, allocator
behavior, vframe scheduling, resource ownership or firmware loader contracts.

M's HEVC path calls `amhevc_vdec_loadmc_ex`, selects MMU/swap variants and branches
on `fw_tee_enabled()` [S4]. These are concrete **transitive decoder firmware**
dependencies, not evidence that `dovi.ko` directly calls TEE. Exact installed
microcode bytes, selected variant and secure/local mode remain unknown. K's
registration also reads a hardware capability/efuse-labelled bit [S6]; source
names do not establish licensing, provisioning semantics or a bypass entitlement.
Do not disable security checks, spoof identity or assume firmware redistribution
rights. Failure to establish a lawful target path is a stop condition.

## Historical smallest route and proposed next gate

Proposed route: preserve same-chip decoding/composition hardware, select one
module/driver contract, and adapt only the required platform path after checking
what the exact target already supplies. Do not begin with another-chip emulation,
whole vendor-tree transplantation, parser rewrite or symbol-only loader shim.
Choosing between legacy 4.9 and acquired multi-parser 5.15 contracts is still an
explicit integration decision: the installed stack is the trusted premise, while
only the latter module has local byte-level ABI evidence.

**Next gate: one pinned-target, source-only integration feasibility dossier.**
The [sequenced plan](../.pi/plans/2026-10-15-same-hardware-mainline-feasibility-plan.md)
and epic `dovi-ko-reverse-eng-jd2` record seven dependency-linked tasks. The first
is target/scope selection; backlog creation does not authorize execution.
First select exact mainline commit, config and board DT, one reference module/
driver contract and one stream/output operating point. Then map each row above
to exact target source/provider or mark it missing/unknown, with particular focus
on paired HEVC surfaces/metadata, firmware loading, buffer lifetime, Dolby
register/VSYNC ownership and HDMI transport. Produce a bounded source-file manifest
for any missing evidence before requesting retrieval; current task grants none.

Pass only when every required edge has a named provider, compatible data/lifetime
contract and source evidence, and unresolved ABI/firmware/access issues have an
explicit resolving test plan. Otherwise stop with exact blocking edges; no guessed
mainline omissions and no kernel patch merely to test loadability. A pass permits
planning a minimal port, not execution or demonstrated playback. Later builds,
deployment/device work and ABI/runtime checks need separate scope and approval.
Reference pictures/FEL contribution remain a later validation gate, deliberately
deferred here; the VDIN no-go in [5kj](vdin-lifecycle-readiness.md) is unchanged.

## Evidence coordinates and verification

Report evidence: [E1 acquisition](8wj-acquisition.md), [E2 image/ABI](lrs-image-abi.md),
[E3 installed inventory](5dw-device-inventory.md), [E4 ng source map](09s-ng-source-map.md),
[E5 parser/process](w0i-process-contract.md) and [lifecycle](4mk-parser-lifecycle.md),
[E6 picture responsibility map](c4t-picture-oracle.md). These historical reports
retain their own scope and chronology; this report changes current work priority,
not earlier measurements.

Private source roots: C and M under
`artifacts/dovi-ko-reverse-eng-c4t/oracle/sources/<repository>/`; K under
`artifacts/dovi-ko-reverse-eng-09s/oracle/sources/linux-amlogic/`.
C Dolby paths below prefix `drivers/media/enhancement/amdolby_vision/`;
K Dolby paths prefix `drivers/amlogic/media/enhancement/amdolby_vision/`.

| ID | Exact retained source coordinates |
| --- | --- |
| S1 | C `amdv.h:449–577,1088–1138`: control inputs/outputs and callback declaration |
| S2 | C `amdv.c:11090–11248`: reset calls, control invocation, return handling and source-metadata override |
| S3 | C `amdv.c:9834–9954`: EL get/PTS/association, retained metadata and FEL policy |
| S4 | M `drivers/frame_provider/decoder/h265/vh265.c:10245–10375,15379–15423`: surface representation/precision and firmware load path |
| S5 | C `amdv_hw.c:1756–1860`: bypass, composer/DM writes and LUT programming |
| S6 | K `amdolby_vision.c:11877–12052`: legacy registration, chip/probe and capability checks |
| S7 | K `amdolby_vision.c:3430–3564,9240–9354`: setting-to-core wiring and successful/failed control results |

Fresh checks rehash the acquired module, all 25 c4t selected-source records and
5kj's 16 predecessor records before edits; the K file is checked against its
retained Git blob. Current evidence, citation/link checks, independent review and
offline regression results are indexed under
`artifacts/dovi-ko-reverse-eng-9px/oracle/provenance.json`. Retained ELF inventory
is ordinary tool evidence, not a new REA run; REA was unavailable and no tool was
installed. No source/runtime equivalence or hardware validation follows from
hashes, source bounds or passing synthetic tests. Nix/uv build-install checks are
outside this task's bounds. Vendor bytes/source copies remain ignored; no new
license or redistribution claim is made.
