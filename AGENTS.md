# Agent instructions

Load `.agents/skills/ryzentosh/SKILL.md` before work. It defines the current roles, workflow, safety rules, and handoffs.

- This repository is the AI control plane for the Ryzentosh component repositories. Product changes belong in their own repository.
- Root Orchestrator handles intake, routing, T3 thread coordination, GitHub coordination, and merging only after the owner's explicit approval. It delegates all investigation and engineering.
- A Project Architect leads issue and PR work in the component project's thread. It investigates through scoped workers, waits for all required reports, owns technical decisions and plan, and delegates implementation/testing/review.
- Follow the staged workflow and short handoff templates in `.agents/skills/ryzentosh/references/` and `.agents/templates/`.
- For driver behavior or Apple interfaces, complete Apple reverse engineering before planning. Preserve native behavior; no workarounds in shipped code. Describe the bar as Apple-quality; never claim Apple approval.
- Read licenses before using code. No license means study only. Track provenance for derived files.
- Never write to an ESP, `/System`, or `/Library/Extensions` unless Root Orchestrator holds the EFI lock and the task explicitly requires it. Protect private identity and credentials.
- Update `docs/LLMs/STATE.md` before stopping.
