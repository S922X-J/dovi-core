# Paired HEVC and precision-preserving surface route

Bead: `dovi-ko-reverse-eng-c54.13`. Checked: 2026-10-16 UTC.

## Result and scope

**Reusable primitives identified; no complete paired HEVC route at the frozen
mainline target.** Rc1 supplies concrete firmware-directed layer switching,
picture/reference state and compressed surface ownership. Its timeout paths do
not establish failure-aware context validity or whole-chain drain. Target Meson
supplies queue/DMA/canvas machinery and a 10-bit compressed display consumer, but
not the required HEVC codec, paired scheduler, two-surface export/composer join
or lifetime contract. P1–P4 below bound those missing mechanisms; they are not
implementation approval or a compatibility pass.

Recovery used only `bd show dovi-ko-reverse-eng-c54.12`, `bd show
dovi-ko-reverse-eng-c54.13` and referenced artifacts, then related public text.
No `c54.3` Bead query, other Bead history or prior transcripts. This refines
[decode/provider resolution](mainline-decode-provider-resolution.md), retaining
[submission L1–L4](libamcodec-submission-recovery.md) and
[firmware F1–F3](hevc-firmware-identity-access.md). No binary acquisition, vendor
execution, build/install, module loading, devices, mounts, security overrides,
deployment or push. Pictures and VDIN remain deferred.

Changes reach this report and pointers in README, firmware sources, source intake
and the predecessor report. No product code, callers, tests, fixtures, config,
exports, dependencies or public interfaces change. Private checks validate source
integrity and report coordinates, not HEVC behavior. CONTRIBUTING's verification
and evidence policy needs no change.

## Frozen identities and evidence map

| Key | Repository / immutable revision |
| --- | --- |
| T | gregkh/linux `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea` |
| CE | CoreELEC/CoreELEC rc1 `75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af` |
| M | CoreELEC/media_modules-aml `c15aebb1ac93028d0aceadf8f35dda2204d33424` |
| C | CoreELEC/common_drivers `4dbe1c27ae176fde4c1cbef7506618fd7f62b976` |
| X | CoreELEC/xbmc `4665ec22a4095ede758672c5d199802ce7efe916` |

Target stays S922X-J/AM6, ARM64 defconfig, Profile 7 FEL, 3840×2160 at
24000/1001 fps, standard TV-led output. Reference kernel 5.15.196 and module
SHA-256 `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`
remain reported identities, not loaded-byte or playback attestation.

Private root **O**: `artifacts/dovi-ko-reverse-eng-c54.13/oracle/`.
`reused-sources.json` maps retained bodies to original provenance and fresh
size/SHA-256 checks. H/A/D/V and complete M/C/CE trees remain in
`artifacts/dovi-ko-reverse-eng-c54.1/oracle/`; other reused source bodies remain in
`artifacts/dovi-ko-reverse-eng-c54.3/oracle/`. `acquisitions.json` binds new public
text responses to URL/final URL, UTC interval, command/tool, status, size and
SHA-256. `*.fetch.txt` includes web-fetch's metadata envelope; `SC.body`, `SH.body`
and `DA.body` strip that envelope and one emitted trailing newline; exact Git-tree
size/blob equality verifies the resulting source bytes. Archive member is null. Git tree joins establish correspondence, not independent authenticity.
[Tracked-default patch selection](rc1-effective-source-stack.md) has no selected
M/C patches and only an unrelated HID kernel patch; this supports pinned-source
comparison, not effective installed-build equivalence.

| Alias | Exact pinned source path |
| --- | --- |
| H | M `drivers/frame_provider/decoder/h265/vh265.c` |
| VD / VH / IN / AS | M `drivers/frame_provider/decoder/utils/{vdec.c,vdec.h,vdec_input.c}` / `drivers/stream_input/amports/amstream.c` |
| MMU / BMMU / DA | M `drivers/frame_provider/decoder/utils/{decoder_mmu_box.c,decoder_bmmu_box.c,decoder_dma_alloc.c}` |
| CM / SC / SH | C `drivers/media/common/codec_mm/{codec_mm.c,codec_mm_scatter.c}` / `include/linux/amlogic/media/codec_mm/codec_mm_scatter.h` |
| A / D / V | C `drivers/media/enhancement/amdolby_vision/amdv.c` / `drivers/media/video_sink/video.c` / `include/linux/amlogic/media/vfm/vframe.h` |
| TD/name | T `drivers/staging/media/meson/vdec/name` |
| TO / TG / TV / TF | T `drivers/gpu/drm/meson/meson_overlay.c` / `drivers/gpu/drm/drm_gem_dma_helper.c` / `drivers/media/common/videobuf2/videobuf2-dma-contig.c` / `include/uapi/drm/drm_fourcc.h` |
| ALT | Decoded PRE text of the versioned public patch below, O `ALT-patch.txt`; coordinates include diff prefixes |

## 1. Missing codec and paired context are separate mechanisms

The recovered AM6 include chain selects `amlogic,g12a-vdec`, not a hypothetical
G12B-only codec. TD/vdec_platform.c:192–240 registers VP9/H.264/MPEG1/MPEG2;
complete 25-file target directory and Makefile confirm no HEVC codec registration.
TD/vdec.c:289–292 rejects a second active session; TD/vdec.c:951–966 routes IRQs
through one `cur_sess`. `vdec_hevc_ops` names an engine, not H.265 processing.
Deleting `-EBUSY` would remove exclusion without supplying safe context switching.

AS:1556–1580 creates primary/slave for non-frame dual input. VD:2622–2633 gives
both the same ring bounds; IN:546–574 allocates separate context storage, selecting
TVP or coherent memory by stream security. VD:2012–2058 synchronizes consumption
against the associate. VD:2706–2778 transfers context pages/address/state for
successive same-layer runs. Preserve shared-byte ownership and separate picture
state; two independent input queues are not equivalent.

### Minimum firmware/host protocol

These are observed host expectations, not a verified firmware specification.
F1–F3 still require exact payload, rights, effective configuration and security ABI.

| Contract | Rc1 evidence | Required boundary |
| --- | --- | --- |
| Role/start | H:880–884 defines single/frame/stream/BL/EL modes 0/1/2/3/4; H:13083–13135 combines role, bypass, parser type, start and mailbox flags | Bind selected mode and exact firmware ABI; do not infer it from firmware filename |
| Layer switch | H:751–786 defines next-picture `0x50`, next-DVEL `0x51`; H:11785–11873 switches BL→EL on `0x51`, EL→BL on `0x50`, otherwise retains layer and counts no-switch runs | Preserve parser state and conditional same-layer runs; not blind round-robin. Optional no-switch EL flush is policy, not pair completion |
| Status disposition | H:11546–11610 distinguishes buffer-empty/search-empty retry from parameter error; H:13711–13737 routes timeout through `DEC_RESULT_DONE` after conditionally marking picture error | Internal DONE is work routing, not successful decode. Unknown/failed status must not publish pair success |
| RPM | H:890–984 contains 16-bit RPM words, RPS, POC LSB/width, NAL/temporal IDs, depth, dimensions, reorder and DPB fields; H:12128–12142 reverses four-word groups except efficiency mode | Validate layout, lengths, ranges and selected packing before picture allocation/register use |
| POC/reference/reorder | H:7686–7778 handles IDR zero, temporal-zero history, wrap/BLA/random-access rules; H:4738–4859 handles RPS; H:4459–4583 orders output by POC, decode-index tie and reorder threshold | Per-layer codec state required. POC, decode index, stream offset and presentation timestamp are not interchangeable or globally unique |
| Aux association | H:6818–6965 creates tagged records; H:11120–11143 may append EL Dolby data to master's current picture; H:7812–7823 marks that picture enhanced | No local POC-equality check at these joins. Require demonstrated AU/generation mapping, not arbitrary current-picture association |
| Aux borrow | H:9796–9844 returns picture-index pointer/size under lock without copying | Hold immutable backing through consumer use or copy under a proved lifetime; lock scope alone does not protect later reads |

A:9834–9912 separately acquires EL and accepts equal PTS **or disabled PTS
checking**; A:5228–5268 inserts BL/EL pointers in 16 slots without a returned
full-table error. A:11381–11423 discards older EL or waits for missing/newer EL.
These are distinct from coded-layer handoff. Table exhaustion/mismatch require
explicit ownership/backpressure disposition; no runtime leak is asserted.

### Swap timeout must not become valid context

VD:2868–2933 writes HEVC swap control, waits for bit 7 and bits 24–31 to clear,
and logs/breaks at `HZ/2`. It then clears control, records consumption state,
sets `swap_valid=true`, clears `swap_needed`, synchronizes ring read position and
updates last-saved-layer selection. **The timeout branch does not prevent validity
publication.** Exact redacted `stream_cookie` assignment expressions were not
inferred; the timeout/validity statements are directly visible.

VD:2285–2306 normally selects the last-saved associate's validity/page, unless
`VDEC_FLAG_SELF_INPUT_CONTEXT` is set. VD:2344–2375 restores that page and calls
`dos_wait_status` without checking a result at this call site. Its implementation
was not established here. Separately, H:15089–15094's protocol-restore wrapper
unconditionally returns zero; H:15432–15480 then restores input/picture state and
starts hardware. A caller's negative-result test is not a usable failure signal
when the wrapper cannot return one.

**Design obligation, not vendor behavior:** publish context validity, ownership
and reclaimable input progress only after verified completion/visibility. On
save/restore uncertainty, stop both layers' scheduling and new pair publication;
retain potentially referenced ring bytes, contexts and surfaces. Exclude IRQs,
workers and timers and prove engine/DMA quiescence before reuse. Invalidate
checkpoints dependent on the failed save. Resume only from a jointly verified
checkpoint with retained input and matching picture state, otherwise restart a
new generation at a validated recovery boundary. If those facts cannot be
established, remain stopped. Timer expiry never supplies quiescence.

## 2. Both surfaces need an exact storage and import contract

BL and EL run the same H allocator/descriptor code with separate instance/picture
state. **Do not assume equal layer dimensions, bit depth, crop or memory domain.**
No runtime-selected pair of descriptors was inspected. The following applies to
each layer independently, followed by pair validation.

| Surface property | Source observation | Export/import obligation |
| --- | --- | --- |
| Allocation | H:3330–3378 creates per-instance MMU/bmmu boxes with stream-derived TVP flags; H:3655–3805 allocates compressed/header and optional double-write backing plus aux callbacks | Preserve both instances' allocation failures/unwind. Descriptor addresses are not exported handles |
| Basic FBC | H:2392–2429 computes body `ceil(w/64)*ceil(h/32)*4096`, or `3072` with memory saving; header `ceil(w/128)*ceil(h/64)*32`. H:10282–10289 places header after body | Match coded geometry, allocation bounds, alignment, modifier and header offset exactly; do not derive compressed geometry from cropped display size |
| Scatter FBC | MMU:203–254 allocates/reuses scatter and writes page indices. SH:14–35 defines physical-address list and `PAGE_INDEX(page) = page >> PAGE_SHIFT`. H:10267–10280 permits body address zero and separate header | Header is not self-contained storage. Retain scatter object, pages and address interpretation as well as header backing; validate page-index width/shift against hardware ABI |
| Page-map scratch | H:8466–8475 allocates/zeros coherent map; H:6647–6660 fills it for a picture; H:5399–5403 supplies its device address | Decoder working map is not an independent exported image. Keep it until decoder DMA no longer uses it; retain header-referenced body pages through all consumers |
| Component precision | H:10339–10367 describes luma/chroma 8/9/10 separately and memory-saving flag; noncompressed output explicitly becomes 8-bit. H:10257–10321 has double-write-only and mixed branches | No NV12/double-write fallback for required precision. Reject unsupported component/chroma/layout combinations rather than relabeling as 10-bit |
| Crop | H:6512–6582 scales conformance offsets by chroma subsampling, validates them, subtracts right/bottom at decode and leaves left/top for display. H:10325–10338,10372–10373 publishes crop, coded and visible geometry | Preserve all four offsets and coordinate spaces; applying all offsets twice or only changing width loses crop/phase. Validate BL/EL scale/alignment relationship separately |
| Handles | H:10009–10051 attaches scatter `mem_handle` plus bmmu `mem_head_handle`; basic mode attaches bmmu only | These are vendor allocator objects, not DMA-BUF/GEM or a fence contract. Export lifetime must retain the entire referenced storage graph |

TF:1465–1543 defines Amlogic FBC as single-plane 4:2:0, 8 or 10 bits per component.
Basic is transferable between supporting Amlogic SoCs; scatter contains
producer-bound address references and need not be CPU-mappable. Its memory-saving
body sizes match H: 3072 bytes/basic or 3200 bytes/scatter per 64×32 block.
Nine-bit flags and non-4:2:0 streams have no automatic mapping to those formats.
A parser's `src_bdp=12` is not plane precision evidence.

TO:490–536 selects depth/layout/memory saving; TO:675–716 uses GEM DMA address
plus framebuffer offset. Scatter programs the header address shifted by four
and body zero. Basic derives body length from aligned pitch/height and places
header immediately afterward. TO:754–832 advertises compressed 8/10-bit basic
and scatter modifiers. This is **one VD1 consumer**, not a BL+EL Dolby composer.
ARM AFBC on the OSD path is not the same format.

### Address domains, cache visibility and retention

CM:1757–1767 returns `mem->phy_addr` for ordinary allocation. SC:1036–1087 obtains
system-page physical addresses and performs allocation-time DMA maintenance.
In contrast, DA:25–38 wraps CM:1532–1633's coherent allocator, whose field named
`phy_addr` actually stores `dma_handle` for the allocator's device. **Field names
cannot establish physical-address/DMA-address equivalence.** Secure/TVP mode is
independent of local versus TEE firmware selection; no security-disable remedy
is proposed.

TG:469–492 accepts only sufficient contiguous **mapped DMA extent**, then stores
`sg_dma_address`; TV:691–728 similarly maps an attachment and checks contiguous
size. These helpers do not reinterpret vendor physical page lists. A successful
header import cannot prove that body references resolve in the decoder/composer/
display address domains. Required evidence: each device's DMA mask/address width,
IOMMU or bus translation, page shift, secure-domain policy and attachment lifetime;
reject nonrepresentable mappings. Those effective hardware/config facts remain
unverified, not filled in from SoC name.

CM:1651–1680 supplies a DMA-maintenance helper, not a completion fence.
TV:123–160 skips maintenance under cache hints/coherency conditions. Coherent
scratch allocation does not make all surfaces coherent or order other devices.
The producer must establish writes complete and visible before pair-ready;
consumer mappings and any CPU aux access need their own DMA/cache ordering.
Locks, buffer DONE and a DMA-BUF handle alone establish none of that chain.

Allocator retention is concrete but not hardware retirement:

- MMU:256–344 trims tails or drops scatter owner on index/box release.
  SC:1960–2074 distinguishes owner decrement 1000 from keeper increment/decrement
  100; zero schedules delayed work. SC:1905–1954 refuses full free with users and
  releases pages/object once eligible. A retention delay is not last-read proof.
- BMMU:279–338 drops `codec_mm` ownership. CM:1458–1529 invokes registered
  callbacks outside its lock on final use count, then frees backing. If callback
  staging allocation fails, callbacks are skipped while backing still frees:
  do not claim callback-based aux/fence teardown is unconditional.
- H:3776–3805 ties aux backing to bmmu callbacks. H:6961–6965's `release_aux_data`
  only clears size; VD:594–630's callback decrements accounting and frees aux on
  final aggregate use. Borrowed aux must outlive users independently of picture
  index reuse and descriptor return.

**Smallest bounded route:** retain compressed precision for both layers and reuse
matching target import primitives only after layout/address/lifetime proof.
Basic FBC offers a less producer-bound layout *if* the selected HEVC mode can
produce it correctly; scatter retains additional page/address-domain obligations.
Neither is selected as a working route here. No new general buffer framework,
8-bit conversion, proprietary allocator transplant or generic DMA-BUF claim.

## 3. Decode readiness, retirement and drain

| Boundary / owner | Established event | What must remain separate |
| --- | --- | --- |
| **DB-FRAME — input/picture/pair owners** | Firmware switch, per-layer POC/reorder and A's PTS/pointer pair map above | One generation/AU identity must bind BL, EL and finalized aux through reorder, missing layers, seek and index reuse. L2/L4 remain upstream obligations |
| **DB-READY — decoder/output owner** | H:4537–4622 selects output and applies error policy, with conditional Dolby aux delay. H:10730–10825 optionally posts early, then signals decoder fence success/error | Publication can precede completion. Require both needed surfaces complete/visible, aux finalized and identity validated before pair-ready; decoder fence is not display-retire fence |
| **DB-RETIRE — DPB owner** | H:4801–4860 clears `referenced`/MV ownership via RPS | Returning output does not drop decode references |
| **DB-RETIRE — output owner** | H:9683–9787 decrements `vf_ref`, clears `output_ready` at zero, with optional fence deferral. H:6585–6624 normally requires `output_mark`, `referenced`, `output_ready`, `vf_ref` all zero before reuse | Geometry-change path H:6441–6469 checks the first three, requiring consistency with `vf_ref`. Optional fence-slot/refcount logic is not a universal last-reader protocol |
| **DB-RETIRE — pair owner** | D:966–986 puts BL through provider; on success and Dolby enabled, A:5112–5182 removes pair entries and puts EL outside lock | BL and EL have separate releases. Keep each layer's DPB, output, aux, header/body and downstream reads until all owners finish; display final-read proof belongs to `c54.4` |
| **DB-DRAIN — scheduler/input owner** | VD:3146–3207 requests both layers disconnected and waits for inactive completions; VD:5122–5147,5301–5307 acknowledges scheduler removal. IN:1213–1246 releases input; reset retains swap storage | Scheduler inactivity is not all-consumer retirement. Disconnect timeout performs conditional stop/IRQ actions but still returns zero |
| **DB-DRAIN — local decoder owner** | H:13932–14000 stops timer/engine/IRQ, unregisters hooked provider, uninitializes local memory, then flushes/cancels work and releases boxes | Source ordering is not proof earlier memory release is safe against every reader. Whole-chain quiescence/borrow exclusion still required |

Further failure edges are explicit:

- H:14770–14803 handles force-exit and input-error ownership; H:14970–15066
  stops engine/timer, waits for search completion, releases core and calls
  scheduler callback. H:12545–12557's search wait logs/breaks on timeout.
- H:6989–6996 can run VD:5593–5625's **void** MMU DMA check before tail trim.
  The helper breaks on timeout without returning failure. Neither this wait
  nor swap-save timeout proves safe page/context reuse.
- VD:4222–4267 resets both instances and reconstructs input/providers.
  H:15506–15542 cancels work/frees/reinitializes, but callback logs initialization
  failure without returning it. Reset invocation is not successful new generation.
- H:16487–16545 removes decoder before optional fence release, advances timeline,
  waits up to two seconds and drops timeline reference even on timeout.
  Forced signaling cannot prove successful decode, pair completion or display drain.

Target comparisons reinforce, rather than solve, these distinctions.
TD/esparser.c:354–369 source DONE means parser consumption; capture completion
has a separate path. TD/codec_vp9.c:1188–1228,1406–1439 retains reference/previous
frames after capture DONE; its drain removes local reference records.
TD/vdec.c:107–128 uses 50 ms IRQ inactivity before local drain/stop;
TD/vdec.c:396–436 returns remaining queues ERROR. Neither supplies paired-generation
cancellation or downstream last-read acknowledgment.

**Required drain predicate:** stop new submissions/pairs; cancel old-generation
publication; obtain successful inactivity/engine-DMA acknowledgment for both
layers; synchronize IRQ/work/timer callbacks; resolve DPB/output owners and aux
borrows; then obtain display/composer final-read and parser teardown acknowledgments
before releasing storage. Timeout/error keeps uncertain storage retained and the
pair stopped, rather than reporting success. This is a design acceptance condition,
not a verified implementation or authorized reset procedure.

## 4. Public alternative: useful codec source, not a paired solution

The public [v3 HEVC codec patch](https://lists.infradead.org/pipermail/linux-amlogic/2023-March/015949.html)
was posted by Christian Hewitt on 2023-03-14, authored by Maxime Jourdan with
Benjamin Roszak changes. Pin: Message-ID
`20230314114318.4057353-3-christianshewitt@gmail.com`, patch **v3 2/2**; decoded
PRE-text SHA-256 `d1ff887065358f9323a68e52f26ff0c3b2f40003214f13e48f64afb00da9f813`.
Response and transformation provenance remain in O. New codec/header declare `GPL-2.0+`
(ALT:38–42,1507–1511). This is versioned public source for comparison, not a
firmware grant or a merged commit at T. No patch applied or firmware fetched.

ALT:1256–1437 provides concrete POC/RPM/reference/segment work worth reusing as
analysis input. Its threaded handler accepts `HEVC_SLICE_SEGMENT_DONE` and aborts
other statuses (ALT:1454–1485), not the rc1 Dolby `0x50/0x51` protocol.
ALT:1545–1613 adds HEVC formats only to GXBB/GXL/GXM, using `gxl_hevc.bin` and
NV12M capture. Internal G12A/SM1 register branches and FBC/MMU helpers
(ALT:815–884) do **not** add a G12A format entry or prove G12B support.
The six-file patch does not add master/slave scheduling, generation-bound aux/pair
publication or two high-precision exports. Its common-helper calls do not turn
NV12M into precision-preserving output.

Search scope: one mainline/Amlogic HEVC source query, followed to the primary
mailing-list patch and reply. One search engine timed out. This establishes a
real alternative source candidate, not absence of all newer providers. Baseline
stays T; a newer branch, different firmware or full vendor transplant is not
silently substituted. Applicability, prerequisite patches, compiled API and
runtime behavior were not tested.

## 5. Bounded obligations and cross-track handoff

These are the smallest required research/design closures, not an implementation
backlog or a claim that closing this source-report Bead clears them.

| ID / owner | Required closure | Acceptance evidence / stop condition |
| --- | --- | --- |
| **P1 — HEVC/context provider** | Exact supported RPM/status/role/POC/reference ABI and exclusive core ownership; transactional shared-ring save/restore with meaningful error results | Source/firmware ABI plus later authorized fault tests: save/restore timeout cannot set usable validity, advance reclaimable input or start either layer from uncertain state. F1–F3 unresolved means no load/use |
| **P2 — paired producer/readiness** | Generation/AU identity across both layers, reorder and aux; bounded pair table/borrow ownership; explicit missing-layer/error/EOS handling | Source invariants and finite counterexamples for POC/PTS reuse, missing/duplicate EL, late aux, table exhaustion and seek. Neither layer handoff nor decoder fence alone publishes pair-ready. Join L2–L4, not an invented library mapping |
| **P3 — both surface exports/imports** | Exact per-layer depth/chroma/crop/FBC layout and complete storage lifetime; validated decoder/composer/display DMA and security domains, producer visibility and consumer ordering | Two concrete descriptors/allocations plus address and retention proof. Reject unsupported precision, mapping, modifier or secure-domain transition; no 8-bit fallback or header-only lifetime assertion |
| **P4 — failure-aware retirement/drain** | Separate DPB/output/aux/scatter/header owners; explicit generation cancellation and successful pair-wide quiescence; failure-propagating reset/stop | Fault cases cover decode error, MMU wait, disconnect/reset failure and outstanding fence/borrow. No page/aux/index reuse while any decoder or downstream owner remains; timeout is unresolved, not drained |

- `c54.4`, refined by `c54.14`–`c54.16`, receives two validated surfaces and their
  readiness/retention obligations. It owns composer/resource access, control-to-pair
  transaction, physical latch, last read and output/HDMI integrity. Decode completion
  cannot close DB-LATCH or display retirement.
- `c54.9` owns parser/control callback and unload exclusion; aux borrow ownership
  must join that contract before P4 can clear. Module framing remains `c54.10`.
- `c54.11` retains proprietary submission seam and L1–L4; `c54.12` retains exact
  firmware/access F1–F3. `c54.17` owns effective build/config/reference identity.
- `c54.5` reconciliation receives P1–P4 alongside those blockers. This report
  resolves source search/design boundaries, not mainline integration readiness.

## Verification and limits

O `evidence-checks.json` records fresh reused/new response hashes, M/C tree joins,
complete target decoder inventory, source-text transformations, citation bounds
and local links. O `context-peer.json` and `lifetime-peer.json` retain read-only
investigations; primary source, not peer prose, supports claims. O
`independent-review.json` and `verification.md` retain review disposition and
final commands. Hash/range checks are not semantic or hardware proof.

No compiled ABI, selected firmware bytes, effective parameters/DT, security-domain
mapping, cache/fence timing, FEL reconstruction, calibrated pictures, performance
or hardware drain was verified. Existing offline tests do not exercise paired
HEVC. Nix/uv build-install checks remain outside source-only authority.
**Research acceptance only; integration stays NO-GO.**
