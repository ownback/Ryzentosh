# PR implementation handoff

- Source issue URL / PR URL / target repo:
- Branch (created by T3 at launch from `origin/main`; the developer makes the first commit on it and pushes, never creating a second branch; the PR URL follows once the draft PR is open):
- Approved plan and acceptance criteria:
- Test matrix and required commands:
- Apple reverse-engineering note (or not applicable):
- Relevant code/docs and provenance:
- Risk and rollback:
- Current test/review state:
- Next action and owner gate:

A thread resuming from this handoff starts with:

    /goal The PR is merged after explicit owner approval, the main checkout is fast-forwarded, the remote branch is deleted and this thread is settled, or one precise owner question/test request is pending.

After explicit owner approval, close out in this order: (1) `gh pr merge --squash` (never `--delete-branch`); (2) `git -C <repo main checkout> pull --ff-only` (for a control-plane PR that is `~/Projects/Ryzentosh`, so the live skill, agents and hooks update; if the PR touches `tools/efi-*` or `.claude/hooks/`, also pull **both** Mac clones (dev and daily) with the safe procedure in `t3-workflow.md`); (3) for a multi-target AI issue, close the central issue only when every target has a merged PR, otherwise comment which targets remain; (4) `git push origin --delete <branch>` (remote only); (5) `tools/prune-worktrees --mark-settled` inside the thread's worktree; (6) settle, as the last action. `tools/prune-worktrees` removes the marked worktree and its branch later. Until then, end with one precise owner request.
