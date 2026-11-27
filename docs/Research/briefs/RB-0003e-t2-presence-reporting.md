# RB-0003e: T2 presence reporting without cryptographic identity

ADR: ADR-0003 T2 policy, point 2. Repo: Ryzentosh-PLATFORM. Queued after RB-0003b.

## Questions
1. How does 25G241 decide that a T2 is present: IORegistry nodes (Apple T2 / bridge device, `AppleSSE`, the iBridge USB device, `bridgeOS` version), SMC keys, ACPI, NVRAM, `sysctl`? List every signal and every consumer (daemons, frameworks, the System Information app).
2. For each consumer: what does it do once it sees the T2 (which services it then calls), and what does it do without it (clean fallback, degraded, error loop)?
3. Classify each signal: (a) can be reported truthfully because a Ryzentosh component really provides the service behind it, (b) reporting it would make a consumer start a cryptographic or Apple-server flow (attestation, SEP key use, FairPlay, Apple Pay) that we must not fake, so it is **not** reported, or (c) irrelevant.
4. What does the live system do today (RyzentoshSSE, RestrictEvents, AppleMCEReporterDisabler)? Behaviour only, sorted into the same classes.

Output: `Ryzentosh-PLATFORM/docs/LLMs/re/RB-0003e-t2-presence.md`. This brief maps signals and consumers. It never designs a forged identity.
