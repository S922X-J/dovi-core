# Settings-update entry observation

A standing-campaign experiment on 2026-10-23 observed24 strict
ENTER → DV-SETTING-ENTRY → AFTER windows during selected playback with active
software-flag brackets. Exact target: `amdv_update_setting+0`. It used two
measurement FDs and the existing entry-only guardian/watchdog design, not a return
probe. This experiment stopped on useful capture; its seals are consumed and
controls were explicitly released after the separate postcheck.

| Observed interval | Minimum ns | Median ns | Maximum ns |
| --- | ---: | ---: | ---: |
| ENTER → setting entry | 2744577 | 2790077 | 2966910 |
| Setting entry → AFTER | 43749 | 45958 | 65083 |
| ENTER → AFTER | 2788618 | 2837722.5 | 3031993 |

Nearly all observed interval time lies before setting entry. The earlier
[dispatcher-entry trial](dv-process-entry-observation.md) placed most time after
dispatcher entry. These separate placements support investigating dispatcher
processing next, but **do not measure its duration**: do not subtract unmatched
trial medians. Each whole interval here is computed within its own window;
medians are not additive. These brief startup-period observations are not a
steady-state or all-content performance characterization.

## Source and compiled boundary

Candidate `video_func.c:789–802` calls the non-HW5 dispatcher, then conditionally
calls `amdv_update_setting`. Bounded inspection of unchanged packaged rc1 Image
found the helper's dispatcher BL at14016480 and setting BL at14016496, separated
by another BL, a conditional branch and an argument move. The setting range
15587488–15588704 starts with NOPs. Five selected ranges passed byte roundtrip
checks and independent conditional-design review. This is packaged evidence,
not resident-byte, executed-caller or invocation-identity proof.

Candidate `amdv.c:1806–1944` can return before updating anything; other paths copy
platform-specific data or update counters. Entry does not establish substantive
setting work, DMA submission or completion. The marker-to-AFTER tail includes
whatever setting and subsequent display work occurred, plus instrumentation.

## Control and evidence limits

The accepted prefix has48 anchors/24 entries, matching accepted counts; both
published heads equal4992 bytes, with no rejected windows or outside entries.
Three monitor brackets derived from six native checks show Dolby-video1, layer1,
disable0, output1 and configured RDMA mask81. Missing pre-count callbacks and
continuous activity remain unproved.

Owner reported two FDs closed, mapping unmapped and no cleanup errors. Watchdog,
sampler and guardian reported normal exit/reaping, no kill; guardian observed
selected-item advancement, one Stop and idle. Arm-to-Stop-write was4.900s;
postcapture preceded the local pre-queue Stop timestamp by253.087055ms.
Separate postcheck returned `MATCHING_POST_READINESS`: relevant metadata/idle
flags matched, UI changed. This is not exact rollback, future quiescence or a
bounded teardown claim. **Kernel restoration/drain/reclamation and D1–D3 remain
NOT VERIFIED.**

Private evidence: `oracle/dv-setting-{binding,state,run-001,post,result}` under B's
artifact root. Offline verifier checks27/17/27 records,48474bytes,
190/278/239 admission pins,143 source bindings and211 historical hashes.
Native snapshot SHA-256:
`c09a05d63af3683f9f9f57f064c4f1ba3bab68c10ec5b85b5b6469f3a2c2082f`.
Raw perf prefix and original unrelated listing/Kodi wire data are unretained;
sanitation and lifecycle/equality reports are collector evidence, not independent
kernel-state reconstruction. Selected media remains private.

A later [control-wrapper presence trial](dv-control-path-presence-observation.md)
observed entry in24 usable windows, not downstream vendor work. Next inspect wrapper
branches and callback admission offline.
[Standing campaign authority](research-authority-boundaries.md) remains scoped by
recovery risk; stopping this experiment neither exhausts that campaign nor permits
replaying its seals or bypassing a safety failure.
