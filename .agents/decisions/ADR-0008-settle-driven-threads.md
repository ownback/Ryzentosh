# ADR-0008: Settle-driven short threads

- **Status:** Accepted (pending owner approval of this PR)
- **Date:** 2026-12-09
- **Amends:** ADR-0007 decisions 2, 5 and 6, and its consequences for `.agents/state/threads.yaml` and merging. Where this ADR and ADR-0007 differ, this ADR wins. Everything else in ADR-0007 still applies.

## Context

ADR-0007 split each task into fresh Issue and PR threads, but it kept the Root Orchestrator in the loop for launching PR threads, tracking state and merging. That made the Orchestrator a long-lived thread with a growing ledger. The owner treats the T3 sidebar as an inbox: every thread should finish its stage and settle, and the threads left in the sidebar should be exactly the ones that need the owner or are still working.

## Decision

1. **Rule: "Work until fixed and settled; keep conversations short for the sake of the context."** Each thread does one stage, finishes it, hands off in writing, and settles itself. An unsettled thread means one of two things: it **needs the owner** (its last message is one precise question or test request), or it is **still working**. A thread never sits idle and unsettled otherwise. When an issue is not actionable, the thread records why on the issue and then settles.
2. **Human-filed issue flow.** The owner files an issue in the component repo, then opens a new T3 thread in that component's project and sends the issue link. That thread is the Project Architect. It renames itself `<COMP>: Issue #N - <title>` (COMP is GPU, CPU, WIRELESS, PLATFORM, ACPI, EFI or POST) and runs the investigation pipeline (scouts, investigators and the reverse-engineer as relevant), waiting for every report. A subagent then creates the branch and draft PR. The Architect writes the handoff on the issue, launches a fresh top-level `<COMP>: PR #N - <title>` thread in the same component project on the PR branch (`t3_thread_launch`, `workspaceStrategy: worktree`), and settles itself. The PR thread (also a Project Architect) runs developer, then tester, then reviewer until the code is production-ready, and then asks the owner for review and a human test. If the owner denies, the pipeline loops: revise the plan if needed, then develop, test, review and ask again. After the owner's explicit approval, the PR thread merges into main itself (squash, never `--delete-branch`). The linked issue closes through its `Fixes` keyword. The PR thread then removes its worktree, deletes the branch once the worktree is gone, and settles itself.
3. **AI-filed issue flow.** AI-discovered issues live in `ownback/Ryzentosh` with one or more target components. The owner opens a new thread in `~/Projects/Ryzentosh` named `Ryzentosh Orchestrator` and sends the issue link. For each target component, the Orchestrator launches one `<COMP>: Issue #N - <title>` thread in that component's T3 project, where N is the central issue number and the PR keyword is `Fixes ownback/Ryzentosh#N`. It passes only the link and the target, then settles. From there the pipeline in (2) runs.
4. **The Root Orchestrator is lazy.** It only answers issue links: it identifies the target component(s), launches the Issue thread(s), and settles. It reads only issue metadata. It does no investigation, code, reports, state files, merges or fixes. Each link gets one short Orchestrator thread. If the target is missing or ambiguous, it asks the owner one question.
5. **Project Architects are lazy too: they only reason.** They read the issue, the handoffs and the subagent reports, then decide, plan and coordinate. They do not read the codebase, edit files, run builds or tests, do git branch or commit work, or reverse-engineer anything themselves. That work goes to subagents: `repo-scout` reads code, `developer` edits, commits, pushes and creates the draft PR, `tester` runs builds and tests, `reviewer` reviews, and `reverse-engineer` does RE. The Architect may also take these coordination actions: rename, launch and settle threads; write handoff comments on issues and PRs; mark a PR ready; request owner review; and merge after explicit owner approval.
6. **Worktrees: parallel agents never share a folder.** Every Issue and PR thread runs in its own T3 worktree (`workspaceStrategy: worktree`, one branch per thread), never in a repo's main checkout. Main checkouts stay on main and are only fetched or pulled. The control-plane main checkout holds the live shared skill and agents. Inside a thread, only one writing subagent (`developer`) works in the thread's worktree at a time; read-only subagents may share it. If two writers must run in parallel, the second one uses `isolation: worktree` (a temporary worktree, set in the subagent frontmatter or at launch). A developer merges its result, never by hand. A thread removes its worktree when it settles. A branch is deleted only after its worktree is removed.
7. **Control-plane research and registry work** (for example, scouting r/hackintosh and r/ryzentosh for prior-art repos for `~/Projects/Ryzentosh/repositories`) is an AI issue with target component `Ryzentosh (control plane)`. The Orchestrator launches a `Ryzentosh: Issue #N - <title>` thread in the control-plane T3 project, in a control-plane worktree. That thread is the Project Architect for the control plane. The Reddit rules stay unchanged: read-only, the logged-in T3 preview browser, at least 10 s per page, and back off on 429.
8. **Durable state replaces long threads.** The live ledger is the T3 sidebar plus GitHub issues and PRs. Handoffs are issue and PR comments written from `.agents/templates/`. `.agents/state/threads.yaml` is frozen as a historical record. The developer updates a component's `docs/LLMs/STATE.md` inside the PR that changes that component, and the PR thread resolves STATE conflicts before merging. The control-plane `docs/LLMs/STATE.md` is updated only by control-plane PRs.
9. **Models and effort** (`.agents/policies/models.yaml` and `.claude/agents/*.md` frontmatter):
   - root-orchestrator: haiku, low
   - project-architect: opus, high. Use xhigh for kernel, driver, GPU, hypervisor or ABI design, and for any re-plan after a failed human test. Use max only when the owner asks.
   - reverse-engineer: opus, xhigh
   - issue-investigator: sonnet, medium
   - repo-scout: haiku, low. scout-prior-art: haiku, medium. scout-web: haiku, medium.
   - developer: haiku/medium for docs-only work; sonnet/high for standard work (the frontmatter default); opus/high for kernel, driver or ABI code
   - tester: sonnet, medium
   - reviewer: fable, high (xhigh for kernel or driver code). Its model must differ from the developer's; use opus if the developer used fable.
   - license-auditor: sonnet, medium
   - ultracode is off everywhere, because it fans out many agents and breaks the small-context rule. fastMode is off.
10. **Claude Code features.**
    - `/advisor`: `.claude/settings.json` sets `"advisorModel": "opus"`. Subagents inherit it subject to a pairing check: the advisor must rank at or above the caller, and sessions where it ranks lower run without it. This is experimental. If plan usage spikes, disable it with `/advisor off` or by removing the key.
    - `/goal`: every thread launch prompt (Orchestrator to Issue thread, Issue thread to PR thread) starts with a `/goal <done condition>` line. `/goal` is session-scoped and needs hooks enabled. If a host does not parse it, the rule still applies.

## Consequences

- The sidebar shows only threads that need the owner or are working. Everything else is settled.
- The Orchestrator keeps no ledger and writes no files. Its threads are short, one per link.
- Merging moves from the Orchestrator to the PR thread, and only after explicit owner approval. Nothing merges without that approval.
- Architects stay small-context: subagent reports and handoffs come in, decisions and briefs go out.
- Each thread needs its own worktree. Settling includes removing that worktree; the branch goes only after the worktree is gone.
- `threads.yaml` stops changing. Open-PR resume notes recorded there under ADR-0007 stay readable as history. New PR threads resume from the handoff on the issue or PR.
- **EFI lock:** the lock is held by the session doing the staging. In practice this is the tester or developer of an EFI (or other) PR thread, using `tools/efi-lock` and `tools/efi-stage` from the control-plane main checkout. Every other ESP guard stays exactly as strict. See `efi-and-boot.md`. The PreToolUse hook is unchanged and still lets only a main-checkout session write ESP paths directly.

## Workflow references

`.agents/skills/ryzentosh/SKILL.md`, `references/{roles,pipeline,t3-workflow}.md`, `.agents/templates/`.
