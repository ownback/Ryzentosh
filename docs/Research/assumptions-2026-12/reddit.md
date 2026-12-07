# Reddit evidence (issue #17)

All items are [C] community reports, read 2026-12-07 through old.reddit.com (read-only, one fetch per call, 10 s spacing).
Authors are not named; claims are quoted or paraphrased from the post or comments.

## Block log
- Run 1: first batch of four searches returned HTTP 429 on every request. Stopped as instructed.
- Run 2 (after #15 finished, one fetch per evaluate, 10 s spacing, 27 loads): no 429s, no CAPTCHA, no login wall.
- Not covered for lack of useful hits or budget: r/linux, r/linuxhardware, r/AMDHelp, r/VFIO, r/LocalLLaMA, r/ClaudeAI, r/ClaudeCode, r/MacOS, r/apple (no queries run); r/archlinux gave only 2022 posts with nothing on cpuidle/IOPORT.

## Findings by assumption

### CPU-C13 (Hypervisor/Virtualization on AMD)
- No Reddit post newer than 2026-10-30 about HV on AMD in r/Ryzentosh or r/hackintosh (searched Hypervisor/Virtualization/UTM/Docker/Parallels/VirtualBox/amdhv, year, new). Nothing mentions Virtualization.framework (VZ) working or failing.
- "Hypervisor.framework on Ryzen: Windows 11 now runs in Parallels (AMD-V/SVM kext, experimental)", 2026-10-29, 77 comments. https://old.reddit.com/r/Ryzentosh/comments/1xiafzq/hypervisorframework_on_ryzen_windows_11_now_runs/
  - Author: kext "RyzenHV" implements the Hypervisor.framework API on AMD-V (SVM/NPT) plus a userland shim; needs boot-args `rhv_enable_svm=1 rhv_allow_users=1 amfi_get_out_of_my_way=0x1`. Tested on Zen 3 (5800H, Sequoia 15.8.1).
  - A Zen 2 user on Sonoma confirms "SVM enabled on 16 CPUs", `selftest: 16 of 16 CPUs ok`. Author: "Zen 2 and Sonoma are untested on my side".
  - A user reports Colima and Minikube "working great ... hardware accelerated" (0.7.2 release) but "didn't work well with OrbStack". That is QEMU/HVF-style HV, not VZ.
  - Relevance: confirms HV via shim works on Zen 2/3, no Zen 4 report and no Tahoe report in the thread. VZ untested by anyone. Bears on CPU-C13 verdict: still open for VZ.
- Same author, Docker/VirtualBox thread, 2026-10-30, 25 comments: https://old.reddit.com/r/Ryzentosh/comments/1xjh342/docker_and_virtualbox_now_run_natively_on_amd/ (not read in detail).
- 2026-12-07 r/Ryzentosh post (5800HS laptop, Tahoe 26.7.3) lists "Hypervisor.framework (needs Intel VT-x)" as not working, i.e. the author had not heard of or used the shim. https://old.reddit.com/r/Ryzentosh/comments/1yeywui/asus_vivobook_16x_m1603qa_ryzen_7_5800hs_macos/

### GPU-iGPU (Raphael / Cezanne iGPU)
- "ASUS Vivobook 16X, Ryzen 7 5800HS, macOS Tahoe 26.7.3: boots with Metal, but the GPU keeps resetting", 2026-12-07, 0 comments (no comment thread to read). Same URL as above.
  - Cezanne iGPU with NootedRed 0.8.10, Metal works, but "20 reset reports, 12 of them pointing to VTMTSComputeFunction (VideoToolbox)", WindowServer hangs, 2 watchdog panics. Reduce Motion/Transparency did not stop it. Also: AirDrop not working, Tahoe dropped AppleHDA (SimpleHDA+AppleALC used).
  - NootedRed is ChefKiss-licensed (skip per licensing rules); this is evidence only. Nothing on Raphael or 780M.
- Acer Nitro V 15 (7535HS + Radeon 660M) Tahoe 26.7.3 Metal 3 success, 2026-12-07: https://old.reddit.com/r/Ryzentosh/comments/1yeyuff/success_macos_tahoe_2673_on_acer_nitro_v_15_ryzen/ (title only).

### GPU-G2/G12 (Navi 31 on macOS)
- "macOS Tahoe 26.7.1 with Metal acceleration on an AMD Radeon RX 7900 XT (Navi 31 / RDNA3) - custom driver" (Vermilion), 2026-11-05. https://old.reddit.com/r/hackintosh/comments/1xo7wna/macos_tahoe_2671_with_metal_acceleration_on_an/
  - Claim: "Apple never shipped an RDNA3 driver, so I wrote one": two kexts plus a Metal-on-Vulkan (Mesa RADV, AIR to SPIR-V) plugin on NullMoth's driver; MacPro7,1, SecureBootModel Disabled, amfi=0x80, SIP 0x0A03.
  - Working: Metal 3 from login, 144+165 Hz dual monitors, refresh switching, hot-plug, audio, Wi-Fi/BT. Not working: sleep/wake, GPU HDMI/DP audio, 3rd/4th display, "FairPlay/DRM playback (side effect of amfi=0x80)".
  - Fixes: 144 Hz underflow solved by porting watermarks/DET/UCLK from Linux amdgpu; HDMI cold-boot dark fixed by loading DMCUB firmware into PHY SRAM. Open questions: Navi 31 sleep/wake, HDA audio on Tahoe.
  - Relevance: confirms a community Navi 31 bring-up exists and that DRM is lost with amfi=0x80 (bears on GPU-G10). Display is DCN 3.2 programmed from the kext (no 240 Hz data).
- Follow-up with 13700K + 7900 XTX, 2026-11-08, 12 comments: https://old.reddit.com/r/hackintosh/comments/1xqojwb/macos_tahoe_2671_on_i713700k_32gb_ram_rx_7900_xtx/ . "Still tons to fix", owner says sleep is broken; benchmarking "freezes the system and reboots it for now". Same driver.
- Other titles not read: "Finally rdna3 metal" (2026-10-21, 45 comments, https://old.reddit.com/r/hackintosh/comments/1xbjxmg/finally_rdna3_metal/), "RedNavi: first native macOS display output on an RDNA3 GPU" (2026-10-28, 32 comments, https://old.reddit.com/r/hackintosh/comments/1xi1zpo/rednavi_first_native_macos_display_output_on_an/).
- Windows idle power of 7900 XTX (GPU-G12 reference): "'Fixed' idle power on 7900xtx by enabling freesync premium pro? Board power less than 50W", 2023-05-14, 153 comments. https://old.reddit.com/r/Amd/comments/13hf6cm/fixed_idle_power_on_7900xtx_by_enabling_freesync/
  - Typical comments: high-refresh (144 Hz) or two monitors at different refresh keep VRAM clock up, 35-100 W idle; with the fix 5-20 W. "As soon as I enable the second monitor or HDR on the main, it wont clock down." Also VideoCardz thread: 104 W to 20 W at 4K144 once VRR is on (https://old.reddit.com/r/Amd/comments/15ek8rk/). Driver 23.12.1 reportedly fixed it on Windows (https://old.reddit.com/r/Amd/comments/18cckm7/). No 240 Hz-specific numbers found.

### CPU-C2/P2 (idle package power, C-states)
- "Ryzen 7000 idle power figures?", 2022-12-14, 48 comments. https://old.reddit.com/r/Amd/comments/zlsur6/ryzen_7000_idle_power_figures/
  - Windows/HWiNFO: 7600X 27 W package/PPT (20 W core+SoC+misc); 7700X ~20 W PPT on an ASRock B650E ITX; 7600 15.5-20 W; one 7600X: "CPU Power = 3.2-5.1 W, SOC ~11.4 W at idle... C6 is being used".
  - Another: cores ~0.2 W, SoC is ~60 % of idle package power (16 W total after SoC undervolt).
  - Wall power 37-80 W depending on board/dGPU.
- "Ryzen 7800x3D idle power optimization", 2023-04-22, 40 comments. https://old.reddit.com/r/Amd/comments/12vk40v/ryzen_7800x3d_idle_power_optimization/
  - 7800X3D idle in Windows ~44 W PPT with EXPO-raised SoC (1.35 V), 24-28 W after tuning, ~22 W reported by others, 28 W at default after BIOS clear. Cinebench R23: 88 W PPT stock (EXPO) vs 69 W tuned, ~17.8k points.
- No Reddit source for 7900X3D/7950X3D specifically, none on Linux package watts, and none confirming that deep C-states go through ACPI I/O ports. The r/archlinux search returned only an unrelated 2022 post. Verdict impact: nothing refutes CPU-C2/P2. Windows idle package of ~15-30 W is plausible for Raphael (SoC dominated); a macOS idle figure under 15 W is unlikely to be reachable.

### CPU-C5 (stock all-core package power)
- No 7900X3D numbers found. Searches in r/Amd and r/overclocking returned only 7800X3D, 7900 and 5800X3D posts. Closest: 7800X3D 88 W PPT in Cinebench at EXPO defaults (above). Use AMD's documented 120 W TDP / 162 W PPT for the 7900X3D (not from Reddit).

### CPU-C6 (SVM default)
- No B650E-I or ASUS AM5 post about SVM default found. r/ASUS search "SVM mode AM5" returned only a B550 laptop-class report (SVM enabling caused a Windows boot loop with Secure Boot/HVCI) and a TUF A15 missing SVM option. Not relevant. Still open.
- Related: the RyzenHV tool output above shows `BIOS disable : no, VM_CR.LOCK : 1` on Zen 2, i.e. SVM-enabled boards can have the lock set by firmware.

### CPU-SMU
- No searches run beyond the above (budget). Still open from Reddit.

### WIRELESS-W1/W3 (MT7922, AirDrop, iPhone Bluetooth)
- "Native macOS Tahoe & Sequoia Wi-Fi 6, Bluetooth Continuity & AirDrop for MediaTek MT7921/RZ608 & MT7922/RZ616", 2026-12-02, 10 comments. https://old.reddit.com/r/hackintosh/comments/1yb0iph/native_macos_tahoe_sequoia_wifi_6_bluetooth/
  - Claim (AirportMtkWlan v2.4.0): bidirectional AirDrop via awdl0 on MT7922 (14c3:7922/0616), "500 MB Mac to iPhone AirDrop transfers in under 1 minute both ways", sleep/wake works. PCIe M.2 cards only: "USB MT7921AU and MT7902 are not supported".
  - Requirements: DisableIoMapper=true, BT via AirportMtkBtFw+BtPatcher with `bt_pcie_srs=1 bt-transport-override=0`, disable BlueToolFixup; bluetoothd patched (DisableEnhancedConnections, DisableExtScans) to avoid "STATUS 712 crash loops".
  - Caveat: "awdl0 tracks your associated Wi-Fi channel (or ch 6 standalone), so both devices should be on the same Wi-Fi channel/network". Relevant to the DFS/5 GHz concern: AWDL follows the associated channel.
  - Caveat for us: BT patcher is written for PCIe-attached BT (`bt_pcie_srs`); our BT is USB 0489:e0e2 (not proven to work).
- v1.5.1 thread, 2026-10-28, 50 comments. https://old.reddit.com/r/hackintosh/comments/1xhmjgs/airportmtkwlan_v151_native_wifi_for_mediatek/
  - Early versions: 1-2 Mbps upload on some systems; releases after 1.5.3 failed to load for several users; one commenter alleges GPL-3.0 code reuse from YYavicWiFi without attribution (project has had licence/provenance disputes; check before any reuse).
  - A user on v2.2.1: "Bluetooth is still not efficient. Connect headphones, but cannot connect an iPhone or use AirDrop" (before v2.4.0).
- Closest hardware match: "[SUCCESS] macOS Tahoe 26.7.1 on Ryzen 7 7800X3D + RX 6900 XT / ASUS ROG Strix B650E-E - 2K 240Hz & MediaTek MT7922 Working!", 2026-11-21, 9 comments. https://old.reddit.com/r/hackintosh/comments/1y1uqm6/success_macos_tahoe_2671_on_amd_ryzen_7_7800x3d/
  - AM5 + MT7922 + ALC4080 (as USB audio) + I225-V-class 2.5GbE via AppleIGC.kext, MacPro7,1, OpenCore 1.0.9, 1440p 240 Hz via custom 8-bit EDID, CPU monitoring via AMDRyzenCPUPowerManagement + SMCProcessorAMD, GPU Navi 21 spoofed to 0x73BF (agdpmod=pikera).
  - Comments: AirDrop did not work with AirportMtkWlan; one user (same board) got AirDrop working with "Dino's MtkWireless 1.1.1" (Wi-Fi and BT kexts from the same release plus BlueToolFixup, full cold boot; "AirDrop crawls or stalls on 2.4GHz, use 5GHz or leave Wi-Fi unconnected; takes a couple of minutes after login"). https://github.com/Dino-VN/MtkWireless
  - Relevance: confirms W1 (AirDrop on MT7922 on an AM5 ROG board is feasible with community kexts) and W3 (iPhone BT works with MtkWireless on the same board family). Speed was "not full" with that kext.
- Related, not MT7922: "Qualcomm WCN7850 native AirDrop" (2026-11-15), "AirDrop native on Tahoe - Intel AX210" (2026-11-15), "AWDL Continuity Camera, source release for Intel AX200" (2026-11-22), "Realtek AirDrop & Handoff" (2026-11-20), "RTLAirLink v0.5.0" (2026-12-03). Many AWDL projects now exist; Apple's own MT7932 in MacBook Neo is cited as a reason MTK AWDL should be easier ("MTK drivers are already present in Tahoe - AppleSunrise").
- Not found: any "AirDrop slow DFS channel" thread (r/MacOS, r/apple not searched).

### GPU-G9/G10 (Continuity Camera, DRM)
- ThinkPad X13 (AMD, Intel AX210) Tahoe 26.7.3, 2026-12-02: "Continuity Camera works over USB, but I can't get it to work wirelessly", iPhone Mirroring not working, Auto Unlock not working; AirDrop, Handoff and Universal Clipboard working. https://old.reddit.com/r/hackintosh/comments/1yapq21/thinkpad_x13_gen_1_amd_tahoe_2673_need_help_with/ (no useful replies).
- DRM: Vermilion post (above) says FairPlay/DRM playback is lost with amfi=0x80. No Apple TV/Netflix threads for AMD Tahoe found.

### PLATFORM
- Same B650E-E post: ALC4080 works as USB audio, AppleIGC.kext works for the 2.5GbE controller, AMDRyzenCPUPowerManagement + SMCProcessorAMD give CPU power/temperature.
- 5800HS post: "Tahoe dropped AppleHDA"; SimpleHDA + AppleALC used (Vermilion post agrees: "SimpleHDA needs keepsyms=1"). Supports the assumption that AppleHDA is gone on Tahoe.

### EFI (PAT)
- "Fix PAT" / "AMD_Vanilla PAT" searches in r/hackintosh produced no relevant thread (only unrelated boot-freeze and laptop posts). Still open from Reddit.

### Tooling (RE MCPs)
- "RE MCP that can beat REA and do more" (XT-Forge), 2026-11-19, r/mcp, 4 comments. https://old.reddit.com/r/mcp/comments/1y0gxhz/re_mcp_that_can_beat_rea_and_do_more/
  - Claim: the agent "burn(s) 70-80% of its context window on tool schemas"; REA exposes 229 tools; the author loads schemas on demand. A/B 28.8 s vs 72.3 s on one run; a commenter notes n=1 is weak.
- Other r/mcp posts (titles only): "Built the most comprehensive Ghidra MCP Server - 110 tools" (2026-02-04, https://old.reddit.com/r/mcp/comments/1qvgt6g/), "Corvus, a self-contained RE MCP server (IDA/Ghidra optional)" (2026-10-19, https://old.reddit.com/r/mcp/comments/1x9ob41/), "Rizin-mcp (RzGhidra, capa)" (2026-10-16, https://old.reddit.com/r/mcp/comments/1x73hms/), "MCP server for mobile app RE using Frida" (2026-09-16). No security complaints seen in titles; comments not read.

## New upstreams (named in Reddit posts, not cloned, licences not checked)
| url | licence SPDX | ai_use | reuse | cloned | commit |
|---|---|---|---|---|---|
| https://github.com/Arxusion/AirportMtkWlan | unknown | unclear | none until licence checked (GPL reuse allegation in thread) | no | - |
| https://github.com/Dino-VN/MtkWireless | unknown | unclear | none until checked | no | - |
| https://github.com/leolivm/vermilion | unknown | unclear | none until checked | no | - |
| https://github.com/leolivm/ROG-STRIX-B760-I (EFI link truncated in post) | unknown | unclear | none | no | - |
| https://github.com/XtrComSu/xt-forge | unknown | unclear | none | no | - |
| https://github.com/yusufcanyavic/YYavicWiFi | GPL-3.0 (per commenter) | unclear | none | no | - |

## Blocked sources
- Run 1: HTTP 429 from old.reddit.com search. Run 2: no blocks.

## Gap pass (2026-12-07)

Run with one tab, one fetch per evaluate, 10 s spacing, 11 loads, no 429/CAPTCHA/login wall. All [C].

### WIRELESS-W1 (AirDrop and DFS / channel)
- No post found where a real Mac or iPhone is slow on AirDrop because the AP sits on a DFS channel. Searches for "AirDrop slow DFS", "5GHz channel" in r/MacOS and sitewide returned only generic slow-AirDrop threads (r/ios "Why is Airdrop so bad now?", 2026-11-16, https://old.reddit.com/r/ios/comments/1xxcx9u/why_is_airdrop_so_bad_now/; 36 comments, none mention DFS; the only router hint is a reply asking whether the router setup changed). r/MacOS "MacBook Pro WiFi issues when AWDL is on" (2023-10-21, https://old.reddit.com/r/MacOS/comments/17d3ivr/) not read. DFS-slow-AirDrop remains unsupported by Reddit evidence either way.
- Best evidence is hackintosh-side: ForbiddenItlwm first beta (Intel AX211), 2026-11-10, 55 comments. https://old.reddit.com/r/hackintosh/comments/1xsybtl/forbiddenitlwm_native_airdrop_continuity_on_intel/
  - Author: AirDrop ~20-25 MB/s each way, but "It needs channel 149. The Wi-Fi card's firmware opens it only after a nearby network tells it your country ... Otherwise AirDrop falls back to channel 6, which is slow and unstable." Connect takes 3-10 s, large transfers can stall.
  - Commenters: one in a country where channel 6 is the only one that works; another on an AX201 reports the AWDL listener on channel 149 at 80 MHz and AirDrop, Handoff, Universal Clipboard working.
  - Relevance: AWDL social/listener channels are 6 (2.4 GHz) and 149 (5 GHz UNII-3, non-DFS); regulatory-domain gating of 149 in firmware can force the slow 2.4 GHz fallback. For MT7922 this is consistent with the earlier AirportMtkWlan caveat (awdl0 follows the associated channel). [I] for the MT7922 case.
- No thread found for "updateInterfaceDataStats" or an AWDL low-power cause of slow AirDrop.
- Other AWDL projects seen, not read: Qualcomm WCN7850 (2026-11-15), Intel AX210 native AirDrop (2026-11-15, 13 comments), Intel AX200 Continuity Camera source (2026-11-22).

### CPU-C2 (cpuidle, ACPI IOPORT 0x414/0x415)
- Nothing found. Sitewide and r/linux searches for "acpi_idle", "cpuidle Ryzen", "IOPORT" returned no relevant post (r/VFIO not searched separately; sitewide query returned no results). The prediction (C2 = IOPORT 0x414, C3 = 0x415) stays unconfirmed by Reddit; use Linux ACPI _CST dumps or the 7900X3D DSDT instead.

### CPU-SMU
- "ZenSMU brings Ryzen Master-style CPU tuning to Linux with Zen 1 to Zen 5 support", 2026-11-30, 14 comments. https://old.reddit.com/r/linux/comments/1y98scm/zensmu_brings_ryzen_masterstyle_cpu_tuning_to/ (source article: https://videocardz.com/newz/zensmu-brings-ryzen-master-style-cpu-tuning-to-linux-with-zen-1-to-zen-5-support)
  - Claim: "ZenSMU communicates directly with AMD's System Management Unit (SMU) through the existing ryzen_smu kernel driver ... tested on five generations of AMD Zen". Covers PBO, power/thermal limits, per-core Curve Optimizer offsets and iGPU voltage offset.
  - A commenter notes official ryzen_smu support is "on its way from AMD", and the out-of-tree module needs Secure Boot disabled or self-signing.
- "AMD Working On Ryzen Overclocking Driver For Linux", 2026-10-21, 19 comments. https://old.reddit.com/r/linux/comments/1xbw92m/amd_working_on_ryzen_overclocking_driver_for_linux/ (not read). Relevance: ryzen_smu mailbox use on Zen 4 is established in the wild, and an upstream kernel SMU driver is coming, which also gives a clean Linux reference for the mailbox protocol.

### Tooling (RE MCPs, Claude refusals)
- "Claude refuses anything to do with Reverse Engineer Anything", r/ClaudeCode, 2026-10-23, 338 comments readable. https://old.reddit.com/r/ClaudeCode/comments/1xdfxg6/claude_refuses_anything_to_do_with_reverse/
  - OP: gave the REA skill a crash-dump task; Opus and Sonnet both refused, a cheaper model did the diagnosis. Replies: one user "using Opus with GhidraMCP ... all I say is that I want to understand the code ... never gotten a refusal"; another says "REA isn't even that much better than just using Ghidra via cli"; a third says refusals are a risk when users frame the task as "reverse engineering"/cracking. Others report Codex refusing N64 ROM modding "due to cybersecurity".
  - Relevance: the framing ("understand/analyse this driver") matters; the REA skill name or "crack/bypass" phrasing may trigger refusals. For Ryzentosh (Apple kexts under licence-compatible analysis on our own machine) wording should be kept to compatibility/diagnosis.
- Other r/ClaudeCode threads (titles only): "Rebuild any game with this IDA/Ghidra Servers" (2026-10-21, https://old.reddit.com/r/ClaudeCode/comments/1xbv79i/), "Clone ANY app with Reverse Engineer Anything (REA + Claude Code)" (2026-11-27, https://old.reddit.com/r/ClaudeCode/comments/1y6wy45/), "Claude Code vs. GLM 5.3 for Reverse Engineering on a local desktop application" (2026-10-13, https://old.reddit.com/r/ClaudeCode/comments/1x4y9gy/), "Reverse Engineering" (2026-11-01, 21 comments, https://old.reddit.com/r/ClaudeCode/comments/1xl1kh1/). Not read; no "ipsw" thread found (not searched by name). No security complaints about RE MCP servers seen in the threads read.

### Blocked sources
- None in this pass.
