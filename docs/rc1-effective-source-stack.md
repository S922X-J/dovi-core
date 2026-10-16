# rc1 effective-source selection stack

Bead: `dovi-ko-reverse-eng-c54.1`. Checked: 2026-10-16 UTC.

## Result and boundary

**Tracked-default selection resolved; installed build identity remains separate.**
The rc1 build selects project-local kernel/common_drivers/media recipes, one
kernel xpadneo patch, the device-root aarch64 config seed, and Android Clang
`r487747c`. The compiler tag now resolves to a commit and retained metadata.
Five previously cited Dolby/video/vframe files are byte-identical at rc1 and
nightly; nine other common_drivers files differ. Those differences include HDR
policy, so whole-stack equivalence does not follow.

This is an auditable input inventory, not a generated kernel tree, `.config`,
compiler execution, installed-image attestation or compatibility result.
[Port-planning NO-GO](mainline-integration-feasibility.md) remains; it does not
stop the source investigations `c54.2` (ABI), `c54.3` (decode) and `c54.4` (display).
[Build-provenance follow-up](rc1-build-provenance.md), `c54.6`, resolves public
release-container digest declarations, records exact unavailable build records
and provides an unexecuted bounded acquisition/attestation proposal. It does not
promote seed/configuration logic to generated, installed or loaded identity.

Recovery used only `bd show dovi-ko-reverse-eng-ujf`, `bd show
dovi-ko-reverse-eng-c54.1` and referenced evidence. No prior transcripts or
unrelated history were recovered. The [intake authority](mainline-source-intake.md)
permits related public/authorized source retrieval and local authored-report
commits. No build/install, vendor or compiler execution, module loading, device
access, deployment or push occurred. A local patch **dry-run** used isolated text
copies without changing them. Pictures and VDIN remain deferred.

Only this report and current pointers in README, firmware sources and source
intake change. No product code, callers, tests, fixtures, config, exports,
dependencies or public interfaces change. Raw source stays ignored.

## Frozen identities and evidence keys

The [baseline](mainline-target-baseline.md) remains unchanged: Linux v7.2.11
`a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`; installed-reference build ID
`75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af`, Amlogic-ce / Amlogic-no / aarch64,
reported kernel 5.15.196. No move to another target or release occurred.

| Key | Repository / immutable revision |
| --- | --- |
| CE | CoreELEC/CoreELEC `75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af` |
| K | CoreELEC/linux-amlogic `968a93c28223f72ff94e706eabb0277292bac878` |
| C | CoreELEC/common_drivers `4dbe1c27ae176fde4c1cbef7506618fd7f62b976` (rc1) |
| N | CoreELEC/common_drivers `8a89a9aae1cb7c7993cc20b943491af435b31801` (nightly comparison) |
| M | CoreELEC/media_modules-aml `c15aebb1ac93028d0aceadf8f35dda2204d33424` |
| B | CoreELEC/bl30 `e08015a6b17fda21260c7a9c8bfd3c98ee2a61c1` |
| A | Android `platform/prebuilts/clang/host/linux-x86` `7775eb113f960bc69a780b621d03a715914d4bca` |

Private root **O**: `artifacts/dovi-ko-reverse-eng-c54.1/oracle/`.
`source-inventory.json` maps every acquired body to URL, revision/path, size,
SHA-256 and computed Git blob ID. `acquisitions.json` adds UTC times, exact curl
commands, final URLs/status and response files. Direct responses have
`container_member: null`; no source archives or vendor binaries were acquired.

CE paths map to `O/ce-<path with / replaced by __>.body`; K, C, N, M and B use
`kernel-`, `rc1-c-`, `night-c-`, `media-` and `bl30-` prefixes. Android text
responses retain base64 bodies and verified `.decoded` files. **R1–R5** retain
[intake](mainline-source-intake.md) meanings and paths under
`artifacts/dovi-ko-reverse-eng-ujf/oracle/`; R5 is `R5-expanded.body`.
Coordinates below refer to these exact upstream files, not generated sources.

## Selection and composition

### Options, package lookup and config

CE `config/options:24–66,124–135,175–189` loads distribution version/options,
optional project options, device options, architecture defaults, then checkout
and home `.coreelec/options`, followed by graphic/path setup and package lookup.
The complete CE tree contains **no Amlogic-ce project `options`**. Tracked defaults
select CoreELEC, Amlogic-ce, Amlogic-no and aarch64. Environment selection,
persistent options and explicit package-file arguments remain override inputs,
not evidence that an official build used them.

CE `config/functions:781–800,1058–1103,1303–1312` selects device packages before
project packages before global packages; duplicate matches in the winning tier
fail. There are no selected-device overrides for these three packages:

| Package | Selected CE recipe | Composition |
| --- | --- | --- |
| linux | `projects/Amlogic-ce/packages/linux/package.mk` (R1) | K; unpack dependencies B and C; `post_unpack:61–69` copies C into K's `common_drivers/` **before linux patching**, writes version markers |
| common_drivers | `projects/Amlogic-ce/packages/linux-drivers/amlogic/common_drivers/package.mk` (R2) | C; manual no-op build/install functions; unpacked sources consumed by linux |
| media_modules-aml | `projects/Amlogic-ce/packages/linux-drivers/amlogic/media_modules-aml/package.mk` (R3) | M; external `M=${PKG_BUILD}/drivers` build against selected kernel via `kernel_make`, with explicit decoder/demux `CONFIG_*=m` arguments at 19–38 |

Global `packages/linux` recipe and patches are **not inherited** by the selected
project package. CE distro options:64–67 includes media_modules-aml among drivers.
K `Makefile:441–446` defaults common_drivers source/DT/include paths explicitly.

CE `config/functions:1447–1469` searches `linux.aarch64.conf` in this order:

1. Device `linux/<K revision>/`, then `linux/amlogic-5.15/`, then `linux/`.
2. Project `linux/`, with the same revision/flavour/root ordering.
3. Selected linux package `config/`, with the same ordering.

First existing file wins. Full-tree intersection selects R5:
`projects/Amlogic-ce/devices/Amlogic-no/linux/linux.aarch64.conf`.
`TARGET_KERNEL_PATCH_ARCH`, if overridden, changes the basename; default patch
architecture is **aarch64**, while `config/arch.aarch64:30–31` sets kernel make
architecture **arm64**. `evidence-checks.json` retains all nine candidate paths.

### Patch ordering and actual text

CE [scripts/unpack](https://raw.githubusercontent.com/CoreELEC/CoreELEC/75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af/scripts/unpack):124–205
runs `post_unpack`, optional `pre_patch`, then these nonrecursive glob buckets:

1. Selected package root patches, architecture patches, `PKG_PATCH_DIRS` patches.
2. Selected package revision patches, then revision/architecture patches.
3. Project package-name root patches, then architecture patches.
4. Project and device `PKG_PATCH_DIRS` patches, in selector order.
5. Project revision patches, then device package-name root patches.

CE `config/options:17` sets `LC_ALL=C`, fixing glob collation. Existing files only
are applied. Absolute selectors can name files/directories. Normal text patches
use `patch -d ... -p1`; binary/rename markers select `git apply`. This report does
not execute that unsafe-paths-capable vendor branch. Existing unpack stamps or
`PKG_SKIP_PATCHES=yes` can bypass patching; neither is attested for the release.

R1:22 selects `amlogic-5.15`; no matching selector directory contributes files.
Complete CE tree enumeration yields **one linux patch, zero common_drivers
patches and zero media_modules-aml patches**:

`projects/Amlogic-ce/devices/Amlogic-no/patches/linux/linux-04-xpadneo.patch`

Actual text is retained, SHA-256
`7b32d5609a1681eacee4e3cb41ba350cfa2c26715a6f6e184130b3b1de74d9aa`.
It changes `drivers/hid/Kconfig`, `drivers/hid/Makefile` and adds
`drivers/hid/hid-xpadneo.c` (patch:13–48 onward), not Dolby/decoder files.

Static dry-run with local `patch 2.0-12u11-Apple` succeeds: Kconfig hunk at 1174
(offset 265), Makefile hunk at 128 **with fuzz 1** (offset 30), new-file hunk at 1.
The Makefile context differs because intervening/new neighbouring entries exist
(K `drivers/hid/Makefile:127–134`). This is **not** a clean exact-context match or
proof of the release build's patch-tool result. `patch-dry-run-verbose.txt` retains
output; both copied input hashes remain unchanged and no new file exists.
R5:4889 disables `CONFIG_HID_XPADNEO`; adding source does not enable the driver.

### Config and non-patch source transformations

R1:71–117 has two branches. When `${PKG_INSTALL}/.image` exists, restore
`.config`, run `prepare`, then restore `Module.symvers`. A fresh tree copies R5, substitutes the
distro hostname and conditionally disables features. Under tracked defaults:

| Input / result before oldconfig | Evidence |
| --- | --- |
| Hostname becomes `CoreELEC` | R1:80–83; R5:38; CE distro options:4 |
| Swap, NFS, CIFS retained `y`; WireGuard retained `m` | R1:85–108; CE distro options:82,208,211,223; R5:37,2232,7454,7496 |
| Lima/Panfrost already disabled; libmali-specific edit does not run | R1:100–104; R4:85 uses `opengl-meson`, not `libmali`; R5:4402–4403 |
| Dolby enhancement enabled; module versioning enabled | R5:6764,766–767; seed settings only |

Fresh branch also prefixes kernel CFLAGS with warning suppressions, adds
`--no-warn-rwx-segments` linker-option probing, and removes `-z norelro` from
arm64 Makefile text. R1's first sed expression targets
`-Wimplicit-fallthrough,`; K `Makefile:885` instead has
`-Wimplicit-fallthrough=5,`, so that expression does **not** remove this line.
Relevant inputs: K `Makefile:549–565,885`, `arch/arm64/Makefile:121–132`.
These transformations must accompany any later reconstruction of effective
source; a patch-list-only inventory would omit them.

R1:138–175 defines and calls `build_gpio_data`, deriving
`common_drivers/drivers/bootloader/gpio_data.h` from B's two source families and
C `include/linux/amlogic/media/registers/cpu_version.h`, with CPU-ID filtering.
All **23** candidate `gpio-data.h` bodies and that CPU header are retained and
blob-checked. No BL30 build or firmware was needed. Generated bytes still depend
on actual shell/awk execution and inputs; no generated-header identity is claimed.

R1:188 subsequently invokes `kernel_make oldconfig`; make/install stages generate
headers, DTBs, `Module.symvers`, image and installed copies (R1:236–267,368–370).
R5 and textual pre-oldconfig edits cannot substitute for these outputs.

## Compiler/toolchain identity

CE [kernel_make](https://raw.githubusercontent.com/CoreELEC/CoreELEC/75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af/config/functions):1488–1509
prepends `${TOOLCHAIN}/lib/clang/bin`, passes `CC="${LOCAL_CCACHE} clang"`,
`LLVM=1`, `ARCH=arm64`, `CROSS_COMPILE=${TARGET_KERNEL_PREFIX}`, explicit host
compiler wrappers/flags and depmod, and clears LDFLAGS. R3 uses the same helper.
For normal aarch64 selection, CE `config/path:16–17,32–35,54–62` yields the
`aarch64-libreelec-linux-gnu-` target prefix. The arm-userland/arm64 alternate
compiler branch does not apply to this selection.

K `Makefile:459–497` selects `ld.lld`, llvm-ar/nm/objcopy/objdump/readelf/strip
for LLVM. Explicit helper HOSTCC/HOSTCXX override Kbuild defaults.
K `scripts/Makefile.clang:15–33` derives target triple from CROSS_COMPILE and
uses integrated assembler unless `LLVM_IAS=0`; the helper does not set that
variable. This is invocation logic, not observed compiler commands.

### Android prebuilt coordinate resolved

CE `projects/Amlogic-ce/packages/lang/clang/package.mk:4–18` requests
`refs/tags/android-14.0.0_r0.118/clang-r487747c.tar.gz`, extracts it directly into
`${TOOLCHAIN}/lib/clang`, and leaves `PKG_SHA256` empty.
The [tag response](https://android.googlesource.com/platform/prebuilts/clang/host/linux-x86/+/refs/tags/android-14.0.0_r0.118?format=JSON)
resolves to A; the [pinned subtree](https://android.googlesource.com/platform/prebuilts/clang/host/linux-x86/+/7775eb113f960bc69a780b621d03a715914d4bca/clang-r487747c/?format=JSON)
is tree `8eb8e3afb00a52d48b29381d73daf352362231ad`.

Retained, decoded metadata confirms:

- `AndroidVersion.txt:1–3`: 17.0.2, based on r487747c.
- `manifest_10087095.xml:16–18`: LLVM source
  `d9f89f4d16663d5012e5c09495f3b30ece3d2362`, Android build scripts
  `8443a75fcd5c80245b194f6510b98a11098fe7fe`.
- `clang_source_info.md:1` records upstream base
  `c4c5e79dd4b4c78eee7cffd9b0d7394b5bedcf12`, followed by cherry-pick references.
  This is prebuilt metadata, not a claim that all compiler source was audited.
- `android-bin-tree.body` records wrapper/tool blob IDs without downloading
  executables: clang/clang++ `1c2542d2c8b8c797be8d0820c22d74f0264f3663`,
  clang-17 `77f333c6a3d939e208c15967a6fcadef3f18d409`,
  lld `8eee497446668da09d12d5b029df56db3744566e`; modes distinguish regular
  executable entries from symlinks. These are server-reported identities,
  **not acquired binary SHA-256 or proof of installed compiler bytes**.

R5:5–13 records the same Android build 10087095/17.0.2 source revision, supporting
recipe-to-seed consistency. Its `+lto` compiler banner does **not** imply kernel
LTO: R5:706 sets `CONFIG_LTO_NONE=y`; full/thin LTO are unset and the seed has no
enabled `CONFIG_CFI_CLANG`. K `arch/Kconfig:739–742` requires LTO_CLANG for CFI.
This sharpens `c54.2`'s obligation to reconcile the selected module's historical
CFI imports with actual rc1 exports/config/compiler ABI. It does not authorize
CFI stubs or treating the seed as runtime proof.

### Host and GNU tools remain distinct

CE `packages/devel/ccache/package.mk:33–54` generates host-gcc/host-g++ wrappers
around ccache and `${LOCAL_CC}`/`${LOCAL_CXX}`. Those default to host gcc/g++
(CE options:74–84), not automatically the cross-GCC package. Recipe identities:

| Component | Version / recipe expected archive SHA-256 |
| --- | --- |
| Cross GCC | 16.2.0 / `e6738e29597f733270731aa90600f37ffdc045079dfc27ec7e8192cc81085c3e` |
| Binutils | 2.47 / `154ab23b60070e8f27013c22977f1129425d67d1e8acd6e13010e617811e4cff` |
| Binutils-gold input | 2.46.1 / `55c10d88ec98a692576ff570178d7bb5377121594b73fecc9354a51ed93ad2d2` |
| ccache | 4.14.1 / `29f10de481ac2c41c91bfabead63d803bd2fe823e09752aade5b0b8704cc4f30` |
| BL30 source | B / `cc79de0b7e0829648ce950579236b26ee4e129a01d9e75cd55efc828126fa3a6` |

These digests are recipe declarations, **not hashes of acquired archives**.
Binutils recipe:51–53 overlays `elfcpp` and `gold` from binutils-gold. All three
GCC and three binutils package patch texts are retained; GCC's root i386-named
patch is not architecture-filtered merely because of its name. No selected
clang/ccache/binutils-gold patch directory contributes files in CE's tree.
A complete bootstrap toolchain build/dependency audit is not claimed.

CE `scripts/get_archive:4–7,34–57,79–82` uses cache stamps and mirror fallback;
empty expected SHA means no comparison against a predeclared digest. URL/hash
stamp existence alone is not artifact-byte attestation. Resolve actual release
cache/archive/tool-member provenance in `c54.6`, rather than infer authenticity
from tag name or recipe comment about changing archive hashes.

## rc1 versus nightly: bounded reuse and mandatory deltas

Both complete common_drivers tree responses are retained (`truncated=false`).
Comparing blob paths, modes and IDs finds **nine changed files**, no added/deleted
blob paths. Actual text at both pins and `rc1-to-nightly.diff` are retained.
The following five rc1 bodies were newly retrieved and blob/hash checked; their
SHA-256 values match the historical anchors in the [integration report](mainline-integration-feasibility.md):

| C path | SHA-256 / rc1 coordinates rechecked |
| --- | --- |
| `drivers/media/enhancement/amdolby_vision/amdv.c` | `9b31935c5152fdda6c9263a505ee919b3a5b18b6ad547830a3719627c4306ffe`; VSYNC 1088–1118, pair return 5112–5182 |
| sibling `amdv.h` | `db036012e394c66be4ce1c0c17684fe6b3e697b2f665ce501db7d04ead248167`; settings 449–577, callback table 1088–1138 |
| sibling `amdv_hw.c` | `f9fdc818c3f2a4f22a1cc1f7b14833a86b80c9f6dc1e4f149b002eeaea00857f`; core setup 1756–1860,3446–3801 |
| `drivers/media/video_sink/video.c` | `026310e5c851e7c0212a7bcf4e818193fbfff7c7938278642cdd201042c594ff`; return 966–986 |
| `include/linux/amlogic/media/vfm/vframe.h` | `f765417f2d92374cf421125b850dd9d20b320188b18e3aea5b0165c5884e20c6`; descriptor 642–777 |

Those coordinates may now be cited as **C observations** with this identity join,
not silently relabelled. Build options, surrounding providers and runtime remain
separate. M `drivers/frame_provider/decoder/h265/vh265.c` was also retrieved;
SHA-256 `3d834c811036ab876da8a2e69e969697eb9c32f732e9bc00a40d8e24b24431b6`
confirms the previous base-source body, not firmware/build equality.

| Changed paths (C → N direction) | Observed delta / downstream consequence |
| --- | --- |
| `drivers/clk/meson/g12a-aoclk.c` | N adds CLK_IGNORE_UNUSED at C:199–205,272–279; `c54.4` must retain rc1 clock ownership/disable behavior |
| `drivers/drm/meson_crtc.c`, `.h` | N adds hdr_policy/force_output properties and accessors around C:355,419,1133,1379 and header:105; do not attribute these new properties to rc1 |
| `drivers/media/enhancement/amvecm/amcsc.c`, `.h` | C:90 has limit_8bit_hdr10=true; N false. C:697 has externally visible zero-initialized hdr_mode; N static, initialized 2; N removes header extern at C:157 |
| sibling `amcsc_pip.c` | N removes debug output, forced SDR→HDR branch and hdr_mode guards in C:1272–1371; `c54.4` must analyze rc1 policy, not reuse nightly outcome assumptions |
| `drivers/media/vout/hdmitx21/hdmi_tx_main.c` | N removes amcsc include and sdr_mode/hdr_mode conditions around C:46,983–990; actual S922X-J transmitter selection still belongs to `c54.4`, not inferred from this filename |
| `sound/soc/amlogic/auge/tdm.c`, `tdm_match_table.h` | N adds 128-byte playback-buffer constraint and T7 table flags (C:1427; header:57,471–528); not evidence of changed S922X-J Dolby decode |

All nine changed source bodies have exact old/new hashes in the inventory.
The five anchor equalities do not cancel these differences or prove any FEL,
precision, latch, retirement, drain or HDMI behavior at runtime.

## Resolving actions, not generic unknowns

| Remaining boundary | Concrete next action / owner |
| --- | --- |
| Official invocation, overrides, cache and patch result | `c54.6`: obtain authorized release build logs/manifest; bind command/environment, both `.coreelec/options`, unpack stamps, actual patch version/log and fuzz policy. Compare to this tracked-default selection |
| Actual compiler and host tools | `c54.6`: bind archive serving URL/digest, compiler/wrapper/member hashes to A; recover LOCAL_CC/CXX and host-library identities. Metadata-only IDs are the source-only stopping point, not executable attestation |
| Generated config/header/export/image identity | `c54.6`: obtain `.config`, generated headers including GPIO header, Module.symvers, System.map, kernel/DTB digests; identify fresh versus reused-config branch. If unavailable publicly, prepare separately approved bounded artifact/device attestation, not an unauthorized build |
| ABI, CFI, callback bounds and target imports | `c54.2`: use C anchors and K config/Makefiles above; reconcile LTO_NONE/CFI seed versus module contract, prove exact exports and nested layouts at unchanged target pin; no forced loader acceptance |
| Decode/firmware selection and rights | `c54.3`: follow M scheduler/loader and R3:44–54; R4:154 TEE_SOC lists newer SoCs, not S922X. Resolve runtime firmware-selection logic/bytes and lawful access, rather than infer NO_TEE from directory names; retain explicit media CONFIG make arguments |
| Board DT, resources, output and lifetime | `c54.4`: follow C board/include/resource closure and R1 DT collection; identify actual S922X-J HDMI provider, resolve nine deltas where relevant, prove readiness/latch/retire/drain source contracts |
| Running bytes and operating-point correspondence | `c54.6` prepares exact read-only attestation proposal for loaded/on-disk module distinction, kernel/config/DT/firmware; `c54.5` reconciles stream hash/sink/EDID and remaining execution gates. No device access authorized here |
| Full compiler/bootstrap reconstruction | Only if release records cannot bind relevant artifacts: `c54.6` scopes a separate pinned source/dependency audit from retained toolchain recipes and Android manifest; no speculative rebuild now |

## Integrity and verification

`O/source-inventory.json` SHA-256:
`ca0f12524fe39f48d8cddf3785edba12708b34f939be27667eaf644330faee99`.
It indexes **106 successful responses / 12474267 bytes**, including source text,
tree/contents APIs and encoded metadata—not 106 compiled inputs.

Key retained SHA-256 values:

| Input | SHA-256 |
| --- | --- |
| CE config/functions | `0fb91544510427eaa6aadabed4b7ad11a2da72ff32da7e7d7c480f83cf5d9010` |
| CE config/options | `ea9f2e1d2f00020dc29f304517ddfb78a691a1b54ad479dea2ac0e09833be7ce` |
| CE scripts/unpack | `2aa18f73b766e32cbacb447a93efbe8fc3b0b98a62f643f5c5e894412bb2846d` |
| K Makefile | `fb50df88b88d79b5fe699f42333222b1960ad730fc633f3254094dc69daa71c5` |
| CE clang recipe | `2c9b05de9408673750cd9e5af71c594a0d7d6a4a9bc572a59412c4956651802f` |
| Android decoded manifest | `de574a9a4e03f46ad8ad83fbe3bdc7ade5a8599d1031481bb1dc1d4e3bf9de92` |
| Nine-file rc1→nightly diff | `bcd8bed201142c0cc7734f17074d721287bcb2329b9297ed4f9b1593d29ad7fb` |

`check_evidence.py` / `evidence-checks.json` check all retained acquisition hashes,
available Git blobs, decoded metadata, kernel contents-API equality, prior intake
bodies, config/patch selection and common_drivers deltas. No new product analysis
tool is introduced. `verification.md` and `report-checks.json` retain final
report/link/hash checks, independent review adjudication and offline test results.
Server-reported Git IDs and hashes establish correspondence/integrity, not
independent signature authenticity. Nix/uv build-install, binary acquisition,
full bootstrap build, runtime and picture tests were not performed.
