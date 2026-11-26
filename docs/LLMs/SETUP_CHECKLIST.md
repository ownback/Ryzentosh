# Setup checklist (owned by the Set-Up Agent Helper; the Orchestrator inherits what's left)

Source: `docs/LLMs/history/SETUP_PROMPT.md` §0 + §14.

- [x] 0. USB known-good seeded; legacy evidence archived; cleanup; vermilion-xtx archived
- [x] 1. Workspace tree + root `.gitignore`
- [x] 2. Hardware inventory (`tools/inventory.py`). Remaining: ACPI dump (`.private/`), OpenCore log parsing, EDID model resolution (GSM `5c7c` "LG ULTRAGEAR+": 27GR95QE vs 27GS95QE), NVMe APST
- [x] 4a. `/ryzentosh` skill + references
- [x] 5a. Subagents, hooks, settings
- [ ] 3. GitHub: `ownback/Ryzentosh` repo, labels, templates, CI; then child repos with skeletons, LICENSE, BRIEF/STATE; T3 projects for each
- [ ] 4b. Fresh-thread test: new session in root + in one project, `/ryzentosh` picks the right role
- [ ] 5b. MCPs/plugins: code-graph (pick one), XcodeBuildMCP, Apple docs MCP, GitHub MCP decision, Ghidra (REA backend); record in ADR-0002
- [ ] 5c. `tools/bootstrap.sh` + `ports.txt` (MacPorts)
- [ ] 6. Boot-test infra: `tools/efi-oneshot` (verify BootNext/Boot#### with OpenCore), boot-reporter LaunchAgent, then the **first USB boot test**
- [ ] 7. `repositories/` license-cleared clones (shallow/sparse); `docs/Research/PROJECT_RESEARCH.md` with UNVERIFIED entries resolved
- [ ] 8. ADR-0001 (workspace), 0002 (tooling), 0003 (T2/SMBIOS), 0004 (user-space driver delivery without AMFI relaxation), 0005 (iGPU/dGPU coexistence)
- [ ] 9. ROADMAP refined
- [ ] 10. Linux bridge: `RYZENTOSH-BRIDGE/README.md` + task 0001 (disk resize plan) + 0002 (amdgpu ground-truth capture)
- [ ] 11. Final report to the owner and start the Root Orchestrator thread
