# Issue transfer, 2026-12-09 (ADR-0007)

All open issues in the component repos were AI-discovered (filed by agents), so they moved to this repo with a Target component label (`component:<X>`) and `agent-discovered`. GitHub redirects the old URLs and rewrote cross-references in issue and PR bodies; bare `#N` in older comments still mean the component repo. Control-plane issues #1, #4, #14 and #18 got a Target component; #2 (a multi-repo work package) was closed as superseded by #69, #30, #40 and #41.

| Old | New | Title |
|---|---|---|
| Ryzentosh-ACPI#3 | #22 | Origin and effect of PblkAddress 0x810 in SSDT-CPUR |
| Ryzentosh-ACPI#4 | #23 | Which macOS component needs the fake EC device (SSDT-EC-USBX)? |
| Ryzentosh-ACPI#5 | #24 | Linux check of the Darwin-only gate (bridge task, Orchestrator schedules) |
| Ryzentosh-EFI#3 | #25 | RB-0003c: SMBIOS model choice |
| Ryzentosh-EFI#5 | #26 | RB-0003d: Apple Secure Boot through OpenCore (SecureBootModel/ApECID) |
| Ryzentosh-EFI#6 | #27 | E1b: Prove panic-log persistence (DisableVariableWrite), then drop debug=0x100 |
| Ryzentosh-EFI#9 | #28 | E-WiFi: replace MtkWirelessWifi 1.1.1 with AirportMtkWlan v2.3.3-awdl-beta1 (Tahoe) |
| Ryzentosh-EFI#12 | #29 | E-WiFi2: MtkWireless 1.1.1 → 1.1.3 (Wi-Fi + BT) |
| Ryzentosh-EFI#15 | #30 | E-WiFi3: AirportMtkWlan v2.3.5-awdl-beta1 (Wi-Fi AWDL + Bluetooth) |
| Ryzentosh-EFI#17 | #31 | Remove the E-WiFi3 test-only Bluetooth workarounds (boot-args, bluetoothd patches, all-device USB hook) |
| Ryzentosh-EFI#23 | #32 | Proposal: AllowSetDefault false in the daily EFI (and later the USB known-good) |
| Ryzentosh-GPU#2 | #33 | RB-0004b: ParavirtualizedGraphics guest stack on bare metal (ADR-0004 option C) |
| Ryzentosh-GPU#3 | #34 | RB-0004c: ASIC assumptions in Apple's AMD X6000 user-space drivers (ADR-0004 option B) |
| Ryzentosh-GPU#4 | #35 | RB-0004d: What exactly disables FairPlay on this machine |
| Ryzentosh-GPU#5 | #36 | RB-0003g: Media encode/decode the T2 does on real Macs (VCN 4 via VideoToolbox) |
| Ryzentosh-GPU#7 | #37 | RB-0005a: Multi-GPU presentation and GPU selection on 25G241 |
| Ryzentosh-GPU#8 | #38 | RB-0005b: B650E-I display outputs vs 1440p@240 |
| Ryzentosh-GPU#9 | #39 | RB-0005c: Cost of dGPU render + iGPU scanout over PCIe |
| Ryzentosh-GPU#15 | #40 | RB-0006: display ground truth from bridge 0005 (modes, links, HDR, VRR) |
| Ryzentosh-GPU#16 | #41 | M1.0: display-driver ADR (IOFramebuffer shape, modes/HDR/VRR, firmware, test ladder) |
| Ryzentosh-GPU#23 | #42 | M1.3a: VBIOS/IP-discovery parser (host-tested, read-only) |
| Ryzentosh-GPU#35 | #43 | Rung 1: remove the -rgpuidentify gate and RyzentoshGPUIdentify once the wrangler exists |
| Ryzentosh-GPU#39 | #44 | Identify: the console base's low bits are flags (bit 0 = physical); strip them before placing it |
| Ryzentosh-GPU#42 | #45 | Apple's EDR packet (IOPresentment SetSDP, AGDC 0x713, 'dsdp'): parity for our framebuffer |
| Ryzentosh-GPU#45 | #46 | VBIOS: hardware check of the DDC, HPD and transmitter mapping (rung 4) |
| Ryzentosh-GPU#46 | #47 | VBIOS: iGPU image address, byte sum and mapping (needs the iGPU on in the BIOS) |
| Ryzentosh-GPU#47 | #48 | VBIOS: behaviour without a VFCT entry |
| Ryzentosh-GPU#48 | #49 | VBIOS: test for findVfctImage's device-id high byte (surviving mutant) |
| Ryzentosh-GPU#49 | #50 | VBIOS: record lists without a 256-record bound; confirm Apple's DC |
| Ryzentosh-GPU#50 | #51 | First framebuffer rung: mode-ID device checks (T-0007) and #37's open questions |
| Ryzentosh-GPU#51 | #52 | HDR10 output (rung 7): DCN info-packet registers, Apple's CTA-861.3 behaviour, 'hdrm' stub test |
| Ryzentosh-PLATFORM#1 | #53 | RB-0003e: T2 presence reporting without cryptographic identity |
| Ryzentosh-PLATFORM#2 | #54 | RB-0003f: Secure Enclave features (FileVault, keychain, Touch ID, Apple Pay) |
| Ryzentosh-PLATFORM#3 | #55 | RB-0003h: Audio and storage paths in place of the T2 controllers |
| Ryzentosh-PLATFORM#4 | #56 | Retire RyzentoshSSE (AppleSSE stand-in): fix passd's SSE wait at its source |
| Ryzentosh-PLATFORM#8 | #57 | USB port map as personalities (replaces USBToolBox + UTBMap) |
| Ryzentosh-WIRELESS#1 | #58 | Boot-arg amtk_awdl_offchan=0 (MtkWirelessWifi AWDL channel policy): justify or replace |
| Ryzentosh-WIRELESS#5 | #59 | W2: IO80211/IOSkywalk 25G241 ABI headers and ABI guard |
| Ryzentosh-WIRELESS#6 | #60 | W3: MT7922 chip bring-up: PCIe, WFDMA, MCU, firmware download, reset coordinator |
| Ryzentosh-WIRELESS#7 | #61 | W4: Infra STA: join/key contract, scan, join, Skywalk data path at baseline |
| Ryzentosh-WIRELESS#8 | #62 | W5: Regulatory: real country code and CLC/SKU limits, apple80211 locale |
| Ryzentosh-WIRELESS#9 | #63 | W6: AWDL engine: host schedule over ROC, AP power-save, DFS-AP case, native peer data path |
| Ryzentosh-WIRELESS#10 | #64 | W7: Bluetooth: btmtk firmware loader for 0489:e0e2 and the bluetoothd patch (named workaround) |
| Ryzentosh-WIRELESS#11 | #65 | W8: RB: Apple Bluetooth vendor commands that Continuity needs |
| Ryzentosh-WIRELESS#12 | #66 | W9: iPhone Bluetooth connection, the `Unknown chipset 0` relaunch and the legacy NVRAM keys |
| Ryzentosh-WIRELESS#13 | #67 | W10: On-device test scripts for the ADR-0001 test plan |
| Ryzentosh-WIRELESS#14 | #68 | W11: Licence audit: upstream lineage, owl per file, MediaTek firmware in a GPL binary |
| Ryzentosh-WIRELESS#16 | #69 | Re-evaluate AirportMtkWlan: v2.3.5-awdl-beta1, PRs #42/#44, E-WiFi3 candidate |
| Ryzentosh-WIRELESS#20 | #70 | First boot: a missing import is impossible to ship |
| Ryzentosh-WIRELESS#24 | #71 | AirDrop slow (~0.3 MB/s) on 1.1.3: AWDL stuck in Low Power, channel sequence with the DFS infra channel rejected |
