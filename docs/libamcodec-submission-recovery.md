# libamcodec submission and dual-track recovery

Bead: `dovi-ko-reverse-eng-c54.11`. Checked: 2026-10-16 UTC.

## Result and scope

**Caller contracts recovered; exact proprietary library boundary remains blocked.**
Kodi retries `AddData(false)` despite the Amlogic wrapper's contrary comment.
Its FIFO pairs opposite layers, not access-unit identities. The inner write helper
preserves a suffix on EAGAIN, but the outer function can return true after an
error, or reset/return false after the 100th successful helper call. Queue-empty,
local reset and output-queue EOF are not paired-stream or hardware drain proofs.
These are source-admitted paths, not observed playback failures.

This source-only report advances B01, DB-FRAME and DB-DRAIN from
[decode/provider resolution](mainline-decode-provider-resolution.md). It does
not change Kodi, drivers, dependencies, configuration, public APIs or playback
policy. Pictures and VDIN remain deferred. Recovery used only the requested
`c54.10`/`c54.11` Beads and their referenced artifacts, then directly related
pinned public text. No prior transcripts or unrelated Beads were recovered.
No binary acquisition, vendor execution, build/install, module load, device
access, mount, bypass, deployment or push occurred.

## Identities and source ledger

All [baseline](mainline-target-baseline.md) pins remain unchanged:

| Key | Immutable revision |
| --- | --- |
| Linux | `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea` |
| CE | `75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af` |
| M | `c15aebb1ac93028d0aceadf8f35dda2204d33424` |
| C | `4dbe1c27ae176fde4c1cbef7506618fd7f62b976` |
| X | `4665ec22a4095ede758672c5d199802ce7efe916` |

Selected module SHA-256 remains
`f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`;
installed/loaded identity remains unverified. S922X-J, Profile 7 FEL and standard
TV-led output remain the target, not inferred runtime facts.

Private roots: **O3** = `artifacts/dovi-ko-reverse-eng-c54.3/oracle/`;
**O** = `artifacts/dovi-ko-reverse-eng-c54.11/oracle/`. Files use
`X-<path with / replaced by __>.body`. All following X paths are relative to
`xbmc/cores/VideoPlayer/` unless stated otherwise. Citations refer to retained
source line numbers, not comments as proof of behavior.

| Alias | X source path | Evidence root |
| --- | --- | --- |
| XP / XPH | `DVDCodecs/Video/DVDVideoCodecAmlogic.cpp` / `.h` | O3 / O |
| XA / XAH | `DVDCodecs/Video/AMLCodec.cpp` / `.h` | O3 / O |
| XB / XBH | `xbmc/utils/BitstreamConverter.cpp` / `.h` | O3 / O |
| XD | `DVDDemuxers/DVDDemuxFFmpeg.cpp` | O3 |
| P | `VideoPlayer.cpp` | O |
| V / VH | `VideoPlayerVideo.cpp` / `.h` | O |
| Q / QH | `DVDMessageQueue.cpp` / `.h` | O |
| I | `DVDCodecs/Video/DVDVideoCodec.h` | O |
| DP | `Interface/DemuxPacket.h` | O |

O `acquisitions.json` records ten new direct text responses: URL/final URL,
UTC retrieval times, exact command, size, SHA-256 and Git blob identity. Every
new body matches the complete retained O3 `X-tree.body`; reused bodies are
rechecked against O3 acquisitions. `reused-sources.json`, `evidence-checks.json`
and `tool-versions.txt` preserve the joins. Hash/tree agreement is integrity
and repository correspondence, not signed authenticity or installed-build proof.

## L1 — exact library seam: concrete acquisition blocker

The [selected CE recipe](https://raw.githubusercontent.com/CoreELEC/CoreELEC/75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af/projects/Amlogic-ce/packages/multimedia/libamcodec/package.mk):5–23 declares:

- Coordinate `d28bf07facc8727de52ba1f70c1362f9e19adc25`;
  `libamcodec-aarch64-d28bf07facc8727de52ba1f70c1362f9e19adc25.tar.xz`.
- Declared archive SHA-256
  `53134b39125ac5c3d4338cde57c6ec444154628fe17dc1a808a98ef171b2914e`.
- `PKG_LICENSE="proprietary"`; source host `sources.coreelec.org`; manual
  copy of package contents into sysroot, then `usr/lib` into image.

This is a recipe coordinate and expected digest, **not acquired bytes, a verified
source commit or a rights grant**. Exact-coordinate web search retained in O
`lib-search.json` returned a recipe mirror, not matching implementation; its
engine also reported an error. That bounded search does not prove no source
exists. Neither existing evidence nor this search supplies matching authorized
implementation/headers. No historical public libamcodec substitutes for it.

XA:179–259 resolves `libamcodec.so` dynamically; XA:262–289 copies parameters
including `dv_enable`. The selected source sets `noblock=0`, ES-video stream type
and default frame mode (XA:2310–2322). These fields do not prove actual open flags.

| Call boundary | Sourced caller behavior | Still unproved inside exact library |
| --- | --- | --- |
| `codec_init` | XA:2474–2504 passes translated parameters/config; nonzero error returns false | Node selection, handles, open flags, ioctl order/numbers/layout, partial-init unwind |
| `codec_checkin_pts_us64` | XA:686–695 calls only for ES and nonzero `avpts`; nonzero result becomes write failure | Handle, timestamp unit/offset association, duplicate check-in behavior, ioctl ABI |
| `codec_write` | XA:717,780 passes header or current payload suffix; treats positive count as accepted bytes | Actual write/transport node, count/error/errno contract, zero progress and interruption |
| `codec_reset` | XA:2744–2757 pauses, resets, sets delay, reinitializes packet and feeds headers; return ignored | Which instances/rings/PTS records are cleared; cancellation/quiescence and error handling |
| `codec_close` | XA:2658–2670 calls close, then releases packet/header memory; return ignored | Handles/resources released, asynchronous references, completion/error contract |
| `codec_get_vbuf_state` | XA:3159–3177 ignores return, reads local `buf_status` | Whether failure initializes output, valid size/free/count invariants |

M `amstream_dves_hevc` remains a kernel-side candidate from the predecessor,
**not a verified player-to-node join**. Kodi's separately opened capture/control
path is not evidence for the encoded-input node.

### Prepared static-inspection scope — not authorization

Resolve L1 with either supplier-authorized source plus build/source-to-archive
identity, or separately approve acquisition of the exact named archive from the
recipe host. Before acquisition, confirm lawful access and inspection rights;
public hosting is not redistribution permission. Record URL/final URL, UTC,
actual SHA-256, tool versions and exact member paths. Stop on digest mismatch,
missing rights, unexpected members or source/version ambiguity.

Inventory first; inspect only library and matching headers under ignored O.
Never execute archive scripts, load the library, install sysroot contents or use
`ldd`. Bound extraction against absolute/traversal paths, escaping links and
resource exhaustion. Static ELF architecture/symbol/relocation/disassembly must
establish the five calls above, struct layouts and return/errno semantics; the
filename alone establishes none of these. Preserve original archive and derived
member hashes; do not commit vendor bytes. This plan requires a separate informed
approval before download/inspection; this report neither requests nor consumes it.

## C1 — caller chain, ordering and retry

1. XD:2052–2176 marks BL/EL using video/HDR configuration; it can synthesize
   Profile 7 configuration. XD:1137 reads `av_read_frame`; :1218–1239 copies
   payload/timestamps; :1344–1345 copies role flags. No AU matching is added.
   Actual container/libavformat packet granularity and ordering are external
   premises, not proved by this wrapper.
2. P:1081–1102 skips EL in default video selection. P:2023–2063 routes selected
   video normally but sends an otherwise-unselected `isELPackage` directly to
   the video worker with `drop=false`. That fallback does not validate membership
   in the selected BL pair. P:2122–2149 applies stream-change, continuity,
   start/EDL handling to selected video; EL fallback bypasses these checks.
3. Both layers receive common timestamp-offset correction (P:1280–1303,
   :2729–2737); selected-video continuity can additionally adjust or invalidate
   timestamps (P:2767–2835). Thus incoming timestamps need not remain symmetric.
   The worker still submits packets marked drop: it sets codec control first
   (V:557–604); XP:846–859 marks output-drop and forwards drain. Do not equate
   an EDL/drop flag with removal of encoded bytes before pairing.
4. Q:88–198 inserts ordinary messages at front, consumes back. `PutBack`
   inserts at the consumption end. V:604–650 **requeues the same message on
   false**, then temporarily services priority/output work. VH:101 fixes default
   retry priority to zero; V:296–300 calls `PutBack`. Priority messages, flush,
   abort and reconfiguration may intervene. XP:504–507's no-retry comment is stale.
5. I:155–159 defines true as consumed **or resubmission useless**. Therefore
   true is not, even at interface level, proof that all bytes reached hardware.
   XPH has no `GetConvergeCount` override; I:189–192 returns zero. V:606–612
   therefore retains no convergence replay packets for this implementation.
   The generic `VC_FLUSHED` replay loop does not recover its previously accepted
   Amlogic packets (V:675–690).

This closes the inspected selected-player path and its direct declarations.
It does not claim every external inputstream/demux plugin validates one AU per
packet, or that all possible X codecs share these semantics.

## C2 — pair ownership, conversion and sufficient premises

XPH:29,114 retains only `(data, size, isEL)`. XP:559–605 compares incoming role
against **FIFO front** and converts BL first. If no opposite front or conversion
returns false, it allocates/copies incoming data, appends it and returns true.
No pair ID, timestamp, generation, queue bound or allocation-null check exists
at that append. Allocation success and representable padded size are required;
this is not an untrusted-input memory-safety audit.

XP:692 submits combined data with **current incoming packet's** DTS/PTS, not
saved counterpart's. Only downstream true pops/frees the saved front (:708–714)
and publishes/commits metadata (:694–705). Downstream false retains front and
upstream retries current message. Conversion runs again on retry.

| Sequence / condition | Source-admitted consequence |
| --- | --- |
| `BL0, BL1, EL0, EL1`, all conversions/writes succeed | FIFO pairing can work without strict alternation: `(BL0,EL0)`, then `(BL1,EL1)` |
| `BL0, EL1` after lost EL0/BL1 | Opposite roles permit wrong-AU conversion; no identity check rejects it |
| `BL0, BL0-duplicate, EL0, BL1, EL1` | First pair consumes original BL0; EL1 then sees duplicate BL0 at front, not BL1 |
| `BL0, EL0` with conversion false | EL0 is appended behind BL0 and caller considers it consumed; later EL1 can pair with BL0, leaving EL0 pending |
| Pair succeeds, downstream false before writes | Saved front stays; same incoming message retries before ordinary successors; no automatic packet loss from false alone |
| Pair succeeds, downstream error reported as true | Saved front is popped and current message consumed although byte suffix may be missing (C3) |
| Unmatched same-layer run or final BL | Private queue can grow; ordinary queue can empty while packet remains unsubmitted. Reset/close frees it; drain does not pair it |

**Sufficient FIFO identity premise:** one packet per complete corresponding layer
AU, exactly one BL and one EL per AU, identical per-layer AU order, only the
selected pair/generation, no duplicates/loss, and each attempted pair successfully
converts and submits before processing later ordinary packets. Bound maximum
inter-layer skew and input sizes. Inductively the queue contains only one layer;
its oldest entry corresponds to the next opposite-layer arrival. Strict global
BL/EL alternation is sufficient but unnecessarily strong. Timestamps for both
members must also have the intended common media-time meaning, since either may
arrive second. No inspected upstream code enforces all these premises.

### Preserve coded-stream and FEL policy

XB:821–934 emits BL NALs then EL NALs. Type 62 RPU is retained or processed by
configured libdovi policy; non-RPU EL is wrapped unless `m_convert_dovi` removes
it. XB:1528–1571 prefixes those EL payloads with `00 00 01 7e 01`; RPU gets a
four-byte start code. This is one coded stream, not two raw-frame submissions.
The dual converter assumes four-byte lengths when `m_convert_bitstream` is true;
otherwise it uses the Annex-B-to-length helper. Require valid, fitting lengths,
initialized buffers, successful allocations and correct representation. Its
clamped lengths and success bool are not full HEVC/RPU validation.

Conversion false is specifically possible at XB:842–845 dynamic-buffer opening;
libdovi parse/no-rewrite failure returns null and retains original RPU instead
(XB:890–908, :2131–2181). `BitstreamAllocAndCopy` increments output size before
realloc, and its void failure is not propagated (XB:1543–1547). If libdovi returns
replacement data of different length, the dual loop assigns that length to
`size` and later advances original EL pointer by it (XB:896–920). Those are
separate converter validation/transaction obligations; no malformed vendor code
was executed. Exclude allocation failure and length-changing rewrites from a
sufficient happy-path premise, rather than treating true as validation.

Do not turn XP:620–625's generic `CanStartDecode` early return into a demonstrated
normal HEVC loss path: XB initializes start-decode true (:381), XP's HEVC open
and reset paths do not clear it (XP:335–363, :784–798), and dual conversion does
not change it. A hypothetical false would return before pop, but normal selected
HEVC reachability is not established. Also, XB's deferred “end sequence” test
uses `AVC_NAL_END_SEQUENCE` (value 10, XB:28–40, :864,:924), not proof of HEVC EOS
handling or device drain.

XP:347–355 converts Profile 4/7 to 8.1 only on `AML_S5`, not selected G12B.
XA:2324–2375 gates DV on device/user/HDR/sink predicates; Profile 4/7 plus detected
FEL selects `STREAM_TYPE_STREAM`. XB:2131–2169 latches FEL classification from
parsed RPU and can stop retesting. Profile label alone does not prove FEL mode,
contribution, or correct recovery after content/policy changes. Preserve TV-led
LL-disable branch (XA:2343–2349), not profile-8 substitution.

## C3 — accepted bytes, return values and progress

For this table, **accepted bytes** means the positive counts Kodi believes it
received from `codec_write`, not attested kernel consumption. Assume library
obeys `0 <= count <= requested` or negative with meaningful errno; L1 must prove
that assumption. Successful `codec_get_vbuf_state` with initialized valid fields
is also a premise because XA:3159–3177 ignores its return.

| Path | Exact source behavior | Caller-visible contract |
| --- | --- | --- |
| Not opened/null input/no space/projected fill >=95% | XA:2774–2811 returns false before this invocation's payload writes | Same message retried; no new payload bytes here, though status/sysfs work already occurred |
| Extradata growth failure | XA:2814–2831 returns false | Not a general guarantee of rollback for every prior decoder operation |
| PTS check-in fails | XA:757–762 returns helper failure; XA:2894–2921 breaks then returns true | No payload write in that helper call; message still consumed/pair popped |
| Positive partial writes then EAGAIN | XA:780–795 advances packet pointer/size by accumulated positive count, leaves valid, returns `PLAYER_SUCCESS` | Outer loop retries suffix; success means retryable progress, not finished |
| Positive partial writes then non-EAGAIN error | XA:781–787 returns failure before persisting local progress | Outer function returns true without reset; missing suffix not retried by caller; next AddData replaces packet data/size |
| Helper succeeds on calls 1–99 and clears valid | XA:2887–2921 exits loop, returns true | All requested bytes counted, subject to library contract |
| 100 successful helper returns, including completion on call 100 | XA:2898–2906 increments loop to100, resets and returns false without checking valid again | Full original message retries after reset; false does not mean no bytes were previously counted |
| Repeated EAGAIN without completion | Same outer limit | Reset/false after 100 successful helper returns; not a whole-chain cancellation proof |
| `codec_write` returns zero for positive size repeatedly | XA:797–815 advances neither pointer nor size; inner loop never returns | Outer100 limit does not bound this; same problem in header loop XA:717–737 |

`newflag` starts at one (XA:655–664); its clearing assignment is commented out
(:769). Each helper retry therefore redoes nonzero ES PTS check-in. For six
payload bytes, scripted results `2, EAGAIN; 4` yield six counted bytes but two
PTS check-in calls. Actual duplicate-PTS effect is L1, not proven harmless or
corrupt. PTS zero and invalid use the sentinel path; initial DTS can fill avpts
(XA:2855–2881). These are Kodi numeric choices, not proof of exact library units.

For `2, EIO`, helper reports failure, retains its pre-call data/size bookkeeping,
and outer AddData returns true with only two of six bytes counted. This violates
any interpretation of true as “complete pair submitted”; it need not violate the
broader base-interface allowance for useless resubmission. Metadata may still be
committed by XP. Merely changing outer true to false would be unsafe: replay after
partial acceptance without a proven reset can duplicate bytes/PTS.

Header feed is a separate transaction: XA:994–1017, :1825–1842 invokes HEVC header
write through `write_av_packet`; OpenDecoder and Reset ignore prefeed return
(XA:2523,:2757). `write_header` locally tracks positive progress, bounds EAGAIN
retries at >100, but not zero progress. Failure can leave header state for later
calls; repeating from offset zero after partial failure is not proven safe.
`RW_WAIT_TIME` is `5 * 1000` microseconds (XA:326), despite its “20ms” comment.
Do not convert loop counts into a hard wall-clock deadline: library calls may
block and inner zero-progress loops are unbounded.

OpenDecoder error also needs explicit recovery: XP:660–667 logs failure then sets
its wrapper `m_opened=true`; XA returns false on failed init (:2499–2504) and
retains its own closed state. Later retries need not reattempt wrapper open.
This is a source-level failure state, not proof the selected library fails init.

## C4 — seek, reset, EOS and close are distinct

| Event | Local closure | Unresolved obligation |
| --- | --- | --- |
| Seek/flush | P:3314–3342 calls FlushBuffers; P:4829–4908 coordinates stream timing/video flush; V:899–906 sends priority1 flush; V:475–504 resets codec, releases picture, clears replay and queued messages | Whole-generation ordering across decoder, parser, metadata and display; stale asynchronous work |
| General reset | V:459–474 resets codec/replay state but does not flush ordinary message queue | Not interchangeable with seek flush |
| XP reset | XP:768–799 invokes XA reset, frees every saved pair, resets metadata sequencing; no HEVC ResetStartDecode | Converter FEL/RPU policy/history remains; module parser reset is a separate [contract](parser-framing-history-contract.md) |
| XA internal100 reset | XA:2901–2906 calls its own Reset, not XP Reset | XP pair queue/metadata/converter are not cleared; incoming packet retries against retained front; other accepted stream bytes may have been discarded |
| XA reset | XA:2721–2772 pauses/resets library, releases/reinitializes packet, prefeeds headers, resets PTS/readiness and restores poll device | Return/error ignored; no proven paired/display quiescence; `m_drain` is not cleared here |
| Input EOF | P:1929–1955 queues VIDEO_DRAIN then waits on HasData; V:280–283 HasData sees ordinary queue byte count only | Unmatched XP packets and in-flight hardware are invisible to this test |
| Video drain | V:535–543 sets DRAIN and loops until ProcessDecoderOutput false; V:666–730 returns false on BUFFER, ERROR or EOF, among other branches | Drain completion is not solely successful EOS; no unmatched-pair disposition |
| XA drain | XAH:79 only sets bool. XA:3229–3267 queries output VFQ; ioctl error becomes zero; ready+zero yields VC_EOF after picture branch fails | Zero output queue/error fallback is not input consumed, both decoders done, or final hardware read retired |
| Low-input drain | XA:2781–2785 readiness requires projected level >90% in stream mode (>5% frame); XA:3264–3276 EOF requires ready | A non-ready drain can return BUFFER or later FLUSHED, not necessarily EOF; no universal termination proof |
| Close | V:245–266 optionally drains, waits, aborts/joins worker and destroys codec; XP:466–486 frees pair queue; XA:2658–2670 closes library and releases packet storage | Timeout-bounded display-status polling and local frees do not establish remote ownership retirement |

`VC_FLUSHED` calls XP Reset but Amlogic convergence backlog is empty (C1).
`VC_ERROR` branch only returns false despite its reset-oriented comment
(V:710–715). Neither is a demonstrated lossless recovery protocol. `SetCodecControl`
clears/sets drain according to each flags argument (XP:858); normal packet control
can clear it, but XA Reset alone does not.

## Resolving obligations and smallest future correction

These are specifications for future work, **not patches or runtime approval**.

| ID | Required closure | Smallest complete direction |
| --- | --- | --- |
| L1 | Exact authorized library/header identity and call-to-syscall mapping | Use static-inspection scope above; keep candidate node/ioctl unknown until sourced |
| L2 | Validated pair membership/AU order and bounded pending ownership | Carry generation, selected track pair and AU identity; compare both members before conversion, bound skew/bytes, explicitly cancel/report unmatched tail, duplicate and missing-layer events. PTS equality alone is insufficient for missing/equal/reordered timestamps |
| L3 | Transactional conversion and accepted-byte semantics | Distinguish prewrite retry, complete submit and partial/fatal failure internally; retain exact suffix/PTS state; propagate converter/header/status failures; no blind whole-packet retry after partial write |
| L4 | Proven reset/drain/error generation boundary | Check reset/init results, reinitialize converter policy when needed, cancel both layers and metadata coherently, wait for actual owners or report failure. Fix100 boundary and zero-progress handling with bounded progress semantics |

L2–L4 require L1 where library effects matter; source-level counterexamples do
not require that join. Before implementation, synthetic tests must cover loss,
duplicate, interleaving, failed conversion/allocation, partial+EAGAIN, partial+
fatal, PTS error, zero progress, completion exactly at retry limit, seek and
unmatched EOS. Hardware validation remains a separate gate. Decode/surface
retirement belongs with `c54.13`; physical latch/display drain with `c54.14/.15`;
installed identity with `c54.17`; parent `c54.5` must preserve L1–L4 as blockers.

## Focused checks and limits

O `check_evidence.py` rechecks reused/new digests and new tree blobs, exact source
anchors, and small synthetic FIFO/write/progress witnesses. The witnesses operate
on authored labels and integers only: no vendor function, media bitstream or
library is executed. They check stated reasoning, **not conformance of a compiled
Kodi/libamcodec build**. Hashing has known-empty/different-input self-checks.
O `verification.md` records fresh offline suite, document-link/diff checks and
independent review disposition. No public analysis tool or new test dependency
was added; existing test workflow remains unchanged.

Acceptance is bounded research closure: concrete L1 acquisition blocker plus
source-backed ordering/error/drain contracts and focused checks. Exact installed
library ABI, valid-input premises, runtime safety, lossless recovery, firmware,
FEL contribution, precision, physical retirement and playback remain **unverified**.
The integration verdict remains NO-GO for port planning.
