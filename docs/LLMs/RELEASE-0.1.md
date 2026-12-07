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
Revised 2026-12-07 01:2xZ: GPU 1C-b deferred (GPU parked); Fable split the NVMe/boot-args step.
1. ~~E-1: RyzentoshSSE removed~~ **done, kept** (EFI#29, live cdbb9206, 01:08Z boot). e1-check PASS WITH COST: the first PassKit call per boot waits ~21 s (passd retries once, 29.6 s), the result is the same as with the stand-in, and there are no crashes or panics. The human UI/desktop-stall check moves to the RC.
2. ~~USB~~ **done, kept** (EFI#35, live 62bdd36c, 05:04Z boot, run after CPU): RyzentoshPlatform v0.1.0-rc1 in, USBToolBox + UTBMap out; verify-live ok, all devices present. The per-port checks need a human, so they're in the RC.
3. ~~NVMe built-in (EFI#31)~~ **done, kept** (live e088b613, 01:57Z boot): P1–P4 and P6 PASS, Device Location Internal; P5 sleep N/A.
4. ~~Hygiene (EFI#33)~~ **done, kept** (live b5ba07d2, 02:01Z boot): ResizeAppleGpuBars 0 (BAR 1 GB → 256 MB at the same base, desktop unchanged); AMFIPass and `ipc_control_port_options=0` out with 0 AMFI denials; `phxdebug` out; HfsPlus → OpenHfsPlus (the HFS+ installer and picker checks are RC items).
5. ~~RyzentoshCPU.kext v0.1~~ **done, kept** (EFI#34, live 90a53a8b, 04:55Z boot; run before USB because USB's tag was late): keys TCXc/PCPT correct, MCE blocked, AppleACPICPU now Apple-published. The load thresholds are being recalibrated: the CPU reaches only ~72 W under macOS (no CPU PM).
6. ~~SIP enabled (csr 0) + SecureBootModel Default (3c)~~ **done, kept** (EFI#36, live 08dac14a, 05:29Z boot): SIP and authenticated root enabled, AppleSecureBootPolicy %01 (j160ap), and every kext links and loads under Secure Boot.
7. ~~Boot-args cleanup (EFI#32)~~ **done, kept** (live 5e137708, 05:41Z boot; boot-args `pci=0x8000000` only): `-v keepsyms=1 debug=0x100` go last, because the on-screen panic is the only panic evidence while `DisableVariableWrite` blocks the NVRAM panic log. `pci=0x8000000` stays (justified in EFI#33: 10-bit tags on GPP7 silence the MT7922 and I225-V).
8. **RC**: release config (`release/` in EFI#30) plus the dev overlay, compared mechanically. Boot, then a 24 h soak with a hands-on owner checklist (sleep/wake, USB, audio, Ethernet, Wi-Fi/BT, iCloud, sensors, Wallet/Safari/Music for E-1, no panics).
9. ~~release-manager: manifest, checksums, notes, licences, matrix rows.~~ **PUBLISHED 2026-12-07 as v0.1.0-alpha (pre-release, eb65561).** **Owner OK**, then the pre-release. Component tags (PLATFORM, CPU, ACPI) are git tags only until then: no public downloads.

**Bench rule (Fable on #12, M1):** test a boot without the MtkWireless kexts only on reltest/release bytes (`Target` 0). With OpenCore logging on (the rc and postrc overlays), the shipped `HaltLevel` turns the missing kext into "Halting on critical error", and the bench stays down until F8 → USB.

Each step that passes becomes the new dev EFI baseline: the next candidate builds on it, and the rollback target moves forward.

## Known limitation found on the bench
- **No system sleep in the GPU-neutral 0.1.** With only the firmware framebuffer (no GPU driver), macOS reports `System sleep preventers: .Display_boot` and never sleeps (verified 2026-12-07 on E-1, NVMe and hygiene; `pmset sleepnow` does nothing). Sleep/wake checks are N/A until a GPU driver exists. A real Mac always has a GPU driver, so this goes in the release notes, not a workaround.

## Licence blockers for a public zip (EFI Lead, 2026-12-07)
- HfsPlus.efi (Apple proprietary) → OpenHfsPlus.efi (step 4).
- AMFIPass (closed, all rights reserved) → removed (step 4).
- USBToolBox (no licence) → leaves in step 2. If USB fails, there is no shippable USB map.
- AppleMCEReporterDisabler (no licence) → leaves in step 5.

## Known-limitation lines for NOTES.md (WIRELESS Lead, 2026-12-07; apply at the final build)
- **AirDrop:** works in both directions but is slow (about 0.3 MB/s, 100 MB in about 5 minutes). The Wi-Fi driver doesn't keep AirDrop's peer-to-peer link (AWDL) in its fast mode (Ryzentosh-WIRELESS#24).
- **iPhone over Bluetooth:** an iPhone pairs, but no Bluetooth connection stays up afterwards. AirPods and other accessories are untested in this RC (#12).
- **AirPlay:** AirPlay to this Mac works over a shared Wi-Fi network. Accept appears when you hover over the request or click and hold it. Peer-to-peer AirPlay (no shared Wi-Fi network) isn't supported by the Wi-Fi driver (#9).
- **Wi-Fi (#4):** after joining a network, the router can be unreachable for up to a few minutes; it recovers by itself. Seen with private and hardware addresses. The cause is suspected on the router side.
- **USB (PLATFORM#17, desk evidence, 2026-12-07):** 10 of 17 mapped ports are confirmed physically (every USB 2 half plus the internal audio and Bluetooth), consistent with the BIOS 4005 `_UPC`/`_PLD` and ASUS's connector counts. **The 6 USB 3 (SS) nodes and the USB 2↔3 pairing come from firmware and spec only; they have never been seen with a USB 3 device.** Worst case: a USB 3 device runs at USB 2 speed on one connector. Front-panel headers are deliberately not mapped (15-port limit). Chipset port 17 is open and harmless.
- Owner results on the RC: Safari/Wallet/Music quick, USB audio works, display sleep works, AirPlay audio and mirroring work. Handoff is untested (needs iCloud). Ethernet is untested (no cable).

## Owner decisions (recorded; the defaults apply unless the owner says otherwise)
- SMBIOS model: **MacPro7,1** for 0.1 (the RB-0003c re-evaluation comes later).
- Whether the owner's daily moves to the 0.1 EFI: later, the owner's choice after the RC soak.
- Publishing the pre-release: final OK at step 9.
- SIP and SecureBootModel: the release aims for SIP on and Apple Secure Boot (Orchestrator default, step 6). If that fails, the notes say what is needed and why.

## Not in 0.1
The GPU (dGPU and iGPU), Ryzentosh-POST (the 0.1 install is a documented manual EFI copy), Hypervisor.framework, CPU power management, RyzentoshWireless.kext, sleep SSDT (only with evidence).
