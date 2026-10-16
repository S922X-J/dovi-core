# Parser framing and history contract plan

**Issue:** dovi-ko-reverse-eng-c54.10
**Design:** bounded static contract, no decoder implementation
**Date:** 2026-10-16
**Branch:** main

## Goal and boundary

Advance M01–M10 with exact rc1 caller framing, checked scan/copy preconditions,
conditional serializer bounds, reset/reuse witnesses and allocation obligations.
Keep module SHA and baseline pins unchanged. Recover only c54.9/c54.10 and their
referenced artifacts. No downloads needed, builds/install, vendor/harness
execution, kernel/device access, patches, deployment or push.

## Files and approach

- Create `docs/parser-framing-history-contract.md`: instruction/source-backed
  result, sufficient local preconditions distinguished from full RPU validation,
  status domains and exact remaining producer/history slices.
- Create `tests/test_parser_framing_history.py`: synthetic arithmetic/state
  models only, bounds-checked reads; never perform dangerous copies or execute
  vendor instructions. Tests first for nontrivial model helpers.
- Update README, CONTRIBUTING, firmware/source-intake and predecessor report
  pointers only where needed. No product callers, config, exports or dependency
  changes. No vendor bytes in tracked fixtures.
- Private evidence at `artifacts/dovi-ko-reverse-eng-c54.10/oracle/`: reused hash
  provenance, instruction-word comparison, verification and review records.

## Tasks

1. Read two named Beads and referenced reports/source/disassembly. Independently
   audit serializer and lifecycle in read-only peers; verify their leads.
2. Trace rc1 HEVC/AV1 construction and bounded trim condition. Join output
   serializer length invariant to reader guards and list unresolved failure/reuse
   closure. Narrow event count only for fresh ordinary-DOVI-only histories.
3. Write synthetic tests, observe failing helper test, implement minimal model.
   Write report and align documentation. Record remaining gates, not safety pass.
4. Fresh tests, source/module integrity and instruction checks, local links,
   shell/TOML and diff checks; independent review. Commit task-owned authored
   files under task's local-commit authority. Direct closeout, then handoff.

## Acceptance and verification

- Framing predicate has positive and adversarial boundary checks.
- Serializer scratch/count bound is conditional on explicit producer invariant;
  exact unresolved mutation/reuse slices named, not hidden behind validity premise.
- EOS, cached/reference state, output suffix and free/failure history distinguished.
- `python3 -m unittest discover -s tests -v`
- `python3 artifacts/dovi-ko-reverse-eng-c54.10/oracle/check_evidence.py`
- `bash -n .envrc`; Python TOML parse; local Markdown link checks.
- `git diff --check`; `git diff --cached --check`.

Nix/uv build-install checks excluded by task authority. Static research closure
is neither untrusted-input safety nor compatibility/playback approval.
