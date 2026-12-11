# T3 threads and GitHub

Authority: ADR-0008 (amends ADR-0007), amended by ADR-0009 (issue first, then PR). Rule: **"Work until fixed and settled; keep conversations short for the sake of the context."**

## The sidebar is an inbox

- Every thread does one stage, finishes it, hands off in writing, and settles itself.
- An unsettled thread means **needs the owner** (its last message is one precise question or test request) or **still working**. No other thread stays unsettled.
- When a human answer is required, end with that one question and wait. When the answer comes, continue in the same thread if it is still short, or launch a fresh thread from the written handoff.
- Settle only work that is finished, not actionable (reason recorded on the issue), or handed off. Never settle an unresolved PR, human test, or owner question just to tidy the sidebar.

## Owner attention

ADR-0010 (#78):
- The T3 sidebar is the only attention channel: Settle, Snooze and thread groups. An unsettled thread needs the owner or is still working.
- T3 Workflows `ask(...)` gates are Labs/beta: trial only, not part of the pipeline.
- Notification hooks: none installed. If one is ever added, limit its matcher to `permission_prompt|agent_needs_input`. It is not verified to fire inside T3 (bypass mode skips permission prompts), so it stays disabled.

## Thread names

| Thread | Name | T3 project | Started by |
|---|---|---|---|
| Routing | `Ryzentosh Orchestrator` | control plane, main checkout | owner (one per link) |
| Issue | `<COMP>: Issue #N - <title>` | the component's project | owner (human issue) or Orchestrator (AI issue) |
| PR | `<COMP>: PR (Issue #N) - <title>` until the PR exists, then `<COMP>: PR #M - <title>` | same project as the Issue thread | the Issue Architect itself (an existing PR link: the Orchestrator, on that PR's branch) |

COMP is GPU, CPU, WIRELESS, PLATFORM, ACPI, EFI, POST, or `Ryzentosh` for the control plane. For AI issues, N in the Issue thread name is the central `ownback/Ryzentosh` issue number. An owner-opened thread renames itself to the right name first. A thread that finds itself in a repo's main checkout relaunches the same task as a new thread with `workspaceStrategy: worktree` in the same project, passes the link, and settles.

## Flows

- **Human-filed issue:** owner files it in the component repo → owner opens a new thread in that component's T3 project and sends the link → the thread renames itself `<COMP>: Issue #N - <title>` and runs as Issue Architect → the Architect gathers information only (no branch, commit or PR), writes the handoff on the issue, launches `<COMP>: PR (Issue #N) - <title>` itself, and settles → in the PR thread a developer makes the first commit, pushes and opens the draft PR, and the PR Architect renames the thread `<COMP>: PR #M - <title>` and runs developer → tester → reviewer, asks the owner for review/human test, loops on denial, and after explicit approval merges, fast-forwards the main checkout, deletes the remote branch, and settles last.
- **AI-filed issue:** filed in `ownback/Ryzentosh` with one or more target components → owner opens a `Ryzentosh Orchestrator` thread in `~/Projects/Ryzentosh` and sends the link → the Orchestrator launches one Issue thread per target (link + target only) and settles → the same pipeline runs. Single target: the PR uses `Fixes ownback/Ryzentosh#N`. Several targets: each PR uses `Refs ownback/Ryzentosh#N`, and each PR thread, after merging, closes the issue only when every target has a merged PR (see below).
- **Other links sent to the Orchestrator:** a component-repo issue link → it launches that component's Issue thread and settles; a PR link → it launches a `<COMP>: PR #M - <title>` thread on that PR's branch and settles; anything else → one owner question.
- **Control-plane research/registry work:** an AI issue with target `Ryzentosh (control plane)`. The Orchestrator launches `Ryzentosh: Issue #N - <title>` in the control-plane T3 project, in a control-plane worktree; that thread is the control-plane Architect. Reddit stays read-only via the logged-in T3 preview browser, at least 10 s per page, backing off (10 minutes) on HTTP 429.

## Launch details

- Project IDs and canonical component paths are in `.agents/registry/projects.yaml`.
- Use `t3_thread_launch` with `workspaceStrategy: worktree` for every Issue and PR thread: one worktree and one branch per thread, never a repo's main checkout. The PR thread launched by an Issue Architect (no PR yet) uses `baseRef: origin/main`, `startFromOrigin: true` and an explicit new `branch` `fix/<N>-<slug>` or `feat/<N>-<slug>`, never the Issue worktree's own branch, because git checks a branch out in only one worktree. A PR thread launched for an existing PR link attaches to that PR's branch.
- Every launch prompt **starts with a `/goal <done condition>` line**, then gives the issue or PR URL, target repo, stage, and a compact list of what to read. Templates:
  - Issue thread: `/goal The PR thread for this issue is launched with a written handoff (or a not-actionable report is on the issue) and this thread is settled, or one precise owner question is pending.`
  - PR thread: `/goal The PR is merged after explicit owner approval, the main checkout is fast-forwarded, the remote branch is deleted and this thread is settled, or one precise owner question/test request is pending.`
- **Bounded goals:** goals for long developer/tester loops say `… or stop after N turns` (N from the plan, default 40). After N turns the handoff is written and one owner question is pending. `CLAUDE_CODE_GOAL_CHECKIN_MINUTES` (default 30) is a process environment variable (the T3 provider's environment, or the shell T3 starts from). A launch prompt cannot set it, so it is per T3 session, not per goal, and changing it is an owner step. At 0 it turns off both idle check-ins and automatic retries. Leave the default. (T3: not verified.)
- `/goal` is session-scoped and needs hooks enabled. If a host does not parse it, the rule it states still applies.
- **PushNotification rule (ADR-0009):** a `/goal` done condition never depends on a successful PushNotification or ping (T3 threads without Remote Control cannot meet it, and the thread loops). If a ping belongs in the condition, word it "a PushNotification (or `tools/ping`) was attempted". Report a push failure once; never retry it in a loop. None of the templates above carries a success-dependent ping.
- Pick a Claude model and effort from `.agents/policies/models.yaml`. Keep `ultracode` and `fastMode` off.
- Do not copy uncommitted changes across worktrees.

## Worktrees

- Parallel agents never share a folder. Main checkouts stay on main and are only fetched/pulled; the control-plane main checkout holds the live shared skill and agents used by every worktree.
- Inside a thread, one writing subagent at a time; read-only subagents may share the worktree. Parallel work happens across threads, each in its own worktree.
- A thread cannot remove the folder it runs in. The PR thread deletes only the remote branch. Every Issue and PR thread runs `tools/prune-worktrees --mark-settled` inside its worktree just before settling. `tools/prune-worktrees --apply` removes only worktrees that carry a settled marker (written by `tools/prune-worktrees --mark-settled` inside the worktree at close-out), are clean, have no running process with its cwd inside, and are not a main checkout or the caller's cwd. It never forces, deletes the local branch only by compare-and-swap on the merged PR's head (`git update-ref -d`), or, for a PR-less branch with no upstream and no commits beyond `origin/main` (an Issue thread's orphan branch), by compare-and-swap on the marker's HEAD, and keeps and reports any other branch (a PR-less branch whose upstream is set, even to `origin/main`, is kept; `main`, the default branch and a branch checked out in another worktree are never deleted). Unmarked worktrees are never touched (`--list-unmarked` lists them for the owner). The Orchestrator runs `--apply --quiet` at the start of each routing thread; the owner may run it any time.

## Subagents

- The Project Architect delegates to named `.claude/agents/*.md` profiles using the native Claude Agent tool. It does not read code, edit, build, test, commit, or reverse-engineer itself.
- Use only the roles needed for the issue. For driver work, reverse-engineer Apple behavior before the plan and pass the same durable RE note to Developer and Reviewer. Issue-stage agents write no files in the Issue worktree; durable evidence (including RE findings) goes in the issue comment/handoff.
- Wait for every launched task before relying on its results. Architect writes the concise synthesis into the handoff.
- Workers do not spawn workers. Do not use another provider.

## Issue origin and PR linking

- Central repo issues are reserved for AI-discovered work and must name one or more target components. Human issue forms live in the component repos.
- For a single-target AI issue, the component PR body links and closes it with `Fixes ownback/Ryzentosh#N`. For a multi-target AI issue, use `Refs ownback/Ryzentosh#N`. For a human issue in the same component repo, use `Fixes #N`.
- The PR Architect merges only after the owner has completed the stated human test, reviewed the PR, and explicitly approved. Close-out in this order: (1) `gh pr merge --squash` (never `--delete-branch`); (2) `git -C <repo main checkout> pull --ff-only` (for a control-plane PR that is `~/Projects/Ryzentosh`, so the live skill, agents and hooks update; if the PR touches `tools/efi-*` or `.claude/hooks/`, also pull **both** Mac clones (dev and daily) with the safe procedure in `t3-workflow.md`); (3) for a multi-target AI issue, close the central issue only when every target has a merged PR, otherwise comment which targets remain; (4) `git push origin --delete <branch>` (remote only); (5) `tools/prune-worktrees --mark-settled` inside the thread's worktree; (6) settle, as the last action. Never delete the PR.

## Close-out details

- **Multi-target central issue.** After merging, read the targets from the issue (`gh issue view N -R ownback/Ryzentosh --json body,labels`, the "Target component(s)" field) and, per target repo, look for a merged PR that references it (`gh pr list -R ownback/Ryzentosh-<X> --state merged --search "ownback/Ryzentosh#N in:body"`; the control plane: `-R ownback/Ryzentosh`). If every target has one, `gh issue close N -R ownback/Ryzentosh --comment "<merged PRs>"`; otherwise `gh issue comment` naming the targets that remain. Re-closing an already closed issue is harmless.
- **Both Mac clones (dev and daily).** The Ryzentosh Mac has two macOS installs, and each has its own control-plane clone with its own local lock (ADR-0011). When the merged PR touches `tools/efi-*` or `.claude/hooks/`, update **both**, because a rollback may have to run from either one. Over the documented ssh route the booted install's clone is reachable: `ssh ryzentosh-mac 'cd ~/Projects/Ryzentosh && git status --short && git pull --ff-only'`. The other install's clone cannot be reached while that install is not booted: record that it is behind on the PR, and pull it the next time that install runs (the daily runbook's sync step does `git pull --ff-only` first; the PR's rollout step in its handoff names it). Live EFI state lives in the untracked `.agents/state/local/`, so a pull does not touch it. **Rollout of ADR-0011, in this order:** (1) the dev clone adopts or releases its own lock first: after the pull, if it holds a lock taken before the ESP marker existed, run `tools/efi-lock acquire --pr <that PR> --reason <...>` only if this clone staged that PR and it is still in use (rollback refuses without a marker), otherwise release it; (2) the daily clone's stale PR #25 lock is released, after the owner confirms, before any daily use of `efi-lock` or `efi-stage`. The daily clone never adopts #25. If a pull refuses (local changes in a file the merge changes, or a diverged branch) or the Mac is off, do not stash, reset, or force: end with one owner request instead.
- **Mark settled** (`tools/prune-worktrees --mark-settled`, inside the worktree) is the step just before the settle call. It records the branch, the HEAD, the merged PR's head (if any) and `no_pr` (true only when `gh` says the branch has no PR) for the later compare-and-swap branch delete. A PR-less branch whose upstream is set (even to `origin/main`) is kept; `main`, the default branch and any branch still checked out in another worktree are never deleted.

## Durable state and context budget

- The live ledger is the T3 sidebar plus GitHub issues/PRs. Handoffs are issue/PR comments written from `.agents/templates/`.
- `.agents/state/threads.yaml` is a frozen historical record since ADR-0008; nobody updates it.
- Component `docs/LLMs/STATE.md` changes ride in the component PR (developer writes them; the PR thread resolves conflicts before merge). Control-plane `docs/LLMs/STATE.md` changes only through control-plane PRs.
- Read code graph-first, then by line range, and keep the call budget (see Keep context small in SKILL.md); briefs carry `file:line` anchors.
- Never paste full logs, full code, full research reports, or prior thread transcripts into a new thread.
- At about 60% context, write a checkpoint to the handoff and continue in a fresh thread if more work remains.
- **Context budget:** CLAUDE.md stays under 200 lines (Claude Code memory docs) and SKILL.md under 500 (skills docs); `tests/docs/test_doc_limits.py` checks both. Detail lives in on-demand references. Skills unrelated to Ryzentosh are reduced to name-only via `skillOverrides` in `.claude/settings.json`. (T3: verified in a fresh headless session in a worktree; applies to control-plane threads only; component repos' settings have no overrides yet.) Plugin skills (paradev:, anthropic-skills:, humanizer:, pr-review-toolkit:) are not covered by it; disabling them is an owner step at user scope (`/plugin`).
- **Measure (owner step):** monthly, the owner runs `/usage` (attribution by skill, subagent, plugin and MCP; the prompt-cache line) and `/insights`. No agent runs `/usage` or `/insights`, and no thread lives a month. `/insights` writes `~/.claude/usage-data/report.html`; that output stays local and never goes into commits or issues verbatim. (T3: not verified.)
- **Cold cache:** after a pause of more than an hour (the longest cache TTL), a thread that is already long writes its handoff and continues in a fresh thread; a short thread simply continues. A PR thread relaunches on the same branch: after the developer has committed and pushed, the old thread detaches its worktree (`git switch --detach origin/main`), then launches the new PR thread on that branch.
- **Agent `memory:` is not enabled.** Tested 2026-12-10 (#78): `memory: local` works, but its directory is per worktree and `tools/prune-worktrees` deletes it at settle, so it is disabled. It adds Read/Write/Edit to a profile; never use `project` scope. If it is enabled later, MEMORY.md index lines say when to read each file.
- **Subagent cache TTL:** keep the 5-minute default and do not set `subagentPromptCacheTtl` globally. A 1h TTL (`experimental: { cacheTtl: 1h }` in a subagent's frontmatter) is only for long reviews and is not enabled yet. (T3: not enabled, not verified.)

## GitHub

- `gh` and the connected GitHub tools may be used for read-only inspection and the actions assigned to the current role.
- Component PRs must link to their source issue and include test/review evidence plus a human test checklist.
- The Orchestrator does not mutate PRs. The Architect's own GitHub actions are handoff comments, marking a PR ready, requesting owner review, and the approved merge plus remote-branch deletion; branches are created by T3 at PR-thread launch; commits, pushes, and draft PRs come from the developer in the PR thread, never in the Issue stage.
