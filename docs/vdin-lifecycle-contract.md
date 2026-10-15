# Proposed VDIN lifetime contract — source-only, not implemented

Bead: `dovi-ko-reverse-eng-9r4`. Date: 2026-10-15.
Scope: one VDIN instance at kernel pin
`0241805fd0dc6ef5d0ab17d5dcd58e1eb75a0d13`.

**Capture/enablement remains no-go.** This contract describes required behavior,
not behavior delivered by the vendor driver. It separates observed source (S),
proposed invariants (INV), and missing proof providers (P). A later test-only model
may supply synthetic acknowledgments; those cannot establish hardware safety.
No runtime interface, kernel patch, or implementation is introduced here.

## Evidence boundary

[ap9 ownership report](ap9-vdin-ownership.md) retains the acquisition boundary and
full source coordinates; [approved plan](../.pi/plans/2026-10-15-vdin-offline-lifecycle-plan.md)
defines the three offline phases. Private source roots are
`artifacts/dovi-ko-reverse-eng-{09s,ap9}/oracle/sources/linux-amlogic/`.
Below, `V/` = `drivers/amlogic/media/vin/tvin/vdin/`,
`C/` = `drivers/amlogic/media/common/`, `B/` = `drivers/media/v4l2-core/`.
Driver/interface/control files are from 09s; other cited files are from ap9.
Source correspondence is recipe evidence, not attestation of loaded bytes.

| ID | Observed source fact; not a safety guarantee |
| --- | --- |
| S1 | `B/videobuf2-v4l2.c:700–749,774–810,833–855` assigns/checks queue owner and releases on owner close. `B/videobuf2-core.c:1646–1706,2024–2032` cancels and releases; stop callback runs only if start was called. Forced ACTIVE→ERROR completion is not DMA drain. |
| S2 | `V/vdin_v4l2_if.c:571–613,749–787,954–1000` discards stream-operation errors, reinitializes the shared list on open, connects close to vb2, and leaves DMA stop as TODO. `104–161` checks streaming before locking, removes a buffer then completes outside the lock. Empty list returns an error, not a hardware-stop proof. |
| S3 | `V/vdin_v4l2_if.c:432–570` takes interface DMABUF references; failed vb2 QBUF can continue toward frame recycling. `B/videobuf2-core.c:267–280` and `B/videobuf2-dma-contig.c:635–671` clean up core imports, not these separate gets. |
| S4 | `C/uvm/meson_uvm_core.c:502–550` copies metadata, stores original frame pointer, and gets/puts UVM-handle kref. `V/vdin_vf.c:597–690` removes readable frames and returns them to writable list; `427–440` frees pool storage. Neither proves allocation retention by all consumers. |
| S5 | `V/vdin_drv.c:864–951,1193–1248` stops hardware/IRQs but has early-return/shared-service paths; AFBC timeout continues; CMA release precedes RDMA clear. `V/vdin_ctl.c:3253–3291` disables hardware; no established bus-idle acknowledgment. `V/vdin_canvas.c:844–900` releases backing allocation. |
| S6 | `C/rdma/rdma_mgr.c:617–640,318–345,371–408` clears trigger/count, unregisters without demonstrated callback drain, and dispatches callbacks. `V/vdin_drv.c:545–560` callback can reconfigure RDMA. `C/vfm/vframe_provider.c:172–210,334–399,499–545` counts callback use with bounded unregister wait; `vf_get` drops that use reference before returning a held frame. |
| S7 | `V/vdin_drv.c:1110–1186` starts decoding before a later IRQ-request failure can return; `3335–3367` private stop ignores service-stop return before manual-buffer cleanup. `4449–4475` remove uses non-sync work cancellation then frees pool/device. `4480–4518` suspend sets flag and disables clock, without an explicit full lifetime barrier in this body. |
| S8 | `V/vdin_v4l2_if.c:644–710` format handlers do not establish a configuration-generation ledger. `C/uvm/meson_uvm_core.c:166–195` and `C/uvm/meson_uvm_allocator.c:53–62` show exporter cleanup, not a demonstrated VDIN pool-return or cache/fence contract. |

## Ownership and reference ledger (proposed)

One controller owns service, queue and configuration for the entire instance.
Its identity is not merely an FD: owner close must not destroy a controller that
still holds quarantined resources. Other opens cannot reset shared lists, stop
service, replace configuration, or take ownership. Shared histogram/screencap
service is unsupported unless every participant is accounted for under this same
controller; the smallest contract rejects such sharing before start.

Each successful acquisition has a unique token, owner, epoch, backing allocation
identity and matching release action. Buffer index, FD and copied frame metadata
are not sufficient identities. An epoch is a never-reused configuration generation;
a frame token also carries a unique checkout serial within that epoch, since one
pool slot can circulate repeatedly. Record partial acquisitions before exposure.

| Resource/token | Acquisition and owner | Transfer / retirement requirement | Observed edge and missing proof |
| --- | --- | --- | --- |
| Service lease | Controller reserves instance before configuration | Retain through stop; clear only after release predicate R. Owner FD close transfers responsibility to retained controller, not another client | S1/S5: queue owner does not establish service owner; P1 |
| Queue allocation and queued buffer | Queue owner creates queue storage; successful QBUF transfers one submission token to controller | Completion/cancel settles each accepted submission exactly once. DQBUF transfers delivery to client, not a hardware-idle claim | S1/S2; P1/P2 |
| Configuration epoch | Controller commits format only from EMPTY | Immutable while any epoch resource exists; next configuration gets fresh epoch | S8; P1 |
| Capture backing / canvas / pool storage | Controller records allocator result and every hardware-visible address before publication | No free, reuse, remap or ownership-dropping unmap until R. Failed acquisition unwinds only tokens actually acquired | S4/S5; allocator/device reachability closure P3/P4 |
| Core DMABUF plane import | vb2 owns its own get, attachment and mapping tokens | Reverse successful acquisitions: unmap, detach, put, only when no access remains | S3 establishes core cleanup; full lifetime P4 |
| Extra interface DMABUF get | Interface owns a distinct reference for each successful get, including temporary QBUF/DQBUF/EXPBUF work | Match each with one put; failure rolls back temporary gets without recycling prior frame; core put cannot pay this debt | S3; missing balance P4 |
| UVM association / handle get | Association links frame token to allocation; each handle get is separate | Retire association only after users finish; pair handle gets/puts separately from pool-frame return and backing lifetime | S4/S8; association alone acquires no demonstrated backing hold, P4/P5 |
| Pool frame checkout | Controller issues one token per checkout from readable pool | All users of that token retire before one return to writable pool. Multi-plane aliases do not multiply returns | S3/S4; P5 |
| IRQ / RDMA / work / completion | Controller records admitted activity before it can access queue, frame or device | Completion holds token even after list removal; block new admission/rearming, join all old activity, then retire token | S2/S6/S7; P2 |
| External consumer | Transfer creates explicit loan tied to frame token and allocation | Consumer acknowledgment retires its loan; final loan retirement permits frame return, not premature backing release | S4/S6; provider callback count is not this ledger, P5 |

Different token classes must not cancel each other numerically. A zero net count
cannot hide an unmatched get and an unrelated double put. A queued buffer, UVM
handle, pool frame and allocation can have different lifetimes. Release of a
harmless temporary reference is allowed only when its independence from remaining
access is established; otherwise retain it with the allocation.

## States, events and release predicate

States: **EMPTY** (no epoch resources), **PREPARED** (owner/configuration reserved,
resources recorded, producer never exposed), **RUNNING**, **STOPPING**, and
**QUARANTINED**. No separate state per barrier is needed: STOPPING carries proof
flags and the ledger. Removed/suspended are admission bans, not release proofs.

- EMPTY → PREPARED: reserve exclusive owner, assign fresh epoch, validate format,
  record allocations/imports. Initialization failure with no retained tokens stays
  EMPTY; partial initialization enters STOPPING with its exact acquisition ledger.
- PREPARED → RUNNING: publish only validated resources; conservatively mark producer
  exposure before any action that could start hardware. Failure after possible
  exposure goes to STOPPING, never directly to EMPTY.
- PREPARED/RUNNING → STOPPING: atomically close submission and callback-rearm gates.
  Preserve owner, epoch and ledger. Request producer stop and synchronize activity.
- STOPPING → EMPTY: only through R, then retire remaining controller-owned tokens
  in dependency order, exactly once. STREAMOFF may retain a non-resource owner
  reservation, but next configuration still needs a fresh epoch.
- Any unresolved stop deadline, contradictory ownership or unaccounted access →
  QUARANTINED. Retain reachable memory, mappings, pool, callback context and controller.
  Restart, reconfigure, ownership reassignment and release are forbidden. Terminal
  within this contract: no timeout/reset/reboot escape is specified. Late returns
  may be accounted for but do not remove quarantine or authorize new submissions.

For an epoch, **R** requires all of:

1. **Admission closed:** no new submissions, consumer loans, configuration writes
   or callbacks capable of rearming work can enter.
2. **Producer stopped (P):** every possible producer has stopped issuing new work;
   a successful service return or cleared software flag alone is insufficient.
3. **Callbacks quiesced (C):** no admitted IRQ, RDMA, work, completion or provider
   callback can access resources or schedule successors; all such tokens retired.
4. **Idle proven (I):** all previously issued writes/accesses to these allocations
   have completed, with authoritative scope and ordering semantics.
5. **Consumers retired (U):** all external loans, including dequeued/UVM-held frames,
   are returned and associations cannot expose stale storage.
6. **Ledger settled (L):** accepted submissions completed/cancelled exactly once,
   frame checkout returns balanced, no unresolved access debt; every remaining
   controller-owned allocation/import/reference has its unique release action.

`R = admission_closed AND P AND C AND I AND U AND L AND not_quarantined`.
Facts must concern the same owner, epoch, allocations and stop attempt; stale
acknowledgments cannot satisfy new barriers. Any re-exposure invalidates old proof.
Memory release includes making storage reusable by DMA, not only calling free.
Normal running pool reuse is narrower: a completed frame may be returned once all
its loans retire, only with authoritative per-frame access completion (P3/P5);
this does not imply whole-epoch R. Unknown per-frame completion forbids reuse too.

For startup unwind before *any* hardware/callback/consumer publication, an audited
no-exposure ledger can establish P/C/I/U vacuously. This is a positive clean-unwind
path, not permission to infer no exposure from an error return. An isolated model
may assert this premise; the current source's post-start failure (S7) cannot.

## Stable invariants and synchronization requirements

| ID | Proposed invariant; observable model obligation |
| --- | --- |
| INV-1 | One controller owns queue/service/configuration. Non-owner mutation rejects without changing owner, epoch, ledger or gates. Owner close retains responsibility until R or quarantine. |
| INV-2 | Rejected operation does not transfer ownership. Failed QBUF leaves prior frame checkout/consumer loan intact; only newly acquired temporary references unwind. Errors remain errors to caller. |
| INV-3 | Each accepted submission settles once; each frame checkout returns once after all loans retire. Reject double return, duplicate completion and unmatched put without ledger mutation. |
| INV-4 | Frame identity includes epoch and checkout serial. Stale events never enqueue into current configuration or discharge a newer token. Known old loans may retire only against their original retained ledger; unknown tokens reject. |
| INV-5 | Stop admission gate and completion admission share a linearization boundary. Completion already admitted retains an in-flight token after list removal; stop waits for it. Late/unadmitted events cannot rearm producer or mutate released storage. |
| INV-6 | Whole-epoch release requires every conjunct of R. Each false or unknown conjunct independently denies release. Per-frame reuse additionally requires its own completed-access evidence and zero loans. |
| INV-7 | Timeout, unknown ownership/idle or contradictory proof quarantines reachable resources. No automatic restart, new epoch, release or owner reassignment from quarantine. |
| INV-8 | Clean stop and proven unexposed startup unwind can reach EMPTY with balanced tokens. Blanket refusal is not a valid implementation of this conditional contract. |

These require a proposed serialized control boundary for owner/config/start/stop,
plus atomic ledger/admission updates coordinated with callbacks. No particular
mutex, IRQ primitive or memory barrier is claimed sufficient. Do not hold a lock
while waiting for callbacks that need that lock. Stop must first prevent rearming,
then join admitted activity; a lock around the queue list alone is insufficient.
Obtain external proof with resources pinned; commit release only after rechecking
all predicates under the same serialized boundary. An epoch check does not make
dereferencing a freed callback context safe: context lifetime must outlast C.

## Scenario matrix

All release cells refer to R above, including L; none treats queue ERROR, FD close,
clock disable or notification as an idle acknowledgment. Unknown proof leads to
retention/quarantine, not best-effort freeing. Rows describe proposals, not patches.

| Scenario and precondition | Transition / references affected | Release predicate and source gap |
| --- | --- | --- |
| Start failure before exposure; EMPTY/PREPARED with partial ledger | Close admission → STOPPING; unwind only acquired queue/import/allocation tokens; never return unacquired frame | R with audited no-exposure premise may reach EMPTY (INV-2/8). S7 error alone cannot establish this premise; P1/P4 |
| Start failure after possible exposure; PREPARED activation | STOPPING; retain producer/callback tokens and all reachable backing, even if start reported error | Full R; timeout → QUARANTINED. S7 starts decode before IRQ failure; P2/P3 |
| Failed QBUF; client holds prior checkout | State unchanged; reject transaction, unwind temporary gets only; prior checkout and loans stay with client | No prior-frame return/reuse or epoch release authorized. INV-2/3; S3 violates intended failure boundary; P1/P4/P5 |
| Queue starvation; RUNNING, no accepted buffer available | Do not invent completion or reuse a held frame. Request stop → STOPPING; retain any in-flight and producer-reachable storage | Full R. Empty list in S2 proves no hardware pause; P2/P3/P5 |
| STREAMOFF by owner; PREPARED/RUNNING | STOPPING; close submissions, stop service, join callbacks, settle queued/in-flight submissions and loans | Full R; vb2 cancellation and ERROR do not suffice (S1/S2/S5). P1–P5 |
| Owner close; any active state | Same stop path; retain controller/ledger beyond FD lifetime. STOPPING continues; QUARANTINED stays retained | Full R before relinquishing resources; S1 owner cleanup is narrower. P1–P5 |
| Non-owner close or stop request | Close only that client's independent handle; reject service/queue mutation. If it has a tracked loan, close is not presumed to return it | No shared release authorized; explicit loan retirement still needed. S1 owner checks versus S2 shared-list open behavior; P1/P5 |
| Completion races stop; RUNNING/STOPPING | If admitted first, hold token through completion/cancel and then retire it; if stop wins, deny new admission. Never settle submission twice | Full R waits for C/L. Already removed list entry remains in ledger. S2/S6; P2 |
| Held consumer frame at stop | STOPPING with U=false; consumer may return exact token without creating new loans; settle final checkout once | No reuse/release until U and other R conjuncts; deadline → QUARANTINED. S4/S6; P4/P5 |
| Format change or restart with retained resources | Reject in PREPARED/RUNNING/STOPPING/QUARANTINED; first complete stop to EMPTY, then fresh epoch | R for old epoch; no reinterpretation of old planes/addresses. S8 lacks epoch proof; P1/P4 |
| Suspend while active | Ban starts; request STOPPING before clocks/power change can hide pending access; keep resources pinned | Full R required before declaring safe suspend; otherwise refuse safe-suspend claim and quarantine. S7 clock-off is not drain; P2/P3 |
| Remove while active or stopping | Permanently ban new opens/starts; STOPPING, join callbacks/consumers before deleting context/pool | Full R before free; unresolved → QUARANTINED, not successful teardown. S7 non-sync cancel insufficient; safe quarantine surviving removal needs P1/P2/P4/P5 |
| Shared service early stop / private stop | Unsupported sharing rejects before start; if discovered after exposure, quarantine whole affected instance, do not trust successful stop return | No release until proven, and no recovery transition here. S5/S7 shared early return / ignored result; P1/P3 |
| Stop timeout or unknown idle | STOPPING → QUARANTINED; keep all reachable tokens/storage/context. Late completion may settle known debt, never reopen gate | R forbidden by quarantine even if later counters reach zero. S5/S6 bounded waits are not proof; P2/P3/P5 |

In EMPTY, stop/owner close is an idempotent no-resource action; non-owner control
still cannot change the owner reservation. Repeated stop in STOPPING joins the
same attempt rather than clearing its ledger; in QUARANTINED it cannot reset state.

## Proof providers and unsupported edges

| ID | Required provider / evidence | Present status and next evidence needed |
| --- | --- | --- |
| P1 | One authoritative service/queue/configuration controller, complete entry-point and ownership audit | Proposed only. Private ioctl, shared histogram/screencap, multi-open, PM/remove and missing `V/vdin_v4l2.c` closure must be reconciled. No user-space wrapper can establish this over uncoordinated kernel entry points. |
| P2 | Kernel synchronization proof covering IRQs, RDMA dispatch/rearm, delayed work, completions and provider callbacks | S2/S6/S7 do not establish a common barrier. Need all callback registration/admission/exit paths and context lifetimes; register-DMA drain alone is not capture-write drain. |
| P3 | Authoritative G12B producer-stop and outstanding-memory-access completion semantics, for whole epoch and per-frame reuse | **Unknown.** No verified idle register, timeout, reset or power-cycle provider is named. Need hardware semantics and separately authorized validation; missing `V/vdin_afbce.c` is not itself an idle oracle. |
| P4 | Allocation/import/export ownership closure: which storage hardware and UVM actually reference; balanced gets/maps/puts; cache/fence ordering | Core cleanup established, extra interface references unresolved. DMA-BUF core, ION/codec allocator and exporter integration remain outside acquired closure. A reference count does not prove DMA completion or cache visibility. |
| P5 | Complete pool-to-consumer loan/return audit and per-frame access-completion evidence | Provider callback-use count and UVM handle kref do not prove outstanding-frame ownership. Need VFM routing/consumer callback closure and unique return association, including multi-plane aliases. |

These are explicit external obligations, not assumed implementations. No extra
source acquisition is authorized. Offline phase 2 can falsify INV-1–8 using a
small test-local ledger and explicit oracle events for P/C/I/U, positive clean
stop/unwind paths, and negative controls removing individual barriers. Such tests
cover only stated finite event orders, not actual kernel races, DMA coherency,
or a functioning quarantine mechanism in the current driver.

Even satisfying this lifetime contract would not establish pre-DM location,
12-bit preservation, frame pairing or FEL contribution. Board/DT/tap semantics,
measured pixels, lawful unprotected inputs and separate device authority remain
independent gates. Trusted-module correctness remains an assumption. No vendor
source/binary redistribution, security bypass, build, install or device action.
