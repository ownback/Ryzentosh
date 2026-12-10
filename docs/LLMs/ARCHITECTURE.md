# Agent development environment architecture

Authority: ADR-0008 (amends ADR-0007), amended by ADR-0009 (issue first, then PR). Rule: "Work until fixed and settled; keep conversations short for the sake of the context."

```text
Human-filed issue (component repo)        AI-filed issue (ownback/Ryzentosh, 1+ targets)
  │ owner opens a thread in the             │ owner opens "Ryzentosh Orchestrator" in ~/Projects/Ryzentosh
  │ component's T3 project, sends link      ▼
  │                                       Root Orchestrator (haiku/low): reads metadata, launches one
  │                                         Issue thread per target, settles
  ▼                                         ▼
<COMP>: Issue #N - <title>  (Project Architect, own worktree; reasons and delegates only)
  ├─ Repo Scout · Issue Investigator · Web Scout · Prior-art Scout
  ├─ Apple Reverse Engineer (required before relevant driver plans)
  └─ handoff on the issue (no branch, commit or PR yet) → launches the PR thread itself → settles
       ▼
<COMP>: PR (Issue #N) - <title>  (Project Architect, own worktree on a new branch from origin/main;
  renamed <COMP>: PR #M - <title> once the draft PR exists)
  ├─ Developer: first commit, push, draft PR → Tester → independent Reviewer (revision loops as needed)
  ├─ PR ready + one owner review/human test request (denial loops)
  └─ after explicit owner approval: squash merge → main checkout pull --ff-only
     (+ bench Mac clone if EFI tools/hooks changed) → multi-target issue check
     → remote branch deleted → --mark-settled → thread settled

tools/prune-worktrees: threads run --mark-settled at close-out; the Orchestrator (each
routing thread) or the owner runs --apply, which removes only marked, clean, unused
worktrees and CAS-deletes their merged branches and orphan (PR-less, unpushed, zero-commit) branches
```

The Project Architect is the planner and technical lead. There is no separate Planner persona. The Root Orchestrator performs no investigation, design, implementation, testing, review, state writing, or merging.

## State and ownership

| Record | Owner | Purpose |
|---|---|---|
| T3 sidebar + GitHub issues/PRs | Every thread | Live ledger: what is working, what needs the owner, handoffs as comments |
| `docs/LLMs/STATE.md` | Control-plane PRs | Global current status; changed only by control-plane PRs |
| `docs/LLMs/ROADMAP.md` | Control-plane PRs | Cross-project direction |
| `.agents/state/threads.yaml` | nobody (frozen) | Historical thread index, frozen since ADR-0008 |
| `.agents/registry/projects.yaml` | Control-plane PRs | Component paths and T3 project IDs |
| `.agents/policies/models.yaml` | Owner, via control-plane PRs | Claude-only role defaults |
| `Ryzentosh-X/docs/LLMs/{BRIEF,STATE,ARCHITECTURE,INTERFACES,TESTPLAN}.md` | Developer, inside the component PR | Component memory and technical facts; the PR thread resolves STATE conflicts before merge |
| Issue/PR comments and linked notes | Project Architect | Durable evidence, plan, acceptance, and short stage handoffs |

## Hooks and tools

- `.claude/hooks/session_start.py` injects only the role banner and EFI-lock status. Agents read state on demand.
- Path/secret guards remain active, pinned to the main-checkout path (ADR-0010): `guard_paths.py` is an accident guard (threat model and residual list in ADR-0010): a quote-aware parser resolves targets (session cwd, in-command `cd` and literal variables, realpath) and covers the Linux ESP/USB mounts; `guard_secrets.py` stays unfiltered; `permissions.deny` is defense in depth. New hooks fail open behind a missing-script wrapper: `trim_output.py` trims long test/build output (`tools/trim-output`), `tester_gate.py` (SubagentStop) blocks a tester once if it ran no tests. The Stop hook no longer asks for STATE edits; in a worktree with uncommitted changes it reminds the thread once per session to commit via the developer, hand off on the issue/PR, and settle.
- Shared hooks and `/ryzentosh` skill are linked into component repositories through `tools/link-shared.sh` (a no-op success in control-plane worktrees, where they are tracked).
- T3 project IDs and repo locations are registered in `.agents/registry/projects.yaml`.
- `tools/prune-worktrees` removes worktrees marked settled (`--mark-settled`) that are clean and unused, and CAS-deletes their merged branches (dry run by default; unmarked worktrees are never touched).
- `tools/efi-lock` and `tools/efi-stage` run only from the control-plane main checkout on the staging machine; live `efi-state.yaml`/`efi-history.jsonl` are local-only under `.agents/state/local/`; the tracked copies are frozen history.
- `tools/ci.sh` runs the stdlib tests in `tests/` (hooks, role_for, EFI tools, prune-worktrees); CI calls it.
- `tools/new-project.py` creates future component repositories with the current Architect role and issue/PR conventions.
