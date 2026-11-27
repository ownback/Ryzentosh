# Owner decisions (standing; don't re-ask)

Collected by the Set-Up Agent Helper on 2026-11-26/27. Full context: `docs/LLMs/history/SETUP_PROMPT.md` §0.

| Topic | Decision |
|---|---|
| Hardware | Locked. Never propose part swaps. |
| Parity | "If a real Mac can do it, Ryzentosh can, in full parity." No workarounds, no background scripts. |
| DRM | FairPlay (Apple TV+, Netflix in Safari) is a goal. |
| Games / APIs | Metal, Vulkan (MoltenVK allowed, RADV ICD preferred), OpenGL, OpenCL, WebGL, WebGPU should perform close to Linux/Windows. |
| iGPU | After the dGPU. Wish: iGPU drives the desktop, dGPU on demand. A manual switch is an acceptable fallback. |
| SMBIOS | May change (ADR-0003). |
| dGPU license | Clean-room ("whatever is most Apple-like wins"). Vermilion, NullMoth and nullarc are study-only. Nothing from vermilion-xtx or phxboot is forked or carried forward. |
| Unlicensed code | Owner allows using it. Policy: study and reimplement, never copy (no license = all rights reserved). |
| Repos | Public. The Orchestrator may create and rename repos and threads. Archiving or deleting needs the owner. |
| Automation | Reboot, EFI staging and one-shot boot are allowed without asking. A macOS reinstall needs confirmation first. Ping only for manual steps. |
| Pings | T3 push notifications only. |
| Linux (Omarchy) | Stays for now (owner's files). It may be used as a ground-truth reference through the ESP bridge. Each boot needs the owner (LUKS). |
| Disk | Cleanup done. Later: shrink Linux and add an APFS dev volume via the bridge. |
| Package manager | MacPorts (Homebrew refuses Intel Macs). |
| Ryzentosh-EFI | Hand-maintained "dotfiles" OpenCore EFI, no build script. Kexts come from project releases after hardware tests. |
| macOS | Pinned to 26.7.1 (25G241). Updates off until approved. |
| Ultracode | Off by default. |
| Monitor | LG 27GR95QE-B (no speakers). |
