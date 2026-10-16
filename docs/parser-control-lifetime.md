# Parser, control and teardown ordering

Bead: `dovi-ko-reverse-eng-c54.9`. Checked: 2026-10-16 UTC.

## Result

**Selected source does not establish safe callback-provider unload.** Concrete
source-admitted histories allow mapping after unregister's parser drain and
preemptible control work to survive that drain. Parser RCU protects a held parser
against participating teardown writers; it neither serializes parser mutations
nor excludes new map publications. These are source-contract counterexamples,
not observed crashes or proof that the installed rc1 system exercises them.

Three qualifications correct overbroad readings of the
[parent ABI report](mainline-abi-provider-resolution.md):

1. Ordinary non-FIQ VSYNC and low-latency rendering share `video_proc_lock`.
   Their control calls are serialized with each other. Missing local control
   mutex is not proof of concurrent lane-local control calls.
2. Pinned kernel RCU also waits for preexisting hard-IRQ/preemption-disabled
   regions. An ordinary hard-IRQ control call cannot simply be scheduled past
   unregister's grace period. The **composer kthread** route differs.
3. Seed selects built-in `aml_media`; `__exit_p` then makes Dolby `.remove`
   NULL. Modular-host duplicate-release and aggregate-unload witnesses do not
   apply to that seed. Built-in unbind instead skips Dolby's cleanup body.

The complete direct parser/multi-control census in exact `amdv.c`, selected
scheduler paths, loader admission, rejection cases and finite event checks are
below. No lock/shim or kernel change is implemented. [Port-planning NO-GO](mainline-integration-feasibility.md)
remains; research closure is not unload, compatibility, playback or safety approval.

## Scope and evidence

Recovery used only `bd show dovi-ko-reverse-eng-c54.8`, `bd show
dovi-ko-reverse-eng-c54.9`, their referenced reports/artifacts and source references
followed from them. No previous transcripts or other Bead histories. Related
public text retrieval and local report/test commit use [existing authority](mainline-source-intake.md).
No binaries acquired, builds/install, vendor execution, modules loaded, devices,
mounts, deployment or push. Pictures and VDIN remain deferred.

Changes: this report, a test-only event model and documentation pointers. No
product callers, fixtures, config, exports, dependencies or runtime interfaces
change. REA tools/CLI were unavailable; these are ordinary source/static checks,
not REA-generated evidence.

Frozen pins remain:

| Key | Repository / identity |
| --- | --- |
| T | Linux `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`, unchanged target |
| CE | CoreELEC `75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af` |
| C | CoreELEC/common_drivers `4dbe1c27ae176fde4c1cbef7506618fd7f62b976` |
| M | CoreELEC/media_modules-aml `c15aebb1ac93028d0aceadf8f35dda2204d33424` |
| K | CoreELEC/linux-amlogic `968a93c28223f72ff94e706eabb0277292bac878` |
| B | `artifacts/8wj/module/5.15_2.6_dovi_patched_fix_fel.ko`, 471896 bytes, SHA-256 `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7` |

Private root **O**: `artifacts/dovi-ko-reverse-eng-c54.9/oracle/`.
New bodies use `<C|M|K>-<path with / replaced by __>.body`. `acquisitions.json`
records requested/final URL, UTC interval, exact command, status, bytes, SHA-256,
repository/commit/path and `container_member: null`. Existing manifests retain
original retrieval provenance; `reused-sources.json` binds the reused bodies.

| Alias | Exact pinned source / retained location |
| --- | --- |
| S / H / V | C `drivers/media/enhancement/amdolby_vision/amdv.c`, sibling `amdv.h`, `drivers/media/video_sink/video.c`; `c54.1/oracle/rc1-c-...body` |
| F / LL | C `drivers/media/video_sink/video_func.c`, `video_low_latency.c`; O |
| VH | C `drivers/media/video_sink/video_hw.c`; `c54.4/oracle/C-...body` |
| VP / VR | C `drivers/media/common/vfm/vframe_provider.c`, `vframe_receiver.c`; O |
| VL | C `drivers/media/video_processor/v4lvideo/v4lvideo.c`; O |
| VC / VQ | C `drivers/media/video_processor/video_composer/video_composer.c`, `videoqueue/videoqueue.c`; O |
| VD / HE | M `drivers/frame_provider/decoder/utils/vdec.c` in O; sibling `h265/vh265.c` in `c54.1/oracle/media-...body` |
| MM / MF | C `drivers/media/media_main.c`, `drivers/media/Makefile`; `c54.2/oracle/C-...body` |
| KM | K `kernel/module.c`; `c54.2/oracle/K-...body` |
| KB / KD / KP / KI / KR | K `drivers/base/bus.c`, `dd.c`, `platform.c`, `include/linux/init.h`, `include/linux/rcupdate.h`; O |
| R5 | seed config `artifacts/dovi-ko-reverse-eng-ujf/oracle/R5-expanded.body`, identified by [effective source stack](rc1-effective-source-stack.md) |
| BD | `artifacts/dovi-ko-reverse-eng-c54.2/oracle/module-disassembly.txt` |

Coordinates below are physical source lines. Module addresses are `.text`
offsets (file base `0x28000`) unless `.init.text`/`.exit.text` is named. Pins and
byte hashes do not attest generated configuration, linked ownership or loaded
bytes. Source retrieval integrity is not independent signature authentication.

## Direct callback census

**46 executable direct sites in S:** 16 legacy parser, 20 multi parser, ten
multi control. Counts are lexical call sites, not executions or all callbacks in
other SoC implementations. Selected B has multi-STB slots; legacy/TV/HW5 rows
are enumerated alternatives, not selected G12 reachability claims. Reset/process
are callback-table entries, not separately exported host functions.

| Callback / enclosing path | S lines | Local context / exclusion |
| --- | --- | --- |
| Legacy init, `prepare_parser` | 5376,5383 | Both inspected callers hold `amdv_lock` |
| Legacy reset, same helper | 5380,5387,5398,5402 | Same lock |
| Legacy process, v1 | 5594,5601,5780,5787 | `spin_lock_irqsave(amdv_lock)` |
| Legacy process, v2 TV alternatives | 6014,6231 | Outside STB RCU blocks; not selected B |
| Legacy release, new play | 5453,5455 | Before v1 process spinlock |
| Legacy release, non-DOVI transition | 8405,8407 | No local matching parser lock |
| Multi init/reset, `dv_inst_map` | 2573 / 2579 | `dv_inst_lock`; reset before new publication |
| Multi release, replacement/unmap/force-unmap | 2565,2646,2677 | Mutex, unpublish, grace period, release |
| Multi process, ordinary-DOVI/ATSC | 6035,6250 | RCU spans callback; no mutation mutex |
| Multi init/reset, STB registration | 14938 / 14945 | No lifecycle mutex; publication at 14941 precedes reset |
| Multi init/reset, HW5 registration | 15082,15084 / 15083,15085 | HW5 alternative |
| Multi release, multi unregister | 15247 | Mutex plus RCU drain; unlock before tail |
| Multi release, HW5 unregister | 15257,15262 | Separate branch |
| Multi release, platform remove | 18263,18265 | Raw snapshots plus grace period; no lifecycle mutex |
| Multi release, HW5 platform remove | 18289,18295 | HW5 alternative |
| Multi control, metadata policy reset | 10712 | `amdv_parse_metadata_v2_stb`; LL-policy change |
| Multi control, `amdv_control_path` | 11038,11111,11129,11142,11155,11225 | Reset, normal, retry; shared settings |
| Multi control, video-off resets | 13470,13485,13526 | `amdolby_vision_process_v2_stb`; first two multi-core1-only |

H:1088–1138 declares callback table. Capability tests, pointer storage and
commented-out calls are not extra sites: S:2219–2221 and 10203–10209 are comments.
`amdv_control_path` itself has five callers, all inside
`amdolby_vision_process_v2_stb`: S:13185,13290,13384,13491,13527. It is not
`EXPORT_SYMBOL`'d in S. Public host ingress includes `dv_inst_map/unmap`,
`parse_sei_and_meta_ext`, `amdv_parse_metadata`, `amdv_update_metadata`,
`amdolby_vision_process`, registration/unregister and debug entry.

This is a bounded source-callgraph closure, not a whole-tree absence assertion
about arbitrary modules invoking exported APIs. Additional external consumers
must supply their own admission/serialization contract before integration.

## Scheduler and admission matrix

### Selected video lane

```text
V:vsync_isr → vsync_isr_in → F:post_vsync_process
  → selected toggle/drop functions → V:dv_toggle_frame / dolby_vision_drop_frame
    → S:amdv_update_metadata / amdv_parse_metadata
      → v2_stb → parse_sei_and_meta → parse_sei_and_meta_ext → multi_mp_process
      → multi_control_path (metadata LL-policy reset)
  → F:vdx_render_frame → primary_render_frame → amdolby_vision_proc
    → S:amdolby_vision_process → amdolby_vision_process_v2_stb
      → amdv_control_path → normal/reset/retry multi_control_path
      → video-off multi_control_path

VC:video_composer_thread → video_composer_task → LL:proc_lowlatency_frame
  → lowlatency_vsync → F:vdx_render_frame → same primary-render/control route
```

| Route | Admission / concrete evidence | Bound |
| --- | --- | --- |
| Main VSYNC | V:5359–5376 atomic increment admits only count one; competing entrant backs out. V:5339 → F:5166,5233–5250,5475–5479 | Ordinary non-FIQ IRQ route; guard serializes lane, not lifecycle |
| G12 primary render | F:1990–2001 → 1791–1797 or 1898–1903 → 795–798; S:13924–13939 checks installed and selects multi-STB | Same lane includes parser-policy reset, normal control, retries and video-off reset |
| Toggle/drop | F:2817,3261,3357; V:3005,3027,3051,3158,4018,4021,4141; S:11762,8084,8227,9716,9862,6332–6338,6378 | OLD_DV_FLOW F:634/644 is conditional, not silently active |
| Low-latency task | VC:4089–4091,4114–4161,4236 creates/runs kthread; LL:1827–1879 takes same atomic guard, calls renderer at 1641–1642 | Task context can be preempted. Guard and `video_inirq_flag` do not disable preemption or pin B |
| Low-latency conditions | VC:68–70 exposes `use_low_latency` (default zero), or decoded GAME_MODE frame; dev index0. LL:1802–1859 checks VPP, receiver count, vinfo, timing; VH:14358–14359 makes `legacy_vpp=false` from G12A onward | Source-admitted optional mode, not claim selected movie used it. Seed enables composer R5:6718 |
| Pre/extra-VPP/FIQ | V:14051–14100 G12 data has no extra VPP; 15087–15093,15683–15685 select no pre-VSYNC support; 5444–5447 gates IRQ. V:151–153,5343–5350 defines alternative FIQ wrapper | FIQ has no ordinary atomic guard here; seed contains no FIQ-enable definition. Generated compile selection remains identity gate |

### Advance parsing, mapping and process context

**The decoder-ready helper is not parser admission:** VD:8046–8053 only changes
secure-frame flag. Advance parsing instead has a recovered V4L route:

```text
VL:vidioc_dqbuf (per-device mutex_input)
  → v4lvideo_import_sei_data
    → V:update_vframe_src_fmt
      → S:parse_sei_and_meta_ext → multi_mp_process (RCU)
```

VL:2332–2359 requires registered receiver, queued buffer and available frame.
VL:2472–2482 installs metadata/composer buffers and `dev->dv_inst`, then imports.
Allocations are VL:1536–1546; `alloc_sei` defaults one at VL:63. Import gets/copies
auxiliary data at VL:1598–1690; nonempty paths call source-format helper at
1626/1658. V:149 defines **`PARSE_MD_IN_ADVANCE 1`**; V:5790–5808 checks Dolby
format and both output buffers before dispatch. S:6328–6343 checks installed,
then selects parser. DQBUF dispatch is VL:2581,2592; it does not take video lane
lock. One device's input mutex does not serialize a different V4L device.

A ready pre-parsed frame need not be parsed again at display. This chain does
**not** prove overlapping processing of the same frame/context; it establishes
an independent process-context parser route. Two active instances or map/reset
against another instance need shared-global exclusion regardless of that reuse.

| Lifecycle ingress | Exact caller / execution context |
| --- | --- |
| Main receiver map/unmap | V:1498–1502 / 1440–1444; enabled + tunnel predicates. `is_amdv_enable` S:14066–14069 tests enable only, not installed |
| PIP map/unmap | F:6095–6100 / 6079–6083; same selected predicate class |
| Tunnel admission | F:2377–2400 walks provider chain and recognizes `decoder`, `vdec.h265`, `dvbldec` etc. VD:3917–3922 registers non-single enabled VFM provider; compatible mapping/receiver must exist |
| V4L allocation/release ioctls | VL:3568,3578 → 730–780; force release 781–794. Devlist spinlock is dropped **before** map/unmap; no installed gate. Seed V4L enabled R5:6712 |
| Videoqueue | VQ:1166–1178 maps/unmaps on REG/UNREG/LIGHT_UNREG; REG is after queue setup. **Seed disabled**, R5:6736; do not use as sole selected-seed witness |
| Force-unmap debug | S:16108–16110; exported wrapper 16226–16230; sysfs attribute 17824 |
| VFM notification | VP:301–310 releases table mutex before synchronous REG event; 340–359 does so for UNREG. VR:94–128 directly calls callback; no deferred worker or video lane lock |

Provider unregistration has real exclusion: V:1048–1058 increments unregister
flag, waits for video IRQ activity (and pre-VSYNC if enabled), then takes video
lock. V:1266 drops flag **before** receiver's subsequent unmap. F's PIP equivalent
has the same phase separation. These waits protect their stated video phases;
they do not wrap arbitrary `dv_inst_map`, V4L DQBUF, selected-module exit or
control-provider code lifetime. Registration's light-unregister wait similarly
ends before map. A new video reader may start after that wait.

## Publication, mutation and ownership

### First registration versus hypothetical repeat

S:14772 rejects missing probe; 14776 clears multi mode. Selected branch checks
four parser slots (14908–14914), publishes table (14916), allocates output
(14925), publishes each parser (14941–14943), resets it (14945), opens multi mode
(14966), then installed (15174). NULL init and reset failure are not propagated
as complete registration failure. Publication alone is not readiness.

**W1, rejected simplistic witness:** in an initially stopped, sequentially
consistent history, ordinary map sees multi mode false, parser wrapper and
control see installed false until setup ends. Thus publication-before-reset does
not by itself admit `publish → process → reset`. Flags are plain accesses, not
a complete cross-CPU release/acquire publication proof. Reload after incomplete
teardown is not a clean-first-init premise.

**W8, conditional API defect:** with STB occupied/TV empty, repeat clears mode
before rejection and evaluates `tv_hw5_control_path` at +0x60 before HW5 identity
(S:14888,14975). B's table is only 96 bytes; this reads beyond its extent. Both
occupied still reaches `module_installed=true` at15174. Selected B init calls
registration **once**, `.init.text+0xf0`; ordinary duplicate same-name module load
is not a second live registration (KM:3978–4004 rejects occupied LIVE name). No other duplicate caller was established.
Keep this as source-constructible API hazard, not selected-run schedule.

### Reader lifetime is not shared-state exclusion

**W2:** map replacement/unmap/force-unmap use `dv_inst_lock`, unpublish, grace
period and release; multi-process holds RCU at S:6026–6044 and6242–6258. With a
stable table/provider and participating writers, an old-pointer reader finishes
before that pointer is released. Two readers may still run simultaneously.

**W3:** map resets an unpublished new B context, but A may process after any
old-B grace period. Neither A's RCU nor B's lifecycle mutex excludes the other.
V4L allocation ioctl or synchronous receiver REG supplies process-context map
admission; a separate live instance supplies parser admission. Two DQBUF devices
also have independent mutexes. These are bounded source-admitted overlaps if
both streams/gates are active, not evidence they occur in selected playback.

BD `.text+0x28a8c–0x28aa4` contains plain increment of `frame_nr` (`.bss+0x337a4`);
reset clears same global at `0x28ca0–0x28ca4`. Control clears shared `src_param`
640 bytes, `src_comp_metadata` 3600, `dm_metadata_buf` 8192 and `cli_param` 7468 at
`0x3bbc/0x3bd0/0x3be4/0x3bf8`. Context-local allocation is not module-global
reentrancy. Full reset/output history and corruption consequences remain
`c54.10`/`c54.18`; no instruction-level race was executed.

## Unload and device-removal admission

### Ordinary selected-module unload is not whole-consumer shutdown

KM:934–991 checks privilege, LIVE state, dependencies and removable references;
902–914 marks GOING, then exit runs outside `module_mutex`. Import resolution
KM:1489 uses `ref_module(importer,exporter)`; 835–851 pins exporter, and built-in
exporter adds no reference. B imports host functions: that does **not** make host's
stored callback table pin B. No reverse `try_module_get/module_put` protocol
appears in S lifecycle. B `.exit.text+0x18` calls unregister only.

S unregister closes installed at15184, frees other selected/alternative state
15187–15226, then takes instance mutex, unpublishes, waits and releases parsers
15232–15249. It **unlocks** at15250, frees output15252 and clears tables15267–15268.
It does not clear multi mode, take `video_proc_lock`, stop composer thread, or
close mapping ingress. The video/V4L/composer consumers import host APIs, not
B's callback slots; those imports do not supply a hidden reverse module pin.

**W4, late map:** after unregister unlocks, a V4L allocation ioctl or eligible
receiver REG maps a free instance while table is still present. Init/reset/new
publication finish before unregister clears table. New parser then survives the
completed drain; further lifetime assumptions have failed. An alternative is
clearing the table while map is already inside callback setup. Preconditions:
successful multi registration, available V4L device/instance or valid receiver
route, enabled required compile/runtime gates, concurrent ordinary module exit.
No duplicate module load, forced unload or malformed input is needed. Kernel
module admission above imposes no stop handshake with these consumers. This is
a source-admitted counterexample to teardown completeness, not observed leak/UAF.

### Control drain: task and hard-IRQ cases differ

**W5, task-context counterexample:** optional composer low-latency path admits
control through S:13925 and10896. Pause that task after its last gate but before
a later table dispatch; ordinary unregister may close admission, finish parser
grace period, free output and clear tables. Resume task: its earlier admission
is not retracted. `video_proc_lock` still belongs to task but unregister never
consults it. Seed has PREEMPT/PREEMPT_RCU (R5:107–109,133–134), composer enabled;
`use_low_latency` or GAME_MODE and successful LL timing/display gates are explicit
preconditions. No assertion this optional mode was active for reference movie.

The task can instead be inside B when preempted: raw callback/code ownership must
last through its return. Exact symptom depends on interruption point; do not
conflate NULL table access, output-buffer lifetime and freed callback code into
one claimed observed crash. Exported APIs used by additional process-context
consumers require the same lifetime contract.

**W6, narrow proof/counterexample rejection:** ordinary hard-IRQ calls are
implicitly RCU-protected. K [rcupdate.h](https://raw.githubusercontent.com/CoreELEC/linux-amlogic/968a93c28223f72ff94e706eabb0277292bac878/include/linux/rcupdate.h):701–724
explicitly includes preemption/interrupt-disabled regions in post-v5.0 grace
periods. With closed new admission and stable writer ownership, a preexisting
hard-IRQ control call ends before the later output free/table clear. Model must
include that edge. This does not protect frees *before* grace period, establish
visibility of plain admission flags, stop new maps, or cover preemptible
low-latency tasks. RCU is neither a universal failure nor a universal drain.

### Device unbind and host aggregate exit

KB:184–200 exposes authorized unbind;638–645 creates attributes unless suppressed.
S:18355–18364 leaves suppression unset and18448–18455 uses ordinary registration.
KD:1292–1301/1333–1335 takes device/optional-parent locks, then1223–1266 invokes bus
remove; KP:1405–1419 calls driver's remove only if non-NULL. Those locks do not
cover B's unrelated module exit or `dv_inst_lock`.

**Critical seed exclusion:** KI:365–369 defines `__exit_p(x)` as x only under
`MODULE`, otherwise NULL—not under `CONFIG_MODULE_UNLOAD`. S:18363 uses it.
R5:6462 selects `CONFIG_AMLOGIC_MEDIA_MODULE=y`, Dolby y at6764. MF:2–4 plus
Dolby Makefile:6–12 builds aggregate `aml_media` into kernel. Therefore seed
unbind can detach binding **without calling Dolby remove**. It is not a safe
cleanup proof; it excludes the following duplicate-remove witness for that seed.

**W7, modular-host alternative:** if effective host is instead modular, device
unbind can snapshot parser p at S:18251–18253, pause before NULL publication;
selected-module unregister can independently snapshot p under instance mutex.
Both unpublish, complete grace periods and call release with separate snapshots
of the same p. Remove has no matching mutex. Keep B exit in flight until both
calls return: no post-unload execution is needed for duplicate release invocation.
Two ordinary unbinds alone do not establish it; device lock/binding clearance
excludes that simpler witness. RCU drains readers, not these competing writers.

Remove also frees buffers before its parser grace period (S:18216–18244), and
never locally closes installed/multi/probe-ready flags. Host Dolby exit
S:18459–18465 frees its IRQ, unregisters client and platform driver. But
MM:126–134 exits only videotunnel/vdetect/msync, omitting Dolby teardown.
C `media_main.h:351–358` supplies real init declaration when enabled, stub otherwise;
MM:86 calls it. Aggregate exit omission is real source, but **aggregate unload
requires modular host**; it cannot be invoked as seed-built-in unload. Actual
linked ownership, binding and effective config remain `c54.17` identity work.

## Smallest safe contract, not implementation

One lifecycle owner/transaction must cover register, map, unmap, unregister and
applicable device removal. Per-instance locks alone cannot cover shared module
state. Required properties:

1. Validate callback extent and supported variant before extension access;
   reject occupied/invalid state without mode mutation.
2. Allocate/init/reset privately; check failure, rollback acquired ownership,
   publish complete state with reader-matched ordering, then open admission.
3. Serialize same-context mutations and shared parser/control state across all
   admitted execution domains. Preserve non-sleeping IRQ requirements; do not
   insert a sleeping mutex into VSYNC as a speculative fix.
4. Close **map and callback** admission under same lifecycle ownership; exclude
   competing teardown writers and prevent publication after drain.
5. Drain explicit parser readers, task/IRQ control users and callback-code users
   before releasing their state, clearing tables or allowing B removal. Keep
   ownership/code references until final callback return. A boolean is not drain.
6. Release each owned context once, then dependent output/settings storage. Route
   supported unbind and aggregate exit through same transaction, or explicitly
   disallow unsupported unbind. Do not rely on `__exit_p` to implement teardown.

**W9, separate frame barrier:** callback return/parser grace period is not final
BL/EL surface read, RDMA latch, HDMI packet retirement or resource power-off.
Join [decode ownership](mainline-decode-provider-resolution.md) and
[display retirement](mainline-display-provider-resolution.md): bind parser input,
control output, paired surfaces and display settings to same generation; close
admission and invalidate stale generations on seek/reset/stop; settle callbacks
and pending work; obtain physical consumer retirement before returning backing
storage. c54.13 owns paired generation/producer lifetime; c54.14/.15 own display
transaction/physical drain; c54.16 owns HDMI transitions. Software frame return,
`rendered`, `rdma_done` and timeout are not substitutes for those proofs.

## Synthetic checks and residual gates

[`tests/test_parser_control_order.py`](../tests/test_parser_control_order.py)
enumerates all topological orders for each finite scenario (at most seven distinct
atomic events), with explicit program-order and assumed exclusion edges. Thirteen
checks cover W1–W9, duplicate/unknown event rejection, empty/cyclic graphs and
known six-order two-lane enumeration. Paired controls show old-reader release
ordering, absence of reader mutual exclusion, task versus IRQ drain, late remap,
writer serialization and independent physical retirement. W7/W8 configuration
and extent checks are tiny abstract regressions, not C execution.

SC interleavings do not model C compiler reordering, Linux memory-model semantics,
weak visibility, real RCU implementation, scheduling fairness, allocation failure,
metadata algorithms, MMIO/DMA or hardware. Source gates and each oracle edge must
be justified independently. Finding a modeled history cannot prove runtime
frequency; excluding one cannot prove complete implementation safety.

O retains `check_evidence.py`, `evidence-checks.json`, `callback-sites.json`,
source/disassembly checks, red/green model output, `verification.md`, final test
and diff results, peer leads and independent review. Enumerator test failed with
`0 != 6` before implementation, then passed. Fresh checks pass: 34 offline tests
(21 existing + 13 new), 32 source-response hashes, 25 C/M Git blobs, ten reused
source-response hashes plus recorded derived-seed hash, 46 structural callback
sites, 41,995 module instruction words, local links, shell/TOML and diff checks.
Independent review found no important issues; ordinary IRQ helper name was
corrected and rechecked. No Nix/uv build/install was run under this source-only
authorization; these checks establish bounded research regression, not release
readiness.

| Remaining gate | Owner / evidence needed |
| --- | --- |
| Installed applicability | `c54.17`: generated config, FIQ/global defines, linked module ownership/dependencies, loaded B/host and device binding; seed is not attestation |
| Reset/framing and exact mutation consequences | `c54.10`: caller histories, buffers, EOS and parser failure closure; global overlap is not an algorithm-correctness result |
| Control producer/serializer and settings generation | `c54.18`, joined to `c54.13/.14`: input invariants, errors, full global-state use and generation ownership |
| Physical frame/packet/resource retirement | `c54.13`–`c54.16`: hardware/source-backed completion contract, separately gated runtime evidence |
| Any future host implementation | `c54.5`: enforce all six lifecycle properties plus [compiler/ABI gates](enforcing-module-host-abi.md); audit additional external API consumers rather than assume selected-lane closure is universal |

No unsupported same-context overlap, repeated registration, seed modular unload,
whole-repository absence, installed exploitability or safe ordinary playback is
claimed. Source-level counterexamples resolve why a flag-plus-parser-RCU teardown
is insufficient; they do not authorize changing or exercising vendor stack.
