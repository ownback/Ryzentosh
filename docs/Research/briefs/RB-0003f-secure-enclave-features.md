# RB-0003f: Secure Enclave features (FileVault, keychain, Touch ID, Apple Pay)

ADR: ADR-0003 T2 policy, points 1 and 3. Repo: Ryzentosh-PLATFORM. Queued after RB-0003b.

## Questions
1. FileVault on 25G241 with a T2 SMBIOS but no SEP: which path does macOS take (the pre-T2 software key wrapping still in the code, or a hard dependency on the SEP)? Does FileVault work, and with what security properties compared with a non-T2 Intel Mac running an older macOS? This decides whether FileVault is a point-1 service (done for real) or a point-3 one.
2. The keychain and Data Protection classes: what changes without a SEP, and do any apps fail?
3. Touch ID (Magic Keyboard with Touch ID pairing), Apple Pay on the web, passkeys/iCloud Keychain, Activation Lock, Find My: for each, the exact behaviour without a SEP. These are expected to be point 3 (Apple-provisioned keys), so the output is the user-visible behaviour for the compatibility matrix, not an implementation.

Output: `Ryzentosh-PLATFORM/docs/LLMs/re/RB-0003f-sep-features.md`, one row per feature (class 1 or 3, behaviour, evidence).
