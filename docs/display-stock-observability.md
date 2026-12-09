# Stock display identity and observability discovery

Bead: `dovi-ko-reverse-eng-c54.19.2` (B). Base checkpoint: 2026-10-17 UTC;
later follow-ups are recorded below.

**Six prior metadata passes, two Kodi/display status discoveries, one count window and
one sampling window succeeded.**
[CPU0 sampling](perf-encline-observation.md) exported60 alternating ENTER-VSYNC→AFTER-RDMA
pairs with line values and software timestamps. Owned mapping/FD closed and recorded
controls matched. Private-instance **tracefs** activation remains unadmitted.
B stays in progress; D1 latch, D2 retirement and D3 drain remain NOT VERIFIED;
integration NO-GO. Those early passes performed no tracefs buffer read/write,
playback change, collector-initiated device-register access, module load or physical
inspection. Later authorized playback and combined capture are documented below.

## Authority, method and provenance

This section describes the first metadata pass; later passes have separate records.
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
capture success. B and parent stay open; D1–D3 unchanged.
[Source-only perf assessment](perf-encline-assessment.md) identified count-only
perf tracepoints as an alternative: inspected registration bypasses this direct
global expansion path and uses final-reference teardown. The separately preflighted
count window below subsequently ran; it does not admit raw sampling or tracefs
activation. Other mechanisms remain unassessed—not proven impossible. This result
grants no expanded-effect or installation authority.

Steady/one-seek/one-stop experiments remain unexecuted candidates (each <=60s/
64MiB), requiring their own concrete question, coverage and entirely remote
restoration preflight. No repeated human permission for demonstrably safe in-scope
work; unknown/high-risk intervention retains separate gates.

## Fourth metadata pass: perf support

`O/perf-support/` retains a new preflight, independent review, exact pins, consumed
marker, archived collector, acquisition and raw20-record snapshot. At01:53:16Z the
metadata-only pass exited0,6442bytes,0.462440s local/0.016822s remote. Existing ten
readiness endpoints plus CPU online/possible, tracepoint PMU type and perf policy
were observed; existing standard-library FFI symbols were resolved, **not invoked**.

Both CPU masks were `0-5`, PMU type `2`, perf_event_paranoid `2`; ctypes/fcntl support
reported8-byte pointers/longs and little endian. Boot/identity/module brackets matched;
prior global trace controls and encline formatID1562/enable0 remained unchanged.
This was support discovery, not a disabled perf-open permission probe.

## First perf count window

`O/perf-count/` retains separate preflight/review/pins, frozen in-memory collector
bundle, exact14-control/boot baseline, consumed marker, raw JSONL and acquisition.
Under clarified authority and user request, one fixed CPU0–5 window ran at
**02:08:57–58Z**, exit0, **4479bytes/eight records**. Raw SHA-256:
`a017be563306b0c0eeafb8b98117ebe05c607fdd03c3cc6fba4ba2aa0269e117`.

| CPU | Accepted encline count | Enabled = running time (ns) |
| --- | ---: | ---: |
| 0 | 120 | 1000150204 |
| 1 | 0 | 1000158746 |
| 2 | 0 | 1000161288 |
| 3 | 0 | 1000164038 |
| 4 | 0 | 1000163996 |
| 5 | 0 | 1000168288 |

Enable-to-disable span was1.000210618s, remote collector1.048735s and local
SSH1.508817s. Per-CPU windows were sequential, not atomic or hardware-calibrated.
Before opening, bounded `/proc/vmstat` free-page estimate was1648427008bytes with
4096-byte pages; selected estimate and raw-input hash retained, not full vmstat text.
This is approximate headroom, not reserved/guaranteed usable allocation space.
Candidate `/proc/meminfo` and sysinfo paths have vendor callbacks; neither was used.

[Collector](../tools/device_perf.py) opened six existing tracepoint perf events
**disabled**, zero sample period/frequency/sample fields, inherit off, CLOEXEC, no
group/mmap/output ring. Disabled opens already register/allocate shared perf state.
Associated BPF-count queries passed before enable and after read; these are snapshots,
not proof of no raw-BPF user or transient attachment. Each event enabled, slept for
a nominal second, disabled, read count/enabled/running values and closed. No raw
payload was exported; generated callbacks still prepare internal payload/scratch.
Independent default remote alarm10s covered FD ownership and postchecks; local75s
bound and one-use marker prevented automatic replay. Normal output occurred after
close attempts, not during the active-FD window.

**Observed cleanup:** six FDs opened, six closed, no close errors; immediate F_GETFD
checks returned EBADF. All14 recorded controls matched afterward, including global
unexpanded buffer markers, nop/on1/local/empty set_event, encline enable0 and empty
instances. Boot, identity and selected module metadata matched; dovi refcount stayed
22687742 (still unexplained). No tracefs setting needed rollback. Process return and
these checks support narrow cleanup—not identical hidden kernel allocations,
instantaneous RCU retirement or a tested interrupted-SSH/live fault path. Existing
users retain their own resources; event-ID/allocator/audit history need not rewind.

**Interpretation:** stock perf accepted encline activity on CPU0 during this window.
120 counts are **not120frames**, a measured refresh rate, identified ENTER/AFTER
pairs, line samples, immutable settings generations or physical completion. Count
preparation/BPF/recursion losses have no complete dropped-callback accounting;
zero counts on other CPUs only describe accepted observations in these windows.
No playback change, raw trace read, program attachment, install or module load.

This count result authorized no automatic extension. A separately reviewed
[fifth metadata pass and CPU0 sampling window](perf-encline-observation.md) subsequently
passed installed-helper, buffer/parser/loss/privacy and narrow ownership checks.
It observed software order/line values, not physical completion. B and parent remain
unresolved. The next status review/snapshot below narrows current software state.

## Sixth metadata pass: active-path software flags

At2026-10-17T03:27:17Z, one separately reviewed `--active-path` pass read five
previously observed scalar attributes. Exit0,3053bytes/10records; local0.429687s,
remote0.004095s. Identity, boot and selected module metadata matched start/end.
This was sequential status collection, not tracing, playback or a control write.

| Endpoint | Value | Candidate-source meaning |
|---|---|---|
| `amdolby_vision/dv_video_on` |0| Software Dolby video-core-on bookkeeping false; not all Dolby/graphics/output state |
| `video/video_layer1_state` |0| Primary layer's software `enabled` flag false |
| `video/disable_video` |2| `VIDEO_DISABLE_FORNEXT` policy; a qualifying frame can clear it |
| `video/video_global_output` |1| Output gate requested on; not proof primary layer is enabled |
| `rdma/enable` | `enable_flag: 0x51` | Nonzero requested slots0/4/6: VSYNC/EX_VSYNC/READ |

Paths are under `/sys/class/`. The mask collapses nonzero `enable[]` values, not
`cur_enable[]` low-nibble modes or selected handle. It does not identify applied
RDMA tables, reset returns or hardware completion. Five software fields do not
identify player/media/other-layer state, prove an idle application, or retroactively
classify the03:01 trace. That five-field snapshot did not establish active Dolby playback.

Pinned C `amdv.c:17591–17600,13966–13975,857–871` reads fixed core flags and CPU-ID
bookkeeping; `video.c:8203–8208,8230–8235,9106–9111` formats fixed primary-layer
fields; `rdma.c:1224–1237` produces the seven-slot bounded mask. No register access
or writes in these reviewed read chains. `video_priv.h:80–82` defines policy2;
`video_func.c:6380–6420` and `video_hw.c:11048–11066` explain conditional clearing.
Candidate source is not resident-code attestation.

**Additional excluded shortcuts:** `video_inuse_show` (`video.c:9516–9532`) can
change0→1 and claim the resource on read. `force_rdma_config` (`rdma.c:1368–1382`)
repeats the8-byte unbounded-decimal formatting hazard. `dv_mode` (`amdv.c:16998–17009`)
uses repeated signed getter/table indexing without an established range/snapshot
invariant. Source-format/frame-state diagnostics also need stronger pointer/lifetime
review. None was read to learn whether its current value was safe; no fault claimed.

`O/active-path/` retains source-reuse provenance, exact preflight/review/pins,
executed collector, consumed marker, acquisition/snapshot and offline verification.
Raw SHA256: `7091d51efcdbb7f623fdc26f768cf1c50a789950ff8065364440d4eb2137420e`.
Three new tests observed RED then24 identity tests GREEN; full105-test Nix/uv suite
passed before action. Verifier joins all five raw scalar hashes/coverage/continuity,
eight reused source hashes and422 unchanged historical artifact hashes. No new
source or binary acquisition. Existing CLI modes remain covered.

Later Kodi discovery below advances the player-status question. These flags alone
still cannot justify playback, identify the earlier sample's content or applied RDMA
mode. B/parent/D1–D3 remain unresolved.

## Seventh discovery: existing Kodi interface and player status

[Read-only Kodi discovery](kodi-control-discovery.md) at2026-10-17T04:08:32Z returned
seven records/2410bytes, exit0. One device-loopback9090 connection and three fixed
queries report Kodi22.0rc1, candidate X revision, API13.1000.0 and active players`[]`.
`/usr/bin/kodi-send` is regular root-owned0755,5166bytes; not read or executed.
Identity/boot/module brackets matched. No hardware scalar/trace replay, media access,
settings/credential query or playback command occurred. Empty players does not prove
all UI/game/playlist idle or complete original-context restoration.

Exact preflight, independently reproduced/fixed receive-bound defect, reviewed frozen
bundle, consumed marker and sanitized evidence are in `O/kodi-discovery/`;115 offline
tests passed before action. Eleven new pinned X public text acquisitions support
candidate getter/framing/privacy review, not resident-code equality. Raw TCP content
was discarded; source/pin/SSH-output checks do not reconstruct it.

Subsequent [selected-file validation](selected-media-validation.md) resolves home/path/
mount metadata. Ordinary effects subsequently received conditional approval for one
short trial; exact play/stop/watchdog gates remain. No immediate start/stop or player
installation follows from these discovery results.

## Eighth discovery: display-off versus empty players

[Display-status follow-up](kodi-control-discovery.md#tv-off-troubleshooting-follow-up)
at04:36:56Z reports cached HPD1, Kodi screensaver active, DPMS false and no active
players. One default-profile CEC XML candidate says ignore TV standby and pause on
source deactivation; effective live policy and actual events remain unknown. No wake,
CEC poll, playback or settings write in that pass. At that checkpoint the selected
clip had not been started; no playback failure had been reproduced. TV power/picture cannot be inferred from HPD.

`O/display-status/` retains separate preflight/review/pins, consumed marker, eight
records/2993bytes, verification and12 new/13 reused source hashes;582 historical
artifact hashes unchanged.119 tests passed before action.

## Selected-file metadata follow-up

Two later [metadata passes](selected-media-validation.md) establish an existing NFS4.2
soft mount and the exact selected10,665,258,820-byte regular file. O_PATH/openat2
inspection read no content; worker reaped and recorded brackets matched.136 offline
tests passed before file inspection. Playback was then unattempted. Human decision
`t07` subsequently accepted ordinary effects for one conditional<=20s trial without
tracing. [Readiness follow-ups](kodi-control-discovery.md#playback-readiness-follow-ups)
identify a Skin Shortcuts OK alert and ignored SIGPIPE, not runtime admission.
Normal disarmed rehearsal checked Ready/EOF/reaping. A separate actual SSH-loss
attempt recorded guardian lease-loss cleanup after parent death and exact removal of
its owned tmpfs receipt. No Open/Stop; this is not armed cleanup or universal survival
proof. Two later [path-environment comparisons](kodi-path-environment.md) match stock
initial path spellings, including the KODI_HOME trailing slash; cached mappings and
effective temp contents remain unverified. A later candidate-config snapshot found
no substitution sections in two default files, one master-profile directory literal,
and no cleanup-name matches among eight temp names.

## One stock playback trial

The [2026-10-18 trial](kodi-playback-observation.md), after exact review and fresh
exclusive-control/current-state gates, reported owned logical-item/progress and
Dolby/video software flags0→1→0. Stop was written20.026s after arming; guardian
reaped and Kodi reported idle. `disable_video` ended1 rather than2; screensaver/
modal flags cleared. No exact rollback or physical completion is implied.
`O/armed-playback/` retains15records/5590bytes; verifier checks176 admission pins,
89 source records and408 historical hashes. **t07 is consumed; never replay.**

## Combined playback/encline observation

The separately approved [combined trial](combined-playback-encline-observation.md)
recorded48 samples/24 ENTER→AFTER pairs between three active software-flag brackets.
Median reported gap2.843479ms; stored starts52, AFTER current lines203–218.
Perf TIME and admission monotonic time are different clock domains, not aligned.
Stop was written20.030951s after arming; Kodi reported idle and both workers reaped.
Five post scalars matched their pre-trial values; UI/history rollback was not claimed.
`O/combined-playback/` retains16records/11600bytes,198 pins and122 source records.
**h6q is consumed; never replay.** Next: source-only decomposition of the measured
software interval, not another capture or hardware-completion inference.

## Gate disposition and verification

- **D1:** no physical per-domain latch or generation association observed.
- **D2:** no final-read, no-future-rearm or software-borrow release observed.
- **D3:** no display-engine stop/drain or fault/teardown case tested. Disarmed control-session cleanup does not establish this gate; no display-resource free/reuse follows.
- **B:** discovery questions answered for fixed subset; runtime protocol experiments
  and evidence-backed not-needed dispositions remain open. Parent stays unresolved.

Earlier eighteen-test identity coverage included no-follow/caps, module-name/privacy, configuration decode,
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
Ten additional offline perf tests cover ABI/errno, partial-open/enable/disable/query/
read errors, interruption, close-error no-retry, memory/control gates and ordinary
POSIX alarm owner-death/FD closure. Native perf calls are mocked; the owner-death
check is not a live perf drain test. RED/GREEN and90-test Nix/uv full-suite evidence
are in O/perf-count/preflight-command-results.json with shell/Nix/sync/TOML checks.
Independent mutation preflight passed before action. Synthetic fixtures and passing
collection do not prove kernel compatibility, protection enforcement, physical
completion or FEL precision.
