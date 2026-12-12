# Runbook: promote a tested candidate to the USB known-good (ADR-0012)

For the PR thread's tester or developer (sonnet or above) whose session holds the EFI lock, on the dev install's
control-plane **main checkout** on the Mac. Boot roles: internal `EFI/OC` is BIOS boot #1 (dev EFI, dev install); the
daily install boots from the USB only via F8. The USB always gets the **daily** profile, never the dev profile.

Current USB daily profile (read-only check, 2026-12-12): `InstanceIdentifier` "", `Timeout` 10, `ScanPolicy` 0,
`AllowSetDefault` true, `SecureBootModel` Disabled, `AppleDebug` true, `Target` 67, `csr-active-config` 030a0000 (SIP
off). A daily config with SIP on, or `SecureBootModel` other than Disabled, is therefore refused (owner step, step 3).

## Sequence
1. PR X's candidate (dev profile) is staged on internal with `tools/efi-stage <OC> --apply --pr X`, booted and tested as usual (`booted_from: internal`). The lock stays held for X. A stage from before ADR-0012 has no `sha_tree` in its history entry: restage first.
2. Dry run, from the clone root. `--daily-config` is the Ryzentosh-EFI `EFI/OC/config.plist` from a Ryzentosh-EFI
   checkout at X's commit, with that checkout's recipe (or `--no-kernel-patches` when the tested tree was staged that
   way). First check that the checkout is fresh (the Mac's was stale once):
   `git -C Ryzentosh-EFI fetch -q origin && git -C Ryzentosh-EFI log -1 --format='%H %s'` must show the
   Ryzentosh-EFI commit X tested (otherwise check it out first). Then:
   `tools/efi-stage --promote --pr X --daily-config Ryzentosh-EFI/EFI/OC/config.plist --kernel-patches Ryzentosh-EFI/kernel-patches.json`
   A `--daily-config` outside a checkout without `--kernel-patches` stops with "kernel-patch recipe
   outside-checkout:kernel-patches.json not found; pass --kernel-patches PATH or --no-kernel-patches": correct, pass
   the recipe. Review the per-file diff, the profile table (internal tested | USB now | USB new), "identity equal to the USB's", the OpenCore and bootstrap versions, the free space and the refusal list. It writes nothing to the USB. Promote (dry run and `--apply`) unmounts on exit
   only the volumes it mounted itself (e.g. the internal ESP at `/Volumes/NO NAME`); an already mounted volume, such as
   the auto-mounted USB, stays mounted.
3. A SIP/SecureBootModel change on the daily install is refused by the tool (dry run and `--apply`): it is an owner step (approval matrix). Report it to the owner with one precise request and stop; no flag lifts it. Ask the owner first if the dry run prints the "OpenCore.efi changes" warning (the tool does not refuse it; the F8 boot proves bootstrap compatibility). Versions print only from a real REL stamp, otherwise "unknown (no REL stamp)". Any refusal: fix the cause (never work around it) and rerun the dry run. One promote per PR: a second one is refused until the first is rolled back.
4. `tools/efi-stage --promote --pr X --daily-config <same plist> --apply`, run with a long Bash timeout (at least 10 minutes) or in the background: a signal during the USB swap is deferred until the swap is finished, and an interrupted tool call must not leave you guessing. It backs up the USB tree to `backups-local/usb-known-good/<UTC>/`, writes `EFI/OC` (previous tree in `EFI/OC.prev`) and `EFI/KNOWN-GOOD.*`, and records a `promote` history entry. It never touches `EFI/BOOT` and **does not release the lock**.
5. One owner request: F8 → USB, boot the daily install, confirm. The daily clone's boot report must say `booted_from: usb` with no flags.
6. Confirmed: a session of X releases the lock (`tools/efi-lock release --pr X`), the developer tags Ryzentosh-EFI and updates COMPATIBILITY_MATRIX, and the PR thread records the promotion in the control-plane `docs/LLMs/STATE.md` through a control-plane PR.

## USB rollback (the daily boot from the new USB tree failed)
1. The owner reboots without F8: internal (boot #1) brings up the dev install.
2. A session of X, in the dev clone's root: `tools/efi-stage --promote --rollback --pr X` (dry run: shows both tree hashes and whether `EFI/OC.prev` is the tree the promote replaced), then `tools/efi-stage --promote --rollback --apply --pr X`. It moves the failed tree to `EFI/OC.bad`, restores `EFI/OC.prev` to `EFI/OC`, verifies it, regenerates `KNOWN-GOOD.*` and records a `promote-rollback` entry. It needs the ESP marker for X in state `held` and the USB `EFI/OC.prev`, which must be the tree X's promote replaced (checked against the USB's `KNOWN-GOOD.txt`, else this clone's history); otherwise it refuses and names the backup the owner restores by hand. A second rollback is refused; a rollback that was killed before it swapped can be rerun. If an interrupted promote left the USB with no `EFI/OC`, the same command recovers it (renames `EFI/OC.prev` back, moves `EFI/OC.new` to `EFI/OC.bad`) when `EFI/OC.prev` is the tree X's promote replaced; otherwise it prints the OWNER STEP restore with the backup path. To retry after a fix: roll back, then promote again.
3. One owner request: F8 → USB to confirm the old daily boots. Then a session of X releases the lock and marks the promotion failed on the PR.

## Failure messages
Every failure prints what the USB now holds and the next command. "EFI/OC untouched": fix and rerun. "renamed back from EFI/OC.prev": the old tree is in place; fix and rerun. "could not be verified after the swap" or "KNOWN-GOOD.* could not be written" (both exit non-zero, no F8 text): run the USB rollback above, fix the cause, then promote again. A promote that was killed mid-swap leaves a `state: swapping` history entry: a rerun is refused, the USB rollback works. No `EFI/OC` on the USB: run the USB rollback above (recovery) first. "OWNER STEP": stop and send the owner the printed request (rename `EFI/OC.prev` back, or copy from the printed backup path) before anyone presses F8. A rollback whose `KNOWN-GOOD.*` write failed says "the rollback itself succeeded": fix the cause, then promote again. Never write the USB by hand.

Privacy: the tool prints identity key names only; `KNOWN-GOOD.txt` and history hold no identity values or home paths. Never paste `backups-local/usb-known-good/` contents anywhere.
