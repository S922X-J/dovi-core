# Bounded composition substage: exact arithmetic agreement

Bead: `dovi-ko-reverse-eng-6m3`. Exam: 2026-10-15 UTC.
**Result: two independently authored calculations agree on all 36 intermediate
component samples and all 216 rational fields.** This is an implementation-derived
post-sampling arithmetic exam, not decoded-picture, normative FEL, GPU, vendor or
complete-playback validation. No final integer HDR pixels were produced.

## Contract and evidence

The [fmw candidate](fmw-candidate-audit.md), accepted in the
[3qp parser comparison](3qp-libdovi-comparison.md), remains unchanged: 140 bytes,
SHA-256 `bc4b8e80a5ea0a387945735a82279aef4d4e2f8af0faea5d419faa3384fc666d`.
Recovery used only the requested 3qp/6m3 Beads and referenced artifacts, not prior
transcripts or other Beads. Both manifest pins matched; all 181 3qp records and
68 of 72 fmw records matched. Four fmw current pointers had already evolved in
3qp; immutable inputs and source captures matched.

Pinned libplacebo `54c8476dc9ef15d5b68c7dd4e431804abc5bc183` supplies the chosen
boundary: normalized component samples enter reshaping, then NLQ residuals are
added **before color conversion**. Existing mapper, shader, storage-normalization
and renderer captures were inspected, not executed. Source URLs, original retrieval
UTCs, hashes, paths, rights and exact capture-line coordinates remain in private
provenance and contract; source history alone is not independent applicability proof.

| Item | Declared boundary |
| --- | --- |
| Paired inputs | Three component pairs, each 2×6; already spatially aligned post-sampling arrays, indexed component/row/column |
| Sample units | 10-bit integer code coordinates divided by 1023; storage normalization, **not** limited-range expansion |
| BL mapping | Frozen identity polynomial, normalized pivot endpoints; input and mapped values clamped to pivot range |
| NLQ | Frozen centered offset, nonzero slope and half-slope threshold; exact rational interpretation of the pinned consumer |
| Output | Mapped BL plus signed residual, unrounded and unclipped, before color matrices, EOTF, display mapping or output encoding |
| Comparison | Reduced numerator/denominator pairs for normalized BL/EL, mapped BL, residual, separately bounded diagnostic and sum; zero tolerance fixed before calculation |

The BL full-range flag remains false. Nominal-range and foot/headroom coordinates
are arithmetic probes, not asserted legal media samples. Arrays are neither a
coded 4:4:4 stream nor decoded 4:2:0 surfaces. The frozen **EL spatial-resampling
flag remains true**. This exam starts after spatial/chroma sampling; it implements
no filter, siting, edge extension or geometry conversion and does not prove these
arrays can be reached from an encoded stream under that metadata. The renderer’s
layer-siting assumption is not adopted as normative evidence.

## Clipping, rounding and applicability limits

Pinned libplacebo uses maximum only for NLQ triviality classification; its shader
does not maximum-clip residuals or clamp the immediate sum. The frozen tuple's
entire admitted EL code range is already within the provisional maximum bound.
A separately labelled clipped-residual diagnostic agrees throughout, but **active
residual saturation cannot be tested in this domain**. No RPU change or invalid
input was used to manufacture it. Nonzero folded deadzone behavior is also outside
this tuple, whose half-step terms cancel.

Previously captured ETSI GS CCM 001 V1.1.1 clauses 5.4.3.2–3 document bounded
residual processing and a later integer HDR reconstruction stage with rounding
and saturation. That is **not** this exam's output stage. Its maximum-expression
parenthesis defect remains recorded; correspondence between ETSI `hdr_in_max` and
modern `vdr_in_max` remains provisional. Depth-12 metadata does not turn this
rational intermediate into 12-bit output. No float tolerance, quantizer or final
clip was invented to make two different stages agree.

## Independent calculations and checks

Private root: `artifacts/dovi-ko-reverse-eng-6m3/oracle/`.
`contract.md` and `planes.json` were frozen before outputs. First author uses
`Fraction` and the mapped shader coefficients. First code, tests and outputs were
sealed at **2026-10-15T03:49:09.945369Z**, before the cold second author received
only the authored contract and planes. Contract SHA-256:
`af155b175302c21b754de53a6ac179502217241306588af9ea80f574f8c05ae4`.
Planes SHA-256: `284bb3e9d033ea93db89a147c4843ba24d7e2cfbcfffbb2894fd6c1bd993fec4`.

The tools-disabled, one-shot second author independently derived an integer
common-denominator calculation with GCD reduction. Parent inspected that locally
authored program, ran it offline, then compared every field/site against the
unchanged first seal. No first output, first code/tests, upstream test, restricted
ETSI/ISO/patent expression or vendor bytes entered the cold packet. Both authors
share the contract/source rationale and OpenAI model family; output blindness
is not independent proof of the equations’ applicability.

Observed comparison: **zero mismatches**; 13 negative, 10 neutral and 13 positive
residual samples. Six samples reach the lower residual-bound magnitude. Five sums
fall below zero and six exceed one, demonstrating the declared *unclipped* boundary,
not valid final displayed pixels. All expected values stay private. No tuning.

Five focused tests passed after five missing-implementation assertions failed.
Checks cover all 1024 EL codes, exact EL-only unit perturbations with other sites
unchanged, neutral/endpoint behavior, input rejection, every comparison-field
mutation and missing/reordered/extra records. Second-author self-checks passed.
Baseline full project matrix passed offline; existing five kernel-CRC tests remain
unrelated to composition correctness. Final matrix, scoped review and commit gates
are recorded in private `verification.md` and Bead closeout, not inferred from
arithmetic agreement. Reproduction commands are in the
[composition plan](../.pi/plans/2026-10-15-6m3-composition-plan.md).

## Rights and next boundary

No new source, binary, firmware or media acquisition; no third-party implementation,
vendor/module execution, hardware, rendering, installation, push or remote change.
Private EU purpose does not establish national exceptions, noncommercial status,
permission or patent clearance. Existing notices remain with captures; copied
sources, restricted expression, planes, results and tooling are not redistributed.
Inherited fmw/3qp source/model and provisional ISO CRC limits remain unchanged.

Next picture-level work must separately establish upstream sample domains,
spatial/chroma reconstruction and output quantization, or choose another explicit
bounded stage. The arithmetic exam does not settle those choices or authorize
acquisition, vendor/hardware execution or a general player/harness.
