# ROADMAP

Order set by the owner: dGPU first, then CPU (HV), WIRELESS/AIR and PLATFORM in parallel, then the iGPU. EFI hygiene runs alongside, one change at a time.

Refined 2026-11-27 by the Root Orchestrator (setup checklist item 9). Each milestone lists its sub-steps, the research brief or ADR that gates it, and an exit test. "Exit" always means measured on the owner's hardware (pipeline.md, definition of done). Briefs live in `docs/Research/briefs/`.

## Gates that cut across milestones
- **G-EFI (ADR-0006):** unattended one-shot boots with automatic fallback. Until it lands, every test boot needs the owner within reach of F8. Needed before any experiment that changes the boot config (RB-0004d, AMFI-off experiments, every kext test).
- **G-AMFI (ADR-0004):** how the user-space driver ships without relaxing AMFI. Decided after RB-0004a and RB-0004b (+0004c). It gates M3 design, not M1/M2 kernel work. Until it's decided, development uses option A in research/alpha builds only.
- **G-Switchover:** the day Ryzentosh-dGPU replaces the Vermilion stack in the daily (known-good) EFI. Condition: the Ryzentosh build is at least as good as the live system on every matrix row the live system has (desktop compositing, 1440p@240, Metal apps the owner uses), with no new regressions. Until then Ryzentosh-dGPU is tested only through one-shot candidate boots, and the live Vermilion stack and the phxboot daemon stay as the owner's daily system. Nothing of ours ever depends on Vermilion's interfaces.

## EFI track (Ryzentosh-EFI, Orchestrator holds the lock; one change at a time)
- **E1:** import the live `EFI/OC` as dotfiles (identity scrubbed to placeholders), a per-kext justification table (why each kext is there, which Ryzentosh project replaces it), drop the leftover boot-args `debug=0x100 amtk_awdl_offchan=0 phxdebug=1`, and `RequestBootVarRouting=false` (ADR-0006, owner approval). Prerequisite: the USB known-good has been boot-tested once (owner, F8). Tested the F8 way.
- **E2:** the ADR-0006 mechanism: `EFI/OC-TEST`, `ryzentosh-priv oneshot-internal-test`, `efi-stage` targeting OC-TEST, then a dry run and a one-shot boot of an unchanged copy. Needs bridge task 0001 (`efibootmgr -v`).
- **E3:** `ResizeAppleGpuBars`: justify with evidence (ocvalidate says it's unstable with sleep/wake) or remove. Coordinated with dGPU M1.5 (sleep).
- **E4:** retire AMFIPass and VermilionTrust from the known-good. Depends on G-AMFI and G-Switchover.
- **E5:** remove every remaining legacy kext as its Ryzentosh replacement passes (RyzentoshSSE, VermilionBoot/Audio, MtkWireless*, …) and keep the kext table current.

## M0: Foundation (setup) — done except the items above
Control plane, safety tooling, USB known-good (boot test pending), inventory, ADRs 0001–0006, Ryzentosh-EFI as a dotfiles repo, Linux bridge.

## M1: Ryzentosh-dGPU display parity (clean-room)
Display without acceleration. It's tested through one-shot candidate boots (G-EFI) and isn't the daily system before G-Switchover.
- **M1.0 Research + architecture.** RB-0004a question 6 (does 25G241 boot to a desktop with a framebuffer-only GPU, and what breaks) and a dGPU ADR for the display driver model (IOGraphics framebuffer class, how modes, VRR and HDR are exposed to WindowServer the way Apple's AMD framebuffers do it). Linux ground truth from bridge task 0001 (EDID, DCN pipe state, link training) and 0003 (firmware inventory).
- **M1.1 Bring-up in the kext.** PSP 13 / SMU 13 / DMCUB firmware loading from the user's own system (verified by checksum, never redistributed), GMC init, interrupts. **No user-space step, no LaunchDaemon.** Exit: cold boot and reboot reach a lit framebuffer with phxboot disabled in the candidate.
- **M1.2 Modes.** EDID/DisplayID parsing, 2560×1440@240 and every mode the monitor advertises, DP link training on DCN 3.2. Exit: the Displays pane lists the same modes a Mac lists for this monitor.
- **M1.3 HDR/EDR, VRR, HDMI, hot-plug, multi-monitor.**
- **M1.4 Installer/recovery framebuffer** from the EFI kext alone.
- **M1.5 Display sleep, system sleep/wake ×3, GPU reset** (with E3).
- **Exit:** a one-shot candidate without phxboot boots, sleeps and wakes three times, and shows all EDID modes. `ResizeAppleGpuBars` is justified or removed (E3).

## M2: dGPU acceleration
IOAccelerator families, command submission (GFX/compute/SDMA rings, MES), GPU VM, fences, the kernel half of whatever G-AMFI picks. WindowServer compositing on the GPU. **Exit:** WindowServer composites on the GPU in a candidate boot, 30 min of normal use without faults.

## M3: APIs
- **M3a Metal** along the G-AMFI path. Exit includes: Apple's poster extensions (DynamicBackgroundPosterExtension, MercuryPosterExtension) run without crashing (RB-0004a question 7 defines the test), Metal feature-set tests.
- **M3b** OpenGL, OpenCL. **M3c** Vulkan as a RADV ICD (MoltenVK is the real-Mac baseline). **M3d** WebGL/WebGPU through Safari's Metal path; WebGPU CTS subset.
- **G-Switchover** is expected here. Then the phxboot LaunchDaemon is removed and E4/E5 start.

## M4: Media and DRM
VideoToolbox decode/encode on VCN 4. FairPlay: RB-0004d (what disables it here) and RB-0003b (T2 dependence) set the requirements; the delivery path must keep AMFI intact (G-AMFI). This milestone never bypasses DRM: it meets the conditions a real Mac meets.

## M5 (parallel after M1): CPU, Wireless, Platform
- **SMBIOS (ADR-0003):** RB-0003a/b now (read-only, Ryzentosh-EFI), RB-0003c after them; any model change is one EFI PR.
- **CPU:** RyzenHV evaluation → Hypervisor.framework parity (Parallels, UTM/QEMU-HVF, Docker, Xcode VM tooling as far as a real Intel Mac supports them), CPU PM and sensors.
- **WIRELESS:** RZ616 Wi-Fi + Bluetooth (`0489:e0e2`). Its first ADR settles the license (AirportMtkWlan is GPL-3.0; the repo is GPL-2.0-only today).
- **AIR:** AWDL → AirDrop → Handoff/Universal Clipboard → Continuity Camera/Sidecar.
- **PLATFORM:** USB audio (`0b05:1a5c`), I225-V, NVMe power, sensors, sleep.

## M6: iGPU
RB-0005a (multi-GPU presentation, RE only) and RB-0005b (board outputs vs 240 Hz) may start once M1 is done. Then the owner enables the iGPU in the BIOS when the iGPU Lead asks → Raphael gfx1036 feasibility → ADR-0005 option A first, option B as the target.

## M7: Ryzentosh-POST
Installer/updater/rollback app for user-space components. Recovery and installer get a correct framebuffer from the EFI kexts alone (M1.4). Owner step before it starts: accept the `xcode` plugin's `xcrun agent` install.
