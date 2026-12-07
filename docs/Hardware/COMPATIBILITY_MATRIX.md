# Compatibility matrix

macOS **26.7.1 (25G241)** (pinned) · OpenCore **1.0.8** · SMBIOS MacPro7,1. Status: ✅ parity · 🟡 works with caveats · 🔴 broken/missing · ⚪ not started · ⛔ out of scope by policy (documented behaviour instead). "Live" = what the machine runs today (legacy Vermilion/other kexts), "Ryzentosh" = our components.

## Release 0.1.0-alpha (GPU-neutral EFI)

The EFI for the release (`docs/Releases/0.1.0-alpha/`). One machine, one macOS build (25G241), SIP on, Apple Secure Boot. "Evidence" cites `docs/LLMs/STATE.md` (2026-12-07 entries, times in UTC) and the Ryzentosh-EFI PRs. **? = not tested** (the row says why). The RC soak ran 12 h 27 min (planned 24 h; the owner ended it early); the release config was then booted on the bench (one bench change: picker `Timeout` 0 instead of the shipped 5) (shutdown, cold boot, Recovery, without and with the fetched kexts).

| Feature | Real Mac reference | 0.1 status | Evidence |
|---|---|---|---|
| Boot to macOS 26.7.1, OpenCore 1.0.8, MacPro7,1 | yes | ✅ on the reference machine | every kept candidate booted (EFI#29, #31, #33, #34, #35, #36, #32); RC soak 12 h 27 min, 29 clean samples; release-config cold boot |
| SIP and authenticated root | on | ✅ `csrutil` enabled, authenticated-root enabled, csr `00000000` | EFI#36, boot 05:29Z |
| Apple Secure Boot | T2 verifies the chain | 🟡 OpenCore `SecureBootModel` Default: `AppleSecureBootPolicy` %01, `HardwareModel` j160ap, boot.efi `SB:P 0x1`, all kexts load. A software policy, not a T2 | EFI#36 |
| Recovery boot under Secure Boot | yes | ✅ reached on the release config with `Timeout` 0 (owner; Space in the picker shows Recovery) | post-soak session 2026-12-07, `rc-rel-nowifi` |
| HFS+ installer volume (OpenHfsPlus replacing `HfsPlus.efi`) | yes | ? not tested | no installer volume tried |
| OpenCore picker | yes | ✅ used on the release-test config; Space shows Recovery | post-soak session 2026-12-07 |
| Boot screen | yes | ? not recorded | |
| Power-on to desktop time | yes | ? not measured. The only number is ssh up 24 s after kernel start on the 18:47Z dev-overlay boot | |
| Power-off shutdown, cold boot | yes | ✅ on the release config with `Timeout` 0 (`rc-rel-nowifi`) | post-soak session 2026-12-07 |
| Restart (warm reboot) | yes | ✅ Apple menu, Restart worked twice (the 18:41Z and 18:47Z boots) | post-soak session 2026-12-07 |
| Display output | GPU driver | 🟡 firmware framebuffer through IONDRV, 2560×1440, no acceleration | EFI#32 boot 05:41Z; EFI#33 (BAR 256 MB, desktop unchanged) |
| GPU acceleration, Metal, video decode | yes | 🔴 not in 0.1: no GPU kext shipped (GPU work parked) | RELEASE-0.1 |
| System sleep / wake | yes | 🔴 never sleeps: `System sleep preventers: .Display_boot`; `pmset sleepnow` does nothing | bench, E-1, NVMe and hygiene boots 2026-12-07 |
| Display sleep (screen off/on) | yes | ✅ turns off after idle, wakes on the mouse (owner) | owner checklist 2026-12-07 |
| USB ports | yes | 🟡 `usbmap.py verify-live` ok; all 5 devices present before and after (Bluetooth, USB stick, mouse, keyboard, USB audio). **10 of 17 mapped ports confirmed physically** (every USB 2 half plus the internal audio and Bluetooth), consistent with BIOS 4005 `_UPC`/`_PLD`. **The 6 USB 3 (SS) nodes and the USB 2 to 3 pairing are firmware and spec only, never seen with a USB 3 device**; worst case a USB 3 device runs at USB 2 speed. Front-panel headers deliberately unmapped (15-port limit) | EFI#35 boot 05:04Z; PLATFORM#17 (desk evidence) |
| Internal NVMe reported as built-in | yes | ✅ `diskutil` Internal, IOPolledInterface; P1–P4, P6 PASS; sleep part N/A. The same config property is in the RC; not re-checked in the soak | EFI#31 boot 01:57Z |
| CPU sensors | SMC `TC0P` etc. | 🟡 `TCXc` temperature and `PCPT` package power correct, tracking load (P0–P5 PASS). **`TC0P` absent**: some apps show no CPU temperature | EFI#34 boot 04:55Z; CPU#2 merged (205e641) |
| CPU boost and power management | XCPM / CPU PM | 🟡 boosts without OS power management: 5268 MHz single thread, 4958 MHz all-core median. Idle about 29 W; C-states, CPPC/X3D CCD scheduling, EPP not done | Ryzentosh-CPU P5 99fb2dd, F-0001 |
| Machine-check reporter (AMD) | n/a | 🟡 `AppleIntelMCE*` absent and the MCE block attached. Preventive: the panic it guards against was never reproduced on 25G241; the real MCE test is after 0.1 | EFI#34 |
| ACPI (24 processors, EC, USBX) | firmware | ✅ both SSDTs from Ryzentosh-ACPI v0.1.0, byte-identical to the previously live tables | ACPI Lead cmp 2026-12-07 |
| Wi-Fi (MT7922) | Apple/Broadcom | 🟡 MtkWireless 1.1.3 (third party, fetched by the user with `fetch-wireless.py`, not in the zip) associates and carries traffic; **#4: a router-side outage after re-association** (112 s silence, same with the hardware MAC). Throughput numbers are from 1.1.1 (94 / 42 Mbps down / up) | WIRELESS#4 captures 01:27Z; every RC sample Wi-Fi up; EFI#10 baseline |
| Bluetooth | yes | 🟡 controller on, `bluetoothd` accepts it (BlueToolFixup + MtkWirelessBT, the latter fetched by the user). **An iPhone pairs, but no connection stays up afterwards** (profile connect fails). AirPods and other accessories untested on 0.1 | WIRELESS#12; RC samples |
| AirDrop | yes | 🟡 works both ways but slow: about 0.3 MB/s (100 MB in about 5 minutes). The driver keeps AWDL in Low Power instead of its fast mode | WIRELESS#24; RC checks 2026-12-07 |
| Handoff | yes | ? not tested (needs iCloud) | |
| Universal Clipboard | yes | 🟡 worked in the 2026-11-27 tests on 1.1.3 (10/10 both ways); not retested on 0.1 | owner tests 2026-11-27 |
| AirPlay to the Mac (receive), over a shared Wi-Fi network | yes | ✅ audio and screen mirroring. The Accept button appears when you hover over the request or click and hold it | owner 2026-12-07 08:3xZ |
| AirPlay peer-to-peer (no shared Wi-Fi network) | yes | 🔴 not supported by the Wi-Fi driver (AWDL advertiser error) | WIRELESS#9 |
| Ethernet (I225-V) | n/a | ? not tested (no cable on the bench). `pci=0x8000000` is in the boot-args to keep it answering, but that was not checked | EFI#33 |
| USB audio | yes | ✅ works (owner) | owner checklist 2026-12-07 |
| Analog audio, Bluetooth audio | yes | ? not tested on 0.1 | |
| Wallet / Apple Pay / PassKit | yes (with Secure Enclave) | 🟡 the first PassKit call per boot waits about 21 s (`passd` retries once); the answer is "no", as before. Touch ID, Apple Pay and SEP attestation stay ⛔ (never faked, ADR-0003) | EFI#29 e1-check: PASS WITH COST |
| Install path: boot from a USB stick through `EFI/BOOT/BOOTx64.efi` | n/a | ? **not tested** (no spare stick; the bench boots `OpenCore.efi` from a firmware entry). The file is the unmodified OpenCorePkg 1.0.8 binary | NOTES.md |
| Install path: firmware boot entry made with `efibootmgr` | n/a | ? **not verified on the reference machine** | NOTES.md install step 7 |
| Install path: boot without the two MtkWireless kexts (before `fetch-wireless.py`) | n/a | ✅ on the release config with `Timeout` 0: macOS boots, both kexts skipped silently, no halt (logging off). With logging on, OpenCore would halt (source reading, not booted) | `rc-rel-nowifi` 2026-12-07 |
| Install path: `fetch-wireless.py --download`, then boot | n/a | ✅ on macOS the script rebuilt the tested tree byte for byte; the boot had 9 kexts, Wi-Fi and Bluetooth up, SIP on, Secure Boot policy %01 | `rc-rel-fetched` 2026-12-07 |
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
