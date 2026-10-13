# Image identity and static ABI comparison

Bead: `dovi-ko-reverse-eng-lrs`. Analysis date: 2026-10-13 UTC.
Inputs and source pins: [acquisition record](8wj-acquisition.md).

## Result

The supplied image identifies itself as CoreELEC
`22.0-Piers_nightly_20261013`, build
`cce45f9617843a3b5a1a6bcc748ed1b81ed9a614`, `Amlogic-no.aarch64`.
Its kernel identifies itself as Linux **5.15.196**. This corroborates the
selected source recipe; it is not a reproducible-build or authenticity proof.

All 17 module version records were compared with image kernel exports:
**15 match, 2 differ** (`module_layout`, `__stack_chk_fail`). The image kernel
contains the CRC-mismatch override, initially enabled. Callback slots match
the multi-parser prefix of the pinned driver header, but the module's table
is shorter than that header. None of these observations proves loadability,
full ABI equivalence, or correct Dolby Vision/FEL output.

No target code was executed, module loaded, filesystem mounted, device flashed,
or remote changed. Original inputs remain intact. Derived binaries stay ignored.

## Offline image evidence

Local evidence lives under `artifacts/lrs/`; paths below are relative to it.
`derived-manifest.json` records derived SHA-256, byte sizes, member paths,
commands, tool versions and recording time. Original hashes were rechecked in
`evidence/original-hashes.txt` against the acquisition record.

1. `gzip -dc` produced a 578,813,952-byte disk image. 7-Zip read its MBR:
   partition 0 starts at byte 8,388,608, length 536,870,912; partition 1 starts
   at 545,259,520, length 33,554,432. Partition 1 was not extracted or inspected.
2. 7-Zip extracted partition member `0.fat`, then selected boot files. The MBR
   type says FAT32-LBA, but the filesystem reader identifies **FAT16**. Do not
   substitute the partition type label for filesystem evidence.
3. `SYSTEM` is SquashFS, read with `unsquashfs -s`, `-ll` and `-cat` only.
   `etc/os-release` supplies the identity above. The complete member listing
   contains no `dovi.ko`; `usr/lib/coreelec/dovi-loader` searches external
   storage/Android paths. That script was read, not run.
4. `kernel.img` is Android boot image v0, page size 2048; kernel payload starts
   at byte 2048, length 16,980,134. `unpack_bootimg` recovered the payload and
   ramdisk. `lzop -dc` produced a 39,024,648-byte ARM64 Linux Image. The ramdisk
   was retained but not inspected.
5. `usr/lib/kernel-overlays/base/lib/modules/5.15.196/kernel/kernel/configs.ko`
   contains the build config. Pinned Linux `scripts/extract-ikconfig`, run with
   `LC_ALL=C`, recovered it. The first Image attempt failed because the config
   is modular; the first host-locale attempt also emitted `tr: Illegal byte sequence`.
   `CONFIG_IKCONFIG=m`, `CONFIG_MODVERSIONS=y`,
   `CONFIG_AMLOGIC_BGKI_DEBUG_MISC=y`, `CONFIG_LTO_NONE=y`, and
   `CONFIG_HAVE_ARCH_PREL32_RELOCATIONS=y`. No `CONFIG_CFI_CLANG=y` or
   `CONFIG_MODULE_REL_CRCS=y` setting is present.
6. `modules.builtin` lists `common_drivers/drivers/media/aml_media.ko` and
   `common_drivers/drivers/cpu_info/amlogic-cpuinfo.ko`: these providers are built
   into this kernel, not separate installed ELF modules.

Key derived SHA-256:

| File | SHA-256 |
| --- | --- |
| `derived/boot/SYSTEM` | `9aa428cb24c79de3079f61eaf96577ed1a8a514e6ad807be0c3adcd993563511` |
| `derived/boot/kernel.img` | `872f62f482da48ae2f6a1f42c5603e02406c86bb9a653f5d897272d290ae5517` |
| `derived/Image` | `25245904984393111fdfab1f52958013e697e5aa548c000f0ec21bf79245e362` |
| `derived/configs.ko` | `d64c1c029cdc89a1321501e44075cea750c1e00aad38b2eaf0802371e023d877` |

Tools: 7-Zip 25.01, squashfs-tools 4.7.4, android-tools 35.0.2, lzop 1.04,
vmlinux-to-elf 1.3.6, LLVM 21.1.8, Python 3.13.15. Extra readers were obtained
through temporary Nix shells and `uvx`, not added to project dependencies.

## CRC comparison and validation

`vmlinux-to-elf` recovered kallsyms into `derived/recovered-kernel.elf`.
This is a **synthetic analysis ELF**, not the original build's `vmlinux`.
The tool warned about offset signs and guessed base `0xffffffc008000000`.
We checked all 15,886 export entry addresses, relative name pointers and
relative value pointers against recovered kallsyms. Duplicate local symbol
names were retained as address sets. Both CRC/export table counts agree.
`configs.ko` independently corroborates `module_layout = 0xab95d40c`.
These checks support the address mapping without authenticating symbol recovery.

Pinned `include/linux/export.h` defines 12-byte PREL32 export entries and
absolute little-endian u32 CRCs for this configuration. File offsets:

| Table | Start | End |
| --- | --- | --- |
| `__ksymtab` | `0x1d6e2e0` | `0x1d83df0` |
| `__ksymtab_gpl` | `0x1d83df0` | `0x1d9cb88` |
| `__kcrctab` | `0x1d9cb88` | `0x1da3f38` |
| `__kcrctab_gpl` | `0x1da3f38` | `0x1dac3c0` |

`tools/kernel_crc.py` reads only this established format. It rejects bad table
ranges, overlapping tables, invalid name pointers and invalid/duplicate names.
It does not discover tables or infer configuration. Reproduce the non-GPL table:

```sh
nix develop --command python tools/kernel_crc.py artifacts/lrs/derived/Image \
  0x1d6e2e0 0x1d9cb88 $(( (0x1d83df0 - 0x1d6e2e0) / 12 ))
```

Full outputs: `evidence/exports.json`, `exports-gpl.json`,
`crc-comparison.json`, `table-validation.txt`, `configs-elf.txt`.

| Symbol | Module CRC | Image kernel CRC |
| --- | --- | --- |
| module_layout | `4bcc9336` | **`ab95d40c`** |
| memcpy | `4829a47e` | `4829a47e` |
| __stack_chk_fail | `c2c193d2` | **`7972ccf0`** |
| memset | `dcb764ad` | `dcb764ad` |
| vfree | `999e8297` | `999e8297` |
| vmalloc | `d6ee688f` | `d6ee688f` |
| sprintf | `3c3ff9fd` | `3c3ff9fd` |
| dump_stack | `6b2dc060` | `6b2dc060` |
| get_meson_cpu_version | `6663a590` | `6663a590` |
| get_cpu_type_from_media | `5f09f3da` | `5f09f3da` |
| __cfi_slowpath_diag | `4411a445` | `4411a445` |
| __ubsan_handle_cfi_check_fail_abort | `df7a4c69` | `df7a4c69` |
| unregister_dv_functions | `6780f065` | `6780f065` |
| register_dv_functions | `841462d3` | `841462d3` |
| _printk | `92997ed8` | `92997ed8` |
| snprintf | `656e4a6e` | `656e4a6e` |
| strlen | `98cf60b3` | `98cf60b3` |

At recovered VA `0xffffffc00817ea04`, `check_version` loads
`ignore_check_version` at `0xffffffc00a20ecd8` on the CRC-mismatch path and
returns that value. Its image initializer is 1. See `kernel-check-version.txt`.
This corroborates the pinned source's bypass behavior in the actual image.
Runtime parameter changes remain unknown. Do not use this bypass as a safety
check or as a recommendation to force loading. Equal CRCs do not establish
callback semantics, CFI behavior or complete data-layout equivalence.

## Callback layout and registration

Module `DV_func`: `.rodata+0x20`, 96 bytes. The full object is zero before
relocation; six ABS64 relocations supply its non-null slots. Offsets below are
relative to the object, not the section:

| Offset | Pinned header field | Module value |
| --- | --- | --- |
| `0x00` | version_info | `dv_sign + 0xd` |
| `0x08–0x20` | four legacy metadata_parser callbacks | NULL |
| `0x28` | control_path | NULL |
| `0x30` | tv_control_path | NULL |
| `0x38` | multi_control_path | `multi_control_path.cfi_jt` |
| `0x40` | multi_mp_init | `metadata_parser_init.cfi_jt` |
| `0x48` | multi_mp_reset | `metadata_parser_reset.cfi_jt` |
| `0x50` | multi_mp_process | `metadata_parser_process.cfi_jt` |
| `0x58` | multi_mp_release | `metadata_parser_release.cfi_jt` |
| `0x60`, `0x68` | two HW5 callbacks | **outside object** |

At `.init.text+0xe8/+0xec`, relocations put `DV_func` in x0;
`+0xf0` calls `register_dv_functions`. The epilogue preserves its return value.
Cleanup calls `unregister_dv_functions` at `.exit.text+0x18`.
No copy or table-size argument is passed.

Pinned `amdv.h:1088–1138` has 14 pointer fields (112 bytes under AArch64 LP64).
Pinned `amdv.c:14888–14975` selects STB2.6 when `multi_control_path` is present
and `p_funcs_stb` is unset, requires all four multi-parser callbacks, stores
the table pointer and initializes/resets two parser contexts. Image registration
corroborates offsets `0x28/0x30/0x38` at VAs `0xffffffc008efaac8–efaae8`,
checks `0x40/0x58/0x48/0x50` at `0xffffffc008efb098–efb0b4`, and calls
init/reset via `0x40/0x48` at `0xffffffc008efb1a8–efb204`.

**Short-table hazard:** on the expected first STB2.6 registration path, the
multi branch avoids HW5 slots. If that branch is not selected, image code at
`0xffffffc008efaaec` reads offset `0x60` before checking HW5 hardware. The source
also orders this pointer test before `is_aml_hw5()`. Thus “HW5 is irrelevant on
S922X-J” is not a general bounds-safety argument. Repeated/mixed registration
states need separate analysis; do not expose this 96-byte object as a universal
112-byte interface.

Source caller contracts (not yet a complete proof of callee behavior):

- `multi_mp_init(int flag)` returns context; registration resets non-null
  contexts with `(ctx, 1)` (`amdv.c:14938–14946`).
- `multi_mp_reset(void *ctx, int flag)` takes context, unlike legacy reset.
- `multi_mp_process(ctx, src_rpu, rpu_len, dst_comp, comp_len, dst_md, md_len,
  src_eos, input_format)` includes a ninth argument. Call sites include
  `amdv.c:6035` and `6250`.
- `multi_mp_release(void **ctx)` takes a pointer to the context pointer;
  examples: `amdv.c:2565`, `2646`, `2677`.
- `multi_control_path(struct m_dovi_setting_s *)` consumes the shared setting
  structure (`amdv.c:11142` and nearby calls). Its complete nested layout and
  semantic compatibility remain unproved.

Evidence: predecessor `elf-inventory/readelf.txt` and
`init-exit-disassembly.txt`; current `module-rodata.txt`,
`kernel-registration.txt`, `callback-uses.txt`, `parser-disassembly.txt`.
Names such as `metadata_parser_reset` must not be mistaken for legacy signatures.

## Next bounded work and limits

Next Bead: `dovi-ko-reverse-eng-4mk`.

Recover **multi-parser context lifecycle**: init, reset, release and their direct
allocation/free helpers. Record field offsets, allocation sizes, ownership,
null/error behavior and any shared mutable state; compare exact source callers.
Only then choose the first bounded metadata-process path and test-vector/oracle
plan. No replacement C or target execution is part of this milestone.

Remaining gates: explain the two CRC differences beyond their numeric values;
validate full `module_layout`, CFI stubs/checks and nested setting structures;
trace process argument use and output capacities; assess concurrency/lifetime
contracts; identify physical device before separately approved hardware tests.
Neither static registration compatibility nor a future successful load proves
video/FEL correctness. No cross-kernel portability or redistribution rights are
established.
