# ADR-0011: Boot roles and cross-install EFI rollback (#84)

- **Status:** Accepted (pending owner approval of PR #87)
- **Date:** 2026-12-11
- **Refs:** ownback/Ryzentosh#84. **Amends ADR-0006** (boot roles; header note added there). Builds on ADR-0008 (EFI safety, lock per PR) and ADR-0010 (guard scope). Where they differ, this ADR wins for the topics below.

## Context

ADR-0006 and `efi-and-boot.md` said the BIOS boots the USB first, so a hung candidate would fall back by itself. The owner's decisions of 2026-12-04 ("Agent restarts, internal first") and 2026-12-05 ("Boot roles") changed that: internal `EFI/OC` is BIOS boot #1 and the daily install boots from the USB via F8. The docs were never updated, and the lock was kept only in the staging clone. After a bad test boot the owner starts the daily install from the USB, and an agent there could not run `tools/efi-stage --rollback`: the lock belongs to the dev install's clone, which the daily install cannot see, and its own clone has no lock or a stale one (PR #25). The rollback itself only swaps `EFI/OC` and `EFI/OC.prev` on the shared ESP, so what was missing is a visible lock, not a different rollback. Only one macOS install runs at a time and Linux never runs these tools, so the gap is visibility, not a race.

## Decisions

1. **Boot roles.** Internal `EFI/OC` is BIOS boot #1: the work/candidate EFI, booting the dev install "Ryzentosh". The daily install boots from the USB known-good only when the owner presses F8. The USB is neither first nor an automatic fallback. This replaces the "USB first, comes back by itself" text of ADR-0006.
2. **Reboots.** An agent may reboot without asking only when all three hold: boot-relevant bytes changed (DECISIONS "Test reboots"), every agent on the Mac has saved and stopped, and the staged tree is verified (the post-copy hash check). Otherwise it asks the owner. The Dell watches for the return (`tailscale ping`) and pings the owner after about 5 minutes without one. These conditions replace the old "USB boots first" safety gate.
3. **Recovery of a hung or panicking candidate.** Owner power-cycle, F8 → USB, daily install; an agent runs `tools/efi-stage --rollback --apply --pr <PR> --install daily` from the daily clone; the owner reboots into the dev install; a session of that PR releases the lock. Runbook: `.agents/runbooks/rollback-from-daily.md`.
4. **ESP lock marker.** The EFI lock gets an ESP-visible half, `EFI/OC.lock`, inside the existing `EFI/OC*` write boundary (no allow-list widening beyond that file and its temp). A rollback may run from any Ryzentosh clone for the PR the marker names.

## Marker format and tooling

`EFI/OC.lock` is JSON: `holder` (`staging-session`), `pr`, `install` (`dev`|`daily`), `state` (`held`|`rolled-back`), `created` (UTC) and `events` (a list of `{ts, action, install}`). Role values only: no host name, user name, path, serial or MAC, and not the free-text reason, which stays in the clone-local lock. A marker that is not exactly this shape is **corrupt**.

- **acquire** (`tools/efi-lock`): checks the local lock, verifies the ESP, refuses a corrupt marker or one for another PR, takes the local lock (`O_EXCL`), then writes the marker atomically (`EFI/OC.lock.tmp`, fsync, rename onto `EFI/OC.lock`). If the marker write fails the local lock is removed. The same PR may re-acquire from the other install (its events are kept). `--install dev|daily` (default `dev`) names the role.
- **release**: removes the marker only if it names the same PR, and the local lock; it works from a clone with no local lock when the marker names the PR, and releases a local lock whose marker is gone or rolled back, without the owner. A local lock for PR X never touches a marker for PR Y (the daily clone's stale #25 case). A marker's rollback events are copied into the releasing clone's history first.
- **stage** (`tools/efi-stage --apply`): needs the local lock for the PR and a marker naming the same PR; a `rolled-back` marker for the same PR goes back to `held` after a successful stage.
- **rollback** (`tools/efi-stage --rollback --apply --pr N [--install dev|daily]`): any clone, no local lock needed, when the marker names N. It refuses another PR, a corrupt marker, no marker without a local lock for N, an already rolled-back marker (a second swap would overwrite `OC.bad` with the good tree) and a missing `EFI/OC.prev`, all before any change. `OC.bad` is replaced. `--install` only records a role (default: the local lock's role, else `unknown`, valid in an event only); it never decides anything. If the marker cannot be written after the swap, the tool says so and tells the agent not to roll back again. Every ESP access runs `verify_esp` first (mount through the root helper, partition UUID check); the `RYZENTOSH_ESP_MOUNT` variable moves the mount point for tests only and the UUID check still runs.
- **status**: shows the local lock and the marker; a local lock whose marker is gone, a rolled-back marker, a marker for another PR, and a marker with no local lock are each reported with the command to run. Without ESP access it prints the local lock and "unavailable".
- **No override.** There is no flag or variable to break another PR's lock, and no agent-settable "owner approved" switch. Breaking another PR's lock or marker is an owner step. The stale PR #25 lock in the daily clone is released by the owner's confirmation in the rollout step, not by code.

## Rules picked for the open cases

- **(a) Rollback with a local lock for N and no marker: allowed.** Locks taken before this change have no marker, and the rollback is the safety action. It writes a fresh `rolled-back` marker so the rollback is visible on the ESP. With no marker and no local lock for N (none, another PR, or a legacy lock) it refuses.
- **(b) Stage with a local lock for N and no marker: refused.** The marker may be missing because the owner removed it on purpose or another clone released it; staging must not silently re-claim the ESP. The message says to run `status`, release the local lock and acquire again (the migration path for old locks).
- **(c) Rollback marks the marker `rolled-back` and keeps it.** Deleting it would free the ESP while the dev clone still holds a lock for the failed PR, and the other install could not see what happened. The same-PR `release` (either clone) removes it.
- **(d) ESP-visible history lives inside the marker (`events`).** One file, nothing grows, no new path to allow-list. There is no `EFI/OC.history` (the guard test asserts it stays outside the writable list). The record also goes to the clone-local history (`.agents/state/local/efi-history.jsonl`, gitignored), and `release` copies the marker's events into the releasing clone's history.

## Consequences

- **Risk:** FAT32 has no reliable `O_EXCL` across operating systems, so the marker is advisory. It is safe because one macOS install runs at a time and Linux never runs `efi-stage`. A marker left after a crash is handled by `status` and a same-PR release.
- **Drift:** the two Mac clones must both be pulled after a `tools/efi-*` or `.claude/hooks/` merge (`t3-workflow.md`); an old daily clone cannot do a cross-install rollback. The runbook's first step pulls it.
- **Siblings are not trees:** `EFI/OC.prev`, `EFI/OC.bad` and `EFI/OC.lock` are never part of the boot-relevant hash, the backup or the USB promotion, which read only `EFI/OC/`. Audited in this PR: no tool, hook, runbook or test globs `EFI/OC*`.
- **Hook scope:** `guard_paths.py` still blocks every direct agent write to the internal ESP except `RYZENTOSH-BRIDGE/`. `EFI/OC.lock` and its temp are classified as `EFI/OC*` (reachable only through the two tools); `EFI/BOOT` stays never-allowed.
- **Not testable without hardware:** real `diskutil` output, the root helper, FAT32 write behaviour and an actual daily-install rollback go into the PR's human-test request.
