# Review guide (local `/code-review`)

Read the PR against these checks. Report only concrete defects, each with file:line and a failure scenario.

## Privacy
- No serials, SMBIOS identity, MAC addresses, credentials, home paths or personal data in any committed file, log excerpt or test fixture.

## EFI safety
- The internal ESP is written only through `tools/efi-stage` with the EFI lock held, and only under `EFI/OC*`.
- No direct write to an ESP, the USB (`/Volumes/BIOS`) or `/Library`. Never `/System`.
- Promotion stays an owner step.

## Licensing and provenance
- Study-only sources are studied and reimplemented, never copied. No code from AI-prohibited sources.
- Derived material records its provenance. No Apple binaries or large decompilations are committed.

## Driver bar
- No workaround in shipped code. Behavior is grounded in evidence and aims at Apple parity.
- Apple-owned behavior cites the reverse-engineering note (build, binary, symbol, confidence).

## Docs
- Short and plain. No contradiction with `.agents/skills/ryzentosh/SKILL.md` or the ADRs.
- CLAUDE.md stays under 200 lines and SKILL.md under 500 (`tests/docs/test_doc_limits.py`).

## Tests
- `sh tools/ci.sh` was run and passes. New behavior has a test; a repeated mistake becomes a test, lint or hook, not more prose.

## Out of scope
- Style-only suggestions. Mark them optional.
