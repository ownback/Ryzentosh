# PR implementation handoff

- Source issue URL / PR URL / target repo:
- Branch:
- Approved plan and acceptance criteria:
- Test matrix and required commands:
- Apple reverse-engineering note (or not applicable):
- Relevant code/docs and provenance:
- Risk and rollback:
- Current test/review state:
- Next action and owner gate:

A thread resuming from this handoff starts with:

    /goal The PR is merged after explicit owner approval, the main checkout is fast-forwarded, the remote branch is deleted and this thread is settled, or one precise owner question/test request is pending.

After explicit owner approval, in order: `gh pr merge --squash` (never `--delete-branch`) → `git -C <repo main checkout> pull --ff-only` → `git push origin --delete <branch>` → settle as the last action (`tools/prune-worktrees` removes the local worktree and branch later). Until then, end with one precise owner request.
