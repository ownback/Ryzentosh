# Ryzentosh status (for humans)

**Updated 2026-11-27. Phase: setup.** Nothing from Ryzentosh runs on the machine yet. It still runs the legacy Vermilion stack.

- ✅ A known-good OpenCore EFI is on the USB stick, so a broken boot falls back to it.
- ✅ The agent system is set up: rules, safety hooks, tools.
- ⏳ Next: GitHub repos, tooling, the first test boot from the USB, then the first dGPU work (display without the boot script).

What works and what doesn't: [COMPATIBILITY_MATRIX](../Hardware/COMPATIBILITY_MATRIX.md). The plan: [ROADMAP](../LLMs/ROADMAP.md).

**If something goes wrong:** boot from the USB stick (BIOS boot menu → the USB "BIOS" entry). It holds the last known-good EFI.
