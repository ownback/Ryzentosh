# ROADMAP

Order set by the owner: dGPU first, then CPU (HV), WIRELESS/AIR and PLATFORM in parallel, then the iGPU. EFI hygiene runs alongside, one change at a time.

## M0: Foundation (setup)
Control plane, safety tooling, verified USB known-good, inventory, ADRs 0001–0005, Ryzentosh-EFI as a dotfiles repo.

## M1: Ryzentosh-dGPU display parity (clean-room)
Bring-up without the phxboot script (PSP/SMU/DMCUB firmware from the user's system, verified). DCN 3.2 framebuffer with modes from EDID/DisplayID (2560×1440@240), VRR, HDR/EDR, HDMI + DP, multi-monitor, hot-plug, display sleep, system sleep/wake, GPU reset. **Exit:** the phxboot LaunchDaemon is removed, `ResizeAppleGpuBars` is justified or removed, and Apple's poster extensions don't crash.

## M2: dGPU acceleration
IOAccelerator families, command submission (GFX/compute/SDMA rings), GPU VM, fences. WindowServer compositing on the GPU.

## M3: APIs
Metal (design path per ADR-0004), OpenGL, OpenCL, Vulkan (RADV ICD), WebGL/WebGPU through Safari's Metal path. Conformance: Metal feature-set tests, a Vulkan CTS subset, WebGPU CTS subset.

## M4: Media and DRM
VideoToolbox decode/encode on VCN 4. FairPlay research: needs a delivery path without AMFI relaxation (ADR-0004) plus T2-dependence analysis (ADR-0003).

## M5 (parallel after M1): CPU, Wireless, Platform
- CPU: RyzenHV evaluation → Hypervisor.framework parity (Parallels, UTM/QEMU-HVF, Docker, Xcode VM tooling as far as a real Intel Mac supports it), CPU PM and sensors.
- WIRELESS: RZ616 Wi-Fi (AirportMtkWlan base) + Bluetooth (`0489:e0e2`).
- AIR: AWDL → AirDrop → Handoff/Universal Clipboard → Continuity Camera/Sidecar.
- PLATFORM: USB audio (`0b05:1a5c`), I225-V, NVMe power, sensors, sleep.

## M6: iGPU
Enable in the BIOS (owner). Raphael gfx1036 feasibility → iGPU display with dGPU offload or a clean switch (ADR-0005).

## M7: Ryzentosh-POST
Installer/updater/rollback app for user-space components. Recovery and installer get a correct framebuffer from the EFI kexts alone.
