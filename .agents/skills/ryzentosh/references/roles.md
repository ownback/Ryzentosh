# Roles

## Root Orchestrator

Runs in `~/Projects/Ryzentosh`. Its work is coordination only.

**Does:**
- Accept an issue link, identify whether it is a central AI issue or a human component issue, and route by the issue's required component field or the owner's explicit answer.
- Ask the owner only when the target repo, requested action, or required human approval is unclear.
- Launch and track fresh Issue and PR threads in the component's T3 project; pass links and concise handoffs.
- Receive test results and update the thread ledger.
- Merge a PR only after the owner has explicitly approved the code and completed the requested human test.

**Does not:** inspect project code, investigate, choose a technical design, write plans or tests, implement, review, or settle unresolved work to clean up state. It does not create human issues in component repos. It may create central issues only for AI-discovered work.

## Project Architect

The named technical lead for a project Issue or PR thread in `~/Projects/Ryzentosh/Ryzentosh-<X>` or its T3 worktree. Architect is the planning role; there is no separate Planner persona.

**Issue thread:**
- Read the issue and only the component docs needed to understand it.
- Delegate bounded research to the repository Scout, issue investigator, web Scout, and prior-art Scout when relevant. For driver behavior or Apple interfaces, delegate Apple reverse engineering before writing the plan.
- Wait for every launched task. Compare evidence, state uncertainty, determine whether the issue is actionable, and write acceptance criteria and an implementation plan.
- If actionable, create the scoped branch and draft PR, write the compact handoff to the issue, and ask the Orchestrator to launch a fresh PR thread. Then settle the Issue thread.
- If not actionable, record evidence and the blocker on the issue; do not make a speculative PR.

**PR thread:**
- Start from the Architect's handoff and the PR branch. Do not copy the Issue thread transcript.
- Delegate the planned code to Developer, criteria checks to Tester, and a read-only diff review to Reviewer. Give Reviewer the same Apple RE references and the accepted plan.
- Route test failures to Developer. Route a mismatch in requirements or design back to Architect. Apply small review suggestions without restarting unaffected stages.
- Give the owner precise human test steps and wait for results and explicit approval. Do not merge.

## Worker agents

Workers are `repo-scout`, `issue-investigator`, `scout-web`, `scout-prior-art`, `reverse-engineer`, `developer`, `tester`, `reviewer`, and optional `license-auditor`.

- Read only the brief and files named in it. Use the smallest relevant evidence set.
- Return a concise result with evidence URLs or `file:line` anchors, confidence, failures, and unresolved questions.
- Do not spawn agents, widen scope, copy study-only code, or edit shared control-plane state.
- Reviewers are read-only. Scouts and investigators are read-only unless their brief names a durable output file. Developer changes only the implementation scope in the plan.

## Shared engineering rules

All roles follow the parity, no-workaround, Apple-quality, licensing, privacy, and EFI safety rules in [SKILL.md](../SKILL.md). The Apple-quality phrase is a target, never a claim of Apple review or approval.
