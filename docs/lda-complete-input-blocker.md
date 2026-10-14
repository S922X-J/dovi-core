# Complete-input evidence audit

Bead: `dovi-ko-reverse-eng-lda`. Research: 2026-10-14 UTC.
**Result: precise evidence blocker; no complete RPU generated or admitted.**
Research closure does not open corpus, harness or execution gates.

## Selected domain and decision

This audit selects [US10701399B2][patent], published 2020-06-30, Annex A
**with its BDA Ultra-HD Blu-ray Option-A restrictions and Table 2**. It attempts
one self-contained, non-reuse record for an instantaneous decoding refresh
picture, one spatial partition and one mapping segment per component. No prior
RPU or external sequence state is supplied. This is not a claim of minimum size.

The intended representation is `rpu_data_rbsp()`: from `rpu_type` through the
required trailing syntax. NAL headers, start codes, RPU prefixes, emulation
prevention, transport packets, wrapper framing and physical backing are separate.
No transport transform or vendor-wrapper input is admitted.

**Blocking fact:** A.1.3 places `coefficient_data_type` inside sequence information;
A.2.3 requires that information to be absent for BDA. A.2.3 defines fixed-point
and floating-point types but supplies no absent-field assignment for this type.
Table 2's conditional coefficient restrictions do not supply that assignment.
At the first polynomial coefficient, Table A-1-6 needs it to choose between an
encoded signed integer part plus fractional bits and a direct 32-bit value.
The pinned capture therefore cannot uniquely justify the selected record's
required encoding. This is a bounded source gap, not proof that BDA defines no
such rule elsewhere or that complete RPUs are impossible.

A.2.3 **does** infer denominator zero when that field is absent. That rule cannot
infer the coefficient type. Importing the earlier projection's encoded denominator,
a parser default, prior state, or modern format 18 would change the evidence
basis. Setting sequence information present would leave the selected BDA domain.
None of these substitutions was made.

## Completeness audit

Exact chosen values, codewords, ranges and stop position remain private.
The complete conditional path was audited, including content after the blocker:

| Boundary | Established from the pinned source | Unresolved or excluded |
| --- | --- | --- |
| Header | Type/format/profile/level restrictions; absent sequence group; present DM; chosen non-reuse/current-ID, mapping descriptors, differential pivots, NLQ method and partition fields | No hidden zero-valued encoding for omitted sequence fields; coefficient type has no located inference |
| Omitted sequence state | BDA fixes BL/EL depths, normalization, residual-enable and several filter values; full-range and denominator have explicit absence rules | Reconstructed depth and EL resampling are not uniquely assigned; DM signal depth is not an explicit sequence-state inference |
| References | Non-reuse needs no previous RPU; first/only partition has no previous-partition mapping or NLQ predictors (A.2.4.1/.3) | No runtime reset, freshness, bitmap or vendor-return claim |
| Mapping | Selected polynomial branch requires two coefficients for each component; no interpolation, MMR or predictor-index fields | Coefficient representation prevents a unique continuation |
| NLQ | Residual-enabled path requires per-component offset, maximum, linear-deadzone slope and threshold; Table A-1-4 calls NLQ after mapping | Coefficient type also controls NLQ representation; no residual-disable shortcut |
| DM | BDA requires DM despite A.3's general statement that reconstruction need not process it. Table A-3-1 includes IDs/scene, both matrices, offsets, EOTF/parameters, signal fields, source fields and extension count | Semantic defaults do not permit omitting present fields. Selected zero extension count excludes internal DM alignment and extension blocks; absolute DM offset remains unresolved |
| Outer alignment | A.1.2/A.2.2 require zero alignment after payload/DM and before CRC | Exact bit count depends on unresolved payload |
| CRC | `u(32)`; polynomial corresponds to `0x04c11db7` with leading term implicit; coverage includes header, payload and outer alignment, excluding CRC and outer trailing syntax | Generation model is delegated to ISO/IEC 13818-1:2013 Annex A, reference [10]. Initialization, processing/reflection, finalization and remainder serialization were not verified; no CRC value computed |
| Ending | A.1.1 requires `rbsp_trailing_bits()` after `rpu_data()` | H.265 October 2014, reference [3], supplies external descriptor/trailing definitions not reproduced here. No final byte, total length, storage fill or accessible backing selected |

The audit uses declared MSB-first and conventional unsigned Exp-Golomb notation
for its known prefix. That notation is not substituted for verification of the
cited signed descriptors, complete serialization or trailing-bit rules. The
patent's separate HDMI packet discussion does not establish this RBSP's framing.

## Independent derivation and discrepancy resolution

Parent inputs and derivation were saved before a cold second-author request.
The second author received the same complete pinned patent text and declared
inputs, not first-author expectations, bytes, parser output or module-derived
vectors. It had no tools or ambient repository context.

Both derivations agree on every known prefix field/codeword/range, the first
unresolved encoding choice, required later groups and unresolved CRC/ending.
The second derivation caught one parent arithmetic error in the later DM-group
length. Re-addition against Table A-3-1 resolved it; the original and explicit
correction are retained. No bytes or CRC had been produced from the wrong count.
This is not a zero-discrepancy result.

Parent: `openai-codex/gpt-6-astra`, session
`01a13865-1116-752d-8ba3-acba162a4ef0`.
Second author: same model family, child
`01a13869-1328-73c9-9546-6025ee65b60c`, invocation
`99c91313-8c04-4c74-b874-86828a3de320`.
Independence is procedural, not model diversity or independent normative authority.
Parent recovery read juv's historical examples; none supplied these expectations
or entered the cold packet. No open-source parser or vendor code was executed.

## Evidence, rights and checks

Source: existing helper-normalized capture, not original HTML or a patent
facsimile: `artifacts/52a/evidence/patent.txt`, 151,614 bytes, SHA-256
`7edc37d89897582cd6c99f80d2d2ff07e181bb434c5c81f290414824f104d34a`,
captured 2026-10-14T01:20:46.799683+00:00. It was rehashed before derivation.
No new download occurred; normalization/layout fidelity was not independently
checked against a facsimile. References [3], [9] and [10] were identified from
its bibliography, not fetched or treated as inspected clauses.

Private evidence root: `artifacts/dovi-ko-reverse-eng-lda/oracle/`.
`originals/` retains the source copy, declared inputs, parent derivation and blind
packet. `derivatives/` retains the exact invoked packet, second derivation,
comparison/correction, provenance hashes/sizes/parents/tools/commands and
review/check evidence. No private expected-field records or captures enter Git.

User-authorized private EU research supports this independently authored
functional analysis. Source captures remain separate private evidence, not
copied into a corpus or relicensed. Member State and noncommercial status remain
unspecified. No concrete act in this audit required reliance on an unestablished
national exception; this is not patent clearance, legal advice, redistribution
permission or Dolby conformance. The [dzh rights boundary](dzh-etsi-applicability.md)
remains unchanged.

Source/hash, literal derivation-comparison and arithmetic checks were performed.
No RPU generator/parser, binary record, CRC implementation or dependency was
added. Wrong-width/length/padding and CRC-corruption corpus tests are therefore
**not applicable, not passed**; they remain required before future generation
or admission. Project matrix and scoped peer-review evidence are retained in
private logs and Bead closeout. Existing synthetic kernel-CRC tests do not test
RPU CRC or complete-input validity.

## Bounded next action; gates unchanged

Obtain one authoritative, edition-applicable clause or erratum defining
`coefficient_data_type` and required unencoded sequence context when BDA
`vdr_seq_info_present_flag=0`. Patent reference [9], the July 2015 BDA BD-ROM
v3.0 white paper, is a named lead, **not evidence that it supplies the missing
rule**. A supplied lawful clause is also suitable. If this first gap resolves,
verify reference [10]'s CRC model and reference [3]'s descriptor/trailing rules
before completing the derivation. An out-of-band parameter contract or another
domain needs deliberate selection, not silent defaults.

The [qzh projections](qzh-private-syntax-projections.md) remain narrow header
syntax evidence; no full-RPU candidate was added. The [juv contract](juv-oracle-harness.md)
remains specification-only with execution blocked. No harness/replacement work,
app inspection, vendor execution, module loading, mounting, flashing, device
connection, push or remote change occurred. Device preservation remains mandatory.
No automatic harness step follows this research result.

[patent]: https://patents.google.com/patent/US10701399B2/en
