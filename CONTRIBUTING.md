# Contributing

Use a Bead for each meaningful change. Start with `bd prime`, `bd ready`, and
`agnt work direct-start <id> --claim`. Use Pi planning, verification, and review
skills when relevant; keep plans under `.pi/plans/`.

## Environment

Review `.envrc`, then run:

```sh
direnv allow
uv sync --locked
```

Without direnv, use `nix develop`. Nix supplies Python 3.13, uv, Git, ripgrep,
`file`, and LLVM tools including `llvm-readelf` and `llvm-objdump`.
Use `uv run` for Python work. There is no installable Python package yet.

## Test commands

```sh
bash -n .envrc
nix flake check --no-build --all-systems
nix develop --command uv sync --locked
nix develop --command uv run --locked python -c 'import tomllib; tomllib.load(open("pyproject.toml", "rb"))'
nix develop --command uv run --locked python -m unittest discover -s tests -v
git diff --check
git diff --cached --check
```

These check scaffolding, the offline CRC reader's synthetic fixtures, and
finite test-only lifecycle/order and framing/history models—not firmware behavior
or kernel scheduling. The [parser/control model](docs/parser-control-lifetime.md)
states its source gates, SC interleaving assumptions and hardware limits.
[Parser framing/history checks](docs/parser-framing-history-contract.md) use only
synthetic bytes and arithmetic: no vendor execution, dangerous copies or independent
decoder oracle. [Display protocol checks](docs/display-static-protocol.md) model
qualified stop/rearm, shadow readback and required all-owner retention; they do not
execute extracted C or prove physical latch/drain. [Identity collector checks](docs/display-stock-observability.md)
use temporary files and simulated kernel metadata, never SSH. `tools/device_identity.py`
requires a separate exact reviewed device preflight for `--collect` (identity/name
inventory), `--trace-descriptors` (six fixed tracefs descriptors), or
`--trace-readiness` (fixed options/buffer/event metadata and instance names).
All modes are read-only; collection success does not admit tracing activation.
Tests do not grant remote execution authority.
Add focused tests when adding analysis code. The CRC reader
requires independently established table offsets and format; see
[image/ABI findings](docs/lrs-image-abi.md). A successful host shell does not
prove Linux kernel compatibility.

## Evidence and completion

Keep acquired binaries in ignored `artifacts/`; record hashes and provenance in
docs. Do not load or execute unknown modules. Keep inferred behavior distinct
from directly observed behavior and independently implemented code.

Request review for substantive changes. Commit only authorized task-owned files,
then use `agnt work direct-closeout <id> --outcome success --reason "..."`.
Closeout exports/verifies portable Beads state; it does not push. No Git remote,
hooks, CI, or release automation is configured by this bootstrap.
