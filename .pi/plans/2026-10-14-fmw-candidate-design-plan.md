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
