# Ryzentosh status (for humans)

**Updated 2026-11-27. Phase: research (M1.0).** Nothing from Ryzentosh runs on the machine yet. It still runs the legacy
Vermilion stack for graphics and upstream kexts for everything else.

- ✅ Since 2026-12-04/05 the BIOS boots the internal disk's EFI first: it is the work/test EFI (the dev install). The
  USB stick holds the known-good EFI (its first boot passed) and boots the daily macOS only when you press F8. Nothing
  falls back to the USB by itself: after a bad test boot you press F8 → USB, an agent rolls the internal EFI back from
  the daily install, and you reboot (ADR-0011).
- ✅ The EFI is a git repo (Ryzentosh-EFI). Every change is one reviewed PR and one test boot.
- ✅ Project layout settled: one repo per component, one kext per repo (GPU, CPU, WIRELESS, PLATFORM, plus ACPI and EFI).
  Target EFI: [EFI-END-STATE](../Architecture/EFI-END-STATE.md).
- ✅ Research done: how macOS loads Metal drivers (GPU), which T2 features can exist without a T2 (PLATFORM), the Wi-Fi
  driver architecture (WIRELESS), and why AirDrop finds devices but can't transfer (Wi-Fi channel 52 is a DFS channel).
- 🧪 In test: MtkWireless 1.1.3 (upstream Wi-Fi/Bluetooth update), 24-hour trial.
- ⏳ Next: the GPU display-driver design, then the first Ryzentosh-GPU code (display without the boot script).

What works and what doesn't: [COMPATIBILITY_MATRIX](../Hardware/COMPATIBILITY_MATRIX.md). The plan: [ROADMAP](../LLMs/ROADMAP.md).

**If something goes wrong:** reboot normally. The BIOS starts from the USB stick, which holds the last known-good EFI.
