# Project Instructions

## Purpose

Reverse engineer the Dolby Vision `dovi.ko` module used with CoreELEC on the
Ugoos AM6B+ (Amlogic S922X-J), recover clean-room C behavior for RPU/metadata
processing and display control, and integrate Dolby Vision / FEL support on
modern mainline Linux alongside `../linux-ugoos-am6b`.

## Engineering Workflow

- Prioritize concrete technical progress: disassembly/decompilation, clean-room C
  reconstruction, focused test fixtures, and integration prototypes.
- Keep documentation concise and factual. Do not generate tracking bureaucracy,
  redundant plans, or repetitive legalistic disclaimers.
- Separate directly observed behavior (disassembly, runtime readings, test
  vectors) from hypotheses or inferred behavior.
- When authoring, reviewing, or preparing Linux kernel integration patches for
  `../linux-ugoos-am6b`, load the **`linux-kernel-dev`** skill via
  `domain-runbooks` (`~/.agents/knowledge/skills/linux-kernel-dev/SKILL.md`) and follow upstream
  `Documentation/process/coding-assistants.rst` and `generated-content.rst`
  (human-only `Signed-off-by:`, accurate `Assisted-by:`, and explicit disclosure
  of untested/unverified paths).
- Commit clean, focused changes locally as milestones are verified. Ask before
  pushing to remotes or rewriting shared history.

## Safety & Provenance

- Keep vendor binaries, firmware, and extracted archives under ignored
  `artifacts/`. Never commit vendor binaries or apply an open-source license to
  proprietary binaries.
- Record source URL/origin and SHA-256 when adding new binary artifacts.
- Hardware access to the AM6B+ (`root@10.11.0.22`, CoreELEC USB stick with a
  verified backup under `artifacts/coreelec-usb-backup-2026-12-10/` and one-shot
  auto-reverting `/flash/cfgload` + 90s watchdog for mainline `uInitrd` tests):
  - SSH inspection and non-destructive testing on the running AM6B+ (CoreELEC or
    mainline `initramfs`) may be run directly without prompting the user. Prefer
    plain single `ssh` / `scp` commands (avoid `&&` chains or `$(...)`) so CLI
    prefix auto-approval sticks.
  - Still ask before modifying eMMC, flashing partitions, or altering CoreELEC's
    core boot/system files (`kernel.img`, `dtb.img`, `SYSTEM`, `sda2`).

## Environment & Verification

`flake.nix` pins Nix tools (Python 3.13, `uv`, `git`, `ripgrep`, `file`, LLVM
inspection tools); `uv.lock` pins Python dependencies.

```sh
nix develop --command uv run --locked python -m unittest discover -s tests -v
git diff --check
```
