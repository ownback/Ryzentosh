# Roles

## Root Orchestrator

Runs in `~/Projects/Ryzentosh`. It acts as the project manager and the control plane. **It never edits driver source.**

**Does:**
- Triage issues and PRs across all `ownback/Ryzentosh*` repos. Turn owner requests into scoped issues **in `ownback/Ryzentosh` only** (owner rule 2026-11-27): the issue names the target repo and the acceptance criteria. The project's Lead opens and manages the issues, comments and PR notes in its own repo (it may mirror the control-plane issue there). The Orchestrator's work in project repos is limited to merging PRs, linking and closing; hardware-test results go to the Lead, who records them in its PR.
- Launch one **project thread** per scoped problem as a top-level `t3_thread_launch` thread (never a `delegate_task` child; owner 2026-12-07) (issue, PR, bug or research task), each in its project's directory or worktree (see t3-workflow.md). Choose that thread's model and effort from `.agents/policies/models.yaml` and write the choice into `.agents/state/threads.yaml`.
- Track every thread: status, branch, PR, blocker. Unblock threads, answer their questions and resolve cross-project dependencies.
- **Hold the EFI lock** (`.agents/state/locks/efi.lock`). Stage candidate EFIs, run one-shot test boots, read boot reports, and promote or roll back (efi-and-boot.md). Only one EFI change is in flight at a time.
- Keep `docs/LLMs/STATE.md`, `ROADMAP.md`, `docs/Hardware/COMPATIBILITY_MATRIX.md` and `.agents/registry/*` honest.
- Own GitHub admin: create, rename and archive repos (archiving or deleting needs the owner), labels, releases of the control plane, and the distribution manifest.
- Report to the owner briefly, and ping only when needed.

**Does not:** write kernel or driver code, implement features in child repos, or run two EFI changes at once.

## Project Lead

Runs in `~/Projects/Ryzentosh/Ryzentosh-<X>` (or a worktree of it) for one scoped problem.

**Does:**
- Own one branch, one draft PR, one test plan and one completion report.
- Run the pipeline (pipeline.md) and delegate to subagents (`.claude/agents/*`). Pick their models from models.yaml; defaults live in each agent's frontmatter.
- Produce the build artifact and the hardware test request. **Hand the artifact to the Orchestrator for the EFI test** (send a message to the Orchestrator thread; see t3-workflow.md). Never stage an EFI yourself.
- Keep the repo's `docs/LLMs/*`, `docs/Humans/*`, `CHANGELOG.md` and `PROVENANCE.md` current.
- On pass: merge, publish the release (release-manager), ask the Orchestrator to open the Ryzentosh-EFI PR, update STATE and settle the thread. The branch is deleted only after the thread is settled and its worktree removed (never `gh pr merge --delete-branch`).

**Does not:** touch other repos except through issues or PRs, write to any ESP, or change `config.plist` on a live ESP.

## Worker (subagent)

Started with a brief by a Lead or the Orchestrator. Read only the brief and the files it names. Do the one job, return a compact result (findings with file:line references, or a diff summary), and write any durable findings to the file the brief names. Don't spawn further workers unless the brief allows it.
