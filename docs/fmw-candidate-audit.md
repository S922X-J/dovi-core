# Profile-7 candidate audit: provisional private input

Bead: `dovi-ko-reverse-eng-fmw`. Audit and continuation: 2026-10-14 UTC.
**Current result: one 140-byte private candidate, two matching byte derivations.**
Admission is limited to the [ved implementation-based domain](ved-libdovi-domain.md)
and the revised evidence policy below. No parser/vendor execution, normative
format-18 conformance or rendered-FEL correctness is established. Historical
partial findings from commit `ef9bb3b` remain below rather than being erased.

## Continuation under revised evidence policy

The user made specification traceability a preference, not a hard prerequisite:
inspect documentation and actual residual consumers; use bounded static analysis
of the verified existing module if still needed; preserve uncertainty and ask for
help only after reasonable options are exhausted. This continuation found enough
**documented plus implementation-derived evidence for a provisional synthetic
choice**. Static module analysis was therefore unnecessary; no binary-derived
semantics enter this candidate or purport to independently validate that binary.

### Residual rationale and its limits

Rehashed, previously acquired **ETSI GS CCM 001 V1.1.1**, clauses 5.3.4 and
5.4.3.2–3, define fixed-point maximum, slope and threshold, symmetric residual
clipping, and addition to the mapped base layer. Printed page 21 was visually
checked. Its maximum-scaling expression has an unmatched parenthesis; that defect
is retained, not silently declared an official correction. Mathematical scaling
and clipping are read from the surrounding process, not executed publication code.
ETSI describes composing parameters, not format-18 RPU grammar.

Pinned [libplacebo consumer][pl-map], commit
`54c8476dc9ef15d5b68c7dd4e431804abc5bc183`, maps offset/slope/threshold into a
[shader that adds residuals][pl-shader] after reshaping and before color conversion.
For EL code `e`, offset `O`, and normalized coefficients `S,T`, its arithmetic
reduces to `sign(e-O) * ((abs(e-O)-1/2)*S + T)`, conditional on code-to-sample
normalization. Its renderer normalizes sampled EL planes but spatial filtering,
caller texture representation and floating-point effects remain separate limits.
This is an actual consumer, unlike a metadata-only parser. The pinned FFmpeg
`AVDOVINLQParams` declaration cites ETSI for interpretation; that citation is
supporting context, not a normative version bridge.

**Disagreement retained:** libplacebo uses `vdr_in_max` only in trivial-NLQ
classification; it does not transfer a maximum to the shader or clip residuals
with it. Its comment equating nontrivial metadata with existing residuals is not
proof: changing maximum alone could activate a zero-slope path. Our choice instead
has a deliberately nonzero slope. Mapping ETSI `hdr_in_max` to modern `vdr_in_max`
is **provisional**, not established format-18 specification equivalence.

Each component deliberately uses offset **512**, slope **1/1024**, threshold
**1/2048**, maximum **1/2**. With denominator 23, fractional words are respectively
8192, 4096 and 4194304; all whole parts are zero. Half-step cancellation produces
`(e-512)/1024` over all 1024 input codes, from `-1/2` through `511/1024`.
The maximum is a justified endpoint bound, not an arbitrary FEL-label change.
Independent rational and clipped integer arithmetic agree for every code;
clipping has no effect in this range. This does not calibrate real media or prove
GPU output, and does not resolve the historical patent discrepancy.

### Complete freeze and independent derivations

Private root: `artifacts/dovi-ko-reverse-eng-fmw/oracle/`.
New evidence is isolated under `originals/resume-20261014/` and
`derivatives/resume-20261014/`; prior partial evidence remains untouched.
`declared-inputs.json` freezes every header, mapping, NLQ and DM value;
`choices.md` explains every group. Identity polynomial coefficients are chosen
by algebra, not imported as profile-8 FEL truth. Pivot entries `[0,1023]` represent
cumulative endpoints. Profile7 explicitly shares the selected DM matrices with
Profile81; synthetic source PQ range 0..4095 is declared, not measured mastering
metadata. Full uncompressed DM, zero-block CMv2.9 and both alignments are included.

First derivation and inputs were sealed before the second author received only
those inputs and permitted pinned source paths—not first bits, CRC, parser output,
vendor vectors, media or restricted PDF/patent text. All **119 ledger rows** agree
on values, encodings, codewords and half-open bit ranges, including zero-width
outer alignment. Complete bytes and CRC agree; no candidate correction occurred.

| Group | Bit range from prefix |
| --- | --- |
| Prefix / header | `[0,8)` / `[8,68)` |
| Mapping controls / polynomial terms | `[68,159)` / `[159,318)` |
| NLQ / full DM | `[318,564)` / `[564,1078)` |
| CMv2.9 count / internal alignment | `[1078,1079)` / `[1079,1080)` |
| Outer alignment / CRC / ending | `[1080,1080)` / `[1080,1112)` / `[1112,1120)` |

Length is **140 bytes**, not a claimed minimum. CRC is **`fa8325a0`**, serialized
big-endian, covering bytes `[1,135)`. First author uses bitwise register recurrence;
second uses whole-message GF(2) polynomial division. Both match the catalog check
`0376e6e7` and zero residue after appended CRC. CMv4 probing sees exactly 40 bits,
below its 56-bit threshold. Candidate SHA-256:
`bc4b8e80a5ea0a387945735a82279aef4d4e2f8af0faea5d419faa3384fc666d`.
Representation remains unescaped libdovi prefix-through-`80`, not NAL/start-code,
emulation-prevented transport, vendor DOVI wrapper or padded backing storage.

**Independence caveat:** second author accidentally read the embedded upstream
NLQ unit-test tail despite the packet's narrower no-tests instruction. It contains
an unrelated threshold round trip, not candidate bytes/CRC or a vendor fixture;
parent expectations remained unseen. Candidate-output blindness holds, but strict
no-upstream-test isolation does not. The incident and all limits remain in
`discrepancies.md` and the frozen second method. Shared implementation source and
OpenAI model family are not independent normative oracles. Second author missed
helper captures stored outside its searched subtree; parent separately verified
BigEndian, ue/se, signed fixed-width and CRC definitions against pinned sources.

### Checks, rights and next gate

Private test-first primitives and candidate-specific checks passed: full field
coverage and both ledgers; all 1120 bit truncation positions and single-bit flips;
fixed-width bounds; alignment, ue width and fixed-field corruption with repaired
CRC; reversed CRC, wrong ending, extra storage and wrapper distinctions; and all
1024 residual codes. These are exact-input checks, **not a general parser test**
or a self-roundtrip-only proof. One test initially expected the wrong diagnostic
for a ue-bit mutation; its failure, ledger-based correction and passing rerun are
retained. Candidate bytes were unchanged.

The complete baseline project matrix passed; existing five kernel-CRC tests remain
unrelated to RPU correctness. Final review/matrix and local commit evidence are
recorded in private verification and Beads, not inferred from these focused checks.
MIT libdovi notices and LGPL libplacebo/FFmpeg notices remain with private captures.
No copied source, ISO/ETSI/patent expression, binary corpus or private tooling enters
the tracked report. Private EU purpose is known; national exceptions, permission,
noncommercial status and patent clearance remain unestablished. Provisional ISO
2000 CRC basis is unchanged; ISO 2013 equivalence remains unchecked.

Next gate is a **separately scoped and approved isolated comparison**, not automatic
libdovi/vendor execution, harness/replacement work or hardware access. No such
execution, binary/media download, device/mount/flash, push or remote change occurred.

[pl-map]: https://raw.githubusercontent.com/haasn/libplacebo/54c8476dc9ef15d5b68c7dd4e431804abc5bc183/src/include/libplacebo/utils/libav_internal.h
[pl-shader]: https://raw.githubusercontent.com/haasn/libplacebo/54c8476dc9ef15d5b68c7dd4e431804abc5bc183/src/shaders/colorspace.c

## Historical partial audit: what stopped authoring

The remainder records the pre-revision finding at `ef9bb3b`, not current admission
status or a demand for specification proof under the revised policy.

The task requires a deliberately justified non-MEL NLQ tuple, not an arbitrary
change that produces libdovi's FEL label. The inspected sources establish wire
fields and coefficient packing, but not the meaning needed to select the whole
tuple for a declared residual transformation:

1. Establish how the historical linear-deadzone residual equation and sample
   normalization apply to the selected **format 18, sequence-present** domain.
2. Establish `vdr_in_max` units and operational role, including its relationship
   to offset, slope, threshold and any scaling/clipping of the residual.
3. Use those facts to justify one complete tuple across the declared 10-bit EL
   input range, rather than choosing a maximum from a name or MEL constructor.

This is a bounded evidence gap, not proof that such documentation or a valid
candidate cannot exist. No new normative document is inherently required;
a pinned, applicable implementation/functional description could resolve it.
Parser acceptance and a non-MEL predicate alone do not satisfy this task.

## Source observations

Source line numbers below refer to retained captures; FFmpeg numbers include
its helper envelope. Sources were rehashed before substantive inspection.

- **libdovi 3.4.0**, quietvoid commit
  `614c816b6446dcd1dbaf433403d499a6026fbb5a`, remains the wire contract.
  `rpu_data_nlq.rs:40–89,105–153` reads/writes 10-bit offsets and unsigned
  Exp-Golomb integer parts with 23-bit fractions for maximum, slope and threshold.
  These functions serialize values; they do not evaluate residual pixels.
- `rpu_data_nlq.rs:170–195` recognizes one exact MEL pattern and labels every
  other pattern FEL. Its `write_linear_dz_threshold` test at lines 219–239 checks
  a serialization round trip, not meaningful reconstruction. No upstream test
  or implementation was executed here.
- `rpu_data_mapping.rs:307–363` validates profile-7 NLQ pivot presence and sum
  1023, plus mapping descriptors; it supplies no NLQ reconstruction equation or
  maximum/slope/threshold relationship. `dovi_rpu.rs:322–334` dispatches these
  validators. Incomplete semantic validation is not a license to invent values.
- `profiles/profile7.rs:5–8` shares **DM only** with Profile81. Profile81 mapping
  omits NLQ, and `generate.rs:136–141` offers profiles 5, 8.1 and 8.4. Neither
  supplies a purposeful FEL tuple. MEL conversion in `dovi_rpu.rs:406–429` is not
  a FEL calibration source.
- Previously captured **FFmpeg**, commit
  `2ec8998c3daf6aa31a4afec963bff9b5ecbfdee7`, resolves representation details:
  `dovi_rpudec.c` capture lines 95–112 and 637–649 join integer/fraction by
  left shift and OR, including the maximum. Lines 561–580 accumulate both
  mapping and NLQ pivot entries. Thus `[0, 1023]` would describe endpoints
  0 and 1023 under that interpretation, not two unrelated absolute entries.
  This corroborates a differential-pivot interpretation; it does not supply
  missing residual semantics. FFmpeg's documented dovi_tool ancestry means
  agreement is not independent normative corroboration.

Exact source URLs, licenses and prior capture provenance remain linked from
[ved](ved-libdovi-domain.md) and the [source index](52a-oracle-sources.md).
Private source roots: `artifacts/dovi-ko-reverse-eng-ved/oracle/derivatives/libdovi/`
and `artifacts/52a/evidence/ffmpeg-pinned.txt`.

## Historical semantics: useful lead, not silently adopted

The referenced patent capture `artifacts/52a/evidence/patent.txt` contains a
linear-deadzone residual equation in its composer section (lines 1099–1104),
not merely field names. Under that equation, choosing threshold equal to half
slope cancels the signed half-step term away from the offset. A centered offset
512, slope 1/1024 and threshold 1/2048 therefore has a mathematical rationale
for a signed linear residual. **This is a conditional illustration, not a
frozen candidate assignment or a claim about modern-domain rendering.**

The same capture has an unresolved textual discrepancy: composer coefficient
assembly at lines 1049–1051 left-shifts the maximum's integer part, while annex
A.2.4.4 at line 1596 right-shifts it. FFmpeg establishes its own left-shift
representation; it does not adjudicate the historical text. No authoritative
correction or applicability bridge was established. Historical BDA format-0,
sequence-absent restrictions must not silently replace format-18 semantics.
Choosing convenient integers to hide that discrepancy would not establish the
maximum's units or role. Patent/ISO prose was not sent to peers.

One narrowly targeted public-text search returned no results and reported a
search-engine timeout. It supplied no evidence of absence; no new source was
fetched. The stop rests on inspected source bounds, not search failure.

## Evidence, verification and retained limits

Private evidence: `artifacts/dovi-ko-reverse-eng-fmw/oracle/`.
`derivatives/source-rehash.log` verifies the pinned ved manifest and 59 source
records, plus the referenced patent and FFmpeg captures. `method.md` and
`provenance.json` record paths, hashes, sizes, UTCs, source coordinates, tools,
commands, rights and inspection bounds. Existing sources remain at hashed prior
paths; originals and authored findings are not conflated.

A read-only same-family peer inspected permitted implementation sources and an
authored functional summary, not restricted patent/ISO text. It independently
checked source locations and corroborated this stopping point. It received the
hypothesis, so this is **not** a blind second candidate derivation. Shared source
and model-family limits remain. Baseline project matrix passed. Final scoped
review and matrix are required before the local evidence commit; consult private
verification records and Bead notes for gate status, not this source audit.

No complete input values, field ledger, bytes, length, alignment count or CRC
were frozen. No first or cold second byte derivation exists. Candidate-specific
positive/negative width, truncation, alignment, CRC, ending and representation
checks were **not run**. Existing five synthetic kernel-CRC tests are unrelated
to RPU admission. No serializer/test scaffold was added for unjustified inputs.

MIT source notices remain with libdovi captures; FFmpeg source is LGPL-2.1-or-later.
Private EU purpose is recorded; Member State, noncommercial status, applicable
exception/permission and patent clearance remain unestablished. No copied source,
patent/ISO expression or binary corpus is redistributed by this report. Provisional
ISO 2000 CRC basis is unchanged; ISO 2013 equivalence remains unchecked.

`fmw` remains open with a partial/blocked candidate outcome. Resume only after
the semantic gap is resolved or the human explicitly changes the admission
requirement. Then freeze **all** fields, derive complete bytes twice with the
second author cold, and run focused independent checks. No binary/media/module
download, external-code execution, app inspection, harness/replacement, device,
mount/flash, push or remote change occurred. Further comparison/execution still
requires separate scoped approval; no successful closeout/handoff is claimed.
