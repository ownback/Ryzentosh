# ADR-0007: Low-context agent development workflow

- **Status:** Accepted
- **Date:** 2026-12-09
- **Amended by:** [ADR-0008](ADR-0008-settle-driven-threads.md) (settle-driven short threads; replaces decisions 2, 5 and 6, and the threads.yaml and merge consequences).
- **Supersedes:** workflow roles and routing in ADR-0001, the 2026-11-27 workflow decisions in `docs/LLMs/DECISIONS.md`, and the setup prompt's live workflow instructions. Those records remain historical.

## Context

The previous model combined project leadership, investigation, implementation, tests, release work, and root coordination in long threads. That duplicated context, blurred who owns technical decisions, and routed human reports through the control-plane repository.

## Decision

1. `ownback/Ryzentosh` is the AI control plane and home for AI-discovered issues. Each such issue must select a target component. Human-created issues remain in the component repository that owns the affected behavior.
2. The Root Orchestrator is a low-context coordinator. It routes issue URLs, starts and tracks fresh T3 threads, records status, and merges only after explicit owner approval. It delegates every investigation and engineering task.
3. Each component Issue thread is led by a Project Architect. The Architect owns technical investigation, synthesis, actionability, acceptance criteria, plan, draft PR setup, and engineering coordination. Architect is the planning role; no separate Planner is created.
4. The Architect selects only relevant investigators, waits for all selected reports, and produces a concise durable handoff. For driver changes involving Apple behavior or interfaces, Apple reverse engineering must precede planning; findings go to the Architect and Reviewer.
5. Implementation begins in a fresh PR thread, linked to the branch/draft PR and a short handoff. Developer implements; Tester checks the stated conditions; an independent read-only Reviewer reports defects and optional style improvements. Failures loop through the relevant stage.
6. Owner testing, GitHub review, and explicit approval are required before the Root Orchestrator merges. The PR remains as the record; linked issues close by GitHub keywords.
7. Prefer small scoped agents and a Claude-only model policy. Context is passed through links, concise summaries, and named artifacts, never full transcripts.
8. Driver engineering targets native macOS behavior, no shipped workaround, and the quality Apple's driver engineers would aim for. Never claim Apple reviewed or approved the project.

## Consequences

- A task uses separate Issue and PR threads with an explicit context reset.
- Human reports and AI research have distinct issue homes and close-link conventions.
- Root context stays small; project decisions remain with the Architect and artifacts in the owning repo.
- Open issues, PRs, and thread history are not automatically transferred, closed, or settled during the policy migration.

## Workflow references

See `.agents/skills/ryzentosh/references/{roles,pipeline,t3-workflow}.md` and `.agents/templates/`.

## Update 2026-12-09: migration completed

At the owner's request ("migrate completely"), the open component-repo issues (all AI-filed) were transferred to this repo with a Target component, the pre-ADR-0007 Lead threads were settled, and each open PR got an ADR-0007 resume entry in `.agents/state/threads.yaml`. Map: `docs/LLMs/history/issue-transfer-2026-12-09.md`.
