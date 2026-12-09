# dovi-ko-reverse-eng

Reverse engineering and clean-room reconstruction workspace for the Dolby Vision
`dovi.ko` module used with CoreELEC on the Ugoos AM6B+ (Amlogic S922X-J).

Ultimate goal: enable full Dolby Vision (including Profile 7 FEL) playback on a
modern mainline Linux kernel — starting on the AM6B+ alongside
`../linux-ugoos-am6b` and extending to other capable hardware.

## Current Status

- **Acquired artifacts** (under ignored `artifacts/`):
  - Patched `5.15_2.6_dovi_patched_fix_fel.ko` (471,896 bytes)
  - CoreELEC 22 Piers nightly image (`20261013`) and pinned `CoreELEC`,
    `linux-amlogic`, `common_drivers`, and `media_modules-aml` source archives
  - Recovered CoreELEC 22 rc1 kernel config from packaged `configs.ko`
- **Completed analysis:**
  - ELF inventory, symbol/CRC comparison (15/17 match pinned kernel, 2 differ),
    and 10 CFI callback slots
  - Static parser lifecycle, framing/header bounds, and control-settings layout
  - Isolated `libdovi` 3.4.0 + `libplacebo` Profile 7 FEL metadata/composition
    verification
  - Mapping of the vendor 5.15 Amlogic display/decode/DV pipeline against
    mainline Linux `v7.2.11`
  - Live CoreELEC 22 rc1 observation confirming VSYNC -> `amdv_control_path` ->
    `update_stb_core_setting_flag` -> `vsync_rdma_config` execution order
- **Next up:**
  - Coordinated with `../linux-ugoos-am6b` (first priority: getting a real
    mainline `v7.2.11` kernel + DTS built for the AM6B+)
  - Decompiling and reconstructing clean-room C for the `dovi.ko` core RPU /
    control engine and defining its mainline integration interface

## Key Reference Docs

- [docs/8wj-acquisition.md](docs/8wj-acquisition.md) — acquired binary and
  source archive provenance
- [docs/lrs-image-abi.md](docs/lrs-image-abi.md) — ELF/ABI and kernel CRC table
  analysis
- [docs/4mk-parser-lifecycle.md](docs/4mk-parser-lifecycle.md) &
  [docs/w0i-process-contract.md](docs/w0i-process-contract.md) — parser state
  and processing contract
- [docs/control-settings-access-bounds.md](docs/control-settings-access-bounds.md)
  — control settings struct and bounds
- [docs/mainline-contract-reconciliation.md](docs/mainline-contract-reconciliation.md)
  — vendor vs. mainline pipeline contract map
- [docs/3qp-libdovi-comparison.md](docs/3qp-libdovi-comparison.md) &
  [docs/6m3-composition-case.md](docs/6m3-composition-case.md) — `libdovi` and
  composition checks

## Setup

```sh
direnv allow   # or: nix develop
uv sync --locked
uv run --locked python -m unittest discover -s tests -v
```
