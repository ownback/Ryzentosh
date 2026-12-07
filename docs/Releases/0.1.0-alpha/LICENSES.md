# Licences and audit: Ryzentosh 0.1.0-alpha

Audit date 2026-12-07. Scope: every binary and text file in the zip (`MANIFEST.json`). Method: each upstream release zip was downloaded and compared byte for byte with the RC tree; each licence was read from the upstream repository at the pinned tag; source headers were grepped for other licences; the firmware images were matched to published linux-firmware revisions. This is an engineering audit, not legal advice.

The licence texts are in `LICENSES/` (and, for the MtkWireless Bluetooth kext, inside the kext). Nothing in the zip is under a licence that forbids redistribution, with one condition on the MediaTek firmware (section 3).

## 1. Verdict per shipped piece
| Piece | Licence found | Ship? | Obligation we meet |
|---|---|---|---|
| OpenCore.efi, OpenRuntime.efi, BOOTx64.efi (OpenCorePkg 1.0.8) | BSD-3-Clause (`LICENSE.txt` of OpenCorePkg); links EDK II libraries (BSD-2-Clause-Patent) | yes | licence texts in `LICENSES/` |
| OpenShell.efi | EDK II ShellPkg variant (BSD-2-Clause-Patent) with OpenCorePkg patches. Read from OpenCorePkg's `Docs/Flavours.md` and `Patches/`; not from the binary | yes (optional tool) | licence text in `LICENSES/` |
| **OpenHfsPlus.efi** | BSD (fsw): Pfisterer 2006, Agner 2012, Yaroshchuk 2020, Somlo 2017. All four verified in the 1.0.8 sources (Agner in `fsw_efi_edk2_base.h`) | yes | `LICENSES/OpenHfsPlus-fsw-NOTICES.txt` carries the headers verbatim. OpenCore calls the driver a staging driver with no security audit |
| **Lilu 1.7.2** | BSD-3-Clause, **plus APSL-2.0** in `Sources/kern_qsort.cpp` (Apple xnu `qsort`, with BSD parts) | yes | both licence texts shipped; source is the Lilu 1.7.2 tag |
| **VirtualSMC 1.3.8** | BSD-3-Clause, **plus APSL-2.0** in `Private/thread_status.h` (Apple xnu header). Only `VirtualSMC.kext` ships, none of the Sensors plugins | yes | both licence texts shipped; source is the VirtualSMC 1.3.8 tag |
| **NVMeFix 1.1.3** | Source headers say BSD, but `nvme_apst.cpp`, `nvme.h`, `nvme_quirks.cpp/.hpp` carry `SPDX-License-Identifier: GPL-2.0` and an Intel copyright (derived from the Linux NVMe driver). Upstream's `LICENSE.txt` is the BSD text plus the Linux licence notice. **The binary is a combined work: ship it as GPL-2.0** | yes | licence texts shipped; **source archive as a release asset** (new compared with the EFI#37 plan, which listed only MtkWireless and BrcmPatchRAM) |
| RestrictEvents 1.1.6 | BSD-3-Clause; no other licence found in the tag | yes | licence text shipped |
| **BlueToolFixup 2.7.2** (BrcmPatchRAM) | GPL-2.0 (repository `LICENSE`; `BlueToolFixup.cpp` has no header of its own) | yes | licence text shipped; **source archive as a release asset** |
| **MtkWirelessWifi 1.1.3** | GPL-2.0-only (Info.plist says so; `LICENSES/GPL-2.0-only.txt` upstream; vendored files keep their own headers: SimpleMtkWlan, OpenBSD net80211) | yes | licence text shipped; **source archive as a release asset** |
| **MtkWirelessBT 1.1.3** | GPL-3.0-only; bundles google-libsbc (Apache-2.0, LICENSE and NOTICE inside the kext, byte-identical to upstream's) | yes | texts shipped; **source archive as a release asset** |
| **MediaTek firmware inside both MtkWireless kexts** | MediaTek's `LICENCE.mediatek` (linux-firmware: "Redistributable") | **yes, with a condition** (section 3) | `LICENSES/LICENCE.mediatek`, a statement that these parts are not GPL, and the source table below |
| RyzentoshPlatform 0.1.0 | BSD-3-Clause | yes | `LICENSES/BSD-3-Clause-RyzentoshPlatform.txt`. The kext holds only `Info.plist`; port data provenance is in Ryzentosh-PLATFORM's `PROVENANCE.md` |
| RyzentoshCPU 0.1.0 | MIT, with BSD-3-Clause code from the Lilu and VirtualSMC SDK headers | yes | MIT text and the two BSD notices shipped |
| SSDT-CPUR / SSDT-EC-USBX (Ryzentosh-ACPI v0.1.0) | MIT, Copyright Ryzentosh contributors; derived from Vermilion's MIT-licensed generator output | yes | both MIT texts shipped |
| config.plist | structure and defaults BSD-3-Clause (OpenCorePkg `Sample.plist`); generator output MIT (Vermilion contributors) | yes | texts shipped |
| `prepare-config.py`, `kernel-patches.json`, `LICENSE` | BSD-3-Clause (Ryzentosh-EFI) | yes | n/a |
| AMD_Vanilla patches (AMD-OSX/AMD_Vanilla) | **no licence published** | **no, not in the zip** | pinned by commit and SHA-256; the user downloads them with `prepare-config.py` |

Not shipped, by design: Apple's `HfsPlus.efi` (proprietary), AMFIPass (all rights reserved), USBToolBox (no licence), AppleMCEReporterDisabler (no stated licence), SMCProcessorAMD, UTBMap, RyzentoshSSE, the Vermilion GPU kexts.

### What the notes must say because of this audit
- Lilu and VirtualSMC contain Apple Public Source License 2.0 files. APSL-2.0 is an open-source licence with a non-circumvention condition: code under it "may not be used to create, or enable the creation or redistribution of, unlawful or unlicensed copies of an Apple operating system". Acidanthera distributes both kexts in the same form, and this EFI is for a Mac OS install the user is licensed to run, but the owner should know the clause is there. Source of the APSL files is in the upstream tags.
- OpenCorePkg itself also contains Apple-derived headers. The audit did not go through OpenCorePkg file by file; its own `LICENSE.txt` is the licence of record.

## 2. GPL source offer
GPL-2.0 section 3 and GPL-3.0 section 6 require the source (or a written offer) with a binary. Links alone are not enough. The release attaches three source archives next to the zip, built by `tools/release/release.py source` (reproducible `git archive` of the pinned tag):

| Archive | Pinned revision |
|---|---|
| `MtkWireless-v1.1.3-source.tar.gz` | Dino-VN/MtkWireless `424f976f85b606f6b73b05e9a1f3db6c9c0fa30c` (tag v1.1.3) |
| `BrcmPatchRAM-2.7.2-source.tar.gz` | acidanthera/BrcmPatchRAM `aef376bb1e7e27cabc61da7edfb1a88fac7f7acc` (tag 2.7.2) |
| `NVMeFix-1.1.3-source.tar.gz` | acidanthera/NVMeFix `6358326a01a051f888fc38ab80efea86d64574a5` (tag 1.1.3) |

The Lilu and VirtualSMC tags (APSL files) are linked in `MANIFEST.json`; APSL-2.0 section 2.2 asks that source of covered code stay available, and upstream's tags do that. If the owner wants the same offer there, add them to the list; the tool takes any repo and revision.

## 3. MediaTek firmware inside MtkWireless 1.1.3 (the open blocker)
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

Only the MT7922 images matter on the reference machine; the MT7961 images are shipped inside the same kexts.

**The licence.** linux-firmware's `WHENCE` lists all these files with "Licence: Redistributable. See LICENCE.mediatek for details" (`SPDX-License-Identifier: LicenseRef-LICENCE.mediatek`), checked on the current main (2026-12-07). The text (`LICENSES/LICENCE.mediatek`, SHA-256 `a90d3f66704d85889945fec5525ea77622549da83aced1aac99828383f8f1805`, identical at the 2023 and 2025 commits above):

> MediaTek Inc. grants permission to use and redistribute aforementioned firmware files for the use with devices containing MediaTek chipsets, but not as part of the Linux kernel or in any other form which would require these files themselves to be covered by the terms of the GNU General Public License or the GNU Lesser General Public License.
>
> These firmware files are distributed in the hope that they will be useful, but are provided WITHOUT ANY WARRANTY, INCLUDING BUT NOT LIMITED TO IMPLIED WARRANTY OF MERCHANTABILITY OR FITNESS FOR A PARTICULAR PURPOSE.

**What this allows.** Redistribution for use with devices that contain MediaTek chipsets (the MT7922 card) is allowed, with no attribution or fee clause. Our zip carries the images unmodified apart from zlib compression inside the kexts.

**The condition.** The grant excludes "any other form which would require these files themselves to be covered by" the GPL. Here the images are compiled into kexts licensed GPL-2.0-only and GPL-3.0-only. They are opaque data blocks, not code that links with the GPL parts, and upstream does not claim they are GPL, but upstream also gives no notice that they are not. Whether this counts as a form that "would require" GPL coverage is a legal judgement this audit cannot settle. Facts for that judgement: the images are unmodified, they sit in a separate data section, and the licence text and source are shipped with them.

**Verdict.** The firmware is redistributable under a stated, linux-firmware-published licence. The packaging is not a clean case. Two options, in order of effort:

1. **Ship as is, with the notice (what this draft does).** `LICENCE.mediatek` goes into the zip, `NOTES.md`/`LICENSES.md` state that the embedded firmware is under MediaTek's licence and not the GPL, and the table above is the source record. Ask upstream (Dino-VN/MtkWireless) to add the same notice and the firmware source to their release. No code change. The residual risk is the packaging question above.
2. **Smallest fix if the owner will not accept that risk: a user-run fetch step.** Remove the two MtkWireless kexts from the zip. Add a small `fetch-wireless.py` (about 30 lines, same shape as `prepare-config.py`) that downloads `MtkWireless-1.1.3-RELEASE.zip` from Dino-VN's GitHub release, checks SHA-256 `1e6a2403a58ea630521b77f9d054e67d9a078f6188d9d1eee532a78d0ddaf65b`, and copies the two kexts into `EFI/OC/Kexts`. The bytes are the ones already tested (verified identical), `config.plist` needs no change, and our zip then carries no MediaTek firmware and no GPL-3.0 Bluetooth code. Cost: one more install step, and the Wi-Fi and Bluetooth do not work until it is run. The GPL source assets for MtkWireless are then not needed from us.

**Recommendation.** Option 1 for the alpha, because the images are verifiably MediaTek's published redistributable files and nothing is modified. Option 2 stays prepared in case the owner or upstream objects. This is the owner's call; nothing is published without it.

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
| MtkWireless-1.1.3-RELEASE.zip | `1e6a2403a58ea630521b77f9d054e67d9a078f6188d9d1eee532a78d0ddaf65b` | Wi-Fi 2 of 2, Bluetooth 4 of 4 identical. The release zip contains no GPL text, no firmware notice and no source offer; we add them |
| RyzentoshPlatform.kext.zip, RyzentoshCPU-0.1.0.zip, Ryzentosh-ACPI v0.1.0 | see `MANIFEST.json` | pinned in EFI#37; SSDT hashes match the Ryzentosh-ACPI release assets |

## 5. Issues found for the owner
1. **MediaTek firmware inside GPL kexts:** section 3. Needs a decision (option 1 or 2).
2. **NVMeFix is GPL-2.0 in effect.** The EFI#37 plan listed it as BSD-3-Clause. A third source archive is now part of the offer.
3. **Lilu and VirtualSMC contain APSL-2.0 files.** Texts added; the non-circumvention clause is noted above.
4. **`BOOTx64.efi` was never in the soaked tree.** It comes from the OpenCorePkg 1.0.8 zip (same release as the tested `OpenCore.efi`), but it has not been booted through. If the zip keeps it, a boot of the release bytes through the fallback path is worth one check; otherwise ship only `EFI/OC` and tell users to add a firmware entry.
5. **`PROVENANCE.md` and `NOTICE.md` in Ryzentosh-EFI are out of date** for the shipped binaries (they predate the RC). `LICENSES.md` here is the source of record for the zip; the EFI repo should adopt it.

## 6. Privacy scan of the zip
- All text files (config, plists, notes, licences, scripts): no home path, user path, e-mail address or MAC address (`release.py manifest` fails the build otherwise).
- `config.plist`: `SystemProductName` MacPro7,1, serial and MLB `PLACEHOLDER…`, UUID all zero, ROM empty, no `prev-lang:kbd`. The only appearance of the project owner's GitHub handle is `ownback/Ryzentosh-CPU` in a kext comment and copyright lines, the same handle as in the repository licences.
- Binaries contain build paths of their upstream builders (`/Users/runner/work/…` in the Acidanthera kexts, a `.rustup` toolchain path of the MtkWireless developer in MtkWireless), which belong to upstream's CI and developer and are in the upstream release bytes. No path of ours.
