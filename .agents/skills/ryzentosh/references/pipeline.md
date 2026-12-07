# Work pipeline

One issue → one branch → one worktree → one PR → one thread.

| Stage | Output | Typical agent |
|---|---|---|
| 1. Investigate | Facts with sources: code (`file:line`), RE findings (binary, build, offset), Linux ground truth, logs | repo-cartographer, web-researcher, reverse-engineer |
| 2. Reason | Root cause or design space, with the parity target stated as "a real Mac does X" | architect |
| 3. Plan | Step list. An ADR in `docs/LLMs/decisions/ADR-NNNN-*.md` if the change is architectural (new interface, new kext, new user-space component, security change) | architect |
| 4. Tests first | Host-side unit tests or harnesses, plus an on-device test script that will prove the change | test-engineer |
| 5. Code | Minimal diff against the plan | implementer |
| 6. Refactor | Remove duplication, match the house style, no dead code | implementer |
| 7. Build | Reproducible build with `-Wall -Werror`, clang static analyzer, `kmutil`/`kextutil` validation, artifact checksums | builder |
| 8. Review | Independent review by a model **different from the implementer's**, against apple-driver-quality.md and the parity rule | reviewer (+ license-auditor) |
| 9. Real-hardware test | The Orchestrator stages the EFI and boots once; the boot report plus feature tests and regressions are attached to the PR | Orchestrator + test-engineer |

On failure, go back to stage 1 and attach the evidence to the PR. On pass: merge → release (release-manager) → Ryzentosh-EFI PR (Orchestrator) → update STATE and COMPATIBILITY_MATRIX → settle the thread → delete the branch (never `--delete-branch` on merge).

A stage may be skipped only when the PR says why (e.g. "docs-only, no build").

## PR description template (all repos)

```
## What / why
## Parity target (what a real Mac does)
## Evidence (tests, boot report, RE findings)
## Risk & rollback
## Provenance (new third-party code? PROVENANCE.md updated?)
## Models used: <model>/<effort> per stage
```

## Definition of done

- Parity target documented and met on the owner's hardware, with test evidence linked.
- No new workaround, or a flagged one with a tracking issue.
- No panic, leak or hang across: cold boot, reboot, sleep/wake ×3, display hot-plug (where relevant), and 30 min of normal use.
- Docs (`docs/LLMs`, `docs/Humans`, CHANGELOG) updated.
