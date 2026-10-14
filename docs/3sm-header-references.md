# Header semantic validation and reference selection

Bead: `dovi-ko-reverse-eng-3sm`. Static analysis: 2026-10-14 UTC.
Inputs: [header bounds](r8x-header-bounds.md), [process contract](w0i-process-contract.md),
[lifecycle](4mk-parser-lifecycle.md), [image/ABI](lrs-image-abi.md),
[acquisition](8wj-acquisition.md).

## Result and evidence boundary

Header acceptance does not establish a valid RPU or an available reference.
The reuse branch checks the bitmap using **the existing current ID** `H[0x1b]`,
then selects a pointer using **the requested reference ID** `H[0x1a]`.
Header-selected level bounds differ from the fixed allocation's level-zero
capacity. Narrowing and masked shifts occur before some validation; errors
leave header/bitmap changes intact. A bounded static sequence below reaches
returned `-2` from a NULL reference slot, without decoding payload algorithms.

This is offline interoperability research: original local bytes, disassembly,
host-side assertions and documentation. No module instructions executed, no
loading, mounting, flashing, downloads, network probing, remote changes,
exploit development or replacement C. No independent format/runtime oracle.
Prior limitations remain: logical exhaustion gap; recycled tail bits and stale
arena suffixes; unchecked first four bytes and last logical byte; framing
under-reads and negative post-trim copy count; no output-capacity arguments;
partial outputs; module/caller metadata-1024 disagreement; retained EOS;
shared state/RCU limits; two CRC differences; absent HW5 callback slot `0x60`.
Nothing here establishes safe loading, full ABI equivalence or video/FEL output.

Evidence: ignored `artifacts/3sm/derived-manifest.json` and `evidence/`:
`profile-reference-disassembly.txt` contains complete `validate_profile`,
`set_default_payload`, `detect_MEL`; `validator-tables.json` records original
signed table words; `verify-static.py` and `static-checks.txt` bind instructions,
tables and arithmetic. Reused complete disassemblies are in
`artifacts/r8x/evidence/{header,readers-validators}-disassembly.txt`,
`artifacts/w0i/evidence/process-buffer-disassembly.txt` and
`artifacts/4mk/evidence/helpers-disassembly.txt`. LLVM 21.1.8; immutable module
SHA-256 `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`.
REA overview identity remains
`ev_34a1d5059dd6ad96dc8c9d3fd8ff53d198af4c60f14d232a1930c299efe15f0a`;
these findings use LLVM/static inspection, not new REA decompilation.

All instruction addresses are ELF `.text` offsets; **file offset adds
`0x28000`**, not runtime VAs. E.g. profile entry `0x19afc` is file `0x41afc`,
bitmap shift `0x277d4` is file `0x4f7d4`, reference load `0x1fc60` is file
`0x47c60`. `.rodata` file base is `0x1820`.
Let `D` be live fixed-config decoder, `T=*(D+0)` descriptor and `H=*(T+0)`.

## Validation order and table bounds

Process-buffer calls header, level, spatial, capacity, conditional payload,
profile, MEL detection, conditional DM payload, then reference selection
(`0x1fa7c–0x1fc64`). Returned negatives propagate; traps/faults do not.
No consumed-bit-versus-logical-length check is added here.

### Level and spatial checks

`validate_level:0x1983c–0x19af8` indexes `level_limits` using **H[5]**,
not fixed decoder allocation config. Original table `.rodata+0x247e0`, file
`0x26000`, has 16 rows of five u32 words:

| Header level | H[0x134] max | H[0x133] max | H[0x25..0x27] max | H[0xf1] max | Both H[0x1b], H[0x1a] max |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 | 1 | 1 | 9 | 2 | 0 |
| 1 | 4 | 4 | 11 | 2 | 3 |
| 2 | 8 | 8 | 17 | 2 | 7 |
| 3..15 | 0 | 0 | 0 | 0 | 0 |

Unsigned upper-bound comparisons allow zero dimensions/counts. Exceeding a
bound returns `-4` (`0x198b0` and analogous exits). Level 16 traps `brk #1`;
>=17 traps `brk #0x5512`; ordinary four-bit header level is only 0..15.
Both IDs are checked even if one is unused by current branch.
Fixed allocation level is zero with work capacity 1; later product comparison
`0x1fac4–0x1fad0` returns `-2` if dimensions' product exceeds 1.
This does not require either dimension nonzero. Level 2 allows array count 17,
but header's seventeenth array read already traps before its store; level
validation cannot turn that into a returned error.

`validate_spatial_filter:0x195d4–0x19838` indexes vertical/horizontal tables
with H[0xec]/H[0xe8], each in 0..7, scanning three lists of signed words for
H[0xed..0xef]/H[0xe9..0xeb]. Sentinel -1 yields `-6`; table-end scan traps
`brk #1`, selector >7 traps `brk #0x5512`. Zero selectors/values pass both
original row-zero tables. Tables at `.rodata+0x252a0/+0x255a0`, files
`0x26ac0/0x26dc0`, each 768 bytes, are preserved in JSON. These are content
checks, not length or physical-memory checks.

### Profile checks

`validate_profile` spans `0x19afc–0x1a010`. It copies 152 bytes from
`profile_limits_fixed + H[4]*152` to stack (`0x19b24–0x19b5c`). Table is
`.rodata+0x24920`, file `0x26140`, size 2432 = **16 rows**.
Entry check traps for H[4]>=17, but permits 16: fabricated H[4]=16 reads the
following spatial table, not a seventeenth profile row. Normal four-bit header
profile cannot produce 16; no normal-input reachability claimed.

| Instructions | Observed check |
| --- | --- |
| `0x19b60–0x19ca0` | Iterate H[0x134] rows by H[0x133] columns over work blocks at `*(T+8) + tile*0x7038`; zero dimension skips work checks |
| `0x19b7c–0x19c80` | For each tile, three byte arrays at +0/+0xf/+0x1e, each with H[0x25/26/27]-1 entries; count <2 returns **-2**, index 15 traps before load |
| `0x19bb0–0x19bc8` and analogues | Search copied table from byte 0 in steps of four; sentinel -1 returns **-5** before equality comparison; scanning beyond +0x97 traps `brk #1` |
| `0x19ca4–0x19e5c` | H[0x1c] membership search starts at table byte +0x40 and can continue through +0x94; sentinel -1 returns -5; last mismatch traps |
| `0x19e60–0x19ed8` | H[0x1d] membership search starts at +0x80, through +0x94; same sentinel/error/trap distinction |
| `0x19edc–0x19fe0` | If table word at +0x90 is zero, require H[0x13]==0 and H[8]==0 or return -5; nonzero skips these two restrictions |

The instruction scan bounds cover the entire copied row, not independently
bounded sublists. Original rows do contain sentinels. Describing these bytes
as complete recovered Dolby Vision profile definitions would overstate evidence.
Header profile is an observed internal selector, not an independently validated
standard-profile mapping. Original table examples:

- Row 0 (also 3..5): work values {0}, H[0x1c]={0}, H[0x1d]={0};
  final gate word zero.
- Row 1: work {0,1}, H[0x1c]={0}, H[0x1d]={0}; gate word 1.
- Row 2: work {0,3,1,2}, H[0x1c]={0,1}, H[0x1d]={0,1,2}; gate word 1.
- Rows 6..15: first word of each list is -1, so no work value or membership
  value is accepted; zero dimensions still reach H[0x1c] rejection.

Successful return is zero. Ordinary profile errors **-2 and -5** propagate at
`0x1fbac→0x1fdd0`; table/index traps and canary failure are separate.
No general width check for H[0xf]/H[0x10] appears in these three validators.

## Narrowing, shifts and persistent state

| Header instruction | Effective stored value / use |
| --- | --- |
| `0x27594/+4` | H[0xc] = (UE+6) mod 256 |
| `0x27a20–0x27a44` | H[0xf], H[0x10], H[0x11] = (UE+8) mod 256 |
| `0x277c8–0x277e0` | H[0x1b] = UE mod 256; bitmap ORs `1 << (UE mod 32)` before any later validator |
| `0x27858–0x27868` | H[0x1a] = UE mod 256; test bitmap with **old H[0x1b] mod 32**, not requested H[0x1a] |
| `0x27ac4/+8/+c` and analogous arrays | Counts = (UE+2) mod 256; zero skips array, 17 causes header trap after another read |
| `0x27d08–0x27d24` | Dimensions = (UE+1) mod 256; zeros can bypass work loops |

IDs 0/32/256 share bitmap bit zero but stored bytes are 0/32/0. UE256 can thus
become level-zero current ID 0; that arithmetic alone proves neither a valid
UE encoding nor full process success. Header validity, reference availability
and bitmap presence are three different properties.
Widths UE248/249 become 0/1 after +8. Reader width zero is not a checked
failure and does not force result zero; AArch64 variable shifts use modulo-32
counts. Missing-bitmap fallback floors widths to 8 (`0x2790c–0x27920`,
`0x27944–0x2795c`), computes `~(0xffffffff << (width mod 32))`, then stores
halfwords (`0x2792c–0x27970`): width 16→65535, width 32→0, width 33→1.
That floor is not an upper-bound check. Do not generalize this mask arithmetic
into payload-decoding semantics.

Header cache-valid/bitmap at D+0x78/+0x7c survive fixed reset. Failure may
already have updated bitmap, header or cached group. Fresh init differs from
reset; byte storage also retains uncopied suffixes. See predecessor for refill
and unchecked initialization extents.

## Reference pointers and output errors

Fixed init uses level-zero last word 0, capacity 1. It makes two 0x7038-byte
payload blocks, starting at `Q=D+0x437fa`. From `0x1edd4–0x1f028`:
raw pointer table R[i] at D+0x315d8+8*i contains R[0]=Q, R[1]=Q+0x7038;
selected reference table A[i] at D+0x31658+8*i has only A[0]=Q populated.
Current work pointer W at D+0x316d0 is **R[1]=Q+0x7038**, not Q;
A[1..14] are zero in fresh arena. At `0x1ee40–0x1ee48`, subtracting 1 from
level-zero last word yields 0xffffffff; adding 2 in `cmn` sets carry, taking
`b.hs` to index1 (`0x1efac`), loaded/stored at `0x1f024/+2c`.
Process entry stores W into T+8 (`0x1fa5c/+70`). Fixed reset clears block
contents/header/DM storage, not A/W/bitmap (`0x1f0bc–0x1f120`).

- Non-reuse (`0x1fc1c–0x1fc64`): check narrowed current ID <15; swap W with
  A[current ID]; store A[current ID] into T+8. W now holds previous slot
  pointer. No bitmap check on this branch.
- Reuse with old-current bitmap bit set (`0x1fc04–0x1fc64`): check requested
  reference ID <=14; load A[reference ID] into T+8. Does not require the
  bitmap bit of requested reference ID or swap W.
- Reuse with old-current bit absent (`0x1fccc`): `set_default_payload` writes
  defaults through existing T+8; it neither chooses requested A slot nor
  makes its availability true. Default writer has its own 15-entry traps;
  header fallback counts of 2 take one iteration per component.
- NULL W or T+8 reaches `0x1fd38`, returned **-2**. Pointer/table/header
  mutation can precede this error. Success publication (`0x1fcec–0x1fd30`)
  writes H, selected composer pointer, dimensions product*0x7038, DM pointer,
  constant DM size 0x10744; return remains accumulated bit count.

Level-zero validation limits both IDs to 0, so ID traps are not reachable
through a level-zero accepted header. Other header levels can admit higher
IDs without allocating more slots. Every ordinary header level limits both
IDs to at most 7, so indices >14 describe fabricated/altered state, not this
validated header route; their residual checks trap, not return -2.
Reference availability must be assessed separately from that index bound.
MEL detection is reached before selection for fixed D+0x34==0; its complete
body is retained only to establish the zero-block result below, not FEL
correctness. DM parsing is skipped when H[0x18]==0.

## Bounded static sequence and vector matrix

All predictions below are **static expectations; runtime unmeasured**. Synthetic
bytes are post-trim payloads, not complete conforming RPUs or caller records.
Apply predecessor framing/length constraints separately. No vendor instructions
are run by the assertions.

1. Fresh fixed context; synthetic seed reads type2, field0, profile0, level0,
   new-group0, DM0, reuse0, UE IDs/membership fields all 0, component counts
   10/2/2 (UE8/0/0), zero array entries using default width10, dimensions1/1
   (UE0/0). Header consumes **182 bits**, exits normally; bitmap bit0 set at
   `0x277e0`. Level check rejects count10>9 with **-4** before payload/profile
   or reference-pointer swaps. Bytes and field lengths in `static-vectors.json`.
2. Fixed reset clears H/payload contents, not bitmap1, A or W. Cache remains
   invalid (seed new-group0 did not populate cache).
3. Reuse prefix `08 00 00 95 00 01` reads type2, field0, profile0, **level1**,
   new-group0, DM0, reuse1, UE reference1. Header consumes **31 bits**.
   Old current ID0 and bitmap1 take present-bit exit without fallback, so
   reset-zero counts/dimensions/membership fields remain zero.
4. Level1 admits reference1, zero counts/dimensions; zero spatial fields pass;
   capacity product0<=1; reuse skips payload. Profile0 skips work loops and
   accepts membership0/0, flags0/0. Zero current block makes detect_MEL return
   0 at `0x282ac→0x28338`; DM0 skips DM payload.
5. Present old-current bit selects A[1]=NULL (`0x1fc60`);
   W=Q+0x7038 remains non-NULL.
   `0x1fce4→0x1fd38` returns **-2**, without success output publication.
   Get-output still consumes queue; direct process emits ordinary error event;
   outer wrapper maps nonzero status to -1 and skips caller-length stores.
   This sequence demonstrates header acceptance→reference-output error, not
   complete-format acceptance or measured ABI calls.

| Controlled vector/state | Static distinction |
| --- | --- |
| Fresh `08 00 00 95 00 01`, bitmap0 | Header fallback, counts2/dimensions1; A[1] is not selected; no NULL-reference -2 inferred from this slot |
| Same bytes, seed→reset state above | Header31; process-buffer -2 from NULL A[1]; wrapper -1 |
| Same sequence with header level0 | Header31; level -4 because reference1>0, before selection |
| Narrowed current IDs 0/32/256 | Same bitmap bit0; byte0/32/0; level0 rejects byte32, not byte0 |
| Effective array count 0/1 with nonzero dimensions | Header skips/stores array; profile returns -2 for count<2 if earlier checks pass |
| Effective count17 | Header traps before 17th array store; later level allowance is irrelevant |
| Zero dimension | Capacity product0 and profile work-loop skip; membership checks still apply |
| Profile6..15, even zero dimensions | First H[0x1c] sentinel causes profile -5 |
| Fabricated profile16/17 | Out-of-object table copy / entry trap; neither comes from normal four-bit profile |
| Width8/16/32/33 fallback mask | Halfwords255/65535/0/1; no safe width-range guarantee |

Required independent oracle: lawful hashed inputs, exact fresh/reset/call order,
logical and accessible extents, state snapshots, returned codes/lengths/output
bytes and untouched-region canaries. This transcribed arithmetic is not an
independent format oracle. Execution/hardware remain separately approved gates.

## Verification and next bounded work

Rehash all 48 predecessor manifest records and six originals. Assertions compare
captured instruction words and all four table dumps to original bytes, check
static vector fields/counts, bitmap/narrowing edges and fixed pointer arithmetic.
Project shell/Nix/locked-TOML/five CRC tests and diff checks remain scaffolding
checks, not decoder correctness. Review evidence/disposition remains under
`artifacts/3sm/evidence/`. No production code, dependency or workflow change;
`CONTRIBUTING.md` remains accurate.

Next Bead: `dovi-ko-reverse-eng-juv`, independent header-vector oracle and
isolated offline harness specification, without executing vendor code.
**Pause for requested human status discussion before starting it.** Record
ABI/state/buffer preconditions and lawful-vector provenance, then ask for execution authorization
only if an exact host/target/effect boundary becomes available. Payload
reconstruction, serializer internals, ATSC/VUI and hardware remain deferred.
