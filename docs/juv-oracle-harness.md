# Independent header oracle and isolated harness contract

Bead: `dovi-ko-reverse-eng-juv`. Specification: 2026-10-14 UTC.
**Status: specification only; independent oracle unavailable; execution blocked.**

## Decision and evidence boundary

The human selected: finish this contract now, mark the independent corpus
unavailable, and block execution until separately sourced and approved. No
oracle, harness implementation or runtime result is delivered by this document.
Recovery used only the `ijp` and `juv` Beads and their referenced artifacts,
not an earlier transcript or additional Bead history.

The [roadmap](../.pi/plans/ijp-platform-neutral-dv-fel-roadmap.md) remains the
goal, not a promise of portable playback. This contract covers ordinary
`DV_TYPE_DOVI=0`, fixed multi-parser configuration and bounded header/reference
observations. It excludes payload reconstruction, serializer internals,
ATSC/VUI, control paths, replacement C and video/FEL correctness.

Evidence baseline: [acquisition](8wj-acquisition.md), [image/ABI](lrs-image-abi.md),
[lifecycle](4mk-parser-lifecycle.md), [process](w0i-process-contract.md),
[header bounds](r8x-header-bounds.md), [header/reference checks](3sm-header-references.md).
Their observations remain static. No new disassembly or target execution is
claimed. The candidate is AArch64 little-endian ELF64 `ET_REL`, module SHA-256
`f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`.
Original binary download URL/time and authenticated patch history remain unknown.

## Three evidence classes, never interchangeable

| Class | Admissible claim | Available here |
| --- | --- | --- |
| Independent format evidence | Named syntax/semantic rule, field value or validity decision supported without deriving its expectation from this module | None in the recovered evidence |
| Module-derived prediction | Bounded expected behavior from these bytes/disassembly or transcribed arithmetic | Existing `r8x`/`3sm` synthetic prefixes, tables and static assertions |
| Vendor differential observation | What this exact module did in a recorded environment/state/call sequence | None; execution not authorized |

Agreement between the last two is implementation corroboration, not independent
format validation. A format oracle need not predict this module's error codes,
private bitmap, pointer swaps or serialization. Compare each assertion only in
its own domain. Do not label the module's internal profile selector as a standard
Dolby Vision profile without an independent mapping.

### Independent-source options and admission

These are source classes, not discovered or verified corpus providers:

1. **Lawfully available format specification plus authored vectors.** Pin edition,
   exact clause/bit range, applicable profile/version, author and derivation.
   A second derivation must check field values, stop/padding and completeness
   without using module-derived expected results. A header prefix establishes
   only its declared header claims, not CRC/payload or complete-RPU validity.
2. **Independent implementation with distributable tests.** Pin source revision,
   license, vector origin and generator/test version; inspect provenance for
   copying from this module or a shared expectation source. Cross-check its
   relevant behavior against independently justified rules. Disagreement is an
   unresolved comparison, not permission to choose the preferred output.
3. **Rights-cleared reference/conformance corpus.** Obtain explicit access/use
   terms, issuer/version and expected-field records with their derivation.
   A media sample, forum success report, decoder output or DV display indicator
   without independent expected header values is not a header-format oracle.

No candidate in these classes has been inspected under this Bead. Public access
is not proof of redistribution rights. No downloads or broader source search
are authorized here. Selection/acquisition is separate work requiring human
scope; rejected or unavailable sources stay recorded as gaps.

Each admitted vector must record: source URL or local-author identity, retrieval
UTC (or explicitly unknown), original container/member path, byte size and
SHA-256, rights basis and allowed uses, source revision/edition, extraction or
generation commands and tool versions, and all parent hashes. Preserve original
bytes separately from each hashed derivative. Unknown essential provenance or
rights blocks independent admission; do not erase uncertainty by hashing it.

Expected results carry their own source, independence rationale, evidence class
and covered bit/field range. Bind original record, wrapper-framed bytes and
post-trim payload separately, with exact transform and lengths. Record EOS,
format, state sequence and every expected return/length/output assertion;
use **unknown/not asserted**, never zero or pass, for unavailable expectations.
Keep third-party bytes under ignored `artifacts/`; do not commit or relicense them.

## Proposed execution boundary: fail closed until approved

A future implementation may propose an offline instruction-emulated AArch64
address space inside a disposable, unprivileged worker in an isolated VM. This
is a required containment design, **not an available or verified environment**.
No host, VM image, emulator/version, harness revision or invocation is selected.
Those missing identities alone prevent an execution request today.

The worker must have no network, device passthrough, host credentials, shared
clipboard or writable host mounts. Supply only named read-only input copies;
collect bounded logs through a named output channel. The host retains originals.
No kernel module loading, firmware execution, image mounting, registration,
physical-device access or live-kernel fuzzing is part of this boundary.

Before execution, a separate reviewed harness must establish:

- ELF section placement, relocation resolution and permissions; `.text` offsets
  are not runtime addresses (file offset adds `0x28000`). Record load map and
  relocated-image hash. Never invoke `init_module`/`cleanup_module`, registration
  or control paths. Permit only the selected parser callback roots and an
  explicitly enumerated reachable call/import set.
- AArch64 LP64 calling convention, 32-bit `int`, register/stack arguments,
  alignment, returns, CFI jump entries/checks and stack-canary behavior. Resolve
  CFI semantically or stop; no silent no-op checks, patched traps or broad import
  stubs. The 15/17 CRC match does not resolve these requirements. `module_layout`
  and kernel CFI compatibility remain separate kernel-integration gates.
- Bounded emulated allocation, memory-copy, memory-set and logging semantics,
  overflow-safe address/count checks and import traces. Intercept imports before
  any host memory access. Allocation failure must return the specified failure,
  not fall through. Unexpected CPU helpers, imports or instruction ranges stop
  the run; do not invent chip identity. Inventory the actual reachable set before
  approving any suite. No guest pointer may become a host pointer.
- Synthetic-only validation of isolation, ABI marshalling, relocation handling,
  read/write traps, allocation ownership, resource caps and result recording
  before admitting vendor instructions. Validation must test failures, not only
  happy paths. Any enforced rejection is a **harness stop**, not vendor behavior.

Select wrapper ABI as the default observation surface:

| Entry | Exact contract to marshal |
| --- | --- |
| `multi_mp_init`, slot `0x40` | `init(int flag) -> void *`; use flag 1; NULL ends this sequence |
| `multi_mp_reset`, slot `0x48` | `reset(void *ctx, int flag) -> int`; use flag 1; expected ordinary success 0 |
| `multi_mp_process`, slot `0x50` | `ctx, src, signed int N, comp, int *comp_len, md, int *md_len, bool eos, int format`; x0/x1/w2/x3/x4/x5/x6/w7 and ninth stack argument; format 0 |
| `multi_mp_release`, slot `0x58` | `release(void **ctx) -> void`; valid pointer storage, live context or NULL value; never `release(NULL)` |

The callback object is only 96 bytes. Never read HW5 slots at `0x60/0x68` or
present it as the pinned header's 112-byte object. Direct header/process-buffer
entry testing is a **different suite** requiring separately verified signatures
and state construction; wrapper results cannot silently stand in for it.

## Exact state and call-order contract

One worker, one context, no concurrent calls; each independent sequence starts
with a fresh relocated module data/BSS image, not just a new context. This resets
shared `frame_nr` as well as per-context state. Record all initialized data and
allocation snapshots; never zero private fields to manufacture a desired result.
Let `C` be context, `P=*(C+0x760)`, `D=P+0x70`, `T=*(D+0)`, `H=*(T+0)`.

| Sequence | Required order and distinction |
| --- | --- |
| Fresh | Fresh worker/module → `init(1)` → process vector → observe → `release(&ctx)`; no implicit reset |
| Caller-like | Fresh worker/module → `init(1)` → `reset(ctx,1)` → process → observe → release |
| Reuse | Fresh → init → process A → observe → process B → observe → release; preserve all state and slot suffixes |
| Reset history | Fresh → init → process A → observe → reset → observe → process B → observe → release; reset is not fresh |
| EOS history | Fresh → init → process with EOS true → observe → same declared input with EOS false → observe → reset → observe → EOS false call → observe → release; use only individually admitted inputs |

Each call record fixes exact bytes, N, EOS and sequence ordinal. For static
header cases below use EOS false on every process call. The pinned ordinary
caller uses true; that is a separate sequence, not a substituted default.
Failure may be followed by reset/reuse only when the approved sequence explicitly
allows that ordinary error; a trap, limit or memory fault ends the worker.

Capture before/after every call, including failures: full owned allocations;
queue indices/lengths, EOS `D+0x28`, bitstream state `D+0x40`, cached group
`D+0x64..0x74`, cache-valid `D+0x78`, bitmap `D+0x7c`, H, descriptor pointers,
A/W reference pointers, last error `P+0x18`, internal output counts and shared
counter. Preserve raw bytes plus pointer-normalized allocation/offset views.
Fixed allocations request `0x770`, `0x10442` and `0x518da` bytes (402,572 total).
Track allocation/free identities and aliases; release must null the supplied
context variable, free owned bases only, and leave borrowed buffers intact.

Reset clears header/DM/payload blocks and queue state, but **retains** EOS,
cache/bitmap, A/W pointers and uncopied byte-storage suffixes. It does not clear
all outer scratch/counts; process clears counts separately. Init/release alone
do not reset shared `frame_nr` within an existing module instance.

### Existing static sequence, not an independent vector

`artifacts/3sm/evidence/static-vectors.json` supplies synthetic post-trim bytes:

- Seed: `08 00 00 0e 24 00 00 00 00 00 00 00 00 00 00 00 00 20 00 01 00 00 0d`
  (23 bytes). Static header count 182; process-buffer returns -4 for count10>9,
  with bitmap1 and no reference swap.
- Reuse B: `08 00 00 95 00 01` (6 bytes). After seed then fixed reset, static
  header count 31; process-buffer -2 selects NULL A[1], wrapper -1, caller
  length stores skipped. W stays `Q+0x7038`, Q=`D+0x437fa`.
- Fresh B takes missing-bitmap fallback instead; no complete process outcome is
  asserted. With level0 rather than level1 after seed/reset, reference1 gives
  level -4 before selection. Any altered bytes need their own hash/derivation.

For a proposed **synthetic wrapper** case, prefix either payload with exactly
`00 00 00 01 19`; N becomes 28 or 11. Both payloads end nonzero, so neither trim
removes bytes. This specifies wrapper framing only, not a conforming AV1/HEVC
record or complete RPU. Hash both forms before future admission. Replay the
seed/reset/B sequence without clearing the 4,096-byte slot between calls;
record retained suffix even when it lies beyond the predicted reads. Header bit
counts and process-buffer codes require internal instrumentation; they are not
wrapper return values. Baseline raw vector hashes are recorded in local checks.

## Logical bounds, physical memory and observations

Every buffer record has separate base, logical length, accessible byte extent,
initial byte pattern, read/write permissions and guard locations. Distinguish
logical overread, physical out-of-bounds access and ordinary returned error.
Canaries detect writes, **not reads**; byte-granular emulator access tracking is
required because page guards cannot bound unaligned interior arena objects.

For the first proposed wrapper suite:

- Admit only N=5 (nonzero last framing byte, empty queue case) or positive
  post-trim payload with `7<=N<=1023`, `L=N-5`, nonzero last byte. Accessible
  source extent is `max(N,7)` for the error logger; bytes outside logical N are
  explicitly recorded backing, not added input. No negative, overflowing,
  short/all-zero or unbounded direct lengths. This admission avoids known trim
  hazards; it does **not** establish safe payload semantics.
- Copied slot is 4,096 bytes at `*(D+0x10)`. Initialization needs `max(4,L)`
  accessible bytes for positive L. Refill can read through `S+L+4` inclusive:
  five bytes past logical payload, still within the fixed slot for L<=1018.
  Record every logical overread and tail recycle; never disguise it as padding
  belonging to the format. Direct L=0 initializer calls are excluded (the
  wrapper empty-queue case does not call it). Never erase suffix history.
- Borrowed composer buffer is 8,196 bytes, metadata buffer 1,024 bytes, disjoint
  from input, lengths, context and each other. Fill both with `0xa5` before each
  call; use two writable four-byte length cells initially `0x5a5a5a5a`. These
  are sentinels, **not capacities**. Place 16-byte `0xcc` read-only canaries
  before/after each allocation and length cell; trap any write there and any
  access beyond the declared backing. Trace source writes as violations.
- Capture full destination bytes, write ranges, canaries and raw length cells
  even on error. Composer's conditional bound is 8,192; last four caller bytes
  must remain untouched. Metadata's conditional bound is 1,024; pinned driver
  accepts only lengths strictly below buffer sizes, so 1,024 is caller-rejected
  despite fitting the module copy. Serializer signed-length assumptions remain
  unproved; trap unsafe copies before execution, do not assume bounds hold.

For every call record all reached layers separately: wrapper return/flag word,
direct process status, process-buffer count/error, header count/error, event
order/kind, queue consumption and caller acceptance **if modeled**. Unreached
layers are not zero. Callback is void; partial composer output can survive
metadata failure. Nonzero direct status maps to wrapper -1 and skipped caller
length stores; previous writes/state may survive. Nonnegative wrapper return
is not proof of complete output or valid format. Output bytes without an
independent expected value remain observations, not correctness passes.

Permitted logical overreads must be enumerated per approved vector with exact
address ranges; anything else stops. Known memory-fault, negative-copy,
array-trap, fabricated profile/index and malformed-width cases remain static.
A later fault-oriented suite needs its own approval; it cannot enter through
an expanding fuzz corpus or an automatic retry.

## Approval, stop conditions and completion gates

A future execution approval must name: Bead, exact host/VM identity, worker and
emulator versions/hashes, harness commit, module/relocated-image hashes, complete
import and instruction allowlists, corpus/expected-result hashes, sequence IDs,
observation surface, exact command, output path and data-access boundary. Bind
numeric maximum calls, instructions, time, memory and output bytes before asking;
no unlimited or unspecified limits. Independent-vector admission, harness
synthetic checks and scoped review must already pass. This contract deliberately
does not guess those missing values or grant future approval.

Stop the entire run on hash/provenance drift, unresolved ABI/CFI/imports, unexpected
instruction path, physical or unapproved logical access, canary/ownership
violation, trap, host/guest fault, timeout, resource cap, unexpected event/order
or unexplained oracle disagreement. Preserve last pre-call snapshot and bounded
trace; no patch-and-retry, fallback to hardware or automatic limit increases.
Expected ordinary errors proceed only as declared in the selected sequence.

Recovery means terminate the disposable worker/VM, preserve authorized evidence
and leave originals intact. No device rollback, host reset or destructive cleanup
is authorized. Report `blocked`, `harness-stop`, `observed`, `matched prediction`,
or `independently validated` per assertion; never collapse these into one pass.
Hardware, kernel integration, downloads and replacement implementation remain
separate approvals. No push or remote change is included.

This specification closes when consistency checks, scoped review and project
checks pass and the authorized documentation commit is recorded. It does **not**
close the oracle/execution gates. Next human selection: independent-source
research or supplied lawful corpus, then separately scoped harness implementation
and synthetic validation. No new research or execution starts automatically.
