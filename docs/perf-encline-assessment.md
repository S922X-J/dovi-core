# Perf alternative for stock encline observation

Bead: `dovi-ko-reverse-eng-c54.19.2`; input to `c54.19.3`. Assessed 2026-10-17 UTC.

**Subsequent result:** a separately preflighted [count-only window](display-stock-observability.md#first-perf-count-window)
accepted120 encline counts on CPU0 in about one second. Six owned FDs closed and
recorded controls matched. A later separately reviewed [CPU0 sampling window](perf-encline-observation.md)
exported60 ENTER→AFTER pairs and line values, not D1–D3 proof. The assessment below
is historical and its source-only scope is unchanged.

**Original recommendation: preflight a count-only perf tracepoint experiment.** Candidate
source avoids the specific global tracefs expansion blocker and provides refcounted
teardown. This is a conditional design recommendation, **not runtime admission or a
successful experiment**. No device connection, perf syscall, collector implementation,
binary acquisition, installation, kernel build or playback change occurred in this
assessment. D1/D2/D3 remain NOT VERIFIED; integration NO-GO.

## Evidence boundary

K = CoreELEC/linux-amlogic `968a93c28223f72ff94e706eabb0277292bac878`.
C = CoreELEC/common_drivers `4dbe1c27ae176fde4c1cbef7506618fd7f62b976`.
CE/T pins unchanged. These are candidate sources, not resident-code attestation.

Private evidence **P**: `artifacts/dovi-ko-reverse-eng-c54.19.2/oracle/perf-assessment/`.
`source-acquisitions.json` records 13 public text source URLs, retrieval times,
HTTP status, byte counts, SHA-256 and exact commands; `tool-versions.txt` records tools.
`source-reuse.json`, `evidence-checks.json` and `verification.md` retain source/runtime
joins, checks and review. Prior [readiness evidence](display-stock-observability.md)
observed encline ID1562, enable0, empty named instances and unexpanded global buffers.
That ID must be rediscovered before any later action; it is not a permanent ABI.

Retained packaged `container-embedded.config` has PERF_EVENTS/EVENT_TRACING enabled,
NR_CPUS=8 and AMLOGIC_ZAPPER_CUT unset. Its SHA-256 matches c54.17 provenance.
This supports plausibility, **not running-config identity**; `/proc/config.gz` was
absent. An event format alone does not prove the perf registration implementation.

## Why perf is different from tracefs enable

The rejected route writes `events/video/encline/enable` or `set_event`, both of which
call `tracing_update_buffers()` and may expand **global_trace**. Perf uses a separate
PMU/event lifecycle:

| Step | Candidate-source witness | Consequence |
| --- | --- | --- |
| Syscall and PMU | [core.c][core]:12327–12445,10025–10061 | `PERF_TYPE_TRACEPOINT` selects `perf_tp_event_init`, then `perf_trace_init` |
| Resolve existing event | [trace_event_perf.c][perf]:193–244 | Looks up event ID, takes existing event/module reference; no new probe definition or module load |
| Register callback | P perf:96–179; retained `trace_events.c:639–675` | `TRACE_REG_PERF_REGISTER` installs `class->perf_probe`, distinct from ordinary tracefs `class->probe` |
| Generated encline callback | `include/trace/trace_events.h:768–773,959–985`; [perf.h][generated]:53–94 | C's existing `vsync_log_encline` class receives generated perf callback; generic `trace_event_reg` binding |
| No vendor registration hook in this definition | `include/trace/define_trace.h:55–57`; `include/linux/tracepoint.h:324–325` | Ordinary `DEFINE_EVENT` maps to `DEFINE_TRACE` with NULL custom register/unregister hooks |

The inspected perf chain does **not directly call** `tracing_update_buffers`, change
`ring_buffer_expanded`, enable tracefs events or start tracefs command recording.
It neither needs a tracefs instance nor consumes global trace contents. This is a
bounded source-path result—not independence from all shared kernel state, attached
programs, security hooks or uninspected live differences.

## Start with counts, not raw records

Use an explicit zero sampling period, frequency mode off and no sample fields.
`is_sampling_event()` tests nonzero `sample_period`
(`include/linux/perf_event.h:1138–1141`). In [core.c][core]:9543–9556,
`perf_swevent_event()` adds to the event count and returns before overflow/sample
output for a non-sampling event. No mmap output ring is needed. `read()` can return
count, time-enabled and time-running (:5518–5536), without exporting trace payload,
register snapshots or process names.

**Count-only is not payload-free execution.** Generated callback still computes
string sizes, allocates scratch space, fetches caller registers and copies encline
name/sub_name/start_line/cur_line before submission ([perf.h][generated]:68–94).
Those internal operations and registration overhead remain effects.

Positive accepted counts establish event callbacks reached this observation path.
They do not distinguish ENTER-VSYNC from AFTER-RDMA, give encoder-line values,
recover per-event ordering or prove physical completion. Zero counts remain
inconclusive: CPU coverage, stopped events, policy/config differences, filtering,
BPF veto or recursion/size rejection can suppress delivery. Time-running helps
qualify coverage, not certify losslessness.

Raw sampling could later retain names/line values, but needs a separate ring/parser,
loss/accounting/privacy and timing preflight. It is not included in this recommendation.

## Side effects and cleanup limits

- **Registration is already a mutation.** `perf_event_alloc()` initializes the PMU
  before returning the FD ([core.c][core]:11897–11968); even `disabled=1` can register
  the shared callback and allocate scratch state. Do not use a disabled open as an
  allegedly passive capability probe.
- **Shared tracepoint state:** first registration may change callback arrays,
  static-call targets and static keys (`kernel/tracepoint.c:323–459`). Existing users
  retain their subscriptions; a tracefs enable0 reading says nothing about perf or
  raw-BPF users. The event ID allocator also advances (:11828); no bit-for-bit
  rollback of IDs, allocator caches, audit records or timing is promised.
- **Memory:** first perf trace-event user allocates four scratch contexts across
  possible CPUs (P perf:112–126; `include/linux/perf_event.h:866`). K
  `include/linux/trace_events.h:675` sets PERF_MAX_TRACE_SIZE=8192: **32 KiB requested
  scratch per possible CPU**, or 256 KiB for eight. This excludes allocator, event,
  per-CPU-list and callback metadata; it is not a total allocation bound.
- **BPF coupling:** [core.c][core]:9950–9963 runs existing call-associated BPF before
  delivery; a false result suppresses counts. `kernel/trace/bpf_trace.c:95–133`
  includes a recursion rejection. `PERF_EVENT_IOC_QUERY_BPF` can report associated
  program count (:1807–1846), but needs an already-open perf FD and permission.
  It is a snapshot, not proof of absence throughout the run or of no raw-BPF users.
  Attach/detach/load of programs is excluded.
- **Loss:** P perf:402–424 can reject oversized records or unavailable recursion
  context before counting. Generated callback simply returns. Count-only reads have
  no automatic dropped-callback counter; do not label their totals exact firing counts.
- **Final-reference teardown:** `perf_release` runs when the last file reference is
  gone, removes event from context and drops its event reference
  ([core.c][core]:5228–5357). `_free_event` calls the tracepoint destroy hook
  (:5093–5146,10025–10049). P perf:154–179 unregisters the last per-event perf callback,
  waits for tracepoint synchronization, then frees per-event lists; shared scratch
  frees only after the last global perf trace-event reference. Static event module
  references pair get/put (`include/linux/trace_events.h:400–413`).
- **Not instantaneous or absolutely bounded:** `fs/file_table.c:283–384` allows
  deferred final fput; tracepoint teardown waits for SRCU/RCU
  (`include/linux/tracepoint.h:86–95`). Concurrent users can retain shared resources.
  Callback-array allocation failure during removal may leave harmless stubs rather
  than identical memory layout (`kernel/tracepoint.c:270–290`). Kernel stalls are not
  solved by a shell trap or a timeout; no reboot/reset fallback is presumed.

## Original minimal experiment design

First question: **does accepted encline activity occur during an unchanged stock
one-second window?** Proposed bounds: at most eight online CPUs/eight owned event
FDs; one-second nominal count interval, independent remote lifetime bound within
existing 60s ceiling; tiny count output, not raw trace data. Stop if actual CPU/resource
or identity bounds differ. Sequential per-CPU opens/enables are not an atomic window.

Before the first perf open:

1. Review and collect necessary ordinary identity, current event ID/format, CPU
   possible/online masks, memory headroom, permissions and available invocation path.
   Preserve exact target/trust, original tracefs settings and boot association.
   Any new metadata endpoint needs handler review; this report preflights none.
2. Test an explicit narrow attribute layout: tracepoint type, freshly resolved ID,
   `pid=-1`/specific CPU, no group, disabled initially, inherit off, frequency off,
   sampling period/type zero; read time-enabled/time-running. No mmap, output
   redirection, task/comm/context-switch/namespace reporting, stack/register/address
   samples, filters, BPF, kprobes, uprobes or hardware PMU events. Kernel events must
   not be silently excluded to make permission checks pass.
3. Bind partial-open/error cleanup and remote lifetime before any registration.
   CLOEXEC prevents exec inheritance, **not fork/dup**: no inherited/transferred FDs,
   children or extra references. Normal path disables, reads and closes every FD;
   process termination must leave no surviving owner. Signal/SSH-loss behavior and
   postchecks need executable tests and concrete preflight, not an assumption.
4. Respect syscall security/LSM, kernel/CPU/raw-data permission checks
   ([core.c][core]:12349–12400,4778–4784;
   `include/linux/perf_event.h:1387–1409`). Refusal is a result, not authority to
   change sysctls, capabilities, lockdown or install tooling. Query supported BPF
   state after the preflighted disabled open; fail closed on unsupported/ambiguous
   conditions chosen by that preflight, without attaching/detaching anything.
5. Compare original global trace settings/buffer markers and identity afterward;
   retain partial counts, running times and failures. These are useful checks, not
   proof of every hidden reference or byte restored. Uncertain teardown stays
   unresolved; no automatic retry/reboot or free/reuse inference.

Existing stock `perf` tooling, if suitable and actually installed, may avoid new
collector code. Otherwise existing stdin Python/FFI is a candidate only if verified
available; no deployment/install assumed. No implementation selected here.

**Assessment disposition:** prefer this count-only stock-perf candidate over new
kernel/module/BPF instrumentation or accepting tracefs global expansion by default.
It avoids the identified direct tracefs blocker in inspected source and has a
credible ownership-based cleanup path. Runtime availability, precise effect bounds
and remote cleanup remain preflight gates—not reasons to claim success or request
a blanket authority renewal. Full physical latch/retirement/drain proof remains separate.

[core]: https://raw.githubusercontent.com/CoreELEC/linux-amlogic/968a93c28223f72ff94e706eabb0277292bac878/kernel/events/core.c
[perf]: https://raw.githubusercontent.com/CoreELEC/linux-amlogic/968a93c28223f72ff94e706eabb0277292bac878/kernel/trace/trace_event_perf.c
[generated]: https://raw.githubusercontent.com/CoreELEC/linux-amlogic/968a93c28223f72ff94e706eabb0277292bac878/include/trace/perf.h
