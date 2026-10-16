# Paired decode, firmware and buffer contract

Bead: `dovi-ko-reverse-eng-jd2.4`. Checked: 2026-10-16 UTC.

## Current provider evidence — 2026-10-16

[Provider resolution `c54.3`](mainline-decode-provider-resolution.md) supersedes
this report's historical unavailable-source/per-file-intake status. Rc1 source
identity now joins H/A/V/D anchors; exact player, paired scheduler, startup and
firmware loader sources are retained. The selected target binds G12A Meson vdec,
which lacks registered HEVC and paired scheduling and exports 8-bit capture.
Target DRM does accept Amlogic compressed 10-bit surfaces, but no paired Dolby
producer/composer/lifetime join is proved. `c54.11`–`c54.13` resolve concrete input,
firmware-access and paired-surface mechanisms. Original observations below remain
historical; no build/runtime or compatibility pass follows.

## Result and scope

**Bounded source contract/gap report, not a selected-target compatibility pass.**
Retained nightly sources expose paired scheduling, auxiliary metadata, conditional
PTS pairing, compressed/canvas surfaces and return paths. They do not establish
installed rc1 correspondence or a target provider for any required edge below.
Missing retained evidence is not evidence that mainline lacks a capability.

The [approved baseline](mainline-target-baseline.md) selects Linux v7.2.11,
commit `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`, unchanged ARM64 defconfig
and `meson-g12b-ugoos-am6.dts`. Case: same S922X-J, Profile 7 FEL,
3840×2160 at 24000/1001 fps, standard TV-led DV. Supported matching vendor-stack
correctness is a premise, not measured equivalence or observed FEL contribution.

Reference is user-reported installed Piers rc1
`75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af`, kernel 5.15.196. Its reported
on-disk module SHA-256 `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`
matches the retained module; loaded bytes remain unattested. C/M below belong to
acquired nightly `cce45f9617843a3b5a1a6bcc748ed1b81ed9a614`, **not verified rc1
sources**. Historical installed 4.9 evidence is not substituted for this baseline.

Recovery used only `bd show` for `jd2.3`, `jd2.4` and their referenced artifacts;
no prior transcript or other Bead history. No acquisition, vendor execution,
device access, build/install, kernel patch or push. No new tooling is needed.
Shared pointers remain assigned to `jd2.7`; hardware/display programming to `jd2.5`.

## Evidence keys and pins

All observations below are static source facts, conditional on compiled options
and runtime branches. Source presence does not show the selected case takes them.

- **C**: common_drivers `8a89a9aae1cb7c7993cc20b943491af435b31801`, private root
  `artifacts/dovi-ko-reverse-eng-c4t/oracle/sources/common_drivers/`.
- **M**: media_modules-aml `c15aebb1ac93028d0aceadf8f35dda2204d33424`, sibling root
  `artifacts/dovi-ko-reverse-eng-c4t/oracle/sources/media_modules-aml/`.
- **S**: C `drivers/media/enhancement/amdolby_vision/amdv.c`, SHA-256
  `9b31935c5152fdda6c9263a505ee919b3a5b18b6ad547830a3719627c4306ffe`.
- **H**: M `drivers/frame_provider/decoder/h265/vh265.c`, SHA-256
  `3d834c811036ab876da8a2e69e969697eb9c32f732e9bc00a40d8e24b24431b6`.
- **V**: C `include/linux/amlogic/media/vfm/vframe.h`, SHA-256
  `f765417f2d92374cf421125b850dd9d20b320188b18e3aea5b0165c5884e20c6`.
- **D**: C `drivers/media/video_sink/video.c`, SHA-256
  `026310e5c851e7c0212a7bcf4e818193fbfff7c7938278642cdd201042c594ff`.

Fresh size/SHA-256 checks match predecessor `source-provenance.json`; all four
files equal their selected regular archive members. C archive SHA-256 is
`6bd236f539c53d54a83b126d418780f9cb19732ed08645fb08b05a0bf21ffb28`, M archive
`8ffaeae0d206a14d5577fed398576a636a79248ba5f12b85a65a16114697ccfa`.
Original URLs/retrieval provenance remain in [8wj](8wj-acquisition.md) and
[source inventory](mainline-source-inventory.md). Fresh records, including member
paths and tool version, are under
`artifacts/dovi-ko-reverse-eng-jd2.4/oracle/verified-inputs.json`.
This task inspects retained sources, not new binary internals or a REA runtime.

## Producer–consumer edges

**For every B01–B10 row, exact selected-target provider/file/symbol and compatible
semantics are unavailable.** Rc1 provider correspondence is also unavailable.
The third column defines proposed adaptation/proof obligations, not implemented
interfaces or invented mainline paths. Generic V4L2, DMA-BUF or DRM availability
cannot fill these cells. The source inventory bounds missing-source intake.

| ID / edge | Retained source fact or explicit upstream gap | Proposed adaptation / unresolved proof |
| --- | --- | --- |
| B01 player/demux → coded BL/EL/RPU input | Player/demux source pin and submission ABI unavailable. H:14634–14684 shares decoder input-context flags and shift-byte count between master/slave; this is not a demux trace | Establish container extraction, layer ordering, access-unit boundaries, timestamps, backpressure, EOS and discontinuity propagation. Exact lawful test stream bytes/hash missing |
| B02 input/decoder → paired scheduling | H:15007–15016 uses `switch_dvlayer_flag` and `vdec_set_next_sched` to select slave/master or self | Identify scheduler implementation, context-save/input ownership, POC/reorder rules and starvation/error handling. Two decoder instances do not prove synchronized FEL decode |
| B03 decoder → firmware/access service | H:15379–15423 calls `amhevc_vdec_loadmc_ex`, with MMU/swap alternatives, `fw_tee_enabled` branch and force-exit on load failure | Resolve exact loader implementation, selected variant/bytes, lawful access, firmware ABI, secure memory and core ownership; see firmware section |
| B04 hardware auxiliary data → picture metadata | H:6818–6965 `set_aux_data` builds tagged length-prefixed records; `release_aux_data` clears size. H:11120–11143 `dolby_get_meta` can attach EL-derived Dolby metadata to BL picture | Preserve record format, bounded lengths, layer association and metadata lifetime. Auxiliary data is not an independently owned RPU copy by default |
| B05 picture metadata → Dolby parser/control path | H:9796–9844 `vh265_event_cb` returns picture aux pointer/size and EL flag. S:9610–9652 requests aux, then conditionally falls back to `src_fmt` SEI; S:9834–9954 handles EL metadata and retained state | Keep parser instance, framing/error/reset semantics from [module contract](mainline-module-contract.md); prove metadata cannot outlive/refer to a recycled picture |
| B06 decoded BL/EL → frame association | S:9834–9954 gets `dveldec` EL, conditionally compares `pts_us64`, stores pair and derives EL/half-size flags. S:11381–11423 peeks/waits/skips older EL | Preserve identity across reorder/drop/seek, not only timestamp equality; pair exhaustion, mismatch and cancellation need explicit ownership outcomes |
| B07 decoder picture → surface descriptor | H:10245–10375 fills compressed/scatter/canvas addresses, crop, dimensions, handles and component bit depth. V:642–777 declares corresponding fields and secure-memory indicator | Prove target format/layout/addressability/import, chroma geometry and precision compatibility; no implicit 8-bit double-write or copy conversion |
| B08 pair + settings → display consumer | D:2993–3031 `dv_toggle_frame` updates metadata, obtains associated EL with `amdv_vf_peek_el`, and distinguishes setting success/bypass/failure | Join both surface identities and the matching metadata/control generation at display latch; register sequencing, HDMI and final completion belong to `jd2.5` |
| B09 consumer return → decoder reuse | D:966–986 calls BL `vf_put` then conditional `amdv_vf_put`; S:5112–5182 detaches pairs under lock then returns EL outside lock. H:9683–9787 queues returned vframe and decrements picture `vf_ref`, with optional fence deferral | Establish all reference holders and final hardware-read completion before reuse/free. BL return, EL return, decoder references and display completion are distinct events |
| B10 discontinuity/error/stop → whole-chain drain | H:15506–15542 stops running core, cancels work and reinitializes local state. H:16487–16544 advances/waits fence timeline on removal. S:2189–2292 handles light provider unregister, with multi-mode TODO | Need player-to-display generation/drain contract for seek, drop, reset, EOS and stop. These local routines alone do not establish complete quiescence |

## Pair identity, metadata and failure handling

**Observed.** `set_aux_data` reads `HEVC_AUX_DATA_SIZE`, selects prefix/suffix,
filters tags according to `dv_meta_flag`, writes payload lengths in big-endian
bytes and tag/header fields, and copies low bytes from groups of auxiliary words
(H:6818–6965). Existing guards are not a complete malformed-input bounds proof.
`dolby_get_meta` can put Dolby-only data from the EL decoder into the master's
current picture and non-Dolby data into its own picture (H:11120–11143). Thus
“RPU belongs to whichever decoder emitted it” is not a safe replacement rule.

`vh265_event_cb` selects a picture by low/high bytes of `vf->index`, returns its
auxiliary pointer/size under `h265_lock`, then unlocks (H:9796–9844). It does not
transfer a newly allocated copy. **Inference/obligation:** consumer retention must
keep that picture storage valid, or copy validated metadata before return.
The provider call alone does not prove lifetime after unlock.

S:9834–9954 accepts an EL when timestamps match **or PTS checking is disabled**.
It stores BL/EL pointers through `amdvdolby_vision_vf_add`, sets half-size false
when widths match, and separately applies MEL/FEL policy. `req.dv_enhance_exist`
can set `el_flag` even after the pair-get branch; an EL flag alone is not evidence
of a valid retained pair. Successful EL metadata parsing sets `src_bdp = 12`;
that scalar is not proof of 12-bit decoded planes or final HDMI precision.

S:11381–11423 returns distinct conditions for matching, future, or missing EL and
gets/puts older EL. Callers' complete policy and configured flags remain unproved.
S:5228–5268 inserts into the first free entry of a 16-entry pair array, with no
returned full-table error. The inspected mismatch branch in S:9834–9911 logs a
nonmatching acquired EL without a local put. These are **bounded source concerns**:
caller/scheduler invariants may exclude them; no runtime leak is claimed. A port
must prove exclusion or define recovery, not silently inherit an assumption.

**Proposed invariant:** identify each playback generation and decoded access unit,
associate BL + EL + RPU/control state once, and retire that association explicitly.
PTS, pointer identity and picture index are observable vendor fields, not globally
unique identities across seeks or buffer reuse. Exact implementation remains
unselected; no new ABI or queue mechanism is proposed here.

## Surface representation and precision

H:10245–10375 distinguishes compressed-only, scatter/MMU, mixed and double-write
paths. Under MMU, `compBodyAddr` can be zero while `compHeadAddr` and handles carry
meaning; zero body address is not automatically a missing frame. Other branches
use a body address plus compression-header offset. Canvas may be an encoded value,
zero, or `-1` with two explicit canvas configurations. These are not interchangeable
with a linear userspace pointer or a generic DMA-BUF descriptor.

The same range exports source crop, compressed dimensions, cropped visible
width/height, memory handles, luma/chroma 8/9/10-bit flags and saving mode. It
explicitly replaces bit-depth flags with 8-bit when `VIDTYPE_COMPRESS` is absent.
**No claim that an uncompressed/double-write route preserves FEL precision.**
Before selecting any target surface route, prove actual component precision,
packing/stride, chroma ordering/subsampling, compression/header/scatter layout,
crop origin and scaling, alignment, security domain and both consumers' access.
The selected stream profile alone proves none of these memory properties.

V:642–777 provides `pts_us64`, indices, addresses, canvas configuration, dimensions,
bit depth, `mem_handle`, `mem_head_handle` and `mem_sec`. A struct declaration does
not establish allocation ownership, physical/DMA address equivalence, secure
mapping permissions or cache visibility. Retain compressed precision where needed;
do not insert a screenshot, GPU copy, 8-bit conversion or guessed format modifier.

## Firmware service and lawful access

H:15379–15423 skips reload when `mc_loaded` is set. Otherwise it selects
`hevc_mmu_swap`, falls back to `h265_mmu` on failure, uses `h265_mmu` without swap,
or passes a NULL variant on the non-MMU branch. Failure disables HEVC, sets
`DEC_RESULT_FORCE_EXIT` and schedules work. TEE/swap branches restore or save
`HEVC_STREAM_SWAP_BUFFER2`; the diagnostic distinguishes TEE/local.

These observations identify a **transitive decoder firmware service**, not a
`dovi.ko` import or proof that the module itself calls TEE. Firmware names are
selectors, not verified filenames/hashes. Unknowns remain:

- Which branch, microcode revision and bytes the selected rc1/G12B case uses.
- Loader/provider implementation, secure-world service ABI, authorization,
  provisioning and secure/local selection semantics.
- Whether retained firmware can lawfully be loaded by the selected target;
  availability, access rights and redistribution rights are separate questions.
- Core reset, memory-domain and context-switch compatibility with paired decode.

Do not bypass checks, spoof chip identity, assume local loading is equivalent to
TEE, or infer rights from an accessible file. No firmware was acquired or run.
An unavailable lawful access path blocks feasibility, regardless of symbol match.

## Ownership, ordering and discontinuities

**Observed return chain.** `dvel_vf_get/put` wraps provider get/put and notifications
(S:2156–2181). Pair lookup returns the associated pointer (S:5185–5226); pair return
detaches under `amdv_lock`, then calls provider put outside that lock
(S:5112–5182). D:966–986 returns BL first and calls Dolby pair return only when
Dolby is enabled. Full disable/unregister ordering and concurrent readers need
separate proof; do not infer safety from the presence of a spinlock.

H:9683–9787 optionally defers a returned frame when its fence is unsignaled or
when signaled with a particular reference count. Otherwise it enqueues the
vframe for reuse, releases its fence, decreases top/bottom picture `vf_ref` and
clears output state at zero. This is a concrete vendor reference/fence convention,
not proof that every decode path enables fences or that a fence covers display
reads. Queue-full/error/cancellation and helper semantics remain unverified.

**Required ordering, not measured behavior:**

1. Input ownership and visibility precede hardware consumption.
2. Decode writes and auxiliary metadata become visible before parser/composer use.
3. Paired surfaces and matching settings remain stable through display latch/use.
4. All hardware reads, software references and pending work finish before reuse.
5. Cancellation/error completes every outstanding owner exactly once; stale
   callbacks cannot attach old metadata to a new playback generation.

Allocator/cache-maintenance, DMA mapping, IOMMU/security and fence-helper closure
are unavailable in this inspection. A provider return, signaled decode fence or
register-DMA completion does not by itself prove all five steps. CPU locks do not
substitute for DMA/cache ordering; generic DMA-BUF support does not establish it.

| Transition | Retained fact | Remaining whole-chain obligation |
| --- | --- | --- |
| Drop / late EL | S:11381–11423 discards older EL; S:9917–9954 avoids saving some metadata state on drop and can reuse prior state | Define matched BL/EL drop, parser-state advancement, eventual return and no stale settings |
| Seek / discontinuity | Player contract missing; local reset exists | Drain old generation, reset both decoders and appropriate parser state, invalidate queued pairs/settings, then resume at a valid stream boundary |
| Reset / failure | H:15506–15542 stops core, synchronously cancels work, frees canvas/local state and reinitializes; init failure is logged | Prove callers exclude live surface users, drain interrupts/fences and handle failed restart; local reset is not end-to-end exclusion |
| Provider unregister / stop | S:2189–2292 clears legacy associations but multi-mode branch is TODO; H:16507–16544 stops decoder and releases core/status/fences | Resolve actual selected path and all retained BL/EL references; TODO is not evidence of safe multi-mode teardown or proof of a runtime defect |
| EOS / fence teardown | H:16487–16505 advances timeline, waits up to 2000 ms, logs timeout then puts timeline | Prove EOS drains both reorder queues and metadata; timeout/forced signaling cannot be treated as observed hardware completion |

## Exported boundaries for display and synthesis

These are report identifiers, **not implemented interfaces**. `jd2.5`/`jd2.6`
should join them to exact providers or retain gaps:

| Boundary | Information/invariant to preserve | Related edges |
| --- | --- | --- |
| DB-FRAME | Playback generation, access-unit identity, BL/EL association, timestamps and metadata/control instance; no pairing by timestamp alone | B01, B02, B04–B06 |
| DB-SURFACE | Both surface descriptors, visible/compressed geometry, crop, precision, layout and security/access domain | B03, B07 |
| DB-READY | Decode/aux visibility and completion required before metadata/composer/display consumption | B04, B05, B08 |
| DB-LATCH | The settings generation and paired surfaces used for one display transition; failure/bypass must not reuse unrelated state | B05, B06, B08 |
| DB-RETIRE | Last consumer completion, retained references, exactly-once BL/EL return, decoder reuse eligibility | B09 |
| DB-DRAIN | Drop/seek/reset/EOS/stop cancellation and generation change, including errors and outstanding fences | B10 |

## Verdict, verification and next gate

B01–B10 have either retained source coordinates or an explicit missing edge.
**Target provider comparison and paired-decode feasibility remain blocked.**
The smallest proposed route still preserves same-chip hardware and required
precision; no evidence here supports replacing the pipeline with a second decoder
plus DMA-BUF, a symbol shim, or a lossy surface conversion.

Next resolving gate remains the [source inventory's](mainline-source-inventory.md)
separately approved seven-file, 896 KiB maximum text intake to establish target
seeds and rc1 source identity. It is not approved or performed here and cannot
itself close all decoder/player/firmware/include gaps. Further acquisition needs
its own exact manifest. No speculative source crawl, firmware fetch or device
trial follows from this report.

Private `artifacts/dovi-ko-reverse-eng-jd2.4/oracle/verification.md` records fresh
hash/member, source-coordinate, local-link, shell/TOML, diff and offline test
checks. Tests exercise existing synthetic tools, not firmware, paired decode,
cache ordering or FEL playback. No code, callers, fixtures, config or exports
change. Hardware/runtime obligations and reference-picture qualification remain
open; pictures and VDIN stay deferred.
