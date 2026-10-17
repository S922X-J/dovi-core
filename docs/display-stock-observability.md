# Stock display identity and observability discovery

Bead: `dovi-ko-reverse-eng-c54.19.2` (B). Checked: 2026-10-17 UTC.

**First bounded discovery pass succeeded. B remains in progress; D1 latch,
D2 retirement and D3 drain remain NOT VERIFIED; integration NO-GO.** No trace,
playback change, register read, module load or physical inspection occurred.

## Authority, method and provenance

Current [clarified authority](research-authority-boundaries.md) permits this
preflighted remote collection. Earlier c54.17 grants remain consumed. Existing
reference account/endpoint and ED25519 trust were reused with strict checking;
no new key, forwarding, password prompt or target script installation.

Private evidence **O**: `artifacts/dovi-ko-reverse-eng-c54.19.2/oracle/`.
`preflight.md`, `approved-preflight.json`, `preflight-review.json`,
`run_collection.py`, `acquisition.json`, `snapshot.jsonl`, `tool-versions.json`
and `evidence-checks.json` retain exact command, target/trust, collector/runner
hashes, endpoint semantics, limits, UTC interval, raw output and verification.
The approval-named JSON is an engineering preflight under existing authority,
not a new human grant. Single-use marker prevents automatic reuse of this pass.

[Collector](../tools/device_identity.py) ran through existing Python 3.14.8 from
SSH stdin with `-I -S -B`, after independent boundary review found no defects.
One pass exited **0**, at **2026-10-17 00:26:57 UTC**: **13787 bytes**, 36 JSONL
records, about **0.439 seconds** local SSH duration / **0.008 seconds** remote
collector duration. These are software elapsed times, not calibrated bus timing.
Raw output SHA-256:
`2653ccb97ddf5f69f249b0fe05d90a59ee41b94a6d7a7fd7f6026e86caad7492`.

Bounds: remote alarm60s, local timeout75s, result1MiB/local combined output2MiB;
fixed metadata reads <8MiB, decoded config2MiB, directory1024 names. Component-wise
`O_NOFOLLOW` directory-FD traversal rejects symlinks. Optional missing, unsafe and
permission-denied endpoints have distinct statuses; unexpected errors/caps fail.
No recursive inventory or vendor attribute handler invocation. Host Python3.15.0
and OpenSSH10.3p1 identities are retained separately from remote Python.

No intentional target settings/file writes. Atime, SSH audit/logging and scheduling
load remain possible; no zero-risk or complete-state-restoration claim. No setting
needed rollback. Successful SSH return and end identity support narrow continuity,
not proof that every device state remained unchanged. Original scripts/failures
from [c54.17](rc1-release-container-evidence.md) remain intact.

## Observed identity and interface subset

| Question / endpoint | Observation | Limit |
| --- | --- | --- |
| Software identity | Linux5.15.196/aarch64; CE rc1 `75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af`; UGOOS AM6B / `g12b_AM6b_b4g` / `amlogic, g12b` | Software identifiers, not PCB inspection or resident-byte attestation |
| Start/end | Boot IDs and identity match; sampled selected module names/sizes/states match | Does not exclude transient unload/reload or establish a load-time chain; private boot ID also equals earlier c54.17 start IDs, without retroactively completing those failed passes |
| Actual Dolby module | `dovi_gen_5_15_2026`: Live, runtime size585728, refcount22687742 at both samples; sysfs initstate `live`, coresize585728, taint `PO` | Independently observes previously user-reported row; unusually large refcount remains unexplained, not process count, ABI health or retirement proof |
| Dolby metadata | `srcversion`, `version`, `parameters` paths absent | Not evidence that Dolby code/configuration is absent |
| HEVC module | `amvdec_h265`: Live, runtime size192512, refcount0; sysfs `live`, coresize192512, taint `O` | No paired-decoder readiness or selected microcode proof |
| Running config | `/proc/config.gz` absent; selected configs module paths/row absent | No config module loaded to manufacture visibility; packaged config remains distinct |
| Dolby class | `/sys/class/amdolby_vision` names include `cur_crc`, `debug`, `reg`, `dv_mode`, `ko_info`, `support_info` | Names only; none opened, including cached/clearing/unsafe paths |
| Video / HDMI classes | `/sys/class/video` names; `/sys/class/amhdmitx` contains `amhdmitx0` | No nested traversal, sink/EDID/pixel/packet observation or playback-state claim |
| RDMA class | Names `debug_flag`, `enable`, `force_rdma_config`, `irq_count`, `rdma_done_detect`, `second_rdma_feature`, `vsync_cfg_count` | No values read; counter handlers need safety review below |
| Trace interfaces | Both fixed tracing directories list `available_events`, `available_tracers`, `current_tracer`, `tracing_on`, `trace_clock`, `events`, `per_cpu`, `trace`, `trace_pipe`, etc. | No descriptor values, enabled state, clock, loss counter or trace buffer read; identical names do not establish mount aliasing |

Of **31 optional endpoints**, **13 observed / 18 absent**; no unsafe or permission
outcomes in this pass. Synthetic tests cover those other classifications.
`amdolby_vision` not appearing as a loadable-module row does not exclude built-in
host code: its class was observed. Parameter/interface names are retained privately;
no parameter values, memory addresses, binaries or full configuration were copied.

Original pins unchanged: T `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`,
CE above, C `4dbe1c27ae176fde4c1cbef7506618fd7f62b976`.
No new disk hashes, build notes, live-FDT hash or loaded-byte measurements.
[G5](enforcing-host-compatibility-ledger.md) gains bracketed ordinary identity
and correct module-name sampling, not its complete resident-identity chain.

## Next experiment selection: avoid unsafe counter shortcuts

Post-discovery local source review rejects reading the obvious RDMA counters as
the next passive experiment. Retained C `drivers/media/common/rdma/rdma.c`
`show_irq_count` (:1254–1268) and `show_vsync_cfg_count` (:1330–1344) each use
`char str[8]` followed by `sprintf(str, "%d ", counter[i])`. Decimal1000000 plus
space and NUL requires **9 bytes**; negative100000 also requires9. Six positive
digits require8. Attribute bindings are :1433–1458; counters have increment paths
(e.g. :533,546), and no bound is checked in these show handlers.

This is a **source-visible potential buffer overrun**, not an observed device
fault or proof that current counters cross the threshold. Linked implementation
identity and reachable current values are unmeasured. Reading to discover whether
it is safe would invoke the suspect handler. Exclude `/sys/class/rdma/irq_count`
and `/sys/class/rdma/vsync_cfg_count`; do not reset counters or probe the boundary.
This is separate from manager `irq_count_stat` in A and its known unsafe
`trace_reg` show. O `verify_evidence.py` checks source anchors, acquisition hashes
and formatting lengths without executing C or touching the device.

**Selected next narrow question:** do existing trace descriptors expose relevant
RDMA/display events, and is any relevant instrumentation already enabled?
Review exact stock tracefs descriptor handlers first, then preflight a bounded
metadata-only read of applicable `available_events`, `available_tracers`,
`current_tracer`, `tracing_on` and `trace_clock` paths observed here. This is a
candidate endpoint set, **not an executed or preflight-approved second pass**.
No `trace`, `trace_pipe`, dynamic probe creation, clear or enable operation follows
from directory discovery. If insufficient, preserve missing coverage and feed C's
assessment rather than inventing generation-bound visibility.

Steady/one-seek/one-stop experiments remain unexecuted candidates (each <=60s/
64MiB), requiring their own concrete question, coverage and entirely remote
restoration preflight. No repeated human permission for demonstrably safe in-scope
work; unknown/high-risk intervention retains separate gates.

## Gate disposition and verification

- **D1:** no physical per-domain latch or generation association observed.
- **D2:** no final-read, no-future-rearm or software-borrow release observed.
- **D3:** no stop/drain or fault/teardown case tested. No cleanup/free/reuse follows.
- **B:** discovery questions answered for fixed subset; runtime protocol experiments
  and evidence-backed not-needed dispositions remain open. Parent stays unresolved.

Nine focused tests cover no-follow/caps, module-name/privacy, configuration decode,
optional classification, identity drift and end checks. RED/GREEN logs retained;
additional failing end-metadata test drove preserving an end boot attempt even
when another final read fails. A hard alarm/kill/output failure can still prevent
end evidence. Runner's offline normal/output-cap/timeout self-check passed.
O `verification.md` records final test/environment/diff/link checks and independent
report review. Synthetic fixtures and passing collection do not prove kernel
compatibility, protection enforcement, physical completion or FEL precision.
