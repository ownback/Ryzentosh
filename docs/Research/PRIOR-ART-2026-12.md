# Prior-art survey, December 2026 (issue #15)

The owner asked for this on 2026-12-07: go through Reddit (r/ryzentosh, r/hackintosh and similar) and GitHub for projects like Ryzentosh, record and clone them, and have them investigated. The seed was [summythq/anathema](https://github.com/summythq/anathema).

- **Machine-readable record:** `.agents/registry/upstreams.yaml` (section "prior-art survey #15").
- **Human index:** [PROJECT_RESEARCH.md](PROJECT_RESEARCH.md).
- **Per-repo detail** (paths, line numbers, evidence) is in [prior-art-2026-12/](prior-art-2026-12/):
  - [scout.md](prior-art-2026-12/scout.md): the sweep, method and candidate table.
  - [cpu.md](prior-art-2026-12/cpu.md)
  - [efi-arm.md](prior-art-2026-12/efi-arm.md)
  - [gpu-wireless-platform.md](prior-art-2026-12/gpu-wireless-platform.md)
  - [gpu-metal-frontends.md](prior-art-2026-12/gpu-metal-frontends.md)
  - [reddit.md](prior-art-2026-12/reddit.md): Reddit access log and posts.

Read-only survey. Nothing was built or run, and every hardware claim below is the upstream author's own unless it is marked as evidence in the repo. Commits are the HEAD of our shallow clone in `repositories/<name>`.

## Summary

1. **CPU-HV changes; the phase-2 order stays.** Two newer AMD-V Hypervisor.framework kexts exist beyond RyzenHV: **amdhv** (MIT, a GitHub fork of RyzenHV) and **AMDVirt** (MIT).
   - All three register with xnu's HV trap table the Apple way (`hv_set_traps`/`hv_set_callbacks`).
   - All three also evict AppleHV at runtime and write `hv_support_available` by decoding the machine code of `hv_get_support()`. None is shippable as is, so ADR-0004's parity design is still needed.
   - **amdhv is the better A1 base:** all 14+14 traps, `run_until`, real capability words, the entitlement check, and S3 with a live guest. The author's records show Virtualization.framework guests running on 26.7.3 (Zen 2), which is where RyzenHV fails.
   - **VZ needs no in-kernel APIC (A2).**
2. **CPU-PM:** newer Zen 4 SMU mailbox addresses replace the placeholders PHASE2-PLAN cites, but they are unverified on Zen 4.
   - There is CC6 prior art through `CStateAddr+1`. It isn't done Apple's way, so treat it as a fact to check against `_CST`.
   - Two corrections to F-0003.
3. **CPU / EFI patch audit:**
   - liberator found that AMD_Vanilla's PENRYN entry never matches because of a trailing space in the symbol name.
   - anathema's review shows that the AMD_Vanilla-style PAT patch turns every write-combining mapping (framebuffer, GPU BARs) into UC-.
   - Both are worth checking against our config.
4. **GPU:**
   - **No public project has real Metal on RDNA2/3/4 through an Apple-native path.** Community RDNA3/3.5/4 work exists:
     - RedNavi, already in our registry.
     - The 890M driver behind ga403wm-hackintosh.
     - 780m-hackintosh. Its 780M line stops at stage 3 (PSP, SMU, GFX, SDMA, MES, compute fence), with no display or Metal. Its Navi 48 path hooks Apple's Navi21 X6000 accelerator and translates gfx10.3 commands to gfx11/12, which is a shim.
     - All of them use their own accelerator, or a hooked Apple one, with a Vulkan(RADV)-backed Metal plugin.
   - **The most useful find is reims-vgpu's `docs/graphics-kext/dgpu-oracle.md`.** It measures a real AMD GPU (Radeon Pro 5300M, Navi 14) **on 25G241**, our build, across 52 Metal behaviour questions, which makes it a ready acceptance matrix for Navi 31.
   - Clean-room facts about the IOAccelDisplayPipe flip contract, Metal plugin discovery, IOGPU user-client selectors and the present model are listed below.
5. **WIRELESS:** **ForbiddenItlwm** is the only Apple-native AWDL implementation (it subclasses `IO80211VirtualInterface`/`IO80211AWDLProtocol`, and `wifip2pd` runs AWDL). Its `BTLEAdvFixup/` is GPL-3.0-only, which is the same licence as Ryzentosh-WIRELESS. mt7925-awdl is the MediaTek route (a hybrid with a userspace receiver) and has useful MediaTek USB BT HCI facts.
6. **macOS 27 and ARM:**
   - Apple still ships an **x86_64 macOS 27 kernel** (27.2.1). Three projects boot the same file. x86_64 dyld caches exist in the Rosetta cryptex.
   - Every 27-on-x86 route lowers SIP, disables AMFI or code signing, relinks Tahoe kexts and translates arm64-only binaries, so all of them violate parity.
   - Every ARM project that reaches a desktop needs an ARM CPU. The one x86-host attempt (anathema-xlat/rt) stalls before launchd, and orchard (QEMU TCG) calls itself never practical.
   - **Recommendation:** keep both owner ideas (macOS 27, Ryzentosh-ARM) parked. Ryzentosh stays on 26.7.1.
7. **Licensing gate:**
   - **Skipped, AI use prohibited:** NootedRed and its fork NootedReddeb068e, and ChefKissInc/Inferno (metadata only).
   - **Not cloned as a precaution:** MetalCyan (derived from NootedRed, non-commercial licence) and orchard (Apple PAC code derived from Inferno).
   - No cloned repo's LICENSE contains an AI clause.
   - Clones without a licence or with a non-commercial one carry `.RYZENTOSH-STUDY-ONLY`.

**Counts:**
- 40 new shallow clones in `repositories/`: 37 from the scout, including SMCProcessorAMD (already registered, now cloned), and 3 added later (metal2vulkan, reims-vgpu, 780m-hackintosh).
- 6 of them carry a STUDY-ONLY marker.
- 52 new registry entries: 39 cloned, 13 list-only or prohibited. **Reddit was mostly unreachable**; see the limits section.

## Ranked per track, with hand-offs for Leads

Status words: **copy** = licence allows copying into the named repo (keep SPDX + PROVENANCE, license-auditor first) · **study-only** = facts only, reimplement · **facts-only (GPU)** = Ryzentosh-GPU is clean-room, whatever the licence says.

### CPU-HV (Ryzentosh-CPU, phase 2 track A)

| Rank | Repo @ commit | What it gives us | Licence / status |
|---|---|---|---|
| 1 | [nofendian17/amdhv](https://github.com/nofendian17/amdhv) @627b9f1 | Most complete HVF-on-SVM backend; VZ (Docker Desktop, colima) on 26.7.3, Zen 2 | MIT · copy after audit |
| 2 | [liamhnam/AMDVirt](https://github.com/liamhnam/AMDVirt) @84c6a49 | RyzenHV without the shim and patcher; lazy 2 MiB guest pinning; `docs/TESTING.md` (4800HS, macOS 15.1) | MIT · copy |
| 3 | [OverlordDev/ryzen-hypervisor.framework](https://github.com/OverlordDev/ryzen-hypervisor.framework) @99627c6 | Ancestor of both; fails VZ/UTM on 26.7.1 (issues #14/#15) | MIT · superseded as a base |
| 4 | [milouk/graft](https://github.com/milouk/graft) @15e1f2a | NVMM port (own `/dev/nvmm`, not HVF); clean-licence SVM engine and NPT built only on exported KPIs | BSD-2 + NVMM BSD · copy |
| 5 | [milouk/AMD-Ryzen-Hackintosh](https://github.com/milouk/AMD-Ryzen-Hackintosh) @4d0033d | Zen+ EFI; points to graft | MIT · no hand-off |

Hand-offs for the **CPU Lead:**
- **A1 base:** amdhv @627b9f1, `kext/Source/{svm,memory,vmcs,core}/`, covering VMCS-on-VMCB, capability words, NPT, the run loop with deadline, S3 suspend-wait and late-CPU rescan.
  - Drop the AppleHV eviction (`core/Frontend.cpp:1925-1960`), the code-decode sysctl write (`:2001-2108`) and the boot-arg gate (`:2136`).
  - Add AppleHV's callbacks and client policy.
- **A1/A2 missing traps:** amdhv `core/Frontend.cpp:1853-1862` plus `arch/ApicState.hpp`, `ApicMmio.hpp` and `memory/SpacePool.hpp` (addrspace, PIO notifiers, IOAPIC/ATPIC, MSI, vCPU APIC). Reconcile with A0's op encodings.
- **A0 facts:**
  - amdhv `docs/CAPABILITIES.md:40-60`: the VZ trap set after setup is only `vcpu_create`, `run_until`, `read_vmcs` and `vcpu_interrupt`, with no APIC. **PHASE2-PLAN's line that A2 is for VZ is wrong:** VZ belongs to A1's exit, and A2 serves QEMU/UTM.
  - 0xfae94008 = `HV_FAULT` (`core/Frontend.cpp:119`). Verify it against the SDK's `hv_error.h`.
  - Entitlements: both backends refuse `hv_vm_create` without `com.apple.security.hypervisor`, yet VZ runs on both. Confirm with `codesign -d --entitlements -` on the VZ XPC service.
- **A0 question 5 (NPT page lifetime):** AMDVirt `kext/Source/Vm.cpp:84-124` (lazy pin on first NPF, global limit, clock eviction over NPT A-bits) and graft `port/npt.c`.

### CPU-PM (Ryzentosh-CPU, phase 2 track B, sensors, SMU owner)

| Rank | Repo @ commit | What it gives us | Licence / status |
|---|---|---|---|
| 1 | [DrogaBox/ryzenstatus-utils](https://github.com/DrogaBox/ryzenstatus-utils) @ba44362 | Kext 3.42.0: CC6 via `CStateAddr+1`, CPPC/EPP MSR writes, AM5 SMU mailbox, per-CCD temps; not run on Zen 4 | GPL-3.0 repo, kext folder says BSD-3 · study-only until audited |
| 2 | [DrogaBox/SMCAMDProcessor-personal](https://github.com/DrogaBox/SMCAMDProcessor-personal) @c214eed | Older snapshot of the same line (Zen 4 mailbox values are placeholders) | BSD-3 · superseded |
| 3 | [trulyspinach/SMCAMDProcessor](https://github.com/trulyspinach/SMCAMDProcessor) @029ef3a | Original `pmKextRegister` user; Zen 1–3 | BSD-3 · historical |
| 4 | [macos86/SMCProcessorAMD](https://github.com/macos86/SMCProcessorAMD) @9852d55 | VirtualSMC plugin, family 17h only (no Zen 4); lacks trulyspinach's notice | BSD-3 · known |
| 5 | [misaka5202/pstate-probe](https://github.com/misaka5202/pstate-probe) @25c0378 | Userspace governor probe | none · study-only |

Hand-offs for the **CPU Lead:**
- **SMU single owner:** ryzenstatus-utils `AMDRyzenCPUPowerManagement.cpp:2174-2239` maps Raphael (family 19h, model 61h) to RSMU {0x3B10524, 0x3B10A40, 0x3B10570} and MP1 {0x3B10530, 0x3B109C4, 0x3B1057C}, taken from ryzen_smu. These are facts only. **Confirm them on the Linux bridge before use.** They supersede the placeholders cited in PHASE2-PLAN.
- **B1 (C-states):** CC6 by an I/O read of `C001_0073 + 1`, with the base never rewritten (`pmAMDRyzen.c:290-310`). This is a hypothesis to check against `_CST` in bridge 0008. The kext itself isn't Apple's way: it is enabled from an app, has no `_CST` or latency check, and force-unregisters `pmDispatch`.
- **B2 (CPPC/EPP):** `applyEPPMsr` (`:1430-1495`) writes `CPPC_REQ = max | min<<8 | desired 0 | EPP<<24` and keeps bits 63:32. Policy must come from IOPMrootDomain, not from an app.
- **F-0003 correction:** trulyspinach sets HWCR **bit 30** (IRPerfEn) at start, not bit 25. Its shipped idle is an I/O C-state read of port 0xF2 after moving CStateAddr to 0xF0, not `hlt` (`AMDRyzenCPUPowerManagement.cpp:127,137-141`; `pmAMDRyzen.c:161,289-295`).
- **B3 topology:** XNU x86 builds one pset per LLC (`AMDCCDScheduler.cpp:1-30`, a fact only; that kext is a scheduler hook and a parity no).

### CPU / EFI kernel-patch audit (Ryzentosh-CPU, Ryzentosh-EFI)

- **PENRYN entry dead?** liberator @ea74e99 `docs/AMD-CPU-27-AUDIT.md` (study-only) says the AMD_Vanilla PENRYN patch names `_cpuid_set_info ` with a trailing space and so never matches, on 26 as well. **EFI/CPU Lead:** check our pinned `patches.plist`.
- **PAT drops write-combining:** anathema @6045985 `docs/notes/amd-patches-review-ee87577.md` §5 (MIT). The AMD_Vanilla-style PAT write makes every WC mapping UC-, including the GOP framebuffer and future GPU BARs. **CPU + GPU Leads:** measure it, and replace it with a WC-preserving PAT value.
- **Nobody virtualises CPUID on x86.** Every project uses AMD_Vanilla-style byte patches. anathema pins 1 core / 1 thread on a real Ryzen.

### GPU (Ryzentosh-GPU: facts-only)

| Rank | Repo @ commit | What it gives us | Licence |
|---|---|---|---|
| 1 | [steelbrain/reims-vgpu](https://github.com/steelbrain/reims-vgpu) @58e33ee | Paravirtual GPU working on macOS 26.4+ x86-64 guests: IOFramebuffer + IOAccelerator + `/Library/GPUBundles` Metal bundle; documented user-client selectors; **dgpu-oracle measured on Navi 14 / 25G241** | GPL-2.0+ OR LGPL-3.0+ |
| 2 | [thanhnndev/ga403wm-hackintosh](https://github.com/thanhnndev/ga403wm-hackintosh) @4692c73 | Radeon 890M display + Metal on macOS 26 (own accelerator + Vulkan Metal plugin); `docs/FRAME-PATH.md` §5 | Clear BSD |
| 3 | [OscarrWu/780m-hackintosh](https://github.com/OscarrWu/780m-hackintosh) @965d83f | gfx11 bring-up order (PSP → SMU → GFX → SDMA → MES 11, PM4 fence); 780M reaches stage 3 only; the Navi 48 path hooks Apple's X6000 (shim) | MIT |
| 4 | [steelbrain/metal2vulkan](https://github.com/steelbrain/metal2vulkan) @3c0e166 | AIR → SPIR-V translator + Metal-shaped Rust runtime on Vulkan 1.3; 650/2135 Metal items (`docs/METAL-COVERAGE.md`); used by Cobalt64, AdrenoMetal, reims-vgpu | GPL-2.0+ OR LGPL-3.0+ |
| 5 | [UniXNU/AdrenoMetal](https://github.com/UniXNU/AdrenoMetal) @bfb49d4 | Metal plugin registration contract (macOS 27 arm64) | MIT |
| 6 | [Snapintosh/Snapintosh](https://github.com/Snapintosh/Snapintosh) `gpu/air2ir3` @940eeb9 | AIR → Mesa NIR compiler design (maps to AIR → NIR → ACO) | MIT |
| 7 | [zep245/IrisXeMetal-Driver-macOS](https://github.com/zep245/IrisXeMetal-Driver-macOS) @076c250 | Own IOAccelerator + MTLDriver bundle split (Intel) | none · study-only |
| 8 | [ihatetheworld-ckl/Hackintosh-Navi44-Lab](https://github.com/ihatetheworld-ckl/Hackintosh-Navi44-Lab) @6b088ba | IP-discovery and firmware-header parsing rules (RDNA4) | BSD-3 |
| 9 | [LvxlongSir/Hackintosh-AMD-dGPU-Metal-AI](https://github.com/LvxlongSir/Hackintosh-AMD-dGPU-Metal-AI) @c8d639c | RX 6900 XT compute on Apple's stack (MPS notes) | MIT |
| 10 | [widmonstertony/macos-amd-dx12-research](https://github.com/widmonstertony/macos-amd-dx12-research) @9e14ce2 | D3D12 → Vulkan → Metal on Apple's AMD stack | custom · study-only |

Hand-offs for the **GPU Lead** (facts, cite repo + commit + path):
- **Display flip contract:** ga403wm-hackintosh `docs/FRAME-PATH.md` §5 covers what Apple's IOAccelDisplayPipe and IOFramebuffer expect, and how AMDRadeonX6000 completes a flip (`'vbl '`, `'txni'`, `'fstr'`).
- **Bring-up order:** ga403wm-hackintosh `docs/890M-COBALT64-PORT-RESEARCH.md` and `docs/890M-LINUX-DUMP.md` give the PSP → DMUB → SMU → DCN order, VFCT with no ROM BAR, and IOAcceleratorFamily2 layout generation from the kernel collection (`tools/ioaccel_gen_header.py`). 780m-hackintosh covers the same for RDNA3; see gpu-metal-frontends.md.
- **Metal discovery:**
  - AdrenoMetal `IOGPUMetalDeviceShim.h`: IOAccelerator match, `MetalPluginName`, a principal class that subclasses `IOGPUMetalDevice`, and a **non-zero `acceleratorPort`, without which SkyLight falls back to software**.
  - These facts come from macOS 27 arm64. Re-verify on 25G241 (RB-0004a).
- **Present model:** SnapAdreno @a2d43d0 `src/AdrenoDisplay/frame_latch.cpp`: WindowServer keeps two swaps outstanding, and completion is signalled at the scanout copy.
- **Metal frontend options:**
  - AIR → NIR → ACO, following Snapintosh `gpu/air2ir3`.
  - Or AIR → SPIR-V → RADV, following metal2vulkan/AdrenoMetal; the routes are compared in gpu-metal-frontends.md.
  - liberator notes that Tahoe's AMD shader compiler rejects 27's newer AIR render-target forms, so an AIR reader needs versioning per OS.
- **Perf facts:** macOS-DroidVM `TODO.md` (study-only) on the SkyLight `UpdateDisplays`/`nextWakeupTime` frame cap.
- **Minimum Apple-stack contract** (RB-0004a/b), from reims-vgpu @58e33ee:
  - an IOFramebuffer service, plus an IOAccelerator service with `MetalPluginName`/`MetalPluginClassName` set before `registerService` (`docs/graphics-kext/design.md`);
  - a bundle in `/Library/GPUBundles`;
  - user clients: surface (type 0, `guest/kext/src/RgfxSurfaceUserClient.hpp`), display pipe (type 4, selectors 0–9, `RgfxDisplayPipeUserClient.hpp`) and the IOGPU device (type 5, `RgfxIOGPUReplies.hpp`). The type-5 replies must be the exact size, or the MTLDevice is nil.
  - A software-compositor desktop needs only the framebuffer.
- **Navi 31 Metal acceptance matrix:** reims-vgpu `docs/graphics-kext/dgpu-oracle.md` has 52 Metal behaviour questions measured on a Radeon Pro 5300M on 25G241. Adopt the question list; don't copy the probe source.
- **Open question for RB-0004a: which Metal base class?** reims subclasses `IOGPUMetalDevice` (IOGPU family). The AMD X6000 bundles, 780m and Cobalt64 use `MTLIOAccelDevice` (IOAcceleratorFamily2). The reverse-engineer agent should settle this from the installed 25G241 system.
- **gfx11 bring-up order (Navi 31):** 780m-hackintosh @965d83f, `src/navi48-bringup/src/amd/psp_v13_0.cpp`.
  - PSP: LOAD_TOC → TMR → SETUP_TMR → 17 IP firmware loads → RLC autoload. SMU success is judged by its effect, not its response code (`smu_v13_0.cpp`).
  - MES 11: KIQ, then SCH queues (`mes_v11_0.cpp`), then a PM4 fence test (`compute_v11.cpp`).
  - These are ordering facts only. Re-derive register values from IP discovery for GC 11.0.0.
- **Risk if we ever sit under Apple's X6000 upper layer:** Apple's GART flush polls GFX10 offsets and hangs silently on gfx11 (780m `src/apple/AppleHardwareHook.hpp`). Navi 31 would need a gfx10.3 → gfx11 translation layer underneath, which is the shim to avoid. 780m `xlat11_provenance.h` counts the deltas: of 63 seed registers, 31 are identical, 2 moved, 12 repacked, 11 absent and 7 legacy. Raphael (GC 10.3.6) already speaks gfx10.3.
- **Licence check needed:** 780m-hackintosh forks Cobalt64. The provenance of the X6000 "TTL hook" approach (does it descend from ChefKiss work?) was not examined, and Cobalt64 sits in our registry as `reuse: copy`. **License-auditor:** check Cobalt64's provenance before anyone cites the hook design.

### WIRELESS (Ryzentosh-WIRELESS, GPL-3.0-only, MT7922)

| Rank | Repo @ commit | What it gives us | Licence / status |
|---|---|---|---|
| 1 | [retropineaple/ForbiddenItlwm](https://github.com/retropineaple/ForbiddenItlwm) @5271d05 | Apple-native AWDL (IO80211VirtualInterface/AWDLProtocol subclass); vtable audit of 25G241 | driver GPL-2.0 (study-only); `BTLEAdvFixup/` GPL-3.0-only (copy) |
| 2 | [kevineduardo/ax210-airdrop-awdl-hackintosh](https://github.com/kevineduardo/ax210-airdrop-awdl-hackintosh) @35299f9 | IO80211 driver contract; chip-porting checklist naming the mt76 hooks for MT7921/MT7922 | docs/tools MIT (copy); `driver/` GPL-2.0 |
| 3 | [cao5555/mt7925-awdl](https://github.com/cao5555/mt7925-awdl) @45008a2 | MT7925 AWDL hybrid; MediaTek USB BT HCI quirks | Clear BSD · copy (not the userspace receiver) |
| 4 | [Snapintosh/SnapQCC2072](https://github.com/Snapintosh/SnapQCC2072) @244d5c7 | Method for deriving IO80211 contracts from Apple's Broadcom class | MIT · copy (re-derive offsets) |
| 5–8 | Eric-AirportItlwm @f821a0a, AirportItlwm-Tahoe @afe890b (needs OCLP root patches, so it fails parity), AirportItlwm-Tahoe-AWDL @400019b, Sonoma-ReAWDL-Project @e8641a1 | itlwm lineage | GPL-2.0 · study-only |

Hand-offs for the **WIRELESS Lead:**
- **bluetoothd extended-LE-advertising patch:** ForbiddenItlwm `BTLEAdvFixup/`, GPL-3.0-only, so it can be copied. Re-verify its byte patterns on 25G241 and for the MediaTek USB controller.
- **AWDL through Apple's stack:** ForbiddenItlwm `docs/HOW-IT-WORKS.md`, `AWDLBuildGuard.cpp` and `tools/abi/audit_vtable.py` (568 slots on 25G241). Study-only: reimplement from the doc.
- **MT7922 porting checklist:** ax210 `docs/porting-to-other-wifi-chips.md` and `docs/reference/io80211-driver-contract.md` (MIT).
- **MediaTek BT HCI quirks:** mt7925-awdl `docs/FINDINGS.md` milestones 14–16 and 22 cover the control endpoint, the missing type byte, extended advertising only, and the 16-byte interrupt-IN. Don't adopt its userspace AirDrop receiver (a workaround).
- **macOS 27 context:** liberator's "only RTL8922AE works on 27" is engineering status, not a MediaTek limit in macOS. Its 27 route is Linux rtw89 in a userspace daemon behind a BAR/DMA bridge kext; mt7921/mt7925 link but are blocked on BAR 0 and never ran. On 27, with no Wi-Fi driver present, `bluetoothd` can block in `CWWiFiClient interfaces`.

### PLATFORM and tests

- [watchthelight-labs/WTLHackintoshTest](https://github.com/watchthelight-labs/WTLHackintoshTest) @3e6a576 (ISC, copy): 119 probes, including Metal features, VideoToolbox, display modes, AWDL and WindowServer stability, plus an A/B diff report. **Test-engineer / control-plane `tests/`:** use them as acceptance oracles for GPU, WIRELESS and PLATFORM.
- [SongXiaoXi/AppleIGC](https://github.com/SongXiaoXi/AppleIGC) (no licence on GitHub, list only): a third-party Intel I225/I226 driver with a 2026-09 traffic-stall fix. Our board's I225-V is a PLATFORM row; it is parked while the bench has no Ethernet cable.

### EFI / boot (Ryzentosh-EFI)

| Rank | Repo @ commit | What it gives us | Licence |
|---|---|---|---|
| 1 | [summythq/anathema](https://github.com/summythq/anathema) @6045985 | Own Rust UEFI loader (`anathema-xboot`): DT serialiser, boot_args, MH_FILESET header synthesis, kmutil-free KC linker; AI-written | MIT |
| 2 | [lythka/hao-patcher](https://github.com/lythka/hao-patcher) @eb2beab | Kernel patches bound to one exact BootKC (UUID, segment hashes) | MIT |
| 3 | [PureDarwin/xnu-loader](https://github.com/PureDarwin/xnu-loader) @8295cd8 | Real EFI runtime-services hand-off (`src/boot.c:313-407`), DT builder | BSD-3 |
| 4 | [UniXNU/DarwinBoot](https://github.com/UniXNU/DarwinBoot) @59fcf5d | arm64 loader | BSD-2-Patent |
| 5 | [PureDarwin/efi-emulation](https://github.com/PureDarwin/efi-emulation) @6fd5656 | EFI emulation | MIT OR MPL-2.0 |

Hand-offs for the **EFI Lead:**
- **Boot-byte gate:** use hao-patcher's model (`patches/hao-opencore/src/repair_binding.py`, `src/kernel/kc-binder`), which refuses to patch unless the BootKC matches by UUID, segment hashes and Find patterns.
- **Parity note:** OpenCore → Apple `boot.efi` is closer to a real Mac than any own loader. anathema and xnu-loader are references, not replacements.

### macOS 27 and ARM (parked owner ideas)

- **macOS 27 on x86:**
  - Apple's 27.2.1 IPSW still has `RELEASE_X86_64` xnu-13432.41.4 (sha256 `3c931751…`, pinned by anathema, liberator and hao-patcher).
  - The x86_64 dyld caches are in the Rosetta cryptex. About 600 programs are arm64-only.
  - 27 has no x86 platform expert, ACPI, PCI host or GPU drivers, and its `kmutil` refuses x86_64.
  - **Routes:** [nullmoth/liberator](https://github.com/nullmoth/liberator) (PolyForm-NC, study-only; writes its own platform kexts), hao-patcher (relinks Tahoe kexts), anathema (own loader plus an AOT arm64e→x86_64 recompiler).
  - All of them violate parity. hao-patcher is the cleanest recipe to keep on file in case the owner un-parks 27.
- **ARM:**
  - [Snapintosh](https://github.com/Snapintosh/Snapintosh) (EL2 monitor, macOS 27 on Snapdragon X2 Elite + Adreno), [UniXNU](https://github.com/UniXNU/UniXNU), [macOS-DroidVM](https://github.com/Droid-VM/macOS-DroidVM) (study-only), SnapAdreno and macOS-ForSheng **all need an ARM CPU**.
  - On x86, anathema-xlat/rt takes minutes to reach `exec launchd` and fails there: one vCPU, a software MMU, no GPU path.
  - [yaelliethy/orchard](https://github.com/yaelliethy/orchard) (not cloned) boots arm64 Ventura under QEMU TCG on x86 and calls it never practical. Its target is ARM + KVM.
  - A usable Ryzentosh-ARM would need a Rosetta-class JIT, an SPTM/AIC/timebase machine model and a guest Metal → host Vulkan channel, each a multi-year project.
  - [adamikoo/Snapintosh](https://github.com/adamikoo/Snapintosh)'s "validated" claims are contradicted by its own logs.

## Limits of this survey

- **Reddit was mostly unreachable.** Every route tried is logged in [reddit.md](prior-art-2026-12/reddit.md):
  - Direct `.json`/RSS on www, old and api.reddit.com returned 403, 302 or 429, and WebFetch refuses reddit.com.
  - WebSearch `site:reddit.com/r/...` returned no Reddit hits.
  - Public Redlib mirrors sit behind Anubis bot challenges, and we did not try to get around them. Archive.org CDX had almost nothing.
  - **What did work:**
    - The PullPush API for r/Ryzentosh, r/macOSVMs and r/osx86. Its index **ends on 2026-10-12**, so the late-October and November hypervisor PoC posts aren't in it.
    - The public Telegram mirror of r/hackintosh (t.me/s/r_hackintosh). It has titles and redd.it ids but no dates.
  - The RyzenHV announcement ("Hypervisor.framework on AMD Ryzen Hackintosh: Docker Desktop and Windows in Parallels now run", https://redd.it/1xionyr) is the hypervisor PoC post we could identify. AMDVirt and amdhv were found through GitHub.
  - **Owner action, optional:** a logged-in look at r/ryzentosh new/top (Nov–Dec 2026) for further PoCs and comment threads.
- **GitHub recall:** `gh search repos` ran about 90 queries. Multi-word queries often return nothing, and `gh search code` was not used much because of rate limits.
- **Claims:** no repo was built or run. The CPU-HV claims about VZ on 26.7.3 come from amdhv's own records and need our own bench test before ADR-0004 relies on them.
- **Not opened:** `repositories/nvidia-macos-driver` and `repositories/mt7925-macos` (already registered) hold the driver code behind ga403wm-hackintosh's 890M driver and mt7925-awdl's driver side. A GPU or WIRELESS Lead can open them, within those repos' registry status.

## Models used

- Lead (this thread): claude-opus-5-5, effort low.
- Scout: claude-sonnet-5-5.
- Investigators: CPU-HV/PM and EFI/ARM on claude-opus-5-5; GPU/WIRELESS/PLATFORM and GPU Metal frontends on claude-sonnet-5-5.

## State of this branch (write-back, 2026-12-07)

- **Done:**
  - Scout sweep, then four investigator passes.
  - 40 clones in `repositories/`, each licence-gated.
  - Registry and PROJECT_RESEARCH rows, this report and the detail notes.
- **Already flagged to the Orchestrator:** the CPU-HV/PM findings (amdhv as A1 base, VZ ≠ A2, the SMU addresses, F-0003) and the PENRYN/PAT patch findings, for the CPU and EFI Leads.
- **Open follow-ups:** these belong to the Leads; this PR changes no code.
  - **CPU:** licence-audit amdhv before taking it as the A1 base. Run the codesign dump of the VZ XPC entitlements, `HV_FAULT` in `hv_error.h`, and the `_CST`/SMU checks on the Linux bridge. Check the PENRYN entry in our patches.plist.
  - **GPU:** settle the Metal base class question in RB-0004a. Adopt the dgpu-oracle question list. **License-auditor:** check Cobalt64's provenance.
  - **WIRELESS:** port `BTLEAdvFixup` with SPDX headers and a PROVENANCE entry after re-verifying it on 25G241.
  - **Tests:** evaluate the WTLHackintoshTest probes as acceptance oracles.
  - **Owner, optional:** a logged-in look at r/ryzentosh for November–December 2026 posts.
