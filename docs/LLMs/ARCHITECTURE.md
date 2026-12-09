# Agent development environment architecture

```text
Owner
  │ issue URL + explicit approval at the final gate
  ▼
Root Orchestrator (~/Projects/Ryzentosh; low-context coordinator)
  │ fresh Project: Issue thread in owning component T3 project
  ▼
Project Architect (technical lead; owns evidence, decisions, plan)
  ├─ Repo Scout · Issue Investigator · Web Scout · Prior-art Scout
  ├─ Apple Reverse Engineer (required before relevant driver plans)
  └─ branch + draft PR + concise durable handoff
       │ fresh Project: PR thread, no copied transcript
       ├─ Developer → Tester → independent Reviewer (revision loops as needed)
       └─ owner hardware test + GitHub review + explicit approval
            ▼
       Root Orchestrator merges and settles coordination records
```

The Project Architect is the planner and technical lead. There is no separate Planner persona. Root Orchestrator performs no investigation, design, implementation, testing, or review.

## State and ownership

| Record | Owner | Purpose |
|---|---|---|
| `docs/LLMs/STATE.md` | Root Orchestrator | Global current status and control-plane migration notes |
| `docs/LLMs/ROADMAP.md` | Root Orchestrator | Cross-project direction |
| `.agents/state/threads.yaml` | Root Orchestrator | Compact index of current T3 issue/PR threads; historical records remain preserved |
| `.agents/registry/projects.yaml` | Root Orchestrator | Component paths and T3 project IDs |
| `.agents/policies/models.yaml` | Owner/Orchestrator | Claude-only role defaults |
| `Ryzentosh-X/docs/LLMs/{BRIEF,STATE,ARCHITECTURE,INTERFACES,TESTPLAN}.md` | Project Architect | Component memory and technical facts |
| Issue/PR body and linked notes | Project Architect | Durable evidence, plan, acceptance, and short stage handoffs |

## Hooks and tools

- `.claude/hooks/session_start.py` injects only the role banner and EFI-lock status. Agents read state on demand.
- Path/secret guards and the stop write-back hook remain active.
- Shared hooks and `/ryzentosh` skill are linked into component repositories through `tools/link-shared.sh`.
- T3 project IDs and repo locations are registered in `.agents/registry/projects.yaml`.
- `tools/new-project.py` creates future component repositories with the current Architect role and issue/PR conventions.
