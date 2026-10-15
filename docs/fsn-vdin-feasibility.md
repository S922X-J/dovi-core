# 4.9 VDIN: offline design possible, capture remains no-go

Bead: `dovi-ko-reverse-eng-fsn`. Investigation: 2026-10-15.
Predecessor: [09s source map](09s-ng-source-map.md). User has no capture gear.

## Decision and evidence boundary

**No-go for device capture or a VDIN enablement patch now.** Continue only with a
separately approved, bounded matching-text-source investigation. No hardware
experiment resolves the current gaps within this task's authority. Borrowed HDMI
remains a conditional alternative, not an available next step or purchase request.

This investigation finds a real hardware-stop implementation beyond the V4L2 TODO.
It does **not** establish that V4L2 close/STREAMOFF reaches that implementation,
that DMA has drained before memory release, or that any tap preserves composed
pre-DM samples. Enabling a DT node alone cannot qualify this route.

Coordinates below refer to unmodified, hash-verified local kernel source at
`0241805fd0dc6ef5d0ab17d5dcd58e1eb75a0d13` from 09s. `D`, `C`, `V`, `U`, `A`
mean respectively `vdin_drv.c`, `vdin_ctl.c`, `vdin_v4l2_if.c`, `viuin.c`, and
`amdolby_vision.c`. The first three are under `drivers/amlogic/media/vin/tvin/vdin/`,
U under `vin/tvin/viu/`, A under `enhancement/amdolby_vision/`, relative to
`drivers/amlogic/media/`. Exact full paths, hashes and acquisition records remain
in the private provenance chain. Recipe correspondence is not loaded-byte
attestation. Trusted-module behavior on supported valid inputs remains a bounded
assumption, not a measured FEL contribution or compatibility guarantee.

## Tap location: selectors established, Dolby boundary unknown

- U:217–323 programs VIDEO, WB0/WB1 VD1/VD2/OSD/post-blend/VPP selectors on
  G12A-or-later branches. These are source-level selector names, not a hardware
  block diagram proving order relative to composer, core1 DM, core3, range or CSC.
- D:3288–3332's private V4L2-start control chooses WB0_VD1 for video-only;
  otherwise VPP only on SM1-or-later, and VIU1 on the earlier branch. Do not
  advertise its VPP branch as an established G12B/AM6B+ path. CPU ordering/header
  definitions and actual selected runtime path still need binding.
- A:2418–2536 shows core1 receives both DM and composer settings, gates composer
  on BL/EL/mask, and selects VD2-to-core1 versus VD2-to-VPP on its G12 branch.
  This does not connect WB0_VD1 to a particular side of that processing. There is
  no demonstrated separately readable composer-before-DM buffer in these sources.
- U:421–435 assigns YUV444 for VIDEO/post-blend and current-vout color format
  for VIU/VPP cases. A format label does not prove unmodified component values.
  U:296–299's “all 12bit” comment concerns horizontal blanking field width;
  it is **not** evidence of 12-bit pixels.

**Result:** candidate selectors exist. Exact post-composer/pre-DM tap remains
unknown. A post-DM/output-mapped differential could be useful later, but cannot
validate raw reconstruction. TV-visible differences can screen influence only;
they cannot supply a pixel oracle.

## Minimum prerequisites, not authorized changes

| Boundary | Source-backed requirement or precise gap |
| --- | --- |
| Build | Pinned ng config disables `AMLOGIC_MEDIA_VIN` (09s). Local `tvin/Kconfig:7–24` makes `AMLOGIC_MEDIA_TVIN` depend on VIN and includes separate VDIN/VIU Kconfigs. Those child Kconfigs/Makefiles are not locally acquired at this pin; exact dependency closure and link mode are unresolved, not an approved config fragment |
| Device tree | Prior inventory reports VDIN0/1 disabled and no VDIN class/device. D:4080–4282 requires `vdin_id`, IRQ resource, matching platform data and usable reserved/CMA memory; reads `rdma-irq`, `tv_bit_mode`, buffer-count/manual-canvas options. Defaults are not qualification. Matching board DTS/include closure must be inspected before proposing values |
| Shared instances | `start_tvin_service` requires both selected device and VDIN0 (D:982–994); V4L2 ISR reads VDIN0 protection state (D:2345–2400). Enabling only VDIN1 is not established sufficient |
| Userspace interface | V:313–356 admits DMABUF and sets 8-bit source depth. V:100–162 passes vframes through UVM, not an ordinary proven CPU image copy. Exact UVM exporter, allocator and vb2 contracts are missing locally |
| Ownership | Need one controller for service lifetime and queue lifetime, exclusion against other consumers, explicit frame retention, consumer completion/cache visibility, and balanced references before release. No such end-to-end contract has been established |
| Restore | U:333–355 clears shared mux/writeback registers on last close rather than restoring a captured register image. Any future experiment must account for existing users and restore verified prior state; no register commands proposed |

No kernel/config/DT edits, builds, installs, deployment, module action or device
access are authorized by these prerequisites.

## Full-path stop trace and remaining proof obligations

| Entry/path | Observed local behavior | Consequence |
| --- | --- | --- |
| Video `STREAMON` | V:571–597 calls vb2; hardware-start calls are commented out; wrapper returns zero rather than vb2 result. Start callback V:954–981 checks list and resets counter | Queue start does not establish hardware-service ownership; success reporting needs audit |
| Video `STREAMOFF` / close | V:600–613 calls vb2 and returns zero; V:770–787 releases through `vb2_fop_release`. Registered stop callback V:988–1000 has DMA TODO, clears streaming, returns listed buffers ERROR through V:834–850 | No direct service-stop call in these wrappers/callbacks. Exact vb2 implementation still missing; buffer error return is not DMA quiescence |
| Separate private stop control | D:3335 onward invokes `stop_tvin_service`, then handles manual DMABUF cleanup | This is a different control surface, not automatic evidence that video close stops service. Calling both from userspace is not yet a safe protocol |
| `stop_tvin_service` | D:1193–1248 locks `fe_lock`; histogram+screencap coexistence case clears screencap and returns without full stop. Otherwise requires STARTED, calls `vdin_stop_dec`, frontend close, flag cleanup and conditional `free_irq` | Stop semantics depend on shared ownership/state; cannot treat every successful stop as exclusive shutdown |
| `vdin_stop_dec` | D:864–978 can return early for absent frontend or unallocated CMA. Disables main and conditional auxiliary IRQs; optional AFBC write-done polling; frontend stop; hardware disable; canvas reset/provider unregister; CMA release, power-down, RDMA clear | Real shutdown code exists. AFBC timeout logs then continues; it is not fail-closed. CMA release precedes `rdma_clear` in this function; callee guarantees are missing. IRQ disable alone does not prove bus writes drained |
| Hardware disable | C:3253–3291 disables input, selects null, programs line-delay control, writes WR_CTRL/default canvas, gates clocks | Register sequence is concrete. C:2911–2921 only programs line-delay bits, not a polling wait. Bus-idle/posted-write completion and reset guarantees require register semantics and helper audit; no proven drain acknowledgment here |
| Character close / stop ioctl | D:2715–2768 calls stop conditionally, frontend close and IRQ free. D:2942–2945 and 3002–3005 also call stop | These paths exist independently of video-node release; flags and callers must be reconciled before choosing one |
| Teardown | D:4450–4475 remove uses non-sync delayed-work cancellation and frees pool/device; D:4480–4520 suspend flags/gates clocks; D:4559 onward shutdown conditionally calls stop | Removal/suspend/reboot cannot be advertised as verified capture cancellation. Complete callback/notifier/RDMA lifetime proof remains open |

Timer cleanup does exist in frontend close (`del_timer_sync`, D:286–304), but that
is not a blanket workqueue barrier. DV/vlock work is scheduled in normal ISR paths
(D:1925,1982,2227); separate V4L2 ISR is D:2345–2577. Determine which callbacks are
reachable in the chosen mode rather than claiming every normal-mode work item
runs during loopback. RDMA callbacks/clearing and provider unregister need their
own implementation evidence.

### Buffer ownership and pairing

D:1686–1748 hands a pool vframe to V4L2 and recycles on handoff failure.
V:100–162 checks streaming before taking queue lock, removes a queued buffer,
attaches its vframe through `dmabuf_set_vframe`, then completes outside that lock.
Stop drains the list under that lock, but no visible IRQ synchronization connects
that queue callback to service stop. An already-removed in-flight completion is
not proven covered by list draining. This is an audit obligation, not a reproduced
race on this installation.

V:432–570 obtains DMABUF references in QBUF/DQBUF/EXPBUF; QBUF returns a prior UVM
vframe to the pool. No `dma_buf_put` or fence operation appears in this file.
The exporter/vb2/pool implementations are needed before concluding how references,
attachments, CPU visibility and outstanding consumer frames are discharged.
QBUF also accesses the indexed vb2 buffer before calling vb2 validation and uses
`dmabuf->priv` before its error test in one branch. Do not treat this interface as
a qualified trust boundary or propose arbitrary-buffer probing.

D:2345–2577 rotates current/last/next pool frames, can skip/recycle frames and uses
`jiffies_64` timestamps. Write-done checks in that ISR are conditional on VIU1 or
CAMERA, not all writeback selectors. V:1116 requests TIMESTAMP_COPY; it does not
create decoded BL/EL/RPU identity. Buffer index, dequeue order, display timing and
source PTS are not interchangeable. A future oracle needs source frame markers,
configuration epoch, capture sequence, drop/repeat accounting and measured mapping.

V's 8-bit setup, C:3979–4006's conditional detunnel-to-10-bit branch, and probe
`tv_bit_mode` parsing (D:4218–4243) do not establish 12-bit G12B output. Require
measured effective depth, packing/stride, crop/scale, chroma/range/transfer and
conversion characterization before numeric comparison. Quantization can hide FEL
influence; a null differential is not proof of absent contribution.

## Safe-stop design requirements (unimplemented)

1. **Own:** bind exact instance, port, format, stack and configuration epoch;
   reject concurrent/shared capture unless explicitly modeled. Retain hardware
   buffers independently of process/queue lifetime.
2. **Quiesce:** atomically stop new submissions/completions from escaping ownership;
   stop producer through the chosen hardware path. Account for shared-state early
   returns. Drain/disable IRQ and RDMA sources plus relevant work/timers without
   holding locks those callbacks need.
3. **Prove idle:** require documented write-idle completion or a qualified reset
   whose completion guarantees no later writes. A timer expiry, signal, FD close,
   queue ERROR or IRQ disable cannot substitute for this proof.
4. **Release:** only after hardware and callbacks are quiescent, settle consumer
   fences/CPU access, return every held frame exactly once, release attachments and
   memory, then restore shared state. Cover current/last/pending and dequeued frames,
   not just buffers still in the queue list.
5. **Fail closed:** on timeout or uncertain ownership, retain/quarantine buffers,
   mark device unusable for restart, and require a separately qualified recovery
   path. Do not free memory still reachable by DMA or assume reboot is sufficient.

Future validation must cover normal stop, startup failure, starvation, interrupted
wait/process exit, outstanding consumer frame, concurrent close, source/format
change, suspend/remove and timeout. Synthetic lifecycle tests would check software
ordering only; hardware drain and pixel precision require separate gates.

## Smallest next action without gear

**Request a bounded source-only gap-fill, not a capture trial.** At the same kernel
pin, first acquire the missing dependency/ownership implementations: VDIN/VIU
Kconfigs and Makefiles, `vdin_vf.c/.h`, `vdin_canvas.c/.h`,
`vdin_v4l2_dbg.c/.h`, UVM core/allocator and referenced headers, matching vb2
core/V4L2/allocator implementation, and RDMA clear/unregister/provider lifetime
implementations. Resolve board DTS/include closure and register/port definitions
from the saved tree. Start with one exact path/size/blob manifest; cap retrieval
before approval and stop rather than silently following an unbounded include tree.
Private `missing-source.json` identifies initial tree-backed paths; it is an
investigation queue, not acquisition authority or complete dependency closure.

First decision test: can those sources establish a single service/queue ownership
contract and an idle-before-release stop? If not, document a lifecycle redesign
before any enablement patch. Separately, seek authoritative G12B tap/register
semantics: no amount of queue cleanup proves pre-DM placement. Only after both
questions and precision goals are resolved should a separately scoped build/test
proposal be considered. No procurement or missing-source download occurred here;
09s's acquisition approval is not inherited.

## Verification and rights

Recovered only 09s/fsn Beads and their referenced artifacts; no prior transcript.
All records in 09s provenance matched SHA-256 before analysis, including sources
and fetch ledger. Private evidence: `artifacts/dovi-ko-reverse-eng-fsn/oracle/`.
Fresh local docs/citation/hash checks and scoped report review are retained there.
Existing synthetic CRC tests do not validate hardware or lifecycle semantics.
No new runtime tool, source redistribution, firmware/media acquisition, security
bypass, capture, SSH or device writes. Use only lawful unprotected test inputs in
any later approved experiment; never bypass HDCP or secure-memory restrictions.
