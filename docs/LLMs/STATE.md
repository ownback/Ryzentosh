# STATE (control plane)

Updated: 2026-11-27 13:10 by the Set-Up Agent Helper (claude-opus-5-5 / high).

## Phase
**Setup in progress.** The control plane and 8 project repos exist (GitHub + T3 projects). The Root Orchestrator has not been started yet. Owner decisions: `docs/LLMs/DECISIONS.md`.

## Done
- Known-good EFI seeded on the USB (`/Volumes/BIOS`, see `.agents/state/efi-state.yaml`). **Not yet boot-tested.**
- Legacy Vermilion evidence archived to `backups-local/legacy-vermilion/` (MANIFEST.md, SHA256SUMS). `ownback/vermilion-xtx` archived. `ownback/ryzentosh-sse` deleted by the owner (local copy kept at `~/Projects/ryzentosh-sse` + a bundle in the archive).
- Disk cleanup: 37 GiB free on macOS.
- `/ryzentosh` skill + references, models policy, registry, state files, 11 subagents, hooks (path guard, secret guard, session banner, STATE write-back), `tools/{inventory.py, efi-lock, efi-stage, ping, link-shared.sh}`. Hook tests: `tests/hooks/test_guards.py` (17/17 pass).
- First hardware inventory: `docs/Hardware/DEVICE_INVENTORY.md`, `.agents/state/machine-state.yaml`.

## In flight (setup helper)
See `docs/LLMs/SETUP_CHECKLIST.md`.

## Known issues on the live system (evidence for the roadmap)
- **Poster extensions crash-loop on the Vermilion graphics stack:** `DynamicBackgroundPosterExtension` (Messages chat backgrounds, service `com.apple.transcriptBackgroundPoster`) had 45 reports, and `MercuryPosterExtension` (wallpaper) had 32. Each crash triggers ReportCrash and coresymbolicationd, so the CPU load spins the fans. Workaround for the owner: Messages closed. A real Mac doesn't do this, so it's a Ryzentosh-dGPU parity test case.
- `ocvalidate` on the live config: `Booter/Quirks/ResizeAppleGpuBars = 10` ("unstable with macOS sleep-wake").
- Live workaround: `/Library/LaunchDaemons/local.phxboot.plist` runs `~/gpu/phxboot-navi31.sh` at boot. Remove it together with its replacement.
- Leftover debug boot-args: `phxdebug=1 amtk_awdl_offchan=0 debug=0x100`.
- The iGPU is disabled in the BIOS (no `1002:164e` on the bus).

## Blockers / owner
- None right now. Next owner touchpoints: the first USB boot test (automatic, but it needs a reboot), and the Linux bridge disk resize.
