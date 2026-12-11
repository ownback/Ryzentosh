# ADR-0001: Workspace and agent architecture

> **Superseded for agent roles, issue routing, and task lifecycle by ADR-0007 (2026-12-09).** Retained as the historical workspace decision; other sections remain applicable where not superseded.

Status: accepted (2026-11-27, Set-Up Agent Helper; owner decisions 2026-11-26/27)

## Context
One owner, one locked machine, all code written by agents in T3 Code (Claude provider). Threads may be deleted at any time, so memory must live in files. Hardware testing requires rebooting the same machine with no serial console, SSH or second machine. The internal ESP is shared with an Omarchy Linux install.

## Decision
1. `~/Projects/Ryzentosh` is the git repo `ownback/Ryzentosh` (control plane). Each `Ryzentosh-<X>` is an independent repo in a subfolder, gitignored by the root, and a separate T3 project.
2. Roles: Root Orchestrator (root cwd; orchestration, GitHub, EFI lock), Project Lead (one thread per scoped issue, in a worktree), Workers (subagents from `.claude/agents`). Role detection by cwd via the `/ryzentosh` skill and the SessionStart hook.
3. File-based memory: STATE/ROADMAP/threads/efi-state/registry. A mandatory write-back, enforced by a Stop hook.
4. Safety by hooks: path guard (shared ESP, USB, /System, live-system dirs), secret guard on commit/push, destructive-command guard.
5. Two-EFI loop: USB = known-good default, internal ESP `EFI/OC` = candidate, one-shot boot, automatic fallback on panic. *(Boot roles amended by ADR-0011: internal `EFI/OC` is BIOS boot #1, the USB boots the daily install via F8, no automatic fallback.)*
6. Inter-thread communication through T3 MCP (`t3_thread_send`/`read`). Owner pings through T3 push notifications.
7. Models per `.agents/policies/models.yaml`. Review by a different model family (Fable) than the implementer's.
8. Ryzentosh-EFI is a hand-maintained "dotfiles" repo with no build script. Each kext project publishes GitHub releases. A tested release is added to Ryzentosh-EFI through a PR.
9. The dGPU is clean-room. Vermilion, NullMoth and nullarc are study-only.
10. MacPorts is the only package manager (Homebrew's installer refuses Intel Macs as of 2026).

## Consequences
- Symlinks into the control plane break in GitHub clones, so `tools/link-shared.sh` recreates them.
- Hooks are a guard rail, not a security boundary. The approval matrix still applies.
- Shell and Python tools must stay compatible with `/usr/bin/python3` (3.9) and BSD userland.
