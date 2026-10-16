# rc1 build provenance and generated-artifact identity

Bead: `dovi-ko-reverse-eng-c54.6`. Checked: 2026-10-16 UTC.

**Follow-up:** [Measured rc1 release evidence](rc1-release-container-evidence.md),
`c54.17`, records an approved tar, 91 member hashes, GitHub build instructions,
SYSTEM inventory and configuration recovered from packaged `configs.ko` using
isolated container tools. Approved device reads now confirm kernel/SYSTEM/configs
package joins and selected dovi.ko file identity; snapshot stopped before final
boot/config checks. Boot/live DT hashes differ from release DTBs. User lacks
original logs and fresh public CI queries return zero; config-to-KERNEL and
loaded-byte correspondence remain unresolved. The source-only result and
unexecuted proposal below are the historical `c54.6` boundary, not a claim that
no later acquisition occurred.

## Result and scope

**Release asset declarations resolved; actual build outputs and running bytes
remain unattested.** The public release API names an update tar and Generic image
with SHA-256 digests. It publishes no standalone build logs, generated config,
headers, export map or toolchain manifest among its 11 uploaded assets. Queries
for this commit's public Actions runs, check runs and statuses return zero.
These are bounded observations, not proof that private, external or expired
build records never existed.

This closes the source-only investigation through its unavailable-record and
bounded-proposal acceptance path. It does **not** close the provenance gap.
The [effective source stack](rc1-effective-source-stack.md) remains the input
inventory; [port-planning NO-GO](mainline-integration-feasibility.md) remains.
No binary, compiler or firmware was acquired or executed; no build/install,
module loading, filesystem mounting, device access, deployment or push occurred.
Pictures/VDIN remain deferred. The proposal below is **not approval to execute**.

Recovery used only `bd show dovi-ko-reverse-eng-c54.4`, `bd show
dovi-ko-reverse-eng-c54.6` and referenced artifacts; no prior transcript or other
Bead history. Changes are this report and pointers in README, firmware sources,
source intake and effective source stack. No product code, callers, tests,
fixtures, configuration, exports, dependencies or public interfaces change.

## Evidence coordinates

Frozen CE revision: `75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af`, tag
`22.0-Piers_rc1`; selection Amlogic-ce / Amlogic-no / aarch64. Linux target remains
`a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea` (v7.2.11). No pin moved.

- **O** = `artifacts/dovi-ko-reverse-eng-c54.6/oracle/`.
- **P** = `artifacts/dovi-ko-reverse-eng-c54.1/oracle/`: prior source inventory,
  tree, Android metadata, build helpers and patch dry-run.
- **R1/R4/R5** = `artifacts/dovi-ko-reverse-eng-ujf/oracle/`
  `R1.body`, `R4.body`, `R5-expanded.body`: linux recipe, device options and seed.
- **CE path:lines** refers to pinned upstream source, not executed/generated
  files. O contains `ce-scripts__image.body`, `ce-scripts__install.body`,
  `ce-scripts__mkimage.body`, `ce-config__show_config.body`,
  `ce-bootloader-release.body` and `ce-README.md.body`. Other CE helpers are in P
  as `ce-<path with / replaced by __>.body`.

O `acquisitions.json` and `followup-acquisitions.json` record requested/final URL,
UTC times, command, status, byte count, SHA-256 and direct-response
`container_member: null`; headers, stderr and curl metadata remain alongside
bodies. O `source-inventory.json` adds source-path/Git-blob joins. O
`asset-identities.json` contains all 11 **server-declared**, not locally measured,
asset identities. Source-only hashes establish retained integrity and repository
correspondence, not independent signature authenticity.

## Public records: what was returned

| Record | Retained result and exact scope |
| --- | --- |
| [Release API](https://api.github.com/repos/CoreELEC/CoreELEC/releases/tags/22.0-Piers_rc1) | O `release.body`: release ID `399241046`, published `2026-10-03T21:26:48Z`, prerelease, `immutable=false`, `target_commitish=coreelec-22`; release notes, not a build transcript |
| [Tag ref](https://api.github.com/repos/CoreELEC/CoreELEC/git/ref/tags/22.0-Piers_rc1) | O `tag-ref.body`: object type commit, full CE SHA above. Resolves tag separately from mutable `target_commitish` branch name |
| [Uploaded assets](https://api.github.com/repos/CoreELEC/CoreELEC/releases/399241046/assets?per_page=100) | O `assets.body`: complete single page, 11 assets, same IDs as release response, no next-page Link. Ten `.img.gz` files and one `.tar`; no standalone `.sha256`, `.config`, `Module.symvers`, `System.map`, headers, logs or attestations. Automatically offered source archives are not uploaded build records |
| [Actions runs at CE SHA](https://api.github.com/repos/CoreELEC/CoreELEC/actions/runs?head_sha=75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af&per_page=100) | O `runs.body`: HTTP 200, `total_count=0`, `workflow_runs=[]` |
| [Check runs at CE SHA](https://api.github.com/repos/CoreELEC/CoreELEC/commits/75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af/check-runs?per_page=100) | O `checks.body`: HTTP 200, `total_count=0`, `check_runs=[]` |
| [Combined status at CE SHA](https://api.github.com/repos/CoreELEC/CoreELEC/commits/75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af/status?per_page=100) | O `status.body`: HTTP 200, `total_count=0`, `statuses=[]`, aggregate `state=pending`. Empty aggregate is not evidence of a still-running build |
| Tracked CI and announcement | P complete CE tree (`truncated=false`) has no `.github/workflows/` paths. O `announcement.body` is the official topic's JSON response; first post announces rc1, not build provenance. Neither excludes an external build service |

Two useful acquisition coordinates from the asset API:

| Uploaded asset | ID / bytes | Server-declared SHA-256 |
| --- | --- | --- |
| `CoreELEC-Amlogic-no.aarch64-22.0-Piers_rc1-Generic.img.gz` | `608552759` / `380363824` | `21fc51990355adfb0f8e98df4dbd278cbb554ba346cba8e8f7c60bc4188a3eca` |
| `CoreELEC-Amlogic-no.aarch64-22.0-Piers_rc1.tar` | `608550312` / `441231360` | `d9df062a7d744f8db026bac29d8e081ccc51e0eb43d6ea85ef81a5ee1a3a6365` |

No payload request or member listing was made. These digests identify declared
containers, not their kernel, module, DTB, firmware or installed counterparts.
The filename does not establish ELF architecture or the board's selected DTB.
Release metadata is mutable; retain this snapshot and stop on later identity drift.

## Why labels, stamps and packaging do not prove a build

### Invocation and overrides

CE `config/options:24–66,75–84,124–143` selects defaults and host compiler paths,
then sources both checkout and home `.coreelec/options`, then selects local
ccache. Their release-time contents **or absence** and the actual command and
environment are missing. Do not substitute a plausible `PROJECT=...` command.

New source evidence, CE [scripts/image](https://raw.githubusercontent.com/CoreELEC/CoreELEC/75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af/scripts/image):63–67,94–106,119–120,174–190:

- `CUSTOM_GIT_HASH`, when nonempty, supplies `GIT_HASH`; otherwise `git rev-parse
  HEAD` supplies it. `/etc/os-release` writes this value as `BUILD_ID`.
- `OFFICIAL=yes` produces the `official` label. That is a build input, not a
  cryptographic attestation of who built the bytes.
- `DISTRO_ARCH` uses device/project and userland target architecture; it does not
  inspect any ELF file. A matching installed label cannot prove clean checkout,
  exact compiler, generated config or loaded-module identity.

CE `config/show_config:19–42` prints build-system LTO/LLVM, flags and local ccache,
not the final kernel `.config`. Its line 140 also prints a root-password field:
request **sanitized selected log fields**, never indiscriminate logs/environment.
Build-system `LTO_SUPPORT`, compiler banner `+lto` and kernel `CONFIG_LTO_*` are
three distinct facts.

### Reuse and patch evidence

| Mechanism | Source evidence | Required release record |
| --- | --- | --- |
| Build cache | CE `scripts/build:44–59` exits before unpack when saved deep hash/debug match; `599–602` writes name/hash/debug stamps | Actual `${STAMPS}/linux/build_target`, relevant host/driver/tool stamps, skip/build decisions and originating output manifest |
| Unpack cache | CE `scripts/unpack:35–63,124–205,224–227` can return before patching; `SKIP_CLEAN_ON_PACKAGE_CHANGE` and `PKG_SKIP_PATCHES` affect reuse/patching | `.libreelec-unpack` contents for linux/common_drivers/media/bl30, actual flags, unpack/patch logs and resulting-tree identity |
| Deep hash | CE `config/functions:1111–1128` hashes selected recipe/patch/need-unpack files and stamp values, excluding dot-named files from its file scan | Expanded input list and values. This is invalidation logic, not a hash of all generated outputs or proof that both private options files were absent |
| Restore branch | R1:71–117 restores `.image/.config`, runs `prepare`, restores `Module.symvers`, or copies/edits seed in fresh branch | Branch taken, restored-input hashes and original build/job; do not date reused outputs by the latest packaging job |
| Archive cache | CE `scripts/get_archive:4–7,50–65,79–82` trusts existing archive/stamp presence and expected digest versus stamp text; fresh download hashes bytes, but URL stamp writes primary `PKG_URL` even after mirror success | Actual serving/final URL, independently measured archive digest, URL/SHA stamp contents, cache decisions, `CHANGE_HASH` and local recipe changes |

P `patch-dry-run-verbose.txt` records local Apple patch 2.0-12u11, xpadneo Kconfig
hunk offset 265 and Makefile hunk offset 30 **with fuzz 1**. This is prior local
text-only evidence, not the release patch result. Ask for actual release patch
tool version, options, stdout/stderr, status and fuzz policy; do not infer success
or failure from the local tool's behavior.

### Generated outputs and packaging

R1:138–175 generates `common_drivers/drivers/bootloader/gpio_data.h` from BL30
`e08015a6b17fda21260c7a9c8bfd3c98ee2a61c1` and common_drivers CPU IDs. P retains
all 23 candidate `gpio-data.h` inputs. The recipe filters SoCs and formats rows
through shell/grep/awk; release-time input tree, tools and generated bytes are
still needed. No vendor generator was run here. R1:188 calls `oldconfig`;
R1:236–254 builds kernel/modules and collects DTBs.

R1:368–376 saves kernel, `System.map`, `.config`, `Module.symvers` under the
package's `.image` and copies DTBs to bootloader staging. CE
[scripts/install](https://raw.githubusercontent.com/CoreELEC/CoreELEC/75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af/scripts/install):147–168
excludes `./.*` from the ordinary package-to-image tar copy. Thus `.image` is
build staging, **not an ordinary installed path promised to exist on the device**.
Do not promise that downloading SYSTEM will recover all those files.

CE `scripts/image:242–265,322–352` uses staged System.map for depmod, strips
module debug data, copies the kernel separately, packages `target/SYSTEM` and
`target/KERNEL`, writes their MD5 files and computes a tar SHA-256 sidecar.
Device `bootloader/release:6–7` copies bootloader files to
`3rdparty/bootloader/`. CE `scripts/mkimage:341–345` computes an image-gzip
SHA-256 sidecar. CE `scripts/image:528–536` can remove kernel/system intermediates
and checksum sidecars. These are source behaviors, not proof of release flags or
actual container contents; the asset API publishes no sidecars in this snapshot.

Consequences: distinguish unstripped build module from packaged module, raw DTB
from combined/selected DTB, kernel build target from packaged KERNEL, and each
container's hash from member hashes. MD5 files would be packaging checks, not
independent authenticity evidence. No signature validation was performed.

## Five identity layers and exact missing records

| Layer | Established | Missing record / next resolution |
| --- | --- | --- |
| **Seed** | R5 SHA-256 `0c3596a997b295846a7820cb9d5184bf41cd5fff3ee1d88039b0c88894073a09`; `CONFIG_LTO_NONE=y`, full/thin LTO unset, no enabled `CONFIG_CFI_CLANG`, `CONFIG_MODVERSIONS=y`; Android compiler banner | Source selection only. Keep seed distinct from final `.config`; compare supplied configured output, do not infer CFI enforcement from `+lto` |
| **Configured** | Fresh/restore/oldconfig/GPIO generation paths traced above | Final `.config`, `include/config/auto.conf`, generated autoconf/utsrelease/compile headers and GPIO header with SHA-256, generating job and tool records. None are standalone public release assets or returned CI records |
| **Build / packaged release** | CE/kernel/common/media/BL30 pins in effective-stack report; two declared container digests above; packaging transforms traced | Actual Clang archive/member/wrapper hashes, host tools/libraries, compile/link command files, kernel and external-module `Module.symvers`, System.map, kernel, DTB, modules and firmware manifests; joins from build to packaged bytes. Public metadata does not supply them |
| **On-disk installation** | Only previously reported release/build labels; no device access here | Owner-selected device and boot medium; hashes and resolved paths of boot kernel/SYSTEM/DTB, module overlay and firmware files. Bind to acquired package members; do not assume update tar equals current storage |
| **Loaded state** | No loaded-byte attestation | Same-boot identity/time, running release/config if already exposed, effective FDT, loaded module inventory/build IDs where exposed, firmware-selection evidence. On-disk hashes cannot establish loaded module or resident firmware bytes; absent load-time measurement remains an explicit gap |

Android coordinate remains `7775eb113f960bc69a780b621d03a715914d4bca`, subtree
`clang-r487747c` tree `8eb8e3afb00a52d48b29381d73daf352362231ad`.
P `android-bin-tree.body` declares `clang`/`clang++` blob
`1c2542d2c8b8c797be8d0820c22d74f0264f3663`, `clang-17`
`77f333c6a3d939e208c15967a6fcadef3f18d409`, `lld`
`8eee497446668da09d12d5b029df56db3744566e`. These Git IDs are not measured
SHA-256 digests of the release compiler. CE's Clang recipe has empty
`PKG_SHA256`; neither tag metadata nor a cache URL stamp binds actual tools.
Request `LOCAL_CC`, `LOCAL_CXX`, `LOCAL_CCACHE`, generated host-gcc/host-g++
wrapper text/hashes, resolved executables, host library identities, flags and
actual compiler command records. Do not execute a compiler to fill this gap.

Coordinate findings with ABI `c54.8` (following `c54.2`): seed LTO_NONE/CFI versus
an enforcing host needs actual config/exports/commands, not stubs or loader
bypasses. Firmware `c54.12` (following `c54.3`) needs selected pack/member and
lawful access, not a guessed filename. Display `c54.14` (following `c54.4`) needs
actual DT and board identity, not filename-based AM6B selection. This report does
not recover those Beads or replace their mechanism investigations.

## One bounded next proposal — not executed

Follow-up `c54.17` (owner: Steve Hay) owns this proposal, depends on `c54.6` and
blocks reconciliation `c54.5`. It carries no inherited binary/device authority.

**Goal:** join existing build records, one release container and one owner-selected
reference device without changing playback or boot state. Prefer existing text
records first; a binary download cannot reconstruct absent build history.
Before any execution, create a separate approval gate binding its Bead, exact
source/recipient or device identity, tools, paths, caps and actions below. No
maintainer message, binary acquisition or device command is authorized by this
proposal. Missing identity/rights/approval means stop, not an inferred default.

1. **Existing records request.** Draft one request to an authorized release
   maintainer, tied to release `399241046`, asset `608550312` and CE SHA. Request
   exact command/cwd/job/time, clean-checkout/local-change manifest; allowlisted
   relevant environment and checkout/home `.coreelec/options` content or explicit
   absence; cache/patch/restore records above; final config/generated headers,
   GPIO output, both kernel/external-module export maps, System.map and
   build-to-package SHA-256 manifest. Include Clang/host-tool records above.
   No new build, compiler execution or unrestricted environment/home/log dump.
   Sanitize credentials, private paths and identifiers before transfer; private
   originals remain with owner. Text intake cap 64 MiB total; record unavailable
   items explicitly. Sending requires a named recipient and approved message.
2. **One container, only after approval.** Select update tar asset `608550312`,
   not both it and Generic image. Source URL is its exact `browser_download_url`
   retained in O `asset-identities.json`; expected size `441231360`, expected
   SHA-256 `d9df062a7d744f8db026bac29d8e081ccc51e0eb43d6ea85ef81a5ee1a3a6365`.
   Recheck metadata identity first. Download at most 512 MiB to an exact new
   ignored evidence path named in approval; keep it non-executable. No mirror,
   replacement release or compiler archive fallback. Record redirects, retrieval
   time, size and measured hash; mismatch stops before parsing.
3. **Offline member evidence.** Separately bind existing host parser versions in
   that approval; no installation. List archive safely, then extract only named
   regular members into a new isolated evidence directory, rejecting traversal,
   absolute names, duplicate paths, device nodes and escaping links. Cap output
   2 GiB and 20,000 entries; stop at limits. Never mount or run payloads/scripts.
   Candidate source-predicted members are `<release>/target/KERNEL`, `SYSTEM`,
   and `3rdparty/bootloader/`; confirm actual listing before selecting paths.
   Obtain kernel/SYSTEM/DTB SHA-256 and static ELF metadata where applicable.
   Use approved userspace SquashFS inspection for named module/firmware/config
   members only; no full automatic extraction. Record outer hash, member path,
   member hash and transformation. Missing generated config/export/GPIO files
   return to maintainer request, not a rebuild. Firmware reading requires lawful
   access review; no redistribution or open-source license assignment.
4. **One device snapshot, only after identity binding.** Owner supplies exact
   host/transport identity, AM6+/AM6B+ hardware/revision, boot medium and authorized
   read-only account. Reject mismatch. Approval must enumerate resolved file paths
   and already available commands before collection. Limit to one bounded pass,
   5 minutes, 64 MiB returned evidence; hash large on-disk files in place instead
   of copying them. Record start/end boot ID and time, `uname`/version, sanitized
   os-release/cmdline, already exposed config, raw effective FDT hash/authorized
   copy, module inventory and exposed build IDs, existing relevant loader logs,
   resolved module/firmware paths and hashes, boot kernel/SYSTEM/DTB hashes. No
   shell history, credentials or unrelated logs. Use only already installed tools.
   R5:147–148 sets IKCONFIG as a module: if `/proc/config.gz` is absent, **do not
   modprobe it**. Missing files/privileges or boot/identity change stops the pass.
5. **No-write limits and closeout.** No target file writes, remounts, flash,
   reboot, update, module load/unload, sysfs/debugfs writes, MMIO, memory dumps,
   firmware uploads, playback tests, CFI/ABI bypass or service changes. Existing
   target tools may produce normal access/audit effects; do not promise zero
   observable effects. Evidence writes occur only in approved local ignored
   directory. No target rollback should be needed because no target mutation is
   allowed; if mutation would be needed, stop and seek new approval. Preserve
   partial evidence on failure; do not auto-delete it. Compare each layer
   explicitly; absent measured-load evidence stays unresolved even when disk
   hashes match. Close with acquisition manifest, per-record status and remaining
   gaps for `c54.5/.8/.12/.14`; no compatibility or playback conclusion.

## Verification and limits

O `check_evidence.py` / `evidence-checks.json` freshly check all **106 prior
response hashes**, **13 new text/API responses**, **six pinned CE source blobs**,
complete 11-asset enumeration, tag equality, empty public CI queries and absence
of tracked workflow paths. No release payload was used. O `report-checks.json`
and `verification.md` retain document/link/citation checks, review adjudication
and final offline results.

Offline Python tests check existing analysis tools, not a kernel or device.
Nix/uv dependency/build-install matrix, compiler/tool execution, kernel builds,
module/runtime identity, lawful binary acquisition, physical latch/final reader,
FEL precision, playback and pictures remain outside this source-only result.
