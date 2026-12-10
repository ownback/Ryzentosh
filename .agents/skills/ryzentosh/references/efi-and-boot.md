# EFI and boot-test policy

## The two EFIs (identify them by UUID, never by volume name)

> **Boot model (ADR-0006, accepted 2026-11-27: B-manual):** the BIOS boots the **USB known-good first**. The internal `EFI/OC` is the **candidate**: the staging session (the tester or developer of the PR thread under test, ADR-0008) stages it and its PR thread asks the owner, "candidate staged, please boot internal", and the owner picks it with F8. Any later reboot (panic, power-cycle) comes back on the USB by itself. A test result counts only when the boot report says `booted_from: internal`. Root actions (mounting the ESPs, reboot) go through `sudo -n /usr/local/libexec/ryzentosh-priv` (no password). Until the owner has switched the BIOS to USB-first and that boot's report shows `booted_from: usb` with no flags, nothing is staged.


| Role | Disk | UUID | Notes |
|---|---|---|---|
| **Known-good** (default boot, BIOS USB-first) | USB stick, volume "BIOS", MBR/FAT32 | volume `09529A66-EA62-3722-B753-6172ED2D3E2F` | `EFI/BOOT/BOOTx64.efi` (OpenCore 1.0.8 bootstrap) + `EFI/OC`. `EFI/KNOWN-GOOD.{txt,sha256}` records what it is |
| **Candidate** | Internal ESP `disk0s1`, volume "NO NAME" | partition `63F7967D-8567-4B43-A507-CEB98095FF48` | **Shared with Omarchy Linux.** Write only `EFI/OC`, `EFI/OC.prev`, `EFI/OC.bad`, `opencore-*.txt`, `RYZENTOSH-BRIDGE/` |

**Never touch on the internal ESP:** `EFI/BOOT` (it is **Limine**, not OpenCore), `EFI/limine`, `EFI/Linux`, `EFI/arch`, `limine.conf`, `loader/`, `666a6cbfa3c24f47a6865da2e07f2d64/`. The PreToolUse hook enforces this.

**Live EFI state is local-only** (ADR-0008): `.agents/state/local/efi-state.yaml` (what is on each ESP) and `.agents/state/local/efi-history.jsonl` (one line per stage/rollback, appended by `tools/efi-stage`) live on the staging machine, gitignored, never committed. `tools/efi-stage --apply` seeds both from their tracked namesakes in `.agents/state/` on first use (after the lock/`--pr` check, before touching the ESP); the tracked copies are **frozen history** (do not edit them; pulls never touch the live files). EFI milestones (staged, promoted, rolled back) go into the control-plane `docs/LLMs/STATE.md` through control-plane PRs. Re-check the UUIDs with `diskutil info` before every write. Disk numbers change between boots.

## One EFI change at a time

- Lock: `.agents/state/locks/efi.lock` (JSON: holder, PR, reason, created). **The session doing the staging holds it** (ADR-0008): only a tester or developer running on sonnet or above, of the PR thread under test. **Acquire the EFI lock before staging; release it only after promotion or rollback, from a session of the same PR.** Acquire with `tools/efi-lock acquire --pr <https://github.com/O/R/pull/N or O/R#N> --reason <...>` (atomic; the PR format is validated); stage with `tools/efi-stage <dir> --apply --pr <same PR>` and roll back with `tools/efi-stage --rollback --apply --pr <same PR>` (both refuse a different PR); release with `tools/efi-lock release --pr <same PR>`. A lock without a PR (legacy) is refused by every command; the owner inspects and removes it by hand. The Root Orchestrator no longer stages or holds the lock.
- `tools/efi-lock` and `tools/efi-stage` run only from the control-plane **main checkout** on the machine whose ESP is written (on the Mac: `ssh <mac> 'cd ~/Projects/Ryzentosh && tools/efi-lock ...'`). Both refuse to run from a worktree copy (`git rev-parse --git-dir` differs from `--git-common-dir`), and `acquire`/`release`/`--apply` also require that main checkout as the working directory, so the lock file has exactly one location. The lock file records `holder: staging-session`; its PR and reason identify the holding thread.
- **Fail closed until a lock-checking tool exists:** promotion to the USB and every direct write to an ESP, the USB, `/Library/Extensions` or launch daemons/agents (`cp`, `rsync`, PlistBuddy Set, `kmutil install`, ...) are unavailable to every agent session, whatever its cwd. The only exception is the Linux bridge mailbox `RYZENTOSH-BRIDGE/` on the internal ESP, which needs no lock (see below). Agents touch the internal ESP only through `tools/efi-stage` (stage or `--rollback`). For a step that needs a direct write, the PR thread ends that step with one precise owner request. The PreToolUse hook (`guard_paths.py`) blocks these writes for every session, lock or not; `tools/efi-stage` writes in-process, so it is the only path. The guard resolves relative targets against the session cwd and in-command `cd`, follows symlinks (realpath), and also covers the Linux mounts (`/boot`, `/efi`, `/run/media/*/BIOS`) and the unlabelled `/Volumes/EFI`; `permissions.deny` in `.claude/settings.json` adds defense in depth; reads stay unguarded (ADR-0009). Only `EFI/OC*`, `opencore-*.txt` and `RYZENTOSH-BRIDGE/` are writable; the Linux ESP files stay untouchable; NVRAM reset still needs the owner.
- One change = one PR in one project repo, plus its `config.plist` diff in a Ryzentosh-EFI PR.
- While the lock is held, nobody else stages, boots or edits an ESP.

## Test boot (one-shot)

1. `tools/efi-stage <candidate-dir>` (dry run by default: stages into `temp/efi-dryrun/`, runs `ocvalidate`, prints the diff against the live `EFI/OC`) comes first, always. Then `tools/efi-stage <candidate-dir> --apply --pr <PR>` (lock held for that PR): verifies the partition UUID, backs up the current `EFI/OC` to `backups-local/efi/<timestamp>/` and to `EFI/OC.prev`, copies the candidate (with the injected kernel patches and the private SMBIOS identity from `.private/`) to `EFI/OC`, verifies the SHA-256 of every copied file, and appends an entry to the local `.agents/state/local/efi-history.jsonl`. It does not write `efi-state.yaml`; update the local `.agents/state/local/efi-state.yaml` by hand when the ESP contents change.
2. The PR thread ends with one precise owner request: "Candidate <PR> staged, please boot internal (F8 → internal). If it hangs, power-cycle: it comes back on the USB." Batch test boots: each one needs the owner.
3. The owner reboots into the candidate (or the staging session reboots and the owner presses F8). Rebooting needs no owner approval.
4. **Failure handling:** a panic or a power-cycle comes back on the USB known-good by itself (F8 is a one-time choice). The panic report lands in `/Library/Logs/DiagnosticReports` on that next boot. Then restore `EFI/OC.prev` with `tools/efi-stage --rollback --apply --pr <PR>`, or leave it and re-stage. There is no serial console, SSH or second machine, so every piece of evidence must persist on disk.
5. After login, the **boot reporter** (`tools/boot-report`, LaunchAgent `org.ryzentosh.boot-report`, installed with `tools/launchd/install-boot-report.sh`; control-plane test infra, never shipped) writes `logs-local/boot-<ts>/report.json` plus raw files. The report covers: which ESP booted (matched through the OpenCore log for this boot, named in UTC), the OpenCore version, firmware BootOrder/BootNext, boot-args, the SIP state, `amfi_relaxed`, third-party kexts, panics and crash counts since boot, displays, `log show --last boot` (Ryzentosh subsystems + kernel faults) and an IOPCIDevice ioreg dump. It pings through `tools/ping` when it raises `flags` (panic, crash loop, BootOrder changed, different ESP). T3 starts on its own (`local.t3code.autostart`), so the PR thread's tester reads the newest report when the thread resumes.
6. **Promotion (owner step for now):** if the feature tests and the regression suite pass, the PR thread ends with one owner request to promote: copy the candidate to the USB (the previous USB tree becomes `EFI/OC.prev` on the USB) and regenerate `KNOWN-GOOD.*`. No agent session writes the USB until `tools/efi-stage --promote --apply` (with a USB volume-UUID check and the lock check) exists. After the owner confirms, the PR thread has the developer tag Ryzentosh-EFI and update COMPATIBILITY_MATRIX, and the staging session releases the lock.
7. **Rollback:** `tools/efi-stage --rollback --apply --pr <PR>` restores `EFI/OC.prev` to `EFI/OC` on the internal ESP; mark the PR as failed, attach the report, and release the lock (`--pr` of the same PR).

## Approval matrix

- **No approval needed:** reboot, staging to the internal ESP through `tools/efi-stage` (allowed paths only, lock held).
- **Owner performs (until a lock-checking tool exists):** promotion to the USB and any direct ESP, USB or `/Library` write.
- **Needs the owner present:** every candidate test boot (F8 → internal).
- **Ask the owner first:** macOS reinstall, NVRAM reset, BIOS settings (incl. enabling the iGPU), anything on the user data volume, anything on the Linux partition, archiving or deleting repos, SIP/AMFI changes that are new, turning off `RequestBootVarRouting` / agent-set BootNext (ADR-0006 optional step).

## Linux bridge (Omarchy on disk0s2)

Omarchy can provide ground truth on the same hardware: amdgpu/umr register and DCN traces, EDID, ACPI dumps, Wi-Fi/BT firmware behaviour. Its root is LUKS-encrypted, so each Linux boot needs the owner. Protocol:

- `/Volumes/NO NAME/RYZENTOSH-BRIDGE/inbox/NNNN-<task>.md`: self-contained instructions for the T3 agent the owner runs in Linux (commands, expected outputs, where to write them, a safety note).
- `.../outbox/NNNN-<task>/`: results, logs, and a `DONE` file with a summary. Keep the ESP under 1 GB used. Bulky data stays on the Linux disk and gets summarised.
- Ping the owner: "Bridge task NNNN ready, please boot Omarchy."
