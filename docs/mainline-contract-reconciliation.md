# Reconciled same-hardware contracts and next evidence

Bead: `dovi-ko-reverse-eng-c54.5`. Checked: 2026-10-16 UTC.

## Decision and scope

**NO-GO for port planning remains; source research continues through named work.**
Concrete source providers, mismatches and conditional contracts now replace the
historical blanket “all providers unverified” rationale. No complete compatible
route, bounded implementation size, universal safety or measured playback follows.
Closing a research Bead closes its evidence/report scope, not its integration gates.

This is the current seven-responsibility/six-boundary synthesis. It supersedes the
status and next-action statements in the [historical feasibility report](mainline-integration-feasibility.md)
and [readiness review](mainline-feasibility-readiness.md), not their retained source
observations. Recovery used only `bd show dovi-ko-reverse-eng-c54.18`, `bd show
dovi-ko-reverse-eng-c54.5` and referenced artifact chains; no prior transcripts or
other existing Bead histories. Two read-only peers checked ABI/control and
decode/display independently; parent adjudication and fresh checks are retained
under `artifacts/dovi-ko-reverse-eng-c54.5/oracle/` (**O**).

Scope is authored reports/current pointers and owned follow-up Beads. No product
code, callers, tests, fixtures, config, exports or dependencies change. Related
lawful source retrieval remains approved, but none was needed here. No acquisition,
build/install, vendor execution, module load, device access, shim, deployment or
push occurred. Earlier device/acquisition grants do not authorize another pass.
Pictures and VDIN remain deferred, not waived.

## Current authority update — 2026-10-17

[Clarified research authority](research-authority-boundaries.md) now permits
isolated VM/container compilation, bounded safe remote collection and low-risk
temporary stock changes with established entirely remote restoration. It replaces
blanket method bans in remaining tickets, not the historical no-action record
above or technical acceptance below. No physical access/inspection/UART/flashing
or physical-recovery fallback is available. Consequential deployment/install/load,
persistent/security/boot changes, unknown effects and unproved recovery retain
exact gates. No repeated permission question for demonstrably safe in-scope work.
B is open for discovery/partial experiments; C for assessment only; A stays closed.

## Frozen identity and corrected evidence levels

The [baseline](mainline-target-baseline.md) remains unchanged:

| Selection | Identity / limit |
| --- | --- |
| Target | Linux v7.2.11, `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`; unchanged ARM64 defconfig and `meson-g12b-ugoos-am6.dts` seeds, not generated config or demonstrated board-revision applicability |
| Reference | CoreELEC rc1 `75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af`, Linux 5.15.196; source common_drivers `4dbe1c27ae176fde4c1cbef7506618fd7f62b976`, media_modules-aml `c15aebb1ac93028d0aceadf8f35dda2204d33424` |
| Module | 471896 bytes, SHA-256 `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`; static claims bind these retained bytes, not resident code |
| Operating point | Same S922X-J, Profile 7 FEL, 3840×2160 at 24000/1001 fps, standard TV-led HDMI; exact lawful stream, sink and actual transport remain unbound |

[Source composition](rc1-effective-source-stack.md) resolves tracked-default
package/patch/config/toolchain metadata. Five Dolby/video/vframe bodies and the
HEVC base body match retained nightly anchors with explicit hash joins; nine
surrounding common_drivers files differ. Reuse only joined source coordinates,
not nightly build, policy, firmware or runtime outcomes.

[Measured rc1 evidence](rc1-release-container-evidence.md) narrows five layers:

- **Seed:** pins/full seed files verified; not generated configuration.
- **Configured:** packaged `configs.ko` yields embedded config with 14 seed-state
  differences; installed file hash matches. Independent KERNEL/running-config and
  generated-offset/export correspondence remain unproved.
- **Packaged:** approved tar and 91 member hashes, SYSTEM inventory and package
  joins exist. Original build logs are unavailable from the user/agreed public-CI
  route. Do not repeat that intake or treat a speculative rebuild as attestation.
- **On-disk:** measured kernel/SYSTEM/configs/module hashes match retained bytes.
  Boot DTB and live FDT differ from each other and all 87 release DTBs; actual boot
  selection and physical revision remain unresolved.
- **Loaded:** user reports `dovi_gen_5_15_2026`, matching known module name; collector
  incorrectly filtered another name. All three collection sessions stopped; no end
  boot ID, complete config/build-note chain or resident-byte attestation. Neither
  module absence nor healthy ABI follows from the filtered rows/reported use count.

Supported valid-input correctness on the matching vendor stack remains an accepted
premise, not a measurement of this installation or an exemption from safety gates.

## Seven responsibility verdicts

“Identified” means source evidence exists. “Missing” is bounded to the inspected
pinned providers. Neither means generated availability or compatible semantics.
Owners below are next research Beads, not implementation authorization.

| Responsibility | Evidence now resolved | Integration blocker and next owner |
| --- | --- | --- |
| Metadata/state computation | [Parser](parser-framing-history-contract.md): local scan/copy preconditions, conditional serializer envelope and ordinary-only fresh serialized one-event history; reset preserves EOS/cache/reference/suffix state | Full grammar/logical exhaustion, pre-validator composer access, rejected-record reuse and coherent error/mixed-history recovery: **c54.22**. Admission/shared-state/code lifetime: **c54.24** |
| Control-table generation | [Access ledger](control-settings-access-bounds.md) covers declared fields/direct spans; [U1–U5](control-producer-invariants.md) proves configured count1..3 clear containment and initialized width7/14-byte scratch, not all producers | Settings/size/EMP producers **c54.21**; Q aliases, filtered indices, raw/generated cardinalities, partial publication and final rewrite **c54.23**; consumer framing **c54.22**. Fixed destination capacity is not transitive safety |
| Demux, decode and firmware | [Submission](libamcodec-submission-recovery.md) traces caller retry and partial-write boundaries; [firmware](hevc-firmware-identity-access.md) identifies candidate/selector/cache/local-or-TEE logic; [paired route](paired-hevc-surface-route.md) bounds context/status ownership | Exact library/progress/AU/recovery **c54.25**; pack members, rights and effective access **c54.26**; missing target HEVC codec/paired scheduler and supported firmware ABI **c54.27** |
| Pairing, buffers and lifecycle | [Decode providers](mainline-decode-provider-resolution.md) identify reorder, aux borrowing, FBC allocations and target DMA/PRIME consumers; [retirement](display-latch-retirement-drain.md) traces real software release/cancel endpoints | Both complete storage graphs, generation/AU association and pair-ready **c54.27**; callback borrows **c54.24**; physical final reads/drain **c54.19**. No generic vframe→DMA-BUF equivalence |
| Hardware programming | [G12 resources](g12-display-transaction-resources.md): core1a/composer, core2/graphics, core3, routing, shared VPU/OSD/power owners and target RDMA unit/immediate-write limits identified | Owner-coordinated transaction, complete ordered queue, meaningful failure and resource restoration **c54.28**; per-domain physical latch/retirement **c54.19**. No second MMIO owner or larger-buffer-only fix |
| Pixel reconstruction/display mapping | [Target overlay](mainline-decode-provider-resolution.md#a-real-compressed-consumer-exists-the-pair-join-does-not): one VD1 Amlogic-FBC 8/10-bit consumer exists; same-chip composer remains candidate | Both precision-preserving producers/exports and memory-to-composer join **c54.27/.28**; physical coupling **c54.19**. Internal arithmetic, actual reconstructed precision and FEL contribution remain deferred picture-qualification gates |
| Output and sink policy | [TV-led transport](tv-led-tunnel-transition-contract.md): hdmitx20 selection, internal YUV4448 versus RGB8 signaling, fractional-clock branches, packets/workers and target encoder↔DW-HDMI seam identified | Actual identity/sink/mode, bit-exact carrier/clock, emitted packets and generation-safe cancellation **c54.29**, joined to **c54.19/.24/.28**. Signaling is not pixel preservation |

Across all rows, [enforcing host ABI](enforcing-module-host-abi.md) identifies
`vmalloc` versus `vmalloc_noprof`, legacy CFI versus KCFI, embedded
`SP_EL0+0x648` canary and conditional short-table access. Ten accepted slots,
152 slowpaths/147 BLRs and declared layout are static progress, not incoming
caller enforcement or compiled layout proof. **c54.20** owns remaining generated,
compiler, export/CRC, real CPU, PAC/BTI and reference identity prerequisites.
No as-is enforcing route is established; no universal impossibility is claimed.
The [c54.20 compatibility/identity ledger](enforcing-host-compatibility-ledger.md)
now reproduces nine accepted type-ID candidates and resolves multi-parser
signature selection and packaged-config source conditions. Generated/loaded
prerequisites remain exact unexecuted requests G1–G5, not another original-log
intake. Current build/collection authority comes from the later clarification,
not from those requests or consumed grants.

## Six shared boundaries: one generation, distinct completion events

Use one required conceptual identity: playback generation, selected track pair and
access unit. This is a proof obligation, not an invented vendor field/API. FIFO
matching, PTS equality, POC, recycled pointers and firmware role switches are
separate associations; none alone supplies the end-to-end key.

| Boundary | Producer → consumer / ownership interval | Required completion or cancellation; owner |
| --- | --- | --- |
| DB-FRAME | Demux/converter → paired decoder/aux → parser/control → display/output; identity survives every handoff | Match both layers and finalized RPU/settings; seek/drop/reset/EOS invalidate old generation, with explicit loss/duplicate/skew policy. **c54.25/.27/.21/.22/.29** |
| DB-SURFACE | Decoder allocations → composer/DM/fetch/display; retain both body/header/scatter graphs, per-layer crop/chroma/depth and address/security domains | Validated two-surface mappings and cache/access contract before admission; every downstream reference keeps implicit pages live. **c54.27/.28**, final reads **c54.19** |
| DB-READY | Both decode/aux producers → parser/control/hardware; borrowed metadata and settings remain live through use | Both surfaces complete and visible, aux finalized, identity validated before pair-ready. Input consumption/capture return/one decoder fence are not substitutes. **c54.27/.24/.21/.22** |
| DB-LATCH | Accepted immutable pair/settings/queue/output generation → fetch, composer/DM/LUT, graphics, routing, core3/HDMI | Separate acceptance, arm, register completion, physical domain latch and packet/pixel association. Software-current/vblank/zero return do not acknowledge all domains. **c54.28/.19/.29** |
| DB-RETIRE | All decoder/software/callback/hardware users → allocator/provider; retain surfaces, aux, settings, queue backing and callback code | Last read plus last software reference/borrow, exactly-once return, no future rearm. Decode fence, callback return, DRM event and timeout do not prove this. **c54.27/.24/.19/.29** |
| DB-DRAIN | Admission/transition owner → all producers, workers, IRQs, callbacks, packets and resource owners | Close admission, invalidate generation, cancel/join users, successfully stop engines, resolve output, then retire/free/power-off. Uncertainty retains storage/resources and stopped state. **c54.25/.27/.24/.28/.19/.29** |

Precision stays layered: parser `src_bdp=12`, decoded-surface 10-bit flags,
internal reconstruction, core3 packing and HDMI RGB8 transport describe different
things. RGB8 tunnel is not an 8-bit reconstructed-picture claim; an 8-bit linear
fallback is not justified by it. Multi-parser ABI does not imply two G12 core1s.

## Contradictions adjudicated

| Earlier wording or tempting inference | Current disposition / evidence |
| --- | --- |
| Every target provider is unknown; next step is seven-file intake | Superseded by pinned ABI/decode/display reports and completed intake. Concrete incompatibilities and missing joins above replace blanket uncertainty; no new per-file source gate |
| Matching Dolby source/module/kernel release proves rc1 stack equality | Five anchor joins are valid; nine surrounding files differ. Source/config/package/disk/resident levels remain separate; c54.17 partial measurements do not bridge missing levels |
| CFI stubs or stack-check symbol supply enforcing safety | rc1 `__stack_chk_fail` warns/returns, target panics; legacy-CFI census is not KCFI compatibility. Parent re-read rc1 `kernel/panic.c:758–765`; **c54.20**, no bypass |
| No mutex means no serialization; parser RCU means safe unload | [Lifetime](parser-control-lifetime.md) establishes ordinary VSYNC/low-latency serialization and implicit hard-IRQ RCU, but late-map/task-control counterexamples survive. Built-in `__exit_p` excludes modular-remove witness, not unsafe unbind in general; **c54.24** |
| Control count cap or 14-byte scratch proves safety | Configured n1..3 excludes arbitrary n5 clear witness only under intact admission. Width7 is not eight-record cardinality; original slot2, selector progress, Q aliases and filtered indices remain conditional; **c54.21/.23** |
| Serializer success means fresh complete output; failure rolls back | U3/U4 show partial parser/generator publication, compact omission and narrowed counts. Local −5 payload gives zero raw bytes/one record without unsafe copy; upstream reachability still unproved. Raw-core3 N=−1 overread remains conditional; **c54.22/.23** |
| Source metadata rewrite preserves generated prefix/count automatically | `amdv.c:10784–10855`: B=71/72 refreshes69 bytes before70-byte prefix copy; signed size widens, upper bound absent locally, rewrite precedes final status. Supported length-set/failure/frame and final word contract remain **c54.23/.28** |
| AddData has no retry, or false can replace true safely | Caller requeues false; helper error can reach outer true after partial effects, call100 resets even on final completion. Parent checked `AMLCodec.cpp:2887–2921`; **c54.25**, not a speculative boolean fix |
| HEVC-named engine or 10-bit DRM means paired FEL route exists | Target G12A table binds HEVC engine to VP9 codec, not HEVC; single VD1 FBC consumer is real, paired producer/export is missing. **c54.27**, not universal mainline/hardware absence |
| RDMA submitted/current/IRQ means latched and retired | Target `meson_rdma.c:91–134` counts words but uses descriptor units and writes immediate MMIO regardless of append rejection. Real cleanup barriers still lack physical final-read acknowledgment; **c54.28/.19** |
| RGB8 request/DV packet/worker countdown proves transport or power safety | Internal/signaled format differs by design intent, not proved bytes; worker executions are not frames. Emitted packets, clock, late work and physical readers remain **c54.29/.19** |

Parent spotchecks use exact retained paths listed in O `source-spotchecks.json`;
report-local coordinates above refer to unchanged pinned source, not new fetches.
No serious conflict is resolved by peer consensus alone. “Conditional hazard” is
not relabelled an observed runtime defect or a supported-input failure.

## Concrete remaining work and handoff

New tasks **c54.20–c54.29** are assigned to **Steve Hay**, children of `c54`,
depend on this reconciliation and are linked by `tracks` from `c54.5`. Existing
**c54.19** remains the physical display owner; its history was not reopened and
no duplicate physical task was created. All IDs use prefix `dovi-ko-reverse-eng-`.
Closed predecessor IDs in reports describe evidence provenance, not live work.

| Owner | Exact remaining slice / acceptance boundary | Evidence or execution gate |
| --- | --- | --- |
| **c54.20** | Enforcing-host/identity: compiler lowering, ten signatures/four caller classes, task/module offsets, exports/CRCs, incoming enforcement, CPU readiness, PAC/BTI; five identity layers | Use retained authorized records first; original logs unavailable. Missing generated/loaded evidence gets an exact artifact/approval request, not fabricated build results or automatic device retry |
| **c54.21** | U1/U2: init/order/exported writers/frame ID/primary/debug/DOVI graphics; parser/preparsed/backup/HDMI extents; EMP packet count/LAST/length/CRC and alternate VSIF | Prove live source extent before every admitted copy or exact source-admitted counterevidence; post-call sizes and arbitrary malformed-state arithmetic insufficient |
| **c54.22** | Parser R1–R4 + U4: full logical grammar, rejected DM reuse, pre-validator composer accesses, callback/mixed-history recovery; `dm_rpu_payload_2_byte_sequence` through staging/parser/generation to all six consumer classes | Initialized record extent/count/minima/current-generation evidence; settle supported raw-core3 N=−1 exclusion/reachability. Missing independent syntax oracle remains explicit; safe finite histories, no vendor execution |
| **c54.23** | U3/U5: `ConsolidateInput` Q aliases, init/math, `BuildLumaXInfo`/`FindTrimIdxUsed`, raw/generated cardinalities/error state; signed source71..1024, successful length set, fresh prefix, TLV tail/frame and −2 retry | Prove supported state/rewrite invariant or exact reachable history/external edge. Join final hardware word limit to c54.28/.19; 512 declared words alone cannot clear it |
| **c54.24** | Six lifecycle properties and parser R5 concurrency: callback extent, private initialization, shared-state exclusion, map/callback admission, teardown writers, code/data drain and exactly-once release | All execution domains/borrows, including external consumers, IRQ and task control. Preserve built-in/modular distinctions; c54.20 owns installed identity and c54.19 physical retirement |
| **c54.25** | L1–L4: exact library syscall/progress ABI; selected-pair/AU matching; transactional prefix/payload/PTS and partial errors; coherent init/reset/converter/EOS recovery | Authorized source/records now; exact library binary needs approval. Finite loss/duplicate/skew/partial/100th-call histories; no boolean-only fix or invented node/ioctl mapping |
| **c54.26** | F1–F3: exact pack/member/duplicate/swap hashes and G12B ABI; applicable supplier rights/provisioning; installed cache/symlink/local-or-TEE/security state | Source/rights evidence and bounded proposal now. Binary acquisition/expanded static extraction and supplier contact retain exact gates; safe installed metadata collection follows clarified authority and preflight. Existing public hosting, package labels and consumed device grants do not supply it |
| **c54.27** | P1–P4: supported HEVC/context ABI; both-layer identity/ready/aux; two full precision-preserving storage graphs; DPB/output/borrow/MMU failure-aware drain | Source/safe histories, isolated compilation and preflighted safe collection now; firmware/access gates before use, implementation/deployment/fault gates separate. Timeout must not publish valid context, reclaimable input or freed pages |
| **c54.28** | G1–G3: existing-owner immutable pair/settings transaction; correct ordered queue/units/capacity/errors/backing; coordinated reset/memory/clock/power/boot/OSD recovery | Source and synthetic specs for0/1/17/256/257/1280 writes, both LUTs, overflow/partial/cancel; no implementation or second register owner. G4 remains c54.19 |
| **c54.19** | G4/D1–D3: per-domain latch, last descriptor/fetch/composer/display read, queue/surface/settings retention, rearm exclusion and failure-aware whole-generation drain | Continue reverse engineering and safe identity/observability discovery. Partial experiments may answer narrow questions; D1–D3 closure still requires applicable semantics/physical coverage and calibrated timing. Clean traces/software events cannot universally prove fault drain |
| **c54.29** | T1–T4: selected stream/sink/policy/branch; bit-exact carrier/clock; full wire packets and generation transitions; HDR/unmute/CSC/PQ/EMP cancellation | Safe identity/stock discovery now; capture needs lawful stream/EDID, named device, calibrated existing instrumentation and concrete effect/recovery preflight. Unknown or consequential capture effects retain approval; physical analyzer hookup unavailable. No HDCP bypass. Packet/capture result does not close FEL picture qualification |

Cross-owner dependencies are evidence joins, not permission to execute another
scope. Safe in-scope research can progress independently; no provider may claim
integration closure before all required inputs are proved. When lawful evidence
or human execution consent is genuinely required, that owner must create a durable
specific blocker before requesting approval; queueing research is not consent.
Do not issue another generic “gaps remain” closeout without resolving the named
slice or exposing its exact external blocker/counterevidence.

## Conditional route and later gates

Retain selected metadata/control algorithms only if lawful and compatible; retain
same-chip HEVC/composer/DM/VPP hardware. Investigate these seams, not a transplant:

1. Callback/settings boundary: exact enforcing host and safe producer/lifetime
   contracts (**c54.20–.24**). An authorized target-native reconstruction would be
   a new object with new ABI evidence, not the retained blob by another name.
2. Kodi/libamcodec → coded input → paired HEVC/aux and two retained FBC surfaces
   (**c54.25–.27**). Existing queue/DMA helpers are primitives, not paired providers.
3. Existing Meson DRM/VPU/OSD ownership → immutable pair/settings/register stream
   → per-domain acknowledgment (**c54.28/.19**), not parallel register writers.
4. Meson encoder ↔ DW-HDMI standard tunnel/packet/transition boundary
   (**c54.29**), joined to the same output generation.

These exact seams justify continued research, **not GO FOR PORT PLANNING** or a
small adapter estimate. Reject force-load/CRC/CFI stubs, CPU spoofing, generic
DMA-BUF substitution, lossy 8-bit fallback and whole-vendor-tree transplantation
as ways around missing proof. Public source or binary possession grants no new
vendor-source, reconstruction, use or redistribution rights.

After mandatory source/rights/provider closure, a separately scoped plan may name
actual changes. Subsequent build/artifact checks need generated configuration,
compiler/layout/export evidence. Named-device work needs identity, exact effects,
stop/rollback and lawful firmware access. Picture/output qualification still needs
exact reference content/sink, FEL contribution, precision/colorimetry and selected
rate/performance. No loadability or DV indicator substitutes for these gates.

## Verification boundary

O retains peer results, source spotchecks, input hashes, follow-up scopes/IDs,
review/adjudication, candidate diff and fresh offline command results. Checks cover
seven rows, six DB boundaries, all residual gate families, owner links, local
Markdown paths and unchanged pins. Retained-file hashing proves integrity, not
source authenticity, full semantic coverage or generated/runtime correspondence.

Existing artifact-free Python tests, shell/TOML checks, offline no-build Nix
flake evaluation and staged/working diff checks are separate from evidence review.
No full pinned Nix/uv build-install matrix, compiled ABI, vendor execution,
concurrency/device/HDMI trace, physical latch/drain or playback test was performed.
The [current readiness summary](mainline-feasibility-readiness.md) records review
and final scoped verification; all integration and execution limits above remain.
