# Config-entry marker during selected playback

On 2026-10-22, separately approved experiment `kzc` observed **24 config-entry
markers inside 24 ENTER-VSYNC→AFTER-RDMA windows** during owned, advancing selected
playback. Six sampled software-flag checks reported Dolby video and layer1 active.
The first useful capture stopped the experiment. Playback was then observed idle;
controls were explicitly released. No replay or automatic continuation is allowed.

## Paired marker intervals

The CPU0 nominal one-second capture exported 72 sanitized samples: 48 encline
anchors and 24 exact `vsync_rdma_config+0` entry markers. Accepted counts matched;
both events' enabled/running totals matched. Published head remained 4,992 bytes
across copying, with no reported outside entries or rejected windows.

Each accepted window had exactly one observed entry and strict ENTER<ENTRY<AFTER
ordering. These are contemporaneous paired differences, including instrumentation:

| Interval | Minimum µs | Median µs | Maximum µs |
| --- | ---: | ---: | ---: |
| ENTER→config-entry marker | 2783.827 | 2829.9725 | 2982.702 |
| Config-entry marker→AFTER | 20.916 | 21.7915 | 28.499 |
| ENTER→AFTER | 2806.202 | 2854.5555 | 3006.868 |

**Most of this observed interval precedes the config-entry marker.** The roughly
21–28µs post-marker region is not the duration of `vsync_rdma_config` alone: it
also includes probe overhead, following inline wrapper work,
`set_vd_pi_input_size`, encoder-line sampling and the AFTER trace path in the
candidate/packaged ordering. The earlier region contains broad conditional
video, metadata and rendering work; it is not isolated Dolby execution time.
See the [conditional source map](encline-interval-source-map.md) and
[packaged boundary evidence](entry-probe-attempt.md#approved-packaged-kernel-check).

Medians need not add. Do not subtract the earlier [idle observation](rdma-boundary-observation.md)
or unmatched playback-capture medians to estimate Dolby/probe overhead. Those
were not controlled, matched per-window comparisons.

## Playback and temporal gates

Native outer records span17:41:56–17:42:03Z; host exit0,9.64948s,17 records and
25,146bytes. The guardian reported owned advancing selected playback, one
310-byte Open, one Stop, idle and normal reaping. Arm-to-Stop-write was5.410684s,
not measured physical playback duration.

The sampler ran independently of guardian heartbeats. It reported normal owner
exit/reaping, two FDs closed, mapping unmapped and no cleanup errors. Six ordered
admissions—before capture, before both opens, before both enables and after
capture—reported `dv_video_on=1`, layer1 state1, disable_video0, global output1,
configured RDMA mask0x51. These are discrete software observations, not continuous
state, content-format, frame-identity or physical-display proof.

Explicit CLOCK_MONOTONIC sampling and the timestamped admissions place the final
after-capture check **223.28536ms before the guardian's earliest local Stop request**.
The completion latch requested Stop; that does not prove it caused a Stop that
could independently have been initiated. Stop request time is not Kodi dispatch,
physical stop, cancellation or permanent quiescence. The temporal gate was tested
against a5.5s controller stall with a4s delayed Stop response: a late capture is
rejected even when a later idle response arrives.

## Postcheck and correction

A separate read-only postcheck at17:42:38Z retained27 records/11,589bytes. Identity,
boot, stable modules, Kodi PID978, selected-file metadata,14 trace controls,
library identity, hook counts and global probe intent match the fresh baseline.
Two equal92-byte hook listings reported two entries and zero config-family,
previous-wrapper-family or unknown entries. Global enable intent remained true.

The original sealed post evaluator returned **UNRESOLVED_POST_READINESS** because
it compared the library observation's UTC timestamp to the earlier observation
UTC. The two timestamps necessarily differed; library metadata did not. Original
checker, records and failed assessment remain unchanged. A separate tested offline
assessor substitutes only that observation timestamp in an in-memory reference,
then runs the unchanged strict evaluator. It reports
**MATCHING_POST_READINESS_UTC_NORMALIZED**; malformed times, library-field drift,
hook drift and other readiness failures still reject.

Post-stop Dolby/layer flags returned0, output1 and configured RDMA81 remained;
disable_video changed2→1, an admitted stock outcome. Screensaver became false;
Kodi reported no active player/media and window10000. These differences are
reported, not called exact rollback.

**Kernel cleanup remains unverified.** Reported process/resource cleanup and
absent target hook-list entries do not prove successful text restoration, callback
drain, reclamation or a hard teardown bound. Earlier cleanup uncertainty remains.

## Evidence and limits

Ignored evidence under B's artifacts: `oracle/active-rdma-state/`,
`oracle/active-rdma-run-001/`, `oracle/active-rdma-post/` and
`oracle/active-rdma-result/`. The result verifier binds27 baseline +17 native +27
post records,48,322bytes,151/981/868 admission pins,143 source/provenance bindings
and657 historical hashes. It rederives the marker windows and enforces the
capture-before-Stop gate. Original RAW/padding/PID were not retained; the prefix
hash cannot be reconstructed from sanitized samples. Raw listings, vmstat,
mount bytes and Kodi/guardian wire are also unretained; associated equality,
process ownership/reaping and timing-freshness claims remain collector-reported.

Event identity and one contained entry are not invocation/iteration tokens;
pre-count misses, reentrant suppression and substituted unrelated/nested entries
remain possible. No lossless coverage, function duration, physical latch,
immutable generation or final-reader acknowledgment follows. D1–D3 remain
**NOT VERIFIED**.

Next: interpret the two regions against retained source ordering, narrowing which
software work precedes the marker without assigning unmatched timings to Dolby.
No further device action is implied; `kzc` stopped on this useful capture.
