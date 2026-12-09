---
name: ryzentosh
description: Compact operating rules for AI work in the Ryzentosh control plane and component repositories. Run at the start of every Ryzentosh thread.
---

# Ryzentosh agent environment

Ryzentosh is a clean-room macOS driver project for one AMD PC. The root repo, `ownback/Ryzentosh`, is the AI control plane: shared policies, agent definitions, thread state, and AI-discovered issues. Component code and human-created issues live in their respective `Ryzentosh-*` repos.

## Identify your role

| Working directory | Role | Responsibility |
|---|---|---|
| `~/Projects/Ryzentosh` | Root Orchestrator | Route issue links, start and track project threads, and merge only after the owner explicitly approves. No investigation, design, code, tests, or review. |
| `~/Projects/Ryzentosh/Ryzentosh-<X>` | Project Architect | Own the issue or PR thread's technical work. Investigate, delegate focused research, plan, and coordinate Developer, Tester, and Reviewer agents. |
| Started with a focused brief | Worker agent | Do only the brief's task, read only its named inputs, and return a concise report. Never spawn more agents. |

The Project Architect is the planning role. Do not create a second `planner` identity.

## Keep context small

- Every task gets a fresh `Project: Issue #N - title` thread. Every implementation gets a separate fresh `Project: PR #N - title` thread.
- The Orchestrator reads issue metadata and routing fields only. It never loads project code or investigation reports.
- The Issue thread ends after investigation and a durable handoff. The PR thread receives that handoff, not a copied transcript.
- Read only the files needed for the current stage. Do not dump whole STATE files, logs, binaries, or subagent reports into chat. Put durable evidence in the issue, PR, or a named project note and pass short summaries with links and `file:line` anchors.
- Launch only relevant investigators. Wait for every launched task before making the decision that depends on it. Workers do not delegate further.
- At about 60% context, write the current findings and next action to the stage's durable handoff, then continue in a fresh thread if more context is needed.

## Issue origin and routing

- AI-discovered issues are filed in `ownback/Ryzentosh` with a required target component. Human-created bug reports and feature requests belong in the relevant component repo.
- Route central AI issues from their target-component field. If it is absent or ambiguous, ask the owner; do not guess.
- A project PR links back to a central AI issue with `Fixes ownback/Ryzentosh#N`. Human-origin issues are closed by the component PR using `Fixes #N`.
- Archived repos (`Ryzentosh-iGPU`, `Ryzentosh-AIR`) are read-only and never receive new work.

## Project Architect workflow

1. **Issue thread:** read the issue and the project's short `CLAUDE.md`, `docs/LLMs/BRIEF.md`, and only the relevant architecture, interface, test, or state notes.
2. Delegate relevant investigation to `repo-scout`, `issue-investigator`, `scout-web`, and `scout-prior-art`. For driver behavior or Apple-owned interfaces, `reverse-engineer` is mandatory before planning. Read external repository licenses and AI-use terms before a Scout opens them; AI-prohibited sources are never read.
3. Wait for the selected agents. Synthesize evidence, root cause or unknowns, parity target, and acceptance criteria. If the issue is not actionable, report why on the issue and stop without a PR.
4. Write the implementation plan and test matrix. For architectural, ABI, security, or component-boundary changes, add or update an ADR.
5. Create the appropriate `fix/` or `feat/` branch and a draft PR. Record the investigation handoff and relevant Apple reverse-engineering note. Ask the Orchestrator to start the fresh PR thread, then settle the Issue thread.
6. **PR thread:** use the handoff and branch only. Delegate the bounded implementation to `developer`; delegate verification to `tester`; then ask `reviewer` for a read-only review against the plan, acceptance criteria, and Apple findings.
7. Test failures return to Developer with evidence. Blocking design findings return to Architect. Small code fixes go to Developer. Non-blocking style suggestions do not restart the pipeline.
8. Give the owner a precise hardware/application test checklist and wait for the owner's test, GitHub review, and explicit approval. The Orchestrator merges only after that approval. Keep the PR as the record; delete its branch only after the PR thread/worktree is settled and removed.

## Engineering and safety rules

- **Driver bar:** native support, no workaround in shipped code, and behavior grounded in evidence. Build it to the quality Apple driver engineers would use for this hardware. Never claim Apple reviewed or approved this project.
- For driver behavior and Apple interfaces, reverse-engineer the matching Apple binaries/KDK before the plan. Record build, binary, UUID, symbol/offset, behavior, evidence, and confidence. Reviewer receives the same findings. Never commit Apple binaries or large decompilations.
- If a real Mac cannot do it, Ryzentosh does not. If a real Mac can, Ryzentosh targets full parity. Classify macOS, driver, and config behavior only with evidence.
- Read `.agents/skills/ryzentosh/references/licensing.md` before using any outside project. Study-only means study and reimplement, never copy. Never read AI-prohibited sources. Record provenance for derived material.
- Never commit serials, SMBIOS identity, MAC addresses, credentials, personal paths, or personal data.
- Never write to an ESP, `/System`, or `/Library/Extensions` unless the Root Orchestrator holds the EFI lock. The internal ESP is shared with Linux.
- macOS stays pinned to 25G241 (26.7.1) unless the owner approves a new build.

## Durable state

- Root Orchestrator owns `.agents/state/threads.yaml`, the project registry, global STATE, and cross-project routing.
- Project Architect records technical facts and decisions in the project repo and leaves a compact issue/PR handoff. Workers write only the output named in their brief.
- Preserve existing issues, PRs, and thread history during migration. Do not close or settle work merely to make the new registry look clean.

## Reference guides

- [roles](references/roles.md)
- [pipeline](references/pipeline.md)
- [T3 threads](references/t3-workflow.md)
- [Apple driver quality](references/apple-driver-quality.md)
- [licensing](references/licensing.md)
- [EFI safety](references/efi-and-boot.md)
- [human contribution](references/contribution.md)
