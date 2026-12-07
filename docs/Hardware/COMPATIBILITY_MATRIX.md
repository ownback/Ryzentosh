# Compatibility matrix

macOS **26.7.1 (25G241)** (pinned) · OpenCore **1.0.8** · SMBIOS MacPro7,1. Status: ✅ parity · 🟡 works with caveats · 🔴 broken/missing · ⚪ not started · ⛔ out of scope by policy (documented behaviour instead). "Live" = what the machine runs today (legacy Vermilion/other kexts), "Ryzentosh" = our components.

## Release 0.1.0-alpha (GPU-neutral EFI, draft)

The EFI for the release (`docs/Releases/0.1.0-alpha/`). One machine, one macOS build (25G241), SIP on, Apple Secure Boot. "Evidence" cites `docs/LLMs/STATE.md` (2026-12-07 entries, times in UTC) and the Ryzentosh-EFI PRs. ⏳ = needs a reboot or a person at the screen, after the 24 h RC soak (T0 2026-12-07 06:00:54Z); these rows must be settled before publishing.

| Feature | Real Mac reference | 0.1 status | Evidence |
|---|---|---|---|
| Boot to macOS 26.7.1, OpenCore 1.0.8, MacPro7,1 | yes | ✅ on the reference machine | every kept candidate booted (EFI#29, #31, #33, #34, #35, #36, #32); RC soak running |
| SIP and authenticated root | on | ✅ `csrutil` enabled, authenticated-root enabled, csr `00000000` | EFI#36, boot 05:29Z |
| Apple Secure Boot | T2 verifies the chain | 🟡 OpenCore `SecureBootModel` Default: `AppleSecureBootPolicy` %01, `HardwareModel` j160ap, boot.efi `SB:P 0x1`, all kexts load. A software policy, not a T2 | EFI#36 |
| Recovery boot under Secure Boot; HFS+ installer volume; picker; boot screen; boot to desktop time | yes | ⏳ not tested yet (`reltest` boot with the owner at the screen) | RC plan, EFI#37 |
| Restart, power-off shutdown, cold boot | yes | ⏳ after T+24 h | EFI#37 |
| Display output | GPU driver | 🟡 firmware framebuffer through IONDRV, 2560×1440, no acceleration | EFI#32 boot 05:41Z; EFI#33 (BAR 256 MB, desktop unchanged) |
| GPU acceleration, Metal, video decode | yes | 🔴 not in 0.1: no GPU kext shipped (GPU work parked) | RELEASE-0.1 |
| System sleep / wake | yes | 🔴 never sleeps: `System sleep preventers: .Display_boot`; `pmset sleepnow` does nothing | bench, E-1, NVMe and hygiene boots 2026-12-07 |
| Display sleep (screen off/on) | yes | ⏳ owner check during the soak | RC checklist |
| USB ports | yes | 🟡 `usbmap.py verify-live` ok; all 5 devices present before and after (Bluetooth, USB stick, mouse, keyboard, USB audio). Each port at the right speed (the per-port moves) is ⏳ | EFI#35 boot 05:04Z; PLATFORM USB-PCHECKS |
| Internal NVMe reported as built-in | yes | ✅ `diskutil` Internal, IOPolledInterface; P1–P4, P6 PASS; sleep part N/A | EFI#31 boot 01:57Z |
| CPU sensors | SMC `TC0P` etc. | 🟡 `TCXc` temperature and `PCPT` package power correct, tracking load (P0–P5 PASS). **`TC0P` absent**: some apps show no CPU temperature | EFI#34 boot 04:55Z; CPU#2 merged (205e641) |
| CPU boost and power management | XCPM / CPU PM | 🟡 boosts without OS power management: 5268 MHz single thread, 4958 MHz all-core median. Idle about 29 W; C-states, CPPC/X3D CCD scheduling, EPP not done | Ryzentosh-CPU P5 99fb2dd, F-0001 |
| Machine-check reporter (AMD) | n/a | 🟡 `AppleIntelMCE*` absent and the MCE block attached. Preventive: the panic it guards against was never reproduced on 25G241; the real MCE test is after 0.1 | EFI#34 |
| ACPI (24 processors, EC, USBX) | firmware | ✅ both SSDTs from Ryzentosh-ACPI v0.1.0, byte-identical to the previously live tables | ACPI Lead cmp 2026-12-07 |
| Wi-Fi (MT7922) | Apple/Broadcom | 🟡 MtkWireless 1.1.3 (third party, fetched by the user with `fetch-wireless.py`, not in the zip) associates and carries traffic; **#4: a router-side outage after re-association** (112 s silence, same with the hardware MAC). Throughput numbers are from 1.1.1 (94 / 42 Mbps down / up) | WIRELESS#4 captures 01:27Z; every RC sample Wi-Fi up; EFI#10 baseline |
| Bluetooth | yes | 🟡 controller on, `bluetoothd` accepts it (BlueToolFixup + MtkWirelessBT, the latter fetched by the user). AirPods played in the 1.1.1 test; **iPhone pairing failed then and was not retested on 1.1.3** | RC samples; EFI#10 baseline |
| AirDrop | yes | 🟡 discovery both ways, **no transfer** (1.1.1 evidence; not retested on 1.1.3; WIRELESS#1) | EFI#10 baseline |
| Handoff, Universal Clipboard, AirPlay receive | yes | 🟡 worked in the 2026-11-27 tests (Handoff and AirPlay receive on 1.1.1; Universal Clipboard 10/10 both ways on 1.1.3). **Not retested on 0.1** (different kext set, SIP and Secure Boot on) | owner tests 2026-11-27 |
| Ethernet (I225-V) | n/a | ⏳ not evidenced in the 0.1 checks (it stays up with `pci=0x8000000`, the boot-arg's justification) | EFI#33 |
| Audio (USB and analog), Bluetooth audio | yes | ⏳ the USB audio device enumerates; playback is an owner check during the soak | RC checklist |
| Wallet / Apple Pay / PassKit | yes (with Secure Enclave) | 🟡 the first PassKit call per boot waits about 21 s (`passd` retries once); the answer is "no", as before. Touch ID, Apple Pay and SEP attestation stay ⛔ (never faked, ADR-0003) | EFI#29 e1-check: PASS WITH COST |
| Install path: boot from a USB stick through `EFI/BOOT/BOOTx64.efi` | n/a | ⏳ never booted (the bench boots `OpenCore.efi` from a firmware entry); the file is the unmodified OpenCorePkg 1.0.8 binary | open item in NOTES.md |
| Install path: firmware boot entry made with `efibootmgr` | n/a | ⏳ not yet verified on the reference machine | open item in NOTES.md |
| Install path: boot without the two MtkWireless kexts (before `fetch-wireless.py`) | n/a | ⏳ not boot-tested. From the 1.0.8 source and `ocvalidate`: skipped silently with the shipped config (logging off); with logging on, `HaltLevel` stops the boot. To be tried only on release (`reltest`) bytes | LICENSES.md section 3 |
| Install path: `fetch-wireless.py`, then first boot | n/a | ⏳ the script ran only on a Linux scratch folder; the result equals the soaked kexts byte for byte | `release.py manifest` pins |
| Panic log in NVRAM | yes | 🔴 not saved: `DisableVariableWrite` blocks it (EFI#6); a panic reboots and leaves nothing | EFI#32, EFI#36 |
| AMD kernel patches | n/a | 🟡 not in the zip (no upstream licence): the user runs `prepare-config.py`; tested equal to efi-stage | EFI#30 test 2026-12-07 |

## Whole project (live today vs Ryzentosh)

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
| Apple Secure Boot (T2 service) | T2 verifies boot chain | ? (SecureBootModel unset/unknown) | 🟡 OpenCore SecureBootModel Default in 0.1 (EFI#36); RB-0003d still open for a real T2 path | see the 0.1.0-alpha section |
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
| CPU PM + sensors (btop/iStat) | yes | 🟡 SMCProcessorAMD | 🟡 sensors: RyzentoshCPU 0.1 (`TCXc`, `PCPT`; no `TC0P`); PM not started (F-0001) | see the 0.1.0-alpha section |
| iGPU | n/a | disabled | ⚪ | |
