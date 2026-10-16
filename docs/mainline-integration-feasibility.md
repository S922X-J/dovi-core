# Same-hardware integration feasibility

Bead: `dovi-ko-reverse-eng-jd2.6`. Checked: 2026-10-16 UTC.

## Current reconciliation — c54.5, 2026-10-16

[Reconciled contracts and owned next work](mainline-contract-reconciliation.md)
is the current seven-responsibility/six-boundary verdict. **NO-GO for port
planning remains**, now grounded in concrete provider mismatches and missing
joins rather than blanket provider ignorance. Source composition, partial ABI,
parser/control, decode/display and measured rc1 identity evidence have advanced;
none proves a complete compatible or safe route.

**Everything below is the historical jd2.6 synthesis.** Its all-provider-unknown
statements and seven-file intake/approval next gate are superseded, not current
actions. Follow c54.20–c54.29 and existing physical-display owner c54.19 in the
reconciliation. Retain original source coordinates and nightly/rc1 distinctions;
explicit body-hash joins permit bounded reuse, not stack equality. No build,
implementation, acquisition or runtime authority follows.

## Historical synthesis verdict

**NO-GO for port planning on the selected baseline.** Required target providers,
installed rc1 source correspondence, module ABI safety and whole-pipeline ownership
remain unverified. This is an evidence-blocked decision, not a finding that Linux
lacks Dolby hardware support or that a port is impossible. Missing mandatory
providers cannot be converted into a pass by scheduling future tests.

The smallest candidate remains preserving the selected module's metadata/control
algorithms and S922X-J decoder/composer/display hardware, adapting only proven
platform mismatches. No complete route is evidenced yet; its implementation size
cannot be bounded. Research synthesis can finish with NO-GO without authorizing
implementation or claiming runtime compatibility or FEL picture equivalence.

Recovery used only `bd show dovi-ko-reverse-eng-jd2.5`, `bd show
dovi-ko-reverse-eng-jd2.6` and referenced artifacts. No prior transcript or other
Bead history was recovered. Scope is this authored report and private verification;
no code, callers, tests, fixtures, exports, config or shared pointers change.
No acquisition, vendor execution, device access, build/install, kernel patch,
deployment or push occurred. Reference pictures and VDIN remain deferred.

## Frozen identities and evidence keys

The [approved baseline](mainline-target-baseline.md), not the historical map's
unselected-target wording, governs this synthesis:

| Identity | Exact selection and permitted use |
| --- | --- |
| Target | Linux `v7.2.11`, commit `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`; unchanged `arch/arm64/configs/defconfig`; `arch/arm64/boot/dts/amlogic/meson-g12b-ugoos-am6.dts`. Source seeds are selected, not a verified generated configuration or board-resource closure |
| Installed reference | User-reported Piers rc1 `75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af`, kernel 5.15.196, same AM6B+/S922X-J. On-disk module hash matches retained bytes; loaded bytes and effective configuration are unattested |
| Selected module | `artifacts/8wj/module/5.15_2.6_dovi_patched_fix_fel.ko`, 471896 bytes, SHA-256 `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`. Static multi-parser evidence applies to these bytes |
| Retained comparison stack | Acquired nightly `cce45f9617843a3b5a1a6bcc748ed1b81ed9a614`; common_drivers **C** `8a89a9aae1cb7c7993cc20b943491af435b31801`; media_modules-aml **M** `c15aebb1ac93028d0aceadf8f35dda2204d33424`. Not verified rc1 sources despite matching kernel release/module hash |
| Historical 4.9 | Reported installed build `ae568d46f2c86d346294f4527cdde022acdcb7a0`, kernel 4.9.269, unacquired module hash `5ffe2348b2e12d682543d275f7282fb43aedfdcc7aaa8339d229ddca6abd130b`; K source `0241805fd0dc6ef5d0ab17d5dcd58e1eb75a0d13`. Map S6/S7 describe a legacy comparison, never providers for the selected multi ABI |

Selected operating point: Profile 7 FEL, 3840×2160 at 24000/1001 fps, standard
TV-led Dolby Vision HDMI output. Correct supported valid-input behavior on the
matching vendor stack is an accepted premise, not a measurement of this rc1
installation. Exact lawful stream bytes/hash, sink/EDID, effective firmware and
transport precision/colorimetry are unresolved.

Evidence joins use report-local identifiers, not invented APIs:

- **ABI**: [module contract](mainline-module-contract.md), I01–I16 direct imports,
  L01 loader record, C01–C07 settings/control, M01–M10 lifecycle/safety.
- **Decode**: [decode/buffer contract](mainline-decode-buffer-contract.md), B01–B10,
  exporting DB-FRAME, DB-SURFACE, DB-READY, DB-LATCH, DB-RETIRE and DB-DRAIN.
- **Display**: [display/HDMI contract](mainline-display-contract.md), D01–D09.
- **Map**: [responsibility map](mainline-adaptation-map.md), seven rows and S1–S7.
  S1/S2/S3/S5 are C, S4 is M; historical S6/S7 cannot fill selected-source gaps.

For unambiguous coordinates below, **A** = C
`drivers/media/enhancement/amdolby_vision/amdv.c`, **H** = sibling `amdv.h`,
**W** = sibling `amdv_hw.c`, **V** = C `drivers/media/video_sink/video.c`,
**F** = C `include/linux/amlogic/media/vfm/vframe.h`, **Q** = M
`drivers/frame_provider/decoder/h265/vh265.c`. C/M private roots are
`artifacts/dovi-ko-reverse-eng-c4t/oracle/sources/<repository>/`.

| Source | Retained SHA-256 |
| --- | --- |
| A | `9b31935c5152fdda6c9263a505ee919b3a5b18b6ad547830a3719627c4306ffe` |
| H | `db036012e394c66be4ce1c0c17684fe6b3e697b2f665ce501db7d04ead248167` |
| W | `f9fdc818c3f2a4f22a1cc1f7b14833a86b80c9f6dc1e4f149b002eeaea00857f` |
| V | `026310e5c851e7c0212a7bcf4e818193fbfff7c7938278642cdd201042c594ff` |
| F | `f765417f2d92374cf421125b850dd9d20b320188b18e3aea5b0165c5884e20c6` |
| Q | `3d834c811036ab876da8a2e69e969697eb9c32f732e9bc00a40d8e24b24431b6` |

Fresh checks matched these six files to regular archive members. Archive hashes:
C `6bd236f539c53d54a83b126d418780f9cb19732ed08645fb08b05a0bf21ffb28`,
M `8ffaeae0d206a14d5577fed398576a636a79248ba5f12b85a65a16114697ccfa`.
The [source inventory](mainline-source-inventory.md) and predecessor manifests
retain acquisition/member/URL/time provenance; no new authenticity or rc1
correspondence follows from rehashing them.

## Complete responsibility/provider matrix

**Every target provider/file/symbol and compatible-semantics cell below is
UNVERIFIED.** No target subsystem source closure is retained in the recovered
inventory. Concrete filenames are vendor-side investigation seams, not proposed
target files. Required changes are conditional obligations: reuse a target
provider only after proving its semantics; otherwise scope an adaptation later.
There is no evidence yet selecting which target code must change.

| Map responsibility | Vendor contract / evidence join | Target provider and compatible semantics | Required change or preservation boundary | Unresolved obligation / later verification |
| --- | --- | --- | --- | --- |
| Metadata/state computation | Selected module parser, ABI M01–M10; A parser callers at 6023–6075; composer/DM byte outputs, not pixel buffers | UNVERIFIED: allocator, scheduler, parser consumer and compiler ABI | Preserve framing, instance ownership, reset/reuse, status/partial outputs and validated bounds; establish serialization and safe unload | ABI/static layout and bounds proof, then separately scoped isolated differential tests; valid-input premise does not remove malformed-input risk |
| Control-table generation | H:449–577,1088–1138; A:11090–11248; ABI C01–C07, D01, map S1/S2 | UNVERIFIED: exact table consumer and policy provider | Preserve selected `multi_control_path` algorithms if lawful and ABI-compatible; adapt policy/metadata inputs and table ownership, not legacy signatures | Full nested byte layouts, CFI types, output limits and failure/reset semantics; DB-FRAME/DB-LATCH association before later build/runtime validation |
| Demux, decode and firmware | Q:15007–15016,15379–15423; B01–B05; map S4. Player source/submission ABI missing | UNVERIFIED: coded-layer submission, paired scheduler, decoder and lawful firmware/access providers | Preserve coded BL/EL/RPU ordering, paired hardware decode and selected microcode semantics; identify target input/context/secure-memory services | Pin player and firmware variant/bytes/rights; source-prove scheduler and loader closure before build; later device checks for reorder/backpressure/EOS/errors |
| Pairing, buffers and lifecycle | A:9834–9954,5112–5182; Q:9683–9787,10245–10375; F:642–777; B06–B10, C02/C07, D06/D09; map S3/S4 | UNVERIFIED: surface allocator/import, identity, readiness, lifetime and drain providers | Preserve both surfaces' layout/crop/precision/security and metadata association; replace vframe conventions only with demonstrated equivalents across all six DB boundaries | Source-prove all owners, DMA/cache/fence semantics and cancellation; later isolated history tests and device completion evidence. Generic DMA-BUF is insufficient |
| Hardware programming | W:1756–1860,3446–3801; D02–D06/D09, C03; map S5 (S7 historical only) | UNVERIFIED: MMIO/reset/clock/power, IRQ/VSYNC/RDMA and VPP arbitration providers | Preserve applicable G12 core1 composer/DM/LUT, core2 graphics and core3 sequences; adapt resource and submission ownership without competing register writers | Establish exact DT/resources, latch deadlines and suspend/teardown ordering; later build checks and bounded device traces, not helper renaming |
| Pixel reconstruction/display mapping | H:449–577; W:1543–1860,3195–3320; B07/B08, D02–D05; map S1/S5/S7 distinction | UNVERIFIED: precision-preserving paired-surface path into composer/DM/VPP | Keep same-chip reconstruction blocks; no software/GPU reconstruction or guessed linear/8-bit copy route | Source-prove memory-to-core mapping and geometry; internal arithmetic/precision/FEL contribution remain unmeasured and require later reference-picture qualification |
| Output and sink policy | A:4333–4522,7209–7407; W:3195–3320; C01/C04/C06, D04/D07–D09 | UNVERIFIED: sink-policy and HDMI packet/packing/modeset providers | Bind standard TV-led mode, core3 metadata, HDMI signaling and output pixels to one settings generation; coordinate hotplug/mute/mode changes | Pin sink capabilities, packing/range/colorimetry/link mode and callback implementation; later packet/frame observation and picture checks. HDR support or DV indicator is not equivalence |

The direct binary boundary is an additional prerequisite across all seven rows:
ABI I01–I16 accounts for `memcpy`, `memset`, `strlen`, `sprintf`, `snprintf`,
`vmalloc`, `vfree`, `_printk`, `dump_stack`, `__stack_chk_fail`,
`__cfi_slowpath_diag`, `__ubsan_handle_cfi_check_fail_abort`,
`get_meson_cpu_version`, `get_cpu_type_from_media`, `register_dv_functions` and
`unregister_dv_functions`. L01 is `module_layout`, a version record, not a
seventeenth named function. All target exports and semantics remain unverified.
The acquired nightly's 15/17 CRC matches exclude `module_layout` and
`__stack_chk_fail`; they do not establish rc1 or target compatibility.

## Cross-track ownership and latch reconciliation

The following is a required end-to-end contract, **not observed timing or a new
implementation design**. No report establishes a target provider for it.

| Shared boundary | Joined evidence | Reconciled ownership/ordering obligation |
| --- | --- | --- |
| DB-FRAME | B01/B02/B04–B06; C02/C06/C07, M05–M07; D01 | Keep playback generation and access-unit identity through BL/EL/RPU, parser and control. Conditional PTS equality, an EL flag or recycled pointer is insufficient; parser history must match the selected pair |
| DB-SURFACE | B03/B07; C02; D01/D02/D05 | Decoder owns its surface storage until every consumer is finished; descriptor publication does not transfer all ownership. Preserve compression/header/scatter or canvas representation, crop, component precision and access domain for both layers |
| DB-READY | B04/B05/B08; M06; D02/D06 | Decode/aux writes must be visible before parser or hardware reads. Borrowed metadata stays live through its use; parser output storage stays valid through control. CPU lock or RCU protection is not DMA visibility |
| DB-LATCH | B05/B06/B08; C03–C06; D01–D08 | Bind paired surfaces, composer/DM/LUT settings, graphics/output geometry and HDMI metadata to the same transition. Separate settings generation, queue submission, physical latch and packet emission; no assumed same-VSYNC completion |
| DB-RETIRE | B09; M08/C05; D06/D09 | Return each BL/EL exactly once after last software reference and hardware read. Keep callback table, parser and output-control storage alive until their users drain. Decode fence, register completion and display read completion are not interchangeable |
| DB-DRAIN | B10 and decode transition table; M04/M05/M08/M10, C06; D09 | Seek/drop/reset/EOS/stop, failure, hotplug and mode change must invalidate stale generations, cancel/drain pending writes/readers/packets and retire all owners before free/power-off. Resume only with valid parser and paired-decode state |

**Source observations supporting the join:** V:966–986 returns BL through
`vf_put` before conditionally calling `amdv_vf_put`. A:5112–5182 detaches matching
pair pointers under `amdv_lock`, then returns EL outside that lock. Q:9683–9787
has its own optional fence/reference convention. These are distinct return and
reuse events, not proof of final display completion. Disable ordering matters
because the video return path conditions Dolby return on enable state.

A:13730–13844 calls `apply_stb_core_settings`, copies new settings into current
settings, enables Dolby and sends HDMI packets; its alternate path can update
core3 or force packets. A:1088–1118 dispatches VSYNC register writes and returns
zero even for invalid VPP selection after logging. Therefore software “current,”
a cleared toggle or zero return cannot establish DB-LATCH. D06 supplies no
measured one-frame delay; B09 supplies no universal display-read fence.

**Remaining proof obligations:** resolve mismatch/full-pair-table ownership,
metadata borrows after provider unlock, old-generation callbacks, missed VSYNC,
control failure/partial outputs, absent HDMI callbacks and teardown timeouts.
Decode's local unregister TODO and display's local disable sequence do not form
a whole-chain drain proof. Parser RCU does not establish control-call exclusion;
reset is not fresh init, and EOS history cannot be discarded by assumption.
These are bounded concerns, not demonstrated runtime leaks or races.

Precision assertions also remain separate: a parser-side `src_bdp = 12`, decoded
surface bit-depth flags, core3 packing and transmitter `RGB_8BIT` tunnel requests
refer to different layers. None alone proves reconstructed precision. The
uncompressed decoder branch's 8-bit flags cannot justify a lossless replacement;
an RGB 8-bit transport container cannot establish 8-bit reconstructed content.
Multi-parser ABI does not imply multi-core1 support on G12 or two FEL display cores.

## Minimal candidate versus required replacements

**Candidate, not selected implementation:** retain the selected metadata/control
algorithms, same-chip paired HEVC hardware and G12 composer/DM/VPP path. Investigate
these existing seams first:

1. H `dolby_vision_func_s` / `m_dovi_setting_s` and A
   `register_dv_functions` / `unregister_dv_functions`: byte ABI, bounded table
   access, allocations/publication, parser/control scheduling and unload.
2. Q `vh265_event_cb`, `set_aux_data`, paired scheduler/firmware calls and vframe
   get/put paths; F `vframe_s`; A pair association/return: submission, metadata,
   surfaces and lawful firmware ownership through all DB boundaries.
3. V `dv_toggle_frame` / `amvideo_vf_put`; A `VSYNC_WR_DV_REG` / output policy;
   W `apply_stb_core_settings`, `dv_core1a_set`, `dv_core2a_set`, core3 and enable
   paths: display/resource ownership, latch and retirement.
4. A `send_hdmi_pkt` and vout `fresh_tx_vsif_pkt` / `send_emp` boundary: actual
   transmitter provider, metadata cadence, precision and mode transitions.

These vendor files are investigation coordinates, not a list to transplant.
Target replacement filenames cannot be named honestly before provider closure.
If existing target providers prove compatible, adapt only the differences;
otherwise missing services need separately scoped design, not silent stubs.

Rejected shortcuts/larger routes:

- **Symbol-only shim or forced loader acceptance:** leaves transitive pipeline
  absent and evades loader/CFI safety. The 96-byte callback object is shorter than
  the 112-byte header; alternate registration reads beyond it. Ninth process
  argument, pointer-to-pointer release and nested settings need exact validation.
- **Legacy 4.9 substitution:** different callback branch and unacquired module;
  neither same symbol nor historical working-stack premise bridges the multi ABI.
- **Whole vendor-tree transplant:** pulls unrelated chips and platform ownership
  without demonstrating necessity or target compatibility. No bounded diff exists.
- **Second decoder plus generic DMA-BUF/DRM:** does not prove firmware access,
  paired identity, format/precision, latch or return semantics.
- **Parser rewrite, software/GPU FEL reconstruction or another SoC:** larger
  algorithm/hardware project; current evidence does not recover pixel arithmetic.

Lawful firmware access and module use remain prerequisites, not inferred rights.
No CPU spoofing, security-check bypass, CRC override or success-return CFI stub is
acceptable. The valid-input correctness premise does not resolve known parser
framing/bounds concerns or serializer/output limits before any future execution.

## Exact blockers and one next resolving gate

NO-GO persists until these mandatory categories have evidence:

- **Identity:** full target config/DT/include closure and actual board applicability;
  rc1 kernel/driver/patch/toolchain correspondence. Nightly evidence cannot fill it.
- **ABI/safety:** target providers for I01–I16/L01, complete nested byte layouts,
  CFI/compiler contract, short-table access bounds, registration/unload exclusion,
  safe framing/output bounds and reset/partial-failure semantics.
- **Decode/access:** player input contract, paired scheduler, firmware variant/bytes
  and lawful access, both precision-preserving surface providers and DB-READY.
- **Display/lifetime:** MMIO/clock/power/reset/VPP owners, register queue/latch
  semantics, DB-LATCH/DB-RETIRE/DB-DRAIN and selected HDMI provider/transport.

**One next resolving gate: separately approved source-identity intake T1/T2/R1–R5
from the [source inventory](mainline-source-inventory.md), seven text files,
maximum 896 KiB total.** Its immutable URLs, 128 KiB per-file caps, destination,
identity checks and stop conditions must bind approval before retrieval. No
intake approval is requested or assumed by completing this report. This gate
resolves identity seeds only; it cannot close all provider, include, firmware or
runtime gaps. Further retrieval needs another exact manifest and separate scope.

The already planned `jd2.7` independent review checks this dossier and updates
shared pointers; it is not a second evidence-acquisition gate or a capability
pass. Review cannot supply absent providers by consensus.

## Later obligations — not executable authority

After identity intake, source-supported provider closure is still required before
**GO FOR PORT PLANNING**. Only then could separately approved planning name exact
changes and residual validation obligations. Keep the later gates distinct:

| Later stage | Required evidence; no authorization here |
| --- | --- |
| Offline contract/ABI | Complete source/layout/CFI and loader checks; lifecycle, bounds, cancellation and pair/settings history tests; separately scoped safe isolated observations where static evidence cannot suffice |
| Build/artifact | Named compiler, generated config/DT, exports and compiled layout assertions; inspect resulting artifacts without forcing ABI acceptance |
| Named device | Approved target/rollback and lawful firmware path; loaded-byte/config/DT attestation, resource ownership, readiness/latch/retirement/drain and HDMI packet/frame timing |
| Picture/output qualification | Exact lawful stream and sink; FEL contribution, reconstructed precision/colorimetry and reference-picture equivalence, then selected-rate performance. Loadability or DV indicator is insufficient |

Pictures remain deferred, not waived. VDIN remains outside this route and its
prior no-go is unchanged. None of these later stages is implemented or authorized.

## Verification and handoff

Private evidence: `artifacts/dovi-ko-reverse-eng-jd2.6/oracle/verified-inputs.json`
rehashes 18 retained inputs (including selected module and predecessor static
evidence), six source/member equalities and two archives; it snapshots the seven
input documents and checks the display report against the hash recorded in
`jd2.5`. This is integrity checking, not new binary analysis or runtime proof.
Manual source spot-checks cover BL/EL return and settings/VSYNC order above;
other static observations retain their three-report provenance.

`report-checks.json` records seven-row/six-boundary coverage, source-range bounds
and local-link checks. `verification.md`, `baseline-tests.txt` and `final-tests.txt`
record shell/TOML/diff checks and existing offline synthetic tests. Those tests
validate existing tools, not playback, timing or pixel arithmetic. Nix/uv
build-install and device checks remain outside approved scope. Independent
adjudication and shared README/map/roadmap pointers remain assigned to `jd2.7`.
