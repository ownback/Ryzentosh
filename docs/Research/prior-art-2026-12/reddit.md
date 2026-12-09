# Reddit sweep for #15: access log and posts

Read only. Nothing was posted, voted on, joined or messaged. Work was done on 2026-12-07.

- **First pass:** anonymous. Requests were spaced at least 1 s apart, and 3 s apart for PullPush.
- **Second pass:** the owner's account, logged in to the T3 preview browser by the Orchestrator. Pages were spaced 2.5–3 s apart. After Reddit returned 429 we paused 10 minutes, and stopped when the retry also got 429. The inbox and profile were never opened.

## Access routes tried

| Route | Result |
|---|---|
| `old.reddit.com` / `www.reddit.com` `.json` listings (top/new/search) | 403 block page or 302 to a login wall (scout) |
| `api.reddit.com` | 403 |
| `www.reddit.com/r/<sub>/new/.rss` | 429 for r/hackintosh, r/Ryzentosh and r/macOSVMs; 404 for r/osx86 |
| WebFetch on reddit.com | refused by the tool |
| WebSearch `site:reddit.com/r/Ryzentosh …`, `site:reddit.com/r/macOSVMs …` (hypervisor, SVM, Docker, UTM) | no Reddit results in any query |
| Public Redlib mirrors (redlib.shreven.org, safereddit.com; others 404/429) | Anubis proof-of-work bot challenge. We stopped there and did not try to get around it. |
| archive.org Wayback / CDX for `old.reddit.com/r/ryzentosh/top` and `www.reddit.com/r/Ryzentosh/*` | no snapshots of the listing, and a CDX prefix query returned almost nothing (503/504 partials) |
| **PullPush API** (`api.pullpush.io/reddit/search/{submission,comment}`) | **Worked** for r/Ryzentosh (the name is case-sensitive: `Ryzentosh`), r/macOSVMs, r/hackintosh and r/osx86. Its index **ends on 2026-10-12**. Some queries returned 500/503 and were not retried. 468 unique posts and comments were read. |
| Public Telegram mirror of r/hackintosh (`t.me/s/r_hackintosh`, keyword search) | **Worked** (scout). Titles and redd.it ids only, no dates. |
| **Logged-in old.reddit.com in the T3 preview browser** (second pass): `fetch` + DOMParser on `/r/<sub>/new/`, `/r/<sub>/search?q=…&restrict_sr=on&sort=new&t=year`, `/comments/<id>/?limit=500` | **Worked.** The `.json` endpoints return HTML when logged in, so pages were parsed instead. r/Ryzentosh: the new listing back to 2026-10-12. r/hackintosh: 9 searches (hypervisor, SVM, ryzen metal, RDNA, navi 31, 7900 XTX, MT7922, AWDL, macOS 27 AMD). r/macOSVMs: 3 searches (hypervisor, AMD, metal). **r/osx86 search: 404. r/hackintoshers: 0 results.** 283 search hits (205 unique posts since 2026-10-15) were listed, and 45 threads were read with all comments. Reddit started returning **429** partway through, because the account and IP are shared with Research #17. After a 10-minute pause, one retry got 429 again. The last 7 threads (1y84utl, 1xbxl5p, 1xwgqxk, 1y17su2, 1xibucz, 1ydfhsh, 1xadwee) were left as listing only. Their repos were already found through GitHub. |

**Gap closed by the second pass:** the first pass could not reach the October–November 2026 hypervisor PoC posts, because they fall after PullPush's cutoff. The logged-in pass read them (see below). r/hackintoshers is reachable but returned nothing for our queries.

## Posts relevant to the survey (first pass)

| Date | Subreddit | Post | Note |
|---|---|---|---|
| no date (late Oct/Nov 2026) | r/hackintosh | [Hypervisor.framework on AMD Ryzen Hackintosh: Docker Desktop and Windows in Parallels now run](https://redd.it/1xionyr) ([gallery](https://www.reddit.com/gallery/1xioa07)) | RyzenHV announcement |
| 2026-10-04 | r/Ryzentosh | [(UPDATE) RTW89 Wireless for MacOS](https://www.reddit.com/r/Ryzentosh/comments/1wx2pnh/update_rtw89_wireless_for_macos/) | image only; Realtek rtw89 ports listed in the registry as rtw89-macos-family |
| 2026-09-22 | r/macOSVMs | [Running arm64 macOS Ventura on x86 linux host](https://www.reddit.com/r/macOSVMs/comments/1wn1tfz/running_arm64_macos_ventura_on_x86_linux_host_and/) | yaelliethy/orchard: QEMU TCG, "never practically usable", target is ARM+KVM. Not cloned (ChefKiss-derived PAC code) |
| 2026-09-12 | r/Ryzentosh | [Ryzentosh Patch Utility](https://www.reddit.com/r/Ryzentosh/comments/1we68vh/ryzentosh_patch_utility_my_new_github_project/) | MKL/TBB app patcher (workaround, list only) |
| 2026-08-10 | r/macOSVMs | ["Don't Stop Hackintosh": ARM macOS on non-Apple hardware via QEMU](https://www.reddit.com/r/macOSVMs/comments/1vkicp3/project_dont_stop_hackintosh_attempting_to_boot/) | call for contributors, no code |
| 2026-08-08 | r/Ryzentosh | [PC711Probe](https://www.reddit.com/r/Ryzentosh/comments/1vikwwb/i_fixed_the_sk_hynix_pc711_kernel_panic_on_macos/) | SK hynix NVMe (not our drive), PolyForm-NC |
| 2026-08-08 | r/hackintosh | [reims-vgpu on a Surface Pro 7+](https://www.reddit.com/r/hackintosh/comments/1vitkqy/reimsvgpu_on_a_surface_pro_7_video/) | reims-vgpu running on bare metal? Video only, not verified |
| 2026-07-26 | r/macOSVMs | [reims-vgpu is out (formerly paravirt-gpu)](https://www.reddit.com/r/macOSVMs/comments/1v75mt5/reimsvgpu_is_out_formerly_paravirtgpu/) | steelbrain/reims-vgpu, cloned |
| 2026-07-23 | r/macOSVMs | [metal2vulkan is now open-source](https://www.reddit.com/r/macOSVMs/comments/1v4dn3v/metal2vulkan_is_now_opensource/) | steelbrain/metal2vulkan, cloned |
| 2026-07-16 | r/Ryzentosh | [hackmate](https://www.reddit.com/r/Ryzentosh/comments/1uxt56e/hackmate_efi_creator_based_on_your_hardware/) | by anathema's author, list only |
| 2026-04-16 | r/Ryzentosh | [SVM in Ryzentosh](https://www.reddit.com/r/Ryzentosh/comments/1smyqed/svm_in_ryzentosh/) | before the PoCs; the only reply says macOS can't use SVM |
| 2026-03-21 | r/hackintosh | [Arm hackintosh proposal](https://www.reddit.com/r/hackintosh/comments/1rzilwu/arm_hackintosh_proposal/) | speculative, no code |
| 2026 (Telegram mirror) | r/hackintosh | Snapintosh posts: [released](https://redd.it/1xc9si5), [macOS 27 on Snapdragon](https://redd.it/1xd7z0l), [refresh rate](https://redd.it/1xfcw8v), [X1/X2 Elite progress](https://redd.it/1xr0ztk), [Spanish repost](https://redd.it/1xycn6n) | ARM track |
| 2024-02-06 | r/Ryzentosh | [New way to run VMs in Ryzentosh](https://www.reddit.com/r/Ryzentosh/comments/1ak91h5/new_way_to_run_virtual_machines_in_ryzentosh/) | UTM emulation (TCG), not HVF |
| 2022-11-28 | r/Ryzentosh | [hypervisor.framework has been decompiled!](https://www.reddit.com/r/Ryzentosh/comments/z6zxv8/hypervisorframework_has_been_decompiled/) | crosspost from r/AmdOSX, no body |

NootedRed forks linked from r/hackintosh (for example steve12311/NootedRed, 2026-10-04) fall under the ChefKiss licence. They were recorded by name only and not opened.

PullPush also returned r/hackintosh `kext` results from 2026. Of these, only [AppleIGC traffic-stall fix](https://www.reddit.com/r/hackintosh/comments/1wiogac/ive_made_a_patch_on_appleigckext_that_fixes/) (I225/I226, 2026-09-17) matters to us, and it was recorded list-only. r/hackintoshers, r/osx86 (2026) and r/AmdOSX returned no data for hypervisor, SVM, AMD-V or kext.

## Posts relevant to the survey (second pass, logged in, Oct–Dec 2026)

Threads were read with all comments unless marked "listing only". Links use `redd.it/<id>`. Every linked repo was licence-gated; registry status is in `.agents/registry/upstreams.yaml`.

### Hypervisor (CPU-HV)

| Date | Sub | Post | Note |
|---|---|---|---|
| 2026-10-29 | r/Ryzentosh | [Parallels/Windows 11 on a 5800H](https://redd.it/1xiafzq) (RyzenHV author) | "kext + userland shim"; boot-args `rhv_enable_svm=1 rhv_allow_users=1 amfi_get_out_of_my_way=0x1`; "I have to patch each program individually". Comment: Parallels 26.5.0 (57613) runs on **26.7.1 25G241** (5900XT, RX 6800 XT) with RyzenHV 0.3.0 in shim mode; "the Parallels patches only match build 57613". Comments: a 7700X on 26.7.2 runs the Android emulator; the amfi boot-arg breaks Netflix DRM. **F-0002 holds** |
| 2026-10-29 | r/hackintosh | [Hypervisor.framework on AMD Ryzen: Docker Desktop and Windows in Parallels](https://redd.it/1xionyr) | same announcement |
| 2026-10-30 | r/Ryzentosh | [1xjh342](https://redd.it/1xjh342) | Docker Desktop and VirtualBox 7 native; "Parallels needs a small patch" |
| 2026-11-21 | r/Ryzentosh | [gallery 1xioa07](https://redd.it/1xioa07), amdhv author's comment | Virtualization.framework "runs natively": Docker Desktop 4.100, Kiri, Colima, VirtualBox 7.2.22, Android emulator, QEMU hvf |
| 2024-02-06 | r/Ryzentosh | [1ak91h5](https://redd.it/1ak91h5) | UTM in TCG emulation, not HVF (re-read with comments) |
| 2026-11-23 | r/hackintosh | [Android Studio emulator black screen fix](https://redd.it/1y393q3) | listing only |

### GPU

| Date | Sub | Post | Note |
|---|---|---|---|
| 2026-09-16 | r/macOSVMs | [Experimental macOS graphics acceleration for AMD Raphael and Granite Ridge iGPUs](https://redd.it/1wi1wj9) | **icex/macos-raphael-igpu** (BSD-3): Apple's X6000 stack on our iGPU, VFIO guest, 25G241; HDMI and audio on 09-24. "Not kext patching… a full kext designed from the ground up based on the Linux driver" (OP), although the README describes a Lilu plugin over Apple's stack |
| 2026-10-29 / 11-12 | r/Ryzentosh, r/hackintosh | [Rembrandt GPU acceleration](https://redd.it/1xij1le), [alpha release](https://redd.it/1xu4p25) ([x-post](https://redd.it/1xu4ovh)), [update](https://redd.it/1xibucz) | FranciumOS-org/Radeonized (MIT), 680M "native Metal", Claude-assisted, 1160+ commits |
| 2026-11-09 / 11-14 | r/Ryzentosh, r/hackintosh | [Radeon 660m Metal success](https://redd.it/1xrqjfe) ([x-post](https://redd.it/1xrpqbr)), [Yoga Slim 7 ProX 660M on Tahoe 26.7](https://redd.it/1xwgqxk) | caoshiyuan0211-blip RembrandtGfx line, rthh21/660m-Metal (GPL-2.0); Metal score 14,035 → 19,300 |
| 2026-12-07 | r/Ryzentosh | [Acer Nitro V 15, 7535HS + 660M, Metal 3 on 26.7.3](https://redd.it/1yeyuff) | nftcworks repo (no licence, list only); AMD single-MSI USB interrupt fix (XhciNudge) |
| 2026-11-05 / 11-08 | r/hackintosh | [7900 XT on 26.7.1, custom driver](https://redd.it/1xo7wna); [7900 XTX on 26.7.1](https://redd.it/1xqojwb) | leolivm/vermilion (study-only), on NullMoth Metal-on-Vulkan. XTX user: benchmarks freeze and reboot |
| 2026-11-28 / 11-30 / 12-02 | r/Ryzentosh, r/hackintosh | [FIX RX 7900 XT Tahoe](https://redd.it/1y9m21j) ([1y7lf5s](https://redd.it/1y7lf5s), [1ybccz5](https://redd.it/1ybccz5)) | user help requests: no full Metal, black screen with cursor |
| 2026-10-28 / 11-08 | r/hackintosh | [RedNavi first display](https://redd.it/1xi1zpo); [milestone 6, WindowServer on Metal](https://redd.it/1xqun2g) | already registered (BSD-3); OP won't merge into other projects |
| 2026-10-22 | r/hackintosh | [Navi 33 bring-up based on Cobalt64/NullArc](https://redd.it/1xcw85r) | GGGBBZZS/NullNaviHack, now 404 |
| 2026-11-11 / 11-13 | r/hackintosh | [Metal on Radeon 760m](https://redd.it/1xt880p); [RDNA 3 iGPUs now have support](https://redd.it/1xvnmex) | nullarc-760m (NullArc fork, study-only, list only) |
| 2026-10-26 | r/hackintosh | [RDNA3.5 laptop runs Metal](https://redd.it/1xgcfeh) | 880M, Claude-modified 780M driver, no repo |
| 2026-10-20 / 10-27 | r/hackintosh | [Metal on 780m](https://redd.it/1xadwee), [booted on 780m iGPU](https://redd.it/1xgkyky) | NullArc line (study-only) |
| 2026-11-13 | r/Ryzentosh | [Big Sur on Radeon 610M via a driver translator](https://redd.it/1xvmqjg) | Linux-driver translation layer, no repo |
| 2026-11-30 / 12-06 | r/Ryzentosh, r/hackintosh | [9070 XT driver](https://redd.it/1y9g8e9) ([1y9gpce](https://redd.it/1y9gpce)); [9600X + 9070 XT on Tahoe 26.6](https://redd.it/1ydwxdj) | ekremx25 (MIT, cloned); AMDRadeonRDNA4 (known) |
| 2026-11-08 / 12-04 | r/Ryzentosh, r/hackintosh | [AV1/VP9 decoding on RX 6000](https://redd.it/1xqsdjx); [Tahoe faster than Sequoia on RX 6600](https://redd.it/1ycjp0s) | wh0ami7/vcn-video-decoders (MIT, cloned) |
| 2026-12-07 | r/Ryzentosh | [1yeywui](https://redd.it/1yeywui) | NootedRed (not studied); Tahoe VTMTSComputeFunction GPU resets; "Tahoe dropped AppleHDA" |
| 2026-11-15 / 12-01 | r/Ryzentosh, r/macOSVMs | [Sonoma on WSL2 + reims-vgpu, 740M](https://redd.it/1xwwv2w); [Weims](https://redd.it/1ya4pjn) | reims-vgpu downstreams (listing only for Weims) |

### Wireless

| Date | Sub | Post | Note |
|---|---|---|---|
| 2026-12-02 | r/hackintosh | [AirportMtkWlan v2.4.0: Wi-Fi 6, BT Continuity, AirDrop for MT7921/RZ608/MT7922/RZ616](https://redd.it/1yb0iph) | our WIRELESS base; no OCLP root patches |
| 2026-10-28 | r/hackintosh | [AirportMtkWlan v1.5.1](https://redd.it/1xhmjgs) | listing only |
| 2026-11-08 | r/Ryzentosh | [RZ616 Wi-Fi/BT fully working on Tahoe 26.7.2](https://redd.it/1xqtaa2) | R7 7700, MS-7D76; no repo |
| 2026-10-25 / 10-23 | r/hackintosh | [RZ616 Wi-Fi/BT working](https://redd.it/1xexbn9); [YYavicWiFi](https://redd.it/1xdlw3d) | RZ616 attached to the MT7922 driver by ID; BT via laobamac/SimpleMtkBtFw (GPL-3.0, cloned) |
| 2026-11-22 / 11-25 | r/hackintosh | [AWDL Continuity Camera for AX200](https://redd.it/1y2mbju); [AX200 driver v0.6.0-beta.9](https://redd.it/1y4zepy) | wh0ami7/ForbiddenItlwm fork (noted on the ForbiddenItlwm entry) |
| 2026-10-21 / 11-15 | r/hackintosh, r/Ryzentosh | [WCN7850 OpenBSD port](https://redd.it/1xbxl5p); [WCN7850 native AirDrop](https://redd.it/1xx06m1) | Marc051297/WCN7850-macOS (cloned) |
| 2026-11-14 | r/Ryzentosh | [RTL8814AU native driver, AWDL in software](https://redd.it/1xvp03z) | DrogaBox/RTL8814Native (known) |
| 2026-10-12 / 11-25 | r/Ryzentosh, r/hackintosh | [RTW89 for macOS](https://redd.it/1x4cpw0); [RTLAirLink 0.4.0](https://redd.it/1y5c99o) | Airport_RTW89, RTLAirLink (both GPL-2.0, cloned; not our chip) |
| 2026-11-17 | r/Ryzentosh | [QCA6174/QCA9377 kext](https://redd.it/1xyilfg) | jonasw8/Ath10kMac (GPL-3.0, cloned; not our chip) |

### Platform, safety, macOS 27 and other

| Date | Sub | Post | Note |
|---|---|---|---|
| 2026-10-12 | r/Ryzentosh | [Restarting hackintosh BRICKS AM5 motherboard](https://redd.it/1x45wgk) | R7 7700 + TUF B650M; froze on restart, no POST, RMA. Cause unproven. **Safety note for EFI/PLATFORM** |
| 2026-11-28 | r/Ryzentosh | [macOS 27 on 5950X + RX 6700 XT via Stela](https://redd.it/1y7ftzz) | Stela (no licence, list only), Stela-Navi22 (GPL-2.0, cloned) |
| 2026-11-29 | r/hackintosh | [macOS 27 on AMD via Stambha](https://redd.it/1y84utl) | parked |
| 2026-11-12 / 11-17 | r/Ryzentosh | [RX 9070 XT Metal on macOS 27](https://redd.it/1xuqd00); [27 on R7 7700 + 5060](https://redd.it/1xycn7t) | parked; RZ616 not working on 27 |
| 2026-12-01 / 12-02 | r/hackintosh | [anathema: native macOS 27 kernel and boot](https://redd.it/1y9p7r0); [arm64 macOS 27 on x86](https://redd.it/1yaqi0r) | already registered |
| 2026-11-05 | r/Ryzentosh | [rebar: arm64 to x86_64](https://redd.it/1xobs63) | OverlordDev/rebar (MIT, cloned) |
| 2026-11-15 | r/Ryzentosh | [iPhone Mirroring via Mirra](https://redd.it/1xwoion) | jailbroken-bridge workaround, list only |
| 2026-11-12 / 11-11 | r/Ryzentosh | ["AMD macOS 27+ kernel patches"](https://redd.it/1xu6mnh); [Liberator on 9800X3D](https://redd.it/1xtn2hn) | removed by moderators |

## Delta pass 2026-12-09 (#74)

Access log: 43 requests, spaced 10.5 s apart, no 429, 19:56–20:05 UTC on 2026-12-09. Logged-in preview tab, read only. Listings covered r/Ryzentosh and r/hackintosh since 12-07. 16 searches added no new posts. 25 threads were read with comments, including the 7 listed on 12-07 (see below).

| Date | Sub | Post | Note |
|---|---|---|---|
| 2026-12-09 | r/hackintosh | [1ygpxp2 Anathema kernel success on Intel](https://redd.it/1ygpxp2) | 0xfel1x fork of summythq/anathema, Coffee Lake UHD630 Metal PoC; Intel only |
| 2026-12-09 | r/Ryzentosh | [1ygpwv6 Sequoia 15.3 on EPYC 7551P + Vega 56](https://redd.it/1ygpwv6) | EFI-only doc, Zen 2; no code (EpycSequoia, list only); post says 7551P (Naples, Zen 1); README says EPYC Rome (Zen 2) |
| 2026-12-09 | r/hackintosh | [1ygrc4k Liberator beta 11](https://redd.it/1ygrc4k), [1ygrcfy NVIDIA driver 3.4.1](https://redd.it/1ygrcfy), [1ygenng RTLAirLink 1.1.0](https://redd.it/1ygenng) | known repos. liberator beta 11 and NVIDIA 3.4.1: installer and firmware-download fixes only; no driver change. RTLAirLink 1.1.0: Realtek, not our hardware |
| 2026-12-09 | r/hackintosh | [1ygfzms HackBench 0.9.8](https://redd.it/1ygfzms), [1yglkrg OpenCore EFI Auditor 1.2](https://redd.it/1yglkrg) | links dead (404 or malformed); skipped |
| 2026-12-08 | r/Ryzentosh | [1yfxb68 Radeon 610M on Ryzen 5 7520U](https://redd.it/1yfxb68) | RLuf/hackintosh-radeon-610m-sequoia, Metal 3D on Mendocino (GC 10.3.7); cloned |
| 2026-12-05 | r/hackintosh | [reddit.com/comments/1ydfhsh](https://reddit.com/comments/1ydfhsh): Metal 3 and HW codec in a Tahoe QEMU VM | Intel Xe-LP SR-IOV VF in a VM; lg-macos, vibe-nullmoth-xe3-qemu (list only; repo README: Xe3) |
| 2026-11-29 | r/hackintosh | [1y84utl macOS 27 on AMD via Stambha](https://redd.it/1y84utl) | Ryzen 5 7535HS; stambha (cloned, parked ARM track) |
| 2026-10-21 | r/hackintosh | [1xbxl5p WCN7850 via OpenBSD qwz](https://redd.it/1xbxl5p) | f0xeri/qwz-macos (list only, WIRELESS) |
| 2026-11-14 | r/hackintosh | [1xwgqxk 660M Metal](https://redd.it/1xwgqxk) | rthh21/660m-Metal, already registered |
| 2026-11-20 | r/hackintosh | [1y17su2 680M Tahoe](https://redd.it/1y17su2) | Radeonized, already registered |
| 2026-10-20 / 10-29 | r/hackintosh | [1xadwee](https://redd.it/1xadwee), [1xibucz](https://redd.it/1xibucz) | Rembrandt and 780M threads; luuumi-dev/nullarc, already registered |

The 7 threads that were listing-only on 12-07 (1y84utl, 1xbxl5p, 1xwgqxk, 1y17su2, 1xibucz, 1ydfhsh, 1xadwee) are now read.
