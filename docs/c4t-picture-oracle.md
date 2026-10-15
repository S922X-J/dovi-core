# Picture oracle: qualify AM6B+ loopback first

Bead: `dovi-ko-reverse-eng-c4t`. Source investigation: 2026-10-15.

## Recommendation and decisions

**First qualify VDIN memory loopback on the available AM6B+, before buying HDMI
capture gear or building a module emulator.** The pinned driver has selectable
video/VPP writeback routes and memory capture code. It does **not** establish
that a route exposes the pre-display FEL reconstruction on this device. First
resolve installed-stack identity and tap accessibility; then measure one paired,
FEL-discriminating picture experiment under separate approval.

Prefer a verified post-composer, pre-display-mapping tap if one can be located.
Otherwise use a fixed HDR10 output-mapped loopback as a **coarse picture reference**,
not as raw reconstructed 12-bit pixels. If no safe, useful memory route exists,
borrow suitable HDMI capture equipment and qualify that later output boundary.
Do not begin with another isolated arithmetic exam: [6m3](6m3-composition-case.md)
already checked 36 post-sampling intermediate samples, not captured pictures.

User reports **AM6B+ connected to a DV-capable television**, believes working FEL
is available, and has **no capture hardware**. This establishes reported access,
not measured FEL contribution. Installed CoreELEC/module/firmware/player versions,
television model/settings and lawful paired media remain unknown. No device was
contacted. The acquired 5.15/Amlogic-no pairing remains a candidate, not this
user's proven running reference; historical Amlogic-ng is not interchangeable.

**Result:** actionable source-only feasibility finding. No picture oracle yet.

## Trusted premise and success criterion

Adopt the user's premise: for **supported valid inputs on a matching
driver/firmware/hardware stack**, `dovi.ko` contributes correct behavior. This is
an accepted research assumption, not newly measured correctness, a standalone
software compositor, malformed-input safety, portability or performance proof.
Preserve all [ABI](lrs-image-abi.md), [lifecycle](4mk-parser-lifecycle.md),
[partial-output](w0i-process-contract.md) and [bounds](r8x-header-bounds.md) findings.

Success becomes **reference equivalence at a named boundary**: reproducibly pair
BL, EL, RPU and state with captured reference samples; compare a portable path at
that same stage, geometry, format and precision with tolerances fixed before the
comparison. Establish FEL influence independently of the DV indicator. Agreement
with this trusted reference supports the admitted subset; it is not universal or
normative conformance. An 8-bit or output-mapped reference cannot resolve discarded
precision or prove an earlier reconstruction stage.

## Responsibility map

The arrows below describe source interfaces, not a measured timing diagram.

```text
player/demux [installed implementation unpinned]
  -> paired coded BL/EL + auxiliary metadata
  -> HEVC driver + decoder firmware/hardware -> separate decoded layer surfaces
  -> video driver -> Dolby video cores -> VPP/output encoding -> HDMI -> TV
             |               ^
             RPU -> dovi parser -> composer/DM metadata
                          -> multi_control_path -> registers/LUTs/signaling
```

| Part | Evidence-backed role | Boundary still unresolved |
| --- | --- | --- |
| Player/demux | Must supply coded layers, metadata and presentation order; no installed player trace here | Exact demux/framing, seek/reset behavior and source-to-frame association |
| HEVC driver, firmware, decoder | `vh265.c` publishes compressed/scatter or double-write surfaces with crop, dimensions, bit-depth and PTS; loads HEVC microcode, including TEE/local branches [S4] | Actual microcode bytes/version and device mode; CPU readability of full-precision layers; secure-memory state |
| `dovi.ko` parser | Prior static work maps RPU-to-composer/DM byte outputs, counts/errors and state [S1] | Complete serializer semantics and safe callable ABI; these bytes are not spatial pixels |
| Module control callback | `m_dovi_setting_s` accepts metadata, geometry, output/sink parameters; returns composer/DM register sets, LUTs and signaling [S2] | Nested ABI and full algorithms not recovered; header contract is not a proof of every module operation |
| Open Dolby/video driver | Pairs BL/EL, invokes parser/control, selects output policy, applies settings with VSYNC register writes [S2–S5] | Actual frame/latch latency and error recovery; PTS checking can be disabled |
| Dolby video blocks | Source programs composer enable, half-size mode, CSC/CVM bypass, 173 composer words and LUT ports; core2 handles graphics settings and core3 selects output modes [S3] | Pixel arithmetic, precision, internal taps and order within cores need measurement/documentation; core1 output is not automatically raw pre-DM composition |
| VDIN / GE2D | VDIN can route writeback to memory; GE2D screenshot path copies a displayed layer's canvas [S6–S9] | Which tap includes FEL; conversion/scaling/packing; capture synchronization |
| HDMI / TV | Core3 selects output and supplies metadata; sink-led transport leaves further display processing downstream [S3] | Actual link format, sink transform and capture-device behavior; no physical-output capture inspected |

Isolated module execution could yield useful metadata/state/control-table oracles
once ABI, harness and execution gates are met. Its exposed control interface has
no paired BL/EL pixel-plane buffers and returns settings, not a reconstructed
frame. Do not expect module emulation alone to supply pictures. The source-backed
picture routes here require the physical video pipeline; replacing that pipeline
in software is separate implementation work, not a way to assume its answer.

## Ranked observation boundaries

Rank reflects useful picture evidence attainable next, with pre-display precision
preferred **when demonstrably accessible**. All formats below are source contracts
or unknowns, not measurements on the user's device. Each route must use the
identity/state record and paired-input experiment below.

### 1. VDIN loopback to memory — preferred qualification route

**Producer → consumer:** video/VPP writeback → VIU input mux → VDIN conversion,
write-memory engine and buffer → CPU/capture client. Source exposes `VIDEO`,
`WB0_VD1`, `WB0_POST_BLEND` and `WB0_VPP` selections [S6]. These names do not
establish placement relative to composer, core1 DM, core3, OSD or output matrices.
Do not call `VD1` “post-FEL” without evidence.

**Samples:** `VIDEO` and post-blend report YUV444 input; VPP takes current output
color format. V4L2 advertises NV12/NV21 variants and UYVY; its `depth=12` for NV12
means storage bits per pixel, **not 12-bit components**. Normal V4L2 mode forces
8-bit in `vdin_set_bitdepth`; another path maps requested 12-bit to 10-bit, with
further mode-dependent restrictions [S7]. Range, transfer, matrix, chroma siting,
packing, stride, crop and exact geometry must be established for each capture.
Capture can downscale; do not infer native coded resolution from file dimensions.

**Access:** G12B match data enables two VDIN instances but sets detunnel capabilities
to zero [S7]. Newer-chip tunnel commands are not evidence of G12B support. V4L2
probe requires DT `v4l_support_en`; base `mesong12b.dtsi` disables both VDIN nodes
and lacks that property, but board overrides/live DT are not established [S10].
The previously recovered candidate config enables VDIN/VIUIN, disables the TVIN
debug-file option, and contains no pipeline-dump enable entry [S11]. Thus debug
commands being present in source does not prove dump code is active. A DT/kernel
change, if necessary, is **outside this investigation and needs new approval**.

**Synchronization:** retain BL/EL POC/PTS, exact RPU, parser instance/reset history,
control generation and VSYNC/capture sequence. Debug multi-frame dump follows
`put_frame_cnt`/`last_last_vfe`, not encoded-frame identity; it includes polling
without a timeout. Single-buffer dump does not itself prove producer ownership
or a coherent snapshot [S8]. Prefer a proven bounded, owned-buffer capture path;
V4L2 lifecycle also needs review, including its stop callback's DMA TODO. Do not
ship a command that assumes userspace timeout safely cancels kernel work.

**FEL test / blocker:** same BL/RPU with neutral versus nonneutral EL must change
this tap reproducibly while neutral repeats match. Unknown tap ordering, live
interface availability, buffer lifetime and lost precision are exact blockers.
If the tap is after DM, label it output-mapped; if before composition, reject it
as a picture oracle. Existing AM6B+ plus local capture storage/client could suffice;
no capture card needed, but no working capture path is currently demonstrated.

### 2. HDMI capture — fallback output reference

**Producer → consumer:** core3/VPP/HDMI transmitter → external receiver/capture →
host samples. Source distinguishes 12-bit IPT, RGB8-tunneled DV, HDR10 RGB10 PQ,
SDR modes, and multi-mode sink-led YCC12 tunneled over RGB8 [S3]. These are core
operating modes, not guarantees about captured HDMI samples. Fixed HDR10 is the
simplest initial non-tunneled proposal; it validates that output mode, not native
DV signaling or raw pre-display composition.

Need a borrowed/purchased capture device proven to retain the selected resolution,
frame rate, bit depth, chroma, range and metadata, plus suitable storage and an
unchanged sink/EDID arrangement. Ordinary RGB capture of a DV tunnel cannot be
assumed to contain decoded colors. Reject silent tone mapping, chroma conversion,
compression or bit truncation for any claim requiring the lost information. Do
not bypass HDCP or secure paths; stop if lawful unprotected capture is unavailable.

Pair capture frame IDs/latency and recorded link signaling with coded POC/PTS,
RPU and settings. Use the same EL differential and neutral repeats; lock output
mode/EDID and compare identical pixels, not TV overlays. **Blockers:** no gear,
unknown link/capture transformation and no calibrated frame association. Confidence
is high that this is a later boundary, not that an unspecified card will work.

### 3. Direct post-composer, pre-DM pixels — best oracle, unlocated tap

**Producer → consumer:** internal composer output → downstream DM/CSC. Desired
samples would isolate FEL reconstruction from display mapping, but no reviewed
callback, DMA surface or readback API exposes this boundary. Internal component
format, bit depth, range, chroma geometry and quantization are unestablished.
Core1 contains both composer and DM controls [S2–S3]; its output CRC is not a
composer frame buffer [S12]. Do not invent a CPU-addressable surface.

Requires hardware documentation or a verified routing/readback facility and its
frame-latch/ownership contract. A VDIN selection qualifies here only after proving
placement and full sample preservation. Pair input/state as above and use localized
EL-only changes to establish sampling/geometry. **Blocker:** existence and access,
not another scalar arithmetic derivation. If located, promote above routes 1–2;
otherwise defer rather than patching unknown registers or assuming a debug bus.

### Supporting observations — useful, not substitutes for pictures

| Boundary | Producer/consumer, samples and access | Pairing/discriminator and exact gap |
| --- | --- | --- |
| Coded BL/EL/RPU and decoded layers | Player → HEVC decoder → video driver; metadata aux buffers and separate layer surfaces. Decoder publishes PTS, dimensions/crops, 8/9/10-bit flags; noncompressed branch resets bitdepth to 8, while compressed/scatter storage needs correct decoding [S4–S5] | Preserve coded hashes, POC/PTS, RPU bytes and reset history; show BL unchanged and EL changed. Needed input truth, not composed output. Range/siting/stride, full-precision accessibility and firmware remain device-specific gaps |
| Parser calls/results and generated controls | RPU → module parser → control callback → register/LUT writer. Byte counts, errors, context and fixed arrays; no pixel geometry despite width/height inputs [S1–S3] | Trace reset/reuse, errors, output lengths and frame/latch IDs. EL pixels may change while RPU/tables stay identical: table equality cannot prove FEL contribution. Isolated execution separately gated by ABI/harness/safety |
| Hardware CRCs | Core1 BL/CSC and core3 input/output CSC → debug register reader; scalar 32-bit fingerprints, no reconstructible geometry/sample values [S12] | Aligned repeats and EL-on/off differences can screen pipeline activity; different CRC alone cannot identify cause. Polynomial, coverage, timing and collision limits unresolved. CRC is neither picture capture nor correctness proof |
| `amvideocap` / screenshot | Displayed layer canvas → GE2D conversion/scaling → client; `ext_get_cur_video_frame` returns layer 0 buffer/canvas [S9] | Can help inspect BL/input geometry. No evidence it reads hardware-composed FEL output; buffer lifetime, conversion and precision also need checking. Reject as full picture reference unless tap location proven |
| Television view / camera | HDMI → TV mapping/panel → eyes or camera; TV/camera precision, tone map and geometry unknown | User's existing TV can show a strong EL-only pattern as preflight. Indicator or photograph does not supply calibrated reference sample values. No camera/measurement gear established; cannot close numerical oracle gate |

## Smallest next experiment and gates

These are proposals, not commands or execution approval. No approved paired encoded
media exists in current evidence; the private 6m3 post-sampling planes are not a
valid encoded stream or a shortcut around spatial/chroma reconstruction.

1. **Inventory first, no purchase or software change.** Under separately scoped
   read-only device approval, record actual device/board/RAM revision, boot source,
   DTB hash/live VDIN status and `v4l_support_en`, CoreELEC release/build, kernel
   config/image hash, loaded module hash, driver revision/patches, HEVC firmware
   identity/hash and TEE/local mode, Kodi/player/demux versions/settings. Record TV
   model/firmware/input/picture mode, EDID/link mode, resolution/rate, DV policy,
   FEL/composer flags, scaling/PQ/OSD and capture-interface availability. Bind exact
   device and allowed files/commands before access; no discovery scan or module load.
   **Go:** reproducible stack and lawful nonsecure observation route identified.
   **No-go:** unknown target, unresolved unsafe integration, missing interface or
   protected buffers. Identify whether route needs a new DT/kernel proposal.
2. **Cheapest contribution preflight, if lawful owned media already exists.** Select
   a known FEL-discriminating interval and repeat identical playback with a supported,
   reversible FEL-enabled/disabled setting, keeping output mode fixed. Use TV view
   and, if safely available, aligned core CRCs. Source `enable_fel` can clear EL
   participation; certification mode changes that logic [S5]. This is a diagnostic,
   not a pure EL-only experiment: controls/pipeline can change too. If differences
   cannot be isolated from output-mode, metadata or timing changes, result is
   inconclusive. No pattern identified locally; do not assume any DV movie suffices.
3. **Smallest picture qualification.** Separately admit or author two short valid
   profile-7/FEL sequences with identical decoded BL, RPU and declared state, differing
   only in EL: neutral residual versus a coarse positive/negative patch safely inside
   output clipping limits. Use large flat patches first, not subtle 12-bit gradients
   that an 8-bit tap can erase. Decode-check actual encoded planes and metadata,
   spatial/chroma alignment and nonzero contribution before admission; do not infer
   reachability from 6m3 arrays. Both streams repeat the patch over several frames to
   absorb known pipeline latency, with explicit frame markers/POC association.
4. **Capture neutral/change/neutral under fixed conditions.** Proposed initial bound:
   three playback trials, at most 16 accepted frames each, one selected tap and one
   fixed output mode. Final approval must bind exact assets/hashes, geometry/rate,
   memory/file/time limits and supported stop/restore procedure. Discard warm-up
   frames only by a rule frozen before capture. Record raw samples plus format,
   stride/crop/range/colorimetry, capture sequence, source frame and full metadata/
   controls. Repeated neutral pictures must match bit-exactly at the admitted digital
   boundary; unexplained dither or nonrepeatability stops this exact-oracle proposal,
   rather than introducing post-hoc tolerance. Require reproducible localized EL
   effect exceeding quantization/noise while unchanged regions behave as predicted.
   First qualify capture, then compare a portable implementation with independently
   frozen stage-specific tolerances. Never equate “EL changed something” with full
   FEL correctness.

If route 1 cannot capture the changed picture safely, stop that experiment and
scope route 2 with borrowed equipment. If neither can be qualified, retain controls/
CRCs as diagnostics and pursue a documented tap—not an assumed picture oracle.

Approval must name Bead, exact device and installed stack, lawful input hashes,
commands/tools, observation boundary, output paths and limits, reversible settings,
verification and stop conditions. Stop on provenance drift, unsafe ABI/state,
protected memory, unstable playback, missing/ambiguous frames, unexpected conversion,
resource overrun or inability to stop DMA safely. Restore saved settings through a
verified supported path; no flashing, security override, force-load, remote probing,
unapproved patch/deployment or destructive rollback. User's access statement grants
none of those actions.

## Evidence coordinates and provenance

Source prefixes below are private selected regular members of previously acquired
archives, byte-verified on extraction; line numbers refer to unmodified full files:

- `C` = common_drivers `8a89a9aae1cb7c7993cc20b943491af435b31801`, archive SHA-256
  `6bd236f539c53d54a83b126d418780f9cb19732ed08645fb08b05a0bf21ffb28`.
- `M` = media_modules-aml `c15aebb1ac93028d0aceadf8f35dda2204d33424`, archive SHA-256
  `8ffaeae0d206a14d5577fed398576a636a79248ba5f12b85a65a16114697ccfa`.
- Private root: `artifacts/dovi-ko-reverse-eng-c4t/oracle/`; `sources/<repository>/`
  preserves member paths. `source-provenance.json` retains hashes, archive/member,
  original URL/retrieval reference, local derivation UTC, tools and rights.
  [8wj](8wj-acquisition.md) retains original acquisition evidence; no URLs were
  newly fetched or source revisions updated in this task.

| ID | Exact source/report coordinates |
| --- | --- |
| S1 | [Process contract](w0i-process-contract.md), wrapper/callback sections; [image ABI](lrs-image-abi.md), callback layout; `C/drivers/media/enhancement/amdolby_vision/amdv.h:1088–1138` |
| S2 | `C/drivers/media/enhancement/amdolby_vision/amdv.h:449–577`; `amdv.c:11090–11248` in same directory |
| S3 | Same directory `amdv_hw.c:1543–1617,1756–1860,2105–2147,2980–3090,3220–3315,3446–3656`; setting structs and callers distinguish metadata/register programming from video processing |
| S4 | `M/drivers/frame_provider/decoder/h265/vh265.c:7790–7828,9810–9844,10170–10242,10245–10375,15379–15423` |
| S5 | `C/drivers/media/enhancement/amdolby_vision/amdv.c:9834–9954,11368–11410,16003–16007`; `C/drivers/media/video_sink/video.c:2993–3030` |
| S6 | `C/drivers/media/vin/tvin/viu/viuin.c:215–310,540–774,862–894` |
| S7 | `C/drivers/media/vin/tvin/vdin/vdin_drv.c:5739–5745`; `vdin_ctl.c:4889–5012`; `vdin_v4l2_if.c:92–122,2055–2185`; `C/drivers/media/enhancement/amdolby_vision/amdv.c:12024–12044,16013–16038` |
| S8 | `C/drivers/media/vin/tvin/vdin/vdin_debug.c:979–1114,1116–1212`; `vdin_v4l2_if.c:1733–1747` |
| S9 | `C/drivers/media/video_sink/amvideocap.c:213–224,265–295,368–466`; `video.c:1592–1650` |
| S10 | `C/drivers/media/vin/tvin/vdin/vdin_drv.c:6202–6203,6525–6529`; `vdin/Makefile:11–29`; `C/arch/arm64/boot/dts/amlogic/mesong12b.dtsi:1284–1320` (base only, not effective board DT) |
| S11 | Existing `artifacts/lrs/evidence/kernel.config:6798–6808,7051`; entire-file search found no `CONFIG_AMLOGIC_ENABLE_VIDEO_PIPELINE_DUMP_DATA`; [lrs](lrs-image-abi.md) records config extraction. Capture implementation remains conditional on actual build, not merely source presence |
| S12 | `C/drivers/media/enhancement/amdolby_vision/amdv.c:12046–12105,15311–15380`; `amdv_hw.c:2144–2147,3309–3312` |

Predecessor provenance SHA-256
`844102628adc614ed1c1bd1edab7b5a6aa22d895a9b1074905c72bbec630187a`
and all 42 records matched before edits. Four 8wj source archives matched their
published local hashes. Current tracked pointers intentionally evolve separately.
No restricted ISO/ETSI/patent expression or vendor binaries are sent to review;
peer review covers authored reasoning, while parent verifies source coordinates.
Shared source/model-family limits remain; source review is not independent runtime
corroboration. Copied source, configs, provenance and evidence stay ignored/private;
existing notices and unresolved national-exception/patent/redistribution limits
remain unchanged.

Baseline/final offline project matrix, local-link/hash checks and scoped review
are recorded in private `verification.md` and Bead closeout. No new runtime tool,
harness, test corpus or vendor execution was needed. Existing kernel-CRC tests
validate tooling only. The [plan](../.pi/plans/2026-10-15-c4t-picture-oracle-plan.md)
records the exact matrix.

A qualified oracle would unblock differential reconstruction on unrelated chips;
it would not solve dual decode, spatial sampling, synchronization, output-mode
support or real-time budgets. After offline reference agreement, separately measure
throughput, latency, memory/bandwidth and thermals at a named resolution/rate.
