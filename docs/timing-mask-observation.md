# Stock timing-mask observation

At **2026-10-18T21:08:04Z**, one reviewed metadata-only pass read:

```text
/sys/class/video/performance_debug
performance_debug: 0
```

Bit0 was clear. In the [candidate source map](encline-interval-source-map.md), that
bit gates intermediate timestamp writes used by `video:timeinfo`. Reading the mask
did not enable those writes, collect timing events or start playback. Zero is not
evidence of zero processing time.

## What this establishes—and does not

The six-record snapshot completed with matching identity, boot and selected-module
metadata brackets. It was 2086 bytes, SHA-256
`eebca9cc017d10d87d3a93006c8fb0427bc508d398b34116fbc9c5bea9049661`.
The source interpretation uses three previously acquired, provenance-pinned
`common_drivers` texts; it is not linked-live-code attestation.

This later scalar cannot establish the flag during the earlier
[combined capture](combined-playback-encline-observation.md), select the Dolby
callback family, identify loop iterations or attribute its 2.843479ms median to
Dolby versus RDMA. D1–D3 remain **NOT VERIFIED**; integration remains NO-GO.

## Authentication and evidence

The first pass added an explicit `IdentitiesOnly=yes` restriction and received
SSH authentication refusal, before any collector records. Local-only diagnostics
found five agent identities and one present configured identity file; they did not
identify which key previously succeeded. The user then explicitly selected the
previously working SSH-agent route. A fresh independently reviewed pass retained
pinned host verification and succeeded. No private keys were read/exported by the
collector or preparation. Both pass markers are consumed; neither may be replayed.

Private evidence: `artifacts/dovi-ko-reverse-eng-c54.19.2/oracle/timing-mask/`
(failed attempt) and `oracle/timing-mask-agent/` (successful followup). The collector
is `tools/device_identity.py --timing-mask`, requiring its own exact preflight.
221 public tests and the shell/Nix/locked-sync/TOML plus runner/optimization checks
passed before collection. Offline verification binds the six records,34 input pins,
scalar bytes/hash and62 preserved failed-attempt artifacts; tamper and optimized
verification refusals passed.

## Next work

The [stage-witness design](stage-witness-design.md) selects a smaller conditional
question: software RDMA-wrapper elapsed time, not reconstructed frame-loop identity.
The [lifecycle review](probe-lifecycle-assessment.md) found global hook/cleanup
limits and recommends a smaller entry-only marker split. Later metadata found a
candidate and conditional approval was recorded. Owner now passed offline
review/tests; standalone integration and exact review subsequently passed.
The [approved attempt](entry-probe-attempt.md) stopped before probes; later metadata
confirmed a current boot mismatch. EAD is consumed. Refresh bindings before seeking
new attempt authority; no probe activation has occurred.
Do not enable bit0 merely to obtain more timestamps: the
candidate code also logs per-vsync information, and resetting the mask cannot undo
log writes or overwritten log contents. No flag writes, playback or perf activation
occurred here. Review effects and ask before more aggressive/non-reversible tests;
do not reuse consumed t07/h6q grants.
