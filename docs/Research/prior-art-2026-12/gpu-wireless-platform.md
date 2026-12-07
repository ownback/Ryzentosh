# Investigator report: GPU, WIRELESS, PLATFORM prior art (ownback/Ryzentosh#15)

Method: read-only. READMEs, docs, licence files, SPDX/header tallies and selected source headers per repo. Nothing was built or run. No code is quoted. Paths are `repositories/<name>/...`. All clones are shallow (one commit each), so there is no history to judge maturity from; maturity is judged from docs, tests and structure. Hardware claims are the repo authors' own unless marked "evidence in repo".

Excluded per instructions: ChefKissInc, NootedRed/NootRX and forks, amethyst8118/MetalCyan. None were opened. Two repos in the folder list (`nvidia-macos-driver`, `mt7925-macos`) are third-party forks that the in-scope repos link to; I did not open them (see "Not covered").

Cross-cutting findings:

1. **No repo in scope reaches real Metal on RDNA2/3/4 with a driver of its own.**
   - The only AMD Metal acceleration that works is Apple's stock X6000 stack on a Navi21 card (RX 6900 XT, `Hackintosh-AMD-dGPU-Metal-AI`). That is Apple's own driver, with no spoofing and no device-ID work.
   - The only repo with a self-written AMD accelerator and Metal is `ga403wm-hackintosh`, on Radeon 890M (RDNA3.5, DCN 3.5). The Metal path is our-own-accelerator plus a Vulkan-based Metal plugin, not Apple's X6000. The driver source is a PolyForm-Noncommercial fork that is not in these clones.
   - No repo shows Navi31 (7900 XTX) or Raphael on Apple's AMDRadeonX6000 with a device-ID spoof. Absence of evidence only; I did not test or look for it elsewhere.
2. **Wireless: the only Apple-native AWDL path is the Intel/itlwm lineage, specifically ForbiddenItlwm.** It subclasses Apple's `IO80211VirtualInterface` and `IO80211AWDLProtocol` and lets Apple's `wifip2pd` and IO80211 peer manager run AWDL, so AirDrop goes through Apple's stack. The MT7925 repo is a hybrid: Apple's `awdl0`/`wifip2pd` plus a driver-side BLE beacon plus a userspace TLS AirDrop receiver. The userspace receiver and the driver-side beacon are the workaround parts.
3. **Licence:** Ryzentosh-WIRELESS is GPL-3.0-only. The only directly copyable wireless source is `BTLEAdvFixup` (GPL-3.0-only) and the MIT/Clear-BSD/ISC parts. The itlwm drivers are GPL-2.0 (mostly "only" at repo level; inherited OpenBSD and itlwm files are "or later" or ISC/BSD, per file). No LICENSE file in scope contains an AI-use clause. Some READMEs say the code was AI-written (see "AI statements").

---

## TRACK: GPU (ranked by usefulness to Ryzentosh-GPU)

Reminder: Ryzentosh-GPU is clean-room, so every hand-off below is facts-only, even where the licence is permissive.

### GPU-1. `ga403wm-hackintosh`
- Commit: 4692c7370a973a8159281458727b92a9ee3f80d5 (2026-12-04). Licence: Clear BSD (SPDX BSD-3-Clause-Clear), `repositories/ga403wm-hackintosh/LICENSE`, plus `NOTICE.md`.
- **Works (claims, with dated evidence in `docs/STATE-AND-ROADMAP.md`):**
  - ASUS GA403WM, Ryzen AI 9 HX 370, Radeon 890M, macOS 26.7.2 (25G332), 2880x1800 at 120 Hz OLED, Metal for apps, WebGL, VCN H.264/HEVC/VP9/AV1 decode. Codec matrix 58 of 59 pass on 2026-11-18, `docs/VIDEO-CODEC-MATRIX.md`.
  - Frame-path check: 19 pass, 0 fail on 2026-11-25. WindowServer CPU cost is 6.5-7.1 ms per present against about 1 ms on a real Mac (`docs/WS-CPU.md`). The authors list HDR, sleep/wake re-test and AirDrop as unverified.
  - One machine only, one author.
- **Approach (not Apple-native for acceleration):**
  - The 890M driver `NMXGPU` is a source port of Linux amdgpu on a LinuxKPI layer, plus `NMXAccel` (own IOAccelerator) and a Metal-on-Vulkan (RADV) plugin. It is a fork of NullMoth's driver, PolyForm Noncommercial, and not present in these clones. `README.md` and `docs/NULLMOTH.md` describe it.
  - What is in the clone: small kexts. `kexts/StrixAccel` (1664 lines) is a display-only IOGraphicsAccelerator2 subclass. `kexts/StrixGOP` is a GOP-raster framebuffer. `kexts/StrixMetalGate` restores `MetalPluginName`. These were an intermediate step; the stack later moved to NMXGPU.
  - The class layout of Apple's IOAcceleratorFamily2 is generated from the machine's own kernel collection by `tools/ioaccel_gen_header.py`, with a runtime layout gate and a per-build ABI profile (`abi/strix/24H32/ioaccel-profile.json`). That is a reusable technique, not code to copy.
  - Workaround flavour: boot-arg gates, NVRAM-based loop guards, a kernel-side WebKit sandbox exception (`StrixSbxMap`), a WindowServer PAT patch (`docs/WINDOWSERVER-RESEARCH.md`).
- **Facts worth taking for Ryzentosh-GPU (facts only):**
  - `docs/FRAME-PATH.md` section 5, "Closed side (REA)". This is the most valuable item in the GPU track. It records what Apple's `IOAccelDisplayPipe` and framebuffer expect, from static RE of the system KC:
    - The `'vbl '`, `'txni'` and `'fstr'` interrupt registrations.
    - Which transaction field (tx+0x170) carries presentation time.
    - `completeTransaction` and `signalVBLInterrupt` mechanics.
    - How `AMDRadeonX6000_AMDAccelDisplayPipe` completes a flip: flip-done interrupt to tx+0x170 to `signalTransactionInterrupt`.
    - Confidence ratings per finding; function addresses are in the system KC of that build.
  - `docs/890M-COBALT64-PORT-RESEARCH.md` is a bring-up order and a measured hardware table: IP versions, UMA/GART/BAR sizes, and a TMR placement that must not be hard-coded. It has the explicit rule that a PCI-ID change alone is not enough because RADV GPU identity, memory model and display all differ.
  - `docs/890M-LINUX-DUMP.md` lists the Linux boot order of firmware loads: DMUB via PSP, VCN, MES, TMR reserve, SMU init, then DCN. It lists the firmware files for GC 11.5.0 (imu, me, mec, mes, pfp, rlc), PSP 14.0.0 (ta, toc), `sdma_6_1_0`, `dcn_3_5_dmcub`. Strix, not Navi31 or Raphael, but the sequence and the "VFCT vbios, no ROM BAR" fact transfer in principle.
  - `docs/POWER-FLOOR.md` and `docs/POWER-FEATURES.md` have DMUB IPS/PSR facts for DCN 3.5. Not the same DCN as Navi 31 (3.2) or Raphael (3.1.5).
  - `docs/FRAME-PATH.md` also notes that Apple's family drivers set `tx+0x170` only if the driver left it zero, and that completion is polled each vblank unless the driver registers flip-done.
- **Quality:** high volume, heavy documentation, dated evidence discipline, many `step NN` install scripts (workaround-heavy). README says almost all code was written by an AI (Claude) and tested on one laptop.
- **Licence:** Clear BSD for `kexts/`, `macos/`, `scripts/`, `test/`, `tools/`, `docs/`. `efi/` is derived from `nullmoth/1401` (PolyForm Noncommercial) and is explicitly not Clear BSD. NMXGPU/NMXAccel fork: PolyForm Noncommercial (not copyable into a GPL/clean-room project). No AI clause in LICENSE or NOTICE.
- **Reuse:** facts-only for Ryzentosh-GPU. Do not copy any code.

### GPU-2. `AdrenoMetal` (UniXNU)
- Commit: bfb49d4e7230e03898a51dea0d51c2ba79e69645 (2026-12-02). Licence: MIT at root; per-file SPDX: 113 MIT, 2 BSD-2-Clause-Patent, 3 GPL-2.0-or-later OR LGPL-3.0-or-later (these three are under `bridge/licenses/metal2vulkan`, not our concern).
- **Works (claims):**
  - macOS 27.3 (`26C5035r`) end-to-end rendering, live window dragging, zero-copy linear textures on a Snapdragon device (Adreno 740, "sheng"), arm64. Wrong ISA and wrong macOS for us.
  - Evidence in repo is host tests (`tools/test-*.py`, `bridge/*_host.*`), not on-device logs.
- **Approach:**
  - Metal frontend (`NativeBridgeMetalFrontend.mm`, 7966 lines) over `metal2vulkan` and Turnip, loaded through Apple's own discovery: `IOAccelerator` match, `MetalPluginName`, `NSBundle`, principal class, `initWithAcceleratorPort:` (header comment in `NativeAdrenoMetalPlugin.mm`).
  - `IOGPUMetalDeviceShim.h` records what WindowServer needs from an `IOGPUMetalDevice`: `+[IOGPUMetalDevice registerAcceleratorService:]` only takes a plugin class that subclasses `IOGPUMetalDevice`; a non-zero `-acceleratorPort` is required for SkyLight to composite with Metal (`WSGetDefaultMetalAccelerator`), otherwise it falls back to software (`CompositorSW`); unknown IOGPU selectors get a stub that returns 0.
  - `OriginalAcceleratorABI.h` shows the macOS accelerator base is `IOAccelerator` (136 bytes, no overrides beyond destructors and `getMetaClass`) and that IOGPU's Metal discovery matches `IOServiceMatching("IOAccelerator")`.
  - So it goes through Apple's real IOAccelerator/IOGPU/Metal-plugin discovery, which is the parity-preferred shape. Its translation layer (Metal to Vulkan to Turnip) is a replacement for the vendor Metal driver, not a shim of Apple's AMD driver.
- **Quality:** large and test-covered on the host side; an AGENTS.md shows heavy AI-agent use (no AI clause in LICENSE). Not usable on x86 as is.
- **Reuse:** the Metal-plugin registration facts are the useful part (facts-only for Ryzentosh-GPU). The MIT licence would allow copying, but the clean-room rule says do not.

### GPU-3. `IrisXeMetal-Driver-macOS`
- Commit: 076c250fa41ec4f622f298f249cde236dc8b4670 (2026-12-07). **No LICENSE file** at the root (`ls` shows none; README "Legal" says "contains no Apple code" and nothing about reuse), so all rights reserved: study-only.
- **Works (claims):**
  - Intel Tiger Lake Iris Xe (8086:9a49) on macOS Sequoia (designed for Tahoe compatibility). Authors rate Display 100%, GPU-drawn desktop 90%, Metal for apps 65%, H.264 hardware decode 70%, "full acceleration" 75%. These are the author's own estimates, not measurements.
- **Approach:**
  - Own `IrisXeCore`, `IrisXeFB`, `IrisXeAccel` (IOAccelerator, IOAccelDisplayPipe), `IrisXeAGDC` and a Metal driver bundle `IrisXeMTLDriver.bundle` in `/Library/GPUBundles` (`src/metal/IrisXeMTLDriver.m`, about 1330 lines), with an own shader compiler (`src/compiler/xe_compile.cpp`, 4619 lines).
  - Interface knowledge comes from names and observed behaviour of Apple's Ice Lake driver (`tools/dump-metal-driver-interface.sh` records symbol names only).
  - This is the closest architectural analogue to what Ryzentosh-GPU wants (own IOAccelerator, Apple's Metal framework, a plugin bundle), but for Intel hardware, with a large number of boot-arg fallbacks (README table) and an apps allow-list (`/Library/Preferences/irisxe-apps`), which are crutches by the parity rule.
- **Quality:** substantial (24k lines in `src/`), but one author, no tests in the tree beyond `scripts/irisxe-*test.sh` on-device scripts, and an installer that wants kexts split between OpenCore and `/Library/Extensions`.
- **Reuse:** study-only. For Ryzentosh-GPU record facts from `tools/metal-research/README.md` and the interface-dump script (what a third-party MTLDevice bundle must implement), not code.

### GPU-4. `Hackintosh-Navi44-Lab`
- Commit: 6b088ba47a1b9f1bc2493cc03e12e2dae94d1d18 (2026-10-14). Licence: BSD-3-Clause (`LICENSE`), with exceptions listed in `NOTICE`: Apache-2.0 WITH LLVM-exception (`llvm-ELF.h`), AMD MIT notices (`linux-discovery.h`, `clearstate*.h`), Mesa MIT patches. Derived from `RX4Darwin/AMDRadeonRDNA4.kext` at 49f7f20c00dd154384418078f8a09e79c400a06a. No AI clause.
- **Works (claims):** nothing on hardware. README: "CPU-only", real GPU display, Vulkan/Metal, WindowServer and kext build all unverified; hardware init is rejected for all ASICs in this branch. The authors do not call it deployable. RDNA4 Navi44/48, not our silicon.
- **Approach:** host-side parsers and models: EDID, AtomBIOS, IP discovery, firmware requirement sets, ELF code objects, a Darwin adapter contract. Upstream tree under `development/AMDRadeonRDNA4-Navi44/src` includes PSP, DMUB, DCN timing, GPU VM, PM4, SDMA, IH (untested here; "hardware source not added to host build").
- **Facts:**
  - `docs/firmware-and-discovery.md`: IP discovery binary v1.0-v1.3/v2.0, IPDS v3/v4; 32 and 64-bit base handling; firmware common header v1.0 only, CRC not verified, PSP v2 and package ordering unsupported.
  - `docs/darwin-adapter-m8.md`: kernel-side lifetime and serialisation rules.
  - Useful as a checklist of bounds checks for parsing discovery tables and firmware headers (applies to Navi 31 and Raphael).
- **Quality:** the testing discipline is good (fixed seeds, sanitisers, offline gates), but it is a prototype on a different generation. AI-driven workflow is visible (`docs/macos-codex-handoff.md`).
- **Reuse:** facts-only for GPU; BSD-3 would allow copying, clean-room says no.

### GPU-5. `Hackintosh-AMD-dGPU-Metal-AI`
- Commit: c8d639c781afe95a80fee54774320d397a64f83b (2026-06-25). Licence: MIT. No AI clause.
- **Works (claims):** llama.cpp (GGML_METAL) and PyTorch MPS on x86 macOS (15 preferred) with an RX 6900 XT (Metal 3 reported via `system_profiler`). Evidence: pasted terminal output and one screenshot.
- **Approach:** user-space only, no driver. The GPU runs on Apple's stock AMD stack. Useful fact: on RDNA2 with Apple's stack, `GGML_METAL_CONCURRENCY_DISABLE=1` is needed or compute fails; PyTorch MPS `F.linear` in float16 gives NaN (monkey patch shown in `Unlock x86 MPS.md`). These are application-level workarounds, not driver facts.
- **Reuse:** none for the driver. A possible small input for a GPU compute acceptance test (RDNA2 reference).

### GPU-6. `macos-amd-dx12-research`
- Commit: 9e14ce2d15deaac24f72b54ae2a58093201c44c9 (2026-12-06). Licence: `LICENSE` is MIT, scoped to new tools in `public/`, `scripts/`, docs and two probe sources, with third-party trees under their own terms (`LICENSES/`: LGPL-2.1, Apache-2.0, vkd3d-proton, Wine). The task brief called it "custom licence, study-only"; the actual text is MIT-with-scope-statement. Study-only is still the safe reading for the derived patches and bundled libraries. No AI clause found.
- **Works:** experimental; D3D12 to Vulkan to MoltenVK to Metal on an Intel Mac with Radeon Pro 5600M, macOS 26.7.1, Stellar Blade at 6.6 to 9.7 FPS. "Not yet playable" per README. Only that GPU/OS pair is validated.
- **Approach:** user-space translation above Apple's stock AMD driver (`AMDRadeonX5000`-class on that Mac). Nothing about kernel drivers, firmware or display.
- **Reuse:** none for Ryzentosh-GPU. Possibly interesting later as an acceptance workload for Metal correctness; its `docs/TESTING.en.md` probes are the relevant part.

---

## TRACK: WIRELESS (ranked by usefulness to Ryzentosh-WIRELESS, MT7922, GPL-3.0-only)

### WL-1. `ForbiddenItlwm`
- Commit: 5271d05e224987004f71fce303347aa3597f203f (2026-12-07). Licence: GPL-2.0 for the driver (README; LICENSE is GPLv2 text); `BTLEAdvFixup/` is **GPL-3.0-only** (own LICENSE and SPDX in `kern_start.cpp`). Per-file split: 34 files under `itl80211/openbsd/net80211` and 4+ under `itlwm/hal_iwx` carry "any later version" or ISC/BSD notices (OpenBSD/itlwm heritage); the 35 `include/AWDL*.hpp` files and `ForbiddenItlwm/*.cpp` AWDL glue carry no licence header (only the repo-level GPL-2.0). Intel firmware has its own licence. No AI clause in LICENSE. The README says most of the driver, RE and tests were written with Claude.
- **Works (claims, project's test machine):**
  - Intel AX211, macOS 26.7.1, iPhone 11.
  - AirDrop both directions (about 20-33 MB/s), Handoff, Universal Clipboard, iMessage, Instant Hotspot (with flags) while normal Wi-Fi stays connected.
  - Users report AX200/201/210 and 26.7.2/26.7.3. Evidence in repo: a large host test suite (`tests/awdl_*.cpp`, 30+ files), `docs/TESTED-HARDWARE.md`. Hardware logs are not in the clone.
- **Approach (Apple-native AWDL):**
  - `docs/HOW-IT-WORKS.md`: Apple's IO80211 AWDL peer manager and `wifip2pd` stay unchanged. The driver subclasses `IO80211VirtualInterface` and `IO80211AWDLProtocol` (`ItlAWDLInterface`, creating `awdl0`) and matches Apple's vtable slot for slot; `tools/abi/audit_vtable.py` checks 568 slots on 25G241.
  - The driver advertises the AWDL capability so `wifip2pd` requests the interface, then does the radio work Intel firmware lacks: a second firmware MAC context (listener) on 149/80 or 44/80, Block Ack, a send gate that follows the peer's 16-slot channel sequence, and from 0.7.0 a scheduler that follows macOS's own plan and requests firmware session protection.
  - Per-build guard (`ForbiddenItlwm/AWDLBuildGuard.cpp`): AirDrop only starts when the IO80211 tables and kernel match verified builds. That is the right parity-safe pattern.
  - Workaround parts: `BTLEAdvFixup`, a Lilu plugin that patches `bluetoothd` in memory (exact byte patterns per macOS build, with an APFS integrity-check hook) so `bluetoothd` takes its extended-advertising path on a third-party controller; boot flags `-itlawdl*`; announcement-copy hacks that read Apple data layouts.
- **Quality:** the best-structured of the group: host-tested protocol modules (election, schedule, block-ack, peer cache), CHANGELOG, SECURITY.md, a compatibility checker, a "check-my-mac" tool that reads Apple's code on the user's machine. One author, heavily AI-assisted, and still beta.
- **What MT7922 can reuse:**
  - Design: the `awdl0` interface shape, the vtable audit, the build guard, the listener plus schedule split.
  - Copyable into GPL-3.0-only: `BTLEAdvFixup/*` (GPL-3.0-only). Caveat: the byte patterns are exact bytes of `bluetoothd` builds; RZ616's BT is a MediaTek USB controller, so the HCI parts need re-checking, and the page-patching part also overlaps with `BlueToolFixup`. Also copyable: the "or later" and ISC/BSD files in the OpenBSD net80211 trees, with notices kept.
  - Not copyable: GPL-2.0-only driver files and the unlicensed `include/AWDL*.hpp` and glue; ask the author or reimplement from `docs/HOW-IT-WORKS.md`.
  - The firmware-facing parts (Intel MAC contexts, session protection) are chip-specific and do not map to MT7922 firmware.

### WL-2. `ax210-airdrop-awdl-hackintosh`
- Commit: 35299f918fd70b8e95880bdcf2995dc48642a38e (2026-11-16). Licence: split. `driver/AirportItlwm` and `driver/BlueToolFixup`: GPL-2.0 (SPDX GPL-2.0-only on 8 changed files; a change notice per GPL-2 s.2(a) in `CHANGES-FROM-UPSTREAM.md`). Everything else (docs, tools, scripts, CI): **MIT** (root `LICENSE`). Exception: `tests/unit/awdlcoex/` is GPL-2.0. No AI clause. The README asks that AI use be disclosed in PRs.
- **Works (claims):** Intel AX210 on an AMD Ryzen 5 5600G desktop (SMBIOS MacPro7,1, OpenCore 1.0.8), Tahoe 26.7.2 (25G332) and Sequoia 15.8.1. AirDrop iPhone to Mac works; Mac to iPhone works but slow (1 MB/s or 38-49 s for 12 MB); discovery flaky (workaround `killall sharingd`); QUIC over `awdl0` needs OpenCore `PowerTimeoutKernelPanic` off. The authors state it is behind ForbiddenItlwm.
- **Approach:** same Apple-native route (IO80211Family AWDL peer manager, `awdl0` Skywalk interface), earlier port from crazyhulk plus later phases ported from ForbiddenItlwm (GPL-2.0). BLE via `BlueToolFixup -btlfxadvsets`.
- **What it adds for us:** the MIT docs and tools are the useful part and are copyable.
  - `docs/reference/io80211-driver-contract.md`: the contract between IO80211Family and a driver (vtables, AWDL data counters leading to data mode, infra counters leading to "Infra Priority", properties the system expects, what is not given to the family).
  - `docs/porting-to-other-wifi-chips.md`: a concrete MT7921/MT7922 checklist: what AWDL needs from the chip and firmware (off-channel dwell with start notification, second MAC address ACKed by the chip, RX for foreign BSSID, raw mgmt/data TX with TX status, observable TX timing, host clock alignment) and which `mt76` hooks to inspect (remain-on-channel, P2P device, mgmt_tx).
  - `docs/how-awdl-works.md`, `docs/reference/awdl-protocol-notes.md`, `docs/reference/bluetooth-ble-advsets.md`, `docs/research/*`, and tools `tools/kc/kcsyms.py`, `vtcheck.py` (read-only vtable and symbol checks against your own kernel collection).
- **Quality:** good documentation and an A/B test log; one tested machine; CI present.

### WL-3. `mt7925-awdl`
- Commit: 45008a2fd523cc64509775a65ee03df60f495503 (2026-11-11). Licence: Clear BSD (`LICENSE`); patches are derivative of `thanhnndev/mt7925-macos` (BSD-3-Clause-Clear). No AI clause. Clear BSD is GPL-compatible, so copyable into Ryzentosh-WIRELESS with notice, with the caveat that the patches apply to upstream `mt7925-macos` code that includes an `mt76`-derived hardware layer (ISC) and I did not open that repo.
- **Works (claims, `README.md`, evidence in `docs/FINDINGS.md`, 24 milestones):**
  - MT7925 (PCI 14c3:0717, BT USB 0E8D:0717) on macOS 26 (25G332).
  - A real Mac (macOS 12) and an iPhone discover the machine; a macOS sender completes `/Discover`, `/Ask` and `/Upload`. Receiving 238 KB and 7 KB PNGs was verified.
  - Wall: unicast AWDL TX is acknowledged only about 7% of the time; transfers above 48-131 KB collapse. The authors attribute it to the AWDL window schedule handed over by `wifip2pd`. iOS senders stop after `/Discover`.
  - Receive-only, not a full AirDrop.
- **Approach, answers to the brief's questions:**
  - AWDL itself: partly Apple's path. The upstream driver (`itlmt7925Native`, on `thanhnndev/mt7925-macos` branch `dev/awdl`) exposes `awdl0` through IO80211/Skywalk, and Apple's `wifip2pd` pushes the schedule; the driver also follows the AWDL election itself (driver-side). FINDINGS milestone 8: an earlier self-built IO80211 skeleton was abandoned (stuck on vtable patching and missing private types).
  - BLE beacon: **driver-side**, not through Apple's stack. The `bt-beacon/MtkBtFw-fe.patch` makes the Bluetooth firmware-loader kext program LE extended advertising directly over USB: HCI commands go to the control endpoint with no packet-type byte, events come from interrupt-IN 0x81 (max packet 16), and legacy advertising commands return 0x0C so only extended advertising works (milestones 14-16). The reason: macOS's `bluetoothd` fails its Broadcom vendor commands on this controller (STATUS 408, `LE_InitMultipleAdvertising` fails).
  - AirDrop service and receiver: **userspace reimplementation**. `receiver/awdlsvc.c` registers `_airdrop._tcp` on `awdl0` with `kDNSServiceFlagsIncludeAWDL`, and `receiver/airdrop_rx.py` is a Python TLS server that speaks `/Discover`, `/Ask`, `/Upload` (243 lines). It runs after login. This is exactly the category the parity rule calls a workaround.
  - Later notes (2026-11-09) explore returning to the system Bluetooth path (`mtkbt_system=1`, hand the USB interface to `bluetoothd`, `BtLeDlFix`, a 25G332-specific pattern) but record it as unproven.
  - Driver changes (`driver/itlmt7925-awdl.patch`, 247 lines): AWDL TX ring 16 to 64, 12 Mb/s fixed rate, IBSS BSS/STA records (off by default), and a sniffer bandwidth-mapping bug fix. Corrects the sniffer `ch_width` table (0 for 20/40, 1 for 80, 2 for 160, 3 for 80+80). That firmware fact is relevant to MT7922 (mt792x family firmware).
- **What MT7922 can reuse:** facts (HCI quirks of MediaTek USB BT controllers, ch_width table, window lateness metrics) and, licence-wise, the Clear BSD patches. The userspace receiver is not an acceptable end state.
- **Quality:** a good engineering log with counters behind each claim; small, partial result; hardware is MT7925 not MT7922.

### WL-4. `SnapQCC2072`
- Commit: 244d5c7f4117bf42c5b1276a23d5b53aecff2895 (2026-10-23). Licence: MIT (77 files SPDX MIT). No AI clause. README states no Linux code is included (ath12k and MHI used as references only).
- **Works (claims):** Qualcomm QCC2072 on an ASUS Zenbook A16 (Snapdragon, arm64) macOS guest. Scan, WPA2, DHCP and ping shown only through a host-driven bring-up harness. Joining from the Wi-Fi menu is not finished. Built against the macOS 27 KDK (`KDK_27.0_26A428`), arm64e. Not Tahoe x86, not MediaTek, and not working.
- **Approach:** native Apple interface: `SnapintoshQCC2072Interface` is a subclass of `IO80211InfraProtocol` (on `IO80211SkywalkInterface`), with Skywalk TX/RX pools (src/SnapintoshQCC2072Interface.cpp), WCL event/key/scan handlers (`src/native-wcl-*.c`) that read Apple's request payloads at documented offsets and refuse unknown schema versions. The `re/` scripts derive each class's contract from Apple's concrete implementation (`AppleBCMWLANSkywalkInterface`) in the KDK and report failures rather than guess. The class headers are not distributed.
- **Reuse:** MIT, so copyable into GPL-3.0-only. The most useful thing is the method (contract recovery from Apple's concrete Broadcom class, fail-closed parsing), plus the WCL scan/key/event payload offsets for macOS 27 as a cross-check for 25G241. The x86 Tahoe layouts may differ; verify against our own KDK before use.

### WL-5. `Eric-AirportItlwm`
- Commit: f821a0a2d3fea46a0ed015abf73eb571115098c1 (2026-12-02). Licence: GPL-2.0 (README and LICENSE). SPDX seen: BSD-3-Clause, GPL-2.0 OR BSD-3-Clause, GPL-2.0. No AI clause.
- **Works (claims):** Intel BE200 (Wi-Fi 7) on macOS 26.7.3, 6 GHz, 320 MHz, 2882 Mbit/s; WPA3-Personal and OWE. AWDL/AirDrop "in development: native peer cache and bidirectional pre-pairing observed on BE200/macOS 26.7; AirDrop lists remain empty". Instant Hotspot in development. Claims macOS 14 to 27.
- **Approach:** native Skywalk/WCL interface on the laobamac itlwm lineage, uses the system's Wi-Fi stack (README: do not combine with OCLP "Modern Wireless" root patches). AWDL follows ForbiddenItlwm for AX cards and uses a standing P2P group owner on MLD firmware (BE cards) (`AirportItlwm/AirportItlwmAWDLPlane.cpp`, `AirportAWDL.cpp`).
- **Reuse:** study-only (GPL-2.0, mixed). Mainly useful as a second view of the same native IO80211 interface. Not a source for MT7922.

### WL-6. `AirportItlwm-Tahoe` (kgp-macPro)
- Commit: afe890b768f0b241f66bace631415ef00bd35ff9 (2026-11-22). Licence: GPL-2.0 (LICENSE). SPDX seen: GPL-2.0 OR BSD-3-Clause, GPL-2.0-or-later (one file), GPL-2.0. `CREDITS.md` states AI-assisted development (OpenAI Codex CLI); there is no AI clause in the licence.
- **Works (claims):** 2.0.0 is "regular Wi-Fi" for BE200, AX210, AX211, AX201 on Tahoe 26.6.2/26.7 with AppleVTD; AirDrop is a beta (R49) with bidirectional transfers recorded on BE200 and AX210, with "delays and failed attempts also recorded".
- **Approach (workaround under the parity rule):** it needs OCLP-CustoMac root patches that restore the Ventura legacy wireless stack (`IO80211FamilyLegacy`), so it is explicitly not a native Tahoe Skywalk frontend ("This is not a native Tahoe/Sonoma Skywalk frontend port", README). Root patching of system files conflicts with the parity goal.
- **Reuse:** none for Ryzentosh-WIRELESS. The AppleVTD / system IOMapper DMA-mapping discussion in `INSTALL.md` and `docs/` may be relevant as a general fact (our board runs with IOMMU settings), but that is Intel NIC-specific DMA code.

### WL-7. `AirportItlwm-Tahoe-AWDL`
- Commit: 400019bacbc6025806597664acb8bcfc77eb71cc (2026-11-04). Licence: GPL-2.0 (fork of AirportItlwm-Tahoe, same Ventura-legacy dependency). `CREDITS.md` has an AI-assistance statement; no AI clause in the licence.
- Experimental Intel 9560 (IWM) AWDL. Earlier experiments exchanged AWDL traffic; no confirmed AirDrop. Same legacy-stack workaround. Not useful beyond what WL-1 and WL-2 give.

### WL-8. `Sonoma-ReAWDL-Project`
- Commit: e8641a15ee02d3355634cecddabea6d163c55996 (2026-11-19). Licence: GPL-2.0 (LICENSE; SPDX seen GPL-2.0 and GPL-2.0 OR BSD-3-Clause). No AI clause found.
- "Development concluded". Intel AX210 on Sonoma. Native `awdl0` through IO80211/Skywalk, multicast RX, MAC sync with the firmware's MAC1, partial peer-to-peer AirPlay. No working AirDrop. Sonoma only; superseded by ForbiddenItlwm. Study-only, low value.

---

## TRACK: PLATFORM

### PL-1. `WTLHackintoshTest`
- Commit: 3e6a5764272114716481b1299f536886363e79d4 (2026-10-31). Licence: ISC (`LICENSE`, Copyright 2026 watchthelight). No AI clause. Compatible with any Ryzentosh licence.
- **What it is:** a 119-check feature test for macOS on PC hardware (`ft.py` 320 lines, `probes.py` 387 lines, 9 small Swift and Obj-C probes in `probes/`: Metal caps and feature sets, MPS, VideoToolbox, AVFoundation play-back, ScreenCaptureKit, display modes, audio). Fourteen areas, results as JSONL plus a markdown table, plus a pass-A/pass-B diff report (`ft.py report A B`) with tolerances. Developed on macOS 26.7.1; targets 15 and 26.
- **Evidence:** this is a harness, not a driver; its own proof is the described outputs, there is no CI or unit test. The README documents a guard-file mechanism so GUI probes wait until a driver rollback guard is confirmed, and a `FT_PW` environment password for four sudo probes (never written to disk, per README).
- **Parity relevance:**
  - The Metal probes (`mtlfeat.m`, `metalcaps.m`, `mpsci.swift`) and the VideoToolbox hardware-decode probe (`vtprobe.swift`) are directly usable as acceptance oracles for Ryzentosh-GPU on Navi 31 and Raphael.
  - The display probes (all CG modes, mode switch held 10 s, gamma round trip, EDR headroom, brightness read-back) match our display targets.
  - The network area includes an AWDL check and guided AirDrop, Instant Hotspot and Continuity Camera items, relevant to Ryzentosh-WIRELESS.
  - The WindowServer PID and crash-count reliability check is a cheap regression signal.
  - Caveat: some probes are guided (human dialogs), and a few change display mode or Wi-Fi state (`--risky`). Run only on the bench with the EFI rollback ready.
- **Reuse:** copyable (ISC) into `tests/` of the control plane or the Ryzentosh-POST/test tooling, with attribution. Quality is solid for a test harness; one author.

---

## AI statements (not licence clauses; noted because the owner asked for "AI clauses")

Searched every LICENSE/NOTICE/CREDITS in scope for AI-related terms. No licence text restricts AI use or training. Statements that code is AI-written or AI-assisted:
- `repositories/ga403wm-hackintosh/README.md`: "Almost all code was written by an AI (Claude)".
- `repositories/ForbiddenItlwm/README.md`: "built with the use of AI (Claude)".
- `repositories/AirportItlwm-Tahoe/CREDITS.md` and `AirportItlwm-Tahoe-AWDL/CREDITS.md`: AI-assisted development (OpenAI Codex CLI).
- `repositories/Hackintosh-Navi44-Lab/docs/macos-codex-handoff.md` and `repositories/AdrenoMetal/AGENTS.md`: agent workflow files.
- `repositories/ax210-airdrop-awdl-hackintosh`: asks contributors to disclose AI use.

## Not covered / limits

- Did not open `nvidia-macos-driver` (PolyForm Noncommercial, NMXGPU/NMXAccel source) or `mt7925-macos`; both are the real implementations behind `ga403wm-hackintosh` and `mt7925-awdl` and are in the folder but outside this brief. The AWDL driver-side code for MT7925 lives in `mt7925-macos` branch `dev/awdl`.
- Did not verify any hardware claim; all were taken from READMEs and docs.
- Shallow clones: no commit history; I could not check the age or churn of any file.

---

## Hand-off table

| # | Repo @ commit | Path | What it does | Licence | Status | For Ryzentosh repo / track |
|---|---|---|---|---|---|---|
| 1 | ForbiddenItlwm @ 5271d05e224987004f71fce303347aa3597f203f | `repositories/ForbiddenItlwm/BTLEAdvFixup/` (kern_start.cpp, BTLEAdv*.hpp) | Lilu plugin that patches `bluetoothd` in memory so a third-party controller gets extended LE advertising; HCI fix-ups; APFS-integrity hook | GPL-3.0-only | copyable (same licence as Ryzentosh-WIRELESS); re-verify patterns on 25G241 and for MediaTek USB BT | Ryzentosh-WIRELESS: the "bluetoothd patch" essential workaround |
| 2 | ForbiddenItlwm @ 5271d05 | `repositories/ForbiddenItlwm/docs/HOW-IT-WORKS.md`; `ForbiddenItlwm/AWDLBuildGuard.cpp`; `tools/abi/audit_vtable.py` | Reference design for AWDL through Apple's IO80211: `awdl0` as subclass of `IO80211VirtualInterface`/`IO80211AWDLProtocol`, vtable audit (568 slots on 25G241), per-build guard | GPL-2.0 (driver) | study-only; reimplement from the doc | Ryzentosh-WIRELESS: AWDL |
| 3 | ax210-airdrop-awdl-hackintosh @ 35299f918fd70b8e95880bdcf2995dc48642a38e | `repositories/ax210-airdrop-awdl-hackintosh/docs/reference/io80211-driver-contract.md`, `docs/porting-to-other-wifi-chips.md`, `docs/how-awdl-works.md`, `tools/kc/` | IO80211 driver contract; a chip-porting checklist naming mt76 hooks for MT7921/MT7922; read-only kernel-collection vtable tools | MIT (docs, tools); driver trees GPL-2.0 | docs and tools copyable; do not copy `driver/` | Ryzentosh-WIRELESS: AWDL on MT7922 |
| 4 | mt7925-awdl @ 45008a2fd523cc64509775a65ee03df60f495503 | `repositories/mt7925-awdl/docs/FINDINGS.md` (milestones 14-16, 22), `bt-beacon/MtkBtFw-fe.patch`, `driver/itlmt7925-awdl.patch` | MediaTek USB BT HCI quirks (control endpoint, no type byte, extended advertising only, interrupt-IN 16 bytes), sniffer ch_width table, AWDL TX ring and window-lateness findings | Clear BSD | copyable (GPL-compatible, notice kept); the userspace receiver is a workaround, do not adopt | Ryzentosh-WIRELESS: Bluetooth and AWDL facts for MT7922 and RZ616 BT |
| 5 | SnapQCC2072 @ 244d5c7f4117bf42c5b1276a23d5b53aecff2895 | `repositories/SnapQCC2072/re/` (`recover-controller-abi.py`, `interface-contract.py`), `src/native-wcl-*.c`, `src/SnapintoshQCC2072Interface.cpp` | Method for deriving IO80211 class contracts from Apple's concrete Broadcom class in a KDK; fail-closed WCL scan/key/event payload parsing; Skywalk pools | MIT | copyable; arm64e/macOS 27 offsets must be re-derived for 25G241 | Ryzentosh-WIRELESS: native IO80211 interface |
| 6 | ga403wm-hackintosh @ 4692c7370a973a8159281458727b92a9ee3f80d5 | `repositories/ga403wm-hackintosh/docs/FRAME-PATH.md` section 5 | What Apple's IOAccelDisplayPipe/IOFramebuffer need and how AMDRadeonX6000's display pipe completes a flip (`'vbl '`, `'txni'`, `'fstr'`, tx+0x170) | Clear BSD (docs) | facts-only (GPU clean-room) | Ryzentosh-GPU: Accelerator and Framebuffer components |
| 7 | ga403wm-hackintosh @ 4692c73 | `repositories/ga403wm-hackintosh/docs/890M-COBALT64-PORT-RESEARCH.md`, `docs/890M-LINUX-DUMP.md`, `tools/ioaccel_gen_header.py`, `abi/strix/24H32/ioaccel-profile.json` | Bring-up order and measured hardware table for an RDNA3.5 APU; firmware-load order (PSP, DMUB, SMU, DCN); VFCT/no-ROM-BAR fact; technique for generating IOAcceleratorFamily2 class layouts from the kernel collection with a runtime gate | Clear BSD | facts-only (Strix, not Raphael/Navi 31; transfer in principle) | Ryzentosh-GPU: HW services and bring-up plan |
| 8 | AdrenoMetal @ bfb49d4e7230e03898a51dea0d51c2ba79e69645 | `repositories/AdrenoMetal/IOGPUMetalDeviceShim.h` (comments), `NativeAdrenoMetalPlugin.mm` header, `OriginalAcceleratorABI.h` | What Metal discovery requires: IOAccelerator match, `MetalPluginName`, principal class must subclass `IOGPUMetalDevice`, non-zero `acceleratorPort` or SkyLight falls back to software | MIT | facts-only (GPU clean-room); facts are from a macOS 27 arm64 build, re-verify on 25G241 | Ryzentosh-GPU: Metal plugin registration (ADR-0004 area) |
| 9 | IrisXeMetal-Driver-macOS @ 076c250fa41ec4f622f298f249cde236dc8b4670 | `repositories/IrisXeMetal-Driver-macOS/README.md` (architecture diagram), `tools/dump-metal-driver-interface.sh`, `tools/metal-research/README.md` | Component split of an own IOAccelerator plus MTLDriver bundle in `/Library/GPUBundles`; how interface names were collected from Apple's driver | no licence file (all rights reserved) | study-only (facts, no code) | Ryzentosh-GPU: architecture comparison |
| 10 | Hackintosh-Navi44-Lab @ 6b088ba47a1b9f1bc2493cc03e12e2dae94d1d18 | `repositories/Hackintosh-Navi44-Lab/docs/firmware-and-discovery.md`, `docs/darwin-adapter-m8.md` | IP-discovery parsing rules and bounds, firmware header validation limits (no CRC, PSP v2 unsupported), kernel-side lifetime rules | BSD-3-Clause (mixed, see NOTICE) | facts-only (GPU) | Ryzentosh-GPU: HW services parsers |
| 11 | WTLHackintoshTest @ 3e6a5764272114716481b1299f536886363e79d4 | `repositories/WTLHackintoshTest/probes/` (`mtlfeat.m`, `metalcaps.m`, `mpsci.swift`, `vtprobe.swift`, `display.swift`), `ft.py`, `probes.py` | Acceptance probes: Metal features, VideoToolbox decode, display modes, AWDL, WindowServer stability; A/B diff report | ISC | copyable with attribution | Control plane tests / test-engineer; Ryzentosh-GPU, -WIRELESS, -PLATFORM acceptance |
| 12 | Hackintosh-AMD-dGPU-Metal-AI @ c8d639c781afe95a80fee54774320d397a64f83b | `repositories/Hackintosh-AMD-dGPU-Metal-AI/README.md`, `Unlock x86 MPS.md` | RDNA2 compute on Apple's stock stack: required env flag and an fp16 `F.linear` NaN issue | MIT | copyable (docs); low value | Ryzentosh-GPU: compute acceptance notes |
