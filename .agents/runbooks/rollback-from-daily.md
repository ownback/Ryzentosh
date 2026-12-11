# Runbook: bad boot, roll back the internal EFI from the daily install (ADR-0011)

For the T3 Code agent on the owner's **daily** macOS, after a test candidate on the internal EFI hung or panicked.
Boot roles: internal `EFI/OC` is BIOS boot #1 (the dev/candidate EFI, boots the dev install). The daily install boots
only from the USB via F8, and nothing falls back to it by itself, so a bad candidate keeps booting until the owner steps in.

## Path
1. The owner power-cycles the Mac and presses **F8 → USB (BIOS) → OpenCore picker → the daily install**.
2. The owner starts a T3 agent here and pastes the message below with the PR that staged the candidate.
3. The agent rolls back from the daily install's control-plane clone (steps below).
4. The owner reboots. The internal EFI is boot #1 again and now holds the restored `EFI/OC` (the failed tree is `EFI/OC.bad`), so the dev install comes up.
5. A session of that PR on the dev install runs `tools/efi-lock status`, sees the lock as rolled back, and releases it with `tools/efi-lock release --pr <PR>` (no owner needed). It reads the panic report and the boot report.

## Agent steps (this is the one write exception to the otherwise read-only daily runbook)
1. `cd` to the control-plane clone on this install (normally `~/Projects/Ryzentosh`). It must be a **main checkout** (not a worktree). Run `git pull --ff-only`; if it refuses or the clone still lacks `tools/efi-stage --rollback --install`, stop and tell the owner (an old copy cannot do a cross-install rollback).
2. `tools/efi-lock status`. Expect the ESP marker to name the PR you were given (state `held`). If there is no marker, stop: a rollback needs a marker naming the PR (a pre-ADR-0011 lock is adopted first, from the clone that holds it, with `tools/efi-lock acquire --pr <PR> --reason <...>`). Never adopt a lock for another PR, and never release or edit one yourself. The daily clone's stale PR #25 lock is released at rollout (the owner confirms) before any daily use of `efi-lock` or `efi-stage`; it is not a rollback step.
3. `tools/efi-stage --rollback --apply --pr <PR> --install daily`, run from the clone root. It mounts the internal ESP through the root helper, checks the partition UUID, swaps `EFI/OC` and `EFI/OC.prev` and keeps the failed tree as `EFI/OC.bad`. It needs no `.private/`, backups, candidate or network.
4. If it refuses, report the one-line reason to the owner and stop: another PR's marker, a corrupt marker, no marker (and no local lock for that PR), an already rolled-back marker, a missing `EFI/OC.prev` or a wrong ESP UUID are all owner decisions. Do not try another route, do not write the ESP by hand, and do not touch the USB.
5. Do not copy or move the panic report; tell the owner it exists in `/Library/Logs/DiagnosticReports`. Say "rolled back" and "please reboot".

Privacy: the marker and the rollback record hold the PR, role values (`dev`/`daily`) and UTC times only. Never print serials, hardware UUIDs, MACs or personal names.

## Owner's message (paste into the T3 agent on the daily macOS)
> You are a Ryzentosh session agent on my daily macOS, booted from the USB via F8 after a bad test boot. In the control-plane clone run `git pull --ff-only`, then follow `.agents/runbooks/rollback-from-daily.md` for PR `<PR>`: run `tools/efi-stage --rollback --apply --pr <PR> --install daily` and nothing else. Don't reboot, install, or write anything else. Tell me when it says "rolled back" or why it refused.
