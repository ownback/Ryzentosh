# Compatibility matrix

macOS **26.7.1 (25G241)** (pinned) · OpenCore **1.0.8** · SMBIOS MacPro7,1. Status: ✅ parity · 🟡 works with caveats · 🔴 broken/missing · ⚪ not started · ⛔ out of scope by policy (documented behaviour instead). "Live" = what the machine runs today (legacy Vermilion/other kexts), "Ryzentosh" = our components.

| Feature | Real Mac reference | Live today | Ryzentosh | Evidence |
|---|---|---|---|---|
| Boot + installer/recovery framebuffer | MacPro7,1 + AMD dGPU | 🟡 (phxboot script) | ⚪ | |
| Display 1440p@240, EDID modes | yes | 🟡 | ⚪ | |
| VRR / HDR / multi-monitor / HDMI / hot-plug | yes | 🔴 | ⚪ | vermilion known issues |
| Sleep / wake | yes | 🔴 | ⚪ | |
| GPU compositing, Metal | yes | 🟡 (AMFI relaxed) | ⚪ | |
| OpenGL / OpenCL | yes | ? | ⚪ | |
| Vulkan | MoltenVK only | ? | ⚪ (RADV ICD planned) | |
| VideoToolbox decode/encode | yes | ? | ⚪ | |
| FairPlay DRM (Apple TV+, Netflix Safari) | yes | 🔴 (AMFI) | ⚪ | |
| Apple poster/wallpaper extensions | yes | 🔴 crash-loop | ⚪ | STATE.md |
| Apple Secure Boot (T2 service) | T2 verifies boot chain | ? (SecureBootModel unset/unknown) | ⚪ (RB-0003d, OpenCore SecureBootModel) | |
| FileVault (T2/SEP key wrapping) | yes | ? | ⚪ (RB-0003f: real non-SEP path, if 25G241 has one) | |
| Touch ID / Apple Pay / SEP attestation | yes | 🔴 | ⛔ never faked: needs Apple-provisioned T2 keys (ADR-0003) | |
| Hypervisor.framework | Intel VT-x | 🔴 | ⚪ | |
| Wi-Fi | yes | ? (MtkWireless kext) | ⚪ | |
| Bluetooth | yes | ? | ⚪ | |
| AirDrop / Handoff / Continuity | yes | 🔴 | ⚪ | |
| Audio (analog, HDMI/DP) | yes | ? | ⚪ | |
| Ethernet I225-V | n/a on MacPro7,1 (Intel I210) | ? | ⚪ | |
| CPU PM + sensors (btop/iStat) | yes | 🟡 SMCProcessorAMD | ⚪ | |
| iGPU | n/a | disabled | ⚪ | |
