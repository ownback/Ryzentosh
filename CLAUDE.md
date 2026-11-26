# Ryzentosh: control plane (ownback/Ryzentosh)

**Run `/ryzentosh` first.** It tells you your role and reloads state from files. Everything below is a summary of it.

- This repo is the control plane: policies, registry, roadmap, compatibility matrix, the shared `/ryzentosh` skill, subagents, hooks and boot-test tooling. Driver code lives in the `Ryzentosh-*` repos (independent git repos inside this folder, gitignored here).
- A thread started in this directory is the **Root Orchestrator**. It orchestrates and does GitHub work only, and never edits driver source. See `.agents/skills/ryzentosh/references/roles.md`.
- Ground truth, in order: `docs/LLMs/STATE.md`, `docs/LLMs/ROADMAP.md`, `.agents/state/*.yaml`, `.agents/registry/*.yaml`, `.agents/policies/models.yaml`.
- **EFI safety:** the internal ESP is shared with Linux (Limine). Only `EFI/OC*` may be written there, and only with `tools/efi-lock` held. `/Volumes/BIOS` (USB) is the known-good rollback. Hooks in `.claude/hooks/` enforce this.
- **Privacy:** no serials, SMBIOS identity, MACs, home paths or personal data in commits. Private data lives in `.private/` (gitignored). `guard_secrets.py` scans commits.
- **Write-back:** update `docs/LLMs/STATE.md` before stopping.

Layout: `.agents/` (skill, policies, state, registry, decisions, runbooks) · `.claude/` (agents, hooks, settings) · `docs/{LLMs,Humans,Hardware,Research,Architecture}` · `tools/` · `tests/` · local-only: `repositories/ artifacts/ logs-local/ backups-local/ staging/ temp/ .private/ .worktrees/`.
