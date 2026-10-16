# Parser/control lifetime research plan

Issue: dovi-ko-reverse-eng-c54.9. Date: 2026-10-16.

Goal: distinguish source-admitted schedules, excluded witnesses and unproved installed behavior at selected module's callback boundary. Source/static only; no locks/shims, builds/install, vendor execution or device work.

Evidence: docs/mainline-abi-provider-resolution.md and enforcing-module-host-abi.md; referenced c54.1/.2/.3/.4/ujf sources; new pinned text responses under artifacts/dovi-ko-reverse-eng-c54.9/oracle/acquisitions.json. No prior transcripts or other Beads recovered.

Smallest deliverable: docs/parser-control-lifetime.md with exact callback census and scheduler matrix; tests/test_parser_control_order.py with finite sequentially consistent partial-order checks. Model is not C interpretation, Linux memory-model verification or runtime reproduction. Existing product behavior remains unchanged.

Affected files: new report/test; README.md, CONTRIBUTING.md, docs/firmware-sources.md, docs/mainline-source-intake.md and docs/mainline-abi-provider-resolution.md pointers/corrections. No fixtures/config/exports/dependencies change. Private acquisition/integrity worksheets remain ignored.

Acceptance: account for all direct parser/multi-control sites in exact amdv.c; close selected callers through VSYNC, low-latency kthread, V4L DQBUF, mapping ioctls/VFM and loader/device-core entry. Distinguish seed built-in __exit_p exclusion, implicit IRQ RCU drain, rejected duplicate-registration witness, late remap and task-context control overlap. State minimal lifecycle transaction and separate decode/display retirement requirements.

Verification: baseline and final `python3 -m unittest discover -s tests -v`; focused model tests with enumerator red/green and paired positive/negative schedules; fresh acquired/reused hashes, exact callback-site census, disassembly word comparison and document links; `bash -n .envrc`; Python TOML parse; working/cached diff checks; independent read-only review. Nix/uv sync/build/install commands excluded by task authorization. Stage exact task files, local atomic commit, direct-closeout then handoff only after passing bounded research checks.
