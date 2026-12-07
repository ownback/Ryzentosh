# Reddit sweep for #15: access log and posts

Read only. Nothing was posted, voted on or logged in to. Requests were spaced at least 1 s apart, and 3 s apart for PullPush. Work was done on 2026-12-07.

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

**Gap:** the November 2026 hypervisor PoC posts on r/ryzentosh fall after PullPush's cutoff, and no other route reached them. The RyzenHV announcement was found through the Telegram mirror. AMDVirt and amdhv were found through GitHub. r/hackintoshers was not reached.

## Posts relevant to the survey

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
