# ADR-0012: Agent-run USB promotion (daily profile, kept identity, USB rollback) (#73)

- **Status:** Accepted (pending owner approval of PR #88)
- **Date:** 2026-12-12
- **Refs:** ownback/Ryzentosh#73 (investigation handoff on the issue). **Amends ADR-0006** (promotion was an owner copy) and **ADR-0011** (approval matrix: promotion was an owner step; "No override": one narrow approval flag, see decision 4). Builds on ADR-0008 (EFI lock per PR) and ADR-0010 (guard scope). Where they differ, this ADR wins for the topics below.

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
   - **SIP/SecureBootModel:** the dry run prints the `PROFILE_KEYS` table (internal tested, USB now, USB new; identity excluded). A change of `csr-active-config` or `SecureBootModel` between the USB's current config and the new one is a new SIP change: the PR thread asks the owner first (approval matrix), and `--apply` refuses it unless `--owner-approved-sip-change "<reason>"` is given (decision 4). `ScanPolicy`, `AllowSetDefault` and the other `PROFILE_KEYS` stay ungated: they are the expected dev → daily delta.
   - **`EFI/BOOT` on the USB is never written, copied or touched.** Its `BOOTx64.efi` is read only to print the bootstrap version next to the tree's `OpenCore.efi` version (from the `REL-NNN-YYYY-MM-DD` build string; `unknown` when not found). A mismatch is a warning, not a refusal; the F8 boot and the USB rollback cover it. The detection is pinned with fake binaries only; it has not been run against the real 1.0.8 bootstrap.
3. **Volume checks (tests use fake mount points).** An override (`RYZENTOSH_ESP_MOUNT` / `RYZENTOSH_USB_MOUNT`) takes `sudo`/`diskutil` from `PATH`, so it is refused, before any helper or `diskutil` call, when its realpath is `/Volumes` or under it (case-insensitive, symlinks resolved): an override can never reach a real ESP or USB, and a spoofed `diskutil` can never authorise a real volume. Without an override the tools always call `/usr/bin/sudo` and `/usr/sbin/diskutil` by absolute path. `efi_common.volume_problem(role)` generalises the ESP check: `internal` (partition UUID `63F7967D-…`, `/Volumes/NO NAME`, `RYZENTOSH_ESP_MOUNT`) and `usb` (volume UUID `09529A66-…`, `/Volumes/BIOS`, `RYZENTOSH_USB_MOUNT`). A missing mount point is mounted through the existing `ryzentosh-priv mount usb|internal` verb (no new helper verb, no reinstall); an already mounted volume (FSKit auto-mounts the USB at login) is used as it is, but its UUID and exact mount point are always checked (a second volume at `/Volumes/BIOS 1` is refused). The UUID must be the value of a `… UUID:` field of `diskutil info`, which tolerates `Partition UUID`, `Disk / Partition UUID` and `Volume UUID` (MBR FAT32). The variables move mount points for tests only; the UUID check always runs.

4. **One approval flag: `--owner-approved-sip-change "<reason>"`** (amends ADR-0011 "No override" for this case only). An agent passes it **only after the owner's explicit approval on the PR**. It lifts only the SIP/SecureBootModel refusal of `--promote --apply` (a refusal this ADR adds; before it, the delta was only reported), never another gate, lock or marker. It is refused with `--rollback`, without `--promote`, and when SIP and SecureBootModel do not change (no stale approval is recorded). The reason must be non-empty and contain no identity value and no path (no token starting with `/` or `~`); it goes into the history entry and `KNOWN-GOOD.txt`. The pinned no-override test allows exactly this one flag.

## PROFILE_KEYS

`Misc/Boot/InstanceIdentifier`, `Misc/Boot/Timeout`, `Misc/Security/ScanPolicy`, `Misc/Security/AllowSetDefault`, `Misc/Security/SecureBootModel`, `Misc/Debug/AppleDebug`, `Misc/Debug/Target`, `NVRAM/Add/7C436110-AB2A-4BBB-A880-FE41995C9F82/csr-active-config`.

## CLI and gates

`tools/efi-stage --promote --pr <PR> [--daily-config <plist>] [--kernel-patches PATH | --no-kernel-patches] [--apply]` and `tools/efi-stage --promote --rollback --pr <PR> [--apply]`. Main checkout only; `--apply` also from its root.

- **Dry run (default):** no lock needed; checks both UUIDs (mounting through the helper); prints the per-file diff of the new USB tree against the USB `EFI/OC`, the `PROFILE_KEYS` table, "identity equal to the USB's: yes/no (names)", the OpenCore and bootstrap versions, USB free space, and every refusal `--apply` would hit (exit 1 if any). It writes nothing to the USB (a leftover `EFI/OC.new` is only reported) and removes its identity-bearing work dir.
- **`--apply` gates, all checked before any write:** local lock for the PR; marker naming the PR in state `held`; internal `sha_tree` equal to the PR's last stage entry; **no unrolled promote of the PR** (refused while the PR's last promote-family history entry is a `promote`: "PR X already promoted and not rolled back: after the F8 daily boot is confirmed release the lock; otherwise `--promote --rollback --apply --pr X` first"); **something to promote** (the new tree's digest differs from the USB's current `EFI/OC`); a SIP/SecureBootModel change only with `--owner-approved-sip-change`; payload equality and the `PROFILE_KEYS`-only config delta; `InstanceIdentifier` equal to the USB's; identity equal to the USB's; `ocvalidate` clean (**fail closed: a missing `ocvalidate` is not clean**, unlike staging, which warns); USB `EFI/OC` present; free space ≥ 2× the tree size.

## Write order and failure states

1. Back up the USB `EFI/OC` and `EFI/KNOWN-GOOD.*` to `backups-local/usb-known-good/<UTC>/`.
2. Remove a leftover `EFI/OC.new` (reported).
3. Copy to `EFI/OC.new`; SHA-256 every file.
4. Remove the old `EFI/OC.prev`; rename `EFI/OC` → `EFI/OC.prev`; rename `EFI/OC.new` → `EFI/OC`.
5. Re-verify `EFI/OC` per file.
6. Write `EFI/KNOWN-GOOD.sha256` and `.txt`, each via `<name>.tmp` + fsync + rename.
7. `sync`.
8. Append the history entry.

Only `EFI/OC`, `EFI/OC.new`, `EFI/OC.prev`, `EFI/OC.bad` and `EFI/KNOWN-GOOD.*` (plus their `.tmp`) on the USB are ever written. Siblings (`OC.prev`, `OC.bad`, `OC.new`, `OC.lock`) are never part of a tree, hash or copy. Each failure prints what the USB now holds and the next command:

| Failure | USB state | Next step |
|---|---|---|
| Any gate, the backup, or steps 2-3 | `EFI/OC` untouched; `OC.new` removed | Fix the cause and rerun |
| Between the renames | The tool renames `OC.prev` back to `OC` | If that fails: one precise owner request (rename `EFI/OC.prev` back, or copy from the printed backup path) |
| Step 5 | New tree unverified, `OC.prev` = previous | `--promote --rollback --apply` (a history entry with `known_good: "not-written"` is recorded) |
| Step 6 | Tree in place; manifest stale | History records `known_good: "failed"`; the tool says so and names the next step: `--promote --rollback --apply --pr X`, fix the cause, promote again |

**The lock is not released by promote.** Release it only after the owner confirms the F8 daily boot, or after a USB rollback.

## USB rollback

`--promote --rollback --apply --pr <PR>` needs the marker naming the PR in state `held`, the USB `EFI/OC.prev`, and **`EFI/OC.prev` being the tree the promote of the PR replaced**: the USB's own `EFI/KNOWN-GOOD.txt` must say `action: promote`, that PR, and a `previous_sha_tree` equal to the digest of `OC.prev` (works from either clone, ADR-0011); if the file is missing, unreadable or not a promote of the PR (e.g. the step-5/6 failures), this clone's last promote-family entry for the PR must be a `promote` with `sha_tree_usb_prev` equal to that digest. Otherwise it refuses and names the backup to restore from by hand (owner step). The dry run lists the same refusals. It moves `EFI/OC` → `EFI/OC.bad` (replacing an older one) and `EFI/OC.prev` → `EFI/OC`, verifies the restored tree against `OC.prev` as read before the swap, regenerates `KNOWN-GOOD.*` (`.txt` notes "restored by rollback of promote for <PR>") and appends a `promote-rollback` entry. It does not rebuild `EFI/OC.prev` and does not change the marker. A second rollback is refused while the PR's last promote-history entry is already a rollback (and, across clones, by the missing `OC.prev`).

## History entries (clone-local, home paths written as `~`)

- `stage` entries gain `pr`, `utc` (UTC ISO) and `sha_tree`.
- `promote`: `{utc, action, pr, sha_tree_internal, sha_tree_usb_new, sha_tree_usb_prev, daily_config (repo-relative or "internal"), profile_delta {key: [USB old, new]} (non-identity only, bytes as hex), sip_change_approval (the reason or null), backup (repo-relative), known_good ("written"|"failed"|"not-written")}`.
- `promote-rollback`: `{utc, action, pr, sha_tree_usb_restored, sha_tree_usb_bad, known_good}`.

## KNOWN-GOOD format

**Pending confirmation:** the existing USB files could not be read (read-only check pending, Mac unreachable when this was written), so this is the handoff's fallback format. If the existing files use a usable format, a follow-up changes the one writer function (`known_good_texts` in `tools/efi-stage`) and its tests.

- `sha_tree` = sha256 of the tree manifest below, so it equals `shasum -a 256 EFI/KNOWN-GOOD.sha256`.
- `EFI/KNOWN-GOOD.sha256`: `shasum -a 256` lines `<hex>  OC/<relpath>`, sorted by path, so `cd EFI && shasum -a 256 -c KNOWN-GOOD.sha256` works.
- `EFI/KNOWN-GOOD.txt`: a `# …` header line, then `key: value` lines in this order: `utc`, `action` (`promote`|`promote-rollback`), `pr`, `sha_tree`, `opencore_version`, `previous_sha_tree`, `daily_config`, `profile_delta` (JSON), `sip_change_approval` (the reason, or `none`), and for a rollback `note: restored by rollback of promote for <PR>`. No identity, no paths beyond the repo-relative daily-config source.

## Consequences

- Agents (a tester or developer of the PR, sonnet or above, holding the lock) may promote; the owner's part is the F8 daily boot and the SIP/bootstrap questions the dry run raises. `guard_paths.py` is functionally unchanged: direct USB writes stay blocked for every session; only the message now points to `tools/efi-stage --promote`.
- **Not testable without hardware:** real `diskutil` output for the USB, FSKit's auto-mount, FAT32 rename behaviour on macOS, the OpenCore version string in the real binaries, and an actual promotion and USB rollback. The PR's human test covers a real-USB dry run; the first real promotion follows `.agents/runbooks/promote-to-usb.md` with the owner present.
