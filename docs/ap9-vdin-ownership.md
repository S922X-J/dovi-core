# Pinned 4.9 VDIN ownership: cleanup exists, safe release unproved

Bead: `dovi-ko-reverse-eng-ap9`. Investigation: 2026-10-15.
Predecessor: [fsn feasibility](fsn-vdin-feasibility.md).

## Decision and acquisition boundary

**Capture and kernel/config/DT enablement remain no-go.** With no capture gear,
next useful gate is a source-only lifecycle design review, not another unbounded
source crawl. The added implementations establish queue cleanup, but do not join
queue ownership, hardware-service ownership and outstanding consumers into a
single idle-before-release contract. They do not locate a pre-DM pixel tap.

Approval `dovi-ko-reverse-eng-p1h` covered exactly 31 pinned text files totaling
359,895 source bytes. All were fetched through `agnt web-fetch --raw`, retained
privately with notices, and checked against saved-tree Git blob SHA1 and exact
byte length; SHA-256, retrieval UTC and URL metadata are in the fetch ledger.
Kernel pin: `0241805fd0dc6ef5d0ab17d5dcd58e1eb75a0d13`. Manifest:
`artifacts/dovi-ko-reverse-eng-ap9/oracle/acquisition-manifest.json`, SHA-256
`c2d0ad11aded244a5a7bbb66606dab6e66df736512fabba42a1192df6dda760f`.
No recursive acquisition or inherited 09s approval. Source correspondence remains
recipe evidence, not attestation of loaded bytes. Trusted-module correctness on
supported valid inputs remains an assumption, not measured FEL contribution.

## Source coordinates

All paths below are relative to that kernel tree. `V/` means
`drivers/amlogic/media/vin/tvin/vdin/`, `C/` means
`drivers/amlogic/media/common/`, `B/` means `drivers/media/v4l2-core/`.
New files reside under private `artifacts/dovi-ko-reverse-eng-ap9/oracle/sources/linux-amlogic/`;
previous driver/interface/control files under the corresponding `09s` directory.
These are source observations, not reproduced runtime faults.

## Resolved paths and remaining obligations

| Boundary | Source fact | Contract still missing |
| --- | --- | --- |
| Queue close/stop | `B/videobuf2-v4l2.c:700–749,774–810,833–855` establishes/checks queue owner and releases on owner close. `B/videobuf2-core.c:1646–1706,1763–1785,2024–2032` cancels, invokes registered stop only when start was called, and releases queue allocations | vb2 assumes driver stops transactions; forcing ACTIVE buffers to ERROR is not a DMA barrier |
| VDIN callback | `V/vdin_v4l2_if.c:770–787,834–850,954–1000,1071–1083` connects release to vb2 and registers stop callback with DMA TODO/list drain; `571–613` discards stream operation errors | No automatic call here to `stop_tvin_service`. Queue ownership is not hardware-service ownership |
| In-flight completion | `V/vdin_v4l2_if.c:104–161` checks streaming before queue lock and completes after removal/unlock; `749–767` reinitializes shared list on open | Listed-buffer drain does not prove coverage of removed/in-flight completion or safe multi-open behavior |
| Imported references | `B/videobuf2-core.c:267–280` unmaps, detaches and puts imported plane DMABUF references; `B/videobuf2-dma-contig.c:635–671` implements attachment cleanup | Counterevidence to a blanket “no cleanup” claim; does not balance separate VDIN interface gets |
| Interface references | `V/vdin_v4l2_if.c:432–570` obtains additional DMABUF references in QBUF/DQBUF/EXPBUF; QBUF logs vb2 failure then continues toward returning prior frame | No matching puts in this interface; allocator/core cleanup cannot be assumed to balance unrelated gets or make failed-QBUF recycling safe |
| UVM/pool | `C/uvm/meson_uvm_core.c:502–550` copies frame metadata, saves original pointer and changes UVM-handle kref on get/put. `V/vdin_vf.c:597–690` removes readable frames and returns frames to writable list; `427–440` directly frees pool storage | Metadata association/kref is not proof of retained VDIN allocation or exactly-once return of every consumer-held frame |
| Exporter cleanup | `C/uvm/meson_uvm_core.c:166–195` calls allocator/hook cleanup; CPU-access callbacks return success without synchronization work. `C/uvm/meson_uvm_allocator.c:53–62` calls `ion_free` | No demonstrated VDIN pool-return hook or complete CPU/cache/fence contract; ION and DMA-BUF core internals remain outside corpus |
| Service stop | `V/vdin_drv.c:864–951,1193–1248` disables IRQs and hardware, but shared histogram/screencap can return without full shutdown; AFBC timeout continues. CMA release precedes RDMA clear. `V/vdin_canvas.c:844–900` performs codec/CMA release | Actual release exists without established end-to-end idle/consumer gate. IRQ disable and timeout do not certify bus idle |
| Private stop | `V/vdin_drv.c:3335–3367` calls service stop then manual-buffer unmap/detach/put without checking its return | Separate control surface does not repair video close; shared-state/failed stop cannot authorize release |
| RDMA teardown | `C/rdma/rdma_mgr.c:617–640` disables trigger and resets count. `318–345` leaves clear call commented and frees table before clearing `op`; `371–408` dispatches callbacks without that lock. `V/vdin_drv.c:545–560` callback can reconfigure RDMA | No demonstrated drain or callback synchronization. Register-DMA completion is not automatically capture-write completion |
| Provider teardown | `C/vfm/vframe_provider.c:172–210,334–399,499–545` accounts callback use and waits with bounded escape; `vf_get` drops callback-use reference before returning held frame | Provider-use accounting is not an outstanding-frame ledger; notification alone cannot prove consumer retirement |
| Remove | `V/vdin_drv.c:4449–4475` uses non-sync delayed-work cancellation, RDMA unregister and pool/device free | Full service/IRQ/work/consumer barrier still not established; remove/reboot is not a qualified recovery procedure |

Concrete hardware-disable sequence remains `V/vdin_ctl.c:3253–3291`. No added
source establishes capture bus-idle acknowledgment or authoritative reset
completion semantics. Source order identifies proof obligations; it does not
establish that every branch runs on this board or reproduce a race.

## Build closure: narrower gap, not a config recipe

`V/Kconfig:5–9` defines VDIN tristate/default n. `V/Makefile:9–19` includes
`vdin_v4l2.o` as well as `vdin_v4l2_if.o`, pool/canvas/debug/AFBCE objects.
`drivers/amlogic/media/vin/tvin/viu/Kconfig:4–8` defines VIUIN tristate/default n;
its `Makefile:1–2` builds `tvin_viuin.o` from `viuin.o`.
Parent `drivers/amlogic/media/vin/tvin/Kconfig:7–25` gates children through TVIN,
which depends on VIN. These child files do not establish automatic vb2/UVM
selection or complete built-in/module dependency closure. The prior pinned ng
config disables VIN; live VDIN inventory remains disabled/unexposed.

Unacquired `vdin_v4l2.c`, `vdin_afbce.c`, DMA-BUF core, ION/codec allocator
internals and VFM routing/consumer callback closure remain explicit limits.
Board DTS/include closure and register/tap semantics are also unresolved. No
further retrieval is covered by the 31-file manifest.

## Next gate without gear

Prepare a separately scoped lifecycle design with one service/queue controller
and a frame-reference ledger. Cover startup failure, failed QBUF, starvation,
STREAMOFF, owner/non-owner close, in-flight completion, held consumer frames,
format change, suspend/remove and timeout. Map each through:

`block submissions → stop producer → synchronize callbacks → prove idle → settle consumers → release`

Specify exact reference owner, return action and synchronization edge for each
state. On unknown idle or ownership, retain/quarantine DMA-reachable memory and
reject restart; never use timeout, queue ERROR, FD close or an unqualified reboot
as release authority. Mark dependencies requiring separately approved source
retrieval rather than inventing their behavior. Review this contract before
proposing any patch, build or device experiment. Synthetic lifecycle tests can
later check software ordering, not prove hardware drain.

Independently require authoritative G12B tap/register evidence and measured pixel
precision/frame pairing. Queue cleanup cannot establish pre-DM placement, 12-bit
preservation or FEL contribution. TV-visible differences are not pixel oracles.
No gear means no presently available capture qualification step.

## Verification and limits

Recovered only fsn/ap9 Beads and referenced evidence, not prior transcripts.
Parent provenance and retained evidence hashes checked before analysis; all new
text checked against acquisition manifest. Private provenance, verification and
scoped source review live in `artifacts/dovi-ko-reverse-eng-ap9/oracle/`.
No runtime tool, firmware/media/binary acquisition, SSH, capture/ioctl, hardware
write, build, install, deployment or push. Existing synthetic CRC tests do not
validate these lifecycle claims. No vendor source redistribution, HDCP bypass or
secure-memory bypass. Future experiments require lawful unprotected inputs and
separate authority.
