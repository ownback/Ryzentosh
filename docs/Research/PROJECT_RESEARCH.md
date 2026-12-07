# Project research

Seeded on 2026-11-27 from [RESEARCH_SNAPSHOT_2026-11-26.md](RESEARCH_SNAPSHOT_2026-11-26.md). The machine-readable license, AI-use and reuse status lives in `.agents/registry/upstreams.yaml`. Before cloning anything, read its LICENSE and set `license_checked: true` there. Entries marked UNVERIFIED in the snapshot are still open (setup checklist item 7).

Per-project record format: repo/URL · author/maintainer · hardware/OS targets · state + last verified release · architecture · proven on real hardware · experimental · dependencies · license · reuse permitted · AI use permitted · value to Ryzentosh · next action.

## Verification pass (2026-11-27, Set-Up Agent Helper)

The licenses are now verified from the GitHub API and the LICENSE file text. See `.agents/registry/upstreams.yaml`. Corrections to the snapshot:
- **AirportMtkWlan is GPL-3.0**, not GPL-2.0. Ryzentosh-WIRELESS is GPL-2.0-only, so its first ADR must settle the license (GPL-3.0, or a base on GPL-2.0/ISC code such as mt76/WTLWireless).
- **NootRX and NootedRed:** archived. The ChefKiss Open Knowledge License v1 forbids derivative works and **any AI use**. They're never cloned or read with agents (ChatGPT's claim confirmed).
- **thanhnndev/nvidia-macos-driver** is PolyForm Noncommercial (a NullMoth fork).
- The formerly UNVERIFIED wireless repos are now verified: SimpleMtkWlan GPL-2.0 · YYavicWiFi GPL-3.0 · AirportMtk-macOS GPL-2.0 · WTLWireless **ISC** · mt7925-macos **BSD-3-Clause-Clear** · RTL8814Native: Realtek headers only (study-only).
- seemoo-lab/owl: archived (GPL-3.0). owly: MIT.

Local shallow clones in `repositories/` (gitignored): RedNavi, Cobalt64, AMDRadeonRDNA4.kext, tinygrad, mesa, linux-amdgpu (sparse: amdgpu, drm headers, mt76, bluetooth), ryzen-hypervisor.framework, AirportMtkWlan, AirportMtk-AWDL, SimpleMtkWlan, AirportMtk-macOS, WTLWireless, mt7925-macos, owly, Lilu, VirtualSMC, OpenCorePkg, vermilion-xtx (a symlink to the archived local repo). Index any of them with codebase-memory when a Lead needs it.

## Assumption audit + tooling scout (#17, 2026-12-07)

Report: [ASSUMPTIONS-2026-12.md](ASSUMPTIONS-2026-12.md) and [TOOLING-2026-12.md](TOOLING-2026-12.md). Detail: [assumptions-2026-12/](assumptions-2026-12/). Nothing was cloned. Single files were read through `gh api`/raw, and every licence came from the GitHub licence API or the file. Registry entries: `.agents/registry/upstreams.yaml`, section "#17".

| Track | Repo | Licence | Reuse | AI use | Local | Value |
|---|---|---|---|---|---|---|
| Tool | [blacktop/ipsw](https://github.com/blacktop/ipsw) | MIT | tool | allowed | installed (v3.1.752 + skill, Orchestrator) | kernelcache/KC, IOKit class dumps, kext diffs, KDK types |
| Tool | [blacktop/ida-mcp-rs](https://github.com/blacktop/ida-mcp-rs) | MIT | tool | allowed | — | Apple-aware IDA MCP; needs an IDA licence |
| Tool | [clearbluejar/pyghidra-mcp](https://github.com/clearbluejar/pyghidra-mcp) | Apache-2.0 | tool | allowed | — | optional headless Ghidra MCP |
| CPU | [leogx9r/ryzen_smu](https://gitlab.com/leogx9r/ryzen_smu), [amkillam fork](https://github.com/amkillam/ryzen_smu) | GPL-2.0 | study-only | allowed | — | Raphael SMU mailbox (cmd/rsp/args order) |
| CPU | [irusanov/ZenStates-Core](https://github.com/irusanov/ZenStates-Core) | GPL-3.0 | study-only | allowed | — | Zen 4 mailbox cross-check |
| CPU | [FlyGoat/RyzenAdj](https://github.com/FlyGoat/RyzenAdj) | LGPL-3.0 | study-only | allowed | — | mailbox cross-check |
| CPU | [qemu/qemu](https://github.com/qemu/qemu), [utmapp/UTM](https://github.com/utmapp/UTM) | GPL-2.0 / Apache-2.0 | study-only | allowed | — | HVF client facts (A2 not needed by QEMU) |
| PLATFORM | [apple-oss-distributions/IOPCIFamily](https://github.com/apple-oss-distributions/IOPCIFamily) | APSL-2.0 | study-only | allowed | — | `pci=0x8000000` = DefaultETF |
| EFI | [acidanthera/WhateverGreen](https://github.com/acidanthera/WhateverGreen) | BSD-3-Clause | study-only | allowed | — | pikera ≠ registry `board-ix` |
| ACPI | [dortania/Getting-Started-With-ACPI](https://github.com/dortania/Getting-Started-With-ACPI) | none | none | allowed | — | origin of P_BLK 0x810 |
| WIRELESS | [acidanthera/BrcmPatchRAM](https://github.com/acidanthera/BrcmPatchRAM) | GPL-2.0 | study-only | allowed | — | BlueToolFixup 2.7.2 Tahoe patches |
| WIRELESS | [OpenIntelWireless/IntelBluetoothFirmware](https://github.com/OpenIntelWireless/IntelBluetoothFirmware) | GPL-3.0 | study-only | allowed | — | issue #517 (bluetoothd SIGBUS, 25G342) |
| WIRELESS | [KSLengYu/BtRpaFix-kext](https://github.com/KSLengYu/BtRpaFix-kext) | Apache-2.0 | copy with notice (re-derive patterns) | allowed | — | BLE RPA/PHY-update fix (WIRELESS#12) |
| WIRELESS | [Hi-Jiajun/MT7922-Bluetooth-macOS](https://github.com/Hi-Jiajun/MT7922-Bluetooth-macOS), [sl520987456/MT7921-Bluetooth-Tahoe](https://github.com/sl520987456/MT7921-Bluetooth-Tahoe) | GPL-3.0 | copy after a per-file check | allowed | — | unreviewed MT792x BT drivers |
| WIRELESS | [ccyykk666/MT7922-Hackintosh-AirDrop](https://github.com/ccyykk666/MT7922-Hackintosh-AirDrop) | GPL-2.0 | study-only | allowed | — | unreviewed |
| WIRELESS | [qiqco/MT7922-macOS-Driver](https://github.com/qiqco/MT7922-macOS-Driver) | none | study-only | allowed | — | unreviewed |
| GPU | [sfyyy/mechrevo-f7bsc-hackintosh](https://github.com/sfyyy/mechrevo-f7bsc-hackintosh) | MIT | facts-only (GPU) | allowed | — | 780M EFI, not read |
| GPU/EFI | [lzq20121022-tech/amd-pat-wc-fix](https://github.com/lzq20121022-tech/amd-pat-wc-fix) | MIT | study-only | allowed | — | PAT PA6=WC tool (AMD_Vanilla #216); not opened |
| GPU | [leolivm/vermilion](https://github.com/leolivm/vermilion) | NOASSERTION | study-only | unclear | — | upstream of vermilion-xtx; not read |
