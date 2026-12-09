# Encline observation during stock playback

On **2026-10-18 at19:23:44–19:24:06Z**, one separately authorized combined trial
reported owned selected-item progress, software Dolby/video-active brackets,
a nominal one-second CPU0 encline capture, then Stop/idle. Human decision **h6q is
consumed**. Earlier t07 and all previous perf/metadata markers remain consumed;
no result authorizes replay. Controls were released after Stop/idle was reported.

## Observed software interval

| Measurement | Result |
|---|---:|
| Sanitized samples / accepted count |48 /48|
| Alternating ENTER-VSYNC → AFTER-RDMA pairs |24|
| Published head before/after copy |3840 /3840bytes|
| Enable-to-disable interval |1.000183238s|
| Enabled/running counter times |both1.000145204s|
| ENTER → AFTER timestamp gap: min / median / max |2.800083 /2.843479 /3.083125ms|
| Median consecutive ENTER spacing |41.708916ms|
| Stored start line |52 in all samples|
| ENTER current line / AFTER current-line range |52 /203–218|

These are events and software timestamp differences—not decoded-frame counts or
hardware completion times. The candidate-source AFTER marker follows
`vsync_rdma_process` and `set_vd_pi_input_size`; the interval includes intervening
work and instrumentation, not an isolated RDMA or Dolby-processing measurement.
The [earlier raw capture](perf-encline-observation.md) was not a matched-condition
control; subtracting its gaps would not establish Dolby overhead.

A separate owned sampler kept native preparation/capture out of the guardian's
heartbeat loop. Three sequential five-field reads—immediately before perf open,
immediately before enable, and after capture/cleanup—each reported:

```text
dv_video_on=1, video_layer1_state=1, disable_video=0,
video_global_output=1, rdma_enable_mask=0x51
```

This associates the reported prefix with an interval bracketed by active software
bookkeeping. It does not prove uninterrupted activity, a particular bitstream or
frame generation, applied RDMA mode, physical picture, latch or final-reader release.
The requested RDMA mask is not the applied channel state.

**Clock domains differ:** perf TIME uses kernel `local_clock`; admission/flag
brackets use process monotonic time. Their absolute values must not be compared.
Bracketing follows the reviewed call sequence and parent trigger/deadline checks,
not clock alignment. Deferred Go/progress UTC tags record emission after the trial,
not the original action times.

## Stop and remaining effects

The guardian reported selected logical-item matches around advancing playback time
(1130ms), one complete Open, and Stop written **20.030951s after arming**. It then
reported idle without failure; guardian6598 and sampler6597 were reaped with exit0.
The sampler reported mapping unmapped, perf FD closed and no cleanup errors.
Fresh postchecks matched application, Kodi PID1013/SIGPIPE, identity, boot and
selected-module metadata. All five post scalars matched the pre-trial values:
Dolby/layer0, disable1, output1, requested RDMA mask0x51.

Screensaver/modal flags changed true→false and current window12002→10000. Ordinary
Kodi history/resume/playlist and TV/UI effects were accepted, not rolled back or
independently inspected. TV power/input, picture and audio were not measured.
No tracefs write/global-buffer consumption, explicit power command, configuration
edit, install, media copy/export, reboot or restart was issued.

Process reaping and descriptor/control observations do not prove identical hidden
state, bounded kernel teardown, permanent quiescence or cancellation of pending Open
under faults. No armed SSH-loss fault was induced. Reported Stop timing is not exact
playback duration or a guaranteed deadline.

## Evidence and verification

Private evidence: `artifacts/dovi-ko-reverse-eng-c54.19.2/oracle/combined-playback/`.
Snapshot:16records/11600bytes, SHA-256:

```text
215cd80457aa29f7f8f57a52696924982837800db4f264bdba1656de3357a0e7
```

Exact pre-action review checked198 input pins,122 reused source/provenance records,
seven modules and four frozen programs. Fresh validation passed218 public tests in
normal mode and22 private tests in each of normal/`-O`/`-OO`, including frozen delayed-preparation and
revocation tests. A reproduced late-owned-start race was fixed before admission:
revoked guardian leases cannot trigger new sampling and also revoke the sampler lease.
The offline verifier checks the exact snapshot, authority reservations, input/source
pins, reported continuity, prefix/count/clock-domain constraints and historical hashes.

Unsanitized prefix/PID/padding were not retained; its digest cannot be recomputed
from sanitized rows. Raw Kodi RPC, mount tables, full stat-worker result, sampler
wire bytes and host transport-start monotonic sample were not retained. Related
ownership/state/freshness conclusions depend on pinned collector behavior. Matching
count/prefix does not exclude pre-count recursion/oversize drops or transient BPF veto.

## Next work

The [source-only map](encline-interval-source-map.md) now identifies conditional
frame-selection, Dolby/render and RDMA stages. Existing `timeinfo` endpoints need
a debug bit and can mix loop iterations; they are not a ready-made phase profiler.
A later [metadata-only check](timing-mask-observation.md) found timing-mask bit0 clear;
it does not establish the flag during this capture. The [stage-witness design](stage-witness-design.md)
separates conditional wrapper timing from true iteration identity. **Recommendation:**
follow the [lifecycle assessment](probe-lifecycle-assessment.md): metadata found
its smaller entry-only candidate, and new conditional instrumentation approval is
recorded. Standalone integration and exact review passed; the
[entry attempt](entry-probe-attempt.md) then stopped before probes at its initial
device-state gate. Later metadata found a changed boot UUID. EAD is consumed;
refresh current-boot bindings before seeking new attempt authority. No logging flag or playback replay is authorized.
B/parent remain open; **D1–D3 NOT VERIFIED, integration NO-GO**.
