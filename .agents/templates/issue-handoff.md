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

Before launching: this Issue stage has created no branch, commit, push or PR; the handoff above is its only output.

Launch the PR thread (`<COMP>: PR (Issue #N) - <title>`, same T3 project, `workspaceStrategy: worktree`, `baseRef: origin/main`, `startFromOrigin: true`, a new branch `fix/<N>-<slug>` or `feat/<N>-<slug>` that is not this worktree's branch) with a prompt whose first line is (a `/goal` never depends on a successful PushNotification or ping; see `t3-workflow.md`):

    /goal The PR is merged after explicit owner approval, the main checkout is fast-forwarded, the remote branch is deleted and this thread is settled, or one precise owner question/test request is pending.

After the handoff is posted and the PR thread is launched, run `tools/prune-worktrees --mark-settled` in this worktree and settle. Not actionable: post the reason here instead, mark settled, then settle.
