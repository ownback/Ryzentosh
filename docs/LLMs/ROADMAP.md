# ROADMAP

Order set by the owner: dGPU first, then CPU (HV), WIRELESS/AIR and PLATFORM in parallel, then the iGPU. EFI hygiene runs alongside, one change at a time.

Refined 2026-11-27 by the Root Orchestrator (setup checklist item 9). Each milestone lists its sub-steps, the research brief or ADR that gates it, and an exit test. "Exit" always means measured on the owner's hardware (pipeline.md, definition of done). Briefs live in `docs/Research/briefs/`.

## Release 0.1.0-alpha: the non-GPU EFI (owner priority, 2026-12-07) — PUBLISHED 2026-12-07 (v0.1.0-alpha pre-release)
The GPU is parked after rung 1C-b. Next up are ACPI, PLATFORM, CPU and EFI, ending in a GPU-neutral alpha pre-release. Plan, order and gates: [`RELEASE-0.1.md`](RELEASE-0.1.md).

## Gates that cut across milestones
- **G-EFI (ADR-0006, accepted 2026-11-27 as B-manual):** superseded for boot roles by DECISIONS (2026-12-04, 2026-12-05) and ADR-0011: internal `EFI/OC` is BIOS boot #1 (the work/candidate EFI), the daily install boots from the USB known-good via F8, and nothing falls back by itself. Reboots follow the three conditions in efi-and-boot.md; a bad boot is rolled back from the daily install. An optional later step (agent-set firmware BootNext) needs the owner's approval.
- **G-AMFI (ADR-0004, decided 2026-11-28: option A):** our own user-space drivers with AMFI relaxed as narrowly as possible (targeted library-validation exceptions for our signed bundles; a possible Ryzentosh-AMFI replaces AMFIPass/VermilionTrust). FairPlay/DRM stays a goal (RB-0004d finds what breaks and the middle ground).
- **G-Switchover:** the day Ryzentosh-GPU replaces the Vermilion stack in the daily (known-good) EFI. Condition: the Ryzentosh build is at least as good as the live system on every matrix row the live system has (desktop compositing, 1440p@240, Metal apps the owner uses), with no new regressions. Until then Ryzentosh-GPU is tested only through candidate boots on internal `EFI/OC` (BIOS boot #1; the daily boots from the USB via F8), and the live Vermilion stack and the phxboot daemon stay as the owner's daily system. Nothing of ours ever depends on Vermilion's interfaces.

## EFI track (Ryzentosh-EFI, the staging session holds the lock; one change at a time)
- **E1** (Ryzentosh-EFI#4): import the live `EFI/OC` as dotfiles (identity scrubbed to placeholders), a per-kext and per-boot-arg justification table, AMD_Vanilla kernel patches injected by `efi-stage` from a recipe (never committed). All boot-args stay for now: `debug=0x100` until panic-log persistence is proven (Ryzentosh-EFI#6), `phxdebug=1` until G-Switchover/E4, and `amtk_awdl_offchan=0` until WIRELESS replaces the legacy kext (Ryzentosh-WIRELESS#1). Prerequisite: the first boot report from the USB known-good was clean (done 2026-11-27). Tested on internal `EFI/OC` (BIOS boot #1).
- **E2 (optional, owner approval first; ownback/Ryzentosh#1):** agent-set firmware BootNext to the internal candidate, removing the F8 step (moot for candidates since internal is boot #1, DECISIONS 2026-12-04/05 and ADR-0011; it would only matter for picking the daily). Needs `RequestBootVarRouting=false` on the USB config and bridge task 0001 (`efibootmgr -v`).
- **E3:** `ResizeAppleGpuBars`: justify with evidence (ocvalidate says it's unstable with sleep/wake) or remove. Coordinated with dGPU M1.5 (sleep).
- **E4:** replace AMFIPass and VermilionTrust with our own targeted AMFI exception (ADR-0004 option A). Depends on G-Switchover.
- **E-SB:** Apple Secure Boot at Medium (`SecureBootModel` j160, no ApECID; RB-0003d). It's blocked until E4 (AMFIPass/VermilionTrust, custom SIP and unsigned AuxKC kexts gone). Full Security/ApECID is an owner decision, asked then.
- **E-AGDP (test queue, after E1):** RB-0003a's two test boots: (0) an OpenCore DEBUG log that reaches the kernel patcher (does patch 25, AGDP board-id→board-ix, apply at all?), (1) a candidate with only patch 25 disabled. Abort criteria: AppleIntelMCEReporter loads, or a panic. **Restoring `board-id` on IOPlatformExpertDevice may re-arm AppleIntelMCEInterruptController (panic risk on AMD).**
- **E5:** remove every remaining legacy kext as its Ryzentosh replacement passes (RyzentoshSSE, VermilionBoot/Audio, MtkWireless*, …) and keep the kext table current.

## M0: Foundation (setup) — done except the items above
Control plane, safety tooling, USB known-good (boot test pending), inventory, ADRs 0001–0006, Ryzentosh-EFI as a dotfiles repo, Linux bridge.

## M1: Ryzentosh-GPU display parity, dGPU first (clean-room)
Display without acceleration. It's tested through candidate boots (G-EFI) and isn't the daily system before G-Switchover.
- **M1.0 Research + architecture.** RB-0004a question 6 (does 25G241 boot to a desktop with a framebuffer-only GPU, and what breaks) and a dGPU ADR for the display driver model (IOGraphics framebuffer class, how modes, VRR and HDR are exposed to WindowServer the way Apple's AMD framebuffers do it). Linux ground truth from bridge task 0001 (EDID, DCN pipe state, link training) and 0003 (firmware inventory). **Ground truth must cover all three outputs (owner 2026-11-27): dGPU DP (done: 0001/0004 on DP-3), dGPU HDMI, and iGPU HDMI.** Bridge task 0005 repeats 0001's display captures (EDID, dm_dtn_log, DPM/power, modes) per output: dGPU HDMI needs only a cable move; iGPU HDMI needs the iGPU enabled in the BIOS (owner), so it runs with ADR-0005/M6's first iGPU session.
- **M1.1 Bring-up in the kext.** PSP 13 / SMU 13 / DMCUB firmware loading from the user's own system (verified by checksum, never redistributed), GMC init, interrupts. **No user-space step, no LaunchDaemon.** Exit: cold boot and reboot reach a lit framebuffer with phxboot disabled in the candidate.
- **M1.2 Modes.** EDID/DisplayID parsing, 2560×1440@240 and every mode the monitor advertises, DP link training on DCN 3.2. Exit: the Displays pane lists the same modes a Mac lists for this monitor.
- **M1.3 HDR/EDR, VRR, HDMI, hot-plug, multi-monitor.**
- **M1.4 Installer/recovery framebuffer** from the EFI kext alone.
- **M1.5 Display sleep, system sleep/wake ×3, GPU reset** (with E3), and **runtime power-down of an idle, headless dGPU** (BACO/BOCO), which ADR-0005 option B needs (the dGPU idles at 30–50 W today).
- **Exit:** a candidate without phxboot boots, sleeps and wakes three times, and shows all EDID modes. `ResizeAppleGpuBars` is justified or removed (E3).

## M2: dGPU acceleration
IOAccelerator families, command submission (GFX/compute/SDMA rings, MES), GPU VM, fences, the kernel half of whatever G-AMFI picks. WindowServer compositing on the GPU. **Exit:** WindowServer composites on the GPU in a candidate boot, 30 min of normal use without faults.

## M3: APIs
- **M3a Metal** along the G-AMFI path. Exit includes: Apple's poster extensions (DynamicBackgroundPosterExtension, MercuryPosterExtension) run without crashing (RB-0004a question 7 defines the test), Metal feature-set tests.
- **M3b** OpenGL, OpenCL. **M3c** Vulkan as a RADV ICD (MoltenVK is the real-Mac baseline). **M3d** WebGL/WebGPU through Safari's Metal path; WebGPU CTS subset.
- **G-Switchover** is expected here. Then the phxboot LaunchDaemon is removed and E4/E5 start.

## M4: Media and DRM
VideoToolbox decode/encode on VCN 4. T2 media service for real on VCN 4 (RB-0003g). FairPlay: RB-0004d (what disables it here) and RB-0003b/f (T2 dependence) set the requirements; the delivery path must keep AMFI intact (G-AMFI). This milestone never bypasses DRM: it meets the conditions a real Mac meets.

## Order after 0.1 (owner, 2026-12-07): CPU first (RyzentoshCPU phase 2: Hypervisor.framework AMD-V backend + CPU PM), then the GPU (M1 onward).

## M5 (parallel after M1): CPU, Wireless, Platform, ACPI
- **ACPI (Ryzentosh-ACPI, new 2026-11-27):** move the two SSDTs from Ryzentosh-EFI (sources + justification), then one SSDT per purpose as evidence demands: sleep/wake sources, dGPU power-down (with M1.5), Mac devices. Target layout: `docs/Architecture/EFI-END-STATE.md`.
- **SMBIOS and T2 services (ADR-0003, policy accepted 2026-11-27: provide each T2 service for real, never forge Apple-provisioned keys):** RB-0003a/b now (Ryzentosh-EFI), then RB-0003c (model), RB-0003d (Secure Boot, EFI), RB-0003e/f/h (presence reporting, Secure Enclave features, audio/storage; PLATFORM). Any model change is one EFI PR.
- **CPU:** RyzenHV evaluation → Hypervisor.framework parity (Parallels, UTM/QEMU-HVF, Docker, Xcode VM tooling as far as a real Intel Mac supports them), CPU PM and sensors.
- **WIRELESS (owner plan 2026-11-27):** first pick the fork base by testing the candidates on the owner's hardware against the step-0 baseline (EFI PR #10): MtkWireless 1.1.1 (live today), AirportMtkWlan 2.3.3 AWDL beta (tried, rejected: Clipboard Mac→iPhone lost, uplink −15 %, Tx 432), MtkWireless 1.1.3 (next, E-WiFi2). The base is the one that gets furthest and works best. Then Ryzentosh-WIRELESS builds our own MT7922/RZ616 (`14c3:0616`) Wi-Fi + Bluetooth (`0489:e0e2`) kexts on it, and Ryzentosh-AIR takes AWDL → AirDrop → Handoff/Clipboard → Continuity. **License decides part of the choice:** Ryzentosh-WIRELESS is GPL-3.0-only (AirportMtkWlan base). MtkWirelessWifi is GPL-2.0-only (it vendors SimpleMtkWlan + OpenBSD net80211) and can't be merged into GPL-3.0-only code; MtkWirelessBT is GPL-3.0-only. If MtkWireless wins, the Wi-Fi kext has to be its own GPL-2.0-only work (a separate repo or a separately licensed kext), which needs an owner decision. Ryzentosh-WIRELESS#1: retire `amtk_awdl_offchan=0`.
- **AIR (now part of Ryzentosh-WIRELESS, owner 2026-11-27):** AWDL → AirDrop → Handoff/Universal Clipboard → Continuity Camera/Sidecar, all inside RyzentoshWireless.kext.
- **PLATFORM:** USB audio (`0b05:1a5c`), I225-V, NVMe power, sensors, sleep.

## M6: iGPU (in Ryzentosh-GPU, same RyzentoshGPU.kext)
**Target leaning B (ADR-0005, owner 2026-11-27):** the iGPU drives the desktop, and the dGPU is headless, on demand and powered down when idle (Mac Pro / eGPU model). A (one GPU per boot) is the fallback. It's accepted after bridge 0004 (idle power) and RB-0005b (an iGPU output reaches 1440p@240) verify the owner's numbers. RB-0005a (multi-GPU presentation, RE only) and RB-0005b/c may start once M1 is done. Then the owner enables the iGPU in the BIOS when the iGPU Lead asks → Raphael gfx1036 feasibility → A, then B.

## M7: Ryzentosh-POST
Installer/updater/rollback app for user-space components. Recovery and installer get a correct framebuffer from the EFI kexts alone (M1.4). Owner step before it starts: accept the `xcode` plugin's `xcrun agent` install.

## Parked owner ideas (owner, 2026-12-06: "just remember it for now, small steps first")
Not scheduled. Each needs its own research brief before any work.
- **Metal 4 on our driver.** First question (RB-0010): does 25G241 gate Metal 4 to Apple silicon, or can an x86 Metal driver report a Metal 4 family? Only after M3a (Metal 3) works.
- **macOS 27 support.** Follows Apple's release; Apple has said macOS 26 is the last Intel release, so macOS 27 on x86 would need booting an Apple-silicon-only OS on x86, which isn't possible natively. Re-check once macOS 27 ships.
- **"Armintosh"** (owner's word; meaning to be confirmed with the owner). If it means running arm64 macOS on this machine: that isn't possible natively on an x86 CPU, only as full-system emulation, which is far too slow for daily use. Record the owner's intent before any research.
