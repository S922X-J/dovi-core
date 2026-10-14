# Isolated libdovi comparison plan

**Issue:** dovi-ko-reverse-eng-3qp
**Design:** Bead design; source acquisition approved by dovi-ko-reverse-eng-5bi
**Date:** 2026-10-14
**Branch:** main

## Goal and boundary

Observe pinned dolby_vision 3.4.0 on unchanged fmw-centered-linear-01, not vendor
execution, rendering or conformance. Frozen candidate and both ledgers remain
read-only. Private root: `artifacts/dovi-ko-reverse-eng-3qp/oracle/`.
No global configuration/dependency changes; no fixture/media acquisition.

## Sequence

1. Verify fmw manifest and 72 referenced hashes/sizes. Inspect source/toolchain/cache
   availability. Preserve missing-input blocker and approved source acquisition.
2. Acquire only selected source files from commit
   `614c816b6446dcd1dbaf433403d499a6026fbb5a` and required crates at captured lock
   versions/checksums. Retain MIT/dependency notices, URLs, UTC, hashes and tools.
   No tests/assets corpus. Verify source Git blobs and disclose prior capture
   terminal-newline differences; never rewrite original captures.
3. Establish deny-default sandbox: selected read-only inputs/runtime/toolchain,
   private writable build/output only, no network/device/elevation access.
   Test trusted probes before any third-party build/parser execution. Stop on
   ineffective isolation or unavailable verified local toolchain.
4. Run full baseline matrix offline. Write focused tests before nontrivial private
   checker logic. Minimal runner uses public parse_rpu and emits parsed fields,
   CRC, FEL and remainder. No alternate candidate, writer roundtrip or tuning.
   Compare every declared field and both ledgers; preserve any mismatch.
5. Report observed length/remainder separately from source-inferred consumption;
   do not instrument upstream merely to manufacture an observation. Record parser
   errors faithfully. Rehash inputs after execution.
6. Scoped review; concise authored report and current pointers; final matrix and
   diff checks on stable task-owned changes. Commit and direct-closeout only on
   successful completion, then handoff. Otherwise retain exact blocker in Beads.

## Files and acceptance

Private downloads, sources, sandbox/probes, runner, focused tests, output and
provenance stay under private root. Tracked deliverables: this plan,
`docs/3qp-libdovi-comparison.md` and necessary current pointers in `README.md`,
`docs/firmware-sources.md`, `docs/52a-oracle-sources.md` and roadmap. No callers,
exports, project fixtures or project dependencies change.

Accept only verified source/dependencies, tested containment, unchanged candidate,
complete field comparison or precise blocker, and explicit provisional semantics,
shared-source/model and second-author embedded-test exposure limits. Parser
acceptance/FEL label does not establish normative or rendered-FEL correctness.

## Verification

Run project matrix with offline flags/environment to prevent implicit acquisition:

```sh
bash -n .envrc
nix --offline flake check --no-build --all-systems
nix --offline develop --command uv sync --locked --offline
nix --offline develop --command uv run --locked --offline python -c 'import tomllib; tomllib.load(open("pyproject.toml", "rb"))'
nix --offline develop --command uv run --locked --offline python -m unittest discover -s tests -v
git diff --check
git diff --cached --check
```

Probe commands and focused comparison test commands will be retained with private
implementation after actual paths exist. No completion claims from unrun gates.
