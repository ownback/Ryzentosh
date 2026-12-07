# Ryzentosh 0.1.0-alpha

An OpenCore EFI folder that boots macOS Tahoe on one specific PC: ASUS ROG STRIX B650E-I with a Ryzen 9 7900X3D. It is an early alpha. It boots, and it is stable on the one machine it was tested on. It has no GPU driver, so there is no graphics acceleration and the Mac never goes to sleep.

> **DRAFT. Not published.** The 24 h soak (started 2026-12-07 06:00:54Z) and the hands-on checks that need a person at the screen are not finished. Everything marked *(pending)* below, and the "Status of this draft" box, must be settled and removed before publishing. Publishing needs the owner's OK.

| | |
|---|---|
| Hardware | ASUS ROG STRIX B650E-I Gaming WiFi, Ryzen 9 7900X3D (12 cores). One machine tested. Nothing else is supported. |
| BIOS | **4005, exactly.** See "Prerequisites". |
| macOS | 26.7.1, build 25G241 only. Automatic updates must stay off. |
| Boot loader | OpenCore 1.0.8 |
| SMBIOS model | MacPro7,1 (you supply your own serial number and identity, see step 3) |
| Security | SIP on (`csrutil` reports enabled), authenticated root on, Apple Secure Boot with `SecureBootModel` Default (j160) |
| Stage | alpha, GitHub pre-release |

## What it is
This is the part of the Ryzentosh project that has nothing to do with the GPU. It replaces third-party pieces with Ryzentosh components where those were ready, and it removes the workarounds that earlier setups needed. It is **GPU-neutral**: it ships no graphics kext. macOS draws on the firmware's framebuffer (a picture, no acceleration). If you want acceleration today you have to bring your own GPU stack. The release does not include one and does not try to work with one.

## What is in it
| Piece | Version | Licence | What it does |
|---|---|---|---|
| OpenCore (`OpenCore.efi`, `OpenRuntime.efi`, `BOOTx64.efi`, `OpenShell.efi`) | 1.0.8 | BSD-3-Clause (+ EDK II BSD-2-Clause-Patent; some parts under other licences, see `LICENSES.md`) | the boot loader |
| OpenHfsPlus | 1.0.8 | BSD | reads HFS+ volumes. Whether it loads a macOS installer from an HFS+ stick is *(pending)*, see the status box |
| **RyzentoshPlatform** | v0.1.0-rc1 | BSD-3-Clause | the USB port map (a codeless kext that Apple's own USB driver reads) |
| **RyzentoshCPU** | v0.1.0-rc1 | MIT | CPU temperature (`TCXc`) and package power (`PCPT`) as VirtualSMC keys, and a block for Apple's machine-check reporter (preventive: the panic it guards against was never reproduced on 25G241) |
| **Ryzentosh-ACPI** | v0.1.0 | MIT | two SSDTs: the 24 processor objects macOS needs to boot, and the embedded controller / USB power fix |
| **Five DSDT patches** (in `config.plist`, `ACPI/Patch`) | n/a | n/a | each removes one condition from BIOS 4005's DSDT so that the chipset's PCIe tree, the chipset xHCI controller and its ports, and three more devices (`DP20.NV00`, `DP00.NV00`, `DP40.EP00` in the DSDT) are always present. They are written against BIOS 4005 byte offsets (see "Prerequisites") |
| **One kernel patch** (in `config.plist`, `Kernel/Patch`) | n/a | n/a | Pike R. Alpha's AGDP `board-id` to `board-ix` patch for the Graphics Device Policy kext, macOS 26 only (`MinKernel` 25.0.0). It does what `agdpmod=pikera` does without WhateverGreen |
| NVMe "built-in" | config property | n/a | marks the NVMe disk at `PciRoot(0x0)/Pci(0x1,0x2)/Pci(0x0,0x0)` as internal, as on a Mac. Only that slot is covered |
| Lilu 1.7.2, VirtualSMC 1.3.8, RestrictEvents 1.1.6 | third party (Acidanthera) | BSD-3-Clause (Lilu and VirtualSMC also contain Apple APSL-2.0 files) | patch engine; SMC emulation; silences Mac Pro memory/PCI warnings |
| NVMeFix 1.1.3 | third party (Acidanthera) | GPL-2.0 for the binary (four files are derived from the Linux NVMe driver; the rest is BSD-3-Clause) | NVMe power management |
| BlueToolFixup 2.7.2 | third party (Acidanthera BrcmPatchRAM) | GPL-2.0 | lets `bluetoothd` accept a non-Apple controller |
| MtkWireless 1.1.3 (`MtkWirelessWifi`, `MtkWirelessBT`), **not in the zip** | third party (Dino-VN) | GPL-2.0-only (Wi-Fi), GPL-3.0-only (Bluetooth); embedded MediaTek firmware under MediaTek's own licence | Wi-Fi and Bluetooth for the MediaTek MT7922 card. You fetch them with `fetch-wireless.py` (install step 5, **before the first boot**); `config.plist` already lists them |

The full list of files, with source, licence and SHA-256 for each, is `MANIFEST.json`. Licence texts and the audit are in `LICENSES.md` and `LICENSES/`.

**Not in the zip:**
- The AMD kernel patches (AMD_Vanilla publishes no licence, so we cannot redistribute them) and any Mac identity. You add both with `prepare-config.py` (step 4).
- The two MtkWireless kexts. They embed MediaTek firmware, and we chose not to redistribute it (next section). You fetch them from upstream with `fetch-wireless.py` (step 5), which checks their SHA-256.

The source code for the GPL-licensed kexts that are in the zip (BlueToolFixup, NVMeFix) is attached to the release as two separate source archives. Lilu, VirtualSMC and OpenCore also contain files under the Apple Public Source License 2.0; their source is public at the tags listed in `LICENSES.md` section 2.

### Why the Wi-Fi and Bluetooth kexts are fetched, not shipped
The MediaTek firmware images inside MtkWireless are MediaTek's, published by linux-firmware under `LICENCE.mediatek`, which allows redistribution but excludes "any other form which would require these files themselves to be covered by" the GPL. MtkWireless compiles them into GPL-licensed kexts and upstream gives no notice for them. We considered shipping the kexts with the licence notice and **rejected** that: whether it counts as the excluded form is a legal question we cannot settle, and fetching from upstream costs one install step and leaves redistribution of the firmware to the project that made that packaging choice. The bytes you get are the same ones tested in the soak (checked file by file). The audit is in `LICENSES.md` section 3. (The project owner may revisit this before publishing.)

## What was removed, and why
Earlier Ryzentosh EFIs on this machine carried these. Each removal was tested on the bench before it was made.

| Removed | Why |
|---|---|
| `HfsPlus.efi` | Apple's proprietary driver; cannot be redistributed. Replaced by OpenHfsPlus (open source). Whether it does the same job for the macOS installer is *(pending)*. |
| AMFIPass | Closed source, "all rights reserved", and it weakened Apple's code-signing checks. It was only there for a GPU stack. |
| `ipc_control_port_options=0`, `phxdebug=1` | Security and GPU-stack boot-args. |
| USBToolBox and UTBMap | USBToolBox has no licence. RyzentoshPlatform does the same job with no code. |
| SMCProcessorAMD and AppleMCEReporterDisabler | SMCProcessorAMD is replaced by RyzentoshCPU. AppleMCEReporterDisabler has no stated licence. |
| RyzentoshSSE | A stand-in that pretended to be a T2 chip so `passd` would stop retrying. A workaround under Apple's own class name. Removing it costs about 21 s once per boot (see limitations). |
| Vermilion kexts (VermilionBoot/Trust/Audio) | The GPU stack. Never part of this release. |
| `-v`, `keepsyms=1`, `debug=0x100` boot-args | Debug leftovers. The boot args are now just `pci=0x8000000`, which stays: without it macOS turns on 10-bit PCIe tags behind the chipset and the Wi-Fi card and Ethernet stop answering. |
| `csr-active-config` 0x0A03, `SecureBootModel` Disabled | SIP is now fully on and Apple Secure Boot is on. All the shipped kexts load under both. |
| Debug file log on the EFI partition, the owner's keyboard layout, bench-only picker settings | Nothing a user should inherit. |

## Prerequisites
Check all of these before you start.

- **The same board and CPU.** ASUS ROG STRIX B650E-I Gaming WiFi, Ryzen 9 7900X3D. Nothing else was tried.
- **BIOS 4005, exactly.** The five DSDT patches in `config.plist` were written against the byte offsets of BIOS 4005's DSDT. On any other BIOS version they are untested: a patch that finds nothing does nothing, so a different DSDT can leave you without chipset PCIe or USB devices. Do not flash a BIOS to make it fit; if yours differs, do not use this EFI.
- **macOS 26.7.1 (25G241), already installed**, on an APFS volume that was installed or updated with **Apple Secure Boot working**. See "Apple Secure Boot: three ways it can fail" below.
- **UEFI boot, firmware Secure Boot off** (OpenCore is not signed for it). The other BIOS options are *(pending)*, see "BIOS settings" below. The iGPU must be disabled.
- **Python 3** on the machine where you prepare the folder (macOS has it with the Xcode command line tools, Linux has it, Windows needs it installed), **and a network connection** for steps 4 and 5 (both download pinned files from GitHub and check their SHA-256).
- **A way back.** Keep a known-good boot option (a USB stick or an entry for your current EFI) until you have booted this once.

### Apple Secure Boot: three ways it can fail
This config turns Apple Secure Boot on (`SecureBootModel` Default, j160). If any of these is true for your macOS install, it will not boot (or not get past the Apple logo) with this EFI:

1. **The Preboot volume has no `.im4m` boot manifests.** This happens when macOS was installed or updated while `SecureBootModel` was Disabled (the usual development setup): the manifests were never written. Fix: copy them from `/usr/standalone/i386` on the system volume into the matching folder on Preboot (OpenCore's `Configuration.pdf`, section on `SecureBootModel`, describes the procedure), or reinstall macOS with this config.
2. **The system volume is not sealed.** Secure Boot needs authenticated root. If you ever ran `csrutil authenticated-root disable` or modified the system volume, the seal is broken; restore or reinstall.
3. **HFS+ install targets.** macOS cannot be installed to, or booted from, an HFS+ volume under this setup. HFS+ is only for reading old installers (OpenHfsPlus).

## Install (manual EFI copy)
Read all of it first. These are not safe steps to run blind. **The order matters: steps 3, 4 and 5 run on the unzipped folder, on your computer, before you copy anything to an EFI partition and before the first boot.**

1. **Check the zip.** Put the zip and `SHA256SUMS` in one folder, then:
   ```
   grep ' Ryzentosh-0.1.0-alpha.zip$' SHA256SUMS | shasum -a 256 -c
   ```
   (`shasum -c SHA256SUMS` alone fails on the assets you did not download.) The checksums are also in this release's description.
2. **Prerequisites.** Go through the list above.
3. **Make your own identity.** `my-smbios.json` with `SystemSerialNumber`, `MLB`, `SystemUUID` and `ROM`, for model **MacPro7,1** (generate them with a tool such as GenSMBIOS and check that the serial is not in use). Do not use anyone else's. The model must stay MacPro7,1, because RyzentoshPlatform's USB map matches on it.
4. **Inject the identity and the AMD patches.** Unzip, then in the unzipped folder:
   ```
   python3 prepare-config.py EFI/OC/config.plist --recipe kernel-patches.json --smbios my-smbios.json --download
   ```
   This downloads `patches.plist` from AMD_Vanilla at a pinned commit, checks its SHA-256 and refuses to continue if it differs, sets the core count (12 for the 7900X3D; use `--cores N` for another CPU), puts the 25 patches in front of the config's own, and fills in your identity. It keeps `config.plist.orig`, changes nothing else and refuses to run twice. Keep `my-smbios.json` private.
5. **Fetch the Wi-Fi and Bluetooth kexts, before the first boot.**
   ```
   python3 fetch-wireless.py EFI/OC/Kexts --download
   ```
   This downloads MtkWireless 1.1.3 from its upstream release page, checks the zip's SHA-256 (`1e6a2403…`) and every file's SHA-256, and writes `MtkWirelessWifi.kext` and `MtkWirelessBT.kext` into `EFI/OC/Kexts`. That is exactly the `BundlePath`/`ExecutablePath` that the shipped `config.plist` lists in `Kernel/Add`; the script reads the config next to the folder and refuses if they differ. It never overwrites.

   **Do not skip it.** With the shipped config, OpenCore 1.0.8 skips a missing injected kext *silently* (`Misc/Debug/Target` is 0, so nothing is logged), and the Mac boots with no Wi-Fi or Bluetooth. **If you turn OpenCore logging on while the two kexts are missing, OpenCore stops with "Halting on critical error".** Run step 5 first, or disable the two `Kernel/Add` entries. (Read from the 1.0.8 source; `ocvalidate` 1.0.8 reports no issues with the kexts absent; booting without them was **not** tested.)
6. **Copy to an EFI partition.** Copy the unzipped `EFI` folder to the EFI System Partition (ESP) of a USB stick, or only `EFI/OC` to an internal ESP.

   > **Shared ESP warning.** If the ESP is shared with another system (Linux, Windows), **never** drag or "Replace" the `EFI` folder in Finder: that deletes the other system's files. Put only `EFI/OC` there, and do not touch `EFI/BOOT/BOOTx64.efi` if another loader owns it (on the reference machine Limine does). Rename an existing `EFI/OC` to `EFI/OC.prev` first (it is your rollback), then:
   > ```
   > mv <ESP>/EFI/OC <ESP>/EFI/OC.prev
   > cp -R EFI/OC <ESP>/EFI/
   > ```
   For a stick you also copy `EFI/BOOT`; this release's `BOOTx64.efi` was **not boot-tested** (see below), so a stick boot through it is itself a test.
7. **Make it bootable and boot it.**
   - **From a stick:** hold the firmware boot-menu key at power-on (**F8** on this board) and pick the stick.
   - **From an internal ESP, with a firmware boot entry.** On Linux, as root: `efibootmgr -c -d <disk> -p <part> -L OpenCore -l '\EFI\OC\OpenCore.efi'` (`<disk>` is the disk, `<part>` the ESP's partition number). `-c` puts the new entry **first** in `BootOrder`; `efibootmgr -o <list>` restores the old order. *(This command has not yet been verified on the reference machine.)* Then pick the entry in the F8 menu, or leave it first.
   - The OpenCore picker shows for 5 seconds. Ctrl+Enter on an entry makes it the default.
   - **Rollback:** delete the entry (`efibootmgr -B -b <number>`), put the old order back with `efibootmgr -o`, remove `EFI/OC` and rename `EFI/OC.prev` back. A stick needs nothing: pull it out.
8. **Check.** In macOS: `csrutil status` says enabled; `nvram boot-args` says `pci=0x8000000`; `kmutil showloaded | grep -iE 'ryzentosh|mtk|lilu|virtualsmc|nvmefix|restrict|bluetool'` lists the kexts (RyzentoshPlatform is codeless, so it never shows in `kmutil`; its effect is that the USB ports work); the Wi-Fi menu works.
9. **Never run a macOS update** on this EFI without checking first. It is built and tested for 25G241 only (the config limits RyzentoshCPU and MtkWirelessWifi to kernels up to 25.99.99).

`EFI/BOOT/BOOTx64.efi` is OpenCore's own fallback loader, unmodified from the official OpenCorePkg 1.0.8 zip (SHA-256 `d0163dfb…`, listed in `MANIFEST.json`). **It was not boot-tested in the soak.** The bench boots `OpenCore.efi` from a firmware entry, so a USB-stick boot through `BOOTx64.efi` is untested here.

## BIOS settings (TODO)
Only one setting is confirmed today. The rest must be confirmed by the owner on the reference machine before this section can be written; no values are guessed here.

| Setting | Status |
|---|---|
| Raphael iGPU | **Disabled** in the BIOS on the reference machine (BIOS 4005). Confirmed. |
| Above 4G Decoding | TODO: to be confirmed |
| Resizable BAR | TODO: to be confirmed |
| CSM | TODO: to be confirmed |
| Firmware Secure Boot | TODO: to be confirmed (OpenCore needs it off) |
| Other options that matter (XHCI hand-off, fast boot, IOMMU, SVM) | TODO: to be confirmed |

## Known limitations
Read these before you install.

- **One BIOS, one macOS build.** BIOS 4005 and macOS 25G241 only (see "Prerequisites"). `MaxKernel` is 25.99.99 for RyzentoshCPU and MtkWirelessWifi: a macOS 27 kernel will not load them.
- **No GPU acceleration.** macOS runs on the firmware framebuffer. The window server works (2560×1440 on the reference machine), but there is no Metal acceleration, and video, games and anything GPU-heavy are slow or unavailable.
- **No system sleep.** Without a GPU driver, macOS keeps the Mac awake (`pmset -g assertions` shows `.Display_boot`). `pmset sleepnow` does nothing. Display sleep (screen off, screen on) is *(pending)*: the owner's check has not run. A real Mac always has a GPU driver, so this is a missing driver, not something to work around. Planned with the GPU driver.
- **The first Apple Pay / PassKit call after each boot waits about 21 seconds.** This is the cost of removing the RyzentoshSSE stand-in. The result is the same as before (the answer is "no"). Opening Wallet or some Safari features right after boot can feel stuck for that long. There are no crashes.
- **No panic log is saved.** `DisableVariableWrite` is on (it was on in every tested boot; whether this board strictly needs it is not proven), and it stops macOS writing its panic log to NVRAM. After a panic the Mac reboots and leaves nothing behind. To see a panic you need a test boot with `-v debug=0x100 keepsyms=1` **and** a custom `csr-active-config` that keeps SIP's kernel-debug bit (0x1 or 0x8) set. That weakens SIP, so do it only for debugging.
- **`TC0P` (the classic CPU temperature key) does not exist.** RyzentoshCPU provides `TCXc` (CPU temperature) and `PCPT` (package power). Some sensor apps look only for `TC0P` and show no CPU temperature. Apps that read `TCXc` show it.
- **NVMe "built-in" covers one slot.** Only the disk at `PciRoot(0x0)/Pci(0x1,0x2)/Pci(0x0,0x0)` is reported as internal. A disk in another M.2 slot is not.
- **Wi-Fi and Bluetooth need install step 5.** They are fetched, not shipped. Skipping it means no Wi-Fi and no Bluetooth, silently with the shipped config (see step 5 for what happens with logging on).
- **Wi-Fi: a router-side outage after re-association** (Ryzentosh-WIRELESS issue #4). After the Mac re-associates with the access point, traffic can stop for about two minutes. Captures with the card's hardware MAC show the same, so the driver is an unlikely cause, but it is not proven. The Wi-Fi driver is third-party MtkWireless 1.1.3.
- **Bluetooth: iPhone pairing failed** in the earlier test with MtkWireless 1.1.1 and was **not retested** on 1.1.3. Headphones (AirPods) connected and played in that test. Controller on and `bluetoothd` accepting it are checked on every soak sample.
- **AirDrop** sees other devices, but transfers were not working in the 1.1.1 test (WIRELESS issue #1); not retested on 1.1.3. **Handoff, Universal Clipboard and AirPlay receive** worked in the 2026-11-27 tests and are **not retested on 0.1**.
- **CPU power management is still the firmware's defaults** (Ryzentosh-CPU finding F-0001). The CPU does boost (5.27 GHz on one thread, 4.96 GHz on all cores measured). Idle power is about 29 W and C-states, the X3D cache-die scheduling, and energy-performance hints are not handled by macOS here.
- **Apple Secure Boot is on.** Kexts you build and sign ad hoc will not load on top of this configuration. A development setup needs SIP lowered and `SecureBootModel` Disabled. The shipped kexts load fine. The three failure modes are above.
- **Not written down yet:** the BIOS settings of the reference machine (only "iGPU disabled" is recorded).
- **Not yet tested at the time of this draft** *(pending, to be updated after the soak)*: the Recovery boot under Secure Boot, a macOS installer on an HFS+ USB volume reaching its UI (the proof that OpenHfsPlus replaces `HfsPlus.efi`), display sleep, the boot screen and picker with the release bytes, restart / shutdown / cold boot after 24 h, Ethernet, audio playback, and each USB port at its correct speed.
- **Apple services** (iCloud, iMessage, FaceTime, Apple Pay) depend on a valid Apple-style identity. The release does not test or promise them. Touch ID, Apple Pay and SEP attestation need Apple's hardware and are never faked.

## Compatibility
Working, limited and not-working features with the evidence for each are in `docs/Hardware/COMPATIBILITY_MATRIX.md` of the Ryzentosh control-plane repository.

## Checksums
`SHA256SUMS` (a release asset) lists the zip, `MANIFEST.json`, and the two source archives (NVMeFix, BrcmPatchRAM). The zip's own SHA-256 is in `SHA256SUMS` and in the release description: it cannot be written in a file inside the zip. The zip is built reproducibly (see `docs/Releases/0.1.0-alpha/CHECKSUMS.md`). The release description also gives the efi-stage `sha_tree` of the staged `EFI/OC`.

## Status of this draft *(remove before publishing)*
| Open item | Needed before publishing |
|---|---|
| RC soak T0 2026-12-07 06:00:54Z | passes at T+24 h (one boot, no panic or report from our kexts) |
| `reltest` boot with the owner at the screen | boot screen, picker, Recovery under Secure Boot, HFS+ installer (OpenHfsPlus replacing `HfsPlus.efi`), desktop time |
| Owner checklist items without a reboot | Safari/Wallet/Music, display sleep, audio, Bluetooth audio, AirDrop/Handoff/Clipboard/AirPlay (not retested on 0.1), per-port USB |
| **USB-stick boot via `BOOTx64.efi`** | the fallback loader was never booted in the soak (the bench uses a firmware entry for `OpenCore.efi`); one boot from a stick, or ship only `EFI/OC` |
| **`efibootmgr` boot entry (install step 7)** | **not yet verified on the reference machine**; the Orchestrator verifies the exact command before publishing |
| **Boot without the MtkWireless kexts, then with `fetch-wireless.py`** | untested: OpenCore skipping the missing injected kexts is from the 1.0.8 source and `ocvalidate`, not from a boot; and `fetch-wireless.py --download` has been run only on a Linux scratch folder. The "without kexts" boot test runs **only on release (`reltest`) bytes** (logging off), never on the `rc`/`postrc` overlays: their logging is on, so the missing kexts would halt the boot |
| BIOS settings section | owner confirms Above 4G / ReBAR / CSM / Secure Boot etc. |
| Zip and source archives built from the final PR #37 | `release.py` runs in `CHECKSUMS.md`; record the zip hash in `SHA256SUMS` and the release description |
| Owner OK | required; the owner may overrule the MediaTek decision (fetch vs ship) at this point |

**After 0.1 (not part of this release):** ship the two MtkWireless `Kernel/Add` entries *disabled* (`Enabled` false), and have `fetch-wireless.py` enable them, so that a user who skips the fetch step can never hit the logging halt. That changes the config bytes, so it needs its own candidate and soak.
