# Perf-owned probe lifecycle: broader than CPU0 sampling

**Decision: do not activate the entry/return-pair design under the current
read-only/reversible-test boundary.** Pinned source exposes global hook effects,
hidden miss counters and cleanup limits. No live probe was opened during that
source review. Later separately authorized [config-entry observation](rdma-boundary-observation.md)
produced60 contained marker windows without resolving these limits.

Fourteen public text files were acquired at Linux `968a93c28223f72ff94e706eabb0277292bac878`;
seven retained source/config inputs were reused. Findings are candidate-source
behavior, **not linked-live-code attestation or observed faults**.

## What the lifecycle review establishes

| Boundary | Finding | Consequence |
|---|---|---|
| Disabled open | `create_local_trace_kprobe` registers a probe; subsequent `TRACE_REG_PERF_REGISTER` sets PROFILE and enables it independently of perf `attr.disabled`. Global disarm can prevent arming; aggregates can reuse an existing breakpoint. | A disabled open is not a passive capability query. |
| CPU selection | Sampling uses per-CPU perf lists downstream of the global hook. Entry dispatch counts hits before checking that list; return-probe setup can redirect x30 before any perf sample decision. | CPU0 limits recorded samples, not CPUs that can execute hooks/return redirection. |
| Disable | `perf_trace_del` removes the sampling-list entry; it does not unregister the underlying probe. | A nominal1s sample window, refresh limit or disable result does not bound hook lifetime/work. |
| Miss accounting | Local probes are deliberately absent from `dyn_event_list`; `kprobe_profile` walks that list. Instance-acquisition failure, reentry suppression and perf-buffer preparation failures can precede perf count increments. | No owned miss-counter row in that profile. A similarly named global row is not this probe; count/sample agreement is not complete coverage. |
| Return pool | Local creation passes maxactive0. With PREEMPTION, default is `max(10, 2*num_possible_cpus())`, shared across CPUs/tasks per return probe. | Twelve instances only if captured PREEMPTION config and earlier six-possible-CPU observation apply—not a live allocation observation or total resource bound. |
| Text modification | ARM64 installs/removes BRK instructions; slot preparation also uses text patching. `aarch64_insn_patch_text` calls `stop_machine_cpuslocked` over online CPUs. | Private output is not private mutation; stop-machine work is not CPU0-only. |
| Status propagation | ARM64 slot preparation/arm/disarm discard the patch helper's integer return. Generic non-ftrace arm/disarm subsequently return0. | Success is not propagated patch-status confirmation. **No actual patch failure, reachable specific error or exploit is asserted.** |
| Return cleanup | Unregister detaches the handler through its RCU holder; outstanding instances can survive until target return or task death, followed by reclamation. | FD close cannot certify every redirected return has already completed or establish a hard cleanup deadline. |
| Slot cache | Last empty instruction-slot page is intentionally retained for reuse. Existing slots/aggregates may be reused; simulated instructions need no slot. | Not a permanent-leak claim, but not identical post-close state. A new page can also notify existing perf ksymbol listeners. |
| Logging | Allocation/notrace/invariant error paths contain log/warning calls. | Avoiding debug `pr_info` in the measurement design is not a blanket zero-log guarantee. |

Source anchors: `trace_kprobe.c`315–430,479–530,1232–1276,1576–1766,1819–1900;
`trace_event_perf.c`97–178,247–300,356–425; generic `kernel/kprobes.c`137–224,
1128–1155,1206–1297,1878–1966,2001–2067,2093–2115; ARM64 `probes/kprobes.c`44–145,
163–230,402–417; `kernel/patching.c`122–157; `kernel/events/core.c`9078–9121.

## Cleanup chain—not an instantaneous rollback claim

The reviewed trace-probe object starts with zeroed flags; its initial registration
is disabled. Perf registration then requests enabling. Local probes skip dynamic-event
registration; their event reference-release branch is not a dynamic-event-list
lifetime token. Destruction disables/unregisters, frees per-CPU hit counters and
trace-probe objects, subject to the selected paths and their error behavior.

Kretprobe unregister clears the holder's probe pointer and waits for current RCU
readers; it does **not** force an instrumented target function to return. A later
trampoline can recover the saved return address while skipping the detached handler.
The scheduler calls `kprobe_flush_task` for TASK_DEAD; instances are recycled through
RCU when their owner is detached. This supplies cleanup mechanisms, not proof of
immediate reclamation or a kernel-wait deadline. Ordinary deferred perf/file release
remains an additional limit, as recorded in the [perf assessment](perf-encline-assessment.md).

`freelist_try_get` retries CAS races and returns NULL after observing no head; the
caller increments `nmissed`. Describe this as instance-acquisition failure, not proof
that a particular measured frame exhausted a pool. No instance pointer/token is
exported by proposed TIME|CPU|IDENTIFIER samples. Omitting RAW also does not bypass
internal raw-buffer preparation.

## Instruction and context eligibility remain unresolved

The ARM64 decoder chooses rejection, out-of-line stepping or simulation based on
the actual instruction and nearby atomic-sequence/symbol information. No target
instruction bytes were acquired or inspected here. No source-level function name,
artifact config or successful future lookup can substitute for exact live binding.
Simulation internals and specific patch-error reachability are not certified by
this review. Notrace/blacklist, global-disarm and aggregation conditions remain.

The captured artifact config lacks enabled KPROBES_ON_FTRACE/OPTPROBES definitions;
dynamic ftrace alone does not establish either route. These remain **artifact-scoped**
conditions. No runtime config, existing-probe inventory or actual target eligibility
was collected. Broad kernel-memory/address inspection is not implied.

## Smaller alternative: remove the return probe

The earlier [three-FD design](stage-witness-design.md) asked for a complete
`vsync_rdma_process()` duration. For a less ambitious stage question, its return
probe is unnecessary:

```text
existing ENTER-VSYNC  →  one RDMA_ENTRY marker  →  existing AFTER-RDMA
```

One entry probe plus the existing encline event would use **two measurement FDs**.
It avoids this experiment's added return-address redirection and return-instance
pool. It still changes global text/hook state and retains entry-probe miss, cache,
patch-status and cleanup limits; it is **not admitted for execution**.

A future parser could report timestamp intervals on either side of exactly one
observed RDMA-entry marker in a complete anchor window, using one CPU/clock and
explicit loss/ambiguity rejection. This is initially a **marker-based split**, not
verified function duration or frame-loop identity. A nested/unrelated observed
entry replacing an omitted intended entry remains a correlation ambiguity unless
independently excluded.

Candidate video code calls `vsync_rdma_process`, then `set_vd_pi_input_size`, samples
encoder line and emits AFTER (video_func.c4417–4421). Only with established context
binding could the second interval be called an inclusive late-tail envelope around
that RDMA call plus subsequent work. It is never DMA completion latency; the first
interval is not “Dolby time.” No marker split retrospectively decomposes the old
2.843479ms median. Original encline and proposed sample schemas cannot be combined
by the old parser unchanged.

## Subsequent metadata and conditional approval

User subsequently approved one conditional **entry-only** instrumentation attempt
(Bead `ead`), accepting the disclosed global-hook/cleanup uncertainty. No new
playback start/stop, binary acquisition, installation, return probe or recovery
expansion was approved. It was unconsumed at that stage; the subsequent
[entry invocation](entry-probe-attempt.md) consumed EAD without reaching a probe.

A separate reviewed metadata pass on2026-10-19T03:24:46–48Z observed:

- kprobe PMU type `6`, retprobe format `config:0`;
- one exact `vsync_rdma_process` entry in available-ftrace metadata, no module
  suffix and zero listed variants;
- two byte-equal1562913-byte listings, according to collector; raw listings were
  not retained. Identity/boot/selected-module brackets matched.

No probe was opened. This establishes a candidate, not all-kallsyms uniqueness,
atomic inventory, instruction eligibility, actual builtin/module ownership or
invocation identity. The8-record/2557-byte snapshot,50 admission pins and127 prior
artifacts passed offline verification. Preflight review passed;227 precollection
tests and42 focused tests under normal/optimized Python passed. Metadata marker is
consumed; it cannot be replayed.

Independent source followup supports a **kernel-mediated eligibility** contract:
request exactly the bare name plus offset0; let registration enforce duplicate-name,
text/notrace/blacklist/ftrace-location and instruction checks. Rejection ends the
attempt—no guessed offset, address, clone or return-probe fallback. This is not
independent instruction certification or propagated text-patch confirmation.

## Owner preparation (historical)

The default-disarmed two-FD window now exists in `tools/device_perf_probe.py`;
its standalone owner/watchdog/runner integration and exact review subsequently
passed. The [approved attempt](entry-probe-attempt.md) stopped at its initial
device-state gate before probes. Later metadata confirmed a changed boot UUID.
EAD was consumed at that checkpoint. Later WWL/08g outcomes are linked below.
Independent offline review passed after a blocked-signal admission defect was
reproduced and fixed. Fresh suite:242 tests passed;15 focused tests passed normally
and under both optimization modes. Native perf boundaries remain mocked.

Owner requires explicit admission, an absolute deadline, default termination
handlers and an active bounded alarm. It rejects blocked SIGINT/TERM/HUP/ALRM
rather than silently unblocking them. Owned-child tests establish this mask check;
they do not prove device behavior or termination through a kernel stall. Future
caller must be single-threaded and exit after every outcome, including uncertain
open/close results. It is not a long-lived-service API.

Anchor ring is allocated before entry open; deadlines are rechecked after blocking
setup and before opens/enables. Entry closes before prefix copy, unmap and anchor
close. Failure cleanup continues across resource errors without retrying ambiguous
closes. Only anchor receives tracepoint-specific BPF queries. Both events use
explicit CLOCK_MONOTONIC and distinct queried identifiers; count reconciliation
covers every parsed record, including outside/incomplete windows. Existing encline
validation is reused; accepted splits remain qualified marker observations.

No probe had opened at that owner-test checkpoint. Offline tests alone do not
admit runtime action. See the later [attempts](entry-probe-attempt.md) and separately
authorized [config-entry observation](rdma-boundary-observation.md).

### Disarmed watchdog observation (2026-10-20)

After independent exact review and fresh timing confirmation, one disarmed
rehearsal passed on the reference device at02:55:20–23Z. Host run:5.257s,
3077bytes/nine records. `tools/device_probe_watchdog.py` owns only its direct child.
Two sequential cases reported owned-worker SIGKILL, reap, stdout-pipe EOF and no
cleanup errors:

| Case | Intended trigger | Reported observation |
| --- | --- | --- |
| Deadline |1.25s supervisor deadline | Worker exited-9; checked HOLD retained |
| Leasekeeper loss | Separate keeper exits after0.75s, supervisor deadline2s | Keeper exited0; worker exited-9; checked HOLD retained |

Fixture disabled its own alarm, ignored TERM, checked that state and emitted
`DISARMED_HOLD` before a3s finite fallback sleep. Thus these observations exercise
independent owned-process termination, not cooperative fixture cleanup. Observer
also checked each supervisor's exit0; that exit code is enforced in frozen code,
not separately exported. Identity/boot/selected-module brackets matched; free-page
estimate407093248bytes exceeded256MiB gate, not a memory reservation.

SSH stayed connected. No perf/probe, Kodi/playback action, installation or target
file edit occurred. No measurement FDs existed, so this does **not** prove perf
release, kernel text restoration, actual SSH/cgroup survival or a hard cleanup
deadline. Intended triggers are not measured cleanup latencies. Raw vmstat input
was not retained; reported process ownership/reaping has no independent kernel
exit trace. Earlier local review caught and fixed ambiguous descriptor-close retry.

Evidence: `oracle/probe-watchdog/` under B's ignored artifacts; raw SHA-256
`74a9c3c250b8a9908c1c8568ebf98c89aad97978a13491f1f97500d9845631ad`.
Rehearsal marker consumed, never replay. EAD was unconsumed at this rehearsal;
the later entry invocation consumed it without reaching a probe. The native
integration now wraps the reviewed owner with this independent watchdog.

### Standalone integration boundary

Fresh identity, stable modules, trace controls, named-function metadata, five
software flags and approximate memory headroom precede capture. Existing atomic
library metadata/ABI checks remain before perf opens. The owner uses an eight-second
maximum logical budget inside the watchdog's twelve-second deadline, then exits
on every outcome. Failed/uncertain capture does no report I/O that could delay
exit; such failures may lack native diagnostics and remain unresolved. No retry.

Local frozen-definition tests replace/forbid all native boundaries. They cover
normal report validation, failed-owner immediate exit, lease closure, controller
death, silent retained lease writer, and blocked upstream reporting. Reporting
has its own nonblocking deadline after child cleanup. These tests do not establish
actual SSH/cgroup survival or kernel-hook teardown. Silent transport loss can
leave the lease alive until the absolute watchdog deadline.

Exact review and timing passed for EAD, but its initial device-state admission
did not. Subsequent WWL attempts retained failure diagnostics; separate08g
observed [60 config-entry marker windows](rdma-boundary-observation.md). That
experiment stopped on first useful capture. Separate `kzc` later observed
[24 selected-playback windows with active flags](active-rdma-boundary-observation.md)
and also stopped. Reported cleanup and matching timestamp-normalized metadata
still do not certify kernel restoration. A later separately reviewed
[dispatcher-entry trial](dv-process-entry-observation.md) yielded24 active windows
and also stopped. A [setting-entry successor experiment](dv-setting-entry-observation.md)
then retained24 windows under standing campaign scope. These observations do not
relax lifecycle limits. Next inspect dispatcher paths offline; no stopped-trial
replay or earlier-grant reuse.

No new install, module load, debug-mask write or physical-recovery dependency is
authorized. D1–D3 remain **NOT VERIFIED**; consumed t07/h6q grants stay consumed.
Private evidence: `artifacts/dovi-ko-reverse-eng-c54.19.2/oracle/probe-lifecycle/`
and `oracle/probe-binding/`. Original lifecycle review was source-only; later binding
pass performed metadata reads only.
