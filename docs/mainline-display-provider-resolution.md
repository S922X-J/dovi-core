# Dolby display, HDMI and lifetime provider resolution

Bead: `dovi-ko-reverse-eng-c54.4`. Checked: 2026-10-16 UTC.

## Result and scope

**Concrete providers and mismatches recovered; no port-readiness or physical
latch/retirement pass.** Rc1 binds the applicable G12 Dolby path, video/RDMA
submission, VPU resources and **hdmitx20** TV-led signaling. The pinned target
provides DRM atomic state, DMA/GEM/fences, a 10-bit compressed VD1 consumer,
VENC/vblank, shared power/reset/clock providers and DW-HDMI. It does **not** supply
the required paired-surface/composer/settings transaction in the inspected Meson
driver. Dolby-named target registers are used for bypass, not a Dolby composer.

The smallest candidate is integration with those existing owners—not a second
register writer, generic HDR property or whole vendor-tree transplant. Source
also exposes non-equivalent completion events and ordinary HDMI transforms that
must not be applied blindly to tunneled data. `c54.14`–`c54.16` own the remaining
programming/resource join, physical lifetime contract and TV-led transport work.
All block reconciliation `c54.5`; creating them is not a feasibility pass.
[G12 transaction/resource follow-up](g12-display-transaction-resources.md),
`c54.14`, now resolves programming order, shared ownership, conditional power
and concrete RDMA word/descriptor mismatch. G1–G4 remain required contracts,
not implemented providers or physical latch/retirement proof.
[Latch/retirement/drain follow-up](display-latch-retirement-drain.md), `c54.15`,
traces provider/keeper returns, actual DRM DMA/PRIME release and teardown/error
paths. D1–D3 preserve unresolved physical acknowledgments; related Fuchsia protocol
and software completion do not supply S922X-J final-read proof. Experiment remains
separately gated and unexecuted.
[TV-led tunnel/transition follow-up](tv-led-tunnel-transition-contract.md), `c54.16`,
resolves internal YUV4448 versus RGB8 signaling, player/DRM format selection,
fractional PLL differences, partial packet writes and generation-unbound workers.
It corrects the G12 call site below: VD1 render invokes Dolby; the cited
`support_multi_core1()` branch is not selected on G12. Target terminal negotiation
and packet helpers are now resolved. T1–T4 retain identity and physical transport
obligations; no bit-exact tunnel or FEL pass follows.

Recovery used only `bd show dovi-ko-reverse-eng-c54.3`, `bd show
dovi-ko-reverse-eng-c54.4` and referenced artifacts, then related public source
references. No prior transcripts or unrelated Bead history. The
[intake authority](mainline-source-intake.md) covers related source retrieval and
local task-owned report commits. Changes: this report and pointers in README,
firmware sources, source intake and historical display contract. No product code,
callers, tests, fixtures, configuration, exports, dependencies or interfaces change.
No binaries, vendor execution, builds/install, modules, devices, mounts, deployment
or push. Pictures and VDIN remain deferred.

## Frozen evidence and coordinates

[Baseline](mainline-target-baseline.md) unchanged: Linux v7.2.11
`a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`, ARM64 defconfig, AM6 DTS; same S922X-J,
Profile 7 FEL, 3840×2160 at 24000/1001 fps, standard TV-led output. Reference:
user-reported rc1 `75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af`, kernel 5.15.196,
on-disk module SHA-256
`f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`.
Loaded bytes, effective DT/config, exact stream/sink and playback remain unattested.

- **C**: CoreELEC/common_drivers `4dbe1c27ae176fde4c1cbef7506618fd7f62b976`.
- **T**: gregkh/linux `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`.
- **O**: `artifacts/dovi-ko-reverse-eng-c54.4/oracle/`. Direct text/API bodies:
  `<C|T>-<source path with / replaced by __>.body`. `acquisitions.json` records
  exact requested/final URL, UTC interval, command, status, bytes and SHA-256;
  `container_member: null` means no archive. Tool versions retained separately.
- A/W/V below reuse `rc1-c-...body` in `artifacts/dovi-ko-reverse-eng-c54.1/oracle/`.
  Their exact rc1/nightly equality is established by the
  [effective-source stack](rc1-effective-source-stack.md), not assumed for the
  whole stack. Target DTS includes reuse `T-...body` in `c54.3/oracle/`; T2/R5
  remain `T2.body`/`R5-expanded.body` in `dovi-ko-reverse-eng-ujf/oracle/`.

| Alias | Exact source path at C or T |
| --- | --- |
| A / W / V | C `drivers/media/enhancement/amdolby_vision/amdv.c`, sibling `amdv_hw.c`; C `drivers/media/video_sink/video.c` |
| VF / VH | C `drivers/media/video_sink/video_func.c`, sibling `video_hw.c` |
| R / RM | C `drivers/media/common/rdma/rdma.c`, sibling `rdma_mgr.c` |
| VP / VC / IO | C `drivers/media/common/vpu/vpu.c`, sibling `vpu_ctrl.h`; C `drivers/media/common/arch/registers/register_map.c` |
| H / HH / HS | C `drivers/media/vout/hdmitx20/hdmi_tx_main.c`, `hw/hdmi_tx_hw.c`; C `drivers/media/vout/hdmitx_common/hdmitx_mode_set.c` |
| CD / CB | C `arch/arm64/boot/dts/amlogic/mesong12b.dtsi`, sibling `g12b_a311d_w400_linux.dts` |
| TD / TG / TB | T `arch/arm64/boot/dts/amlogic/meson-g12-common.dtsi`, sibling `meson-g12.dtsi`, sibling `meson-g12b-w400.dtsi` |
| MD / MC / MO / MR | T `drivers/gpu/drm/meson/meson_drv.c`, siblings `meson_crtc.c`, `meson_overlay.c`, `meson_rdma.c` |
| ME / MH / MV / MI | T sibling `meson_encoder_hdmi.c`, `meson_dw_hdmi.c`, `meson_vpp.c`, `meson_viu.c` |
| AH / GA / AS / AT | T `drivers/gpu/drm/drm_atomic_helper.c`, siblings `drm_gem_atomic_helper.c`, `drm_atomic_state_helper.c`, `drm_atomic.c` |
| FB / GF / EV / VB | T sibling `drm_framebuffer.c`, `drm_gem_framebuffer_helper.c`, `drm_file.c`, `drm_vblank.c` |
| DH / PW / CK / RS | T `drivers/gpu/drm/bridge/synopsys/dw-hdmi.c`, `drivers/pmdomain/amlogic/meson-ee-pwrc.c`, `drivers/clk/meson/g12a.c`, `drivers/reset/amlogic/reset-meson.c` |

Coordinates below refer to those unmodified source bodies, not generated code.
`citation-sources.json` indexes aliases for offline range checking.

## Board binding and shared resources

### Rc1 source candidates, not identification of installed DTB

The acquired AM6B 4-GiB candidate includes AM6B 2-GiB → AM6 2-GiB → W400 Linux
and CoreELEC G12B common sources. Rev-A additionally includes
`coreelec_g12b_a_common.dtsi`; its lines 1–4 replace RDMA compatible rev-B with
rev-A. `C-board-include-paths.json` retains the complete **quoted local include**
closure of this candidate, including both variants. It is not all preprocessor
header expansion or proof of board RAM/revision. `c54.6` retains effective-DTB
identity; no physical board variant was selected by filename.

CB:460–466 declares `amlogic, dolby_vision_g12a`, even on this G12B candidate.
A:18000–18028 maps G12A/G12B compatible aliases to the G12 implementation.
CD:1150–1187 selects `amlogic, amhdmitx-g12b`; H:111–138 binds that in hdmitx20.
Thus hdmitx21's rc1/nightly delta is not this selected source provider.
R5:6502,6568,6764 enables VSYNC RDMA, vout serve and Dolby; R5:7053 disables
ZAPPER_CUT. These are configuration seeds, not compiled-branch attestation.

| Resource | Rc1 provider | Target provider / preservation boundary |
| --- | --- | --- |
| VCBUS/HIU and register units | CD:1418–1432 `codec_io` maps VCBUS `0xff900000` and HIU `0xff63c000`; IO:218–219,696–718,839–895 binds/maps, shifts word register offsets by two and sets shared bases | TD:2161–2169 provides VPU/HHI resources, IRQ 3 and canvas; MD:216–242 maps VPU and HHI regmap. Same physical base does not authorize competing MMIO writers |
| Whole VPU clocks/power/reset | CD:373–393 declares VPU/VAPB clock consumers and level 8 request; VP:2485–2528 selects G12B resource tables | TG:366–383 attaches HDMI, VPU and simplefb to shared VPU domain; TD:1625–1669 supplies eleven resets and VPU/VAPB clocks with assigned 666666666/250000000-Hz requests. PW:359–428 sequences power/isolation/memory/reset/clocks; requests are not measured rates |
| Dolby memories | VH:14162–14167 registers Dolby consumers; VP:730–824 serializes memory switches; VC:264–307 maps core3/core1a/core2 and prime RAM into HHI memory-power fields | PW:162–167,280–282 covers whole VPU memory registers; no equivalent independent Dolby client in inspected DRM. Preserve ownership and isolation, not just bit values |
| Reset/boot handoff | W:370–440 contains G12 local core reset sequence, distinct from whole-domain reset | RS:20–26,53–60,71–91 binds AXG reset to Meson parameters/MMIO; PW:438–489 acquires exclusive reset array and accounts boot-enabled clocks with ALWAYS_ON domain flag. A Dolby client must not reset active OSD/HDMI |
| HDMI resources/clocks | CD:1150–1187 selects transmitter resources; H G12B match uses hdmitx20 hardware/clock helpers | TD:201–221 supplies IRQ 57, named resets and clocks; TB:267–277 enables HPD/DDC, supply and connector link; MH:599–634,699–738 owns transmitter memory/reset/supply/clocks |

Target HDMI reset names must retain their **literal mapping**: TD:205–208 lists
`hdmitx` against `RESET_HDMITX_PHY`, and `hdmitx_phy` against `RESET_HDMITX`.
Do not silently correct names based on intuition. CK:766–843 exposes HDMI PLL
state read-only/uncached because display code directly controls it; target
`meson_vclk.c:902–1131` programs mux/divider/gate paths. Resource adaptation is
not exclusively `clk_set_rate` calls.

**Power-off correction:** a call to `dv_mem_power_off` is not immediate memory
gating. VH:745–774 only schedules flags/count under `DV_PWR`; without that define,
this body does not enqueue power-off. VH:154 sets delay count 2; VH:11535–11584
processes pending flags later, and VF:4471–4473 schedules work. This is a work
count, not proven two-frame latency or read-complete acknowledgment. Power-on
cancels pending flag and calls VPU owner (VH:776–808). Effective define and
quiescence remain `c54.14/.15` obligations; generated build proof is `c54.6`.

Rc1 deltas remain relevant: retained C `amcsc.c:90,640–697` has
`limit_8bit_hdr10=true`, DV policy coupling and zero-initialized `hdr_mode`;
`amcsc_pip.c:1272–1371` retains guards/forced conversion removed nightly. C DRM
lacks nightly's added policy properties; C AO-clock source lacks nightly's added
IGNORE_UNUSED flags. Do not import nightly fallback/power behavior. Their exact
bodies/diff remain in the effective-source inventory; neither HDR default alone
proves selected standard-DV pixels are quantized.

## G12 settings and surface-to-core programming

The [decode resolution](mainline-decode-provider-resolution.md) owns producer and
BL/EL identity. Display must preserve both surfaces, compression/scatter pages,
crop, precision and access domain; target VD1 FBC support is not a pair join.

- **Core1:** W:3446–3715 selects multi settings, suppresses unsupported core1b,
  and passes 27 DM, 173 composer and 1280 LUT words to core1a. G12 is not a
  multi-core1 chip (A:14096–14104). W:1543–1715 derives BL/EL/half-size controls,
  resets/powers/ungates and configures geometry. W:1756–1860 writes bypass, changed
  DM/composer words (all on reset), program-done, then LUT when required; endian
  mode reverses each four-word group. Program-done write is not observed latch.
- **Core2:** W:2713–2944,3716–3746 supplies graphics geometry, 24 DM and 1280 LUT
  words, change/reset/enable policy. It is graphics processing, not second FEL
  decode. Preserve OSD ownership and blend ordering.
- **Core3:** W:3195–3320,3750–3801 uses output geometry, mode and metadata.
  Tunnel sets UV swap; multi/non-LL IPT/tunnel branch selects override or mode 5.
  Metadata size check does not turn oversize into success: it logs instead of
  updating accepted-size metadata, while later program-done still executes.
  `c54.7` owns complete control-output bounds.
- **Routing:** W:6000–6029 selects G12 Dolby routing and disables conflicting HDR;
  W:6290–6375 requests bypass/core/clock/memory teardown. Helpers' conditional
  semantics above matter; CPU call order is not a synchronous hardware drain.

Target MO:675–716,754–832 supplies one VD1 Amlogic FBC 8/10-bit consumer. Primary
OSD ARM AFBC is a different path. Complete Meson source directory and state
structures provide no paired BL/EL/settings object or composer/DM/LUT programmer.
MV:105–106 writes `DOLBY_PATH_CTRL=0xf`; MI:494–495 also sets bypass bits. Register
constants and hardware presence therefore cannot stand in for missing provider.
`c54.14` must bind smallest transaction/resource seam; `c54.13` owns producer/export.

## Submission, latch and retirement are different events

### Rc1 register queue and frame return

VF:5166–5250 performs early work then toggles frames; VF:5484–5488 calls Dolby
processing, and VF:5581 invokes late processing. VF:790–802 calls
`amdolby_vision_process` and updates setting; VF:4391–4426 submits RDMA in late
processing. A:13754–13764 applies new tables then copies them into current
settings; A:7209–7300 builds HDMI requests from current settings. This closes the
software chain, not a frame-atomic hardware transaction.

[VSYNC wrapper](https://raw.githubusercontent.com/CoreELEC/common_drivers/4dbe1c27ae176fde4c1cbef7506618fd7f62b976/drivers/media/common/rdma/rdma.c)
R:800–813 queues through `rdma_write_reg` when enabled/valid, otherwise writes
VCBUS directly, and returns zero without propagating enqueue failure.
A:1088–1118 similarly returns zero after invalid VPP selection. RM:1349–1431
returns failure for zero table size, but on **overflow writes all pending entries
directly to VCBUS**, resets counts and queues the new entry. A zero high-level
return cannot mean accepted atomic batch, VSYNC-only execution or completed latch.

R:278–432 handles first configuration, mode changes, watchdog and force-rearm;
forced setup can set software `rdma_done` itself. RM:673–748 separately reads
hardware channel status, invokes callback and clears IRQ; R:516–546 callback
rearms and sets software done. RM:751–759 stop disables trigger, without a final
surface-read acknowledgment. A real register-engine status exists; it is not
physical composer/display last-read proof. G12B revision-dependent line-trigger
handling also exists (R:434–453); actual revision/DT is unverified.

V:3587–3616 compares current RDMA/display pointers, defers current frame or returns
it according to mode, and drains deferred entries when RDMA disabled.
VF:2696–2719 returns deferred frames in early processing, except thread/over-field
cases. `rendered=true` is assigned in software before return, not a hardware
completion read. V:966–986 returns BL and conditionally invokes Dolby return;
A:5112–5182 detaches pair under lock then returns EL outside it. These are concrete
ownership paths—not a blanket leak/race finding or proof all readers have stopped.

### Target atomic and DMA providers

| Event / provider | Exact semantics and limit |
| --- | --- |
| Incoming readiness | AH:2837–2849 defaults GEM planes to prepare-fb; GA:110–177 combines explicit fence with reservation fences using KERNEL versus WRITE usage. AH:1834–1863 waits incoming fences. This can preserve producer readiness, but no producer supplies the missing paired contract |
| Atomic flush | MC:204–226 captures event and sets OSD/VD1 commit flags. MD:61–79 selects helper commit/tail and dispatches VENC IRQ. Flags mean pending programming, not completed latch |
| IRQ and event | MC:313–404,637–671 writes cached registers, clears flags, reports vblank and sends event. VB:1147–1165 uses vblank count/time; EV:744–754 completes attached software completion. CPU ordering does not prove corresponding pixels latched |
| `hw_done` / cleanup | AH:2013–2030 orders modeset/planes, fake-vblank helper, hw_done, vblank wait, cleanup; AH:2729–2759 signals hw_done. AH:1883–1926 skips some cases and warns/returns on 1000-ms vblank timeout. Timeout is not successful hardware quiescence |
| Target RDMA | MR:14–19 explicitly has no RDMA IRQ handling. MR:91–134 appends **and immediately writes** MMIO, then arms VSYNC replay. Used by OSD ARM AFBC, not a Dolby queue. MR:48–88 stop/free has no inspected busy/idle acknowledgment |
| Old framebuffer references | AH:3202–3214 cleanup calls optional cleanup hook, not FB destruction. AT:200–258,325–340 clears plane states; AS:350–360,397–408 gets/puts FB; FB:827–841 invokes destroy at final reference; GF:100–110 drops GEM refs. These software lifetimes are real, not an automatic last-read fence for EL/scatter pages/settings |
| Disable/unbind | MO:726–746 disables video interfaces/blend; ME:254–265 stops HDMI routing/encoders. MD:392–417 releases canvas, unregisters/shuts down DRM, frees IRQ and components. This does not describe cancellation/drain of a missing paired Dolby pipeline |

[Target RDMA source](https://raw.githubusercontent.com/gregkh/linux/a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea/drivers/gpu/drm/meson/meson_rdma.c)
also needs offset-unit review before reuse: offset increments for each `u32`,
while capacity/end arithmetic uses two-word descriptor size (MR:22,94–100,125–126).
No runtime overrun is asserted here. It is not a demonstrated drop-in queue for
1280-word LUT loads; `c54.14` must reconcile sizing and ordering.

## TV-led HDMI: callback resolved, tunnel integrity not assumed

H:166–173 installs `hdmitx_set_vsif_pkt`; H:3577–3578 assigns vout device and
H:4004 initializes common vout. HS:535–546 attaches that device to validated
vinfo. A:7209–7300 chooses standard `EOTF_T_DOLBYVISION`, with `RGB_8BIT` for
IPT_TUNNEL; LL chooses separate settings/EOTF. The retained header comments out
`V2_4_3` and local Dolby Makefile does not define it, but effective global defines
remain build provenance. The call-site EMP alternative is not proof G12 uses EMP.

H:945–1273 checks BIST, ready state and chip generation. Missing DV OUI in the
shown check only logs conditionally; do not describe it as unconditional rejection.
Sink DV version/length/capability chooses packet family:

- Version 0, version 1 length `0xe`, or version 1 length `0xb` without LL:
  HDMI OUI bytes `03 0c 00`, DV payload length `0x18`; eligible 4K modes include
  HDMI VIC field. 24-Hz VIC does not prove fractional 24000/1001 clock policy.
- Version 2 or version 1 length `0xb` with LL capability: Dolby OUI bytes
  `46 d0 00`, length `0x1b`, **including standard TV-led output**. Sink LL capability
  is not selection of LL playback.
- Standard RGB8 branch disables DRM static-HDR packet, programs VSIF and requests
  AVI BT.2020, RGB indication and full RGB quantization.

HH:2487–2570 writes packet registers and automatic-transmission enables, not an
acknowledged emitted packet or measured cadence. Dolby branch copies DB[3..8];
software L11 construction can extend beyond that. A:6674–6726,6779–6818 does not
request L11 for the inspected current multi-mode standard branch; no selected-case
failure inferred from that other-path mismatch.

**Signaling is not pixel configuration.** H's RGB8 callback changes AVI, not the
whole packetizer/clock/depth path. HH:145,6059–6250 uses fixed YUV444 input and
`fmt_para.cs/cd`, enabling CSC when formats differ; HH:2255–2335 has depth-dependent
rounding/dither behavior. HS:315–342 parses requested format attributes separately.
Core3 mode-5/UV-swap source comments describe YCC12 tunneling over RGB8, not measured
component arithmetic or FEL precision. Setting actual HDMI RGB format merely from
`RGB_8BIT` callback enum can introduce conversion over tunneled bytes.

Target ME:267–301 accepts only 8-bit YUV bus formats. DH:2803–2875 permits RGB8
output from YUV8 input, but ordinary CSC/range conversion (DH:1083–1169) is not
bit-exact tunnel handling. MH:759–773 fixes input encoding to 709 and enables G12A
static-DRM infoframes. DH:1904–1992 builds mode-derived HDMI VIC/3D VSIF and separate
static HDR infoframe; it is not an arbitrary Dolby signaling provider. Neither
8-bit bus/container nor 10-bit compressed input alone establishes reconstructed
precision. `c54.16` owns format-selection/override/clock/packet contract and minimum
adaptation seam, with actual sink/stream evidence still outstanding.

### Transitions and cancellation

A:7333–7407 delays ordinary DV→SDR clear using a counter (`MAX_TRANSITION_DELAY=5`,
A:305); other HDR-family transitions differ. These are call counts, not proved
physical frame counts. H may retain HDMI 4K VSIF or send zero-signal Dolby VSIF
rather than disable all vendor packets. Destination bookkeeping can advance even
without callback; neither last format nor ready flag acknowledges wire output.

HS:442–482 detaches capability/vinfo association, optionally clears ready/disables
PHY, clears packets/EDID, disables HDCP and cancels CED work; HS:780–800 applies
this on plugout. H:582–621 has delayed HDR work that can clear packets; H:4092–4107
cancels workers on removal. Common output-disable is therefore concrete—not an
unknown helper—but no inspected whole-chain generation-safe cancellation or
packet-to-surface final-read acknowledgment follows. `c54.15/.16` must join these
owners through seek, stop, missed VSYNC, modeset, hotplug, suspend and errors.

## D01–D09 and shared boundary disposition

“Reuse” identifies a primitive, not drop-in equivalence. Absence is bounded to the
inspected pinned Meson implementation, not every Linux driver or future port.

| Edge | Rc1 provider | Target classification / resolving owner |
| --- | --- | --- |
| D01 frame/policy → settings | A control/current settings and VF frame selection | **Missing pair/settings join**; `c54.14`, decode identity `c54.13`, output bounds `c54.7` |
| D02 composer/DM/LUT | W G12 core1a counts/order/EL controls | **Missing programmer**, reuse mapped VPU under existing owner; `c54.14` |
| D03 graphics → core2 | W graphics tables, OSD size/blend | **Adapt OSD ownership; missing Dolby core2**; `c54.14` |
| D04 output → core3 | W output mode/metadata/geometry | **Missing core3 transaction/transport join**; `c54.14/.16` |
| D05 routing/resources | IO, VP, VH and W G12 routing/reset | **Reuse shared domain/MMIO/clock/reset primitives; adapt arbitration**; `c54.14` |
| D06 submission/latch | VF/R/RM queue and hardware RDMA IRQ | **Adapt, not equivalent:** MC events and MR replay lack matching paired physical-latch acknowledgment; `c54.15` |
| D07 sink/policy | A policy, H sink DV-version packet family | **Missing selected Dolby policy/format seam**, ordinary EDID/HDR not equivalent; `c54.16` |
| D08 HDMI | H/HH/HS packet/pixel/mode providers | **Reuse transmitter substrate; missing verified tunnel/packet generation contract**; `c54.16` |
| D09 drain/retire | V/VF pair return; R/RM stop; VH power; HS disable | **Local mechanisms exist, whole-chain final-read/drain unknown**; `c54.15`, decode `c54.13`, callbacks `c54.9` |

| Boundary | Required preservation, not new implemented API |
| --- | --- |
| DB-FRAME | One playback generation/access unit through BL/EL/RPU/control/output; FIFO/PTS/pointer equality alone insufficient |
| DB-SURFACE | Both layouts/crop/chroma/precision/security and all scatter-referenced storage; one header GEM does not own every implicit reader |
| DB-READY | Decode/aux writes visible before control/composer; input fence, borrowed metadata lifetime and paired readiness separate |
| DB-LATCH | Matching pair, composer/DM/LUT, graphics/output mode and packet generation at identified transition; queue/current/vblank not substitutes |
| DB-RETIRE | Release exactly once after last software reference **and** final decoder/composer/display read; settings and EL retained too |
| DB-DRAIN | Invalidate old generation, exclude/cancel/drain queued registers, readers and packet workers before release/power-off; failure cannot become success by timeout |

## Follow-ups, verification and limits

Assigned to **Steve Hay**, under source-only authority; no implementation backlog
or execution approval implied:

- `c54.14`: exact G12 register/resource/transaction seam, target OSD/VPU ownership,
  conditional power gating and RDMA size/order suitability.
- `c54.15`: complete software retirement/cancel paths plus lawful hardware contract
  for latch, last read and stop. Where source cannot resolve physical semantics,
  prepare bounded separately approved experiment specification—not guessed timing.
- `c54.16`: selected format provenance, core3→VPP→transmitter transforms, fractional
  clock, sink-dependent VSIF/AVI and transition integrity; source request versus
  emitted packet/pixel remains explicit.
- Existing `c54.6/.7/.9/.13` keep build identity, control bounds, callback exclusion
  and paired decode/precision responsibilities. No duplicate transfer of those tasks.

O `evidence-checks.json`: **112 successful text/API responses**, 49 C tree-blob
matches, 36 target directory-blob matches, 12 target contents-API equalities,
183 prior acquisition/inventory hashes and seven intake files checked. One guessed
old reset path returned 404 and is excluded. Directory discovery located the
actual `drivers/reset/amlogic/` implementation; no pin substitution or retry loop.
Hashes/Git IDs prove retained integrity/server correspondence, not signatures.

O retains `target-peer.json`, `vendor-peer.json`, `citation-sources.json`,
`report-checks.json`, `independent-review.json`, `final-checks.txt` and
`verification.md`. Parent closed peer leads for vinfo/output-disable, reset and
GEM/FB/event helpers; peer conclusions were checked against primary source.
Offline checks validate reports and existing synthetic tools, not timing/video.

**Research closeout only.** Nix/uv build-install matrix, compiled ABI, effective
DT/config, loaded bytes, exact stream/sink, lawful hardware access, physical latch,
last read, wire packets and FEL/reference-picture precision remain **NOT VERIFIED**.
[Port planning remains NO-GO](mainline-integration-feasibility.md), now with named
provider mismatches and resolving work rather than unsupported absence claims.
