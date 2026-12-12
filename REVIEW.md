# Review guide (local `/code-review`)

Read the PR against these checks. Report only concrete defects, each with file:line and a failure scenario.

## Privacy
- No serials, SMBIOS identity, MAC addresses, credentials, home paths or personal data in any committed file, log excerpt or test fixture.

## EFI safety
- Only `EFI/OC*`, `opencore-*.txt` and `RYZENTOSH-BRIDGE/` are writable on the internal ESP. `EFI/OC*` is written only through `tools/efi-stage` with the EFI lock held. The `RYZENTOSH-BRIDGE/` mailbox needs no lock. The Linux ESP files (Limine) stay untouchable.
- No direct write to an ESP (except the bridge mailbox `RYZENTOSH-BRIDGE/`), the USB (`/Volumes/BIOS`) or `/Library`. Never `/System`.
- Promotion to the USB runs only through `tools/efi-stage --promote` (ADR-0012): daily profile, the lock held until the owner confirms the F8 daily boot; a SIP/SecureBootModel change on the daily install stays an owner step.

## Licensing and provenance
- Study-only sources are studied and reimplemented, never copied. No code from AI-prohibited sources.
- Derived material records its provenance. No Apple binaries or large decompilations are committed.

## Driver bar
- No workaround in shipped code. Behavior is grounded in evidence and aims at Apple parity.
- Apple-owned behavior cites the reverse-engineering note (build, binary, symbol, confidence).

## Docs
- Short and plain. No contradiction with `.agents/skills/ryzentosh/SKILL.md` or the ADRs.

## Tests
- `sh tools/ci.sh` was run and passes. New behavior has a test.

## Out of scope
- Style-only suggestions. Mark them optional.
