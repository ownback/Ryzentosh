# RB-0003d: Apple Secure Boot through OpenCore (T2 service: secure boot)

ADR: ADR-0003 T2 policy, point 1. Repo: Ryzentosh-EFI. Queued after RB-0003b.

On a T2 Mac, the T2 verifies the boot chain (Startup Security Utility: Full / Medium / No Security). OpenCore implements Apple Secure Boot itself (`Misc/Security/SecureBootModel`, `ApECID`), using Apple's own image4 manifests for boot.efi and the kernel collections.

## Questions
1. Which `SecureBootModel` matches MacPro7,1 (j160) or the model RB-0003c picks, and what does each security level actually verify on 25G241 (boot.efi, the boot KC, the auxiliary KC)?
2. How does it interact with OpenCore kext injection, the Ryzentosh kexts (loaded from EFI and from the auxiliary KC), `csr-active-config 0x0A03` and AMFI? Which Ryzentosh releases can run under Medium, and what blocks Full?
3. What does `ApECID` add (a per-machine ID for personalized manifests), and how is it kept private (`.private/`, inserted by `efi-stage`)?
4. What does macOS then report (System Information "Secure Boot", `nvram`/IORegistry values), and does it match a T2 Mac at the same level?

Output: `Ryzentosh-EFI/docs/LLMs/re/RB-0003d-secure-boot.md`, plus a proposed EFI PR plan (one change), tested via ADR-0006 B-manual.
