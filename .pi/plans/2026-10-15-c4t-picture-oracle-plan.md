# Trusted-stack picture-oracle investigation plan

**Issue:** `dovi-ko-reverse-eng-c4t`

**Date:** 2026-10-15

**Branch:** `main`

**Design:** scoped investigation in Bead; findings in `docs/c4t-picture-oracle.md`

## Goal and boundary

Recommend the cheapest path to paired reference pictures, accepting correct
module behavior for supported valid inputs on its matching stack as a working
premise. This does not establish a working device configuration or safe malformed
inputs. Prefer a pre-display reconstruction tap; distinguish it from metadata,
control tables, output-mapped pictures and HDMI transport.

Use only the two requested Beads and their referenced local evidence. No new
acquisition, third-party/vendor execution, harness, driver patch, hardware access,
media authoring, rendering, installation or remote changes. User confirms AM6B+
and DV-capable television, believes FEL works, and has no capture hardware;
installed software and FEL contribution remain unverified.

## Smallest change

1. Rehash predecessor manifest and evidence; verify selected source members
   against pinned archives. Run baseline project checks offline.
2. Trace parser/control, decoder/firmware, video cores and capture routes. Rank
   actual picture utility and missing facts, not merely debug visibility.
3. Write authored report, update roadmap and README/source-report pointers.
   Keep copied source, provenance, review and verification private under
   `artifacts/dovi-ko-reverse-eng-c4t/oracle/`. No new analysis implementation.
4. Review report against sources and acceptance criteria. Check local links,
   hashes and diff boundaries. Stage only named authored paths, run final matrix,
   commit, direct-closeout and handoff. Proposed runtime remains unapproved.

Affected paths: this plan, `docs/c4t-picture-oracle.md`,
`.pi/plans/ijp-platform-neutral-dv-fel-roadmap.md`, `README.md`,
`docs/firmware-sources.md`. No callers, exports, config or fixtures change;
`CONTRIBUTING.md` workflow remains unchanged.

## Acceptance

Report leads with recommendation; each candidate identifies producer/consumer,
stage, format/precision/geometry knowledge, synchronization, input/state pairing,
FEL discriminator, target/equipment, source coordinates and precise blocker.
Include trusted-module premise, reference-equivalence criterion, stack identity
checklist, smallest next experiment, fallback, safety and go/no-go gates. Source
feasibility is not an acquired picture oracle or real-time performance result.

## Verification

```sh
bash -n .envrc
nix --offline flake check --no-build --all-systems
nix --offline develop --command uv sync --locked --offline
nix --offline develop --command uv run --locked --offline python -c 'import tomllib; tomllib.load(open("pyproject.toml", "rb"))'
nix --offline develop --command uv run --locked --offline python -m unittest discover -s tests -v
git diff --check
git diff --cached --check
```

Also verify local Markdown links, source-member hashes and exact report citations;
perform scoped peer review using authored text only (no restricted sources or
vendor bytes). Baseline/final logs and review disposition remain private. No new
runtime logic means no new test suite; existing CRC tests do not test FEL.

## Execution handoff

Plan saved at `.pi/plans/2026-10-15-c4t-picture-oracle-plan.md`.
Apply `verification-before-completion` before commit. Follow-up runtime or capture
requires separately scoped approval; investigation grants none.
