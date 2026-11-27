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
