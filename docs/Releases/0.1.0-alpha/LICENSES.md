# Licences and audit: Ryzentosh 0.1.0-alpha

Audit date 2026-12-07. Scope: every binary and text file in the zip (`MANIFEST.json`). Method: each upstream release zip was downloaded and compared byte for byte with the RC tree; each licence was read from the upstream repository at the pinned tag; source headers were grepped for other licences; the firmware images were matched to published linux-firmware revisions. This is an engineering audit, not legal advice.

The licence texts are in `LICENSES/` . Nothing in the zip is under a licence that forbids redistribution. The MediaTek firmware (section 3) is **not** in the zip: the two MtkWireless kexts that embed it are fetched by the user with `fetch-wireless.py` (owner decision, 2026-12-07; the owner accepted it at the publish OK).

## 1. Verdict per shipped piece
| Piece | Licence found | Ship? | Obligation we meet |
|---|---|---|---|
| OpenCore.efi, OpenRuntime.efi, BOOTx64.efi (OpenCorePkg 1.0.8) | BSD-3-Clause (`LICENSE.txt` of OpenCorePkg); links EDK II libraries (BSD-2-Clause-Patent). **Not everything inside is BSD:** Apple's libDER and the lzss code are APSL-2.0, the helix mp3 decoder is RPSL/RCSL, and zlib, lodepng (zlib licence) and some MIT-licensed headers are linked in. Read from the 1.0.8 source tree headers; the binary was not decompiled | yes | licence texts in `LICENSES/` (BSD-3-Clause, BSD-2-Clause-Patent, APSL-2.0, RPSL 1.0, RCSL R&D 3.0, `OpenCore-third-party-NOTICES.txt`). The APSL parts' source is the OpenCorePkg 1.0.8 tag (section 2a). The RPSL/RCSL, zlib and lodepng notices are in `LICENSES/OpenCore-third-party-NOTICES.txt`, copied verbatim from the source headers at that tag (section 5, item 6) |
| OpenShell.efi | EDK II ShellPkg variant (BSD-2-Clause-Patent) with OpenCorePkg patches. Read from OpenCorePkg's `Docs/Flavours.md` and `Patches/`; not from the binary | yes (optional tool) | licence text in `LICENSES/` |
| **OpenHfsPlus.efi** | BSD (fsw): Pfisterer 2006, Agner 2012, Yaroshchuk 2020, Somlo 2017. All four verified in the 1.0.8 sources (Agner in `fsw_efi_edk2_base.h`) | yes | `LICENSES/OpenHfsPlus-fsw-NOTICES.txt` carries the headers verbatim, including `fsw_core.h` (which names both the Regents of the University of California and UNIX System Laboratories as holders). OpenCore calls the driver a staging driver with no security audit |
| **Lilu 1.7.2** | BSD-3-Clause, **plus APSL-2.0** in `Sources/kern_qsort.cpp` (Apple xnu `qsort`, with BSD parts), **plus bundled third-party code**: capstone (BSD-3-Clause, with LLVM's LICENSE), hde64, umm_malloc, lzvn, NetBSD and musl headers | yes | licence texts shipped; `LICENSES/Lilu-third-party-NOTICES.txt` carries the notices of the bundled code; source is the Lilu 1.7.2 tag |
| **VirtualSMC 1.3.8** | BSD-3-Clause, **plus APSL-2.0** in `Private/thread_status.h` (Apple xnu header). Only `VirtualSMC.kext` ships, none of the Sensors plugins | yes | both licence texts shipped; source is the VirtualSMC 1.3.8 tag |
| **NVMeFix 1.1.3** | Most source headers say BSD, but `nvme_apst.cpp`, `nvme.h`, `nvme_quirks.cpp/.hpp` carry `SPDX-License-Identifier: GPL-2.0` and an Intel copyright (derived from the Linux NVMe driver). Upstream's `LICENSE.txt` is the BSD text plus the Linux licence notice. **The binary is a combined work: ship it as GPL-2.0** | yes | licence texts shipped; **source archive as a release asset** (the EFI#37 plan listed it as BSD-3-Clause) |
| RestrictEvents 1.1.6 | BSD-3-Clause; no other licence found in the tag | yes | licence text shipped |
| **BlueToolFixup 2.7.2** (BrcmPatchRAM) | GPL-2.0 (repository `LICENSE`; `BlueToolFixup.cpp` has no header of its own) | yes | licence text shipped; **source archive as a release asset** |
| **MtkWirelessWifi 1.1.3, MtkWirelessBT 1.1.3, and the MediaTek firmware inside them** | Wi-Fi GPL-2.0-only; Bluetooth GPL-3.0-only (bundles google-libsbc, Apache-2.0); firmware under MediaTek's `LICENCE.mediatek` (linux-firmware: "Redistributable") | **not in the zip**; fetched by the user (`fetch-wireless.py`, pinned SHA-256) | none for us: we redistribute none of it. `MANIFEST.json` lists the fetched files under `fetched_at_install` with their hashes. No MtkWireless source archive is needed from us |
| RyzentoshPlatform 0.1.0 | BSD-3-Clause | yes | `LICENSES/BSD-3-Clause-RyzentoshPlatform.txt`. The kext holds only `Info.plist`; port data provenance is in Ryzentosh-PLATFORM's `PROVENANCE.md` |
| RyzentoshCPU 0.1.0 | MIT, with BSD-3-Clause code from the Lilu and VirtualSMC SDK headers | yes | MIT text and the two BSD notices shipped |
| SSDT-CPUR / SSDT-EC-USBX (Ryzentosh-ACPI v0.1.0) | MIT, Copyright Ryzentosh contributors; derived from the Vermilion SSDTs (ownback/vermilion-xtx at `7b30f2b`, a fork of leolivm/vermilion): the files carry a per-file SPDX MIT header, and the repository's top-level LICENSE table does not list `efi/`, so the per-file header governs (Ryzentosh-ACPI `PROVENANCE.md` rows 7-8). Holder: Vermilion contributors | yes | both MIT texts shipped (`LICENSES/MIT-RyzentoshACPI.txt`, `LICENSES/MIT-Vermilion.txt`) |
| config.plist | derived from OpenCore 1.0.8 `Sample.plist` (BSD-3-Clause, Acidanthera), with Ryzentosh settings. The AMD_Vanilla patches are not in it; `prepare-config.py` injects them at install | yes | `LICENSES/BSD-3-Clause-OpenCorePkg.txt` |
| `prepare-config.py`, `kernel-patches.json`, `LICENSE` | BSD-3-Clause (Ryzentosh-EFI) | yes | n/a |
| AMD_Vanilla patches (AMD-OSX/AMD_Vanilla) | **no licence published** | **no, not in the zip** | pinned by commit and SHA-256; the user downloads them with `prepare-config.py` |

Not shipped, by design: the MtkWireless kexts and their MediaTek firmware (fetched instead), Apple's `HfsPlus.efi` (proprietary), AMFIPass (all rights reserved), USBToolBox (no licence), AppleMCEReporterDisabler (no stated licence), SMCProcessorAMD, UTBMap, RyzentoshSSE, the Vermilion GPU kexts.

### What the notes must say because of this audit
- Lilu and VirtualSMC contain Apple Public Source License 2.0 files. The Apple Public Source License 2.0 header of those files says the code "may not be used to create, or enable the creation or redistribution of, unlawful or unlicensed copies of an Apple operating system". Acidanthera distributes both kexts in the same form. The APSL files are in the upstream tags (Lilu 1.7.2, VirtualSMC 1.3.8).
- OpenCore 1.0.8 is not all BSD-3-Clause. Besides the EDK II code (BSD-2-Clause-Patent) it contains Apple-derived libDER and lzss (APSL-2.0), the helix mp3 decoder (RPSL/RCSL), zlib, lodepng and MIT-licensed headers. OpenCorePkg's own `LICENSE.txt` is the licence of record for the rest; the audit did not go through OpenCorePkg file by file, it only identified these parts.

## 2. GPL source offer
GPL-2.0 section 3 requires the source (or a written offer) with a binary. Links alone are not enough. The release attaches two source archives next to the zip, built by `tools/release/release.py source` (reproducible `git archive` of the pinned tag). MtkWireless needs none from us, because we do not redistribute it.

| Archive | Pinned revision |
|---|---|
| `BrcmPatchRAM-2.7.2-source.tar.gz` | acidanthera/BrcmPatchRAM `aef376bb1e7e27cabc61da7edfb1a88fac7f7acc` (tag 2.7.2), for BlueToolFixup |
| `NVMeFix-1.1.3-source.tar.gz` | acidanthera/NVMeFix `6358326a01a051f888fc38ab80efea86d64574a5` (tag 1.1.3) |

The GPL "complete source" also needs the build dependencies of these two kexts: for NVMeFix and BlueToolFixup they are the Lilu headers (Lilu 1.7.2, BSD-3-Clause) and Acidanthera's MacKernelSDK (BSD-3-Clause); both are public upstream and are what the released binaries were built with. Their versions are the ones named in each archive's build scripts; they are not repeated in the archives.

### 2a. APSL-2.0 section 2.3: source availability notice
Some files in this release are Apple Public Source License 2.0 "Covered Code". Under APSL-2.0 section 2.3 the source of that Covered Code must be available to everyone who receives it in executable form, and this is the notice. The source is public and unmodified by us (we ship Acidanthera's own release binaries):

| Binary in the zip | APSL-covered source files | Where the source is |
|---|---|---|
| `Lilu.kext` (1.7.2) | `Sources/kern_qsort.cpp` | https://github.com/acidanthera/Lilu/tree/1.7.2 |
| `VirtualSMC.kext` (1.3.8) | `Private/thread_status.h` | https://github.com/acidanthera/VirtualSMC/tree/1.3.8 |
| `OpenCore.efi`, `BOOTx64.efi` (1.0.8) | libDER (Apple's DER decoder) and the lzss compression code, under `Library/` of the tag | https://github.com/acidanthera/OpenCorePkg/tree/1.0.8 |
| `OpenCore.efi`, `BOOTx64.efi` (1.0.8), not APSL but RPSL 1.0 section 3(e) (source availability of the Helix DNA code): libhelix-mp3 | `Library/OcMp3Lib/helix/` | https://github.com/acidanthera/OpenCorePkg/tree/1.0.8/Library/OcMp3Lib/helix |

The APSL-2.0 text is in `LICENSES/APSL-2.0.txt`. The GPL source archives above do not cover these; the tag URLs do. `release.py source` can build an archive of any of the three tags if the owner wants them attached to the release too.

## 3. MediaTek firmware inside MtkWireless 1.1.3 (resolved by not shipping it)
**Question.** Both MtkWireless kexts embed MediaTek firmware images; the upstream repository and its release zip state no licence for them. Are they covered by linux-firmware's `LICENCE.mediatek`?

**Finding: yes. All seven images are byte-identical to files published in linux-firmware.** Method: for each file in MtkWireless `firmware/`, compare its SHA-256 with every historical revision of the corresponding linux-firmware file (cgit `log` and `plain` at git.kernel.org/pub/scm/linux/kernel/git/firmware/linux-firmware.git). MtkWireless uses OpenBSD's `mwx-*` names for the Wi-Fi files; the contents are the unmodified linux-firmware files. The kexts store them zlib-compressed (`scripts/embed_firmware.py`, `.incbin` into `__TEXT,__const`).

| MtkWireless file | linux-firmware file | linux-firmware commit (committer date) | Version string in the image |
|---|---|---|---|
| `wifi/mwx-mt7922_patch_mcu_1_1_hdr` | `mediatek/WIFI_MT7922_patch_mcu_1_1_hdr.bin` | `6b91b2ef6f4173099c1434e5d7c552e51814e26e` (2023-11-27) | 20231120183400a |
| `wifi/mwx-mt7922_ram_code_1` | `mediatek/WIFI_RAM_CODE_MT7922_1.bin` | `6b91b2ef6f4173099c1434e5d7c552e51814e26e` (2023-11-27) | n/a (no string) |
| `wifi/mwx-mt7961_patch_mcu_1_2_hdr` | `mediatek/WIFI_MT7961_patch_mcu_1_2_hdr.bin` | `0a18a7292a66532633d9586521f0b954c68a9fbc` (2023-11-27) | 20231109190918a |
| `wifi/mwx-mt7961_ram_code_1` | `mediatek/WIFI_RAM_CODE_MT7961_1.bin` | `0a18a7292a66532633d9586521f0b954c68a9fbc` (2023-11-27) | n/a |
| `bt/BT_RAM_CODE_MT7922_1_1_hdr.bin` | `mediatek/BT_RAM_CODE_MT7922_1_1_hdr.bin` | `ab4f6864c8e832a89fc6ccad43712a7749ae8542` (2025-11-19) | 20251118163447 |
| `bt/BT_RAM_CODE_MT7961_1_2_hdr.bin` | `mediatek/BT_RAM_CODE_MT7961_1_2_hdr.bin` | `1f861a48042af781dc8a81a0f5a4e29482143e6a` (2025-07-07) | 20250625154126 |
| `bt/BT_RAM_CODE_MT7961_1a_2_hdr.bin` | `mediatek/BT_RAM_CODE_MT7961_1a_2_hdr.bin` | `b582532def132a6de3b75d22349a22bdf9628e20` (2025-10-23) | 20251020151255 |

Only the MT7922 images matter on the reference machine; the MT7961 images sit inside the same kexts.

**The licence.** linux-firmware's `WHENCE` lists all these files with "Licence: Redistributable. See LICENCE.mediatek for details" (`SPDX-License-Identifier: LicenseRef-LICENCE.mediatek`), checked on the current main (2026-12-07). The text (`LICENSES/LICENCE.mediatek`, SHA-256 `a90d3f66704d85889945fec5525ea77622549da83aced1aac99828383f8f1805`, identical at the 2023 and 2025 commits above):

> MediaTek Inc. grants permission to use and redistribute aforementioned firmware files for the use with devices containing MediaTek chipsets, but not as part of the Linux kernel or in any other form which would require these files themselves to be covered by the terms of the GNU General Public License or the GNU Lesser General Public License.
>
> These firmware files are distributed in the hope that they will be useful, but are provided WITHOUT ANY WARRANTY, INCLUDING BUT NOT LIMITED TO IMPLIED WARRANTY OF MERCHANTABILITY OR FITNESS FOR A PARTICULAR PURPOSE.

**What this allows.** Redistribution for use with devices that contain MediaTek chipsets (the MT7922 card) is allowed, with no attribution or fee clause. MtkWireless stores the images unmodified apart from zlib compression inside its kexts.

**The condition.** The grant excludes "any other form which would require these files themselves to be covered by" the GPL. Here the images are compiled into kexts licensed GPL-2.0-only and GPL-3.0-only. They are opaque data blocks, not code that links with the GPL parts, and upstream does not claim they are GPL, but upstream also gives no notice that they are not. Whether this counts as a form that "would require" GPL coverage is a legal judgement this audit cannot settle. Facts for that judgement: the images are unmodified, they sit in a separate data section, and the licence text and source are shipped with them.

**Verdict.** The firmware is redistributable under a stated, linux-firmware-published licence, but the packaging is not a clean case. Two options were considered:

1. *Ship the kexts with the licence notice.* **Rejected** (Orchestrator, 2026-12-07). `LICENCE.mediatek` would go into the zip with a "not GPL" statement. The residual risk is the packaging question above, which this audit cannot settle, and the redistributed bytes would be ours to answer for.
2. **Fetch at install (adopted).** The zip contains neither MtkWireless kext. `fetch-wireless.py` (in the zip, about 80 lines, same shape as `prepare-config.py`) downloads `MtkWireless-1.1.3-RELEASE.zip` from Dino-VN's GitHub release, checks its SHA-256 `1e6a2403a58ea630521b77f9d054e67d9a078f6188d9d1eee532a78d0ddaf65b` and every copied file's SHA-256, and writes the two kexts into `EFI/OC/Kexts`. It never overwrites. The bytes are the ones that ran in the soak (`release.py manifest --rc-tree` fails if the script's pins differ from the RC tree).

Effects of option 2:
- `config.plist` is unchanged (the soaked bytes): the `Kernel/Add` entries for both kexts stay.
- If the user skips the fetch, OpenCore 1.0.8 skips the missing injected kexts. Source, `Library/OcMainLib/OpenCoreKernel.c` at tag 1.0.8 (lines 354-365): a missing plist for a non-forced kext logs `OC: Plist … is missing for injected kext …` at DEBUG_ERROR, sets `Enabled = FALSE` and returns, and the boot goes on. **With the shipped config (`Misc/Debug/Target` 0, no logging) that is silent**, and the Mac boots with no Wi-Fi or Bluetooth. **With logging on, a DEBUG_ERROR message meets `HaltLevel` 0x80000000 and OpenCore stops with "Halting on critical error".** The notes tell users to run `fetch-wireless.py` before the first boot, or to disable the two `Kernel/Add` entries. `ocvalidate` 1.0.8 on the config with both kexts absent reports "No issues found". **Bench result (2026-12-07, `rc-rel-nowifi`: the release config with the picker `Timeout` 0 instead of the shipped 5):** macOS boots with both kexts missing, the kexts are skipped silently and nothing halts. The logging-on halt is read from the source, not booted; the `rc`/`postrc` overlays have logging on, so they must never be used for this test. A post-0.1 candidate would ship the two entries disabled.
- BlueToolFixup stays in the zip. It is what lets `bluetoothd` accept the MediaTek controller once MtkWirelessBT is installed.
- The zip carries no MediaTek firmware, no GPL-3.0 code and needs no MtkWireless source archive. `LICENCE.mediatek` is kept in `audit/` of this folder as the reference text and is not part of the zip.
- Cost: one more install step, and no Wi-Fi or Bluetooth until it is run. Wi-Fi/Bluetooth need the network at install time and rely on GitHub keeping upstream's release asset at the pinned hash.
- The owner accepted this at the publish OK. Going back to option 1 would mean putting the two kexts back into the stage step and `LICENCE.mediatek`, the GPL-3.0 text and an MtkWireless source archive back into the zip.

## 4. Provenance of the binaries (checked 2026-12-07)
Each upstream zip was downloaded and its SHA-256 compared with the pin; each kext in the RC tree (`temp/rc-a`, soak tree `1edbb245…`) was compared file by file with the zip's copy.

| Zip | SHA-256 | Result |
|---|---|---|
| OpenCore-1.0.8-RELEASE.zip | `2011e8b7216ecb2645d97ea710df965947edd406846e92050b9bc4190be6d27b` | `OpenCore.efi`, `OpenRuntime.efi`, `OpenHfsPlus.efi`, `OpenShell.efi` identical to the RC tree. `BOOTx64.efi` (`d0163dfb…`) is **not in the RC tree** |
| Lilu-1.7.2-RELEASE.zip | `53967d7dcfaab01023a33df2e969a89522f13d6654a6a56ac4711b62dabf3ab8` | 2 of 2 files identical |
| VirtualSMC-1.3.8-RELEASE.zip | `2e29a8aaf91b4eb0bcdf5913ed17e70f5cf76531122acd4132eff7813a54de8b` | 2 of 2 identical |
| NVMeFix-1.1.3-RELEASE.zip | `e1d5657ab7ac31f69771708f7b80bf218ab9aa0b8e4c4fe6ff943983037e3dfb` | 2 of 2 identical |
| RestrictEvents-1.1.6-RELEASE.zip | `98170dfae195ddd28b5d95e3f040125a13ca783bcb9bd1e5b8c588e217b14ee6` | 2 of 2 identical |
| BrcmPatchRAM-2.7.2-RELEASE.zip (BlueToolFixup.kext) | `e1c1c55347526d031a8ae2fdd1f52efa3019161e497fb38e1cfa809752f8af21` | 2 of 2 identical |
| MtkWireless-1.1.3-RELEASE.zip | `1e6a2403a58ea630521b77f9d054e67d9a078f6188d9d1eee532a78d0ddaf65b` | Wi-Fi 2 of 2, Bluetooth 4 of 4 identical to the RC tree. **Not shipped**; `fetch-wireless.py` pins these hashes. The release zip contains no GPL text, no firmware notice and no source offer |
| RyzentoshPlatform.kext.zip, RyzentoshCPU-0.1.0.zip, Ryzentosh-ACPI v0.1.0 | see `MANIFEST.json` | pinned in EFI#37; SSDT hashes match the Ryzentosh-ACPI release assets |

## 5. Issues found for the owner
1. **MediaTek firmware inside GPL kexts:** resolved by fetching (section 3); the owner accepted it at the publish OK.
2. **NVMeFix is GPL-2.0 in effect.** The EFI#37 plan and `KEXTS.md` list it as BSD-3-Clause. A source archive is part of the offer. (Note sent to the EFI Lead for #37 and `KEXTS.md`; PROVENANCE.md and NOTICE.md in Ryzentosh-EFI are left as they are.)
3. **Lilu and VirtualSMC contain APSL-2.0 files.** Texts added.
4. **`BOOTx64.efi` was never in the soaked tree.** Shipped unmodified from the OpenCorePkg 1.0.8 zip (hash-checked by `release.py stage`, SHA-256 `d0163dfb…`). **Not boot-tested** (no spare USB stick on the bench; the bench boots `OpenCore.efi` from a firmware entry). The notes say so.
5. **This file is the release's source of truth for licences.** Ryzentosh-EFI's `PROVENANCE.md` and `NOTICE.md` predate the RC and stay as they are; the EFI Lead can point to this file later.
6. **OpenCore's third-party notices** (helix mp3 RPSL/RCSL, zlib 1.2.13, LodePNG) are in `LICENSES/OpenCore-third-party-NOTICES.txt`, copied verbatim from the headers at tag 1.0.8 with the source path above each. The tag carries only the RPSL/RCSL licence block and URLs, so the full texts are shipped too: `LICENSES/RPSL-1.0.txt` (the Internet Archive copy of helixcommunity.org of 2015-06-20, compared word for word with the OSI copy) and `LICENSES/RCSL-RD-3.0.txt` (archive copy of 2014-12-26). **The RCSL text is version 3.0, not the 1.0 the file headers name:** no 1.0 text exists at a stable source, and version 3.0 says it supersedes 1.0. Ryzentosh relies on the RPSL option in the headers, not on an RCSL.

## 6. Privacy scan of the zip
- All text files (config, plists, notes, licences, scripts): no home path, user path, e-mail address or MAC address (`release.py manifest` fails the build otherwise).
- `config.plist`: `SystemProductName` MacPro7,1, serial and MLB `PLACEHOLDER…`, UUID all zero, ROM empty, no `prev-lang:kbd`. The only appearance of the project owner's GitHub handle is `ownback/Ryzentosh-CPU` in a kext comment and copyright lines, the same handle as in the repository licences.
- The binaries in the zip (the Acidanthera kexts) contain build paths of their upstream CI (`/Users/runner/work/…`), which are in the upstream release bytes. No path of ours. The MtkWireless kexts, which `fetch-wireless.py` fetches, contain a `.rustup` path of their developer; they are not in the zip.
