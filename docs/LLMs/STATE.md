# STATE (control plane)

Updated: 2026-11-27 by the Root Orchestrator (claude-opus-5-5 / high).

## Phase
**M0 → M1: Root Orchestrator in charge** (thread `mcp:launch:a7693a13…`, since 2026-11-27). Setup is complete and the Set-Up Agent Helper is settled. Current goal: RB-0004a and RB-0003a/b research, first EFI PR (E1, EFI#4), the owner's first USB-first boot.

## Done
- USB known-good seeded at `/Volumes/BIOS` (`EFI/KNOWN-GOOD.*`). **It hasn't been boot-tested yet.** ADR-0006 B-manual: the owner switches the BIOS to USB-first, and that first boot is the test.
- Legacy Vermilion evidence archived to `backups-local/legacy-vermilion/` (MANIFEST + SHA256SUMS). vermilion-xtx archived, ryzentosh-sse deleted (owner).
- `/ryzentosh` skill and references; models policy; registry; state; 11 subagents; hooks: path guard, secret guard, session banner, STATE write-back, reindex. Hook tests: 17/17 pass.
- Tools: `inventory.py`, `efi-lock`, `efi-stage` (dry run by default), `boot-report` (+ LaunchAgent `org.ryzentosh.boot-report`, verified), `ping`, `link-shared.sh`, `new-project.py`, `bootstrap.sh`, `bridge-sync`. Root helper `/usr/local/libexec/ryzentosh-priv` (passwordless sudo for that script only, owner-approved).
- Tooling (ADR-0002): codebase-memory-mcp, REA + Ghidra 12.2 / JDK 25, pr-review-toolkit, security-guidance, swift-lsp, MacPorts.
- Upstreams: 18 license-verified shallow clones in `repositories/` (`.agents/registry/upstreams.yaml`). **NootRX/NootedRed forbid AI use**, so they're never read.
- ADRs: 0001, 0002, 0006 (B-manual) and 0003 (T2 policy; the model is still proposed) accepted. 0004 bar accepted, delivery path proposed. 0005 proposed, leaning B.
- Linux bridge: `RYZENTOSH-BRIDGE/` on the internal ESP. Tasks 0001–0004 are waiting for an Omarchy boot.

## In flight (Root Orchestrator, 2026-11-27)
Threads and PRs: `.agents/state/threads.yaml`. Briefs and their issues: `docs/Research/briefs/README.md`.

- **E1 MERGED 2026-11-27 (PR ownback/Ryzentosh-EFI#7 squash 351b169; accepted by hash, no test boot; live on internal EFI/OC; lock still held for E-WiFi).** History below kept for reference. Dry run passed 14:11 on 9f5f681. The heads since then (9ecfae5, 452ff89) are docs only: the diff over EFI/OC, kernel-patches.json and BINARIES.sha256 is empty, so the dry run holds. The staged config.plist is byte-identical to the live one; the only tree difference is the empty, unused `EFI/OC/Resources/`. Boot-args: none dropped (`debug=0x100` until EFI#6; `phxdebug=1` until G-Switchover/E4; `amtk_awdl_offchan=0` → WIRELESS#1; `pci=0x8000000`, `ipc_control_port_options=0` → E4). AMD_Vanilla patches are injected by `tools/efi-stage` from the pinned recipe, never committed. **Waiting for the owner's USB-first boot** (the last boot, 12:52, was internal, BootOrder `%80%00`). Then: verify `booted_from: usb` → `tools/efi-lock acquire` → `tools/efi-stage <C>/EFI/OC --kernel-patches <W>/kernel-patches.json --apply --accept-issues "E3: known ResizeAppleGpuBars warning"` → ping "candidate staged, please boot internal" → check the report against the Lead's list. W = `~/Projects/worktrees/Ryzentosh-EFI/feat-4-import-live-efi-8ffeeda903979462`, C = `W/temp/e1-candidate`. Merge as **squash only** (early commits contain AMD_Vanilla entries).
- **RB-0003a/b done:** PR ownback/Ryzentosh-EFI#8 squash-merged (db9dea5) after two Fable reviews, issues #1/#2 closed, thread settled. Findings: no T2 device is emulated on the live system. RyzentoshSSE is an `AppleSSE`-named stand-in, ruled a workaround (→ PLATFORM#4). VirtualSMC is allowed if keys are backed by real hardware state. bridgeOS presence is not reported. Secure Boot Medium is blocked until E4, and Full/ApECID becomes an owner question then. MacPro7,1 still looks best (RB-0003c unblocked). All recorded in ADR-0003 "Applications of the policy".
- **AGDP (RB-0003a §1):** the live IOPlatformExpertDevice has `board-ix` and no `board-id`, but kernel patch 25 probably can't apply (AGDP is in the SystemKC), so the renamer is unknown and load-bearing. Restoring board-id may re-arm AppleIntelMCEInterruptController (panic risk). Its two test boots are queued as ROADMAP **E-AGDP** after E1. Prerequisite done 2026-11-27: the ESP's `OpenCore.efi` (9ef21f9d…) and `OpenRuntime.efi` are byte-identical to the official OpenCore 1.0.8 RELEASE, so the patcher is stock. The Lead's note: the existing RELEASE OC log (WARN level, runs past kernel load) has no failure line for patch 25, which argues against a no-op.
- **RB-0004a (dGPU#1)**, checkpointed (opus/max): the user-space half of Q1–Q7 is in draft PR ownback/Ryzentosh-dGPU#6 (head faaa679), the REA session is closed, and the raw evidence is in the worktree's gitignored `.private/`. The kernel half starts on resume. **KDK 25G241 installed 2026-11-27**, so the kernel half is unblocked (Lead told). The KDK includes AppleParavirtGPUIOGPUFamily, which matters for RB-0004b / option C.
- **Owner decisions recorded 2026-11-27** (`docs/LLMs/DECISIONS.md`): study policy (NootRX/NootedRed excepted); ADR-0006 B-manual; ADR-0003 accepted (no Apple Pay, Touch ID or forged SEP/FairPlay identity); ADR-0004 bar (stable = AMFI fully on); Ryzentosh-WIRELESS relicensed to GPL-3.0-only (WIRELESS PR #2, squash-merged 0244058); ADR-0005 decided by measurement (power-saving motivation; bridge 0004, RB-0005b/c).
- Tooling: `tools/efi-stage` refuses placeholder identity and a missing recipe, checks recipe edits, and with `--apply` refuses a Kernel/Patch that differs from live unless `--accept-patch-change` (8707257, cde59b1).
- **ADR-0005 leaning B** (owner data 2026-11-27: dGPU idle 30–50 W at 1440p/240, B ≈ 40% of today's idle, copy latency negotiable). It's accepted after bridge 0004 + RB-0005b verify. dGPU runtime power-down becomes an M1.5/M2 requirement.
- **Pacing (owner):** ≤2–3 Opus threads at max/xhigh at once, briefs at high, ping before the weekly limit runs out. Owner budget at 2026-11-27 ~14:30: session 58% (resets ~3.5 h), weekly 47%, weekly Fable 64% (reset ~4 d 21 h). Running now: dGPU#1 opus/max, EFI#4 and EFI#1+#2 opus/high (both nearly done). New threads: RB-0003c opus/high, PLATFORM sonnet/high.
- Bridge: tasks 0001–0004 are on the ESP (0002 needs the owner's yes; 0004 part B changes the refresh rate briefly and needs a yes).
- ownback/Ryzentosh#1: optional agent-set BootNext (owner approval first). Not scheduled.

## Reboot window (planned 2026-11-27)
Purpose: one owner session covers the BIOS change (USB first), the Omarchy bridge tasks (0001, 0003, 0004 part A) and the first boot test of the USB known-good. Leads were told to checkpoint (commit, push, update STATE, end their turn). **All Leads idle at ~14:42; the owner was pinged "Reboot window open".**
**Progress 20:18:** step 1 passed (boot-20261127-201549: booted_from usb; the two flags are the intended BIOS order change; no panics/crashes, same 15 kexts, 1440p@240), so known_good.boot_tested = true. Step 2: bridge 0001/0003/0004 (A+B) DONE, in logs-local/bridge/ (idle power follows mclk: ~10-14 W at 96 MHz, ~37-38 W at 456 MHz; 240 Hz mean 21-34 W; refresh rate barely matters). **E1 staged on internal EFI/OC at 20:17, lock held (EFI#7)**; **E1 accepted without a test boot** (owner rule 2026-11-27, DECISIONS "Test reboots": boot-relevant bytes identical to live). Next EFI change: E-WiFi (AirportMtkWlan v2.3.3-awdl-beta1 replacing MtkWirelessWifi), prepared by the EFI#4 Lead; its boot is the next owner reboot. Staged config.plist == previous (9b97bf4a…); only diff: restores MtkWirelessBT google-libsbc-LICENSE.txt, which the live tree had lost to a FAT fsck (FSCK0000.000). **E-WiFi (Ryzentosh-EFI#9, PR #10, head 3192937) staged on internal at 20:33, lock re-taken for PR #10**: AirportMtkWlan 2.3.3 AWDL beta (bundle com.flxxxxddd.AirportMtkWlan) replaces MtkWirelessWifi 1.1.1 (bundle com.dinovn.MtkWirelessWifi; note both publish IOClass `AirportMtkWlan`, so check bundle IDs), `amtk_awdl_offchan=0` dropped. Config diff verified: only Kernel/Add[5] + boot-args. Baseline on the old driver: logs-local/ewifi/ (down 94.5 / up 42.5 Mbps, RPM 418, ch 52 80 MHz ax, 867 Mbps). Fable review pending. Fable review (head e56fa02): CHANGES-REQUESTED on the test plan, no boot blocker. **Hold the reboot until the owner records an AWDL/Handoff/BT/sleep baseline on the old driver** (upstream AirportMtkWlan#24: AirDrop invisible on this build). Rule: anything worse than baseline → roll back, no merge. Promotion to USB needs a ≥24 h soak incl. one overnight sleep, with 3 cold + 3 warm boots accumulated during normal use. TODO: bridge 0005 (dGPU HDMI + iGPU HDMI captures, ROADMAP M1.0); kext currency review (MtkWirelessBT 1.1.3 out; Ethernet en0 has only IOSkywalkLegacyEthernet, no I225-V driver).
**After macOS is back (Orchestrator resume steps):**
1. `ls -td logs-local/boot-*` and read the newest `report.json`: it must show `booted_from: usb` and empty `flags`. If so, set `known_good.boot_tested: true` (+ date) in `.agents/state/efi-state.yaml`. If not, stop and diagnose before staging anything.
2. `tools/bridge-sync` → `logs-local/bridge/`. Read each `DONE`. Hand EDID/DCN/firmware facts to dGPU#1, the 0004 power numbers to ADR-0005, and `efibootmgr.txt` to ownback/Ryzentosh#1.
3. (Done: KDK 25G241 installed 2026-11-27 and dGPU#1 told.)
4. Resume dGPU#1 (RB-0004a, kernel half with the KDK). Launch RB-0003c (EFI#3, efi-config opus/high) and the PLATFORM thread (sonnet-5-5/high: RB-0003e/f + PLATFORM#4).
5. Stage E1 (see the E1 bullet above) and ping "candidate staged, please boot internal".

## Next (Orchestrator)
1. When the owner's USB-first boot report is in: set `known_good.boot_tested: true` if it's clean, then stage E1 (above).
2. After the reboot window: launch RB-0003c (EFI#3) and the PLATFORM thread (RB-0003e/f + PLATFORM#4). RB-0003d waits for E4.
3. After the owner's Omarchy session: `tools/bridge-sync` to pull outboxes 0001/0003/0004 into `logs-local/bridge/`; hand EDID/DCN/firmware facts to the dGPU Lead and the power numbers to ADR-0005.
4. When RB-0004a reports: re-decide ADR-0004's delivery path (with the architect), then queue RB-0004b/c.
5. When bridge 0004 (and later part C, RB-0005b/c) report: put the numbers in ADR-0005 and ask the owner to decide. Ryzentosh-AIR's license (GPL-2.0-only) is decided in its first ADR if it shares code with WIRELESS.

## Known issues on the live system (evidence for the roadmap)
- **Poster extensions crash-loop on the Vermilion graphics stack:** DynamicBackgroundPosterExtension (Messages backgrounds) and MercuryPosterExtension (wallpaper). This loads the CPU and spins the fans. The owner keeps Messages closed as a workaround. It's a dGPU parity test case, and the boot reporter counts it under `crashes_since_boot`.
- `amfi_relaxed: true` (AMFIPass + VermilionTrust loaded). ADR-0004 targets removing this.
- `ocvalidate`: `Booter/Quirks/ResizeAppleGpuBars = 10` ("unstable with sleep-wake").
- Live workaround: `/Library/LaunchDaemons/local.phxboot.plist` → `~/gpu/phxboot-navi31.sh`. Remove it together with its replacement.
- Leftover boot-args: `debug=0x100 amtk_awdl_offchan=0 phxdebug=1` (plus `-v keepsyms=1 pci=0x8000000 ipc_control_port_options=0`).
- The iGPU is disabled in the BIOS.
- `board-ix` instead of `board-id` on IOPlatformExpertDevice; X86PlatformPlugin runs the "Placeholder" profile (RB-0003a). The renamer is unknown; don't change it outside E-AGDP.
- Wi-Fi (MtkWirelessWifi, en1) dropped the link to the gateway for about 1–2 min on 2026-11-27 (gateway ping 100% loss, then recovered on its own). WIRELESS evidence; check `log show` around that time when the WIRELESS Lead starts.

## Owner asks (open)
- **BIOS: boot order USB first** (ADR-0006 B-manual). That reboot is also the first boot test of the USB known-good. The reboot interrupts running Lead threads; T3 autostarts and the Orchestrator resumes them.
- **Boot Omarchy** (F8 → internal Limine, LUKS) and run bridge tasks **0001, 0003 and 0004 part A** (read-only); 0004 part B changes the refresh rate briefly and needs the owner's yes. 0002 waits for a later decision.
- Low priority: accept the `xcode` plugin (M7).
- Answers pending: the iGPU target (ADR-0005, after the 0004 numbers), veto or keep the Vermilion board-config exception, and (optional) may I ask AMD-OSX for a license via an issue from the owner's account.

Model/effort this session: claude-opus-5-5 / high.
