# Trace descriptor discovery design-plan

**Issue:** dovi-ko-reverse-eng-c54.19.2
**Date:** 2026-10-17
**Branch:** main
**Authority:** docs/research-authority-boundaries.md; current continuation request.

## Goal and scope

Identify stock available event/tracer names, current tracer, recording flag, clock
and enabled event names. Six read-only descriptors under observed
/sys/kernel/tracing only; no trace/trace_pipe, instances, formats, triggers,
registers, enable/clear, playback, binary or module action. No physical proof.
K source pin 968a93c28223f72ff94e706eabb0277292bac878 is candidate source,
not attestation of linked running bytes. Source review covers open/read/release,
including set_event's write-and-truncate-only clearing branch and tracer name bound.

## Smallest implementation

- Extend tools/device_identity.py with exact --trace-descriptors mode. Reuse all
  identity, boot, module, no-follow, error and output controls; preserve --collect.
  Descriptor mode replaces old optional inventory/config/module-attribute reads.
  Six fixed endpoints; available_events/set_event capped at256KiB, other four16KiB.
- tests/test_device_identity.py: RED then GREEN for exact six endpoints, absence
  distinctions, identity-drift no-descriptor rule, cap/error end checks, explicit
  opt-in, and unchanged legacy mode. Mock only OS boundary; real bounded I/O tests.
- New private artifacts under oracle/trace-descriptors; preserve old pass artifacts.
  Reuse runner with correct root and new CLI/hash pins, new exclusive pass marker.
  Local self-check plus independent source/collector/preflight review before SSH.
- One exact strict-SSH pass under existing clarified authority; remote60s/local75s,
  output1MiB/combined2MiB, fixed input<4MiB excluding Python/SSH startup.
  Identity/boot/modules bracket endpoints. No intentional setting change; no rollback
  required. Failure means preserve evidence, no retry/reset/reboot.
- Record provenance, raw hashes, observed subset and gaps. Align
  docs/display-stock-observability.md, README.md, CONTRIBUTING.md,
  docs/firmware-sources.md and authority next-step pointer.

## Verification

Baseline: python3 -m unittest discover -s tests -v (71 PASS).
Focused: python3 -m unittest discover -s tests -p test_device_identity.py -v.
Before action: runner --self-test, reviewed preflight and source hashes.
After action: raw endpoint/hash/identity checks and independent evidence review.
Before checkpoint commit: project AGENTS.md full Nix/uv/shell/TOML/test matrix,
local doc links, git diff --check and git diff --cached --check.
Keep B and parent in progress unless actual full acceptance is met. No push.
