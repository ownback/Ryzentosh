# T3 Code + GitHub workflow

Verified 2026-11-27 in T3 Code (Claude provider, Claude Code 2.1.328). T3 MCP tools are deferred, so load them with `ToolSearch` (`select:mcp__t3-code__<name>`) before calling.

## Threads

- **Every repo is a T3 project.** Threads bind to a T3 `projectId`, not a path. The ids are in `.agents/registry/projects.yaml` (`t3_project_id`). The control plane is `mcp:8db380eb-08e8-4196-a739-2e9eec22a4b9` (Dell T3). **A Project Lead is always a top-level `t3_thread_launch` thread in its own repo's project, never a `delegate_task` child of the Orchestrator** (owner, 2026-12-07). Before launching, file the scoped issue in `ownback/Ryzentosh` and put its URL in the opening message. If the work to continue isn't merged, launch from `baseRef: origin/<branch>`. A new repo also gets `t3_project_create` (workspaceRoot `~/Projects/Ryzentosh/Ryzentosh-<X>`), and its id is recorded.
- **New project thread** (Orchestrator only): `t3_thread_launch` (or `create_threads` for several) with `projectId`, a `title` like `dGPU #14: DP link training`, `workspaceStrategy: {type: "worktree", baseRef: "origin/main", startFromOrigin: true, branch: "<type>/<issue#>-<slug>"}`, `runtimeMode: "full-access"`, and
  `modelSelection: {instanceId: "claudeAgent", model: "claude-opus-5-5", options: [{id: "effort", value: "xhigh"}, {id: "ultracode", value: false}, {id: "fastMode", value: false}]}`
  with the values taken from models.yaml. Available models: `claude-opus-5-5`, `claude-fable-5-2`, `claude-sonnet-5-5`, `claude-haiku-5-5`. Effort: `low|medium|high|xhigh|max|ultrathink`. The opening `message` starts with "Run /ryzentosh first." and includes the issue/PR URL and the acceptance criteria. Record the thread in `.agents/state/threads.yaml` (thread id, link, repo, issue, branch, PR, model, effort, status).
- **Inter-thread messages are allowed:** `t3_thread_send` (message another thread), `t3_thread_read` (read its messages; required before answering about a thread), `t3_thread_wait`. Leads message the Orchestrator with test requests ("artifact X at path Y, sha256 Z, please test boot") and blockers. The Orchestrator messages Leads with boot reports.
- **Subagents inside a thread:** the native `Agent` tool with `.claude/agents/*` types, for same-provider work. Use `delegate_task` for a separate checkout, other settings, or another provider; call `orchestrator_capabilities` once per thread before the first `delegate_task`. Don't poll delegates. Follow the `next` hint they return.
- **Settle** finished threads with `t3_thread_organize`. Delete nothing without recording it in threads.yaml.

## GitHub

- `gh` is authenticated as the owner (repo + workflow scopes). Repos: `ownback/Ryzentosh` (control plane) and `ownback/Ryzentosh-<X>`.
- Every PR you create or push to: call `link_pull_request` with its URL. Use `watch_pull_request` only when asked to babysit or when a merge waits on checks. Unwatch before handing back.
- Branch names: `<type>/<issue#>-<slug>` (e.g. `fix/12-dp-link-training`). Commits are small and imperative, and end with the attribution line from the session's system reminder.
- Merge: merge with squash and **never** `--delete-branch`; delete the branch only after the Lead's thread is settled and its worktree removed (deleting it earlier breaks the Lead's T3 worktree). Close linked issues via `Fixes #N`.

## Pinging the owner

Use the `PushNotification` tool (T3 push to the owner's desktop and phone). One line: what you need, why, and what happens if they don't respond. Examples: "Power-cycle please, candidate EFI for dGPU#14 hung at boot", "Bridge task 0003 ready, boot Omarchy". Never ping for something an agent can do. `tools/ping` is a fallback that shows a macOS notification and appends to `logs-local/pings.log`, for scripts that can't call tools.

## Visuals

For a chart or diagram, use `html_preview` + `html_render`. Don't start servers. Image files for GitHub go in the repo's `docs/`.
