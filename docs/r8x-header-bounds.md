# Bounded bitstream and RPU-header reads

Bead: `dovi-ko-reverse-eng-r8x`. Static analysis: 2026-10-13 UTC.
Inputs: [process contract](w0i-process-contract.md), [lifecycle](4mk-parser-lifecycle.md),
[image/ABI](lrs-image-abi.md), [acquisition](8wj-acquisition.md).

## Result and evidence boundary

**There is no logical input-exhaustion error in the inspected bit readers or
header reader.** Initialization reads four bytes unconditionally. Refills read
16 bits and eventually recycle a tail region rather than reject exhaustion.
A short payload can therefore consume uncopied arena bytes or recycled bits.
This is not necessarily an allocation overread on the fixed wrapper path:
its bounded, nonnegative copied payload fits well inside the 4,096-byte slot.
It is not a valid-input or output-correctness guarantee.

Header rejection is content-dependent, not a minimum-length check. Header
success returns a bit count, not proof of a complete valid RPU. The shortest
traced nonnegative exit consumes 17 bits for types other than 2; that exit
skips most header fields. A complete valid type-2 minimum remains unproved.

No target execution, downloads, module loading, mounting, flashing, replacement
C, push or remote changes. Runtime results and independent format oracle remain
absent. Existing hazards remain: outer/inner under-reads and negative post-trim
copy count, absent capacity arguments, partial outputs, metadata size 1024
accepted by module but rejected by caller, latched EOS, shared state/RCU limits,
two CRC differences and absent HW5 slot `0x60`. Nothing here authorizes loading.

Evidence under ignored `artifacts/r8x/`: `derived-manifest.json`,
`evidence/header-disassembly.txt` (complete `bitstream_init`, `rpu_header_read`),
`evidence/readers-validators-disassembly.txt` (complete three read helpers and
two validators), byte/arithmetic assertions and check/review records.
Reused: `artifacts/w0i/evidence/{process-buffer,decoder,process}-disassembly.txt`,
`artifacts/4mk/evidence/helpers-disassembly.txt`, original ELF inventory and
pinned source members. LLVM 21.1.8; module SHA-256
`f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`.
Prior REA identity is unchanged (overview Evidence
`ev_34a1d5059dd6ad96dc8c9d3fd8ff53d198af4c60f14d232a1930c299efe15f0a`);
these new findings come from LLVM/static inspection, not new REA decompilation.

All instruction addresses below are ELF `.text` offsets. **File offset adds
`0x28000`**; e.g. init load `0x28358` is file `0x50358`, header entry `0x2713c`
is file `0x4f13c`, process call `0x1fa74` is file `0x47a74`. Prior Ghidra
addresses add `0x15b000`; none is a runtime VA.

## Initialization and refill contract

Let `D` be the live fixed-config decoder, `B=D+0x40` its bitstream state,
`S` the copied payload and `L` its recorded byte count. Header storage is
`H = *(descriptor+0)`, where `descriptor = *(D+0)`.
`rpu_decoder_process_buffer:0x1fa50–0x1fa7c` forwards `S,L` to
`bitstream_init(B,S,L)` before calling `rpu_header_read(D)`. No minimum, null,
or capacity guard is inserted there.

| Bitstream field | Initialization / use |
| --- | --- |
| `B+0x00` u32 | Big-endian first four bytes, loaded at `0x28358`, reversed at `0x28364` |
| `B+0x04` s32 | Refill shift/debt, initially -16 |
| `B+0x08` pointer | Next halfword address `Q=S+4` |
| `B+0x10` pointer | Tail marker `E=S+L-1`; if last byte zero, decremented once more |
| `B+0x18` u32 | `7-ctz(last_byte)` when nonzero; 8 when zero |
| `B+0x1c` u32 | Consumed-bit counter; initialized zero by 64-bit store at `0x2836c` |

`0x28350` zero-extends `w2` for address addition, **not** sign-extends it.
`0x28374` reads `S+L-1` without a guard. Thus direct `L=0` reads before `S`,
and `L=1..3` still loads four bytes. Negative direct counts become large unsigned
address offsets; they are not valid vectors for the selected nonnegative queue.
The initializer does not return an error status checked by its caller.
The last-byte scan is a single-byte bit test, not another backwards byte loop.
On the selected successfully trimmed positive copy the last byte is nonzero.

Repeated refill sequence, e.g. header `0x272c8–0x27308`, helper
`read_u_1:0x28218–0x28254`:

1. If signed debt is positive, compare unsigned addresses `Q` and `E+4`.
2. Only if `Q > E+4`, replace `Q` with **E**, not the input start.
3. Load halfword at `Q`, advance by two, reverse byte order, shift into the
   accumulator, subtract 16 from debt.
4. Extract requested bits, shift accumulator, increase debt and bit counter.

This is **not** `Q+2 <= input_end`. Equality permits a load through `E+5`.
For a positive nonzero-tailed payload, all these source loads are bounded by
`S..S+L+4` (inclusive), assuming valid state and nonwrapping addresses. That is
up to **five bytes beyond logical end**. After the reset to E, repeated reads
can cycle through E, E+2, E+4 indefinitely across successive helper calls.
Neither the `B+0x18` tail-bit field nor consumed count guards exhaustion in the
inspected header/read-helper bodies. A physical accessible span is not evidence
that those bytes belong to the current payload.

The wrapper's ordinary pinned caller has outer `N<=1023`, so a well-behaved
positive trim gives `L<=1018`; `L+5<=1023`, inside the 4096-byte byte-storage
slot. The initializer zeroes storage at `0x1ecac–0x1ecdc`, but push copies only
L bytes and fixed reset does not clear that storage. Later calls can see prior
payload suffixes. This bounded allocation observation **excludes** the existing
negative post-trim `memcpy` hazard and unbounded direct callers; it neither
repairs nor weakens those findings.

## Header decisions, narrowing and state

`rpu_header_read` spans `0x2713c–0x2820c` (size `0x10d4`). It writes H and
persistent decoder state while reading; failure is not transactional.
Widths/offset names below describe observed uses, not an asserted full standard.

| Instruction range | Read / branch |
| --- | --- |
| `0x271d8–0x27208` | Read 6-bit type into `H+0`. Reject **0 or 1**, not all types other than 2, with -3 |
| `0x27298–0x272c4` | Read 11-bit field into `H+2`; type !=2 takes bit-count exit after 17 bits |
| `0x27310–0x27410` | Type 2: 4 bits to `H+4`, 4 to `H+5`, 1 to `H+6`; total 26 bits |
| `0x27414–0x274dc` | `H+6==0`: restore 17 cached bytes from `D+0x64..0x74` if `D+0x78!=0`; otherwise set selected defaults, not an error |
| `0x274e4–0x27574` | `H+6!=0`: 1 bit to `H+8`, 2 bits to `H+9`; nonzero `H+9` returns -3 at `0x275e0` |
| `0x27578–0x276c0`, `0x27a18–0x28204` | Variable UE fields, fixed flags and optional fields; additions then byte stores can narrow values; `H+2 & 0x700` selects extensions |
| `0x276c4–0x276dc` | Save 17-byte field group and set cache-valid word `D+0x78=1` before later parsing can fail |
| `0x27728–0x277b8` | One bit each to `H+0x18` and `H+0x19`; latter selects reference-reuse branch |
| `0x277bc–0x27800` | Non-reuse reads UE into `H+0x1b`, sets `D+0x7c` bitmap using full returned register with AArch64 masked shift, then reads two more UE fields |
| `0x27850–0x27978` | Reuse reads UE into `H+0x1a`, tests bitmap using existing `H+0x1b`; absent bit supplies fallback fields, not a negative error |
| `0x27ac0–0x27b90` | Three byte-narrowed `UE+2` counts; corresponding halfword arrays allow indices 0..15. Index 16 traps at `0x28208`, **after** another `read_u_v` call but before array store |
| `0x27cb8–0x27ce4` | Fourth array has same index-16 trap, with count from conditional UE+2 or literal 2 |
| `0x27d00–0x27d48` | Two UE+1 byte counts, optional further UE; wrapped/narrowed values are not validated here |
| `0x27d4c–0x27d50` | Normal return = consumed-bit counter minus entry counter, not logical byte extent |

Only explicit ordinary negative returns in this header body are -3 for the two
content tests above. Array traps and stack-canary failure are not -3 returns.
Subsequent validators can reject values or trap; passing this reader alone is
not validation. Header type!=2 leaves most H fields at prior/initialized values.
The fixed reset clears H but not `D+0x64..0x7c`, including cache-valid word and
bitmap (`0x1f0bc–0x1f120`); fresh init clears them (`0x1ecfc`). Reset therefore
also differs from fresh init for header state, beyond the previously noted EOS.

### Variable-width helpers

- `read_ue_v:0x2382c–0x239c8`: same tail-recycling refills. Its zero-prefix
  loop is capped at **31 iterations** (`0x238dc–0x238e4`), with at most 63
  nominal consumed bits for one UE call. Hitting that cap does not return a
  dedicated malformed-code/exhaustion error; it proceeds to suffix arithmetic.
  Header call sites commonly narrow the result to a byte without sign checks.
- `read_u_v:0x23a0c–0x23b50`: splits widths >=17 around a 16-bit step; no
  general width-range check or input-exhaustion return. Variable register
  shifts obey AArch64 modulo-32 semantics. Width 0 is not a checked failure;
  the <=16 path shifts by zero and returns accumulator rather than a forced 0.
  Header-derived width bytes are not automatically safe widths.
- `read_u_1:0x28210–0x28278`: same refill and one-bit consumption; no error
  channel. The many inlined fixed-width reads in the header have the same form.

These observations do not define a replacement decoder or complete UE grammar
for malformed values. No synthetic arithmetic result is an independent oracle.

## Fixed-config process error propagation

`rpu_decoder_process_buffer` (`0x1fa20–0x1fdf8`) does not compare consumed bits
against L or the tail marker before its inspected return paths:

1. Header negative return: save in `w20` at `0x1fa80`, test sign at `0x1fa84`,
   optionally log, return unchanged through `0x1fdd4`.
2. `validate_level` (`0x1fa94`) and `validate_spatial_filter` (`0x1faa8`)
   negatives propagate via `0x1fdd0`. Their ordinary rejection codes are -4
   and -6 respectively. Their bodies also contain traps for invalid table
   indices; content validation is not an input-length guard.
3. Fixed config work capacity is one (`0x1ed20–0x1ed28`, level-zero table).
   If `H[0x133]*H[0x134]` exceeds that capacity, return -2
   (`0x1fac4–0x1fad0`). Byte narrowing can produce zero; this comparison does
   not establish nonzero dimensions.
4. Type 2 with `H[0x19]==0` calls `rpu_payload_read`; then profile validation,
   optional MEL detection (`D+0x34==0` here) and conditional DM payload read.
   Negative helper results propagate; positive payload counts add to header
   count (`0x1fb98`, `0x1fbf4`). Payload, profile/MEL internals are deferred.
5. Reference selection uses the bitmap and H fields. Indices outside 0..14
   trap (`0x1fc20–0x1fc50`); missing output backing pointers return -2
   (`0x1fc68–0x1fce4`, `0x1fd38`). Successful publication stores pointers and
   sizes at `0x1fcec–0x1fd30`, then returns accumulated count.

Selected get-output calls this body at `0x20094`, then clears queue length and
advances read index even after negative results. Direct process stores errors
and emits event 1 except terminal -20/-21; outer wrapper maps nonzero process
status to -1 and skips output-length publication. Prior callback writes and
header/cache mutations need not be rolled back. See predecessor for exact
caller return-code and partial-output distinctions. Traps/faults do not follow
this ordinary error chain.

## Bounded vector matrix

All rows are **static expectations; vendor runtime unmeasured**. Byte sequences
are synthetic **post-trim payloads**, not complete conforming RPUs or AV1/HEVC
records. Embed only after respecting predecessor framing/trim preconditions.
Header-only expectations stop before validators/payload code unless stated.

| Vector / state | Static expectation | Unproved / required oracle |
| --- | --- | --- |
| Direct init L=0 | Four-byte load and `S[-1]` read | Not reached by fresh empty selected queue; no safe error assertion |
| Positive L=1/2/3, nonzero last byte | Four-byte load exceeds logical payload | Arena suffix/history affects bits; no allocation fault claimed |
| `00 00 00 01` / `04 00 00 01`, L=4 | Type 0 / 1; header -3 after 6 bits; process-buffer -3 | Full wrapper log/flags/state observation |
| `0c 00 00 01`, L=4 | Type 3; header returns 17 without refill | Not valid RPU success; stale H fields and later validators matter |
| `08 00 00 50 00 01`, L=6 | Type 2, new-field flag 1, two-bit field 2; header -3 after 29 bits; refill reads S[4..5] | No independent format acceptance claim |
| `08 00 00 51`, L=4 (same first 29 bits) | Same rejection, but refill still loads S[4..5] first | Fixed slot contains bytes; standalone four-byte allocation would not suffice |
| `08 00 00 18 00 01`, L=6, fresh init | No new field group, reuse flag 1, UE=0; defaults/fallback; header returns 29 | Later validators and output result unmeasured; not complete RPU |
| Same payload after earlier header/cache changes, with/without fixed reset | Cached fields/bitmap may survive; header-only result does not imply fresh state | Exact sequence oracle, including untouched suffix and cache fields |
| Refill Q=E+4 / Q=E+6 | First reads through E+5; second resets to E then reads E..E+1 | Guarded-memory observation only under separate execution approval |
| UE all-zero window, sufficient accessible backing | Prefix loop stops at 31, proceeds without exhaustion error; nominal count 63 | Exact malformed return/register arithmetic and later narrowed use |
| Array effective count 16 / 17 | 16 stores allowed; 17th read then trap before store | Reachability through earlier fields; not a safe-error vector |
| Byte `UE+2` equals 256 / 257 before narrowing | Effective count 0 / 1, not 256 / 257 | Conforming range and downstream acceptance unknown |

For positive L, the initializer requires accessible `S[0..3]` and `S[L-1]`:
contiguous backing must cover **max(4,L) bytes**, not merely four when L>4.
This does not suffice for every header. Six accessible bytes suffice for the
concrete 29-bit prefixes above; that is not a universal valid type-2 minimum.
Matching accepted content, padding/stop-bit rules, profile constraints, CRC and
payload completeness need
an independent oracle. Use lawful hashed vectors, exact initial state/call
sequence, logical and physical buffer extents, return/length/output bytes and
canaries; retain the predecessor's separate execution/hardware approval gates.

## Verification and next bounded scope

Assertions bind instruction words to original module bytes and independently
check stated field extraction, counter arithmetic, narrowing and refill edges.
Prior manifest entries and all six acquired originals are rehashed. Project
shell/Nix/locked-TOML and five CRC-reader tests remain separate from decoding
correctness. No new reusable tool, dependency, production parser or test workflow
is introduced; `CONTRIBUTING.md` needs no workflow change.

Next Bead: `dovi-ko-reverse-eng-3sm`, header semantic validation and reference
selection, including `validate_profile`, effective IDs/widths after narrowing,
and one static route
from header acceptance to reference/output error. Reuse these disassemblies;
keep payload reconstruction, serializer internals, ATSC/VUI, replacement C,
loading and hardware deferred.
