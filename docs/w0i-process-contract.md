# Bounded DOVI metadata-process contract

Bead: `dovi-ko-reverse-eng-w0i`. Static analysis: 2026-10-13 UTC.
Inputs: [acquisition](8wj-acquisition.md), [image/ABI](lrs-image-abi.md),
[lifecycle](4mk-parser-lifecycle.md). This report covers the ordinary
`DV_TYPE_DOVI = 0` multi-parser path, not ATSC/VUI or control-path algorithms.

## Result and evidence boundary

**Follow-up:** [rc1 framing/history contract](parser-framing-history-contract.md),
`c54.10`, supplies sufficient local scan/copy preconditions, conditional serializer
bounds and reset/history witnesses. Fresh ordinary-DOVI-only history has at most
one decoder event per call: four/five-event and success-then-error examples below
are generic arithmetic/mixed-history probes, not reachable sequences proved for
that restricted route. Complete input/producer-history safety remains open.

The wrapper strips five framing bytes, trims trailing zeros, then pushes data
into its decoder and drains events. Output-length pointers are **outputs, not
capacities**. The callback uses fixed bounds: 8,192 composer bytes and 1,024
metadata bytes. Pinned caller buffers are 8,196 and 1,024 bytes respectively;
the caller rejects metadata exactly filling its buffer, after the write.
Errors do not imply unchanged buffers or rolled-back decoder state.

Two trailing-zero scans lack a lower-bound check against their input start.
Malformed caller input can make the inner trim produce -1, sign-extended into
`memcpy` count `0xffffffffffffffff`. Short/all-zero input is not safely rejected.
These are static instruction observations, not observed faults or exploitability
claims. No target execution, loading, mounting, flashing, download, replacement C
or remote mutation occurred. The two CRC differences and absent HW5 slot `0x60`
remain unresolved; this is not safe-loading or Dolby Vision/FEL correctness proof.

Evidence under ignored `artifacts/w0i/`:

- `evidence/process-disassembly.txt`: complete `dv_md_parser_process` body.
- `evidence/decoder-disassembly.txt`: complete push/get-output/last-output bodies.
- `evidence/process-buffer-disassembly.txt`: captured downstream decoder body;
  only its entry boundary is used here, not a complete algorithm analysis.
- `evidence/source-verification.txt`: three source members match pinned archive.
- `evidence/verify-static.py`, `static-checks.txt`: fixed instruction-byte and
  bounded arithmetic assertions, not vendor execution or an independent oracle.
- `derived-manifest.json`: input/output hashes, exact commands, tool versions.

Reused primary evidence: `artifacts/lrs/evidence/parser-disassembly.txt`,
`artifacts/4mk/evidence/helpers-disassembly.txt`, and pinned common_drivers
`8a89a9aae1cb7c7993cc20b943491af435b31801`. Source line references below use
`drivers/media/enhancement/amdolby_vision/amdv.c` unless another file is named.
REA overview/snapshot identity remains Evidence
`ev_34a1d5059dd6ad96dc8c9d3fd8ff53d198af4c60f14d232a1930c299efe15f0a`;
no new REA dossier or live session was needed. LLVM 21.1.8 decoded original
module SHA-256 `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`.

All instruction addresses are ELF `.text` offsets; file offset adds `0x28000`,
prior Ghidra address adds `0x15b000`. Define `C` as wrapper context,
`P = *(C+0x760)` and `D = *(P+0x38) = P+0x70` for a live initialized context.

## Wrapper: arguments, framing and publication

`metadata_parser_process` is `0x28ce4–0x28ef4`. Pinned `amdv.h:1131–1135`
declares nine arguments:

| ABI location | Argument and observed use |
| --- | --- |
| `x0` | `ctx`; only explicit wrapper null guard |
| `x1`, `w2` | borrowed `src_rpu`, signed `rpu_len` |
| `x3`, `x4` | borrowed composer destination and writable `int *comp_len` |
| `x5`, `x6` | borrowed metadata destination and writable `int *md_len` |
| `w7` | `bool src_eos`; wrapper passes low bit |
| entry stack | `input_format`; loaded at `0x28d14` |

At `0x28d10`, NULL context logs and returns -1 without touching caller lengths.
Otherwise the wrapper zeros both internal u32 counts (`C+0x768/+0x76c`), saves
source and destinations at `C+0/+8/+0x10`, and selects format. The unsigned
`format-1 < 2` test sends formats 1 and 2 elsewhere; format 0 and other values
use the ordinary branch. This dispatch is not an enum validity check.
No source, destination, length-pointer or minimum-length guard appears here.
No incoming `*comp_len` or `*md_len` is read.

### Trailing-zero arithmetic

At `0x28db4–0x28de8`, for small nonnegative `N = rpu_len` without signed
32-bit overflow:

1. Start candidate index `N-1`; stop before reading index `N-64`.
2. Read backwards until a nonzero byte, at most 63 byte reads.
3. Let `T` be retained outer length. If the first nonzero is preceded by `z`
   trailing zeros, `0 <= z <= 62`, then `T = N-z`. If all 63 inspected bytes
   are zero, `T = N-63`.
4. Call inner process at `0x28e08` with
   `(P, 0, NULL, src+5, T-5, eos & 1, &local_flags)`.

The first five bytes are skipped, **not validated as a start code**. For `N<63`,
an all-zero region can scan before `src`; `N=0` first attempts `src[-1]`.
For `N<5`, even a nonzero final byte can produce negative `T-5`. A negative
length is rejected deeper, but the wrapper error logger still reads `src[5]`
and `src[6]` (`0x28ec0/+4`). Thus deeper rejection does not make short input
safe. Large, negative and overflowing lengths are outside the bounded arithmetic
formula and must not be silently converted into valid test vectors.

`local_flags` starts at zero (`0x28d0c`). Inner return zero publishes internal
counts at `0x28e14–0x28e20` and returns that flag word. Nonzero inner return
logs, returns -1, and skips caller length stores. Callback writes and decoder
mutations may already have happened. NULL output pointers can fault on success
or callback copy; supplying smaller buffers does not reduce fixed limits.

## Direct process: selected state path and errors

`dv_md_parser_process` is `0x19038–0x19364`, taking arena, flags, optional
timestamp, payload pointer, signed length, EOS and a writable flag-word pointer.
`0x1906c–0x19078` returns 2 for NULL arena, 1 for an uninitialized arena byte,
without updating output flags. An initialized arena is otherwise trusted.
The wrapper passes flags zero and timestamp NULL, skipping timestamp changes
at `0x19088–0x190a8`.

The copied config gives `P+0x2c == 0` and `D+0x30 == 1`:
`dv_md_parser_init:0x18c10–0x18c30`, decoder init `0x1ec9c–0x1ecd8` and
wrapper config in the lifecycle evidence establish both. They are different
fields: the first selects **push/get-output**, the second selects the
**already-framed buffer copy** within push. Do not mistake the direct
`rpu_decoder_process_buffer` branch at `0x190b8` for this wrapper's route.

Selected route:

- `0x19130–0x19148`: call `rpu_decoder_push_data(D,payload,length,eos)`;
  nonzero return becomes last error `P+0x18` and is returned after flag update.
  No error event is emitted on this immediate push failure.
- `0x19240–0x19260`: repeatedly request decoder output, clearing three pointer
  locals before each request. Positive result emits event 0 with header,
  composer and metadata pointers plus lengths/status. Callback has a void
  signature, corroborated by its CFI type relocation; its logging does not
  return a process error.
- `0x19288–0x19290`: -21 or -20 ends drain without an error event. Any other
  nonpositive result stores last error and emits event 1, then continues the
  drain. `w21` retains that error across later successful events. Event count
  and termination for arbitrary malformed decoder state are not proved here.
- `0x19190–0x191ac`: normal selected-route exit updates caller word as
  `(old_word & ~1) | byte_at(D+0x316e0)`, then returns saved status. The byte is
  not masked to one bit here. Its semantic meaning/range is not established.
  Outer wrapper returns this word only if saved status is zero.

The unused nonzero-`P+0x2c` branch processes one buffer directly, emitting event
0 for positive result and returning zero, or event 1 and its nonpositive status.
Other configs are not supported by this report's input/capacity conclusions.

### Push boundary and EOS

`rpu_decoder_push_data` (`0x1f53c`) rejects NULL `D`, negative length, or
NULL payload with nonzero length using -7 (`0x1f554–0x1f564`). Zero length
skips the copy. Nonzero EOS sets `D+0x28=1`; EOS false does **not** clear it
(`0x1f570–0x1f578`). The fixed-config reset branch (`0x1f0bc–0x1f120`)
clears indices/lengths but does not write `D+0x28`. Reset/state history therefore
belongs in any oracle; reset must not be assumed equivalent to fresh init.

For fixed `D+0x30==1`, `0x1f588–0x1f5b8` performs another backwards zero scan,
with **no lower-bound test at all**, then copies the retained bytes to
`*(D+0x10) + write_index*4096` and records their length in `*(D+0x18)`.
No 4096-byte capacity check is on this branch; checks in the other framing
state machine do not protect it. Pinned caller's maximum 1,023 outer bytes
bounds the incoming length, **not the post-trim copy count**. All-zero positive
payload can read before its own start; a nonzero framing byte at outer `src[4]`
may stop that scan with zero retained payload. Earlier nonzero bytes can instead
produce a negative count, sign-extended into the 64-bit `memcpy` size. The
negative-input check ran before trimming and does not guard this new value.

Concrete caller-constructible arithmetic: HEVC record size 98, `p[1]=1`, all
remaining copied bytes zero produces `N=100`, `src[3]=1`, `src[4..99]=0`.
Outer scan reads indices 99 through 37, retaining 37; inner gets `(src+5,32)`.
Inner scan reads outer indices 36 through 3, finishes with `w21=-1`, then
`0x1f5a0` sign-extends it to `x2=0xffffffffffffffff` before `memcpy` at
`0x1f5ac`. All scan reads in this example are inside the outer framing buffer;
no assumptions about pre-buffer memory are needed. This establishes dangerous
call arguments, not observed corruption or exploitability. Reset does not clear
the entire byte storage.

`rpu_decoder_get_output:0x2001c–0x200c8` consults queue lengths and EOS. Empty
queue with EOS false returns -20; with EOS true returns -21. Both terminate
the direct drain normally. When a buffer exists, it calls
`rpu_decoder_process_buffer` at `0x20094`, clears that queue length and advances
the read index. The downstream entry calls `bitstream_init` and
`rpu_header_read` at `0x1fa74/+8`; complete bitstream bounds, valid-RPU minimum,
profile grammar and error codes require the next bounded investigation.

## Event callback: fixed output limits and partial results

`md_parser_evt_handler_cb` is `0x28a6c–0x28c18`. It increments shared
`frame_nr` before examining event kind. Event 1 reads/logs last error; other
nonzero kinds do no output work. Event 0:

| Addresses | Action / limit |
| --- | --- |
| `0x28acc–0x28af4` | Clear 1,800 bytes at `C+0x18`, convert composer into it |
| `0x28af8–0x28b0c` | Validate composer using shared counter, optional NULL pointer and literal argument 7; nonzero result logs and stops this event |
| `0x28b10–0x28b30` | Reject unsigned composer count >=6,393; otherwise copy 1,800 bytes to destination+count |
| `0x28b34–0x28b54` | Increment composer count **before** metadata validation; failure leaves composer output intact |
| `0x28b58–0x28b74` | Serialize metadata into owned scratch with local length initially `0x10442` (66,626); error logs and stops event |
| `0x28b78–0x28bac` | Signed compare rejects metadata count > `1024 - serialized_length`; otherwise copy and increment metadata count |

With nonnegative valid serialized lengths and counts, composer copy ends no
later than byte 8,192 and metadata copy no later than byte 1,024. Serializer
length sign/range is a required dependency, not a property proved by the outer
signed comparison. Negative/overflowing serializer lengths are not proven safe;
serializer internals are deferred.

Starting from zero with 1,800-byte increments, four successful composer copies
produce 7,200 bytes; a fifth is rejected. Arbitrary old-count edges 6,392/6,393
are arithmetic probes, **not reachable fresh-context vectors**. Composer
limit failure skips metadata; metadata validation/serialization/limit failure
can leave a composer-only event. Callback failures do not roll back previous
events or update `P+0x18` through a visible callback store. Direct process may
therefore report success with partial/no outputs, independently of decoder errors.

Caller buffers remain borrowed. Selected push copies payload into owned arena
storage before decoding; callbacks copy output during the call. Wrapper retains
borrowed addresses in `C` afterward without freeing or clearing them. No async
work is scheduled by the inspected bodies; do not turn this into a global
lifetime proof. Concurrent calls on one context would overwrite these addresses
and counts. RCU protects lifetime, not serialization or shared `frame_nr`.

## Pinned caller framing and capacities

`parse_sei_and_meta_ext_v2` (`amdv.c:5850–6086`) uses stack `meta_buf[1024]`.
Dispatch selects it when `multi_dv_mode` is true (`6331–6333`); the module's
multi callback is called at `6035–6043` with EOS **true** and format **0**.
The other multi call at `6250` belongs to ATSC/DVB and is excluded here.

Ordinary auxiliary records contain four size bytes and four type bytes. The
loop requires more than eight remaining bytes and rejects size zero or size
larger than remaining auxiliary storage (`5887–5902`). DV type resets both total
output lengths to zero, processes one DV record, then breaks. It does not
accumulate several ordinary DV records into offset destinations in this path.

- **HEVC / fallback branch (`5958–5966`):** clamp record size to 1,021; write
  three zero bytes, copy `size-1` bytes from `p+1` to `meta_buf+3`, pass
  `N=size+2` (maximum 1,023). Thus wrapper payload starts at original `p+3`.
  Minimum admitted size 1 yields `N=3`, not a safe parser minimum. The copied
  prefix bytes are not validated here. Nonmatching AV1 signature falls through
  this same branch; it is not evidence of HEVC bitstream validity.
- **Matching AV1 (`5909–5956`):** write `00 00 00 01 19`, derive payload length
  from packed fields (0–255 or 256–511), repack into `meta_buf+5`, then pass
  payload length+5 (maximum 516). The large branch rejects a separate exceed
  bit. Header reads reach `p[12]` without a record-minimum check. Payload extent
  checks use end of the entire auxiliary buffer, not end of the current record;
  a short declared record may consume following-record bytes. No execution or
  exploitability claim is made.

`include/linux/amlogic/media/amdolbyvision/dolby_vision.h:45–49` defines
`MD_BUF_SIZE=1024`, `COMP_BUF_SIZE=8196`, DV/AV1 type constants. Instance
allocations at `amdv.c:2440–2452` use those sizes. `6350–6415` selects the
next instance buffer and keeps previous totals/current selection on failure.
The exported caller accepts pointers without explicit capacity arguments;
external callers must independently provide the expected storage.

Before invoking parser, local output counts are zero; RCU spans context lookup
and callback. A vanished context contributes zero output. Negative wrapper
return sets caller result 3 and increments error count. Nonnegative return
accepts each total only when **strictly less** than its buffer size, otherwise
returns 2 for overflow. Return word exactly 1 sets `*ret_flags=1`; other values
do not clear it. These post-copy checks (`6047–6075`) do not prevent writes.
Exact 1,024-byte metadata fits module copy but is rejected by caller. A callback
metadata failure after composer copy may instead produce caller result 0 with
nonzero composer length and zero metadata length. Subsequent video behavior is
outside this evidence boundary.

## First bounded vector matrix

All rows below are **static expectations**, with vendor runtime result
**unmeasured**. Synthetic arithmetic checks establish only stated calculations.
No copyrighted media vector was acquired or generated. Fault-oriented cases
must remain static until a separately approved isolated execution environment.

| Case / controlled state | Static expectation | Missing oracle evidence |
| --- | --- | --- |
| NULL outer context, sentinel lengths | -1; lengths unchanged | Observed call/log behavior |
| NULL/uninitialized direct arena | 2 / 1; flags unchanged | Direct ABI harness, not outer context fabrication |
| `N=0`, or short all-zero source | Wrapper can read before source | Guarded-memory trace; no safe-error assertion |
| Synthetic wrapper-only `N=3`, last byte nonzero | Inner length -2; push -7; outer error log reads bytes 5/6 | Guarded trace; not produced by pinned framing caller |
| Caller HEVC size 1 | `N=3`, exactly three zero bytes; outer scan reaches index -1 | Guarded trace; no deterministic deeper error asserted |
| `N=5`, last byte nonzero, fresh empty decoder | Inner length 0; no push copy; empty drain terminal -20/-21 according to EOS | Returned decoder flag byte and sequence observation |
| `N=7`, no trailing zeros | Inner `(src+5,2)` | Not a proven valid RPU; actual parser result unknown |
| `N=100`, trailing zeros 0/1/62/63/64 | Lengths passed inward 95/94/33/32/32; 64-zero case reaches second trim | Content-valid variants, decoded outputs |
| Positive retained payload all zero | Inner trim reads before payload start; may produce negative copy length | Trace showing extent and surrounding-prefix effect |
| HEVC size 98, `p[1]=1`, remaining copied bytes zero | `N=100`; outer inner-length 32; inner retained count -1; `memcpy` size `2^64-1` | Static-only dangerous-argument fixture; no actual copy performed |
| HEVC record size 1/1021/1022 | Outer lengths 3/1023/1023 due to clamp | Valid framing; truncation/error behavior |
| AV1 packed length 0/255/256/511 | Outer lengths 5/260/261/516 | Independently verified repacking and valid content |
| Short AV1 record plus adjacent bytes | Header/extent checks are not record-local | Guarded caller framing fixture |
| Fresh context EOS false/true; then true→false; reset | True latches EOS; false does not clear it; empty drain -20/-21 | Measured state-sequence trace and output flags |
| Four/five successful event-0 composer validations | 7200 bytes; fifth rejected without metadata work | Inputs that actually produce those event counts; possibly unreachable here |
| Metadata cumulative size 1023/1024/1025, valid serializer lengths | Module accepts first two; caller rejects 1024; module rejects 1025 | Reachable serialized fixtures and exact byte oracle |
| Composer success then metadata validation/serialization failure | Composer bytes/count may survive; callback does not itself fail process | Real fault-inducing content and per-event trace |
| Decoder error after successful event | Outer -1; caller lengths unmodified despite possible writes | Full output/canary and state trace |
| Raw composer count 6392/6393 | Copy ending at8192 / reject | Arithmetic-only, not a normal API-reachable input |

An independent oracle must supply lawful, provenance-hashed input bytes;
initial/reset state and exact call order; EOS/framing; expected return, lengths,
output bytes, untouched-region canaries and state transitions. It must distinguish
outer wrapper, direct decoder and driver return codes. Suitable future evidence
could combine independently checked format vectors/reference decoding with
separately authorized vendor differential observations. A model transcribed from
this disassembly is **not independent**, and vendor output alone does not prove
standards compliance or video/FEL correctness.

Before execution: identify exact hardware or isolation harness, resolve relevant
ABI/CFI and length-bound hazards, approve target execution and its effects,
exclude physical-device writes, and define stop conditions/rollback. Kernel
integration and hardware/video tests remain separate gates. Never fuzz this
candidate by loading it into a live kernel under this static-analysis authority.

## Verification and next scope

All six acquired originals and referenced evidence hashes are checked. Three
source members match their archive bytes. Fixed-byte assertions bind key branch
instructions; synthetic arithmetic covers trimming and capacity edges. Review
and a fresh verifier confirmed the negative-copy-count example and corrected a
synthetic short-input row previously mislabeled caller-admitted. Their evidence
and controller disposition are retained under `evidence/`. Existing five
CRC-reader tests and project shell/Nix/locked-TOML checks do not validate metadata
decoding. No new reusable tool, dependency or C implementation is needed.

Next Bead: `dovi-ko-reverse-eng-r8x`. Trace `bitstream_init`/`rpu_header_read`
bounds and fixed-config `rpu_decoder_process_buffer` error propagation, then
narrow valid minimum/header
vectors. Preserve current oracle gap and defer payload reconstruction, serializer
internals, ATSC/VUI, loading and hardware tests.
