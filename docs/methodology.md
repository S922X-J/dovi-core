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

The process changed partway through. The first live tests were visual-first:
photograph the TV, form a hypothesis, rebuild, reload. That loop found real
bugs, but few fixes worked on the first try (§5). The project then moved to a
4-gate deterministic process built around a golden register oracle
captured from the vendor stack running on the same box (§6):

```mermaid
flowchart LR
  A["Acquire + hash"] --> B["Static triangulation<br/>(blob, GPL tree, shipped kernel ELF, mainline)"]
  B --> C["C11 reference + Rust no_std twin<br/>+ kernel patch series"]
  G1["Gate 1<br/>CoreELEC golden register oracle"] --> G2
  C --> G2["Gate 2<br/>offline bit-exact parity"]
  G2 --> G3["Gate 3<br/>headless mainline register diff = 0"]
  G3 --> G4["Gate 4<br/>human visual check"]
  G4 -->|discrepancy = missing observable| G1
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
| Which address is right? | `VPP_MATRIX_CLIP`: `0x1d64` is `VPP_MATRIX_COEF22` (`meson_registers.h:499`). Legacy `0x1d58` reads `0` on G12B [VERIFIED-HW]. The shipped CoreELEC kernel's `set_vpp_matrix` does `mov w0, #0x1dde` (`recovered-kernel.elf` `0xffffffc008f335b0`), so the G12B register is `0x1dde` [OBSERVED] |
| SoC-specific constants | `amdv_hw.c:2811-2815`: `CORE2A_SWAP_CTRL5` = `0xa8000000` on `is_aml_g12()`, `0xf8000000` on TXLX |
| Mainline defaults to undo | `meson_viu.c:429`: OSD1 RGB→YUV matrix enabled, which turns `fbcon` black into green before Core 2A |
| HDMI side | `amdv.c:1756-1770` (`get_mute_type`): modes 2/3/4 are `MUTE_TYPE_YUV`, and `hdmi_tx_hw.c:145` is the YUV-only feed. Together with `VPP_MATRIX_CTRL=0` in these modes, this implies Core 3 converts to YUV internally when `DIAG_CTRL=0` [INFERRED] |

Three address and semantics errors (`VPP_MATRIX_CLIP` at `0x1d64`,
`SWAP_CTRL6` at `0x36e6` instead of `0x36f7`, and Core 3 `mode=0` instead of
`2` for LLDV) entered a first audit. A second, independent audit caught them.
The second audit's "corrected" clip address, `0x1d58`, was still wrong for
G12B. Agreement between the GPL tree and the mainline headers did not settle
it: both describe more than one SoC generation. What settled it was the
**shipped vendor kernel binary** (`artifacts/lrs/derived/recovered-kernel.elf`,
extracted from the CoreELEC image). Treat the shipped kernel as a fourth
source, and prefer it over source trees for SoC-specific offsets. Plan for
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
python3 tests/test-patch-series.py           # 68/68 patches, --fuzz=0, pinned a2de78ee6ed8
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
  `0xff900000 + off*4` (`0x3968` → `0xff90e5a0`, `0x1dde` → `0xff907778`).
  dw-hdmi on G12A/G12B is direct byte MMIO at `0xff600000 + reg`
  (`meson_dw_hdmi.c:246-250`); the indirect ADDR/DATA ports are GXBB/GXL
  only.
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

### 4.6 Photo forensics: what a photo can and cannot show

There is no HDMI capture card, so the first display tests depended on photos.
The test frame drawn by `tools/dovi-fel-play.c` is built so that one photo can
separate the planes:

| Plane / path | Content drawn | Intended test |
| --- | --- | --- |
| OSD1 → Core 2A | `fbcon` text plus an ARGB8888 badge: green `0xD020C060`, dark slate `0xB0303848` and gold `0xD0F0A820` swatches, white `0xE8FFFFFF` border (`dovi-fel-play.c:1280-1298`) | Core 2A DM, OSD matrix, postblend background |
| VD1 → Core 1A | NV12 3840×2160: 7 SMPTE bars plus an 8-step grey ramp with `U=V=128` | composer, `dm_reg1`, `dm_lut1`, VD1 format/range |
| Both → Core 3 → HDMI | Sink's DV badge on or off | `dm_reg3`, `md_reg3`, VSIF, bus format |

What happened [VERIFIED-HW]:

- **Live test 1** (`meson-drm.ko` `4fe53b0e`, `IMG_0691.HEIC`): the grey ramp
  came out green→blue→bright-green→red→yellow. This was read as "OSD1 and
  Core 3 are fine, the fault is in VD1 → Core 1A". That reading led to a real
  bug, the `VPP_DOLBY_CTRL` BIT(14) truncation (§5). But the "correct" OSD
  evidence was wrong on two counts. The black console with white text was
  seen *before* TV-LED started (#110). The badge colours were judged against
  expectations rather than against the colours the tool actually draws.
- **Live test 2** (`3c65bf4c`, `IMG_0692.HEIC`): the SMPTE bars were sharp,
  and the console was clean after exit. But every plane, OSD included, showed
  the raw 12-bit tunnel container as RGB: R≈0 on the ramp, with G and B
  changing non-monotonically. The sink was not de-tunnelling. That pointed at
  HDMI transport, not at any colour block.

Rules that follow:

- Compare every photo against the exact values the test tool draws, taken
  from the tool's source.
- Record mode, RPU, module hash and timestamps, so you know which phase of
  the run a photo shows.
- Write down only what is visible, separately from the explanation.
- A photo is coarse end-to-end evidence. It never verifies a coefficient or a
  register value.

---

## 5. Post-mortem: why visual-first testing rarely fixed things first time

Each live display cycle exposed at least one new root cause. None of the five
below was caught by the offline gates in §3. They all passed, because the C,
Rust and kernel engines agreed with each other and with the spec, and the
spec was what was wrong.

| # | Root cause | How it showed up | What actually found it |
| --- | --- | --- | --- |
| 1 | `VPP_WRAP_OSD1_MATRIX_*` (`0x3d60..0x3d6d`) reads as 0, so save/restore wrote back 0. `VPP_DUMMY_DATA1` (`0x1d69`) is 3×10-bit, so the 8-bit fallback `0x00108080` decodes as green | Green SDR console after DV exit (`IMG_0689`) | `/dev/mem` read-back after exit (#78, #83), vendor field layout (#92). Fixed: `0x3d6d \|= BIT(0)`, `0x1d69 = 0x04080200` (#110) |
| 2 | `VPP_DOLBY_CTRL` (`0x1d93`) written whole as `0x08`, clearing BIT(14) (`dither_mode`: 0 = cut high 2 bits, `bitdepth.c:187-200`). The vendor only does read-modify-write | Luma-dependent hue wrap on the grey ramp, soft bars (`IMG_0691`) | Matching each ramp step's computed `I12[11:9]` to its rendered colour (#92). Fixed by read-modify-write with BIT(14)=1; read-back `0x4008` (#150) |
| 3 | HDMI metadata transport. The VSIF was cleared and rewritten on every flush, with `FC_DATAUTO1/2 = 1/0x11` where the vendor uses `0/0x10` (#123). VSIF `PB4..PB6 = 82 0b d6` where `dovi.ko` sends `02 00 00`, because `src_dm_version` and `eff_tmax_pq` were filled from the sink's EDID (#143). The leading L1 block that `GenerateOutputMd` always emits was missing (#125) | Sink did not de-tunnel; raw container on screen (`IMG_0692`). Fixing these three was necessary for vendor parity, though Gates 1–4 later showed `VPU_HDMI_DITH_CNTL` and Core 3 per-VSYNC tunnel re-arm were also required (§6) | A static audit of our own code found nothing (#120). Comparing transport cadence and packet bytes with the vendor did (`hdmi_tx_hw.c:2548-2552`, `.ko` `0xf04/0xf08`, `0x7d70-0x7e8c`) |
| 4 | dw-hdmi offered 12-bit 4:4:4 (`YUV12_1X36`, 891 MHz at 4K60) for LLDV, above the sink's `Max_TMDS = 600 MHz`. The correct format is `UYVY12_1X24` at 594 MHz | A 4K60 LLDV link above the sink's TMDS limit | Checking bus-format negotiation against the EDID (#112, #144). Fixed in `0058` (#150) |
| 5 | `VPP_MATRIX_CLIP` address: `0x1d64` → `0x1d58` → `0x1dde` | LLDV YUV422 post-matrix gain and clip | `0x1d58` reads 0 on G12B; shipped kernel `set_vpp_matrix` (#144) |

What these have in common:

- **Every one is a mismatch with the vendor stack's *runtime state***: a
  register value, field width, address, packet byte or packet cadence. None is
  an algorithm error. Offline parity cannot see them, because there is no
  vendor oracle on that side of the comparison.
- **A photo cannot name a register.** Each symptom (green, wrap, raw
  container) fits several causes, so each fix needed a hypothesis, a rebuild,
  a reload and another photo.
- **The loop needs a person present.** Visual tests need someone at the TV,
  and worker permission prompts timed out while the user was away (#96–#104,
  #134, #140). Each cycle cost hours of wall time for minutes of real work.

---

## 6. The 4-gate deterministic golden-oracle process

The vendor stack (CoreELEC kernel plus `dovi.ko`) boots on the same AM6B+
from the same USB stick (§4.2). That makes its register state a ground truth
you can capture and diff. Every gate must pass before the next one runs.

### Gate 1: live CoreELEC golden register oracle

- **Read-only access.** `/tmp/rdreg` is a static helper that opens `/dev/mem`
  `O_RDONLY` and can only read, so a capture cannot disturb the vendor
  pipeline. It is staged on the box and is not part of CoreELEC's boot files.
- **Capture.** `../linux-ugoos-am6b/scripts/hw-reg-oracle.py capture <label> <out.json>`
  reads, in one SSH round-trip per width:
  - 32-bit VCBUS words: VPU, VPP, OSD, VD1/VD2 HDR2, Core 1A/2A/3 control,
    `dm_reg3`, `md_reg3`;
  - 8-bit dw-hdmi registers (`0xff600000`): AVI, VSD, `FC_DATAUTO0..3`,
    `FC_PACKET_TX_EN`, the DRM InfoFrame, `MC_*`, `CSC_*`;
  - HDMI TOP (`0xff608000`) and HHI PLL/PHY (`0xff63c000`).

  It writes one JSON snapshot per mode: `sdr`, `tv-led`, `lldv-yuv422`,
  `tv-led-fel-half`, `hdr10`. Snapshots go under ignored
  `artifacts/hw-oracle/{coreelec-golden,mainline-7.2.11}/`.
- **Offset verification.** `hw-reg-oracle.py verify-offsets meson_dovi.h <vendor headers…>`
  checks every non-core `#define` against vendor headers. It also checks a
  short list of offsets read directly from `recovered-kernel.elf`
  (`VPP_MATRIX_CLIP 0x1dde`, `G12_VD1_IF0_GEN_REG3 0x3216`, `VD1/VD2_HDR2_*`,
  `OSD1_HDR2_MATRIXI/O_EN_CTRL 0x38db/0x38dc`, `VPP_VADJ1_MISC 0x3280`). Any
  offset with no reference fails.

After reviewer audit (#157, #221, #247), the oracle grew from 277 to ~680
registers (adding `HDMITX_TOP`, `HHI_VPU_MEM_PD_REG0..2`, G12B shifted
`VD1`/`VD2` MIF + `AFBCD0/1`, `CORE1A_COMP_REG_000..172`, `VPP_VLTI_CTRL
0x1d99`, and `HDMI_A_VIDPOLCFG 0x5009`) and captured all 5 CoreELEC golden
JSONs (`sdr`, `tv-led`, `tv-led-fel`, `lldv-yuv422`, `hdr10`) alongside
`/sys/class/amdolby_vision/dv_mode` `0x70` LUT and register dumps.

### Gate 2: offline bit-exact parity

This is §3, now anchored to Gate 1. C11, Rust `no_std` and the kernel
`meson_dovi_*.c` (built on the host under UBSAN) must match each other *and*
the golden values for the same RPU and mode:

- `dm_reg3[0..25]` and `md_reg3` words;
- the VSIF bytes;
- `comp_reg`, `dm_reg1`;
- the `dm_lut1/2` contents, which are DMA-loaded and cannot be read back over
  MMIO.

### Gate 3: headless mainline register diff

- Run the same capture on mainline while `dovi-fel-play` runs each mode, with
  no human watching.
- `hw-reg-oracle.py diff <golden.json> <candidate.json>` prints the decoded
  key fields of both snapshots. It exits non-zero on any diff outside an
  explicit, commented ignore list:
  - HHI PLL/PHY tuning, which varies with fractional rates and cables;
  - `FC_DRM_PB*` outside HDR10;
  - `md_reg3`, which is diffed separately when Core 3 runs in tunnel modes.
- Sort every differing bit into one of three groups (#152):
  - **(a)** a real bug: fix it in Gate 2 and re-capture;
  - **(b)** an expected difference (e.g. a mainline-only plane or format),
    documented with its reason;
  - **(c)** unobservable here (write-only register, LUT SRAM): close it with
    the blind-spot rules below.
- The target is **0 unexplained diffs** before anyone is asked to look at
  the TV.

### Gate 4: human visual check, as a backstop

- A person looks at the TV only after Gates 1–3 are green, with the test
  frame from §4.6 and the sink's DV badge as checks.
- If Gate 4 shows a problem while Gates 1–3 are green, the oracle is missing
  an observable. Add that observable to Gate 1 or Gate 2. Do not start
  guessing at causes from the photo.

### Closing static-MMIO blind spots without stalling

Some state cannot be read back. Each kind gets a fixed way to close it:

| Blind spot | Example | How it is closed |
| --- | --- | --- |
| Write-only or read-as-zero registers | `0x3d60..0x3d6d`; `0x1d58` on G12B | Census of stores in `dovi.ko` and `recovered-kernel.elf` to find what the vendor writes and when. Program those known values; never save and restore a read-back |
| LUT SRAM loaded over a DMA port | `dm_lut1/2`, 1,280 words each | Compare generated LUTs offline against the vendor debug dump or the blob's generator (Gate 2) |
| On-wire packet cadence | VSIF every frame | Match the configuration exactly (`FC_DATAUTO0..2 = 08 00 10`, in-place payload update), then confirm the sink reacts (DV badge). Without an HDMI analyser, delivery itself is [INFERRED] |

Whenever an observable is missing, choose **one** of three actions:

1. add it to the oracle;
2. run a census in the shipped binaries;
3. run a single bounded live experiment, with the expected result written
   down beforehand.

Pragmatic experiments are allowed. Do not wait for full coverage before
moving on, and do not run open-ended tweak-and-look loops.

### Worked outcome: Gate 3/4 diffs, the 24 s VSIF-off bisection and full visual pass

Executing Gates 1–4 end-to-end closed every remaining gap without open-ended
visual trial-and-error:

1. **Gates 1–2 (15 LSB & register catches offline, #178–#190).** Diffing the 5
   CoreELEC golden snapshots and `0x70` LUT dumps against C11/Rust/`0056`
   caught 15 concrete discrepancies before touching the TV: `DE_CT2LEFT_rounded(1311)`
   4%-crosstalk removal and VSVDB target-primary gamut matrix in LLDV `b2a`,
   per-mode `eotf_param1/2` (`(20, 3030) -> (0xa7, 0x0dfc4017)` in LLDV;
   `0x0fa00000` in HDR10), truncated BT.2020 `rgb2yuv` (`19009` vs `19010`),
   Core 2A SDR BT.709 Q15 HPE×`CT(0.04)` (`0x4fc025db…`), HDR10 InfoFrame
   fixed BT.2020 D65 primaries + AVI BT.2020 colorimetry, 8-bit `VPU_HDMI_DITH_CNTL`
   handling (`0059`), and AFBC 4:2:0 horizontal chroma phase
   (`AFBC_VD_CFMT_CTRL = 0x10310c11` in `0063`).
2. **Gate 3 → Gate 4a (4 modes pass immediately; TV-LED isolated post-Core-3,
   #200–#212, #232).** Headless `gate3` diffs caught two G12B hardware
   contracts (`#200`):
   - Amlogic's 36-bit VPU→`dw-hdmi` bus wires only the YUV input pins
     (`TX_INVID0 = 0x09/0x0b/0x0d` and `0x12/0x14/0x16`; `TX_INVID0 = 0x01`
     RGB888 samples tied-off `0x000000` black [VERIFIED-HW]), so TV-LED runs
     zero-CSC `0x09` passthrough with an RGB Full AVI override (`yuv_input_bus_wired`).
   - TV-LED tunnel `md_reg3` requires `dm_bytes[62] = 1` (`signal_chroma_format = 4:2:2`,
     `raw_metadata[16] = 0x00010102`), alongside pre-reset `DOLBY_PATH_CTRL`
     unbypass and a 2-VSYNC LUT DMA reload.

   With those fixes landed, **SDR**, **LLDV-YUV422 4K60** (`IMG_0694.HEIC`),
   **Profile 7 FEL dual-layer** (4K BL + 1080p VD2 EL + Core 2A OSD, 721/721
   frames @ 60 Hz), and **DV→HDR10** all passed 100% visually on the LG OLED
   [VERIFIED-HW]. Only **TV-LED** still showed a solid black screen under an
   active `[Dolby Vision]` badge (`gate4/tv-led.json`), and a 5 s zero-rebuild
   test with a valid CMv4.0 `L1+L9+L254` RPU (#217) ruled out orphan `L254`
   as the blanking cause (while confirming unsolicited `L254` must not be
   appended to CMv2.9 RPUs).
3. **Gate 4b & the 24-second VSIF-off live binary bisection (`IMG_0699`..`0701`,
   #220–#238).** Gate 4b matched `dw-hdmi`'s 8-bit packetizer to CoreELEC
   golden (`VP_PR_CD = 0x00`, `VP_CONF = 0x46`, `FC_DATAUTO3.GCP_AUTO = 1` so
   `CD=0` GCP clears prior 36-bit Deep Color, and `HDMI_A_VIDPOLCFG = 0x1a`
   matching +hsync/+vsync polarity) and dropped synthetic CMv2.9 `L254`. When
   TV-LED still blanked with VSIF enabled, a **24-second zero-rebuild
   `/dev/mem` binary bisection** split the 8-bit wire from the LG OLED's
   tunnel unpacker across four 6 s phases (#220, #235):
   - **0–6 s (VSIF ON):** Solid black + LG `[Dolby Vision]` badge (`gate4b/tv-led.json`).
   - **6–12 s (`IMG_0699.jpg`, VSIF OFF via `FC_DATAUTO0 = 0`, `FC_VSDPAYLOAD0 = 0`):**
     Instant razor-sharp 4K60 raw `OPMODE=5` tunnelled bars (`G = I[11:4]`,
     `R = 0x80` neutral IPT chroma → red→orange→olive→green ramp), Core 2A
     OSD badge, and the **1-pixel bright-red Line-0 metadata carrier**
     terminating ~65% across Bar 6 (`y = 0`).
   - **12–18 s (`IMG_0700.jpg`, sync polarity toggle)** & **18–24 s (`IMG_0701.jpg`,
     `VPU_HDMI_DATA_OVR = 0x80ff00ff` → solid bright green, confirming
     3×10-bit `[19:10] = G` with zero channel swap)**.

   `IMG_0699.jpg` proved the 8-bit `VPU → dw-hdmi → LG OLED` wire and Line-0
   `(x=0, y=0)` framing were 100% intact [VERIFIED-HW], narrowing the failure
   to bit-0 tunnel metadata integrity. Diffing `gate4b/tv-led.json` against
   `coreelec-golden/tv-led.json` pinpointed two exact bugs (#236, #237, #242):
   - **`CORE3_REG4 = 0x6` (vs golden `0x4`) & missing per-VSYNC tunnel FIFO
     re-arm:** Gating `+5=7, +4=4->2, +2=1` (`md_program_start`) behind
     `if (core3_reconfig)` caused Frame 1 to write `MD_REG3` + `+3=1` without
     `+2=1` (faulting Core 3's scrambler to `0x6`), and Frame 2+ stopped
     re-arming Core 3 altogether. Vendor `dv_core3_set()` (`amdv_hw.c:3233-3306`)
     skips unchanged `dm_regs` but re-arms `+5=7, +4=4->2, +2=1, MD_REG3, +3=1`
     on every VSYNC. Fix: hold `dovi_vblank_ref` in `TV_LED` and run a
     `< 6 µs` (~28 VCBUS writes) `dovi_rearm_core3_md()` at the top of every
     VSYNC well ahead of Line 0.
   - **TXLX vs G12B `VPP_CLIP_MISC0` offset (`0x1d99` vs `0x1dd9`):** On G12B,
     `0x1d99` is `VPP_VLTI_CTRL` (vertical LTI sharpening; real
     `VPP_CLIP_MISC0/1` are `0x1dd9`/`0x1dda`, and `0x1d94`/`0x1d95` are
     TXLX-only). Writing `0x3fffffff` to `0x1d99` sharpened across the
     Line-0 → Line-1 edge and corrupted bit-0 metadata. (Gate-4c also set
     4K OSD `CORE2A_SWAP_CTRL4 = 0x00100010` and zeroed
     `OSD1_HDR2_MATRIXI/O_EN_CTRL` `0x38db`/`0x38dc` after `OSD1_HDR2_CTRL = 0x0001c040`.)
4. **Gate 4c full visual victory (`IMG_0704.jpg` & `IMG_0705.jpg`, #252).**
   On the very next live run, both **TV-LED CMv2.9** (`IMG_0704.jpg`) and
   **TV-LED CMv4.0** (`IMG_0705.jpg`) passed 100% visually on the LG OLED
   [VERIFIED-HW]: `[Dolby Vision]` badge active, textbook SMPTE colour bars,
   smooth 8-step PQ grey ramp, and razor-sharp Core 2A OSD badge — completing
   **SDR**, **TV-LED CMv2.9**, **TV-LED CMv4.0**, **LLDV-YUV422 4K60**,
   **Profile 7 FEL Dual-Layer**, and **DV→HDR10** on mainline Linux `v7.2.11`
   with zero proprietary `dovi.ko`.

---

## 7. Multi-model agentic workflow and upstream compliance

### 7.1 Role split

| Role | Model profile | Owns |
| --- | --- | --- |
| Coordinator | long-context planner | live display tests, user hand-offs, task routing |
| Analyst / oracle analyst / reviewer | reasoning-heavy | disassembly, vendor triangulation, diff triage, audits; read-only |
| Hardware (non-visual) | implementation | read-only SSH dumps, staging modules, oracle captures; no display changes |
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
- **Keep read-only and write roles apart on hardware.** The non-visual
  hardware agent only reads and stages. Only the coordinator, with the user
  present, changes what is on screen.
- **Never work around a timed-out permission prompt.** If an approval times
  out, report the exact command and wait. Do not switch to a different tool
  to reach the same resource (#134, #140).
- **Switch models on quota exhaustion and keep the conversation.** Killing an
  agent and respawning it loses context.

### 7.2 Linux kernel rules (`Documentation/process/coding-assistants.rst`, `generated-content.rst`)

- **AI agents MUST NOT add `Signed-off-by:`.** Only the human submitter, after
  reviewing the patch, certifies the DCO. Current status: patches
  `0055`–`0068` (and modified earlier patches such as `0003`) carry 0
  un-recertified `Signed-off-by:` and accurate `Assisted-by:` trailers
  (#142, #251), and `dovi-ko-reverse-eng` agent commits carry none.
- Add `Assisted-by: AGENT_NAME:MODEL_VERSION [TOOL1] [TOOL2]` to every patch
  with meaningful tool-generated content. List analysis tools (sparse,
  coccinelle, smatch) but not git, gcc or make. Name the models that were
  actually used; the reviewer flagged a generic `gemini-2.5-pro` tag (#123).
  Never strip the tag before posting to LKML.
- **State the verification level in the changelog**, separately for each path:
  - offline only: `W=1`, checkpatch, `--fuzz=0`, host UBSAN parity, `TEST_ONLY`;
  - silicon register read-back: e.g. TV-LED VSD `46 1b d0 00 02 00 00`,
    `VPP_DOLBY_CTRL = 0x4008` (#150);
  - silicon visual: name the board, sink, mode, module hash and what was seen
    (e.g. AM6B+ + LG OLED visual PASS across SDR, TV-LED CMv2.9/CMv4.0
    `IMG_0704`/`0705`, LLDV-YUV422 `IMG_0694`, P7 FEL dual-layer, DV→HDR10);
  - not yet hardware-tested (e.g. newly landed Tier-2 HS200 eMMC `0067`,
    thermal mask `0068`, and Armbian USB boot image).

  Do not write "verified on target hardware" before the test has happened.
- Bug fixes follow the documented procedure: reproducer, fix, build, a
  `Fixes:` tag, `get_maintainer.pl`, and an explicit list of what could not be
  tested.
- Driver-private UAPI (`DOVI_OUTPUT_MODE`, `DOVI_RPU_METADATA`, the VD2 EL
  plane, `HDR10PLUS_METADATA`) goes out as `RFC` with an open-source userspace
  consumer, per `Documentation/gpu/drm-uapi.rst`.

---

## 8. Reproduction checklist for another SoC

1. Hash and log every blob, vendor image and pinned source tarball under
   ignored `artifacts/`. Extract the shipped vendor kernel ELF.
2. Inventory the ELF (sections, `__versions`, relocations, CFI); find the GPL
   registration boundary.
3. For each register block, run a census of stores in the blob *and* the
   shipped kernel; turn struct sizes into `static_assert`s.
4. Check every matrix: row sums, inverse pairs, packed words.
5. Implement in C11 and Rust from the spec; run differential, truncation and
   bit-flip tests; parity-test the kernel C under UBSAN.
6. Gate the series: `W=1` (`=y`/`=n`), `checkpatch --strict`, `--fuzz=0`,
   `CHECK_DTBS`.
7. Take a hashed backup, set up a one-shot reverting boot plus watchdog, and
   run non-display checks.
8. **Gate 1:** boot the vendor stack and capture read-only golden snapshots
   for every output mode; verify all offsets against vendor headers and the
   shipped ELF.
9. **Gates 2–3:** reach bit-exact offline parity with the golden values, then
   0 unexplained diffs on mainline with no one watching.
10. **Gate 4:** visual check last. Any discrepancy becomes a new observable,
    not a guess.
11. Commit without agent `Signed-off-by:`, with `Assisted-by:` and a statement
    of what was verified, path by path.
