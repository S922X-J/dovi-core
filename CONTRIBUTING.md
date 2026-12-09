# Contributing

## Environment

Enter the pinned dev shell with `direnv allow` (after reviewing `.envrc`) or
`nix develop`, then sync Python tooling with `uv sync --locked`.

Nix provides Python 3.13, `uv`, Git, `ripgrep`, `file`, and LLVM tools
(`llvm-readelf`, `llvm-objdump`).

## Verification

```sh
bash -n .envrc
nix flake check --no-build --all-systems
nix develop --command uv run --locked python -m unittest discover -s tests -v
git diff --check
```

Add a focused unit test for any nontrivial analysis tool or C reconstruction
component.

## Binary & Legal Hygiene

- Keep acquired vendor binaries, firmware, and extracted trees in ignored
  `artifacts/`.
- Record origin and SHA-256 for acquired binary artifacts.
- Keep clean-room C implementations clearly separated from vendor disassembly
  notes and reference binaries.
