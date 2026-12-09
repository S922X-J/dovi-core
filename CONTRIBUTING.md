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
inventory), `--trace-descriptors` (six fixed tracefs descriptors),
`--trace-readiness` (fixed options/buffer/event metadata and instance names), or
`--perf-support` (readiness plus CPU/PMU/policy and standard-library FFI availability),
`--atomic-support` (adds installed-libatomic link/file metadata only), or
`--active-path` (five fixed Dolby/primary-video/RDMA software flags,4096-byte caps).
These metadata modes do not open perf events, load the library or write controls.
`--kodi-discovery` additionally requires its frozen two-module bundle and exact
preflight: no-follow sender metadata plus three fixed loopback status queries.
`tools/device_kodi.py` never starts/stops media; synthetic tests mock sockets/filesystem,
cover notification/error privacy, stream framing and exact receive bounds. See
[Kodi discovery](docs/kodi-control-discovery.md); sender execution remains untested.
`--display-status` uses a separate reviewed bundle: cached HPD, two fixed Kodi display
booleans and six selected fields from bounded default-profile CEC XML candidates.
Tests cover strict XML/type/selection/cap checks; no live CEC poll, wake or settings
write. Persisted candidates are not active-profile or effective-policy attestation.
`--player-state` adds fixed readiness/window queries; `--kodi-dialog` reads bounded
primary labels only after a fresh matching OK-dialog context, without dismissal.
`--kodi-signal` scans bounded process names, then reads only selected Kodi executable
link/signal metadata; no executable content, command lines, RPC or signals.
`tools/device_playback.py` defaults to no-open capability. A separately frozen,
reviewed normal disarmed rehearsal and a finite actual SSH-loss test passed; no
admitted playback entry exists yet. Private disconnect tests also cover exact receipt
ownership/removal and strict transcript admission. Synthetic clocks/socketpairs cover
one-shot ordering, lease loss, partial writes and unresolved pending Open; they do not
replace live evidence or prove universal cleanup.
`--media-location` and `--media-stat` require private pinned selection/baseline bundles.
`tools/device_media.py` stops discovery at network mounts/links; separately admitted
file metadata uses an owned deadline worker and ARM64 `openat2` path handles with
no-cross-mount/no-symlink/beneath constraints. Tests mock native calls and worker
failure/reap paths; no media content or playback. See [selected media](docs/selected-media-validation.md).
`tools/device_perf.py` is different: its fixed count window mutates stock perf state
and requires a separate pinned runner/preflight; no direct CLI execution. Offline
perf tests replace native calls and check errors/cleanup/ABI; the local alarm/pipe
check is not live perf-drain proof. `tools/device_perf_raw.py` additionally requires
reviewed installed-library/read-only/atomic ABI gates before its single CPU0 event
and private mapping. Synthetic tests cover published-prefix parsing, loss rejection,
PID/padding exclusion, immutable-tail/head/count checks and unmap-before-close errors;
no native perf/library call is made by those tests. See the [sampling result](docs/perf-encline-observation.md).
`tools/device_perf_probe.py` supports fixed `amdv_control_path` with
`observation=control_presence`, and fixed `update_stb_core_setting_flag` with
`observation=accepted_result_presence`; legacy strict-window behavior remains separate.
Synthetic tests accept validated zero/multiple entries only with usable anchors and
count/time/loss/head/resource checks. Zero/outside-only is inconclusive, not absence
or positive evidence. See the [presence result](docs/dv-control-path-presence-observation.md);
its private outer verifier checks retained transport, seals, nonce joins and Stop order.
The [host accepted-result witness](docs/host-accepted-result-observation.md) retains
separate target/mode and one-use admission; its outer tests also cover transport
envelope/timestamp drift and outside-only diagnostics. Never rerun consumed
builders, seals or fixture-writing suites. Tests do not grant remote execution authority.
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
