# TV-led tunnel format and HDMI transition contract

Bead: `dovi-ko-reverse-eng-c54.16`. Checked: 2026-10-16 UTC.

## Result and scope

**Source-backed transport and adaptation boundaries resolved; integration remains
NO-GO.** Rc1 standard DV intentionally combines an internal **YUV4448** transmitter
configuration with **RGB8/full/BT.2020 signaling**. These are not contradictory
format requests: changing internal configuration to RGB can enable unwanted CSC.
Neither an RGB8 container nor a 10-bit decoded surface establishes represented
Dolby precision or FEL contribution.

Important refinements to [display/provider resolution](mainline-display-provider-resolution.md):

- Player policy, DRM properties, `fmt_para`, core3 mode, AVI fields and measured
  output are distinct states. Persistent `fmt_attr` rebuilding is disabled.
- Vendor and target fractional PLL programming differ. Vendor fallback attempts
  do not retain the first fractional arguments; neither source proves actual rate.
- VSIF construction does not copy every initialized payload byte into registers.
  Legacy DV detection and HDR transition clearing disagree for the selected 4K
  packet. Delayed HDR/PQ/CSC work has no complete output-generation protocol.
- Target terminal connector delegates bus negotiation to DW-HDMI. Ordinary
  YUV→RGB conversion, limited-range policy and mode-derived VSIF are unsuitable
  substitutes for a verified tunnel path.
- Source requests/register updates are not emitted packets, matching pixels,
  physical latch or final read. T1–T4 below retain exact evidence obligations.

Recovery used only `bd show dovi-ko-reverse-eng-c54.15`, `bd show
dovi-ko-reverse-eng-c54.16` and their referenced artifact chains, then related
public source. No other Bead query, prior transcript or unrelated history.
[Intake authority](mainline-source-intake.md) covers source retrieval and local
report commit. Changes reach this report and README, firmware-source, intake,
provider-resolution and retirement-report pointers. No product API/code, callers,
tests, fixtures, config, exports or dependencies change. Private assertions check
source evidence and finite arithmetic, not vendor execution or hardware behavior.

No binaries, builds/install, firmware execution, module loading, devices, register
writes, mounts, security changes, deployment or push. Pictures/VDIN remain deferred.
The experiment specification below is **unapproved**, not an execution plan ready
to run. [Latch/retirement/drain](display-latch-retirement-drain.md) D1–D3 and
[G12 transaction/resources](g12-display-transaction-resources.md) G1–G4 remain intact.

## Frozen identities and coordinates

- **T:** Linux v7.2.11, gregkh/linux `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`.
- **CE:** CoreELEC rc1 `75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af`.
- **C:** common_drivers `4dbe1c27ae176fde4c1cbef7506618fd7f62b976`.
- **X:** CoreELEC/xbmc `4665ec22a4095ede758672c5d199802ce7efe916`, selected by
  the retained rc1 recipe; no player-pin substitution.
- Selection remains AM6/S922X-J, Profile 7 FEL, 3840×2160 at 24000/1001 fps,
  standard TV-led. Reported kernel 5.15.196 and on-disk module SHA-256
  `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`
  are not loaded-byte, effective-config/DT, sink or stream attestations.

Private root **O**: `artifacts/dovi-ko-reverse-eng-c54.16/oracle/`.
`source-aliases.json` maps the following original-source coordinates to exact local
bodies. `reused-sources.json` embeds prior acquisition records; `acquisitions.json`
records new requested/final URLs, UTC times, commands/status, bytes and SHA-256.
Bodies use `<C|X|T>-<source path with / replaced by __>.body`; direct responses
have `container_member: null`. Earlier bodies remain at their indexed locations.
Hashes/Git blobs establish retained integrity/server correspondence, not signatures
or effective-build identity. No vendor source is committed.

| Alias | Repository / source path |
| --- | --- |
| XA / XD / XW / XU | X `xbmc/cores/VideoPlayer/DVDCodecs/Video/AMLCodec.cpp`; `xbmc/windowing/amlogic/{AMLDisplay.cpp,WinSystemAmlogic.cpp}`; `xbmc/utils/AMLUtils.cpp` |
| D / CR / DB | C `drivers/drm/{meson_hdmi.c,meson_crtc.c,meson_drm_bind.c}` |
| A / W / AD / AM | C `drivers/media/enhancement/amdolby_vision/{amdv.c,amdv_hw.c,amdv.h,Makefile}` |
| S / VE / VM / SH / BD / CC | C `drivers/media/enhancement/amvecm/{amcsc.c,amve.c,amvecm.c,set_hdr2_v0.c,bitdepth.c,amcm.c}` |
| EM / VF / R / RM | C `drivers/media/enhancement/Makefile`; `drivers/media/video_sink/video_func.c`; `drivers/media/common/rdma/{rdma.c,rdma_mgr.c}` |
| H / HH / HC / HG / RO / HR | C `drivers/media/vout/hdmitx20/hdmi_tx_main.c`; `hw/{hdmi_tx_hw.c,hw_clk.c,hw_g12a.c,reg_ops.c,hdmi_tx_reg.h}` |
| CM / HS / HM / HP / F / BP / SY / EP / DK | C `drivers/media/vout/hdmitx_common/{hdmitx_common.c,hdmitx_mode_set.c,hdmitx_mode.c,hdmitx_packet.c,hdmitx_format_para.c,hdmitx_boot_parameters.c,hdmitx_sysfs_common.c,hdmitx_edid_parse.c,hdmitx_drm_hook.c}` |
| VI | C `include/linux/amlogic/media/vout/vinfo.h` |
| ME / MH / TV / TE / MV / MI | T `drivers/gpu/drm/meson/{meson_encoder_hdmi.c,meson_dw_hdmi.c,meson_vclk.c,meson_venc.c,meson_vpp.c,meson_viu.c}` |
| DH / DC / BC / BR / DE / HF / HI | T `drivers/gpu/drm/bridge/synopsys/dw-hdmi.c`; `drivers/gpu/drm/bridge/display-connector.c`; `drivers/gpu/drm/display/drm_bridge_connector.c`; `drivers/gpu/drm/{drm_bridge.c,drm_edid.c}`; `drivers/gpu/drm/display/drm_hdmi_helper.c`; `drivers/video/hdmi.c` |

## 1. Player request → actual transmitter configuration

### Policy and properties are separate from pixels

XA:2325–2375 gates Dolby on device support, user settings, Dolby classification and
sink capability; Profile 7 does not take the Profile-5 sink-support exception.
It writes CRTC `dv_enable=1`, selects `dv_ll_policy=0` for intended TV-led or `1`
for player-led/unsupported-sink policy, then requests FEL/MEL enable for the
classified Profile-4/7 FEL case. Ordinary Profile 7 does not take the profile-zero
forced-output block. Support-info `(value & 7)==7` is software state, not hardware
validation (XU:218–237).

XD:1011–1043 maps kernel `dv_cap` RGB4448 capability to TV-led support and LL42212
to player-led support. D:736–825 derives that property from DV block validity,
version/interface and `hdr_priority`; XW:86–115 can offer another LED mode when
stored selection lacks support. **No LL substitution is accepted by this task.**
Runtime settings/capability must be bound before selecting the standard path.

XD:679–724,775–835 property helpers can log failure or return disconnected; numeric
writes use `drmModeObjectSetProperty` when no atomic request exists. They return
void to callers. CR:395–450 calls global Dolby setters immediately; A:14120–14155
assigns enable/policy/LL state. CR:683–711 can reapply LL policy from EOTF at CRTC
enable. Thus these requests are not one acknowledged, immutable pair/settings/
transport transaction.

### Rc1 internal format is YUV4448, not the AVI RGB label

| Decision point | Source behavior and limit |
| --- | --- |
| Candidate lists | D:73–102 standard DV is **YUV4448**, LL is YUV42212. D:218–287 uses list as membership/validation filter, not unconditional programming |
| Actual chooser | D:299–428 starts YUV4448. If `is_amdv_output_dv()` and LL policy zero, selects YUV4448; otherwise LL selects YUV42212, superseding boot color/depth preference. Predicate at D:289–297 excludes HDR10/SDR10/SDR8, not explicitly BYPASS; its name is not active-DV proof |
| Overrides and EOTF | D:1598–1745 can switch preferred standard/LL based on sink and explicit EOTF. D:1840–1940 handles one-shot debugfs override, supported `color_force`, candidate check/chooser, then format construction. Setting color depth enables `color_force`; colorspace alone does not (D:947–965) |
| Mode assembly | D:1932–1936 passes colorspace/depth and **FULL** range. CM:128–140,152–209 and F:72–105 build timing/format; HS:177–223 copies to shared `fmt_para`. HS:264–275 can skip real programming for boot handoff |
| Attribute readback | F:176–222 immediately jumps to `out`, disabling `fmt_attr` rebuild. HS:214–216 calling it does not make attribute text reflect selected format |
| Ready / vinfo | HS:232–250 publishes ready/vinfo. Neither proves successful physical output or emission |

CM:227–235 explicitly repairs boot readback from signaled RGB to internal YUV444
for standard DV because HDMI CSC uses Y444. A:7250–7292 requests standard EOTF and
`RGB_8BIT` only for IPT tunnel; H:1075–1106,1177–1208 changes AVI RGB/full/BT.2020
and packets, not the complete pixel format. Proposed CSC calls there are commented.

FULL in `fmt_para.cr` is not a universal pixel-range setting. Ordinary initialization
programs AVI RGB Q limited and an independently constructed YQ field
(HH:6407–6414,6452–6457); Dolby overwrites signaling later. Preserve internal format,
range arithmetic and signaled range as separate observations.

## 2. Core3 → VPP → HDMI must preserve tunnel bytes

W:3227–3257 sets tunnel UV swap and, for multi-mode/non-LL IPT or tunnel, writes
`operate_mode` or default **5**, described as YCC12 tunneled over RGB8 444. Other
branches/diagnostic overrides differ (W:3054–3101). This is programmer intent—not
recovered tunnel arithmetic, actual selection or FEL precision.

| Stage | Resolved behavior | Preservation obligation |
| --- | --- | --- |
| Post matrix | W:3110–3145,3193–3202 selects LL matrix/DM coefficients or clears standard post-matrix control. G12 enable writes `VPP_MATRIX_CTRL=0` (W:4876–4903,5978–5996); S:3011–3022 can restore backed-up matrix state | Do not equate every disable helper with identity; bind transition and prior state |
| PQ / eye protection | VE:3727–3798 STB bypass preserves sharpness while selecting other bypass enables; cached change detection and mixed direct/RDMA writes exist. `DV_PQ_EP_IPT` schedules update, not immediate disable. VM:2294–2299 and VE:3914–3985 disable POST matrix but can enable/program POST2 according to eye-protection state | Caller comment “bypass” does not prove both matrices off. POST2 physical position/bit effect needs evidence |
| HDR bypass | SH:3199–3282,3860–3919 ordinary G12 VD1 selects identity, no LUT/chroma gain; matrix-only path retains identity input matrix. G12B rev-A OSD exception retains machinery (SH:3181–3195,3716–3759) | Upstream VD/OSD preparation is not automatically a post-core3 tunnel transform |
| Explicit bypass topology | W:4069–4104 distinguishes preblend→VADJ1, EO/OE, and core3→vkeystone bypass. Certification requests differ from ordinary playback (W:4863–4874,6281–6290) | Certification settings cannot stand in for ordinary playback |
| G12 datapath initializer | BD:425–456 selects VD1 10-bit422 input, extends data, configures muxes and initially bypasses Dolby. It does **not** disable HDMI round/dither. BD:269–278 controls a separate VPP dither stage | A “12bit datapath” function name is not end-to-end precision proof |
| HDMI sampler/CSC | HH:145–149,6873–6884 uses fixed YUV444 input plus `fmt_para.cs/cd`. YUV4448→YUV4448 uses mapping `0x09`, identity coefficients and CSC disabled; RGB output enables conversion (HH:6106–6124,6740–6755,6802–6849) | Keep carrier lane mapping; do not introduce YUV→RGB arithmetic merely to obtain RGB signaling |
| HDMI rounding/dither | HH:2297–2335 G12-class 8-bit setup enables 12→10 rounding and 10→8 dithering. HH:5128–5176 dynamic helper uses existing `fmt_para.cd`. HH:6891–6964 conversion can change hardware without replacing `fmt_para` there | No Dolby-specific override of these named registers found in inspected Dolby/PQ/bitdepth callees. Enabled bits alone do not prove corruption: actual sample alignment and register semantics remain T2 |
| Packetizer | HH:6182–6250 selects 8-bit bypass for YUV4448; this bypass is not upstream CSC/filter/dither bypass | Container width is not represented Dolby component precision |

CM disable is no longer an unknown callee: CC:583–686 handles G12's indirect
chroma registers and selected queued/direct writes. It does not close HDMI dither.
S:8852–8855,9187–9256 suppresses ordinary active-Dolby VD1 matrix/HDR processing,
but reload handling occurs before that early exit.

**G12 call-site correction:** `support_multi_core1()` excludes G12 (A:14096–14104),
so VF:5484–5488 is not its Dolby call. VD1 swap runs `amvecm_on_vs` before render
(VF:4116–4143); render calls Dolby even without new VPP settings
(VF:1780–1797,1886–1903). Matrix/PQ latch occurs in VM:2796–2800,2916–2917.
A:13934–13945 selects multi/non-multi processing. Both A:13754–13810 and
A:12828–12879 apply/copy settings, enable Dolby, handle PPS, then request HDMI
packets; late VF:4391–4426 submits RDMA. Eye-protection flags set during
Dolby therefore normally wait for a later PQ latch invocation. Mixed immediate/
queued writes and cache suppression preclude inferring one physical epoch from
CPU order. R:800–813 returns zero without enqueue-error propagation; RM overflow
semantics and D1–D3 remain as reported by the predecessor.

## 3. Fractional timing is a transaction input, not a VIC bit

HM:210–211 and DE:1272–1276 define conventional CTA93: totals **5500×2250**,
297000-kHz nominal pixel clock, 3840×2160 at 24 Hz. Fractional ideal is
`297000000 * 1000 / 1001 = 296703296.703… Hz`; source timing stores **296703 kHz**.
This arithmetic is conditional on the complete timing—not a measured clock.

- XD:575–576,919–936 derives fractional policy from nonintegral requested refresh
  and submits `FRAC_RATE_POLICY`. Same-name, unforced mode switch returns before
  submission (XD:882–884,910–924); actual caller force/state must be captured.
- Boot policy defaults to 1; boot/sysfs can change it (BP:14–18,171–188;
  SY:695–712). Sysfs assignment alone does not immediately reprogram PLL.
- D:1195–1198 marks changed property as modeset. But format assembly uses shared
  old policy (D:1886–1891,1932–1936; CM:191–194); encoder-enable copies new
  connector policy later (D:2040–2041). Hardware independently reads shared policy
  (HC:1054–1068). A changed-policy transaction needs explicit metadata/PLL
  consistency; no observed failure is claimed.
- HM:599–639 rounds timing frequency; CM:921–946 computes TMDS with depth/chroma
  rules. For YUV4448 it retains that pixel rate. HH:701–719 enables scrambling/
  div40 only above 340000 kHz. HS:109–140 leaves `vinfo.frac=0`/TODO and reconstructs
  duration from rounded frequency; neither field attests exact cadence.

| Clock provider | Source-established programming |
| --- | --- |
| Rc1 | HC:646–654,911–1039 selected nominal 8-bit table uses 5940000 kHz / OD1 2 / OD2 1 / OD3 1 / PLL-div5 / VCLK-div2. Eligibility also checks `24hz`-style name and shared policy (HC:1045–1068) |
| G12B rc1 PLL | HC:253–268 dispatches G12A helper. HG:207–223 first attempts `m=0xf7`, fractional `0x8168` versus nominal `0x10000`; fallbacks use fixed `(0x7b,0x18000)` then `(0xf7,0x10000)`. Bounded lock attempts do not return aggregate success. SC2 pixel-measurement loop is not selected G12 (HC:1168–1187) |
| Target | ME:68–116 derives clocks from actual DRM mode. TV:772–800,1091–1131 matches nominal/1000:1001 values with tolerances. TV:883–900 uses fractional **`0x8148`**, not rc1 `0x8168`; analog PLL words also differ (HG:88–123; TV:534–561). TV:567–585 retries lock without local total bound |
| Target PHY | MH:280–286,322–339 compares mode clock against 297000 kHz: 296703 uses lower preset `0x33eb4242`, nominal 297000 uses `0x33eb6262` |

DE:4290–4309,4388–4421,4492–4516 accepts nominal/alternate clock for matched
CTA/HDMI timings. **VIC93 / HDMI VIC3 does not distinguish 24 from 24000/1001.**
Programming differences are not proof either driver satisfies or violates clock
tolerance. T2 requires documented semantics or independently measured rate/jitter.

## 4. Sink admission and exact packet requests

### EDID validity and policy cannot be inferred from callback dispatch

EP:704–913 accepts stored DV lengths: v0 `0x19`; v1 `0x0b` or `0x0e`; v2 **at
least** `0x0b`. Wrong length/version sets diagnostic status after publishing fields.
There are concrete input-boundary defects: raw copy uses `length+1` into
`rawdata[27]` (VI:309–315), before rejection; lengths 27–31 exceed that array.
CTA dispatch does not establish the entire block span within its data-block end
(EP:1889–1903,1984–1989,2045). Header/checksum validation and bypass flags
(EP:81–98,151–232) do not repair these inner bounds. This is source-level failure,
not an executed exploit or claim about the unbound sink.

Physical EDID, forced VSVDB and filtered capability are distinct: EP:2059–2066 can
substitute a block. CM:350–528 implements priority masking: strategy1 zeroes primary
DV at 1/2, while strategy2 independently masks/restores DV/HDR/HLG from secondary
copies. Header comments alone omit this richer policy. D:736–825 gates capability
property separately. H:988–1033,1128–1135 does not reject bad `block_flag`; absent OUI
only conditionally logs. Zeroed capability can resemble version 0 at this callback.
T1 must require bounded, valid standard-DV admission—not capability spoofing.

### VSIF family and bytes

Absent external `V2_4_3`, A:7258–7292 calls installed VSIF provider H:166–173.
AD:9 comments the define out; AM:6–12, EM:3–7 and inspected parent Makefiles supply
no enabling define. Actual compile commands/preprocessed units remain `c54.17`.
`need_send_emp_meta` requires TM2 STB, not G12 (A:1583–1593); it does not guard
every alternate `send_emp` call. No defining provider for alternate wrappers was
found in the indexed inspected bodies. The distinct generic `fresh_tx_emp_pkt`
provider is not proof of that linkage or selected transport.

| Sink fields, standard request | Constructed VSIF |
| --- | --- |
| v0; v1 length `0xe`; v1 length `0xb`, LL capability 0 | H:1027–1106 HDMI OUI **03 0c 00**, length **0x18**. Selected VIC93 adds DB[3]=`0x20`, DB[4]=`3`; other local bytes initially zero |
| v2; v1 length `0xb`, LL capability 1 | H:1128–1208 Dolby OUI **46 d0 00**, length **0x1b**, including standard TV-led. Sink LL capability is **not** LL playback selection |
| v1 short block, LL values 2/3; other unmatched combinations | Parser can retain values that match neither standard packet-family branch. Earlier state/DRM changes may already occur; no universal refusal/result acknowledgment |

Dolby non-L11 DB[3] packs low-latency bit0, DV-signal bit1 and source-DM version
bits5+; DB[4..5] hold effective Tmax-PQ/metadata flags; DB[6..8] auxiliary fields
(H:1135–1170). A:6674–6885 standard preparation sets DV signal, clears LL, and does
not request multi-mode L11. Control-output/sink state is needed for actual bytes;
Profile 7 alone does not supply them. H's general L11 branch extends through DB[12],
but selected standard preparation must not be labeled an observed L11 failure.

Both standard RGB8 branches disable static DRM, request selected VSIF and AVI
BT.2020, RGB, full RGB quantization (H:1075–1094,1177–1198). AVI registers are
independent of CSC/packetizer (HH:5486–5522). `DV_AHEAD` returns before branch AVI
updates, but earlier common code can already clear DRM/change colorimetry
(H:1017–1025,1069–1073,1172–1175); not universally “VSIF-only.”

### Register image and wire image differ

HH:2487–2570 writes OUI, first payload byte and size, then only family-specific
fields. Legacy selected 4K refreshes DB[3..4]; Dolby length27 refreshes DB[3..8].
**Initialized software zeros in remaining bytes are not copied/cleared.** HDR10+
can write the same bank's longer tail. Earlier payload can therefore survive in
registers; emitted tail semantics/reset state remain unobserved. This is not proof
of a malformed packet on the selected sink.

The writer then enables auto-transmission (`DATAUTO0[3]=1`, `DATAUTO1=0`,
`DATAUTO2=0x10`, `PACKET_TX_EN[4]=1`). An already enabled update has no inspected
whole-packet latch barrier. These values do not prove cadence or atomic emission.
RO:225–274 performs selected DWC byte writes; per-register access is not a packet
transaction. HP:12–40 excludes checksum from helper input. Vendor setter ignores
HB[0]/HB[1] for VSIF; no software checksum calculation there establishes generated
wire header/checksum validity.

Clear operations differ (HH:2499–2508,2554–2570,2587–2606,5470–5512):

- Vendor NULL clears auto bit, size, OUI and all 24 payload registers, but not TX
  enable bit4 in that branch. Disable-vendor only changes auto controls and sets
  TX bit4; it does not zero payload.
- DRM NULL zeros two header/26 payload bytes and clears auto/TX enables.
- `CONF_CLR_DV_VS10_SIG` only clears Dolby payload0 bit1 when Dolby OUI matches.
- `CONF_CLR_AVI_PACKET` clears VIC/selected HDMI-VIC/ISA fields, not complete AVI.

## 5. Transition and cancellation contract

| Event / owner | Source-established action | Required resolution, not inferred outcome |
| --- | --- | --- |
| Enter/refresh DV — A/H | Current settings select EOTF/transport; H holds `edid_spinlock`, checks BIST/ready/chip, publishes bookkeeping and packet/AVI writes | Validate sink, bind immutable settings/format/clock generation; callback void/ready/current state is not acceptance or emission |
| DV→ordinary SDR — A/H | A:7333–7395 first eligible call sends NULL EOTF with `signal_sdr=false`; final clear at sixth eligible invocation after counter reaches 5 sends `true`. Legacy 4K retains length5 HDMI VIC3; Dolby family sends zero-DV-signal length27 VSIF | Counts are invocations, not physical frames. Restore destination AVI and pixel transforms together; do not indiscriminately disable required HDMI-VIC VSIF |
| DV→HLG/HDR10+/CUVA/PrimeSL — A/H | Classified frame paths request immediate NULL EOTF/SDR restore (A:7333–7359) | Intermediate clear does not prove destination packet activation |
| DV→HDR10 — A/H/HH | Static HDR callback clears DV only when `hdmitx_dv_en` detects it (H:726–734). HH:2440–2470 requires payload low bits 2/3 even for legacy OUI; constructed legacy 4K `0x20` has low bits 0 | Concrete detector/constructor mismatch. Other writers may clear later; require explicit legacy-family transition handling, not claimed observed coexistence |
| HDR→SDR delayed worker — H | H:582–621 sends **enabled zero DRM**, sleeps 1500 ms, may clear vendor packet if `hdr_status_pos==4`, updates software/uevent. It does **not** disable DRM after sleep | Worker lacks ready/generation and callback spinlock/mode mutex. Old work can overwrite successor requests; source-supported interleavings, not observed race |
| Mute / dynamic CSC — H/HH | H:535–550,569–579 queues delayed unmute; HH:887–901,5557–5572 applies pending AVI/CSC at different counters | Cancel/invalidate old-generation mute/CSC state. Sleep/counters are not measured frame or packet boundaries |
| Mode/HPD disable — HS/H | HS:442–508,728–800 uses mode mutex, ready/PHY/vinfo/EDID cleanup. H:191–198 `clear_pkt` calls DRM NULL, DV NULL, HDR10+ NULL, then partial AVI clear | HDR/unmute work is not joined there; BIST/3D can bypass clears. Final HDR10+ NULL ordinarily clears retained exit VSIF. No generic EMP clear. PHY-off is not last packet/pixel acknowledgment |
| Suspend/shutdown — H | Early-suspend output-disable and PM suspend/shutdown are different branches (H:225–258,3298–3374,4152–4244) | Bind effective branch; neither substitute for whole-generation drain |
| Unbind/remove — DK/DB/D/H | H:4081–4107 unhooks DRM before synchronous HDR/unmute cancellation and workqueue destruction. DK:339–391 conditionally component-deletes; DB:63–107 dispatches HDMI teardown; D:2764–2781 exits HDCP and destroys connector/encoder | D teardown does not unregister HPD callback installed at D:2699–2702. CM:268–282 keeps callback storage independent. No complete ingress/rearm exclusion proved; retain callback owner with c54.9 |

Legacy SDR restore requests limited RGB; Dolby-family restore requests default RGB
(H:1111–1124,1251–1267). `CLR_AVI_BT2020` recomputes colorimetry using mode and
`colormetry`, not universal BT.709 (HH:5982–6050). HDR10+ callback and HDR worker
lack the VSIF callback's lock; some HDR-work scheduling precedes ready rejection
(H:640–689,1276–1339). `hdr_status_pos=4` can survive a later DV request and trigger
vendor clear when old worker wakes. Packet owner must serialize these writers.

Generic EMP is not a safe fallback: H:1575–1707 NULL does not stop it; allocation
`number+0x1f` does not reserve `number*32` records plus alignment; final-loop tests
are unreachable; inspected body lacks retained DMA ownership/drain. Count/address
writes (HH:5541–5556) do not acknowledge consumption. These are alternate-source
limits, not evidence selected G12 DV invokes that callback. Any effective
`V2_4_3` requires defining wrapper/link evidence and a separate lifetime review.

## 6. Smallest target adaptation boundary

**Reuse Meson encoder bridge ↔ DW-HDMI owner, joined to core3/output transaction.**
No second MMIO writer, wholesale vendor transplant, LL substitute or generic HDR
property can satisfy this contract. This identifies a seam, not an approved API or
implementation backlog.

1. **Negotiation:** ME:267–301 accepts only YUV8/UYVY8/420-8 and fixes max-bpc 8–8
   (ME:453). DC:137–237 delegates terminal negotiation to preceding DW-HDMI; BR
   recursively tries candidates (BR:1070–1153,1191–1249). DH:2656–2763 offers RGB888
   before ordinary non-420 alternatives; RGB output accepts YUV8 input
   (DH:2785–2823). Bind actual carrier format and prohibit silent conversion
   fallback for a tunnel transaction. Do not infer selected format from list alone.
2. **Pixel preservation:** ME:187–245 and TE:1520–1552 set component map/format
   controls; selected VENC table also requests filter control `0x1000`
   (TE:693–732,1325–1330). DH:1083–1169,2193–2206 inserts CSC for YUV↔RGB,
   subsampling and RGB limited range. MH:759–773 fixes input encoding 709;
   DE:6033–6041 makes matched VIC93 default RGB limited, including fractional mode.
   Ordinary RGB AVI uses no colorimetry, unlike vendor BT.2020
   (DH:1777–1839). Resolve every post-core3 lane/bit/range/filter operation—not just
   advertise RGB. Existing OSD matrix is a different upstream owner
   (MI:424–434); Dolby bypass initialization remains MV:105–106, MI:494–495.
3. **Clock:** retain ME→TV owner and bind complete adjusted timing/PLL outcome.
   Account fractional-sensitive PHY and lock/fallback differences above; do not
   copy magic constants without physical semantics.
4. **Packets:** DH:1904–1955 uses HDMI-VIC/3D typed helper, not arbitrary Dolby
   VSIF. DE:7531–7567 can succeed for no-4K/no-3D, yielding length4 empty-format
   HDMI VSIF; absent `has_hdmi_infoframe` fails before old auto-VSIF is disabled.
   Selected eligible timing requests HDMI VIC3 length5—not DV length24/27
   (HI:552–579,611–650). Define complete packet images/tails and explicit
   replace/retain/clear semantics under the existing owner.
5. **Static HDR and lifecycle:** DH:1958–1999 disables DRM transmission before
   metadata extraction when supported; missing metadata leaves it disabled.
   HF:26–79 logs unsupported sink EOTF but copies fields rather than rejecting it.
   HDMI-only setup invokes packets; DVI skips them (DH:2324–2335). Mode, power and
   HPD use DW mutex (DH:2965–3008,3085–3110); power-on sets `bridge_is_on` before
   setup and ignores setup return (DH:2397–2405). Power-off disables PHY without
   explicit packet-image clearing (DH:2408–2416). Target HPD callback mutex is real
   CPU exclusion (BR:1486–1519), not physical packet/pixel/drain acknowledgment.

Required conceptual transaction: sink/EDID generation + stream/access-unit identity
+ both surfaces/settings + complete core3/VPP carrier state + adjusted clock +
AVI/VSIF/DRM state. Validate/reserve before effects; reject unsupported standard
transport; invalidate old generation and exclude rearm before joining workers and
changing output. Acceptance, register programming, physical activation, packet
emission and final-read retirement must remain distinct outcomes. No timeout or
software Boolean may silently convert failed activation/drain to success.

## 7. Remaining evidence and separately gated experiment

Assigned to **Steve Hay**; reconciliation `c54.5` receives these obligations.
Research acceptance is not closure of any integration gate.

| Gap | Exact missing evidence / owner |
| --- | --- |
| **T1 — selected identity/admission** | `c54.17`: actual board revision, loaded code/config/DT and player, compiler/preprocessor record including `V2_4_3`; exact stream hash/track/AU/FEL identity; raw EDID checksum/hash and parsed DV block, connection chain, overrides/priority and user TV-led policy. Bind requested and applied format/mode/current settings; no LL fallback or spoofing |
| **T2 — bit-exact carrier and clock** | `c54.5` transport follow-up, coupled to `c54.19`: legal register/packing semantics or correlated core3/pre-transmitter/wire sample evidence; downstream rounding/dither/POST2/filter behavior; actual 24000/1001 clock/cadence and lock/fallback disposition. RGB8 is container, not precision proof |
| **T3 — packets and transition integrity** | `c54.5` transport follow-up: actual full AVI/VSIF/DRM header/checksum/payload/tails/cadence, source settings mapping, transition clear/retain and first/last packet-pixel association. Need sink-version branch and old/new generation observations, not a DV logo or register readback alone |
| **T4 — cancellation/failure** | `c54.5` transport follow-up with `c54.9` callback exclusion and `c54.19` D1–D3: old HDR/unmute/CSC/PQ/EMP work cannot affect successor; modeset/HPD/suspend/unbind failure has explicit state and drain acknowledgment. `c54.18` retains control-output validity; no duplicate serializer or decoder ownership |

### Bounded proposal, not approval

Prerequisites missing: named owned reference device/board; exact installed stack,
sink and lawful stream; permission for playback/capture; identified analyzer and
calibration/capabilities; lawful access to unencrypted samples or supplier-approved
observation point; exact read-only instrumentation and capture commands. **No HDCP
bypass, protected extraction or security-policy change.** If packet/pixel observation
requires any of those, stop and obtain a different lawful evidence route.

Once prerequisites exist, request one durable approval naming target identities,
commands, source-selection rule and these bounds:

- At most **three traces**, each **≤60 seconds and ≤64 MiB** of packet/state/event
  records; optional at most **two 3840×2160 RGB8 carrier frames per trace**
  (≤24,883,200 bytes/frame), only if lawful capture and analyzer precision permit.
  No full firmware/image dump, installation, module load, arbitrary MMIO writes,
  firmware update or target-kernel port trial.
- Trace A: stable selected reference TV-led playback; record complete timing,
  applied format/core3/PQ/HDMI state and full packet images with timestamps.
- Trace B: reference SDR→selected DV→SDR at the same connection; identify first/last
  packets/pixels and pending work. HDR10/HDR10+ predecessors require separately
  named lawful content and an explicitly approved replacement trace—not extra runs.
- Trace C: one approved reference 24↔24000/1001 modeset **or** one ordinary stop/
  reconnect transition, chosen in approval. Do not combine fault injections or
  unbind/suspend experiments under this bound.
- Correlate requested state, register programming, analyzer packet timestamps and
  pixel generation. Declare clock units, timestamp uncertainty, dropped records
  and sampling points. Compare a known lawful tunnel sample/reference only if
  available; screenshots/TV logos cannot establish byte equality or FEL benefit.
- Abort on identity/scope mismatch, unsupported standard output, LL fallback,
  protected-access need, analyzer overflow, lost timing correlation, unexpected
  mode, crash, thermal/power fault or evidence of stale-generation writes. A failed
  trace remains failed evidence; no auto-retry or inferred pass.
- Return reference playback to prior ordinary state using approved normal controls;
  preserve logs before any reset. Physical playback effects cannot be undone;
  no destructive rollback. Close decision with capture hashes/provenance, exact
  observations, uncertainty and unresolved predicates. Broader experiments need
  fresh approval.

This proposal tests transport only. Without legal pre/post-tunnel observations and
an exact known reference, even perfect packet capture cannot prove FEL contribution.
D1–D3 last-read/drain experiments remain separate; do not infer surface retirement
from output capture.

## Verification and disposition

O contains acquisition scripts/manifests, `source-aliases.json`,
`reused-sources.json`, tool versions, source search/fetch evidence, read-only peer
reports and `check_evidence.py`. Fresh checks bind all cited bodies to retained
SHA-256/size and applicable C/X tree blobs, check citation bounds/local links and
record report hashes. Finite assertions cover timing arithmetic, transition-call
count, legacy detector mismatch, EDID copy bounds and stale payload-tail model.
They are **not** kernel execution, a packet conformance suite or hardware proof.

Peer leads were checked against sources; parent closed missing bitdepth/CM,
priority-mask and DRM-unbind callees. No generic PQ-disable or terminal-bridge
absence claim remains. Default VSIF selection is source-conditional; generated
build evidence, alternate EMP wrappers and actual state remain explicit gaps.

Existing offline tests and shell/TOML/diff checks are recorded in O
`verification.md`; Nix/uv build-install matrix and hardware tests were not run.
Only authored reports/pointers are committed. Source-only research acceptance;
**integration, physical transport integrity and FEL equivalence remain NO-GO.**
