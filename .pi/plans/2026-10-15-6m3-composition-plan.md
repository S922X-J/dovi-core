# Bounded composition arithmetic plan

**Issue:** dovi-ko-reverse-eng-6m3
**Design:** approved Bead design; private `artifacts/dovi-ko-reverse-eng-6m3/oracle/contract.md`
**Date:** 2026-10-15
**Branch:** main

## Goal and boundary

Independently check one exact, implementation-derived composition substage using
unchanged fmw metadata. Inputs are already spatially aligned normalized component
samples, not decoded video surfaces. Output is the unrounded sum after reshaping
and NLQ addition, before color conversion, display mapping or output quantization.
No general parser/player, dependency, vendor execution or acquisition is needed.

Pinned libplacebo defines this useful intermediate boundary. ETSI's integer
reconstruction output is a different stage with rounding/clipping; no equivalence
between those stages or normative format-18 applicability is assumed. Preserve
all spatial flags; do not claim the synthetic planes implement their resampling.

## Files and sequence

1. Rehash the two requested Beads' referenced manifests and immutable evidence;
   inspect existing mapper/shader/renderer and ETSI captures. Run baseline matrix.
2. Freeze private contract and tiny three-component paired planes, exactness and
   exclusions before calculation. Write focused tests first; implement only a
   stdlib rational reference. Seal first results/tooling before a cold second
   calculation receiving inputs and permitted functional summaries only.
3. Compare every intermediate/output sample and sign/zero/endpoint cases;
   retain discrepancies without changing inputs or tolerances. Verify EL-only
   perturbations and absence of unintended cross-component effects.
4. Track `docs/6m3-composition-case.md`, this plan, and current pointers in
   `README.md`, `docs/firmware-sources.md`, `docs/52a-oracle-sources.md`, and
   `.pi/plans/ijp-platform-neutral-dv-fel-roadmap.md`. Existing runtime code,
   tests/fixtures/config/exports and CONTRIBUTING workflow remain unchanged.
5. Scoped review, stable explicit staging, final full matrix, task-owned local
   commit, successful direct-closeout, then handoff. Stop on unsupported domain
   or unrelated changes; no invented semantics or automatic downstream execution.

## Acceptance and verification

- Exact domain, source coordinates and applicability labels recorded privately.
- Existing candidate and sources unchanged; first seal predates cold second.
- Every sample agrees exactly or discrepancy retained; no float tolerance tuning.
- Spatial, range, maximum-clipping, integer-rounding and model/source limits clear.
- Focused test-first evidence, review and both full matrices retained.

```sh
python3 -m unittest discover -s artifacts/dovi-ko-reverse-eng-6m3/oracle -p 'test_*.py' -v
bash -n .envrc
nix flake check --offline --no-build --all-systems
UV_OFFLINE=1 nix develop --offline --command uv sync --locked
UV_OFFLINE=1 nix develop --offline --command uv run --locked python -c 'import tomllib; tomllib.load(open("pyproject.toml", "rb"))'
UV_OFFLINE=1 nix develop --offline --command uv run --locked python -m unittest discover -s tests -v
git diff --check
git diff --cached --check
```

Private evidence retains commands, versions, hashes, provenance and rights. No
copied source, restricted expression, planes, expected pixels or tooling committed.
Completion evidence belongs in the report/private verification and Bead closeout.
