# ADR-0012: Agent-run USB promotion (daily profile, kept identity, USB rollback) (#73)

- **Status:** Accepted (pending owner approval of PR #88)
- **Date:** 2026-12-12
- **Refs:** ownback/Ryzentosh#73 (investigation handoff on the issue). **Amends ADR-0006** (promotion was an owner copy) and **ADR-0011** (approval matrix: promotion was an owner step). ADR-0011's "No override" rule stands unchanged: there is no agent-settable approval switch. Builds on ADR-0008 (EFI lock per PR) and ADR-0010 (guard scope). Where they differ, this ADR wins for the topics below.

## Context

Promotion (the tested candidate becomes the USB known-good) was an owner step "until a lock-checking promote tool exists": the owner copied by hand, and `guard_paths.py` blocks every direct agent write to the USB. A verbatim copy of the internal `EFI/OC` is unsafe: the internal tree is the permanent **dev** EFI (release config plus the `rc`/`postrc` overlay: `InstanceIdentifier=RZTEST`, `ScanPolicy 0x80103`, `AllowSetDefault false`, `AppleDebug true`/`Target 67`, `SecureBootModel Disabled`, `csr-active-config 030a0000`). The daily install hides itself from that EFI with `RZTEST:Disabled` in its Preboot `.contentVisibility`, so a verbatim copy would make the USB hide "Macintosh HD" (F8 → USB could no longer boot the daily install) and would hand the daily install a SIP-off, debug-logging config.

## Decisions

1. **SMBIOS identity on the USB copy: kept, never stripped.** The daily install is signed in with that identity; the privacy rule covers commits, not boot media. The promoted `config.plist` carries the identity `insert_identity` puts in. Promote **refuses if any `IDENTITY_KEYS` value of the new USB config differs from the USB's current config**; it compares in-process and prints only key names, never values. `KNOWN-GOOD.txt`, history entries and tool output carry no identity values and no home paths. `backups-local/usb-known-good/` holds the identity and is gitignored.
2. **Daily profile on the USB, dev profile on internal, always.**
   - **Payload:** every file of the promoted tree except `config.plist` is byte-identical to the PR's tested internal `EFI/OC` (built in a work dir from the internal tree and compared file by file).
   - **Config:** `config.plist` comes from `--daily-config <plist>` (the PR's Ryzentosh-EFI release config without the overlay), run through the same `insert_kernel_patches` + `insert_identity` + `ocvalidate` as staging. After injection it may differ from the tested internal `config.plist` **only** at `PROFILE_KEYS`; any other difference (`Kernel/Patch`, kexts, ACPI, boot-args, ...) is refused with the key path named, values never shown. Key paths are compared as tuples, so a `DeviceProperties` key containing `/` cannot alias an allowed key.
   - **Daily visibility:** the new `InstanceIdentifier` must equal the USB's current one (absent = `""`). That always refuses `RZTEST` while the USB has none.
   - **Without `--daily-config`** the internal `config.plist` is used; that passes only if it already meets these rules (today's RZTEST tree is refused).
   - **Gate on the tested bytes:** the ESP marker names the PR in state `held`, and the internal `EFI/OC` `sha_tree` equals the `sha_tree` of that PR's last `stage` history entry. A stage entry from before this ADR (no `sha_tree`) is refused: "restage first". No non-RZTEST tree ever sits on internal boot #1, so no candidate EFI autostarts the owner's daily install.
   - **Boot test of the daily profile** is the owner's F8 → USB daily boot after promotion, **with the EFI lock still held**. The lock is released only after the owner confirms that boot, or after a USB rollback. A broken USB cannot strand the machine: internal (boot #1) still boots the dev install, where an agent runs the USB rollback.
   - **SIP/SecureBootModel:** the dry run prints the `PROFILE_KEYS` table (internal tested, USB now, USB new; identity excluded). A change of `csr-active-config` or `SecureBootModel` between the USB's current config and the new one is a new SIP change: the PR thread asks the owner first (approval matrix), and **the tool refuses it, dry run and `--apply` alike** ("this changes SIP/SecureBootModel on the daily install: an owner step (approval matrix); the tool will not do it"). No flag lifts this refusal; a SIP/SecureBootModel change on the daily install stays an owner step. `ScanPolicy`, `AllowSetDefault` and the other `PROFILE_KEYS` stay ungated: they are the expected dev → daily delta.
   - **`EFI/BOOT` on the USB is never written, copied or touched.** Its files are read only: to hash them for `KNOWN-GOOD.sha256` and to print the bootstrap version next to the tree's `OpenCore.efi` version.
   - **Version rule:** a version is printed only when a real build stamp (`REL|DBG|NOO-NNN-YYYY-MM-DD`, digits) is found, otherwise "unknown (no REL stamp)". The template `REL-XXX-YYYY-MM-DD` that OpenCore binaries carry is never parsed as a version.
   - **OpenCore.efi change warning:** when the new tree's `OC/OpenCore.efi` sha256 differs from the USB's current one, the tool prints "WARNING: OpenCore.efi changes; bootstrap compatibility is proven only by the F8 boot". It is never a refusal; the warning goes to the owner before `--apply`, and the F8 boot and the USB rollback cover it.
3. **Volume checks (tests use fake mount points).** An override (`RYZENTOSH_ESP_MOUNT` / `RYZENTOSH_USB_MOUNT`) takes `sudo`/`diskutil` from `PATH`, so it is refused, before any helper or `diskutil` call, when its realpath is `/Volumes` or under it (case-insensitive, symlinks resolved): an override can never reach a real ESP or USB, and a spoofed `diskutil` can never authorise a real volume. Without an override the tools always call `/usr/bin/sudo` and `/usr/sbin/diskutil` by absolute path. `efi_common.volume_problem(role)` generalises the ESP check: `internal` (partition UUID `63F7967D-…`, `/Volumes/NO NAME`, `RYZENTOSH_ESP_MOUNT`) and `usb` (volume UUID `09529A66-…`, `/Volumes/BIOS`, `RYZENTOSH_USB_MOUNT`). A missing mount point is mounted through the existing `ryzentosh-priv mount usb|internal` verb (no new helper verb, no reinstall); an already mounted volume (FSKit auto-mounts the USB at login) is used as it is, but its UUID and exact mount point are always checked (a second volume at `/Volumes/BIOS 1` is refused). The UUID must be the value of a `… UUID:` field of `diskutil info`, which tolerates `Partition UUID`, `Disk / Partition UUID` and `Volume UUID` (MBR FAT32). The variables move mount points for tests only; the UUID check always runs. `--promote` refuses unless both are set or neither is. An override is refused before any helper or `diskutil` call when any component of its realpath is `Volumes` (any case, e.g. `/System/Volumes/Data/Volumes/...`) or when it is itself a mount point.

## PROFILE_KEYS

`Misc/Boot/InstanceIdentifier`, `Misc/Boot/Timeout`, `Misc/Security/ScanPolicy`, `Misc/Security/AllowSetDefault`, `Misc/Security/SecureBootModel`, `Misc/Debug/AppleDebug`, `Misc/Debug/Target`, `NVRAM/Add/7C436110-AB2A-4BBB-A880-FE41995C9F82/csr-active-config`.

## CLI and gates

`tools/efi-stage --promote --pr <PR> [--daily-config <plist>] [--kernel-patches PATH | --no-kernel-patches] [--apply]` and `tools/efi-stage --promote --rollback --pr <PR> [--apply]`. Main checkout only; `--apply` also from its root.

- **Volumes left as found:** promote (dry run and `--apply`, also its rollback) records whether each volume was already mounted; on any exit (success, refusal, exception, signal) it unmounts through the helper (`ryzentosh-priv unmount internal|usb`, the same `sudo -n` path as the mount) only what this run mounted, says so in one line, and never changes the exit code. An already mounted volume (FSKit's USB auto-mount) is never unmounted.
- **Dry run (default):** no lock needed; checks both UUIDs (mounting through the helper); prints the per-file diff of the new USB tree against the USB `EFI/OC`, the `PROFILE_KEYS` table, "identity equal to the USB's: yes/no (names)", the OpenCore and bootstrap versions, USB free space, and every refusal `--apply` would hit (exit 1 if any). It writes nothing to the USB (a leftover `EFI/OC.new` is only reported) and removes its identity-bearing work dir.
- **`--apply` gates, all checked before any write:** local lock for the PR; marker naming the PR in state `held`; internal `sha_tree` equal to the PR's last stage entry; **no unrolled promote of the PR** (refused while the PR's last promote-family history entry is a `promote`: "PR X already promoted and not rolled back: after the F8 daily boot is confirmed release the lock; otherwise `--promote --rollback --apply --pr X` first"); **something to promote** (the new tree's digest differs from the USB's current `EFI/OC`); **no SIP/SecureBootModel change** between the USB's current config and the new one (owner step, always refused); payload equality and the `PROFILE_KEYS`-only config delta; `InstanceIdentifier` equal to the USB's; identity equal to the USB's; `ocvalidate` clean (**fail closed: a missing `ocvalidate` is not clean**, unlike staging, which warns); USB `EFI/OC` present; free space ≥ 2× the tree size.

## Write order and failure states

1. Back up the USB `EFI/OC` and `EFI/KNOWN-GOOD.*` to `backups-local/usb-known-good/<UTC>/` and hash-check the copy (a mismatch refuses).
2. Remove a leftover `EFI/OC.new` (reported).
3. Copy to `EFI/OC.new`; SHA-256 every file.
4. **Record first:** append the `promote` history entry with `state: "swapping"` and `known_good: "not-written"`. Then remove the old `EFI/OC.prev`; rename `EFI/OC` → `EFI/OC.prev`; rename `EFI/OC.new` → `EFI/OC`.
5. Re-verify `EFI/OC` per file.
6. Write `EFI/KNOWN-GOOD.sha256` and `.txt`, each via `<name>.tmp` + fsync + rename (on a failure the `.tmp` files are removed).
7. `os.sync()`.
8. Finalise the history entry (`state: "done"`, or `"failed"`/`"aborted"` on a failure).

Steps 4-8 are one critical section: any exception there prints the USB state and the exact next command, and the entry recorded before the swap means a crash or kill still leaves what the USB rollback and gate A need. The read-backs in steps 3 and 5 may be served from the page cache; the owner's F8 boot is the real read test.

Only `EFI/OC`, `EFI/OC.new`, `EFI/OC.prev`, `EFI/OC.bad` and `EFI/KNOWN-GOOD.*` (plus their `.tmp`) on the USB are ever written. Siblings (`OC.prev`, `OC.bad`, `OC.new`, `OC.lock`) are never part of a tree, hash or copy. Each failure prints what the USB now holds and the next command:

| Failure | USB state | History `state` | Next step |
|---|---|---|---|
| Any gate, the backup (or its hash check), or steps 2-3 | `EFI/OC` untouched; `OC.new` removed | none | Fix the cause and rerun |
| Removing the old `OC.prev` or the first rename | `EFI/OC` untouched; `OC.new` removed; the message says if the older `OC.prev` was already (partly) removed | `aborted` (does not block a rerun) | Fix the cause and rerun |
| The second rename | The tool renames `OC.prev` back to `OC`; `OC.new` removed | `aborted` | Fix the cause and rerun |
| The second rename and the restore | No `EFI/OC`; `OC.prev` = previous known-good; `OC.new` = new tree | `failed` | `--promote --rollback --apply --pr X` (recovery, below) when `OC.prev` matches the record; otherwise **OWNER STEP**: copy the printed backup path |
| Step 5 (I/O error or hash mismatch) | New tree unverified, `OC.prev` = previous | `failed`, `known_good: "not-written"` | `--promote --rollback --apply --pr X`, fix the cause, promote again |
| Step 6 | New tree verified; manifest stale, no `.tmp` | `failed`, `known_good: "failed"` | Same; the tool exits non-zero and prints no success/F8 text |
| Killed after step 4 started | Any of the above (including no `EFI/OC`) | `swapping` | Gate A refuses a rerun; `--promote --rollback --apply` (verified through history; recovery when there is no `EFI/OC`) |

The except branch of steps 4-8 judges the USB from the disk (does `EFI/OC` exist, does `EFI/OC.new`), not from the step it believes it reached, and the record and message say what is actually there.

**Signals:** SIGTERM/SIGINT/SIGHUP before step 4 exit cleanly and remove the identity-bearing work dir; from step 4 through step 8 they are deferred until the critical section ends, then the tool exits non-zero ("promotion completed; signal N received after the swap"). The handler never raises: its message is best effort (a closed stderr is ignored). The same applies to the USB rollback's critical section. A SIGKILL cannot be caught: it leaves the history entry in `swapping` and the identity-bearing `staging/promote-*` work dir (gitignored) behind. Run `--apply` with a long Bash timeout (≥ 10 min) or in the background.

**The lock is not released by promote.** Release it only after the owner confirms the F8 daily boot, or after a USB rollback.

**One promote per PR until it is rolled back (gate A):** a promote is refused while this clone's last non-aborted promote-family entry for the PR is a `promote`, unless the USB already holds the tree that promote replaced (it never swapped, or it was rolled back from any clone) or the USB's `KNOWN-GOOD.txt` records a `promote-rollback` of the PR whose `sha_tree` is the USB's current tree (a rollback run from the other clone).

## USB rollback

`--promote --rollback --apply --pr <PR>` needs the marker naming the PR in state `held`, the USB `EFI/OC.prev`, and **`EFI/OC.prev` being the tree the promote of the PR replaced**: the USB's own `EFI/KNOWN-GOOD.txt` must say `action: promote`, that PR, and a `previous_sha_tree` equal to the digest of `OC.prev` (works from either clone, ADR-0011); if the file is missing, unreadable or not a promote of the PR (e.g. the step-5/6 failures), this clone's last non-aborted promote-family entry for the PR must be a `promote` with `sha_tree_usb_prev` equal to that digest. Otherwise it refuses and names the backup to restore from by hand (owner step). The dry run lists the same refusals. It records its entry (`state: "swapping"`) first, moves `EFI/OC` → `EFI/OC.bad` (replacing an older one) and `EFI/OC.prev` → `EFI/OC`, verifies the restored tree against `OC.prev` as read before the swap, regenerates `KNOWN-GOOD.*` (`.txt` notes "restored by rollback of promote for <PR>") and finalises the entry. It does not rebuild `EFI/OC.prev` and does not change the marker. A second rollback is refused while the PR's last promote-history entry is already a rollback (and, across clones, by the missing `OC.prev`).

**Unfinished rollbacks:** a `promote-rollback` entry in state `swapping` or `failed` counts as a rollback (for "already a rollback", the history fallback of the integrity check, and gate A) only when the USB `EFI/OC` digest equals its `sha_tree_usb_restored`; otherwise it is ignored like `aborted`. A rollback killed before its first rename can therefore be rerun, and the promote it never undid still blocks a new promote.

**Recovery (no `EFI/OC`):** when an interrupted promote left the USB without `EFI/OC`, `--promote --rollback --apply` renames `EFI/OC.prev` back to `EFI/OC` (and moves `EFI/OC.new`, if present, to `EFI/OC.bad`) when `OC.prev` passes the same integrity check; the entry carries `recovered: true`. Otherwise it refuses and prints the OWNER STEP restore with the backup path.

| Rollback failure | USB state | Next step |
|---|---|---|
| Removing the old `OC.bad` or `OC` → `OC.bad` | `EFI/OC` unchanged (message says if the older `OC.bad` was removed); entry `aborted` | Fix the cause and rerun the rollback |
| `OC.prev` → `OC` | The tool puts `OC.bad` back as `OC`: unchanged; entry `aborted` | Fix the cause and rerun the rollback |
| That and the restore | No `EFI/OC`; `OC.prev` = previous known-good; `OC.bad` = promoted tree | **OWNER STEP**: rename `EFI/OC.prev` to `EFI/OC` |
| Verify | `EFI/OC` = unverified restored tree, `OC.bad` = failed tree, no `OC.prev` | **OWNER STEP**: check the USB; the backup path is printed |
| `KNOWN-GOOD.*` write | The rollback itself succeeded: restored tree verified; manifest stale, no `.tmp`; exits non-zero | Fix the cause, then promote again (rewrites `KNOWN-GOOD.*`) |

## History entries (clone-local, home paths written as `~`)

- `stage` entries gain `pr`, `utc` (UTC ISO) and `sha_tree`.
- `promote`: `{utc, action, pr, sha_tree_internal, sha_tree_usb_new, sha_tree_usb_prev, daily_config (checkout-relative, "internal", or "outside-checkout:<file name>"; never a home path), profile_delta {key: [USB old, new]} (non-identity only, bytes as hex), backup (repo-relative), known_good ("written"|"failed"|"not-written"), state ("swapping"|"done"|"failed"|"aborted")}`.
- `promote-rollback`: `{utc, action, pr, sha_tree_usb_restored, sha_tree_usb_bad, known_good, state}` (+ `recovered: true` for the recovery).

## KNOWN-GOOD format

**Confirmed against the real USB (2026-12-12, read-only check):** the tool writes the format the USB already uses.

- `EFI/KNOWN-GOOD.sha256`: `shasum -a 256` lines `<64 hex>  ./BOOT/<relpath>` and `<64 hex>  ./OC/<relpath>`, sorted by path, relative to `EFI/`, so `cd EFI && shasum -a 256 -c KNOWN-GOOD.sha256` passes. It covers `EFI/BOOT` (hashed read-only, never written; its dotfiles such as `.contentFlavour` and `.contentVisibility` are kept) and `EFI/OC`. AppleDouble `._*` files and `.DS_Store` are never hashed or copied. After the rename the tool re-verifies the new manifest in-process (a `shasum -c` equivalent); a mismatch is a `KNOWN-GOOD.*` write failure.
- `EFI/KNOWN-GOOD.txt`: the header lines `Ryzentosh known-good EFI` and `Contains SMBIOS identity: do not publish.`, a `# …` comment line with the verify command, then `key: value` lines in this order: `utc`, `action` (`promote`|`promote-rollback`), `pr`, `sha_tree`, `opencore_version`, `previous_sha_tree`, `daily_config`, `profile_delta` (JSON), and for a rollback `note: restored by rollback of promote for <PR>`. The rollback parses these fields (prose and `#` lines are ignored). No identity, no paths beyond the checkout-relative daily-config source (`outside-checkout:<file name>` otherwise). The USB's earlier prose file is kept only in the backup. `EFI/._KNOWN-GOOD.txt` (AppleDouble) is left alone.
- **`sha_tree` (stable definition):** sha256 of the sorted `<hex>  OC/<relpath>` lines of the `OC` tree, skipping `._*` and `.DS_Store`. It is an OC-only digest, independent of the `BOOT` lines and of the `KNOWN-GOOD.sha256` file format; it is not the `shasum` of that file. History, gates and `KNOWN-GOOD.txt` all use this one definition.

## Consequences

- Agents (a tester or developer of the PR, sonnet or above, holding the lock) may promote; the owner's part is the F8 daily boot, any SIP/SecureBootModel change on the daily install (the tool refuses it), and the "OpenCore.efi changes" question the dry run raises (the owner is asked first; the F8 boot proves bootstrap compatibility). `guard_paths.py` is functionally unchanged: direct USB writes stay blocked for every session; only the message now points to `tools/efi-stage --promote`.
- **Not testable without hardware:** FSKit's auto-mount behaviour under the tool, FAT32 rename behaviour on macOS, and an actual promotion and USB rollback. The USB's `diskutil info` fields, its `EFI/` layout and the `KNOWN-GOOD` format were confirmed by a read-only check (2026-12-12); whether the real binaries carry a REL stamp is not assumed (without one the tool prints "unknown (no REL stamp)"). The PR's human test covers a real-USB dry run; the first real promotion follows `.agents/runbooks/promote-to-usb.md` with the owner present.
