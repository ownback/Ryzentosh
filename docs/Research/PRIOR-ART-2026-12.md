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
   - **New from the logged-in Reddit pass: Apple's own Navi2x stack runs on RDNA2 iGPUs.** [icex/macos-raphael-igpu](https://github.com/icex/macos-raphael-igpu) (RaphaelGPU, BSD-3) runs AMDRadeonX6000 Metal, HWLibs and VCN on the **Raphael/Granite Ridge iGPU, which is ours**, on **26.7.1 / 25G241, our build**, as a QEMU/VFIO guest. Rembrandt (680M/660M) projects do the same with the Navi 23 stack. Physical display works under passthrough, but nobody has tested it bare metal. The method patches Apple's kexts at runtime, so it is a parity question, not a ready answer. See the GPU section.
   - **No public project has real Metal on a discrete RDNA3/4 card through an Apple-native path.** Community RDNA3/3.5/4 work exists:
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
- 52 new registry entries: 39 cloned, 13 list-only or prohibited.
- **Logged-in Reddit pass (added later the same day):** 14 more clones and 19 more registry entries (14 cloned, 5 list-only). The total is 54 clones and 71 entries.
- Reddit was unreachable anonymously. It was read later through a logged-in browser, read only; see [Logged-in Reddit pass](#logged-in-reddit-pass-novemberdecember-2026) and the limits section.

## Logged-in Reddit pass (November–December 2026)

The owner's Reddit account was logged in to the T3 preview browser. We read old.reddit.com HTML through it, read only: no votes, posts, comments, joins or messages, and the inbox and profile were never opened. Pages were spaced 2.5–3 s apart until Reddit returned 429. We then paused 10 minutes and stopped when the retry also got 429. Method, routes and every post read are in [reddit.md](prior-art-2026-12/reddit.md). The licence gate applied to every linked repo.

**CPU-HV: F-0002 holds.** Parallels on AMD still needs app patching, and that is now confirmed on our build.
- r/Ryzentosh 1xiafzq (2026-10-29, the RyzenHV author): Parallels with Windows 11 on a 5800H under Sequoia runs through "kext + userland shim". It needs the boot-args `rhv_enable_svm=1 rhv_allow_users=1 amfi_get_out_of_my_way=0x1` "so the shim can load into the signed apps", and the author has "to patch each program individually".
- 1xjh342 (2026-10-30): Docker Desktop and VirtualBox 7 run natively, but "Parallels needs a small patch".
- **On our build:** a commenter on Tahoe 26.7.1 25G241 (5900XT, RX 6800 XT, MacPro7,1) ran Parallels 26.5.0 (57613) with Windows 11, 8 vCPUs and 3D on "highest". That was RyzenHV 0.3.0 in shim mode, and "the Parallels patches only match build 57613".
- **Zen 4:** a 7700X + RX 6800 on Tahoe 26.7.2 runs the Android emulator under RyzenHV "with several tweaks".
- `amfi_get_out_of_my_way` breaks DRM (Netflix). That is a concrete cost of the workaround.
- 1xioa07 (2026-11-21, the amdhv author): Virtualization.framework now "runs natively". Tested: Docker Desktop 4.100, Kiri, Colima, VirtualBox 7.2.22, the Android emulator and QEMU hvf. This supports amdhv as the A1 base.

**GPU** (facts only; ranked in the GPU section):
- **RaphaelGPU** ([icex/macos-raphael-igpu](https://github.com/icex/macos-raphael-igpu) @500d51d, BSD-3, r/macOSVMs 1wi1wj9) is a Lilu plugin. It loads Apple's AMDRadeonX6000 framebuffer, HWLibs and MTLDriver on the Raphael iGPU (GC 10.3.6, DCN 3.1.5).
  - The guest runs 26.7.1 25G241 under QEMU/VFIO. Claimed working: Metal compute and render (283 GFLOP/s FP32, about 2,800 fps offscreen, with readback checks), VCN H.264/HEVC encode and decode, IOSurface sharing, and HDMI output with audio.
  - Physical output is only partly qualified, and there is no bare-metal run.
- **The Rembrandt line (RDNA2 680M/660M) uses the same pattern with the Navi 23 stack:**
  - [caoshiyuan0211-blip/macos-kvm-680m](https://github.com/caoshiyuan0211-blip/macos-kvm-680m) (KVM).
  - [winmax2-2022-6800u-hackintosh](https://github.com/caoshiyuan0211-blip/winmax2-2022-6800u-hackintosh) (RembrandtGfx, bare metal).
  - [rthh21/660m-Metal](https://github.com/rthh21/660m-Metal) (all GPL-2.0).
  - [FranciumOS-org/Radeonized](https://github.com/FranciumOS-org/Radeonized) (MIT, its own framebuffer, Metal 3 on Tahoe 26.7, about 22k Geekbench Metal).
  - None is NootedRed-derived; 660m-Metal names NootedRed only in a conflict warning.
- **Navi 31:** the "7900 XT on 26.7.1" posts (1xo7wna, 1xqojwb) are [leolivm/vermilion](https://github.com/leolivm/vermilion), the upstream of our study-only vermilion-xtx. A 7900 XTX user there reports that benchmarks freeze and reboot the machine. r/Ryzentosh users ask how to fix "no full Metal" and a black screen on 7900 XT under Tahoe (1y9m21j, 1y7lf5s, 1ybccz5). Nobody has a clean Navi 31 driver.
- **RDNA3/3.5 iGPU:** nullarc-760m (a NullArc fork, study-only) and an 880M port with no repo. NullNaviHack (Navi 33, "derived from Cobalt64/NullArc") is 404. RedNavi reached WindowServer on Metal (milestone 6, 2026-11-08).
- **RDNA4:** [ekremx25/9070XT-9060XT-Hackintosh-macOS](https://github.com/ekremx25/9070XT-9060XT-Hackintosh-macOS) (MIT, from scratch), AMDRadeonRDNA4 (already known) on a 9600X, and [wh0ami7/vcn-video-decoders](https://github.com/wh0ami7/vcn-video-decoders) (MIT, VCN AV1/VP9 VideoToolbox plug-ins for Navi 21).
- 1yeywui (a 5800HS with Metal on Tahoe 26.7.3) is NootedRed. The only fact taken from it: on Tahoe, 12 of 20 GPU reset reports were in VTMTSComputeFunction (VideoToolbox), and the poster says "Tahoe dropped AppleHDA".

**WIRELESS:**
- [Arxusion/AirportMtkWlan](https://github.com/Arxusion/AirportMtkWlan) v2.4.0 (2026-12-02, r/hackintosh 1yb0iph) claims native Wi-Fi 6, BT Continuity and two-way AirDrop for MT7921/MT7922 and **RZ616 (14c3:0616)** on Tahoe, with no OCLP root patches. It is the base of Ryzentosh-WIRELESS.
- An RZ616 "fully working on Tahoe 26.7.2" report (1xqtaa2, R7 7700). In 1xexbn9, RZ616 attached to an MT7922 driver once its ID was added, and BT used [laobamac/SimpleMtkBtFw](https://github.com/laobamac/SimpleMtkBtFw) (GPL-3.0).
- ForbiddenItlwm's continuity-camera fork (wh0ami7, 1y2mbju) and WCN7850-macOS (a native awdl0 on another chip) are AWDL references.

**Safety (EFI/PLATFORM Leads):** r/Ryzentosh 1x45wgk (2026-10-12). An R7 7700 on a TUF B650M froze during a restart from Sequoia "after tinkering", then would not POST and was RMA'd. The cause is unproven, and it is one anecdote. It still argues for keeping the USB rollback and the EFI lock discipline exactly as they are.

**macOS 27 / ARM (parked):**
- macOS 27.2 boots on a 5950X + RX 6700 XT through [0xfel1x/Stela-Navi22](https://github.com/0xfel1x/Stela-Navi22) (GPL-2.0), a fork of tylertms/Stela (no licence, "translation-based Apple Silicon layer for x86-64 PCs"). It is slow.
- Others: "macOS 27 on AMD via Stambha" (1y84utl), and an RX 9070 XT with Metal on 27 (1xuqd00).
- [OverlordDev/rebar](https://github.com/OverlordDev/rebar) (MIT) is an arm64 → x86_64 JIT by the RyzenHV author.
- All of these stay parked, for the reasons in the macOS 27 section.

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

**Added by the logged-in Reddit pass: Apple's AMD stack on RDNA2 iGPUs.** These matter for the Raphael iGPU (gfx1036) row of Ryzentosh-GPU and for RB-0004c.

| Rank | Repo @ commit | What it gives us | Licence |
|---|---|---|---|
| 1 | [icex/macos-raphael-igpu](https://github.com/icex/macos-raphael-igpu) @500d51d | Apple's AMDRadeonX6000 stack on **our iGPU** on **25G241**, as a VFIO guest: Metal, VCN, HDMI and audio. Raphael-vs-Navi2x deltas, measured | BSD-3 (Lilu, SDK, firmware and Linux notices per file) |
| 2 | [FranciumOS-org/Radeonized](https://github.com/FranciumOS-org/Radeonized) @6e659b4 | Rembrandt with its own framebuffer (`RBAMDFramebuffer`) under Apple's Metal driver; fix for the second (OpenGL) driver image's tiling; registers cite Linux headers | MIT |
| 3 | [rthh21/660m-Metal](https://github.com/rthh21/660m-Metal) @d5937e5, [winmax2-2022-6800u-hackintosh](https://github.com/caoshiyuan0211-blip/winmax2-2022-6800u-hackintosh) @87a01b5, [macos-kvm-680m](https://github.com/caoshiyuan0211-blip/macos-kvm-680m) @9f93bc8 | RembrandtGfx line: Navi 23 stack on 680M/660M, bare metal and KVM; VBIOS read from ACPI VFCT | GPL-2.0 |
| 4 | [wh0ami7/vcn-video-decoders](https://github.com/wh0ami7/vcn-video-decoders) @7943211 | How Apple's VideoToolbox plug-ins reach VCN through X6000/X6800 HWLibs; AV1/VP9 add-on | MIT |
| 5 | [ekremx25/9070XT-9060XT-Hackintosh-macOS](https://github.com/ekremx25/9070XT-9060XT-Hackintosh-macOS) @d48b87f | RDNA4 driver from scratch (Metal, VCN, S3); SIP relaxed for `/Library/GPUBundles` | MIT |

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
- **Raphael iGPU under Apple's stack (from RaphaelGPU @500d51d; facts only, verify each on our machine):**
  - Apple's Metal driver configures Navi2x-sized parameter-cache oversubscription. On Raphael's 256-line parameter cache this deadlocks attribute-heavy draws and causes GPU restart storms, which also wedge VCN. RaphaelGPU clears the setting in every Metal client (`findings/research/tahoe-gfx-deadlock-20261014.md`).
  - The accelerator keeps freed VRAM in a cache that only the sleep path empties. Without sleep it reached 3.2 GB and allocations failed (README, 2026-10-15).
  - The DCN 3.1.5 vs Apple DCN 3.02 register and field map is in `docs/ROADMAP.md` (M6) and `src/DcnTranslation*.hpp`.
  - Patch sites are located by pattern in the loaded images, with no per-build UUID or address list (`src/KernelSiteLocator.hpp`, `UserSiteCatalog.hpp`).
  - **Parity:** this patches Apple's kexts and Metal driver at runtime. A real Mac never runs X6000 on gfx1036, so for us it is research evidence (what Apple's stack expects from a Navi2x-like part), not a shipping design. Whether the iGPU row may use Apple's X6000 stack at all needs an ADR.
- **Licence check, answered 2026-12-07:** 780m-hackintosh forks Cobalt64, so the license-auditor checked Cobalt64 by signals only, without reading any ChefKiss code. Verdict: **clean**.
  - It is not a fork, and a tree-name comparison against NootRX and NootedRed found no overlap.
  - Its credits are RDNA4FB (BSD-3), lemonade-sdk/mac-amdgpu (MIT), and Mesa and Linux amdgpu (reference only).
  - The X6000 TTL hook looks like its own work.
  - The registry keeps `reuse: copy`, per file with notices. For Ryzentosh-GPU it stays facts-only (clean-room).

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
- **Diff against AirportMtkWlan v2.4.0** (2026-12-02): Wi-Fi 6, BT Continuity (AirportMtkBtFw + AirportMtkBtPatcher) and two-way AirDrop on RZ616 with no OCLP root patches. It is our base, so check what landed upstream since our pin. SimpleMtkBtFw (GPL-3.0) is the other MediaTek BT firmware loader.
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

## Delta 2026-12-09 (#74): Reddit since 2026-12-07

- Method: a logged-in, read-only pass over r/Ryzentosh and r/hackintosh since 12-07, with 25 threads read. See [reddit.md](prior-art-2026-12/reddit.md#delta-pass-2026-12-09-74).
- Cloned, study-only and local: [hackintosh-radeon-610m-sequoia](https://github.com/RLuf/hackintosh-radeon-610m-sequoia) (GPU) and [stambha](https://github.com/garvitsurana271/stambha) (ARM).
  - The 610M is the third RDNA2-APU port of the Navi 23 stack pattern. Facts-only for Ryzentosh-GPU.
  - stambha's README makes an MT7922/RZ616 Wi-Fi/BT claim inside a translator stack: README claims, unverified. RTL8852CE is the only Wi-Fi chip it states as working. It stays parked, study-only.
- List only: qwz-macos (WIRELESS), lg-macos (Looking Glass, Intel VM; ai_use unclear and reuse none because of NootedYellow parts; source not read), vibe-nullmoth-xe3-qemu (Intel Xe3 VM) and EpycSequoia (EPYC EFI doc, no code).
- NootedYellow: prohibited. Not cloned and no source read.
- Updates to known repos: anathema has its first Intel real-hardware port (Intel Coffee Lake, via the 0xfel1x fork). nvidia-macos-driver 3.4.1 and liberator beta 11 are installer and firmware-download fixes only; no driver change. RTLAirLink 1.1.0 is out, but none is our hardware.
- No AMD CPU, hypervisor or Navi 31 news in the window.

## Limits of this survey

- **Reddit, first pass: anonymous access was blocked. Second pass: a logged-in browser, read only.** The second pass reached r/Ryzentosh (new listing back to 2026-10-12), r/hackintosh and r/macOSVMs (keyword searches, past year), and read 45 threads with their comments. r/osx86's search returns 404, and r/hackintoshers returned no results. Reddit started returning 429 during the pass. After a 10-minute pause it still returned 429, so 7 low-value threads stay listing only. Update 2026-12-09 (#74): all 7 (1y84utl, 1xbxl5p, 1xwgqxk, 1y17su2, 1xibucz, 1ydfhsh, 1xadwee) were read on 2026-12-09 (#74). Every route is logged in [reddit.md](prior-art-2026-12/reddit.md). First pass:
  - Direct `.json`/RSS on www, old and api.reddit.com returned 403, 302 or 429, and WebFetch refuses reddit.com.
  - WebSearch `site:reddit.com/r/...` returned no Reddit hits.
  - Public Redlib mirrors sit behind Anubis bot challenges, and we did not try to get around them. Archive.org CDX had almost nothing.
  - **What did work:**
    - The PullPush API for r/Ryzentosh, r/macOSVMs and r/osx86. Its index **ends on 2026-10-12**, so the late-October and November hypervisor PoC posts aren't in it.
    - The public Telegram mirror of r/hackintosh (t.me/s/r_hackintosh). It has titles and redd.it ids but no dates.
  - The RyzenHV announcement ("Hypervisor.framework on AMD Ryzen Hackintosh: Docker Desktop and Windows in Parallels now run", https://redd.it/1xionyr) is the hypervisor PoC post we could identify. AMDVirt and amdhv were found through GitHub.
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
  - **GPU:** settle the Metal base class question in RB-0004a. Adopt the dgpu-oracle question list. (The Cobalt64 provenance check is done: clean.)
  - **WIRELESS:** port `BTLEAdvFixup` with SPDX headers and a PROVENANCE entry after re-verifying it on 25G241.
  - **Tests:** evaluate the WTLHackintoshTest probes as acceptance oracles.
  - **GPU (new):** decide in an ADR whether the Raphael iGPU row may sit under Apple's X6000 stack (RaphaelGPU route) or needs its own accelerator. Either way, take RaphaelGPU's measured Raphael deltas as facts to verify.
  - **WIRELESS (new):** diff our base against AirportMtkWlan v2.4.0.
  - **EFI/PLATFORM (new):** note the AM5 brick anecdote (1x45wgk); keep the USB rollback and the EFI lock as they are.
- **Logged-in Reddit pass:** done (Oct–Dec 2026, read only, 45 threads). 7 threads stay listing only because of 429s. Update 2026-12-09 (#74): all 7 (1y84utl, 1xbxl5p, 1xwgqxk, 1y17su2, 1xibucz, 1ydfhsh, 1xadwee) were read on 2026-12-09 (#74). The tab is closed, and Reddit was handed to #17.
