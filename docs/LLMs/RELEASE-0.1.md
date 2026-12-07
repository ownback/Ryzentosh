# Release 0.1.0-alpha: the non-GPU EFI (plan)

Owner, 2026-12-07: "focus on everything else that's not the GPU: get ACPI, PLATFORM, CPU, EFI, everything else not related to the GPU running and a release out! We'll do work on the dGPU and iGPU later." The GPU work is parked after rung 1C-b. The bench belongs to the non-GPU work.

## What 0.1.0-alpha is
One EFI package for this machine (ASUS ROG STRIX B650E-I, Ryzen 9 7900X3D, macOS 26.7.1 25G241, OpenCore 1.0.8). It replaces today's third-party non-GPU pieces with Ryzentosh components where they're ready, and is **GPU-neutral**:
- It ships no GPU kext. It boots to the firmware (GOP) framebuffer through IONDRV, as rung 0b proved: a picture, no acceleration.
- Anyone who wants acceleration today keeps their own GPU stack. On the owner's daily that's Vermilion, which we never bundle or copy.
- Stage **alpha**: a GitHub pre-release on `ownback/Ryzentosh`, with a manifest, checksums, notes, licences and the compatibility matrix.
- **Publishing needs one final confirmation from the owner**, once the release candidate has passed.

## Content target (each line has an owner repo and a gate)
| Piece | 0.1 content | Repo / Lead | Gate |
|---|---|---|---|
| OpenCore 1.0.8 + config.plist | Release config: identity placeholders, no debug boot-args (`-v keepsyms debug phxdebug ipc_control_port_options` removed; `pci=0x8000000` only with justification), `ResizeAppleGpuBars` decided (E3) | Ryzentosh-EFI (Opus) | candidate boot plus RC soak |
| ACPI | SSDT-CPUR, SSDT-EC-USBX from **Ryzentosh-ACPI v0.1.x** (provenance switch: the bytes are already identical, so no boot needed) | Ryzentosh-ACPI (Sonnet) | sha match |
| USB map | **RyzentoshPlatform.kext** (codeless port map) replaces USBToolBox + UTBMap | Ryzentosh-PLATFORM (Sonnet) | candidate boot: every port enumerates at the right speed (the PLATFORM TESTPLAN) |
| T2 stand-in | **RyzentoshSSE removed** (E-1, PLATFORM#4 criteria) | EFI + PLATFORM | candidate boot: no regressions per the #4 criteria |
| NVMe | Internal disk reported as built-in (config property, PLATFORM#13 research); no APST change | PLATFORM + EFI | candidate boot |
| CPU | **RyzentoshCPU.kext v0.1**: CPU sensors as VirtualSMC keys (replaces SMCProcessorAMD) plus the AppleMCEReporter-blocking personality (replaces AppleMCEReporterDisabler). Power management and Hypervisor come later | Ryzentosh-CPU (new Lead, Opus) | build, review, candidate boot: sensors read, no MCE panic, no regressions |
| Wi-Fi/BT | MtkWireless 1.1.3 (third-party, GPL-2.0, binary plus licence plus source link) stays for 0.1. RyzentoshWireless.kext comes later. #4 is documented as a known issue | Ryzentosh-WIRELESS | unchanged |
| AMD_Vanilla patches | **Not in the zip** (no upstream licence). The release ships `kernel-patches.json` (pinned commit) and an inject step, as `efi-stage` does | EFI | the inject step is tested |
| Lilu, VirtualSMC | upstream, pinned | EFI | — |

Removed in 0.1 (workarounds or replaced): RyzentoshSSE, USBToolBox, UTBMap, SMCProcessorAMD, AppleMCEReporterDisabler. Each removal is only made once its replacement has passed its candidate boot. Otherwise the old piece stays and the notes say so.

## Order on the bench (one EFI change at a time, under the lock, each with a dry run, Fable and rollback)
1. GPU rung 1C-b (already packaged), then the GPU is parked.
2. E-1: RyzentoshSSE removed.
3. USB: RyzentoshPlatform.kext in, USBToolBox + UTBMap out.
4. NVMe built-in property, plus the boot-args cleanup (one candidate if the Fable review agrees; otherwise two).
5. RyzentoshCPU.kext v0.1 in, SMCProcessorAMD + AppleMCEReporterDisabler out.
6. **RC**: the release config from the merged pieces. Boot, then a 24 h soak on the dev install: sleep/wake, USB, audio, Ethernet, Wi-Fi/BT, iCloud services, sensors, no panics.
7. release-manager: manifest, checksums, notes, licences, matrix rows. **Owner OK**, then the pre-release.

Each step that passes becomes the new dev EFI baseline: the next candidate builds on it, and the rollback target moves forward.

## Owner decisions (recorded; the defaults apply unless the owner says otherwise)
- SMBIOS model: **MacPro7,1** for 0.1 (the RB-0003c re-evaluation comes later).
- Whether the owner's daily moves to the 0.1 EFI: later, the owner's choice after the RC soak.
- Publishing the pre-release: final OK at step 7.

## Not in 0.1
The GPU (dGPU and iGPU), Ryzentosh-POST (the 0.1 install is a documented manual EFI copy), Hypervisor.framework, CPU power management, RyzentoshWireless.kext, sleep SSDT (only with evidence).
