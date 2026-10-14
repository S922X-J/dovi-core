# Private syntax projection design-plan

**Issue:** dovi-ko-reverse-eng-qzh
**Date:** 2026-10-14
**Branch:** main

## Goal and boundary

Author four private patent-table syntax projections, independently checked before syntax-only admission. No production interface, dependency, parser, harness, vendor execution or device change. No private records or third-party captures enter Git.

## Files

- Private inputs, hand derivations, generator/check tests, record bytes, provenance, review and logs: `artifacts/dovi-ko-reverse-eng-qzh/oracle/`, with `originals/` and `derivatives/` separate.
- Tracked report: `docs/qzh-private-syntax-projections.md`.
- Tracked links/status: `README.md`, `docs/firmware-sources.md`, `docs/dzh-etsi-applicability.md`, `docs/52a-oracle-sources.md`.
- Existing tests/config/exports/callers unchanged. No shared code change needed.

## Sequence

1. Verify referenced patent capture hash; read A.1.3/A.2.3. Declare field values and stops before generating bytes. Retain source reference and private functional-authoring basis.
2. Parent derives field positions/codewords manually. Cold one-shot peer receives only pinned source text and declared values/stops, never parent expectations/bytes. Save response privately; compare all fields, ranges, codewords, endings and storage fill. Block admission on unresolved discrepancy.
3. Private minimal pack/check code with test-first known codewords and corruption cases: bad widths, ending length, truncation, extra backing, wrong storage fill, inserted floating denominator. Generate exactly four records after derivations agree.
4. Write report/status links without publishing values/bytes. Retain provenance (identity, UTC, URL/revision/clause, hashes, tools, commands, scope) and unknown runtime claims.
5. Peer review, stable candidate, full matrix, one task-owned local commit, direct-closeout, handoff. No automatic harness work.

## Verification

Private unittest suite and exact second-derivation comparison; rehash all manifest entries; inspect Git exclusion and diff. Baseline and final matrix:

```sh
bash -n .envrc
nix flake check --no-build --all-systems
nix develop --command uv sync --locked
nix develop --command uv run --locked python -c 'import tomllib; tomllib.load(open("pyproject.toml", "rb"))'
nix develop --command uv run --locked python -m unittest discover -s tests -v
git diff --check
git diff --cached --check
```

## Acceptance

Four or fewer independently checked private records; table-grammar rather than BDA/current-profile conformance; encoded versus inferred denominator separated; exact ending/storage fill/backing recorded; reuse availability unknown. No full RPU, framing, CRC, payload, state, return, FEL or safety claim. Existing juv execution gate unchanged.
