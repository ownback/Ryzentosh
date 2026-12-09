# Issue-to-PR pipeline

## Tracking rules

- AI-discovered work is tracked in `ownback/Ryzentosh`, with a required `target component` field. Human-created reports and feature requests stay in the corresponding component repo.
- Every implementation PR is opened in the repo that owns the code. A PR for central AI work uses `Fixes ownback/Ryzentosh#N`; a PR for a human component issue uses `Fixes #N`.
- Preserve existing issues and PRs. Migrate an existing issue only after its origin is established; ask the owner about ambiguous history.

## Lifecycle

| Stage | Owner | Required output |
|---|---|---|
| 1. Route | Root Orchestrator | Target repo and Issue thread link. If target is missing or ambiguous, ask the owner. |
| 2. Investigate | Project Architect + selected investigators | Reproduction/evidence, relevant code paths, prior art, Apple behavior where relevant, unknowns. Architect waits for every launched task. |
| 3. Decide and plan | Project Architect | Actionability decision, parity target, acceptance criteria, risk, implementation plan, and test matrix. Driver work requires Apple RE before this stage. |
| 4. Prepare PR | Project Architect | `fix/<issue>-<slug>` or `feat/<issue>-<slug>` branch, draft PR with issue link, and durable handoff. |
| 5. Reset context | Root Orchestrator | Fresh `Project: PR #N - title` thread on the PR branch. Pass the handoff, issue/PR links, plan, acceptance criteria, test matrix, and Apple RE references; do not pass transcript history. |
| 6. Implement | Developer | Smallest coherent change within the plan; update docs and provenance touched by the implementation. |
| 7. Verify | Tester | Build/test results against every acceptance criterion, with commands, outputs, and failures. Re-run after code changes. |
| 8. Review | Reviewer | Read-only findings on correctness risks, plan/Apple evidence conformance, maintainability, and code clarity. Findings have severity, file/line, and a failure scenario. Tips are non-blocking unless tied to a concrete defect or requirement. |
| 9. Human gate | Owner | Exact test checklist, observed results, GitHub review, and explicit approval. Failure returns to Architect/Developer/Tester/Reviewer as appropriate. |
| 10. Merge and settle | Root Orchestrator | Merge only after explicit approval. Preserve PR history. Settle the PR thread and remove its worktree before deleting its source branch. |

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
- Human test failure → preserve observations/logs, revise plan if needed, then repeat development, verification, review, and human testing.

## Required durable handoffs

Issue thread handoff: issue URL, target repo, observed behavior, evidence, root cause or unknowns, parity target, Apple RE note (for driver work), acceptance criteria, proposed plan, risks, and open questions.

PR thread handoff: issue and PR URLs, branch, approved plan, acceptance criteria, test matrix, links to relevant source/RE notes, current test/review state, and the next action. Keep it short; link detailed artifacts.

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
- Orchestrator merges, linked issue closes, PR remains, thread is settled, and branch is removed only after its worktree is gone.
