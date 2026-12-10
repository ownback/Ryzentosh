# ADR-0009: Issue first, then PR

- **Status:** Accepted (pending owner approval of this PR)
- **Date:** 2026-12-10
- **Amends:** ADR-0008 decisions 2, 5, 6 and 10. Where this ADR and ADR-0008 differ, this ADR wins; ADR-0008 wins over ADR-0007 as before. Everything else in ADR-0008 still applies.

## Context

Owner rule (2026-12-10): "It's always going to be an issue first and then a PR. The issue gathers information, the PR fixes the issue!" ADR-0008 let the PR start during the Issue stage: the Issue thread's developer created the branch and the draft PR before the handoff was written, so to the owner both appeared to start at once (#77, where draft PR #79 predates the investigation handoff). A second lesson came from #78: a `/goal` whose done condition needed a successful PushNotification looped about 26 times, because pushes fail in T3 threads without Remote Control.

## Decision

1. **The Issue thread creates no branch, commit, push or PR.** It renames itself, investigates (scouts, investigators, the reverse-engineer as relevant), decides, writes the handoff on the issue (`.agents/templates/issue-handoff.md`), launches the PR thread, runs `tools/prune-worktrees --mark-settled` and settles. The ADR-0008 step "a developer creates the branch and draft PR, then detaches the Issue worktree at `origin/main`" is removed everywhere; nothing detaches the Issue worktree any more. Issue-stage agents write no files in the Issue worktree; durable evidence (including RE findings) goes in the issue comment/handoff.
2. **The PR thread starts before any PR exists.**
   - **Name:** `<COMP>: PR (Issue #N) - <title>`. N is the issue number (the central issue for an AI issue).
   - **Launch:** `t3_thread_launch` in the same T3 project as the Issue thread, with `workspaceStrategy: worktree`, `baseRef: origin/main`, `startFromOrigin: true` and an explicit new `branch` named `fix/<N>-<slug>` or `feat/<N>-<slug>`. It is never the Issue worktree's own branch, because git checks a branch out in only one worktree.
   - **First PR work:** the PR thread's developer makes the first commit, pushes the branch and opens the draft PR (`Fixes ownback/Ryzentosh#N` for a single-target AI issue, `Refs ownback/Ryzentosh#N` for a multi-target one, `Fixes #N` for a human component issue).
   - **Rename:** once the PR exists, the PR Architect renames the thread `<COMP>: PR #M - <title>` (M is the PR number) and links the PR on the issue.
   - **Existing PR link:** the Orchestrator still launches `<COMP>: PR #M - <title>` on that PR's branch (`workspaceStrategy: worktree`) when the owner sends a PR link. That path is unchanged.
3. **PushNotification rule (amends ADR-0008 decision 10, `/goal`).** A `/goal` done condition never depends on a successful PushNotification or ping, because T3 threads without Remote Control cannot meet it. If a ping belongs in the condition, word it "a PushNotification (or `tools/ping`) was attempted". A push failure is reported once and never retried in a loop. No `/goal` template carries a success-dependent ping.
4. **Orphan Issue branches.** Every Issue thread now leaves a worktree branch behind (the T3-created one, with zero commits of its own). `tools/prune-worktrees --apply` therefore also deletes a marked worktree's local branch when ALL hold: it has no PR (recorded at `--mark-settled`); it has no upstream; its tip is an ancestor of `origin/main`; and the delete is a compare-and-swap on the marker's recorded HEAD (`git update-ref -d refs/heads/<branch> <head>`). A PR-less branch whose upstream is set, even to `origin/main`, is kept (fail-safe); `main`, the default branch and any branch still checked out in a worktree are never deleted. Otherwise the existing behaviour stands: a branch with a merged PR is deleted by CAS on the PR head, and any other branch (own commits, an upstream, a PR that is not merged, a moved tip, an older marker without the no-PR record) is kept and reported.
5. **Decision 6 of ADR-0008 (prune rule)** is amended by decision 4 above. **Decision 5 of ADR-0008 (Architects only reason)** keeps its list of subagent roles, except that branch, commit, push and draft-PR work moves from the Issue stage to the PR stage: `developer` does it inside the PR thread.

## Consequences

- The Issue thread's output is the handoff comment alone. The PR appears only after the owner can read the handoff.
- Between the launch and the first push the PR thread has a local branch only; the sidebar name carries `(Issue #N)` until the PR exists.
- ADR-0007 is not edited. ADR-0008 is marked as amended by this ADR.

## Workflow references

`.agents/skills/ryzentosh/SKILL.md`, `references/{roles,pipeline,t3-workflow}.md`, `.agents/templates/`, `tools/prune-worktrees`.
