# Parser framing, output and history preconditions

Bead: `dovi-ko-reverse-eng-c54.10`. Checked: 2026-10-16 UTC.

## Result

**Local framing and output bounds can be stated precisely; total untrusted-input
safety and fresh-state reset cannot.** This advances M01–M10 from
[ABI/provider resolution](mainline-abi-provider-resolution.md), not the
[port-planning NO-GO](mainline-integration-feasibility.md).

- A bounded, initialized input with a nonzero byte after the five skipped bytes
  prevents the two backwards scans from crossing payload start and makes the
  copied length positive. This is **not RPU validation**.
- Parser serializer scratch size is explained exactly: `71 + 255*(5+256) = 66626`.
  Its signed checks are sufficient only with bounded, intact extension records.
  A reader supplies the missing unsigned length guard, but writes record headers
  before rejecting; preservation through failure/reuse is not proved.
- Fresh, serialized, **ordinary-DOVI-only** history has one queue slot and at most
  one decoder event per call. Its successful composer count is 1800, not 7200.
  Generic callback limits remain 8192/1024; caller rejects metadata 1024 **after**
  its copy. Callback failure can leave composer-only output and process success.
- Reset forces flag 1, clears selected storage, but preserves EOS, cached header
  fields, reference eligibility/pointer history and input suffix bytes. It is not
  fresh initialization, stream isolation, or rollback.

These are static observations and conditional proofs, not observed corruption,
exploitability, malformed-RPU reachability, playback correctness or safe loading.
The supported-valid-input vendor-correctness premise removes none of these
untrusted-input obligations. No replacement decoder, validation shim or patch is
implemented.

## Scope, pins and evidence

Recovery read only `bd show dovi-ko-reverse-eng-c54.9`,
`bd show dovi-ko-reverse-eng-c54.10` and referenced artifacts. No previous transcript or
other Bead history was recovered. Ordinary-DOVI means process format 0 using the
selected multi-parser configuration, not the legacy parser or ATSC/VUI path.
The rc1 caller also repacks matching AV1 into this format; its input construction
is included, not AV1 decoding semantics.

Pins unchanged: target Linux `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`, rc1
`75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af`, kernel
`968a93c28223f72ff94e706eabb0277292bac878`, common_drivers
`4dbe1c27ae176fde4c1cbef7506618fd7f62b976`. Baseline remains S922X-J,
Profile 7 FEL, 3840×2160 at 24000/1001 fps, standard TV-led output; no new
platform or compatibility claim.

| Key | Exact evidence |
| --- | --- |
| B | `artifacts/8wj/module/5.15_2.6_dovi_patched_fix_fel.ko`, 471896 bytes, SHA-256 `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7` |
| A | `artifacts/dovi-ko-reverse-eng-c54.2/oracle/module-disassembly.txt`, LLVM 21.1.8 disassembly and relocations; all 41918 `.text` instruction words freshly compared to B |
| S | [rc1 amdv.c](https://raw.githubusercontent.com/CoreELEC/common_drivers/4dbe1c27ae176fde4c1cbef7506618fd7f62b976/drivers/media/enhancement/amdolby_vision/amdv.c), retained `artifacts/dovi-ko-reverse-eng-c54.1/oracle/rc1-c-drivers__media__enhancement__amdolby_vision__amdv.c.body` |
| H | Same retained prefix ending `amdv.h.body`, callback declarations at 1118–1132 |
| Dv | `artifacts/dovi-ko-reverse-eng-c54.2/oracle/C-include__linux__amlogic__media__amdolbyvision__dolby_vision.h.body`, capacities/constants at 45–49 |
| Earlier slices | [Process](w0i-process-contract.md), [allocation/lifecycle](4mk-parser-lifecycle.md), [bitstream/header](r8x-header-bounds.md), [scheduler/lifetime](parser-control-lifetime.md) and their exact referenced evidence |

Private root **O**: `artifacts/dovi-ko-reverse-eng-c54.10/oracle/`.
`reused-sources.json` preserves original URL, retrieval UTC, SHA-256, direct-response
member designation and command from c54.1/c54.2 acquisitions; no new acquisition
occurred. `check_evidence.py` / `evidence-checks.json` bind three source hashes,
two original Git blobs, B and serializer jump table. Word equality verifies
retained disassembly input, not disassembler semantics or runtime behavior.
REA tools/CLI absent; no install or configuration repair. Findings use ordinary
static tools, not newly generated REA Evidence.

Addresses below are ELF `.text` offsets, file base `0x28000`. `C` is wrapper
context, `P=*(C+0x760)`, `D=P+0x70`. `Q` denotes callback DM payload, not queue.
No vendor C implementation is present in this evidence set: source claims concern
rc1 callers; decoder/serializer claims concern instructions. This task changes
only authored report/pointers and synthetic tests; no product callers, exports,
configuration, dependencies, binary bytes or licenses change. No builds/install,
vendor/harness execution, module load, mount, device, deployment or push.

## F: exact caller to two scans

### F1 — sufficient local framing contract

For **this bounded rc1 route**, require before calling the wrapper:

1. Live, successfully initialized, exclusively used fixed-config context; valid,
   nonoverlapping borrowed source/output/count storage for the whole call. Source
   and outputs must not alias owned state or each other. Count pointers are
   writable `int *`, **not capacities**. Provide composer 8196 and metadata 1024
   bytes for the rc1 ABI, regardless of expected output. Lifetime/global exclusion
   remains the separate [c54.9 contract](parser-control-lifetime.md).
2. Source logical length `7 <= N <= 1023`, every byte in `[0,N)` initialized and
   readable, no pointer arithmetic overflow, format exactly 0. The lower bound
   includes error logging reads `src[5]` and `src[6]` at `28ec0/28ec4`.
3. At least one nonzero byte in `src[5:N]`. Let `j` be its last such index.

The wrapper `28db4–28e08` scans at most 63 bytes and skips five bytes. If there
are `z=N-1-j` trailing zeros, its retained length is
`T=N-min(z,63)`; inner input is `src+5,T-5`. For `z<=63`, trimming already ends
at `j`; for `z>63`, inner scan `1f588–1f5b8` continues to `j`. Both therefore
stop within initialized storage, final copy length is **`L=j-4`**, and
`1 <= L <= N-5 <= 1018 < 4096`. Neither scan reaches framing bytes. This proves
only the scan/read/copy boundary, under intact decoder slot/pointer state.

The predicate is sufficient, not necessary, and **not implemented in S or B**.
A seven-byte input with arbitrary nonzero payload can pass it while being invalid
RPU syntax. Validating `00 00 00 01 19` alone can leave an all-zero payload;
it does not establish positive payload length, complete syntax, lengths, CRC,
profile, reference validity or decoder invariants.

The [header evidence](r8x-header-bounds.md) prevents a stronger safety inference:
`bitstream_init:28350–283a0` loads four bytes even when L<4; refills can read up
to five bytes beyond logical payload and recycle tail bits. For F1, backing
`max(4,L+5)<=1023` lies inside the 4096-byte slot, but those suffix bytes may be
old data. Physical containment is not logical input containment. Requiring L>=4
alone still does not provide exhaustion detection or a full valid-RPU minimum.

### F2 — caller-admitted failures, without executing them

S `parse_sei_and_meta_ext_v2:5850–6086` reads eight-byte auxiliary record headers,
requires remaining bytes >8 and a positive size within remaining auxiliary data
(5887–5902). HEVC/fallback (5958–5966) does:

```text
s = min(record_size, 1021)
src = 00 00 00 || record[1:s]
N = s + 2                      # payload begins at record[3]
```

The caller does not check minimum s, skipped prefix or nonzero payload. Size 1
constructs exactly three zeros: wrapper reads indices 2,1,0,-1. Size 98 with
`record[1]=1`, other copied bytes zero, constructs N=100 and `src[3]=1`:

```text
outer reads 99..37 -> T=37 -> inner input length 32
inner reads outer indices 36..3 -> post-trim length -1
1f5a0 sign-extends count -> memcpy size 0xffffffffffffffff at 1f5ac
```

All reads in this second witness are within the outer source; no guessed bytes
before its allocation are needed. The initial negative-length guard precedes
trimming and cannot catch the newly negative count. This is a source-admitted
framing buffer and dangerous call-argument proof, **not an executed copy**.

With the same length and correct-looking prefix `00 00 00 01 19`, all-zero
payload stops inner scan at `src[4]`, yielding zero rather than -1. That narrower
example does not excuse the scan crossing payload start or prove valid content.
No negative-copy claim is made for that prefix.

To preserve whole-record semantics as well as F1, require HEVC record size in
`[5,1021]`, record-local initialized extent, and actual input-format validation.
S silently truncates larger records; its stack bound is not completeness proof.
The `vf` pointee is dereferenced before the explicit pointer checks; callers also
owe valid vf/instance, nonnegative auxiliary extent and valid writable outputs.

### F3/F4 — AV1 repacking and diagnostic reads

S:5909–5956 matches ten signature bytes without first checking record minimum.
The small packed branch reads through `p[11]` and each output byte uses
`p[11+i],p[12+i]`; require **12+R bytes in the current record**, R in 0..255.
The large branch reads through `p[12]` and uses `p[12+i],p[13+i]`; require
**13+R bytes**, R in 256..511, and rejected exceed bit clear. Source checks compare
against the **whole auxiliary buffer**, not this record end. Following-record
bytes can therefore satisfy its check; do not promote that to record validity.
Repacked `N=R+5<=516` must independently meet F1. Zero-length small payload
produces N=5, not a valid-RPU minimum.

Diagnostic loop S:5968–5987 reads complete 16-byte rows through
`round_up(size,16)-1`, using record size rather than repacked initialized length.
HEVC clamp keeps those addresses within the stack array but can expose
uninitialized tail bytes. AV1 size is not clamped there and can exceed 1024.
Local contract therefore excludes active metadata dumping (`debug_dolby & 4`
and `dump_enable_f(dv_id)` together), unless its complete read extent is
separately bounded and initialized. This is source-conditional, not a measured
information disclosure. Normal-path bounds cannot silently cover debug paths.

## O: event, serializer and status closure

### O1 — conditional serializer bound

Event 0 first clears inline 1800-byte composer area, runs `comp_rpu_2_main_cfg`,
validates it, then copies 1800 and increments composer count **before** DM
validation (`28acc–28b54`). `validate_dm_payload:1a014–1a79c` rejects count 255
at `1a668–1a6c8`. Its extension loop checks a level-2 field but supplies **no
generic extension-length bound**. Passing it is not the needed producer proof.

Serializer `dm_rpu_payload_2_byte_sequence:1db64–1e730` accepts scratch pointer
and a separate signed capacity/result pointer, initialized to 66626 by callback
`28b58–28b70`. Layout: count u8 `Q+0x4a`, record i at `Q+0x4c+i*0x108`, u32
length at record+0, level at +4, 256-byte payload storage at +6. Base encoding
writes 71 bytes; success `1e71c–1e720` returns 0 and stores final length.
Ordinary capacity failures return -12 without publishing a new length; earlier
scratch writes remain.

| Level | Bytes appended, including five-byte header | Entry |
| --- | ---: | --- |
| 1 / 3 | 11 | `1dee4` |
| 2 | 19 | `1e070` |
| 4 / 11 | 9 | `1e14c` / `1e5e4` |
| 5 / 6 | 13 | `1de10` |
| 8 | 18,20,22,28,34 | `1e1b0` |
| 9 | 6 or 22 | `1e390` |
| 10 | 11 or 27 | `1e49c` |
| 254 / 255 | 7 / 11 | `1e648` / `1df70` |
| **7 and other levels** | **5 + declared u32 length** | `1dfec` |

Jump destinations are verified from B `.rodata+0x247c8`, not inferred from labels.
Known-level branches fit within the 256-byte record storage; differing fixed
encodings need not preserve declared lengths. This table establishes byte spans,
not semantic validity of every field combination.

**Sufficient serializer invariant:** Q points to complete intact owned DM storage,
records have initialized payloads, every generic length is at most 256, count is
an intact byte, scratch is disjoint, and no concurrent mutation occurs. Then
`71 <= L <= 71 + count*261 <= 66626`; callback validation strengthens this to
`count<=254`, `L<=66365`. No signed accumulator overflow occurs. All scratch
stores fit. Under this invariant the callback's supplied scratch capacity cannot
produce an ordinary capacity failure. This is a local closure, not proof that
all decoder histories establish its premises.

### O2 — producer guard and precise failure gap

`ext_blocks_read:23b54–24110` stores length and level at `23f54/23f58`, **then**
compares unsigned length against 257 at `23f5c/23f60`; values >=257 reject with
-2 at `24060`. Thus successfully admitted records on this path satisfy <=256,
but failed records can already contain their rejected headers. Direct DM reader
stores count before the call (`2356c–23580`); another extension group starts at
`23598–235dc`, checks combined count after the call. No rollback follows its
negative returns. Process buffer propagates negative DM status before event-0
publication (`1fbe8–1fc74`), so **same-call failed parse is not shown to reach
serializer**. Later reuse/conditional DM omission is the missing history join.

`update_dm_extensions:1e8c0–1eb44` and `append_dm_extensions:1eb44–1ebe4` copy
u32 declared lengths alongside fixed 256-byte payloads; they do not revalidate
length. Append checks neither full destination extent nor combined count before
its writes in this body. Caller gates, temporary capacities and post-failure
reuse must be joined before declaring these paths safe or reachable hazards.

Without producer invariant, generic serializer `1dfec–1e068` computes wrapping
32-bit `L+5+n`, checks signed greater-than against capacity, then loops over the
zero-extended u32 n while destination offsets use signed 32-bit arithmetic.
`n=257` already exceeds record-local payload storage. Arithmetic-only witness
`L=71,n=0xffffffb3` makes candidate -1, which passes its signed capacity test.
If that enormous unsafe loop completed with relevant state intact, success could
publish -1; callback `28b78–28b9c` would accept `0 <= signed32(1024-(-1))` and
sign-extend -1 into memcpy size. **No claim that the loop completes, that reader
accepts this n, or that an RPU reaches this callback state.** The reader rejects
this value. Negative lengths are not uniformly accepted: INT32_MIN makes the
callback subtraction wrap negative and rejects at initial count zero.

### O3/O4 — output copy bounds and reachable event count

For intact nonnegative cumulative M and O1, metadata comparison
`M <= 1024-L` at `28b78–28bac` is equivalent to `M+L<=1024`, with no signed
overflow. Induction from process's zero count preserves `0<=M<=1024`. For
composer, unsigned old count <6393 and fixed +1800 guarantees copy end <=8192.
From zero, generic repeated successful events produce 1800,3600,5400,7200;
fifth event is rejected. Old count 6392 is arithmetic-only, not fresh reachable
state. This bound concerns caller copies, not prior converter safety.

**Narrower ordinary-only result:** fixed init/reset sets slot count `D+0x38=1`;
push `1f588–1f5b8` writes one length. Get-output `20094–200b8` consumes and clears
it regardless of decoder result; next call sees terminal -20/-21. Starting fresh,
serialized ordinary-DOVI/reset-only calls cannot activate the separate synthetic
output path guarded by `D+0x315b8/+0x315bc/+0x315c0` at `1ffa8–20018`.
Those words have alternate-format setters, including `1f458–1f468` and
`1f518–1f52c`. Fixed config alone, or reset after mixed input, is insufficient
for this exclusion. Under the ordinary-only/intact-state premise there is at
most one decoder event, and composer output is **0 or 1800** per wrapper call.
Four/five-event tests in w0i remain generic capacity probes, not this history.

S:6047–6075 accepts total composer <8196, total metadata **<1024**, after copies.
Metadata length 1024 fits module destination but returns driver overflow 2.
Bounded-record size arithmetic can give 1023/1024/1025:
`71 + 3*(5+256) + (5+n)`, n=164/165/166. These are **serializer arithmetic
fixtures**, not validated/encoded RPU examples or evidence all extension levels
survive reader filtering. Module copies first two and rejects third; caller
rejects second. Merely reducing allocated metadata capacity would make it unsafe.

### O5 — distinct status domains; no atomic output transaction

| Boundary | Status / publication |
| --- | --- |
| Push | -7 for invalid immediate args; guard is before unsafe trim; false EOS does not clear latch |
| Process-buffer | Positive consumed count leads to event 0; header/validator/DM errors propagate; traps are not returned errors |
| Get-output | Clears occupied queue length even on decoder error; -20/-21 are ordinary drain terminals |
| Direct process | NULL arena 2, uninitialized arena 1; selected push/decoder errors retained; emits event 1 for nonterminal nonpositive decoder result; updates flag word on selected exit |
| Event callback | **void**; conversion/validation/serialization/limit failures log or trap, not an aggregate process error; composer copy can survive DM failure |
| Wrapper | NULL C or nonzero direct status -> -1, caller lengths not published; otherwise publishes internal lengths and returns local flags |
| rc1 caller | Negative wrapper -> 3/error count; nonnegative -> 0 unless post-copy overflow -> 2. Exactly wrapper result 1 sets ret_flags; other results do not clear it |

Direct flag update `19190–191ac` is `(old & ~1) | byte(D+0x316e0)`; outer local
word starts zero, but byte meaning/range requires its producer proof. It is not
an error code or a guarantee of coherent paired outputs. Caller-local lengths
start zero; on failed wrapper they remain zero even if other histories already
wrote output. NULL-after-RCU-lookup contributes zero without processing.

Concrete conditional single-event witness: composer validation succeeds -> copy
1800 -> DM validation fails -> callback returns void -> normal terminal drain ->
wrapper publishes `(1800,0)` -> S's size checks accept result 0. Which lawful RPU
produces that failure is unproved. Conversely, successful event then later error
is a generic/mixed-history partial-write witness, **not** an established
single-slot ordinary-only sequence. Never consume stale output merely because
process status is nonnegative; require validated coherent output generation.

`comp_rpu_2_main_cfg:2010c–2075c` runs **before** composer validation. It has
three-channel traversal, count/order trap paths at `20758`, and mixed polynomial/
MMR indexed reads/writes. Thus downstream validator cannot guarantee the
converter returned safely. Fixed destination copy size is not complete producer,
converter or semantic correctness proof; exact remaining slice is listed below.

## H: reset and sequence witnesses

Fixed-config reset path `1f0bc–1f120` differs from the other config's reset branch;
outer `28c94` forces flag 1 regardless of caller flag.

| State | Fixed reset effect |
| --- | --- |
| `D+0x20/+0x24`, sole length at `*(D+0x18)` | Zero indices and queue length |
| `D+0x38`, `D+0x315d4`, byte `D+0x316e0` | Set 1,4,0 respectively |
| Header `[D+0x32f80,D+0x330b6)` | Clear 310 bytes |
| DM `[D+0x330b6,D+0x437fa)` | Clear 67396 bytes |
| Reference payload pool `[D+0x437fa,D+0x5186a)` | Clear 57456 bytes |
| `P+0x68`, global frame_nr | Clear on successful inner/outer reset respectively |
| EOS `D+0x28` | **Preserve** |
| Cached fields `D+0x64..0x74`, cache-valid `+0x78`, bitmap `+0x7c` | **Preserve** |
| Reference pointers/current working pointer | **Preserve permutation**; fixed branch skips other-config restoration |
| Queue byte storage `D+0x316e8..0x326e7` | **Preserve**, despite clearing length |
| `P+0x18` last error, C borrowed pointers/counts/work/scratch | **Preserve**; next process separately clears counts |

Fresh init zeroes the whole arena and constructs pointers; reset does neither.
`dv_md_parser_reset:18d14–18d64` ignores decoder helper ordinary result and clears
P+0x68; initialized P with NULL decoder can even return success. Do not fabricate
that state as a valid context or treat reset success as an invariant validator.

| Witness | Static observation and limit |
| --- | --- |
| H1 fresh false -> true -> false -> reset -> false | EOS sequence 0,1,1,1,1; empty terminal -20 then -21. Selected S always sends true; fixed push has no latched-EOS admission rejection. Not proof of semantic cross-stream reuse |
| H2 header caches/bitmap set -> reset -> omitted/reuse header | Cache-valid/bitmap survive while header and payload pool are zeroed. Header non-reuse sets bitmap at `277bc–277e0` before later checks; reuse consults it at `27850–27868`, process at `1fbfc–1fc18`. Immediately after reset, retained `H+0x1b` starts zero, so do not assume arbitrary reference index. Eligibility is not preserved usable payload or proof of prior successful frame |
| H3 longer push -> shorter push, with or without reset | Only prefix overwritten; bitreader can consume old suffix. No allocation overread required; logical input isolation not proved |
| H4 failing parse -> next call | Header/count/record mutations can precede rejection. Queue drained is not state rollback; failure -> DM omission/reuse -> callback remains an unresolved producer-history proof |
| H5 context A event -> reset B -> A event | Shared frame_nr increments then resets then increments, not A's private frame count. RCU does not serialize it; actual scheduler qualification remains c54.9 |

Two concrete **callback-API** histories avoid dangerous copies without supplying
valid RPUs; neither was executed or asserted as normal driver movie input:

- Back seven initialized bytes `00 00 00 01 19 00 00`, declare N=5. Outer stops
  at byte4; inner length zero, so no bitstream decoding/event. Fresh false ->
  true -> reset -> false gives internal empty terminals -20,-21,-21. Wrapper
  returns zero and publishes zero lengths in each modeled call; EOS differs
  from a fresh context even though public result agrees. This explicitly larger
  backing is outside F1's positive-payload sufficient domain, not a counterexample.
- Back seven initialized bytes `00 00 00 01 aa bb cc`, declare N=4. Outer stops
  at byte3, push rejects length -1 with -7 before copying, logger reads valid
  bytes5/6. Wrapper returns -1 and leaves caller length sentinels unchanged.
  Reset, then previous empty call succeeds, while `P+0x18` remains -7: init
  clears it (`18be8`), errors set it (`19148/19298`), reset/success do not.

**Reachability qualification:** selected active STB reset sites initialize new
contexts at registration/map; map first replaces old context. S:10209 is a
commented reset. A normal selected-driver `process(old C) -> reset(old C)`
schedule was not established. Reset/reuse witnesses above establish callback
contract and conditional future-consumer obligations, not an observed rc1 seek bug.

Minimum history policy for any future safe consumer must distinguish same-stream
continuation from new stream/discontinuity and failed-parse recovery. An assumption
that forced flag1 flushes all semantic history is disproved. Fresh allocation
reestablishes initialization state only after quiescing old users; it does not
fix unsafe parsing. No recovery algorithm, locks or shim are installed here.

## A: per-context allocation, failure and free obligations

[4mk](4mk-parser-lifecycle.md) arithmetic rechecked: C 1904, scratch 66626,
P arena 334042; total **402572 requested bytes/context**, two successful contexts
805144 before allocator overhead. `D+0x437fa+0xe070=P+0x518da`, exactly arena end.
All decoder pointers are interior aliases; `rpu_decoder_init` allocates nothing.

| Point (`288f8–28a6c`) | Owner obligation / ordinary return path |
| --- | --- |
| C allocation fails | Nothing owned; NULL return |
| Scratch allocation fails | Free C; no arena exists |
| Arena allocation fails | Free scratch, clear slot, free C |
| Inner init nonzero | Free scratch; destroy arena state, free P, clear slots, free C; return NULL |
| Success | Retain all three bases until users drained; reset allocates/frees nothing |
| Release (`28c1c–28c80`) | Requires valid writable `void **`; dereferences it before testing value. Free scratch, destroy/free P, free C, null caller storage. Never free interior/borrowed pointers |

`dv_md_parser_destroy:18ba8–18bcc` clears init/decoder pointer but frees nothing.
For initialized fixed config, decoder ordinary init returns zero; invalid
configuration paths may trap, not unwind. Failure table describes normal returns,
not fault recovery. API init/reset caller flags do not change fixed allocation
or reset semantics. S registration publishes before reset, ignores reset result,
and can succeed after NULL parser init; map resets before publication but also
ignores result. These facts remain qualified by c54.9's admission/scheduler work.

Sequential release of the same now-null pointer storage is harmless; a copied
stale alias is not. Unpublish and drain all admitted users before release; retain
module/table/owned storage until calls finish. Serialize per-context mutation and
shared globals. Keep borrowed buffers valid throughout synchronous calls; retained
addresses in C after return are neither ownership transfer nor evidence of an
asynchronous user. No global asynchronous-lifetime proof is claimed.

## Exact remaining resolving slices

Research acceptance permits checked preconditions **or exact remaining slices**;
this table is not a safety waiver. These parser obligations stay distinct from
[c54.18 control-producer/serializer work](control-settings-access-bounds.md).

| Gap | Exact next slice and required proof |
| --- | --- |
| R1 full input domain | `rpu_header_read:2713c–28210`, `rpu_payload_read:20784–222dc`, `dm_data_payload_read:222dc–2382c`, `ext_block_payload_read:249c4–26c80`, validators and bit readers referenced by r8x. Establish complete logical lengths, field/count ranges, progress/trap exclusions and independent syntax oracle; F1 is not that proof |
| R2 DM invariant through failure/reuse | Join `23560–237ec`, `ext_blocks_read:23b54–24110`, conditional read/publication `1fbd4–1fd34`, all DM copy/reuse branches in `222dc–2382c`, and `remove/update/append_dm_extensions:1e730–1ebe4`; retained-state entry `22354–22468`, update calls `224e4/2252c`, cache/remove tail `23758–237e4`. Prove every callback-visible generic length <=256, initialized record extent, combined-count/write bounds and rejected-record exclusion across later omission/reuse/reset, or supply exact source-admitted counterexample. Known malformed arithmetic alone is insufficient |
| R3 composer conversion | `comp_rpu_2_main_cfg:2010c–2075c` plus producers/header/reference selection and `validate_composer_config:1a7a0–1ca60`. Close all indexed source/destination spans and trap exclusions **before** validator, including channel/mapping-mode and pivot/order relationships. Fixed 1800-byte post-validation copy is only local closure |
| R4 coherent result/recovery | `19038–19368`, `1ff70–200e4`, `28a6c–28ef8`, S:6035–6075 and 6350–6415. Join callback failures, output-state-byte writers, returned flags, old-buffer selection and new-stream/failure recovery to a validated coherent frame generation; exclude mixed-format histories before applying one-event proof |
| R5 installed concurrency/identity | c54.9/c54.17 plus decode/display retirement tasks: generated/loaded identity, actual callers/admission, no concurrent state corruption, physical frame retirement. Neither this report nor synthetic models establish them |

## Verification and limits

[`tests/test_parser_framing_history.py`](../tests/test_parser_framing_history.py)
contains 15 artifact-free synthetic checks: every length 7..1023 and every
last-nonzero payload position, short/zero underread detection, exact negative
post-trim count without copying, framing/AV1 extents, serializer envelope and
signed wrap, 1023/1024/1025 boundary, event cardinality, partial output, EOS,
reset footprint, suffix history and allocation arithmetic/unwind obligations.
These models transcribe cited behavior; they are **not an independent oracle**,
formal proof of all instructions, complete C interpreter or vendor harness.

Trim/signed helpers were tested against failing stubs before implementation;
red evidence is O/`red-tests.txt`. One later fixture omitted the 71-byte base
in its expected sum; corrected n=164/165/166, then focused suite passed. No
production decoding code was added. Private integrity checks and final host-test,
shell/TOML, link/diff and independent review results are retained in O. No Nix/uv
build-install matrix was run under this static-only authority. Runtime returned
bytes, fault behavior, standards compliance, loaded identity, hardware calibration,
FEL reconstruction and display correctness remain unmeasured.
