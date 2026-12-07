**Ryzentosh 0.1.0-alpha: an OpenCore EFI for macOS Tahoe 26.7.1 on one PC. Early alpha, one machine tested.**

An OpenCore 1.0.8 EFI folder for the **ASUS ROG STRIX B650E-I Gaming WiFi** with a **Ryzen 9 7900X3D**, **BIOS 4005 exactly**, **macOS 26.7.1 (25G241) only**. SIP is on, Apple Secure Boot is on (`SecureBootModel` Default), SMBIOS is MacPro7,1 with your own identity. It is **GPU-neutral**: macOS runs on the firmware framebuffer, with **no graphics acceleration and no system sleep** (display sleep works). Nothing else is supported. Read `NOTES.md` (inside the zip) **before** you install: the install order matters and the limitations are real.

**Not in the zip, by design:** the AMD kernel patches (no upstream licence; `prepare-config.py` downloads them at a pinned commit, SHA-256 checked) and the Wi-Fi/Bluetooth kexts (MtkWireless embeds MediaTek firmware; `fetch-wireless.py` downloads the pinned upstream 1.1.3 release, SHA-256 checked). **Run both scripts before the first boot.** Without the kexts macOS boots with no Wi-Fi and no Bluetooth.

## What was tested (reference machine, 2026-12-07)
- RC soak **12 h 27 min** (planned 24 h; the owner ended it early): 29 samples, one boot, no panic, no crash report from our kexts, all checks clean.
- Release config with one bench change (picker `Timeout` 0 instead of the shipped 5; every other byte of `EFI/OC` is the zip's): shutdown, cold boot and restart, the OpenCore picker (Space shows Recovery), **Recovery under Secure Boot**, boot **without** the MtkWireless kexts (skipped silently), `fetch-wireless.py --download` on macOS reproducing the tested tree byte for byte, boot with the fetched kexts (Wi-Fi and Bluetooth up).
- Owner checks: Safari/Wallet/Music, USB audio, display sleep, AirPlay to the Mac (audio and mirroring).

## Not tested
- **Booting from a USB stick through `EFI/BOOT/BOOTx64.efi`.**
- **The `efibootmgr` command in `NOTES.md` install step 7**: not verified on the reference machine.
- **A macOS installer on an HFS+ volume** (OpenHfsPlus replaces Apple's `HfsPlus.efi`).
- Handoff (needs iCloud), Ethernet (no cable), AirPods and other Bluetooth accessories, USB 3 devices on the six SS ports (their map comes from firmware and spec only).

## Known limitations (more in `NOTES.md`)
No GPU acceleration. No system sleep. The first PassKit call after each boot waits about 21 s. Panic logs are not saved. AirDrop works but is slow (about 0.3 MB/s). An iPhone pairs over Bluetooth but no connection stays up. AirPlay to the Mac works over a shared Wi-Fi network (peer-to-peer AirPlay does not). After joining a network the router can be unreachable for a few minutes. Apple services (iCloud, iMessage, Apple Pay, Touch ID) are not promised. BIOS settings beyond "iGPU disabled" are not written down yet.

## Assets and checksums
Check the zip: `grep ' Ryzentosh-0.1.0-alpha.zip$' SHA256SUMS | shasum -a 256 -c`

| Asset | SHA-256 |
|---|---|
| `Ryzentosh-0.1.0-alpha.zip` | `f1bc9c104ec10a62822a11cd646e3829e068c690540b9e2da1e6b5061c853350` |
| `MANIFEST.json` | `e58618a7f361fde4fe74f68161a89eea9f4bee8d5ec7f5c24e29848f9068b85c` |
| `NVMeFix-1.1.3-source.tar.gz` | `85ea27703dbdd2b73ea2ab329bdd28c4e17ea365aa519d11dc5f30487292551d` |
| `BrcmPatchRAM-2.7.2-source.tar.gz` | `41bd78f9581a9a98fa9aa45fdf99a1c8b6744659e5be2e734a5ae41eb240aba7` |
| `SHA256SUMS` | the file listing the four above |

The zip is built reproducibly (stored, sorted, fixed timestamps); `MANIFEST.json` lists every file in it with its SHA-256, source and licence. The efi-stage `sha_tree` of the zip's `EFI/OC` is `70ad70017d40dcd976240f2459ff1fa6b22bb0478d0cfb433660c2ccacc71776` (the soaked tree's was `1edbb245bb53657e9192c0454272c6e6ce99295330d3fddaf4627c15f10c8d7f`: the release config replaces the soak overlay and the two MtkWireless kexts are fetched, not shipped).

## Licences
Mostly BSD-3-Clause. **NVMeFix 1.1.3 and BlueToolFixup 2.7.2 are GPL-2.0**: their source is attached as `NVMeFix-1.1.3-source.tar.gz` and `BrcmPatchRAM-2.7.2-source.tar.gz`. Lilu, VirtualSMC and OpenCore contain Apple APSL-2.0 files; the source tags are named in `LICENSES.md` section 2a. Full audit and licence texts: `LICENSES.md` and `LICENSES/` in the zip. Built from Ryzentosh-EFI commit `cacd04d`, RyzentoshPlatform v0.1.0-rc1, RyzentoshCPU v0.1.0-rc1, Ryzentosh-ACPI v0.1.0.

**Use at your own risk.** Keep a known-good boot option until you have booted this once. Never replace another system's EFI files on a shared ESP.
