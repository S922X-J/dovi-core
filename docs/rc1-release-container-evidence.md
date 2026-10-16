# rc1 GitHub build instructions and measured release members

Bead: `dovi-ko-reverse-eng-c54.17`. Checked: 2026-10-16 UTC.

## Result and limits

**One official update tar acquired and verified; 91 member hashes measured.**
GitHub build scripts and package instructions explain the build path. They do
not establish the actual release invocation, generated configuration, compiler
bytes, cache/restore decisions or a device's installed/loaded state.

This is partial progress on `c54.17`, not closure of its build/reference identity
gaps. The [five-layer provenance contract](rc1-build-provenance.md) still applies.
No maintainer recipient or reference device was supplied; neither is recorded as
a denial. No maintainer contacted, device accessed, build/install performed,
payload executed, filesystem mounted, firmware decoded or binary redistributed.
Pictures/VDIN and playback remain deferred; integration remains NO-GO.

Recovery used only `bd show dovi-ko-reverse-eng-c54.16`,
`bd show dovi-ko-reverse-eng-c54.17` and their referenced artifact chains. No prior
transcript or other historical Bead was recovered. Frozen CE revision remains
`75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af`; Linux target remains
`a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea` (v7.2.11).

## GitHub instructions and build entrypoints

**O** = `artifacts/dovi-ko-reverse-eng-c54.17/oracle/`.
Eight pinned GitHub text files were retrieved and matched against the complete
CE tree retained by `c54.1`. O `source-acquisitions.json` records URLs, times,
HTTP status, size, SHA-256 and Git blob joins. Files are named
`ce-<upstream path with / replaced by __>.body`.

| Source at the frozen CE revision | Observation |
| --- | --- |
| `README.md:7–9`, `STANDARDS.md:21–25` | Link contribution/package guidance; require full Git revisions in package recipes. These are instructions, not release records. |
| `CONTRIBUTING.md:44–49` | Requests a clean build and unmodified clone when reporting failures; retains LibreELEC wording. Does not attest that this release used a clean build. |
| [Makefile](https://raw.githubusercontent.com/CoreELEC/CoreELEC/75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af/Makefile):1–10 | Default `all` selects `release`; `make release` runs `./scripts/image release`; `make image` instead runs `./scripts/image mkimage`. |
| [scripts/image](https://raw.githubusercontent.com/CoreELEC/CoreELEC/75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af/scripts/image):9–30,156 | Loads options/multithread helpers, runs dependency checks and toolchain setup, then dispatches the image build. Merely sourcing/running it is not read-only inspection. |
| `scripts/build_mt:6–16` | Loads the same options/multithread helpers, checks dependencies, sets up host/target toolchains and dispatches requested packages. Not a release build transcript. |
| `scripts/checkdeps:98–108,253–291` | Includes QEMU requirement for native aarch64 Amlogic-ce builds; can prompt for privileged package installation. Read as text only. |
| [packages/README.md](https://raw.githubusercontent.com/CoreELEC/CoreELEC/75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af/packages/README.md):13–42,157–186,188–209 | Documents recipe hashes, hooks, late binding and installation directories. Explicitly excludes top-level hidden staging directories from the image. Documentation's required `PKG_SHA256` is not evidence that every actual recipe supplies one. |
| `scripts/image:242–265,279–289,329–352` | Strips module debug data, copies staged kernel, creates SYSTEM, copies both into the release tree, writes MD5 files and creates a tar/SHA-256 sidecar. These transformations separate build outputs from packaged bytes. |

Re-read retained `c54.1` CE `config/options:24–66,124–135` and intake R1
`projects/Amlogic-ce/packages/linux/package.mk:71–117,138–188,236–254`:
tracked defaults choose Amlogic-ce / Amlogic-no / aarch64, but local/home options
can override them. The kernel recipe restores earlier `.config`/exports or edits
the seed; it generates GPIO data, runs `oldconfig`, and builds kernel/modules.
The [effective stack report](rc1-effective-source-stack.md) retains exact pins,
patches and compiler-selection evidence. None of these vendor scripts was run.

A source-derived entrypoint, **not an observed release command or an instruction
to execute in this investigation**, is:

```sh
PROJECT=Amlogic-ce DEVICE=Amlogic-no ARCH=aarch64 make release
```

Actual cwd/environment/options, official/version overrides, host tools and
cache state are still needed to attribute the published tar to a particular
build. No speculative rebuild replaces those records.

## Approved container and member evidence

User authorized the tar download and explicitly selected `curl`; approval
`dovi-ko-reverse-eng-wyy` records that authorization. Separate approval
`dovi-ko-reverse-eng-dz2` authorizes offline inventory and named-member hashing.
Neither grants device access, maintainer messaging, firmware analysis or installs.

- Official URL: `https://github.com/CoreELEC/CoreELEC/releases/download/22.0-Piers_rc1/CoreELEC-Amlogic-no.aarch64-22.0-Piers_rc1.tar`.
- Release `399241046`, asset `608550312`; live asset metadata and tag rechecked
  before download. No identity drift in selected asset fields or tag.
- Retrieval: `2026-10-16T19:33:44.647095+00:00` to
  `2026-10-16T19:33:48.469757+00:00`; HTTPS, one redirect, HTTP 200.
- Measured bytes: **441231360**; SHA-256
  `d9df062a7d744f8db026bac29d8e081ccc51e0eb43d6ea85ef81a5ee1a3a6365`,
  equal to the server declaration. This is integrity/correspondence evidence,
  not independent signature authentication.
- Local file: O `rc1-update.tar`, mode `0600`. Tools: curl 8.20.0 and Python
  3.15.0 standard-library `tarfile`/`hashlib`. Download cap 512 MiB, timeout 600 s;
  no retries, mirrors, image or compiler downloads.
- O `acquisition.json`, `download.headers`, `download.curl.json` and
  `download.stderr` retain exact command, redirect/time/status and measured hash.
  Browser release navigation was preliminary only; the download used curl.

O `inspect_tar.py` validates the archive before streaming allowed members. It
rejects absolute/traversal/duplicate paths, unexpected roots, links, special and
sparse entries, and out-of-file spans. Limits: 20000 entries, 2 GiB declared
regular-file bytes. Synthetic unsafe-path/type/duplicate checks run first.
No member is extracted to a filesystem or executed.

Observed **236 entries: 225 regular files, 11 directories; 441000140 declared
regular-file bytes**. O `archive-inventory.json` retains all names/types/sizes.
O `member-identities.json` joins the outer hash to **91** measured regular
members: KERNEL, SYSTEM, their two checksum files, and 87 `.dtb` files under
`3rdparty/bootloader/`. Checksum-file hashes do not constitute MD5 validation.

All member paths below are relative to tar root
`CoreELEC-Amlogic-no.aarch64-22.0-Piers_rc1/`:

| Member | Bytes | Measured SHA-256 |
| --- | ---: | --- |
| `target/KERNEL` | 24379392 | `e22e42506a92fcae1a185f1a26bcb58b3f3b33812f7630777c0e6387b358c7ec` |
| `target/SYSTEM` | 388239360 | `6cc8c66a516361a87f6244c850337844acb55895b4d8fe932b72ea8681419e94` |
| `3rdparty/bootloader/device_trees/g12b_s922x_ugoos_am6.dtb` | 76503 | `51523465f6cc06a64ed0ea90ab81d88e449633876e4ec819b6c2f26da174aee2` |
| `3rdparty/bootloader/device_trees/g12b_s922x_ugoos_am6b.dtb` | 76551 | `87e157978cbaa4bdb78f30d98f74338cd55d934e058fb0b9df30ea04e2e93e7a` |

Both named Ugoos candidates exist. Names do not establish selected board/DT,
architecture, effective FDT or loaded bytes. KERNEL/SYSTEM were hashed as opaque
members; no internal format or ELF architecture was inferred from filenames.

No standalone `.config`, `auto.conf`, `autoconf.h`, `utsrelease.h`, `compile.h`,
`gpio_data.h`, `Module.symvers` or `System.map` appears in this tar inventory.
This is **not** an absence claim about files inside SYSTEM or embedded in KERNEL.
Outside bootloader/licenses/target, the regular entries are CHANGELOG, README.md
and RELEASE. Package instructions explain why hidden build staging need not ship.

## Five-layer ledger and exact next gates

| Layer | Established now | Remaining evidence / owner |
| --- | --- | --- |
| Seed | Previously retained source seed and selected source pins; no pin changed | Not a generated `.config`; retain `c54.6` source distinction. |
| Configured | Recipe branches and generated-output locations identified | Final `.config`, generated headers/GPIO, job/tool association. No standalone tar members; SYSTEM/embedded contents unchecked. `c54.8` needs actual config/exports/commands. |
| Build / packaged | Measured tar and 91 member hashes, including kernel/SYSTEM and DT candidates | Original compiler/wrapper/tool bytes, invocation/cache/patch/restore records, unstripped outputs and build-to-package manifest. Source predicts module/firmware placement in SYSTEM; actual presence and identities remain unchecked. `c54.12` still needs selected firmware members and lawful access review. |
| On-disk | No device observation | Owner-selected hardware/revision, boot medium, transport/account and exact read-only allowlist/approval absent. `c54.14/.16/.19` cannot choose AM6 versus AM6B merely from packaged names. |
| Loaded | No load-time measurement | Same-boot kernel/config/FDT/module/firmware evidence and measurement limits. Even matching disk hashes would not prove resident bytes. `c54.5` must retain this gap. |

**Tool blocker:** `unsquashfs`, `readelf`, `llvm-readelf` and `rea` were absent
from this session's PATH. A bounded Nix-store directory lookup found no
`squashfs-tools-*`/`squashfsTools-*` installation. This is not a claim that no
parser exists anywhere. The project flake lists LLVM, but its shell was not
realized or entered. No dependency installed and no replacement SquashFS parser
written. Further member extraction/filesystem inspection needs a named available
parser/version, exact local paths and allowlist, or separate tool-setup approval.

**Records/contact blocker:** no authorized release-maintainer recipient/channel
or supplied build records. The earlier zero public CI query results remain
historical observations, not a freshly repeated or universal absence claim.
Existing-record requests remain preferred over a rebuild, sanitized and capped
at 64 MiB under the prior proposal. No request was sent.

**Device blocker:** no bound device or permission; snapshot proposal remains
unexecuted. Do not convert missing user details into refusal or claim the device
cannot expose evidence. No target writes or rollback: any needed mutation stops
work. Preserve local partial evidence; no automatic cleanup or deletion.

## Verification

O `verification.md` records fresh checks and limitations; `baseline-checks.json`
and final checks cover native Python offline tests, shell/TOML syntax and diff
hygiene. Acquisition hashes/source blobs and archive/member joins are checked
separately; those checks do not prove the release build or runtime behavior.
Nix/uv installation/build-dependent matrix, kernel builds, devices, load-time
identity, FEL precision and physical transport remain unverified.
