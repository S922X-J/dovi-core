# Paired decode, firmware and surface provider resolution

Bead: `dovi-ko-reverse-eng-c54.3`. Checked: 2026-10-16 UTC.

## Result and scope

**Source providers resolved far enough to identify concrete missing mechanisms;
not a port-readiness or playback pass.** The selected AM6 source inherits the
G12A decoder binding. That target driver has no registered HEVC codec, permits
one active session, and exports 8-bit NV12 from its 10-bit VP9 reference path.
Its HEVC-named engine is not an H.265 codec implementation. Conversely, target
DRM already accepts Amlogic compressed 10-bit video surfaces: absence of a usable
paired decode/export/composer join must not be called absence of all target
high-precision display support.

Rc1 sources now identify Kodi submission policy, paired stream decoder creation,
shared-ring/context scheduling, firmware-status layer switches, firmware loader
branches and concrete allocation/return providers. Startup source explicitly
selects a local firmware candidate for pre-SC2 serial IDs. Exact proprietary
`libamcodec` implementation, selected firmware payload/rights, and end-to-end
paired precision/lifetime remain unresolved. Follow-ups `c54.11`–`c54.13` resolve
these mechanisms; they do not authorize implementation or turn gaps into passes.

Recovery used only `bd show dovi-ko-reverse-eng-c54.2`, `bd show
dovi-ko-reverse-eng-c54.3` and referenced artifacts, then related public source
references. No prior transcripts or unrelated Bead history. The
[intake authority](mainline-source-intake.md) covers related source retrieval and
local authored-report commits. No binary acquisition, vendor execution, builds,
install, modules, devices, filesystem mounts, deployment or push occurred.
Pictures and VDIN remain deferred.

Changes are this report and pointers in README, firmware sources, source intake
and the historical decode contract. No product code, callers, tests, fixtures,
config, exports, dependencies or public interfaces change. Private integrity
checks reuse the prior acquisition/check pattern; existing offline tests do not
exercise HEVC, firmware or hardware.

## Subsequent submission/recovery resolution

[`c54.11` submission/recovery](libamcodec-submission-recovery.md) closes the
upstream retry path: false requeues the same message, despite XP's stale comment.
FIFO/opposite-layer pairing still lacks AU identity. Inner errors can become
outer true; EAGAIN repeats PTS check-in; completion on helper call100 still resets
and returns false. Local reset/output-queue EOF do not prove whole-chain drain.
Exact proprietary library/header acquisition remains L1; static-inspection scope
is prepared, but separate approval is still required. L2–L4 retain pairing,
transactional submission and generation recovery obligations. Earlier forward
references below describe the original c54.3 boundary, not unresolved caller
searches or a completed library/syscall join.

## Subsequent firmware/access resolution

[`c54.12` firmware identity/access](hevc-firmware-identity-access.md) binds the
selected pack blob to a change record declaring `0.4.222-ga808511`, not parsed
package/member or installed identity. It resolves cache/CPU/format selection,
initialization versus run-time fallback, numeric TEE selectors and independent
stream-security dependencies. Applicable pack rights remain unproved despite a
separate linux-firmware grant for named files. F1–F3 retain exact member bytes,
supplier terms/provisioning and installed branch/security evidence. A bounded
static acquisition proposal is unapproved; earlier firmware references below
are the c54.3 boundary, not authority to download or load firmware.

## Subsequent paired surface/context resolution

[`c54.13` paired HEVC/surface route](paired-hevc-surface-route.md) traces firmware
statuses, RPM/POC/reference state, context timeout-to-valid behavior, both layers'
compressed storage and target import constraints. Allocator owner drops, optional
fences and local reset do not prove all-reader retirement. A versioned public
HEVC patch offers single-stream codec source, not G12A registration or paired
precision-preserving exports. P1–P4 retain missing codec/context, pair readiness,
surface-domain and failure-aware drain obligations. Earlier references below
are the original search boundary, not a completed compatibility/lifetime proof.

## Frozen identities and evidence coordinates

[Baseline](mainline-target-baseline.md) unchanged: Linux v7.2.11
`a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`, ARM64 defconfig, AM6 DTS; same
S922X-J, Profile 7 FEL, 3840×2160 at 24000/1001 fps, standard TV-led output.
Reference remains user-reported rc1, kernel 5.15.196, with reported on-disk module
SHA-256 `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`.
Loaded bytes, exact stream/sink and operating behavior are not attested.

| Key | Repository / immutable revision |
| --- | --- |
| T | gregkh/linux `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`, previously corroborated against official stable refs |
| CE | CoreELEC/CoreELEC `75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af` |
| M | CoreELEC/media_modules-aml `c15aebb1ac93028d0aceadf8f35dda2204d33424` |
| C | CoreELEC/common_drivers `4dbe1c27ae176fde4c1cbef7506618fd7f62b976` |
| X | CoreELEC/xbmc `4665ec22a4095ede758672c5d199802ce7efe916`, selected CE project Kodi recipe:5–11 |

Private root **O**: `artifacts/dovi-ko-reverse-eng-c54.3/oracle/`.
`acquisitions.json` records URL, final URL, UTC times, command/tool provenance,
repository/revision/path, size and SHA-256. Raw bodies use
`<key>-<path with / replaced by __>.body`; `container_member: null` means direct
text/API responses. `X-tree.body` and `T-vdec-directory.body` retain inventories.
Old CE/M/C complete trees and reused source anchors remain in
`artifacts/dovi-ko-reverse-eng-c54.1/oracle/`; T1/T2/R1–R5 and original identity
proof remain in `artifacts/dovi-ko-reverse-eng-ujf/oracle/`.

Abbreviations below always refer to these pinned paths, not generated sources:

| Alias | Exact source path |
| --- | --- |
| XP | X `xbmc/cores/VideoPlayer/DVDCodecs/Video/DVDVideoCodecAmlogic.cpp` |
| XA | X sibling `AMLCodec.cpp` |
| XB | X `xbmc/utils/BitstreamConverter.cpp` |
| XD | X `xbmc/cores/VideoPlayer/DVDDemuxers/DVDDemuxFFmpeg.cpp` |
| AS | M `drivers/stream_input/amports/amstream.c` |
| VD / IN / AV | M `drivers/frame_provider/decoder/utils/{vdec.c,vdec_input.c,amvdec.c}` |
| H | M `drivers/frame_provider/decoder/h265/vh265.c`, reused `media-...body` in c54.1 |
| FD / FT | M `drivers/common/firmware/{firmware_drv.c,firmware_type.c}` |
| A / V / D | C `drivers/media/enhancement/amdolby_vision/amdv.c`, `include/linux/amlogic/media/vfm/vframe.h`, `drivers/media/video_sink/video.c`; reused `rc1-c-...body` in c54.1 |
| TD/filename | T `drivers/staging/media/meson/vdec/filename` |
| TO | T `drivers/gpu/drm/meson/meson_overlay.c` |
| TL | CE `projects/Amlogic-ce/packages/linux-drivers/amlogic/opentee_linuxdriver/scripts/tee-loader.sh` |

[Effective-source inventory](rc1-effective-source-stack.md) establishes no selected
M patches and byte equality for H/A/V/D. This permits rc1 source citations, not
installed-build equivalence. CE tree/package precedence selects project-local
Kodi and libamcodec recipes. The selected project Kodi patch files change
libdvd/upnp and FileExtensionProvider, not XP/XA/XB/XD; recipe post-unpack:18–27
changes splash/CMake text. Full generated application/dependency identity is
still `c54.6` work. Do not substitute global Kodi recipe patches or another
libamcodec revision.

## Player input: recovered policy, explicit library boundary

### Demux, pairing and NAL organization

XD:2052–2176 recognizes dual video streams, associates Dolby configuration with
BL and marks BL/EL roles; it can synthesize Profile 7 configuration when the
expected EL stream lacks side data. XD:1344–1345 copies role flags into packets.
These are demux policy decisions, not proof of stream contents or FEL contribution.

XP:554–714 handles dual-track packets by comparing the incoming layer flag with
**the front** of `m_packages`. The saved tuple contains data, size and layer flag,
not PTS/DTS or access-unit identity. Opposite layers are passed to XB with BL
first; otherwise the packet is copied and queued. Successful decoder acceptance
pops the saved packet. The combined packet is submitted with the **current
incoming packet's** timestamps (XP:692).

XB:821–934 emits BL NALs first, then EL data. RPU NAL type 62 is retained or
processed by configured libdovi policy; other EL NALs are wrapped as type 63
unless conversion removes enhancement data. XB:1528–1575 emits `00 00 01 7e 01`
before those EL payloads and a four-byte start code for type 62. This is concrete
coded-stream organization, not two independent raw-frame submissions. Single-track
input uses the other converter path (XP:607–625; XB:600 onward).

**Bounded concern:** FIFO/opposite-layer matching does not itself establish
access-unit equality across packet loss, duplicate layers, conversion failure or
seek. No unconditional mismatch/leak claim: upstream ordering and error callers
must be traced. XP:768–799 clears pending packets and metadata sequencing on
reset; its codec-specific bitstream reset switch names VVC/H.264, not HEVC.
This is not a complete proof of HEVC/RPU state reset. `c54.11` owns caller closure
and safe recovery; module framing/reset stays with `c54.10`.

### FEL selects stream mode, not the default frame mode

XA:2320–2375 defaults to `STREAM_TYPE_FRAME`, then checks device support, user
DV disable, stream HDR type and sink support/profile. When DV is enabled it sets
`gcodec.dv_enable`; Profile 4/7 classified as FEL selects `STREAM_TYPE_STREAM`
and requests FEL/MEL enable policy. XA:2343–2349 selects LL disable for the
TV-led branch. XP:347–355's Profile 4/7-to-8.1 conversion is explicitly gated on
`AML_S5`, not this G12B selection; do not apply that branch to S922X-J. Device,
user, sink and FEL-classification predicates still mean “Profile 7 source” alone
does not prove the selected playback path preserves FEL.

XA:262–289 copies generic parameters including `dv_enable` to `codec_para_t`;
XA:2474–2499 calls `codec_init`. XA:686–695 checks in nonzero microsecond PTS;
XA:747–819 sends bytes through `codec_write`, retaining unwritten bytes on
EAGAIN. XA:2774–2921 applies buffer-level backpressure and bounded outer retry,
with reset on its loop limit. These facts do not prove all errors mean zero
accepted bytes or that callers retry without loss; `c54.11` must reconcile the
return value, partial writes and queue ownership. XA:2721–2772 pauses/resets the
library and refeeds headers; this does not establish kernel/display quiescence.

**Exact missing seam:** CE
`projects/Amlogic-ce/packages/multimedia/libamcodec/package.mk:5–23` selects
`libamcodec-aarch64-d28bf07facc8727de52ba1f70c1362f9e19adc25.tar.xz`, declares
SHA-256 `53134b39125ac5c3d4338cde57c6ec444154628fe17dc1a808a98ef171b2914e`,
labels it **proprietary**, and copies prebuilt library/sysroot contents. That
recipe coordinate is not a verified public source commit or acquired archive
hash. Searches did not establish exact matching implementation source. No binary
archive was fetched. Kodi's dynamic calls cannot prove which node/ioctl the
selected library uses. In particular, the kernel's `amstream_dves_hevc` path below
is a concrete candidate, **not a closed player-to-node identity join**. `c54.11`
requires matching authorized source or separately approved static artifact/header
inspection; an old public libamcodec implementation is not a substitute.

## Paired HEVC scheduler and borrowed metadata

AS:374–387 defines `amstream_dves_hevc` with HEVC, scheduled and dual-decoder
flags. AS:1556–1580 creates a primary and, for non-frame dual input, a slave;
allocation failure unwinds primary. AS:592–617's frame path returns without
initializing a slave; AS:630–649's stream path initializes both with shared
`sys_info`. VD:1797–1840 links master/slave and initializes scheduling state.
AS:1060–1110 separates stream-buffer writes from frame writes, including DRM
input handling. Library-to-node mapping remains the gap above.

| Mechanism | Exact source observation | Preservation / unresolved proof |
| --- | --- | --- |
| Shared ring, separate contexts | VD:2622–2633 gives both instances identical ring bounds; VD:3304–3330 shares vbuf description. IN:546–574 allocates separate swap context, TVP or coherent according to stream security | Do not replace with unrelated input queues; access/domain and both consumption positions matter |
| Context ownership | VD:2012–2058 coordinates read position with associate; VD:2285–2306 selects last-saved context unless self-context flag set; VD:2706–2778 borrows context for repeated same-layer runs | Saved-context history and shared-byte ownership are part of decoder ABI |
| Firmware-visible role | H:13083–13135 selects DVBAL for primary, DVENL for slave, with separate frame/single/bypass branches | Two instances do not imply selected paired mode; preserve bypass and parser-type flags |
| Layer handoff | H:11785–11844 reacts to `HEVC_FIND_NEXT_DVEL_NAL` / `HEVC_FIND_NEXT_PIC_NAL`; H:15007–15015 chooses associate or self; VD:2696–2703 changes sched flags | Not unconditional BL/EL round-robin; firmware status semantics and starvation/error recovery remain obligations |
| Core arbitration | VD:4486–4504 excludes busy core masks; VD:4687–4796 checks state, IRQ-thread work, selected layer and input; H:15048–15066 releases cores/callback | Preserve exclusive core/register ownership, not merely two queue objects |
| Run restoration | H:15089–15094 calls protocol initialization; H:15432–15480 restores input/shift-byte count and picture hardware before starting | Not a generic complete register snapshot; need exact firmware/hardware contract |
| Swap timeout | VD:2868–2933 logs/breaks on save timeout, then marks `swap_valid` and updates ownership state | Source concern, not observed corruption. Timeout is not proof hardware finished; `c54.13` must resolve recovery/exclusion |

H:6818–6965 constructs tagged auxiliary records, and H:11120–11143 can attach
EL-derived Dolby metadata to the master's current picture. H:9796–9844 returns
picture auxiliary pointer/size under a lock without transferring an independent
copy. A:9834–9954 can acquire/store EL when PTS matches **or PTS checking is
disabled**; A:11381–11423 waits or discards older EL. Preserve these distinct
coded-layer, decoder-picture and display-pair associations. RPU emission from EL
is not permission to associate it with an arbitrary current EL surface.

A's pair table has 16 entries and insertion lacks a returned full-table error
(A:5228–5268). Its inspected mismatch branch has no local EL put. These remain
conditional ownership concerns until scheduling/caller invariants are proved;
no runtime leak asserted. `c54.13` owns decode/pair generation, with `c54.4` owning
final display-read retirement and `c54.9` callback/unload exclusion.

## Firmware selection, startup and lawful access

### Tracked local candidate now identified

R3:44–54 installs either M `firmware/NO_TEE/video_ucode.bin` or fallback
`firmware/video_ucode.bin` under installed `video/NO_TEE/`. Complete M tree has
**no former path** and identifies the latter as 1690368 bytes, Git blob
`ab0f5b82062b716c2193e25ab1e951cd30a91081`. This is server-reported tree metadata,
not acquired payload SHA-256, selected internal entry or installed-byte proof.
The same blob also appears under a differently named SoC directory; that alias
is not evidence restricting or granting its runtime use on G12B.

TL:181–190 reads the first serial-byte text from `/proc/cpuinfo`, compares it to
`0x32`, and on the lower branch writes the vendor TEE disable parameter, links
`NO_TEE/video_ucode.bin` to `/lib/firmware/video/video_ucode.bin`, then exits.
M `drivers/common/chips/decoder_cpu_ver_info.h:53` assigns G12B ID `0x29`.
**Conditional conclusion:** if serial encoding reports that major ID and startup
runs successfully, rc1 selects the local pack path. Actual serial, parameter write,
symlink, service success and loaded bytes are not attested. This is stronger than
inferring local mode from the `NO_TEE` directory name, but not runtime proof.

CE `opentee_linuxdriver/system.d/opentee_linuxdriver.service:1–14` runs the
TEE loader before dovi-loader and before Kodi. CE
`media_modules-aml/system.d/media_modules-aml.service:1–11` orders media startup
after that unit and before Kodi. CE media startup script:8–32 loads decoder
modules; :34–38 records Android firmware version if its sysfs endpoint exists.
Version text from another path is not selected-payload attestation. Unit ordering
is not proof all services were enabled or successful.

**Safety boundary:** the script's disable-parameter write, dummy-RPMB branch and
Android helper/mount paths are observations, not proposed target mechanisms.
None was executed. No security override, identity spoof, mount or access-control
bypass is authorized; copying those branches into a mainline port is not a lawful
access solution.

### Runtime predicate and bytes are separate from selectors

FD:50–55,101–114: without compiled TEE support, `tee_enabled()` is false;
otherwise `fw_tee_enabled()` returns false for disabled `dos_tee_enabled` or S1A,
then consults `tee_enabled()`. There is **no G12B-specific false branch** here.
C `drivers/tee/tee.c:635–650` first checks `disable_flag`, then secure-monitor UID
words. This closes the predicate, not the selected installation's outcome.

H:13328–13374 chooses HEVC/MMU/MMU-swap cached format data using firmware
version/submit count and swap settings; H:16344–16365 adds MMU force/CPU/double-write
conditions. H:15379–15423 selects `hevc_mmu_swap`, fallback `h265_mmu`, or NULL,
and force-exits on final failure. AV:999–1014 routes to TEE service or local
HEVC loader. **Local AV:281–306 uses non-NULL supplied bytes before name lookup:**
changing the name in the run-time fallback does not prove new bytes were fetched.
Initialization fallback and run-time name fallback are different operations.

AV:594–611 maps names to firmware indices in the TEE branch. `h265_mmu` sets
format but retains the initial core selector; `hevc_mmu_swap` explicitly sets
HEVC core and swap. Preserve this source distinction rather than correcting it
from names. C `drivers/tee/tee.c:609–632` sends index/core/swap via SMC, not a host
payload buffer. Secure-world resolution, provisioning and rights remain external.

M `drivers/common/firmware/firmware_cfg.h:20–33` activates `video_ucode.bin`;
FD:519–565 requests `video/video_ucode.bin`. FD:588–645 filters package entries by
CPU and format mask, preferring eligible newer CPU entries; FT:79–90 includes
g12b; FD:117–135 allows a DT format mask. FD:979–1005 makes TEE reload a no-op and
local TRY reuse a nonempty cache. These dependencies prevent deriving selected
microcode from one filename. FD:249–264 skipping a prefix is not signature
verification; old-pack CRC checks and NEWP handling differ (FD:572–581,796–801).

Local AV:852–919 copies code through DMA32 staging, programs instruction-memory
DMA and returns timeout failure; H:13376–13395 separately allocates/copies swap
code. Stream DRM/TVP allocation and device-security configuration are separate
from firmware selection (IN:546–574; VD:4910–4972). Thus local firmware does not
prove no secure-memory or secure-service dependency.

**Rights unresolved:** public repository availability, package `PKG_LICENSE=GPL`
and loader success do not grant rights to proprietary firmware/libamcodec/module
use or redistribution. `c54.12` must bind exact pack/member, ABI, supplier terms,
provisioning and authorized target access; `c54.6` owns general release identity.
No firmware-specific grant was established and no payload acquired or executed.

## Actual target providers and both surfaces

### AM6 binding and codec inventory

T2 includes `meson-g12b-w400.dtsi:10–11`, which includes `meson-g12b.dtsi` and
`meson-g12b-s922x.dtsi`; these lead through `meson-g12.dtsi:7` to
`meson-g12-common.dtsi`. No inspected board/include override changes the decoder
node. `meson-g12-common.dtsi:2138–2160` supplies `amlogic,g12a-vdec`, DOS/parser
register ranges, two interrupts, five clocks, parser reset, canvas and sysctrl.
TD/vdec.c:969–983,1022–1023 binds it to `vdec_platform_g12a`. This is source
selection, not generated DT/clock/power or physical-board attestation; `c54.4`
continues resource closure.

[Target format table](https://raw.githubusercontent.com/gregkh/linux/a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea/drivers/staging/media/meson/vdec/vdec_platform.c):192–240
registers VP9, H.264, MPEG1 and MPEG2—**not HEVC**. VP9 uses `vdec_hevc_ops`
with `codec_vp9_ops` and `meson/vdec/g12a_vp9.bin`. Complete 25-file directory
and TD/Makefile:4–8 confirm codec inventory. TD/vdec_hevc.c:251–256 implements
engine start/stop/parser/FIFO operations, not H.265 picture processing.
TD/vdec.c:504–509 falls back to a supported format on unknown coded format;
a successful format ioctl alone would not prove HEVC support.

TD/vdec.c:289–292 rejects a second active session with `-EBUSY`;
:951–966 dispatches interrupts through one `cur_sess`. Removing this check would
not provide master/slave state, core arbitration, auxiliary metadata or context
save/restore. Required HEVC and paired scheduler providers are absent **in this
inspected target driver**, not claimed absent from every Linux project.

### Vendor representation versus exposed target output

H:3330–3378 creates per-instance MMU/bmmu boxes with stream-derived TVP flags.
M `decoder_mmu_box.c:203–254` (under decoder/utils) allocates scatter storage and
writes page indices from its page list. Sibling `decoder_bmmu_box.c:215–278,400–412`
allocates through `codec_mm` and returns physical addresses. C
`drivers/media/common/codec_mm/codec_mm.c:1651–1680,1757–1767` supplies a distinct
DMA-maintenance helper and physical-address allocator; these are not target DMA
mapping or fence contracts.

H:10245–10389 describes **each** emitted BL or EL surface: compressed body/header
or scatter header, canvas or explicit planes, crop and compressed/visible geometry,
handles and component depth. MMU may legitimately set body address zero; basic
layout places header after body. Uncompressed branch explicitly replaces depth
flags with 8-bit. A's parser `src_bdp=12` is not 12-bit plane evidence. No observed
selected BL/EL descriptor or allocation establishes precision at runtime.

TD/vdec.c:806–836 uses vb2 DMA-contiguous memory with MMAP/DMABUF; :528–550
exposes NV12M or MPEG's YUV420M. TD/vdec_helpers.c:141–225 builds linear canvas
planes, aligned dimensions and buffer-index mapping. TD/codec_hevc_common.h:32–49
explicitly describes **10-bit decode with 8-bit NV12 output**. Internal coherent
FBC/header buffers (TD/codec_hevc_common.c:170–193,248–274) differ from capture
planes (TD/codec_vp9.c:887–943). They are not a precision-preserving export API.

### A real compressed consumer exists; the pair join does not

[Target overlay](https://raw.githubusercontent.com/gregkh/linux/a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea/drivers/gpu/drm/meson/meson_overlay.c):754–832
accepts `DRM_FORMAT_YUV420_8BIT`/`YUV420_10BIT` only with Amlogic FBC basic/scatter
modifiers, with optional memory saving. TO:490–536 programs component-depth and
layout flags; TO:675–716 takes GEM DMA address, using header-only scatter or
body-then-header basic layout. This is one VD1 video overlay, not paired Dolby
composition or proof of two matching BL/EL imports.

T `include/uapi/drm/drm_fourcc.h:1465–1543` defines 4:2:0 single-plane 8/10-bit
Amlogic FBC, basic superblock/header geometry and scatter's producer-bound address
references. Scatter is not a portable byte dump or guaranteed CPU-mappable image.
Target OSD ARM AFBC in `meson_plane.c` is a different modifier path; do not
substitute it for Amlogic video FBC because both contain “AFBC” names.

T `meson_drv.c:95–101` selects DMA GEM helpers.
T `drivers/gpu/drm/drm_gem_dma_helper.c:469–492` checks contiguous mapped extent
and uses the attachment's DMA address. T
`drivers/media/common/videobuf2/videobuf2-dma-contig.c:691–728` likewise checks
mapped contiguous size; :123–160 performs cache maintenance only under its flags
and memory conditions. Neither imports vendor physical addresses/page lists by
assertion. A valid header import does not alone keep referenced scatter pages
alive or accessible to both decode/composer/display devices.

**Smallest supported boundary:** reuse target queue/DMA/canvas/format machinery
where its exact contracts fit; retain high-precision compressed storage only after
proving both layer layouts, crop, chroma, addressing and lifetime. Required HEVC
codec, paired context/identity, auxiliary publication and two-surface composer join
need bounded new-provider analysis in `c54.13` plus display closure in `c54.4`.
No 8-bit conversion, generic DMA-BUF handwave or whole vendor-tree transplant.

## Complete edge and lifetime disposition

“Reuse” below means an identified primitive, **not** drop-in compatibility.
“Absent” is bounded to inspected target Meson decoder/overlay providers.

| Edge | Rc1 provider recovered | Target classification / concrete next work |
| --- | --- | --- |
| B01 coded input | XD/XP/XB organization; XA library calls; AS stream/frame write handlers | **Adapt + unknown library seam:** TD/esparser.c:289–369 is coded-input plumbing, not matching submission ABI. `c54.11` binds exact library and ordering/error contract |
| B02 paired decode | AS primary/slave; VD shared ring/context/core scheduler; H firmware-status handoff | **Absent required codec/scheduler:** TD format tables and single current session do not supply HEVC pairing. `c54.13` bounds missing mechanisms |
| B03 firmware/access | R3/TL packaging/startup; FD cache/filter; AV local/TEE dispatch | **Reuse local loader primitive, required ABI/access unknown:** TD/vdec_hevc.c:24–77 loads 16 KiB through coherent IMEM DMA for registered codec. `c54.12` resolves exact payload/rights/security; no VP9 firmware substitution |
| B04 auxiliary publication | H tagged aux and EL-to-master transfer | **Absent required HEVC/RPU provider:** no corresponding codec in complete TD inventory. `c54.13` proves metadata/surface readiness |
| B05 parser delivery | H borrowed aux pointer → A callback/parser | **Absent paired delivery here:** target input/capture completion does not provide this borrow/instance contract. `c54.13`, with module safety `c54.10` |
| B06 BL/EL association | A conditional PTS association and 16-entry pair table | **Absent required pair identity:** target stream-offset/timestamp records are not BL/EL generation identities. `c54.11/.13`; callback lifetime `c54.9` |
| B07 surfaces | H/MMU/bmmu/codec_mm descriptors and ownership | **Adapt consumer, absent suitable producer export:** TO can consume 10-bit FBC; TD exposes 8-bit output and no paired HEVC. `c54.13` joins both surfaces without precision loss |
| B08 pair/settings/display | D:2993–3031, A association/settings paths | **Unknown/absent join:** one TO VD1 overlay is not two-layer Dolby composer. `c54.4` resolves DB-LATCH/resources and consumer lifetime |
| B09 return/reuse | D:966–986 → A:5112–5182; H:9683–9787 optional fence/vf_ref | **Adapt local references, final retirement unknown:** TD capture requeue/reference eligibility is not display-complete. `c54.13` decode owners; `c54.4` last hardware read |
| B10 drain | XP/XA reset, H local stop/fence teardown, A unregister | **Adapt local drain, whole-chain unknown:** TD stop/drain has no paired generation cancellation. `c54.11/.13`, display `c54.4`, callback unload `c54.9` |

### Six DB boundaries, not interchangeable completion events

| Boundary | Actual providers / remaining invariant |
| --- | --- |
| DB-FRAME | XP FIFO layer pairing, VD shared stream, H picture aux and A pair map are distinct identities. TD/vdec_helpers.c:324–405 uses timestamp/offset records. `c54.11/.13` must preserve one playback generation/access unit across BL/EL/RPU and reorder |
| DB-SURFACE | H descriptor + boxes versus TD NV12M capture and TO FBC import. `c54.13` must prove both layers' precision, geometry, addresses/security and all referenced storage—not just header handle |
| DB-READY | TD/esparser.c:214–232,289–369 completes source after parser consumption; TD/vdec_helpers.c:274–322 completes capture. H's borrowed aux requires valid picture storage. Input DONE, decode DONE, aux visibility and pair-ready are distinct |
| DB-LATCH | No proved target join between paired surfaces, control generation and one hardware latch. TO atomic state is only a consumer seam; `c54.4` owns actual latch/HDMI proof |
| DB-RETIRE | TD/vdec.c:46–75,262–278 recycles; TD/codec_vp9.c:1188–1228 excludes live reference indices even after capture completion. Vendor BL/EL returns and vf_ref are separate. Keep decode refs, scatter pages, settings and last display read until all owners finish |
| DB-DRAIN | TD/vdec.c:107–128 uses 50 ms IRQ inactivity before stop/drain; :396–436 returns remaining buffers ERROR; :720–748 invokes drain/EOS. IRQ silence and local reset are not hardware/display quiescence. Old-generation work, borrows, pairs and settings need explicit cancellation/retirement |

No complete fence/cache/drain proof follows from locks, optional vendor fences,
source DONE, capture DONE, register submission or a heuristic timeout. Decoder
readiness and final display completion remain separate. No runtime race, leak,
precision loss measurement or FEL-equivalence claim is made.

## Resolving work and verification

| Owner | Bounded deliverable |
| --- | --- |
| `c54.11` | Exact libamcodec node/ioctl/write/reset seam; dual-track ordering, partial writes, conversion failure, EOS and seek recovery. Obtain matching source or separately approved static artifact evidence, not historical substitution |
| `c54.12` | Exact local pack/HEVC entry identity, version/swap ABI, actual branch evidence and supplier loading/access/redistribution terms. Keep secure/local service and stream-memory security separate; no bypass |
| `c54.13` | Missing HEVC/paired scheduler and precision-preserving producer/export route; both layer layouts and decode-side DB-FRAME/READY/RETIRE/DRAIN, including timeout/error ownership |
| `c54.4` / `c54.9` | Display resource/composer/latch/last-read join; parser/control/callback publication and unload exclusion respectively |
| `c54.6` / `c54.5` | Release/generated/runtime identity proposal; synthesis reconciles these concrete blockers. All three new tasks block reconciliation |

O `evidence-checks.json` verifies **77 successful responses**, all retained sizes
and hashes, 35 CE/M/C/X tree-blob joins, all 25 target decoder directory-blob joins,
four target contents-API byte equalities, seven reused anchors and seven intake
files. Synthetic empty-Git-blob and digest-distinction assertions check hashing.
No failed/error response is used as source. Git/API metadata and hashes establish
correspondence/integrity, not independent signature authenticity.

`target-peer.json` and `vendor-peer.json` retain read-only investigations. Parent
closed their missing DTS-binding/startup-path leads with the source above;
neither peer output substitutes for primary evidence. `report-checks.json`,
`independent-review.json`, `final-checks.txt` and `verification.md` retain final
citation/link/integrity checks, review disposition and offline results.

**Research closeout only.** No product analysis tool or kernel changes. Nix/uv
build-install, compiled ABI, firmware execution, effective DT/config, device
completion, exact stream/sink and reference pictures remain **NOT VERIFIED**.
The [integration verdict](mainline-integration-feasibility.md) stays NO-GO for port
planning; it now has concrete absent/mismatched providers and resolving tasks,
not only unavailable-source labels.
