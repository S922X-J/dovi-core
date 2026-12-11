# Clean-Room Reverse Engineering & Mainline Bring-Up Methodology

How this project recovered the Dolby Vision control path from a proprietary
Amlogic kernel module (`dovi.ko`) and brought it up on mainline Linux
(`v7.2.11`, `../linux-ugoos-am6b`) on a production Ugoos AM6B+ (S922X-J / G12B).
The same procedure applies to any SoC whose display, codec or metadata path
exists only as a vendor blob plus a GPL vendor tree.

Every example below comes from this bring-up. Status labels:

- **[VERIFIED-HW]**: observed on the AM6B+ with an LG OLED sink.
- **[OBSERVED]**: read directly from disassembly, GPL source or a test vector.
- **[INFERRED]**: a hypothesis that still needs a test.

```mermaid
flowchart LR
  A["Acquire + hash"] --> B["Static triangulation<br/>(blob + GPL vendor tree)"]
  B --> C["C11 reference"]
  C --> D["Rust no_std twin"]
  C --> E["Kernel patch series"]
  D -->|differential| C
  E --> F["Offline gates<br/>(W=1, checkpatch, fuzz=0, UBSAN)"]
  F --> G["Non-display HW checks"]
  G --> H["Hot-reload display test<br/>+ photo forensics"]
  H -->|register diff / root cause| B
```

---

## 1. Provenance, licensing and clean-room isolation

### 1.1 Artifact handling

- Vendor binaries, firmware, images and extracted archives live only under
  `artifacts/`, which is in `.gitignore`. They are never committed and never
  receive an open-source license. The blob's own `.modinfo` says
  `license=AML`, and that is the only license claim recorded for it.
- Hash and describe every artifact when it arrives. Record: local path, byte
  count, SHA-256, source URL (or "unknown"), retrieval time and tool versions.
  This project uses JSONL logs plus a Markdown table
  ([8wj-acquisition.md](8wj-acquisition.md)):

  | Artifact | Bytes | SHA-256 |
  | --- | ---: | --- |
  | `5.15_2.6_dovi_patched_fix_fel.ko` | 471896 | `f6c26659…d7f8f7` |
  | CoreELEC `Amlogic-no` 20261013 image | 380568084 | `a1fc2889…02a486` |

- Download GPL source as pinned-revision tarballs (CoreELEC
  `cce45f96…`, linux-amlogic `f231c781…`, common_drivers `8a89a9aa…`,
  media_modules-aml `c15aebb1…`). Check that each archive root matches the
  requested revision, then read only the members you need. Do not
  bulk-extract Linux trees on case-insensitive macOS: colliding paths silently
  overwrite each other.
- Write down where provenance is weak. In this project the `.ko` was supplied
  by the user and its forum URL is "expected, not verified retrieval
  provenance". The vermagic (`5.15.170-android14-…`) does not match the
  recipe's 5.15.196 kernel. That mismatch is explained by `same_magic()`
  ignoring the release string when CRCs exist, and by
  `CONFIG_AMLOGIC_BGKI_DEBUG_MISC` overriding CRC mismatches. It is not
  evidence of ABI compatibility.

### 1.2 Clean-room boundary

- What crosses the boundary: register offsets, struct sizes and offsets,
  fixed-point formats, constant tables (re-derived from first principles
  wherever possible) and observable behavior. Vendor code text does not cross.
- The clean-room code (`include/`, `src/`, `rust/dovi-core/`) is written from
  the spec and tests. It carries its own SPDX header
  (`GPL-2.0-only OR MIT` in the Rust crate) and never pastes decompiler output.
- Every claim in docs and board posts must cite its evidence: a `.ko` `.text`
  offset (`CommitSigEnv2KsOMap` `0xf9d0..0x10024`), a GPL file and line
  (`amdv_hw.c:3217-3226`), or a test vector hash (Profile 7 FEL RPU
  `bc4b8e80…`, CRC `0xfa8325a0`). Keep inferences in a separate, labelled
  section. A claim that has no reproducer stays [INFERRED].

---

## 2. Static binary and vendor-driver triangulation

No single source is trustworthy. The blob holds the algorithm but no names or
types. The GPL vendor driver holds register names and the call sequence but
calls into the blob. Mainline holds the reset defaults you are fighting
against. Every register write needs agreement from at least two of the three.

### 2.1 Inventory the blob before disassembling

```sh
file module.ko                                   # ELF64 AArch64 ET_REL
llvm-readelf -S -s -r --notes module.ko > inventory.txt
llvm-readelf -p .modinfo -p .comment module.ko
llvm-objdump -d -r --no-show-raw-insn module.ko > module-disassembly.txt
```

Facts recovered for `dovi.ko`: 40 sections, 1,147 symbols, no `.debug*` or
`__ksymtab`, `.text` 167,672 B. There are 17 `__versions` records (16 named
imports, e.g. `register_dv_functions` CRC `0x841462d3`), plus Clang CFI
(`__cfi_check`, `.cfi_jt`). `DV_func` is a 96-byte object at `.rodata+0x20`,
and its relocations name the callback table, which matches
`struct dolby_vision_func_s` in `amdv.h:1088`. That makes registration an open
GPL boundary, not an algorithm to recover.

`ET_REL` addresses are section-relative, so always disassemble with `-r` and
cite section offsets. Ghidra/REA addresses are analysis addresses, not load
addresses.

### 2.2 Store-offset census

To pin a register's semantics, list every store to its context offset across
all of `.text`, not only the function you expect. Example [OBSERVED]: every
write to `CORE3_REG_START + 1` goes through `[x19, #0x1450]`. In TV-LED mode
the only value ever stored there is `5` (YCC tunnelled over RGB8), and `1`
never appears. That disproved the earlier "`mode=1` for Profile 5" model. The
same census showed LLDV stores `2` (`0x19cc..0x19dc`), not `0`.

### 2.3 Struct ABI proofs

Turn every recovered layout into a compile-time assertion in both languages.
A wrong guess then breaks the build instead of corrupting a register file:

```c
_Static_assert(sizeof(struct dovi_composer_reg_ipcore) == 0x2b4, "...");
_Static_assert(offsetof(struct dovi_rpu_ext_config_fixpt_main, nlq_coeff) == 0x4d0, "...");
_Static_assert(sizeof(struct dovi_md_reg_ipcore3) == 0x804, "...");
```

Rust mirrors these with `#[repr(C)]` and `const _: () = assert!(size_of::<DmRegIpcore3>() == 0x68);`.
Sizes come from `memset`/`memcpy` lengths and loop bounds in the blob, and
from the vendor's register-loop counts (`dm_reg_ipcore1` = 27 words,
`composer_reg_ipcore` = 173 words, `dm_reg_ipcore3` = 26 words).

### 2.4 Fixed-point matrix sanity checks

Every recovered colour matrix gets three mechanical checks before it touches
hardware:

1. **Row sums.** RGB/LMS conversions must preserve white. For Q12
   `LMS→BT.2020` `{14084,-10855,867 | -3071,7378,-211 | 100,-416,4412}`, each
   row sums to 4096. One candidate posted on the board (`0xdde236ec`) had row 0
   summing to 5826, a +42% red cast that would have been blamed on the TV.
2. **Inverse pairs.** Core 1A's Q14 `CT(0.04)·CT(0.02)⁻¹`
   `{15686,349,349}` (row sum 16384) must be the inverse of Core 3's
   `CT(0.02)·CT(0.04)⁻¹` `{17129,-373,-373}`. Applying either one twice is the
   2%/4% crosstalk double-application bug caught in review.
3. **Packing round-trip.** Pack the Q12 `LMS→IPT` table (shift 12) into
   register words in both C and Rust and check that they agree:
   `rgb2yuv_coeff1..5` =
   `0x06660666, 0x47480333, 0x0656b262, 0x05b70ce4, 0x000ced65`. These words
   are derived from the table. Comparing them with an immediate in the blob
   needs its own `.ko` offset citation.

### 2.5 Cross-check blob ↔ GPL vendor driver ↔ mainline

| Question | Source that answered it |
| --- | --- |
| What does Core 3 output on the VPP bus? | `amcsc.c:2654-2681`: `(G,B,R)` channel order, so LLDV YUV422 needs a permuted GBR→YUV post-matrix |
| Which VPP registers does DV need on G12? | `amdv_hw.c:4877-4903`, `video.c:7967-7975`: `VPP_POST_BLEND_BLEND_DUMMY_DATA` `0x3968`, not legacy `0x1d69` |
| Which address is right? | `meson_registers.h:499`: `0x1d64` is `VPP_MATRIX_COEF22`, so `VPP_MATRIX_CLIP` is `0x1d58` |
| SoC-specific constants | `amdv_hw.c:2811-2815`: `CORE2A_SWAP_CTRL5` = `0xa8000000` on `is_aml_g12()`, `0xf8000000` on TXLX |
| Mainline defaults to undo | `meson_viu.c:429`: OSD1 RGB→YUV matrix enabled, which turns `fbcon` black into green before Core 2A |
| HDMI side | `amdv.c:1756-1770` (`get_mute_type`): modes 2/3/4 are `MUTE_TYPE_YUV`, and `hdmi_tx_hw.c:145` is the YUV-only feed. Together with `VPP_MATRIX_CTRL=0` in these modes, this implies Core 3 converts to YUV internally when `DIAG_CTRL=0` [INFERRED] |

Three address and semantics errors (`0x1d64` vs `0x1d58`, `SWAP_CTRL6`
`0x36e6` vs `0x36f7`, Core 3 `mode=0` vs `2` for LLDV) entered a first audit
and were removed by a second audit that triangulated independently. Plan for
every first-pass table to contain errors like these.

---

## 3. Dual implementation and differential verification

### 3.1 Two independent engines

- **C11 reference** (`include/`, `src/`): RPU framing, H.265 `00 00 03`
  emulation-prevention strip, MPEG-2 CRC-32, header/mapping/NLQ/DM parsing,
  composer and DM register synthesis, VSVDB/VSIF/VSEM, and the
  `md_reg_ipcore3` packer. Built with
  `-std=c11 -Wall -Wextra -Werror -Wshadow -pedantic`.
- **Rust twin** (`rust/dovi-core/`): `no_std` (std only for tests), no `alloc`,
  no dependencies, and `#![forbid(unsafe_code)]` in every logic module. The
  only `unsafe` is in the feature-gated `ffi.rs` C-ABI shims, which
  NULL-check every pointer, so the test harness can call both engines from one
  process.
- **Kernel port** (`patches/linux/0056` `meson_dovi_rpu.c` / `_ctrl.c` /
  `_hw.c`): same algorithms, kernel types, no large stack locals, and scratch
  allocated with `kvzalloc`.

Write the two engines separately, from the spec, not by translating one into
the other. Any field the authors read differently then shows up as a
differential failure.

### 3.2 Differential harness (`tests/test_rust_parity.py`, `tests/test_clean_dovi.py`)

Python `ctypes` loads `libdovi_clean.{so,dylib}` and the Rust `cdylib`, and
feeds both engines identical inputs:

| Class | Count (last green run) |
| --- | --- |
| Output modes × RPU inputs (NULL / Profile 5 IPT / Profile 7 FEL) | 9 × 3 |
| Edge + random `md_reg3` payloads | 512 |
| Edge + random `build_output_dm` → `dm_to_bytes` → `pack_md_core3` | 201 |
| PQ12 ↔ Q18 points (exhaustive 12-bit) | 4,096 |
| TM-LUT trim inputs | 10,000 |
| RPU truncations at every byte boundary | 140 |
| Single-bit flips (must reject on CRC, never crash) | 200 |

External oracle: `libdovi 3.4.0` `observed.json`, field for field on 7 studio
streams (Profile 5 / 7 MEL / 7 FEL / 8.1, CMv4.0 L3/L8/L9/L11/L254), plus the
live LG EDID VSVDB `eb0146d000480a7e86607694`.

Kernel parity: `../linux-ugoos-am6b/tests/test-meson-dovi.py` builds the
kernel `meson_dovi_*.c` files as a host shared object with
`-fsanitize=undefined` and checks it `memcmp`-exact against the C11 library
(`--dovi-repo <worktree>`).

### 3.3 Kernel gates (all must pass before any hardware test)

```sh
# repo: dovi-ko-reverse-eng
nix develop --command make clean all test
nix develop --command uv run --locked python -m unittest discover -s tests -v   # 294 OK, 2 expected skips
git diff --check

# repo: linux-ugoos-am6b (inside ARM64 Colima VM am6b-build / am6b-baseline container)
python3 tests/test-patch-series.py           # 66/66 patches, --fuzz=0, pinned a2de78ee6ed8
scripts/checkpatch.pl --strict --no-tree --ignore NO_AUTHOR_SIGN_OFF patches/linux/00{56,59,61}-*.patch
                                             # NO_AUTHOR_SIGN_OFF ignored: agents leave SoB to the human
make W=1 ...  CONFIG_DRM_MESON_DOVI=y  and  =n   # 0 new warnings in both
make ... CHECK_DTBS=y dtbs
python3 tests/test-meson-dovi.py --dovi-repo ../dovi-ko-reverse-eng
```

Rules:

- Build `=y` and `=n` every time. The `=n` stubs break silently otherwise.
- `--fuzz=0` with no offsets: a series that applies only with fuzz is not
  reproducible on top of `linux-next`.
- Build on a case-sensitive filesystem. Keep a sparse host checkout
  (`docs/linux-inspection.sparse`) for reading only.

---

## 4. Low-risk live bring-up on a production set-top box

The AM6B+ is someone's daily CoreELEC box, so every step has to be reversible
without a serial console.

### 4.1 Back up before touching anything

A read-only SSH backup of the boot USB stick
(`artifacts/coreelec-usb-backup-2026-12-10/`):

- `sda-mbr-1m.bin` (first 1 MiB raw), `flash.tar.zst` (`sda1`, FAT32
  `COREELEC`), `storage.tar.zst` (`sda2`, ext4 `STORAGE`, NFS mounts
  excluded), `device-info.txt` (`/proc/cmdline`, `blkid`, sysfs partition
  offsets, `fw_printenv`). eMMC boot areas were saved separately.
- `SHA256SUMS` was verified with `shasum -a 256 -c` on the host. `RESTORE.txt`
  gives a step-by-step restore onto a fresh stick.
- Measure free space before planning any dual-boot layout. `sda1` had only
  ~43 MiB free, which ruled out a second `SYSTEM` image there.

### 4.2 One-shot, auto-reverting mainline boot

[OBSERVED] Vendor U-Boot 2015.01 tries `bootfromsd`, then `bootfromusb`
(`fatload usb 0:1 … cfgload`), then `bootfromemmc`. `cfgload` is a legacy
`mkimage` script (`0x27051956`) on a FAT partition, so test boots need no
`saveenv` and no eMMC writes.

1. Keep the pristine script as `/flash/cfgload.coreelec.bak`. Install the
   mainline script (`Image` + DTB + `uInitrd`, bootargs include `panic=10`
   and `pstore.backend=ramoops`) as `/flash/cfgload`.
2. **Disarm first.** The initramfs `/init` waits for `/dev/sda1` and
   immediately copies `cfgload.coreelec.bak` back to `cfgload`, before
   networking or any `modprobe`. A kernel that hangs later still reboots into
   CoreELEC on the next power cycle.
3. **90 s watchdog.** `/init` polls 18 × 5 s. It stays up only if
   `/proc/net/tcp*` shows an ESTABLISHED socket on `:0016` (SSH) or
   `/tmp/keep-alive` exists. Otherwise it flushes `dmesg` to
   `/flash/mainline/stage1-report.txt` and reboots. `panic=10` covers kernel
   panics, and pstore ramoops keeps the previous console.
4. `/usr/local/bin/reboot-to-coreelec` re-restores `cfgload` before rebooting,
   as a belt-and-braces measure.

### 4.3 Non-display verification first

`../linux-ugoos-am6b/scripts/hw-verify.sh` runs one SSH command per check and
prints PASS/FAIL/SKIP. It covers: kernel and 6 CPUs, zero deferred devices,
`eth0` 1000/full, HYM8563 RTC, thermal below 70 °C, CPUfreq OPPs
1.8 / 2.208 GHz, SARADC, eMMC and USB present, ALSA card and HDMI ELD, CEC,
`vpu_clkb`, Wi-Fi/BT, VDEC HEVC (single 10-bit AM10, dual AM10+AM10, dual
AM10+NM12) and a quick I/O bench. DRM checks use atomic `TEST_ONLY` only
(`dovi-drm-test --test-only`: property listing, TV-LED+HDR10+ mutual
exclusion `-EINVAL`, bad-CRC RPU rejection), so they change nothing on screen.

[VERIFIED-HW] 7.2.11 ran 2 h+ with 0 deferred devices, 0 NIC errors and 3/3
VDEC passes before any display work started.

### 4.4 Hot-reload `meson-drm.ko` without rebooting

Preconditions: `CONFIG_MODULE_UNLOAD=y`, `meson_drm` refcount 0, no open FDs on
`/dev/dri/*` or `/dev/fb0`, and matching vermagic
(`7.2.11 SMP preempt mod_unload aarch64`).

```sh
scp meson-drm.ko root@10.11.0.22:/tmp/meson-drm-new.ko
ssh root@10.11.0.22 'echo 0 > /sys/class/vtconsole/vtcon1/bind'
ssh root@10.11.0.22 'echo ff900000.vpu > /sys/bus/platform/drivers/meson-drm/unbind'
ssh root@10.11.0.22 'rmmod meson_drm'
ssh root@10.11.0.22 'insmod /tmp/meson-drm-new.ko'
ssh root@10.11.0.22 'echo 1 > /sys/class/vtconsole/vtcon1/bind'
```

`meson-dw-hdmi` stays loaded because the component framework rebinds it.
Record the module's SHA-256 (e.g. `4fe53b0e…`) next to every observation. A
display test cycle takes under a minute with no reboot and no cfgload change.
Each reload also exercises the driver's unbind/bind and teardown paths
(`meson_dovi_fini()`, wired in `0057`).

### 4.5 Register diffing over `/dev/mem`

- Convert VCBUS word offsets to physical addresses as
  `0xff900000 + off*4` (`0x3968` → `0xff90e5a0`, `0x1d58` → `0xff907560`).
- Read before, during and after each mode switch, and diff against the
  synthesized values (`dm_reg3[0..25]` at `0xff90d818..0xff90d87c`).
- **Write-then-read-back every register you plan to save and restore.**
  [VERIFIED-HW] on G12B the whole `VPP_WRAP_OSD1_MATRIX_*` block
  (`0x3d60..0x3d6d`) reads back `0`, even straight after a write. The driver
  saved `0x3d6d = 0` and "restored" it, which left the SDR console green after
  DV exit. Why it reads 0 is [INFERRED]. It could be write-only, a
  read-as-zero shadow, or a clock gate; vendor `osd_hw.c` lists the register
  in its backup/dump array, so true write-only is not established. Treat a
  read-back of 0 as unknown, and restore known mainline defaults instead of
  the read-back value.
- Do the same for registers mainline never initializes (`0x3968`, `0x1d69`).
  Stale DV values survive `insmod` and get captured as the "saved" state.

### 4.6 Photo forensics: use the picture to isolate pipeline stages

When no capture card is available, design the test frame so that one photo
answers which block is wrong:

| Plane / path | Content | Tests |
| --- | --- | --- |
| OSD1 → Core 2A | `fbcon` text plus an ARGB8888 badge: white border, pure R/dark-R/G/B swatches | Core 2A DM, OSD matrix, postblend background |
| VD1 → Core 1A | NV12 3840×2160: 7 SMPTE bars plus an 8-step grey ramp with `U=V=128` | composer, `dm_reg1`, `dm_lut1`, VD1 format/range |
| Both → Core 3 → HDMI | Sink's DV badge on or off | `dm_reg3`, `md_reg3`, VSIF, bus format |

[VERIFIED-HW] Two TV-LED runs with `meson-drm.ko` `4fe53b0e` and
`/tmp/p7_fel.bin`:

- 12 s run: 721 VSYNC-paced 4K60 frames, 0 dmesg errors, black console with
  crisp white text, and colour bars that were visibly off.
- 20 s run, photographed as `IMG_0691.HEIC`: the LG showed its DV badge, and
  the OSD1 badge border and swatches rendered correctly. The grey ramp, which
  should be neutral throughout, came out
  green→blue→bright-green→red→yellow.

The strongest isolation argument is that OSD1 goes through the same
Core 3 → HDMI path (`dm_reg3`, `md_reg3`, VSIF) and renders correctly. That
proves Core 2A + Core 3 tunnelling and **isolates the fault to VD1 → Core 1A**
(composer, `dm_reg1`, `dm_lut1` or the VD1 input format). The luma-dependent
hue on a `U=V=128` ramp backs this up, but it is not proof on its own: Core 3
has non-linear stages. The Core 1A cause is [INFERRED] until register-diffed.

Before each photo, note the mode, RPU file, module hash and register snapshot.
After it, write down only what the photo shows, kept apart from the
explanation.

---

## 5. Multi-model agentic workflow and upstream compliance

### 5.1 Role split

| Role | Model profile | Owns |
| --- | --- | --- |
| Coordinator | long-context planner | hardware access, live tests, task routing |
| Analyst / reviewer | reasoning-heavy | disassembly, vendor triangulation, audits; read-only |
| Kernel author | implementation / build | `src/`, `patches/linux/`, Colima builds |
| Rust author | implementation | `rust/dovi-core/`, parity tests |
| Writers | technical writing | `docs/` only |

Rules that worked:

- **One writer per file or patch.** Each agent works in its own worktree
  branch (`swarm-<role>-<id>`). Kernel patches have a single owner, and
  reviewers never edit.
- **Audits are adversarial and independent.** A second model re-derived
  #63's tables and found three wrong addresses and modes (§2.5). A reviewer
  found that patches claimed to have agent `Signed-off-by:` removed still
  carried it. Never accept "done" without re-running the gates.
- **Lock interfaces in writing before parallel work.** The C contract
  (`core3_diag_ctrl`, `dovi_build_output_dm`, every `dm_reg3` word per mode)
  was posted once, and the C, Rust and kernel authors implemented against
  that post.
- **Posts carry evidence.** Every finding names a `.ko` offset, a GPL line,
  a register value or a test count. "Fixed" without a hash and a gate result
  does not count.
- **Switch models on quota exhaustion and keep the conversation.** Killing an
  agent and respawning it loses context.

### 5.2 Linux kernel rules (`Documentation/process/coding-assistants.rst`, `generated-content.rst`)

- **AI agents MUST NOT add `Signed-off-by:`.** Only the human submitter, after
  reviewing the patch, certifies the DCO. Current status: `dovi-ko-reverse-eng`
  agent commits and patches `0056`/`0059`/`0061` comply. `0055`, `0057`,
  `0058` and `0062`–`0066` still carry `Signed-off-by:` without
  `Assisted-by:`, and still need to be fixed.
- Add `Assisted-by: AGENT_NAME:MODEL_VERSION [TOOL1] [TOOL2]` to every patch
  with meaningful tool-generated content. List analysis tools (sparse,
  coccinelle, smatch) but not git, gcc or make. Never strip the tag before
  posting to LKML.
- **State the verification level in the changelog**, separately for each path:
  - offline only: `W=1`, checkpatch, `--fuzz=0`, host UBSAN parity, `TEST_ONLY`;
  - silicon-verified: name the board, sink, mode, module hash and what was seen;
  - not tested: e.g. LLDV, FEL VD2 and HDR10 output on a real sink.

  Do not write "verified on target hardware" before the test has happened.
- Bug fixes follow the documented procedure: reproducer, fix, build, a
  `Fixes:` tag, `get_maintainer.pl`, and an explicit list of what could not be
  tested.
- Driver-private UAPI (`DOVI_OUTPUT_MODE`, `DOVI_RPU_METADATA`, the VD2 EL
  plane, `HDR10PLUS_METADATA`) goes out as `RFC` with an open-source userspace
  consumer, per `Documentation/gpu/drm-uapi.rst`.

---

## 6. Reproduction checklist for another SoC

1. Hash and log every blob and pinned source tarball under ignored
   `artifacts/`.
2. Inventory the ELF (sections, `__versions`, relocations, CFI); find the GPL
   registration boundary.
3. Run a store-offset census for each register block; turn sizes into
   `static_assert`s.
4. Check every matrix: row sums, inverse pairs, packed words.
5. Implement in C11 and Rust from the spec; run differential, truncation and
   bit-flip tests; parity-test the kernel C under UBSAN.
6. Gate the series: `W=1` (`=y`/`=n`), `checkpatch --strict`, `--fuzz=0`,
   `CHECK_DTBS`.
7. Take a hashed backup, set up a one-shot reverting boot plus watchdog, and
   run non-display checks.
8. Hot-reload the driver, read back every register, and use a test frame that
   separates the planes.
9. Feed each hardware observation back into the spec, labelled
   [VERIFIED-HW] / [OBSERVED] / [INFERRED].
10. Commit without agent `Signed-off-by:`, with `Assisted-by:` and an honest
    statement of what was verified.
