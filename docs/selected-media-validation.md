# Selected media: metadata validation and later trial

Two separately reviewed passes on 2026-10-17 checked the user's exact private
selection. Full path stays in ignored evidence, not public reports.

| Observation | Result |
|---|---|
|05:14:14Z location snapshot|Home expansion resolved; existing NFS4.2 soft mount, timeo50/retrans2. Stopped before network lookup.|
|05:36:55Z file snapshot|Regular file, **10,665,258,820 bytes**; selected mount fields matched.|
|Cleanup/continuity|Owned worker reaped; mount-table bytes matched brackets; identity, boot and selected module metadata matched.|

Those two metadata passes read no content, codec header or media payload. Filename
labels still do **not** verify Dolby Vision. No playback, wake, settings change,
copy, install or explicit mount operation occurred during those passes. Combined ro/rw options do not establish effective
mount writability. Software metadata does not establish TV power or picture.

## Scope and safeguards

`tools/device_media.py` plugs into identity-gated `--media-location` and
`--media-stat`. Both require exact private frozen bundles, preflight and single-use
runners; bare helper invocation is refused. No recursive browsing.

Location inspection stops at unknown/network filesystems and symlinks. Review
caught two defects before action: no-follow traversal rejected `/proc/self`, and
Unicode whitespace could misparse mount boundaries. Numeric own-PID paths and
literal LF/ASCII-space parsing fixed both, with regressions.

File inspection uses one child:15s parent deadline, owned-child kill and2s reap
window, independent20s child alarm. Unreaped/failed worker is a stop condition,
not file absence. Intended deadlines do not bound uninterruptible kernel waits.

NFS4 referrals can trigger automounts, so ordinary descendant directory walking
was not admitted. `O_PATH` handles pin the already observed mount root; ARM64 LP64
`openat2` resolves the exact relative target with NO_XDEV, NO_MAGICLINKS,
NO_SYMLINKS and BENEATH. Unsupported calls, referrals, nested mounts and links fail
closed. Only `fstat` reads resulting path-handle metadata; no readable media FD.
Source review supports these flags, not linked-runtime or race-free namespace
attestation. Ordinary NFS metadata traffic, caches and audit effects remain.

## Concrete playback boundary gap

Reviewed Kodi candidate source at4665ec22a4095ede758672c5d199802ce7efe916 shows:

- `Player.Open` posts work; acknowledgment is not completed playback.
- `PlayListPlayer.cpp` requests screensaver wake and replaces the selected playlist
  for file playback. Stop also requests screensaver wake.
- Existing CEC configuration may react to playback/wake and change TV power/input.
  Previously read XML is not effective-live-policy proof.
- `SaveFileStateJob.cpp` can persist last-played, resume/bookmark and stream-detail
  changes. A short interval is not a guarantee of no database changes; even the
  non-playcount branch calls `UpdateLastPlayed`.

These are ordinary stock-player effects, not demonstrated exact rollback.
Human decision `t07`, approved on2026-10-17 at19:49Z, accepts them for **one conditional
trial targeting<=20seconds, without tracing**. Fresh state, exclusive control,
queued-open/stop/watchdog review, offline tests and independent exact preflight were
required before that trial. No install, explicit power command, configuration/database edit, restart,
reboot or second playback attempt. Stalled player/kernel may exceed intended deadline;
failure means unresolved state, not automatic repair. **Approval was consumed by the
[2026-10-18 stock trial](kodi-playback-observation.md).**

[Further metadata](kodi-control-discovery.md#playback-readiness-follow-ups) found idle
native-video candidates, an existing Skin Shortcuts OK alert and ignored SIGPIPE.
Source review does not require dismissing that alert for direct file playback; leave
unrelated menu repair alone. These snapshots do not establish current readiness.

Normal disarmed rehearsal checked own-client mask, EOF and reaping. A separate
[actual SSH-loss test](kodi-control-discovery.md#actual-disarmed-ssh-loss-rehearsal)
recorded guardian cleanup after parent death; its owned tmpfs receipt was removed.
No Open/Stop or media access. Later [environment comparisons](kodi-path-environment.md)
match stock initial path spellings. Candidate-config metadata then found zero
substitution sections in two default files and no cleanup-name matches in temp;
these remain candidate, not cached-path, observations. The later one-shot trial
passed exact review/fresh gates and reported selected logical-item matches around
progress, Dolby/video flags0→1→0, Stop and idle. See the linked trial report for
retained UI/disable-state changes and limits. A separately approved
[combined observation](combined-playback-encline-observation.md) freshly matched the
same private file metadata, captured48 events between active software-flag brackets,
and reported Stop/idle. h6q and t07 are consumed; neither trial is repeatable.
**Recommendation:** source-only interval decomposition, not another media operation.
Selected-item matches bracketing progress followed by post-Stop idle support only
a narrow observed-start/idle result. Idle without owned start
remains **unresolved possible pending Open**, not cancellation or restoration.
Do not replay consumed metadata markers or silently perform database rollback.

## Evidence and limits

Private `artifacts/dovi-ko-reverse-eng-c54.19.2/oracle/media-location/` and
`media-stat/` retain exact inputs, preflights/reviews, executed bundles, pins,
consumed markers and six-record snapshots each. `media-stat/verify_evidence.py`
checks both passes, four new/two reused source hashes, source/bundle/input bindings
and693 unchanged historical artifact hashes. `playback-preflight/` holds candidate
control/persistence source review. No media-content hash exists or is implied.

Fresh pre-action suite:136 offline tests PASS; mocked native/worker/runner gates
PASS. Hardware behavior, actual media format and complete recovery remain unverified.
B/parent remain open; D1 latch, D2 retirement and D3 drain remain NOT VERIFIED;
integration remains NO-GO.
