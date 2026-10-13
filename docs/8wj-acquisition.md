# Current candidate acquisition and static inventory

Research date: 2026-10-13 UTC. Bead: `dovi-ko-reverse-eng-8wj`.

## Scope and conclusion

Acquired a user-supplied patched module and CoreELEC image, plus four pinned
source archives. Inspected the module without loading or executing it. This is
an evidence-backed **candidate pairing**, not a verified working S922X-J pair.
No image filesystem was mounted or extracted; no kernel build or hardware test
was performed. The physical AM6+/AM6B+ variant remains unconfirmed.

The recovered research record identifies `20261013` as the newest listed
Amlogic-no nightly at observation time, from the
[nightly listing](https://relkai.coreelec.org/?dir=Amlogic-no/ce-22).
Its changelog was associated with CoreELEC commit
`cce45f9617843a3b5a1a6bcc748ed1b81ed9a614`. This association does not independently
identify the contents of the user-supplied image. The current
[forum post](https://discourse.coreelec.org/t/fel-amlogic-no-support/58631)
names the patched module; forum S922X success reports are not our runtime proof.
Do not mix this 5.15/Amlogic-no candidate with the historical Amlogic-ng target.

## Binary provenance

Local paths below are relative to ignored `artifacts/8wj/`. The user downloaded
both files; original retrieval times and actual download URLs are unknown.
Recorded local transfers occurred at 03:33:39–03:33:40 UTC on 2026-10-13.
Sizes and SHA-256 were rechecked in this session.

| Artifact | Local path | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| Patched module | `module/5.15_2.6_dovi_patched_fix_fel.ko` | 471896 | `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7` |
| CoreELEC image | `images/CoreELEC-Amlogic-no.aarch64-22.0-Piers_nightly_20261013-Generic.img.gz` | 380568084 | `a1fc2889fa5310cf79e16060df702dbf1fe239f631f283760df6c0611602a486` |

Expected forum attachment URL, **not verified retrieval provenance for these
local bytes**:
<https://discourse.coreelec.org/uploads/short-url/wJROeCGU0FOTRm8FsZ0MoO9ZF5G.ko>.
The module is standalone; it was not extracted from the image. Local acquisition
records are in `artifacts/8wj/local-acquisition.jsonl`.

## Pinned source archives

Downloads returned HTTP 200 using curl 8.20.0. Every tar inventory was read,
its root checked against the requested revision, and its byte count checked
against curl's result. Archives remain intact; only selected regular-file
members were read into evidence paths. No bulk extraction onto macOS's
potentially case-insensitive filesystem was attempted.

For each repository and revision below, the exact requested URL is
`https://github.com/CoreELEC/<repository>/archive/<revision>.tar.gz`;
the final URL is
`https://codeload.github.com/CoreELEC/<repository>/tar.gz/<revision>`.
Local files are `artifacts/8wj/sources/<repository>-<revision>.tar.gz`, with
archive root `<repository>-<revision>/`.

| Repository | Revision | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| CoreELEC | `cce45f9617843a3b5a1a6bcc748ed1b81ed9a614` | 21761008 | `72d5ba46c7442e2922809ff002d81c7ab721742bbf4771ce669a1067cd8b6b7c` |
| linux-amlogic | `f231c7811a91c548f86a43e17cf43611f8747c86` | 201652733 | `f74eeae2fb4016e78a88dc73b6eb19568815d2b681d45bffd3b1e88b2191d437` |
| common_drivers | `8a89a9aae1cb7c7993cc20b943491af435b31801` | 12484415 | `6bd236f539c53d54a83b126d418780f9cb19732ed08645fb08b05a0bf21ffb28` |
| media_modules-aml | `c15aebb1ac93028d0aceadf8f35dda2204d33424` | 22510069 | `8ffaeae0d206a14d5577fed398576a636a79248ba5f12b85a65a16114697ccfa` |

Retrieval intervals on 2026-10-13 UTC: CoreELEC 03:38:36–03:38:38;
common_drivers 03:38:38–03:38:40; media_modules-aml 03:38:40–03:38:41.
Linux acquisition began at 03:37:50 and was hash-verified by 03:39:09;
its precise completion timestamp was not captured. Full records, final URLs,
verification timestamps and tool versions: `artifacts/8wj/source-acquisition.jsonl`.
These are locally measured hashes, not vendor-signed checksums.

The downloaded CoreELEC archive confirms these pins in:

- `projects/Amlogic-ce/packages/linux/package.mk`: branch
  `5.15.196_20260306`, linux-amlogic revision above.
- `projects/Amlogic-ce/packages/linux-drivers/amlogic/common_drivers/package.mk`.
- `projects/Amlogic-ce/packages/linux-drivers/amlogic/media_modules-aml/package.mk`.
- `projects/Amlogic-ce/devices/Amlogic-no/options`: amlogic-5.15, Clang,
  `Image.lzo`, Android boot image wrapper.
- `projects/Amlogic-ce/devices/Amlogic-no/linux/linux.aarch64.conf`: candidate
  config, not a recovered final image config.

The Linux recipe copies common_drivers into the kernel tree, changes config,
and builds modules to generate `Module.symvers`. Preserve the CoreELEC archive
and its patches, not only upstream kernel source. These four archives are not
all dependencies needed for a complete CoreELEC build and contain no recovered
proprietary `dovi.ko` source.

## Module observations

Tools: pinned Nix `file` 5.48 and LLVM 21.1.8; REA with Ghidra 12.1.4.
Raw outputs: `artifacts/8wj/evidence/elf-inventory/`.

- ELF64, little-endian, AArch64, `ET_REL`; 40 section headers, no program
  headers, ELF entry address zero. Architecture comes from bytes.
- `.symtab` contains 1,147 entries. No `.debug*`, `__ksymtab` or `__kstrtab`
  sections/names were found in the complete readelf inventory. Global ELF
  symbols alone are not kernel exports.
- `.text`: 167,672 bytes; `.rodata`: 155,368 bytes; `.bss`: 210,856 bytes.
- `init_module` is 268 bytes in `.init.text`; `cleanup_module` is 40 bytes in
  `.exit.text`. Their disassembly and relocations are retained.
- `.modinfo`: description `Amlogic Dolby Vision Driver`, license string `AML`,
  name `dovi_gen_5_15_2026`, dependencies `amlogic-cpuinfo,aml_media`.
- Vermagic: `5.15.170-android14-11-g7f9c2d1e4b68-dirty SMP preempt mod_unload modversions aarch64`.
- `.comment` identifies Android Clang 17.0.2, based on r487747c.
  GNU build ID: `11509eb66696b72bbde0fcdbffa500e6f1764eec`.
  These embedded labels do not authenticate origin or patch history.
- CFI symbols and relocations include `__cfi_check`, `__cfi_slowpath_diag`,
  `__ubsan_handle_cfi_check_fail_abort` and callback `.cfi_jt` entries.
- `__versions` has 17 records (64 bytes each): module_layout plus 16 named
  imports. Decoded records are in `elf-inventory/versions.json`, checked for
  record size, unique names and 32-bit CRCs against the raw section dump.

The 16 named undefined symbols are:

```text
strlen snprintf _printk register_dv_functions unregister_dv_functions
__ubsan_handle_cfi_check_fail_abort __cfi_slowpath_diag
get_cpu_type_from_media get_meson_cpu_version dump_stack sprintf
vmalloc vfree memset __stack_chk_fail memcpy
```

Selected recorded CRCs: module_layout `0x4bcc9336`, register_dv_functions
`0x841462d3`, unregister_dv_functions `0x6780f065`, __stack_chk_fail
`0xc2c193d2`. No matching built-kernel `Module.symvers` has been compared.

`DV_func` is a 96-byte object at `.rodata+0x20`. Its relocations identify a
version string pointer, `multi_control_path.cfi_jt`, and metadata parser
init/reset/process/release jump-table entries. Pinned common_drivers
`drivers/media/enhancement/amdolby_vision/amdv.h:1088` declares
`struct dolby_vision_func_s`; `amdv.c:14759` implements registration and
`:15177` exports it. Registration/unregistration are already open-source
integration boundaries, not proprietary algorithms to reconstruct from scratch.
Exact callback signatures, structure extents and version-dependent field use
still need validation against the module, including the header's additional
HW5 fields. Names alone do not establish behavior or a safe callable ABI.

REA overview evidence
`ev_34a1d5059dd6ad96dc8c9d3fd8ff53d198af4c60f14d232a1930c299efe15f0a`
reports 367 procedures and 946 defined strings under its Ghidra profile.
These are analyzer-derived counts, not proven original function boundaries.
Evidence and resumable snapshot: `artifacts/8wj/evidence/rea-overview.json`
and `rea-snapshot.json`. Ghidra's assigned section addresses are analysis
addresses, not runtime load addresses. The analysis session was closed.

## Why the version mismatch does not decide compatibility

The candidate recipe uses Linux 5.15.196; module metadata says 5.15.170.
In pinned linux-amlogic `kernel/module.c:1347`, `same_magic()` skips the release
portion when the module has CRCs. Moreover, `check_version()` at lines
1267–1323 returns `ignore_check_version` on CRC mismatch when
`CONFIG_AMLOGIC_BGKI_DEBUG_MISC` is enabled; the default is 1. The selected
CoreELEC config enables this option and `CONFIG_MODVERSIONS`.

This source observation explains why labels or even successful loading would
not establish ABI equivalence. It does not prove that the supplied image has
these exact effective settings, that CFI linkage is satisfied, or that callback
layouts and FEL output are correct. Do not treat the override as a safety check
or recommend forcing a module to load.

## Bounded reconstruction next steps

1. Inspect the image offline with format-aware readers, without mounting or
   executing it. Recover build identity, kernel/config and relevant installed
   modules; compare with the selected source pins.
2. Compare all 17 version records with build/image evidence; account for the
   CRC override, CFI imports, CPU helpers and actual structure layouts. Confirm
   exact physical device before any separately approved hardware test.
3. Trace `init_module` to `DV_func` registration, then map callback slots to
   pinned `amdv.h` and their callers. Preserve file offsets and relocation
   evidence rather than relying on Ghidra's synthetic addresses.
4. Decompile one bounded metadata-parser path, documenting inputs, outputs,
   sizes, allocation ownership and failure behavior. Establish test vectors
   and a separately approved oracle before implementing replacement C.
5. Keep algorithm tests separate from kernel integration and video/FEL tests.
   No cross-kernel portability, correct video output, licensing rights or
   recovery of original source is established by this acquisition milestone.
