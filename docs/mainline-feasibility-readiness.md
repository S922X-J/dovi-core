# Same-hardware feasibility readiness

Bead: `dovi-ko-reverse-eng-jd2.7`. Reviewed: 2026-10-16 UTC.

## Current readiness — c54.5, 2026-10-16

[Contract reconciliation](mainline-contract-reconciliation.md) now governs all
seven responsibilities and DB-FRAME/SURFACE/READY/LATCH/RETIRE/DRAIN. Concrete
source providers and conditional closures replace blanket unknowns. **NO-GO for
port planning; playback unverified.** Missing enforcing-host, producer/failure,
paired decode/surface, physical completion and transport contracts remain real
blockers, not work deferred behind a capability pass.

| Gate | Current disposition |
| --- | --- |
| c54.5 reconciliation | Evidence and contradictions reviewed; exact remaining slices assigned to Steve Hay in c54.20–c54.29, with c54.19 retained for physical display work |
| Source/identity | Recipe/source and package/on-disk evidence advanced; generated/runtime joins incomplete. Original build logs unavailable by agreed route; no repeat intake or automatic device retry |
| Port planning | **NO-GO**; exact candidate seams identified, complete route and implementation size not established |
| Build/device/playback | Not authorized or performed here. Prior partial device collections do not authorize more access or establish resident bytes |
| Pictures/VDIN | Deferred, not waived; no precision/FEL-equivalence or hardware-completion result |

Two read-only evidence peers and an independent final boundary review checked the
new synthesis. Parent adjudication, retained-input/source checks, owned-gate
coverage, local links and final offline results are in
`artifacts/dovi-ko-reverse-eng-c54.5/oracle/verification.md`. Native synthetic tests
and offline no-build checks do not substitute for the excluded pinned build/runtime
matrix. Current pointers link the new report; historical reports retain provenance.

**Sections below preserve the jd2.7 review.** Its then-unapproved seven-file
intake and next-provider-search gate are superseded. Use the reconciliation's
owned research queue, not those historical next actions. No safety bypass,
implementation or unattended execution follows from research closeout.

## Reviewed decision at jd2.7

**Research dossier complete; NO-GO for port planning. Playback unverified.**
Independent read-only review and parent adjudication uphold the
[seven-row synthesis](mainline-integration-feasibility.md). Missing mandatory
source/provider evidence prevents a bounded implementation route. This does not
establish that mainline lacks the capability or that a port is impossible.

| Gate | Readiness |
| --- | --- |
| Bounded source-only investigation | Complete as a reviewed contract/gap dossier; not complete source recovery |
| GO FOR PORT PLANNING | **NO-GO**: target providers, rc1 correspondence, ABI safety and whole-pipeline closure unresolved |
| Build, deployment or playback | Not authorized or performed; no compatibility, timing, precision or FEL-equivalence result |

Same S922X-J remains the first integration milestone. Preserve the supported
matching vendor stack's valid-input correctness as a premise, not a measurement
of this installation. Pictures and VDIN remain deferred, not waived or solved.

## Frozen baseline and dossier

The [approved baseline](mainline-target-baseline.md) governs; historical
unselected-target/4.9 wording in earlier reports does not override it:

- Target Linux `v7.2.11`, commit `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`,
  unchanged `arch/arm64/configs/defconfig` and
  `arch/arm64/boot/dts/amlogic/meson-g12b-ugoos-am6.dts`. These are selected
  seeds, not verified generated config, include closure or board applicability.
- User-reported installed Piers rc1 `75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af`,
  kernel 5.15.196. Reported on-disk module SHA-256
  `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`
  matches retained 471896-byte patched module; loaded bytes remain unattested.
- Acquired nightly `cce45f9617843a3b5a1a6bcc748ed1b81ed9a614`, common_drivers
  `8a89a9aae1cb7c7993cc20b943491af435b31801` and media_modules-aml
  `c15aebb1ac93028d0aceadf8f35dda2204d33424` remain comparison evidence,
  not verified rc1 sources. Historical installed 4.9 evidence stays separate.
- Operating point: Profile 7 FEL, 3840×2160 at 24000/1001 fps, standard TV-led
  Dolby Vision HDMI. Exact lawful stream/hash, sink/EDID and transport remain open.

| Reviewed input | Coverage / unresolved boundary |
| --- | --- |
| [Source inventory](mainline-source-inventory.md) | Retained identities and bounded missing-source manifest; no target provider closure |
| [Module contract](mainline-module-contract.md) | I01–I16, L01, C01–C07, M01–M10; short callback table, nested ABI/CFI, bounds and lifecycle remain gates |
| [Decode/buffer contract](mainline-decode-buffer-contract.md) | B01–B10 and six DB boundaries; player, firmware/access, paired identity, precision, readiness and retirement unresolved |
| [Display/HDMI contract](mainline-display-contract.md) | D01–D09; applicable G12 programming distinguished from other chips, physical latch/HDMI/drain unproved |
| [Synthesis](mainline-integration-feasibility.md) | All seven responsibility rows joined; DB-FRAME/SURFACE/READY/LATCH/RETIRE/DRAIN reconciled without inventing target APIs |
| [Responsibility map](mainline-adaptation-map.md) | Historical source coordinates retained; current decision now points here |

## Independent review and parent adjudication

Independent read-only peer (`openai-codex/gpt-6-astra`, invocation
`d8eac1b8-bc7f-49db-a0c7-ed6c3fd69d75`) reviewed the eight plan/dossier documents,
retained ELF inventory and selected pinned vendor-source ranges. Result:
**no concrete defects found within reviewed scope; source-backed NO-GO upheld**.
No consensus or model confidence supplies absent target evidence.

Parent independently read the dossier, checked baseline separation, seven-row
coverage, contract groups and all six DB joins, and verified decisive source
claims in the retained common_drivers/media_modules-aml roots:

| Source coordinates | Parent adjudication |
| --- | --- |
| `amdv.c:14888–14997` | Multi registration publishes parser before reset; alternate branch tests HW5 pointer before chip predicate. ABI/registration safety remains a blocker, not cured by same-chip selection |
| `video.c:966–986` | BL provider return precedes conditional Dolby return. Return is not final hardware-read completion |
| `amdv.c:1088–1118` | VSYNC dispatch returns zero even for invalid VPP ID. Zero return cannot establish physical latch |
| `vh265.c:15379–15423` | MMU/swap/local-or-TEE firmware branches and load-failure exit support transitive firmware/access obligation, not a direct module import |

Peer also inspected header/table extent, conditional PTS pairing, surface
precision, settings order, LUT writes and HDMI request enums; exact inspected
ranges are retained privately. Parent accepts the bounded review, not complete
call/include closure or independent reconstruction of every disassembly claim.
No substantive correction to the three contracts or synthesis was warranted.
Stale shared next-action pointers were updated after this adjudication.

## Exact blockers and one next resolving gate

NO-GO categories remain those in the synthesis:

1. **Identity/providers:** target config/DT/include and board closure; rc1
   kernel/driver/patch/toolchain correspondence; exact target providers.
2. **ABI/safety:** loader/runtime exports, nested layouts/CFI, short-table access,
   serialization/unload, safe framing/output bounds and reset/error semantics.
3. **Decode/access:** player submission, paired scheduler, firmware variant/bytes
   and lawful access, both precision-preserving surfaces and visibility.
4. **Display/lifetime:** resource ownership, settings-to-surface latch, final
   reader retirement, whole-chain drain and selected HDMI transport.

**Next resolving gate: separately approve source-identity intake T1/T2/R1–R5 in
[source inventory](mainline-source-inventory.md): seven text files, 128 KiB each,
896 KiB total maximum.** Approval must bind immutable URLs/revisions, destination,
identity checks and stop conditions. It remains **unapproved and unperformed**;
no approval is requested or inferred by this closeout. It resolves identity seeds
only, not provider closure. Any subsequent retrieval needs its own exact bounded
manifest and approval. No recursive crawl, firmware intake or device query follows.

## Later implementation boundary — description only

After identity and mandatory provider/contract closure support GO FOR PORT
PLANNING, separate user scope may authorize a minimal-port plan/epic. Its boundary
would preserve selected metadata/control algorithms and same-chip hardware where
lawful and compatible, naming exact target files, adaptations, compiler/ABI proofs
and offline tests. No implementation backlog is created or executed here; no
symbol-only shim, force-load/CFI bypass or whole-tree transplant is approved.

Keep subsequent gates separate: approved build/artifact checks; named-device
identity/rollback and bounded playback; then reference-picture/FEL contribution,
precision/output and performance qualification. Loadability or a DV indicator
cannot pass those exams. VDIN remains outside this route.

## Verification and durable evidence

Recovery used only `bd show dovi-ko-reverse-eng-jd2.6`,
`bd show dovi-ko-reverse-eng-jd2.7` and referenced artifacts; no prior transcript or other
Bead history. Authored changes are this report and four shared pointers; no code,
callers, tests, fixtures, config, exports or dependencies changed.

Private evidence root: `artifacts/dovi-ko-reverse-eng-jd2.7/oracle/`:

- `independent-review.json`: exact peer result, model and invocation identity.
- `verified-inputs.json`: 31 fresh hash comparisons (including predecessor
  manifests, 18 retained inputs, two archives, seven documents and synthesis),
  plus six regular archive-member equalities. Map hash is the pre-edit snapshot.
- `report-checks.json`: source-range bounds, local-link and final document hashes.
- `adjudication.md`: parent decision and limits; `verification.md`,
  `baseline-tests.txt`, `final-tests.txt`: fresh offline checks and outcomes.

Hashes/member equality establish retained integrity, not authenticity or rc1
correspondence. Source-range bounds and lexical coverage are not semantic proof.
Shell syntax, TOML parsing, local links, diff checks and 21 existing offline
synthetic tests pass. Existing VDIN-model tests are regression checks only, not
new VDIN investigation or hardware validation. Nix/uv build-install checks remain
outside approved scope. No acquisition, vendor execution, device access, build,
install, kernel patch, deployment or push occurred.

The [sequenced plan](../.pi/plans/2026-10-15-same-hardware-mainline-feasibility-plan.md)
can close its bounded research work with this NO-GO. That completion neither
opens implementation authority nor establishes a feasible or measured port.
