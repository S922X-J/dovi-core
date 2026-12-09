# What ENTER-VSYNC → AFTER-RDMA contains

**Source-only finding:** the [combined capture](combined-playback-encline-observation.md)
measured a broad video-processing interval, not an isolated RDMA operation. Its
2.843479ms median cannot be assigned to Dolby processing, table submission or any
one stage from the retained samples.

This map uses eight previously acquired CoreELEC `common_drivers` texts at
`4dbe1c27ae176fde4c1cbef7506618fd7f62b976`. They are candidate source, **not linked-live
code or executed-branch attestation**. That source-only checkpoint performed no
device action, download, collector change or debug setting. h6q/t07 remain consumed;
no replay. A later [metadata followup](timing-mask-observation.md) observed mask0
after resolving an authentication refusal; it made no debug-setting change.

## Ordered region, conditional stages

References below use these source keys: **F**=`video_sink/video_func.c`,
**V**=`video_sink/video.c`, **A**=`enhancement/amdolby_vision/amdv.c`,
**R**=`common/rdma/rdma.c`, **M**=`common/rdma/rdma_mgr.c`, all under `drivers/media/`.

| Position | Candidate work | Source |
|---|---|---|
| Before ENTER | `set_cur_line_info(0)` records wall time and encoder start line/number; another encoder-line read precedes the marker. The interval omits this setup and earlier interrupt entry work. | F2513–2525,5186–5189; V5325–5340 |
| Early work | Blend/AFBC checks, path selection, RDMA pre-configuration, optional Dolby backlight/provider handling, per-layer and fake-path early callbacks. | F5191–5244,4332–4389 |
| Frame selection | Per-layer/fake-path toggle callbacks. `video_toggle_frame` dispatches AMVIDEO, PIP or render receivers; AMVIDEO can fetch/drop multiple frames and perform Dolby metadata work. | F5245–5268,5336–5354,5429–5461,3332–3374; V3731–4164 |
| Swap and render | Frame swaps, property/filter/scaler/MIF/blend work and conditional Dolby processing. Both the unchanged-setting and changed-setting primary-render branches can call `amdolby_vision_proc`. | F5345–5354,5441–5461,5475–5488,1779–1797,1800–1903 |
| Remaining pre-submit work | Optional deinterlace processing, alpha/blend update, late callbacks, per-layer miscellaneous late work and CRC-check call. | F5516–5581,4391–4416 |
| RDMA and AFTER | `vsync_rdma_process()` calls the configuration wrapper, then `set_vd_pi_input_size()` runs; encoder line is read before AFTER-RDMA. | F808–817,4417–4421 |
| After AFTER | `trace_performance`, notifier/property updates and other late work still run. AFTER is not interrupt exit. | F4423–4488,5581–5593 |

Compile-time options, selected callback tables, first-IRQ shortcut and early exits
alter this flow. `first_irq` can jump directly to late processing; early failures
can jump past frame/render work. An ENTER/AFTER pair therefore does not establish
that every listed stage ran or succeeded. Perf timestamp differences include
instrumentation; they are not an exclusive CPU-time profile.

## Two places for Dolby work—not one

On the AMVIDEO new-frame branch, `dv_toggle_frame` calls `amdv_update_metadata`,
which conditionally calls `amdv_parse_metadata` (V2992–3032; A11742–11781).
The selected parser depends on `multi_dv_mode` and TV/HW5 branches (A11263–11322).

- The v1 STB path contains `p_funcs_stb->control_path` calls inside metadata
  processing (A9148–9207).
- The multi-DV STB parser can instead set `update_control_path_flag`; subsequent
  v2 processing calls `amdv_control_path` when that flag is set
  (A11298–11308,13182–13187,13917–13948).
- Later render work calls `amdolby_vision_proc`, dispatches the selected process
  function and, outside HW5, calls `amdv_update_setting` (F606–804).

`support_multi_core1()` and `multi_dv_mode` are different selectors. The former
requires TM2-STB/T7-STB/S5 in this candidate source (A14096–14104); its false result
would **not** establish that the legacy parser/control path was selected.
Captured `dv_video_on=1` does not identify either selector or a specific vendor
callback. The report therefore does not attribute the observed gap to `dovi.ko`.

## RDMA return is not completion

`vsync_rdma_config()` can configure the selected channel, a read channel and a
line-trigger channel; later assignments overwrite its `ret` (R434–451). The
caller only interprets return1 as a reason to mark layer properties changed
(F808–817). AFTER carries neither those return values nor a generation identity.

The manager's candidate `rdma_config` contains spinlocked table/mirror copies and
register/trigger programming, plus distinct empty/locked/debug branches
(M773–1088). Its successful programming return is not a newly completed table's
hardware acknowledgment. Locks, copies and delegated operations can cost time;
this inspection supplies neither per-call timing nor a hard execution bound.
Do not relabel the measured gap as DMA completion latency or an all-channel result.

## Why `video:timeinfo` is not a ready-made five-stage profiler

The existing event exports five **cumulative** microsecond offsets from a common
`do_gettimeofday` start, not five independent durations. `set_cur_line_info`
initializes all four intermediate endpoints to that start (F2513–2525,2545–2598).
Their later writes require `performance_debug & DEBUG_FLAG_VSYNC_PROCESS_TIME`,
whose bit is `0x1` (`video_priv.h:72–75`). A later metadata pass observed mask0;
this does not establish its value during the earlier capture.

| Field | Conditional endpoint |
|---|---|
| `time1` | In `amvideo_early_proc`, after optional frame-lock processing, before later early work. F2861–2875. |
| `time2` | In the normal AMVIDEO toggle loop, after VECM update and before frame get. V3932–3946. |
| `time3` | After `vsync_toggle_frame` and the dummy-frame check, before the shown Dolby toggle block. V4005–4013. |
| `time4` | After that Dolby toggle block and hold-video handling. V4013–4030. |
| `time5` | A fresh wall-time read inside `trace_performance`, after AFTER-RDMA. F2570–2598,4421–4423. |

Consequences:

- With bit0 clear, these candidate intermediate endpoints retain their initialized
  values: zero offsets are not evidence of zero work. Enabling the trace event
  alone does not turn on the writes.
- Endpoint writes are branch-specific. The slow-sync alternative can call Dolby
  processing without these writes (V4083–4152); early exits can leave fields unset.
- The normal loop can consume another frame. A later partial iteration can update
  `end2` but exit before `end3/end4`; offsets can then refer to different iterations
  (V3844,3943–3950,4050–4079). Blind adjacent subtraction is unsafe.
- Even a valid `time4-time3` is the shown toggle/metadata region, **not necessarily
  the whole vendor control path**: multi-DV processing can defer it until render.
- `time5` has a different start/end envelope from the encline timestamps. Its wall
  clock is not perf `local_clock` or the collector's monotonic clock. The exported
  `duration` also truncates the nominal frame period to whole milliseconds before
  converting to microseconds (F2583–2598).
- Setting bit0 also enables per-vsync `pr_info` timing/line output (F2600–2605).
  Restoring a flag would not undo log writes or overwritten log contents. No
  configuration write or logging expansion is admitted by this analysis.

## Passive selector check

The retained interface bodies narrow the next step, but do not supply a live mode
answer:

| Candidate | What the source actually exposes | Disposition |
|---|---|---|
| Video `performance_debug` | A scalar decimal mask; show formats the global, while the separate store parses/assigns it. V10647–10666,13442–13445. | Useful read-only candidate for whether bit0 is already set. Later read-only followup observed mask0 at 2026-10-18T21:08:04Z; bit0 clear then, not retrospective capture-state evidence. |
| Dolby `enable_multi_core1` | This different boolean plus a `pr_dv_dbg` call. The multi-control registration branch can force it false on unsupported CPUs and still set `multi_dv_mode=true`. A14888–14966,17261–17267. | Cannot identify legacy versus multi-DV dispatch. Not selected for passive collection. |
| Dolby `support_info` | Common capability bits for efuse, loaded/updated module and TV mode, plus a debug-log call in show. A15132–15136,17169–17176. | Not a parser-version/multi-DV selector; existing exclusion retained. |
| Dolby `debug` | Static usage text, not current dispatch state. Its store executes commands. A15883–15929. | No diagnostic read needed; never send the usage commands. |
| Dolby `ko_info` / `dv_inst_status` | Version text / instance-core status. Non-HW5 status layout does not distinguish the two modes. A15873–15881,17460–17527. | Not a typed dispatch witness. Version-text lifetime/length and broader status-reader admission are not established here. |
| `is_multi_dv_mode()` | Exported kernel getter returning the boolean. A14084–14088. | No direct userspace attribute binding found in the inspected `amdv.c`; not permission to inspect kernel memory or invoke a kernel getter. |

Registration explicitly clears `multi_dv_mode` before selecting a callback family
and sets it in the multi-control branch (A14776,14888–14966). A module filename,
version label, single-core setting or active-video flag cannot replace that missing
runtime selector. This negative interface finding is scoped to the retained file,
not an assertion that every possible interface has been exhausted.

## Evidence and next work

Private evidence: `artifacts/dovi-ko-reverse-eng-c54.19.2/oracle/interval-analysis/`.
`source-reuse.json` binds eight files to original acquisition hashes/URLs;
`source-excerpts.txt` retains numbered witnesses. The prior combined snapshot and
137-file manifest remain unchanged. No runtime source, tests, config or exports
changed for this documentation-only assessment.

Later [packaged-call inspection](entry-probe-attempt.md#approved-packaged-kernel-check)
found the RDMA wrapper bypassed by an inline copy. Separate08g and `kzc`
[config-entry observations](active-rdma-boundary-observation.md) then supplied
contained markers; the active trial placed most elapsed time before that entry.
Both experiments stopped on useful capture. Old grants, seals and metadata passes
remain consumed; these observations do not establish prior failure causes or
invocation completeness.

## Next marker candidate

A source-only followup selects **`amdolby_vision_process+0`**, not the static
same-file helper `amdolby_vision_proc` and not a return probe. F795–798 calls the
external dispatcher; A13917–13949 defines/exports it. Unchanged/changed primary
render paths and the separate multi-core path can reach the helper (F1791–1795,
1899–1903,5484–5488). The dispatcher can return early or select v1/v2/HW5 paths;
an entry alone does not identify a vendor callback or selector.

A future two-FD trial would replace the config marker and measure new paired
ENTER→PROCESS→AFTER regions. It would not combine unmatched runs into a synthetic
stage duration. Earlier metadata can execute the v1 control path; later v2-STB
processing can execute deferred control work (A13182–13187). Thus either region
can contain Dolby work, and neither is exclusive vendor CPU time.

This is a better source candidate than assuming a visible same-file wrapper is
called: caller/definition are in different retained C files and the captured
package configuration has LTO_NONE. **Compiled/live binding is not established.**
Existing selected-symbol evidence omits this target. Bounded inspection of its
packaged callers/entry and a new conditional stock-trial scope need explicit
authority before proceeding; current source review is not admission.

Existing `timeinfo` needs debug-gated writes and can mix iterations; `field_state`
delimits software state, not this processor boundary; `vframe` contains a pointer
and heterogeneous call sites. None is a reviewed equivalent of this split. No
logging expansion, pointer-event scope or return instrumentation is proposed.

Followup evidence: ignored `oracle/active-stage-assessment/`, ten reused
source/build/config pins and20 numbered ranges. Independent review
`5ffc0acf-fd42-4872-83d0-d5d1e8e061b5` supports the conditional design only.
No new binary inspection, collector change or device action occurred in that
assessment. Next: obtain one scoped conditional-trial decision, then finish
binding, tested integration, independent exact review and fresh exclusive timing.
No broad logs, unsafe RDMA counters or module-memory inspection follows.
D1–D3 remain NOT VERIFIED; B/parent stay open, integration NO-GO.
