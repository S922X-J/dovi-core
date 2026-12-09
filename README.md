# dovi-ko-reverse-eng

Research workspace for the Dolby Vision `dovi.ko` used with CoreELEC on Ugoos
AM6+/AM6B+ (Amlogic S922X-J).

**Status:** patched module and CoreELEC image acquired; source revisions pinned
and downloaded; image identity, 17 CRC records and callback slots compared.
15 CRCs match; 2 differ. No replacement C or hardware validation. See
[acquisition evidence](docs/8wj-acquisition.md),
[image/ABI findings](docs/lrs-image-abi.md),
[parser lifecycle](docs/4mk-parser-lifecycle.md),
[bounded process contract](docs/w0i-process-contract.md),
[bitstream/header bounds](docs/r8x-header-bounds.md),
[header/reference validation](docs/3sm-header-references.md),
[oracle/harness specification](docs/juv-oracle-harness.md),
[oracle source comparison](docs/52a-oracle-sources.md),
[ETSI applicability/private-use review](docs/dzh-etsi-applicability.md),
[private syntax projections](docs/qzh-private-syntax-projections.md),
[complete-input evidence blocker](docs/lda-complete-input-blocker.md),
[BDA source follow-up](docs/432-bda-source-gaps.md),
[selected libdovi domain/CRC basis](docs/ved-libdovi-domain.md),
[provisional private candidate](docs/fmw-candidate-audit.md),
[isolated libdovi comparison](docs/3qp-libdovi-comparison.md),
[bounded composition arithmetic](docs/6m3-composition-case.md), and
[picture-oracle recommendation](docs/c4t-picture-oracle.md).

## Setup

Install Nix with flakes enabled and direnv with nix-direnv integration, then:

```sh
direnv allow
uv sync --locked
```

Alternatively, run `nix develop` and then `uv sync --locked`. Nix provides Python
3.13, uv, Git, ripgrep, `file`, and LLVM inspection tools. No Python dependencies
or distributable package are needed yet. Shell outputs cover x86-64 Linux,
AArch64 Linux, and Apple Silicon macOS; the pinned nixpkgs no longer supports
Intel macOS. See [CONTRIBUTING.md](CONTRIBUTING.md) for checks and workflow.

## Research target

[Source reconnaissance](docs/firmware-sources.md) distinguishes the Ugoos vendor
firmware from the separately supplied module used by CoreELEC. The exact device
variant and module/kernel pair must be established before reconstruction.

Acquisition and initial ELF inventory are recorded for the 20261013 Amlogic-no
candidate. Image identity now corroborates the pinned build; callback-table
bounds and full ABI equivalence remain open. Static multi-parser lifecycle now
maps three owned allocations, ignored flags and shared counter state. The bounded
DOVI process trace records framing, fixed output limits, partial-output behavior
and unsafe short/all-zero input paths. Static vectors are not runtime results.
Bitstream/header readers lack logical exhaustion errors and can consume stale
slot bytes or recycle tail bits. Header acceptance is not valid-RPU proof.
Header/reference validation now maps narrowed fields, persistent bitmap state
and a static accepted-header-to-NULL-reference error sequence. Four private,
independently checked patent-table syntax projections are now admitted for named
header claims only—not full-RPU validity or runtime behavior. A complete-input
audit of the patent's BDA non-reuse domain stopped at an unestablished omitted
coefficient-type rule; no complete RPU was generated or admitted. The bounded
source follow-up verified exact HEVC descriptors/trailing syntax, but the July
2015 white paper supplied no located omitted-sequence rule. A deliberate domain
change now selects pinned libdovi 3.4.0 format 18, explicit sequence information,
profile 7 and enabled residuals, with a provisionally accepted ISO 2000 CRC model.
ISO 2013 equivalence remains unchecked. Under revised evidence policy, ETSI composing
semantics and a pinned libplacebo residual consumer now justify one provisional
private 140-byte candidate. Two output-blind derivations match bytes/CRC and focused
checks pass; upstream-test exposure and shared-source/model limits are disclosed.
An approved offline sandbox comparison now accepts that unchanged input: libdovi
returns profile 7/FEL, matching fields and CRC, with no remainder. Reader-position
consumption is source-inferred, not directly measured. The ETSI-to-modern maximum
interpretation remains provisional, not a normative bridge. A subsequent
[composition exam](docs/6m3-composition-case.md) independently matches 36 exact
post-sampling intermediate samples using unchanged metadata. Spatial reconstruction,
GPU behavior and final integer HDR output remain untested.
This is implementation-based research, not BDA or rendered-FEL conformance. FFmpeg explicitly
credits dovi_tool, so their agreement is not independent corroboration. ETSI CCM 001
supplies CM semantics and HDR-DM transport syntax, not RPU wire-header grammar.
Private EU functional authoring is recorded; no public corpus is distributed.
National exceptions, patent applicability and rights for other copied expression
remain unestablished. The oracle/harness contract remains specified only;
full-wrapper corpus admission and execution remain blocked pending separately
scoped evidence, harness validation and approval. Hardware tests remain separate.
Source pins and successful module loading would not alone establish functional
compatibility.

Ultimate research goal: complete Dolby Vision/FEL playback on unrelated chips,
through portable metadata behavior, the same hardware on a new kernel, and
another demonstrably capable SoC. The [phased roadmap](.pi/plans/ijp-platform-neutral-dv-fel-roadmap.md)
sets evidence gates and hardware/driver capability questions. The
[picture-oracle investigation](docs/c4t-picture-oracle.md) separates module controls
from hardware pixel processing. The approved
[device inventory](docs/5dw-device-inventory.md) found CoreELEC 21.3 nightly on
Amlogic-ng/kernel 4.9.269, disabled VDIN DT nodes and no exposed VDIN device/class.
The [matching source map](docs/09s-ng-source-map.md) resolves kernel/media recipe
pins: video10/23 match frame-queue candidates, not proven composed-picture taps;
VIN is disabled in the build config and VDIN DMA-stop safety remains unresolved.
With no capture gear available, [VDIN feasibility](docs/fsn-vdin-feasibility.md)
keeps capture no-go: hardware-stop code exists, but queue/service ownership,
DMA drain and Dolby tap placement remain unproved. The approved
[ownership gap-fill](docs/ap9-vdin-ownership.md) confirms vb2 cleanup, not a
safe service/consumer lifetime. The [lifecycle readiness review](docs/vdin-lifecycle-readiness.md)
now retains a conditional contract and finite test-only model; capture remains
no-go. Next gate, separately scoped: authoritative G12B stop/access-completion
semantics. Pause VDIN progression pending that evidence; no rebuild or device trial.
Trusted module behavior on supported valid inputs remains a working assumption;
FEL contribution and paired reference pictures remain unverified. Pre-display tap
access, capture precision, target-chip capabilities and performance remain unresolved.
Current decision: [reconciled contracts](docs/mainline-contract-reconciliation.md)
and [readiness review](docs/mainline-feasibility-readiness.md) retain **NO-GO for
port planning**. Seven responsibilities and six DB boundaries now name concrete
providers, mismatches and remaining proof. Ten owned follow-ups (c54.20–c54.29)
plus existing physical-display work c54.19 replace the generic next-gap list;
research completion is not a feasible or measured playback port.
[Current research authority](docs/research-authority-boundaries.md) permits isolated
VM/container compilation, safe remote collection and low-risk temporary changes
with established entirely remote restoration. Physical access/UART/flashing remain
unavailable; consequential action gates and proof requirements remain.
The [selected baseline](docs/mainline-target-baseline.md)
pins Linux v7.2.11 and the user-reported installed 5.15 Piers rc1 reference;
acquired nightly sources and historical 4.9 evidence remain distinct. Same S922X-J
is the first milestone, retaining the supported-stack premise and deferring
pictures/VDIN. Enforcing ABI, producer/failure safety, paired decode/surface joins,
physical completion, transport and remaining generated/resident identity block
integration. [Source-identity intake](docs/mainline-source-intake.md)
now verifies all seven files and corroborates the original target/rc1 pins.
rc1 common_drivers differs from retained nightly; media_modules-aml shares its
base pin, not proven build/runtime identity. Related retrieval is broadly approved.
[Effective rc1 source stack](docs/rc1-effective-source-stack.md) resolves tracked-default
selection, one kernel patch, config transformations and pinned compiler metadata.
Five Dolby/video/vframe anchors match nightly bytes; nine surrounding files differ.
[ABI/provider resolution](docs/mainline-abi-provider-resolution.md) now identifies
rc1 CFI fallback stubs, target allocator/KCFI differences, embedded canary offset,
conditional short-table/state hazards and matching partial nested-layout anchors.
[Control settings access and bounds](docs/control-settings-access-bounds.md) maps
all declared fields and fixed output spans. Unchecked serializer failures, signed
TLV lengths and stale outputs still prevent an end-to-end bounds or ABI pass;
serialization retains concrete follow-ups.
[Producer invariants and failure closure](docs/control-producer-invariants.md)
narrows configured counts and level-2 scratch width, traces partial publication,
and identifies source-rewrite packing mismatch. Supported-input reachability and
end-to-end failure closure remain unproved.
[Enforcing host ABI](docs/enforcing-module-host-abi.md) maps all ten CFI slots and
152 slowpaths/147 indirect calls, compiler-protocol differences and import
preconditions. No as-is enforcing route is established; generated/compiler
identity evidence remains required. [Compatibility/identity ledger](docs/enforcing-host-compatibility-ledger.md)
narrows nine type-ID candidates, packaged protection settings and exact remaining
artifact/identity requests; no build or device access follows from this ledger.
[Parser/control lifetime](docs/parser-control-lifetime.md) closes selected source
caller paths and distinguishes VSYNC serialization/implicit IRQ RCU from late
remapping and preemptible-control teardown gaps. Built-in seed excludes modular
remove witnesses; synthetic event checks are not runtime or safe-unload proof.
[Parser framing/history](docs/parser-framing-history-contract.md) gives sufficient
local scan/copy preconditions and conditional serializer bounds, narrows ordinary
single-slot event counts, and distinguishes reset from fresh state. Failed-record
reuse and complete input validation remain open; synthetic checks are not safety
or decoding proof.
[Decode/provider resolution](docs/mainline-decode-provider-resolution.md) traces
rc1 player/paired scheduling and firmware selection. Selected target Meson driver
lacks HEVC codec/paired scheduling and exports 8-bit capture; DRM has a compressed
10-bit consumer, not a proved paired Dolby path. Exact libamcodec, lawful firmware
access and precision/lifetime joins have bounded follow-ups.
[Submission/recovery](docs/libamcodec-submission-recovery.md) closes Kodi caller
retry and FIFO pairing semantics, with checked partial-write/error/drain witnesses.
Exact libamcodec acquisition, AU identity and lossless generation recovery remain
blocked; true/queue-empty do not prove complete submission or drain.
[HEVC firmware identity/access](docs/hevc-firmware-identity-access.md) binds the
candidate pack blob to its change declaration and resolves local/TEE selectors,
cache and fallback behavior. Exact member bytes, applicable rights and installed
security state remain F1–F3 blockers; static acquisition is proposed, not approved.
[Paired HEVC/surface route](docs/paired-hevc-surface-route.md) distinguishes reusable
codec/DMA/FBC primitives from missing paired context, precision-preserving exports
and failure-aware drain. Swap timeout can still publish valid context; public HEVC
patch supplies no paired Dolby route. P1–P4 remain source/design obligations.
[Display/provider resolution](docs/mainline-display-provider-resolution.md) identifies
rc1 G12/RDMA/hdmitx20 providers and target DRM/resource/HDMI mismatches. Physical
latch, final-read retirement and TV-led tunnel integrity remain unproved;
[G12 transaction/resources](docs/g12-display-transaction-resources.md) now maps
core programming and shared ownership, including RDMA word/descriptor mismatch
and conditional memory gating. [Latch/retirement/drain](docs/display-latch-retirement-drain.md)
traces provider/keeper returns, DRM backing release and teardown errors. D1–D3
remain unproved physical contracts; bounded experiments require concrete preflight.
[Static protocol recovery](docs/display-static-protocol.md) adds executable stop/rearm
counterexamples, accessor/CRC side effects and per-domain observation limits.
A performed no device access. B now opens for safe discovery/partial experiments;
C opens for assessment only, not intervention. Missing final-read visibility limits
claims, not every narrower investigation. [Stock discovery](docs/display-stock-observability.md)
now confirms bracketed rc1 identity and actual Dolby module state; config is not
exposed. Second metadata pass finds five `video:*` events, global `nop` tracer,
recording flag1 and no enabled-event entries; availability is not physical coverage.
Source review excludes unsafe RDMA counter reads and raw-pointer `vframe` tracing.
Readiness pass rejects private-instance `encline` activation: stock enable paths
would expand global buffers and set a flag with no established runtime restoration.
[Perf alternative](docs/perf-encline-assessment.md) led to a separately preflighted
one-second count window:120 accepted encline counts on CPU0, zero on CPUs1–5;
six owned FDs closed and recorded controls matched, including unexpanded buffers.
A separately preflighted [CPU0 sampling window](docs/perf-encline-observation.md)
then exported60 alternating ENTER-VSYNC→AFTER-RDMA pairs, with encoder-line values
and43.1–109.3µs software timestamp gaps. Mapping/FD closed and recorded controls
matched. No playback change or physical-completion proof; B remains open.
A later [five-field snapshot](docs/display-stock-observability.md#sixth-metadata-pass-active-path-software-flags)
reports Dolby video-core/primary-enabled flags0 and requested RDMA mask0x51—not
player identity or applied mode. Subsequent [Kodi discovery](docs/kodi-control-discovery.md)
confirms read-only JSON-RPC responses from Kodi22.0rc1 and no reported active players;
`kodi-send` is present, not executed. Follow-up reports cached HPD1, screensaver active,
DPMS inactive; persisted CEC candidate says ignore TV standby and pause on deactivation.
[Selected-file metadata](docs/selected-media-validation.md) now confirms a10.67GB regular
file on the existing NFS4.2 soft mount, without reading content in those passes.
Ordinary Kodi effects received conditional approval for one short trial. Later status
reads identify a Skin Shortcuts OK alert and ignored SIGPIPE; neither proves playback
readiness. Normal disarmed rehearsal reaped its worker; a separate actual SSH-loss
test produced a guardian lease-loss cleanup receipt after parent death, then removed
that owned temporary file. No media opened. Later [path-environment comparisons](docs/kodi-path-environment.md)
match stock path spellings, including the KODI_HOME trailing slash; these are not cached
mappings. A further candidate-config snapshot finds no substitutions in two default
files, one master-profile literal and no cleanup-name matches among eight temp names.
The subsequently approved [one stock trial](docs/kodi-playback-observation.md) reported
owned item/progress, Dolby/video flags0→1→0, Stop written20.026s after arming and
post-Kodi idle; guardian reaped. UI and disable-state changes remained. **t07 is consumed.**
A separately authorized [combined capture](docs/combined-playback-encline-observation.md)
then recorded48 samples/24 pairs between active software-flag brackets: ENTER→AFTER
median2.843ms, followed by Stop/idle and both workers reaped. **h6q is also consumed.**
The [source map](docs/encline-interval-source-map.md) separates conditional frame,
Dolby/render and RDMA stages; existing debug timestamps need validity checks.
A later [read-only timing-mask check](docs/timing-mask-observation.md) found bit0 clear.
The [stage-witness design](docs/stage-witness-design.md) narrows the first question to
software timing, not iteration identity or DMA completion. [Lifecycle review](docs/probe-lifecycle-assessment.md)
found global hook/cleanup effects and hidden miss counters; a single-entry marker
split avoids the added return probe. Metadata now reports PMUtype6 and one exact
ftrace candidate. Conditional entry-only approval is recorded; two-FD owner passed
offline review/tests. Standalone integration and exact execution review then passed.
The [EAD attempt](docs/entry-probe-attempt.md) stopped at its initial device-state
gate; later metadata confirmed a changed boot UUID. A renewed WWL attempt used
fresh bindings and passed that gate, but lost the failed watchdog report. An
explicitly approved diagnostic retry retained a count-phase failure. The separately
approved final slot identified **an entry counter of zero**; no usable
samples. Owner reported FD/mapping closure, supervisor reported reaping, and
postchecks found no named target hook with unchanged controls—not kernel-cleanup
proof. A later read-only check found global probe intent enabled. Separately
approved offline inspection now shows the packaged display path performs the
wrapper's work inline and calls `vsync_rdma_config` directly, bypassing the chosen
wrapper entry. Resident-byte identity and the live failure cause remain unproved.
New approval08g then tested that boundary: [60 config-entry markers inside60
anchor windows](docs/rdma-boundary-observation.md), with baseline flags indicating
no active Dolby video. Reported FD/mapping cleanup and child reaping plus matching
post metadata do not verify kernel cleanup. First useful capture stopped08g;
all older grants remain consumed. Separate `kzc` playback/capture then observed
[24 active config-entry windows](docs/active-rdma-boundary-observation.md): median
ENTER→entry2.830ms and entry→AFTER21.792µs, not isolated function/Dolby durations.
Playback was observed idle; timestamp-normalized offline postchecks match while
reporting stock UI/disable-video changes. Kernel cleanup remains unverified.
First useful capture also stopped `kzc`; no automatic continuation.
The subsequent [dispatcher-entry trial](docs/dv-process-entry-observation.md)
observed24 active windows: median ENTER→dispatcher entry0.387ms and
entry→AFTER2.455ms. Most observed time lies after dispatcher entry, but is not
isolated dispatcher duration. Playback returned idle and post metadata matched;
UI changes and unverified kernel cleanup remain. This trial also stopped.
A [settings-update entry trial](docs/dv-setting-entry-observation.md) then observed24
windows: median ENTER→setting entry2.790ms and entry→AFTER45.958µs. These separate
placements focus further source work on dispatcher processing, not a measured
cross-trial function duration. Post metadata matched; kernel cleanup remains unverified.
A subsequent [control-wrapper presence trial](docs/dv-control-path-presence-observation.md)
observed `amdv_control_path` entry in each of24 usable windows. This is bounded
wrapper presence, not vendor callback work or duration; zero/outside-only results
would be inconclusive. Trial/postcheck consumed, controls released, D1–D3 unresolved.
A later [host accepted-result witness](docs/host-accepted-result-observation.md)
observed24 contained `update_stb_core_setting_flag` entries in24 usable windows.
Legacy callers, SDR retry and zero/already-set flags limit interpretation: not
unique callback success, changed settings or hardware completion. Trial/postcheck
consumed; controls released; kernel cleanup and D1–D3 still unverified.
[TV-led tunnel/transitions](docs/tv-led-tunnel-transition-contract.md) resolves
internal YUV4448 versus RGB8 signaling, fractional-clock differences and packet/
worker transition hazards. T1–T4 retain identity, bit-exact carrier, wire packets
and cancellation evidence; G1–G4 remain. Software completion is not final-read proof.
[rc1 build provenance](docs/rc1-build-provenance.md) records declared release identities
and missing build records. [Measured rc1 release evidence](docs/rc1-release-container-evidence.md)
now adds one approved tar, 91 member hashes, GitHub build instructions and embedded
configuration recovered from packaged `configs.ko` in an isolated Linux container.
That configuration differs from the seed at 14 settings. Approved device reads
now match kernel/SYSTEM/configs module hashes to package bytes and confirm selected
`dovi.ko` file hash. Those earlier passes filtered the wrong module name and
stopped before final boot/config checks. B's later metadata-only pass observes
`dovi_gen_5_15_2026` Live with matching start/end boot IDs; `/proc/config.gz` is absent.
Boot/live DT hashes still differ from release DTBs. Original logs are unavailable
from user/rechecked public CI;
config-to-KERNEL and loaded-byte correspondence remain unproved.
A small kernel/hardware adapter remains a hypothesis, not an established architecture.
Compiling or loading against one kernel does not prove correct video/FEL output;
"any Linux kernel" is not a supportable compatibility promise. The
[isolated comparison](docs/3qp-libdovi-comparison.md) completes one libdovi check,
not the next vendor-side ABI/state/framing or harness gate; those require separate
scope and approval. The historical BDA route stays blocked; explicit sequence
fields avoid its missing inferences rather than resolving them. No harness implementation or execution starts automatically.

Keep binary inputs under ignored `artifacts/`. Public download availability does
not establish redistribution rights or a license for reconstructed code.
