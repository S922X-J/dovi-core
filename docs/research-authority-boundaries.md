# Current research authority and recovery boundaries

Owner: `dovi-ko-reverse-eng-c54.19`. Clarification recorded 2026-10-16;
applied 2026-10-17. Authority source: latest c54.19 notes and user request to
apply them to subtickets and remaining work. This updates prospective scope,
not historical permissions, evidence or closed-task outcomes.

> I want to clarify that you are allowed to use the VM or container to compile
> things. You are allowed to gather data from the device. you are even allowed
> to perturb the device in ways that are low-risk and can fully recover the
> device back to its original state. what we can't do right now is touch the
> device, or look at it, or flash a new image on it, or connect any kind of UART,
> etc.

“Touch/look” means unavailable physical access/inspection, not a ban on expressly
permitted remote collection. Earlier blanket source-only, no-build and no-device
planning restrictions are superseded within this scope. Consumed earlier grants
remain consumed; this clarification supplies new bounded authority. No repeated
permission question is needed for work demonstrably inside these boundaries.

## Standing campaign update — 2026-10-22

Approved decision `dovi-ko-reverse-eng-ozk` supersedes the earlier campaign-wide
method/count limits for c54 and directly related research. It permits autonomous
offline or isolated-VM artifact investigation, read-only checks, and reversible
mutations/probes assessed as low-risk for device recovery. Playback has no
campaign-wide duration or count quota; individual operations retain justified
technical bounds. Routine analysis, tests, review, fixes and reporting need no
new scope prompt. Reserve one exclusive-control window when genuinely needed.

Ordinary disclosed playback history/resume/playlist/UI effects remain accepted.
Higher or unknown recovery risk, unexplained failures, uncertain recovery or
failed safety checks stop the affected live path. Process reaping and FD closure
are not proof of kernel restoration. Consumed seals cannot be replayed, and this
record does not authorize safety-control bypass, unrelated host cleanup,
Pi/OS/toolchain changes, unrestricted downloads/disclosure or improvised recovery.
The earlier tables below retain their evidence/safety obligations where consistent
with this update; expanded *offline investigation of existing authorized artifacts*
no longer needs another function-by-function approval.

The [control-wrapper presence trial](dv-control-path-presence-observation.md)
stopped after its first validated capture; native/post seals are consumed and
controls released. This experiment's terminal result does not exhaust the standing
campaign or permit replay. Zero/outside-only presence results would also stop the
trial as inconclusive, not prove absence. Kernel cleanup and D1–D3 remain unverified.
The later [host accepted-result trial](host-accepted-result-observation.md) likewise
stopped on its first validated capture after exact native/post review and fresh
exclusive timing. Both seals are consumed and controls released. Its24 contained
helper entries do not authorize replay or certify changed settings/kernel cleanup.

## Allowed work and retained gates

| Class | Proceed within clarified scope | Limits |
| --- | --- | --- |
| Static research and isolated compilation | Related lawful source retrieval, existing authorized artifacts, offline tests and compilation in an isolated VM/container | Record source/config/toolchain/output identities and resource bounds. No privileged device passthrough, host-sensitive mounts or production effect. New build is a new candidate, not original-release attestation. Compilation does not authorize installing/loading/running vendor payloads |
| Remote collection | Existing owner-authorized reference device, verified transport/account/host key, reviewed bounded endpoints | Bind actual identity before collection; discovery may collect missing identity. Preserve start/end boot association where relevant. Inspect symlinks and handler/access semantics; no unreviewed traversal, raw memory/MMIO, read-clear/debug/security calls. Atime/audit effects remain possible |
| Temporary runtime perturbation | Low-risk stock controls whose original state is recorded and entirely remote restoration is established | Name exact action, question, effects, duration/data/action limits, stop and restoration checks before execution. Preserve remote control path. A reversible setting alone is insufficient; assess crashes, hangs, interrupted sessions and irreversible stream/evidence loss |
| Assessment only | Compare missing observability with stock evidence, static reconstruction and isolated builds before considering installed instrumentation | Assessment does not authorize deployment, installation, module loading, persistent tracing or other intervention |
| Separately gated | New deployment/install/module load, persistent/security/boot changes, unknown or high-risk effects, unproved remote recovery, binary acquisition or expanded artifact inspection, supplier contact | Exact consequential approval remains required. Rights/access/no-bypass rules still apply. Host setup outside authorized isolated environment remains separately scoped |
| Excluded/unavailable | Physical touch/inspection, cables/buttons/UART, flashing or replacement image, recovery requiring physical power cycle/UART/reflash | Do not propose these as available fallback. Do not attempt unsafe action on premise that owner can physically recover device |

A device action must have a written preflight: target/trust binding; exact endpoints
and effects; question and observable subset; original state; remote-recovery evidence;
action/time/byte limits; stop conditions; and restoration verification. This is an
engineering check, not a new human approval gate for already-authorized safe work.
Stop on identity drift, unexpected effects, trace loss/limits or loss of required
control/visibility. On failed restoration preserve evidence and report unresolved
state; no automatic reset/reboot/power cycle or improvised recovery. Do not start
when successful recovery depends on those unavailable actions.

Classify obstacles precisely: **unknown** evidence, **unsafe** effects,
**unauthorized** consequential action, or **out-of-scope/unavailable** physical
access. Do not convert one class into another or promise zero risk/full recovery.
Push, merge, destructive cleanup, security bypass, protected extraction and vendor
binary commits remain excluded from ordinary research authority. Pictures/VDIN
remain deferred. Port implementation and deployment are not approved by this update.

## c54.19 family and evidence thresholds

- **A / c54.19.1 stays closed:** source/model results and historical no-device scope
  remain intact. Its completion neither created this authority nor proves D1–D3.
- **B / c54.19.2 opens:** identify current device state and available stock
  observability, then select bounded partial experiments. Full physical final-read
  visibility is **not** a prerequisite for useful identity/observability discovery
  or a narrower question. Each experiment needs sufficient visibility for its
  stated question and safe execution/restoration; unobserved domains stay unresolved.
  Existing steady/one-seek/one-stop proposal retains limits of 60 seconds/64 MiB
  per trace, but is not an automatic three-trace run. Each action must pass preflight.
  Fault injection, modeset, hotplug, suspend and unbind are not presumed low-risk.
- **C / c54.19.3 opens for assessment only:** A already identifies missing
  generation-bound physical instrumentation. Assess that specific need without
  waiting for a documentation supply or a hardware run. Prefer stock/remote-safe
  routes; flashing is neither required nor available. Any justified intervention
  needs a separate exact gated execution item. C may conclude not needed.
- **Parent stays in progress:** D1 latch, D2 last-read/no-future-rearm and D3
  owner-wide drain acceptance remain unchanged. Software events, clean finite
  traces, build success and child closure do not establish physical safety.
  Timeout/uncertainty never authorizes free/reuse/power-off; retain both complete
  BL/EL storage graphs, settings/queues/borrows and shared resources.

## Application to remaining owners

All owners retain original pins, technical acceptance and evidence joins in
[reconciliation](mainline-contract-reconciliation.md). The change removes blanket
method bans, not missing proof or rights requirements.

| Owner | Useful work now | Boundary retained |
| --- | --- | --- |
| c54.21 | Source/admission/extent recovery, isolated checks; safe current configuration/producer metadata collection | No malformed-input injection or post-call-bound safety inference |
| c54.22 | Grammar/reuse/framing recovery and isolated finite fixtures/build checks | No vendor payload execution or unsafe live parser fuzzing; supported reachability still required |
| c54.23 | Alias/rewrite recovery and isolated cardinality/length histories | No live arbitrary-state writes; final word acceptance remains distinct |
| c54.24 | Callback/shared-state recovery, isolated checks and safe installed admission metadata | No unload/unbind/race injection by implication; callback return is not DMA retirement |
| c54.25 | Source/progress/AU histories, isolated checks and safe installed library/player identity | Exact binary acquisition/inspection and new library deployment retain gates; partial submissions need failure-aware recovery |
| c54.26 | Rights/source analysis and safe installed symlink/hash/cache/selection metadata | Candidate pack download/expanded static extraction still needs approval; no inferred firmware rights, TEE bypass or vendor helper/load execution |
| c54.27 | Paired-context/surface histories and isolated compile checks; safe existing decoder metadata | Firmware/access gates before use; no context reset/MMU fault/load or target provider deployment by implication |
| c54.28 | Isolated ordered-queue/resource checks and safe stock configuration observation | No second MMIO owner, immediate register experiments, whole-domain reset or install implied |
| c54.29 | Safe stream/sink/policy/branch discovery and remotely recoverable stock observations | Lawful content and calibrated existing instrumentation for claimed results; no physical analyzer hookup, HDCP bypass or picture/FEL qualification inferred |

Closed c54.20 remains historical evidence. Its G1–G5 requests in the
[host ledger](enforcing-host-compatibility-ledger.md) remain evidence obligations,
not blanket bans on isolated builds or safe collection. B owns the shared next
reference-identity/observability pass; reuse its results across remaining owners.
Generated ABI investigations belong with their specific consumers, without
relabelling newly built outputs as original rc1 records.

## Smallest next investigation

B: prepare one bounded, nonmutating remote identity/stock-observability collector
using [existing reference records](rc1-release-container-evidence.md) and
[static access classification](display-static-protocol.md). Inspect prior collector
failures locally first. Target ordinary identity/module metadata and already-exposed
config/interface descriptions; use actual `dovi_gen_5_15_2026` name, start/end boot
checks and bounded output. Classify optional endpoints as absent, unsafe or unobserved
rather than making one missing file invalidate unrelated measurements. Review exact
collector before use; do not activate tracing, read registers, load configs.ko,
change playback or follow unknown symlinks to manufacture visibility.

This reassessment performed no device access, build, installation or perturbation.
B subsequently completed [three preflighted metadata-only discovery passes](display-stock-observability.md),
with matching start/end identity and no tracing/playback change. Stock trace descriptors
identify five video-event candidates, not physical coverage. Readiness found unexpanded
global buffers: reviewed tracefs event-enable paths would change global state without
established runtime restoration. No private instance or activation attempted. A source-only perf assessment then led to a separate support pass and one preflighted
count-only perf window:120 accepted encline counts on CPU0, six owned FDs closed,
recorded controls/identity matched. A fifth metadata pass and separately preflighted
[CPU0 raw-perf observation](perf-encline-observation.md) then exported120 sanitized
samples/60 ENTER→AFTER pairs. Installed-helper gates and narrow mapping/FD cleanup
passed; no tracefs write or playback change. A sixth pass read five reviewed software
flags only; it excluded mutating `video_inuse` and unsafe formatter/indexing paths.
Software flags do not establish player identity or authorize a start/stop operation.
User subsequently selected a private media path and okayed existing Kodi interface/
state discovery without starting anything. [Read-only Kodi discovery](kodi-control-discovery.md)
confirmed JSON-RPC queries and no reported active players; sender was only statted.
No media access, credential/settings reads or player controls were issued. Empty
players does not establish complete original-state restoration. Next: selected-path/
mount validation and exact short playback/stop/restoration preflight, not direct play.
User then requested continued troubleshooting. A separate read-only display-status
pass added cached HPD/Kodi flags and six whitelisted persisted CEC settings, with no
wake/control/setting-write action. It found screensaver active, DPMS false, HPD1 and
candidate ignore-standby/pause-deactivation policy, not actual TV power or causation.
Playback preflight must include possible automatic CEC wake/source switching.
These metadata milestones do not enlarge authority. Later selected-file metadata
confirmed the private regular file, without reading content. Human decision`t07`
separately accepts ordinary TV/UI, queue and history effects for one conditional
stock Kodi trial targeting<=20s, without tracing. It excludes installs, explicit
power commands, configuration/database edits, reboot/restart and a second attempt.
Fresh state/exclusive control and reviewed stop/watchdog/test/preflight gates were
required; no exact effects rollback or hard kernel deadline was promised.
**t07 was consumed by the [2026-10-18 stock trial](kodi-playback-observation.md).**
It reported owned progress, Stop/idle and Dolby/video flags0→1→0. No second trial or
tracing permission followed from t07. Separate decision **h6q** authorized one conditional
combined playback/CPU0 perf attempt, with ordinary Kodi effects and temporary perf
shared-state effects, fresh gates, exact review and exclusive timing. That
[combined trial](combined-playback-encline-observation.md) subsequently consumed h6q.
It reported a validated prefix between active software-flag brackets and Stop/idle;
no repeat, exact rollback, physical-gate clearance or guaranteed teardown follows.
Readiness/window/dialog/SIGPIPE metadata sent no player controls or signals. A later
normal disarmed rehearsal changed only its own new connection's notification mask,
then closed/reaped it; no Open/Stop, media access or t07 consumption. A separately
user-requested disarmed actual SSH-loss test later produced a post-parent-loss cleanup
receipt. One owned tmpfs file was retained locally before verified exact removal;
that disarmed test consumed or enlarged no playback authority. The later authorized
normal-path trial does not remove late-Open/fault uncertainties or future fresh-entry gates. Existing Skin Shortcuts alert is not an instruction to install/upload or a source-proven
prerequisite requiring dismissal. Idle after a timeout cannot certify cancellation
of pending Open. Each action still needs its concrete preflight; physical proof
remains unresolved. Existing clarified authority otherwise still applies.
