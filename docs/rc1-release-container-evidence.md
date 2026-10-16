# rc1 build provenance, release members and reference identity

Bead: `dovi-ko-reverse-eng-c54.17`. Checked: 2026-10-16 UTC.

## Result and limits

**One official update tar verified, 91 tar-member hashes measured, and embedded
configuration recovered from packaged `configs.ko`.** The recovered configuration
has 14 setting-state differences from the source seed. GitHub scripts explain
build/packaging behavior; neither scripts nor embedded metadata establish actual
release invocation, compiler executable bytes or cache/restore decisions.
Following parallel-project evidence reuse, approved device reads now freshly
match KERNEL, SYSTEM, installed configs.ko and the selected dovi.ko file hashes.
They do not prove resident bytes. Original build records are unavailable from the
user and the rechecked public CI/release route; no maintainer pursuit is planned.

This concludes the bounded evidence-acquisition scope of `c54.17`, not full
reference qualification. Device collection remains partial: the snapshot stopped
before config/build-note and final boot-ID reads. User directed closeout with
these explicit limits and unavailable original records. The
[five-layer provenance contract](rc1-build-provenance.md) still applies. Device
approvals are consumed; no further retries are authorized.
Trusted parsers were installed only in an isolated Linux container under additional
user authority. No CoreELEC build/install, vendor payload execution, module loading,
untrusted filesystem mount, firmware decoding, maintainer contact or binary
redistribution occurred. Device access was limited to the approved read-only
passes below; ordinary audit/atime effects are possible. Pictures/VDIN and playback
remain deferred; integration remains NO-GO.

Recovery used only `bd show dovi-ko-reverse-eng-c54.16`,
`bd show dovi-ko-reverse-eng-c54.17` and their referenced artifact chains. No prior
transcript or other historical Bead was recovered. User subsequently requested
read-only reuse of the parallel `../linux-ugoos-am6b` project's reports and
referenced evidence; no neighbor files were changed. Frozen CE revision remains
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
Later container/tool approvals are described below; none grants device access,
maintainer messaging, firmware decoding or vendor execution.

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
This initial tar pass wrote no extracted payload files. The later approved
container pass materialized SYSTEM, the selected config module and scoped text
evidence; no payload was executed.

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
architecture, effective FDT or loaded bytes. KERNEL remains an opaque hashed
member. SYSTEM and `configs.ko` formats were subsequently measured below, not
inferred from names.

No standalone `.config`, `auto.conf`, `autoconf.h`, `utsrelease.h`, `compile.h`,
`gpio_data.h`, `Module.symvers` or `System.map` appears in this tar inventory.
Outside bootloader/licenses/target, the regular entries are CHANGELOG, README.md
and RELEASE. Package instructions explain why hidden build staging need not ship.

## Isolated Linux container and SYSTEM inspection

User authorized needed Linux analysis-environment setup, then clarified the
container route. Existing Lima `dev` stayed stopped; its unexecuted startup gate
`bq6` was cancelled. Gate `dzo` records local Docker Desktop startup; `5t7`
binds isolated parser setup/inspection, `esc` binds host-assisted signed package
transfer, and `fe6` explicitly approves the observed `configs.ko` path.

Exact target: local Docker context `desktop-linux`, engine 29.8.2/Linux/aarch64,
Unix socket `/Users/hays/.docker/run/docker.sock`. Task container
`dovi-c54-17-analysis`, ID
`da59f33ff8c3f50f0c17458bc130203e4353ba402bbaa554bd857213d939313f`,
uses official Debian bookworm-slim ARM64 manifest
`sha256:a1b86db52ce3daef089e45aabe36dfec4091f82464c25c1fdcf03de197cbe82a`.
No host bind mounts, Docker socket mounts, devices, published ports or privileged
mode. Limits: two CPUs, 2 GiB RAM, 256 PIDs. Container root filesystem is writable,
not a read-only sandbox; default setup capabilities were not globally dropped.
Actual parsers ran as UID/GID 65534 with effective capabilities zero and
`NoNewPrivs=1`, after the bridge network was disconnected. Containers are not
VM-equivalent isolation. Only this task container was stopped afterward; image,
container and local evidence remain retained. Docker Desktop remains running.

Initial container APT retrieval timed out and installed nothing. Host curl then
retrieved official Debian InRelease/ARM64 package indexes; container `gpgv`
verified existing Debian archive keys, signed Release SHA-256 values matched
indexes, and selected package SHA-256 values matched those indexes. APT used
these signed bytes through a temporary local `file:` source, without insecure
flags or new trust keys. Ten packages, **7000080 downloaded bytes / 38292 KiB
Installed-Size**, no upgrades/removals: `squashfs-tools=1:4.5.1-1`,
`binutils=2.40-2` and required dependencies. No host package or Docker networking
configuration changed. This is trusted analysis-tool setup, not a vendor build.
O `container-apt-acquisitions.json`, `container-package-acquisitions.json`,
`container-signature-*.txt`, package previews/install logs and retained indexes
preserve the provenance chain. No signature attestation of the base image itself
was independently verified beyond registry digest identity.

`unsquashfs` 4.5.1 reports **SquashFS 4.0, LZO, 13237 inodes**. Complete bounded
listing contains **13494 entries / 1749371 bytes**;
entry count is not unique-inode count. O `container-system-listing.txt` and
`container-squashfs-superblock.txt` retain results. No filesystem was mounted or
bulk-extracted. These standalone basenames are absent from the listing:
`dovi.ko`, `amdolby_vision.ko`, `.config`, `auto.conf`, `autoconf.h`, `utsrelease.h`,
`compile.h`, `gpio_data.h`, `Module.symvers`, `System.map`. Absence of named
modules does not mean absence of built-in Dolby code or embedded config.
`usr/lib/coreelec/dovi-loader` is listed but was not read or executed.

Two exact regular SYSTEM paths were streamed with `unsquashfs -cat -no-wildcards`:

| SYSTEM-relative member | Bytes | SHA-256 |
| --- | ---: | --- |
| `etc/os-release` | 373 | `9a87aad9681832cd04c2bd8cd34a51073f2740d538f2233bf13400363178209b` |
| `usr/lib/kernel-overlays/base/lib/modules/5.15.196/kernel/kernel/configs.ko` | 54080 | `366c786b780512067ae39ad5fb3fcb125a1c5dd71da7c25fa76a703de0ed2083` |

Packaged os-release labels match CE SHA, rc1, Amlogic-ce/Amlogic-no/aarch64;
`official` remains a packaged string, not independent build attestation.
GNU readelf 2.40 identifies configs.ko as **ELF64, little-endian, AArch64,
relocatable**. Its vermagic is `5.15.196 SMP preempt mod_unload modversions aarch64`;
`.comment` records Android build 10087095, Clang 17.0.2/r487747c. Neither banner
measures the compiler executable. O `container-configs-readelf.txt` retains output.

Pinned K `kernel/configs.c:19–32` defines `IKCFG_ST`, embedded
`kernel/config_data.gz`, and `IKCFG_ED` in `.rodata`; `scripts/extract-ikconfig`
corroborates framing. Both source texts are retained by
`config-source-acquisitions.json`, not executed. In measured configs.ko, gzip
occupies byte range **[176, 47425)**, SHA-256
`3a1ba07883d9fdebf93886ae60b81b2a4ba55b3368b96214d1907bcee34888d5`.
Unique markers and readelf `.rodata` bounds were checked. Standard-library decode
was capped at 2 MiB and rejected incomplete/extra gzip data; synthetic valid,
missing/duplicate-marker, malformed/truncated and output-cap cases passed.

Decoded **218163 bytes**, SHA-256
`3501503ad73e2c3d3effdd9abc66004632791d83e0fd95f17c40e8e4f1a2515f`,
retained as O `container-embedded.config`. This is **packaged module's embedded
configuration**, not the source seed or a running-device observation. It retains
`CONFIG_LTO_NONE=y`, full/thin Clang LTO unset, `CONFIG_MODVERSIONS=y`,
`CONFIG_IKCONFIG=m`, `CONFIG_IKCONFIG_PROC=y`,
`CONFIG_AMLOGIC_MEDIA_ENHANCEMENT_DOLBYVISION=y`, and has no `CONFIG_CFI*` entries.
The compiler banner's `+lto` does not imply kernel LTO/CFI enforcement.

O `container-seed-to-embedded.diff` and `container-evidence-checks.json` record
**14 setting-state differences**: hostname substitution, pahole version 0→125,
six n→y switches, RTL_CARDS and CRYPTO_LIB_ARC4 y→m, new PAHOLE_HAS_SPLIT_BTF,
and removal of CC_CAN_LINK, CC_CAN_LINK_STATIC and SOC_BUS entries. The count
includes absent entries; absence is not equivalent to `n`. Full per-key ledger
is authoritative. These differences do not identify the exact invocation or
prove that embedded bytes independently describe the packaged KERNEL image.
O `container-config-identity.json` records tar→SYSTEM→module→gzip→config joins;
independent `gzip.GzipFile` decoding reproduced the same bytes.

## Reused parallel-project evidence

User explicitly directed inspection of `../linux-ugoos-am6b`. O
`parallel-project/reuse-manifest.json` records four text snapshots at neighbor
HEAD `c86080703e421ee46688e344e1e57c685f472e9e`, source paths, copy time, sizes and
SHA-256. Snapshots matched that commit when copied; subsequent neighbor changes
cannot silently change this evidence. No SSH session or neighbor build was run.

`docs/delivered-software-22.md` and its 18-entry `.sha256` manifest report
board-side measurements on 2026-10-16 under `linux-ugoos-am6b-drd.8`:

| Recorded board path | Join to this investigation |
| --- | --- |
| `/flash/kernel.img` | Exact SHA-256 match to measured `target/KERNEL` above. |
| `/flash/SYSTEM` | Exact SHA-256 match to measured `target/SYSTEM` above. |
| `/flash/dtb.img` | `abf2a8d01439d71e5147537cba36286f7ebd259ffe818a5c95374fd57cce19c4`; no exact match among 87 hashed release DTBs. |
| `/sys/firmware/fdt` | `ab0b6116ea385f5f5a866f89e698b71d38f4a522aca371b3e9621563008856bb`; differs from boot DTB and every hashed release DTB. |
| `/usr/lib/firmware/video/video_ucode.bin` | Recorded installed hash `5fdfd6aa735bba1e526004e0d0f92db31ebc1d72ed8fa20ab29296f22dc57c0b`; not joined to a selected firmware member or loaded microcode. |

The report records Linux 5.15.196/aarch64, rc1/CE build ID, live model
`UGOOS AM6B` and `amlogic-dt-id=g12b_AM6b_b4g`. These are recorded software
identifiers, not measured PCB revision or RAM. It records five installed module
hashes/metadata, including `amvdec_h265.ko`, and corresponding `/proc/modules`
names, explicitly not loaded-file byte identity. Dolby collection was excluded:
there is no reference `dovi.ko` hash in this manifest.

These are **reused recorded measurements**, not independently repeated device
reads. The retained report/manifest do not provide start/end boot IDs or a
load-time measurement chain. Raw SSH collection logs for this 18-entry manifest
were not recovered. The KERNEL/SYSTEM joins therefore establish correspondence
to the recorded disk hashes, not current installation, actual boot selection,
loaded kernel/config/modules, or complete same-boot identity. The package-to-
SYSTEM-to-config chain is now relevant to that recorded installation without
promoting the embedded config to a running-kernel measurement.

The other snapshots, `docs/work-packages/B-STABLE.md` and `docs/linux-sources.md`,
record upstream v7.2.11 at our unchanged target commit and an unmodified ARM64
baseline build/schema pass. This is reusable target-side evidence, not a CoreELEC
release build record or hardware acceptance. No duplicate build was needed;
its original build logs and outputs were not revalidated here.

### Additional pinned GitHub source checks

O `parallel-source-acquisitions.json` retains four source responses and their
Git blob joins at the same CE revision. Sources explain two relevant boundaries:

- [dtb.conf](https://raw.githubusercontent.com/CoreELEC/CoreELEC/75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af/projects/Amlogic-ce/devices/Amlogic-no/bootloader/dtb.conf):33–38 combines four AM6B DTBs. The retained linux recipe R1:271–299
  calls `dtbTool -c`; the [tool recipe](https://raw.githubusercontent.com/CoreELEC/CoreELEC/75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af/projects/Amlogic-ce/packages/tools/aml-dtbtools/package.mk):6 pins its source. The [gzip patch](https://raw.githubusercontent.com/CoreELEC/CoreELEC/75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af/projects/Amlogic-ce/packages/tools/aml-dtbtools/patches/0002-add-gzip-compression-support.patch):214,257–258 writes current time into the gzip header. Whole-container hashes and selected/fixed-up FDT hashes are different layers. This does **not** explain the measured DT mismatch: no DTB payload was decoded or compared.
- [dovi-loader.sh](https://raw.githubusercontent.com/CoreELEC/CoreELEC/75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af/projects/Amlogic-ce/packages/linux-drivers/amlogic/opentee_linuxdriver/scripts/dovi-loader.sh):57–120 searches local storage/flash before Android partition paths. Source therefore provides an external-module path despite the absent SYSTEM `dovi.ko` basename. Actual installed loader bytes, chosen module and successful loading remain unmeasured. Script was read only; its mount, device-mapper and `insmod` commands were not executed.

## Fresh CI check and approved device passes

User authorized the existing reference device and stated they have no original
build logs: unless available in CoreELEC GitHub CI, they are unavailable for this
task. O `ci-recheck-acquisitions.json` retains five fresh HTTP 200 responses with
URL/time/command/hash provenance. At the unchanged CE commit, public Actions runs,
check runs and statuses each report **zero**; the release still lists **11 payload
assets**, no standalone build records. This supports the agreed unavailable-record
path, not a claim that private/external/expired records never existed. No contact
or rebuild will substitute for missing historical execution records.

Gates `0jg`, `st4` and `2h9` separately bound the existing SSH endpoint/account and
ED25519 host key to one pass each. Strict host-key checking used a private copy of
existing trust; no key replacement, password prompt, forwarding or target script
installation. Existing Python 3.14.8 ran the retained collector from stdin with
`-I -S -B`; no vendor payload ran. Each pass had a 270-second remote alarm,
285-second local timeout and 4 MiB combined-output limit. No target file/settings
writes, reboot, playback, module/firmware load, mount or service action was allowed.

**All three sessions exited 1; collection is partial, not a successful snapshot.**
First pass stopped at the collector's incorrect os-release key assumptions.
Second corrected those keys but rejected the standard `/proc/mounts` symlink.
Third used `/proc/self/mounts` directly and completed six hashes before rejecting
the final firmware-file symlink. These are collector scope/validation failures,
not demonstrated device identity drift. Originals and fixes remain retained;
no further pass was attempted. Total returned evidence: **4571 bytes**, about
**1.75 seconds** combined SSH duration. The last pass ran at
`2026-10-16T21:00:06.231981+00:00`–`21:00:07.148653+00:00`.

The last pass freshly confirms Linux 5.15.196/aarch64, rc1, exact CE build ID and
AM6B software DT identity. `VERSION_ID` is `22.0`; rc1 is in `VERSION`, with
`DISTRO_PROJECT`, `DISTRO_DEVICE` and `DISTRO_ARCH` carrying the other fields.
All three **start** boot IDs match, but **no end boot ID was collected**.

| Fresh device observation | Evidence and limit |
| --- | --- |
| `/flash/kernel.img`, `/flash/SYSTEM` | Sizes and SHA-256 exactly match measured release KERNEL/SYSTEM above. |
| `/storage/.config/dovi.ko` | 471896 bytes, SHA-256 `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`; matches [selected module reference](mainline-target-baseline.md), not loaded-module identity. |
| `/usr/lib/kernel-overlays/base/lib/modules/5.15.196/kernel/kernel/configs.ko` | 54080 bytes, SHA-256 `366c786b780512067ae39ad5fb3fcb125a1c5dd71da7c25fa76a703de0ed2083`; exactly matches locally acquired packaged module. |
| `/flash/dtb.img`, `/sys/firmware/fdt` | 76552 / 77952 bytes; both hashes equal the earlier parallel-project records above, still unequal to each other and all 87 release DTB hashes. Cause unresolved. |
| Filtered `/proc/modules` | `amvdec_h265` present, state `Live`. Collector incorrectly omitted actual module name `dovi_gen_5_15_2026`; absence of a literal `dovi` row says nothing about that module's presence. User subsequently supplied its `lsmod` row, below. |
| Mount/card metadata | `/flash` vfat read-only; `/` squashfs read-only; `/storage` ext4 read-write. Cached mmcblk0 type is `MMC`, mmcblk1 type absent. Source aliases were redacted, so this does not bind the boot medium to that card or prove physical revision. |
| Firmware/config/build notes/end identity | Firmware path was rejected as a final symlink before hashing. `/proc/config.gz`, kernel/module build notes, selected sysfs module metadata and end boot/module checks were **not reached**, not established absent. |

**Module-name correction:** user subsequently reported
`dovi_gen_5_15_2026    585728  22687742` from `lsmod`. This is user-provided loaded
module evidence, not a new agent measurement. The name agrees with the acquired
module's `.modinfo`, already recorded in [8wj module observations](8wj-acquisition.md#module-observations).
The collector filtered `dovi` rather than that actual name; its negative result
must not be used as an unloaded-module finding. The 585728-byte runtime module
size is not the 471896-byte file size. The unusually large reported use count
22687742 is unvalidated and is not a process count or proof of healthy ABI/state.
Name agreement and the measured on-disk hash still do not attest resident bytes.
No further SSH or collector mutation followed this correction; original results
remain intact. O `device-module-name-correction.json` records provenance.

O `device-acquisition.json`, `device-v2-acquisition.json` and
`device-v3-acquisition.json` retain exact scripts/hashes, commands, times, statuses
and output hashes. Corresponding `device*-snapshot.jsonl` files retain private
boot identities; no full DT/module/firmware payload was copied. O
`device-evidence-checks.json` provides sanitized joins/statuses. Device scripts
and synthetic tests are retained, not installed on the device. Seven final tests
include real temporary-file safety/cap checks and simulated complete kernel-file
flows with exposed config present/absent. Simulations did not prove device path
compatibility. Preflight review found a potential mount-options privacy leak;
a failing synthetic fixture confirmed it, and strict output allowlists fixed it
before any mount output was acquired. O `device-preflight-review.json` records
adjudication. Read-only diagnostics after repeated collector failures made no
repairs; `doctor-device-snapshot.json` retains zero failures and two existing
warnings, not proof of complete environment health.

## Five-layer ledger and exact next gates

| Layer | Established now | Remaining evidence / owner |
| --- | --- | --- |
| Seed | Previously retained source seed and selected source pins; no pin changed | Not a generated `.config`; retain `c54.6` source distinction. |
| Configured | Embedded configuration recovered, 14 seed-state differences; installed configs.ko now hashes identically to packaged copy | Independent KERNEL/running-config correspondence remains unproved. Generated headers/GPIO/export maps unavailable under agreed records route. `c54.8` must not infer runtime enforcement or original compiler bytes. |
| Build / packaged | Tar/91 member hashes, SYSTEM inventory, os-release and configs.ko/config joins; public CI rechecked | Original invocation/cache/patch/restore/tool records and build-to-package manifest unavailable from user/public CI route. No dovi.ko/amdolby_vision.ko named SYSTEM file. `c54.12` retains historical installed pack hash but still needs selected members, package correspondence and lawful access review. |
| On-disk | Fresh kernel/SYSTEM/configs module hashes match package; selected dovi.ko hash confirmed; boot DTB hash reproduced | Boot DTB differs from all 87 release DTBs; physical revision and boot selection unresolved. Snapshot lacks end boot check. `c54.14/.16/.19` must retain these limits; access gates consumed. |
| Loaded | Fresh live FDT hash and sampled HEVC row; user reports `dovi_gen_5_15_2026` loaded, matching known `.modinfo` name omitted by collector | No final boot ID or module/config/build-note chain; complete snapshot and resident-byte attestation absent. Reported use count unvalidated. No load was attempted. `c54.5` must preserve these limits, not infer functional absence or compatibility. |

**Tool blocker resolved for this bounded pass:** host PATH lacked parsers, but
user-authorized container tools now provide measured static evidence. No host
parser/dependency was installed. Further payload paths still need explicit scope;
existing tool availability does not authorize firmware decoding or runtime work.

**Records route resolved as unavailable:** user lacks original logs, exact-commit
public CI has no exposed runs/checks/statuses, and release assets expose no build
records. No maintainer contact requested or planned. Preserve historical unknowns;
source scripts and a speculative rebuild cannot attest the actual release job.

**Device passes exhausted:** fresh partial measurements are retained, not a
completed same-boot snapshot. Further access needs a new bounded approval; no
additional retry, firmware symlink following or payload acquisition is authorized.
No intentional target writes or rollback occurred. Preserve local evidence and
failure records; no automatic cleanup or deletion.

## Verification

O `verification.md` records the initial checkpoint; `container-verification.md`
records the container extension. O `parallel-verification.md` records the later
source/report reuse, snapshot/hash checks and recorded-disk joins.
O `device-verification.md` records the fresh CI responses, partial device passes,
collector tests and document checks. Verification of retained partial evidence
is not successful collection or release-build/runtime proof. Nix/uv full
pinned-runtime matrix, kernel builds, complete same-boot/load-time identity,
FEL precision and physical transport remain unverified.
