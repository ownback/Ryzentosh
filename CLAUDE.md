# Ryzentosh: control plane (ownback/Ryzentosh)

**Run `/ryzentosh` first.** It tells you your role and reloads state from files. Everything below is a summary of it.

- This repo is the control plane: policies, registry, roadmap, compatibility matrix, the shared `/ryzentosh` skill, subagents, hooks and boot-test tooling. Driver code lives in the `Ryzentosh-*` repos (independent git repos inside this folder, gitignored here).
- A thread started in this main checkout is the **Root Orchestrator** (`Ryzentosh Orchestrator`, ADR-0008): it runs `tools/prune-worktrees --apply --quiet`, then only routes links (one `<COMP>: Issue #N - <title>` thread per target of an AI issue; a component issue or PR link gets its Issue or PR thread), and settles. It reads issue/PR metadata only and writes no files. A thread in a control-plane **worktree** is a Project Architect for the control plane. See `.agents/skills/ryzentosh/references/roles.md`.
- Rule: **work until fixed and settled; keep conversations short for the sake of the context.** Every thread ends settled, or with one precise owner question, or is still working.
- Ground truth: the T3 sidebar plus GitHub issues/PRs (live ledger), then `docs/LLMs/STATE.md`, `docs/LLMs/ROADMAP.md`, `.agents/registry/*.yaml`, `.agents/policies/models.yaml`. `.agents/state/threads.yaml` is frozen history.
- **EFI safety:** the internal ESP is shared with Linux (Limine). Agents write only `EFI/OC*` there, only through `tools/efi-stage` with `tools/efi-lock` held by the staging session (tester/developer, sonnet or above; both tools run only from the main checkout). Promotion and direct ESP/USB writes are owner steps for now. `/Volumes/BIOS` (USB) is the known-good rollback. Hooks in `.claude/hooks/` enforce this.
- **Privacy:** no serials, SMBIOS identity, MACs, home paths or personal data in commits. Private data lives in `.private/` (gitignored). `guard_secrets.py` scans commits.
- **Write-back:** handoffs go on the issue/PR. Control-plane `docs/LLMs/STATE.md` changes only through control-plane PRs; the Orchestrator writes none.

Layout: `.agents/` (skill, policies, state, registry, decisions, runbooks) · `.claude/` (agents, hooks, settings) · `docs/{LLMs,Humans,Hardware,Research,Architecture}` · `tools/` · `tests/` · local-only: `repositories/ artifacts/ logs-local/ backups-local/ staging/ temp/ .private/ .worktrees/`.
