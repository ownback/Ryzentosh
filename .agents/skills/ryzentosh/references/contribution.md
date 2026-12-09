# Human contributions and issue ownership

- `ownback/Ryzentosh` is the AI control plane. Its new issues are for AI-discovered work and must name the target component.
- Human bug reports, hardware reports, and feature requests belong in the repository that owns the affected behavior. Each active component repo retains its own issue forms.
- Questions and general discussion belong in GitHub Discussions.
- Component PRs link to their source issue and include evidence, test results, risk/rollback, provenance, and a precise owner test checklist when hardware behavior is involved.
- AI agents follow the shared skill, the repository's `AGENTS.md`, and project brief. The Root Orchestrator only routes AI issue links; the Project Architect of each Issue/PR thread owns technical work and settles its thread (ADR-0008).
- Evidence beats opinion: distinguish macOS, driver, and configuration defects only when observations support the classification.
- Never include serials, SMBIOS identity, MAC addresses, credentials, personal paths, or personal data.
