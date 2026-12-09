# Setup checklist (owned by the Set-Up Agent Helper; the Orchestrator inherits what's left)

> **Historical setup checklist:** current rules are in `.agents/skills/ryzentosh/SKILL.md` and ADR-0007.

Source: `docs/LLMs/history/SETUP_PROMPT.md` §0 + §14.

- [x] 0. USB known-good seeded; legacy evidence archived; cleanup; vermilion-xtx archived
- [x] 1. Workspace tree + root `.gitignore`
- [x] 2. Hardware inventory (`tools/inventory.py`). Remaining: ACPI dump (`.private/`), OpenCore log parsing, NVMe APST
- [x] 4a. `/ryzentosh` skill + references
- [x] 5a. Subagents, hooks, settings
- [x] 3. GitHub: `ownback/Ryzentosh` + 8 project repos (public, skeleton from `tools/new-project.py`), labels, templates, CI, Discussions; T3 projects with the `link-shared` worktree script (ids in projects.yaml)
- [x] 4b. Fresh-thread test (2026-11-27, Sonnet 5.5): the root thread detected Root Orchestrator and the dGPU thread detected Project Lead; their 8 feedback items fixed in the skill, the Stop hook and DECISIONS.md
- [x] 5b. MCPs/plugins: codebase-memory-mcp + reindex hook, Ghidra 12.2/JDK 25 for REA, pr-review-toolkit, security-guidance, swift-lsp (POST). ADR-0002. Owner: accept the xcode plugin; KDK 25G241 installed 2026-11-27
- [x] 5c. `tools/bootstrap.sh` (health check + installer) + `tools/ports.txt`. Base ports installed
- [~] 6. Boot-test infra: root helper `ryzentosh-priv` installed (sudoers, owner-approved); efi-stage mounts through it. Found: the firmware boots internal first and RequestBootVarRouting blocks BootNext, so ADR-0006 (proposed: EFI/OC-TEST + BootNext) waits for owner approval and bridge task 0001. Boot reporter `tools/boot-report` + LaunchAgent installed and verified (detected the internal ESP for the 12:52 boot). One-shot after ADR-0006
- [x] 7. `repositories/`: 18 license-cleared shallow clones (~1.4 GB). All licenses verified in upstreams.yaml and PROJECT_RESEARCH.md (AirportMtkWlan is GPL-3.0; NootRX/NootedRed forbid AI use)
- [x] 8. ADR-0001 (workspace) and 0002 (tooling) accepted. 0003 (T2/SMBIOS), 0004 (user-space driver delivery without AMFI relaxation) and 0005 (iGPU/dGPU coexistence) are seeded as **proposed**, and their research briefs go to the Orchestrator. 0006 (boot test) is proposed and awaits the owner
- [x] 9. ROADMAP refined (Root Orchestrator, 2026-11-27: EFI track E1–E5, gates G-EFI/G-AMFI/G-Switchover, M1 sub-steps)
- [x] 10. Linux bridge: `tools/bridge/` (README + 0001 read-only ground truth incl. efibootmgr, 0002 disk-resize plan) synced to the ESP with `tools/bridge-sync`
- [x] 11. Final report to the owner; Root Orchestrator thread launched 2026-11-27 (opus-5-5/high). Item 9 is handed to it
