# CPU0 encline ordering and line observation

**One separately preflighted sampling window succeeded.** At
2026-10-17T03:01:19–20Z, the collector exported120 sanitized samples:60 alternating
`ENTER-VSYNC` → `AFTER-RDMA` pairs. This establishes observed software-event order,
not Dolby Vision playback, table-generation identity or hardware completion.
**D1–D3 remain unresolved; B and parent remain open; integration remains NO-GO.**

This follows the [count-only result](display-stock-observability.md#first-perf-count-window),
not a replay or broader use of its consumed approval. No tracefs write, playback
change, install, module/BPF/probe load, device-register access initiated by the
collector, or tracefs buffer read occurred. Sampling used an exclusively owned
perf ring. Existing stock callbacks still perform their normal encoder reads.

## Recorded result

| Observation | Result |
|---|---|
| Event/CPU | Existing `video:encline`,ID1562; CPU0 only |
| Labels |60 `ENTER-VSYNC`,60 `AFTER-RDMA`; exact alternation throughout retained prefix |
| Inter-event timestamp gap |43.083–109.334µs; median55.9165µs |
| Entry fields | Stored start52 or53; current52 or53 |
| After fields | Stored start52 or53; current58–68 |
| Prefix publication | H1=H2=9600bytes; tail remained0; capacity65536bytes |
| Fresh accepted count |120, matching120 parsed samples; no rejected record types in prefix |
| Enabled/running | Both1,000,124,288ns; outer enable-to-disable1,000,144,225ns |
| Ownership postchecks | Mapping closed; sole perf FD closed/EBADF; no cleanup errors |
| Device postchecks | All14 recorded controls, boot, identity and selected module metadata matched |

These gaps cover software work between the two event timestamps, including
instrumentation overhead—not just `vsync_rdma_config()` runtime or hardware RDMA
latency. Default perf timestamps use CPU0 `local_clock`, independently of tracefs
clock selection; no wall-clock/cross-CPU/calibrated encoder-clock conversion follows.
60 adjacent pairs do not establish60 displayed frames or immutable generations.

All60 pairs share their stored `start_line` value. One entry (zero-based pair26)
has stored start52 but current53; its after marker has stored start52/current68.
Candidate source samples encoder position twice: `set_cur_line_info()` stores a
read, then `post_vsync_process()` takes another before `ENTER-VSYNC`. Thus these
fields need not be simultaneous. This observation is consistent with that source,
not linked-byte attribution or a unique explanation of timing.

## Candidate-source interpretation

Retained common_drivers commit `4dbe1c27ae176fde4c1cbef7506618fd7f62b976`,
`drivers/media/video_sink/video_func.c`:

- :2513–2525 stores initial encoder line; :5186–5189 takes another read and emits
  `ENTER-VSYNC`.
- :808–819 `vsync_rdma_process()` calls `vsync_rdma_config()` and handles return1
  as a reset case; neither return nor current mode is in this event payload.
- :4414–4421 calls that wrapper, performs subsequent software work, reads encoder
  position and emits `AFTER-RDMA`. It is not a device completion acknowledgment.

No active Dolby mode, content, submission generation, settings write/commit,
per-domain latch, last reader or physical output was observed. Module `Live` and
an unchanged unexplained refcount22687742 do not supply those facts.

## Admission and limits

A fifth metadata-only pass at02:32:59Z first located existing
`/usr/lib/libatomic.so.1 -> libatomic.so.1.2.0`; it did not read/load binary contents.
The sampling run then required exact regular-file/root-owned metadata and a
read-only filesystem before loading through its owned no-follow FD. Explicit GNU
atomic ABI, alignment, lock-free acquire and anonymous `trackfd=False` mapping
checks passed before opening perf. GCC14.2 sources were reference material, not
claimed installed-version attestation. No unsafe-load or installation fallback.

[Collector](../tools/device_perf_raw.py) uses one disabled/CLOEXEC CPU0 event,
period1/TIME|CPU|RAW, a writable nonoverwrite17-page mapping, and never advances
its tail. `REFRESH(256)` adds a **soft** budget; asynchronous IRQ-work disable is
not a hard callback-cost bound. One-second sleep/disable, ten-second owner alarm,
strict SSH/pins and local timeout were separately reviewed. Ring capacity bounds
retained bytes, not callback overhead. Kernel stalls remain outside a hard deadline.

Acquire H1 → bounded prefix copy → acquire H2, strict complete parsing and fresh
count comparison passed. This validates the exported prefix at those observations,
not all callbacks: pre-count recursion/oversize/BPF losses, transient subscriptions
and later in-flight activity remain possible. Absence of a LOST record alone would
not prove no loss. Disabling does not prove callback drain.

Raw payload contains common PID/padding transiently. Only allowlisted labels,
signed line fields,CPU and timestamps leave the collector. The unsanitized prefix
was not retained; its hash cannot be independently recomputed from sanitized rows.
Per-process core limit0 does not prove protection against privileged inspection or
piped core handlers. No pointer-bearing `video:vframe` event was selected.

Unmap-before-close and control postchecks passed. VMA/file/event/buffer release may
be deferred; these checks do not prove immediate reclamation, interrupted-SSH
restoration, bit-identical hidden state or physical safety predicates.

## Evidence and next work

Private base: `artifacts/dovi-ko-reverse-eng-c54.19.2/oracle/`:

- `perf-raw-preflight/`: fifth metadata pass, atomic references and source review.
- `perf-raw/`: exact preflight/review/pins, frozen bundle/baseline, consumed marker,
  transport/acquisition, `observation-summary.json`, offline verifier and verification.
- Sampling transport SHA-256:
  `88137cef08ca79ee807921e4491031c303646fab77885c185d3dcf57863f163d`.
- Transient9600-byte prefix SHA-256:
  `196395f9e4969f5e21ec52c93aa4fe684d09882ca95b0e6fe86a4636c7c0d223`.
- Reviewed/executed bundle SHA-256:
  `be155e6dca149ce971436b253b1faca5355646928b9eee1bd2a131dd1f751b76`.

102 offline tests passed under Nix/locked uv before execution; independent mutation
preflight passed. Native perf/library boundaries are mocked in unit tests; runtime
helper and narrow ownership results come from this single admitted run. Both new
markers are consumed; no replay.

A later [five-field status snapshot](display-stock-observability.md#sixth-metadata-pass-active-path-software-flags)
reported Dolby video-core/primary-enabled flags0 and requested RDMA mask0x51.
This does not retroactively identify playback or active mode during this trace.
Subsequent [Kodi discovery](kodi-control-discovery.md) confirms read-only JSON-RPC
and no reported active players, still not retroactive content proof.
**Recommendation:** verify selected private path/mount, then preflight short playback/
stop and remote restoration before a comparison. Keep unsafe RDMA counters/resource-claim reads excluded. Another identical steady trace
would not resolve missing path identity, generation or physical-completion evidence.
