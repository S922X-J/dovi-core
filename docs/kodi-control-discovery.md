# Existing Kodi interface and playback-status discovery

Bead: `dovi-ko-reverse-eng-c54.19.2` (B). Checked:2026-10-17 UTC.

**At initial discovery, read-only JSON-RPC queries worked; playback was untested.**
User authorized interface/current-state discovery without starting anything. At that
checkpoint the private selected media was untouched, and no new player installation,
settings change, credential access or playback command occurred. A
[later stock trial](kodi-playback-observation.md) observed progress and Stop/idle;
exact restoration remains unproved and was not promised.

## Observed

At2026-10-17T04:08:32Z, one separately pinned SSH-stdin pass returned seven records,
2410bytes, exit0, local0.461455s. Existing boot/identity/module brackets matched.
It did not repeat the earlier Dolby/RDMA scalar reads or collect a new trace.

| Query/metadata | Observation | Limit |
|---|---|---|
| Device loopback127.0.0.1:9090 | One TCP connection and one three-query batch succeeded | No alternate port, HTTP or service-enablement attempt |
| `Application.GetProperties` `[name,version]` | Kodi22.0 releasecandidate1; revision`4665ec22a4095ede758672c5d199802ce7efe916` | Reported revision matches candidate X source pin; not resident binary/source equality |
| `JSONRPC.Version` | 13.1000.0 | API schema version, not kernel version |
| `Player.GetActivePlayers` | `[]` | No reported active audio/video/slideshow players at this read; not all UI/game/playlist idle or original-context restoration |
| `/usr/bin/kodi-send` no-follow stat | Regular file, root/root,0755,5166bytes | Execute bits present; contents, invocation, ACL/mount restrictions and message delivery not tested |

`kodi-send` is a candidate action sender, not the status channel used here. No
separate CLI player is needed for this discovery. Future play/stop capability and
its exact effects must still be reviewed; successful read queries do not test them.
This later snapshot cannot retroactively identify playback during earlier perf samples.

## Bounds, source and privacy

[Collector](../tools/device_kodi.py) uses existing Python standard library and a
frozen two-module bundle with the [identity frame](../tools/device_identity.py).
Identity admission precedes discovery. One connection,2s connect/5s total socket
budget,16384 received-byte cap and16 parsed pre-reply notifications; outer60s remote
alarm/75s local SSH bound. No retry, fallback, settings/credential/media-file query,
player command or sender execution. Socket context manager closes on success/error;
client deadlines are not guarantees against kernel/app stalls or complete hidden-state
restoration. Ordinary connection bookkeeping/logging/caching can occur.

Eleven public text files were acquired from pinned CoreELEC/xbmc X source with
URL/time/SHA256/byte-count/tool/transport provenance. Candidate handlers cover
[application metadata](https://raw.githubusercontent.com/CoreELEC/xbmc/4665ec22a4095ede758672c5d199802ce7efe916/xbmc/interfaces/json-rpc/ApplicationOperations.cpp),
[player status](https://raw.githubusercontent.com/CoreELEC/xbmc/4665ec22a4095ede758672c5d199802ce7efe916/xbmc/interfaces/json-rpc/PlayerOperations.cpp)
and [TCP framing/announcements](https://raw.githubusercontent.com/CoreELEC/xbmc/4665ec22a4095ede758672c5d199802ce7efe916/xbmc/network/TCPServer.cpp).
Default port9090 may be overridden; a failed default-port probe would not prove
Kodi/control absence. This is not an exhaustive audit of all player backends.

Default TCP clients receive announcements, which can contain private media details.
Collector retains only validated requested metadata; drops unsolicited payloads,
unknown response fields and error-message/data content. Incremental UTF-8/JSON parsing
handles fragments and concatenated messages; duplicate keys/IDs, malformed schemas,
excess data/notifications and invalid typed fields fail closed. This run reports299
received bytes and0 parsed pre-reply notifications; trailing/unread traffic is not
counted as inspected. Raw TCP bytes are deliberately not retained or hashed, so they
cannot be independently reconstructed. This is data minimization, not protection
against privileged process inspection.

Initial independent review caught a16385-byte sentinel read beyond declared16384.
Parent reproduced it, moved the gate before receive, added exact-boundary tests,
rebuilt the bundle and obtained renewed PASS **before** device access. Nine helper
and25 identity tests passed; full115-test Nix/uv suite passed before the one attempt.
No test/review grants playback authority.

## TV-off troubleshooting follow-up

At2026-10-17T04:36:56Z, one separately reviewed `--display-status` pass returned
2993bytes/eight records, exit0; local0.472439s. Identity/boot/module brackets matched.

| Observed field | Result | Interpretation |
|---|---|---|
| Cached HDMI `hpd_state` | 1 | Driver reports hot-plug asserted; not physical TV power, valid picture or functional-link proof |
| `System.ScreenSaverActive` | true | Kodi screensaver bookkeeping active |
| `System.DPMSActive` | false | Kodi does not report DPMS active; not TV power measurement |
| Active players | `[]` | No reported active players; no playback failure reproduced |
| Persisted `enabled` | true | Candidate CEC configuration enabled, not live adapter readiness |
| Persisted `standby_pc_on_tv_standby` | 36028: IGNORE | This file does not request STOP on received TV standby |
| Persisted `pause_or_stop_playback_on_deactivate` | 36045: PAUSE | Separate source-deactivation policy; not proof an event occurred or playback stopped |

One1418-byte CEC XML candidate in default-profile peripheral_data was read with
no-follow/regular/stability checks. Only six whitelisted settings could be exported;
five were present. Legacy `pause_playback_on_deactivate` and `cec_standby_screensaver`
were false. Newer `cec_standby_screensaver_mode` was absent, **not default-filled**.
Actual active profile/adapter/effective in-memory settings remain unverified.

These results fit an idle/screensaver state and weaken the proposed configured
TV-standby-STOP explanation. They do not establish historical cause. At that
checkpoint the selected clip had not been started; empty players was not itself a
reproduced failure. That pass requested no wake, playback, settings change or CEC message.

Twelve additional pinned X text sources and13 reused hashes support review. Candidate
[CEC handling](https://raw.githubusercontent.com/CoreELEC/xbmc/4665ec22a4095ede758672c5d199802ce7efe916/xbmc/peripherals/devices/PeripheralCecAdapter.cpp)
allows multiple configured standby actions; shipped defaults are not live values.
Its GetDevicePowerStatus may re-request status over CEC, so it was excluded. Kodi
boolean queries read cached fields through GUI message handling; normal queue/cache
and filesystem atime effects remain possible. Client bounds cannot guarantee kernel/
app scheduling or full hidden-state restoration.

Default-profile names inventory<=1024, matching CEC XML files<=4, each accepted<=64KiB
(+one rejection byte); generated UTF-8 XML subset only, declarations refused. Other
setting values/raw XML are not retained or hashed. Existing TCP privacy/16KiB receive
and5s socket bounds remain; fourth fixed query asks only the two booleans above.
This pass reports393 received bytes and0 parsed pre-reply notifications. It does not
reconstruct discarded TCP/XML input or inspect all application state.

Private `artifacts/dovi-ko-reverse-eng-c54.19.2/oracle/display-status/` retains source/
preflight/review/pins, consumed marker, sanitized output and verifier. SSH JSONL SHA256:
`7c2b1052dab26bc81ea409d27bcb23524f961966be6663316322a363fe8a8cdf`.
Verifier joins eight records,12 new/13 reused source hashes and582 unchanged historical
artifact hashes. Four new tests observed RED;12 helper/26 identity and119 full Nix/uv
tests passed before action. No prior marker was reused.

## Playback-readiness follow-ups

Four further metadata-only passes on2026-10-17 kept matching device/boot/module
brackets. No playback, input, dismissal, signal or settings write occurred.

| UTC | Observation |
|---|---|
|20:45:49|No active players/HasMedia; master-lock flag false; video playlist1, repeat off, party mode false, live false. Advertised VideoPlayer type`video`, audio/video capable. Screensaver and both modal flags true; DPMS false.|
|20:53:07|Numeric current window12002: stock OK-dialog class. Localized window label discarded.|
|21:15:39|Matching OK-window brackets; displayed heading “Skin Shortcuts,” body reports “Unable to build menu.” No helper installation or log upload.|
|22:49:33|Unique named Kodi process with expected executable link/root UID; SigIgn`0000000001001000` includes SIGPIPE13. Selected metadata brackets matched. No executable contents or process arguments read.|

The builtin dim overlay is modeless, so screensaver alone does not explain modal
flags. Alert text does not diagnose its cause or prove a playback failure. Reviewed
[direct playback path](https://github.com/CoreELEC/xbmc/blob/4665ec22a4095ede758672c5d199802ce7efe916/xbmc/application/Application.cpp#L2079-L2148)
has no generic requirement to dismiss this OK alert. Forced fullscreen can change
the underlying window without blanket OK-dialog dismissal; exact skin visibility
remains unknown. Leave unrelated menu repair alone.

Live=false avoids treating PVR-masked repeat/party values as independent proof.
Factory metadata is not a decoder test. Window/text brackets are not atomic or
unique dialog identity; process/signal brackets do not bind a socket owner, attest
binary bytes or guarantee future disposition. None establishes TV power or D1–D3.

`--player-state` now uses seven fixed queries; earlier frozen six-query pass remains
separate evidence. `--kodi-dialog` requires fresh matching idle/unlocked OK context
before a second fixed primary-label query, then matching app/window brackets before
export. Private text stays in ignored evidence. `--kodi-signal` uses bounded process
names/comm discovery, then selected executable link/status fields only. All four
single-use markers are consumed. Never replay them.

Private `artifacts/dovi-ko-reverse-eng-c54.19.2/oracle/` subdirectories `player-state/`,
`player-window/`, `dialog-text/` and `kodi-signal/` hold
frozen bundles, exact reviews/pins and snapshots. The pre-action suite for that
metadata checkpoint passed167 offline tests. The then-current guardian prototype
had synthetic-clock/socketpair coverage for partial writes, lease loss and no false
restoration claim; it was not yet an admitted playback actor. Later trials are below.

### Normal disarmed device rehearsal

At2026-10-18T00:04:13–14Z a separately reviewed, explicitly no-play worker reached
Ready, changed only its newly owned connection's notification mask, then received
parent lease EOF. It reported zero Open bytes/no Stop, closed descriptors without
errors and was reaped with exit0. No media lookup/content, input, alert dismissal,
tracing, Kodi signals, installation or remote receipt file. Same process/SIGPIPE,
identity, boot and module brackets held; postcheck remained idle/window12002.

Evidence: `oracle/no-play-rehearsal/` under the private artifact root;10records/
3736bytes,29 source pins,178 public tests plus7 worker/parent/socketpair tests and
exact preflight review. Marker consumed; t07 was unconsumed at this rehearsal. Original state was
absence of this owned connection—not a promise of identical hidden Kodi state.
Normal EOF and SID/PGID checks **do not prove actual SSH-loss/cgroup survival**.

### Actual disarmed SSH-loss rehearsal

At2026-10-18T01:15:29–30Z, one separately reviewed attempt interrupted its **owned
local SSH process** after Ready. Guardian5236 subsequently wrote a private tmpfs
receipt reporting original parent5235 replaced by parent1, `not_started/lease_lost`,
zero Open bytes, no Stop and no descriptor-cleanup errors. Receipt completion was
53.432937ms after device-side Ready—not a general cleanup deadline. Local Ready-to-kill
interval was0.227ms; SSH exited-9. Separate inspection then matching-hash/inode removal
reported the one owned receipt absent, after exact bytes were saved locally.

All three phases matched identity/boot/module and Kodi-process/SIGPIPE gates. Postcheck
reported idle, repeat off/live false, window12002 and screensaver/modal true; pre-Ready
window/screensaver values were not exported. No media
lookup/content, playback, alert dismissal, tracing, Kodi signals or installation.
The receipt is evidence that this guardian reached its cleanup result after parent
loss; orphan exit/reaping was **not observed**. This does not prove armed Stop handling,
queued-Open cancellation, arbitrary cgroup survival or bounded kernel teardown.

Private `oracle/disconnect-rehearsal/` holds6/9/8 transport records totaling8310bytes,
30 reused source pins, exact frozen inputs, rejected/corrected reviews and offline
verification. Receipt SHA256:`d9e678e9a5077c5009a57c2e02f37a973c505532b7372ec994c7d161afa29dbe`.
Before action,178 public tests and23 private tests normal/-O/-OO passed. Review exposed
three host admission gaps: unknown post-state, ignored follow-up errors and ignored
captured start errors. All were reproduced and fixed before the admitted attempt.
Marker consumed; **never replay**. No Open/Stop occurred; t07 was unconsumed at this rehearsal.

## Path-environment follow-ups

Two [separate metadata passes](kodi-path-environment.md) on2026-10-18 compared four
proc environment fields without exporting values. The second matches stock
KODI_HOME `/usr/share/kodi/`, including its trailing slash; HOME and KODI_TEMP also
match fixed expectations, KODI_DATA is absent. Earlier `other` against a no-slash
string is not a configuration-error diagnosis. No cmdline, RPC, settings/media or
playback access occurred. Initial areas are not cached mappings or temp-content
proof. Both markers are consumed; the environment follow-up184-test suite passed.
A later candidate-config snapshot found no substitution sections in two default files,
one master-profile literal, and eight temp names without cleanup-name matches;200
tests passed before that pass. Its marker is consumed too. These remain physical
candidate observations, not cached-map proof; see the linked report.

## Evidence and next work

Private `artifacts/dovi-ko-reverse-eng-c54.19.2/oracle/kodi-discovery/` retains source
acquisitions, rejected/corrected bundles, both preflight reviews, tests, exact pins,
consumed marker, sanitized SSH JSONL, offline verifier and `verification.md`.
SSH JSONL SHA256:`906392b8b8098ed78cbb7cbabaca5f3680722ede0791cf509cfcf888b19eb6d7`.
Verifier checks seven records, fixed result shapes/continuity, both embedded sources,
11 source acquisitions and466 unchanged historical artifact hashes. It cannot
recompute discarded TCP payload or prove no independent concurrent application change.

[Selected-file validation](selected-media-validation.md) subsequently confirmed home
expansion, existing NFS4.2 soft mount and a10,665,258,820-byte regular file, without
content reads. Decision`t07` accepted ordinary wake/playlist/history effects for
one conditional<=20s trial without tracing. That [stock trial](kodi-playback-observation.md)
subsequently reported owned item/progress, Dolby/video flags0→1→0 and Stop/idle;
guardian reaped and postchecks matched identity. UI/disable-state differences remained.
**t07 is consumed.** A separately approved [combined trial](combined-playback-encline-observation.md)
then recorded48 sanitized events between active software-flag brackets and reported
Stop/idle with both workers reaped. **h6q is also consumed. Recommendation:** source-only
interval decomposition, not another use of existing markers.
Source disposition does not invent a blanket no-addon/cache/argv proof gate; concrete
out-of-scope redirection or competing playback still blocks.
The disarmed SSH-loss result does not itself authorize Go.
Owned selected-file matches bracketing progress, followed by post-Stop idle, support
only an observed-start/idle result. Timeout without owned start remains unresolved
possible pending Open, even if a barrier reports idle. No cancel-and-join API or hard
kernel teardown bound is established. Filename DV labels remain unverified; keep
private selection out of public reports and do not select unrelated media.

Historical discovery/rehearsal results did not themselves admit playback, and the
later one-shot result authorizes no repeat. B/parent remain open;
D1 latch, D2 retirement and D3 drain remain NOT VERIFIED; integration remains NO-GO.
