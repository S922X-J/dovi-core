# Enforcing-host compatibility and reference identity ledger

Bead: `dovi-ko-reverse-eng-c54.20`. Checked: 2026-10-16 UTC.

## Result and scope

**No as-is enforcing route is established.** Retained text now narrows nine of
ten accepted legacy-CFI entries to matching type encodings, selects the correct
multi-parser declarations, and joins packaged protection settings to source
conditionals. It does not supply generated target layouts, actual incoming
checks, an enforcing legacy host, or resident-byte identity. This is not a proof
that every lawful reconstruction is impossible.

Recovery used only `bd show dovi-ko-reverse-eng-c54.19.1`, `bd show
dovi-ko-reverse-eng-c54.20` and referenced artifact chains. No other Bead history
or transcript was recovered. Source-only work reused retained text; no network
retrieval, binary inspection/acquisition, build/compiler/vendor execution,
VM/container start, device access, shim, deployment or push. Pictures/VDIN remain
deferred. Only reports/pointers change; no product code, callers, tests, fixtures,
config, exports or dependencies. Research closure is not integration approval.

## Evidence coordinates

Frozen identities remain:

- **T:** Linux `a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea`, unchanged ARM64
  defconfig and `meson-g12b-ugoos-am6.dts` seeds.
- **CE:** rc1 `75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af`;
  **K:** linux-amlogic `968a93c28223f72ff94e706eabb0277292bac878`;
  **C:** common_drivers `4dbe1c27ae176fde4c1cbef7506618fd7f62b976`.
- **B:** selected module SHA-256
  `f6c26659a255447685ceac9441e399c999b1fae9c6435c48d70e14a14dd7f8f7`,
  471896 bytes. Here B observations reuse retained ELF/disassembly records;
  no new binary analysis or resident observation occurred.
- **A:** metadata-candidate LLVM source
  `d9f89f4d16663d5012e5c09495f3b30ece3d2362`, not attested effective compiler.

Retained roots under `artifacts/dovi-ko-reverse-eng-`: **P** = `c54.2/oracle/`,
**Q** = `c54.1/oracle/`, **H** = `c54.8/oracle/`, **E** = `c54.17/oracle/`,
**O** = `c54.20/oracle/`. P/H use `<T|K|C>-<path with / replaced by __>.body`;
Q uses `kernel-` and `rc1-c-`. H's A files have decoded source in `.decoded`.
**R** = `artifacts/8wj/evidence/elf-inventory/readelf.txt`.
Source coordinates below are upstream line numbers in those retained bodies.
O `evidence-checks.json` records hashes, original acquisition-manifest joins,
source anchors, type arithmetic and identity joins. Original URL/time/tool
provenance stays in P/Q/H acquisition manifests; no new acquisition is implied.

## Ten accepted entries: what the signatures actually establish

R:3279–3286,4387 gives `DV_func` at section offset `0x20`, size96, with callback
relocations at `0x58–0x78`. Relative offsets `0x38–0x58` therefore select the five
**multi** fields in C `amdv.h:1128–1136`, not similarly named single-parser fields
at `1088–1099`. C `amdv.c:6034–6043` calls the nine-argument multi process.
B's entry-SP ninth argument and release's `void **` dereference agree with this
selection ([earlier boundary analysis](mainline-abi-provider-resolution.md#parser-calling-convention)).

The following are exact candidate strings, not compiler execution results.
A `clang/lib/CodeGen/CodeGenModule.cpp:1714–1719,6931–6959` and
`llvm/Support/MD5.h:46–48,109–117` specify little-endian low64 of MD5 over the
mangled type string. Standard-library arithmetic reproduces the retained IDs.
**S** means the full string also survives in B's `__typeid_*_global_addr` symbol
(R:4736–4746). **D** means a source-declaration-derived candidate matches, not a
recovered producer symbol or unique preimage. Hash agreement does not encode
pointee layouts, prove flags, or establish compiler executable identity.

| Entry / source interface | Accepted ID | Matching encoding / evidence class |
| --- | --- | --- |
| `cb_content_info`: `void (unsigned char, unsigned char, unsigned char, unsigned char)` | `f5d57d915c360469` | `_ZTSFvhhhhE` — S |
| `cleanup_module`: `void (void)` | `7e04a0fb7ad8bcd5` | `_ZTSFvvE` — D; K `include/linux/module.h:77–78`, T same:130–144 |
| `init_module`: `int (void)` | `02b3a43e29242445` | `_ZTSFivE` — D; same source |
| `multi_control_path`: `int (struct m_dovi_setting_s *)` | `7b5a69ddf10aeff9` | `_ZTSFiP16m_dovi_setting_sE` — D |
| `metadata_parser_init` / `multi_mp_init`: `void *(int)` | `1d2e516d94828ddf` | `_ZTSFPviE` — D |
| `metadata_parser_process` / `multi_mp_process` | `84f2748d3e3cd4d3` | `_ZTSFiPvPciS0_PiS0_S1_b12dv_type_enumE` — D |
| `MemAssignCbFunFc` | `34d1c2fe15049aef` | **Unresolved declaration.** B `0x13680–0x1368c` stores x1 through x0 and returns zero; this cannot select pointer typedefs/pointees or exact return type |
| `metadata_parser_release` / `multi_mp_release`: `void (void **)` | `a22e3a02efa19cb4` | `_ZTSFvPPvE` — D |
| `metadata_parser_reset` / `multi_mp_reset`: `int (void *, int)` | `f18e3b0fcc3d3246` | `_ZTSFiPviE` — D |
| Parser event handler | `f7247573865c0423` | Long encoding below — S |

Process source interface:
`int (void *, char *, int, char *, int *, char *, int *, bool, enum dv_type_enum)`.
Event symbol encoding:

```text
_ZTSFvPv20_dv_md_parser_evt_e_P13_timestamp_s_P17rpu_data_header_sP22vdr_rpu_data_payload_siP21vdr_dm_data_payload_siiE
```

### Four outgoing caller classes

H `host-checks.json` retains 152 slowpaths, 147 BLRs and these four classes:

| ID | Sites | Type evidence / remaining obligation |
| --- | ---: | --- |
| `f5d57d915c360469` | 2 | Content S encoding above; actual target address/lifetime still required |
| `f7247573865c0423` | 6 | Event S encoding above; enum representation and pointed-to layouts remain separate |
| `69cb7240b75618e2` | 136 | Descriptor `int (const char *, ...)`; candidate `_ZTSFiPKczE` reproduces ID. No accepted local checker entry; needs real external typed target |
| `789936d4dd313e00` | 8 | Descriptor `void (rpu_print_severity_t, unsigned int, char *)`; underlying severity typedef and mangling unresolved. No accepted local checker entry |

A `CGExpr.cpp:5367–5402` generates the diagnostic descriptor from original
`FnType`, independently choosing generalized/non-generalized check metadata.
Thus a diagnostic spelling alone does not recover hash input or flags. The two
S symbols and eight additional matching candidates narrow this object, not all
translation units. H's instruction census is not a reachability/dominance proof,
incoming-caller proof, or concurrency proof. No brute-force type inference or
compiler invocation was used.

## Packaged configuration, not KERNEL or runtime configuration

E `container-embedded.config` is 218163 bytes, SHA-256
`3501503ad73e2c3d3effdd9abc66004632791d83e0fd95f17c40e8e4f1a2515f`.
E `container-config-identity.json` joins tar → SYSTEM → `configs.ko` → gzip →
this text. Installed `configs.ko` matches the packaged file. These facts do not
independently join this configuration to KERNEL or running enforcement.

| Embedded selection | Source consequence, conditional on that configuration being used |
| --- | --- |
| `LTO_NONE=y`; full/thin LTO unset; no `CONFIG_CFI*` entries (:701–707) | K `kernel/module.c:108–117` supplies empty legacy-CFI exports when CFI_CLANG is absent. Source explanation of symbol satisfaction, **not enforcement**. `ARCH_SUPPORTS_CFI_CLANG=y` is capability, not enablement |
| `STACKPROTECTOR`, `STRONG`, `PER_TASK`, `CC_HAVE_STACKPROTECTOR_SYSREG`, `AMLOGIC_STACKPROTECTOR` all y (:504–505,696–698,6949) | K Makefile:849–856 suppresses its ordinary `-fstack-protector[-strong]` selection block under AMLOGIC_STACKPROTECTOR. ARM64 Makefile:56–64 separately selects SP_EL0 plus generated `TSK_STACK_CANARY`. Neither proves all protection absent or offset0x648; per-object commands remain missing |
| `ARM64_PTR_AUTH=y`, `ARM64_PTR_AUTH_KERNEL=y`, `SHADOW_CALL_STACK=y`; `ARM64_BTI` explicitly unset (:463–484,700) | K ARM64 Makefile:67–94,112–114 has PAC selection and fixed-x18 policy. Build selection is not CPU/key/page-attribute enforcement; SCS reservation is not whole-object SCS coverage |
| `MODULES`, `MODULE_UNLOAD`, `MODVERSIONS`, `ASM_MODVERSIONS` y; force-load/unload and signatures unset (:760–772) | Unload/layout/version branches selected in this config text, not measured module offsets/exports or runtime load policy |
| `AMLOGIC_BGKI_DEBUG_MISC=y` (:7039) | K `kernel/module.c:1267–1270,1313–1323` defaults `ignore_check_version=1`; historical loading cannot certify CRC equality. Not an allowed bypass |
| `IKCONFIG=m`, `IKCONFIG_PROC=y` (:145–146) | Explains packaged config module. `/proc/config.gz` was not reached by collector; neither its presence nor running config contents were observed |

The 14 seed-to-embedded setting differences remain recorded in E
`container-evidence-checks.json`. Above security switches agree with the seed;
new evidence strengthens their **packaged-config** status, not runtime status.
Absent config entries remain distinct from explicit `n`.

## Enforcing-host compatibility matrix

Requests G1–G5 below name the exact evidence boundary. No row licenses adaptation.

| Contract | Concrete mismatch or resolved condition | Remaining prerequisite |
| --- | --- | --- |
| Imports/allocator | B relocates `vmalloc`; T `mm/vmalloc.c:4198–4203` exports `vmalloc_noprof`, `include/linux/vmalloc.h:150–151` defines a source macro. Precompiled relocation cannot expand `alloc_hooks` | G2 built exports/CRCs, allocation semantics; no alias/shim supplied |
| Both CFI directions | Legacy u64 MD5/checker/branch slots differ from T u32 KCFI tag protocol. B slots have branch/trap preceding words, not valid emitted tag records; nine matching type candidates do not fix that | G2/G3 effective flags, entry tags, every incoming callback/init/exit check and four outgoing classes; fail-closed unknown-target handling and code lifetime |
| Module layout/init/exit | B module section size0x400, init+0x178, exit+0x3d0. K `kernel/module.c:4654–4704` translates legacy pointer objects; inspected T macros/finalizer do not. T `struct module` exit exists only under MODULE_UNLOAD (`module.h:451–452,559–568`) | G2 generated size/member offsets and linked entry representation. Exact section-size check alone does not prove offsets |
| Task/canary/failure | B embeds SP_EL0+0x648. T boot initializer writes task canary under STACKPROTECTOR and additionally global guard when not per-task (`asm/stackprotector.h:26–37`); T failure panics, K warns/returns | G2 generated task offset and initialization for all calling tasks, effective guard flags; G5 actual enforcement. Boot initializer alone does not prove task-creation coverage |
| Callback extent/nested data | 96-byte B prefix versus 112-byte C declaration. +0x60 HW5 read lies outside B on conditional duplicate-registration path; five multi-field signatures now selected correctly | G3 emitted boundary/layout; c54.24 admission/exclusion/code drain. No observed duplicate invocation or universal 112-byte object inferred |
| PAC/BTI/SCS/relocations | Retained PAC instructions and source policies are real; protection effectiveness, entry landing pads, keys, x18 discipline, page policy and relocation/PLT ranges are separate | G2 linked instructions/flags/relocations; G5 capability/key/lifecycle evidence. No disable-protection workaround |
| Real CPU provider | C media cache publishes G12B0x29 after setup; byte provider needs successful SMC initialization. T AO-syscon identifies generic S922X, not S922X-J entitlement or SMC equivalence | G3 probe/readiness/source semantics; G5 actual selected DT/provider identity. No forged CPU ID |
| Versions and running reference | Package/disk joins are measured; CRC/banner/load success do not imply compatibility, especially with K mismatch tolerance | G1/G2 exact export rows and output lineage; G4/G5 identity. No CRC override or force-load |

Source details and bounded negative-export search remain in
[enforcing module host ABI](enforcing-module-host-abi.md). No whole-tree absence
claim is added. Parser/control safety belongs to c54.21–.24; this ledger does not
close their producer, grammar, aliasing, admission or lifetime contracts.

## Five identity layers and target-build records

1. **Source:** frozen T/CE/K/C and compiler metadata are retained; effective
   release invocation/cache/patch decisions are not recovered.
2. **Configured:** rc1 packaged embedded config is available; independent
   KERNEL/config correspondence and generated layouts are not. Target resolved
   config has a recorded hash, not yet inspected contents.
3. **Packaged:** rc1 tar and 91 member hashes exist. Original release logs are
   **unavailable from user/agreed public CI**. No repeat intake, maintainer
   contact, or rebuild-as-historical-attestation is proposed.
4. **On-disk:** retained device measurements match package KERNEL/SYSTEM/configs
   and selected dovi file. Boot DTB hash differs from every 87 release DTB hashes.
5. **Resident:** live FDT hash differs from boot DTB; cause unresolved. Three
   sessions share start boot ID but have no end ID. Config/build notes were not
   reached. Correct module name is `dovi_gen_5_15_2026`; user-reported lsmod row
   is not resident-byte attestation, and its large use count is unvalidated.

E `device-evidence-checks.json` preserves six file hashes and partial status;
O checks these joins without device access. This session did not repeat any
measurement or silently promote user-reported/module-name evidence.

The referenced E `parallel-project/docs__work-packages__B-STABLE.md:148–188`
and its explicitly named neighbor evidence directory supply more than a PASS:
T pin, GCC16.2.0/binutils2.46 banners, two matching builds, 1655 modules and
1658 artifact/config entries. O retains exact copies/hashes of `environment.txt`,
`build-summary.txt`, `build-and-check.sh` and both manifests from
`../linux-ugoos-am6b/.pi/runs/linux-ugoos-am6b-drd.9/B-STABLE/`.
They identify a **specific prior target build**, not the rc1 toolchain, compiler
executable digests, a selected enforcing-host configuration, or hardware proof.
No neighbor mutation or VM/container access occurred.

That build's `.config` hash is
`c9e63778ea1f8127fe671c20ebafe5de8f1c321ba67987c3cb1b0c23e0b7a340`.
The report names it inside existing `baseline-artifacts.tar.gz`, SHA-256
`1df3f8992a06e330852bbf9ea9a2e7844aae59ec5565037ed10562da2078cbb3`;
original outputs remain at `/workspace/drd.9/build-1`. No loose config or generated
offsets appeared in that directory's top-level file inventory. Archive contents
were not inspected here. This is a precise retained-artifact lead, not a claim
that generated evidence does not exist anywhere.

## Exact remaining requests — unexecuted, no inherited approval

**Later scope clarification:** [current authority](research-authority-boundaries.md)
supersedes blanket no-build/no-device approval wording below, not G1–G5 evidence
requirements or historical c54.20 results. Isolated compilation and preflighted
safe remote identity collection are permitted; new builds remain new candidates,
not rc1 attestation. B/c54.19.2 owns the shared reference-identity discovery pass.
Binary acquisition/expanded extraction, installation/load and unknown effects
retain exact gates. Physical access/UART/flashing are unavailable.

These are bounded evidence specifications, **not granted actions**. Before any
acquisition/extraction, execution or device work, create a durable approval with
resolved target identity, exact allowlist, byte/time bounds, effects, stop rules
and closeout evidence. Existing consumed grants do not transfer. Provide only
lawfully held/disclosable inputs; no vendor-source/redistribution rights follow
from possession of B or public hosting.

| Request | Exact requested evidence and sufficiency test |
| --- | --- |
| **G1: existing target configuration** | First request owner-supplied `.config` text matching `c9e63778…e0b7a340` and manifest association. Alternative, separately approve bounded streaming of **only config text** from the named retained archive after verifying outer digest and member path/type/size. Do not extract Image/modules or start VM. Resolve actual CFI/stack/PAC/BTI/SCS switches; this still does not select a new target config or prove offsets |
| **G2: generated target ABI** | From the same identified output tree, request existing `include/generated/asm-offsets.h`, `include/generated/autoconf.h`, `include/config/auto.conf`, `include/generated/utsrelease.h`, `include/generated/compile.h`, `Module.symvers`, `System.map`, relevant `.cmd` records and text layout/tag/relocation dumps of linked vmlinux/module. Need `sizeof(struct module)`, init/exit offsets, task canary offset, exports/CRCs for all16 imports plus module_layout, compiler/linker/member hashes and effective per-object flags. Identify artifact hash, source/config/toolchain relation and producer of every text dump. No generated number inferred from banners or successful build. Missing outputs stay missing; new build is separate approval and a new experiment |
| **G3: exact types and incoming callers** | Request lawful producer declarations for `MemAssignCbFunFc` and underlying `rpu_print_severity_t`; effective LLVM patch/flag composition and emitted metadata for ten entries/four classes. Request consumer-side textual IR/disassembly for five multi callbacks, init/exit and external diagnostics, tied to linked object hashes, plus nested enum/record layouts and genuine CPU-provider publication/readiness. S/D matches above narrow requests; they do not authorize source reconstruction or bypass. c54.24 retains admission/unload proof |
| **G4: rc1 compiled identity** | Original release logs remain unavailable; do not ask again. Only already-held artifact-derived config/offset/export/map/flag records with KERNEL/SYSTEM/module hash joins can narrow compiled obligations. Label any unmatched/generated-now output as a new candidate, not original release attestation. Package `configs.ko` and compiler metadata alone are insufficient |
| **G5: present-tense resident identity** | Separately approve named device/transport/account/host key and audited safe endpoints. Need start/end boot IDs, actual `dovi_gen_5_15_2026` module state plus build-note/load association, running-config evidence if already exposed, kernel identity, disk hashes and boot/live-DT association. Do not load configs.ko to create `/proc/config.gz`; no retries, symlink expansion, raw memory/register/debugfs/secure reads, or tracing by implication. Inspect access semantics first (atime/audit/read-clear limits). Names/build IDs alone do not attest all resident bytes: require an independently justified load-time/relocation-aware identity chain or retain that gap. Capability/key/provider-readiness observation needs its own exact safe surface; metadata cannot stand in for it |

No action is pending implicit consent. G1 is the smallest useful next evidence
step; G2–G5 remain distinct gates, not one broad device/build approval. A future
lawful target-native object would need fresh ABI evidence. Current
[reconciliation](mainline-contract-reconciliation.md) remains NO-GO for port planning.

## Verification and limits

O `check_evidence.py` is a fixed text-only research worksheet, not a product
analysis tool. It rehashes retained source against acquisition records, checks
base64-decoded equality, verifies declared source anchors, nine accepted/one
outgoing candidate MD5 matches, the four-class census, packaged config switches,
package/disk identity joins and retained target text/manifests. Synthetic negative
checks distinguish little/big endian, single/multi release and config absent/n/y.
It neither executes old collectors/worksheets nor parses or executes B.

O `verification.md`, `independent-review.json` and command results retain fresh
report/link/hash review and offline regression evidence. Integrity is not source
authenticity. Nix/uv build-install, compiler-generated ABI, resident identity,
runtime protection, concurrency, playback and physical display gates remain
**NOT VERIFIED**. Research completion must not be reported as integration success.
