# Multi-parser lifecycle and ownership

Bead: `dovi-ko-reverse-eng-4mk`. Static analysis: 2026-10-13 UTC.
Inputs: [acquisition record](8wj-acquisition.md); prior [image/ABI analysis](lrs-image-abi.md).

## Result and evidence boundary

**Follow-up:** [rc1 framing/history contract](parser-framing-history-contract.md),
`c54.10`, details preserved EOS/header cache/reference eligibility and pointer
history despite cleared reference payloads. Reset is not fresh initialization;
normal selected STB reset sites operate on newly initialized contexts, so callback
reuse witnesses are not established rc1 seek schedules. Allocation/free obligations
remain as bounded below.

The module's multi-parser lifecycle owns **three allocations per context**:
1,904-byte context, 66,626-byte serialization scratch, and 334,042-byte
parser/decoder arena: **402,572 requested bytes**, excluding allocator overhead.
Init ignores its flag. Reset ignores its caller flag, resets selected decoder
state, and clears a module-global counter. Release frees the three allocations
and nulls the supplied context pointer; the pointer-to-pointer itself must exist.
These are instruction-derived observations, not observed execution.

Pinned callers use RCU for parser lifetime, but that does not serialize parser
mutation or the shared counter. No target was executed, loaded, mounted or
flashed. No replacement C, downloads, remote changes or hardware tests occurred.
The two CRC differences and 96-byte callback-table/HW5 overread hazard from the
prior report remain unresolved. This report is not safe-loading evidence.

Evidence is under ignored `artifacts/4mk/`, with hashes, commands, member paths
and tool versions in `derived-manifest.json`. LLVM 21.1.8 decoded the immutable
module SHA-256 `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`.
The existing REA overview/snapshot was reused for identity/layout, not presented
as new decompilation: Evidence
`ev_34a1d5059dd6ad96dc8c9d3fd8ff53d198af4c60f14d232a1930c299efe15f0a`.
It contains no saved lifecycle function dossiers.

All instruction addresses below are **ELF `.text` offsets**, not runtime VAs.
File offset is `.text offset + 0x28000`; the prior Ghidra analysis address is
`.text offset + 0x15b000`. `.rodata` file base is `0x1820`.
Evidence anchors:

- `artifacts/lrs/evidence/parser-disassembly.txt`: all four outer callbacks.
- `evidence/helpers-disassembly.txt`: parser init/reset/destroy, decoder
  memory query/init/reset and event callback, complete symbol bodies.
- `evidence/mem-query-disassembly.txt`, `error-and-jumps.txt`: wrapper query,
  CFI jump entries and error-string lookup.
- `evidence/rodata.txt`: raw section dump, including `level_limits`.
- `evidence/caller-index.txt`, `source-verification.txt`: lifecycle/locking
  search and exact archive-member comparison for pinned `amdv.c`/`amdv.h`.
- `evidence/verify-static.py`, `static-checks.txt`: focused byte and arithmetic
  assertions; these do not execute module instructions.

## Init: allocations, field map and failure paths

`metadata_parser_init` is at `0x288f8`, size `0x174`. The slot `0x40`
CFI entry at `0x1d4` branches directly to it. Incoming `w0` is overwritten
with `0x770` at `0x2890c`, without reading the caller's flag.

Let `C` be the returned context, `P = *(C+0x760)`, and `D = P+0x70`.
Field names below describe uses, not recovered original C types.

| Context offset | Width/extent | Observed ownership/use |
| --- | --- | --- |
| `0x000`, `0x008`, `0x010` | three pointers | Borrowed source, composer destination, metadata destination; set by process at `0x28d30–0x28d38`, never freed by release |
| `0x018–0x71f` | `0x708` bytes | Inline composer work area; event callback clears it and copies it to caller output |
| `0x720` | pointer | Owned `vmalloc(0x10442)` serialization scratch |
| `0x728` | pointer | Event callback CFI entry `0x1e8`, branching to `0x28a6c` |
| `0x730` | pointer | Self pointer `C`, callback user context |
| `0x738–0x753` | seven u32 words | Decoder query/config words `[1,0,0,1,0,0,0]` |
| `0x754–0x757` | four bytes | Initially zero; semantic role not established |
| `0x758` | pointer-sized | Initially NULL; callback passes it to validators; broader meaning not recovered |
| `0x760` | pointer | Owned parser/decoder arena `P` |
| `0x768`, `0x76c` | two u32 words | Composer/metadata output counts; process clears both, callback increments them |

Allocation sequence:

1. `0x2890c–0x28938`: allocate and zero `C`, `0x770` bytes.
2. `0x2893c–0x28968`: allocate and zero `0x10442` bytes; store at `C+0x720`.
3. `0x2896c–0x28994`: establish config, query decoder bytes, add `0x70`,
   allocate arena; store at `C+0x760`, then zero it at `0x28a10`.
4. `0x28a14–0x28a30`: install callback/self pair, null `C+0x758`, call
   `dv_md_parser_init(P, C+0x728)`. Zero return yields `C`; nonzero logs and
   unwinds. Success log at `0x28a38` does not change the returned context.

`rpu_decoder_mem_query` (`0x1ebe4–0x1ec3c`) reads config word 1 as an
unsigned level index; indexes >=16 trap (`brk #0x5512`), not return an error.
For this wrapper the index is zero. `level_limits` is `.rodata+0x247e0`,
320 bytes; its first five little-endian u32 values are `[1,1,9,2,0]`.
Config word 3 is 1, selecting base `0x437fa`, not `0x828f6`:

```text
query = 0x437fa + ((0 + 2) * 1 * 1) * 0x7038 = 0x5186a
arena = query + 0x70 = 0x518da = 334042
context + scratch + arena = 0x770 + 0x10442 + 0x518da = 402572
```

The module also contains `dv_md_parser_mem_query` (`0x18b84`), which advances
its config argument by `0x10`, calls the same decoder query, then adds `0x70`.
The outer init performs this calculation directly instead of calling it.

Failure ownership (`0x28918–0x289ec`, `0x28a48–0x28a68`):

| Failure | Cleanup before NULL return |
| --- | --- |
| Context allocation | Log only; nothing owned |
| Scratch allocation | Free context; arena pointer is still zero |
| Arena allocation | Free scratch, clear its slot, free context |
| Inner parser init returns nonzero | Free scratch; destroy arena state, free arena, clear slots; free context |

No `ERR_PTR` is constructed. No inner-init failure returns a partially initialized
context. Traps, faults, invalid pointers and external kernel failures are outside
these normal return paths. Error logging uses `rpu_error_code_2_str` at
`0x2075c`: codes -22 through 0 select a table; other values select a fallback.
The outer init clamps positive codes above 12 to 12 for logging only.

## Inner arena: one allocation, interior pointers

`dv_md_parser_init` (`0x18bcc–0x18d10`) rejects NULL `P` with 2, but does
not independently validate its config pointer. It copies callback/user pointers
to `P+0x8/+0x10`, copies 28 config bytes to `P+0x1c`, and sets `P+0x38 = D`.
`P+0x18` is last-error state; `P+0x68` is zeroed state whose full semantics
remain unknown. `P+0x60` receives the optional pointer from `C+0x758` (NULL here).
A missing event callback returns 9; a negative decoder-init return is propagated
and stored. Otherwise `P[0]` becomes 1 and init returns zero.

`rpu_decoder_init` (`0x1ec64–0x1f08c`) calls only `memset`; it performs no
additional allocation. For this fixed config it builds these interior pointers:

| Decoder field | Points into same arena at |
| --- | --- |
| `D+0x10` | `D+0x316e8`, byte storage |
| `D+0x18` | `D+0x326e8`, word storage (one slot for this config) |
| `D+0x08` | `D+0x326ec`, `0x87c`-byte work area |
| `D+0x00` | `D+0x32f68`, descriptor containing further interior pointers |
| descriptor `+0x00` | `D+0x32f80`, `0x136` bytes |
| descriptor `+0x10` | `D+0x330b6`, `0x10744` bytes |
| `D+0x315d8` | `D+0x437fa` (unaligned destination), `0xe070` bytes for fixed level zero |

The final span ends exactly at `D+0x5186a = P+0x518da`, the requested end.
This arithmetic corroborates allocation size for the fixed config; it is not a
bounds proof for every later decoder operation. The initializer also constructs
reference-pointer tables inside `D+0x315d4…`; they alias this same arena, not
separate allocations. Other levels/configurations remain outside this report.
Its ordinary return is zero; invalid level/reference-table paths trap instead
of providing an ordinary negative return.

`dv_md_parser_destroy` (`0x18ba8–0x18bc8`) returns 2 for NULL; otherwise
clears `P+0x38` and `P[0]`, returns zero, and **frees nothing**. The outer owner
must free `P`. No decoder destroy/allocation helper is needed on this path.

## Reset and shared mutable state

`metadata_parser_reset` (`0x28c80–0x28ce0`, slot `0x48`, CFI `0x1e4`):

- NULL context: log, return -1.
- Non-NULL context: load `P`, replace caller flag with **1**, call inner reset.
- Inner failure: log, return -1; shared counter is not cleared.
- Inner success: clear u32 `frame_nr` at `.bss+0x337a4`, return zero.

`dv_md_parser_reset` (`0x18d14–0x18d64`) returns 2 for NULL arena, 1 for
`P[0]==0`. Otherwise it calls `rpu_decoder_reset(D, flag)` if `P+0x38` is
non-NULL, ignores that helper's ordinary result, clears `P+0x68`, and returns
zero. A NULL decoder pointer in an initialized arena therefore still yields
success. This is observed behavior, not a valid state callers should manufacture.

For this config `D+0x30==1`; decoder reset follows `0x1f0bc–0x1f120`.
It resets queue/index fields, the one word-storage entry and a state byte,
then with forced flag 1 clears the three spans `0x136`, `0x10744`, `0xe070`
listed above. It allocates/frees nothing. Other configuration branches are in
the captured complete body but do not describe this wrapper's initialized state.
Reset does **not** zero the whole arena, outer scratch, borrowed pointers,
inline composer work area or output-count fields. Process clears the output
counts separately at `0x28d28`.

The event callback (`0x28a6c`) unconditionally increments `frame_nr` using
plain load/add/store at `0x28a9c–0x28aa4`, before checking event kind.
It reads the counter for composer and metadata validation at `0x28af8` and
`0x28b3c`. All relocation references to `.bss+0x337a4` in the module's full
readelf inventory are these callback accesses and reset. Init/release do not
clear it. It is therefore shared across contexts, not a per-context frame count.
No locking/atomic instruction appears in these bodies. Scheduling constraints
and the semantic impact of cross-context counts remain unproved; no observed
race or output corruption is claimed. Validator internals were not traced here.

## Release contract

`metadata_parser_release` (`0x28c1c–0x28c7c`, slot `0x58`, CFI `0x1e0`)
first dereferences `x0` at `0x28c2c`, **before a null test**. Thus:

- `release(NULL)` is not guarded.
- For valid pointer storage with `*arg == NULL`, release returns without work.
- For a live context: free scratch and clear its slot; destroy parser state,
  free arena and clear its slot; reload `*arg`, free it if non-NULL, then null it.
- Sequential repeat on the same now-null pointer storage is a no-op. A stale
  copied context pointer is not made safe; release is not concurrent-safe or
  reference-counted. Caller must remove aliases and drain readers first.

Only owned allocation bases are freed. Borrowed input/output buffers are not
freed. No process or reset may overlap destruction of the same context.

## Pinned caller comparison

Source pin: common_drivers `8a89a9aae1cb7c7993cc20b943491af435b31801`,
`drivers/media/enhancement/amdolby_vision/{amdv.c,amdv.h}`. Extracted members
were compared byte-for-byte against the acquired archive. Source contracts
below are not a full disassembly proof of every corresponding image call site.

| Caller | Contract and remaining gap |
| --- | --- |
| `amdv.h:1129–1136` | `init(int) -> void *`, `reset(void *,int) -> int`, `release(void **) -> void`; matches register-level uses, but flags are ignored by this module |
| `amdv.c:14936–14946`, registration | Init two contexts using `FLAG_CHANGE_SEQ_HEAD`; publish via RCU **before** reset; skip reset on NULL; ignore reset return. Init failure does not itself fail registration |
| `amdv.c:2556–2583`, map | Under `dv_inst_lock`, unpublish stale parser, wait `synchronize_rcu`, release local pointer; init and reset **before** publishing replacement. Ignores reset result; may publish NULL on allocation failure |
| `amdv.c:2636–2646`, unmap | Unpublish under mutex, wait for readers, release local pointer |
| `amdv.c:2655–2678`, force unmap | Snapshot/unpublish all, one RCU wait, release snapshots under mutex |
| `amdv.c:6023–6044`, `6239–6258`, process | RCU read section spans lookup and callback; NULL-after-lookup path contributes zero output. RCU is not a mutual-exclusion lock |
| `amdv.c:15228–15251`, unregister | Under mutex, snapshot/unpublish, RCU wait, release; callback tables cleared afterward |
| `amdv.c:18247–18266`, driver removal | Raw RCU snapshots, unpublish, wait, release through available table; no `dv_inst_lock` in this local block. Global removal exclusion not established |

Registration's publish-before-reset differs from map's reset-before-publish;
whether readers can run during initial registration is unproved. Resetting a
new/unpublished context still clears the global counter used by existing ones.
RCU lifetime protection alone does not prove concurrent calls on one context,
callback-table unloading, or multiple contexts are safe. The TV/HW5 init/release
call sites also appear in the index; they are not the selected S922X-J STB path.
A commented reset at `amdv.c:10209` is not an active call.

A separate source error-path risk exists at `amdv.c:14956–14963`: for TM2/T7,
`tv_dovi_setting` allocation can fail after both parser inits, then clear
`p_funcs_stb` and return without releasing those contexts in that branch.
This is not the selected S922X-J hardware branch and was not exercised. Do not
extend this lifecycle result into a general registration/unload correctness claim.

## Verification and next bounded work

Focused checks cover fixed-config table bytes, allocation arithmetic, interior
span end, pinned source-member equality and original input hashes. Project
checks cover shell/Nix/TOML and five existing synthetic CRC-reader tests; none
validate Dolby Vision behavior. No reusable analysis code or new dependency was
needed. Evidence review and final check results are recorded in the Bead and
`artifacts/4mk/evidence/`.

Next Bead: `dovi-ko-reverse-eng-w0i`, **bounded DOVI metadata-process contract**:

1. Trace ordinary `DV_TYPE_DOVI` framing/length arithmetic from pinned caller
   through `metadata_parser_process` to the direct `dv_md_parser_process` entry.
2. Map source length preconditions, EOS use, callback output capacities,
   partial-output/error behavior and borrowed-buffer lifetimes. Do not assume
   API length outputs are input capacities. Defer ATSC/VUI and control-path work.
3. Define vectors for null context, minimum/short/truncated input, trailing-zero
   trimming, EOS variants and output-limit edges. Label static expectations
   separately from measured results; initially test only independent readers or
   arithmetic models, never execute the vendor module implicitly.
4. Specify an independent oracle and separately approved execution environment
   before replacement C or runtime equivalence testing. Hardware identity,
   module ABI, concurrency, video/FEL correctness and licensing remain gates.
