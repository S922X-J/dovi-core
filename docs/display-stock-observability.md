# Stock display identity and observability discovery

Bead: `dovi-ko-reverse-eng-c54.19.2` (B). Checked: 2026-10-17 UTC.

**Three bounded metadata discovery passes succeeded. Private-instance trace activation
was not admitted: global-state restoration is unproved.** B remains in progress;
D1 latch, D2 retirement and D3 drain remain NOT VERIFIED; integration NO-GO. No trace-buffer
read, tracing activation, playback change, register read, module load or physical
inspection occurred.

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

## Second pass: trace descriptors and source-mapped candidates

The selected descriptor question is now answered for six fixed global endpoints.
Private evidence **O/trace-descriptors/** retains separate `preflight.md`, source
acquisitions, reviews, engineering pins, runner, consumed marker, executed collector,
raw snapshot and acquisition/check records. First-pass artifacts remain unchanged.
`--trace-descriptors` replaces optional inventory reads with six descriptors; legacy
`--collect` remains unchanged. Each mode requires its own preflight.

One strict-SSH pass at **2026-10-17 00:44:31 UTC**, exit **0**: **62992 bytes**,
11 records, **0.440s** local / **0.008s** remote. Boot, ordinary identity and sampled
module metadata matched start/end; Dolby's large refcount remained 22687742,
still unexplained. Raw SHA-256:
`42fa28578d4e3d9a4dc09d0db5b519167697f9dddae938777c3818449f76bb1b`.
Same 60s/75s time and 1MiB/2MiB output limits; fixed inputs<4MiB. Event lists capped
at 256KiB each, other descriptors 16KiB. No intentional state write or rollback;
end checks establish narrow continuity, not complete device-state restoration.

| `/sys/kernel/tracing/` descriptor | Observed | Interpretation / limit |
| --- | --- | --- |
| `available_events` | 2156 unique names,57486 bytes; five `video:*` names below | Registered availability, not enabled state or executing code |
| `available_tracers` | `function nop` | Available tracer plugins, not event coverage |
| `current_tracer` | `nop` | Function tracer not selected; does not exclude event tracing |
| `tracing_on` | `1` | Global ring buffer accepts recording; does not prove any display event recorded |
| `trace_clock` | `[local] global counter uptime perf mono mono_raw boot` | Local selected; no cross-CPU synchronization/calibration claim |
| `set_event` | Empty,0 bytes | No normal globally enabled event entries at sample; does not exclude soft/trigger users, instances, trace_printk or other producers |

These are sequential samples, not an atomic state snapshot. No event formats,
filters/triggers, instances, trace contents, buffer capacity or loss stats read.
Bounded name search found no `rdma`, `vsync`, `dolby`, `dovi`, `osd`, `afbc` or
`hdmi` substring in this available list. This is **not** a claim those subsystems
lack instrumentation: `video:encline` itself has VSYNC/RDMA-related call sites.
Generic `drm:drm_vblank_event*` and `dma_fence:*` names also exist; no measured join
to this proprietary display path or physical retirement.

### Descriptor access review

Candidate kernel **K**: `968a93c28223f72ff94e706eabb0277292bac878`, not linked-host
attestation. [trace.c](https://github.com/CoreELEC/linux-amlogic/blob/968a93c28223f72ff94e706eabb0277292bac878/kernel/trace/trace.c)
:5017–5120,5149–5154,6189–6201,7293–7306,7370–7385,7661–7668,7711–7717,
9126–9137,9175–9181,9629–9672 binds descriptor open/read/release paths. Reads
format cached names/flags/clock selection; no clock callback, trace consumption or
tracer start/stop. Tracer registration rejects names>=100 bytes (:2073–2086),
bounding `current_tracer`'s 102-byte formatting buffer.
[ring_buffer.c](https://github.com/CoreELEC/linux-amlogic/blob/968a93c28223f72ff94e706eabb0277292bac878/kernel/trace/ring_buffer.c)
:4070–4073 implements the recording predicate as an atomic software-field read.

[trace_events.c](https://github.com/CoreELEC/linux-amlogic/blob/968a93c28223f72ff94e706eabb0277292bac878/kernel/trace/trace_events.c)
:1324–1412,2160–2202,2280–2337,3703–3704,3960–3963 formats event lists under
`event_mutex`. `set_event` clears only with **FMODE_WRITE plus O_TRUNC**; collector
uses neither. Lockdown checks are respected. Transient references, mutexes and
allocations remain effects; candidate-source review cannot exclude unknown live bugs.

Initial independent review found inherited private-runner admission assertions
could disappear under Python `-O`. Reproduced offline, replaced all five admission
gates with explicit errors in this new runner only, then fresh independent review
passed. No remote attempt occurred before correction. Original runner remains
historical evidence, not reusable execution tooling.

### What the five video events can actually witness

Pinned C [video_trace.c](https://github.com/CoreELEC/common_drivers/blob/4dbe1c27ae176fde4c1cbef7506618fd7f62b976/drivers/media/video_sink/video_trace.c)
and [video_trace.h](https://github.com/CoreELEC/common_drivers/blob/4dbe1c27ae176fde4c1cbef7506618fd7f62b976/drivers/media/video_sink/video_trace.h)
map all five observed names to scalar/string/pointer records. Retained C
[video_func.c](https://github.com/CoreELEC/common_drivers/blob/4dbe1c27ae176fde4c1cbef7506618fd7f62b976/drivers/media/video_sink/video_func.c)
(VF) provides the following **source-only**, not executed, associations.
VH denotes retained C `drivers/media/video_sink/video_hw.c`; `video.c` is its
same-directory peer. Exact reused acquisition records/hashes are retained in
O/trace-descriptors/evidence-checks.json.

| Event | Candidate source witness | Missing proof / restriction |
| --- | --- | --- |
| `video:axis` | Layer axis arguments, VF:1146 | Requested geometry, not physical latch |
| `video:timeinfo` | Software elapsed time values and nominal interval, VF:2550–2598 | `do_gettimeofday` arithmetic, not calibrated bus/final-read timing |
| `video:encline` | `ENTER-VSYNC` VF:5186–5189 and `AFTER-RDMA` VF:4414–4421 carry start/current encoder-line samples | AFTER label follows `vsync_rdma_process()` return; no matching immutable table generation or final-reader predicate |
| `video:field_state` | Software over-field state/counters, VF:2659–2664,4476–4481 | Not per-domain hardware latch or drain acknowledgment |
| `video:vframe` | Frame pointer/type/flags/id/count; VH:10041,10218 and video.c:924,974 | Header prints raw pointer via `%px`; exclude from first trace to avoid kernel-address collection. Pointer is not immutable AU/generation identity |

**Candidate taken to readiness review:** does an unchanged stock display produce
`video:encline` ENTER/AFTER markers, and with what observed ordering/line samples?
That could test a software-path association, never D1–D3. Before activation,
review/preflight fixed event-format/control metadata and existing instance/buffer
isolation, loss accounting and remote cleanup semantics. Preserve existing tracing
users and buffer contents; do not clear/consume global trace or assume disabling
an event restores overwritten evidence. Current pass did not establish those
recovery conditions. A private stock instance is only a candidate, not yet created
or proven safe. Missing generation/final-read coverage remains input to C assessment.

## Third pass: readiness exposes a global-state restoration blocker

After the user requested trying the candidate, source review narrowed the next pass
to a decisive read-only gate. Private evidence **O/encline-readiness/** contains its
own preflight, independent reviews, hash/command pins, runner, consumed marker,
collector copy and raw/check records. `--trace-readiness` reads nine fixed metadata
files plus `instances` directory names; neither older CLI mode changes behavior.

One strict-SSH pass at **2026-10-17 01:15:11 UTC**, exit **0**: **5329 bytes**,
15 records, **0.422s** local / **0.005s** remote. All ten endpoints observed;
boot/ordinary identity/module metadata matched start/end. Raw SHA-256:
`52ebf8310f8e7b07ba5b9ed65dc0abdfc2275a3b1e6432615120dba01cd61686`.
Same 60s/75s, 1MiB/2MiB output and <4MiB fixed-input bounds. No settings changed;
no restoration operation required. Continuity checks are not complete-state proof.

| Metadata | Observation | Consequence |
| --- | --- | --- |
| `buffer_size_kb` | `7 (expanded: 1408)` | Uniform per-CPU reported capacity is 7 KiB; pending expansion is 1408 KiB |
| `buffer_total_size_kb` | `42 (expanded: 8448)` | Reported total capacity is 42 KiB; pending expansion is 8448 KiB. Not complete allocation footprint |
| `trace_options` | Includes `record-cmd`, `overwrite`, `trace_printk`; `norecord-tgid` | A new instance inherits most global flags; command recording has shared-cache effects. `trace_printk` option does not establish tracepoint-to-printk sink state |
| `events/video/encline/format` | Name `encline`, ID1562; dynamic name/sub_name strings, signed start_line/cur_line at offsets16/20 | Matches candidate record shape, not runtime producer execution or immutable generation |
| `events/video/encline/enable` | `0` without soft-mode `*` | Disabled at this sample; no enable attempt made |
| `instances` names | Empty | No named child instance observed; none created by this work |
| Global tracer/flag/clock/events | `nop`, `1`, `[local]`, empty `set_event` | Same narrow observations as prior pass; no atomic snapshot or active display-trace claim |

**Why activation stopped:** K `trace_events.c:1516–1549` calls
`tracing_update_buffers()` before dispatching an event-enable value, including0.
The alternative nonempty `set_event` write also calls it (:1285–1322). K
`trace.c:6353–6363` expands **global_trace**, not the selected child, when
`ring_buffer_expanded` is false. Resize sets that flag **before** allocation success
(:6254–6268). Size-read handlers expose `(expanded: N)` precisely in this
not-yet-expanded state (:7061–7069,7116–7125). The observed marker therefore gives
a concrete reason not to test enablement under an original-state-restoration promise.

Instance deletion (`trace.c:9513–9552`) does not reset that flag. Nor does shrinking
the global buffer through the reviewed resize path: resize sets it true again.
All three assignments in inspected `trace.c` set it true; the symbol is externally
declared in `trace.h:744`, so this is **not** a whole-kernel proof that no reset
mechanism exists. No supported, entirely remote runtime restoration route has been
established. No reboot/reset or register/memory poke is an available workaround.
This is boot-lifetime tracing state, not evidence of changed persistent boot files
or a damaged device. No global expansion was performed or measured here.

Additional source constraints remain: instance creation inherits options and
allocates buffers before a later shrink (`trace.c:9384–9437`); enabled command
recording uses shared state (`trace_events.c:679–720,756–829`); removal can refuse
with `-EBUSY` before teardown (`trace.c:9513–9520`). Trigger/filter state, actual
allocation headroom, exporter sinks, loss accounting and interrupted-SSH cleanup
were not collected/proven because the earlier expansion gate already failed.

**Disposition:** the proposed tracefs private-instance experiment is **not admitted**
under current restoration boundary. No instance, enable/write, trace-buffer read,
watchdog, playback change or cleanup trial occurred. Collection success is not
capture success. B and parent stay open; D1–D3 unchanged. Next useful work is
C's source-only assessment of stock collection alternatives or the exact effect
exception an intervention would require. Other mechanisms remain unassessed—not
proven impossible. This result grants no expanded-effect or installation authority.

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

Fifteen focused tests cover no-follow/caps, module-name/privacy, configuration decode,
optional classification, identity drift, fixed descriptor/readiness scope and end checks.
Legacy CLI behavior remains covered; readiness adds fixed-scope, failure/end-check and
unknown-mode cases, observed failing before implementation and passing afterward.
RED/GREEN logs retained;
additional failing end-metadata test drove preserving an end boot attempt even
when another final read fails. A hard alarm/kill/output failure can still prevent
end evidence. Runner's offline normal/output-cap/timeout self-check passed.
O `verification.md` records first-pass checks; each continuation subdirectory has
its own verification.md. The readiness verifier checks 91 unchanged historical
artifacts and archived collectors, not the subsequently changed tool path.
Synthetic fixtures and passing collection do not prove kernel
compatibility, protection enforcement, physical completion or FEL precision.
