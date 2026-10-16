# Pinned-target source inventory and bounded gaps

Bead: `dovi-ko-reverse-eng-jd2.2`. Verified: 2026-10-16 UTC.

## Current intake status — 2026-10-16

[Source intake `ujf`](mainline-source-intake.md) acquired and content-checked
T1/T2/R1–R5. Original target/rc1 pins are corroborated; rc1 base recipe revisions
are resolved. R5 exceeded the proposed 128 KiB cap, then succeeded at 218278 bytes
under a separate 1 MiB-capped follow-up covered by broad related-retrieval approval.
`ujf` supersedes the historical per-file approval requirements and zero-acquisition
bounds below. Provider, effective-build and runtime closure remain open; NO-GO
for port planning persists. The rest of this inventory preserves `jd2.2`'s
then-available evidence, exact paths and proposed intake, not current acquisition
status or authority.

## Historical result and authority

**Verified partial inventory; target/reference source comparison remains blocked.**
The [approved baseline](mainline-target-baseline.md) selects Linux v7.2.11,
commit `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`, unchanged ARM64 defconfig,
and `meson-g12b-ugoos-am6.dts`. Reference is user-reported installed Piers rc1
build `75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af`, kernel 5.15.196.
Its user-reported on-disk module hash matches the retained patched module;
loaded bytes and rc1 driver/source correspondence remain unverified.

Operating point: Profile 7 FEL, 3840×2160 at 24000/1001 fps, standard TV-led DV.
Supported matching vendor-stack correctness is a premise, not measured equivalence.
Absence of retained evidence is **not absence of target capability**.

Approval recorded by the baseline permits retained-source inspection, authored
reports, offline checks and local task commits. It does not authorize the intake
proposed below. This task retrieved nothing: no network lookup, source download,
binary acquisition, vendor execution, device access, build/install or patch.
Recovery used only `jd2.1`, `jd2.2` and their referenced artifacts, not transcripts
or additional Bead history. Historical plan/map wording about installed 4.9 is
superseded for this investigation by the approved baseline, not rewritten.

## Available evidence and identity limits

Private source roots:

- **C**: `artifacts/dovi-ko-reverse-eng-c4t/oracle/sources/common_drivers/`,
  revision `8a89a9aae1cb7c7993cc20b943491af435b31801`.
- **M**: same root parent, `media_modules-aml/`, revision
  `c15aebb1ac93028d0aceadf8f35dda2204d33424`.
- **D** below abbreviates C `drivers/media/enhancement/amdolby_vision/`.

C/M are acquired-nightly comparison sources, **not established rc1 sources**.
Original archive URLs, retrieval times, tool versions and recipe coordinates are
in [8wj](8wj-acquisition.md). Selected regular-member derivation provenance is
`artifacts/dovi-ko-reverse-eng-c4t/oracle/source-provenance.json`.
Fresh verification matched all 25 recorded source sizes/SHA-256 values, both
archive SHA-256 values, and each selected member's bytes against its archive.
VDIN members were integrity-checked with that manifest, not investigated anew.

| Container | Retained path | Verified SHA-256 |
| --- | --- | --- |
| C archive | `artifacts/8wj/sources/common_drivers-8a89a9aae1cb7c7993cc20b943491af435b31801.tar.gz` | `6bd236f539c53d54a83b126d418780f9cb19732ed08645fb08b05a0bf21ffb28` |
| M archive | `artifacts/8wj/sources/media_modules-aml-c15aebb1ac93028d0aceadf8f35dda2204d33424.tar.gz` | `8ffaeae0d206a14d5577fed398576a636a79248ba5f12b85a65a16114697ccfa` |
| Selected module, 471896 bytes | `artifacts/8wj/module/5.15_2.6_dovi_patched_fix_fel.ko` | `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7` |

Original module download URL/time are unknown; local transfer provenance is not
remote authenticity. Module was supplied separately, not extracted from image.

### Track inputs

Coordinates identify retained nightly evidence, not conclusions about rc1 or target.
All file hashes below were freshly matched to predecessor member provenance.

| Track | File and exact starting coordinates/symbols | SHA-256 |
| --- | --- | --- |
| ABI / settings | D `amdv.h:523,1088–1142`: `m_dovi_setting_s`, `dolby_vision_func_s`, `multi_control_path`, `multi_mp_process`, `multi_mp_release`, registration declarations | `db036012e394c66be4ce1c0c17684fe6b3e697b2f665ce501db7d04ead248167` |
| ABI / lifecycle, pairing / policy | D `amdv.c`: parser calls `6035,6250`; release `2565,2646,2677`; registration `14888–14975`; EL pairing `9834–9954`; control invocation/results `11090–11248` | `9b31935c5152fdda6c9263a505ee919b3a5b18b6ad547830a3719627c4306ffe` |
| Decode / firmware | M `drivers/frame_provider/decoder/h265/vh265.c:10245–10375,15379–15423`: surface fields, `amhevc_vdec_loadmc_ex`, `fw_tee_enabled` | `3d834c811036ab876da8a2e69e969697eb9c32f732e9bc00a40d8e24b24431b6` |
| Buffer representation | C `include/linux/amlogic/media/vfm/vframe.h:642`: `struct vframe_s`; types do not prove lifetime or fence semantics | `f765417f2d92374cf421125b850dd9d20b320188b18e3aea5b0165c5884e20c6` |
| Display handoff | C `drivers/media/video_sink/video.c:2993–3030`: retained video/Dolby path starting range | `026310e5c851e7c0212a7bcf4e818193fbfff7c7938278642cdd201042c594ff` |
| Dolby programming / output | D `amdv_hw.c:1756–1860,3446–3656`: composer/DM/LUT writes and core3 output; `VSYNC_WR_DV_REG` | `f9fdc818c3f2a4f22a1cc1f7b14833a86b80c9f6dc1e4f149b002eeaea00857f` |

[Responsibility map](mainline-adaptation-map.md) and [c4t](c4t-picture-oracle.md)
retain the detailed coordinate rationale. These are investigation starting points,
not complete include/call closures. No G12B applicability or HDMI transport proof
follows merely from a multi-chip source file containing a relevant name.

ABI evidence starts at `artifacts/8wj/evidence/elf-inventory/readelf.txt` and
[lrs](lrs-image-abi.md). Direct imports are `memcpy`, `memset`, `strlen`, `sprintf`,
`snprintf`, `vmalloc`, `vfree`, `_printk`, `dump_stack`, `__stack_chk_fail`,
`__cfi_slowpath_diag`, `__ubsan_handle_cfi_check_fail_abort`,
`get_meson_cpu_version`, `get_cpu_type_from_media`, `register_dv_functions`,
`unregister_dv_functions`; `module_layout` is the additional version record.
The module's embedded Android Clang 17.0.2 label is not a reproducible toolchain.
Keep 96-byte table versus 112-byte header, ninth process argument,
pointer-to-pointer release, nested-layout and CFI uncertainties explicit.
No force-load, CRC override or success-return CFI stub is an acceptable provider.

[Parser lifecycle](4mk-parser-lifecycle.md) and [process contract](w0i-process-contract.md)
are downstream report pointers, not newly revalidated disassembly in this task.
Likewise lrs image/config/CRC findings concern the acquired nightly only; this task
did not rehash its large image or derived kernel. Historical 4.9 source/device
reports are excluded from the selected source comparison, not evidence of rc1.

## Explicit unavailable inputs

“Unavailable” here means no verified full input in the recovered evidence chain;
this is not an unrestricted filesystem search or upstream capability audit.

| Input / track | What is known | Missing evidence / consequence |
| --- | --- | --- |
| Target config / DT | Baseline records exact commit and two source-page blob IDs | No retained full-text hash audit. Config response was truncated. DT include closure, board revision match and generated `.config` unavailable |
| Target ABI / compiler | Exact kernel pin selected | Loader/runtime/CFI providers, compiler version/config, nested layouts, generated headers and `Module.symvers` unavailable; symbol names cannot establish compatibility |
| Reference rc1 recipes / patches | CoreELEC build ID supplied by user | Exact kernel/common_drivers/media revisions, patch set, effective config, DT and toolchain recipe correspondence unresolved; nightly pins cannot fill this row |
| Decode / firmware / buffers | C/M starting coordinates above | Target providers and rc1 call closure unavailable; firmware identity/variant, TEE/local access, secure-memory state, ownership/cache/fence order unresolved |
| Player / demux | Selected stream profile/rate only | Installed Kodi/player/demux source pins, coded-layer submission and reset contract unavailable; exact lawful stream bytes/hash not selected |
| Dolby / display / HDMI | Nightly setting/write coordinates above | Exact target and rc1 register/resource/IRQ/VSYNC, clocks/power, output precision/colorimetry and HDMI transport providers unavailable |
| Runtime attestation | User-supplied rc1 OS identity and module file hash | Loaded bytes, effective DT/config, sink/EDID and frame/latch behavior not attested; no device authority in this task |

## Historical proposed bounded intake — unapproved/unperformed at jd2.2

Smallest next intake resolves source identity before chasing transitive providers.
Each row specifies raw text at an immutable commit, **no archive member** (direct
file response). These are proposed URLs, not newly checked endpoints. A 404,
redirect to another revision, non-text response or size overrun stops that row;
no alternate branch, recursive include fetch, archive fallback or automatic retry.
Caps apply to response bodies and retained files; total maximum **896 KiB**, seven
files. Fetch only after separate approval, record URL/final URL, UTC, byte count,
SHA-256 and tool version under `artifacts/dovi-ko-reverse-eng-jd2.2/oracle/` or the
owning intake Bead's oracle directory. Approval must bind that destination.

For target rows, exact URL is `https://raw.githubusercontent.com/gregkh/linux/a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea/` plus listed path.
This proposed mirror has not been verified against the selected official commit;
verify content Git blob IDs for the two previously observed files before use.
For rc1 rows, exact URL is `https://raw.githubusercontent.com/CoreELEC/CoreELEC/75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af/` plus listed path.
Build-ID-to-repository correspondence remains a check, not an assumption.

| ID | Repository / exact file path | Maximum | Purpose |
| --- | --- | ---: | --- |
| T1 | target `arch/arm64/configs/defconfig` | 128 KiB | Verify complete seed; reported blob `654a102cb5bc558accb39ca6d04636d714406169` |
| T2 | target `arch/arm64/boot/dts/amlogic/meson-g12b-ugoos-am6.dts` | 128 KiB | Verify board seed; reported blob `dbd72fe0f53fc885a0350b1c1633fe3c01c12b3c` |
| R1 | rc1 `projects/Amlogic-ce/packages/linux/package.mk` | 128 KiB | Resolve kernel and patch-selection starting point |
| R2 | rc1 `projects/Amlogic-ce/packages/linux-drivers/amlogic/common_drivers/package.mk` | 128 KiB | Resolve callback/display source pin |
| R3 | rc1 `projects/Amlogic-ce/packages/linux-drivers/amlogic/media_modules-aml/package.mk` | 128 KiB | Resolve decoder source pin |
| R4 | rc1 `projects/Amlogic-ce/devices/Amlogic-no/options` | 128 KiB | Resolve device/toolchain selection |
| R5 | rc1 `projects/Amlogic-ce/devices/Amlogic-no/linux/linux.aarch64.conf` | 128 KiB | Recipe config, not effective installed config |

R1–R5 paths are evidenced in the nightly recipe inventory, not verified at rc1.
Their bounded probes do not authorize acquisition of whatever they reference.

Further target subsystem/include files and rc1 driver/firmware/player/toolchain
sources have **no executable acquisition manifest yet**: exact provider files,
revisions or correspondence are unresolved. Their acquisition bound is zero.
After T1–R5, author a second exact file/revision/URL/size manifest and seek separate
approval; do not manufacture pins to make this inventory appear complete.
Firmware binaries, device reads, media and sink queries require their own gates.

## Verification and downstream handoff

Private `artifacts/dovi-ko-reverse-eng-jd2.2/oracle/verified-inputs.json` records
fresh hashes, sizes, member/URL provenance and timestamp. Predecessor 9px provenance
matched `c6a3e318d7a07033c6de3d52b027bd75372e15dd68dbfd16ecccc47a347d625d`.
Current authored baseline/map/report and readelf digests are recorded separately
from expected-hash comparisons; a new digest alone is not authenticity evidence.

The three downstream tracks may inspect these retained comparison inputs and
report explicit gaps. They cannot claim selected-target providers, rc1 equivalence
or port feasibility without resolving mandatory missing edges. Inventory completion
is not feasibility completion. Shared README/map/roadmap updates remain assigned
to final review step `jd2.7`; no tools, config, fixtures or exports change here.
Pictures and VDIN remain deferred. Next resolving action: separately approve the
seven-file text intake, or retain source-only gap reports without acquisition.
