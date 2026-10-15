# VDIN lifecycle readiness: conditional model, capture no-go

Bead: `dovi-ko-reverse-eng-5kj`. Date: 2026-10-15.
Kernel source pin: `0241805fd0dc6ef5d0ab17d5dcd58e1eb75a0d13`.

## Decision

**Go:** retain the [proposed contract](vdin-lifecycle-contract.md) and
[test-only model](../tests/test_vdin_lifecycle.py) as conditional offline design
checks. **No-go:** capture, VDIN enablement, kernel implementation or claims of
safe release. Release readiness is **NOT VERIFIED**. The approved three-phase
[offline batch](../.pi/plans/2026-10-15-vdin-offline-lifecycle-plan.md) ends here;
no next work is started or authorized by this report.

One next gate is recommended: obtain authoritative G12B/S922X-J producer-stop
and outstanding-memory-access semantics (P3). Until that evidence is available,
pause VDIN progression rather than enlarge the synthetic model or source crawl.
Even a satisfactory P3 answer would not discharge P1/P2/P4/P5 or qualify pixels.

## Three evidence layers

| Layer | Established | Not established |
| --- | --- | --- |
| Observed source | [ap9](ap9-vdin-ownership.md) and contract S1–S8 locate vb2 cleanup, separate interface gets, pool/UVM associations, service-stop and callback paths | One controller, balanced interface references, consumer retention, callback drain or idle-before-release in the vendor driver |
| Proposed contract | INV-1–8 require typed ownership, epoch/checkout identity, atomic admission, full release predicate R and terminal quarantine on uncertainty | An implemented lock/barrier, allocator ledger, quarantine mechanism or hardware proof provider |
| Executable model | Finite serialized witnesses reject unsafe transitions and accept clean stop/unexposed unwind under explicit external oracle assumptions | Kernel races, DMA/cache/fence ordering, real reference balance, device idle, supported capture or vendor correctness |

Source facts remain at the contract's exact S1–S8 coordinates. In particular,
queue ERROR/cancellation is not DMA drain; UVM handle/provider callback references
are not a retained-frame ledger; register-DMA completion is not capture-write
completion. Recipe/source correspondence does not attest loaded bytes.

## Adversarial review and correction

Independent read-only review cross-checked the retained provenance/source chain,
contract and model. Seven release-guard omissions, always-refuse release and a
double resource put were detected in the reviewer's in-memory mutations. These
checks test falsifiability, not exhaustive correctness.

One concrete coverage defect was found and corrected: the old INV-4 stale
completion witness had no live newer callback. A mutant that ignored the supplied
completion identity and finished any available callback passed all 15 old tests.
The new `test_inv4_stale_completion_preserves_live_callback` exercises a retired
checkout while a newer callback remains admitted, both within one epoch and
across epochs. It requires rejection without any ledger mutation, then accepts
the correct completion. Parent verification reproduced the surviving mutant;
after correction it fails both new subcases, while the unchanged model passes
all 16 focused tests. No lifecycle implementation or contract change was needed.

Coverage remains bounded: one controller, one active epoch, two sequential
epochs/checkouts, two outstanding submissions/frames, one callback and up to two
loans. Tests explore 24 completion/stop orders and 120 drain orders, including
480 refused intermediate releases and 120 successful final releases. Five partial
acquisition prefixes exercise unexposed unwind. External producer, whole-epoch
idle and per-frame completion acknowledgments remain assumptions. Temporary-get
rollback and concrete import/export dependencies remain abstractions, not tested
reference implementations. No unresolved review finding blocks retaining this
conditional model; external proof obligations still block implementation readiness.

## Remaining gaps ranked by decision value

| Rank | Gap | Why it matters now |
| --- | --- | --- |
| 1 | P3: authoritative whole-epoch and per-frame access-completion semantics | Without it neither release nor normal pool reuse has an admissible proof provider. More queue code cannot supply hardware authority |
| 2 | P1/P2: controller and synchronization closure | Must cover private/shared service, multi-open, IRQ/RDMA rearming, work, PM/remove and context lifetime; an epoch check cannot rescue freed callback memory |
| 3 | P4/P5: allocation/import/export and consumer closure | Separate gets/maps, UVM association, backing lifetime, multi-plane aliases and exact frame return need actual implementations and evidence |
| 4 | Independent pixel/observation gates | Pre-DM placement, precision, frame pairing, FEL contribution and lawful paired inputs remain unproved even if lifetime safety is solved; no capture gear is available |

Missing `vdin_v4l2.c`, `vdin_afbce.c`, DMA-BUF/ION/codec allocator and consumer
closure may inform later software work, but cannot by themselves establish P3.
No source gap-fill manifest is proposed: another saved-tree subset would not
change the present no-go decision. No source or binary was fetched.

## One next gate: authoritative semantics dossier

This is a proposed scope for separate approval, not acquisition or contact authority.
Request evidence tied to G12B/S922X-J revision and relevant VDIN/AFBCE paths that:

- Enumerates every producer that can reach capture allocations and how new work
  is prevented, including pending register-DMA programming and rearming.
- Defines the acknowledgment that all prior memory accesses have completed,
  its allocation/engine scope, required ordering and cache/fence implications.
- Separately defines per-frame completion sufficient for reuse, not merely an
  interrupt, software flag, completed register write or returned service call.
- States failure/timeout behavior and any limits; no guessed idle register,
  timeout, reset, clock-off or reboot is accepted as a release proof.

Bound the future package to review of one identified authoritative text dossier
with issuer, revision, exact sections and provenance. Before retrieval, name exact
URLs/files, byte bounds and rights; before external contact, separately approve
recipient and message. Current evidence identifies no qualified dossier, so no
exact download is authorized or invented. Output should map each claimed provider
to P3 and mark pass, contradiction or missing evidence. Stop if authority,
applicability or completion semantics cannot be established; preserve no-go.
No recursive sourcing, binaries, build/install, kernel/DT/config change, device
access, capture, registers, security bypass or gear purchase belongs to this gate.
Any later hardware validation needs its own device identity, action bounds,
verification and recovery approval. A documentary answer is not device validation.

## Verification and retained evidence

Fresh offline checks: 16 lifecycle tests and 21 full unittest tests; shell syntax,
TOML parse, changed-document local links, citation bounds, retained provenance
hashes and staged/unstaged diff checks. Private commands/results, independent
review and mutation evidence reside under
`artifacts/dovi-ko-reverse-eng-5kj/oracle/`, indexed by `provenance.json`.
Predecessor evidence remains bound to its recorded hashes, not retroactively
reinterpreted using the corrected test file.

Nix/uv build/install matrix and hardware validation were excluded from this batch.
No vendor source redistribution or licensing claim. Trusted-module behavior on
supported valid inputs remains an assumption. Rights, 12-bit preservation,
pre-DM placement, paired pictures and FEL contribution remain independent limits.
