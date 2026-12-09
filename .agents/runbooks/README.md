# Runbooks
- Boot test / promotion / rollback: `.agents/skills/ryzentosh/references/efi-and-boot.md` (tools: `tools/efi-lock`, `tools/efi-stage`)
- New project repo: add it to projects.yaml, run `tools/new-project.py Ryzentosh-<X> --github`, then `t3_project_create` (with the `link-shared` script, runOnWorktreeCreate), record the id in `.agents/registry/projects.yaml`, run `tools/link-shared.sh`
- Release lifecycle and merge gate: `.agents/skills/ryzentosh/references/pipeline.md`; the PR thread merges only after explicit owner approval (ADR-0008).
- Owner-booted sessions: daily macOS `.agents/runbooks/session-daily-macos.md`; Omarchy `tools/bridge/inbox/0007-omarchy-igpu-session.md` (bridge)
- Worktree cleanup: `tools/prune-worktrees` (dry run), then `--apply`. The Orchestrator runs it at the start of each routing thread; the owner may run it any time.
- Hardware inventory: `/usr/bin/python3 tools/inventory.py` (raw output to `.private/inventory/`)
