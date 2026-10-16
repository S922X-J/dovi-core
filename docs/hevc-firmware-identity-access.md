# Selected HEVC firmware identity and lawful access

Bead: `dovi-ko-reverse-eng-c54.12`. Checked: 2026-10-16 UTC.

## Result and scope

**Source selection and host-side loading contract resolved; payload identity,
supplier rights and installed security state remain bounded blockers F1–F3.**
The selected repository pack now has a matching change record declaring
`0.4.222-ga808511`. That declaration is not a parsed package version, HEVC member
version, acquired SHA-256 or installed-byte attestation. No payload was acquired.

This report refines [decode/provider resolution](mainline-decode-provider-resolution.md).
Recovery used only `bd show dovi-ko-reverse-eng-c54.11`, `bd show
dovi-ko-reverse-eng-c54.12` and referenced artifacts, then related public text.
No other Bead or transcript recovery. Related text retrieval and local authored
report commit are authorized; binary acquisition requires separate approval.
No implementation, build/install, vendor execution, load, device access, mount,
security override, deployment or push. Pictures and VDIN remain deferred.

Changes reach this report and pointers in README, firmware sources, source intake
and the predecessor report. No product code, callers, tests, fixtures, config,
exports, dependencies or public interfaces change. No new firmware parser is
needed before acquisition is approved. Source observations are not a proposal to
copy vendor security controls or an assertion of mainline compatibility.

## Frozen coordinates and primary evidence

Unchanged Linux `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`; CE rc1
`75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af`; M media_modules-aml
`c15aebb1ac93028d0aceadf8f35dda2204d33424`; C common_drivers
`4dbe1c27ae176fde4c1cbef7506618fd7f62b976`; X xbmc
`4665ec22a4095ede758672c5d199802ce7efe916`. Target remains S922X-J, Profile 7
FEL, 3840×2160 at 24000/1001 fps, standard TV-led output. Reference kernel
5.15.196 and module SHA-256
`f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`
remain reported identities, not loaded-byte attestation.

Private evidence root **O**: `artifacts/dovi-ko-reverse-eng-c54.12/oracle/`.
`reused-sources.json` binds aliases below to exact retained files, original
provenance and freshly checked SHA-256/size. `acquisitions.json` records six new
text/API responses with URL/final URL, UTC interval, command, status, size and
SHA-256. The `*.fetch.txt` digests cover the web-fetch metadata envelope plus
body; `LF-*.body` are base64-decoded Gitiles text, not firmware. No archive member
was acquired (`container_member: null`). Git metadata is server correspondence,
not independent signature authentication.

| Alias | Pinned source path |
| --- | --- |
| R3 / R5 | CE `projects/Amlogic-ce/packages/linux-drivers/amlogic/media_modules-aml/package.mk` / `projects/Amlogic-ce/devices/Amlogic-no/linux/linux.aarch64.conf` |
| TL / TS | CE `projects/Amlogic-ce/packages/linux-drivers/amlogic/opentee_linuxdriver/scripts/tee-loader.sh` / sibling `system.d/opentee_linuxdriver.service` |
| MS | CE `projects/Amlogic-ce/packages/linux-drivers/amlogic/media_modules-aml/system.d/media_modules-aml.service` |
| FD / FP / FT / FH / FC | M `drivers/common/firmware/{firmware_drv.c,firmware_priv.h,firmware_type.c,firmware_type.h,firmware_cfg.h}` respectively |
| H | M `drivers/frame_provider/decoder/h265/vh265.c` |
| AV / VD / VH / IN / FW | M `drivers/frame_provider/decoder/utils/{amvdec.c,vdec.c,vdec.h,vdec_input.c,firmware.h}` respectively |
| CPU | M `drivers/common/chips/decoder_cpu_ver_info.h` |
| TC / TH | C `drivers/tee/tee.c` / `include/linux/amlogic/tee.h` |
| MT / CT / CET | Complete retained M / C / CE recursive Git trees |

H and trees remain under `artifacts/dovi-ko-reverse-eng-c54.1/oracle/`, R3/R5
under `artifacts/dovi-ko-reverse-eng-ujf/oracle/`, other aliases under
`artifacts/dovi-ko-reverse-eng-c54.3/oracle/`. The manifest is the exact filename
map; no neighboring artifact or historical source is silently substituted.

## Pack, release record and member selection

### Candidate path and release declaration

R3:44–54 installs `firmware/NO_TEE/video_ucode.bin` if present, otherwise
`firmware/video_ucode.bin`, into installed `video/NO_TEE/`. Complete MT lacks the
first path and names the second as **1690368 bytes**, Git blob
**`ab0f5b82062b716c2193e25ab1e951cd30a91081`**. Its
`firmware/T962D4/video_ucode.bin` alias has the same blob; the directory name is
not a G12B compatibility or license grant.

The pinned-path history API's newest returned change is
[`1ca2f6e80649f547acacc199b53c51318457f428`](https://api.github.com/repos/CoreELEC/media_modules-aml/commits/1ca2f6e80649f547acacc199b53c51318457f428).
Its file record gives exactly that blob for `firmware/video_ucode.bin`.
The message declares `ucode: 0.4.222-ga808511`, describes an H.265 bus-hang/watchdog
wait fix, and says `Verify: S905X5`. Author date is 2025-10-15; committer date is
2025-11-27. The API reports an unsigned commit. This is a useful release/change
coordinate, **not** evidence that the G12B HEVC/MMU/swap entry changed, that its
header contains version 0.4.222, or that S922X-J was validated. The separate
repository releases API returned `[]`; this bounds that API query, not every
supplier release channel. Five history entries were inspected, not all history.

TL:181–190 conditionally selects the local symlink for serial-derived IDs below
SC2 (`0x32`); CPU:53 declares G12B `0x29`. TL also writes the vendor TEE disable
parameter. TS:1–14 and MS:1–11 order this before media/Kodi startup. The serial
encoding, service enablement/success, parameter write and actual symlink have
not been observed. **This vendor override is evidence only; it must not become a
mainline access/provisioning procedure.** Dummy RPMB, Android helper/mount and
other override branches remain excluded.

### Cache selection is not filename selection

FC:20–33 activates the package; FD:519–565 requests `video/video_ucode.bin`.
FP:58–117 describes a 256-byte package union, 256-byte entry union and 512-byte
firmware-header union followed by payload. Native integer fields/direct casts
are not an endian-independent serialized ABI. A future inspector must establish
integer width, endianness, offsets and bounds independently; do not execute or
transplant the vendor parser.

| Selection step | Observed rule / consequence |
| --- | --- |
| Package version | FD:697–737 compares against loader `v0.4`: higher major rejects; higher minor warns. `package_head` is assigned before the check. The HEVC policy getter returns only `version & 0xff`, plus separate `submit_count` (FD:307–321) |
| Format | FT:50–53 maps `hevc`, `hevc_mmu`, `hevc_mmu_swap` to mask bits 25/26/27. Default mask is all ones; DT `ucode_format` can replace it (FT:77; FD:117–135). These names differ from run-time `h265_mmu` |
| CPU and order | FD:582–645 rejects CPU newer than current, keeps an existing standalone `VIDEO_FW_FILE`, otherwise prefers the higher eligible CPU for the same format; equal-CPU later entries replace earlier ones. Not newest member-version selection. Unknown CPU names map to zero (FT:146–158), not a demonstrated compatibility check |
| Duplicate payload | FD:648–695 matches a duplicate's checksum against nonduplicate package content, copies that content, preserves the duplicate header and updates data size. Resolved payload identity can differ from the header's direct storage location |
| Cache lifetime | FD:979–1008: local TRY reuses any nonempty cache; FORCE cleans before reload. TEE reload returns success without local loading. File replacement alone does not attest active cache bytes |
| Integrity | FD:572–580,796–801,899–908 checks nonduplicate old-PACK payload CRC32 only while global `new_package` is false. NEWP sets that flag; no reset assignment found in FD. Standalone CODE has its own CRC path (FD:845–850). Skipping a 256-byte prefix (FD:249–264) is not signature authentication |

The disk parser copies entry length into a fixed 64-KiB allocation without a
nearby package-size/allocation bound (FD:740–801). Cache getters copy `data_size`
without destination capacity; the name wrapper checks size after the copy
(FD:138–218,277–291). These are source trust-boundary concerns, not a reproduced
exploit or evidence that the unacquired pack is malformed. A bounded inspector
must reject invalid lengths, overflow, unterminated strings and ambiguous
entries/duplicates before any extraction.

## HEVC selection and host loading ABI

### Initialization fetch and run-time load are different operations

H:16344–16365 derives MMU from force, CPU and double-write bit `0x10`, with an
additional S1A exclusion. H:207–211,13328–13344 uses this exact swap rule:

- If low package-version byte is nonzero and ≤3 **and** submit count <44,
  enable swap only for CPU ≤GXM and non-4K.
- Otherwise follow `enable_swap` (source default 1).

The condition is not a lexicographic version comparison. G12B lies after GXM;
that older-package branch disables swap for it. The change-message declaration
`0.4.222` would select the second branch **if** it matches the parsed header;
that equality remains unverified.

| Initialization condition | Cache getter / result (H:13346–13374) |
| --- | --- |
| MMU + swap | Request `VIDEO_DEC_HEVC_MMU_SWAP`; negative result fetches `VIDEO_DEC_HEVC_MMU` and clears swap flags. Positive swap result marks local swap |
| MMU, no swap | Request `VIDEO_DEC_HEVC_MMU` |
| No MMU | Request `VIDEO_DEC_HEVC`; positive result marks local swap |
| TEE | FD:148–149 returns zero without copying host payload; initialization accepts zero. It is not an empty local firmware selection |
| Final negative result | Abort initialization; no compatible-byte fallback is proved beyond the second getter |

For scheduled instances, H:13415–13423 retains `hevc->fw`; H:15379–15423 loads
it on run. MMU/swap first uses `hevc_mmu_swap`; failure retries `h265_mmu` with
**the same `hevc->fw->data` pointer** and clears `enable_ucode_swap`, not explicitly
`is_swap`. AV:281–306 prefers non-NULL supplied bytes over name lookup, copies
64 KiB into `vdec->mc`, and sets `mc_loaded` before hardware loading. An immediate
fallback can reuse that cache even after the first hardware error. Thus run-time
local name fallback does **not** fetch alternate MMU bytes; initialization's
second getter does. Final negative load disables HEVC and schedules force-exit.
A loaded instance skips loading; TEE swap state restores its register separately.

The non-scheduled path loads during initialization with `amhevc_loadmc_ex`
(H:13424–13451); it also supplies the same `fw->data` to its name fallback.
Neither path establishes installed firmware identity merely by logging a name.

### TEE selector ABI, not a payload upload

AV:999–1014 dispatches through `fw_tee_enabled()`. FD:50–55,101–114 requires
compiled TEE support, enabled `dos_tee_enabled`, non-S1A CPU and `tee_enabled()`.
TC:635–650 checks `disable_flag` then secure-monitor UID. There is no unconditional
G12B-false branch. Keep source startup policy separate from this predicate.

| Run-time HEVC name | Firmware index | Core selector | Swap |
| --- | ---: | ---: | --- |
| `h265_mmu` | 17 | **0**, compatibility initializer retained | false |
| `hevc_mmu_swap` | `0x32363553` (`TAG('2','6','5','S')`) | 2, HEVC | true |
| NULL/unmatched HEVC name | 16 | 2, HEVC | true |

FH:25–76,93–97 and AV:510–518,594–611 establish this table. Firmware format
24 (`HEVC_G12A`) exists but this inspected initialization does not request it.
Front/back selectors are separate branches, not a substitute for the selected
paired stream path. TC:35–49,609–632 sends index/core/swap via fast SMC32
trusted-OS function 15 and returns `res.a0`; no host payload buffer is uploaded.
Secure-world mapping, authenticated bytes, provisioned services and error
semantics remain supplier evidence. Do not change core 0 to 2 based on the name.

### Memory, compiler and protocol dependencies

AV:52,852–919 copies/maps 64 KiB through DMA32 staging, programs instruction-memory
DMA and waits up to one second. G12B takes count `0x1000`; the normal control
value is `0x8000 | (0x7 << 16)`, subject to the separate combined-core predicate.
This is register-level host behavior, not a firmware instruction-set or successful
load proof. H:90,116,13376–13395 compiles swap support and copies 16 KiB from
payload offset `0x3000` into coherent storage when local swap is selected.
The source does not validate that slice against `fw->len` there.

FP's disk `struct firmware_s` differs from FW:85–89's decoder wrapper containing
`name[32]`, length and pointer; VD:8453–8464 appends payload after that wrapper.
Pointer width/alignment affects the wrapper, not a license to reinterpret disk
headers. H:890–984,12128–12142 consumes RPM words with different copying/order in
normal versus `efficiency_mode`. H:13083–13135 also encodes DVBAL/DVENL roles,
bypass, parser and start flags in registers under
`CONFIG_AMLOGIC_MEDIA_ENHANCEMENT_DOLBYVISION`. Loading microcode alone does not
supply that protocol, paired scheduling or metadata/surface correctness.

R5:6764,6912 declares Dolby support and TEE enabled; R3:20–38 requests H.265
modules. These are recipe/config seeds, not effective preprocessed code or
installed `.config`. H source defines `SWAP_HEVC_UCODE` and multi-instance support;
`enable_swap`, MMU force, double-write, bypass and efficiency values still need
actual configuration/parameter evidence. The fetched M root Makefile is not a
replacement for R3's direct kernel build path. Compiler/generated identity stays
with `c54.17`; only firmware-specific dependency fields are required here.

**Local firmware does not imply nonsecure memory or no secure service calls.**
IN:546–574 selects TVP versus coherent stream-context allocation independently.
VD:4910–4972 calls device-security configuration for parser/decoder cores even
along nonsecure stream paths; those call sites do not check return values.
FW:25–79 supplies failing weak stubs without TEE support. DMC HEVC device ID 4
is distinct from firmware-load core selector 2 (TH:26–38). No successful policy
transition, authorized secure allocation or effective nonsecure access is proved.

## Lawful availability, loading and redistribution

| Question | Evidence and disposition |
| --- | --- |
| Availability for inspection | Public pinned tree and change metadata identify a retrievable candidate. No bytes acquired, no supplier authorization to inspect this exact pack established. **F1** requires explicit binary approval and lawful basis |
| Loading/use on S922X-J | Neither source recipe, directory name nor a successful hypothetical loader call supplies applicable terms or provisioned access. Local and TEE routes require separate supplier confirmation; no disable/dummy-RPMB/bypass remedy. **F2/F3** |
| Redistribution | R3's `PKG_LICENSE="GPL"` and GPL driver headers do not establish a firmware grant. No selected-pack/member redistribution permission found. **F2**; keep vendor bytes out of Git |

Bounded search covered exact pin, CoreELEC/video_ucode licensing, and Amlogic
firmware terms; search artifacts retain queries/results. Exact-pin search returned
no results and reported one engine failure, so it proves no absence. Complete MT
contains no root or firmware-directory license/README file; an unrelated USB
subtree license is not a firmware grant. No supplier was contacted.

A real but narrower grant exists in
[linux-firmware's Amlogic video license](https://kernel.googlesource.com/pub/scm/linux/kernel/git/firmware/linux-firmware/+/0aea9cdf37180535a88e956d7d3532cba08f6610/LICENSE.amlogic_vdec?format=TEXT):
use and redistribution with Amlogic chipsets, excluding forms requiring the
firmware itself to be GPL/LGPL-covered, and without warranty. Its
[WHENCE](https://kernel.googlesource.com/pub/scm/linux/kernel/git/firmware/linux-firmware/+/0aea9cdf37180535a88e956d7d3532cba08f6610/WHENCE?format=TEXT):5798–5816
associates that license with named `meson/vdec/` files, including
`g12a_hevc_mmu.bin`. **It does not name this CoreELEC pack or prove any member is
identical or covered.** No substitute binary was fetched; neither similar names
nor this license text closes the selected payload's rights or paired-HEVC ABI.

## Bounded blockers and unapproved next evidence

These are research dispositions, not new acquisition/runtime authority. F1–F3
remain explicit inputs to `c54.5` reconciliation; `c54.13` owns paired decode and
precision/lifetime, `c54.17` general build/reference identity. Closing this
source-research Bead does not close the firmware deployment gate.

| ID | Needed evidence / responsible source | Stop condition |
| --- | --- | --- |
| **F1 exact pack/member** | Approved static acquisition of the single candidate below; independently bounded inventory with offsets, headers, duplicate resolution, payload SHA-256 and swap-slice SHA-256 for HEVC/MMU/swap. Supplier ties `0.4.222-ga808511` to those bytes and G12B release/ABI | No approval/lawful basis, different blob/size, malformed/ambiguous layout, encrypted/protected member or unsupported format: stop, no fallback download or bypass |
| **F2 rights/provisioning** | Amlogic/authorized distributor confirms exact pack digest/members, S922X-J use, inspection/extraction, local versus TEE provisioning, secure-service/stream-memory requirements, redistribution limits and required notices | No applicable grant or unclear restriction: retain blocker; do not infer rights from GPL, ownership of hardware or public hosting |
| **F3 installed branch/security ABI** | Existing authorized build/install records first: pack/symlink/cache identity, CPU ID, effective DT mask/config/parameters, service results, local/TEE branch and supplier-defined core/security semantics | Logs/version strings alone do not attest loaded bytes; no device collection or security changes under current authority |

### Exact static-acquisition proposal — NOT APPROVED, NOT EXECUTED

- **Object:** repository `CoreELEC/media_modules-aml`, revision
  `c15aebb1ac93028d0aceadf8f35dda2204d33424`, member
  `firmware/video_ucode.bin`. Proposed URL (not requested):
  `https://raw.githubusercontent.com/CoreELEC/media_modules-aml/c15aebb1ac93028d0aceadf8f35dda2204d33424/firmware/video_ucode.bin`.
  HTTPS only; no redirects or host/path substitution. Expected Git blob `ab0f5b82062b716c2193e25ab1e951cd30a91081`, expected length
  1690368 bytes, transfer cap 2 MiB. No archive, other SoC pack, mirror or
  `firmware/checkmsg` helper. Candidate URL construction is not a performed
  payload request or a verified download result.
- **Destination/effects:** new ignored
  `artifacts/dovi-ko-reverse-eng-c54.12/approved-static/video_ucode.bin`, plus
  acquisition metadata and bounded inspection reports in that directory. Refuse
  overwrite; record approved final host/path, retrieval UTC, tools, received
  SHA-256 and Git-blob hash. Approval must bind that URL, no-redirect policy and
  inspection scope before retrieval. No install, load, write to device or vendor execution.
- **Inspection:** static data reads only. Validate layout/lengths/strings before
  inventory, record package magic/version/submit-count and entry CPU/format/name/
  version/checksum. Resolve duplicate bodies and preserve both header provenance
  and selected byte ranges. Hash whole pack and each selected payload/swap range;
  record CRC result separately from authenticity. Preserve unknown fields.
  Inspect in place where possible; extraction only if supplier terms and approval
  explicitly cover named output ranges. Do not run vendor `checkmsg` or parser.
- **Closeout/rollback:** retain private evidence; commit authored findings only.
  Acquisition cannot be undone as a network disclosure, but no runtime state is
  changed. Any later removal of ignored bytes needs separately scoped cleanup;
  no automatic deletion. Hash mismatch, access controls, terms conflict or scope
  drift stops the action for human decision. Approval authorizes inspection,
  **not** loading, redistribution or compatibility.

Device evidence is not bundled into that proposal. A later request must name the
actual device, read-only commands/fields, consent/privacy handling, effect bounds
and stop conditions; no such request is approved or executed here.

## Verification and remaining limits

O `evidence-checks.json` records new response integrity, decoded text correspondence,
reused hashes, source/tree joins and candidate/change-blob equality. O
`verification.md` records commands, report/citation/link checks, review disposition
and offline test results. Source bounds and hashes do not prove claim semantics;
key branches above were read directly and cross-checked with a read-only peer.

No firmware bytes/version/submit-count were parsed, no supplier grant obtained,
and no installed branch, compiled layout, secure-world mapping or hardware
behavior verified. Existing host tests do not exercise HEVC or firmware. Nix/uv
build/install and hardware gates remain unrun under source-only authority.
**Research acceptance only; mainline integration remains NO-GO.**
