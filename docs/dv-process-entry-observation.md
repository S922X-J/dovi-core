# Dolby dispatcher-entry observation

On 2026-10-22, one separately reviewed `0ib` trial played the selected private
episode and sampled CPU0 `amdolby_vision_process+0` entry alongside encline anchors.
It observed **24 strict ENTER → DV-PROCESS-ENTRY → AFTER windows**. The trial
stopped on useful capture; controls were released after the separate postcheck.
Its seals and reservations are consumed, not reusable.

## Observed marker intervals

Each interval below comes from timestamps within one retained window.

| Interval | Minimum ns | Median ns | Maximum ns |
| --- | ---: | ---: | ---: |
| ENTER → dispatcher entry | 368583 | 386895 | 484749 |
| Dispatcher entry → AFTER | 2413870 | 2454537.5 | 2596120 |
| ENTER → AFTER | 2807286 | 2840203.5 | 3021244 |

Most observed interval time lies **after dispatcher entry**. This includes
whatever dispatcher work and later display work occurred, plus instrumentation.
It is not dispatcher duration, vendor-library duration or Dolby overhead.
Medians are not additive; do not subtract the [earlier config-entry trial](active-rdma-boundary-observation.md)
or idle-trial medians to invent an unmeasured stage duration.

The accepted prefix contains 48 anchor and 24 entry samples, matching accepted
counts. Published heads both equal4992 bytes; no rejected windows or outside
entries were reported. Three monitor brackets derived from six native admission/
postcapture checks show Dolby-video1, layer1, disable0, output1 and configured
RDMA mask81. Brackets do not prove continuous playback or applied RDMA state.
Missing pre-count callbacks and invocation/iteration identity remain unresolved.

## Binding and control outcome

Bounded inspection of the unchanged packaged rc1 Image found selected render
paths calling static `amdolby_vision_proc`, which calls exact external
`amdolby_vision_process`. Selected instruction ranges passed LLVM byte roundtrip
checks. This establishes packaged call boundaries, not resident-byte identity,
which caller produced each live marker or which dispatcher branch executed.

The owner reported two FDs closed, mapping unmapped and no cleanup errors;
watchdog and sampler reported normal exit/reaping, with no kill. The guardian
observed selected-item advancement, sent one Stop and observed idle. Its
arm-to-Stop-write interval was4.951s. The postcapture check preceded the guardian's
local pre-queue Stop timestamp by263.587147ms. This orders the observations, not
physical stopping, cancellation or a guaranteed cleanup deadline.

Separate read-only postcheck returned `MATCHING_POST_READINESS`. Hook-family
counts, global enable intent, identity, boot, modules, library, controls, selected
file and idle flags matched; UI state changed. Library observation UTC is excluded
only after schema validation; payload drift still fails. Ordinary playback effects
are not rolled back. **Kernel text restoration, callback drain and reclamation
remain unverified. D1–D3 remain NOT VERIFIED.**

## Evidence and next work

Private evidence is under `oracle/dv-process-binding`, `dv-process-state`,
`dv-process-run-001`, `dv-process-post` and `dv-process-result` in the B artifact
root. The offline verifier binds27/17/27 records,48506 bytes,147/276/219 admission
pins,143 source records and232 historical hashes. Native snapshot SHA-256:
`664b69ddf182c1491830f429fad8b5b35aaafd77419df01346841a2a3f17f797`.

Raw perf payloads, unrelated symbols, private media path and Kodi wire contents
are not published. The raw-prefix hash cannot be recomputed from sanitized
exports; lifecycle/equality reports do not independently establish kernel state.

The subsequent [settings-update entry trial](dv-setting-entry-observation.md)
observed most time before that successor. A later
[control-wrapper presence trial](dv-control-path-presence-observation.md) observed
entry in24 usable windows, not downstream vendor work. Next inspect wrapper branches
and callback admission offline; these observations still do not supply a paired
dispatcher duration. [Standing campaign authority](research-authority-boundaries.md)
permits autonomous work within its recovery-risk boundary, not replay of this
stopped trial, blind retries or expansion past an unresolved safety failure.
