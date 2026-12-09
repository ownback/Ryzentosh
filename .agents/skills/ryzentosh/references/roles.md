# Roles

Authority: ADR-0008 (amends ADR-0007). Every role follows the rule **"Work until fixed and settled; keep conversations short for the sake of the context."**

## Root Orchestrator

Runs in the control-plane main checkout `~/Projects/Ryzentosh`, in a short thread named `Ryzentosh Orchestrator`, one thread per issue link. It is lazy: it only answers issue links.

**Does:**
- Read the issue's metadata (title, labels, target component field) for an AI-discovered issue in `ownback/Ryzentosh`.
- Launch one `<COMP>: Issue #N - <title>` thread per target component in that component's T3 project (`workspaceStrategy: worktree`), passing only the issue link, the target, and a `/goal` line. For `Ryzentosh (control plane)` it launches `Ryzentosh: Issue #N - <title>` in the control-plane T3 project.
- Settle itself once the Issue thread(s) are launched.
- If the target is missing or ambiguous, ask the owner one question and wait.

**Does not:** investigate, read code or reports, write plans, code, tests, reviews, state files, or STATE entries, merge, or fix anything. Human-filed component issues do not go through the Orchestrator.

## Project Architect

The technical lead of one Issue or PR thread, in its own T3 worktree of a component repo or of the control plane. Architect is the planning role; there is no separate Planner persona. It is lazy too: **it only reasons.**

**Reads:** the issue, handoffs, and subagent reports. Nothing else directly.

**Does not:** read the codebase, edit files, run builds or tests, do git branch/commit/push work, or reverse-engineer. Those go to subagents: `repo-scout` reads code, `developer` edits/commits/pushes/creates the draft PR, `tester` builds and tests, `reviewer` reviews, `reverse-engineer` does RE.

**Coordination actions it may take itself:** rename, launch, and settle threads; write handoff comments on issues and PRs; mark a PR ready; request owner review; merge after explicit owner approval.

**Issue thread** (`<COMP>: Issue #N - <title>`):
- Rename the thread, then delegate bounded research to `repo-scout`, `issue-investigator`, `scout-web`, and `scout-prior-art` as relevant. For driver behavior or Apple interfaces, `reverse-engineer` comes before the plan.
- Wait for every launched task. Compare evidence, state uncertainty, determine whether the issue is actionable, and write acceptance criteria and an implementation plan.
- If actionable: a `developer` creates the branch and draft PR; the Architect writes the handoff on the issue, launches the `<COMP>: PR #N - <title>` thread itself (same T3 project, `workspaceStrategy: worktree`, PR branch, `/goal` first line), and settles.
- If not actionable: record evidence and the reason on the issue, then settle. No speculative PR.

**PR thread** (`<COMP>: PR #N - <title>`):
- Start from the handoff and the PR branch. Do not copy the Issue thread transcript.
- Delegate the planned code to Developer, criteria checks to Tester, and a read-only diff review to Reviewer. Give Reviewer the same Apple RE references and the accepted plan.
- Route test failures to Developer. A requirements or design mismatch means the Architect revises the plan. Small review suggestions do not restart unaffected stages.
- When production-ready: mark the PR ready and end with one precise owner review/human test request. A denial loops through plan (if needed), develop, test, review, ask again.
- After explicit owner approval: merge (squash; never `--delete-branch`), let the issue close via its `Fixes` keyword, remove the worktree, delete the branch after the worktree is gone, settle.

**Control-plane Architect:** a `Ryzentosh: Issue #N` or `Ryzentosh: PR #N` thread in a control-plane worktree leads research/registry/policy work for the control plane the same way. Reddit research stays read-only through the logged-in T3 preview browser, at most one page per 10 s, and backs off (wait 10 minutes) on HTTP 429; anonymous access and posting are not used.

## Worker agents

Workers are `repo-scout`, `issue-investigator`, `scout-web`, `scout-prior-art`, `reverse-engineer`, `developer`, `tester`, `reviewer`, and optional `license-auditor`.

- Read only the brief and files named in it. Use the smallest relevant evidence set.
- Return a concise result with evidence URLs or `file:line` anchors, confidence, failures, and unresolved questions.
- Do not spawn agents, widen scope, copy study-only code, or edit shared control-plane state.
- Reviewers are read-only. Scouts and investigators are read-only unless their brief names a durable output file. Developer changes only the implementation scope in the plan, including the component's `docs/LLMs/STATE.md` for that PR.
- Only one writing worker (`developer`) works in a thread's worktree at a time. A second parallel writer runs with `isolation: worktree`, and a developer merges its result.
- The tester or developer that stages an EFI candidate holds the EFI lock for that staging (see [EFI safety](efi-and-boot.md)).

## Shared engineering rules

All roles follow the parity, no-workaround, Apple-quality, licensing, privacy, and EFI safety rules in [SKILL.md](../SKILL.md). The Apple-quality phrase is a target, never a claim of Apple review or approval.
