# Pinned same-hardware feasibility baseline

Decision: `dovi-ko-reverse-eng-jd2.1`. Approval: `dovi-ko-reverse-eng-adp`
(approved 2026-10-16 UTC). Release lookup and final approval: 2026-10-16 UTC.

## Current identity status — 2026-10-16

[Source intake `ujf`](mainline-source-intake.md) corroborates the original target
and rc1 tag/commit pins, verifies full target seed files, and resolves rc1 base
recipe revisions. No selected-pin contradiction was found. Related information
retrieval is now broadly approved in `ujf`, superseding this report's historical
per-file retrieval gate; implementation/build/device/runtime gates remain closed.
Original decision and pins below are preserved. [Measured rc1 evidence](rc1-release-container-evidence.md)
now joins package and on-disk hashes, not complete same-boot/config/resident identity;
original release logs are unavailable by the agreed records route. Boot/live DT
mismatch remains. [Current reconciliation](mainline-contract-reconciliation.md)
assigns remaining work without changing these pins. Source seeds are not effective
build or runtime attestation; port planning remains NO-GO. Historical retrieval
and next-action statements below do not override the current scope or queue.

## Selected target

The user selected the latest final upstream Linux release, without an LTS-only
restriction. [Kernel.org](https://www.kernel.org/) listed **7.2.11**, dated
2026-10-15, as latest/stable; 7.3-rc7 was a development release and is excluded.
Freeze this selection rather than silently following future releases.

- Repository: `https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git`.
- Tag: `v7.2.11`; annotated tag object
  `8316c24ec1b77dba19ba072ca4fe251b36dc65d3`.
- Peeled commit: `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`.
- Configuration seed: unchanged `arch/arm64/configs/defconfig` at that commit,
  with no extra fragments selected. This is not a generated `.config`.
- Board source: `arch/arm64/boot/dts/amlogic/meson-g12b-ugoos-am6.dts`
  at that commit. It identifies `Ugoos AM6`, compatible `ugoos,am6`,
  `amlogic,s922x`, `amlogic,g12b`, and includes `meson-g12b-w400.dtsi`.

Official `git ls-remote` returned both tag identifiers above. Public pinned
Google kernel mirror pages corroborated source presence:

- [ARM64 defconfig](https://kernel.googlesource.com/pub/scm/linux/kernel/git/stable/linux-stable/+/a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea/arch/arm64/configs/defconfig),
  reported blob `654a102cb5bc558accb39ca6d04636d714406169`.
- [AM6 DTS](https://kernel.googlesource.com/pub/scm/linux/kernel/git/stable/linux-stable/+/a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea/arch/arm64/boot/dts/amlogic/meson-g12b-ugoos-am6.dts),
  reported blob `dbd72fe0f53fc885a0350b1c1633fe3c01c12b3c`.

The config excerpt includes `CONFIG_ARCH_MESON=y`, `CONFIG_DRM_MESON=m`,
`CONFIG_VIDEO_MESON_VDEC=m`. These settings do not establish Dolby/FEL support.
The rendered config response was truncated; no full-content hash verification
or complete config audit is claimed. Git identifiers are server-reported, not
signature verification. Kernel.org's HTML tree returned an Anubis challenge;
normal public Git refs and the public mirror supplied the needed information.

The AM6 DTS is the selected source-analysis board candidate, not a demonstrated
match to every AM6B+ board revision. Include closure, board resources, generated
configuration and toolchain effects remain evidence obligations. No build or
hardware test occurred.

## Selected installed reference

The user reported upgrading the same AM6B+ to:

| Field | User-provided value |
| --- | --- |
| Kernel (`uname -r`) | `5.15.196` |
| CoreELEC version | `22.0-Piers_rc1` |
| Build ID | `75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af` |
| Architecture/device | `Amlogic-no.aarch64` / `Amlogic-no` |
| Build/project | `official` / `Amlogic-ce` |
| Module file | `/storage/.config/dovi.ko` |
| Module SHA-256 | `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7` |

That user-provided file hash exactly matches the acquired patched module in
[8wj](8wj-acquisition.md). Its statically inspected multi-parser contract in
[lrs](lrs-image-abi.md) is therefore the selected module contract. Preserve the
96-byte table extent, CFI, nested-layout and lifecycle uncertainties; no ABI
checks may be bypassed. The file hash is not loaded-byte attestation.

The installed **rc1** build differs from the acquired nightly build
`cce45f9617843a3b5a1a6bcc748ed1b81ed9a614`, despite matching kernel release.
Do not substitute the acquired image's driver/config/CRC findings for installed
rc1 evidence. Exact rc1 driver recipes, patches, config/DT, firmware and loaded
module correspondence remain to be established. Historical
[4.9 installed inventory](5dw-device-inventory.md) remains valid for its earlier
observation, not the upgraded installation. No 4.19 baseline was selected.

## Operating point and premise

The user accepted one first case: **Dolby Vision Profile 7 FEL,
3840×2160 at 24000/1001 frames/s, standard TV-led Dolby Vision HDMI output**.
Exact lawful stream identity/hash, sink identity/capability and transport
precision/colorimetry remain unresolved; this specifies the investigation,
not measured playback telemetry.

Assume correct Dolby behavior for supported valid inputs on the matching vendor
stack. This is an accepted premise, not measured equivalence of the upgraded
installation or a proof of FEL contribution. Preserve the same physical S922X-J
hardware-backed path initially. Reference pictures and VDIN remain deferred.

## Decision provenance and approved boundary

In this session the user selected latest final Linux, accepted the operating
point, selected the upgraded installed baseline, supplied OS/kernel identity and
module hash, and requested target lookup. Final approval
`dovi-ko-reverse-eng-adp` approved the pinned target/config seed/board candidate,
reference and bounded scope. Beads retains the human decision; cancelled earlier
clarification prompts were not approval.

Approved: record this report, inspect retained evidence, perform the sequenced
source-only ABI/decode/buffer/display feasibility investigation in the
[existing plan](../.pi/plans/2026-10-15-same-hardware-mainline-feasibility-plan.md),
report named providers or explicit gaps, obtain independent review, run offline
checks and make task-owned local authored-report commits. Source inventory is
next (`dovi-ko-reverse-eng-jd2.2`), not kernel implementation.

Further missing-source retrieval requires an exact bounded manifest and separate
approval. No binary acquisition, vendor execution, module loading, device access,
build/install, kernel patches, deployment or push is included. Stop on target or
provenance drift, incompatible baseline mixing, unavailable essential evidence,
or unlawful/protected access. Missing mandatory edges may produce NO-GO; changing
pins invalidates affected analysis and requires rechecking.

This gate selects an investigation baseline. It does not establish mainline
playback feasibility, a safe deployment configuration, or FEL picture equivalence.
Shared historical/current roadmap pointers remain for the plan's final review
step; this report does not rewrite earlier observations.
