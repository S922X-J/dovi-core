# Host accepted-result-path presence

One standing-campaign trial on 2026-10-25 observed
`update_stb_core_setting_flag+0` entry in each of 24 usable ENTER-VSYNC → AFTER-RDMA
windows during owned selected playback and active software-flag brackets.
This supports **bounded host accepted-result-path presence**, not unique vendor
callback success, changed settings, duration or physical completion. Native and
postcheck seals are consumed; the experiment stopped and controls were released.

## Why this witness

The retained candidate source calls this helper after accepting a nonnegative
control result. Exact packaged inspection corroborates two local sign gates and
helper calls: the control wrapper and a legacy parser. The wrapper can first retry
with SDR. The helper performs a flag OR; zero or already-set flags need not change
state, and entry precedes even that OR.

Thus this observation adds a narrower accepted-result-path witness beyond
[wrapper entry](dv-control-path-presence-observation.md), but does not identify the
caller, original input format, particular frame, callback return value, settings
publication or downstream hardware work. Packaged mapping and available-function
metadata are not resident-code attestation or whole-image caller closure.

## Observed subset

The nominal one-second CPU0 capture used two measurement FDs: `encline` anchors
and exact `DV-ACCEPT-ENTRY`. Its sanitized prefix contains 72 samples: 48 anchors
and 24 helper entries. Each usable window contained one entry; none were rejected
and no accepted entries lay outside. Published heads and copied extent were all
4992 bytes. Counts matched the prefix; enabled/running times matched per event.
These checks do not exclude pre-count omissions or prove continuous activity.

The fixed `accepted_result_presence` mode permits validated zero or multiple
entries while retaining usable-anchor, count, time, loss, head and resource checks.
Zero/outside-only is **inconclusive**, not absence or positive evidence. Any first
validated result ends this experiment. This particular one-entry-per-window result
is not a universal invocation-count guarantee. No prior-trial medians are
subtracted and no function/vendor duration is inferred.

## Lifecycle and postcheck

Native transport ran at 13:22:32–42Z, exited 0 after 10.705893 seconds and retained
17 records/24362 bytes. Guardian reported selected-item progress, one Stop and
idle; arm-to-Stop-write was 5.101374 seconds. The final capture admission observation
preceded the earliest local Stop request by 235.068897 ms. These are software
reports and request ordering, not physical stop timing or cancellation proof.

Guardian, sampler and owner reported normal reaping, no owner kill, two FDs
closed, mapping unmapped and no cleanup errors. The separately sealed read-only
postcheck at 13:23:09–12Z exited 0, retaining 27 records/11600 bytes. It returned
`MATCHING_POST_READINESS`: identity, boot, PID, file metadata, stable modules,
controls, hooks, global enable intent and library payload matched. Idle flags
matched; UI changed. Library comparison excludes only observation UTC and permits
the documented idle disable-video values.

These observations do not establish exact rollback, permanent idle, kernel text
restoration, callback drain or reclamation. **Kernel cleanup and D1–D3 remain
NOT VERIFIED.** Existing disclosure and recovery-risk boundaries still apply;
no automatic retry or new device action follows from this result.

## Evidence and verification

Private evidence is under
`artifacts/dovi-ko-reverse-eng-c54.19.2/oracle/dv-host-acceptance-` directories:
`state`, `integration`, `run-001`, `post`, `admission` and `result`. Packaged/source
rationale is retained separately in `dv-host-success-assessment`. No new source
or binary acquisition was needed. Selected media remains private.

The offline outer verifier checks 27/17/27 records (47560 bytes),
417/547/547 admission pins, 232 reused source/provenance records and 279 historical
hashes. Tests cover malformed evidence, target/label drift, nonce/Stop joins,
transport limits/timestamps and zero/multiple/outside-only semantics. It refuses
optimized Python because assertions are evidence checks, not execution gates.
Native snapshot SHA-256:
`b3f3a690ae527f86af09ba1e159819990fc951af2770af39c7c8030e00ff0892`.
Post snapshot SHA-256:
`3945862634cdd32295711dc32520e2e9ca5882a01b8ae8f872b582906ca80bff`.

Original RAW bytes, listings, vmstat, mount bytes and Kodi wire data are not
retained. Sanitized exports cannot reconstruct the original prefix hash; equality
and lifecycle remain collector reports. Parent PID binding and timing freshness
cannot be independently reconstructed from an unretained transport-start monotonic
sample. Finite samples do not establish normal/fault-case completeness.

Next: assess source-level flag consumers and publication conditions offline,
distinguishing accepted results from changed settings and hardware application.
Choose any further witness only after that evidence review; do not replay this
stopped experiment. [Campaign authority](research-authority-boundaries.md) does not
waive uncertainty or unresolved physical gates.
