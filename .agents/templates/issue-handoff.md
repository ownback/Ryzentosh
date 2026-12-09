# Issue investigation handoff

- Issue URL / target repo:
- Observed behavior and evidence:
- Relevant code paths / repo findings:
- Prior art and license/use status:
- Apple behavior evidence (or not applicable / unknown):
- Root cause and confidence (or unresolved questions):
- Native parity target and acceptance criteria:
- Proposed plan, risks, and test matrix:
- Next action:

Before launching: the developer has pushed the PR branch and draft PR (`Fixes`, or `Refs ownback/Ryzentosh#N` for a multi-target AI issue) and switched this Issue worktree off that branch (detached at `origin/main`).

Then launch the PR thread (`<COMP>: PR #N - <title>`, same T3 project, `workspaceStrategy: worktree`, PR branch) with a prompt whose first line is:

    /goal The PR is merged after explicit owner approval, the main checkout is fast-forwarded, the remote branch is deleted and this thread is settled, or one precise owner question/test request is pending.

After the handoff is posted and the PR thread is launched, run `tools/prune-worktrees --mark-settled` in this worktree and settle. Not actionable: post the reason here instead, mark settled, then settle.
