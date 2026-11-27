# STATE (control plane)

Updated: 2026-11-27 by the Root Orchestrator (claude-opus-5-5 / high).

## Phase
**M0 → M1: Root Orchestrator in charge** (thread `mcp:launch:a7693a13…`, since 2026-11-27). Setup is complete and the Set-Up Agent Helper is settled. Current goal: ADR-0004/0003/0005 research briefs, refined ROADMAP, first EFI PR (waits on ADR-0006 approval).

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
- Control-plane issue ownback/Ryzentosh#1: E2 (ADR-0006 mechanism), blocked on approval + bridge 0001 + E1.

## Next (Orchestrator)
1. Answer Lead messages. Review the E1 PR when its test request arrives. Stage it (lock) only after the USB known-good has passed an F8 boot.
2. After the owner's Omarchy session: `tools/bridge-sync` to pull outboxes 0001/0003 into `logs-local/bridge/`; hand EDID/DCN/firmware facts to the dGPU Lead; use `efibootmgr.txt` for E2.
3. After ADR-0006 approval: mark it accepted, implement E2 (ownback/Ryzentosh#1).
4. When RB-0004a reports: re-decide ADR-0004 (with the architect), then queue RB-0004b/c in the dGPU thread or new threads.
5. Ask for the KDK only when the dGPU Lead says the kernel half is blocked. The xcode plugin waits until M7.

## Known issues on the live system (evidence for the roadmap)
- **Poster extensions crash-loop on the Vermilion graphics stack:** DynamicBackgroundPosterExtension (Messages backgrounds) and MercuryPosterExtension (wallpaper). This loads the CPU and spins the fans. The owner keeps Messages closed as a workaround. It's a dGPU parity test case, and the boot reporter counts it under `crashes_since_boot`.
- `amfi_relaxed: true` (AMFIPass + VermilionTrust loaded). ADR-0004 targets removing this.
- `ocvalidate`: `Booter/Quirks/ResizeAppleGpuBars = 10` ("unstable with sleep-wake").
- Live workaround: `/Library/LaunchDaemons/local.phxboot.plist` → `~/gpu/phxboot-navi31.sh`. Remove it together with its replacement.
- Leftover boot-args: `debug=0x100 amtk_awdl_offchan=0 phxdebug=1` (plus `-v keepsyms=1 pci=0x8000000 ipc_control_port_options=0`).
- The iGPU is disabled in the BIOS.
- Wi-Fi (MtkWirelessWifi, en1) dropped the link to the gateway for about 1–2 min on 2026-11-27 (gateway ping 100% loss, then recovered on its own). WIRELESS evidence; check `log show` around that time when the WIRELESS Lead starts.

## Owner asks (open)
- **Approve or reject ADR-0006** (needed for the E1 routing commit and E2). Pinged 2026-11-27.
- **One session at the machine**, pinged only when E1 is ready to stage (a reboot now would interrupt the running Leads): (a) reboot, F8 → USB "BIOS" → macOS, so the known-good is boot-tested once (the boot reporter records it); (b) boot Omarchy (LUKS) and run bridge tasks 0001 and 0003 (both read-only). 0002 waits for a later decision.
- Later, on request: KDK 25G241 (when the dGPU Lead is blocked), the `xcode` plugin (M7).

Model/effort this session: claude-opus-5-5 / high.
