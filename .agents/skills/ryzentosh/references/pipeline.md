# Issue-to-PR pipeline

Authority: ADR-0008 (amends ADR-0007), amended by ADR-0009 (issue first, then PR). Rule: **"Work until fixed and settled; keep conversations short for the sake of the context."**

## Tracking rules

- AI-discovered work is tracked in `ownback/Ryzentosh`, with one or more target components (including `Ryzentosh (control plane)`). Human-created reports and feature requests stay in the corresponding component repo.
- Every implementation PR is opened in the repo that owns the code. A PR for single-target central AI work uses `Fixes ownback/Ryzentosh#N`. For a multi-target AI issue each PR uses `Refs ownback/Ryzentosh#N`; after merging, the PR thread closes the issue only when every target has a merged PR, otherwise it comments which targets remain. A PR for a human component issue uses `Fixes #N`.
- The live ledger is the T3 sidebar plus GitHub issues/PRs. `.agents/state/threads.yaml` is frozen history.

## Lifecycle

| Stage | Owner | Required output |
|---|---|---|
| 1. Route (AI issues, or any link sent to the Orchestrator) | Root Orchestrator | `tools/prune-worktrees --apply --quiet` first. One `<COMP>: Issue #N - <title>` thread per target component (component issue link: that component's Issue thread; PR link: a `<COMP>: PR #M` thread on the PR's branch), launched with the link, the target, and a `/goal` line; then the Orchestrator settles. Missing/ambiguous target or other input: one owner question. Human issues normally skip this stage: the owner opens the Issue thread directly. |
| 2. Investigate | Issue Architect + selected investigators | Reproduction/evidence, relevant code paths, prior art, Apple behavior where relevant, unknowns. Architect waits for every launched task. |
| 3. Decide and plan | Issue Architect | Actionability decision, parity target, acceptance criteria, risk, implementation plan, and test matrix. Driver work requires Apple RE before this stage. Not actionable: reason on the issue, settle. |
| 4. Issue handoff | Issue Architect | Handoff written on the issue (`.agents/templates/issue-handoff.md`). No branch, commit, push or PR exists yet: the Issue stage only gathers information. |
| 5. Launch PR thread | Issue Architect | Fresh `<COMP>: PR (Issue #N) - <title>` thread launched by the Issue Architect (same T3 project, `workspaceStrategy: worktree`, `baseRef: origin/main`, `startFromOrigin: true`, a new `fix/<N>-<slug>` or `feat/<N>-<slug>` branch that is not the Issue worktree's, `/goal` first line); `tools/prune-worktrees --mark-settled`; Issue thread settles. No transcript is passed. |
| 6. Implement | Developer | First commit, push and draft PR with the `Fixes` (or multi-target `Refs`) link (the PR Architect then renames the thread `<COMP>: PR #M - <title>`); smallest coherent change within the plan; update docs, provenance, and the component `docs/LLMs/STATE.md` touched by the implementation. |
| 7. Verify | Tester | Build/test results against every acceptance criterion, with commands, outputs, and failures. Re-run after code changes. |
| 8. Review | Reviewer | Read-only findings on correctness risks, plan/Apple evidence conformance, maintainability, and code clarity. Findings have severity, file/line, and a failure scenario. Tips are non-blocking unless tied to a concrete defect or requirement. |
| 9. Human gate | Owner (asked by PR Architect) | PR marked ready; one precise review/test request as the thread's last message; observed results and explicit approval or denial. Denial loops back to stage 3 or 6 as needed. |
| 10. Merge and settle | PR Architect | Only after explicit owner approval, with STATE conflicts already resolved by the developer, in this order: (1) `gh pr merge --squash` (never `--delete-branch`); (2) `git -C <repo main checkout> pull --ff-only` (for a control-plane PR that is `~/Projects/Ryzentosh`, so the live skill, agents and hooks update; if the PR touches `tools/efi-*` or `.claude/hooks/`, also pull **both** Mac clones (dev and daily) with the safe procedure in `t3-workflow.md`); (3) for a multi-target AI issue, close the central issue only when every target has a merged PR, otherwise comment which targets remain; (4) `git push origin --delete <branch>` (remote only); (5) `tools/prune-worktrees --mark-settled` inside the thread's worktree; (6) settle, as the last action. |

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
- Developer↔reviewer rounds are capped at 2. If blocking findings are still open after the second round, the Architect decides: revise the plan, overrule in writing in the PR handoff and name it in the owner request, or ask the owner. Non-blocking style suggestions do not count as a round.
- Human test failure or owner denial → preserve observations/logs, revise the plan if needed (Architect at xhigh effort), then repeat development, verification, review, and the owner request.

## Review tools

- The `reviewer` agent reviews blind: rubric first, then the diff (see its profile). Process rule, not measured here.
- `/code-review` may be a second pass after the `reviewer` agent; it reads the root `REVIEW.md` from origin's default branch. Never use `--fix`. Use `--comment` only with the owner's explicit approval (it posts under the owner's GitHub account). (T3: not verified; REVIEW.md takes effect after merge.)

## Delegation

- Keep the number of agents small: batch small, known-target reads and edits into one subagent task; split work across agents only when it is reading-heavy or large.
- Standard code with tests: an opus `developer` writes the failing tests first; that task ends with one test run that shows the expected failure. Then a sonnet `developer` implements against them.
- Kernel, driver and ABI code stays opus for both steps (`models.yaml`, `developer.md`). Haiku implements only docs, never code or `tools/`.
- One writing subagent at a time. The reviewer model still differs from the developer model.
- Delegation and tests-first are process rules, not measured here.

## Mistakes become checks

- When an agent breaks the same invariant twice, replace the reminder with a test, lint or hook. Do not add more prose.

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
- Reviewer has no open blocking findings, or each one is overruled in writing as above.
- Native behavior is supported by evidence; no workaround is added to shipped code.
- Required docs, tests, provenance, and Apple RE notes are linked from the PR.
- Owner's human test and GitHub review pass; owner explicitly approves.
- The PR Architect merges (squash), fast-forwards the main checkout (and both Mac clones, dev and daily, when EFI tools or hooks changed), closes or comments on a multi-target central issue, deletes the remote branch, marks its worktree settled, and settles last; the PR remains; `tools/prune-worktrees` later removes the marked worktree and its branch.
- No thread is left idle and unsettled: every remaining thread is either working or ends with one precise owner question/test request.
