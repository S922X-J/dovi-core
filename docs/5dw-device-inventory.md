# AM6B+ inventory: map the running 4.9 stack before capture

Bead: `dovi-ko-reverse-eng-5dw`. Read-only device inventory: 2026-10-15.
Approval: `dovi-ko-reverse-eng-biz` (approved). Predecessor: [c4t](c4t-picture-oracle.md).

## Decision

**Do not try the previously inspected 5.15 VDIN capture commands on this device.**
The owned AM6B+ reports CoreELEC Amlogic-ng with kernel **4.9.269**, not the
acquired Amlogic-no/5.15 candidate. Both live VDIN nodes report `disabled`;
no `/dev/vdin*` or `/sys/class/vdin` was found. The next cheap step is to map
this exact release to its 4.9 driver/config sources, then decide whether any
existing capture interface can observe composed pixels safely. Do not enable
VDIN or patch the DT/kernel merely because the newer source has a capture route.

This closes the bounded inventory, **not** the picture-oracle gate. No playback,
FEL contribution test or capture occurred. The user's trusted-module premise
remains a supported-valid-input, matching-stack assumption, not a new measurement.

## Observed installed state

Raw output stays private. Coordinates below name sections in `probe-01.log`,
`probe-02.log` and `probe-03.log` under
`artifacts/dovi-ko-reverse-eng-5dw/oracle/` (P1, P2 and P3).

| Boundary | Observation | Limit |
| --- | --- | --- |
| Access / board | Existing strict SSH trust and authentication succeeded; UID 0; DT model `UGOOS AM6B`, compatible `amlogic, g12b` (P1) | Consistent with user's AM6B+ identification; DT strings do not independently attest board/RAM revision |
| OS | CoreELEC official `21.3-Omega_nightly_20251102`, `Amlogic-ng.arm`; build ID `ae568d46f2c86d346294f4527cdde022acdcb7a0` (P1) | Reported build ID, not yet verified source/patch correspondence |
| Kernel | `4.9.269`, SMP PREEMPT, build date `Sun Nov 2 21:42:31 IST 2025`, running machine `aarch64` (P1) | Kernel machine does not establish module ELF architecture or userland bitness |
| Loaded components | `/proc/modules` lists `dovi`, `amvdec_h265`, `decoder_common`, `firmware`, `amlvideodri`, `amvdec_ports` and V4L2 support (P2) | Loaded names do not prove successful FEL processing, firmware identity, or backing-file equality |
| Capture build | `CONFIG_AMLOGIC_MEDIA_VIDEOCAPTURE=y`, `CONFIG_AMLOGIC_V4L_VIDEO=m`; `CONFIG_AMLOGIC_VIDEO_CAPTURE` and `CONFIG_AMLOGIC_VIDEOIN_MANAGER` are not set (P3) | Selected config lines only; exact 4.9 symbol roles need matching source |
| Dolby build | `CONFIG_AMLOGIC_MEDIA_ENHANCEMENT_DOLBYVISION=y`, `CONFIG_DOLBY_FW=y` (P2/P3) | Does not identify actual HEVC microcode bytes or secure/local loading mode |
| Live VDIN DT | `/proc/device-tree/vdin0/status` and `vdin1/status`: `disabled`; both `v4l_support_en` reads: absent/unreadable (P3) | Probe cannot distinguish absence from unreadability; newer-driver property semantics not assumed for 4.9 |
| Capture nodes | `/dev/video10` and `/dev/video23` exist; `/dev/vdin*` has no match; `/sys/class/vdin` absent (P2) | No video-node name/driver/capability query authorized; neither node is established as a post-composer tap |
| Parameter surface | `/sys/module/aml_media/parameters` absent; `amdolby_vision/parameters` exists (P2) | Parameter names are not interoperable contracts across driver revisions |
| Approved Dolby values | `dolby_vision_flags=5`, `dolby_vision_mode=5`, `dolby_vision_ll_policy=0`; `enable_fel` and `enable_mel` absent/unreadable (P2) | Raw values only; do not decode against the 5.15 source or treat as FEL enabled/disabled proof |
| Idle output | Display mode `2160p60hz`; HDMI `attr` returned `,` (P2) | Color format, bit depth and DV transport remain unknown; not playback telemetry |
| Other interfaces | Video, Dolby and HDMI attribute names listed; Dolby includes `ko_info`, `support_info`, `cur_crc`, `debug` (P2/P3) | Their values were not read; names do not authorize debug/register or CRC operations |

### File identity, not running-image attestation

Only sizes and hashes were read; no module, firmware, kernel or DTB was copied.
`/storage/dovi.ko` reported absent/not a regular file. P2 records:

| Path | Bytes | SHA-256 |
| --- | ---: | --- |
| `/flash/dovi.ko` | 1292544 | `5ffe2348b2e12d682543d275f7282fb43aedfdcc7aaa8339d229ddca6abd130b` |
| `/flash/kernel.img` | 17580032 | `5196d6f25a0187e45f1f65a0855921b0247c40bd3055bf8e59e78d8e2f50385a` |
| `/flash/dtb.img` | 76264 | `0a404746f334f81672628b747fbc3a7d4115c3a0226dc36fd5cfd0270906d9ff` |

Boot source was not queried. These files may differ from bytes used at boot or
module load; the loaded `dovi` entry does not establish its file path or version.
No binary equality with previously acquired artifacts is asserted.

## Next smallest investigation and approval boundary

1. **Resolve source correspondence first.** Use the reported CoreELEC build ID to
   identify the matching release, kernel, media-driver revisions and config. Check
   already-held evidence first. New source acquisition requires separate approval.
   Trace the 4.9 capture build gates, `amlvideodri`/`amvdec_ports` roles, Dolby mode
   meanings and any supported FEL switch. A symbol or version resemblance is not
   sufficient. No device session or code execution follows automatically.
2. **Proposed next device approval: node identity only.** After source review,
   request one read-only SSH session to the same privately recorded target, idle,
   at most 30 seconds and 16 KiB. Use existing authentication, strict host trust,
   no key/config changes; allow only shell tests/printf, `head` and `readlink` for
   `/sys/class/video4linux/video10/name`, `video23/name` and each node's
   `device/driver` link. Save raw evidence under the new Bead's ignored directory.
   No device open/ioctl, stream/capture, other attributes, playback or setting
   changes. Stop on trust/auth/identity drift, sensitive output, missing paths,
   instability or resource bound. No intentional device changes to restore;
   normal access logs may remain. Close with source-backed node roles or explicit
   unknowns. This is a proposal, **not approval**, and is useful only if matching
   source plus those identities can resolve capture ownership.
3. **Choose route from evidence.** If an existing route safely samples composed
   output, propose a bounded qualification with exact lawful input hashes,
   tap/format, frame association and proven buffer-stop lifecycle. If enabling
   VDIN needs a build/DT change, compare that cost/risk with borrowed HDMI capture
   equipment before requesting any change. A raw pre-DM tap remains unlocated;
   output-mapped capture is a later, coarser boundary.

Remaining facts: boot source, board/RAM revision, loaded module version/file
identity, exact driver patches and firmware, Kodi/player/demux versions/settings,
TV model/settings, actual link format, lawful discriminating media and repeatable
EL influence. The narrow allowlist did not cover these. Full c4t qualification
still requires paired BL/EL/RPU and captured pictures; tables, CRCs, screenshots
and a DV indicator cannot substitute.

## Provenance and verification

Recovery used only c4t, 5dw, their referenced approval and evidence; no transcript.
The c4t manifest matched
`8fe60e733cb5a5479a8fcc8ef8ad854700a45cff609c5c6726631e6428d90321`;
its report and plan matched their manifest hashes before use. Other historical
records were not rehashed or used as new primary source evidence.

Approved limit: three SSH sessions, 60 seconds each, 256 KiB aggregate output.
Actual: three successful sessions, approximately 0.35 / 2.00 / 0.35 seconds,
**18,639 output bytes**, from 04:38:28 to 04:39:22 UTC. Each used
`-F /dev/null`, `BatchMode=yes`, `StrictHostKeyChecking=yes`,
`ConnectTimeout=10`, one connection attempt and `UpdateHostKeys=no`.
Local subprocess timeout was 55 seconds; per-probe regular-file output limits
were 64 / 128 / 64 KiB. Remote read commands and metadata are in `probe-0N.json`;
`probe-0N.log` retains exact bytes, including DT NUL terminators. Each metadata
record includes UTCs, duration, exit status, limits and output SHA-256. P1 also
records local SSH/Python versions. All sessions are consumed; further SSH needs
new approval.

No intentional device writes, capture, module load, acquisition, settings change,
service action or security bypass occurred. Ordinary access logs may remain.
Raw identifiers, addresses, module listings and command transcripts stay ignored
and are not sent to peers. The public report contains only the needed inventory.
Private `provenance.json`, `verification.md`, matrix logs and scoped review retain
local evidence. No production code or test logic changed; the existing five
synthetic CRC-reader tests do not validate this device or FEL playback.
