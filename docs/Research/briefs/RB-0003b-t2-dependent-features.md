# RB-0003b: T2-dependent features and how they're absent

ADR: ADR-0003, question 2. Repo: Ryzentosh-EFI. Ready now (read-only).

## Questions
1. Verify the list of Tahoe-supported Intel Macs against Apple's compatibility page, and whether each has a T2.
2. For every feature a T2 provides (Secure Enclave: Touch ID, Apple Pay, FileVault key wrapping; secure boot; SSD controller; HEVC/H.264 encode; audio; camera ISP; DRM key paths), what does 25G241 do when the SMBIOS says T2 but no T2 is present? Clean absence (feature hidden, as on a Mac without it), degraded, or broken (errors, hangs, crash loops)?
3. Which of these matter for owner goals: FairPlay (Apple TV+/Netflix 4K/HDR), VideoToolbox HEVC encode (T2 encoder vs AMD VCN path on MacPro7,1), Continuity Camera, Apple Pay on the web.
4. What is the live system doing today about T2 absence (RestrictEvents, RyzentoshSSE, AppleMCEReporterDisabler, other kexts or patches)? Describe behaviour only. Is any of it emulating a T2 (forbidden by ADR-0003) or cleanly hiding one?

## Method
Apple support docs and platform security guide (web-researcher), REA on the relevant daemons/kexts on 25G241 (bridgeOS-related frameworks, AppleSSE, AppleT2-related kexts), `log show` and `ioreg` observation. No boot-config changes.

## Output
`Ryzentosh-EFI/docs/LLMs/re/RB-0003b-t2-features.md`: one row per feature (T2 role, behaviour here today, clean-absence target, evidence). Input for the COMPATIBILITY_MATRIX rows "absent, like a Mac without T2 hardware".
