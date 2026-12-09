# Smallest useful stage witness

**Initial candidate: software RDMA-wrapper elapsed time.** The subsequent
[lifecycle review](probe-lifecycle-assessment.md) rejects activating this entry/return
pair under the current boundary and recommends a smaller single-entry marker split.
Do not build a general profiler or claim frame-loop identity from paired function
samples. This document records the earlier candidate, **not probe activation approval**.
No device action, acquisition, runtime implementation or kernel change occurred.

The [combined capture](combined-playback-encline-observation.md) measured a broad
ENTER-VSYNC → AFTER-RDMA region, median2.843479ms. The
[source map](encline-interval-source-map.md) identifies conditional stages, and a
[later scalar read](timing-mask-observation.md) found timing bit0 clear. Enabling
that bit would also log and would not fix mixed-iteration timestamps.

## First question—not the larger claim

> For a correctly matched invocation contained within one contemporaneous
> ENTER→AFTER window, how much elapsed time lies inside `vsync_rdma_process()`?

Candidate F808–817 wraps `vsync_rdma_config()` and conditional property updates.
F4417–4421 calls it before `set_vd_pi_input_size`, encoder-line sampling and AFTER.
This bounds a named software operation, **not DMA completion**. It includes callees,
interruptions and measurement effects; it is not exclusive CPU time. It would not
retroactively decompose the old median or identify Dolby execution time.

Other functions are deliberately deferred:

- `dv_toggle_frame` includes conditional metadata/update and toggle bookkeeping;
  some calls return early. Invocation ordinal is not loop iteration (V2993–3032).
- Static `amdolby_vision_proc` includes conditional preparation, selected processing
  and setting updates, not a single vendor callback (F606–804). Its presence as a
  non-inlined, uniquely resolvable live probe target is unestablished.

F/V/R refer to the same candidate source keys as the interval map. All are
previously acquired `common_drivers` texts at `4dbe1c27...`, not live-code proof.

## Earlier two-probe transport candidate

Assess **two perf-owned events** for function entry and return, plus the existing
`video:encline` anchor event: three measurement FDs, not three total process FDs.
Do not add BPF, tracefs dynamic-event writes, function-graph tracing, a new module,
argument fetches or raw-address probes to this first question.

- Proposed added-event samples: `TIME | CPU | IDENTIFIER`, period1. No RAW, IP,
  TID, callchain, registers, arguments or return-value payloads. Map event IDs to
  fixed entry/return labels; an event ID identifies an event, **not an invocation**.
- Existing encline anchors still need their reviewed, sanitized RAW decoding to
  distinguish ENTER from AFTER; do not export transient PID/padding or new strings.
  Adding IDENTIFIER requires a new mixed-record decoder and tests, not reuse of
  the old raw parser unchanged.
- Prefer one privately owned CPU0 non-overwrite ring, one clock and a bounded
  published-prefix snapshot. Candidate `perf_event_set_output` checks CPU, clock
  and direction; its same-PMU restriction applies when both events use AUX.
  This is a candidate route for shared output, not proof the combined setup works.
- Retain nominal1s, conservative common deadline, heartbeat-independent owner,
  admission immediately before mutation/enable and no retries as design constraints.
  A 64KiB data capacity bounds retained bytes, **not callback rate, CPU cost, probe
  allocation or cleanup time**. Do not treat three FDs or a duration as total bounds.

These findings use retained Linux `968a93c...` core.c10065–10212,7225–7280,
12135–12218 and trace_event_perf.c247–300. The retained artifact-extracted config
has KPROBES/KRETPROBES/KPROBE_EVENTS and FUNCTION_TRACER enabled, but FUNCTION_GRAPH_TRACER
unset. That is **not live configuration, symbol eligibility or available-tool proof**.

## Pairing cannot invent identity

A balanced entry/return stream is necessary, not sufficient. Consider two histories
with the same observed entry0/return10 and accepted counts1/1:

1. One call enters0 and returns10.
2. An outer call enters0, inner enters2, inner returns10, outer returns20; inner
   entry and outer return are omitted before the counted sampling stream.

The second pairing reports10 for an outer duration20. This is an abstract ambiguity
under omissions, **not a claim those exact losses occurred in this kernel**.
Same CPU, a userspace stack and matching counts cannot exclude it. Separately,
iteration1 can skip a conditional call while iteration2 makes the first observed
call. Call ordinal1 then belongs to iteration2.

Before reporting correctly matched wrapper durations, require independent evidence
that relevant nesting and omissions cannot produce such ambiguity, or an explicit
invocation witness. **Without that evidence, report only a candidate timestamp
pair—not verified invocation duration.** Additional entry/return pairs do not fix it.

Minimum future decoder/admission checks:

- Exact event-ID mapping, common CPU/clock, coverage interval and enabled/running
  accounting for each event; all anchors and boundary fragments counted.
- No malformed/unexpected/lost/throttle records, moving/overflowed head or
  accepted-count/sample mismatch. Establish probe-specific miss visibility and
  limits; perf counts alone do not count every attempted callback.
- Reject unmatched/ambiguous/out-of-window pairs; keep rejected counts/reasons.
  Unknown or absent callbacks mean unknown coverage, not zero work.
- Subtract only matched contemporaneous values. Never subtract unrelated medians;
  do not double-count nested inclusive intervals. A residual is merely time outside
  accepted wrapper intervals, **not “Dolby time.”**

The existing `vframe` marker does not repair this: shown get/put sites pass id0 and
vsync count, multiple frames can share that count, and RAW includes a pointer
(V910–930,966–984; video_trace.h). The event named `amvideo_vf_peek` is in the get
path before EOS rejection. `field_state` supplies state counters, not a dispatch
or iteration token. Neither is added to this design.

## If real iteration/dispatch identity is required

That is a different contract. Source instrumentation would need explicit scope and
loop-iteration identifiers, a paired invocation token, stage/edge, and selected
callback-family tag at the actual decision point; an epoch/CPU identifies the
recording context. It also needs omission accounting capable of detecting an
entire missing pair, not just a balanced observed stream. No pointers, frame bytes
or kernel addresses are needed for that contract.

This requires exact source/build/runtime binding, producer/decoder tests and a
separately approved recovery/deployment route. A code change or module load is not
an automatic fallback if stock function probes cannot meet the smaller question.
No source patch, new event layout or test deployment is implemented here.

## Why activation remains blocked

“Perf-owned” does not mean passive. Even a disabled open reaches
`create_local_trace_kprobe`; destruction delegates to
`destroy_local_trace_kprobe` after close/unregister. The later [lifecycle assessment](probe-lifecycle-assessment.md) reviewed selected
helper/ARM64 paths and found global hook scope, hidden local miss counters, retained
cache pages and status/cleanup limitations. It does not establish target instruction
eligibility, complete restoration or bounded teardown. No symbol/offset guessing or disabled-open probe
is admitted as a capability test.

Non-logging here means intended measurements use perf records, not enabling debug
`pr_info`. It does not promise that unreviewed registration/error paths cannot log.
Text/return-path instrumentation is more aggressive than the completed scalar reads;
renewed read-only/low-risk permission is not its activation approval. t07/h6q remain
consumed, and D1–D3 remain NOT VERIFIED.

Standalone integration and exact review for the smaller single-entry owner
passed. The initial [EAD attempt](entry-probe-attempt.md) stopped before probes;
later WWL diagnostics found zero accepted wrapper entries. Separate08g authority
then tested the compiled `vsync_rdma_config` boundary and observed
[60 contained marker windows](rdma-boundary-observation.md). First useful capture
stopped that experiment. Invocation correlation, restoration and loss limits
remain; these are marker splits, not the earlier proposed entry/return duration.
Separate `kzc` later observed [24 windows with active software flags](active-rdma-boundary-observation.md)
during selected playback. Its independent sampler/guardian gate rejects captures
ending after the local Stop request, including delayed-response stall fixtures.
That experiment also stopped on first useful capture; it does not establish
invocation completeness, isolated function timing or physical completion.
The later [dispatcher-entry observation](dv-process-entry-observation.md) uses the
same two-stream contract and Stop-order gate with a compiled-call-bound target.
Its24 windows place most observed time after dispatcher entry, without measuring
that function's duration or identifying its internal branch. The subsequent
[setting-entry witness](dv-setting-entry-observation.md) also retained24 windows,
placing most time before that successor. These separate trials are not a paired
function-duration measurement.

## Evidence

Private evidence: `artifacts/dovi-ko-reverse-eng-c54.19.2/oracle/stage-witness-design/`.
Nine retained source/config pins retain original provenance; numbered excerpts and
43 unchanged timing-mask artifacts are checked. `semantic-counterexamples.py`
checks ordinal/iteration ambiguity, balanced-stream ambiguity and non-subtractable
medians using synthetic histories only. No live behavior is inferred from those
examples; no full runtime test suite was rerun for this design-only work.
