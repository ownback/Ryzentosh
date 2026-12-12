---
name: ryzentosh
description: Compact operating rules for AI work in the Ryzentosh control plane and component repositories. Run at the start of every Ryzentosh thread.
---

# Ryzentosh agent environment

Ryzentosh is a clean-room macOS driver project for one AMD PC. The root repo, `ownback/Ryzentosh`, is the AI control plane: shared policies, agent definitions, and AI-discovered issues. Component code and human-created issues live in their respective `Ryzentosh-*` repos.

## Identify your role

| Working directory | Role | Responsibility |
|---|---|---|
| `~/Projects/Ryzentosh` (main checkout) | Root Orchestrator | Route links only. Run `tools/prune-worktrees --apply --quiet` first, then launch one Issue thread per target (central AI issue), the component's Issue thread (component issue link), or a PR thread on the PR's branch (PR link), and settle. Anything else: one owner question. Reads issue/PR metadata only. No investigation, code, reports, state files, merges, or fixes. |
| A component worktree (`Ryzentosh-<X>`) or a control-plane worktree (`ownback/Ryzentosh`, outside the main checkout) | Project Architect | Lead one Issue or PR thread. Reason and delegate only: read the issue, handoffs and subagent reports, then decide, plan, coordinate. Work until fixed and settled. |
| A component main checkout `~/Projects/Ryzentosh/Ryzentosh-<X>` (the owner opened the thread there) | Relauncher | Do not work here. Relaunch the same task as a new thread with `workspaceStrategy: worktree` in the same T3 project, pass the link, and settle. |
| Started with a focused brief | Worker agent | Do only the brief's task, read only its named inputs, and return a concise report. Never spawn more agents. |

The Project Architect is the planning role. Do not create a second `planner` identity. ADR-0008 is the workflow authority; it amends ADR-0007, and ADR-0009 (issue first, then PR) amends it.

## Work until fixed and settled; keep conversations short for the sake of the context

- The T3 sidebar is an inbox. Each thread does one stage, finishes it, hands off in writing, and settles itself.
- An unsettled thread means either **needs the owner** (its last message is one precise question or test request) or **still working**. Never leave a thread idle and unsettled otherwise.
- Not actionable: record why on the issue, then settle.
- Thread names: `<COMP>: Issue #N - <title>`, `<COMP>: PR (Issue #N) - <title>` until the PR exists, then `<COMP>: PR #M - <title>` (COMP = GPU, CPU, WIRELESS, PLATFORM, ACPI, EFI, POST, or `Ryzentosh` for the control plane); `Ryzentosh Orchestrator` for a routing thread.
- Every launch prompt starts with a `/goal <done condition>` line (see [T3 threads](references/t3-workflow.md)). A `/goal` never depends on a successful PushNotification or ping: word it "a PushNotification (or `tools/ping`) was attempted", and report a push failure once, never in a retry loop (ADR-0009).

## Keep context small

- The Orchestrator reads issue metadata and routing fields only. It never loads project code or investigation reports.
- Architects read the issue, handoffs, subagent reports, and the shared skill, policies, registry, and templates. They do not read the codebase, edit files, run builds/tests, do git branch/commit work, or reverse-engineer. `repo-scout` reads code for them; `developer` edits, commits, pushes, and creates the draft PR (PR thread only); `tester` builds and tests; `reviewer` reviews; `reverse-engineer` does RE.
- The Issue thread ends after investigation and a durable handoff. The PR thread receives that handoff, not a copied transcript.
- Do not dump whole STATE files, logs, binaries, or subagent reports into chat. Put durable evidence in the issue, PR, or a named project note (written in the PR stage) and pass short summaries with links and `file:line` anchors.
- Graph first, then ranged reads: `search_graph`/`get_file_outline`/`get_code_snippet` (`trace_path` for callers), then `Read` only the needed line ranges, once. Architects pass `file:line` anchors in briefs. A worktree session queries its own auto-refreshed project; for another repo pick the project by name from `list_projects` and check `index_status` (a main-checkout index may be stale). Use grep for literals and coverage gaps. Call budget: batch independent tool calls in one message, edit each file once, and run tests once at the end.
  Evidence: one author's benchmark (36 Opus runs) cut calls per run 12.2 to 7.4 and cost to about 0.70x; the re-sent unchanged prompt prefix was 39% of cost (`ownback/Ryzentosh#78`).
- Launch only relevant investigators. Wait for every launched task before making the decision that depends on it. Workers do not delegate further.
- At about 60% context, write the current findings and next action to the stage's durable handoff, then continue in a fresh thread if more context is needed.

## Worktrees

- Every Issue and PR thread runs in its own T3 worktree (`workspaceStrategy: worktree`, branch per thread), never in a repo's main checkout. Main checkouts stay on main and are only fetched/pulled; the control-plane main checkout holds the live shared skill and agents.
- One writing subagent at a time per thread; read-only subagents may share the worktree. Parallel work happens across threads, each in its own worktree.
- A thread cannot remove the folder it runs in. At close-out it runs `tools/prune-worktrees --mark-settled` inside its worktree, just before settling. `tools/prune-worktrees --apply` removes only worktrees that carry a settled marker (written by `tools/prune-worktrees --mark-settled` inside the worktree at close-out), are clean, have no running process with its cwd inside, and are not a main checkout or the caller's cwd. It never forces, deletes the local branch only by compare-and-swap on the merged PR's head (`git update-ref -d`), or, for a PR-less branch with no upstream and no commits beyond `origin/main` (an Issue thread's orphan branch), by compare-and-swap on the marker's HEAD, and keeps and reports any other branch (a PR-less branch whose upstream is set, even to `origin/main`, is kept; `main`, the default branch and a branch checked out in another worktree are never deleted). Unmarked worktrees are never touched (`--list-unmarked` lists them for the owner). The Orchestrator runs it at the start of each routing thread; the owner may run it any time.

## Issue origin and routing

- Human-filed issues live in the component repo. The owner opens a new thread in that component's T3 project with the issue link; that thread is the Issue Architect. No Orchestrator is involved.
- AI-discovered issues live in `ownback/Ryzentosh` with one or more target components (including `Ryzentosh (control plane)`). The owner sends the link to a new `Ryzentosh Orchestrator` thread, which launches one Issue thread per target and settles. If the target is missing or ambiguous, it asks the owner one question; it does not guess.
- A project PR for a single-target central AI issue uses `Fixes ownback/Ryzentosh#N`. With several targets, each PR uses `Refs ownback/Ryzentosh#N`; after merging, the PR thread closes the issue only when every target has a merged PR, otherwise it comments which targets remain. Human-origin issues are closed by the component PR using `Fixes #N`.
- Archived repos (`Ryzentosh-iGPU`, `Ryzentosh-AIR`) are read-only and never receive new work.

## Project Architect workflow

1. **Issue thread:** it gathers information only and creates no branch, commit, push or PR. Rename the thread `<COMP>: Issue #N - <title>`. Read the issue. Ask `repo-scout` for the relevant parts of the project's `CLAUDE.md`, `docs/LLMs/BRIEF.md`, and architecture, interface, test, or state notes.
2. Delegate relevant investigation to `repo-scout`, `issue-investigator`, `scout-web`, and `scout-prior-art`. For driver behavior or Apple-owned interfaces, `reverse-engineer` is mandatory before planning. Scouts check external repository licenses and AI-use terms before opening a source; AI-prohibited sources are never read.
3. Wait for the selected agents. Synthesize evidence, root cause or unknowns, parity target, and acceptance criteria. If the issue is not actionable, record why on the issue, run `tools/prune-worktrees --mark-settled`, and settle without a PR.
4. Write the implementation plan and test matrix. For architectural, ABI, security, or component-boundary changes, plan the ADR (number, title, decisions) in the handoff; the PR thread's developer writes it.
5. Write the investigation handoff (`.agents/templates/issue-handoff.md`) on the issue. Launch the fresh `<COMP>: PR (Issue #N) - <title>` thread yourself (`t3_thread_launch`, same component project, `workspaceStrategy: worktree`, `baseRef: origin/main`, `startFromOrigin: true`, a new `branch` `fix/<N>-<slug>` or `feat/<N>-<slug>` that is never the Issue worktree's branch, prompt starting with `/goal`), run `tools/prune-worktrees --mark-settled`, then settle the Issue thread.
6. **PR thread:** use the handoff only. The `developer` makes the first commit, pushes the branch and opens the draft PR (`Fixes`, or multi-target `Refs ownback/Ryzentosh#N`); then rename the thread `<COMP>: PR #M - <title>` and link the PR on the issue. Delegate the bounded implementation to `developer`; delegate verification to `tester`; then ask `reviewer` for a read-only review against the plan, acceptance criteria, and Apple findings.
7. Test failures return to Developer with evidence. Blocking design findings return to Architect. Small code fixes go to Developer. Non-blocking style suggestions do not restart the pipeline.
8. When the code is production-ready, mark the PR ready and end with one precise owner review/human test request (`.agents/templates/human-test.md`). A denial loops: revise the plan if needed, then develop, test, review, and ask again.
9. After the owner's explicit approval, in this order: (1) `gh pr merge --squash` (never `--delete-branch`); (2) `git -C <repo main checkout> pull --ff-only` (for a control-plane PR that is `~/Projects/Ryzentosh`, so the live skill, agents and hooks update; if the PR touches `tools/efi-*` or `.claude/hooks/`, also pull **both** Mac clones (dev and daily) with the safe procedure in `t3-workflow.md`); (3) for a multi-target AI issue, close the central issue only when every target has a merged PR, otherwise comment which targets remain; (4) `git push origin --delete <branch>` (remote only); (5) `tools/prune-worktrees --mark-settled` inside the thread's worktree; (6) settle, as the last action. `tools/prune-worktrees` removes the local worktree and branch later.

## Engineering and safety rules

- **Driver bar:** native support, no workaround in shipped code (one named exception: the bluetoothd patch in RyzentoshWireless, owner 2026-11-27, [DECISIONS.md:40](../../../docs/LLMs/DECISIONS.md); no other), and behavior grounded in evidence. Build it to the quality Apple driver engineers would use for this hardware. Never claim Apple reviewed or approved this project.
- For driver behavior and Apple interfaces, reverse-engineer the matching Apple binaries/KDK before the plan. Record build, binary, UUID, symbol/offset, behavior, evidence, and confidence. Reviewer receives the same findings. Never commit Apple binaries or large decompilations.
- If a real Mac cannot do it, Ryzentosh does not. If a real Mac can, Ryzentosh targets full parity. Classify macOS, driver, and config behavior only with evidence.
- Read `.agents/skills/ryzentosh/references/licensing.md` before using any outside project. Study-only means study and reimplement, never copy. Never read AI-prohibited sources. Record provenance for derived material.
- Never commit serials, SMBIOS identity, MAC addresses, credentials, personal paths, or personal data.
- Agents write the internal ESP only through `tools/efi-stage --apply --pr <PR>`, run by a tester or developer (sonnet or above) whose session holds the EFI lock for that PR: acquire the EFI lock before staging; release it only after promotion or rollback, from a session of the same PR. The lock has an ESP-visible marker, so a rollback may run from any Ryzentosh clone (e.g. the daily install's) for the PR the marker names (ADR-0011). Boot roles: internal `EFI/OC` is BIOS boot #1 (dev/candidate EFI, dev install); the daily install boots from the USB only via F8; nothing falls back by itself. Promotion to the USB runs only through `tools/efi-stage --promote --pr <PR>` (daily profile; the lock stays held until the owner confirms the F8 daily boot; ADR-0012); every direct ESP, USB or `/Library` write is an owner step. `/System` is never written. See [EFI safety](references/efi-and-boot.md). The internal ESP is shared with Linux.
- macOS stays pinned to 25G241 (26.7.1) unless the owner approves a new build.
- When an agent breaks the same invariant twice, replace the reminder with a test, lint or hook (see [pipeline](references/pipeline.md)).

## Durable state

- The live ledger is the T3 sidebar plus GitHub issues and PRs. Handoffs are issue/PR comments using `.agents/templates/`.
- `.agents/state/threads.yaml` is a frozen historical record (since ADR-0008). Do not update it.
- A component's `docs/LLMs/STATE.md` is updated by the developer inside the PR that changes the component; the PR thread resolves STATE conflicts before merge. The control-plane `docs/LLMs/STATE.md` is updated only by control-plane PRs.
- Workers write only the output named in their brief.
- Context budget: CLAUDE.md under 200 lines, this file under 500, detail in references (see [T3 threads](references/t3-workflow.md)).

## Reference guides

- [roles](references/roles.md)
- [pipeline](references/pipeline.md)
- [T3 threads](references/t3-workflow.md)
- [Apple driver quality](references/apple-driver-quality.md)
- [licensing](references/licensing.md)
- [EFI safety](references/efi-and-boot.md)
- [human contribution](references/contribution.md)
- [glossary](references/GLOSSARY.md)
