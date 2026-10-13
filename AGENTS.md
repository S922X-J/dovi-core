# Project Instructions

## Purpose

Investigate the Dolby Vision `dovi.ko` used with CoreELEC on Ugoos AM6+/AM6B+
(S922X-J). Recover evidence-backed behavior before attempting C reconstruction.
Do not promise compatibility with every Linux kernel or hardware platform.

## Workflow

- Use Beads for persistent work and `.pi/plans/` for implementation plans.
- Before code edits: `bd prime`, `bd ready`, then
  `agnt work direct-start <id> --claim`.
- State scope, affected interfaces, and verification before changing them.
- Use relevant Pi skills for implementation, review, and verification.
- Default to direct work; orchestration and separate worktrees are opt-in.
- Commit only with authorization. After a verified task-owned commit, use
  `agnt work direct-closeout <id> --outcome success --reason "..."`, then
  `handoff_bead`. Leave work open when commit/closeout is not authorized.
- Push, merges, deployment, branch/worktree deletion, history rewrite, hooks,
  and Beads remote changes require explicit approval. Preserve unrelated data.
- Dolt is canonical; `.beads/issues.jsonl` is an explicit portable export, not
  remote synchronization or a history backup. Preserve audit records.

## Evidence and safety

- Keep firmware, modules, and extracted trees under ignored `artifacts/`.
- Obtain approval before downloading binary artifacts. Do not load modules,
  execute firmware, flash devices, or mount untrusted filesystems by default.
- Record source URL, retrieval time, SHA-256, container/member path, and tool
  versions for each acquired artifact. Separate observations from hypotheses.
- Do not infer ELF architecture from a CoreELEC image filename.
- Do not commit vendor binaries or assign them an open-source license.

## Environment

`flake.nix` pins tools; `uv.lock` pins Python dependencies. Use `direnv allow`
after reviewing `.envrc`, then `uv sync --locked`. Optional shell snippets go
in tracked `.envrc.d/` or ignored `.envrc.local.d/`.

## Verification

```sh
bash -n .envrc
nix flake check --no-build --all-systems
nix develop --command uv sync --locked
nix develop --command uv run --locked python -c 'import tomllib; tomllib.load(open("pyproject.toml", "rb"))'
nix develop --command uv run --locked python -m unittest discover -s tests -v
git diff --check
git diff --cached --check
```

Offline CRC-reader tests use synthetic fixtures. Add a focused test with each
nontrivial analysis tool; kernel builds and hardware tests are separate gates.

## Documentation

Keep `README.md`, `CONTRIBUTING.md`, and `docs/firmware-sources.md` aligned with
tools, evidence, and actual limits. Avoid treating forum reports as binary proof.
