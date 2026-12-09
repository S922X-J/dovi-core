# Config-entry marker observed inside encline windows

On 2026-10-22, approved experiment08g observed the exact
`vsync_rdma_config+0` entry marker alongside `video:encline` on CPU0.
**60 entry samples fell inside60 accepted ENTER-VSYNC→AFTER-RDMA windows.**
This is a useful marker observation, not a function-duration or hardware-completion
measurement. The experiment stopped on this first useful capture; controls were
explicitly released. No playback or configuration change was requested.

## Observation

The native invocation ran01:15:43–46Z, host exit0,3.554s, nine outer records and
34,788bytes. Its nominal one-second measurement retained180 sanitized samples:
120 anchors and60 entries, matching the respective accepted counts. Enabled and
running totals matched for each event. Published head stayed12,480bytes across
copy; no outside entries or rejected windows were reported.

Each accepted window had strict ENTER<ENTRY<AFTER ordering and one observed entry.
The following statistics describe paired marker differences, including
instrumentation—not isolated stage execution times:

| Interval | Minimum µs | Median µs | Maximum µs |
| --- | ---: | ---: | ---: |
| ENTER→config-entry marker |101.042|107.5625|113.458|
| Config-entry marker→AFTER |10.833|11.813|13.083|
| ENTER→AFTER |112.750|119.583|125.125|

Medians need not add, even though each individual window partitions exactly.
Do not subtract earlier unmatched capture medians to infer Dolby or probe overhead.
Both events used explicit CLOCK_MONOTONIC; these are not wall-clock timestamps.

Software flags before/after capture and in the separate post observation were
`dv_video_on=0`, layer1 state0, disable_video2, global output1 and configured RDMA
mask0x51. This is **not an active-Dolby observation**. The configured mask does not
attest the applied channel or DMA completion.

## Meaning of the boundary

[Packaged-code inspection](entry-probe-attempt.md#approved-packaged-kernel-check) found the display path
calling `vsync_rdma_config` directly while executing the former wrapper's work
inline. The new observation establishes accepted events for the newly selected
name; it does not retrospectively prove why the previous wrapper counter was zero
or establish resident-image byte identity.

Candidate ordering after this marker includes remaining probe-handler work,
`vsync_rdma_config`, inline wrapper property updates, `set_vd_pi_input_size`,
encoder-line sampling and the AFTER trace path. Therefore the10.8–13.1µs
post-marker interval is **not** the duration of `vsync_rdma_config` alone.
See the broader [conditional source map](encline-interval-source-map.md).

One observed entry inside an anchor pair is not an invocation/iteration token.
Pre-count misses, reentrant suppression or unrelated/nested entries remain
possible; accepted-count/sample equality does not establish complete coverage.
No physical latch, immutable-generation or final-reader acknowledgment follows.
D1–D3 remain **NOT VERIFIED**.

## Cleanup and postcheck

Owner3814 reported both measurement FDs closed, mapping unmapped and no cleanup
errors. Watchdog reported normal child exit0, reaping and stdout EOF; no kill.
The complete sanitized owner transcript is retained and independently checked.
These are reported resource outcomes, not a kernel exit/drain trace.

A distinct read-only postcheck at01:15:51–54Z matched the fresh baseline:
identity/current boot/stable modules,14 controls, library metadata and five flags.
Two equal92-byte hook listings contained two entries, zero config-family,
zero previous-wrapper-family and zero unknown entries. Global probe intent was
true. Refcount is excluded from stable-module comparisons.

**Kernel cleanup remains unverified.** Listing absence and matching metadata do
not prove successful text restoration, callback drain, reclamation, identical
hidden state or a hard teardown deadline. Earlier cleanup gaps are not cured by
this successful capture.

## Evidence and next work

Ignored evidence: `oracle/rdma-boundary-state/`, `oracle/rdma-boundary-run-001/`,
`oracle/rdma-boundary-post/` and `oracle/rdma-boundary-result/` under B's artifacts.
Native snapshot SHA-256:
`e35320910435127159ec18b088770aafac945122bd7669da670fff9734121a53`.

Independent exact preflight covered55 source/provenance bindings and the new
owner/watchdog/observer chain. Pre-action verification passed255 public tests,
55 native private and22 post tests under normal/-O/-OO. Actual-seal dry checks
performed no transport or reservation writes. The offline result verifier checks
18 baseline +9 native +18 post records,50,282bytes and all admission/input pins.
Original encline RAW/padding/PID were not retained; its prefix hash cannot be
recomputed from sanitized exports. Raw function/hook listings and vmstat text
were not retained either. Transport-start monotonic time was not exported, so
freshness is enforced by the frozen runner rather than independently reconstructed.

08g replaced a cumulative attempt quota with evidence-based stops. **First useful
capture has now stopped this experiment.** Run001 and both metadata markers are
consumed, never replayable; old grants remain consumed. No automatic continuation.
Separate `kzc` subsequently observed [24 windows during selected playback with
active software flags](active-rdma-boundary-observation.md). It also stopped on
useful capture. Next: interpret the retained paired regions; unmatched medians
from these two observations are not a controlled Dolby-overhead comparison.
