# Offline CRC comparison

Bead: dovi-ko-reverse-eng-lrs. Scope: Linux little-endian PREL32 export tables with absolute u32 CRCs, as established by recovered config and pinned include/linux/export.h. No target execution or generic ELF parser.

Add tools/kernel_crc.py with a bounds-checked table reader. CLI accepts raw Image, explicitly supplied table file offsets/count, emits names/CRCs and evidence offsets. Tests use synthetic bytes for signed relative names, paired CRCs, invalid bounds/counts, duplicate/invalid names. Run unittest red before implementation, then green. Derive offsets from recovered kallsyms; verify all export name pointers and compare module_layout independently with configs.ko. Compare all 17 prior version records without interpreting equal CRCs as ABI proof.

Update docs/lrs-image-abi.md, README.md, docs/firmware-sources.md and CONTRIBUTING.md for findings, limitations and test command. Run project verification and review. Commit task-owned files, record bounded next work, direct-closeout, handoff.
