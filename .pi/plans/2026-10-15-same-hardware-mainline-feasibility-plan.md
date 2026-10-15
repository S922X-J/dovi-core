# Same-hardware mainline integration feasibility plan

**Issue:** `dovi-ko-reverse-eng-jd2` — Establish pinned-target S922X-J mainline integration feasibility
**Design:** [responsibility map](../../docs/mainline-adaptation-map.md)
**Date:** 2026-10-15
**Branch:** `main` (planning only; execution branch/worktree not selected)

**Goal:** Establish whether one exact mainline target can support the required
S922X-J Dolby playback path, and bound the smallest credible port before coding it.

**Architecture:** Preserve same-chip decoder and Dolby video hardware initially.
Separate module metadata/control contracts from platform-owned decoding, firmware,
buffer, display and HDMI services. Compare each required edge to pinned target
source; do not replace a missing contract with matching symbol names. The
supported matching vendor stack is the accepted correctness premise, not new
measurement of the acquired 5.15 module or installed 4.9 bytes.

**Acceptance criteria:**
- Exact target, reference contract, operating point and execution scope selected.
- Every responsibility-map row has source-backed provider/adaptation evidence or
  an explicit blocker; acquired 5.15 and installed 4.9 remain separate.
- Module ABI, firmware/access, precision, frame identity, buffer lifetime and
  hardware/display ownership constraints remain explicit.
- Independent review supports GO FOR PORT PLANNING or a specific NO-GO.
- Current pointers, retained evidence and offline regression checks agree.

**Verification commands:**
```sh
test -f .pi/plans/2026-10-15-same-hardware-mainline-feasibility-plan.md
bd dep cycles
bd dep tree dovi-ko-reverse-eng-jd2.7
bd ready
bash -n .envrc
python -c 'import tomllib; tomllib.load(open("pyproject.toml", "rb"))'
python -m unittest discover -s tests -v
git diff --check
git diff --cached --check
```

Use an already available compatible Python; no install follows from these commands.
Also check each changed document's local links, cited source ranges and retained
hashes. Synthetic tests validate existing tools/model only, not the proposed port.
Nix/uv build-install checks and hardware tests need separately scoped authority.

## Authority and stop conditions

This request authorizes creating the plan and backlog, **not executing the plan**.
No implementation issue is started by its creation or by `bd ready` visibility.
Task 1 blocks every investigative task until the human selects the target and
approves bounded source-only execution. Record final choices/approval durably;
never answer for the human. If approval is rejected, keep downstream work blocked
or explicitly cancel it; closing a gate as rejected must not silently unlock it.

No downloads, vendor execution, module loading, device actions, builds/install,
kernel patches, deployment or push are included. Existing sources may be inspected
only within approved execution scope. Any missing evidence requiring acquisition
gets an exact file/revision/URL/member/size-bounded manifest and separate approval
before retrieval. No recursive source crawl or new binaries by default.

Reference pictures and VDIN remain deferred. The existing VDIN no-go does not
block source-only feasibility, but neither tables nor load success establish FEL
picture equivalence. Stop on unidentified target, provenance drift, incompatible
baseline mixing, unavailable essential evidence or unlawful/protected access.

## Dependency graph

All short suffixes below share prefix `dovi-ko-reverse-eng-`.
The epic records closed `9px` as its evidence prerequisite. Parent-child edges
organize work; explicit blocking edges below enforce execution order.

```text
jd2.1  target + reference + operating point + scope decision
  |
jd2.2  pinned source inventory / approved intake / gap manifest
  |-------------------|-------------------|
jd2.3               jd2.4               jd2.5
module ABI          decode/firmware     hardware/display/HDMI
                    buffers/pairing
  |-------------------|-------------------|
                      jd2.6  synthesis / minimal route / verdict
                        |
                      jd2.7  independent review / current pointers
                        |
                 STOP: separate port-planning/implementation scope
```

Only `.3`, `.4` and `.5` are parallel candidates. They have separate report files
and do not edit shared pointers. Beads status is authoritative; this document is
not a second live checklist. A completed investigation may conclude NO-GO.

## Task 1 — Select target and approve scope

**Bead:** `dovi-ko-reverse-eng-jd2.1` (decision). **Depends on:** none open.
**Create:** `docs/mainline-target-baseline.md`.

1. Recover the responsibility map and its referenced identity/ABI reports.
2. Propose options for exact mainline commit, config and board DT; selected
   module/driver contract; stream/profile, resolution/rate and output mode.
3. Recommend a bounded option based on available evidence, without inventing
   current mainline capability. The legacy installed 4.9 module is unacquired;
   acquired 5.15 multi-parser evidence is not its substitute.
4. Obtain human selection and source-only scope approval; record exact identifiers,
   premise, decision provenance, exclusions and stop conditions.

**Acceptance:** immutable baseline identifiers, reference contract and operating
point are recorded; unresolved choices keep the gate open. Use a durable
question/approval when the final choice blocks later sessions. No acquisition
approval is implied. **Check:** `test -f docs/mainline-target-baseline.md` plus
human decision provenance and exact source/ref checks, not file existence alone.

## Task 2 — Inventory sources and bounded gaps

**Bead:** `dovi-ko-reverse-eng-jd2.2`. **Depends on:** `.1`.
**Create:** `docs/mainline-source-inventory.md`.

Index retained target/reference files with revision, provenance, hash and exact
symbols needed by each track. Include config/DT and relevant compiler interfaces.
Request approval before retrieving missing text; prepare exact bounded manifests
first. Save raw evidence under ignored `artifacts/<bead>/oracle/`. The initial map
contains no selected mainline source baseline; do not assume one is present.

**Acceptance:** each track has exact available inputs or explicit unavailable
rows; retrieval authority and actual acquisitions are distinguished. A verified
partial inventory is a valid deliverable, but cannot justify capability claims.
**Check:** `test -f docs/mainline-source-inventory.md`; rehash every used file and
verify retained revision/member provenance. Future tracks may return gap reports
when essential input is unavailable rather than expanding acquisition silently.

## Task 3 — Module ABI and metadata lifecycle

**Bead:** `dovi-ko-reverse-eng-jd2.3`. **Depends on:** `.2`.
**Create:** `docs/mainline-module-contract.md`.

Trace the selected contract through imports, loader ABI, callbacks and settings.
Cover table extent, legacy/multi signatures, ninth process argument,
pointer-to-pointer release, nested layouts, compiler/CFI, allocations,
registration/unregistration, concurrency, reset/reuse and partial/error output.
Use retained `lrs`, `4mk` and `w0i` evidence through the map's links. Map every edge
to exact target provider or classify adaptation/unknown; do not implement stubs.

**Acceptance:** all direct imports plus `module_layout` and callback-mediated
obligations accounted for; no short-table/CFI or lifetime bypass; installed blob
internals not inferred from acquired blob. **Check:**
`test -f docs/mainline-module-contract.md`, source-coordinate/hash verification
and cross-check against selected baseline and complete retained import inventory.

## Task 4 — Paired decode, firmware and buffers

**Bead:** `dovi-ko-reverse-eng-jd2.4`. **Depends on:** `.2`.
**Create:** `docs/mainline-decode-buffer-contract.md`.

Trace coded BL/EL/RPU submission, demux/player boundary, auxiliary metadata, paired
decode scheduling, firmware service/variant and secure/local uncertainty. Map
surface layout, compression/canvas, crop/precision, frame identity, ownership,
return/reuse, DMA/cache/fence order and seek/drop/reset/stop. Give exact target
providers or gaps; a second decoder or DMA-BUF API does not establish this chain.

**Acceptance:** each producer/consumer edge has evidence or a bounded gap; firmware
rights/access and buffer-lifetime obligations explicit; no assumed precision-
preserving copy. **Check:** `test -f docs/mainline-decode-buffer-contract.md` plus
source, hash and baseline checks. Export frame/ownership boundary identifiers for
synthesis; do not edit the display track's report.

## Task 5 — Hardware programming, display and HDMI

**Bead:** `dovi-ko-reverse-eng-jd2.5`. **Depends on:** `.2`.
**Create:** `docs/mainline-display-contract.md`.

Trace settings into applicable G12B composer/DM register and LUT writers,
reset/enable, clocks/power/resources, IRQ/VSYNC latch ordering, display/VPP,
sink policy and selected HDMI metadata/precision/colorimetry. Start from the map's
S1/S2/S5/S6/S7 coordinates. Compare exact target providers, not generic DRM/KMS
feature names. Do not transplant unrelated chip branches or enable VDIN.

**Acceptance:** settings-to-hardware-to-output responsibilities have evidence or
explicit gaps; ownership and timing obligations connect to decode boundaries;
source names are not pixel-arithmetic or timing proof. **Check:**
`test -f docs/mainline-display-contract.md` plus source, hash and baseline checks.

## Task 6 — Join contracts and decide minimal route

**Bead:** `dovi-ko-reverse-eng-jd2.6`. **Depends on:** `.3`, `.4`, `.5`.
**Create:** `docs/mainline-integration-feasibility.md`.

Join exact baselines and shared boundary identifiers; reconcile frame/control
association, precision, lifetime and latch ordering. For every responsibility-map
row record: vendor contract, target provider/file/symbol, compatible semantics,
required adaptation, evidence, unresolved obligation and validation gate.

Choose the smallest evidenced hardware-backed route, with concrete files/seams,
or NO-GO with exact missing edges. **GO FOR PORT PLANNING** requires source support
for required providers/contracts and a bounded plan for residual validation.
Missing mandatory source/provider cannot become a pass merely because a future
test is proposed. No replacement C, module loading or kernel patch belongs here.

**Check:** `test -f docs/mainline-integration-feasibility.md`; audit complete matrix
coverage against the map and all three input reports. Name only one next resolving
gate. Document rejected larger routes without designing them speculatively.

## Task 7 — Independent review and readiness

**Bead:** `dovi-ko-reverse-eng-jd2.7`. **Depends on:** `.6`.
**Create:** `docs/mainline-feasibility-readiness.md`.
**Modify:** `README.md`, `docs/firmware-sources.md`,
`docs/mainline-adaptation-map.md`,
`.pi/plans/ijp-platform-neutral-dv-fel-roadmap.md`.

Obtain independent read-only review of source support, baseline consistency,
completeness, dependency boundaries and verdict. Parent verifies findings rather
than treating consensus as proof. Correct source-supported defects or retain a
specific NO-GO; recheck affected reports after corrections. Run fresh offline
commands above, hash/source-range/local-link checks and diff checks. Update shared
pointers only after adjudication; do not rewrite historical evidence.

**Acceptance:** no unresolved finding hidden by a positive verdict; plan completion,
port feasibility and measured playback are distinct. Store review/provenance
privately and exact handoff references in Beads. A NO-GO can close the research
epic when its blockers and next resolving gate are documented; it cannot authorize
port implementation. **Check:** `test -f docs/mainline-feasibility-readiness.md`
plus the full offline verification and reviewed evidence matrix.

## File conflicts and execution handoff

| Files | Writers | Resolution |
| --- | --- | --- |
| Three contract reports | `.3`, `.4`, `.5`, one file each | Parallel-safe; cross-track corrections serialized by `.6`/`.7` after all tracks finish |
| Baseline/source inventory | `.1`, `.2`; possible review correction | Freeze for parallel tracks; changed pin invalidates affected analysis and requires recheck |
| README/current pointers/roadmap/map | `.7` only | Avoid parallel pointer updates; preserve historical reports |
| `.beads/issues.jsonl` | Session closeout/export | Serialize export; Dolt canonical, portable export not remote sync or full history backup |

Start a task only after approval and dependencies permit it: `bd prime`, `bd ready`,
then `agnt work direct-start <id> --claim`. Read this plan, task Bead and exact
referenced artifacts; no transcript required. Use normal task-owned commit and
verified direct-closeout workflow. New nontrivial analysis tooling needs focused
synthetic tests; do not create tools where source inspection suffices.

## Later sequence — intentionally not executable backlog yet

After reviewed feasibility, request separate scope for a concrete minimal-port
implementation plan/epic. That plan must name exact repository/file changes,
compiler/ABI checks and offline tests before any build. Follow with separately
approved build/artifact verification, then a named-device deployment/rollback and
bounded playback trial. Keep reference-picture/FEL contribution, output-mode and
performance qualification explicit; neither loadability nor a DV indicator can
close those gates. VDIN remains outside this route unless separately justified.

Do not create speculative implementation/flash/capture issues now: unknown target
and interface findings determine their size and order. The ultimate another-SoC
and unrelated-chip stages remain in the existing roadmap, not this epic.

**Execution handoff:** plan saved at
`.pi/plans/2026-10-15-same-hardware-mainline-feasibility-plan.md`.
Next action is decision `dovi-ko-reverse-eng-jd2.1`, not kernel implementation.
Use `verification-before-completion` for every closeout and
`test-driven-development` only if later approved behavior-changing code is needed.
