# Frozen candidate: isolated libdovi comparison

Bead: `dovi-ko-reverse-eng-3qp`. Comparison: 2026-10-14 UTC.
**Result: pinned libdovi accepts the unchanged private candidate; no field mismatch.**
This is one implementation comparison, not normative conformance, vendor-module
compatibility or rendered-FEL proof. Candidate rationale and independence limits
remain in the [fmw audit](fmw-candidate-audit.md).

## Identity and scope

- Library: `dolby_vision 3.4.0`, quietvoid/dovi_tool commit
  `614c816b6446dcd1dbaf433403d499a6026fbb5a`.
- Input: `fmw-centered-linear-01`, **140 bytes**, SHA-256
  `bc4b8e80a5ea0a387945735a82279aef4d4e2f8af0faea5d419faa3384fc666d`.
- Representation: unescaped RPU prefix `19` through final `80`; no NAL, start code,
  emulation prevention, vendor DOVI wrapper or storage padding.
- One successful `DoviRpu::parse_rpu` call on that input. No candidate adjustment,
  alternate RPU, writer round trip, upstream test execution or vendor execution.

Recovery used only the requested fmw/3qp Beads and referenced artifacts, not a
prior transcript. The frozen manifest pin and all 72 referenced hashes/sizes
matched before current-pointer edits. Input bytes and observer executable hashes
were unchanged after parsing.

## Observed versus inferred results

| Item | Evidence and result |
| --- | --- |
| Acceptance | Sandboxed observer exit 0; empty stderr |
| Profile / enhancement classification | Returned `dovi_profile=7`, `el_type=FEL` |
| Header, mapping, NLQ, DM | Entire serialized object matches the frozen declared-input projection; missing/extra fields and JSON scalar types are checked |
| CRC | Returned `fa8325a0`; independently recomputed using the retained author's GF(2) checker; covers bytes `[1,135)`, stored `[135,139)` |
| Input / validated slice length | Both directly reported as 140 bytes |
| Remainder | Returned `remaining=None`; presence false, bit count 0 |
| Other state | Returned `modified=false`; Debug shows `trailing_zeroes=0`, all three `mmr=None`, `cmv40_metadata=None` |
| Both ledgers | All 119 paired rows agree on values, encodings, codewords and ranges, covering 1120 bits; declared fields and actual frozen bits agree |
| Consumed position | **Not directly observed:** public parse API returns no reader cursor. Source logic implies exhaustion of this untrimmed input; no instrumentation was added |

The projection accounts for enum labels (`0` to Polynomial/LinearDeadzone),
single-piece coefficient arrays, component-major versus field-major NLQ arrays,
and individually named DM matrix entries. Parser-derived/default values are
explicit: prefix 25, denominator length 23, inactive previous-RPU ID 0 and inferred
NLQ pivot-count-minus-two 0. Zero-block CMv2.9 is present; CMv4 is absent.
No emitted header/mapping/NLQ/DM field is ignored. The comparison adapter was
written after observing output; its values came from already-frozen declarations,
not a new blind oracle.

In pinned `dovi_rpu.rs`, `parse` checks the ending and CRC, then validates fields.
`read_rpu_data` aligns, retains any excess bits, requires exactly 40 bits before
reading CRC32 and the final byte. Together with returned no-remainder/no-trailing-
zero state, this supports **source-inferred** full consumption. Ledger offsets,
the one internal alignment bit, zero outer alignment bits and the CMv4 40-versus-56
probe remain ledger/source evidence, not measured parser-position telemetry.

## Acquisition, build and containment

The original source captures were incomplete and no default Cargo cache existed.
Approval `dovi-ko-reverse-eng-5bi`, followed by explicit user preapproval, permitted
bounded public source/documentation and locked-dependency acquisition only.
44 selected source/license/lock files match Git blob identities in the pinned
commit tree. Sixteen prior derivative captures have exactly one extra terminal
newline; originals were preserved, and parsed lock/manifest TOML is identical.
No source-version drift was accepted.

26 Rust source archives match original Cargo.lock SHA-256 checksums. Archive paths,
types and sizes were checked; only ordinary files/directories were admitted with
Python's `data` extraction filter. Notices and original archives remain private.
Dependency packages include their bundled source/tests/docs; no upstream tests or
DV/media fixture corpus was run or acquired. Disabled XML/C API source and their
optional dependencies were unnecessary. Derived observer lock retains exact pinned
registry versions/checksums; only the local observer package and selected library
are local entries. Repository dependencies and shell configuration are unchanged.

Existing Nix Rust/Cargo 1.95.0 and Clang 21.1.8 built for `aarch64-apple-darwin`;
selected Nix tool roots passed store-integrity checks. Eight dependency build
scripts were inspected: compiler/version probes, target flags and private OUT_DIR
writes/cleanup. `serde_derive` is the pinned procedural macro. This is provenance
and bounded inspection, not an exhaustive dependency security audit.

A deny-default macOS sandbox was tested **before dependency build scripts or the
parser ran**. It permits selected sources/candidate read-only, 124 enumerated Nix
runtime/toolchain closure roots and required system runtime reads; writes are
limited to private build/output and probe areas (plus `/dev/null`). Lock resolution
alone additionally permits its authored Cargo.lock. Device access is limited to
null/entropy nodes; no network, Mach-service or elevation allowance was added.
Environment is allowlisted, with private HOME/CARGO_HOME/TMPDIR; build uses
`--frozen` and offline directory-vendored sources.
Thirteen probes passed, including actual-input/source write denial, outside-read/
write denial, child inheritance, symlink escape, IPv4/IPv6, Unix socket bind and
`/dev/zero` denial. These checks support this host/run boundary, not a universal
sandbox security guarantee.

Initial restricted launches aborted inside dyld. Installed platform rules explain
libignition's required read-open of `/`; adding that literal and the Cryptex cache
path, then using isolated Python with an allowed working directory, enabled probes.
A Unix-socket test initially exceeded the OS pathname limit; a short relative name
fixed the test. Failures remain recorded. Read-only doctor reported zero failures,
two warnings; no home/config repair occurred.

Browser acquisition initially rejected an archive after navigation returned before
the download event. Waiting explicitly for the event and completion within the
same approved tool succeeded; no download-policy bypass/config change occurred.
Browser-managed quotas evicted older cached screenshots; task source/metadata and
archives were copied into private evidence rather than relying on that cache.

## Evidence, checks and limits

Private root: `artifacts/dovi-ko-reverse-eng-3qp/oracle/`. `originals/` holds source
receipts, exact source and crate archives/vendor trees. `derivatives/` holds
`source-manifest.json`, `crate-manifest.json`, archive inventory, tool provenance,
profiles/probe logs, runner/seal/build records, `parse-result.json`, `observed.json`,
`expected-parsed.json`, empty comparison diffs and `comparison.json`.
The project plan is [3qp isolated comparison](../.pi/plans/2026-10-14-3qp-isolated-comparison-plan.md).
Baseline project matrix passed offline. Six focused checker tests passed after
observed red assertions, including every serialized leaf mutation, missing/extra/
type changes and ledger corruption. Runner missing-argument rejection was checked
without parsing another input. Scoped review and final matrix evidence are retained
in private verification and Beads; those gates are not inferred from parser success.

Shared implementation/model ancestry and the second author's embedded upstream-test
exposure remain disclosed; neither this parser nor source correspondence provides
an independent normative oracle. ETSI-to-modern maximum semantics remain
provisional; ISO 2013 equivalence remains unchecked. Private EU purpose does not
establish national exceptions, redistribution rights or patent clearance. No vendor
binary/license change, module load, hardware/device operation, rendering, push or
remote Git change occurred.

Next: separately scope and authorize any vendor-side ABI/state/framing comparison
or harness work, retaining logical/backing-buffer and unsafe-input limits. This
one parser result does not admit a full-wrapper corpus or authorize the next gate.
