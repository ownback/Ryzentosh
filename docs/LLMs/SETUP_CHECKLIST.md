# Setup checklist (owned by the Set-Up Agent Helper; the Orchestrator inherits what's left)

Source: `docs/LLMs/history/SETUP_PROMPT.md` §0 + §14.

- [x] 0. USB known-good seeded; legacy evidence archived; cleanup; vermilion-xtx archived
- [x] 1. Workspace tree + root `.gitignore`
- [x] 2. Hardware inventory (`tools/inventory.py`). Remaining: ACPI dump (`.private/`), OpenCore log parsing, NVMe APST
- [x] 4a. `/ryzentosh` skill + references
- [x] 5a. Subagents, hooks, settings
- [x] 3. GitHub: `ownback/Ryzentosh` + 8 project repos (public, skeleton from `tools/new-project.py`), labels, templates, CI, Discussions; T3 projects with the `link-shared` worktree script (ids in projects.yaml)
- [x] 4b. Fresh-thread test (2026-11-27, Sonnet 5.5): the root thread detected Root Orchestrator and the dGPU thread detected Project Lead; their 8 feedback items fixed in the skill, the Stop hook and DECISIONS.md
- [x] 5b. MCPs/plugins: codebase-memory-mcp + reindex hook, Ghidra 12.2/JDK 25 for REA, pr-review-toolkit, security-guidance, swift-lsp (POST). ADR-0002. Owner: accept the xcode plugin; download KDK 25G241
- [x] 5c. `tools/bootstrap.sh` (health check + installer) + `tools/ports.txt`. Base ports installed
- [ ] 6. Boot-test infra: `tools/efi-oneshot` (verify BootNext/Boot#### with OpenCore), boot-reporter LaunchAgent, then the **first USB boot test**
- [ ] 7. `repositories/` license-cleared clones (shallow/sparse); `docs/Research/PROJECT_RESEARCH.md` with UNVERIFIED entries resolved
- [ ] 8. ADR-0001 (workspace), 0002 (tooling), 0003 (T2/SMBIOS), 0004 (user-space driver delivery without AMFI relaxation), 0005 (iGPU/dGPU coexistence)
- [ ] 9. ROADMAP refined
- [ ] 10. Linux bridge: `RYZENTOSH-BRIDGE/README.md` + task 0001 (disk resize plan) + 0002 (amdgpu ground-truth capture)
- [ ] 11. Final report to the owner and start the Root Orchestrator thread
