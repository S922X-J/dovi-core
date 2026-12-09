# Entry-only attempts: admission and diagnostic limits

The EAD attempt below stopped before probes. [WWL attempt 1](#wwl-follow-up-2026-10-21)
passed that gate but lost its failure details. A separately approved
[diagnostic retry](#diagnostic-retry-2026-10-21) retained a count-phase failure.
The [final slot](#final-diagnostic-slot-2026-10-21) reported an entry counter of zero, with reported FD/mapping closure and child reaping but no
usable samples or kernel-cleanup proof. All three WWL slots are consumed.

## EAD outcome

Standalone owner, independent watchdog and one-use runner were implemented,
fault-tested and independently reviewed. The approved attempt ran once on
2026-10-20 and stopped before watchdog launch or perf/probe creation.
**EAD is consumed; no replay or sealed-baseline edit is permitted.** No measurement
was collected. This was a concrete device-state gate, not unfinished integration.

| Pass | UTC | Retained result |
| --- | --- | --- |
| Approved entry invocation |14:21:21 | Host exit1,0.564s,637bytes/three records: start, matching identity, ValueError |
| Separate read-only diagnosis |14:35:26 | Host exit0,0.447s,1808bytes/five records; current brackets match |

The first transcript matches the immutable observer path before `device_gate`
and `run_case`. Identity matches the reference. That pass did not export its boot
UUID or selected modules, so its exact failed comparison—or module-parse failure—
cannot be reconstructed. It must not be relabeled as a kernel probe rejection.

## Confirmed current blocker

The later read-only pass found:

- Reference boot: `89e6e7fe-ecd8-4945-8805-dc6a27999b06`.
- Current boot: `c0943b1c-7dc7-473d-8827-a238cd44e965`.
- Same root/device/kernel/CoreELEC identity and stable selected-module metadata.
- Matching identity/boot/module brackets within the diagnostic pass.

The changed UUID is consistent with a reboot or changed boot context. Its exact
cause/time was not investigated. The later observation establishes a current
baseline mismatch; it does not retroactively identify the first failure's exact
field. Dolby module refcount changed from22687742 to22716414; refcounts are
excluded from identity comparison and remain unexplained, not retirement proof.

The diagnostic retained the helper's original four-name selection:
`dovi_gen_5_15_2026`, `amvdec_h265`, `amdolby_vision`, `configs`. Only the first two
were observed. Restricting to previously present rows could hide a cause of the
original comparison failure. No unrelated module names or addresses were exported.

## Verification and limits

Pre-action exact review `132caf83` passed124 input pins,52 source/provenance records,
191 historical artifacts and three reproducible frozen programs. Fresh validation
passed251 public tests and29 integration tests normally and under both optimization
modes, plus24 owner/watchdog tests under both modes. The local process tests forbid
native boundaries and cover normal/failure paths, controller EOF/death, silent
open lease writer and stalled upstream reporting. They are not live kernel cleanup
or actual SSH/cgroup-survival proof.

Read-only diagnostic review `c1b28d52` passed after the four-name scope wording was
corrected; nine mocked tests passed normally and under both optimization modes.
This separate metadata pass used standing read-only authority, not EAD reuse.
Neither pass started/stopped playback, changed trace controls, acquired binaries,
installed anything or edited target configuration. Controls were released after
the failed attempt. No additional live action occurred in that checkpoint.

Evidence is under B's ignored `oracle/entry-capture/` and `oracle/entry-state-refresh/`:

- Entry transcript SHA-256:
  `e1f392333a5158e1a1f09fd4e05c225b72822b950378109606ab7e36ee3d18a9`.
- Diagnostic transcript SHA-256:
  `99b3d158a9786e33d6ceaa51d736e0c79b3a02853f4ce68f2d77f64a961e4179`.

The offline verifier checks both acquisitions/seals, consumed markers, source and
historical hashes, transcript structure and comparisons. Raw proc bytes and the
failed invocation's boot/module values are unavailable. Fresh timing was checked
by the runner; a transport-start monotonic sample was not independently retained.

## WWL follow-up: 2026-10-21

The user renewed permission for multiple safe attempts. Decision `wwl` records a
maximum of three, stopping after a usable capture and refusing retries after
uncertain activation/cleanup. Only attempt 1 ran in this checkpoint; the later
retry required an explicit exception below. EAD/t07/h6q remain consumed.

| Pass | UTC | Result |
| --- | --- | --- |
| Read-only baseline refresh |15:36:29–31 | 16 records/7363 bytes; current boot, identity, stable modules, trace controls, PMUs, target listing and library metadata checked |
| WWL attempt 1 |16:00:46–49 | Host exit1,3.536s; five records/1099 bytes; initial device gate passed, then watchdog failure |
| Read-only hook/control check |16:20:06 | Host exit0,0.440s; 11 records/5982 bytes; unchanged reviewed controls and flags |

The new baseline was derived from observed boot `c0943b1c-7dc7-473d-8827-a238cd44e965`,
not a blind UUID edit. Exact review passed59 input pins,52 source records and164
historical artifacts. Fresh tests passed251 public cases and33 integration cases
normally and under both optimization modes. The user then confirmed exclusive timing.

**No effective measurement was retained.** The observer reported watchdog exit1
and a2087-byte failed envelope's hash, then discarded the envelope before parsing it.
The SSH command and watchdog exited; child PID, Go state, reap result, cleanup
errors and capture failure cause were not retained. The bytes/hash do not establish
that the envelope was valid. Probe activation and child/kernel cleanup are unknown.
The exclusive-control hold ended with an explicit warning, not a restoration claim.

The later global `kprobes/list` check reported two entries, zero exact
`vsync_rdma_process` entries and zero unparsed rows across equal92-byte reads.
Addresses and unrelated names were neither exported nor retained. This observes
no named target entry then; it does not identify either entry's owner, reconstruct
prior activation, prove continuous absence, child reaping, instruction restoration
or completed reclamation. List removal can precede grace periods. Fourteen controls
and five software flags matched the baseline; flags remained0/0/2/1/81. These are
not physical completion or full rollback witnesses.

Offline work in `oracle/entry-report-fix/` changes future failure diagnostics:
validate and retain bounded supervisor failure fields, omit raw child text, and
encode the owner's recorded capture phase in its exit status without post-failure
I/O. The decoded phase is not proof that acquisition succeeded; reported process
reaping is not kernel teardown. Unknown/malformed reports remain unresolved.
This correction was offline-only at that checkpoint and cannot recover the
discarded envelope. The later retry used the revised diagnostic path below.

Evidence is under B's ignored `oracle/entry-baseline-refresh/`, `entry-wwl-1/`,
`entry-hook-status/` and `entry-batch/`. Transcript SHA-256 values respectively:

- `feaf2c486bef013d430a271af09db317aeef18ef3a6204790344b4b7a624f477`
- `2112cf152f2b251cd71346464a482cd3063010f33430cbaab4a6189418c2f36b`
- `6b954dd0e185224f700a54c05041386d656f0caaaa28fdc0fc815e5a059e2ed6`

## Diagnostic retry: 2026-10-21

After the uncertainty warning, the user explicitly requested a retry. Decision
`oyu` accepted that prior evidence gap for **one** diagnostic retry, WWL slot2,
not automatic use of the remaining slot. Fresh metadata at17:39:48–50Z matched
boot/identity/modules/controls/library and reported two hooks, zero named targets.
The observer repeated that hook gate before creating its watchdog.

Frozen review `cac4d52f` passed58 input pins,52 source bindings and148 historical
artifacts. Tests passed251 public cases and45 private cases normally and under
both optimization modes. The user then confirmed a fresh exclusive-control hold.

At17:58:14–17Z the retry exited1 after3.553s, producing six records/1753 bytes.
The repaired observer retained this **supervisor-reported** result:

- child3231 reached Ready/Go, exited73 and was reaped; no kill, stdout EOF, no
  supervisor cleanup errors;
- recorded capture phase `counts`; errno unavailable, not proof no OS error;
- no usable samples, per-event count values or native cleanup results retained.

Exit73 encodes the last recorded phase, not its precise failed condition or a
hardware witness. In the frozen Python path, this phase follows open/enable/window
and disable calls. It includes counter reads/decoding, positive count and soft-budget
checks, enabled/running equality and the post-window anchor BPF check. A short
read, invalid times, zero/exhausted count, scheduling gap or another read/check error
remain distinguishable possibilities—not diagnosed causes. Do not assume CPU
migration, absent RDMA calls or a need to start playback.

The failure encoder performs no extra post-failure I/O. The observer retained only
bounded fields and hashes, not the2089-byte supervisor envelope or1506-byte child
prefix. Original PID checks, hashes of unretained bytes and timing freshness are
collector-reported, not independently reconstructable. This retry does not explain
the first attempt retrospectively.

A separately reviewed read-only postcheck at18:03:52Z passed:11 records/5982 bytes,
two listed hooks, zero named target/unknown entries, equal92-byte listings,
unchanged14 controls and flags0/0/2/1/81, matching identity/boot/stable modules.
The control hold was explicitly released with the unresolved-cleanup warning.
Process reaping and current target absence still do not prove text restoration or
completed kernel reclamation. Prior opaque child state remains unknown.

Evidence: B's ignored `oracle/entry-retry-state/`, `entry-wwl-2/`,
`entry-wwl-2-post/` and `entry-retry-result/`. Both WWL2 and oyu reservations are
consumed; no attempt3 was made in that checkpoint. Old evidence and reservations
remain unchanged.

## Final diagnostic slot: 2026-10-21

Decision `92m` explicitly accepted the prior evidence gaps for one final diagnostic
attempt, WWL slot3. It did not certify cleanup or authorize a fourth attempt.
The native actor and watchdog stayed unchanged. A shared pure exit-status codec
now distinguishes counter predicates or selected errnos and carries a separate
actor-reported FD/mapping-completion bit, without adding post-failure I/O.

Independent review caught a collision: bootstrap can exit2 after Go but before
executing the owner. A real local regression reproduced it; revised count codes8–57
reserve bootstrap2 and leave its capture phase unknown. Fresh validation passed
251 public tests and56 private cases normally and under both optimization modes.

A first **local host invocation** failed on a wrongly named approval field before
reservations or SSH. The wrong timing-file schema was also found offline. No native
budget was consumed. Original files/seal were preserved; a separate candidate kept
identical executable bytes, corrected configuration, and added actual-seal dry-run
checks with transport/marker writes forbidden. Four checks passed normally and
under both optimization modes; review `f4fb5db9` passed the corrected configuration.
Controls were released after the host refusal and freshly confirmed before execution.

| Pass | UTC | Result |
| --- | --- | --- |
| Fresh read-only baseline/hook state |19:19:06–08 | 17 records/7580 bytes; matching current brackets, zero named target hooks |
| Final WWL3/92m attempt |20:21:27–30 | Host exit1,3.558s; six records/1829 bytes; retained count diagnosis |
| Separate read-only postcheck |20:21:51 | Host exit0,0.431s; 11 records/5982 bytes; matched controls/flags and zero named target hooks |

Owner3445 exited15, decoded as `entry_zero_count` with
`reported_fd_mapping_cleanup=true`. Supervisor reported Ready/Go, child reaped,
no kill, stdout EOF and no supervisor cleanup errors. The resource bit requires
actor-reported two open attempts/two opened FDs/two successful closes, mapping
unmapped and no recorded cleanup errors. **Neither that bit nor reaping proves
kernel callback drain, text restoration or completed reclamation.**

Under the pinned encoder, entry zero is selected only after a decoded entry count
of zero and a passed anchor count/scheduling guard. Exact numeric counters and
times were not exported. Entry running/enabled equality is not implied: zero count
precedes that guard. No ring snapshot, valid marker pairs, loss validation or
usable timing capture followed. This identifies an accepted-count result—not
absence of function calls, a specific CPU/dispatch cause or a hardware failure.
It does not retroactively diagnose WWL1 or WWL2.

The postcheck separately matched identity/boot/stable modules,14 controls and five
flags0/0/2/1/81. Two equal92-byte hook listings had two entries, zero named targets
and zero unknown rows. `metadata_pass` alone would not establish those hook/flag
comparisons. Controls were explicitly released. Kernel cleanup stays unverified.

Evidence: B's ignored `oracle/entry-count-diagnostic/`, `entry-final-state/`,
`entry-wwl-3/` (local refusal), `entry-wwl-3-ready/` (actual native attempt),
`entry-wwl-3-post/` and `entry-final-result/`. Native transcript SHA-256:
`299359c0b62e448811aa5b8e826c5e2b10c8d4a0516de9f931a6987b7a326ba3`.
Postcheck: `61fe35d7743fb1d959e04a2b897a6cd8e328eca1041eac68a2fc88a7428d1725`.

The2089-byte supervisor envelope and1506-byte owner prefix remain hash-only;
original PID checks and unretained report bytes cannot be reconstructed. Timing
freshness is runner-reported, not independently reconstructed from a retained
transport-start monotonic sample. No playback/configuration changes or binary
acquisition/deployment occurred; kernel text/hook effects remain qualified above.

## Read-only global flag and compiler hypothesis

A separately reviewed metadata pass at2026-10-21T20:48:43Z read
`/sys/kernel/debug/kprobes/enabled` twice: both returned `1\n`. Identity/boot/modules,
14 controls and five idle flags0/0/2/1/81 matched. Host exit0,11 records/5937 bytes;
SHA-256 `7859142d3a4a6a58d3f67c972ed1eb0b13fb3318e8c4e99ca9d292ea8f8c5069`.
This observes **current global intent**, not its earlier value, individual probe
arming, text restoration or the zero-count cause. No flag was written or probe
opened. Evidence: ignored `oracle/global-probe-enable/`; marker consumed.
The debugfs proxy can lazily allocate internal state; this is not a claim of
callback-free reading or identical hidden-state restoration.

A concrete source-level alternative is **inlining**. Pinned `video_func.c` defines
`vsync_rdma_process` at808 and calls it at4417 in the same translation unit before
AFTER-RDMA at4421. The inspected definition and plain header declaration have no
`noinline` annotation. A synthetic AArch64 `-O2 -fpatchable-function-entry=2`
compilation retained the named, patchable wrapper but called `vsync_rdma_config`
directly from its caller. Adding `noinline` restored the call to the wrapper.
Thus symbol visibility does not establish that this source call hits its entry.

This is a **counterexample, not an installed-kernel diagnosis**: synthetic Apple
Clang21, reduced types/layout and flags differ from the retained candidate's
Android Clang17 build. Intra-file inlining needs no LTO. WWL3 retained no decoded
anchors; its positive anchor counter does not itself establish AFTER-RDMA records.
Other unobserved call-path and pre-count loss/arming mechanisms remain possible.
Evidence: ignored `oracle/entry-inline-assessment/` with source pins, compiler
version, commands, assembly and checks. No target machine code was executed.

## Approved packaged-kernel check

Decision `1et` subsequently approved bounded offline inspection of the existing
rc1 archive's exact KERNEL member. No download, installation, device access,
mounting or target execution occurred. Evidence: ignored
`oracle/kernel-entry-binding/`.

The checked archive yielded a24379392-byte Android boot-image member
(SHA-256 `e22e42506a92fcae1a185f1a26bcb58b3f3b33812f7630777c0e6387b358c7ec`).
Only its LZOP kernel component was decoded; ramdisk contents were not inspected.
The39024648-byte decoded image has ARM64 Image header magic and SHA-256
`a1778a27eeb2cef21cd4540bc0927bc40d40a17588d7fbb6700213ed852d46e3`.
Existing local tools recovered selected symbols and decoded instructions; no
kernel image was loaded or run. The image was not relocated or patched.

**The packaged display-processing sequence bypasses the named wrapper entry:**

- `post_vsync_process` directly calls `vsync_rdma_config`.
- The following conditional store sequence matches the wrapper's work: ten
  instruction words match except a PC-relative ADRP, which resolves to the same
  store base in both copies.
- Subsequent selected calls reach `set_vd_pi_input_size` and `vpp_trace_encline`;
  the latter's x0 address resolves to the exact `AFTER-RDMA` string.
- No direct B/BL to `vsync_rdma_process` occurs in the examined caller range.
  This excludes neither indirect calls nor callers elsewhere.

The visible wrapper remains present. Both its out-of-line copy and the examined
caller directly invoke the separate `vsync_rdma_config`. Instruction encodings
were checked against the original decoded bytes; range limits come from the next
distinct recovered symbol, not independently recovered function sizes.

This confirms an inline copy/bypass in the **packaged build**, making symbol
visibility an inadequate basis for the original target selection. It does not
prove the live zero-count cause: resident bytes were not matched, WWL3 retained
no decoded anchors, and prior arming/dispatch/loss uncertainties remain.

## Next work

All WWL slots and the `92m` exception remain consumed. Separate approval08g
subsequently authorized the exact `vsync_rdma_config+0` boundary with evidence-based
stops rather than a cumulative quota. After fresh bindings, tests, exact review
and timing, its [initial run yielded60 contained marker windows](rdma-boundary-observation.md).
This does not retrospectively establish the previous zero-count cause.

First useful capture stopped08g. Separate `kzc` subsequently observed
[24 config-entry windows during owned selected playback](active-rdma-boundary-observation.md),
with sampled active flags and capture-before-local-Stop validation. That experiment
also stopped on useful capture; controls were released. No replay or automatic
continuation is allowed. Separate `0ib` later observed
[24 dispatcher-entry windows](dv-process-entry-observation.md), with most interval
time after entry; it also stopped on useful capture. A subsequent
[settings-update entry experiment](dv-setting-entry-observation.md) observed24
windows with most time before that successor. Next inspect dispatcher alternatives
offline; do not subtract unmatched trial medians. Consumed seals remain
unusable; no flag writes, reboot or expanded recovery are implied.

B/parent remain open. D1–D3 and kernel-hook cleanup remain **NOT VERIFIED**.
