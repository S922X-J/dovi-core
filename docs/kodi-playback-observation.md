# One stock Kodi trial: software Dolby path observed

On **2026-10-18 at12:30:49–12:31:10Z**, the one trial authorized by decision
`dovi-ko-reverse-eng-t07` ran after exact review and fresh human-exclusive timing
confirmation. **That permission is consumed. Do not replay this invocation or
reuse it for another playback or trace.** Controls were released after the result.

## Observations

Fresh checks matched the selected regular file's prior metadata, device identity,
boot, selected modules and Kodi PID1013/SIGPIPE disposition. Kodi reported idle,
native VideoPlayer eligibility, repeat off, no party/live playback and no media
or master lock before Go. The conservative selected-metadata age at the Go gate
was0.443seconds; this was not an atomic check-and-start transaction.

The guardian reported repeated exact selected **logical URI** matches around
advancing RPC time. The parent then read five fixed software scalars:

| Field | Before | After owned-progress report | After Stop/idle |
|---|---:|---:|---:|
|`dv_video_on`|0|1|0|
|`video_layer1_state`|0|1|0|
|`disable_video`|2|0|1|
|`video_global_output`|1|1|1|
|RDMA requested enable mask|0x51|0x51|0x51|

The progress report carried833ms. Scalar sampling occurred2.1743–2.1750seconds
after parent start. These sequential reads show Dolby video-core/primary-video
bookkeeping active after reported selected-item progress—not a physical picture,
bitstream-format, applied RDMA mode or frame-generation measurement.

The guardian wrote Stop **20.026066seconds after arming**, then reported idle,
no failure and no descriptor-cleanup errors. Parent observed guardian6106 reaped
with exit0. Fresh postchecks again reported no active players/HasMedia and matching
application, PID/SIGPIPE, device identity, boot and selected-module metadata.
Arming-to-Stop-write time is **not measured playback duration** or a hard deadline.

## Changes left afterward

Exact rollback was neither promised nor attempted:

- `disable_video` ended at1, not its initial2.
- Screensaver and active/visible modal flags changed from true to false; numeric
  current window changed12002→10000. No explicit dismissal or menu repair was sent.
- Ordinary playlist/history/resume/stream-metadata effects were accepted by t07;
  database contents were not inspected or rolled back.
- Actual TV power/input, visible picture, audio output and menu-error repair were
  not independently observed.

No tracing, media copy/export, install, explicit power command, configuration/
database edit, reboot or Kodi restart was issued. The existing stock player read
media for this trial; no agent bitstream analysis or media-content hash followed.

## Evidence and verification

Private evidence: `artifacts/dovi-ko-reverse-eng-c54.19.2/oracle/armed-playback/`.
The snapshot contains15records/5590bytes, SHA-256:

```text
a89d23642f8a6116f690b7b602852cbeafd681bff6cc0023ac08d2cf549ec5de
```

Exact pre-action review passed after two reproduced corrections: conservative
freshness timing must include metadata-worker delivery delay, and the frozen
metadata caller must retain the original `~/` selector rather than pass an
absolute path to that helper. The rejected56-file candidate remains preserved.
Fresh pre-action verification passed200 public tests and20 private tests each
normal/`-O`/`-OO`, frozen reconstruction, socketpair protocol, privacy/bounds and
project shell/Nix/locked-environment checks.

The offline verifier checks15 records,176 admission pins,89 reused source records,
408 historical files, reservations, continuity and reported start/Stop/idle results.
Raw Kodi RPC, raw mount tables and the full metadata-worker result were not retained;
logical ownership and those equality checks remain collector-reported. The host
fresh-window gate is enforced by pinned code; no transport-start monotonic sample
was retained to independently recompute that age.

## Limits and next work

Owned progress followed by Stop/idle supports this **narrow software observation**.
It does not prove rendered frames, full Open unwinding, cancellation, permanent
quiescence or bounded kernel teardown. Idle without owned-start evidence would
still leave possible pending/late Open. Earlier disarmed SSH-loss evidence is not
an armed fault-injection test. No such failure was induced in this trial.

The subsequently authorized [combined observation](combined-playback-encline-observation.md)
used a separate sampler, captured48 events between active software-flag brackets,
and reported Stop/idle with both workers reaped. Its distinct h6q authority is also
consumed. **Recommendation:** source-only decomposition of that software interval;
do not reuse either playback grant or perf markers. Neither experiment establishes
physical latch, retirement or drain.

B/parent remain open. D1–D3 remain NOT VERIFIED; integration remains NO-GO.
