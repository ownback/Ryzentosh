# T3 threads and GitHub

## Thread topology

- Root Orchestrator thread lives in the `ownback/Ryzentosh` T3 project. It is a low-context router and lifecycle manager, not an engineering thread.
- Each task starts with a top-level `Project: Issue #N - title` thread in the T3 project for the component that owns the code. Its workspace is that component repo or a worktree. The thread runs as Project Architect.
- Once an actionable plan exists and the Architect has created the branch and draft PR, the Orchestrator launches a new top-level `Project: PR #N - title` thread in the same component project on the PR branch.
- The Issue thread writes a short durable handoff to the issue and settles after the PR thread is launched. The PR thread reads the handoff and source notes; it does not inherit or paste the Issue transcript.
- When a human answer is required, stop and record the precise question. Resume with a fresh thread and the written answer rather than keeping a long waiting conversation alive.

## Launch details

- Project IDs and canonical component paths are in `.agents/registry/projects.yaml`.
- Every launch includes the issue or PR URL, target repo, task stage, allowed scope, acceptance criteria available so far, required output, and a compact list of files to read.
- Issue threads use a new branch/worktree only when a branch is needed for research artifacts. PR threads attach to the Architect's existing PR branch. Do not copy uncommitted changes across worktrees.
- Pick a Claude model and effort from `.agents/policies/models.yaml`; do not select a different provider. Keep `ultracode` and `fastMode` off unless the policy explicitly changes.
- Record root Issue and PR thread IDs, repo, issue URL, PR URL, branch, model/effort, stage, status, and next action in `.agents/state/threads.yaml`. Worker IDs and transcripts do not belong in the root ledger.

## Subagents

- The Project Architect delegates to named `.claude/agents/*.md` profiles using the native Claude Agent tool.
- Use only the roles needed for the issue. For driver work, reverse-engineer Apple behavior before the plan and pass the same durable RE note to Developer and Reviewer.
- Wait for every launched task before relying on its results. Agent results are separate; Architect writes the concise synthesis into the handoff.
- Workers do not spawn workers. Do not use another provider or create separate checkouts for a worker unless the owner explicitly changes this policy.

## Issue origin and PR linking

- Central repo issues are reserved for AI-discovered work and must name the target component. Human issue forms live in the component repos.
- For an AI issue, the component PR body links and closes it with `Fixes ownback/Ryzentosh#N`. For a human issue in the same component repo, use `Fixes #N`.
- Root Orchestrator merges only after the owner has completed the stated human test, reviewed the PR, and explicitly approved. Never delete the PR. Delete the branch only after the PR thread is settled and the worktree is removed.

## Thread state and context budget

- `threads.yaml` is a compact index, not a transcript. It answers: what issue/PR, which repo, which thread, which branch, which stage, who is waiting, and what happens next.
- Subagent reports use named output files only when findings are durable or too large for a short reply. Keep the issue/PR handoff to links, conclusions, confidence, acceptance criteria, and next action.
- Never paste full logs, full code, full research reports, or prior thread transcripts into a new thread.
- At about 60% context, write a checkpoint. Start a continuation thread from the checkpoint if more work remains.
- Settle completed Issue and PR threads. Preserve historical records separately; never settle an unresolved PR, human test, or owner question just to reduce the live thread list.

## GitHub

- `gh` and the connected GitHub tools may be used for read-only inspection and the actions assigned to the current role.
- Component PRs must link to their source issue and include test/review evidence plus a human test checklist.
- The Root Orchestrator's only PR mutation is the final merge after explicit owner approval. It may create and update thread/state metadata as coordination work.
