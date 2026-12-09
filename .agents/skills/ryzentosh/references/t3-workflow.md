# T3 threads and GitHub

Authority: ADR-0008 (amends ADR-0007). Rule: **"Work until fixed and settled; keep conversations short for the sake of the context."**

## The sidebar is an inbox

- Every thread does one stage, finishes it, hands off in writing, and settles itself.
- An unsettled thread means **needs the owner** (its last message is one precise question or test request) or **still working**. No other thread stays unsettled.
- When a human answer is required, end with that one question and wait. When the answer comes, continue in the same thread if it is still short, or launch a fresh thread from the written handoff.
- Settle only work that is finished, not actionable (reason recorded on the issue), or handed off. Never settle an unresolved PR, human test, or owner question just to tidy the sidebar.

## Thread names

| Thread | Name | T3 project | Started by |
|---|---|---|---|
| Routing | `Ryzentosh Orchestrator` | control plane, main checkout | owner (one per link) |
| Issue | `<COMP>: Issue #N - <title>` | the component's project | owner (human issue) or Orchestrator (AI issue) |
| PR | `<COMP>: PR #N - <title>` | same project as the Issue thread | the Issue Architect itself |

COMP is GPU, CPU, WIRELESS, PLATFORM, ACPI, EFI, POST, or `Ryzentosh` for the control plane. For AI issues, N in the Issue thread name is the central `ownback/Ryzentosh` issue number. An owner-opened thread renames itself to the right name first. A thread that finds itself in a repo's main checkout relaunches the same task as a new thread with `workspaceStrategy: worktree` in the same project, passes the link, and settles.

## Flows

- **Human-filed issue:** owner files it in the component repo → owner opens a new thread in that component's T3 project and sends the link → the thread renames itself `<COMP>: Issue #N - <title>` and runs as Issue Architect → a developer creates and pushes the branch + draft PR, then detaches the Issue worktree at `origin/main` → the Architect writes the handoff on the issue, launches `<COMP>: PR #N - <title>` itself, and settles → the PR Architect runs developer → tester → reviewer, asks the owner for review/human test, loops on denial, and after explicit approval merges, fast-forwards the main checkout, deletes the remote branch, and settles last.
- **AI-filed issue:** filed in `ownback/Ryzentosh` with one or more target components → owner opens a `Ryzentosh Orchestrator` thread in `~/Projects/Ryzentosh` and sends the link → the Orchestrator launches one Issue thread per target (link + target only) and settles → the same pipeline runs. Single target: the PR uses `Fixes ownback/Ryzentosh#N`. Several targets: each PR uses `Refs ownback/Ryzentosh#N` and the PR thread that merges last closes the issue (or uses `Fixes`).
- **Other links sent to the Orchestrator:** a component-repo issue link → it launches that component's Issue thread and settles; a PR link → it launches a `<COMP>: PR #N - <title>` thread on that PR's branch and settles; anything else → one owner question.
- **Control-plane research/registry work:** an AI issue with target `Ryzentosh (control plane)`. The Orchestrator launches `Ryzentosh: Issue #N - <title>` in the control-plane T3 project, in a control-plane worktree; that thread is the control-plane Architect. Reddit stays read-only via the logged-in T3 preview browser, at least 10 s per page, backing off (10 minutes) on HTTP 429.

## Launch details

- Project IDs and canonical component paths are in `.agents/registry/projects.yaml`.
- Use `t3_thread_launch` with `workspaceStrategy: worktree` for every Issue and PR thread: one worktree and one branch per thread, never a repo's main checkout. PR threads attach to the PR branch the developer created and pushed; the Issue worktree must already be off that branch (detached at `origin/main`), because git checks a branch out in only one worktree.
- Every launch prompt **starts with a `/goal <done condition>` line**, then gives the issue or PR URL, target repo, stage, and a compact list of what to read. Templates:
  - Issue thread: `/goal The PR thread for this issue is launched with a written handoff (or a not-actionable report is on the issue) and this thread is settled, or one precise owner question is pending.`
  - PR thread: `/goal The PR is merged after explicit owner approval, the main checkout is fast-forwarded, the remote branch is deleted and this thread is settled, or one precise owner question/test request is pending.`
- `/goal` is session-scoped and needs hooks enabled. If a host does not parse it, the rule it states still applies.
- Pick a Claude model and effort from `.agents/policies/models.yaml`. Keep `ultracode` and `fastMode` off.
- Do not copy uncommitted changes across worktrees.

## Worktrees

- Parallel agents never share a folder. Main checkouts stay on main and are only fetched/pulled; the control-plane main checkout holds the live shared skill and agents used by every worktree.
- Inside a thread, one writing subagent at a time; read-only subagents may share the worktree. Parallel work happens across threads, each in its own worktree.
- A thread cannot remove the folder it runs in. The PR thread deletes only the remote branch. `tools/prune-worktrees` removes settled worktrees and their local branches: dry run by default; `--apply` removes only clean worktrees whose branch has a merged PR with the same head (or, detached, is contained in origin's default branch and idle for 12 h), never the caller's own cwd, without `--force`/`-D`. The Orchestrator runs it at the start of each routing thread; the owner may run it any time.

## Subagents

- The Project Architect delegates to named `.claude/agents/*.md` profiles using the native Claude Agent tool. It does not read code, edit, build, test, commit, or reverse-engineer itself.
- Use only the roles needed for the issue. For driver work, reverse-engineer Apple behavior before the plan and pass the same durable RE note to Developer and Reviewer.
- Wait for every launched task before relying on its results. Architect writes the concise synthesis into the handoff.
- Workers do not spawn workers. Do not use another provider.

## Issue origin and PR linking

- Central repo issues are reserved for AI-discovered work and must name one or more target components. Human issue forms live in the component repos.
- For a single-target AI issue, the component PR body links and closes it with `Fixes ownback/Ryzentosh#N`. For a multi-target AI issue, use `Refs ownback/Ryzentosh#N`; the PR thread that merges last closes the issue. For a human issue in the same component repo, use `Fixes #N`.
- The PR Architect merges only after the owner has completed the stated human test, reviewed the PR, and explicitly approved. Order: `gh pr merge --squash` (never `--delete-branch`) → `git -C <repo main checkout> pull --ff-only` → `git push origin --delete <branch>` → settle. Never delete the PR.

## Durable state and context budget

- The live ledger is the T3 sidebar plus GitHub issues/PRs. Handoffs are issue/PR comments written from `.agents/templates/`.
- `.agents/state/threads.yaml` is a frozen historical record since ADR-0008; nobody updates it.
- Component `docs/LLMs/STATE.md` changes ride in the component PR (developer writes them; the PR thread resolves conflicts before merge). Control-plane `docs/LLMs/STATE.md` changes only through control-plane PRs.
- Never paste full logs, full code, full research reports, or prior thread transcripts into a new thread.
- At about 60% context, write a checkpoint to the handoff and continue in a fresh thread if more work remains.

## GitHub

- `gh` and the connected GitHub tools may be used for read-only inspection and the actions assigned to the current role.
- Component PRs must link to their source issue and include test/review evidence plus a human test checklist.
- The Orchestrator does not mutate PRs. The Architect's own GitHub actions are handoff comments, marking a PR ready, requesting owner review, and the approved merge plus remote-branch deletion; branches, commits, pushes, and draft PRs come from the developer.
