# Running ng stack: source pins found, no qualified memory picture tap

Bead: `dovi-ko-reverse-eng-09s`. Investigation: 2026-10-15.
Predecessor: [5dw inventory](5dw-device-inventory.md). Text-source acquisition
approved separately by `dovi-ko-reverse-eng-j4q`; no device access authorized or used.

## Decision

**Prefer qualifying borrowed HDMI capture over enabling VDIN on this installation.**
Matching build recipes and driver sources now explain plausible roles for both
observed video nodes, but neither is established as a composed-picture tap.
The pinned ng config disables the whole media-input subsystem. Enabling VDIN is
therefore a separately scoped kernel/config/DT and lifecycle project, not merely
a missing device-node setting. Its V4L2 stop callback has an explicit DMA-stop
TODO. Do not try capture commands or treat process termination as safe DMA shutdown.

This revises [c4t's provisional loopback-first recommendation](c4t-picture-oracle.md),
which inspected a different 5.15 stack. It does not demonstrate HDMI capture,
FEL contribution, raw pre-DM access, or reference equivalence. Source-only route
decision is complete; picture-oracle gate remains open.

## Exact recipe map, not running-byte attestation

The reported build ID resolves to a public CoreELEC commit with tree
`e8ed62e5d7e4c64f478b4dc565eb47a609b2dd6b`. Its ng options select
`LINUX="amlogic-4.9"`, `KODIPLAYER_DRIVER="libamcodec"`, and arm64 kernel
architecture for the `arm` target. Thus userland target spelling is not kernel
or module ELF proof. [B1–B3]

| Component | Pin selected by reported build's recipe | Expected archive SHA-256 (recipe only) |
| --- | --- | --- |
| CoreELEC | `ae568d46f2c86d346294f4527cdde022acdcb7a0` | No archive acquired |
| `linux-amlogic` | `0241805fd0dc6ef5d0ab17d5dcd58e1eb75a0d13` (`amlogic-4.9-20` branch hint) | `839e8dd2d11a507ed2c22b8732d1db506cdeb01c03cca1cc361def0fe7bf7d3c` |
| `media_modules-aml` | `60561618f2bf154c1438d3c790b625ff01f215c3` | `f219024ea335f2c91210eb349aead51b505de3ac59736920dff50f3cb3ffd551` |

These pins replace neither c4t's historical candidate nor its provenance. Existing
referenced archives contain different revisions; approved acquisition retrieved
selected text files, not these archives. Recipe archive hashes are **not** hashes
of downloaded archives or evidence of equality with the running kernel/modules.
Boot source, local build changes, loaded-file identity and firmware remain gaps.

`B/projects/Amlogic-ce/devices/Amlogic-ng/linux/linux.aarch64.conf` has:
`MEDIA_MULTI_DEC=y` (1332), `MEDIA_VIDEOCAPTURE=y` (1388),
`MEDIA_VIN` not set (1472), `V4L_VIDEO=m` and `V4L_VIDEO2` not set (1482–1483),
all prefixed `CONFIG_AMLOGIC_`. The older `VIDEO_CAPTURE` and `VIDEOIN_MANAGER`
symbols are also unset (1563–1564); they must not be mistaken for the enabled
`MEDIA_VIDEOCAPTURE` implementation. Selected runtime config lines in 5dw agree,
but the full running config has not been compared.

Build overlays matter: `B/scripts/unpack:125–201` selects package/project/device
patches. The saved tree and eleven ng/kernel/media patch files identify changes
including `amvecm/amcsc.c` (`fo_on_source`) and decoder helper files. None of these
eleven patches targets the registration, queue, screenshot or VDIN files cited
below. No patched kernel was built; build-helper/environment equivalence and
unrecorded downstream edits are not attested.

## Existing nodes: strong candidates, not confirmed runtime bindings

`K` and `M` below denote the exact kernel and media pins above.

| Observed or candidate interface | Matching source role | Capture consequence |
| --- | --- | --- |
| `/dev/video10`, `/dev/video23` | `K/.../video_processor/video_dev/amlvideo.c:90–99,920–1008` requests 10 for instance 0 and 23 for instance 1; two instances when `MEDIA_MULTI_DEC` is enabled. `Makefile:5–11` builds this as `amlvideodri`, a name seen loaded in 5dw | Strong explanation for both nodes. Actual sysfs names/binding were not queried; registration requests are not runtime identity proof |
| `amlvideo` queue | `amlvideo.c:159–175,552–670`: dequeue takes a provider vframe into `q_omx`; queue moves frames to `q_ready` and notifies downstream receiver; provider put returns the vframe upstream | Playback/frame handoff, not a demonstrated composed-pixel copy. Opening/streaming is not a passive observer operation |
| `amvdec_ports` | `M/drivers/amvdec_ports/aml_vcodec_dec_drv.c:435–490` sets M2M direction and requests node 26 | Loaded decoder interface name does not establish video23 as decoder capture or a post-composer tap |
| `amlvideo2` | `K/.../video_processor/video_dev/amlvideo2.c:6543,6655,6708` registers starting at 11; separate `V4L_VIDEO2` gate | Not the source-backed explanation for 10/23; disabled in pinned ng config |
| `amvideocap` | `K/.../video_sink/Makefile:5–7` includes it under `MEDIA_VIDEOCAPTURE`; `video.c:1435–1451` returns layer-0 input canvas and `cur_dispbuf`; `amvideocap.c:518–630` feeds canvas into GE2D conversion/scaling | Enabled screenshot implementation is not evidence of hardware-composed FEL output. Actual character-device availability was not inventoried |

### Precision, pairing and ownership

- **amlvideo:** advertised formats and `depth` fields (`amlvideo.c:116–145`) do
  not establish captured component precision. NV12's 12 denotes storage bits per
  pixel, not 12-bit components. Dequeue splits `pts_us64` into timestamp fields,
  can synthesize PTS from duration, replaces vframe `pts_us64` with an index, and
  reports dimensions in timecode fields (`622–670`). Do not interpret this as a
  standard timestamped, CPU-owned picture buffer or BL/EL/RPU association.
  `streamoff` delegates to videobuf (`696–707`); close frees queue resources
  (`812–831`). Those functions alone do not prove complete provider-frame return
  and cancellation across reset/unregister, or safe concurrent playback capture.
- **amvideocap:** samples layer input, may scale/convert, and records vframe-derived
  timing (`670–709`). `ext_get_cur_video_frame` takes no explicit frame reference;
  its paired put is a no-op (`video.c:1436–1451`). The end-frame request path has
  state/callback handling and a polling timeout (`amvideocap.c:712–754`), but this
  does not establish cancellation synchronization with in-flight GE2D or universal
  buffer lifetime. No full-precision post-composer boundary is exposed by this
  inspected path. A screenshot is not the desired oracle.

## VDIN: source route exists, current installation is not qualified

This is independently inspected **4.9** source, not imported 5.15 semantics.
`K/.../vin/tvin/viu/viuin.c:217–323` programs VIDEO and G12A-or-later writeback
selection branches including VD1, post-blend and VPP. `421–435` distinguishes
input color-format cases. These names and register writes do not prove the tap's
position relative to Dolby composer/DM/core3, chroma conversion or range.

Build config's `MEDIA_VIN` gate is off, while 5dw observed both live VDIN nodes
disabled and no VDIN device/class. Making this route available requires a new
build/DT proposal and verification of its prerequisites; do not assume a property
from the newer driver is sufficient. No such change is authorized here.

The inspected V4L2 path accepts only DMABUF requests and sets source depth to
8 bits (`vdin_v4l2_if.c:313–356`). Other VDIN depth paths are conditional, including
a 12-bit detunnel-labelled branch that sets 10-bit storage (`vdin_ctl.c:3979–4006`);
none establishes preserved 12-bit G12B loopback samples. Actual packing, geometry,
range, transfer and chroma siting would need qualification.

Most importantly, `vdin_v4l2_if.c:988–999` marks streaming false and returns active
buffers with errors while retaining `TODO: stop DMA`. This is an **unresolved
quiescence contract**, not proof that every other stop path is unsafe. A future
route must establish its exact full stop path, producer/consumer fences, buffer
return and release ordering, timeout/error recovery and frame association before
hardware use. This investigation does not supply that implementation or a safe
capture command. No decoded BL/EL/RPU-to-VDIN-frame pairing was measured.

Matching Dolby source also cautions against newer parameter assumptions:
`amdolby_vision.c:278–310` defines raw flags value 5 as FORCE_CVM | BYPASS_VPP;
`1387` declares `enable_fel` privately and `12598–12602` handles a debug command.
Absence of an `enable_fel` module-parameter file does not establish absent FEL
support. Do not write that debug command. Idle flags, output mode or a loaded
module are not a contribution experiment; no setting changes are proposed here.

## Cheapest next resolving action

**First ask what HDMI capture equipment can be borrowed**, then inspect that exact
model's documented and measured output formats without purchasing or changing the
box. Target a lawful unprotected fixed HDR10 output reference, initially at a
resolution/rate the equipment can preserve. This is a later, output-mapped boundary,
not raw 12-bit reconstruction or validation of native sink-led DV transport.

Before a separately approved trial: bind capture model/firmware/host driver, exact
format/bit depth/chroma/range/transfer, EDID/sink arrangement, any conversions,
lossless storage capacity, lawful paired input hashes, source/capture frame markers,
latency, and safe start/stop/restore procedure. Use c4t's neutral/change/neutral
EL-only experiment and fixed tolerances. Stop on protected content, unexplained
conversion, unpaired frames or instability; never bypass HDCP or secure memory.
No gear, accepted media pair or calibrated frame association exists in evidence.

If borrowing is unavailable or cannot preserve useful samples, compare a separately
scoped 4.9 VDIN development/qualification project with obtaining suitable equipment.
Do not silently choose kernel surgery. The previously proposed 30-second/16-KiB
node-name SSH probe could confirm bindings, but cannot fix tap location, disabled
VIN or DMA-stop gaps; defer it unless that identity would change the decision.
Any further SSH still needs new approval. Direct pre-DM tap remains unlocated.

## Evidence and verification

Private root: `artifacts/dovi-ko-reverse-eng-09s/oracle/`. `sources/` preserves
repository-relative paths; `fetches.jsonl` records URLs, UTCs, sizes, SHA-256 and
Git blob IDs checked against complete pinned tree metadata. `provenance.json`
records retained evidence and verification. Upstream notices remain intact;
source/config/patch copies stay ignored. No vendor binaries, archives or media
were acquired; no device execution, writes, capture, installs or push occurred.
National-exception, patent and redistribution questions remain unchanged.

Primary build metadata (HTTP 200, exact revision):

- [B1: commit](https://api.github.com/repos/CoreELEC/CoreELEC/commits/ae568d46f2c86d346294f4527cdde022acdcb7a0)
- [B2: ng options](https://raw.githubusercontent.com/CoreELEC/CoreELEC/ae568d46f2c86d346294f4527cdde022acdcb7a0/projects/Amlogic-ce/devices/Amlogic-ng/options)
- [B3: kernel recipe](https://raw.githubusercontent.com/CoreELEC/CoreELEC/ae568d46f2c86d346294f4527cdde022acdcb7a0/projects/Amlogic-ce/packages/linux/package.mk)
- [B4: media recipe](https://raw.githubusercontent.com/CoreELEC/CoreELEC/ae568d46f2c86d346294f4527cdde022acdcb7a0/projects/Amlogic-ce/packages/linux-drivers/amlogic/media_modules-aml/package.mk)

Coordinates use `B = sources/CoreELEC`, `K = sources/linux-amlogic`,
`M = sources/media_modules-aml`; `K/.../` abbreviates `drivers/amlogic/media/`.
Line numbers refer to Git-blob-verified unmodified text. Recipe/header wrappers are
kept separately from source files. Recovery used only 5dw/09s and referenced
artifacts, with predecessor manifest/report hashes checked; no prior transcript.
Offline checks and scoped authored-report review are retained privately. Existing
five synthetic CRC tests validate tooling only, not source/runtime equivalence,
DMA safety, capture precision or FEL pictures.
