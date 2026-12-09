# Issue-to-PR pipeline

Authority: ADR-0008 (amends ADR-0007). Rule: **"Work until fixed and settled; keep conversations short for the sake of the context."**

## Tracking rules

- AI-discovered work is tracked in `ownback/Ryzentosh`, with one or more target components (including `Ryzentosh (control plane)`). Human-created reports and feature requests stay in the corresponding component repo.
- Every implementation PR is opened in the repo that owns the code. A PR for single-target central AI work uses `Fixes ownback/Ryzentosh#N`. For a multi-target AI issue each PR uses `Refs ownback/Ryzentosh#N`, and the PR thread that merges last closes the issue (or uses `Fixes` in its PR). A PR for a human component issue uses `Fixes #N`.
- The live ledger is the T3 sidebar plus GitHub issues/PRs. `.agents/state/threads.yaml` is frozen history.

## Lifecycle

| Stage | Owner | Required output |
|---|---|---|
| 1. Route (AI issues, or any link sent to the Orchestrator) | Root Orchestrator | `tools/prune-worktrees --apply` first. One `<COMP>: Issue #N - <title>` thread per target component (component issue link: that component's Issue thread; PR link: a `<COMP>: PR #N` thread on the PR's branch), launched with the link, the target, and a `/goal` line; then the Orchestrator settles. Missing/ambiguous target or other input: one owner question. Human issues normally skip this stage: the owner opens the Issue thread directly. |
| 2. Investigate | Issue Architect + selected investigators | Reproduction/evidence, relevant code paths, prior art, Apple behavior where relevant, unknowns. Architect waits for every launched task. |
| 3. Decide and plan | Issue Architect | Actionability decision, parity target, acceptance criteria, risk, implementation plan, and test matrix. Driver work requires Apple RE before this stage. Not actionable: reason on the issue, settle. |
| 4. Prepare PR | Developer (briefed by Issue Architect) | `fix/<issue>-<slug>` or `feat/<issue>-<slug>` branch pushed, draft PR with the `Fixes` (or multi-target `Refs`) link, then the Issue worktree switched off that branch (detached at `origin/main`) so the PR thread can check it out. |
| 5. Hand off and launch PR thread | Issue Architect | Handoff comment on the issue; fresh `<COMP>: PR #N - <title>` thread launched by the Issue Architect (same T3 project, `workspaceStrategy: worktree`, PR branch, `/goal` first line); Issue thread settles. No transcript is passed. |
| 6. Implement | Developer | Smallest coherent change within the plan; update docs, provenance, and the component `docs/LLMs/STATE.md` touched by the implementation. |
| 7. Verify | Tester | Build/test results against every acceptance criterion, with commands, outputs, and failures. Re-run after code changes. |
| 8. Review | Reviewer | Read-only findings on correctness risks, plan/Apple evidence conformance, maintainability, and code clarity. Findings have severity, file/line, and a failure scenario. Tips are non-blocking unless tied to a concrete defect or requirement. |
| 9. Human gate | Owner (asked by PR Architect) | PR marked ready; one precise review/test request as the thread's last message; observed results and explicit approval or denial. Denial loops back to stage 3 or 6 as needed. |
| 10. Merge and settle | PR Architect | Only after explicit owner approval, in order: STATE conflicts resolved (developer); `gh pr merge --squash` (never `--delete-branch`); `git -C <repo main checkout> pull --ff-only` (control-plane PR: `~/Projects/Ryzentosh`, so the live skill/agents/hooks update); `git push origin --delete <branch>` (remote only); settle as the last action. Linked issue closes via `Fixes` (multi-target: the last-merging PR thread closes it). Local worktree and branch: `tools/prune-worktrees` later. |

## Investigator selection

- `repo-scout`: always for code changes; identify only the affected files, interfaces, tests, and current project docs.
- `issue-investigator`: bug reports and regressions that can be reproduced or have logs to inspect.
- `scout-prior-art`: implementation work when relevant projects exist under `~/Projects/Ryzentosh/repositories/`.
- `scout-web`: only when current upstream, standards, documentation, or external reports are relevant.
- `reverse-engineer`: mandatory before planning a driver change involving Apple behavior, Apple-owned interfaces, or parity with an Apple driver. It records facts from the matching OS/KDK build, not copied code.
- `license-auditor`: only when third-party code, firmware, or dependencies are added or changed.

Investigators run concurrently only when their questions are independent. Workers never fan out further. Architect waits for all selected reports before deciding.

## Failure loops

- Tester failure → send the exact failure and reproduction to Developer. If it disproves the plan, Architect revises the plan first.
- Blocking review finding → Architect decides whether the design changes; Developer makes scoped fixes; Tester reruns affected checks; Reviewer rechecks the delta.
- Style suggestion without a defect, acceptance gap, or maintainability cost is optional and does not block.
- Human test failure or owner denial → preserve observations/logs, revise the plan if needed (Architect at xhigh effort), then repeat development, verification, review, and the owner request.

## Required durable handoffs

Issue thread handoff (issue comment, `.agents/templates/issue-handoff.md`): issue URL, target repo, observed behavior, evidence, root cause or unknowns, parity target, Apple RE note (for driver work), acceptance criteria, proposed plan, risks, and open questions.

PR thread handoff (PR comment, `.agents/templates/pr-handoff.md`): issue and PR URLs, branch, approved plan, acceptance criteria, test matrix, links to relevant source/RE notes, current test/review state, and the next action. Keep it short; link detailed artifacts.

Human test request: machine/app setup, exact steps and duration, expected result, metrics/logs to capture, pass/fail criteria, and rollback steps if relevant.

## Pull request body

```markdown
## Issue
<!-- central AI issue or component human issue -->

## Plan and acceptance criteria

## Apple reference evidence
<!-- RE note/build/symbol; not applicable for non-Apple behavior -->

## Tests and build

## Human test checklist

## Risk and rollback

## Provenance

## Models used
<!-- model/effort per Architect, Developer, Tester, Reviewer, and research stage -->
```

## Definition of done

- Every acceptance criterion passes in the Tester report.
- Reviewer has no blocking findings.
- Native behavior is supported by evidence; no workaround is added to shipped code.
- Required docs, tests, provenance, and Apple RE notes are linked from the PR.
- Owner's human test and GitHub review pass; owner explicitly approves.
- The PR Architect merges (squash), fast-forwards the main checkout, deletes the remote branch, and settles last; the linked issue closes (multi-target: when the last PR merges); the PR remains; `tools/prune-worktrees` later removes the local worktree and branch.
- No thread is left idle and unsettled: every remaining thread is either working or ends with one precise owner question/test request.
