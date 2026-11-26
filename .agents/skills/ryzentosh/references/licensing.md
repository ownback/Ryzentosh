# Licensing and provenance

1. **Read the LICENSE before an upstream enters agent context** (cloned into `repositories/`, indexed, or summarised for implementation). Record it in `docs/Research/PROJECT_RESEARCH.md` and `.agents/registry/upstreams.yaml`: license, `ai_use` (allowed / prohibited / unclear), `reuse` (copy / study-only / none).
2. **No license = all rights reserved.** Study it, cite facts, reimplement from understanding, or ask the author for a license. Never copy.
3. **License prohibits AI use** (e.g. the ChefKiss "Thou Shalt Not Profit" family, if confirmed): don't clone, index or read the code with agents. Record only its public description.
4. **Ryzentosh-dGPU is clean-room** (owner decision 2026-11-26). Allowed sources: Mesa (MIT), the amdgpu register headers (MIT), tinygrad (MIT), Apple open source under its licenses, specs and docs, RE findings (facts, not code) from Apple binaries, and our own code. **Study-only:** Vermilion, NullMoth/nvidia-macos-driver and nullarc (PolyForm Noncommercial parts) and amdgpu driver logic (GPL-2.0; reimplement from the hardware behaviour it documents and cite the function).
5. GPL-2.0 wireless bases (AirportMtkWlan etc.) make Ryzentosh-WIRELESS and Ryzentosh-AIR GPL-2.0. Keep GPL code out of BSD/MIT repos.
6. **Every derived file** gets an SPDX header plus a `PROVENANCE.md` entry: source repo, commit, path, license, what changed.
7. **Never redistribute** Apple binaries, AMD/MediaTek firmware (unless its license allows it, with notices), VBIOS images, or decompiled listings. Ryzentosh-POST fetches them from the user's own system or the vendor, verified by checksum. Commit RE **findings**: names, offsets, build IDs, behaviour.
8. The license-auditor agent signs off on every PR that adds third-party material.
