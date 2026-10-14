# Profile-7 candidate evidence plan

**Issue:** dovi-ko-reverse-eng-fmw
**Design:** docs/ved-libdovi-domain.md
**Date:** 2026-10-14
**Branch:** main

## Goal and boundary

Freeze and independently derive one private implementation-based profile-7 RPU,
or preserve a precise unresolved blocker before inventing field values.
No external-code execution, binary/media acquisition, general parser, harness,
device work or remote Git action. Task-owned local commit is authorized.

## Scope

- Reuse and rehash ved's pinned source captures and referenced provenance.
- Inspect NLQ and pivot semantics before assigning a non-MEL tuple. libdovi's
  FEL label alone cannot justify residual behavior. Historical BDA grammar must
  not silently replace the selected modern implementation grammar.
- If justified: freeze every header/mapping/NLQ/DM value and first derivation;
  obtain a cold second derivation from declared inputs/permitted source only.
  Compare ledgers, bytes, CRC, alignments, full DM and representation. Use
  test-first minimal private tooling and focused corruption/truncation checks.
- If blocked: generate no candidate or placeholder serializer. Record missing
  evidence, exact inspected source bounds, and what would unblock authoring.

Private evidence: artifacts/dovi-ko-reverse-eng-fmw/oracle/{originals,derivatives}.
Sources stay at hashed prior paths; new captures stay separate from authored
findings. No copied vendor, patent or ISO material enters tracked documents or
peer packets. Record source URLs, capture UTC, sizes, hashes, commands and rights.

Tracked reach: this plan, docs/fmw-candidate-audit.md, README.md,
docs/52a-oracle-sources.md, docs/firmware-sources.md, and current pointer in
.pi/plans/ijp-platform-neutral-dv-fel-roadmap.md. Keep ved/lda/432 historical
reports unchanged. No callers, exports, configuration or dependencies change.
Tests/fixtures change only if candidate tooling becomes justified.

## Revised evidence policy and resumed design

The user superseded the automatic semantic-specification stop: prefer documented
semantics, inspect actual residual consumers, then use bounded static analysis of
the verified existing module if those sources remain insufficient. Label every
inference; ask the human only after reasonable options are exhausted. No new
binary acquisition or external-code execution is authorized.

Resumed evidence uses pinned libplacebo consumer source and rehashed, previously
acquired ETSI CCM 001 clauses 5.3.4 and 5.4.3.2–3. The latter documents a symmetric
residual cap; libplacebo implements the normalized deadzone equation but omits
that cap. Provisionally map ETSI `hdr_in_max` to modern `vdr_in_max`, without
claiming a normative format-18 bridge. Choose offset 512, slope 1/1024, threshold
1/2048 and cap 1/2 for each component. All 1024 declared input codes must agree
under clipped integer and unclipped rational arithmetic. No binary-derived
semantic evidence is needed if this bounded provisional choice checks out.

Freeze all values in private `derivatives/resume-20261014/declared-inputs.json`;
record choices separately from derived bit positions. Use identity polynomials
by algebra, not profile-8/FEL inference; use explicitly shared Profile7 DM
constructor values, with declared synthetic full PQ source range. Private
first-author tooling/ledger/bytes and cold second-author results stay separate.
Test-first local primitives, then independent ledger/CRC checks and all corruption,
truncation, alignment and representation checks. No reusable parser or dependency.
Before dispatch, seal first derivation; second author receives declared inputs and
permitted pinned implementation source only, not first expectations or restricted
PDF/patent text. Keep discrepancies and shared-source/model limits.

Tracked reach remains the six paths above; private tests/tooling do not change
public interfaces or the existing five-test baseline. Final report may admit only
this implementation-based private candidate, never execution or rendered FEL.

## Verification and stop conditions

Baseline and final matrix:

```sh
bash -n .envrc
nix flake check --no-build --all-systems
nix develop --command uv sync --locked
nix develop --command uv run --locked python -c 'import tomllib; tomllib.load(open("pyproject.toml", "rb"))'
nix develop --command uv run --locked python -m unittest discover -s tests -v
git diff --check
git diff --cached --check
```

Hash checks, source-line review, current-pointer/link checks and scoped peer
review supplement the matrix. Existing kernel-CRC tests are not RPU tests.
Stable staged tree precedes final matrix and authorized local commit. Record
objective, evidence, verification and next gate in Beads. Candidate work remains
open on partial/blocker outcome; do not use successful closeout or handoff to
represent unavailable independent bytes/checks as passed.
