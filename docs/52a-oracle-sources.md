# Independent header oracle source research

Bead: `dovi-ko-reverse-eng-52a`. Research: 2026-10-14 UTC.
**Status: source candidates verified; no corpus admitted; execution blocked.**

Follow-up: [dzh ETSI applicability and private-use review](dzh-etsi-applicability.md)
inspects the PDF and rights notices left unverified here. It distinguishes CM/DM
coverage from RPU wire grammar and narrows the proposal for private EU use.
The observations below retain their original 52a acquisition boundary.
Subsequent [qzh private syntax report](qzh-private-syntax-projections.md)
admits four locally authored, independently checked syntax-only records; no
full-RPU corpus or execution is admitted. The later [lda complete-input audit](lda-complete-input-blocker.md)
selects the patent's BDA non-reuse domain and records a precise missing
absent-sequence coefficient-type rule; it generates no complete RPU.
The [432 bounded source follow-up](432-bda-source-gaps.md) inspects the July 2015
white paper and exact HEVC edition. HEVC descriptors/ending are established;
that BDA route remains blocked. The subsequent [ved domain decision](ved-libdovi-domain.md)
explicitly adopts pinned libdovi 3.4.0 format 18, sequence-present profile 7,
non-reuse and residual-enabled, plus the supplied ISO 2000 Annex A CRC model
provisionally. ISO 2013 equivalence remains unchecked. This is a new
implementation-based source contract, not a repair of the historical BDA claim;
ved admitted no complete candidate or execution. The subsequent [fmw candidate
audit](fmw-candidate-audit.md) initially stopped at NLQ semantics. Under the user's
revised evidence policy, referenced ETSI composing clauses and a pinned libplacebo
residual consumer now justify one provisional private candidate: 140 bytes, two
matching output-blind derivations and focused checks. Maximum correspondence is
provisional; consumer clipping differs, and upstream-test exposure plus shared-source/
model limits are disclosed. No normative/rendered-FEL or execution claim follows
from that authoring alone. The subsequent approved [3qp isolated comparison](3qp-libdovi-comparison.md)
observes pinned libdovi accept the unchanged candidate with matching fields/CRC,
profile 7/FEL and no remainder. Consumed position remains source-inferred; vendor
execution, harness work and rendered-FEL proof remain separate gates. The later
[6m3 arithmetic exam](6m3-composition-case.md) matches two output-blind calculations
of 36 post-sampling intermediate samples. It uses existing source captures only;
spatial reconstruction, GPU precision and integer HDR output remain outside scope.

## Result and boundary

Recommend **locally authored, syntax-limited header records from a pinned
published description, independently hand-checked**, not imported media samples.
Use `dovi_tool` and FFmpeg as related implementation comparators, not two
independent votes. First resolve the document's applicability and rights basis;
then separately authorize vector authoring. No bytes or harness are delivered.
The [juv admission/execution contract](juv-oracle-harness.md) remains unchanged.

Recovery used only the `juv` and `52a` Beads and referenced project documents,
not prior transcripts or other Beads. Research fetched public HTML, source text
and JSON metadata with `agnt web-search` / `agnt web-fetch`. No PDFs, binary/media
fixtures, firmware or modules were acquired; no external code was run. Reading
source does not prove behavior at runtime. Search snippets are leads, not proof.

## Verified candidates

### 1. Published patent: concrete syntax, not a current conformance standard

[US10701399B2, published text][patent] identifies Dolby International AB and
Dolby Laboratories Licensing Corp as original assignees. Annex A.1.3, Table
A-1-3 gives `rpu_data_header()` syntax; A.2.3 describes header semantics.
This is a primary published disclosure reproduced by Google Patents, not a
verified current Dolby specification or a legal-status opinion.

Useful independently of this module: named fields, widths, conditional presence,
reference-ID meaning and a stated Ultra-HD Blu-ray/BDA Option-A context. It
supports a second, non-module derivation of a **named syntax projection**.
It does not supply an authenticated expected-value corpus for this target.

Limits matter:

- A.2.3 says BDA `rpu_format=0` and `vdr_seq_info_present_flag=0`.
  The pinned Rust default instead uses format 18 and sequence-info true;
  FFmpeg rejects missing sequence info as unsupported. Do not combine these
  into one universal valid-stream rule or silently "correct" the patent.
- A.2.3 allows denominator 0..32; the patent's earlier restriction table says
  no greater than 23. Rust validation caps it at 23; FFmpeg's fixed-coefficient
  branch requires 13..32. These different domains need reconciliation before
  any boundary case becomes an independent validity assertion.
- Disclosure access grants no demonstrated patent license, conformance approval
  or blanket redistribution right. Record local research/authoring rights
  explicitly before admission; do not copy tables or vendor bytes into a corpus
  under this project's license. This report is not legal clearance.

### 2. ETSI GS CCM 001 V1.1.1: relevant lead, clauses not inspected

The [ETSI publisher directory][etsi] returned HTTP 200 and lists
`gs_ccm001v010101p.pdf` in `01.01.01_60`. FFmpeg's [original parser discussion][origin]
explicitly names ETSI GS CCM 001 as documentation. The [dovi_tool state issue][state]
also points to it, but a commenter is not the specification itself.

Only the directory was inspected. PDF content, exact header clauses, edition
applicability, copyright terms and any vector annex remain **unverified**.
No claim that CCM 001 supplies a complete RPU header oracle follows from its
name or citations. Inspect a lawfully supplied/approved document before choosing
it over the patent; separate HDR display-management syntax from RPU header syntax.

### 3. quietvoid `dolby_vision` / `dovi_tool`: preferred source comparator

Pin: `614c816b6446dcd1dbaf433403d499a6026fbb5a` (`dolby_vision` 3.4.0).
The [header source][rust-header] exposes `parse`, `validate`, `write` and profile
inference. The [RPU entry source][rust-rpu] handles framing, CRC and full-record
validation. The [crate manifest][rust-manifest] and [MIT license][rust-license]
provide a source-use basis subject to notice/permission conditions; the manifest
does not list FFmpeg as a dependency. That is not a complete provenance audit.

The [test source][rust-tests] references `assets/tests/profile4.bin`,
`profile5.bin`, `profile8.bin`, `fel_rpu.bin` and `mel_rpu.bin`. The initial tests
assert inferred profiles, FEL/MEL labels, and parse/write round trips. Those are
useful implementation assertions, not independently derived field-by-field
expectations. A parser and its writer can share a mistake. Fixtures were **not**
fetched; original container, author/source, extraction history and per-fixture
rights were not established. A repository license label does not resolve these.

Do not choose this as a state oracle: [issue #149][state] remains open about
persisted RPU parsing. Current header parsing reads a prior ID, but that alone
does not establish reference lifetime, fresh/reset equivalence, or the module's
private bitmap behavior. Source history was not exhaustively audited for module
influence; independent admission still needs an explicit provenance rationale.

### 4. FFmpeg: useful disagreement detector, not independent corroboration

Pin: `2ec8998c3daf6aa31a4afec963bff9b5ecbfdee7`.
Current parsing lives in [libavcodec/dovi_rpudec.c][ffmpeg], not just the older
`dovi_rpu.c` filename. Its file notice is LGPL-2.1-or-later; preserve applicable
license obligations if later using it. No build or runtime dependency is added.

The [January 2022 parser discussion][origin] quotes its author: based on
"guesswork, partial documentation in patents, and reverse engineering of
real-world samples", "Heavily influenced by" `quietvoid/dovi_tool`, with
US Patent 10,701,399 B2 and ETSI GS CCM 001 as documentation. Thus the relationship
is **positively evidenced**, not merely possible. Different languages/licenses
and matching output do not establish independent derivation. Historical omissions
in that discussion are not asserted as current behavior; current source is pinned.

Current FFmpeg rejects absent sequence info, treats the three bits Rust calls
`reserved_zero_3bits` as `dm_compression`, and separates caller/configured profile
from header profile inference. Its errors are FFmpeg outcomes, not normative
invalidity or this module's return codes. The inspected [HEVC FATE definitions][fate]
reference `mkv/dovi-p7-hvce.mkv` for `dovi_split` frame-CRC tests. These test stream
splitting, not independently annotated RPU header fields; neither that sample
nor its rights/provenance or expected-output files were inspected.

### 5. Public demo/reference media: no qualified corpus found in this search

The [tingv sample index][samples] labels Glass Blowing streams as profiles 8.1
and 5 and attributes links to Dolby's developer site. It is a third-party index,
not an issuer's rights grant or field-by-field oracle. No linked media was fetched.
The Dolby Browser Test Kit test-signals page returned HTTP 403; another
Dolby sample landing page also failed. Dolby's profiles support page returned
HTTP 200 but only a loading/CSS-error shell, so it cannot substantiate syntax.

These are access/evidence gaps, **not proof that official vectors do not exist**.
No inspected source establishes a rights-cleared, independently annotated header
corpus. A later issuer inquiry would need edition, expected records, allowed use,
redistribution terms and original media provenance, not just playback success.
Failed URLs and error details stay in local evidence rather than cited as sources.

### 6. User-supplied lead: locally installed Movist Pro

The user reports Movist Pro is installed on this computer and may contain a
working Dolby Vision implementation requiring decompilation. This is an
**unverified lead**, not evidence of RPU parsing or an independent oracle.
No application files, version, license, bundled libraries or runtime behavior
were inspected. A future scoped inventory would first distinguish bundled
implementation from delegation to macOS APIs and check shared parser ancestry.
Playback support alone would establish neither header expectations nor FEL
correctness. Local acquisition/inspection, decompilation and any execution need
separate scope and rights review; none is started by this source comparison.

### Available device: preservation constraint, not oracle evidence

The user also reports an available Ugoos AM6B running CoreELEC, with root access,
and requires that it not be corrupted. Model suffix, installed build, module
identity and recovery capability remain unverified. No connection or commands
were attempted. Any later device work needs separate approval, starting with
reviewed read-only inventory; this research authorizes no writes, reboot, module
loading, mounting or flashing. Device playback would not itself supply independent
expected header fields or prove FEL correctness. Access coordinates are retained
in the Bead, not this public-facing report.

## What could be asserted: source field coverage

This is a comparison of inspected text, not a recovered-module field mapping.
`u(n)` means a fixed-width unsigned syntax element; `ue(v)` means unsigned
Exp-Golomb syntax. Bit zero below is the start of `rpu_type`, **after transport
and RPU prefix removal**, not a file or wrapper offset.

| Syntax projection | Patent A.1.3 | Pinned implementation evidence / limit |
| --- | --- | --- |
| First 25 bits | `rpu_type`: bits 0..5, `rpu_format`: 6..16; when type=2, `vdr_rpu_profile`: 17..20, `vdr_rpu_level`: 21..24 | Both read 6/11/4/4. These are not container `dv_profile`/`dv_level` or the module's proven standard-profile mapping. |
| Sequence flag | Bit 25 for type=2; conditional sequence group | Both read it; FFmpeg returns unsupported when absent. No fresh/reset prediction follows. |
| Sequence group | Chroma flag 1 bit; coefficient type 2; denominator `ue(v)` only when type=0; normalized IDC 2; full-range flag 1 | Presence is comparable; denominator acceptance differs. Rust assigns internal denominator length 32 for type=1, not an encoded denominator. |
| Format-conditioned group | If `(rpu_format & 0x700)==0`: BL/EL/VDR depths `ue(v)`, spatial flag 1, reserved 3, EL spatial flag 1, residual-disable 1 | Modern sources split upper EL-depth bits into extension mapping IDs; FFmpeg names reserved bits compression. Do not apply modern extensions to the patent unqualified. |
| DM and prior-reference flags | Each 1 bit after applicable sequence fields; prior ID `ue(v)` when reuse=true | Syntax can be projected; availability, state mutation and rejection cannot be inferred from field presence. |
| New-reference branch | When reuse=false, current ID `ue(v)`, mapping fields and more header content follow | Stop before mapping/payload expansion. A record ending at flags or ID is only a projection, not the complete patent header. |

No fixed bit offset is assigned after variable-length fields. No CRC, padding,
complete-RPU validity, vendor return, output length/bytes, reference pointer or
video/FEL result is asserted. Reconcile full-record framing separately: Rust's
UNSPEC62 entry performs NAL handling; FFmpeg's non-AV1 entry expects a `0x19`
prefix. Neither is a drop-in interpretation of juv's synthetic wrapper framing.

## Recommended bounded corpus path — proposal only

1. **Resolve basis first.** Select one exact published edition/annex and applicable
   subset; record why local authored derivatives are permitted. Prefer an
   approved normative document if it actually covers these fields. Otherwise
   label patent-based results as disclosure-specific syntax evidence, not Dolby
   conformance. Record unresolved restrictions instead of selecting whichever
   parser accepts the bytes.
2. **Author at most four header-only records**, no media and no imported fixtures:
   one fixed-prefix projection; one sequence-present fixed-coefficient projection;
   one floating-coefficient projection testing denominator absence; one reuse-ID
   projection (ID 0) with reference state explicitly unknown. Exact values,
   ending bit, necessary backing and applicable source clauses must be reviewed
   before generation. Do not claim these four cases are complete/valid RPUs.
3. **Separate derivations.** Author expectations from the selected text without
   `dovi.ko`, `r8x`/`3sm` vectors or parser output. A second reviewer independently
   derives field bits, variable lengths, boundaries and stop/padding treatment
   from that text. Record identities and derivations. Shared source ancestry of
   both open-source parsers remains disclosed even if they agree later.
4. **Bind provenance before admission.** Use ignored
   `artifacts/<future-bead>/oracle/` with originals and derivatives separate.
   Record juv's author/URL, UTC, revision/clause, rights/allowed uses, parent and
   byte hashes, sizes, tool versions, derivation commands, exact field projection
   and unknown expectations. Do not invent a final corpus hash before bytes exist.
5. **Keep gates separate.** Short projections are documentation/parser-unit-test
   candidates only, not inputs admitted to the full vendor wrapper. Later full
   records need independently justified completeness, CRC/padding/framing and
   bounds, plus separately reviewed harness implementation and synthetic checks.
   Vendor execution still requires juv's exact host/corpus/ABI/state approval.

This path minimizes third-party media rights and provenance dependencies while
preserving a real second derivation. It does not eliminate patent/applicability
questions. If essential rights or semantics remain unknown, stop admission and
request an authorized document/corpus; do not fall back to the old static vectors
and rename them independent. No implementation starts automatically after 52a.

## Evidence and reproducibility

Primary text captures and search/error records: ignored
`artifacts/52a/evidence/`. `source-manifest.json` records fetched URLs, HTTP status,
content types, local capture times, normalized-text byte counts and SHA-256s.
These hashes identify **helper-rendered text**, not original HTML/source bytes,
Git objects, binary fixtures or a conformance corpus. Pin discovery responses
are preserved as `dovi-pin.txt` and `ffmpeg-pin.txt`; pinned sources were fetched
again at those revisions. GitHub signature metadata was not independently verified.

A truncated exploratory FFmpeg history response was discarded as evidence;
no exhaustive history claim depends on it. Source review and the original parser
mail establish the bounded comparison. Project checks only cover scaffolding and
synthetic CRC-reader tests, not parser/firmware correctness. Review/check records
are retained in the same evidence directory and summarized in Bead closeout.

[patent]: https://patents.google.com/patent/US10701399B2/en
[etsi]: https://www.etsi.org/deliver/etsi_gs/CCM/001_099/001/01.01.01_60/
[origin]: https://ffmpeg.org/pipermail/ffmpeg-devel/2022-January/290653.html
[state]: https://github.com/quietvoid/dovi_tool/issues/149
[rust-header]: https://raw.githubusercontent.com/quietvoid/dovi_tool/614c816b6446dcd1dbaf433403d499a6026fbb5a/dolby_vision/src/rpu/rpu_data_header.rs
[rust-rpu]: https://raw.githubusercontent.com/quietvoid/dovi_tool/614c816b6446dcd1dbaf433403d499a6026fbb5a/dolby_vision/src/rpu/dovi_rpu.rs
[rust-manifest]: https://raw.githubusercontent.com/quietvoid/dovi_tool/614c816b6446dcd1dbaf433403d499a6026fbb5a/dolby_vision/Cargo.toml
[rust-license]: https://raw.githubusercontent.com/quietvoid/dovi_tool/614c816b6446dcd1dbaf433403d499a6026fbb5a/dolby_vision/LICENSE
[rust-tests]: https://raw.githubusercontent.com/quietvoid/dovi_tool/614c816b6446dcd1dbaf433403d499a6026fbb5a/src/tests/rpu.rs
[ffmpeg]: https://raw.githubusercontent.com/FFmpeg/FFmpeg/2ec8998c3daf6aa31a4afec963bff9b5ecbfdee7/libavcodec/dovi_rpudec.c
[fate]: https://raw.githubusercontent.com/FFmpeg/FFmpeg/2ec8998c3daf6aa31a4afec963bff9b5ecbfdee7/tests/fate/hevc.mak
[samples]: https://github.com/tingv/DolbyVisionStreams
