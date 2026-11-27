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
| Wi-Fi | yes | 🟡 MtkWirelessWifi 1.1.1: 802.11ax, 5 GHz 80 MHz, 94/42 Mbps; ~1 min gateway dropouts seen. AirportMtkWlan 2.3.3 AWDL beta tried 2026-11-27: worse (Clipboard Mac→iPhone lost, uplink −15 %, Tx 432), rolled back (EFI PR #10) | ⚪ | owner test 2026-11-27, MtkWirelessWifi 1.1.1 (EFI PR #10 step 0); networkQuality baseline |
| Bluetooth | yes | 🟡 AirPods connect and play; the iPhone can't be connected from either side | ⚪ | owner test 2026-11-27, MtkWirelessWifi 1.1.1 (EFI PR #10 step 0) |
| AirDrop | yes | 🟡 discovery both ways, **no transfer** | ⚪ | owner test 2026-11-27, MtkWirelessWifi 1.1.1 (EFI PR #10 step 0) |
| Handoff | yes | ✅ Safari tab iPhone → Mac Dock | ⚪ | owner test 2026-11-27, MtkWirelessWifi 1.1.1 (EFI PR #10 step 0) |
| Universal Clipboard | yes | ✅ both ways; MtkWireless 1.1.3: 10/10 Mac→iPhone, 10/10 iPhone→Mac (owner T3, 2026-11-27) | ⚪ | owner test 2026-11-27, MtkWirelessWifi 1.1.1 (EFI PR #10 step 0) |
| AirPlay to Mac (receive) | yes | ✅ music, video, iPhone screen mirroring | ⚪ | owner test 2026-11-27, MtkWirelessWifi 1.1.1 (EFI PR #10 step 0) |
| AirPlay of DRM video (Apple TV app mirroring) | yes | ⛔ "device not supported" (FairPlay, see the FairPlay row) | ⚪ | owner test 2026-11-27, MtkWirelessWifi 1.1.1 (EFI PR #10 step 0) |
| Continuity Camera | yes | 🔴 wired only; iPhone recognized, no image; wireless fails. Hypothesis: no hardware HEVC decode (VideoToolbox on VCN 4, M4) | ⚪ | owner test 2026-11-27, MtkWirelessWifi 1.1.1 (EFI PR #10 step 0) |
| Sidecar / Universal Control / iPhone Mirroring / Instant Hotspot / Auto Unlock / AirPlay peer-to-peer | yes | ? not tested | ⚪ | |
| Audio (analog, HDMI/DP) | yes | ? | ⚪ | |
| Ethernet I225-V | n/a on MacPro7,1 (Intel I210) | ? | ⚪ | |
| CPU PM + sensors (btop/iStat) | yes | 🟡 SMCProcessorAMD | ⚪ | |
| iGPU | n/a | disabled | ⚪ | |
