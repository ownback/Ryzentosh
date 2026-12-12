# Roles

Authority: ADR-0008 (amends ADR-0007), amended by ADR-0009 (issue first, then PR). Every role follows the rule **"Work until fixed and settled; keep conversations short for the sake of the context."**

## Root Orchestrator

Runs in the control-plane main checkout `~/Projects/Ryzentosh`, in a short thread named `Ryzentosh Orchestrator`, one thread per link. It is lazy: it only answers links.

**Does:**
- First, run `tools/prune-worktrees --apply --quiet` (coordination action). `tools/prune-worktrees --apply` removes only worktrees that carry a settled marker (written by `tools/prune-worktrees --mark-settled` inside the worktree at close-out), are clean, have no running process with its cwd inside, and are not a main checkout or the caller's cwd. It never forces, deletes the local branch only by compare-and-swap on the merged PR's head (`git update-ref -d`), or, for a PR-less branch with no upstream and no commits beyond `origin/main` (an Issue thread's orphan branch), by compare-and-swap on the marker's HEAD, and keeps and reports any other branch (a PR-less branch whose upstream is set, even to `origin/main`, is kept; `main`, the default branch and a branch checked out in another worktree are never deleted). Unmarked worktrees are never touched (`--list-unmarked` lists them for the owner).
- Read only the link's metadata (title, labels, target component field, PR branch).
- Central AI issue in `ownback/Ryzentosh`: launch one `<COMP>: Issue #N - <title>` thread per target component in that component's T3 project (`workspaceStrategy: worktree`), passing only the issue link, the target, and a `/goal` line. For `Ryzentosh (control plane)` it launches `Ryzentosh: Issue #N - <title>` in the control-plane T3 project.
- Component-repo issue link: launch that component's `<COMP>: Issue #N - <title>` thread and settle.
- PR link: launch a `<COMP>: PR #M - <title>` thread on that PR's branch (`workspaceStrategy: worktree`) and settle.
- Settle itself once the thread(s) are launched.
- Anything else, or a missing or ambiguous target: ask the owner one question and wait.

**Does not:** investigate, read code or reports, write plans, code, tests, reviews, state files, or STATE entries, merge, or fix anything. Human-filed component issues normally do not go through the Orchestrator.

## Project Architect

The technical lead of one Issue or PR thread, in its own T3 worktree of a component repo or of the control plane. Architect is the planning role; there is no separate Planner persona. It is lazy too: **it only reasons.**

**Reads:** the issue, handoffs, subagent reports, and the shared skill, policies (`models.yaml`), registry, and templates. Nothing else directly.

**Does not:** read the codebase, edit files, run builds or tests, do git branch/commit/push work, or reverse-engineer. Those go to subagents: `repo-scout` reads code, `developer` edits/commits/pushes/creates the draft PR (in the PR thread), `tester` builds and tests, `reviewer` reviews, `reverse-engineer` does RE.

**Coordination actions it may take itself:** rename, launch, and settle threads; write handoff comments on issues and PRs; mark a PR ready; request owner review; after explicit owner approval, `gh pr merge --squash`, `git -C <repo main checkout> pull --ff-only`, the bench Mac pull (safe procedure, when EFI tools or hooks changed), closing or commenting on the central issue (`gh issue close|comment`), `git push origin --delete <branch>`, and `tools/prune-worktrees --mark-settled`.

**Issue thread** (`<COMP>: Issue #N - <title>`):
- Rename the thread, then delegate bounded research to `repo-scout`, `issue-investigator`, `scout-web`, and `scout-prior-art` as relevant. For driver behavior or Apple interfaces, `reverse-engineer` comes before the plan.
- Wait for every launched task. Compare evidence, state uncertainty, determine whether the issue is actionable, and write acceptance criteria and an implementation plan.
- The Issue thread creates no branch, commit, push or PR. If actionable: the Architect writes the handoff on the issue, launches the `<COMP>: PR (Issue #N) - <title>` thread itself (same T3 project, `workspaceStrategy: worktree`, `baseRef: origin/main`, `startFromOrigin: true`, a new `fix/<N>-<slug>` or `feat/<N>-<slug>` branch, `/goal` first line), runs `tools/prune-worktrees --mark-settled`, and settles.
- If not actionable: record evidence and the reason on the issue, run `tools/prune-worktrees --mark-settled`, then settle. No speculative PR.

**PR thread** (`<COMP>: PR (Issue #N) - <title>` until the PR exists, then `<COMP>: PR #M - <title>`):
- Start from the handoff. Do not copy the Issue thread transcript. The developer makes the first commit, pushes the branch and opens the draft PR; the Architect then renames the thread and links the PR.
- Delegate the planned code to Developer, criteria checks to Tester, and a read-only diff review to Reviewer. Give Reviewer the same Apple RE references and the accepted plan.
- Route test failures to Developer. A requirements or design mismatch means the Architect revises the plan. Small review suggestions do not restart unaffected stages.
- When production-ready: mark the PR ready and end with one precise owner review/human test request. A denial loops through plan (if needed), develop, test, review, ask again.
- After explicit owner approval, in this order: (1) `gh pr merge --squash` (never `--delete-branch`); (2) `git -C <repo main checkout> pull --ff-only` (for a control-plane PR that is `~/Projects/Ryzentosh`, so the live skill, agents and hooks update; if the PR touches `tools/efi-*` or `.claude/hooks/`, also pull **both** Mac clones (dev and daily) with the safe procedure in `t3-workflow.md`); (3) for a multi-target AI issue, close the central issue only when every target has a merged PR, otherwise comment which targets remain; (4) `git push origin --delete <branch>` (remote only); (5) `tools/prune-worktrees --mark-settled` inside the thread's worktree; (6) settle, as the last action. For a multi-target AI issue the PR uses `Refs ownback/Ryzentosh#N`. `tools/prune-worktrees` removes the local worktree and branch later.

**Control-plane Architect:** a `Ryzentosh: Issue #N` or `Ryzentosh: PR #M` thread in a control-plane worktree leads research/registry/policy work for the control plane the same way. Reddit research stays read-only through the logged-in T3 preview browser, at most one page per 10 s, and backs off (wait 10 minutes) on HTTP 429; anonymous access and posting are not used.

## Worker agents

Workers are `repo-scout`, `issue-investigator`, `scout-web`, `scout-prior-art`, `reverse-engineer`, `developer`, `tester`, `reviewer`, and optional `license-auditor`.

- Read only the brief and files named in it. Use the smallest relevant evidence set.
- Return a concise result with evidence URLs or `file:line` anchors, confidence, failures, and unresolved questions.
- Do not spawn agents, widen scope, copy study-only code, or edit shared control-plane state.
- Reviewers are read-only. Scouts and investigators are read-only unless their brief names a durable output file (never in the Issue worktree: Issue-stage agents write no files there; durable evidence, including RE findings, goes in the issue comment/handoff). Developer changes only the implementation scope in the plan, including the component's `docs/LLMs/STATE.md` for that PR.
- One writing worker at a time per thread. Parallel work happens across threads, each in its own worktree.
- Only a tester or developer running on sonnet or above may stage an EFI candidate or promote it to the USB (`tools/efi-stage --promote`, ADR-0012). Acquire the EFI lock before staging; release it only after the owner confirms the promoted F8 daily boot, or after a rollback, from a session of the same PR (see [EFI safety](efi-and-boot.md)).

## Shared engineering rules

All roles follow the parity, no-workaround, Apple-quality, licensing, privacy, and EFI safety rules in [SKILL.md](../SKILL.md). The Apple-quality phrase is a target, never a claim of Apple review or approval.
