# Agent instructions

Load `.agents/skills/ryzentosh/SKILL.md` before work. It defines the current roles, workflow, safety rules, and handoffs.

- This repository is the AI control plane for the Ryzentosh component repositories. Product changes belong in their own repository.
- Rule (ADR-0008): **work until fixed and settled; keep conversations short for the sake of the context.** Each thread does one stage, hands off in writing, and settles itself.
- Root Orchestrator only routes links (one Issue thread per target of an AI issue; a component issue or PR link gets its thread), runs `tools/prune-worktrees`, and settles. No investigation, code, state files, or merges.
- A Project Architect leads one Issue or PR thread in its own worktree. It only reasons: subagents read code, edit, commit, build, test, review, and reverse-engineer. The Issue Architect writes the handoff (no branch, commit or PR in the Issue stage) and launches the PR thread itself; the PR Architect merges after the owner's explicit approval, fast-forwards the main checkout, deletes the remote branch, and settles.
- Follow the staged workflow and short handoff templates in `.agents/skills/ryzentosh/references/` and `.agents/templates/`.
- For driver behavior or Apple interfaces, complete Apple reverse engineering before planning. Preserve native behavior; no workarounds in shipped code. Describe the bar as Apple-quality; never claim Apple approval.
- Read licenses before using code. No license means study only. Track provenance for derived files.
- Never write to an ESP, `/System`, or `/Library/Extensions` directly. EFI candidates are staged only through `tools/efi-stage` by a tester or developer (sonnet or above) holding the EFI lock; promotion is an owner step for now (`efi-and-boot.md`). Protect private identity and credentials.
- Handoffs go on the issue/PR. `docs/LLMs/STATE.md` changes only inside a PR; `.agents/state/threads.yaml` is frozen history.
