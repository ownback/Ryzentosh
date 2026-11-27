# STATE (control plane)

Updated: 2026-11-27 13:40 by the Set-Up Agent Helper (claude-opus-5-5 / high).

## Phase
**Setup complete. Handing off to the Root Orchestrator.** The control plane and 8 project repos exist (GitHub + T3 projects; ids are in `.agents/registry/projects.yaml`). Owner decisions are in `docs/LLMs/DECISIONS.md`. The helper's checklist (`docs/LLMs/SETUP_CHECKLIST.md`) is done except 9 (refine the ROADMAP), which is the Orchestrator's job now.

## Done
- USB known-good seeded at `/Volumes/BIOS` (`EFI/KNOWN-GOOD.*`). **It hasn't been boot-tested yet.** The firmware boots internal first, and the USB is reached with F8.
- Legacy Vermilion evidence archived to `backups-local/legacy-vermilion/` (MANIFEST + SHA256SUMS). vermilion-xtx archived, ryzentosh-sse deleted (owner).
- `/ryzentosh` skill and references; models policy; registry; state; 11 subagents; hooks: path guard, secret guard, session banner, STATE write-back, reindex. Hook tests: 17/17 pass.
- Tools: `inventory.py`, `efi-lock`, `efi-stage` (dry run by default), `boot-report` (+ LaunchAgent `org.ryzentosh.boot-report`, verified), `ping`, `link-shared.sh`, `new-project.py`, `bootstrap.sh`, `bridge-sync`. Root helper `/usr/local/libexec/ryzentosh-priv` (passwordless sudo for that script only, owner-approved).
- Tooling (ADR-0002): codebase-memory-mcp, REA + Ghidra 12.2 / JDK 25, pr-review-toolkit, security-guidance, swift-lsp, MacPorts.
- Upstreams: 18 license-verified shallow clones in `repositories/` (`.agents/registry/upstreams.yaml`). **NootRX/NootedRed forbid AI use**, so they're never read.
- ADRs: 0001 and 0002 accepted. 0003 (SMBIOS/T2), 0004 (user-space driver delivery without AMFI relaxation), 0005 (iGPU/dGPU) and 0006 (boot test) proposed.
- Linux bridge: `RYZENTOSH-BRIDGE/` on the internal ESP. Tasks 0001 (read-only ground truth incl. `efibootmgr -v`) and 0002 (disk-resize plan, needs the owner's yes) are waiting for an Omarchy boot.

## Next (Orchestrator)
1. Register in `.agents/state/threads.yaml` and settle the setup helper thread.
2. Get the owner's approval of ADR-0006 (`RequestBootVarRouting=false` in the known-good, then EFI/OC-TEST + firmware BootNext). The first EFI PR in Ryzentosh-EFI: import the live config as dotfiles (identity scrubbed), drop the leftover boot-args, routing off. Test boot via the F8 fallback.
3. Research briefs from ADR-0003/0004/0005, with ADR-0004 (Metal plugin loading without AMFI relaxation) first. Refine ROADMAP M1+.
4. Start the Project Lead threads per `models.yaml` once their first briefs are ready (dGPU first).

## Known issues on the live system (evidence for the roadmap)
- **Poster extensions crash-loop on the Vermilion graphics stack:** DynamicBackgroundPosterExtension (Messages backgrounds) and MercuryPosterExtension (wallpaper). This loads the CPU and spins the fans. The owner keeps Messages closed as a workaround. It's a dGPU parity test case, and the boot reporter counts it under `crashes_since_boot`.
- `amfi_relaxed: true` (AMFIPass + VermilionTrust loaded). ADR-0004 targets removing this.
- `ocvalidate`: `Booter/Quirks/ResizeAppleGpuBars = 10` ("unstable with sleep-wake").
- Live workaround: `/Library/LaunchDaemons/local.phxboot.plist` → `~/gpu/phxboot-navi31.sh`. Remove it together with its replacement.
- Leftover boot-args: `debug=0x100 amtk_awdl_offchan=0 phxdebug=1` (plus `-v keepsyms=1 pci=0x8000000 ipc_control_port_options=0`).
- The iGPU is disabled in the BIOS.

## Owner asks (open)
- Approve or reject ADR-0006.
- Boot Omarchy and run bridge task 0001 (and decide on 0002 later).
- Download KDK 25G241 from developer.apple.com.
- Accept the `xcode` plugin's `xcrun agent` install command once (for Ryzentosh-POST).
