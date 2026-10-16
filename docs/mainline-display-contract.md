# Dolby programming, display and HDMI contract

Bead: `dovi-ko-reverse-eng-jd2.5`. Checked: 2026-10-16 UTC.

## Current provider evidence — 2026-10-16

[Display/provider resolution](mainline-display-provider-resolution.md), `c54.4`,
now binds byte-checked rc1 G12 programming, board/resource candidates, RDMA and
hdmitx20 to concrete pinned-target DRM/power/HDMI providers. It supersedes this
report's unavailable-source and historical per-file retrieval status, not its
physical latch/retire/drain or precision limits. Target compressed 10-bit VD1 is
real; paired Dolby settings/composition and verified TV-led transport are not
provided by that fact. `c54.14`–`c54.16` own bounded resolving work. Source-only
research remains distinct from implementation, build and device approval.

## Historical result and selected case

**Source-backed responsibility/gap report, not a target compatibility pass.**
Retained nightly sources connect control settings to composer/DM/LUT writes,
G12 routing, graphics, output programming and HDMI callbacks. Exact target
providers and installed rc1 correspondence remain unavailable. Missing retained
source is not evidence that mainline lacks a capability.

The [approved baseline](mainline-target-baseline.md) selects Linux v7.2.11,
commit `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`, unchanged ARM64 defconfig
and `meson-g12b-ugoos-am6.dts`. Case: same S922X-J, Profile 7 FEL,
3840×2160 at 24000/1001 fps, standard TV-led Dolby Vision HDMI output.
Supported matching vendor-stack correctness is a premise, not measured
compatibility or FEL contribution. Stream bytes/hash, sink identity/EDID and
actual transport precision/colorimetry remain unresolved.

Selected reference is user-reported Piers rc1 build
`75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af`, kernel 5.15.196. Its reported
on-disk module hash `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`
matches the retained patched module; loaded bytes remain unattested. C below
belongs to acquired nightly `cce45f9617843a3b5a1a6bcc748ed1b81ed9a614`,
not verified rc1 sources. Historical K/4.9 evidence is kept separate.

Recovery used only `bd show` for `jd2.4`, `jd2.5` and referenced artifacts;
no prior transcript or additional Bead history. No acquisition, vendor execution,
device access, register pokes, build/install, kernel patch or push. Pictures and
VDIN remain deferred. Only this authored report changes; decode report, code,
callers, tests, fixtures, config and shared pointers stay unchanged.

## Evidence keys and source identity

- **C**: common_drivers `8a89a9aae1cb7c7993cc20b943491af435b31801`, root
  `artifacts/dovi-ko-reverse-eng-c4t/oracle/sources/common_drivers/`.
- **A**: C `drivers/media/enhancement/amdolby_vision/amdv.c`.
- **H**: C `drivers/media/enhancement/amdolby_vision/amdv.h`.
- **W**: C `drivers/media/enhancement/amdolby_vision/amdv_hw.c`.
- **V**: C `drivers/media/video_sink/video.c`.
- **K**: linux-amlogic `0241805fd0dc6ef5d0ab17d5dcd58e1eb75a0d13`, file
  `artifacts/dovi-ko-reverse-eng-09s/oracle/sources/linux-amlogic/drivers/amlogic/media/enhancement/amdolby_vision/amdolby_vision.c`.

| Key | Verified SHA-256 |
| --- | --- |
| A | `9b31935c5152fdda6c9263a505ee919b3a5b18b6ad547830a3719627c4306ffe` |
| H | `db036012e394c66be4ce1c0c17684fe6b3e697b2f665ce501db7d04ead248167` |
| W | `f9fdc818c3f2a4f22a1cc1f7b14833a86b80c9f6dc1e4f149b002eeaea00857f` |
| V | `026310e5c851e7c0212a7bcf4e818193fbfff7c7938278642cdd201042c594ff` |
| K | `1fa41eb5859e19a9148b5cf43d3d14acbb68dc259cc20a9a52654999b957de57` |

A/H/W/V sizes and hashes match retained member provenance; bytes equal their
regular members in `artifacts/8wj/sources/common_drivers-8a89a9aae1cb7c7993cc20b943491af435b31801.tar.gz`,
archive SHA-256 `6bd236f539c53d54a83b126d418780f9cb19732ed08645fb08b05a0bf21ffb28`.
K source size and Git blob `781d0cc28688fab87a24841ff406d8c6e17031d2` match
retained fetch provenance. Original URLs/times remain in
[8wj](8wj-acquisition.md), [09s](09s-ng-source-map.md) and their private manifests.
Fresh records: `artifacts/dovi-ko-reverse-eng-jd2.5/oracle/verified-inputs.json`.
No new module disassembly or runtime analysis is claimed.

### Responsibility-map coordinate continuity

[Map](mainline-adaptation-map.md) S1 is H:449–577 (settings); S2 is
A:11090–11248 (control/reset/results); S5 is W:1756–1860 (core1a writes).
The extensions below trace their consumers and platform boundary. S6 remains
**historical** K:11877–12052: legacy registration selects `control_path` or
`tv_control_path`, checks probe/chip state and reads an efuse-labelled bit.
S7 remains **historical** K:3430–3564 and K:9240–9354: legacy core1/2/3 wiring,
control success flags and failure dimensions. These are not the acquired module's
multi ABI, rc1 implementation or target providers. No security/provisioning bypass
is proposed; source labels do not establish rights or exact efuse semantics.

## Settings-to-output responsibility chain

All observations are static and conditional on configuration/runtime branches.
**For every D01–D09 row, exact selected-target provider/file/symbol and compatible
semantics are unavailable; rc1 correspondence is also unavailable.** Proposed
obligations are not implemented interfaces. Generic DRM/KMS properties, a VSYNC
API or HDMI HDR support cannot fill these cells.

| ID / edge | Retained fact | Owner and unresolved adaptation/proof |
| --- | --- | --- |
| D01 frame/policy → settings | H:449–577 carries geometry, EL flags, precision/range/chroma, metadata, sink table, output format, core tables and output metadata. A:11090–11248 calls `multi_control_path`, can reset with invalid settings, applies source metadata override, accepts nonnegative flags and handles failure | Mixed module/platform contract. Preserve DB-FRAME/DB-SURFACE identity and callback layout/lifetime; failed generation must not publish unrelated settings |
| D02 settings → core1 composer/DM/LUT | W:3446–3715 selects multi settings, core enables, geometry and `dv_core1a_set`; W:1543–1860 derives composer/EL controls, writes DM/composer words and LUT port | Hardware-specific. Preserve G12 routing, counts, order, endian and reset/update conditions; DB-READY before use, DB-LATCH binds matching pair and settings |
| D03 graphics → core2 | W:3716–3746 passes 24 DM words and 1280 LUT words to `dv_core2a_set`; W:2713–2944 handles OSD geometry, power/reset, change detection, LUT and enable | Hardware plus platform graphics ownership. Preserve graphics format/size, blend priority and LUT state; core2 is not a second FEL decoder |
| D04 settings/output geometry → core3 | W:3750–3801 uses output vinfo and metadata size; W:3195–3320 programs mode, DM, metadata and enable | Hardware-specific. Bind output mode, mute, geometry, packing and metadata to same settings generation; register names do not prove pixel arithmetic |
| D05 routing/reset/power → live display path | W:370–440 has G12 reset branches; W:6000–6029 routes core1 and turns conflicting HDR processing off; W:6290–6375 bypasses paths, disables core3, gates clocks and powers memories down | Shared platform resource ownership plus hardware sequence. Need exact MMIO, reset, clock/power providers and arbitration with VPP/HDR/graphics; no independent register writer |
| D06 display transition → register submission/latch | V:2993–3032 handles metadata success/bypass/failure and associated EL; A:13730–13844 applies settings, copies current state, enables and sends HDMI; A:1088–1118 selects VSYNC writer by VPP ID | Platform scheduling and hardware latch. Prove DB-LATCH, not merely CPU call order; IRQ/RDMA implementation and completion semantics unresolved |
| D07 sink capability/policy → output choice | A:4333–4522 checks geometry, policy, conflicting HDR, capability and chooses tunnel/HDR/SDR branches | Platform policy. Selected standard TV-led case requires actual sink support and non-LL path; fallback is not selected-case success |
| D08 output state → HDMI transport | A:7209–7407 prepares metadata and invokes `fresh_tx_vsif_pkt` or compile-time `send_emp`; W:3237–3316 also programs core3 metadata when scrambling enabled | Platform HDMI transmitter plus hardware output. Need concrete callback provider, packet cadence, AVI/colorimetry/range/deep-color programming and mode-transition synchronization |
| D09 disable/change → drain and retire | W:6290–6375 disables route/core/clocks/memory; W:6444–6462 selects enable implementation and clears toggle on teardown; A:7301–7407 manages output packet transitions | Whole pipeline obligation. DB-DRAIN must quiesce queued writes, packets and surface readers before DB-RETIRE; local disable and cleared flags are not completion fences |

## Applicable G12 path, not whole-tree transplantation

A:18006–18028 maps `amlogic, dolby_vision_g12b` to `dolby_vision_g12`;
A:703–709 tests the G12 family identifier. This is source selection evidence,
not attestation of effective installed DT. A:14096–14104 restricts
`support_multi_core1()` to TM2/T7/S5 conditions, excluding G12. Thus multi-parser
operation does not imply two independent G12 core1 display pipelines. BL/EL
composition and multi-input/multi-core1 support are different contracts.

In the multi path W:3446–3715 selects core1 setting pointers, disables core1b
when multi-core1 is unsupported, and passes 27 DM, 173 composer and 1280 LUT words.
W:1543–1605 derives EL/half-size from input 0 and checks the G12 BL/EL path bits
for first-frame enable. Composer enable also depends on core enable/mask and
can be disabled by flags. W:1756–1860 applies bypass controls, writes changed
DM/composer words (or all on reset), writes program-done, then loads LUT when
reset/update requires it. Endian mode reverses words within each group of four.
These counts and order belong to this driver contract, not a portable table API.

W:1648–1715 resets core1a when required, powers Dolby1A/prime RAM, ungates clocks
and programs geometry. W:370–440 distinguishes G12 reset bits from other chips.
Core2 has its own previous-state comparisons, constant-LUT handling and OSD
activation (W:2713–2944). Core3 uses output geometry, not BL dimensions alone.
S5 slicing, HW5 interrupts, TM2 HDMI detunnel and T7 extra cores must not be
ported merely because they share this file. The dedicated IRQ request at
A:18166–18177 is guarded by `is_aml_hw5()`; it is not G12 IRQ evidence.

Resource helper names (`dv_mem_power_on/off`, VSYNC writers, `hdr_vd1_off`) do
not establish resource ownership or target equivalents. Required closure includes
DT resources, register mapping, power domains, parent clocks/rates, reset sharing,
boot-state handoff, suspend/resume and exclusion against other VPP writers.
Those providers and effective configuration remain unavailable here.

## Latch, frame identity and safe retirement

The [decode contract](mainline-decode-buffer-contract.md) exports report boundary
identifiers, not APIs. Join them without changing their meanings:

| Boundary | Display-side obligation |
| --- | --- |
| DB-FRAME | Carry playback generation/access-unit and BL/EL/RPU association through control generation and output scheduling |
| DB-SURFACE | Preserve both layouts, crop, precision, security domain and addresses through VPP/composer consumption |
| DB-READY | Decode writes and metadata visible before consumers read; CPU locks alone cannot prove DMA/cache ordering |
| DB-LATCH | One transition uses matching surfaces, composer/DM/LUT generation, geometry, output mode and metadata |
| DB-RETIRE | Release BL/EL only after last software reference and all hardware reads; register submission/completion alone is insufficient |
| DB-DRAIN | Seek/drop/reset/stop, errors, hotplug and mode change invalidate old generations and drain/cancel pending work safely |

**Observed CPU order:** A:13730–13844 applies core settings, copies new settings
into current settings, enables Dolby, adjusts PPS and sends HDMI packets; it also
has a core3-only update/forced packet branch. V:2993–3032 clears the toggle on
failure or bypass as appropriate. Neither routine proves that hardware has latched
those settings at the point software marks them current.

A:1088–1118 maps addresses and dispatches to VPP0/1/2 or pre-VSYNC writers. It
returns zero even after logging an invalid VPP ID. Return zero therefore cannot
be promoted to a completion/commit acknowledgment. V:5325–5380 shows a video
VSYNC handler calling `post_vsync_process`, with suspend/drop/overrun paths;
complete call closure, RDMA queue semantics, write visibility and latch deadlines
are not established. There is no measured one-frame delay or same-VSYNC guarantee.

**Required proof, not observation:** resources ready before programming; decode
ready before reads; stable tables and surfaces through latch/use; HDMI signaling
aligned with corresponding output pixels; final read completion before return;
quiescence before power-off. Define failure behavior for missed VSYNC, queue
failure, control failure, stale settings and absent HDMI callbacks. A signaled
decode fence, RDMA completion, cleared toggle or DRM atomic completion is not
interchangeable with these obligations without provider-specific evidence.

## TV-led output, precision and HDMI ownership

A:4333–4522 exposes follow-sink policy and fallback, not an observed sink choice.
The baseline selects standard TV-led output, not LL. For the retained multi path,
W:3230–3255 comments distinguish IPT tunnel mode from YCC 12-bit tunneled over
RGB 8-bit; when LL is disabled and current mode is IPT/tunnel it writes default
operating mode 5 unless overridden. **Do not infer actual internal arithmetic,
precision or wire format solely from the enum name `IPT_TUNNEL`.**

A:7209–7300 selects `EOTF_T_DOLBYVISION` for non-LL output and passes `RGB_8BIT`
for tunnel mode, otherwise `YUV422_BIT12`. LL selects a different EOTF and can
request RGB 10/12-bit or YUV422 12-bit. These are transmitter request enums, not
verified packets or decoded component precision. In particular, an RGB 8-bit
transport container is not evidence of ordinary 8-bit reconstructed pixels;
neither is a 12-bit enum evidence of preserved FEL precision.

Two related responsibilities must remain distinct:

1. **Core3 content metadata:** W:3262–3316 writes DM and bounded metadata words,
   clears unused metadata slots in the accepted-size branch and sets program-done.
   Oversize metadata logs an error rather than proving a successful update.
   A:11153–11162 can replace returned metadata with source metadata for non-LL DV.
2. **HDMI signaling:** A:7209–7407 prepares VSIF/EMP data and calls the vout
   callback, with compile-time transport alternatives and delayed transitions
   away from DV. Callback absence, call order or updated `last_dst_format` does
   not establish packet emission, physical link state or sink acceptance.

Exact rc1 compile-time choices and transmitter callback implementation are not
verified. Remaining output contract: actual EDID/VSVDB capabilities; pixel packing
and component precision; primaries/transfer/range/chroma and AVI signaling;
link clock/deep-color mode; metadata format/cadence and transition clearing;
hotplug/modeset/mute coordination; packet-to-frame association. HDR static-metadata
properties or a DV indicator cannot establish these semantics or FEL contribution.
No HDMI provider name is invented for the pinned target.

## Verdict, verification and next gate

D01–D09 connect hardware-specific programming to platform responsibilities and
DB boundaries with source coordinates or explicit gaps. **Selected-target/rc1
comparison and display feasibility remain blocked.** Same-chip hardware reuse
remains the smallest proposed route, not an evidenced ready-to-port implementation.
Module ABI/layout/CFI constraints remain in the [module contract](mainline-module-contract.md).

Next resolving gate remains the [source inventory](mainline-source-inventory.md)
seven-file identity intake, maximum 896 KiB, separately approved before retrieval.
It is not approved/performed here and will not itself resolve all display/HDMI
provider closure. Further files need their own exact bounded manifest; no source
crawl, device query or register experiment follows from this report.

Private `artifacts/dovi-ko-reverse-eng-jd2.5/oracle/verification.md` records fresh
identity/member checks, source-range bounds, local links, shell/TOML/diff checks
and existing offline synthetic tests. Tests do not validate timing, pixel math,
HDMI transport or playback. Manual source review performed; independent dossier
review remains `jd2.7`, synthesis `jd2.6`. Shared README/map/roadmap pointers remain
assigned to `jd2.7`; pictures and VDIN stay deferred.
