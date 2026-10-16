# Platform-neutral Dolby Vision/FEL research roadmap

Bead: `dovi-ko-reverse-eng-ijp`. Planning baseline: 2026-10-14.

## Goal and scope

The approved ultimate goal is complete Dolby Vision playback, including FEL
(full enhancement layer), on unrelated chips—not merely loading `dovi.ko` on
another kernel. Intermediate milestones are portable metadata behavior, the
same hardware on a new kernel, and another demonstrably capable SoC.

This is a research direction, not a compatibility or delivery promise. Success
must include the enhancement layer's contribution to reconstructed pictures;
base-layer playback, metadata parsing, or a display's Dolby Vision indicator
alone cannot establish FEL correctness. Each milestone needs an explicit
supported stream/profile and output-mode scope. No claim covers every chip,
Linux kernel, display, or Dolby Vision mode.

This Bead changes documentation only. It does not select a replacement
architecture, implement C, or authorize downloads, vendor execution, module
loading, filesystem mounting, flashing, device access, network probing, push,
or remote changes. Those remain separately scoped gates.

## Evidence baseline: what exists, what does not

The following reports are the evidence base, not new measurements. Their
referenced ignored artifacts retain hashes, source bounds and static checks.

| Evidence | Established within the report's scope | Still unproved |
| --- | --- | --- |
| [Acquisition](../../docs/8wj-acquisition.md) | Acquired candidate is an AArch64 ELF module; source revisions and local binary hashes recorded | Physical device identity, authenticated patch history, working hardware pairing |
| [Image/ABI](../../docs/lrs-image-abi.md) | Image identifies Linux 5.15.196; 15 of 17 CRCs match; multi-parser callback prefix mapped | Two CRC differences, full ABI/CFI compatibility, safe loading; HW5 slots lie outside the 96-byte table |
| [Lifecycle](../../docs/4mk-parser-lifecycle.md) | Three owned allocations; selected reset/release behavior and shared counter mapped statically | Runtime behavior, complete concurrency/lifetime safety |
| [Process contract](../../docs/w0i-process-contract.md) | Bounded DOVI framing, output limits and partial-error effects mapped | Payload/serializer semantics, control-path algorithms, ATSC/VUI; safe malformed-input handling |
| [Header bounds](../../docs/r8x-header-bounds.md) | Logical exhaustion gap, stale suffix and recycled tail bits identified | Complete valid-RPU minimum and independent format oracle |
| [Header/reference validation](../../docs/3sm-header-references.md) | Narrowing, bitmap persistence and bounded accepted-header-to-NULL-reference error sequence mapped | Independent runtime/format validation, complete metadata correctness, rendered video/FEL correctness |

No replacement C, independent oracle, kernel integration test or hardware
validation exists in this baseline. Static vectors predict bounded behavior;
they are not observed executions. Existing tests validate research tooling,
not Dolby Vision decoding. Successful loading would not close these gaps.

## Separate the portability questions

- **Kernel compatibility:** callback signatures, nested layouts, allocation,
  lifetime/concurrency, CFI and driver integration on one named kernel/device.
  Rebuilding or matching symbol CRCs is insufficient.
- **Algorithm independence:** metadata, state transitions, mapping/composition
  and rendering behavior recovered and checked independently of this module.
  A portable metadata parser alone does not produce correct pictures.
- **Hardware independence:** every required decode, pixel-processing and output
  operation has an accessible equivalent on the target, or a verified software
  replacement that meets its measured budget.

A small kernel/hardware adapter remains a hypothesis. Do not fix that boundary
until evidence separates portable algorithms from chip-specific operations.

## Capability investigation required before platform claims

The [c4t source investigation](../../docs/c4t-picture-oracle.md) now separates
module metadata/register/LUT generation from decoder surfaces and hardware video
processing. Exact pixel arithmetic, internal tap placement, the installed working
stack, other chips' capabilities and achievable performance remain unestablished.
Core3 source names output modes; it does not prove the user's active mode or an
accessible pre-display picture. Do not infer capability from a chip family name
or advertised Dolby Vision support.

For the baseline and each proposed target, build an evidence-backed inventory:

| Boundary | Questions to resolve | If unavailable on target |
| --- | --- | --- |
| Base/enhancement decoding | Which codec/profile, bit depth and paired-stream paths work? Are decoded BL/EL surfaces accessible and synchronized? | Identify software decode and surface-transfer requirements; do not assume a second decoder is sufficient |
| FEL reconstruction/composition | Where are residual reconstruction, mapping, resampling, precision and clipping performed? Which operations depend on dedicated video blocks? | Specify independently tested CPU/GPU replacements for missing operations |
| Metadata/control path | What do parser outputs and `multi_control_path` settings mean? Which tables, registers, CPU checks or firmware services are essential? | Separate portable computation from driver-specific programming; replace dependencies rather than rename interfaces |
| Buffer/driver integration | What formats, strides, memory access, DMA, fences, scheduling and lifetime rules are required? Are access restrictions or firmware dependencies present? | Establish a lawful accessible path or stop; account for copies, conversion and synchronization |
| Rendering/output | Who performs display mapping and color conversion? Which player/display-led or other output modes, signaling, precision and sink behaviors are actually supported? | Define a supported output path and its limits; generic HDR output is not proof of the requested DV mode |
| Resource budget | What throughput, latency, memory, bandwidth, power and thermal limits apply at the declared resolution/frame rate? | Measure a software/hybrid path; if budget fails, narrow the target or defer real-time support |

These are investigation questions, not recovered pipeline facts. Record exact
chip/revision, kernel, driver/firmware version, stream and output mode alongside
each result. Distinguish documentation/source evidence, static inference and
measured behavior. Investigate the baseline split before choosing another SoC;
repeat the inventory for each candidate. Do not declare one capable until its
required paths are demonstrated.

## Phases and pass/fail exams

Every exam starts with lawful hashed vectors, reproducible provenance, declared
scope and expected outcomes. Fix numerical tolerances and performance budgets
before measuring; exact thresholds remain to be specified, not guessed here.
Record exclusions and failures. A blocked exam is not a passed milestone.

| Phase | Work boundary | Exam required to advance |
| --- | --- | --- |
| 0. Independent evidence and oracle | `juv` specification complete; `qzh` admits narrow private header projections; `lda` identifies a complete-input evidence blocker; `432` stops the BDA source route; `ved` deliberately selects a pinned libdovi subset and provisional ISO 2000 CRC basis; `fmw` derives one provisional private candidate; `3qp` observes pinned libdovi accept it in an offline sandbox. See current next action below | One implementation-based input exists with disclosed independence/semantic limits, not a full-wrapper corpus. One libdovi execution matches declared fields/CRC/FEL classification; consumption is source-inferred. Vendor ABI/state/call-order, bounds and harness execution-approval gates remain; no equivalence/rendering proof |
| 1. Portable metadata behavior | After separate approval, validate and reconstruct bounded parser/state/serialization behavior without kernel or video hardware dependencies | Independent vectors cover accepted inputs, errors, fresh/reset/reuse sequences and output lengths/bytes; tests distinguish intentional safe rejection from hazardous vendor behavior. Demonstrate the declared subset on distinct host architectures. Partial header recovery is not a complete metadata milestone |
| 2. Same hardware, new kernel | Current first integration milestone: map dependencies on S922X-J, select a named mainline baseline and resolve source/interface gates under the supported-stack premise; reference pictures/VDIN deferred during this investigation | Resolve ABI/CFI/table bounds and lifetime hazards; compare metadata and reconstructed/output pictures against the reference for declared modes. Prove FEL contribution with discriminating vectors, not load success. Meet preset stability/timing budgets |
| 3. Another demonstrably capable SoC | Use the capability inventory to select one target with equivalent accessible decode/composition/output operations | Show which functions remain hardware-backed and which are replaced; repeat correctness, FEL-contribution, output-mode and resource exams. State chip/driver/firmware dependencies rather than generalizing to its family |
| 4. Unrelated chips | Replace remaining special video-block dependencies with verified software or other available compute, as needed | Demonstrate end-to-end BL/EL/metadata synchronization, FEL reconstruction, rendering and requested DV output modes on a named unrelated target. Compare against independent/reference pictures and signaling with fixed tolerances; meet real-time budgets for the declared operating point |

Capability investigation runs across phases; it is not postponed until porting
fails. Phase 2 needs the required control/render path characterized beyond the
current parser reports. Phase 4 cannot inherit correctness from metadata tests
or assume that accelerated decoding exposes the surfaces it needs.

For picture exams, use vectors whose expected FEL contribution differs from
base-layer-only output, plus an independently justified reference. Compare
reconstructed pixels and final output separately so display processing cannot
hide an error. Include frame order, seek/reset and stream transitions within
the declared scope. Specify observation/capture methods and limitations before
hardware authorization. Offline correctness and real-time playback are separate
results; neither alone proves the other.

## Gates, limits and next work

Preserve all existing unsafe-input, partial-output, retained-state, concurrency
and ABI findings when defining a harness or replacement contract. Do not
reproduce unsafe accesses merely to claim equivalence; document deliberate
safe deviations and test them. Keep algorithm tests, kernel integration and
hardware/video exams separate.

Binary acquisition, isolated execution and hardware work each require an exact
scope and approval before action. Preserve vendor binaries under ignored
`artifacts/`; public availability does not establish redistribution rights or
an open-source license for reconstructed code. Licensing and lawful access
remain constraints, not capabilities unlocked by successful reverse engineering.

Current Phase 0 pointer (2026-10-15): `juv`'s specification is complete; `qzh`
added syntax-only projections. The [lda audit](../../docs/lda-complete-input-blocker.md)
found no justified complete candidate in its selected patent BDA non-reuse domain.
The [432 bounded pass](../../docs/432-bda-source-gaps.md) verified exact HEVC
descriptors/ending, but found no applicable omitted-sequence rule. That BDA route
stays blocked. The [ved decision](../../docs/ved-libdovi-domain.md) deliberately
selects pinned libdovi 3.4.0 format 18, sequence-present profile 7, non-reuse,
residual-enabled and uncompressed DM. Supplied ISO 2000 Annex A is the accepted
provisional CRC basis; ISO 2013 equivalence remains unchecked. This is an
implementation-based subset, not normative BDA validity or rendered-FEL proof.
The authorized [fmw candidate audit](../../docs/fmw-candidate-audit.md) initially
stopped at NLQ semantics. Revised policy now permits a provisional choice supported
by referenced ETSI composing clauses and pinned libplacebo consumer code. One
140-byte private input has matching output-blind derivations and focused checks;
maximum correspondence, upstream-test exposure and shared-source/model limits are
explicit. The approved [3qp isolated comparison](../../docs/3qp-libdovi-comparison.md)
now observes pinned libdovi accept the unchanged input with matching fields/CRC,
profile 7/FEL and no remainder. Exact consumed position is source-inferred, not
an exposed API observation. The subsequent [6m3 composition exam](../../docs/6m3-composition-case.md)
checks one implementation-derived post-sampling substage: two output-blind
calculations agree on 36 exact rational intermediate samples using unchanged
metadata. Upstream spatial/chroma processing, GPU arithmetic, integer HDR output
and rendered-FEL equivalence remain unproved. The [c4t picture-oracle investigation](../../docs/c4t-picture-oracle.md)
now adopts the user's trusted-module premise: supported valid inputs on a matching
stack receive correct module behavior. This is an assumption, not measured safety,
portability or proof of a standalone compositor. Use reference equivalence at a
named pixel boundary rather than demanding independent normative proof of every
operation; retain prior unsafe-input and ABI findings.

**Current decision (c54.5, 2026-10-16):** [independent readiness review](../../docs/mainline-feasibility-readiness.md)
upholds **NO-GO for port planning**. The bounded source-only dossier from the
[sequenced feasibility plan](2026-10-15-same-hardware-mainline-feasibility-plan.md)
is complete; feasibility and measured playback are not established. The
[approved baseline](../../docs/mainline-target-baseline.md) pins Linux v7.2.11,
ARM64 defconfig/AM6 DTS seeds and user-reported installed 5.15 Piers rc1. Acquired
nightly source evidence and historical 4.9 evidence remain distinct.
The [current reconciliation](../../docs/mainline-contract-reconciliation.md) joins
all seven responsibilities and six DB boundaries. Concrete provider findings,
conditional safety proofs and package/on-disk joins replace blanket unknowns;
enforcing ABI, producer/failure, paired-surface, physical completion, transport
and generated/resident identity remain blockers. No universal target capability
absence is inferred.

**Identity update (`ujf`, 2026-10-16):** [source intake](../../docs/mainline-source-intake.md)
verifies T1/T2/R1–R5 and corroborates the original pins. R5 exceeded the old
per-file cap and was acquired under broad related-retrieval approval.
rc1 common_drivers differs from retained nightly; media_modules-aml shares its
base pin, not proven build/runtime identity. Source composition and pinned-provider
comparison have advanced. **Next source-only work:** exact residual scopes assigned
to c54.20–c54.29; existing c54.19 owns physical latch/final-read/drain. Related source
retrieval needs no new per-file approval; binary/device work retains separate gates.
Original release logs are unavailable by the agreed route; do not restart intake.
Same S922X-J remains first, supported-stack correctness remains a premise, and
pictures/VDIN remain deferred.
Only source-supported closure can enable GO FOR PORT PLANNING; creating or executing
a later implementation epic needs separate user scope. Subsequent build/artifact,
named-device/rollback and picture/output/performance gates remain separate.
No implementation backlog or runtime authority follows from this research closeout.

**Deferred VDIN gate:** pause progression pending separately scoped authoritative
G12B producer-stop/access-completion semantics. The
[lifecycle readiness review](../../docs/vdin-lifecycle-readiness.md) closes the
offline design/test/review batch with a conditional contract and finite synthetic
checks, not implemented lifetime safety. No further work starts automatically.
The approved [ap9 gap-fill](../../docs/ap9-vdin-ownership.md)
confirms queue cleanup but not a single service/consumer lifetime contract.
Hardware-stop code exists beyond the V4L2 TODO, but queue/service ownership,
idle-before-release and Dolby tap placement remain unresolved. No capture or
kernel/config/DT enablement is qualified. HDMI qualification stays conditional on
gear becoming available. The [09s source map](../../docs/09s-ng-source-map.md)
resolves the installed build's kernel/media recipe pins and inspects matching 4.9
text sources. Video10/23 match `amlvideo` frame-queue candidates, not proven
composed-picture taps. The pinned ng config disables VIN; VDIN's stop callback
retains a DMA-stop TODO. Prefer HDMI qualification over a new kernel/config/DT
and lifecycle project. This supersedes the provisional 5.15 loopback-first route.
The [5dw inventory](../../docs/5dw-device-inventory.md) records disabled live VDIN
and no VDIN device/class. Runtime video-node bindings, running-byte correspondence
and safe capture remain unverified. Previous SSH allowance is consumed; further
access and any DT/kernel change need separate approval. Node-name-only SSH is
now deferred: it cannot resolve capture-boundary or DMA-stop gaps.

User has a DV-capable TV and no capture gear; FEL contribution remains unverified.
Prefer a demonstrated post-composer/pre-DM tap; none has been located. A safe fixed
HDR10 loopback could provide a coarse output reference if separately developed;
qualified HDMI capture is now preferred, not equivalent to raw reconstructed pixels. Module tables, decoder
screenshots, CRCs and the TV indicator are supporting observations, not picture
oracles. Once source/interface gates pass, separately admit a lawful paired
BL/EL/RPU experiment with neutral repeats and an EL-only patch difference, fixed
capture format/state and predeclared comparisons. No paired captured output exists
yet. See c4t for experiment gates, 5dw for installed facts, 09s for source pins
and fsn/ap9 for the current no-gear feasibility and ownership/safe-stop decision.

Vendor-side ABI/state/framing comparison or harness work still needs separate scope
and approval, preserving representation, logical/backing bounds and safety gates.
Historical static findings remain unchanged; no harness step starts automatically.
Future implementation and platform experiments need bounded work items and authorization.
No dates or universal compatibility claims are attached to these phases.
