# Owner decisions (standing; don't re-ask)

Collected by the Set-Up Agent Helper on 2026-11-26/27, plus the owner answers it relayed on 2026-11-27 (recorded by the Root Orchestrator). Full context: `docs/LLMs/history/SETUP_PROMPT.md` §0.

| Topic | Decision |
|---|---|
| Hardware | Locked. Never propose part swaps. |
| Parity | "If a real Mac can do it, Ryzentosh can, in full parity." No workarounds, no background scripts. |
| DRM | FairPlay (Apple TV+, Netflix in Safari) is a goal. |
| Games / APIs | Metal, Vulkan (MoltenVK allowed, RADV ICD preferred), OpenGL, OpenCL, WebGL, WebGPU should perform close to Linux/Windows. |
| Daily system and debugging (2026-11-27) | Confirmed: the daily system stays on Vermilion until G-Switchover; the debug boot-args stay. The owner knows Tahoe is the last Intel macOS and that the Metal driver is a long project. |
| FairPlay (2026-11-27) | Stays a goal ("may" isn't "is impossible"). Keep researching it under ADR-0004/0003, within the no-forged-identity rule. |
| Usage pacing (2026-11-27) | At most **2–3 Opus threads at max/xhigh at once**. Research briefs run at **high** by default. Ping the owner **before** the weekly limit would run out, so they can decide on their one manual reset. |
| iGPU | After the dGPU. Wish: iGPU drives the desktop, dGPU on demand. A manual switch is an acceptable fallback. **Under review (2026-11-27):** told that only mux-equipped MacBook Pros put the desktop on the iGPU and switch; desktop Intel Macs drive the display from the dGPU (some iMacs keep the iGPU headless for media). The owner may change the target. ADR-0005 waits for that answer. |
| SMBIOS | May change (ADR-0003). |
| T2 (ADR-0003, accepted 2026-11-27) | Owner confirmed the reworked ADR exactly. Explicitly **no Apple Pay, no Touch ID, no forged Secure Enclave or FairPlay identities** ("not a good idea"). Owner wants T2 parity. Policy: **implement each T2 service for real** (Apple Secure Boot via OpenCore `SecureBootModel`/ApECID, HEVC/H.264 encode on VCN 4, the audio and NVMe paths, and a presence report macOS accepts *where no cryptographic identity is involved*). **Never forge Apple-provisioned keys or attestation** (Secure Enclave identity, FairPlay key handling, Apple Pay, Touch ID pairing): that would be DRM/payment circumvention. |
| dGPU license | Clean-room ("whatever is most Apple-like wins"). Vermilion, NullMoth and nullarc are study-only. Nothing from vermilion-xtx or phxboot is forked or carried forward. |
| Unlicensed code | Owner allows using it. Policy: study and reimplement, never copy (no license = all rights reserved). |
| Study policy (2026-11-27) | "All code is fine to STUDY." Study-only repos are cloned in `repositories/` with a `.RYZENTOSH-STUDY-ONLY` marker (nullarc, nvidia-macos-driver + thanhnndev fork, YYavicWiFi, RTL8814Native, owl, plus vermilion-xtx). Read and learn, then reimplement. Code from repos that aren't copy-licensed is never pasted into ours. **Exception: NootRX/NootedRed** (ChefKiss license §3(c) forbids AI reading, summarizing or analyzing, even when a person initiates it): never cloned or read by agents. Linux amdgpu covers the same hardware. |
| Repos | Public. The Orchestrator may create and rename repos and threads. Archiving or deleting needs the owner. |
| AMFI (ADR-0004, 2026-11-27) | Stable releases keep AMFI fully on ("Yes, absolutely"). Relaxed AMFI only in research/alpha builds. |
| Boot model (ADR-0006, 2026-11-27) | BIOS boots the **USB known-good first**. Internal `EFI/OC` = candidate, booted by the owner with F8 when the Orchestrator pings "candidate staged, please boot internal". The USB is always the working fallback. Agent-set firmware BootNext (needs `RequestBootVarRouting=false` on the USB) is optional later and needs the owner's approval first. |
| Automation | Reboot, EFI staging and one-shot boot are allowed without asking. A macOS reinstall needs confirmation first. Ping only for manual steps. |
| Thread control (2026-11-27) | Owner grant: "It can launch its agents in threads and set their context compaction window as it likes. It basically has full control over how threads behave, but with the guardrails and workflows I set." The Root Orchestrator may launch, configure, pause, steer, restart and settle any thread (Leads, workers, research and review threads), including context/compaction settings, model/effort and runtime mode. `models.yaml` stays the default, and any deviation is recorded with its reason in `threads.yaml`. Pacing, the parity rule, the EFI lock, the approval matrix, licensing, privacy and the pipeline/definition of done stay in force. Still owner-only: archiving or deleting repos, a macOS reinstall, BIOS/NVRAM/SIP changes, the disk resize. |
| Pings | T3 push notifications only. |
| Linux (Omarchy) | Stays for now (owner's files). It may be used as a ground-truth reference through the ESP bridge. Each boot needs the owner (LUKS). |
| Disk | Cleanup done. Later: shrink Linux and add an APFS dev volume via the bridge. |
| Package manager | MacPorts (Homebrew refuses Intel Macs). |
| Ryzentosh-EFI | Hand-maintained "dotfiles" OpenCore EFI, no build script. Kexts come from project releases after hardware tests. |
| macOS | Pinned to 26.7.1 (25G241). Updates off until approved. |
| Ultracode | Off by default. |
| Monitor | LG 27GR95QE-B (no speakers). |
| Ryzentosh-WIRELESS license (2026-11-27) | **Approved: GPL-3.0-only** (was GPL-2.0-only; relicensed before any code existed). `-only` because AirportMtkWlan has GPL-3.0-only files. |
| AMD kernel patches (2026-11-27, Orchestrator under the unlicensed-code policy) | AMD-OSX/AMD_Vanilla publishes no license, so its `Kernel/Patch` entries are **never committed**. Ryzentosh-EFI holds a recipe (`kernel-patches.json`: pinned commit, sha256, the core-count edits) and `tools/efi-stage` injects them from a local clone at staging. Ryzentosh-CPU reduces or reimplements them later. |
| Vermilion board-config files (2026-11-27, Orchestrator reading; **owner may veto**) | The "nothing carried forward" rule in the dGPU row covers GPU code. Board-config files from Vermilion's `efi/` that carry a per-file SPDX MIT header (ACPI SSDT `.dsl`/`.aml`, `UTBMap.kext`) may be imported into Ryzentosh-EFI with their notices in NOTICE.md/PROVENANCE.md. |
| Test reboots (2026-11-27, owner) | Ask the owner to reboot only when boot-relevant EFI content changed (config.plist, kexts/drivers/OpenCore binaries, kernel patches, boot-args). A restage whose boot-relevant bytes equal the last booted tree is accepted by hash comparison, without a boot. Real changes are bundled so every reboot tests something. Applied first to E1 (only a restored license .txt differed): accepted without a test boot. |
| Project layout and EFI end state (2026-11-27, owner via questions) | **One Ryzentosh repo ships one kext named after it.** Ryzentosh-dGPU renamed **Ryzentosh-GPU** (one RyzentoshGPU.kext for the 7900 XTX and the Raphael iGPU); Ryzentosh-iGPU archived (issues #1-#3 → GPU #7-#9). Ryzentosh-AIR merged into **Ryzentosh-WIRELESS** and archived (AWDL lives in the Wi-Fi driver). New **Ryzentosh-ACPI** (MIT, one SSDT per purpose). RyzentoshCPU absorbs AppleMCEReporterDisabler and the HV backend; RyzentoshPlatform absorbs NVMeFix, the USB map and RestrictEvents. Target tree: `docs/Architecture/EFI-END-STATE.md`. |
| WIRELESS license and bluetoothd patch (2026-11-27, owner) | RyzentoshWireless.kext is one GPL-3.0-only binary (Wi-Fi + AWDL + BT). MtkWirelessWifi (GPL-2.0-only) is study-only, never copied. The bluetoothd patch (BlueToolFixup-style, via Lilu) is folded into RyzentoshWireless and recorded as an **essential workaround** (macOS rejects non-Apple Bluetooth controllers); the parity rule's no-workaround clause has this one named exception. |
| Owner availability and Linux reboots (2026-11-27, owner) | Reboots into Omarchy/Linux for bridge tasks are allowed as often as needed unless the owner says otherwise (the owner still picks the OS at boot, so each is a ping). Awake: ping and they come. AFK (announced): ping and wait. Asleep (announced): wait until they're awake. macOS test boots still follow "Test reboots". |

## Pending owner answers
- iGPU target (ADR-0005): **leaning B** (iGPU display + dGPU on demand, A as the fallback). The owner measured 30–50 W dGPU idle at 1440p/240 and estimates ~40% of today's idle power with B; frame-copy latency is negotiable. Accepted after bridge 0004 and RB-0005b verify the numbers and the 240 Hz output.
- Optional: may the Orchestrator open an issue on AMD-OSX/AMD_Vanilla (as the owner's account) asking for a license?
- Veto or keep the Vermilion board-config exception above.
