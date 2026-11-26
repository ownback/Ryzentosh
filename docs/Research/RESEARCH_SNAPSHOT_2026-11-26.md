# Ryzentosh — Prior-Art Research Library

Snapshot: 2026-11-26. I checked each entry against its repo README or a primary page unless it is marked **UNVERIFIED**. Agents must re-check status, license and the latest commit before reusing anything. These projects move weekly.

**License rule for agents:** a repo with **no license is "all rights reserved", not open source.** You may read and study it and cite facts from it. You may not copy its code unless the author grants a license. Reimplement from understanding, or open an issue asking the author to add a license. Record provenance for every adapted file.

---

## 1. GPU drivers — AMD (direct relevance)

| Project | Target | Architecture | License | State (verified) | Use for Ryzentosh |
|---|---|---|---|---|---|
| **ownback/vermilion-xtx** (yours) | RX 7900 XTX, `1002:744c` rev `0xC8` | Fork of Vermilion; adds a third kext, VermilionTrust | Mixed (see Vermilion) | 0.1.0-preview. Verified card listed as **XFX Speedster MERC 310**, VBIOS `113-31XFSHBS1.L04`. HDR broken, HDMI black, no multi-monitor, no sleep, no FileVault, SIP `0x0A03`. Pinned to build 25G241 because the Metal plugin uses private interfaces. | Preserve, mine for hardware evidence, then archive. Its known-issues list doubles as a list of anti-patterns: GPU powered by a script after login; display modes replayed from a Linux capture of one card and one monitor. |
| **leolivm/vermilion** | RX 7900 XT (Navi 31) | VermilionBoot (injected by OpenCore) + VermilionAccel (Aux Kernel Collection) + Metal plugin on Mesa RADV | Own code MIT. Accel and Metal plugin derive from NullMoth and are **PolyForm Noncommercial**. | Accelerated desktop, 2 monitors at 144/165 Hz, hot-plug. No sleep, no GPU audio. | Closest Navi 31 codebase. Beware the license contamination. |
| **Helemen7/RedNavi** | RX 7800 XT (Navi 32, `1002:747E`) | Own kext. Loads PSP + DMCUB firmware and drives DCN 3.2 directly. | BSD-3-Clause (amdgpu register headers MIT) | Pre-alpha (2026-10-28). DP link training, fixed 1080p60, CPU-rendered desktop, can hang. | **Best clean-license reference for GFX11 display (DCN 3.2) and firmware bring-up.** Same IP family as Navi 31. |
| **Almosst-DEV/Cobalt64** | RX 9070 XT (Navi 48, RDNA 4); RDNA 3 listed as future work | Bring-up kext + Mesa RADV ported to Darwin + metal2vulkan + native display | MIT (metal2vulkan LGPL-3.0+) | Preview. GPU-composited desktop on 3 displays, Tahoe 26.6.2, single test PC. | Darwin RADV patches, modular layout, release criteria. |
| **RX4Darwin/AMDRadeonRDNA4.kext** | RX 9070 XT / R9700 | Lilu-free IOFramebuffer (RDNA4FB), built on MacKernelSDK | BSD-3-Clause | README: display only, software rendering, verified on Big Sur 11.7.10, no releases. ChatGPT's "v0.4.0 with Metal/Vulkan/OpenGL" is **not confirmed** by the README I read. | Clean IOFramebuffer structure, EDID, display sleep. |
| **luuumi-dev/nullarc** | Radeon 780M (Phoenix, gfx1103, RDNA 3) | PhxBringup.kext + PhxAccel.kext + NVMTLDriver.bundle (Metal over Vulkan) + RADV + `phxboot` daemon | Own code MIT/GPL-2.0. Some parts derive from NullMoth (**PolyForm NC**). | Tahoe 26.6.2: 120 Hz compositing, Liquid Glass on GPU, display sleep/wake. No external displays, no video decode/encode. | **Most relevant iGPU-side reference (RDNA 3 APU).** Documents that `amfi=0x80` (needed to load an ad-hoc signed WindowServer plugin) **breaks FairPlay DRM** → central to your DRM goal. |
| **lemonade-sdk/mac-amdgpu** | Navi 48 bring-up | — | — | Archived (per Cobalt64 credits) | Historical. |
| **lico88888/RDNA4FB** | RDNA 4 display-only | IOFramebuffer | — | Superseded by AMDRadeonRDNA4 | Historical. |
| **ChefKissInc/NootRX** | RDNA 2 dGPU (Navi 21/22/23) | Lilu plugin that patches Apple's AMD stack | "Thou Shalt Not Profit License 1.5" (noncommercial) | ChatGPT says archived 2026-11-15 and AI-prohibited. **UNVERIFIED**: the page I saw showed no archive notice, and I couldn't read the license text. | Treat as off-limits until an agent has read the LICENSE file. Concept only: adapting Apple's own AMD drivers to unsupported dies. |
| **ChefKissInc/NootedRed** | Vega iGPUs (Raven/Renoir), macOS 10.15–14 | Lilu plugin | Same TSNPL 1.5 | Active. Requires that no GCN5/RDNA dGPU is present. | Same restriction. Not your iGPU generation. |
| **UnifiedRed** | GCN 2/3 APUs on Apple's legacy Polaris stack | Lilu plugin | — | — | Concept reference only. |

## 2. GPU drivers — other vendors (architecture and tooling references)

| Project | What it is | License | Why it matters |
|---|---|---|---|
| **nullmoth/nvidia-macos-driver** | Metal 3 driver for Turing+ on Sequoia 15.x. AIR → SPIR-V → Mesa NVK, kexts from NVIDIA open kernel modules, GSP firmware. Claims ray tracing, mesh shaders, MetalFX, OpenGL, OpenCL, Core ML. | **PolyForm Noncommercial 1.0.0** (translator LGPL-3.0+, NVK changes MIT) | The reference for full-stack layering, Metal plugin loading and recovery. The ancestor of Vermilion and nullarc. |
| **nullmoth/1401** | Windows app that builds an OpenCore EFI + install stick, plus a Mac app that installs the driver post-install. | PolyForm NC | POST-installer UX reference. It does **not** include EFI backup or recovery, so Ryzentosh-POST has to do better. |
| **thanhnndev/nvidia-macos-driver** | ChatGPT says it's a Claude-written fork extended to the Radeon 890M. **UNVERIFIED**: the README on main is upstream NullMoth's. | PolyForm NC | Check its branches and docs for the AMD/agent workflow before relying on it. |
| **tylertms/Stela** | UEFI program with an arm64→x86 translator and a Metal driver that compiles AIR directly to Mesa NIR. | — | An alternative to the AIR→SPIR-V path. Compiling AIR straight to NIR skips SPIR-V. Evaluate for shader-compile latency. |
| **m4j2rpf766-crypto/IntelIGPU-Tahoe** | Custom Alder Lake iGPU driver for Tahoe with a basic Metal subset (InsanelyMac thread). | — | Another from-scratch iGPU accelerator on Tahoe. |
| **pongpan-bk/igpu-silicon-reviver** (+ related repos) | Intel Core 5 120U iGPU driver, i915 port, stated to be built entirely with an AI agent (OpenCode). | — | An agent-built driver workflow. Useful as a cautionary tale too. |
| **tinygrad AM driver / TinyGPU** | Userspace driver for RDNA3/RDNA4 that bypasses amdgpu: PSP/firmware boot, MEC compute queues, SDMA. TinyGPU is an Apple-approved DriverKit extension; ran Qwen on a 7900 XTX. | MIT | **Compact, readable Navi 31 init code (firmware load, GMC, compute queues)**, much easier to follow than Linux amdgpu. Also proof that DriverKit plus a userspace driver is viable for compute. |
| **darlinghq/indium** | Metal implementation on Vulkan 1.3 (C++). | — | Design reference for Metal→Vulkan semantics. |
| **metal2vulkan** (steelbrain; Rust crate on docs.rs) | Metal AIR (LLVM bitcode) → Vulkan SPIR-V. | LGPL-3.0+ | The shader translator Cobalt64 and nullarc use. |
| **Mesa** (RADV, ACO, radeonsi) | AMD Vulkan / GL drivers and compiler. | MIT | Core user-space engine. Also see **KosmicKrisp** (Mesa Vulkan-on-Metal4 for Apple Silicon) for Mesa-on-Darwin build plumbing. |
| **Linux amdgpu + linux-firmware** | Ground truth for Navi 31 IP blocks (GC 11.0.0, DCN 3.2, VCN 4, PSP 13, SMU 13). | GPL-2.0 / MIT headers / firmware licenses | Register headers are MIT. Driver logic is GPL-2. Firmware may be redistributed only under its license. |
| **MoltenVK** | Vulkan on Metal. | Apache-2.0 | Fallback Vulkan path. **Note:** with a RADV-backed driver you can expose RADV as a native Vulkan ICD instead of going Vulkan→Metal→Vulkan. |

## 3. CPU / virtualization

| Project | What | License | State |
|---|---|---|---|
| **OverlordDev/ryzen-hypervisor.framework (RyzenHV)** | Kext implementing the Hypervisor.framework API on AMD-V/SVM so `kern.hv_support`=1. | MIT | Docker Desktop (Intel build 4.97.0), Parallels 26.5 (Win10), QEMU `-accel hvf` work. VirtualBox 7 experimental, VMware Fusion stalls. Sleep/wake and long runs untested. Author tested Ryzen 7 5800H on Sequoia 15.8.1. A 5900X user on 26.7.1 needed the 0.7.4 fix for core bring-up. **Start here.** |
| **zhuowei/HvDecompile** (utmapp fork) | Hand decompilation of Hypervisor.framework. | — | API-semantics reference. |
| **machyve/xhyve**, **HypervisorKit** | Clients of Hypervisor.framework. | BSD / — | Conformance-test material. |
| **AMD_Vanilla** (AMD-OSX) | Kernel patches for AMD CPUs. | — | Current baseline. Goal: shrink or replace patches with a principled kext. |
| **AMDRyzenCPUPowerManagement / SMCAMDProcessor**, **RadeonSensor / SMCRadeonSensors** | CPU PM, SMC sensor keys for CPU and AMD GPU. | — | Sensors for btop/iStat (your Q6). Verify Zen 4 and Tahoe support. |

## 4. Wireless — Wi-Fi, Bluetooth, AWDL/AirDrop (B650E-I: MediaTek MT7922 / AMD RZ616, IDs to be read from the machine)

| Project | What | License | State |
|---|---|---|---|
| **Arxusion/AirportMtkWlan** | Native IO80211/Skywalk driver for MT7921/MT7922 (RZ616). Wi-Fi menu, System Settings, Keychain, auto-join. | GPL-2.0 (firmware under vendor terms) | Tahoe + Sequoia 15.2+. WPA2/3, 11n/ac, aggregation, DMA recovery, sleep/wake done. 11ax in development. **AWDL/Continuity unsupported.** **Primary Wi-Fi base.** |
| **Arxusion/AirportMtk-AWDL** | Separate AWDL R&D. | GPL-2.0 | Phase 1 (virtual `awdl0` recognised by wifid/sharingd) in progress. Sync, master election, peer discovery and data plane are queued. Nothing works yet. |
| **jigyanshu-codes/SimpleMtkWlan**, **YYavicWiFi**, **Hi-Jiajun/AirportMtk-macOS** | Other MT7921/7922 macOS drivers (per ChatGPT). | GPL | **UNVERIFIED** (rate-limited). Cross-check hardware layer and firmware handling. |
| **watchthelight-labs/WTLWireless**, **thanhnndev/mt7925-macos** | MT7925-focused macOS Wi-Fi/BT. | — | **UNVERIFIED.** Bluetooth and AWDL investigation notes. |
| **seemoo-lab/owl** + **OpenDrop** | Open AWDL (C) and AirDrop (Python) implementations from TU Darmstadt, plus the MobiCom '18 / USENIX Sec '19 papers and a Wireshark dissector. | GPL-3.0 | **The protocol spec you'll implement against.** |
| **t4t5/owly / omdrop-owl** | AirDrop on Linux with non-Broadcom cards. Runs AWDL on the AP's channel (6/44/149) so Wi-Fi stays connected. MT7925 works both directions. | — | Clever channel-sharing approach that maps onto MediaTek firmware. |
| **jedbillyb/airdrop-mt7921** | AirDrop receive on Linux with built-in MT7921. | GPL-3.0 | Proof that MT792x radios can do AWDL frames. |
| **maddog860/Sonoma-ReAWDL-Project** | Reverse-engineers how IO80211P2PPeerManager configures AWDL, applied to AirportItlwm. | — | **Documents Apple's internal AWDL call flow**, which is exactly what AIR needs to implement. |
| **Linux brcmfmac AWDL patches** (Andre Eikmeyer) | AWDL on T2 Macs under Linux. Firmware runs the schedule, host configures it. | GPL-2.0 | Shows how Apple splits AWDL between firmware and host. |
| **BlueToolFixup / BrcmPatchRAM** (acidanthera) | BT stack fixups. | BSD | MediaTek BT over USB needs firmware upload plus BlueTool compatibility. |
| **OpenIntelWireless (itlwm/AirportItlwm, IntelBluetoothFirmware)** | Intel Wi-Fi/BT. | GPL | Mature reference for porting a Linux wireless driver to IO80211. |

## 5. Platform, boot, packaging

| Project | Relevance |
|---|---|
| **OpenCore / Lilu / WhateverGreen / AppleALC / VirtualSMC / NVMeFix / USBToolBox / CPUTopologyRebuild** (acidanthera & co.) | Baseline EFI. Each one is a fork candidate under the Ryzentosh-* naming. |
| **perez987/AppleHDA-back-on-macOS-26-Tahoe** | **AppleHDA was removed in Tahoe beta 2**, so analog audio needs re-adding it (a workaround that breaks the sealed system). Your board likely uses a Realtek ALC4080, which is a **USB** codec, so a USB-Audio-class path may be the parity route. Inventory first. |
| **OpenCore Legacy Patcher** | Post-install root patching, KDK handling and the update flow for Ryzentosh-POST. Study how it fetches Apple binaries instead of redistributing them. |
| **DrDonk/unlocker AMD wiki**, **mikigal/ryzen-hackintosh**, **AMD-OSX forum** | Ryzen-specific community knowledge. |

## 6. Agent tooling worth installing (verified exists; versions unchecked)

| Tool | Purpose |
|---|---|
| **morluto/rea** | Reverse Engineer Anything: MCP server + skill + Claude Code plugin (`npx rea-agents setup`). Uses Ghidra, Hopper, IDA or Kuna as the backend. MIT. |
| **Ghidra MCP** (LaurieWired/GhidraMCP, cyberkaida/ReVa, clearbluejar/pyghidra-mcp) | Decompile Apple's AMDRadeonX6000 kexts, the Metal driver bundles and IO80211Family. Hopper also has a built-in MCP. |
| **Codebase graphs**: colbymchenry/codegraph, DeusData/codebase-memory-mcp, sdsrss/code-graph-mcp (Claude Code plugin with `/understand` `/trace` `/impact`), symgraph | Pre-indexed symbol and call graphs so agents stop reading every file. Pick **one**. |
| **XcodeBuildMCP**, Apple developer-docs MCPs | Build, test and docs lookup on macOS. |
| **GitHub MCP / `gh`** | Issues, PRs, releases. |

## 7. Your direct questions

- **How did the RX 6000 series do Vulkan?** It didn't. Apple never shipped Vulkan on any Mac. RX 6000 cards used Apple's own drivers (AMDRadeonX6000 kexts + AMD Metal/GL bundles written by Apple and AMD), and Vulkan was always MoltenVK on Metal. Your stack can beat a real Mac here by shipping RADV as a native Vulkan ICD.
- **DRM.** On real T2 Macs with a supported AMD dGPU, FairPlay (Apple TV+, Netflix in Safari) works through Apple's AMD video-decode path. Two blockers for you: (1) your driver has to implement VCN 4 decode and the hooks FairPlay expects; (2) **any AMFI relaxation breaks FairPlay**, and today's third-party Metal plugins need `amfi=0x80` to load into WindowServer. Solving plugin loading without weakening AMFI is the single most important open research problem for parity. It may turn out to be impossible.
- **iGPU idle, dGPU on demand.** This exists: Windows hybrid graphics and Linux PRIME render offload. On macOS the analogues are the MacBook Pro's automatic graphics switching and multi-GPU Macs, where apps pick a low-power or high-performance `MTLDevice`. A per-boot or per-login switch is the realistic fallback. Raphael's iGPU is basically a Radeon 610M (gfx1036, 2 CUs), so it can drive the desktop but nothing heavy.
- **Tahoe updates.** Tahoe is already at **26.7.3** (2026-11-09). Vermilion is locked to 25G241 by private interfaces. Ryzentosh needs a policy: pin the build and test each point release before allowing it.
- **Licensing conflict.** PolyForm-NC code (NullMoth lineage: Vermilion's accel, nullarc's plugin) cannot be combined with GPL code in one distributed component. Decide early: either Ryzentosh-dGPU avoids NullMoth-derived code entirely (recommended, built from Mesa/MIT and your own code), or the whole dGPU stack inherits the noncommercial terms.

Could not read (GitHub rate-limited): YYavicWiFi, SimpleMtkWlan (jigyanshu-codes), AirportMtk-macOS, WTLWireless, mt7925-macos, RTL8814Native, and the NootRX/NootedRed LICENSE texts. The setup agent should verify them.
