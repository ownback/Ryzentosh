# Contributing to Ryzentosh

This repository is the AI control plane: shared agent instructions, workflow records, research, and AI-discovered work. Human bug reports and feature requests belong in the relevant `Ryzentosh-*` component repository, where maintainers can collect component-specific reproduction details.

- **AI-discovered work:** tracked as an issue here, with one or more target components. A component PR links back using `Fixes ownback/Ryzentosh#N` (single target) or `Refs ownback/Ryzentosh#N` (several targets; the last PR to merge closes the issue).
- **Human reports:** file in the owning component repo using its bug or hardware-report form. A same-repository PR uses `Fixes #N`.
- **Control-plane changes:** focused pull requests should explain the workflow or documentation impact, evidence, and rollback considerations.
- **Privacy:** never include serial numbers, SMBIOS identity (MLB, ROM, UUID), MAC addresses, credentials, personal paths, or personal data.
- **Agents:** read [AGENTS.md](AGENTS.md) and `.agents/skills/ryzentosh/SKILL.md` first. The Root Orchestrator only routes AI issue links; component Project Architects own technical work (ADR-0008).
