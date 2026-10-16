# Submission and dual-track recovery plan

Issue: `dovi-ko-reverse-eng-c54.11`. Date: 2026-10-16.

## Goal and boundary

Resolve pinned Kodi caller/input/recovery semantics and either source exact
libamcodec syscall boundary or record concrete acquisition/access blocker.
Recovery: only c54.10/c54.11 Beads and referenced artifacts. Source-only; no
binary acquisition, vendor execution, build/install, device, mount or push.
Existing target/CE/M/C/X identities stay fixed.

## Changes

- Create `docs/libamcodec-submission-recovery.md`: source coordinates, caller
  graph, dual-layer ordering preconditions, partial-write/error/drain/reset
  distinctions, bounded witnesses and smallest future corrections.
- Update `docs/mainline-decode-provider-resolution.md`, `README.md`,
  `docs/firmware-sources.md`, `docs/mainline-source-intake.md` with pointers.
- Private source/provenance/checks under
  `artifacts/dovi-ko-reverse-eng-c54.11/oracle/` only.
- No production interfaces, callers, fixtures, config, exports or dependencies
  change. No new analysis tool unless needed; any nontrivial checker gets
  synthetic self-checks. Existing test workflow unchanged.

## Sequence

1. Verify reused source hashes; retrieve exact pinned text callers through
   existing complete X tree. Trace demux/player/queue and codec/converter.
2. Record library recipe and concrete static-inspection scope requiring separate
   approval, rather than substitute historical public source.
3. Write source-backed contract, focused synthetic witnesses and docs pointers.
4. Independent read-only review, fresh hashes/links/diff and offline host tests.
5. Authorized task-owned commit; preserve results in Bead, direct-closeout,
   handoff. Research completion is not runtime-safety approval.

## Verification

```sh
python3 artifacts/dovi-ko-reverse-eng-c54.11/oracle/check_evidence.py
python3 -m unittest discover -s tests -v
bash -n .envrc
git diff --check
git diff --cached --check
```

Nix/uv build-install matrix excluded by source-only authority. Semantic claims
require manual primary-source reading, not merely anchor/hash checks.
