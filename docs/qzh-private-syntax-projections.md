# Private independent header syntax projections

Bead: `dovi-ko-reverse-eng-qzh`. Authored: 2026-10-14 UTC.
**Status: four private syntax-only records admitted; full-RPU admission and execution blocked.**

## Result and scope

Four locally authored records now support named field encodings and boundaries
from [US10701399B2][patent], A.1.3 Table A-1-3 and A.2.3. A blind second
derivation agrees on every included value, field position, codeword, endpoint
and stored byte. These are **patent-table grammar projections**, not a current
Dolby specification, conformance corpus, complete RPU or vendor-runtime oracle.
No private bytes or expected-field records are published in this repository.

| Record | Covered claim | Boundary |
| --- | --- | --- |
| Fixed prefix | Fixed-width fields through RPU level | Stops before sequence flag; not a complete header |
| Sequence-present fixed coefficient | Conditional denominator and depth/resampling fields through reuse flag | Stops before current-ID/mapping branch; not BDA-conforming |
| Floating coefficient | Encoded denominator is absent; later fields move accordingly | Semantic inferred denominator is separate; no encoded precision field added |
| Reuse | Prior identifier syntax through the chosen reference ID | Reaches the selected header branch's end, but reference availability/history remains unknown |

All record values, half-open bit ranges, codewords, exact last-bit index/value,
logical bit lengths, byte lengths, storage fill and hashes remain private under
`artifacts/dovi-ko-reverse-eng-qzh/oracle/`. Bit zero is the start of `rpu_type`,
after transport/prefix removal, not a wrapper/file-framing offset. Fields use
MSB-first representation and conventional unsigned Exp-Golomb encoding.

Only the final partial octet receives zero storage fill. That fill is **outside
logical syntax**, not RBSP trailing bits, patent alignment or proof of padding
validity. There are no extra backing bytes. File extent therefore says nothing
about safe vendor-reader backing. None of these files is admitted to a wrapper.

## Source and applicability

The reused 52a capture is helper-normalized published text, not original HTML:
151,614 bytes, SHA-256
`7edc37d89897582cd6c99f80d2d2ff07e181bb434c5c81f290414824f104d34a`,
captured 2026-10-14T01:20:46.799683+00:00. Hash and size were rechecked before
generation. Both derivations used the same pinned syntax and semantics excerpts;
the exact packet is retained. No new source, binary or media download occurred.

The [dzh applicability review](dzh-etsi-applicability.md) remains controlling:

- Sequence-present cases exercise the table grammar, deliberately outside the
  patent's BDA requirement of absent sequence information. Patent format zero
  is not modern format 18; numeric profile labels do not establish mappings.
- The narrow shared fixed-denominator candidate avoids disputed range edges.
  This is not a full validity decision. Floating type omits the denominator;
  A.2.3's inferred zero and a parser's internal precision are not wire fields.
- Zero reserved/extension values avoid unresolved modern extensions; they do
  not establish semantic equivalence across versions.
- The narrow prior-ID candidate does not prove a prior record exists or predict
  freshness, reset, fallback, bitmap behavior or return codes.
- ETSI GS CCM 001 V1.1.1 (2017-02), 5.3.2 and Annex A, remains a CM semantic
  comparator only. Its pinned PDF hash was rechecked, not used as wire grammar.

## Derivation and private-use basis

The user authorized private EU research and independently authored functional
records. Selected inputs and expectations use published functional facts, not
copied document prose/tables, software, imported fixtures or media. No concrete
record-generation step identified here requires reproducing protected expression
or relying on a national exception. Source excerpts remain private evidence,
separate from generated records; they are not relicensed or redistributed.
This limited authoring basis is **not a legal-clearance opinion**. Member State
and noncommercial status remain unspecified; patent applicability, rights for
other copied expression, public redistribution and conformance remain unestablished.

Parent author: OpenAI `gpt-6-astra`, Pi session
`01a1384f-525e-762d-aa4a-6d0fa5b0f726`, acting for the private user.
Second author: `openai-codex/gpt-6-astra`, cold one-shot child
`01a13852-cb4e-72d8-a058-c0ba5b3f960a`; invocation
`14be9de6-75e6-476e-957b-59bdc338a7c5`.

Inputs and parent field/codeword derivation were saved before the successful
second-author request. The cold packet contained only pinned source excerpts,
declared field values/stops and scope/storage conventions—not first-author
positions, bytes, expectations, parser output or module-derived vectors.
The child had no tools or ambient repository context. Comparison found **zero
discrepancies**. Agreement is procedural independence from first-author outputs,
not model-family diversity or independent normative authority.

Parent recovery necessarily read juv's historical module-derived examples;
they were not used to author these expectations. The second author received
none of them. Neither `dovi_tool`, FFmpeg nor vendor code was executed. Their
related ancestry is not counted as another independent check.

## Reproducibility and checks

Private evidence layout:

- `originals/inputs.json`: chosen values, source pin, domain and private-use basis.
- `originals/parent-derivation.json`: manually authored positions/codewords before
  second-author output; `originals/blind-packet.txt`: exact cold request.
- `derivatives/blind-delegated.json` and `blind.json`: retained invocation identity,
  raw response and extracted second derivation.
- `originals/projection.py`, `test_projection.py`, `reproduce.py`, `seal.py`:
  local literal-bit packing/comparison, tests, reproduction and provenance.
  No general parser, new dependency or production interface was added.
- `derivatives/records.json` and four `.bin` files: expectations and storage bytes.
  Expected-record aggregate SHA-256:
  `e815aad807b66775c087441a13cd5eceb07502bfaabc8ffc2c2130a6a6e9e4f1`.
- `derivatives/provenance.json`: source/parent/output hashes and sizes, local UTC
  timestamps, author/reviewer identities, tools, commands and derivation graph.
  Originals remain separate from generated derivatives; no archive/member applies.

From repository root, with private evidence present:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s artifacts/dovi-ko-reverse-eng-qzh/oracle/originals -v
PYTHONDONTWRITEBYTECODE=1 python3 artifacts/dovi-ko-reverse-eng-qzh/oracle/originals/reproduce.py
python3 artifacts/dovi-ko-reverse-eng-qzh/oracle/originals/seal.py
```

Four focused tests passed after observed stub failures. Checks cover wrong field
width/gap/codeword, endpoint/fill/backing metadata, truncation, extra bytes,
nonzero storage fill and a self-consistent wrong-width candidate compared against
an independent expectation. Reproduction matched all four second derivations
and rejected **186 corruption probes**, including every logical single-bit flip
and an inserted floating denominator. Corruptions stay transient; only four
records are admitted. This is not merely parser/writer self-round-trip agreement.

Project baseline passed all documented checks and five synthetic CRC-reader
tests. Final matrix, source/document checks and peer review are retained in
private logs and Bead closeout; project checks establish tooling consistency,
not format conformance, legal clearance or video correctness.
Two rejected subagent argument combinations caused no child execution; read-only
`agnt doctor --json` then reported zero failures and two warnings (unverified
Beads database health and generic verification prerequisites). No environment
repair was attempted; the actual project matrix was available and passed.

## Gates unchanged

Full-RPU validity, framing, CRC, payload, EOS, runtime state, vendor returns,
output lengths/bytes, FEL and hardware behavior remain unknown/not asserted.
The [juv admission/execution contract](juv-oracle-harness.md) is unchanged:
these narrow syntax records do not open its full-wrapper corpus or execution
gates. No harness/replacement implementation, application inspection, vendor
execution, module loading, mounting, flashing, device connection, push or remote
change occurred. Device preservation remains mandatory.

Next work needs human selection of a bounded follow-up. No harness work or
execution starts automatically after this syntax-only admission.

[patent]: https://patents.google.com/patent/US10701399B2/en
