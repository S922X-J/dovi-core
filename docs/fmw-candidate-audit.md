# Profile-7 candidate audit: NLQ semantic blocker

Bead: `dovi-ko-reverse-eng-fmw`. Audit: 2026-10-14 UTC.
**Result: blocked before complete value assignment. No candidate generated.**
The [ved implementation-based domain](ved-libdovi-domain.md) remains selected;
this audit does not reopen its header/CRC decisions or repair historical BDA gaps.

## What stopped authoring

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
