# BDA omitted-sequence source follow-up

Bead: `dovi-ko-reverse-eng-432`. Research: 2026-10-14 UTC.
**Result: HEVC descriptor/ending definitions verified; BDA candidate still blocked.**
No complete RPU was generated or admitted. This closes a bounded source pass,
not the source, corpus, harness or execution gates.

## Domain and bounded result

Retain the [lda selection](lda-complete-input-blocker.md): US10701399B2,
published 2020-06-30, Annex A plus Table 2, BDA Option-A, format 0,
self-contained non-reuse/IDR, no external sequence state. No modern format 18,
sequence-present table-only candidate, parser default or silent domain switch.
The patent capture was rehashed against lda's pinned SHA-256.

The pass searched for the named July 2015 BDA white paper, the absent coefficient
rule and the exact ISO/HEVC references; inspected relevant BDA public catalog
and access pages; inspected a user-located white-paper PDF and the official
H.265 October 2014 PDF. Empty searches, denied fetches and discovery-only leads
remain private evidence, not proof that a rule does not exist.

### Reference [9]: white paper is not the missing clause

The local PDF identifies itself as *Audio Visual Application Format Specifications
for BD-ROM Version 3.0*, July 2015, 49 PDF pages. Section 2.2.3.3.5.2, printed
page 17, describes Dolby Vision as a base stream plus HEVC enhancement stream
with embedded metadata, 12-bit combined output and 1920×1080 enhancement layer.
Those overview properties do **not** define an absent `coefficient_data_type`,
assign `vdr_bit_depth_minus8`, or specify `el_spatial_resampling_filter_flag`.
Neither requested RPU identifier nor coefficient/resampling terminology was
found in the extracted text. Relevant overview/format sections supply no located
RPU inference rule; this is a bounded inspection, not a universal absence claim
or an independent facsimile/layout validation.

The [BDA ROM4 catalog][bda-rom4] identifies Ultra HD and lists Part 3 Audio Visual
Basic Specifications v3.2, December 2017. Its [ROM3 catalog][bda-rom3] instead
describes the 2009 3D format and Part 3 v2.5. Thus the white paper's **Part 3 v3.0**
must not be confused with **ROM Format Version 3**, nor replaced silently by
v3.2. The [study-access page][bda-access] describes a restricted Information
Agreement and printed current books, not a publicly inspected applicable clause.
No agreement, payment, account creation or access-control bypass was attempted.

**Residual first blocker:** obtain an authoritative, edition-applicable clause
or erratum assigning `coefficient_data_type` when
`vdr_seq_info_present_flag=0`, plus required omitted reconstructed-depth and
EL-resampling context. The first unestablished encoding choice remains bit 102
of lda's chosen path. Absent denominator inference zero does not infer type.
The corrected later DM count remains **513**, not the original 613; lda's
original derivation and correction are unchanged.

### Reference [3]: exact HEVC edition inspected

The [ITU edition page][hevc] identifies H.265 (10/2014), approved 2014-10-29,
now superseded, with a freely available English PDF. The acquired PDF's title
and history identify that edition; no newer edition was substituted.

| Clause | Established definition and bounded consequence |
| --- | --- |
| 7.2, printed pp. 31–33 | `u(n)` is unsigned MSB-first; `i(n)` is two's-complement MSB-first. `ue(v)`/`se(v)` use left-bit-first order. Reading zero bits returns zero without advancing. |
| 9.2.1–9.2.2, pp. 182–184 | With `k` leading zeros, `codeNum = 2^k - 1 + suffix(k)`. Unsigned value equals `codeNum`; signed mapping orders values 0, +1, −1, +2, −2, … . |
| 7.3.2.11 and 7.4.3.11, pp. 40 and 84 | RBSP trailing syntax is one stop bit equal to 1, then zero bits until byte alignment. It is not arbitrary storage fill. |

Combined with patent A.1.1/A.1.2's outer zero alignment before its 32-bit CRC,
these definitions imply a trailing `0x80` octet **if that complete RBSP is
constructed**. This resolves the ending rule, not the missing payload, CRC value,
total length or backing. NAL headers, start codes, emulation prevention,
transport/wrapper framing and accessible storage remain separate. No extra
CABAC padding is imported into the patent RPU syntax.

### Reference [10]: CRC model still unverified

The ISO catalog fetch returned HTTP 403. The [IEC co-publisher catalog][iec]
confirms ISO/IEC 13818-1:2013, edition 4.0, publication 2013-05-23, withdrawn
2015-06-26, but supplies no inspected Annex A model. No paid copy, third-party
sample PDF or different edition was acquired as a substitute.

Patent A.2.2 establishes polynomial `0x04c11db7` (leading term implicit), coverage
of header/payload/outer alignment excluding the CRC and outer trailing syntax,
and a `u(32)` CRC field. HEVC now establishes that field's MSB-first unsigned
serialization. **Initialization, input processing/reflection, finalization and
mapping of the Annex A register/remainder to that integer remain unverified.**
No numerical CRC or complete CRC-byte sequence is asserted.

## Provenance, rights and verification

Private root: `artifacts/dovi-ko-reverse-eng-432/oracle/`. Source files and
capture logs are in `originals/`; extracted text, manifest, checks and review
are in `derivatives/`. Nothing from that root enters Git.

| Artifact | Provenance and SHA-256 |
| --- | --- |
| `originals/BD-ROM_Part3_V3.0_WhitePaper_150724.pdf` | User directed inspection of `~/Downloads/`; copied locally 2026-10-14 around 03:36:58 UTC. 1,809,124 bytes; `55d2cda11a2f91373062da9e4b1efa0febbf649e5f7c13819744b94bcadbfabd`. Original retrieval time/source not independently established; matching search/mirror URL is a lead, not authenticated origin. |
| `originals/T-REC-H.265-201410-S-PDF-E.pdf` | [Official ITU download][hevc-pdf], HTTP 200, `application/pdf`, 9,780,810 bytes; retrieval started 2026-10-14T03:37:23Z. `9e44130dc3392f2f623f77412465c7acb1e281b50c1bf808b0c4d0e0030887a8`. |

Approval `dovi-ko-reverse-eng-g9s` covered two named document PDFs and local text
extraction, at most 20 MiB each. Browser retrieval did not yield verified saved
artifacts; its ITU gate rejected the download. The user then explicitly requested
`curl`; the bounded public ITU request succeeded without an HTTP denial or login.
Browser proof checklist remained unfulfilled; filesystem hashes and curl logs,
not screenshots, establish the retained files. Poppler `pdftotext` 25.10.0 with
`-layout` produced the text derivatives. Manifest records hashes, sizes, parents,
URLs, local capture times, commands and tool identities. HTML/search files are
helper output, not necessarily original response bytes.

The white paper's publication notice reserves use/copy/distribution and describes
product licensing. Its public availability or user-supplied location is not a
permission grant. User-authorized private EU functional research remains the
stated purpose; source captures stay separate from authored findings. Member
State, applicable exception/permission and patent clearance remain unestablished.
No protected prose/tables enter a corpus or public license; any future required
copying, sharing or candidate admission needs a concrete lawful-use basis first.
The access-page agreement was not accepted and is not represented as binding us.

Source/hash/claim/link checks, scoped peer review and the full project matrix are
recorded privately and in Bead closeout. Existing five synthetic kernel-CRC tests
do not verify RPU CRC. No generator, parser, new dependency or candidate was
created; independent candidate derivation and width/length/padding/CRC-corruption
tests were **not applicable, not passed**. No vendor code, firmware, media,
module, app, harness, device, mounting, flashing, push or remote-change work.

## Stop and next decision

Stop this BDA route pending a **lawfully supplied applicable omitted-sequence
clause/erratum and ISO/IEC 13818-1:2013 Annex A**, or explicit selection of another
sufficiently documented domain. Supplied material must permit the intended
analysis and any proposed sharing; do not send restricted material to a peer
without that basis. No more speculative search or automatic harness follow-up.
Research completion is not candidate admission or execution authorization.

[bda-rom4]: https://blu-raydisc.info/format-spec/rom4-spec.php
[bda-rom3]: https://blu-raydisc.info/format-spec/rom3-spec.php
[bda-access]: https://blu-raydisc.info/format-spec/study-eval-how-to.php
[hevc]: https://www.itu.int/rec/T-REC-H.265-201410-S/en
[hevc-pdf]: https://www.itu.int/rec/dologin_pub.asp?lang=s&id=T-REC-H.265-201410-S!!PDF-E&type=items
[iec]: https://webstore.iec.ch/en/publication/9817
