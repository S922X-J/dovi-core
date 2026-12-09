# Control-wrapper presence observation

One standing-campaign trial on 2026-10-23 observed entry to
`amdv_control_path+0` within each of 24 usable ENTER → AFTER windows during
selected playback with active software-flag brackets. This establishes bounded
wrapper-entry presence, **not vendor callback work, duration or complete invocation
coverage**. The trial and separate postcheck are consumed; controls were released.

## Observed subset

The nominal one-second CPU0 capture used two measurement FDs: the existing
`encline` anchor and the exact entry marker. The accepted prefix contains 72
samples: 48 anchors and 24 entries, one inside each usable window. No windows
were rejected and no accepted entries lay outside them. Both published heads
were 4992 bytes and accepted counts matched the prefix. These checks do not
exclude callbacks dropped before counting or establish continuous activity.

Unlike the earlier strict single-marker interval experiments, `control_presence`
permits zero or multiple validated entries while requiring nonempty usable anchor
coverage and count/time/loss/head/resource checks. Zero or outside-only entries
are **inconclusive**, not absence or positive evidence. Any first validated capture,
including that inconclusive result, ends the trial. One entry per window in this
capture does not establish universal single-invocation behavior.

The earlier [dispatcher](dv-process-entry-observation.md) and
[settings-update](dv-setting-entry-observation.md) observations motivated this
presence question. Their separate timing distributions must not be subtracted to
infer dispatcher or vendor duration. This observation supplies no return boundary.

## Lifecycle and postcheck

The native transport exited 0 after 6.958064 seconds, retaining 17 records and
24370 bytes. The capture's final monitor observation preceded the earliest local
Stop-request timestamp by 246.812527 ms. This is software request ordering, not
physical stop timing or cancellation proof.

Guardian reported selected-item progress, one Stop, idle and normal reaping;
arm-to-Stop-write was 4.914443 seconds. Sampler and owner reported normal reaping,
no kill, two FDs closed, mapping unmapped and no cleanup errors. Separate bounded
postcheck returned `MATCHING_POST_READINESS`: relevant flags matched and UI
changed. Its comparison excludes library observation UTC and permits the documented
idle disable-video values. It is not exact rollback, permanent idle or proof of
text restoration, callback drain or reclamation. **Kernel cleanup and D1–D3 remain
NOT VERIFIED.**

## Evidence and limits

Private evidence lives under
`artifacts/dovi-ko-reverse-eng-c54.19.2/oracle/dv-control-path-` directories:
`binding`, `state`, `run-001`, `post`, `admission` and `result`. No new source or
binary acquisition was needed. The reviewed offline outer verifier checks
27/17/27 records (47546 bytes), 311/516/516 admission pins, 236 source records
and 162 historical hashes. Native snapshot SHA-256:
`bedf5a195a4672566f6a3edc5380a813c8d4948bc37672045130219a79d2d215`.

Sanitized exports cannot reconstruct the original RAW/prefix hash. Original raw
listings, vmstat, mount bytes and Kodi/guardian wire data are unretained; equality
and lifecycle reports remain collector evidence. Parent PID binding and timing
freshness are not independently reconstructed; the transport-start monotonic
sample is unretained. Packaged binding and live entry markers do not attest
resident bytes, identify the executed caller or prove a particular wrapper branch
or downstream vendor callback ran. Selected media remains private.

Subsequent source inspection selected a separate
[host accepted-result-path witness](host-accepted-result-observation.md), which
observed24 contained helper entries. Legacy calls, SDR retry and zero/already-set
flags still prevent unique callback-success or changed-settings claims.
Next inspect flag consumers/publication conditions offline before choosing
another witness. [Standing campaign authority](research-authority-boundaries.md)
remains bounded by recovery risk; it does not permit replay of this stopped trial,
automatic retries or bypass of a failed safety check.
