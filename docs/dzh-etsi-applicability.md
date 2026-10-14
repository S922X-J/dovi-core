# ETSI applicability and private-use rights review

Bead: `dovi-ko-reverse-eng-dzh`. Research: 2026-10-14 UTC.
**Status at dzh closeout: document applicability bounded; no vectors admitted; execution blocked.**

Follow-up: [qzh private syntax report](qzh-private-syntax-projections.md)
now admits four independently checked private patent-table records for narrow
header claims only. Full-RPU admission and execution remain blocked. This report
preserves dzh's document-review boundary.

## Decision

[ETSI GS CCM 001 V1.1.1 (2017-02)][etsi] is **not an RPU wire-header
specification**. It supplies composing-metadata (CM) parameter semantics and
HDR display-management (DM) metadata/transport syntax. Retain it as a semantic
cross-check, not the source of RPU field order, widths or conditional presence.
For those, the inspected source remains [US10701399B2][patent], Annex A.1.3,
Table A-1-3, and A.2.3: disclosure-specific evidence, not current Dolby conformance.

The user specifies **private use in EU jurisdiction**. Publisher evidence supports
individual download and consultation. Independently authored functional syntax
records remain the preferred candidate; they need not reproduce document prose,
tables, software or media. EU-level exceptions are conditional, however, and this
review does not establish a national-law entitlement or patent clearance.
Public redistribution is not required for this use and is not authorized here.

The [52a proposal](52a-oracle-sources.md) is narrowed below; the
[juv admission/execution contract](juv-oracle-harness.md) is unchanged. No vectors,
parser/harness code, vendor execution, application inspection, device connection,
module loading, mounting or flashing occurred. Movist Pro and the user-reported
Ugoos AM6B/CoreELEC remain unverified leads. Device preservation is mandatory.
Recovery used only the `52a` and `dzh` Beads and relevant referenced artifacts,
not prior transcripts or other Bead history.

## Exact edition and applicable clauses

Publisher PDF: 418,361 bytes, 42 pages, SHA-256
`c711442055e73c88be8380317c388d5d9f1992a0fd1fc4bc1f549566a4685b2c`.
The cover identifies a Group Specification representing participating ISG members,
not necessarily the entire ETSI membership. No claim of latest-edition status is made.

| Clause / printed page | What it establishes | What it does not establish |
| --- | --- | --- |
| 1 / p. 7 | Consumer HDR/WCG reconstruction and transport over baseband interfaces; overall end-to-end system is out of scope | Complete Dolby codec, RPU or FEL conformance |
| 5.3.1–5.3.2 / pp. 13–14 | CM parameters obtained by parsing BL/EL or by other means; profile, level, coefficient precision, bit depths, residual behavior | A serialized `rpu_data_header()` table or bit offsets |
| 5.4 / pp. 16–21 | Composing processes consuming CM parameters | RPU header grammar; algorithms were not implemented or validated here |
| 6.1–6.2.2 / pp. 22–28 | HDR-DM structure, Tables 2–5, defaults and semantics, including byte-oriented `dm_metadata()` | Substitution for compressed RPU DM payload or RPU sequence header |
| 6.3–6.4 / pp. 29–34 | DM packetization and embedding in HDR pictures for baseband transport | HEVC/AV1 NAL framing, RPU CRC or juv wrapper framing |
| Annex A.1–A.3 / pp. 35–36 | CCM algorithmic profiles/levels and restrictions | Mapping to container `dv_profile`, RPU profile bits or module-private selector |

The extracted document contains no `rpu_type`, `rpu_format`,
`vdr_seq_info_present_flag` or `rpu_data_header`. This search corroborates the
positive clause boundaries above; absence of a string alone is not the argument.
Annexes A–C cover profiles, spatial resampling and transfer conversion, not a
field-annotated RPU vector corpus. No corpus was found in this edition.

## Reconciliation with the patent and pinned parsers

Comparison pins remain those verified in 52a:

- [quietvoid/dovi_tool header][rust]: `614c816b6446dcd1dbaf433403d499a6026fbb5a`.
- [FFmpeg dovi_rpudec.c][ffmpeg]: `2ec8998c3daf6aa31a4afec963bff9b5ecbfdee7`.

These are source observations, not execution results. FFmpeg's acknowledged
influence from dovi_tool, the patent and ETSI remains documented in 52a; they are
not independent votes. The following domains must not be collapsed.

### Sequence information and format — unresolved across editions/domains

Patent A.1.3 has a conditional sequence group. A.2.3 specifically requires
`rpu_format=0`, `vdr_seq_info_present_flag=0`, RPU profile 1 and level 0 for its
BDA Ultra-HD Blu-ray Option-A context. Rust `p8_default()` instead sets format 18
(`0x12`) and sequence information present. Its parser conditionally reads that
group; its validator is a separate operation. FFmpeg requires sequence information
and reports absent information as unsupported, citing lack of documentation/samples.

Both format 0 and 18 satisfy `(rpu_format & 0x700)==0`, so the same depth-group
branch can be entered. That does **not** make their version semantics equivalent:
patent Table A-2-1 identifies major 0/minor 0 as the described v1.0 architecture;
minor 1 falls in its reserved range. ETSI does not define these RPU fields.
No inspected erratum or version bridge resolves this difference. Do not relabel
format 18 as patent-conforming or sequence absence as universally invalid.

### Coefficient denominator — restrictions can coexist, not universal limits

- Patent A.2.3 gives fixed-point denominator 0..32. Its earlier **Table 2,
  Metadata Setup**, restricts metadata in that described context to at most 23.
  A general range and a narrower context restriction can both hold: 0..23 in
  their intersection. This is not proof that 24..32 is invalid in every context.
- ETSI 5.3.2 gives `EL_bit_depth + 5 .. 32`; normative Annex A.2.1–A.2.3 also
  imposes 0..23. Reading both constraints together yields **13..23 for 8-bit EL**
  and **15..23 for 10-bit EL**, where that EL parameter applies. Clause 5.2.2 and
  5.3.2 allow 8/10-bit inputs. A profile upper bound does not erase the general
  lower bound. These are derived CCM intersections, not normative RPU ranges.
- Rust `validate()` caps the stored denominator at 23 without the ETSI lower
  bound. FFmpeg's fixed-coefficient branch validates 13..32 before reading EL
  depth: it does not implement the depth-dependent CCM/profile intersection.
  For example, 14 with 10-bit EL and 24 pass that FFmpeg range check but do not
  satisfy the corresponding combined ETSI bounds. Full-parser success is not
  asserted. **23** is a shared comparison value, not proof of conformance.

For coefficient type 1, patent syntax omits the denominator and A.2.3 infers 0;
type 1 means IEEE-754 single precision, while 2/3 are reserved. Rust keeps the
unencoded stored field at its default 0 and computes a separate length of 32.
FFmpeg chooses an internal precision of 32. That internal representation is not
an encoded field and does not contradict denominator absence. ETSI supplies no
RPU coefficient-type switch to resolve modern parser behavior.

### Conditional fields, references and profile domains

Patent A.1.3 puts profile/level and sequence flag under type 2, coefficient
denominator under sequence-present/type 0, and depths/resampling/residual fields
under sequence-present and the format mask. DM-present and reuse flags follow
outside the sequence group; a prior ID follows only on reuse. The non-reuse
branch continues into current ID, mapping and partition fields. A prefix ending
before those is not the complete patent header or a complete RPU.

Modern parsers split upper bits of the encoded EL-depth value into extension
mapping IDs; the patent describes a depth value. FFmpeg names the three bits after
spatial resampling `dm_compression`; patent requires zero and Rust names them
`reserved_zero_3bits`. A zero value avoids that extension for a future comparison;
it does not establish equivalent nonzero semantics. ETSI cannot settle either
RPU extension. Do not transplant its byte-oriented DM Tables 2–5 into this header.

Patent A.2.3 gives prior-ID range 0..15 with history constraints; earlier Table 2
limits a present prior ID to at most 0. ID 0 is the narrow shared candidate, not
proof a reference exists. No freshness, reset, bitmap, fallback or return-code
expectation is established by this syntax comparison.

ETSI profiles 1/2/3 are signaled by `ccm_profile` **1/3/4**, respectively;
`ccm_level=0` denotes its level 1. Patent BDA RPU profile/level are 1/0. Rust
infers Dolby profiles 4/5/7/8 using header flags/depths; FFmpeg can use caller
configuration instead of inference. Numeric similarity supplies no mapping
between those namespaces, container profile/level or the module-private selector.

## Rights evidence for the stated private EU use

This is a source-based scope assessment, **not legal advice or a clearance opinion**.
Private does not necessarily mean non-commercial. The Member State, natural-person
status and non-commercial purpose have not been established; national law and
facts would matter if an exception is needed.

### Publisher permission and copyright

- PDF p. 2 explicitly provides a download route but reserves reproduction/use
  and alteration of the document to written ETSI permission. The
  [publisher download help][download] offers individual copies free of charge;
  the [ETSI IPR page][ipr] says standards are publicly available for consultation.
  Together these support downloading and reading this published copy, **not**
  republishing its tables/PDF or licensing them under this project's terms.
- The IPR page offers a copyright-licence request process for reproducing parts
  and says copyright authorization never implies a patent licence. This report
  uses authored analysis and clause references; captures stay ignored/local.
- The fetched [ETSI IPR Policy][policy] is Annex 6 of **ETSI Directives,
  12 December 2022**, not a verified 2017 policy. Clauses 9.2.1(c), 9.2.2 and
  definition 15(14) provide a possible limited software-evaluation/implementation
  route, with SOFTWARE including some data/stream definitions. It is therefore
  wrong to assume only executable code can qualify. But applicability to these
  particular 2017 GS tables, contribution provenance, historical terms and any
  exceptional undertaking were not verified. This is not the permission basis
  adopted here. Clause 9.2.4 explicitly grants no implied patent licence.

### EU copyright: distinguish documentation from programs

[Directive 2001/29/EC][infosoc], consolidated 2019-06-06, Article 5(2)(b) allows
Member States to provide private-copy exceptions for natural persons with
neither directly nor indirectly commercial ends, subject to fair compensation.
Article 5(3)(a) addresses teaching/scientific research with source attribution
and a justified non-commercial extent; Article 5(5) adds the normal-exploitation
and legitimate-interests limits. These are not an automatic EU-wide research
licence. Article 1(2)(a) preserves the separate computer-program regime.
The EUR-Lex consolidation itself is a documentation tool without legal effect;
no Member State's implementing law was assessed.

[Directive 2009/24/EC][software] Article 1(2) protects program expression, not
underlying ideas/principles including interfaces. Article 5(3) permits a person
entitled to use a program copy to observe/study/test during acts they are
entitled to perform. Article 6 separately permits indispensable interoperability
decompilation subject to lawful-use, unavailable-information, necessary-parts
and restricted-use/disclosure conditions; it is not a general copying exception.
Article 8 preserves other legal provisions, including patents, and voids contract
terms contrary to Article 6 or Article 5(2)/(3). None of this automatically licenses
ETSI prose/tables or establishes lawful acquisition of this module or Movist Pro.
No software study/decompilation/execution is authorized by this document review.

Independently stating functional facts is different from copying protected
expression. A later author should write original records/expectations and record
that derivation rather than transcribe a table or import parser fixtures. Not
every independently authored bit string necessarily needs a document licence;
this review does not determine the protection or national exception applicable
to a particular not-yet-authored record. If protected material must be reproduced,
record the applicable national basis or obtain permission before admission.

### Patents, redistribution and conformance remain separate

ETSI PDF p. 5 disclaims an IPR investigation or guarantee that all essential
rights are declared. Policy 6.1 seeks FRAND licensing undertakings; it is not
itself an executed licence or proof of no patents. No CCM-specific declaration
or European patent-family/status/claim search was completed.

[UPCA Article 27][upca] expressly excludes private **and non-commercial** acts
and experimental acts relating to the patented invention from patent effects.
That is relevant evidence, not a rule for every EU country/patent: applicability
to the territory, patent and acts here remains unestablished. A US patent
publication neither proves nor rules out enforceable European counterpart claims.
Private research should not be treated as commercial distribution, but neither
should this unspecified EU location be treated as blanket patent clearance.

No third-party document, fixture or media redistribution is needed or approved.
Open-source parser copyright licences do not settle vendor-fixture provenance or
patent rights. No inspected source grants Dolby certification, trademark use or
conformance status; agreement with either parser would not establish those.

## Bounded next-work recommendation — not authorization

1. Keep ETSI 5.3.2/Annex A as a **CM semantic comparator**, not a header oracle.
   Select patent A.1.3/A.2.3 only for explicitly disclosure-specific syntax claims.
2. If separately selected, retain 52a's ceiling of four locally authored
   projections: fixed prefix, sequence-present fixed coefficient, floating
   coefficient with denominator absent, and reuse ID 0. Use the narrow common
   values (for example denominator 23 and zero extension bits), not unresolved
   boundary cases. Sequence-present records test patent-table grammar only:
   they must not claim the patent's BDA constraints or modern profile conformance.
   Format, profile, exact ending bit and all conditional fields still need review.
3. Before admission, record the private-use/author identity, lawful source,
   exact functional derivation and whether any protected expression is copied.
   If relying on an exception, identify the Member State and relevant conditions;
   if essential rights remain unknown, admission stays blocked. Do not require
   public redistribution rights for a corpus that will remain private.
4. Obtain the independent second derivation required by juv. Mark completeness,
   framing/CRC, full validity, state behavior and vendor results **unknown**.
   Syntax projections are not full-wrapper inputs. No automatic step 2 follows
   this report, and no device work is part of the recommendation.

## Evidence and checks

Ignored `artifacts/dzh/evidence/source-manifest.json` binds publisher URLs,
local capture UTC, byte counts, SHA-256s, representations, tools and derivative
parents. Originals: `gs_ccm001v010101p.pdf` and `etsi-ipr-policy.pdf`; no archive
container/member applies. Policy PDF SHA-256:
`91311de5bf3d1052c96cf30672aa2a1e6c5e9bb645a3e7d1564574f2438807d6`.

Installed Poppler 25.10.0 produced layout text and page 13/35 renders inspected
for denominator/profile constraints; rendering logged a fontconfig warning but
text was readable. These derivative hashes are not original-PDF hashes.
52a's patent/header/FFmpeg/origin capture hashes were rechecked against its
manifest, not silently replaced with current upstream versions.

Search/fetch used `agnt web-search` then `agnt web-fetch`; PDF bytes used curl.
EUR-Lex HTTP helper attempts returned empty 202 responses, so official text was
read in the browser instead. Full DOM-text captures, proof frames and audited
checklist are retained; they are not original HTTP/PDF bytes. Exact browser
engine version was not exposed. The helper has no version subcommand; its local
entrypoint hash is recorded. Read-only doctor reported no failures after access
problems. Failed/empty captures are not cited as substantive evidence.

Source assertions, documentation checks, peer review and baseline/final project
matrix results are recorded locally and in Bead closeout. The matrix tests
scaffolding and synthetic CRC fixtures, not RPU behavior, rights or video output.

[etsi]: https://www.etsi.org/deliver/etsi_gs/CCM/001_099/001/01.01.01_60/gs_ccm001v010101p.pdf
[patent]: https://patents.google.com/patent/US10701399B2/en
[rust]: https://raw.githubusercontent.com/quietvoid/dovi_tool/614c816b6446dcd1dbaf433403d499a6026fbb5a/dolby_vision/src/rpu/rpu_data_header.rs
[ffmpeg]: https://raw.githubusercontent.com/FFmpeg/FFmpeg/2ec8998c3daf6aa31a4afec963bff9b5ecbfdee7/libavcodec/dovi_rpudec.c
[download]: https://portal.etsi.org/webapp/EWP/Help.asp
[ipr]: https://www.etsi.org/resources/intellectual-property-rights/
[policy]: https://www.etsi.org/images/files/IPR/etsi-ipr-policy.pdf
[infosoc]: https://eur-lex.europa.eu/eli/dir/2001/029
[software]: https://eur-lex.europa.eu/eli/dir/2009/24/oj/eng
[upca]: https://www.epo.org/en/legal/up-upc/2022/upca_27.html
