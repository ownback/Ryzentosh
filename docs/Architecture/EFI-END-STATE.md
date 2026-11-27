# EFI end state (target when Ryzentosh is done)

Agreed with the owner on 2026-11-27. This is the target `EFI/OC` tree after G-Switchover and E4/E5. Each row says
which repo delivers the file. Rule: **one Ryzentosh repo ships one kext, named after the repo.** Upstream files stay
only where a real Mac has the same thing built in, or where we have no reason to replace them.

```
EFI/OC/
├── OpenCore.efi                    acidanthera/OpenCorePkg (upstream)
├── config.plist                    Ryzentosh-EFI (identity inserted only at staging)
├── ACPI/                           Ryzentosh-ACPI (one SSDT per purpose)
│   ├── SSDT-CPUR-B650EI.aml        CPU Processor objects (the firmware only declares ACPI0007)
│   ├── SSDT-EC-USBX-B650EI.aml     EC device macOS expects + USB port power
│   ├── SSDT-SLEEP-B650EI.aml       planned: wake sources (_PRW), sleep/wake (PLATFORM M5 / GPU M1.5)
│   ├── SSDT-GPU-PM-B650EI.aml      planned: dGPU runtime power-down when idle (ADR-0005 option B)
│   └── SSDT-SBUS-B650EI.aml        planned: SMBus device as on a Mac (only if a consumer needs it)
├── Drivers/
│   ├── OpenRuntime.efi             upstream (OpenCore needs it)
│   ├── HfsPlus.efi                 OcBinaryData (a Mac's firmware has HFS+ built in: installer/recovery)
│   └── ResetNvramEntry.efi         upstream, optional ("Reset NVRAM" boot-menu entry)
├── Kexts/
│   ├── Lilu.kext                   upstream (VirtualSMC and RyzentoshWireless's bluetoothd patch need it)
│   ├── VirtualSMC.kext             upstream (SMC; every key backed by real hardware state, ADR-0003)
│   ├── RyzentoshCPU.kext           Ryzentosh-CPU
│   ├── RyzentoshPlatform.kext      Ryzentosh-PLATFORM
│   ├── RyzentoshWireless.kext      Ryzentosh-WIRELESS
│   └── RyzentoshGPU.kext           Ryzentosh-GPU
├── Tools/
│   └── OpenShell.efi               upstream, optional rescue shell
└── Resources/                      only if the graphical picker is chosen (then Drivers/OpenCanopy.efi too)
```

The planned SSDTs are provisional: each one only lands with evidence that macOS needs it.

## What each Ryzentosh kext contains

| Kext | Contains | Replaces (today's EFI) |
|---|---|---|
| RyzentoshCPU | CPU sensors as VirtualSMC keys, CPU power management, CCD/V-Cache topology, AMD-V backend for Hypervisor.framework, the AppleMCEReporter-blocking personality | SMCProcessorAMD, AppleMCEReporterDisabler |
| RyzentoshPlatform | NVMe power management, USB port map (as personalities), what RestrictEvents does today (preferably as OpenCore config data, e.g. PlatformInfo CustomMemory, not process patches), other sensors | NVMeFix, USBToolBox + UTBMap, RestrictEvents |
| RyzentoshWireless | MT7922/RZ616 Wi-Fi, AWDL (AirDrop, Handoff, Universal Clipboard, Sidecar, Continuity; Ryzentosh-AIR merged in), Bluetooth, and the bluetoothd patch (**documented essential workaround**: macOS rejects non-Apple controllers). One GPL-3.0-only kext; MtkWirelessWifi (GPL-2.0-only) is study-only | MtkWirelessWifi, MtkWirelessBT, BlueToolFixup |
| RyzentoshGPU | RX 7900 XTX + Raphael iGPU in one driver (shared display core, PSP/SMU, memory): display, acceleration (kernel side), HDMI/DP audio, iGPU display with dGPU offload, dGPU power-down | VermilionBoot, VermilionAudio |

**Removed without a replacement** (workarounds): AMFIPass, VermilionTrust, RyzentoshSSE.

**Not in the EFI:** the Metal, OpenGL, OpenCL, Vulkan and VideoToolbox user-space drivers, installed into `/Library` by Ryzentosh-POST. Per ADR-0004 (option A, owner 2026-11-28) they load with AMFI relaxed as narrowly as possible: the target is a targeted library-validation exception for our own signed bundles, not a global relaxation. Ethernet (Apple's AppleEthernetE1000) and the USB audio device need no kext.

## config.plist at the end
- SIP as far on as ADR-0004's targeted AMFI exception allows (kexts injected by OpenCore don't need SIP off). Today's AMFIPass/VermilionTrust are replaced by that exception.
- Apple Secure Boot Medium (`SecureBootModel` j160) if it can coexist with the AMFI exception (re-evaluated under ADR-0004). Full Security with ApECID is an owner decision (ADR-0003).
- Empty boot-args: no `-v`, `keepsyms`, `debug`, `phxdebug`, `ipc_control_port_options`, `amtk_awdl_offchan`;
  `pci=0x8000000` only if PLATFORM finds no device-scoped fix.
- The AMD_Vanilla kernel patches stay in config.plist (they must apply before any kext runs) until Ryzentosh-CPU can
  replace some of them. Never committed (no upstream license).
- `ResizeAppleGpuBars` only with evidence (E3).
- SMBIOS MacPro7,1 unless RB-0003c shows a better model.
