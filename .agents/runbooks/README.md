# Runbooks
- Boot test / promotion / rollback: `.agents/skills/ryzentosh/references/efi-and-boot.md` (tools: `tools/efi-lock`, `tools/efi-stage`). Bad boot: F8 → USB → daily install → agent rolls back from the daily clone: `.agents/runbooks/rollback-from-daily.md`. Promotion to the USB (daily profile) and the USB rollback: `.agents/runbooks/promote-to-usb.md` (ADR-0012)
- New project repo: add it to projects.yaml, run `tools/new-project.py Ryzentosh-<X> --github`, then `t3_project_create` (with the `link-shared` script, runOnWorktreeCreate), record the id in `.agents/registry/projects.yaml`, run `tools/link-shared.sh`
- Release lifecycle and merge gate: `.agents/skills/ryzentosh/references/pipeline.md`; the PR thread merges only after explicit owner approval (ADR-0008).
- Owner-booted sessions: daily macOS `.agents/runbooks/session-daily-macos.md`; Omarchy `tools/bridge/inbox/0007-omarchy-igpu-session.md` (bridge)
- Worktree cleanup: threads run `tools/prune-worktrees --mark-settled` at close-out; `tools/prune-worktrees` (dry run), then `--apply`, removes only marked, clean, unused worktrees. `--list-unmarked` shows the rest (never touched). The Orchestrator runs `--apply --quiet` at the start of each routing thread; the owner may run it any time.
- Tests: `tools/ci.sh` (also run by CI).
- Hardware inventory: `/usr/bin/python3 tools/inventory.py` (raw output to `.private/inventory/`)
