# Control producer invariants and serializer failure closure

Bead: `dovi-ko-reverse-eng-c54.18`. Checked: 2026-10-16 UTC.

## Result

**Selected initialized-path bounds are established; end-to-end failure closure
and supported-input memory safety are not.** This follows U1–U5 from the
[declared-field/direct-span ledger](control-settings-access-bounds.md), not a new
ABI reconstruction or compatibility claim.

New results:

- Configured two-video/one-graphics settings yield effective initialization
  count 1–3. Their pre-init clear fits `cp`; arbitrary count admission remains unsafe.
- The optional level-2 scratch copy uses seven **words per record**, not the
  number of records: 14 bytes under intact initialized state. Record cardinality
  is separately limited to eight; filtered index selection remains a proof gate.
- Consumption checks one selected bookkeeping entry, normally a zero sentinel,
  not exhaustion of all input buffers.
- Parser publication, finalization and serializer failure are not transactional.
  A bounded local malformed-length witness publishes one raw record with zero
  raw bytes. This is not a supported source-to-output execution witness.
- Source metadata reversal reads too few packed words for some lengths.
  Advertised lengths 71/72 refresh 69 bytes, then rewrite copies 70. Whether
  supported generator histories reach those lengths remains unproved.

No observed runtime defect, exploitability, playback or universal bounds pass is
claimed. [Mainline port-planning NO-GO](mainline-integration-feasibility.md) remains.

## Evidence and boundary

Recovery read only `bd show dovi-ko-reverse-eng-c54.17`,
`bd show dovi-ko-reverse-eng-c54.18` and referenced artifact chains; no prior transcript
or other Bead history. Same-session peer findings were checked against primary
source/instructions. No acquisition, build, install, compiler/vendor execution,
module load, device access, mount, shim, deployment or push occurred.

Pins remain Linux `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`, rc1
`75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af`, common_drivers
`4dbe1c27ae176fde4c1cbef7506618fd7f62b976`, module SHA-256
`f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`.
The [rc1 identity report](rc1-release-container-evidence.md) keeps on-disk,
user-reported loaded-name and resident-byte evidence distinct. None changes the
static reachability verdict here.

Evidence keys retain the preceding ledger's meanings:

| Key | Retained primary evidence |
| --- | --- |
| A | `artifacts/dovi-ko-reverse-eng-c54.2/oracle/module-disassembly.txt` |
| B | `artifacts/8wj/module/5.15_2.6_dovi_patched_fix_fel.ko`, 471896 bytes |
| R | `artifacts/8wj/evidence/elf-inventory/readelf.txt` |
| S / H | [amdv.c](https://raw.githubusercontent.com/CoreELEC/common_drivers/4dbe1c27ae176fde4c1cbef7506618fd7f62b976/drivers/media/enhancement/amdolby_vision/amdv.c) / [amdv.h](https://raw.githubusercontent.com/CoreELEC/common_drivers/4dbe1c27ae176fde4c1cbef7506618fd7f62b976/drivers/media/enhancement/amdolby_vision/amdv.h); `artifacts/dovi-ko-reverse-eng-c54.1/oracle/rc1-c-drivers__media__enhancement__amdolby_vision__amdv.{c,h}.body` |
| D | [dolby_vision.h](https://raw.githubusercontent.com/CoreELEC/common_drivers/4dbe1c27ae176fde4c1cbef7506618fd7f62b976/include/linux/amlogic/media/amdolbyvision/dolby_vision.h); `artifacts/dovi-ko-reverse-eng-c54.2/oracle/C-include__linux__amlogic__media__amdolbyvision__dolby_vision.h.body` |

A coordinates are hexadecimal ELF `.text` offsets, file base `0x28000`.
Source line numbers, counts, sizes and indices are decimal unless prefixed `0x`.
`C` denotes outer `cp`; `Q` denotes DM context normally at `C+0x8fe0`; `M`
denotes one parsed metadata record. These are inferred pointer relationships,
not a compiler-verified structure declaration.

Private evidence root **O**: `artifacts/dovi-ko-reverse-eng-c54.18/oracle/`.
`check_invariants.py`, `invariant-checks.json`, `peer-{0,1,2}.{json,md}`,
`independent-review.json` and `verification.md` retain assertions, provenance,
review and limits. Original c54.7 oracle files were not overwritten. REA tools
and CLI were unavailable; findings use retained static evidence, not REA IDs.

## U1: configured admission, indexing and progress

### Initialization count

H:438–440 and S:14918–14923 configure `num_input=3`, `num_video=2`; reset uses a
separate object with count zero. S:10899–10907 clears the two video validity and
composer/metadata pointer/count pairs before population. S:11130–11134 forces
validity `(1,0)` when multi-core is disabled and always marks graphics valid.

A:3bb4,3bfc–3c2c,3cd4–3d04 computes:

```text
g = u32(num_input - num_video)
v = 2 if multi_core && valid[0] && valid[1], else bool(valid[0] || valid[1])
n = u32(g + v)
clear(n) = 0x2cd0 + zero_extend32(0x1f938 + 6340*n)
```

| Configured video validity | Effective n | Clear bytes |
| --- | ---: | ---: |
| Neither, multi-core enabled | 1 | 147148 |
| One, including forced single-core `(1,0)` | 2 | 153488 |
| Both, multi-core enabled | 3 | 159828 |

All fit `cp`'s 166168 bytes (R:4450). The ordering defect remains for arbitrary
counts: clear at A:3d98 precedes signed `n>4` rejection at A:2c4; n=5 requests
172508 bytes. This does **not** show configured source supplies n=5.

Validity is not data admission: S:10966–10968 sets it before `dv_inst_valid`.
Control entry does not initialize all retained fields. Graphics mode/format and
pointers come from earlier parser-tail setup, S:10737–10750. Initialization order,
frame-ID coherence, concurrent mutation and other translation units writing the
exported settings objects (H:815–816) are prerequisites, not proved here.
Normal primary selection restricts values to 0/1 (S:13116–13179), but debug setter
S:16063–16067 does not. Effective primary zero in A:3cf0–3d18 does not sanitize
the raw primary reread at A:4b30–4b40.

### Original slot versus packed slot

Internal records pack valid slots (A:3f90–3fc4,4550–4598). Composer and metadata
scratch do not: destinations remain `base+1800*i` and `base+4096*i` for original
slot i (A:45f0–4614,464c–4664). Actual capacities are 3600 and 8192 bytes.

Initialized default SDR graphics has NULL composer/metadata, excluding slot2
copies (S:243,10737–10750). Mode2 itself excludes **only composer** at A:45d8.
DOVI graphics explicitly supplies metadata; positive slot2 metadata can write
at offset8192 before the trap at A:46e0. Source setter/file loader exists at
S:17647–17660,17688–17736, with `CONFIG_AMLOGIC_ENABLE_MEDIA_FILE` gating the
loader. Enabled build, initialized bytes and supported use are unproved; this
is source-visible conditional wiring, not an observed reachable failure.

### Consumption is not an exhaustion invariant

A:4834 assigns selector `j=completed original-slot index`. Debug bit2 clear
preserves it; debug logging instead selects packed valid count at
A:4fbc,5098,50d0. A:4f48–4f88 repeats only when:

```text
metadata_total[j] != metadata_consumed[j]
AND (composer_pointer[j] == NULL OR composer_total[j] != composer_consumed[j])
```

For stable counts 1–3 with debug bit2 clear, `j=num_input` selects an unstaged
zero entry initialized at A:3b24–3b40. Equality stops after one pass, even with
unconsumed data in earlier slots. Debug selection is also not a scan over all
original valid slots. Equality of either applicable count can stop the loop;
overshoot is not equality. No all-buffer progress/termination contract follows.

## U2: input extents and VSEM

A composer copy requires a live source span `[consumed,consumed+1800)` on each
actual copy, not merely positive total size. The source allocation is 8196 bytes
(D:46; S:2443–2452), but allocation does not establish published chunk size.
Metadata requires a complete 71-byte prefix, each five-byte TLV header and its
nonnegative payload within source extent and one 4096-byte scratch slot.
A:470c–4740 can decode old destination bytes when fewer than five source bytes
remain; A:47a0–47c8 uses a signed payload length. Neither is a framing validator.

S:11043–11062 suppresses sizes for NULL/non-DOVI sources. Unresolved producers
are `multi_mp_process` at S:6037–6043/6251–6257, preparsed-frame copies at
S:9664–9678, backup totals at S:6390–6401, and HDMI auxiliary sizes. Post-call
capacity checks cannot establish that the producing call already respected its
destination. Parser-producer closure belongs with c54.10; no history was reopened.

### VSEM arithmetic and source/module mismatch

Module A:9cc–ae8 receives no source size. With embedded BE16 length L from
bytes8/9 it first copies source `[3,31)` to destination `[0,28)`, sets progress21,
and inspects continuation flag at32 even if the first packet already has LAST.
For continuation k≥1, old progress is `21+28*(k-1)`, payload starts `31*k+3`.
LAST copies `u32(L-progress)` without clamping; no-LAST copies28 before testing
length/capacity. CRC reads `[13,13+u32(L-6))`; L=6 explicitly errors after copying.

| Immediate continuation LAST | Copy bytes | CRC bytes |
| --- | ---: | ---: |
| L=6 | 4294967281 | 0, forced error |
| L=20 | 4294967295 | 14 |
| L=21 | 0 | 15 |
| L=49 | 28 | 43 |
| L=50 | 29 | 44 |

No-LAST logging at A:ac8–ad8 continues into CRC; it is not forced rejection.
For L=3689, raw read endpoint is4092; for L=3690 it is4123. For L=4089,
145 continuation copies write through endpoint4088, while CRC ends at4096:
eight scanned bytes are not freshly assembled by this invocation. These are
attempted-span arithmetic, not executed unsafe copies or CRC acceptance witnesses.

Source `vsem_check` (S:7565–7623) rejects outside 6..4089 and clamps LAST to
0..28; module does neither. Source numeric admission still includes6..20.
Source checker also lacks raw extent and continues from missing-LAST logs to CRC.
S:9973–9976 copies `vf->emp.size*31` into4096 bytes without a local packet-count
check; whole-packet containment requires at most132 packets. Source size later
survives at S:10681–10682/11081–11082 but A:4810–4824 retains only the pointer
and A:20fc drops size at unpack. Receiver guarantees, CRC acceptance and alternate
VSIF carrier S:10028–10031/10085–10094 remain exact gates.

## U3: state producers and serializer publication

### Initialized level-2 width, cardinality and source indexing

`init_cp` establishes metadata records at C+0x84f0/0x87ac/0x8a68/0x8d24 and
Q=C+0x8fe0 (A:308–398), then invokes `InitDm` and per-record `InitMdsExt`
(A:408–460). The wider InitDmCfg/InitDmKs/math chain is not wholly verified.
`InitMdsExt:6348–6360` stores kind2 at M+0x84, width7 at M+0x88 and count0 at
M+0x8c. `ParseMds:68f8–6980` admits eight level-2 records, skipping a ninth;
each occupies14 bytes, `[M+0x90,M+0x100)` for all eight.

`Commit2DmKs:bf8c–bfa8` copies0x2bc bytes into `Q+0x90c+i*0x2c8`; admitted
normal indices1..4 end no later than Q+0x16e8. `GenerateOutputMd:8054–8128`
loads width from cached M+0x88, doubles it, and optionally copies into the
14-byte initialized scratch `[SP+0x68,SP+0x76)`. Thus **width7 gives exactly14**,
subject to intact initialized record/pointer provenance. The earlier ledger's
unspecified “internal count” must not be read as trim-record cardinality.

Source address is `M+0x90+14*selected_index` (A:80f0–80f4). Filtered selection
still needs `BuildLumaXInfo:aa24–aa34,ab6c–ab80` →
`FindTrimIdxUsed:9ad4–9c24` closure: a no-candidate path publishes last-index−1.
Width containment does not prove a selected source record exists or is fresh.

### Raw append state and a bounded local counterexample

Let `a=S32[Q+0x16e8]`, `r=U8[Q+0x16ec]`; raw storage begins Q+0x16ed.
Full-A literal-offset search finds three W32 stores to +0x16e8:
`InitDm:54ec`, `ParseMds:63d8`, `ParseMds:68ec`. This is not alias-write closure.
Init zeros a/r; parser resets them only for the selected primary, **before**
length admission (A:63c0–63e0). Unknown primary TLVs use A:6880–68f4:

```text
delta = S32(payload_length + 5)
reject if S32(a + delta) > 4096; trap if unsigned(a) > 4096
copy delta bytes; then publish a += delta, r = u8(r + 1)
```

For well-framed nonnegative lengths and intact state, primary reset plus this
transition preserves `0<=a<=4096`. Source raw storage ends at Q+0x26ed.
That conditional invariant excludes the earlier `a=-1` witness; it is not a
proof all producers or bulk/aliased writes preserve the premise.

A local admitted 76-byte input with fixed header, count1 and type0 header
`ff ff ff fb 00` has payload length−5. A:674c admits remaining0−(−5)=5;
delta becomes0; `MemCpyByte` performs no data access; a/r become0/1; cursor
returns to71; A:73f8 returns71. Lengths−4..−1 instead retain1..4 header bytes.
This demonstrates parser-local framing failure without an unsafe copy.
**It does not produce a negative a or establish source-to-parser reachability:**
the earlier staging copy at A:47c8 treats negative payload length differently.

### Failure is not rollback; success is not completeness

| Stage | Actual publication / failure relation |
| --- | --- |
| ParseMds | Metadata-valid bit set at6670–6678 before extension completion; raw prefix published at68ec/68f0. A later missing record returns−1 without rollback. |
| commit_reg | A:20d8–20e0 ignores parser return and continues toward Commit2DmKs. Finalization call2588 is not gated by accumulated commit status. |
| CommitFinalized | A:e518 sets Q+4 valid before copying configuration `[Q+8,Q+0x900)`; no append validation here. |
| GetMdsOutput | A:7490–7494 checks Q+4, not parser success or framing consistency. |
| GenerateOutputMd | Internal count reset7d70 is not destination byte70 reset. Failure94ac can retain old count and partial new bytes. At80d4, four length bytes are written even when remaining=4;80d8 then fails. Count publishes only at953c–9544. |
| Raw append | Normal mode fails if bytes exceed remaining; compact mode can omit raw bytes and still publish success (94fc–9500). Added raw/generated record count is narrowed to U8 at9534, without aggregate overflow check. |

Two safe synthetic histories: one valid zero-payload raw record followed by a
missing declared record leaves a/r=5/1 with return−1; 255 zero-payload raw
records use1275 bytes, but adding one generated record wraps published count to0.
The latter is an aggregate arithmetic obligation, not a proved legal generator
state. `a=-1` still creates the huge sign-extended copy condition at9514 if reached;
no normally completing supported producer for that value was established.

## U4: framing joined to consumers, not a total pass

Successful bounded writes are insufficient unless returned extent N, published
count and actual records agree. Required relation: N≥71; every count-selected
header and payload contained in `[0,N)`; nonnegative signed lengths; sufficient
payload minima; no wrap; current invocation's bytes. These conditions must hold
for both generated records and retained raw records.

| Consumer / anchor | Producer relation still needed |
| --- | --- |
| Packet helper f9c–1000, cap2048 | Last type11 needs≥4 bytes; count traversal must fit actual N, not merely2048. |
| ext_md 4d68–4ecc, physical509 bytes | Count is read even after N=−1; header predicate admits505–507; signed copy minima do not bound negative source lengths. Valid producer framing would exclude these cases. |
| HDR helper 6b4–740 | Selected type6 needs≥8 bytes and contained traversal. |
| Callback 3624–36a8 | First type11 needs≥4 bytes; partial/error parser state cannot certify it. |
| Auxiliary 2668–26c8 | Last type255 needs≥3 bytes; destination field width is not source framing. |
| Raw core3 350c→3544→390c–3940 | N must be1..509 before unsigned interpretation. N=−1 conditionally reads335 bytes beyond caller's509-byte local buffer; valid-input occurrence remains unproved. |
| Source rewrite | Retained original count/TLV tail must agree with generated prefix, source extent and frame; see U5. |

The local a/r=0/1 state above would add one published output record but zero
bytes if raw-append gates are reached. This connects parser framing to generator
count inconsistency without asserting those gates are reached by that input.
Synthetic framing checks reject missing payloads, undersized type11 and negative
length encodings; they are **test obligations, not validation implemented in the
vendor module**.

Next parser producer is A:28b70 → `dm_rpu_payload_2_byte_sequence:1db64–1e72c`.
Its initial capacity71 guard and generic extension length/copy branch
A:1dfec–1e064 are not a full grammar proof. Its producers, failure/count handling,
recognized record cardinalities and alternate source carriers must be joined to
A:4668–47dc → ParseMds. A positive local cap cannot replace that work.

## U5: source rewrite extents, packing and status order

Source scratch capacities are reverse512 and combined1024 bytes
(S:10779–10782; D:45). Declared core output holds512 u32 words (2048 bytes,
H:268–271). With positive original source length O≤1024, packing requires
`T(O)=1+ceil((O-1)/4)≤257` words, fitting the declared output. This does not prove
hardware accepts257 words or that the input is live/readable for O bytes.

`reverse_dv_meta` (S:10784–10814) extracts advertised byte length B, reads
`ceil(B/4)` words, emits one byte for word0 and four for every later word, then
returns **B**, not bytes emitted. For admitted positive B:

```text
D(B) = ceil(B/4)                 // words read; checked <=128 and <=in->size
R(B) = 1 + 4*(D(B)-1)            // bytes refreshed, at most509
T(B) = 1 + ceil((B-1)/4)         // actual packed words needed
```

| B | Packed words T | Read words D | Refreshed bytes R |
| ---: | ---: | ---: | ---: |
| 71 | 19 | 18 | 69 |
| 72 | 19 | 18 | 69 |
| 73 | 19 | 19 | 73 |
| 508 | 128 | 127 | 505 |
| 509 | 128 | 128 | 509 |
| 512 | 129 | 128 | 509 |

`source_meta_copy` checks pointers, O≥71 and nonzero reverse return, but not
O≤1024 or R≥70 (S:10824–10849). It copies reverse prefix `[0,70)` plus original
`[70,O)`, then repacks **O bytes**. Current fresh-prefix condition is B≥73;
B=71/72 leaves copied byte69 from static scratch's earlier/zero state. Signed
`in_md_size` becomes `size_t` at entry, so a negative value bypasses the unsigned
minimum. Neither negative size nor B=71/72 is claimed supported-path reachable.

Rewrite follows the first callback in the non-HDMI branch, before final status
handling (S:11155–11161,11221–11253). Its gate uses input0 format, not validity,
selected primary or `flag>=0`. The later −2 retry changes input0 to SDR and
calls control again without repeating rewrite. Rewrite returns void; ignored
`prepare_dv_meta` result cannot alter callback status. Thus module word bounds
alone do not establish final source-rewritten data or freshness.

## Remaining gates and disposition

This bounded research task supplies conditional invariants and exact unresolved
paths for every U1–U5 edge, **not universal producer/serializer closure**.
Reconciliation c54.5 must preserve these gates:

| Edge | Exact next evidence |
| --- | --- |
| U1 | Registration/parser-tail-before-control order; exported-settings writers; frame ID and packed/raw primary coherence; supported debug/DOVI-graphics configuration. |
| U2 | `multi_mp_process`, preparsed-frame and backup count provenance; receiver `vf->emp.size`, LAST/length/CRC guarantees; alternate VSIF carrier. Require source extents before copies, not post-call totals alone. |
| U3 | Alias/bulk-write closure around Q, including `ConsolidateInput:c3a4` reached atbb38/c01c; selected-index no-candidate paths; whole init/math chain; legal aggregate generated/raw cardinalities and error histories. |
| U4 | `dm_rpu_payload_2_byte_sequence` producers and failure publication through staging, ParseMds, generation and every consumer above; supported configuration that either excludes or realizes raw-core3 N=−1. |
| U5 | Signed source size71..1024 before widening; actual successful generator length set/fresh word extent before reverse; valid combined TLV tail and frame association; post-rewrite hardware word limit. |

Lifetime/reset/shared-global exclusion stays with c54.9, parser producers with
c54.10, final display consumption with c54.14/c54.19. No broad history recovery
or runtime authority is inherited. No workaround, admission bypass or shim is
proposed; public source does not grant a vendor-binary license.

## Verification and exclusions

`O/check_invariants.py` freshly matches **11082 instruction words** in selected
ranges to B, rechecks original source/disassembly/provenance hashes and parser
jump-table targets. This establishes retained-byte integrity, not independent
decoding or semantic coverage of every matched instruction.

Executable bounded checks cover configured counts, selected-entry progress,
VSEM attempted extents, primary raw-parser prefix/failure histories, compact
omission/count publication, consumer framing, and reverse sizes1..512 with
sentinel-filled synthetic scratch. No unsafe copy or vendor instruction executes.
Private worksheets remain reproducible local evidence; only authored reports
and navigation links are committed. Product code, tests, fixtures, config,
exports and dependencies remain unchanged.

Offline project tests and documentation/shell/TOML/diff checks are separate from
these assertions. Review and final command results are retained in O. Full
Nix/uv build-install matrix, compiled ABI, complete legal-producer reachability,
concurrency, loaded bytes and hardware behavior remain **NOT VERIFIED**.
