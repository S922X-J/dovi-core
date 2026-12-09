# Firmware and module sources

Research date: 2026-10-13 UTC. This page preserves source reconnaissance.
Subsequent [acquisition and static inventory](8wj-acquisition.md) records the
current Amlogic-no candidate, hashes, source pins and unresolved compatibility.
[Offline image/ABI analysis](lrs-image-abi.md) now corroborates its build identity
and compares all 17 CRC records (15 match, 2 differ); runtime remains untested.
[Parser lifecycle analysis](4mk-parser-lifecycle.md) maps static allocation,
reset/release ownership and shared-state limits against pinned callers.
[Bounded process analysis](w0i-process-contract.md) records DOVI framing,
fixed output limits, partial errors and an unmeasured vector/oracle matrix.
[Bitstream/header bounds](r8x-header-bounds.md) distinguishes logical overreads
from arena bounds and records header errors, tail recycling and static vectors.
[Header/reference validation](3sm-header-references.md) maps semantic tables,
narrowing and retained bitmap state, including a static NULL-reference error
sequence; no runtime or independent format oracle is claimed.
[Oracle/harness specification](juv-oracle-harness.md) defines independent
corpus admission and an isolated offline contract. No full-wrapper corpus or
implemented harness is available; execution remains blocked pending separate
sourcing, validation and approval. [Oracle source research](52a-oracle-sources.md)
compares published syntax, related open-source parsers and sample leads;
shared FFmpeg/dovi_tool ancestry prevents counting them as independent votes.
[ETSI applicability and private EU use](dzh-etsi-applicability.md) bounds CCM
semantics versus RPU grammar, denominator/profile domains and rights evidence.
ETSI is not an RPU wire-header oracle.
[Private syntax projection report](qzh-private-syntax-projections.md) now admits four
locally authored, blind-checked patent-table records for narrow header claims.
Bytes/expectations stay ignored and private; no full-RPU, conformance, reference
state, vendor-return or FEL claim follows. No execution is authorized.
[Complete-input audit](lda-complete-input-blocker.md) selects the patent's BDA
non-reuse domain and identifies a missing absent-sequence coefficient-type rule.
No complete RPU was generated or admitted. The [bounded BDA source follow-up](432-bda-source-gaps.md)
verified exact HEVC descriptors/trailing syntax, but found no omitted-sequence
rule in the July 2015 white paper. The [ved decision](ved-libdovi-domain.md) now
selects an explicit alternative: pinned libdovi 3.4.0 format 18, sequence-present,
non-reuse profile 7 with residuals enabled. Supplied ISO 2000 Annex A supports a
provisional CRC model; equivalence to the referenced 2013 edition stays unchecked.
This changes the research domain, not historical BDA evidence. The authorized
[fmw candidate audit](fmw-candidate-audit.md) initially stopped at NLQ semantics.
Revised evidence policy now permits one provisional private 140-byte candidate,
justified by referenced ETSI composing clauses and pinned libplacebo consumer code.
Two output-blind derivations match, with upstream-test exposure and shared-source/
model limits disclosed. Focused checks do not prove normative or rendered FEL;
maximum correspondence remains provisional. The separately approved
[3qp offline comparison](3qp-libdovi-comparison.md) now observes libdovi accept
that unchanged candidate with matching fields/CRC, profile 7/FEL and no remainder.
Reader consumption is source-inferred, not cursor telemetry. Vendor execution,
harness and hardware gates remain closed. The later [6m3 composition exam](6m3-composition-case.md)
checks 36 exact post-sampling intermediate samples with unchanged metadata and no
new acquisition. It excludes spatial reconstruction, final HDR quantization and
GPU execution; it is not rendered-FEL proof. The [c4t investigation](c4t-picture-oracle.md)
ranks picture-observation routes using the earlier 5.15 candidate. Module
controls are not pictures, and no pre-display tap or paired captured output is
established. User has a DV-capable TV but no capture gear. The approved
[5dw inventory](5dw-device-inventory.md) records the historical CoreELEC 21.3
nightly/Amlogic-ng/kernel 4.9.269 stack and hashes three on-disk files without
acquiring binaries. VDIN DT nodes are disabled; no VDIN device/class was found.
The [09s source map](09s-ng-source-map.md) resolves this build's kernel/media
recipe pins and inspects matching text sources under separate approval. Video10/23
match frame-queue candidates; pinned config disables VIN and VDIN DMA-stop safety
is unresolved. The [fsn feasibility report](fsn-vdin-feasibility.md) traces a real
hardware-stop path but no proven V4L2-to-service quiescence contract. The approved
[ap9 gap-fill](ap9-vdin-ownership.md) verifies 31 pinned text files and establishes
vb2 cleanup, not idle-before-release. The [lifecycle readiness review](vdin-lifecycle-readiness.md)
retains a conditional contract and finite synthetic model, not vendor or hardware
validation. Next gate requires separately scoped authoritative G12B stop/access-
completion semantics; pause VDIN progression pending evidence. Capture and VDIN
rebuild remain no-go. Pre-DM placement and precision remain unknown.
Current decision: [reconciled contracts](mainline-contract-reconciliation.md)
and [readiness](mainline-feasibility-readiness.md) retain **NO-GO for port planning**.
Seven responsibilities/six DB boundaries now identify concrete providers and
mismatches, not blanket capability absence. Remaining research is owned by
c54.20–c54.29 plus existing physical-display task c54.19.
[Current authority](research-authority-boundaries.md) permits isolated compilation,
safe remote collection and low-risk temporary stock changes with established
entirely remote restoration. Physical access/UART/flashing remain unavailable;
binary acquisition/expanded inspection and other consequential actions retain gates.
The [approved baseline](mainline-target-baseline.md)
selects Linux v7.2.11 and user-reported installed 5.15 Piers rc1; acquired nightly
comparison sources and historical 4.9 observations remain separate. Enforcing
ABI, producer/failure safety, paired decode/surface joins, physical completion,
transport and generated/resident identity remain blockers.
S922X-J stays first; pictures/VDIN remain deferred. [Source-identity intake](mainline-source-intake.md)
now verifies all seven files and corroborates target/rc1 pins under broad related
retrieval approval. rc1 common_drivers differs from retained nightly;
media_modules-aml shares its base pin, not proven build/runtime identity.
[Effective rc1 source stack](rc1-effective-source-stack.md) now resolves tracked-default
selection, actual patch text, config transformations and pinned compiler metadata.
Five Dolby/video/vframe anchors match nightly bytes; nine surrounding files differ.
[ABI/provider resolution](mainline-abi-provider-resolution.md) identifies rc1 CFI
fallback stubs, target allocator/KCFI differences, embedded canary offset and
conditional registration/lifetime hazards, with partial nested byte-layout matches.
[Control settings access and bounds](control-settings-access-bounds.md), `c54.7`,
now maps declared fields and fixed output spans; unchecked serializer errors,
signed TLV lengths and stale output prevent a total safety pass.
[Producer invariants and failure closure](control-producer-invariants.md), `c54.18`,
narrows configured initialization and level-2 width bounds, traces parser/serializer
partial publication and source-rewrite packing. No supported-input failure or
end-to-end safety pass is established; exact transitive gates remain.
[Enforcing host ABI](enforcing-module-host-abi.md), `c54.8`, maps CFI IDs/calls,
compiler-protocol differences and allocation/CPU/string requirements. No as-is
enforcing route is established; generated/compiler identities, lifetime and
parser boundaries remain explicit follow-ups.
[Compatibility/identity ledger](enforcing-host-compatibility-ledger.md), `c54.20`,
reproduces nine accepted type-ID candidates, selects multi-parser declarations,
and distinguishes packaged protection settings and retained target-build records
from generated/runtime proof. Requests G1–G5 grant no acquisition/device authority.
[Parser/control lifetime](parser-control-lifetime.md), `c54.9`, maps selected
scheduler and teardown callers. Late mapping and task-context control defeat
whole-consumer drain; IRQ RCU and built-in `__exit_p` exclude narrower witnesses.
Source histories and synthetic checks do not attest installed behavior.
[Parser framing/history](parser-framing-history-contract.md), `c54.10`, establishes
local trim preconditions, conditional serializer bounds and reset/history limits.
Failed-record reuse and full input validation remain open. Existing source/module
bytes were rechecked; no acquisition or target execution occurred.
[Decode/provider resolution](mainline-decode-provider-resolution.md) identifies
rc1 paired scheduling and conditional local firmware startup, plus a tracked pack
blob identity—not acquired payload, installed bytes or license permission.
Target Meson codec/paired-scheduler and precision-preserving export gaps now have
concrete evidence; its DRM compressed 10-bit consumer is not a full paired path.
[Submission/recovery](libamcodec-submission-recovery.md), `c54.11`, now traces
caller retry, pairing and partial-write/error/drain contracts. Exact proprietary
libamcodec remains an acquisition/access blocker; its recipe digest is not an
acquired archive hash or permission. Static archive/header inspection proposal
remains unapproved. [HEVC firmware identity/access](hevc-firmware-identity-access.md),
`c54.12`, ties the candidate blob to a `0.4.222-ga808511` change declaration, not
parsed member bytes or installed SHA-256. Local/TEE ABI and cache/fallback rules
are sourced; F1–F3 retain exact bytes, supplier rights and installed security state.
The linux-firmware Amlogic grant is not shown to cover this pack. Static acquisition
remains separately gated. [Paired HEVC/surface route](paired-hevc-surface-route.md),
`c54.13`, adds pinned allocator/DMA text and a versioned public GPL HEVC patch
comparison. Neither source availability nor compressed 10-bit consumption closes
paired context, both exports, firmware rights or failure-aware drain; P1–P4 remain.
[Display/provider resolution](mainline-display-provider-resolution.md) resolves
rc1 G12/RDMA/hdmitx20 and target DRM/resource/HDMI providers, not physical latch,
final read or tunnel integrity. [G12 transaction/resources](g12-display-transaction-resources.md),
`c54.14`, reuses retained text to resolve programming/ownership boundaries and
RDMA unit mismatch; no new acquisition or physical-latch proof in that task.
[Latch/retirement/drain](display-latch-retirement-drain.md), `c54.15`, adds public
keeper/provider and DRM teardown text plus a pinned Fuchsia RDMA comparison.
Neither related-chip protocol nor timeout/reference release proves S922X-J final
read. D1–D3 and G1–G4 remain; physical evidence is still uncollected.
[Static protocol recovery](display-static-protocol.md), `c54.19.1`, adds five pinned
public text sources, retained module-reference checks and finite test-only stop/rearm
cases. Direct MMIO, cached values and mutating CRC reads are distinguished; no
new binary acquisition, vendor execution or device access occurred in A.
B now opens for preflighted safe discovery/partial experiments; C for assessment
only. [B stock discovery](display-stock-observability.md) records three bounded
metadata-only passes: matching start/end boot identity, actual Dolby module Live,
absent exposed config, stock names, trace descriptors and readiness metadata. Five `video:*` events
are available; global tracer is `nop`, recording flag1, enabled-event list empty.
Six new pinned public text sources explain descriptor handlers and candidate video
records; no binaries acquired or tracing activated. Unsafe RDMA counter reads and
raw-pointer `vframe` tracing are excluded. Readiness observes unexpanded global
buffers; reviewed stock enable paths would change global state without established
runtime restoration, so private-instance activation was not attempted. No new
source acquisition was needed for that gate. [Perf alternative assessment](perf-encline-assessment.md)
adds 13 pinned K public text sources and reuses prior C/event/config evidence:
count-only registration bypasses the inspected direct expansion path, not all shared
effects. That assessment did no device access. Subsequent support discovery and
separately preflighted perf counting add ten pinned K public text files (including
rejected meminfo/sysinfo paths), not binaries. One nominal-second window accepted120
encline counts on CPU0; six FDs closed and recorded controls/identity matched.
A fifth metadata pass located existing libatomic without binary reads. A separately
preflighted [CPU0 perf sampling window](perf-encline-observation.md) then exported120
sanitized samples/60 ENTER→AFTER pairs; mapping/FD closed and recorded controls matched.
Four GCC14.2 atomic reference texts (not installed-version attestation) and three
additional pinned K exit/mmap texts support review. A sixth five-field status pass
reuses eight C source hashes, acquiring no new source/binary: Dolby video-core and
primary-enabled flags0, requested RDMA mask0x51; full player/applied-mode identity
remains unknown. Review excludes resource-claim reads and further unsafe formatters.
A later [Kodi status discovery](kodi-control-discovery.md) adds11 pinned X public text
sources, no binaries. Read-only loopback JSON-RPC reports Kodi22.0rc1 with the same
reported X revision and no active players; sender metadata confirms a regular
`kodi-send` file, not usability. At that checkpoint selected private media was untouched;
actual format and playback/restoration remained gated. Display-off
follow-up adds12 pinned X texts and13 reused hashes: cached HPD1, screensaver active,
DPMS false; persisted CEC candidate ignores TV standby and pauses on deactivation.
No active CEC power query or proof of actual TV power/cause; the clip was not started in that pass.
Later [selected-file metadata](selected-media-validation.md) adds four pinned K texts
and reuses two hashes for mount/path handling: existing NFS4.2 soft mount, regular
10,665,258,820-byte file. No media content read; labels do not verify actual format.
Private playback-preflight X sources identify wake/playlist/history effects requiring
an explicit boundary decision before ordinary stock-player mutation. Decision`t07`
accepted those effects conditionally for one short trial; these preparatory passes performed no playback.
Further pinned X/K text review and [readiness metadata](kodi-control-discovery.md#playback-readiness-follow-ups)
cover native player candidates, current OK alert and process signal disposition.
These remain candidate-source/metadata evidence, not linked binaries or cancellation
proof. Normal disarmed rehearsal checked owned-client mask/EOF/reaping; a separate
actual SSH-loss test recorded guardian cleanup after parent loss and removal of its
owned tmpfs receipt, reusing30 source pins. Neither proves armed Stop or universal
survival. Those rehearsals performed no playback or physical-gate clearance.
A later [one stock trial](kodi-playback-observation.md) reused89 source records and
reported owned progress, software Dolby/video flags0→1→0 and Stop/idle with guardian
reaped. It consumed`t07`; no binary acquisition, tracing, bitstream-format proof or
D1–D3 clearance followed. A separately approved [combined observation](combined-playback-encline-observation.md)
reused122 source/provenance records and captured48 sanitized CPU0 events between
active software-flag brackets, then Stop/idle and both workers reaped. h6q is consumed;
no binary acquisition or D1–D3 clearance followed. The [interval map](encline-interval-source-map.md)
separates conditional stages; a later [timing-mask read](timing-mask-observation.md)
observed bit0 clear without changing it. A retained-source [stage-witness design](stage-witness-design.md)
separates wrapper timing from iteration identity. The [lifecycle assessment](probe-lifecycle-assessment.md)
adds14 pinned public Linux texts: global hook effects and incomplete cleanup/miss
visibility remain. Subsequent binding metadata reports PMUtype6/one exact ftrace
candidate, not instruction eligibility. Three further public text retrievals
(two new files, one identical header repeat) support that read. Conditional
entry-only approval was recorded; standalone integration and exact review passed.
The [EAD attempt](entry-probe-attempt.md) stopped before probes at the initial
device-state gate; later metadata found a changed boot UUID. Renewed WWL authority
and fresh bindings permitted a further attempt, which lost its watchdog failure
details. A separately approved diagnostic retry retained a count-phase failure;
a final approved slot reported an entry counter of zero, with reported
FD/mapping closure and child reaping but no usable samples. Later metadata again
found no named target hook and unchanged controls, not kernel-cleanup proof. No new
source/binary acquisition in that final-slot checkpoint. A subsequent read-only
check observed global probe intent enabled, with three additional pinned public
helper sources. Approval `1et` then covered offline extraction/inspection of the
existing rc1 KERNEL member: only its kernel component was decoded, not its ramdisk.
The packaged display path contains inline wrapper work and directly calls
`vsync_rdma_config`, bypassing the chosen wrapper entry. No download or device
operation occurred. This is packaged-code evidence, not resident identity or a
proved live failure cause. New approval08g subsequently yielded
[60 config-entry markers inside60 anchor windows](rdma-boundary-observation.md),
reusing55 source/provenance bindings without new acquisition. Baseline software
flags were not Dolby-active. Reported resource cleanup/reaping and matching post
metadata are not kernel-cleanup proof. First useful capture stopped08g; older
grants remain consumed. Separate `kzc` then observed
[24 config-entry windows during selected playback](active-rdma-boundary-observation.md),
with active software flags and a verified local capture-before-Stop ordering gate.
It reused143 source/provenance bindings; no new source/binary acquisition.
A tested offline correction excludes only library observation UTC from the post
comparison; sealed evidence remains unchanged. `kzc` also stopped on useful capture;
kernel cleanup and D1–D3 remain unverified.
Separate `0ib` packaged-call inspection and a [dispatcher-entry trial](dv-process-entry-observation.md)
then observed24 active windows, reusing143 source bindings without acquisition.
Median entry→AFTER was2.455ms, not isolated dispatcher duration. Matching post
metadata and reported cleanup do not close the same kernel/physical gaps; this
trial also stopped on useful capture. Standing campaign work then inspected the
packaged settings-update successor and observed [24 setting-entry windows](dv-setting-entry-observation.md),
again without acquisition. These are separate marker placements, not a measured
dispatcher duration; kernel/physical evidence gaps remain.
A later [control-wrapper presence trial](dv-control-path-presence-observation.md)
observed24 contained `amdv_control_path` entries in24 usable windows, without new
acquisition. Its outer verifier checks236 source records and162 historical hashes.
Wrapper presence is not downstream vendor work or duration; kernel/physical gaps remain.
The [host accepted-result witness](host-accepted-result-observation.md) then observed24
contained `update_stb_core_setting_flag` entries. Existing packaged/source inspection
shows nonnegative-result gates, with legacy-caller/SDR-retry/unchanged-flag limits.
No acquisition; outer verification joins232 source/provenance records and279 historical
hashes. Accepted-result-path presence is not settings change or hardware completion.
[TV-led tunnel/transitions](tv-led-tunnel-transition-contract.md), `c54.16`, adds
45 pinned public source texts for player/format, PQ/EDID and target bridge closure.
Internal YUV4448 and RGB8 signaling differ intentionally; fractional PLL, partial
packet writes and delayed work still need T1–T4 identity/physical evidence.
Packet/pixel experiment is separately gated and unexecuted;
[rc1 build provenance](rc1-build-provenance.md), `c54.6`, records release-container
SHA-256 declarations and missing build records. [Measured rc1 release evidence](rc1-release-container-evidence.md),
`c54.17`, adds an approved update tar, 91 member hashes, GitHub build instructions,
SYSTEM inventory and packaged `configs.ko` embedded configuration (14 seed-state
differences). Trusted Linux-container parsers were installed under additional
approval; no vendor build/payload execution or firmware decoding occurred.
Later approved device reads confirm kernel/SYSTEM/configs and selected dovi.ko
file identities. User reports `dovi_gen_5_15_2026` loaded; collector wrongly omitted
that known module name. Snapshot stopped at firmware symlink before config/final
boot checks; B's later metadata-only pass supplies its own bracketed identity,
not retroactive completion of those passes. Reused `../linux-ugoos-am6b` firmware-pack hash remains historical,
not a selected-member/loaded identity.
Boot/live DT hashes differ from release DTBs; original build logs unavailable
from user/rechecked public CI. Loaded-byte identity remains unproved.
Recipe correspondence does not attest running bytes. Loaded-file identity, full
stack reproducibility and FEL contribution remain unverified. Trusted-module correctness
is a bounded working premise, not new measurement or authority for further runtime work.
HTML sources below returned HTTP 200 and were read with `agnt web-fetch` after
`agnt web-search` discovery.

## Findings

### 1. CoreELEC's S922X-J installation target

[CoreELEC installation guide](https://discourse.coreelec.org/t/guide-s922x-j-ugoos-am6b-coreelec-ng-installation-and-faqs/51231)
lists Ugoos AM6+, AM6B+, and Minix U22X-J (Max). It specifies:

- `CoreELEC-Amlogic-ng.arm-21.3-Omega-Generic.img.gz`.
- A separate `dovi.ko` copied to the boot partition.
- For AM6B+, `g12b_s922x_ugoos_am6b.dtb` renamed to `dtb.img`.

Reply 20 by vpeter says some devices supply the correct module from Android;
otherwise it must be copied manually, and it will not be bundled in the image.
This is a maintainer statement, not an independently inspected image inventory.

The [21.3-Omega release page](https://github.com/CoreELEC/CoreELEC/releases/tag/21.3-Omega)
exists and describes the release. Its asset list did not render in the fetched
HTML; the image filename above comes from the installation guide.

The [CoreELEC Ugoos wiki](https://wiki.coreelec.org/coreelec:ugoos) distinguishes
AM6/AM6 Plus/AM6 Pro device trees from AM6B Plus. Do not select firmware merely
from the shorthand "AM6". Exact physical variant remains unconfirmed.

### 2. Standalone module linked by that guide

The guide's primary download points to a **Stream DV8555 Altice Android dump**,
not a Ugoos stock firmware image. Observed source coordinates:

```text
Host: dumps.tadiphone.dev
Repository: dumps/stream/dv8555-altice
Ref: franklin-user-12-STTC.220815.001-20230722-release-keys
Member: odm/lib/modules/dovi.ko
```

The exact raw endpoint is available via the guide's first `dovi.ko` link.
A headers-only check returned HTTP 200, `application/octet-stream`, and
`Content-Length: 1292544`. This establishes endpoint availability only, not
binary identity, authenticity, architecture, version, or compatibility.
No SHA-256 is available because no binary was downloaded. The guide also
lists Google Drive and Mega mirrors; their contents were not checked.

**Recommended first acquisition:** this guide-linked standalone module, after
approval, for the historical CoreELEC `-ng` target. Record its exact final URL
and SHA-256; do not describe it as extracted from Ugoos stock firmware.

### 3. Ugoos stock firmware source

[Ugoos stable firmware v0.5.4 announcement](https://ugoos.com/stable-firmware-version-0-5-4-for-x2-x3-am6-families-available)
(2022-10-18) publishes an AM6-family firmware folder link under "Ugoos AM6".
Its changelog names Dolby Vision changes and a new CoreELEC build.

This is the verified vendor entry point for stock firmware research. Folder
contents, exact archive names, module presence/path, and hashes remain unchecked.
Version 0.5.4 is a located release, not a claim about the latest available version.
Do not assume it contains the same module as the installation guide.

### 4. Useful comparison targets, not interchangeable modules

[64-bit Dolby Vision module for S922X](https://discourse.coreelec.org/t/64bit-dolby-vision-module-for-s922x/50909)
(2024) describes an Amazon Fire TV Cube 2nd-generation firmware source and
`/vendor/lib/modules/dovi_vs10.ko`. The author reports a 64-bit kernel/module
and preliminary loading on other hardware with black video/OSD problems.
This is useful comparative evidence that loading does not establish functional
compatibility. We have not acquired that artifact or verified its ELF headers.

[CoreELEC FEL / Amlogic NO support](https://discourse.coreelec.org/t/fel-amlogic-no-support/58631)
(2026) names `5.15_2.6_dovi_patched_fix_fel.ko`, superseding
`5.15_2.6_dovi_patched.ko`, and includes an S922X success report. This is a distinct
newer target; do not mix it into the historical `-ng` baseline or treat the older
guide's statement about FEL availability as current for all CoreELEC branches.
The user-supplied current attachment has since been statically inventoried;
its original retrieval URL remains unverified. Runtime claims have not been
independently tested. See [acquisition evidence](8wj-acquisition.md).

## Binary-analysis sequence

Acquisition and initial ELF inventory are now recorded for the newer candidate.
Image identity and initial ABI comparisons are also recorded. The sequence below
remains the broader workflow; full ABI and behavioral evidence are still needed.

1. Confirm AM6+ versus AM6B+ and the intended CoreELEC/kernel version.
2. Acquire one approved module into ignored `artifacts/`; record URL, UTC time,
   byte size, SHA-256, and any containing firmware/member path.
3. Inspect with `file`, `llvm-readelf`, and `llvm-objdump`: ELF class/machine,
   sections, `.modinfo`/vermagic, symbol versions, imports/exports, relocations,
   and entry points. Never infer module architecture from an image's `arm` label.
4. Identify the matching kernel source revision/config and existing open-source
   Dolby Vision integration before reconstructing interfaces already available.
5. Establish whether the blob contains processing algorithms, vendor glue, or
   both; use focused decompilation only after this inventory.
6. Build tests for recovered behavior, then choose a bounded kernel/hardware
   target for a C implementation. No module execution or device flashing is
   authorized by the current reconnaissance scope.

## Portability limits

Recovering equivalent C is a research goal, not a guarantee of recovering the
original source. Kernel APIs/configuration, architecture, vendor video drivers,
and hardware interfaces constrain portability. Secure firmware or provisioned
state may also matter; these are unresolved hypotheses until the artifact and
its integration are examined.

Separate algorithmic code from kernel integration only when evidence supports
that boundary. A compile or successful module load is not proof of correct
Dolby Vision/FEL output. No "any Linux kernel" support claim is justified.
Publicly hosted firmware does not establish rights to redistribute the binary
or reconstructed implementation; licensing remains unresolved.
