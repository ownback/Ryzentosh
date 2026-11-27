# RB-0004d: What exactly disables FairPlay on this machine

ADR: ADR-0004 (and ADR-0003 question 2). Repo: Ryzentosh-dGPU. It needs several test boots with different configs. Under ADR-0006 (B-manual) each one is an owner-assisted F8 boot, so the matrix is kept to the fewest boots that separate the variables, and is run in one batch.

## Why
"AMFI relaxation breaks FairPlay" comes from nullarc's documentation and the research snapshot. Nobody has measured it here, and the answer shapes ADR-0004: if FairPlay keys off something narrower (a specific boot-arg, a SIP bit, an unsigned image in a protected process, missing T2), the design space changes.

## Questions
1. Which FairPlay-protected playback works today and which fails: Apple Music (FairPlay audio, no GPU decode needed), Apple TV app SD/HD/4K, Safari + Apple TV+ web, Safari + Netflix. Record the exact error or behaviour.
2. Which condition flips each result: `amfi=0x80` / AMFIPass present, VermilionTrust present, the SIP value (`0x0A03` today), `-v`/`debug=` boot-args, the presence of a non-Apple bundle in the playback process, T2 absence (SMBIOS), GPU decode path present or absent.
3. **Stop condition (from RB-0003b):** a playback path that needs Secure Enclave keys (MediaToolbox's Intel-T2 `hw.model` list next to the 4K/HDR fpsupport strings; SEP HDCP endpoints) is recorded as "unavailable: needs SEP keys" and not pursued further.
4. Where does the check live (FairPlay daemons/frameworks, AMFI, the kernel), at the level of behaviour, without describing anything that would help bypass DRM. **This brief maps requirements; it never bypasses or weakens DRM.**

## Method
A test matrix of boot configs, one variable per boot, staged by the Orchestrator and booted by the owner with F8 (ADR-0006 B-manual). Playback tests scripted by the test-engineer. Observation via `log show` (sanitized).

## Output
`Ryzentosh-dGPU/docs/LLMs/re/RB-0004d-fairplay-requirements.md`: the matrix with results, plus the list of conditions a shipped Ryzentosh build has to satisfy for FairPlay.
