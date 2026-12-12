# Glossary

Use these terms as written. "Not:" lists words to avoid.

- **Root Orchestrator**: the thread in the control-plane main checkout. It only routes links, then settles. Not: dispatcher, manager.
- **Project Architect**: the planning role of one Issue or PR thread. It reasons and delegates; it does not read code or edit. Not: a separate Lead or planner role.
- **Worker agent**: a subagent started with a focused brief (`developer`, `tester`, `reviewer`, scouts). It never spawns agents. Not: sub-architect, helper thread.
- **Issue thread**: gathers information, decides, writes the handoff on the issue, launches the PR thread, and settles. It creates no branch or PR. Not: planning thread.
- **PR thread**: starts from the handoff, on the branch T3 created at launch. A `developer` makes the first commit, pushes and opens the draft PR. The thread then fixes, tests, reviews, asks the owner, merges and settles. Not: implementation thread.
- **Handoff**: the durable issue or PR comment written from `.agents/templates/`. No transcript is passed. Not: summary, transcript.
- **Settle / settled marker**: a thread settles itself when its work is finished, handed off or not actionable. `tools/prune-worktrees --mark-settled` writes the marker just before. Not: close, archive.
- **Worktree / main checkout**: every Issue and PR thread runs in its own worktree. A main checkout stays on main and is only fetched or pulled. Not: clone, copy.
- **Control plane / component repo**: `ownback/Ryzentosh` holds policies, agents, tools and AI issues. Each `Ryzentosh-*` repo holds one component's code. Not: root project, subproject.
- **Internal ESP**: the EFI system partition of the internal disk, shared with Linux (Limine). Agents write only the paths listed in efi-and-boot.md (`EFI/OC*`, `opencore-*.txt`, `RYZENTOSH-BRIDGE/`). Not: boot disk, EFI drive.
- **Staging**: writing an EFI candidate to `EFI/OC*` with `tools/efi-stage` while holding the EFI lock. Not: install, flash.
- **Promotion**: making a tested candidate the USB known-good with `tools/efi-stage --promote` (daily profile, kept identity; ADR-0012), run by the lock-holding tester or developer; the owner's F8 daily boot is its boot test. Not: deploy, release, a verbatim copy.
- **EFI lock**: `tools/efi-lock`, held by the staging session for its PR until the owner confirms the promoted daily boot, or a rollback. Not: mutex file.
- **Known-good USB**: `/Volumes/BIOS`, the daily install's EFI (F8) and the owner's recovery path. Written only by `tools/efi-stage --promote` (never directly by an agent). Not: backup stick, automatic fallback.
- **ESP lock marker**: `EFI/OC.lock` on the internal ESP, the ESP-visible half of the EFI lock (ADR-0011); it lets either install's clone roll back for the PR it names. Not: a second lock.
- **Central AI issue**: an AI-discovered issue filed in `ownback/Ryzentosh`. Human issues stay in the component repo. Not: master issue, tracker issue.
- **Target**: a component named in a central AI issue; each target gets its own Issue thread and PR. Not: component label.
- **Owner question / human test request**: the one precise question or test request a thread ends with while it waits for the owner. Not: status update, FYI.
