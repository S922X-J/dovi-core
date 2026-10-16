# Display latch, retirement and drain contract

Bead: `dovi-ko-reverse-eng-c54.15`. Checked: 2026-10-16 UTC.

## Result and scope

**Software return/cancel paths resolved to named ownership boundaries; physical
DB-LATCH, DB-RETIRE and DB-DRAIN remain unproved. Integration stays NO-GO.**
Neither rc1 nor the pinned target supplies an inspected, failure-aware,
generation-bound acknowledgment covering both surfaces, settings, register DMA,
composer/display reads and output transitions. This is not an observed use-after-free
or proof that hardware lacks suitable status. It is a missing safety contract.

Important distinctions recovered:

- Rc1 early video errors still reach late RDMA submission. Queue overflow executes
  pending writes directly; zero wrapper return is not atomic acceptance.
- Deferred frame return, `rendered`, pair-map removal and keeper delays are software
  disposition rules. Some paths discard return failures or ownership records.
- Target `hw_done` can precede IRQ register programming. Selected vblank wait warns
  on timeout and still reaches cleanup. Final reference release can reach actual
  DMA free or PRIME unmap/detach, without a new device-idle check there.
- Public Fuchsia code provides a related RDMA done/stamp protocol, not S922X-J Dolby
  latch/last-read proof. Its bounded stop wait also proceeds after exhaustion.

This refines [display/provider resolution](mainline-display-provider-resolution.md)
and [G12 transaction/resources](g12-display-transaction-resources.md). It receives
P3/P4 from [paired HEVC/surface route](paired-hevc-surface-route.md) and preserves
[parser/control lifetime](parser-control-lifetime.md) as a separate owner boundary.
No duplicate decoder, serializer or HDMI-format reconstruction is attempted.

Recovery used only `bd show dovi-ko-reverse-eng-c54.14`, `bd show
dovi-ko-reverse-eng-c54.15` and referenced artifacts, then related public source.
No other Bead query, prior transcript or unrelated history. [Intake authority](mainline-source-intake.md)
covers source retrieval and local authored-report commit. Changes reach this report
and README, firmware-source, intake and two predecessor pointers. No product
code/API, callers, tests, fixtures, config, exports or dependencies change.
Private assertions check evidence, not a new product implementation.

No binaries, builds/install, vendor execution, module loading, device access,
register writes, mounts, security changes, deployment or push. Pictures/VDIN deferred.
The experiment below is **unapproved and not executable with current evidence**.

[Static protocol recovery](display-static-protocol.md), `c54.19.1` (A), now adds
source-bound executable stop/rearm witnesses, lower accessor and OSD backup closure,
CRC read side effects, retained binary-reference limits and per-domain observation
requirements. A does not close parent `c54.19` D1–D3; B stock-runtime experiments
and C intervention assessment remain separately gated, with no device action here.

## Frozen identities and evidence coordinates

- **T:** Linux v7.2.11, gregkh/linux `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`.
- **CE:** CoreELEC rc1 `75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af`.
- **C:** common_drivers `4dbe1c27ae176fde4c1cbef7506618fd7f62b976`.
- Selection remains AM6/S922X-J, ARM64 defconfig, Profile 7 FEL,
  3840×2160 at 24000/1001 fps, standard TV-led. Reported kernel 5.15.196 and module
  SHA-256 `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`
  remain unattested loaded/runtime identities; effective DT/config/board revision
  and stream/sink identity remain `c54.17` obligations.
- **F:** comparison only, Fuchsia `c96fd3b9e0e36910d311e8cb2f244770ae0bbada`.
  This is not a substitute target, firmware, board or approved implementation.

Private root **O**: `artifacts/dovi-ko-reverse-eng-c54.15/oracle/`.
`source-aliases.json` maps citations to retained files; `reused-sources.json` embeds
original retrieval records. `acquisitions.json` records new text URLs/final URLs,
UTC intervals, commands/status, bytes and SHA-256; F Gitiles base64 responses and
exact decoded-source transformations are both retained. No archives or binaries.
C sources join the retained complete C tree. Hashes establish retained integrity,
not signatures, runtime identity or semantic correctness.

| Alias | Source path (siblings retain preceding directory) |
| --- | --- |
| A / W / V | C `drivers/media/enhancement/amdolby_vision/{amdv.c,amdv_hw.c}`; C `drivers/media/video_sink/video.c` |
| VF / VH / KP / GR | C `drivers/media/video_sink/{video_func.c,video_hw.c,video_keeper.c,video_receiver.c}` |
| R / RM / KM | C `drivers/media/common/rdma/{rdma.c,rdma_mgr.c}`; C `drivers/media/common/codec_mm/codec_mm_keeper.c` |
| FP / FR / FM | C `drivers/media/common/vfm/{vframe_provider.c,vframe_receiver.c,vfm.c}` |
| H / HH / HS | C `drivers/media/vout/hdmitx20/hdmi_tx_main.c`, `hw/hdmi_tx_hw.c`; C `drivers/media/vout/hdmitx_common/hdmitx_mode_set.c` |
| MD / MC / MO / MP / MR / AF / TR | T `drivers/gpu/drm/meson/{meson_drv.c,meson_crtc.c,meson_overlay.c,meson_plane.c,meson_rdma.c,meson_osd_afbcd.c,meson_registers.h}` |
| ME / MH / DH / PW | T Meson `meson_encoder_hdmi.c`, `meson_dw_hdmi.c`; T `drivers/gpu/drm/bridge/synopsys/dw-hdmi.c`; T `drivers/pmdomain/amlogic/meson-ee-pwrc.c` |
| AH / AT / AS / GA / FB / GF / EV / VB | T `drivers/gpu/drm/{drm_atomic_helper.c,drm_atomic.c,drm_atomic_state_helper.c,drm_gem_atomic_helper.c,drm_framebuffer.c,drm_gem_framebuffer_helper.c,drm_file.c,drm_vblank.c}` |
| GEM / GD / PR / MS / PH / VW / INT | T `drivers/gpu/drm/{drm_gem.c,drm_gem_dma_helper.c,drm_prime.c,drm_modeset_helper.c,drm_probe_helper.c,drm_vblank_work.c,drm_internal.h}` |
| BR / DRV / MAN / CFG / GH / GDH | T DRM `{drm_bridge.c,drm_drv.c,drm_managed.c,drm_mode_config.c}`; T `include/drm/{drm_gem.h,drm_gem_dma_helper.h}` |
| CO / IRQ | T `drivers/base/component.c`, `kernel/irq/devres.c` |
| FD / FE / FH / FO | F `src/graphics/display/drivers/amlogic-display/{README.md,rdma.cc,rdma-regs.h,osd.cc}` |

## 1. Progress is not one completion bit

These are separate predicates, not an asserted single ordered hardware timeline.
Packet requests, IRQs and different latch domains can progress independently.

| Event | Source-established meaning | Not established |
| --- | --- | --- |
| Validated / accepted | A future complete transaction must reserve both surface graphs, immutable settings and owner resources before effects | Neither existing queue wrapper implements that whole contract |
| Submitted / armed | Rc1 copies pending entries and programs trigger/range (RM:782–883,958–1083); target flush arms replay (MR:117–134) | Execution, common latch, visibility or safe queue reuse |
| Register-engine done | Rc1 manager reads channel status, calls callback, clears IRQ (RM:673–748) | Last fetch/composer read, output emission, or completion of other channels |
| Software done/current | Forced rc1 configuration sets `rdma_done`; callback can rearm before setting it (R:278–432,516–546). A copies current settings after programming (A:13753–13764) | Hardware accepted current generation or all repeated LUT writes |
| DRM `hw_done` | Selected tail signals helper completion after plane callbacks (AH:2013–2030,2729–2759) | Meson IRQ programming can still be pending; no RDMA-done read |
| Vblank / flip event | MC:204–226 captures event and sets flags; MC:313–404,630–671 programs registers then reports vblank/event | IRQ phase versus physical latch or old BL/EL last read |
| Physically latched | Required matching fetch, composer/DM/LUT, graphics, routing and core3/output generation | No inspected S922X-J contract identifies all latch groups/acknowledgments |
| Packet emitted | H/HH program packet bytes and automatic transmission (HH:2487–2570) | Actual wire packet, cadence or matching pixel generation; `c54.16` owns transport |
| Reader retired | Every old-generation reader finished; no stale publication/rearm possible | Neither event delivery, timeout, pointer swap, `vf_put` nor reference count alone supplies this predicate |

G12 core1/core2 program-done precedes LUT writes; software cache/current-setting
publication is not a hardware epoch. Preserve G1–G4 from the predecessor, including
OSD ARM AFBC versus VD1 Amlogic FBC distinction. Queue backing, scratch settings and
cached addresses have lifetimes separate from pixels.

## 2. Rc1 submission and return paths

### Queue, IRQ, overflow and early exits

R:800–813 discards `rdma_write_reg` result and falls back to immediate VCBUS writes
when RDMA is disabled/invalid. A:1088–1118 also returns zero on invalid VPP selection.
RM:1349–1431 returns `-1` for zero table size; overflow directly writes the pending
buffer, clears its counts and queues the next entry. A rejection cannot therefore
be modeled as “active hardware unchanged.” Repeated LUT writes must not be deduplicated.

R:278–432 handles first-config/mode changes, watchdog and forced rearm. Some
`rdma_config` results are tested as Boolean although RM documents `-1` failure.
`force_rdma_config` can set software done without hardware status. Watchdog reset
(RM:1244–1283) marks reconfiguration, not successful downstream drain.
RM:750–758 stop masks trigger; RM:1089–1119 clear also resets counts. Neither waits
for active descriptor reads or downstream readers. RM:617–645 unregister frees
queue backing with `rdma_clear` commented out, before clearing callback under lock;
no local stop/IRQ synchronization there. External caller exclusion is not proved.

VF:5222–5252 early errors and `go_exit` jump to `exit`; VF:5547–5581 still performs
blend/late work and `misc_late_proc`. First IRQ jumps straight to late processing.
VF:4391–4425 calls RDMA configuration there. Thus early error is not a transaction
abort. A:11220–11255 retries one control `-2` case as SDR, otherwise zeros selected
input dimensions and returns `-1`; A:13184–13186 ignores that return and clears the
update flag. This does not establish failed settings rollback or safe release.
Producer/serializer invariants remain `c54.18`.

### AMVIDEO and generic receiver differ

| Path | Concrete source behavior | Retirement limit |
| --- | --- | --- |
| AMVIDEO toggle | V:3581–3616 defers old frame matching `cur_rdma_buf`; full queue can fall back to immediate put. RDMA-disabled path drains deferred entries | Equality names a software pointer, not hardware access |
| AMVIDEO early / late | VF:2696–2719 skips early deferred drain in thread/over-field mode; otherwise sets `rendered=true`, clears slot only on successful put. VF:2800–2908 drains before later unregister/pause checks; VF:2966–3012 publishes `cur_rdma_buf=cur_dispbuf` | `rendered` and pointer publication are assignments |
| AMVIDEO BL → EL | V:966–986 returns on BL put failure before Dolby return. A:5112–5182 removes matching pair slots under lock then returns EL outside lock | Slot detachment is not hardware retirement. A:2156–2166 skips EL put without provider and ignores its return otherwise |
| Generic receiver | GR:496–582,786–850 defers/returns original frame; early `op==0` drains and clears queue regardless of return success; late publishes `rdma_buf`/VSYNC count | GR:119–146 ignores BL put result before conditional Dolby return; unlike AMVIDEO, BL failure need not prevent EL release |
| Provider dispatch | FP:496–541 obtains current mapped provider for each get/put; call-local use count ends before get returns. Missing provider fails; missing `ops->put` can still return zero | No origin/generation reference spans get→put. Callback success is not proven by wrapper zero |

Full video unregister waits CPU video/pre-VSYNC processing, handles DI recycle
`-EAGAIN`, then clears deferred slots/current RDMA pointer (V:1047–1074).
Reset/light-unregister uses a different branch (V:1300–1332,1418–1454); Dolby
light-unregister multi-mode cleanup is commented TODO (A:2189–2235). Do not assume
full and light paths return identical ownership.

GR:149–350 full unregister excludes selected video processing, clears queued
records and snapshots current descriptor, requests exit, disables relevant layers,
then waits at most 100 ms; suspend skips that wait. `request_exit → do_exit → exited`
is a software dequeue/early-processing handshake (GR:557–582,603–607), not a fetch
acknowledgment. Light reset snapshots/clears without full exit handshake
(GR:352–430). Descriptor copying does not pin backing pages.

FP:186–203,329–394 full provider close has bounded scheduling waits and can log
then continue; light variants differ (FP:424–477). FR:43–128,172–191 removes receiver
from discovery without a local callback grace period. GR:894–903 destruction
unregisters then frees receiver; caller does stop video IRQ first (V:16013–16042),
but that alone does not exclude every notification/task reader. FM:110–158 map
removal ignores FORCE_UNREG callback results and can invalidate map despite error.
Required resolution: preserve originating provider/generation until returns and
all callback users are resolved; never equate removal from lookup with drain.

### Keeper is additional ownership, not final-read detection

KP:857–972 requests body/header/double-write pins for BL and, on layers 0/1, EL.
Individual failures neither propagate nor roll back successful pins; reported
`keeped` sums BL IDs, not EL success. Existing IDs can survive failed replacement.
Conditional DI/GE2D paths differ; no universal successful-pair pin follows.

KM:57–135 increments scatter keeper or codec-mm shared ownership before installing
a slot; full/duplicate cases undo the extra reference. KM:140–164 unmask decrements
user count and sets deadline `now + delayms * HZ / 1000`, but passes raw `delayms`
to `schedule_delayed_work`, whose argument is jiffies. KP passes **120**, despite
an “80 ms” comment. Actual dispatch is not a fixed 120-ms delay; effective HZ,
existing pending work and scheduler matter. No HZ value or frame-duration safety
is assumed.

KM:167–224 drops keeper ownership once eligible; monitor rearms at 10 jiffies
while entries remain (KM:263–283). No cancel/flush/exit routine is present in this
keeper body. KP:1178–1192 exit delegates only conditional GE2D/canvas cleanup,
not this delayed worker. Allocation backing release and scatter owner/keeper
accounting join P3/P4 in the paired-route report; keeper delay never replaces
that report's decoder, aux-borrow or display final-read acknowledgment.

## 3. Target atomic state to actual backing release

MD:61–69 selects **`drm_atomic_helper_commit_tail_rpm`**, not the default tail or
`wait_for_flip_done`. AH:2245–2319 prepares, waits pre-swap fences for blocking
commit, swaps state, retains commit and either queues work on `system_dfl_wq` or
runs tail directly. AH:2058–2084 waits fences/dependencies, executes selected tail,
signals cleanup completion and drops atomic commit reference.

Selected tail order (AH:2013–2030): modeset disables → enables → active-plane
callbacks → fake-vblank helper where applicable → `hw_done` → vblank wait → plane
cleanup. Meson flush only sets programming flags; IRQ performs cached writes.
No input fence supplies missing EL/settings identity. GA:114–177 combines explicit
and reservation fences; these concern incoming readiness, not outgoing retirement.

AH:1883–1926 skips legacy cursor/inactive/failed-vblank-get cases, otherwise waits
for count change for 1000 ms, warns and returns **void** on timeout. Cleanup still
follows. Dependency wait logs and continues after commit wait failure
(AH:2636–2670; AT:69–94); cleanup throttling also logs timeout (AH:2375–2422).
Pre-swap allocation/preparation errors and nonblocking `-EBUSY` are different from
post-swap timeout. Do not replace selected cleanup semantics with generic
10-second flip-wait behavior, or describe these paths as observed corruption.

Actual old-state release chain:

```text
final atomic_commit_put
  → atomic state clear/free → plane atomic_destroy_state
  → plane-state framebuffer_put → final framebuffer destroy
  → drm_gem_fb_destroy → GEM put per format plane
  → final GEM ref → obj->funcs->free → drm_gem_dma_free
      local: dma_free_wc (or noncoherent variant)
      imported: PRIME unmap attachment → detach → dma_buf_put
  → GEM bookkeeping release → free importer/local object
```

Coordinates: AT:200–258,325–344; AS:397–435; FB:827–841; GF:100–110;
GH:559–576; GEM:1157–1167; GD:50–57,73–103,229–253; PR:1105–1118.
Selected planes have no `cleanup_fb` hook, so AH:3202–3214 cleanup loop is **not
itself** their framebuffer destructor. Other references can delay final free.

MD:83–110 and GDH:168–170 select ordinary DMA SG import, not VMAP variant.
GD:469–491 requires contiguous **DMA-address extent**, not necessarily physically
contiguous RAM. PR:969–1020 installs attachment/reservation ownership and handles
import error unwind; exporter backing remains owned by exporter and remaining
DMA-BUF references. This closes importer release to generic DMA/DMA-BUF endpoints,
not all exporters or separate scatter body pages. No free/unmap helper here proves
hardware stopped reading the old mapping.

MR:14–19 explicitly lacks RDMA IRQ handling. MR:48–88 stop/free/reset has no
consumed busy/idle acknowledgment; MR:91–134 immediately writes MMIO even after
append rejection and resets offset after arming. Predecessor's word/descriptor
mismatch remains. AF:278–400 uses queue for OSD ARM AFBC; completion-named bits
are programmed as IRQ masks, not read as a retirement predicate. Scoped search
across all 33 retained Meson files finds status definitions (TR:1299–1309,1757),
not a consumer closing G12 latch/drain. This is bounded source evidence, not
absence of hardware capability.

## 4. Old-generation owner and teardown matrix

**Required resolution in the last column is not implemented or authorized here.**
The generation coordinator is a required responsibility under existing playback,
DRM/VPU and output owners—not an existing function or new public ABI.

| Edge / responsible owner | Source behavior / late readers | Required resolution |
| --- | --- | --- |
| Missed VSYNC — register/CRTC owners | Rc1 force/watchdog/rearm; target timeout proceeds to cleanup. VENC IRQ, cached addresses, private event and RDMA table can outlive CPU submission | Stop generation publication; distinguish unexecuted, executed and uncertain batches; retain all possibly referenced state until acknowledged stop/read retirement |
| Queue overflow / partial programming — RDMA owner | Rc1 flushes pending writes directly; target writes even after queue rejection. Both lack paired atomic failure | Reject complete stream before effects; after partial/uncertain effects invalidate caches, stop further publication and retain queue/settings/surfaces. No automatic direct-write fallback |
| Control failure / missing layer — control and pair owners | Negative multi-control result can be ignored; selected dimensions cleared, no whole-transaction rollback | P2 + G1/G2 + `c54.18` must bind successful immutable settings to both ready surfaces. Failed control cannot authorize returns or mix old/new state |
| Seek / stop / EOS / provider reset — playback, VFM, video and decoder owners | Dummy/EOS paths attempt returns (V:989–1024; GR:86–89); unregister clears records, snapshots/keeps current, with differing light/full paths | New generation excludes late pair/dequeue/put callbacks; resolve every cleared record explicitly. Decode P4 drain, parser borrow exclusion and display retirement all required; EOS is not all-consumer drain |
| Layer disable / modeset — VIU/VPP/CRTC owners | VH:463–518,571–623,1720–1792 writes disable/routing; W:6295–6439 disables/gates/resets Dolby. Target MO:726–746 and MP:400–421 disable fetch/blend/AFBC; G12 MC:149–172 clears flags/events | Stop arming, acknowledge old descriptors and all fetch/composer readers, then shared routing/reset/power change. Reset/disable write and “safe” function name are not acknowledgments |
| Event/file removal — DRM event/FB owners | VB:1350–1412 sends generic queued events prematurely on off; EV:199–220 detaches file owner, not hardware. FB:378–473,790–823,999–1181 removes planes via work/atomic retry; failure can still drop caller FB ref | Track cancellation versus presentation. Resolve Meson private event separately from generic list. Remaining refs and final backing lifetime remain explicit |
| Hotplug / output mode — HDMI owner plus upstream DRM/video | HS:442–482 detaches vinfo, optional PHY/packet clear, non-sync CED cancellation; plugout applies it. Target MH:491–536 and DH:3085–3110 update power/HPD, not automatically upstream plane drain | Exclude old output-generation packet/format writers and coordinate upstream disable. PHY off neither retires surfaces nor acknowledges last packet; `c54.16` owns packet/pixel association |
| Delayed HDR/packet work — HDMI owner | H:582–621 can write packets after 1.5-s sleep; H:4092–4102 removal cancels HDR synchronously and cancels/destroys HPD/rxsense/CED queues. Ordinary output disable is not that full remove sequence | Block scheduling/rearm, cancel/join relevant work before output-generation reuse. Worker completion and physical emission remain distinct; no automatic sleep-based clearance |
| Suspend / resume — video, RDMA, HDMI and DRM PM owners | V:14025–14040 disables layers/sets suspend; cycle suppression V:5329–5396 is bookkeeping. RM:2344–2374 / R:1093–1100 alter enable policy; G12 Dolby suspend A:17740–17761 does no drain. H:4152–4199 may change clocks and reprocess HPD | One coordinated generation stop before gates/clocks. Target MS:191–261 suspend failure resumes clients/polling; resume drops saved state even on failure (AH:3860–3927), then resumes clients/polling. Failed restore cannot be treated as restored or retried from retained state |
| Deferred power — video/VPU owner | VF:4471–4473 schedules VH worker; VH:745–808,11445–11584 handles conditional `DV_PWR` flags/countdown and memory gates | Exclude/cancel stale power requests, retain shared power until owner-wide drain. Two worker executions are not two frames or final reads; effective `DV_PWR` remains `c54.17` |
| Unbind / remove / shutdown — device and component owners | V:16013–16057 stops IRQ then destroys receivers; no local VPU-work join shown. RM unregister frees tables; RM:2358–2367 remove does not add queue drain. Target MD:392–417 frees canvas IDs before unregister/poll-fini/shutdown, then IRQ/DRM/component/AFBC teardown | Stop ingress and all late work first; successful hardware stop/read retirement before canvas/table/backing release or power loss. AH:3674–3692 shutdown logs disable error and returns void, so continuation is not proof |
| Bind / resume error — DRM lifecycle owner | MD:339–383 registration-failure unwind lacks explicit poll-fini after poll-init; MD:437–449 ignores AFBC init result on resume | Join poll/IRQ/queue lifetime on failure, propagate restoration failure, preserve uncertain resources. Bounded source omission, not observed scheduled-work fault |
| CPU callback / provider destruction — callback owners | Provider waits may expire; raw receiver callbacks lack local grace period. Dolby parser unmap has RCU exclusion (A:2625–2653) | `c54.9` admission/borrow/code lifetime remains separate. CPU RCU/IRQ/work barriers cannot satisfy DMA/composer/display retirement |

### Concrete cancellation endpoints, not blanket “no cleanup”

Target poll fini does call `cancel_delayed_work_sync` and disables HPD callbacks
(PH:227–241,891–945). Vblank off removes pending work and excludes scheduling while
in modeset (VW:72–87,112–139), then calls `kthread_flush_worker` through
INT:119–128; managed release destroys worker and cancels timer (VB:522–534).
Separate synchronous cancellation excludes self-rearm through the vblank API
(VW:188–215). These are real CPU-work barriers, not final surface-read barriers.
Meson private event captured in MC:204–218 is not the generic pending-event list;
G12 disable clears current state event, without an explicit private-event cancel
in that body. Forced VSYNC also affects IRQ-disable behavior (MC:50–69).

Component unbind calls component callback before releasing its devres group
(CO:586–600); reverse component order and aggregate group release are explicit
(CO:278–285,603–676). MH:788–798 frees TOP IRQ then removes DW-HDMI; core IRQ is a
separate devm registration (DH:3461–3471), released at group unwind through
`free_irq` (IRQ:19–24,187–193). Thus TOP free alone does not exclude core handler
during the intervening remove callback. BR:1486–1519 serializes HPD callback
notification/disable; bridge removal alone is not hardware cancellation.

Final DRM put runs managed cleanup only at zero reference count; actions run in
reverse order (DRV:912–956; MAN:65–80,118–124). CFG:523–604 dispatches mode-config
destructors and flushes connector-free work. Client callbacks, exporter internals,
conditional DI/GE2D and generic kernel primitives remain explicit owner endpoints,
not recursively certified whole-kernel teardown. No selected paired Dolby provider
exists to add the missing owner-wide join.

### Retention inventory

Until each relevant owner releases its claim, keep:

1. Both BL/EL decoder DPB/output references, aux/RPU and parser/control borrows
   (P3/P4 and `c54.9`); returning display frame does not release decode references.
2. Both headers, scatter page maps and **every referenced body page**, double-write
   backing when used, DMA mappings/attachments, canvas descriptors and security-domain
   access. Header GEM or copied vframe is not transitive backing ownership.
3. Immutable settings and ordered DM/composer/LUT/metadata stream, queue staging,
   coherent descriptor allocation/mirror, current and pending cached addresses.
   Invalidate software equality caches after reset, partial submission or power loss.
4. OSD/AFBC backing and queue state, shared VIU/VPP routing/reset/power claims;
   those owners are not disposable collateral of Dolby stop.
5. Pair/provider lookup records and origin identity; IRQ, task/commit/vblank,
   keeper/scatter, VPU-power, HPD/HDR/CED and conditional DI/GE2D work references.
   HDMI packets normally copy register values, not surface addresses, but late
   packet writers still threaten generation integrity.

## 5. Lawful protocol search and physical limit

One public search was followed to primary
[Fuchsia driver documentation](https://fuchsia.googlesource.com/fuchsia/+/c96fd3b9e0e36910d311e8cb2f244770ae0bbada/src/graphics/display/drivers/amlogic-display/README.md)
and its pinned directory/source. Search also surfaced a datasheet explicitly
marked confidential in its result; it was **not fetched or used**. No leaked,
protected or binary artifact was acquired. Search scope is limited, not a claim
that no lawful S922X-J documentation exists.

FD:5–19 lists A311D/T931 and other related targets, not an S922X-J Dolby proof.
FH:13–23 says RDMA definitions derive from S912/GXL documentation and related-chip
experiments. Those comments are attribution, not experiments performed here.

FE:62–154 consumes channel-done status and reads two scratch-register stamp words
to associate executed tables with configuration. This usefully distinguishes RDMA
progress from a bare VSYNC count. But unmatched stamp takes a “pretend all configs
completed” recovery; that is not fail-closed retirement. FE:366–401 masks selected
triggers, polls expected done at most five times with 5-µs sleeps, then clears done
and marks tables ready **even on exhaustion**. FO:198–202 disables OSD after
that stop. No inspected surface/composer last-read acknowledgment follows.
FH:70–92 `req_latch` is RDMA request state, not a Dolby physical-latch predicate.

F uses table end `start + size - 4` (FE:143–149,239–253), while predecessor analyzed
T's populated byte range and `offset * descriptor_size - 1`. Preserve that
arithmetic finding, but do not infer legal S922X-J end-address alignment/semantics
from either implementation. No comparison source authorizes copying channel masks,
scratch registers, wait constants or recovery into target's shared OSD queue.

**Physical unknowns remain per domain:** VD1/EL fetch and FBC page walks; Dolby
composer/DM/LUT/core3; OSD ARM AFBC; VPP routing/matrices; RDMA descriptor engine;
VENC phase; HDMI packet/pixel activation. Register execution may precede or follow
one domain's latch relative to another. Neither an uncalibrated register snapshot,
vsync counter, wire packet nor a quiet interval proves no future memory read.

## 6. Required contract and bounded evidence proposal

| Gate | Required closure | Acceptance / unresolved outcome |
| --- | --- | --- |
| **D1 — DB-LATCH** | Generation/AU-bound pair, immutable settings, graphics/routing and output generation; owner-defined acceptance, execution and each physical latch acknowledgment | Document legal shadow/update groups, trigger phase, ordering and reset/cache semantics. Missing domain or mixed generation leaves latch unproved |
| **D2 — DB-RETIRE** | Per-owner last read plus software-reference/borrow completion for both complete surface graphs, settings and queue backing | Match observed/documented final reads to object/generation; prove no later rearm/publication. No one-frame, two-work-count or keeper-delay substitute |
| **D3 — DB-DRAIN** | Close admission; invalidate old generation; stop rearm/publication; cancel/join CPU workers/IRQs; successfully stop descriptor and all downstream engines; resolve output transition and retained refs | Partial/error/timeout preserves uncertain storage/resources and stopped state. Shared-owner recovery only under separately approved procedure; never free or power-off merely to escape timeout |

These are required predicates, not a new implementation plan. Normal replacement
may pipeline generations; it must still prove which old readers retired. Drain
cannot be proved by a fixed sequence of CPU calls without the hardware contracts.

### One experiment specification — separate approval required

**Question:** can an identified reference's observable events associate complete
settings/pair activation and every old read with one generation through normal
playback, seek and stop? A run can falsify a proposed relation; three short traces
cannot establish all fault-case behavior or universal timing bounds.

**Binding prerequisites (currently absent):** one owner-authorized AM6/S922X-J
board with unique asset/revision; attested CE/kernel/DT/config/module identities;
named lawful Profile 7 FEL file with digest and frame/AU map; named sink/EDID and
24000/1001 mode; approved existing player controls; reviewed, already-installed
instrumentation with version/digest, exact start/stop commands, output paths and
one common calibrated clock. No wildcard device selector or guessed command.
`c54.17` supplies identity; `c54.16` supplies packet/pixel interpretation.

**Observability prerequisite:** documented non-destructive events identify queue
accept/arm/done/cancel and final descriptor read, each physical latch domain,
BL/EL header/body/page-map reads by reader, generation/AU and software releases,
plus packet emission if claimed. Instrumentation must distinguish outstanding
transactions, prefetch and future rearm, not merely CPU MMIO requests. Unknown
status/read-clear behavior, inaccessible secure traffic, missing clock calibration,
overflow/lost trace records or absent final-read visibility means **do not start**.
If only software tracing is available, it cannot answer physical retirement.

**Effect bound:** at most three traces, each at most 60 seconds and 64 MiB, on that
one reference: (1) steady playback; (2) one ordinary seek from 10 s to 20 s in the
identified file; (3) one ordinary stop after 10 s playback. Start each from approved
idle state; only named playback/trace controls. No hotplug, modeset, suspend/unbind,
fault injection, register pokes, reset, build/install, firmware/module acquisition,
security change, pictures/VDIN or new instrumentation. Trace only control/timing
and opaque object IDs needed for association; no content capture or secrets.

**Evaluate:** retain raw trace hashes, clock uncertainty/loss counters and source
identity; construct per-generation owner/event ledger. A release before observed
last read, stale post-cancel submission or mismatched pair/settings/output disproves
candidate relation. Missing event/read coverage yields **inconclusive**, not pass.
Even clean traces leave overflow, lost VSYNC, control failure, hotplug/modeset,
suspend and unbind unvalidated; those need lawful documentation or another bounded
approval, not expansion of this run.

**Stop/rollback:** cancel tracing and use only approved ordinary player stop on
identity mismatch, unexpected effects, trace limit/loss, thermal/driver error or
unavailable visibility. No automatic reset/reboot/power action; if ordinary stop
fails, preserve evidence and hand control to owner. Playback transitions cannot be
undone; trace files can be removed later with approval. Approval must bind exact
asset, controls, limits, evidence path and stop action before any execution. This
report requests no runtime approval and performs no run.

## Verification and handoff

O retains initial and helper-closure peer results, parent source checks,
`check_evidence.py`, hash/range/link results, finite source witnesses, final command
outputs, independent review and `verification.md`. Parent closed peer leads for
vblank flush/destroy wrappers and keeper delay/release; peer prose is not evidence
of execution. Existing offline tests exercise repository tooling, not this kernel.

`c54.5` receives D1–D3 alongside G1–G4 and P1–P4; closing this research Bead clears
none of those integration gates. [TV-led tunnel/transitions](tv-led-tunnel-transition-contract.md),
`c54.16`, now resolves transport source paths and corrects G12 processing order:
VD1 render invokes Dolby after normal PQ latch, not the multi-core1-only call site.
T1–T4 retain identity, bit-exact carrier, wire packets and generation cancellation;
`c54.17` retains identities/config/`DV_PWR`; `c54.18` producer/serializer failure; `c54.9`
callback admission/unload; `c54.13` decoder/allocator ownership. Remaining physical
evidence is the bounded unapproved proposal above, not an invented delay.

No kernel build, effective branch/config, hardware read/latch/stop, wire emission,
FEL precision or runtime race was verified. Nix/uv build-install matrix remains
outside source-only authority. **Research acceptance only; integration NO-GO.**
