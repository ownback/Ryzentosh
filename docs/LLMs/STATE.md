# STATE (control plane)

Updated: 2026-11-27 by the Root Orchestrator (claude-opus-5-5 / high).

## Phase
**M0 → M1: Root Orchestrator in charge** (thread `mcp:launch:a7693a13…`, since 2026-11-27). Setup is complete and the Set-Up Agent Helper is settled. Current goal: RB-0004a and RB-0003a/b research, first EFI PR (E1, EFI#4), the owner's first USB-first boot.

## Done
- USB known-good seeded at `/Volumes/BIOS` (`EFI/KNOWN-GOOD.*`). **It hasn't been boot-tested yet.** The firmware boots internal first, and the USB is reached with F8.
- Legacy Vermilion evidence archived to `backups-local/legacy-vermilion/` (MANIFEST + SHA256SUMS). vermilion-xtx archived, ryzentosh-sse deleted (owner).
- `/ryzentosh` skill and references; models policy; registry; state; 11 subagents; hooks: path guard, secret guard, session banner, STATE write-back, reindex. Hook tests: 17/17 pass.
- Tools: `inventory.py`, `efi-lock`, `efi-stage` (dry run by default), `boot-report` (+ LaunchAgent `org.ryzentosh.boot-report`, verified), `ping`, `link-shared.sh`, `new-project.py`, `bootstrap.sh`, `bridge-sync`. Root helper `/usr/local/libexec/ryzentosh-priv` (passwordless sudo for that script only, owner-approved).
- Tooling (ADR-0002): codebase-memory-mcp, REA + Ghidra 12.2 / JDK 25, pr-review-toolkit, security-guidance, swift-lsp, MacPorts.
- Upstreams: 18 license-verified shallow clones in `repositories/` (`.agents/registry/upstreams.yaml`). **NootRX/NootedRed forbid AI use**, so they're never read.
- ADRs: 0001 and 0002 accepted. 0003 (SMBIOS/T2), 0004 (user-space driver delivery without AMFI relaxation), 0005 (iGPU/dGPU) and 0006 (boot test) proposed.
- Linux bridge: `RYZENTOSH-BRIDGE/` on the internal ESP. Tasks 0001 (read-only ground truth incl. `efibootmgr -v`) and 0002 (disk-resize plan, needs the owner's yes) are waiting for an Omarchy boot.

## In flight (Root Orchestrator, 2026-11-27)
- Research briefs: `docs/Research/briefs/` (RB-0004a–d, RB-0003a–c, RB-0005a–b), filed as issues: dGPU#1–4, EFI#1–3, iGPU#1–2. ROADMAP refined (checklist item 9 done): EFI track E1–E5, gates G-EFI / G-AMFI / G-Switchover, M1 sub-steps. **Sequencing call:** Ryzentosh-dGPU is tested only via one-shot candidate boots until G-Switchover; the live Vermilion stack + phxboot stay the daily system until then.
- Bridge task 0003 (read-only Navi 31 firmware inventory, for M1.1) added and synced to the ESP with 0001/0002.
- Lead threads (see `.agents/state/threads.yaml`):
  - dGPU#1 RB-0004a Metal loading chain, opus-5-5/max, branch `research/1-metal-loading-chain`. The kernel half needs the KDK; the Lead reports when it's actually blocked.
  - EFI#4 E1 import live EFI as dotfiles, opus-5-5/high, branch `feat/4-import-live-efi`. Routing-off commit separate, pending ADR-0006.
  - EFI#1+#2 RB-0003a/b, opus-5-5/high, branch `research/1-smbios-t2`.
- Control-plane issue ownback/Ryzentosh#1: E2 is now the *optional* agent-set BootNext step (owner approval before any work).
- **Owner decisions recorded 2026-11-27** (relayed by the setup helper; `docs/LLMs/DECISIONS.md`): all code may be studied (study-only clones with `.RYZENTOSH-STUDY-ONLY`, never pasted; NootRX/NootedRed still never read); **ADR-0006 accepted as B-manual** (USB first, candidate by F8); **ADR-0003 reworked** (each T2 service for real, no forged Apple-provisioned keys; new briefs RB-0003d–h → EFI#5, PLATFORM#1–3, dGPU#5); ADR-0004 bar accepted (stable = AMFI fully on); ADR-0005 on hold (owner reconsidering; option D iMac-style added). Leads informed.
- E1 review decisions (EFI Lead, reviewer fable-5-2, license-auditor sonnet-5-5): **no boot-arg dropped**; `debug=0x100` stays (a panic halts on screen = evidence) until EFI#6 proves panic-log persistence despite `DisableVariableWrite=true`. AMD_Vanilla kernel patches (no license) are never committed: `kernel-patches.json` recipe + `tools/efi-stage` injection from `repositories/AMD_Vanilla` @eaf52ef2 (dry-run reproduces the live Kernel/Patch exactly). Vermilion board-config exception (SPDX MIT ACPI/UTBMap) recorded, owner may veto. efi-stage now refuses placeholder identity (8707257). Also keep `phxdebug=1` (VermilionBoot debug selectors used by phxboot → G-Switchover/E4), `amtk_awdl_offchan=0` (→ Ryzentosh-WIRELESS#1), `pci=0x8000000`, `ipc_control_port_options=0` (→ E4).

- **E1 test (EFI#4, PR ownback/Ryzentosh-EFI#7, head 9f5f681): dry run passed 2026-11-27 14:11.** Handoff hashes verified (manifest, recipe 6bc018dc…, config 40401b49…, 36/36 binaries). The output shows 25 AMD_Vanilla patches (4 edits) + 1 own, Kernel/Patch identical to live, ocvalidate only ResizeAppleGpuBars, and the staged config.plist is **byte-identical** to the live one. The only tree difference is the live empty `EFI/OC/Resources/` (unused: PickerMode Builtin, no OpenCanopy). PR head is now 9ecfae5 (docs only: the empty Resources/ is documented instead of a .gitkeep; staged tree and hashes unchanged, so the dry run holds). **Waiting for the owner's USB-first boot** (last boot 12:52 was internal, BootOrder `%80%00`). Then: verify `booted_from: usb` → `tools/efi-lock acquire` → `tools/efi-stage <C>/EFI/OC --kernel-patches <W>/kernel-patches.json --apply --accept-issues "E3: known ResizeAppleGpuBars warning"` → ping "candidate staged, please boot internal". C = `~/Projects/worktrees/Ryzentosh-EFI/feat-4-import-live-efi-8ffeeda903979462/temp/e1-candidate`, W = that worktree. Merge as **squash** only (early commits contain AMD_Vanilla entries).
- efi-stage hardening after the re-review: a missing recipe is fatal unless `--no-kernel-patches`; edits are bounds/type-checked; with `--apply`, a Kernel/Patch that differs from live is fatal unless `--accept-patch-change`.

- **Owner answers 2026-11-27 (second batch):** Ryzentosh-WIRELESS relicensed to **GPL-3.0-only** (PR ownback/Ryzentosh-WIRELESS#2, squash-merged 0244058; `-only` because AirportMtkWlan has GPL-3.0-only files). ADR-0003 **accepted** (no Apple Pay, no Touch ID, no forged SEP/FairPlay identities). ADR-0005 stays proposed: the motivation is power saving, decided by measurement (bridge task **0004**: dGPU idle power, synced; RB-0005b outputs; new RB-0005c frame-copy cost → iGPU#3).

1. Answer Lead messages. When E1's test request arrives: review the PR, take the lock, stage to internal `EFI/OC`, ping "candidate staged, please boot internal". Prerequisite: the owner's first USB-first boot report shows `booted_from: usb` with no flags (that is also the first boot test of the USB known-good; set `known_good.boot_tested: true` then).
2. After the owner's Omarchy session: `tools/bridge-sync` to pull outboxes 0001/0003 into `logs-local/bridge/`; hand EDID/DCN/firmware facts to the dGPU Lead.
3. When RB-0004a reports: re-decide ADR-0004's delivery path (with the architect), then queue RB-0004b/c.
4. When RB-0003b reports: start RB-0003c/d (EFI) and a PLATFORM thread for RB-0003e/f.
5. When bridge 0004 (and later part C, RB-0005b/c) report: put the numbers in ADR-0005 and ask the owner to decide. Ryzentosh-AIR's license (GPL-2.0-only) gets decided in its first ADR if it shares code with WIRELESS.

## Known issues on the live system (evidence for the roadmap)
- **Poster extensions crash-loop on the Vermilion graphics stack:** DynamicBackgroundPosterExtension (Messages backgrounds) and MercuryPosterExtension (wallpaper). This loads the CPU and spins the fans. The owner keeps Messages closed as a workaround. It's a dGPU parity test case, and the boot reporter counts it under `crashes_since_boot`.
- `amfi_relaxed: true` (AMFIPass + VermilionTrust loaded). ADR-0004 targets removing this.
- `ocvalidate`: `Booter/Quirks/ResizeAppleGpuBars = 10` ("unstable with sleep-wake").
- Live workaround: `/Library/LaunchDaemons/local.phxboot.plist` → `~/gpu/phxboot-navi31.sh`. Remove it together with its replacement.
- Leftover boot-args: `debug=0x100 amtk_awdl_offchan=0 phxdebug=1` (plus `-v keepsyms=1 pci=0x8000000 ipc_control_port_options=0`).
- The iGPU is disabled in the BIOS.
- Wi-Fi (MtkWirelessWifi, en1) dropped the link to the gateway for about 1–2 min on 2026-11-27 (gateway ping 100% loss, then recovered on its own). WIRELESS evidence; check `log show` around that time when the WIRELESS Lead starts.

## Owner asks (open)
- **BIOS: boot order USB first** (ADR-0006 B-manual). That reboot is also the first boot test of the USB known-good. The reboot interrupts running Lead threads; T3 autostarts and the Orchestrator resumes them.
- **Boot Omarchy** (F8 → internal Limine, LUKS) and run bridge tasks **0001, 0003 and 0004 part A** (read-only); 0004 part B changes the refresh rate briefly and needs the owner's yes. 0002 waits for a later decision.
- **Download KDK 25G241** (the dGPU Lead needs it for RB-0004a's kernel half).
- Low priority: accept the `xcode` plugin (M7).
- Answers pending: the iGPU target (ADR-0005, after the 0004 numbers), veto or keep the Vermilion board-config exception, and (optional) may I ask AMD-OSX for a license via an issue from the owner's account.

Model/effort this session: claude-opus-5-5 / high.
