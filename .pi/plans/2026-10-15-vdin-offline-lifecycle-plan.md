# VDIN offline lifecycle design and verification plan

**Issues:** `dovi-ko-reverse-eng-9r4` → `dovi-ko-reverse-eng-mzm` → `dovi-ko-reverse-eng-5kj`
**Design:** `docs/ap9-vdin-ownership.md` (evidence and unresolved obligations)
**Date:** 2026-10-15
**Branch:** `main`; local commits only, no branch manipulation or push
**Status:** Approved by `dovi-ko-reverse-eng-6vu` for exactly these three phases.

## Goal and approach

Use existing source evidence to specify a safe lifetime contract, try to falsify
its software invariants with a small offline model, and decide the next useful
evidence gate. This does not implement a VDIN driver or qualify capture.

Keep three distinct layers: observed vendor source, proposed contract, and
synthetic model. A model-supplied idle acknowledgment is an assumption, never a
hardware observation. No gear is available. Capture/enablement remains no-go
unless separate future work resolves hardware, ownership and pixel-boundary gates.

## Recovery packet

Start with `bd show dovi-ko-reverse-eng-ap9`, `docs/ap9-vdin-ownership.md`, and
`artifacts/dovi-ko-reverse-eng-ap9/oracle/provenance.json` SHA-256
`3527387bddea7d8db75addcdb30cd07feca6409ad672be70021b5786fe664242`.
Follow its manifest/ledger and referenced fsn/09s artifacts as necessary. Verify
source identity before using it; historical tracked-document hashes can differ
from current documents, so bind historical evidence to its recorded revision.
No prior transcript or unrelated Bead recovery is needed. Later phases recover
predecessor Bead outcomes and exact referenced artifacts, not session history.

Kernel pin: `0241805fd0dc6ef5d0ab17d5dcd58e1eb75a0d13`.
The 31-file acquisition approval `p1h` is consumed, not renewable authority.

## Autonomous envelope — approved by `6vu`

Approval `dovi-ko-reverse-eng-6vu` authorizes all three phases, offline local unittest execution,
read-only peer investigation/review, bounded corrections within these files,
and one task-owned atomic local commit plus normal Beads closeout per phase.
Phase 1 also owns committing this plan. Work serially in current checkout;
read-only peer analysis may run concurrently. No runtime tool or dependency.

Never download more source/binaries, use SSH/devices/playback/capture/ioctls,
write registers/sysfs, patch kernel/config/DT, build/install/deploy, alter secrets,
push/merge/delete branches, purchase gear, or bypass security. No vendor source
redistribution. Trusted module remains an assumption on supported valid inputs.

Before each implementation phase: `bd prime`, `bd ready`, then
`agnt work direct-start <id> --claim`. Use relevant design, test-first, review
and verification skills. On success, commit only task-owned files, record exact
outcome/evidence/next work, run direct-closeout and hand off to the next approved
Bead. New/unrelated ready work is not authorized by this plan. Final closeout may
probe handoff availability but must not start work outside this batch.

Missing source/hardware facts are normally documented proof obligations, not a
reason to halt all offline design. Stop and preserve a blocker if contradiction
prevents a coherent contract, unrelated changes appear, tests cannot be run
without installation, or the proposed solution requires expanding authority.
Do not keep redesigning indefinitely: initial implementation plus one focused
review-fix cycle per phase; unresolved substantive findings then become blockers.

## Phase 1 — ownership contract (`9r4`)

**Create:** `docs/vdin-lifecycle-contract.md`.
**Own:** this plan's initial commit and phase evidence under ignored
`artifacts/dovi-ko-reverse-eng-9r4/oracle/`.

1. Inventory service owner, queue owner, configuration epoch, capture allocation,
   imported DMABUF references, UVM frame association, pool frame, in-flight IRQ/
   RDMA/work callback and external consumer. Record acquisition, transfer,
   release and evidence for each; explicitly label unknown edges.
2. Specify smallest lifecycle states/events and invariants, with stable IDs.
   Single owner; failed operations do not transfer ownership; exactly-once
   frame return; stale epoch cannot re-enter current queue; release requires
   producer stopped, callbacks quiesced, proven idle and consumers retired.
3. Map start failure, failed QBUF, starvation, STREAMOFF, owner/non-owner close,
   completion racing stop, held consumers, format change, suspend/remove and
   timeout. Quarantine/restart refusal on uncertain ownership or idle.
4. Separate proposed synchronization requirements from existing source behavior.
   Do not name an unverified register or timeout as an idle proof provider.
5. Source-grounded review; resolve findings or retain precise blocker.

**Acceptance:** every scenario has preconditions, transition, references affected,
release predicate and evidence/unknowns. No inferred pre-DM/pixel-safety claim.
Contract may remain conditional on external proof, but must be internally testable.

## Phase 2 — executable contract checks (`mzm`, depends on `9r4`)

**Create:** `tests/test_vdin_lifecycle.py`.
**Modify if needed:** contract only for model scope/traceability or discovered
ambiguity. No `tools/` module, CLI, fixture binaries or production integration.
**Private evidence:** `artifacts/dovi-ko-reverse-eng-mzm/oracle/`.

1. Use current stdlib `unittest` convention. Keep smallest state model inside test
   file; split only if concrete duplication demands it. Write tests first.
2. Map named tests to contract invariant IDs. Individually falsify each release
   precondition. Test failure unwind, stale epoch, double return, late callback,
   held consumer, timeout/quarantine and restart refusal.
3. Add successful clean stop and valid startup unwind so always refusing release
   cannot pass. Confirm forbidden events leave ownership unchanged.
4. Explore a finite, explicitly documented set of relevant event orders; use
   deterministic permutations only where order matters, not a general scheduler.
   Assert accepted and rejected cases exist. No claim of exhaustive real-kernel
   interleavings or race reproduction.
5. Negative controls omit one barrier/violate one invariant and must be detected;
   restore intended behavior. Do not merely assert hard-coded expected booleans.
6. Review abstraction fidelity against contract and sources, not just green tests.

**Acceptance:** each software invariant has a positive/negative witness where
applicable; finite bounds and omissions stated; fake idle event clearly marked
as external oracle assumption. Test model is not vendor implementation.

## Phase 3 — adversarial decision (`5kj`, depends on `mzm`)

**Create:** `docs/vdin-lifecycle-readiness.md`.
**Modify:** `README.md`, `docs/firmware-sources.md`,
`.pi/plans/ijp-platform-neutral-dv-fel-roadmap.md`; narrowly correct contract/tests
only when review demonstrates a defect. Keep fsn/ap9 historical reports intact.
**Private evidence:** `artifacts/dovi-ko-reverse-eng-5kj/oracle/`.

1. Independently review source-to-contract-to-test traceability. Try to produce
   unsafe release, reference imbalance, stale completion or vacuous passing tests.
2. Distinguish what model proves, source actually implements and hardware evidence
   still lacks. No green-test promotion to capture or kernel implementation.
3. Rank remaining blockers by decision value. Recommend at most one next work
   package: a bounded source gap-fill, authoritative hardware semantics request,
   or pause VDIN work if further software analysis has diminishing value.
4. Only if useful, derive exact path/blob/size/URL manifest from saved tree for
   later approval. No retrieval. If required evidence is not in tree, say so.
5. Update current pointers, verify, commit/closeout, and stop this batch. Do not
   create an open-ended chain of new implementation work.

**Acceptance:** adversarial findings resolved or explicitly block readiness;
clear no-go/conditional decision, one actionable next gate, exact unknowns and
separate approval needs. Rights/precision/frame-pairing limits preserved.

## Verification

Baseline and final checks per phase, using existing local environment only:

```sh
bash -n .envrc
python3 -c 'import tomllib; tomllib.load(open("pyproject.toml", "rb"))'
python3 -m unittest discover -s tests -v
git diff --check
git diff --cached --check
```

Phase 2 focused test:

```sh
python3 -m unittest discover -s tests -p 'test_vdin_lifecycle.py' -v
```

Also verify changed Markdown local links, source citation bounds and retained
artifact hashes with bounded local checks; save commands/results privately.
Inspect staged diff plus unstaged/untracked boundary before every commit. Refresh
checks after any candidate change. Existing CRC tests are regression checks, not
lifecycle proof. Nix/uv build/install matrix is excluded from this offline batch;
report release readiness as NOT VERIFIED, not an implicit pass.

No change to `pyproject.toml`, `uv.lock`, flake/environment setup, exports or callers
is expected. `CONTRIBUTING.md` changes only if actual workflow changes; this plan
uses existing test discovery. Vendor binaries and source remain ignored artifacts.

## Dependencies and finish

All phases serialized: phase 2 depends on phase 1; phase 3 on phase 2. Contract
and test corrections in phase 3 cannot race phase 2 writes. No new branches.

Expected result: a reviewable proposed lifetime contract, falsifiable test-only
model and decision memo—not a capture tool or reconstructed Dolby pipeline.
Stop after `5kj`, or sooner at an explicit blocker. Store exact outcomes and
next-gate references in Beads so fresh sessions can continue without transcripts.
