# Encline readiness design-plan

**Issue:** dovi-ko-reverse-eng-c54.19.2
**Date:** 2026-10-17
**Branch:** main
**Authority:** current user "let's try" and docs/research-authority-boundaries.md.

## Question and scope

Can existing video:encline tracing be isolated and remotely cleaned up without
changing global tracing state or overwriting other users' evidence? First test
specific source-visible blockers using read-only metadata, not trial enablement.
Pinned K source shows event_enable_write calls tracing_update_buffers even for0;
unexpanded state triggers global resize plus sticky ring_buffer_expanded flag.
Private instance deletion does not undo this. Instance options inherit global
record-cmd, whose recording uses shared command cache. Source candidate is not
resident-code attestation. No physical D1-D3 claim.

## Smallest change and files

- tools/device_identity.py: add --trace-readiness, replace internal boolean mode
  with single mode string (only callers are CLI and tests). Existing --collect and
  --trace-descriptors behavior preserved. Reuse identity/no-follow/end/cap logic.
- tests/test_device_identity.py: adapt internal caller, RED/GREEN tests for fixed
  readiness endpoint list and unsafe/absent/fatal/identity-drift behavior.
- New private oracle/encline-readiness/ preflight, reviewed/pinned one-shot runner,
  synthetic runner checks, raw acquisition and evidence. Prior artifacts immutable.
- Read only global current_tracer,tracing_on,trace_clock,set_event,trace_options,
  buffer_size_kb,buffer_total_size_kb; events/video/encline/{format,enable}; and
  instances names only. set_event256KiB, others16KiB; same identity/boot/module
  bracket, no-follow/caps, remote60s/local75s,1MiB/2MiB outputs.
- No trigger/filter traversal, instances creation, writes, tracing activation,
  trace/trace_pipe, global buffer consumption, playback change, binary acquisition,
  install/module load/reboot. No new source download required for this gate.
- If expansion marker observed: stop stock-activation route, record exact global
  side effect and missing restoration. Do not write to confirm it. Otherwise review
  allocation, exporter/recording effects, loss and independent timed cleanup before
  a separate possible <=60s/64MiB experiment; metadata success is not admission.
- Update docs/display-stock-observability.md plus aligned README, CONTRIBUTING,
  firmware-sources and authority next-step pointers; preserve all gate limits.

## Verification and checkpoint

Existing baseline74 tests/project matrix at466c28b retained. Focused RED/GREEN,
new runner optimization/normal/cap/timeout checks; independent preflight before SSH.
After action: raw/hash/identity/source checks, independent result review. Final
staged candidate: full project Nix/uv/shell/TOML/tests/diff matrix and relative links.
Commit only task-owned verified checkpoint; keep B/parent open, no terminal outcome,
success closeout, handoff or push merely for a partial checkpoint.
