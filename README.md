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
- **Clean-room C11 engine (`include/`, `src/`, `Makefile`):**
  - `include/dovi_abi.h` — compile-time `_Static_assert`-verified Amlogic G12B
    Core 1/2/3 register, LUT, metadata, InfoFrame, and 1,800-byte composer ABIs
  - `include/dovi_rpu.h` & `src/dovi_rpu.c` — bounds-checked RPU parser (framing,
    H.265 `00 00 03` strip, MPEG-2 CRC-32, polynomial/MMR/NLQ, `detect_MEL`,
    DM CMv2.9/CMv4.0 ext blocks, `use_prev_vdr_rpu_flag` cache, composer & DM
    serializers), verified field-for-field against the retained 140-byte Profile 7
    FEL vector
  - `include/dovi_ctrl.h` & `src/dovi_ctrl.c` — integer-only ST 2084 PQ12↔Q18,
    VSVDB v0/v1/v2 parser, 31B Dolby & 28B HDMI 1.4b VSIF builder, CTA-861.3
    HDR10 InfoFrame builder, Core 1/2/3 register & LUT synthesizer (TV-led,
    LLDV, HDR10/SDR)
- **Next up:** See the tracked open-work list in
  [docs/mainline-integration-spec.md](docs/mainline-integration-spec.md#5-open-work-tracker).

## Key Reference Docs

- [docs/mainline-integration-spec.md](docs/mainline-integration-spec.md) — clean-room
  engine architecture, observed G12B Core 1/2/3 register flow, mainline
  integration blueprint, and open-work tracker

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
nix develop --command make all test
nix develop --command uv run --locked python -m unittest discover -s tests -v
```
