# Static display protocol: stop, rearm and observation effects

Bead: `dovi-ko-reverse-eng-c54.19.1` (A). Checked: 2026-10-16 UTC.

**Source predicates and executable counterexamples recovered. Physical D1
DB-LATCH, D2 DB-RETIRE and D3 DB-DRAIN remain NOT VERIFIED; integration NO-GO.**
This advances [latch/retirement/drain](display-latch-retirement-drain.md), not a
replacement hardware contract. Finishing A grants no device authority.

## Scope and evidence

Recovery: own Bead, parent `c54.19` and referenced artifacts only. User subsequently
permitted reading **only descriptions/acceptance criteria** of B (`c54.19.2`) and
C (`c54.19.3`) to recover their effect boundaries. No other Bead/history/transcript
recovery. B means bounded reversible stock-runtime changes; C means optional
intervention **assessment**, not execution. Neither is authorized here.

Frozen identities:

- T: Linux v7.2.11 `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`.
- CE: rc1 `75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af`.
- C: common_drivers `4dbe1c27ae176fde4c1cbef7506618fd7f62b976`.
- F: comparison only, Fuchsia `c96fd3b9e0e36910d311e8cb2f244770ae0bbada`.

Private root **O**: `artifacts/dovi-ko-reverse-eng-c54.19.1/oracle/`.
`source-aliases.json`, `reused-sources.json` and `acquisitions.json` retain exact
files, original retrieval records, URLs, UTC intervals, transformations and hashes.
Five new public C text bodies match the retained complete C tree by length/Git
blob. No binary acquisition, tool setup, vendor execution, kernel build/install
or device access. `tests/test_display_protocol.py` executes authored Python only.

| Alias | Source coordinate |
| --- | --- |
| A / W | C `drivers/media/enhancement/amdolby_vision/{amdv.c,amdv_hw.c}` |
| R / RM | C `drivers/media/common/rdma/{rdma.c,rdma_mgr.c}` |
| RH / G / CS | C `drivers/media/enhancement/amvecm/{reg_helper.h,arch/vpp_dolbyvision_regs.h,amcsc.c}` |
| IO / IOM / VDR | C `drivers/media/common/arch/registers/register_map.c`; `include/linux/amlogic/{iomap.h,media/utils/vdec_reg.h}` |
| OH / OR / OB / OIO | C `drivers/media/osd/{osd_hw.c,osd_rdma.c,osd_backup.c,osd_io.c}` |
| OREG / ORH / VR | C `drivers/media/osd/{osd_reg.h,osd_rdma.h}`; `include/linux/amlogic/media/registers/regs/viu_regs.h` |
| VH / VF | C `drivers/media/video_sink/{video_hw.c,video_func.c}` |
| AF / MR / AH | T `drivers/gpu/drm/meson/{meson_osd_afbcd.c,meson_rdma.c}`; `drivers/gpu/drm/drm_atomic_helper.c` |
| FE / FH | F `src/graphics/display/drivers/amlogic-display/{rdma.cc,rdma-regs.h}` |
| BD / BE | Retained module disassembly / ELF inventory, paths in O map |

Parent evidence remains
`artifacts/dovi-ko-reverse-eng-c54.19/oracle/reverse-engineered-status.md` and its
`static-{acquisitions,witnesses,independent-review,verification}.json` records.
This report narrows earlier generic OSD backup warnings below.

## 1. Recovered transition predicates

These are **qualified source paths**, not observed races or proof that external
callers permit every order. Valid registered channel, usable queue, unlocked
buffer and current VSYNC mode 1 are premises; logical type and allocated hardware
channel are distinct. No invented generation token is attributed to source.

| Case | Predicate / transition | Falsified shortcut |
| --- | --- | --- |
| S1 stop → pending callback | `rdma_stop` writes trigger zero but retains queue/admission. Callback configures queued B, then sets software done (RM:750–758; R:516–547) | Stop request excludes future submission |
| S2 clear → producer → callback | Clear zeros counts; later valid producer appends without stopped-state admission check (RM:1089–1119,1349–1431) | Empty queue is persistent quiescence |
| S3 desired disable | Setter changes `enable[]`; callback reads `cur_enable[]`. Normal config adopts desired value at its end (R:1063–1077,516–547,427–430) | Requested disable already prevents rearm |
| S4 retained read list | Config retains read-channel item count; read callback configures it again (RM:1067–1076; R:666–688) | No new producer means no later DMA |
| S5 manager disable | Separate `enable[handle]==0` returns before even trigger-zero processing (RM:792–793) | Disabled manager guarantees hardware stop |
| S6 overflow | Pending ordered writes requested directly; counts reset, newest write queued; function still returns zero (RM:1397–1431) | Success means atomic enqueue; failure/overflow means unchanged hardware |
| S7 lost completion | Watchdog increments when done absent; threshold comparison is `count > watchdog`; reset/reconfigure follows (RM:1244–1283; R:320–342) | No callback means no execution; reset means downstream drain |
| S8 timeout | T vblank wait warns and returns void; selected tail still cleans up (AH:1883–1926,2013–2030). F stop marks tables ready even after five unsuccessful comparisons (FE:386–400) | Wait returned or timeout expired means safe reuse |

Manager ISR invokes callback **before** IRQ clear (RM:713–725). A callback caused
by A can arm B before publishing software done. The Boolean is not an immutable
queue-generation receipt. Later IRQ clear losing B's completion is **not proved**.
A missed callback can also coexist with executed work; neither direction supplies
physical latch or final-read evidence.

Requested trigger state, software table image, MMIO write request, register-engine
execution, per-domain latch, output emission and final reader retirement remain
separate. G12 core1/core2 program-done preceding LUT loading, target immediate
MMIO plus queued replay, and software current-setting publication remain as in
[G12 transaction/resources](g12-display-transaction-resources.md). No latch state
machine can be honestly filled with inferred frame delays: its physical edges
remain explicitly unknown, not absent hardware capability.

**Reader ownership:** read-list DMA owns persistent list/backing; write engine owns
queue/mirror/descriptors; VD1/EL/FBC own both complete header/body/page-map graphs;
composer/DM/LUT and OSD/downstream retain their own storage/settings; VPP/VENC/output
and CPU callbacks/borrows remain separate owners. Close producer admission and
join callbacks before interpreting stop, then require every applicable old-reader
last-read/no-future-rearm proof. Timeout, trace loss, inaccessible secure traffic or
partial stop retains **both complete surfaces**, mappings/canvas, settings/LUT,
queue/mirror/read-list, aux/parser/control borrows and shared OSD/VPU/output claims.
This is a required safety contract, not an implemented quarantine mechanism.

## 2. Accessors and status consumers closed further

### Direct MMIO is not safe-access certification

A:1120–1124 → RH:192–195 → IOM:12–16 resolves Dolby CRC reads to
`readl(vpp_base + (reg << 2))`. `_s` denotes this simple accessor, not secure-monitor
access. It has no local null/range/error check. IO:866–903 supplies probe mapping;
valid mapping, powered clock domain and legal register remain prerequisites.
RH:56–178 translates selected register ranges, not time or generation; G12 offsets
do not establish a latch boundary.

VDR:134 expands `READ_VCBUS_REG` to `aml_read_vcbus`; IO:598–601,696–708 delegates
to checked bus-map reading (IO:325–344). Failure returns `-1`, which status callers
using `u32` see as `0xffffffff`, not a separate error. Distinct
`codecio_read_vcbus` rejects `[0x1900,0x1a00)` with a log and zero (IO:451–465);
that guard does not apply to `_s` or `aml_read_vcbus`. Zero/all-ones cannot alone
certify actual sampled status. None of these bodies proves read-clear semantics,
secure-traffic visibility or an outstanding-read barrier.

### Returned shadow value may still incur a hardware read

RM:1121–1201 first reads MMIO, then substitutes software values:

- no conflict: newest matching pending value, otherwise mirror, otherwise MMIO;
- conflict: mirror overrides conflict; pending lookup is skipped.

Trace-enabled diagnostics can perform another MMIO read and logging. A shadow
return is therefore neither execution proof **nor** assurance of no device read.
OSD differs: OR:834–869 can return table/backup data **before** MMIO.

**New OSD narrowing:** OB:27–35,137–208 shows raw `0x3a01`, masked `0x3a04` and
active `0x3a06` status are not backup-whitelisted. IRQ mask `0x3a03` and surface
configuration `0x3a07` are. Thus those three status reads bypass backup lookup;
a matching current RDMA-table entry could still override MMIO. Without such entry,
OIO:82–97 resolves to mapped `readl` or `aml_read_vcbus`. No assertion that normal
code queues writes to status addresses, nor that status reads are non-destructive.

OH:4009–4023 tests `status & 0x3c`, updates error count, then requests clear `0x3f`
**even for status 0–3**. OH:4120–4122 evaluates `mali_afbc_get_error()` before
`afbc_status_err_reset`; disabling reset policy does not disable polling/clear
requests. Clear result is unused. Completion/swap bits are not a retirement test,
and AF:48–51 describes downstream OSD reads from private decoded intermediate
storage. AFBC completion alone cannot retire that reader. OSD marker mask `0x99`
is still CPU/init-clearable (ORH:50–99; OR:2301–2303), not a generation receipt.

### A file named CRC or trace is not an observation guarantee

- **Cached `cur_crc` show:** A:17253–17259 returns cached text, optionally logs;
  no new register sample. Attribute has no store callback (A:17873–17875).
- **CRC character-device read:** A:15465–15492 copies accumulated `data_size`, not
  bounded by supplied `count` in this body, then calls `amdv_crc_clear(0)` even
  after partial copy. Clear resets buffer/count/delay/settings counters and
  selected frame counts, potentially allocates buffer and marks cache invalid
  (A:15278–15308). Oversize branch also clears. Excluded from read-only intake.
- **CRC debug command:** A:15947–15955 clears, resets counter or inserts a sample.
  Insertion reads registers, changes counters/cache, appends/logs; STB uses local
  `crc_enable=true` rather than verifying hardware enable (A:15311–15379).
- **RDMA `irq_count_stat`:** software counter formatting, not physical telemetry
  (RM:2014–2037). No epoch/loss calibration. **`trace_reg` show:** formats address
  list using `strcat` into uninitialized `kmalloc` storage (RM:1951–1969); exclude
  this source-visible unsafe callback from any future passive allowlist.
- **HDR debugfs `hdr/cfg_en_osd_100`:** reads software configuration; write changes
  it (CS:266–324,338–349). No physical-latch information follows from its name.
- **VENC:** separate mux read then status read; bits `[31:29]` yield only eight
  values, without local mode recheck or generation lock (VH:11208–11236,11380–11441).

## 3. Applicable retained binary evidence, not host execution proof

[ABI/provider evidence](mainline-abi-provider-resolution.md) references selected
`artifacts/8wj/module/5.15_2.6_dovi_patched_fix_fel.ko`, SHA-256
`f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`.
Fresh local hash matches. Retained BE symbol/import inventory and BD disassembly
were inspected, not executed. `rpu_crc32` at `.text+0x18b34`, size 44, loops over
caller bytes and uses `.rodata+0x26f0` (BE:4667; BD:27306–27319). It is not display
hardware CRC sampling. Named undefined imports cover host registration, allocation,
logging, CPU identity and compiler helpers; no named VCBUS/RDMA accessors found in
bounded retained inventory/disassembly searches. This does not exclude inline,
indirect or unnamed behavior.

**Specific missing binary evidence:** exact linked host codec-I/O, RDMA manager,
OSD and VENC implementation plus build/source correspondence. The module does not
contain a substitute proof for those source-side providers. Retained release
KERNEL remains opaque under [release evidence](rc1-release-container-evidence.md);
no new extraction/disassembly/tool setup requested. Static host-code recovery
from an approved exact artifact could narrow generated-code identity; it still
cannot prove physical last reads by itself.

Supplied release records already include partial device measurements: kernel,
SYSTEM and configs-module joins, on-disk selected module hash and live/boot DT
hashes; user supplied loaded module name. They lack final same-boot checks,
resident-byte correspondence and complete effective config, and DT hashes differ.
Do not erase this evidence or claim module absent. Those consumed access grants
are not reusable. No supplied record establishes installed generation-bound
latch/final-read instrumentation, calibrated clocks/loss counters or secure-reader
coverage. Software debug interfaces above do not fill that gap.

## 4. Per-domain observability and residual experiment disposition

**Current scope:** [clarified authority](research-authority-boundaries.md)
supersedes A's historical blanket no-device/no-build planning limits. B is open
for safe discovery and bounded partial experiments; C is open for assessment only.
A remains closed and parent D1–D3 acceptance is unchanged.

No row is a device allowlist or MMIO command. Source word indices are not access
authority. Before observation under clarified authority, bind exact device,
transport/account, endpoint/handler, bounds, provenance and stop conditions. File
atime/audit/logging may occur; read-only means no intentional state change, not zero
incidental effects. Unknown read-clear, debugfs callback, clock/power or security
semantics exclude an endpoint. Never activate tracing to make a read appear passive.

| Domain | Available source observation / limit | Exact residual need and class |
| --- | --- | --- |
| RDMA | Channel status, software done/counters; callback may rearm before clear; read list persists | **B:** existing instrumentation must associate immutable table generation, execution, final descriptor read and stop/rearm exclusion. No instrument coverage supplied; discover safely, retain physical-proof gap |
| VD1/EL Amlogic FBC | Programmed addresses/enables; VR:151,170 status definitions; inspected VF S5 check is not G12 | **B:** both layers' header/body/page-map/prefetch/outstanding reads and AU identity. Unknown status bits/safe read semantics exclude those reads, not safe discovery elsewhere |
| Dolby composer/DM/LUT/core3 | Direct CRC or cached/clearing software paths; generic status names overlap metadata addresses | **B:** settings generation, each latch and last settings/input read. CRC alone insufficient; debug/certification activation is an intentional runtime change |
| OSD ARM AFBC + downstream | Error polling/clear request; table shadow possible, backup excluded for three status addresses | **B:** capture completion/swap/error before existing clears, distinguish decoded intermediate reader and generation. Do not add competing clears or infer idle from marker |
| VPP/HDR/shared routing | Config/cache/debugfs state, no common latch acknowledgment | **B:** owner-defined routing/graphics generation and shared-resource drain; counter/config reads alone cannot close D1–D3 |
| VENC/HDMI output | Modulo-eight counter; packet programming is not emission | **B:** common calibrated generation/AU clock plus output association, joined with transport owner. No count-only retirement; pixel capture/pictures/VDIN remain excluded |
| CPU references/borrows | Known callback/work/provider barriers in predecessor; not DMA barriers | **B:** if existing records cannot settle exclusion, correlate producer closure, callback/borrow completion and hardware readers; no software-only replacement |

**B remaining experiments:** start with safe identity/stock-observability discovery.
Stock steady, one seek and one stop traces remain candidates, at most 60 seconds/
64 MiB each, not an automatic run. Preflight each exact action and its entirely
remote restoration under clarified authority; no repeated permission question for
safe in-scope work. Missing all-domain physical coverage does not block a narrower
question with sufficient observation and safe recovery. It does block a pass for
unobserved physical gates. Trigger/debug/temporary settings and CRC read-and-clear
are intentional effects needing review of crash/hang/control-path risks and recorded
originals, not passive reads. Unsafe `trace_reg` remains excluded. No blanket
register pokes or fault injection/modeset/hotplug/suspend/unbind authority; three
clean traces cannot prove those cases. Failed restoration leaves unresolved state
and preserved evidence—no automatic reset, reboot, physical power cycle, free/reuse
or power-off. Do not rely on unavailable physical recovery.

**C assessment:** A identifies missing generation-bound instrumentation. Assess
that specific gap now, comparing stock evidence, isolated builds and static routes
before new instrumentation or modified host code. Flashing and physical access
are unavailable/excluded, not prerequisites.
Installing probes/modules, modified kernels/images, persistent tracing/software,
boot/partition/firmware changes belong to C assessment and then a **separate exact
execution approval/task**, not B or this report. Require asset/image identities,
backup scope, established entirely remote recovery, rollback limits and evidence preservation;
external-media/RAM boot may still write storage/boot variables. Recovery tests need
their own approval. OTP/eFuse/key/security and destructive actions remain outside
ordinary scope. C intervention is not currently justified, but C is not declared
unnecessary forever while physical coverage remains unknown.

**Not needed for A:** replay software counterexamples on hardware, activate CRC,
install tooling, or flash merely to confirm source ordering/backup membership.
The executable cases already answer those bounded questions. Documentation
availability is not a prerequisite; missing runtime coverage is an explicit
experimental constraint, not a reason to stop static reverse engineering.

## 5. Executable evidence and verification limits

Run `python3 -m unittest discover -s tests -p test_display_protocol.py -v`.
Cases cover S1–S6, eight shadow-hit combinations plus zero-valued shadow, current
versus desired disable, retained read list, lost callback with external execution
premise, distinct intent/execution/latch/retirement, F stop exhaustion, and required
all-owner retention on timeout/loss/partial stop. Overflow capacity is scaled to
two entries; one valid unlocked channel and sequential calls only. No whole-driver
reachability, Linux memory model, concurrent buffer mutation or bus timing modeled.
S7 watchdog and T cleanup ordering have separate private source-anchor checks;
the Python model does not execute their implementations.

Release proofs are synthetic external inputs for the required contract. Tests
reject every missing or wrong-generation owner proof and uncertainty even when
all tokens match. Positive case proves the Boolean specification only, not that
any real device can supply these tokens. Neither Python variable assignment nor
a passing source-anchor assertion proves execution, physical latch or retirement.

O retains RED/GREEN logs, mutation checks, source-anchor/hash/blob/range/link checks,
review and final verification. Prior static evidence is rehashed, not silently
promoted to runtime proof. No extracted C was compiled/executed. Existing unittest
discovery remains unchanged; no product tool/API, dependency, config or fixtures
added. Nix/uv build-install matrix and hardware testing remain separate gates.
Parent c54.19 stays unresolved. Historical A scope grants no authority; current
B/C readiness and retained consequential gates follow the later clarification.
