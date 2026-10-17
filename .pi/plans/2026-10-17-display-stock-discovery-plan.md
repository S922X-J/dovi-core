# Display stock discovery design-plan

**Issue:** dovi-ko-reverse-eng-c54.19.2
**Date:** 2026-10-17
**Branch:** main
**Authority/design:** docs/research-authority-boundaries.md; latest own/parent notes.

## Goal and boundary

Answer which reference identity, actual Dolby module metadata and stock interface
names are observable now, with start/end boot association. No physical D1–D3 pass.
Use one stdlib-only stdin collector, not installed software. Prior collector failed
on os-release assumptions and symlinks and omitted dovi_gen_5_15_2026. Preserve
those scripts/results unchanged. No disk/binary hashes, firmware paths, build-note
payloads, registers, debug reads, parameter values, tracing activation or playback.
No unknown symlink traversal. Optional absent/unsafe/unavailable endpoints must not
prevent end identity. Mandatory identity drift or unexpected errors stop collection.

## Files and steps

1. Add tools/device_identity.py and tests/test_device_identity.py. Reuse established
   release/module schema, not prior broad hash workflow. Test real bounded file I/O,
   every-component symlink refusal, directory inventory without handler invocation,
   actual module name/address omission, gzip bounds, optional classification and
   simulated same-boot/error paths. Kernel pseudo-files require simulated flow.
2. Record exact target/trust, fixed endpoints, handler basis, caps, effects and
   no-change restoration check in private oracle preflight. Independently review
   collector/preflight before SSH. One pass only after review; no automatic retry.
3. Collect through existing strict SSH trust; persist script/hash, command, tool
   versions, UTC interval, raw stdout/stderr and hashes. Never emit SSH credentials.
4. Report sanitized findings in docs/display-stock-observability.md; link from
   README.md, CONTRIBUTING.md and docs/firmware-sources.md as relevant. Record
   unknowns and next narrow experiment selection; do not claim physical safety.

## Acceptance and verification

- Exact identity/trust, bounded no-follow metadata reads and end boot check.
- Optional endpoint distinctions and no false unloaded-module claim.
- Trace/CRC/MMIO handlers never invoked; interface names are not coverage proof.
- Tests and independent review before remote collection; evidence hash verification
  afterward. No remote retry or broader experiment without its own preflight.

```sh
python3 -m unittest discover -s tests -p test_device_identity.py -v
python3 -m unittest discover -s tests -v
bash -n .envrc
git diff --check
```

Use project Nix/uv checks where available. B remains open if required runtime
experiments are unresolved. User request authorizes implementation; no push,
deployment, installation or physical recovery. Commit only task-owned verified
checkpoint; successful Bead closeout only when full acceptance actually met.
