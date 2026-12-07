# Assumption audit, December 2026 (issue #17, part 1)

The owner asked for this on 2026-12-07: verify everything we were unsure of or had assumed, using GitHub, Reddit, vendor docs and open source. This builds on the prior-art survey (#15, PR #16) and doesn't repeat it.

**Method:**
- `git grep` over the control plane and every Ryzentosh-* repo (origin/main, plus the CPU Lead's `research/14-cpu-phase2` drafts) for assumed / unverified / untested / open question / TODO / likely / probably / hypothesis / unknown. About 240 hits in STATE, ROADMAP, FINDINGS, ADRs, TESTPLANs, COMPATIBILITY_MATRIX, GPU_API_MATRIX, RELEASE-0.1 and the Lead STATE files.
- The hits were deduped into the items below and prioritised as the issue asks: CPU phase 2 first, then GPU, WIRELESS, PLATFORM, EFI.
- Evidence came from five track workers plus a read-only Reddit pass. Their notes, with every URL and repo@commit:path:line, are in [assumptions-2026-12/](assumptions-2026-12/): [cpu.md](assumptions-2026-12/cpu.md), [gpu.md](assumptions-2026-12/gpu.md), [wireless.md](assumptions-2026-12/wireless.md), [platform-efi.md](assumptions-2026-12/platform-efi.md), [reddit.md](assumptions-2026-12/reddit.md) and [tooling.md](assumptions-2026-12/tooling.md). The tooling half is in [TOOLING-2026-12.md](TOOLING-2026-12.md).

**Reading the tables:**
- **Verdict:** confirmed / refuted / partly / open.
- **Evidence tags:** [D] vendor or primary doc · [S] source code (repo@commit:path:line) · [C] community report (forum, Reddit, issue) · [I] inferred · [V] already verified on our machine by an earlier task.
- The "Source" column gives the short form. The track notes have the full citation.

This was a desk audit: nothing was built, run, booted or written to an ESP. Items that only the hardware can settle are listed at the end with the test that settles each.

## Flags for running Leads (already sent to the Orchestrator)

| To | Finding | Effect |
|---|---|---|
| **CPU** (ADR-0002) | The firmware `_CST` lives on `\_SB.PLTF.C000`–`C017` (SSDT `AMD CPU`), not on the SSDT-CPUR `PRxx` objects AppleACPICPU binds, which have only `_STA` (C2). | As drafted, B1 finds no `_CST` and stays on HLT. Read `PLTF.Cxxx._CST` by matching ProcessorId to `_UID`, or add `_CST` forwarders in SSDT-CPUR (ACPI). |
| **CPU** (ADR-0002 O1/O6) | C2/C3 are SystemIO **0x414/0x415** (18/350 µs), C1 is FFH MWAIT 0x0. `_CST` is static (no `_OSC`/`_PDC` dependency); no Notify 0x81, only 0x85 (CPPC re-rank) (C2). | O1 and O6 answered at the desk; 0008 confirms. Predicted CStateAddr 0x413. |
| **CPU** (track B, SMU) | Raphael SMU mailbox values are right, but STATE and #15 swap rsp and args: RSMU cmd 0x3B10524 / rsp 0x3B10570 / args 0x3B10A40; MP1 cmd 0x3B10530 / rsp 0x3B1057C / args 0x3B109C4 (C1). | Use the {cmd, rsp, args} order; SMN through the 0x60/0x64 register pair. |
| **CPU** (ADR-0004) | VERW_CLEAR = 0 doesn't mean TSA is unmitigable: Zen 3/4 never report it, and Linux enables it itself at microcode ≥ 0x0A60120A (C9). | The VERW-before-VMRUN gate checks the microcode revision, not the CPUID bit. |
| **CPU** (F-0004) | The ~112 W all-core ceiling is the stock X3D voltage cap, not TDC/EDC (C5). | macOS isn't missing PPT; 0008 Part B is a confirmation. |
| **CPU** (ADR-0004 A2) | QEMU master doesn't read `kern.hv_support`, uses HV_VM_DEFAULT, run_until(FOREVER) and a user-space APIC; UTM hard-codes "supported" (C12). | No named client is left for the in-kernel APIC (A2). A1 must offer TPR-shadow and APIC-access caps. |
| **ACPI** | SSDT-CPUR's `PblkAddress 0x810` is copied from Dortania's prebuilt SSDT-CPUR (P2). On this board 0x810+4 = 0x814 isn't a C-state port. | ACPI#3: set P_BLK to 0/0 (the firmware has `_CST`). |
| **WIRELESS** | The premise of #24 is refuted (W1). AWDL stuck in Low Power (3 of 16 slots, ~0.3–0.45 MB/s) matches the documented symptom of a driver that never calls `IO80211SkywalkInterface::updateInterfaceDataStats`. Real Macs program AWDL sequences that contain a DFS infra channel. | Check the data-stats call before blaming DFS. An AP on ch 36–48 is the cheap discriminator. |
| **WIRELESS** | `amtk_awdl_offchan=0` isn't Mac behaviour (W8): real Macs leave the AP channel. | Treat WIRELESS#1 as a workaround to remove. |
| **EFI / GPU** | PAT: AMD_Vanilla PR #216. Setting PA6 = WC alone hung a Navi 21 (constant GFX ring timeouts). A variant that also keeps RAM write-back through `pmap_set_cache_attributes` is reported stable (G4). | EFI#39's GPU-phase plan ("write xnu's PAT") isn't a safe one-step test. |
| **EFI** | #15's "PENRYN never matches" (from liberator) is refuted: OpenCore's `XmlParseContent` trims trailing whitespace (P8b). EFI#39 had already shown it on the live machine. | None (EFI#39 stands). |

## CPU (Ryzentosh-CPU phase 2, issue #14)

Firmware facts come from this board's own BIOS 4005 ACPI dump (DSDT sha256 `04b1c5ed…`, the same as Ryzentosh-ACPI `docs/LLMs/re/firmware-tables-bios4005.md`). It was read in place in the private area; only names, ports and values are cited, never table bytes. The Lead re-checked the port claim: the `AMD CPU` SSDT has 48 SystemIO descriptors at 0x414 and 48 at 0x415 (`_CST` + `_LPI` × 24).

| ID | Assumption (where) | Verdict | Source | Action |
|---|---|---|---|---|
| C1 | Raphael SMU mailboxes RSMU {0x3B10524, 0x3B10A40, 0x3B10570}, MP1 {0x3B10530, 0x3B109C4, 0x3B1057C}, unverified on Zen 4 (STATE, PHASE2-PLAN, #15) | **values confirmed, labels wrong**: rsp and args are swapped. Correct: RSMU cmd/rsp/args = 0x3B10524/0x3B10570/0x3B10A40; MP1 = 0x3B10530/0x3B1057C/0x3B109C4. No public AMD doc of the mailbox | [S] amkillam/ryzen_smu@d2983668 `smu.c:410-415, 525-531`; leogx9r/ryzen_smu@e61177d0; irusanov/ZenStates-Core@7c244b98 `Zen4Settings.cs`; FlyGoat/RyzenAdj@44438e1b `nb_smu_ops.c:27-29` | CPU: fix the order; confirm `smu_get_version` (msg 0x02) on Linux in 0008 |
| C2 | Deep C-states are `_CST` SystemIO; CStateAddr+1 enters CC6; `_CST` may depend on `_OSC`/`_PDC` (ADR-0002 O1/O6, F-0003, #15) | **mechanism confirmed, location and ports corrected**. `_CST` sits on `\_SB.PLTF.C0xx`: C1 FFH MWAIT 0x0 (1 µs), C2 SystemIO **0x414** (18 µs), C3 **0x415** (350 µs). `_LPI` mirrors them, `_CSD` = HW_ALL per SMT pair. Static `Name`, so no `_OSC`/`_PDC` dependency. No Notify 0x81 | [D-fw] BIOS 4005 SSDT `AMD CPU`; [S] torvalds/linux `acpi_processor.c:954-957`, `processor_idle.c:239-240, 856-868`; [C] Arch BBS 313189 (C2 0x414 on AM4), ocerman/zenpower#18 (0x814 on TRX40) | CPU: ADR-0002 must read `PLTF.Cxxx._CST`; 0008 predicts acpi_idle C2 "ACPI IOPORT 0x414" |
| C3 | CPPC is MSR-based with `_CPC`; CPPC_REQ = max/min/des/epp; X3D ranking (ADR-0002, PHASE2-PLAN B2) | **confirmed**. The firmware `_CPC` (rev 3) uses the CAP1/REQ/ENABLE MSRs (NominalFreq 4401, LowestFreq 545, AutonomousSelEnable 1). Linux's X3D driver binds on this board and defaults to "frequency" (frequency CCD first). The BIOS menu default is open | [S] linux `arch/x86/include/asm/msr-index.h:780-801`, `amd-pstate.c:2295-2330`, `drivers/platform/x86/amd/x3d_vcache.c`; [D-fw] `_CPC` | CPU (B2): policy from IOPMrootDomain; 0008 reads the prefcore ranking |
| C4 | HWCR bit 30 = IRPerfEn (the F-0003 correction) | **confirmed** (bit 25 = CPB disable) | [S] linux `msr-index.h:908-918` | none |
| C5 | Package stops at ~112 W: "likely TDC/EDC or the X3D voltage cap" (F-0004, STATE) | **X3D voltage cap confirmed, TDC/EDC refuted**. Stock runs draw 106–115 W; no source shows 140 W+ at stock | [C] SkatterBencher #58 (7900X3D stock); [C] Tom's Hardware review (114 W, snippet only) | CPU: F-0004 note; macOS isn't short of PPT |
| C6 | "SVM Mode" disabled by default on ASUS AM5 (ADR-0004 O8) | **open**: no B650E-I statement; an ASUS server FAQ says Enabled; the RyzenHV author's own Zen tool shows `VM_CR.LOCK 1` [C] | [D] AMD APM vol. 2 rev 3.38 §15.4, §15.30.1; [C] r/Ryzentosh RyzenHV thread (2026-10-29) | 0008 Part A step 3 (VM_CR bit 4) |
| C7 | SVM can't intercept RDRAND/RDSEED (ADR-0004 O9) | **confirmed** | [D] APM 3.38 Table B-1; [S] linux `arch/x86/include/asm/svm.h:55-121` | CPU: VZ must mask it by the cap word (O9 RE stays) |
| C8 | No TSC-deadline timer on Zen 4; SVM has no preemption timer (ADR-0004 S2) | **confirmed** for Zen 4 and SVM. Whether a later AMD generation adds TSC-deadline is open | [D] APM 3.38 §16.4; [V] bench CPUID 1 ECX[24] = 0; [S] linux kvm `svm.c` (no `set_hv_timer`) | CPU: run_until deadlines need emulation |
| C9 | VERW_CLEAR = 0 means the TSA mitigation is unavailable; BIOS 4005 predates the fix (CPU STATE) | **refuted**. Zen 3/4 never set VERW_CLEAR; Linux forces it on at microcode ≥ 0x0A60120A. 4005 (AGESA ComboAM5 PI 1.3.0.1d, 2026-10-27) is newer than the TSA AGESA (1.2.0.3x) | [S] linux `arch/x86/kernel/cpu/amd.c:387-427`; [C] AMD-SB-7029 table (search snippet, amd.com blocked); [D] ASUS support API | CPU: gate on the microcode revision; 0008 records microcode and `vulnerabilities/tsa` |
| C10 | xnu facts: (a) `pmKextRegister` refuses re-registration, `pmUnRegister` unexported; (b) xcpm.mode 0 ⇒ `pmDispatch` NULL; (c) `hv_support_available` comes only from CPUID.VMX; (d) one pset per LLC, no AMD preferred-core logic; (e) xnu's PAT sets PA6 = WC | **(a) (c) (d) (e) confirmed; (b) partly**: "mode 0 ⇒ NULL" isn't in public source | [S] apple-oss-distributions/xnu@xnu-12377.121.6 (file:line in cpu.md §C10) | CPU: keep the direct `pmDispatch` read in the B1 gate |
| C11 | Lilu hands out the patcher only via `onPatcherLoad`, finalised at `PE_initialize_console(kPEEnableScreen)` (ADR-0004 review B1) | **partly**: finalisation confirmed, but `onKextLoad` callbacks also receive `KernelPatcher&`, and `onPatcherLoad` runs later on a `thread_call` | [S] acidanthera/Lilu@0249c3a `kern_start.cpp:81, 92-120, 345-352`, `kern_api.cpp` | CPU: treat the patcher callback as asynchronous (the ADR already does) |
| C12 | QEMU hvf facts (A0 open item 7); A2 serves QEMU/UTM (#15) | **confirmed, and A2 loses its client**: no `kern.hv_support` read; `HV_VM_DEFAULT`, `HV_VCPU_DEFAULT`, `run_until(FOREVER)`, `hv_vmx_read_capability`, fpstate; user-space APIC with TPR shadow and APIC-access virtualisation if the caps allow. UTM hard-codes "supported" | [S] qemu/qemu@1774f220 `target/i386/hvf/hvf.c:83-104, 188-207, 299-367`; utmapp/UTM@3d4b8d8c | CPU: A1 must offer TPR-shadow + APIC-access caps; re-justify A2 |
| C13 | amdhv: VZ guests run on 26.7.3 (Zen 2); VZ needs no in-kernel APIC (#15) | **open for VZ on 26.7.x** (no independent report: amdhv has issues disabled, nothing in UTM/docker/lima issues or on Reddit after 2026-10-30). **APIC half confirmed** (A0 Q7, C12) | [C] OverlordDev/ryzen-hypervisor.framework #14 (VZ SIGILL on 26.7.1), #4, #13; [C] r/Ryzentosh RyzenHV thread (Zen 2/3 selftest ok, colima/minikube ok, OrbStack not) | CPU: VZ-on-26.7 stays amdhv's claim until A1 T5 |
| C14 | k10temp: Zen 4 has no Tctl offset; Tctl at SMN 0x59800 (ADR-0001 v0.1) | **confirmed** | [S] linux `drivers/hwmon/k10temp.c:68-77, 118-131, 465-468` | none |

## GPU (Ryzentosh-GPU, clean-room)

| ID | Assumption (where) | Verdict | Source | Action |
|---|---|---|---|---|
| G1 | Metal 4 is Apple-silicon only, so Metal 3 is the x86 ceiling (STATE, GPU_API_MATRIX) | **confirmed**. The MTL4 front-end classes exist on x86, but no x86 driver uses them | [D] WWDC25 session 205; [D] Apple Metal Feature Set Tables (Oct 2026): Metal 4 from Apple7 (M1/A14); [V] 0 MTL4 refs in the x86 drivers | GPU: Metal 4 stays parked (U14 stays) |
| G2 | No macOS shipped Navi 31/32/33; Apple's x86 AMD stack stops at Navi 2x (ADR-0004) | **confirmed**. The 25G241 AMDRadeonX6000 IDs cover Navi 10/12/14/21 (0x73A2/A3/AB/BF) and 23 (0x73E0/E3/FF); no Navi 22/24, gfx11 or Raphael | [V] RB-0004bc-gate (Info.plist); [D] Dortania GPU guide | none |
| G3 | Apple's x86 Metal drivers subclass `MTLIOAccelDevice`, not IOGPU's `IOGPUMetalDevice` (#15 open question for RB-0004a) | **confirmed** for AMD, Intel and paravirt; no x86 driver is built on `IOGPUMetalDevice` | [V] RB-0004a §4; [S] 780m-hackintosh, RedNavi, vermilion-xtx | GPU: stay on `MTLIOAccelDevice`; the #15 question is closed |
| G4 | The AMD_Vanilla PAT patch (0x0007010600070106) turns WC into UC- and costs GPU performance (EFI#39) | **confirmed**, plus a **new risk**: PA6 = WC alone hangs Navi 21; adding a RAM-WB `pmap_set_cache_attributes` patch reportedly fixes it (0.74 vs 0.09 GB/s VRAM WC stores). Zen 4 unmeasured | [D] AMD_Vanilla README; [C] AMD_Vanilla PR #216 + comments (Navi 21 test), PR #181 | EFI + GPU: design the PAT change together with the RAM-attribute side. Bridge 0008 reads MSR 0x277 |
| G5 | Metal plug-in discovery beyond `/System/Library/Extensions` is unknown (control-plane RB-0004a brief) | **refuted as unknown**: `GPU_STANDARD_BUNDLE_PATHS` searches `/Library/GPUBundles` first, then `/S/L/E` | [V] Ryzentosh-GPU RB-0004a §1.2; [S] reims-vgpu design.md | Close the open line in the brief |
| G6 | macOS VRR takes its floor from the display's range (owner decision: 48 Hz floor) | **confirmed**. Intel Macs, even iGPU-only ones, have Adaptive Sync; Apple says not to use HDMI | [D] support.apple.com/102144 | Keep the floor = the display's minimum. No source for HDMI 2.1 FRL or 4K240 on any Mac |
| G7 | Real Macs drive HDR10 externally and send a CTA-861.3 packet (GPU#42, #51) | **partly**. HDR10 output on Intel+AMD Macs (iMac 2020+, Mac Pro 2019+) is confirmed. The packet itself is **open** (no public capture) | [D] support.apple.com/102205 | #42/#51 stay open (needs a capture) |
| G8 | x86 AMD Macs get VideoToolbox HW decode/encode through AMDRadeonVADriver2 (U8/U9/U15) | **partly**: HEVC/H.264 encode yes [C]; AV1 decode not exposed by Apple although the silicon has it [I]; the encoder seam needs RE | [V] GPU_API_MATRIX §12.2; [S] Linux `nv.c`; [C] MacRumors | U9/U15 stay RE items |
| G9 | Continuity Camera shows no image because there's no HW HEVC decode (COMPATIBILITY_MATRIX) | **open**. Apple lists no T2, Intel or HEVC requirement. Two cheap non-GPU causes to rule out first | [D] Apple 102546; [C] Apple Community (ContinuityCaptureAgent firewall; camera-less desktops) | Test the firewall setting before blaming decode |
| G10 | 4K/HDR FairPlay on Intel needs a T2 (RB-0004d, DECISIONS) | **confirmed for Netflix 4K** [D]; no Apple statement for the Apple TV app. A community Navi 31 driver loses DRM with relaxed AMFI [C] | [D] help.netflix.com/node/55764; [D] Dortania DRM; [C] r/hackintosh 2026-11-05 | RB-0004d: record it as a parity gap tied to T2 |
| G11 | Safari 26 has WebGPU on by default (U16) | **confirmed** | [D] webkit.org/blog/17333 | U16 (Safari.app override) stays a bench check |
| G12 | The Raphael iGPU can drive 1440p@240 from the board; the dGPU idles at 30–50 W at high refresh (ADR-0005) | **partly**. HDMI **cannot** (ASUS: 4K@60; TMDS ≤ 600 MHz vs ~950 MHz needed). USB-C DP alt (8K@60 per ASUS) plausibly can [I]. dGPU idle is 5–100 W depending on refresh, VRR, monitors and driver. **Linux 7.3.0 regressed 7900 XTX idle (11 → 73 W at 4K160)**, and this machine runs 7.3.x | [D] ASUS spec page; [S] Linux dcn315; [C] CachyOS forum (Oct 2026), Tom's Hardware, r/Amd | ADR-0005: the iGPU path needs the USB-C DP output. Bridge idle numbers on 7.3.x may be inflated: record the kernel version |
| G13 | CrossOver 27 dropped Intel Macs ("reportedly", GPU_API_MATRIX) | **confirmed (secondary)**: released 2026-06-11, Apple silicon only | [C] Born City; CodeWeavers page 403 | Drop "reportedly" |
| G14 | HIP SDK for Windows covers the RX 7900 XTX (W19) | **confirmed** for HIP SDK 7.2.0. The ROCm 10.2 Windows row is still unresolved | [D] rocm.docs.amd.com system requirements | Keep W19 [D], W18 [U] |

New Navi 31 work since #15: none beyond the registered repos. A Reddit post (2026-11-05) reports a community Navi 31 driver (`leolivm/vermilion`, licence NOASSERTION, not read) with Metal 3 and two monitors on a 7900 XT in an Intel box, and freezes under benchmarks on a 7900 XTX (2026-11-08) [C]. It is the upstream of our study-only `vermilion-xtx`.

## WIRELESS (Ryzentosh-WIRELESS, MT7922)

| ID | Assumption (where) | Verdict | Source | Action |
|---|---|---|---|---|
| W1 | AirDrop at 0.3 MB/s comes from IO80211 rejecting a channel sequence with the DFS infra channel 100 (STATE, WIRELESS#24) | **refuted as parity**. Real-Mac sequences contain the infra channel, DFS included, and a real Mac works with the AP on ch 120. The exact symptom (Low Power 3/16, `HasActAirDrop 0`) is documented for a driver that doesn't feed AWDL data stats | [S] repositories/ax210-airdrop-awdl-hackintosh `docs/reference/io80211-driver-contract.md:22-32`, `docs/research/awdl-tx-timing.md:58`; [D] Stute et al., MobiCom 2018, Table 2; [D] Visser, APNIC 58 slides | WIRELESS: implement or check the `updateInterfaceDataStats` reporting; retest with the AP on ch 36–48. Related, from a hackintosh: Intel firmware opens AWDL's ch 149 only once a regulatory country is known, otherwise it falls back to ch 6, slow ([C] r/hackintosh ForbiddenItlwm thread, 2026-11-10). So check W9 (country code) too. No report found of real Macs being slow on a DFS AP ([C] Reddit gap pass) |
| W2 | MT7922 firmware has what AWDL needs | **mostly confirmed**: remain-on-channel, 2-channel concurrency and P2P yes (gated on `MT792x_FW_CAP_CNM`, bit 7); NAN no. The local firmware's feature byte is `0xc0` | [S] torvalds/linux mt76 mt792x; local MT7922 WM image (linux-firmware 20261124) | WIRELESS (W6): host-scheduled ROC windows |
| W3 | iPhone pairs but no profile stays up; `Unknown chipset 0`; H-a/H-c (RB-W1, WIRELESS#12) | **open**. `Unknown chipset 0` is probably just the label of enum 0 = THIRD_PARTY_DONGLE (the normal state with BlueToolFixup). H-a refined to BLE RPA/LE privacy plus a PHY-update wait on a non-Broadcom controller; H-c weak | [S] BrcmPatchRAM `BlueToolFixup.cpp`; [S] KSLengYu/BtRpaFix-kext (Apache-2.0, MT7925); MtkWireless docs; Arxusion#43 | WIRELESS: HCI trace should look for resolving-list/filter-accept-list writes and a missing LE PHY Update Complete |
| W4 | bluetoothd has rejected non-Apple controllers since macOS 12, which is why BlueToolFixup exists (ADR-0001 named workaround) | **confirmed**. BlueToolFixup 2.7.2 (2026-03-20) carries the macOS 26 patches; it has a SIGBUS report on 25G342 (not 25G241) | [D] BrcmPatchRAM README; [C] IntelBluetoothFirmware#517 | WIRELESS (W7): pin by build; the MtkWireless RPA plan needs 25G332+, so 25G332/342 reports don't carry over to us |
| W5 | BT 0489:e0e2 is an MT7922; firmware `BT_RAM_CODE_MT7922_1_1_hdr.bin` | **confirmed** | [S] torvalds/linux@9437ee8b6cf6 `drivers/bluetooth/btusb_main.c:742`, `btmtk.c:184-204` | none |
| W6 | Where the WPA supplicant lives (ADR-0001 row 4, open) | **partly**: itlwm and MtkWireless use Apple's supplicant (`USE_APPLE_SUPPLICANT`); the driver supplies the RSN IE and installs keys. Not yet shown on 25G241 | [S] Eric-AirportItlwm; MtkWireless `AirportMtkSkywalkInterface.cpp` | WIRELESS: RB-W1 Q8 from the KDK |
| W7 | MtkWireless 1.1.3 breaks with Private Wi-Fi Address (control-plane #4) | **unreported upstream, no fix**. v1.1.3 (2026-11-25) is the latest | [S] Dino-VN/MtkWireless issues and releases | Orchestrator/owner: whether to report upstream |
| W8 | A real Mac keeps AWDL on the AP channel while associated (`amtk_awdl_offchan=0`, WIRELESS#1) | **refuted**. Real Macs leave the AP channel, with at least about 25 % of slots on the AP | [D] Stute 2018 §7.5/Table 2; Visser 2024 slides 14–23 | WIRELESS#1: workaround, remove |
| W9 | How macOS learns the country code (W5, WIRELESS#8) | **partly**: `countryd` from location, MCC and 802.11d. IO80211 logs "Dynamic country code not supported on this device", so the driver must parse the Country IE | [C] Apple Wiki; MtkWireless `CountryLocale.hpp` | WIRELESS: RE the Family call path |

New since #15: Arxusion AirportMtkWlan v2.4.0–2.4.3 (2026-12-02…06) claims bidirectional AirDrop and BT Continuity on MT7922, PCIe BT only (ours is USB) [C, r/hackintosh]. A commenter alleges unattributed GPL-3.0 code from YYavicWiFi in it [C]. That matters for WIRELESS#14 (licence audit).

## PLATFORM and ACPI (Ryzentosh-PLATFORM, Ryzentosh-ACPI)

| ID | Assumption (where) | Verdict | Source | Action |
|---|---|---|---|---|
| P1 | Linux answers `_OSI("Darwin")` false on non-Apple hardware, so the Darwin-gated `_STA` objects stay hidden (ACPI#5) | **confirmed**, with one trap: Linux enables Darwin on `acpi_osi=Darwin` or DMI vendor "Apple Inc.". If Linux were ever chainloaded through OpenCore with SMBIOS spoofing, it would answer true. Limine boots aren't affected. Windows has no Darwin string | [S] torvalds/linux `drivers/acpi/osi.c:478-484`, `arch/x86/kernel/quirks.c:664-671`; [D] Microsoft `_OSI` page | ACPI: answer #5 from the desk; add the chainload trap to the docs. The bridge check stays as confirmation |
| P2 | `PblkAddress 0x810, PblkLength 6` has an unknown origin (ACPI#3) | **origin found, value wrong for this board**. It comes from Dortania's prebuilt SSDT-CPUR (32 Processors, all 0x810, length 6). With the ACPI layout P_LVL2/P_LVL3 = P_BLK+4/+5 = 0x814/0x815, but this board's firmware `_CST` uses **0x414/0x415** (C2). Linux uses P_BLK only without `_CST`. What macOS does with P_BLK is open | [S] dortania/Getting-Started-With-ACPI@1c55826 `compiled/SSDT-CPUR.aml` bytes; [S] Linux `acpi_processor.c:388-398`, `processor_idle.c:239-240`; [D-fw] BIOS 4005 SSDT `AMD CPU` | ACPI#3: set P_BLK to 0/0 (or 0x410 if a P_BLK is ever needed); the firmware `_CST` is authoritative |
| P3 | macOS needs a device named `EC`, whose consumer is AppleBusPowerController; USBX is read by it (ACPI#4) | **partly**: documented by Dortania on top of Acidanthera's SSDT-EC-USBX header; no Apple-side confirmation. On our machine AppleBusPowerController matches `IOResources`/`IORTC` | [D] Dortania EC page; [S] OpenCorePkg `SSDT-EC-USBX.dsl` header | ACPI#4 stays an RE item; mark it "documented by Dortania, unconfirmed" |
| P4 | AppleHDA is gone in Tahoe; the board's audio is the USB ALC4080 | **confirmed**. The board has ALC4080 + Savitech SV3H712 amp and no HDA codec. A B650E-E report confirms ALC4080 as USB audio on Tahoe | [D] Dortania Tahoe page; [D] ASUS spec; [C] perez987 repo; [C] r/hackintosh | none |
| P5 | Apple makes at most 15 ports per XHCI controller; the six SS nodes are fw + spec only | **15 confirmed**. No independent public USB map of the B650E-I exists, so the SS nodes stay unverified | [D] Dortania USB guide; [D] OpenCore `XhciPortLimit` | PLATFORM: a USB 3 stick test stays the only closer (the owner won't redo per-port plugging) |
| P6 | Phison E26 APST default; a BIOS ASPM option for GPP1; real-Mac NVMe values | **open**. Linux has no E26 quirk; no B650E-I BIOS menu source found | [S] Linux `drivers/nvme/host/{core,pci}.c`; [D] NVMeFix README | PLATFORM: Linux register read (Get Features 0x0C) on the bridge |
| P7 | `pci=0x8000000` keeps the I225-V answering (EFI#33, NOTES) | **partly**. The bit is `kIOPCIConfiguratorDefaultETF`: it skips enabling 8-bit and 10-bit Extended Tags for every PCIe device, the GPU included. "Keeps the I225-V answering" is unproven, and 0.1 ships no Ethernet kext | [S] apple-oss-distributions/IOPCIFamily `IOPCIConfigurator.h:166`, `IOPCIBridge.cpp:847, 4013-4033` | EFI/PLATFORM: keep for 0.1 but record the justification as unmeasured; a B650E-E user runs AppleIGC on Tahoe [C] |
| P11 | macOS 26 mounts the USB ESP despite fstab `noauto` (STATE, Orchestrator) | **confirmed as a known Tahoe behaviour**. Apple DTS: since a 26.6 security fix, the process editing fstab needs Full Disk Access, so first check whether the edit was saved at all | [C]+[D] Apple Developer Forums thread 844839 | Orchestrator: check FDA of the editor, then re-test `noauto` |

## EFI and boot (Ryzentosh-EFI)

| ID | Assumption (where) | Verdict | Source | Action |
|---|---|---|---|---|
| P8a | `SecureBootModel=Default` resolves to j160 for MacPro7,1 (KEXTS.md, EFI#36) | **confirmed** | [S] OpenCorePkg@1.0.8 `OcMacInfoLib/AutoGenerated.c:1831,1852`, `OcAppleImg4Lib.c:55` | none |
| P8b | AMD_Vanilla's PENRYN `Base` with a trailing space never matches (#15, from liberator) | **refuted**: `XmlParseContent` trims trailing whitespace | [S] OpenCorePkg@1.0.8 `OcXmlLib/OcXmlLib.c:993-996`; [V] EFI#39 (`hw.cpufamily` = PENRYN) | none |
| P8c | A `Kernel/Patch` `Identifier` resolves against the Boot KC only, with no fallback (RB-0003a) | **confirmed** | [S] OpenCorePkg@1.0.8 `PrelinkedContext.c:1266-1277`, `KextPatcher.c:99-112` | see P9 |
| P8d | Cmd+V for a one-off verbose boot works with `PollAppleHotKeys` (KEXTS.md, "untested") | **confirmed (documented)** | [D] OpenCore Configuration.tex:3877-3902 | none |
| P8e | OpenHfsPlus shows a macOS installer on an HFS+ stick (NOTES, matrix "?") | **partly**: documented as feature-complete, about 3× slower and not security-audited; no first-hand installer report | [D] Configuration.tex:6639-6643; [C] InsanelyMac | Stays a release limitation |
| P8f | A `BOOTx64.efi` stick boot needs nothing special | **confirmed (documented)**, untested here | [D] Configuration.tex:517-523 | Stays a release limitation |
| P9 | What renames `board-id` to `board-ix` on IOPlatformExpertDevice (RB-0003a, STATE) | **open**, four candidates eliminated: WhateverGreen's pikera patch edits the AGDP binary in memory, not the registry; `board-ix` appears nowhere in Lilu, VirtualSMC, RestrictEvents, OpenCorePkg or AMD_Vanilla. Combined with P8c, patch 25 can't apply to AGDP | [S] WhateverGreen@17a78749 `kern_weg.cpp:607-620`; greps of the clones | EFI: one E-AGDP boot with patch 25 disabled, then read `board-id`/`board-ix` |
| P10 | 4005 is the BIOS to pin (NOTES "BIOS 4005, exactly") | **confirmed: 4005 is the newest** (2026-10-27, AGESA ComboAM5 PI 1.3.0.1d). Build 3854 is flagged no-rollback | [D] ASUS support API | EFI: pin "don't update the BIOS" stays |
| P12 | `DisableVariableWrite` blocks panic logs (EFI#6); `debug=0x100` keeps panics on screen | **partly**: `debug=0x100` is marked obsolete in current xnu, and the halt-on-panic likely comes from `debug` being nonzero at all [I]. OpenCore's ApplePanic reads `AAPL,PanicInfo%04x` NVRAM variables, which `DisableVariableWrite=true` would block | [S] xnu `osfmk/kern/debug.h:587`, `debug.c:1596-1612`; [S] OpenCorePkg `ApplePanic.c:242-262` | EFI#6: measure before dropping `debug=`; a controlled panic test needs owner approval |

## Control-plane drift found on the way

- `.agents/state/efi-state.yaml` still lists `drivers: [HfsPlus, OpenRuntime]`. The release config loads **OpenHfsPlus** (Ryzentosh-EFI origin/main `EFI/OC/config.plist:971`, `release/README.md:53`). For the Orchestrator to correct.
- GPU_API_MATRIX: G5, G13 and G14 can update their tags as above.
- The control-plane RB-0004a brief's "unknown whether any other directory is searched" is answered by Ryzentosh-GPU's RB-0004a §1.2.

## Only the hardware can settle these

| Item | Settled by |
|---|---|
| C1 SMU version read, C2 acpi_idle states, C3 prefcore ranking, C6 VM_CR.SVMDIS, C9 microcode/TSA, C5 Linux PkgWatt | bridge 0008 Parts A/B (Omarchy boot, owner) |
| C13 VZ guests on 26.7.1 with an SVM backend | Ryzentosh-CPU A1 test T5 |
| W1 data-stats theory; AWDL with the AP on ch 36–48 | WIRELESS candidate build; an owner router setting |
| W3 iPhone BT | the planned HCI trace (owner test T2) |
| G9 Continuity Camera | the firewall setting on the daily, then a candidate with VT decode |
| G12 iGPU 1440p@240 | USB-C to DP cable on the iGPU output (RB-0005b) |
| P5 six USB 3 SS nodes | one USB 3 stick on each (the owner said per-port plugging won't be redone) |
| P6 E26 APST | Linux bridge: `nvme get-feature -f 0x0c` |
| P9 `board-ix` writer | the E-AGDP boot |
| P12 panic log | a controlled panic (owner approval) |
| Not researched (bench facts): RyzentoshCPU `os_log` missing from `log show`; `TC0P` absent; sleep preventer `.Display_boot` under IONDRV; Recovery/Safe Mode picture with `phxfb-squat`; WIRELESS `kmod_info.reference_list` and `kern.uuid` | the owning Lead on its next bench session |

## Limits

- **Reddit:** first HTTP 429 (shared account, while #15 swept), then 27 slow loads plus an 11-load gap pass with no block. Subs not reached: r/linux, r/linuxhardware, r/AMDHelp, r/VFIO, r/MacOS, r/apple, r/ClaudeAI, r/ClaudeCode. So the AirDrop-on-DFS and Claude Code MCP-recommendation queries rest on GitHub and papers.
- **Blocked:** amd.com (timeouts; the AMD APM/PPR were read through the Linux sources and mirrors, see cpu.md), uefi.org (403; the ACPI layout was cited from Linux), CodeWeavers and AppleInsider (403), freedesktop GitLab (Anubis), the ASUS manual/BIOS pages (the support JSON API worked), one Apple developer forum thread (429), Medium (403).
- Community reports [C] are the authors' own claims. Nothing here was reproduced on our machine.

## Models used

- Lead (this thread): claude-opus-5-5. Inventory, synthesis, spot-checks of the PR #216, ax210, ipsw, OpenHfsPlus and registry claims.
- CPU worker: claude-opus-5-5.
- GPU, WIRELESS, PLATFORM/EFI, Tooling and Reddit workers: claude-sonnet-5-5.
