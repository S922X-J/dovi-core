# G12 Dolby display transaction and resource ownership

Bead: `dovi-ko-reverse-eng-c54.14`. Checked: 2026-10-16 UTC.

## Result and scope

**G12 programming and ownership boundaries resolved from source; no working
mainline Dolby transaction or physical-latch proof.** The smallest supported seam
is one transaction under the existing Meson DRM/VPU owners, joining two validated
surfaces, immutable settings, OSD state and output generation. A parallel MMIO
writer, spare-looking VD2 path or enlarged RDMA buffer is not that seam.

Target RDMA has a concrete **word/descriptor unit mismatch**, immediate writes
even after append rejection, and an existing OSD ARM AFBC owner. It is not a
usable Dolby transaction queue unchanged. Correcting arithmetic alone would
still leave acceptance, ordering, cancellation, latch and drain obligations.

This refines [display/provider resolution](mainline-display-provider-resolution.md)
and receives P1–P4 from [paired HEVC/surface route](paired-hevc-surface-route.md).
Recovery used only `bd show dovi-ko-reverse-eng-c54.13`, `bd show
dovi-ko-reverse-eng-c54.14` and referenced artifacts. No `c54.4` Bead query,
transcripts or unrelated history. All source was already retained; no downloads.
[Intake authority](mainline-source-intake.md) covers local authored-report commit.
Changes reach this report and README, firmware-source, intake and predecessor
pointers. No product code, API, caller, test, fixture, config, export or dependency
changes. Private checks are evidence checks, not a new product tool.

No binary acquisition, vendor execution, build/install, module loading, device
access, mounts, security bypass, deployment or push. Pictures and VDIN deferred.
**Integration stays NO-GO.** Research closure does not clear G1–G4 below.
[Latch/retirement/drain follow-up](display-latch-retirement-drain.md), `c54.15`,
now closes selected software paths through keeper/provider and DRM backing-release
boundaries. D1–D3 retain physical latch, last-read and failure-aware drain; no
fixed frame/work delay or related-chip RDMA protocol clears G4. Its bounded
experiment remains unapproved.

## Frozen identities and coordinates

- **T:** gregkh/linux v7.2.11 `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`.
- **CE:** CoreELEC rc1 `75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af`.
- **C:** CoreELEC/common_drivers `4dbe1c27ae176fde4c1cbef7506618fd7f62b976`.
- Target remains S922X-J/AM6, ARM64 defconfig, Profile 7 FEL, 3840×2160 at
  24000/1001 fps, standard TV-led output. Reported reference kernel 5.15.196 and
  module SHA-256 `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`
  remain unattested loaded/runtime identities.

Private root **O**: `artifacts/dovi-ko-reverse-eng-c54.14/oracle/`.
`source-aliases.json` maps the coordinates below to exact retained bodies;
`reused-sources.json` embeds original URL/final URL, UTC retrieval interval,
command, status, byte count and SHA-256, with original manifest paths.
`acquisitions.json` is empty. No source transformation or pin substitution.
C bodies join the complete retained C Git tree; all 33 target Meson directory
files join their retained contents inventory. Hashes and Git IDs establish
retained integrity/server correspondence, not signed authenticity.

| Alias | Exact source path at C or T |
| --- | --- |
| A / W | C `drivers/media/enhancement/amdolby_vision/{amdv.c,amdv_hw.c}` |
| G | C `drivers/media/enhancement/amvecm/arch/vpp_dolbyvision_regs.h` |
| CS | C `drivers/media/enhancement/amvecm/amcsc.c` |
| VH / VF | C `drivers/media/video_sink/{video_hw.c,video_func.c}` |
| R / RM | C `drivers/media/common/rdma/{rdma.c,rdma_mgr.c}` |
| VP / VC / IO | C `drivers/media/common/vpu/{vpu.c,vpu_ctrl.h}` / `drivers/media/common/arch/registers/register_map.c` |
| CD / CB | C `arch/arm64/boot/dts/amlogic/{mesong12b.dtsi,g12b_a311d_w400_linux.dts}` |
| TD / TG | T `arch/arm64/boot/dts/amlogic/{meson-g12-common.dtsi,meson-g12.dtsi}` |
| MD / ST / MC / MO | T `drivers/gpu/drm/meson/{meson_drv.c,meson_drv.h,meson_crtc.c,meson_overlay.c}` |
| MR / AF / TR | T sibling `meson_rdma.c`, `meson_osd_afbcd.c`, `meson_registers.h` |
| MV / MI / VK / MH | T sibling `meson_vpp.c`, `meson_viu.c`, `meson_vclk.c`, `meson_dw_hdmi.c` |
| PW / CK / RS | T `drivers/pmdomain/amlogic/meson-ee-pwrc.c`, `drivers/clk/meson/g12a.c`, `drivers/reset/amlogic/reset-meson.c` |

## 1. Applicable branch and register programming domains

CB:460–466 binds the G12 implementation; A:18018–18027 accepts G12A/G12B
compatibles. A:994–1069 maps tagged software register selectors to G12 VCBUS
**word** bases: core1a `0x3300`, core2a `0x3400`, core3 `0x3600`.
IO:696–717 shifts word offsets by two. With CD:1418–1432's VCBUS base
`0xff900000`, the derived bank bases are `0xff90cc00`, `0xff90d000` and
`0xff90d800`. These are source-derived addresses, not installed-DTB attestation.

The selected multi-settings STB branch uses core1a/core2a/single core3.
A:14096–14104 excludes G12 from multi-core1 support. W:3500–3510 suppresses
core1b, and its setter also checks support. W:3740–3746 restricts core2c to other
chips. `multi_dv_mode` does not mean a second FEL decoder or second physical
core1 on G12. A:14935–14970 publishes multi mode during registration;
W:6445–6456 dispatches v2 versus v1. Effective registration/flags remain a build
and runtime identity obligation. Do not merge v1 fallback semantics into v2.
TM2/T7 detunnel/copy paths, S5 slices and S5 LUT control `0x1409` are excluded.

All addresses in this table are VCBUS word indices. This inventories direct G12
programming domains, **not proven physical latch groups**.

| Domain | Registers and payload | Order / preservation |
| --- | --- | --- |
| Core1a | Controls `0x3301–0x3304`; 27 DM words `0x3306–0x3320`; 173 composer words `0x3332–0x33de`; clock `0x33f2`, swap0–5 `0x33f3–0x33f8`, DMA control `0x33f9`, LUT port `0x33ff` | First-frame BL/EL route repair; conditional reset/memory-on; ungate; geometry/timing; setup/start; duplicate bypass; changed DM/composer or full reset replay; program-done; optional 1280 LUT writes; run-mode mute/routing and final swap enables |
| Core2a | Controls `0x3401–0x3403`; 24 DM words `0x3406–0x341d`; clock `0x3432`, swap0–5 `0x3433–0x3438`, DMA control `0x3439`, LUT port `0x343f` | Reset/power/ungate; disable swap0; graphics timing; duplicate setup/control; changed DM; program-done; optional 1280 LUT writes; OSD enable. Graphics processing, not EL decode |
| Core3 | Controls `0x3601–0x3605`; 26 DM words `0x3606–0x361f`; metadata starts `0x3624`; clock `0x36f0`, swap0–6 `0x36f1–0x36f7`, diagnostic `0x36f8`, conditional certification CRC control `0x36fb` | Power/ungate; output geometry; tunnel UV swap; setup/start; duplicate output mode; changed DM with mute exceptions; metadata; program-done; diagnostic/CRC; enable |

Definitions: G:21–39,73–88,106–117. Selected writers/callers:
W:1543–1715,1756–1888,2105–2132,2713–2944,3195–3315,3459–3460,3663–3683,3738–3746,3789–3801.

### Ordered streams, not final-value maps

Both LUT callers select endian mode 1: reverse each **four-word group**
`3,2,1,0`, not bytes. Each LUT uses 1280 writes to one port with G12 DMA control
`0x1401`. Preserve repeats and duplicates. Core2 `REG_START+1` and `CORE2A_CTRL`
are the same address: duplicate bypass writes are followed by duplicate zero
writes. Deduplicating by address destroys this sequence. Core1/core2
program-done writes occur **before** LUT loading; do not reinterpret their names
as complete LUT acceptance or a common physical latch.

Core1 composer enable depends on core enable, EL presence, mask and disable
policy; final swap0 includes BL, composer, half-size/swap and bypass fields.
Both layer geometries and settings must agree; an EL handle alone does not enable
composition. Core2 timing can be enlarged for small graphics, separately from
OSD content geometry. Core3 tunnel sets swap6 `0x10000000`; multi/non-LL IPT or
tunnel chooses `operate_mode` override or mode 5. This is a register request,
not a verified YCC12/RGB8 transport or reconstruction result.

W:119 defines `MAX_CORE3_METADATA=204`; W:80 defines the zero-fill threshold
constant as 128. W:3277–3306 accepts up to 204 metadata words, writing
`0x3624–0x36ef` at maximum; short payloads zero-fill through index 128
(`0x36a4`). The zero-fill floor is **not** a 129-word payload cap. Oversize logs
and skips metadata update but still reaches program-done. Reject invalid
settings before any transaction effects; do not treat this branch as successful
new metadata. Producer/serializer closure remains `c54.18`.

Core1 change flags and reset/force policy decide LUT reload. Core2 DM/LUT
comparison can request reload, while CONST_TC2 policy can retain cached LUT.
Core3 mute indices 5–9,12,16–17 rewrite even when unchanged. A:13753–13764 copies
new settings to current after programming calls, without acceptance/latch proof.
Caches therefore represent software intent, not acknowledged hardware state.
After reset, power loss, partial submission or cancelled generation, require
invalidation/full replay before equality-based suppression is trusted.

## 2. Shared domains and existing owners

| Domain / source | Observed accesses | Target owner and required preservation |
| --- | --- | --- |
| Routing — G:256–260; W:5620–5765,6000–6029,6290–6375 | `AMDV_PATH_CTRL=0x1a0c`: BL/core1 bit0, EL/VD2 bit1, OSD/core2 bit2; `VPP_AMDV_CTRL=0x1d93` core3 enable bit3 and conditional post-matrix bits | Meson VPP/VIU/CRTC. MV:105–106 initializes Dolby bypass `0xf`; MI:494–495 sets bypass bits. Claim fields through this owner; do not install a competing writer |
| Local reset — W:370–440,6400–6431 | Whole `VIU_SW_RESET=0x1a01` writes: core1a bit1, core2a bit2, each followed by zero; v2 teardown separately pulses `3<<9` then zero | AF:278–286 already writes the same register for OSD AFBC reset. Serialize the complete reset stream; different bit numbers do not make whole-register writers independent. None proves drain |
| VPP effects/mute — W:3107–3208,3750–3790,3919–4046,5976–5996 | Matrix, dummy data, conditional LL VADJ/gainoff and post-matrix selection; clip/mute and PQ control calls | Preserve non-Dolby OSD/video state and current owner decisions. LL matrix behavior is not selected standard-TV-led behavior; restore through owners, not stale whole-register snapshots |
| HDR routing — CS:98–197,800–820; W:5620–5644,6288–6290,6438–6439 | OSD1/2/3 and VD1/VD2 HDR bypass helper requests; software HDR-module status | HDR/PQ owner, not a blanket promise that every block exists or latches together on G12. Helpers/config can filter requests. Retain normal SDR/HDR recovery; v2 teardown is not proven full snapshot restoration |
| Video fetch — MO:490–536,675–746; MC:393–637 | One VD1 Amlogic FBC consumer, basic/scatter 8/10-bit; addresses and geometry cached then written in IRQ. Disable also writes VD2 blend/interface controls | Existing overlay/CRTC owns both touched routing controls. No independently available EL/VD2 import route follows. Both layer layout/address/security requirements below remain mandatory |
| Graphics fetch — AF:278–400; MC:313–390 | OSD **ARM AFBC**, channel-1 RDMA reset/setup/replay; direct disable; OSD geometry/blending | Primary plane/AFBCD owner. Not VD1 Amlogic FBC. Core2 joins graphics state; cannot reset/overwrite its queue or blend order |
| VCBUS/HIU mapping — MD:216–242; TD:2161–2169 | Shared VPU MMIO and HHI regmap | Existing DRM mapping; physical-base equality grants no extra ownership |
| Whole VPU power/reset — PW:359–489; TD:1625–1669; TG:366–383 | Shared domain for VPU, HDMI and simplefb; eleven resets including VIU/VENC/VCBUS/RDMA; VPU/VAPB clocks | Power provider obtains **exclusive reset array**. Shared power domain does not permit independent reset. Preserve boot-enabled clock accounting and `GENPD_FLAG_ALWAYS_ON`; MD:277–303 removes conflicting early framebuffer before initialization |
| Display clocks — CK:766–843; VK:534–617,902–1045 | HDMI PLL/dividers exposed read-only/uncached by CCF because display writes HHI directly; display also programs mux/gates | Existing display-clock owner, alongside CCF VPU/VAPB controls. `clk_set_rate` alone is not this boundary. DTS 666666666/250000000-Hz requests are not measured rates; fractional pixel clock remains `c54.16` |
| HDMI resources — MH:599–634,699–738; TD:201–221 | Transmitter memory, clocks, supply and named exclusive resets | Preserve literal DT reset mapping (`hdmitx`→`RESET_HDMITX_PHY`, `hdmitx_phy`→`RESET_HDMITX`). Output format/packets join `c54.16`; reset names are not a reason to swap ownership |

HDR/PQ helper calls define additional ownership domains, not an exhaustive
transitive register-value dump. Physical latches inside those blocks, the three
Dolby banks, video fetch, OSD/AFBC, VPP routing and HDMI must each remain
**unresolved** until a hardware contract establishes their coupling. G:130–176's
slice-latch comments and W's S5 latch-disable comments cannot establish G12
semantics. No amount of register-name matching closes that gap.

### Dolby memories and conditional gating

VC:264–307 gives the G12B fields:

| Memory | HHI field |
| --- | --- |
| Core3 | `HHI_VPU_MEM_PD_REG1[7:6]` |
| Core1a | `HHI_VPU_MEM_PD_REG1[9:8]` |
| Core2 | `HHI_VPU_MEM_PD_REG1[11:10]` |
| Prime Dolby RAM | `HHI_VPU_MEM_PD_REG2[15:14]` |

Core1b entry is commented out; neighbouring fields belong to other consumers.
VP:730–824 serializes client memory operations but void helpers can return early.
PW:162–167,280–282 controls the wider target VPU memory domain, not an independent
Dolby client. Per-core gating must remain coordinated with this owner.

VH:745–875 has two distinct compiled contracts:

- **`DV_PWR` defined:** off request sets pending flag and resets shared countdown
  to 2 (VH:154); status helpers inspect pending/hardware state. Power-on clears
  pending flag then invokes VPU owner.
- **`DV_PWR` absent:** off request does not enqueue gating; recognized-domain
  status helpers return ON. Conditional callers can consequently skip power-on
  too. This is not proof that hardware memory is powered.

VH:11535–11584 processes flags at countdown zero; VF:4471–4473 schedules work.
Count means worker executions, not two frames or acknowledged final reads.
No active definition was found in the retained video_hw.c/video_func.c,
video_priv.h/video_hw.h and video-sink Makefile search boundary. This is **not**
complete include/global-build closure or proof of effective absence. `c54.17`
retains effective define/config identity. Never enable DV_PWR experimentally,
replace delay with a guessed timeout or gate memory merely because CPU calls
finished. Queued register writes and deferred power work are different domains.

## 3. RDMA units, capacity and existing use

MR:22–43 allocates **4096 bytes**, not arbitrary kernel PAGE_SIZE.
ST:166–170 declares a `uint32_t *` buffer. MR:91–100 increments `offset` for
**each u32**, twice per register/value descriptor; `RDMA_DESC_SIZE=8` bytes.
TR:12 converts a VCBUS word register to MMIO bytes with `<<2`; descriptors retain
the word register. DMA start/end registers take byte-address expressions.

For `k` accepted writes from an empty batch, offset = `2k` words and populated
bytes = `8k`. Correct inclusive populated end is `B+8k−1`. MR:125–126 instead
programs `B+16k−1`. Its capacity guard compares word offset against `4096/8=512`,
accepting only **256 descriptors** although allocation holds 512.

| Calls before flush/reset | Accepted | Offset words | Populated bytes | Programmed end | Immediate MMIO writes |
| ---: | ---: | ---: | ---: | --- | ---: |
| 0 | 0 | 0 | 0 | `B−1` | 0 |
| 1 | 1 | 2 | 8 | `B+15` | 1 |
| 17 | 17 | 34 | 136 | `B+271` | 17 |
| 256 | 256 | 512 | 2048 | `B+4095` | 256 |
| 257 | 256 | 512 | 2048 | `B+4095` | 257 |
| 1280 | 256 | 512 | 2048 | `B+4095` | 1280 |

This is a source arithmetic defect with finite checked witnesses, **not an
observed hardware overrun**. In serialized nonempty examples CPU stores and
programmed range remain within allocation, but replay includes bytes not
populated by the current batch. Empty-flush interpretation and actual extra-entry
effects are unknown. Fixing only capacity would allow 512 descriptors while
programming end `B+8191`, beyond allocation: units must be corrected together.

One 1280-write LUT alone needs **10240 descriptor bytes**, not its 5120 payload
bytes. Both LUTs plus 27+173+24+26 table words total **2810 writes / 22480 bytes**
before metadata, setup, routing or reset. That is a full-replay lower bound,
not a universal transaction size. Capacity must cover the selected complete
ordered stream, including current OSD work, or reject before effects. Chunking
across VSYNCs is not safe without a proved bank/latch protocol.

MR:109–134 always writes MMIO immediately after append attempt, including when
append rejected overflow; public write/flush return void. Flush arms VSYNC replay
then resets software offset. MR:14–19 explicitly lacks RDMA IRQ handling;
MR:48–88 stop/free/reset contains no inspected busy/idle or final-read handshake.
The mismatched FIELD_PREP field in stop still yields zero because STOP is zero
(TR:1254–1266); it does not prove failed stop.

Scoped search across the complete target Meson directory finds external RDMA
calls only in AF. Its normal G12 CRTC sequence (MC:381–386) is reset (2 writes),
setup (12), enable (3), then flush: **17 descriptors**. Thus the arithmetic issue
also reaches an existing caller, not only a hypothetical LUT load. Non-AFBC OSD
transitions reset/disable that owner. A new Dolby client cannot borrow this queue
without resolving reset, acceptance, buffer reuse and completion ownership.

Rc1 is not a ready-made substitute: A:1088–1118 returns zero even for invalid VPP
selection; R:800–813 queues only with enabled RDMA/valid handle, otherwise writes
directly. RM:1349–1431 overflow writes pending entries directly, clears counts and
queues the next entry. Queue/current-setting publication is not guaranteed
all-or-nothing VSYNC execution in either implementation.

## 4. Smallest required transaction/state contract

The inspected target has primary OSD plus one VD1 overlay and no pair/settings
object, composer/DM/LUT programmer or independent Dolby memory client
(ST:43–176; MO:799–862; complete Meson directory). This is a bounded absence,
not a whole-kernel or future-provider claim. Reuse DRM atomic validation,
GEM/DMA/fence preparation and shared resources, but **do not prescribe a new
userspace ABI or whole vendor transplant** from this source report.

Required state, not an implemented structure:

1. **Identity and readiness:** one playback generation/AU binds BL, EL, finalized
   aux/RPU and validated control result. Both producer readiness and visibility
   must hold; PTS/pointer equality and one incoming fence are insufficient.
2. **Two retained surface graphs:** each layer keeps format/modifier, independent
   luma/chroma depth, coded/display geometry, crop/chroma phase, basic/scatter
   layout, header/body/page-map backing and decoder/composer/display DMA address
   interpretation. Security domain and cache/attachment lifetime stay explicit.
   No 8-bit fallback, header-only lifetime or physical-address=DMA assumption.
3. **Immutable programming image:** exact table sizes/counts, metadata bound,
   endian, enabled cores/composer/half-size policy, reset/reload decisions and
   ordered repeated writes. Bind matching OSD geometry/enable/blend generation,
   HDR/PQ routing and core3 output/HDMI generation; no mixed old/new tables.
4. **Owner-approved resources:** mapped fields, local reset streams, clock/power
   retention and OSD queue use reserved before effects. Rejection leaves active
   state unchanged; no direct fallback that partially commits rejected state.
5. **Distinct progress:** proposed/validated → accepted → armed → register-engine
   executed → physically latched → all readers retired. Keep queue backing and
   settings retained as well as both surfaces. Software flags/current settings,
   program-done, vblank and flip events do not collapse these states.
6. **Cancellation and uncertainty:** invalidate old generation and cache assumptions;
   exclude stale submissions/work; stop publication on partial/uncertain effects;
   preserve potentially referenced storage/resources until successful owner-wide
   drain. Do not restore old snapshots over newer OSD state, release on timeout,
   or power down from a countdown. `c54.15` owns physical acknowledgment/retirement.

## 5. Remaining closures and cross-track handoff

| ID | Required closure | Evidence / stop condition |
| --- | --- | --- |
| **G1 — owner-coordinated pair/settings seam** | Join both P3 surfaces and P2 identity/readiness to core1/composer, core2/OSD, core3/output and routing under Meson DRM ownership | Concrete paired descriptors plus immutable settings and field/queue ownership proof. Unsupported layout, precision, address/security domain or missing readiness rejects before effects |
| **G2 — ordered submission** | Correct words/descriptors/bytes, complete capacity, meaningful acceptance/failure, no immediate fallback, repeated-port ordering and retained queue backing | Source and future authorized tests cover 0/1/17/256/257/1280 writes, both full LUTs, overflow, partial submission and cancellation. Arithmetic correctness alone does not clear latch/drain |
| **G3 — resource lifecycle** | Coordinate local reset, per-core memory and global VPU/CCF/display-clock owners, boot handoff, OSD/HDR recovery and cache invalidation | Effective config/`DV_PWR`, resource ownership and success/error semantics; no whole-domain reset or gate while unrelated/uncertain readers remain |
| **G4 — physical coupling** | Establish separate latch/visibility/last-read contracts for fetch, composer/DM/LUT, graphics, VPP routing and core3/output | Hardware documentation or separately approved observation with adequate instrumentation. No inference from a register name, two work counts, IRQ count or timeout |

- `c54.13` P1–P4 remain producer/context/export/drain requirements, not supplied
  by this report. `c54.18` retains producer-invariant/serializer failure closure;
  `c54.9` retains callback/borrow teardown.
- `c54.15` receives G2/G3 uncertainty and G4's domain list, including queue backing,
  settings, both surfaces and shared power. It must distinguish accepted, executed,
  latched and retired and specify stop/error behavior.
- `c54.16` receives core3 mode/UV-swap and OSD/HDR preservation requirements;
  pixel transforms, fractional clock, packets and transitions remain separate.
- `c54.17` owns generated build/config/reference identity. `c54.5` reconciliation
  receives G1–G4; closing this source-research Bead clears none of those gates.

### Separate evidence proposal, not execution authority

First request lawful G12 documentation identifying each domain's shadow/update
rule, RDMA start/end units and stop acknowledgment, LUT/program-done coupling,
and final surface-read condition. No available source establishes those facts.

If documentation cannot settle them, `c54.15` must present a separate approval
for **one identified, owner-authorized AM6/S922X-J reference board**, attested rc1
build/DT/module and named lawful stream/sink. Proposed bound: at most one
60-second trace for each of steady playback, seek and stop (three traces), using
only already-installed, reviewed instrumentation that exposes queue execution,
latch and last-read events with a common timestamp and generation identity.
Trace register/control events only; pictures/VDIN remain excluded. No new build,
install, register pokes, reset, firmware/module acquisition or security change.
Start only after target identity, exact controls and rollback/ordinary-stop action
are approved. Missing event observability or identity, unexpected effects, or
inability to stop normally aborts the proposal; event timing alone must not be
promoted to physical-read proof. Source/report work is reversible by Git revert;
a playback transition cannot be undone, only stopped. No such run was requested
or performed here.

## Verification and limits

O retains `target-peer.json`, `vendor-peer.json`, `independent-review.json`,
`check_evidence.py`, `evidence-checks.json`, `rdma-checks.json`, baseline/final
command output and `verification.md`. Parent checked peer claims against source;
in particular W:119 closes the peer's missing metadata-bound definition.
Private assertions check arithmetic and source anchors, not hardware behavior.
Hash/citation/link checks and existing offline tests do not validate video.

No compiled ABI, effective registration/flags/DT, hardware address/security/cache
mapping, clock timing, physical latch, safe last-read/drain, wire packets or FEL
precision was verified. Nix/uv build-install matrix remains outside source-only
authority. **Bounded research acceptance only; no runtime correctness claim.**
