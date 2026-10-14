# dovi-ko-reverse-eng

Research workspace for the Dolby Vision `dovi.ko` used with CoreELEC on Ugoos
AM6+/AM6B+ (Amlogic S922X-J).

**Status:** patched module and CoreELEC image acquired; source revisions pinned
and downloaded; image identity, 17 CRC records and callback slots compared.
15 CRCs match; 2 differ. No replacement C or hardware validation. See
[acquisition evidence](docs/8wj-acquisition.md),
[image/ABI findings](docs/lrs-image-abi.md),
[parser lifecycle](docs/4mk-parser-lifecycle.md),
[bounded process contract](docs/w0i-process-contract.md),
[bitstream/header bounds](docs/r8x-header-bounds.md), and
[header/reference validation](docs/3sm-header-references.md).

## Setup

Install Nix with flakes enabled and direnv with nix-direnv integration, then:

```sh
direnv allow
uv sync --locked
```

Alternatively, run `nix develop` and then `uv sync --locked`. Nix provides Python
3.13, uv, Git, ripgrep, `file`, and LLVM inspection tools. No Python dependencies
or distributable package are needed yet. Shell outputs cover x86-64 Linux,
AArch64 Linux, and Apple Silicon macOS; the pinned nixpkgs no longer supports
Intel macOS. See [CONTRIBUTING.md](CONTRIBUTING.md) for checks and workflow.

## Research target

[Source reconnaissance](docs/firmware-sources.md) distinguishes the Ugoos vendor
firmware from the separately supplied module used by CoreELEC. The exact device
variant and module/kernel pair must be established before reconstruction.

Acquisition and initial ELF inventory are recorded for the 20261013 Amlogic-no
candidate. Image identity now corroborates the pinned build; callback-table
bounds and full ABI equivalence remain open. Static multi-parser lifecycle now
maps three owned allocations, ignored flags and shared counter state. The bounded
DOVI process trace records framing, fixed output limits, partial-output behavior
and unsafe short/all-zero input paths. Static vectors are not runtime results.
Bitstream/header readers lack logical exhaustion errors and can consume stale
slot bytes or recycle tail bits. Header acceptance is not valid-RPU proof.
Header/reference validation now maps narrowed fields, persistent bitmap state
and a static accepted-header-to-NULL-reference error sequence. No independent
format or runtime oracle exists. Next: bounded oracle/harness specification;
execution and hardware tests remain separate gates.
Source pins and successful module loading would not alone establish functional
compatibility.

Longer-term goal: recover testable behavior and implement maintainable C with a
small kernel/hardware adapter. This is a proposed direction, not an established
architecture. Compiling against one kernel does not prove correct video output;
"any Linux kernel" is not a supportable compatibility promise. Vendor interfaces,
architecture, hardware, and firmware dependencies must first be measured.

Keep binary inputs under ignored `artifacts/`. Public download availability does
not establish redistribution rights or a license for reconstructed code.
