# Explicit libdovi domain and provisional CRC basis

Bead: `dovi-ko-reverse-eng-ved`. Source inspection: 2026-10-14 UTC.
**Result: adopt a pinned implementation-based domain for the next candidate audit.**
No candidate, parser, generator or runtime result is delivered. This deliberately
changes the evidence basis; it does not resolve the historical BDA source gaps.

## Decision and authority

Use quietvoid `dolby_vision` (libdovi) **3.4.0**, in dovi_tool **2.3.4**, commit
`614c816b6446dcd1dbaf433403d499a6026fbb5a`. The fetched commit API and pinned
manifests establish these identities. Read source, not binaries or sample media.
The upstream [MIT license][license] covers software subject to its notice terms;
it is not Dolby certification, a fixture-rights audit or patent clearance.

The user explicitly selected implementation-based research and provisional use
of supplied **ISO/IEC 13818-1:2000**, second edition, Annex A. Equivalence to the
patent's cited **2013** edition remains **unverified**. The [432 report](432-bda-source-gaps.md)
and [lda report](lda-complete-input-blocker.md) retain their patent BDA format-0,
sequence-absent investigation unchanged, including the **513**, not 613, DM-count
correction. Do not reuse their bit offsets or lengths in this new grammar.

This domain is independent of the module's private vectors, not independent of
libdovi's implementation choices. Source history was not exhaustively audited
for module influence. Agreement with FFmpeg, which credits dovi_tool, would not
supply an independent normative oracle. Source acceptance predictions below are
static inferences, not observed parser executions or complete conformance claims.

## Selected subset

Choose one fresh, self-contained, non-reuse **format 18, inferred profile 7** RPU,
with explicit sequence information, residuals enabled, full uncompressed DM,
and no external reference state. Here profile 7 is libdovi's inferred label;
wire `vdr_rpu_profile` is **1**, not 7.

| Header group | Explicit selection | Source basis |
| --- | --- | --- |
| Type / format / wire profile / level | `2 / 18 / 1 / 0` | `parse`: 6/11/4/4 bits; format 18 enters the `(format & 0x700)==0` branch |
| Sequence presence | `true` | Encodes coefficient, normalization, range, depths and resampling context instead of borrowing absent-field defaults |
| Chroma explicit filter / coefficient type / denominator | `false / 0 / 23` | Fixed-point branch; denominator is `ue(v)`, fractional width 23. Deliberate bounded choices, not BDA inferences |
| Normalization / BL full range | `1 / false` | Explicit 2-bit value and 1-bit flag |
| BL / EL / reconstructed depth minus 8 | `2 / 2 / 4` | 10/10/12-bit selection; EL depth code also packs extension mapping in higher bits, selected zero here |
| Spatial filter / reserved bits / EL spatial filter / residual-disable | `false / 0 / true / false` | EL filter true + residual-disable false + reconstructed minus8=4 are essential to `get_dovi_profile()==7` |
| DM present / reuse | `true / false` | Full mapping and DM required by this subset; no previous-ID field |

The [header source][header] creates a zero-initialized `Default`, not a
`p8_default()` object. It fills sequence fields only if sequence info is present.
`read_rpu_data` then immediately validates the header. With sequence info absent,
BL/EL minus8 remain zero and fail required value 2; there is no inherited sequence
state in this path. This avoids, rather than solves, BDA's omitted-field problem.

`p8_default()` uses many values above but **EL spatial filter=false and
residual-disable=true**. It describes profile-8 generation, not FEL. In the
inspected generation dispatch, `GenerateProfile` offers 5, 8.1 and 8.4, not 7.
`Profile7::dm_data()` delegates to `Profile81::dm_data()` only: shared DM matrices
do not supply a profile-7 header, FEL mapping or FEL NLQ parameters. `default_pq`
sets EOTF 65535, signal depth 12, full-range indicator 1 and source diagonal 42;
these are constructor values, not permission to omit encoded DM fields.

### Mapping, NLQ and DM requirements

Use one mapping piece per component, one spatial partition, polynomial mapping
with order-minus1=0 and interpolation=false. Select mapping color space/chroma
format zero. Current RPU ID, pivots, polynomial coefficients and all NLQ/DM
values must be frozen and justified in the next separately scoped candidate
work; this report intentionally supplies no complete input assignment.

| Boundary | Inspected implementation rule | Selected restriction / next proof |
| --- | --- | --- |
| Mapping header | Three `ue(v)` IDs/descriptors; per component `num_pivots_minus2`, then BL-depth-width pivot values | Zero pieces-minus-one (`num_pivots_minus2=0`), two 10-bit pivot entries each; derive their meaning/values explicitly, not from a profile-8 no-op constructor |
| Residual header | Low-format branch with residual enabled reads 3-bit NLQ method, requires 0 (linear deadzone), then two BL-width NLQ pivot entries | `nlq_num_pivots_minus2=0` is assigned by the parser, not an encoded field. Profile-7 validation requires the two entries sum to 1023 |
| Partitions and mapping payload | Reads X/Y partition-minus1 values, but the subsequent mapping loops are component/piece loops, not partition reconstruction | Select both zero; no multi-partition claim. Each polynomial piece has two signed Exp-Golomb integer coefficients, each followed by 23 fractional bits |
| NLQ | One significant pivot; per component 10-bit offset, maximum integer/fraction, linear-deadzone slope integer/fraction and threshold integer/fraction | Integers are unsigned Exp-Golomb here, fractions 23 bits. Select every value explicitly; do not import MEL constants |
| FEL/MEL label | `is_mel` recognizes offsets 0, maximum integers 1, and every other NLQ entry 0; any other NLQ pattern is labeled FEL | Require a justified non-MEL pattern for the later candidate. Changing an arbitrary bit to obtain FEL label proves no useful residual reconstruction or rendered FEL contribution |
| DM body | `reserved_zero_3bits==1` selects compressed DM; otherwise three `ue(v)` IDs/scene fields, two 9×16-bit signed matrices, 3×32-bit offsets, EOTF/parameters, signal fields and source fields | Reserved bits zero; full body. Validate affected ID≤15, signal depth 8..16, EOTF=65535 when all three EOTF parameters are zero. Freeze all fields, not only nonzero defaults |
| CM v2.9 extension group | Always reads extension count and then aligns to a byte, **even if count is zero** | Select zero blocks and zero alignment. Its validator tolerates no blocks; upstream comment distinguishes this from specification requirements. Not a normative CM claim |
| CM v4.0 detection | After v2.9, `vdr_dm_data_payload` attempts v4.0 if at least 56 bits remain, including CRC/ending | Select no v4.0 and no unknown remainder. Exactly CRC32+final byte (40 bits) must remain after aligned v2.9; prove this in the candidate ledger |

Primary paths: [mapping][mapping], [NLQ][nlq], [DM][dm],
[extension dispatch/alignment][extensions], [CM v2.9][cm29],
[profile 7 constructor][profile7], [profile 8.1 constructor][profile81],
[generation dispatch][generate]. Private captures also include CM v4.0 and all
source dependencies needed for the observations here.

## Framing, state and validation limits

The selected future representation is **unescaped libdovi RPU bytes**:
`0x19` prefix, explicit header/mapping/NLQ/DM, zero alignment, four CRC bytes,
then `0x80`; no opaque remainder or trailing storage zeroes. This is not the
historical patent `rpu_data_rbsp()` starting at `rpu_type`, nor a vendor DOVI
wrapper input. No bytes or total length are asserted here.

The [RPU entry source][rpu] separates `parse_rpu` from
`parse_unspec62_nalu`: only the latter removes emulation-prevention bytes.
`validated_trimmed_data` applies a 25-byte entry length check and recognized
prefix patterns. Internal `parse` checks a smaller seven-byte structural floor
after ignoring trailing zero bytes; neither number is a proved valid-RPU minimum.
HEVC NAL header `0x7c01`, start codes, emulation prevention, transport framing,
logical length and physical backing remain separate future gates. AV1 is excluded.

The parser validates zero alignment, reads CRC and final `0x80`, and retains
extra pre-CRC bits as `remaining`; it also remembers trailing zeroes. Our subset
forbids both permissive paths. The writer computes CRC after alignment; when
`modified=false` it also requires equality with stored CRC. A writer round trip
is not independent proof. Optional object members can be absent despite flags;
`validate()` alone is not a completeness checker for hand-built objects.

Reuse skips mapping parsing and preserves an ID, but this object path does not
resolve prior mappings or DM state. Compressed DM has an explicit state-related
FIXME. Exclude both. No freshness/reset, reference lifetime, bitmap or vendor
return claims follow from this self-contained selection.

Other limits: header validation checks level 0, BL/EL minus8=2, reconstructed
minus8≤6 and denominator≤23, but does not exhaustively enforce our format, flags,
reserved bits or semantic ranges. Mapping IDs 0/1 select polynomial/MMR;
polynomial order-minus1≤1 and MMR order-minus1≤2 are checked. Polynomial
interpolation calls `unimplemented!` in both parser and writer, not a recoverable
unsupported-result path. Unknown/disallowed extension levels fail. We exclude
interpolation, MMR, floating coefficients, extension mappings, multiple pieces,
multiple partitions and metadata extension blocks. These exclusions bound this
study, not all features supported by libdovi. No untrusted-input safety audit or
third-party execution authorization follows from source inspection.

## Provisional CRC model and serialization

Supplied `~/Downloads/iso13818-1.pdf` was copied locally, not downloaded:
1,641,793 bytes, SHA-256
`cb15f0efa52260317449abfd6e845f0c801b11606c3d2534797641830431f97b`.
Title identifies second edition, 2000-12-01. Printed page **97** is PDF page
**115**. Both extracted text and rendered **Figure A.1** were inspected.
The diagram shows input XOR z(31) feeding z(0) and polynomial taps, with stage
flow toward z(31); omitted middle stages are specified by the adjacent text.

Adopt the following model provisionally, not as verified ISO 2013 text:

- Register width 32, each stage initialized to 1 (`0xffffffff`).
- Polynomial exponents 32, 26, 23, 22, 16, 12, 11, 10, 8, 7, 5, 4, 2, 1, 0;
  leading term omitted gives `0x04c11db7`.
- Input bytes processed MSB first; feedback is input bit XOR old z(31).
  Identify z(i) with register bit i: shift toward higher bits, inject feedback
  at the polynomial taps. No input/output reflection or final complement.
- After data **and four CRC bytes**, all stages must be zero.
- Encoder derivation: after the covered data, append current register bits
  z(31)…z(0). Each appended bit cancels the current high stage, leaving pure
  shifting; after 32 bits the register is zero. Thus serialize the uncomplemented
  register **most-significant byte first**, with no extra 32 zero clocks before
  taking the value. This is a derivation from the diagram, not a computed vector.

The pinned `rpu/mod.rs` selects `Crc<u32, Table<16>>` with `CRC_32_MPEG_2`.
Upstream `Cargo.lock` resolves **crc 3.4.0 / crc-catalog 2.5.0**; their versioned
[source definition][crc-algorithm] gives width=32, poly=`0x04c11db7`,
init=`0xffffffff`, refin=false, refout=false, xorout=0, residue=0.
Its published check value `0x0376e6e7` was inspected, **not locally tested**.
The [crc implementation][crc-source] performs init/update/finalize with these
parameters. This matches the provisional model by source inspection; no crate
was installed, compiled or executed.

In libdovi, coverage begins **after prefix `0x19`**, includes header, payload and
alignment, and ends before the four CRC bytes and final byte. Its reader/writer
use 32-bit CRC fields. Locked **bitvec_helpers 4.0.2** [reader][bit-reader] and
[writer][bit-writer] use `BigEndian` bitstream-io (locked 4.10.0), establishing
MSB-first serialization in this implementation. The already inspected H.265
October 2014 descriptors/trailing definitions remain corroborating notation,
not authority to silently combine the old patent and new implementation grammars.

## Provenance, rights and verification boundary

Private root: `artifacts/dovi-ko-reverse-eng-ved/oracle/`. `originals/` holds
helper source captures and the supplied PDF; `derivatives/` holds body-only
source text, PDF text/render, method, provenance, checks and review evidence.
The manifest records URL/member path, capture UTC, size, SHA-256, commands and
tool identities. Helper headers/HTML normalization are distinguished from source
bodies; hashes identify captured representations, not authenticated release
archives. Initial helper truncation was detected and affected source captures
refetched with a larger explicit limit before analysis. Failed dependency URL
leads and their successful replacement paths are recorded, not cited as evidence.

MIT notices remain with libdovi captures; crc/crc-catalog advertise
MIT OR Apache-2.0, bitvec_helpers MIT. No source/corpus redistribution or project
relicensing occurs. Supplied ISO origin/retrieval history is unverified; its
copyright notice is not a public redistribution grant. Private EU purpose is
recorded; Member State, noncommercial status, national exception/permission and
patent clearance remain unestablished. Restricted source is not sent to peers;
review uses authored findings and permitted MIT source evidence.

Baseline/final project matrix, source/hash/link checks and scoped peer review
are recorded privately and in Bead closeout. Existing five synthetic kernel-CRC
tests do **not** validate this RPU CRC. Candidate bit-width/length/padding and
CRC-corruption tests, blind byte derivation and actual parser acceptance were
**not performed**: no candidate exists. No binary/media/module download, new
dependency, vendor execution, app inspection, harness, device, mount/flash,
push or remote change occurred.

## Smallest next gate

Separately scope **one private independently annotated candidate** in precisely
this subset, not a general parser or harness:

1. Freeze all field values and lawful-use/provenance rationale, including a
   justified non-MEL NLQ choice, DM values, differential pivot interpretation,
   representation, exclusions and dependency descriptor semantics.
2. Derive each conditional field/codeword/range, both alignments, complete DM,
   CRC coverage/value/byte order and ending. Require no unknown remainder,
   no CM v4.0 detection, no reuse/compressed state and no unexplained bytes.
3. Obtain a cold second derivation from the pinned source contract and declared
   inputs only—not first-author bytes, parser output, vendor vectors or fixtures.
   Record shared-source/model limits and resolve discrepancies before admission.
4. Add focused independent checks for width, truncation, length, alignment,
   CRC corruption and ending; verify full coverage rather than only round trips.
   Source-derived expectations test this implementation-based subset, not BDA
   normative validity, rendered FEL or module equivalence.

Stop on unresolved field semantics, source conflict, rights issue or unsupported
path. Any libdovi/vendor execution, harness work or hardware experiment needs
its own scope and approval. Research closure starts none of them automatically.

[license]: https://raw.githubusercontent.com/quietvoid/dovi_tool/614c816b6446dcd1dbaf433403d499a6026fbb5a/dolby_vision/LICENSE
[header]: https://raw.githubusercontent.com/quietvoid/dovi_tool/614c816b6446dcd1dbaf433403d499a6026fbb5a/dolby_vision/src/rpu/rpu_data_header.rs
[rpu]: https://raw.githubusercontent.com/quietvoid/dovi_tool/614c816b6446dcd1dbaf433403d499a6026fbb5a/dolby_vision/src/rpu/dovi_rpu.rs
[mapping]: https://raw.githubusercontent.com/quietvoid/dovi_tool/614c816b6446dcd1dbaf433403d499a6026fbb5a/dolby_vision/src/rpu/rpu_data_mapping.rs
[nlq]: https://raw.githubusercontent.com/quietvoid/dovi_tool/614c816b6446dcd1dbaf433403d499a6026fbb5a/dolby_vision/src/rpu/rpu_data_nlq.rs
[dm]: https://raw.githubusercontent.com/quietvoid/dovi_tool/614c816b6446dcd1dbaf433403d499a6026fbb5a/dolby_vision/src/rpu/vdr_dm_data.rs
[extensions]: https://raw.githubusercontent.com/quietvoid/dovi_tool/614c816b6446dcd1dbaf433403d499a6026fbb5a/dolby_vision/src/rpu/extension_metadata/mod.rs
[cm29]: https://raw.githubusercontent.com/quietvoid/dovi_tool/614c816b6446dcd1dbaf433403d499a6026fbb5a/dolby_vision/src/rpu/extension_metadata/cmv29.rs
[profile7]: https://raw.githubusercontent.com/quietvoid/dovi_tool/614c816b6446dcd1dbaf433403d499a6026fbb5a/dolby_vision/src/rpu/profiles/profile7.rs
[profile81]: https://raw.githubusercontent.com/quietvoid/dovi_tool/614c816b6446dcd1dbaf433403d499a6026fbb5a/dolby_vision/src/rpu/profiles/profile81.rs
[generate]: https://raw.githubusercontent.com/quietvoid/dovi_tool/614c816b6446dcd1dbaf433403d499a6026fbb5a/dolby_vision/src/rpu/generate.rs
[crc-algorithm]: https://docs.rs/crc-catalog/2.5.0/src/crc_catalog/algorithm.rs.html
[crc-source]: https://docs.rs/crc/3.4.0/src/crc/crc32.rs.html
[bit-reader]: https://docs.rs/crate/bitvec_helpers/4.0.2/source/src/bitstream_io_impl/bitstream_io_reader.rs
[bit-writer]: https://docs.rs/crate/bitvec_helpers/4.0.2/source/src/bitstream_io_impl/bitstream_io_writer.rs
