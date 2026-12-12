# ADR-0006: Boot-test mechanism (USB known-good first, candidate by F8) (amended by ADR-0011)

> **Amended by ADR-0011 (2026-12-11):** the "BIOS boots the USB first" decision below no longer holds. Since the owner's 2026-12-04/05 decisions the internal `EFI/OC` is BIOS boot #1 (work/candidate EFI, dev install) and the USB boots the daily install only via F8; nothing falls back to the USB by itself. The staging, rollback and promotion mechanics below still apply. See ADR-0011.

> **Amended by ADR-0012 (2026-12-12):** promotion is no longer a verbatim owner copy of the internal `EFI/OC`. `tools/efi-stage --promote` (run by the lock-holding tester or developer) writes the USB with the **daily** profile (payload byte-identical to the tested tree, `config.plist` differing only at `PROFILE_KEYS`, identity kept), regenerates `KNOWN-GOOD.*`, and keeps the lock until the owner confirms the F8 daily boot; `--promote --rollback` restores the USB's `EFI/OC.prev`. See ADR-0012.

Status: **accepted: option B-manual** (owner, 2026-11-27, relayed by the Set-Up Agent Helper; recorded by the Root Orchestrator). It replaces the option C proposal below, which is kept for the record. Date: 2026-11-27.

## Facts (verified 2026-11-27)
- The firmware boots the **internal** NVMe first. The owner picks the USB via F8 when needed. The 12:52 reboot went through the internal OpenCore (its log `opencore-2026-11-27-115226.txt` is on the internal ESP).
- The internal `EFI/BOOT/BOOTX64.EFI` is Limine. OpenCore has `LauncherOption=Disabled`, so how the firmware reaches `\EFI\OC\OpenCore.efi` is unknown (probably a `Boot####` entry created from Linux). Bridge task 0001 (`efibootmgr -v`) settles it.
- `UEFI/Quirks/RequestBootVarRouting=true`: macOS writes to `Boot*` variables are redirected to OpenCore's GUID, so macOS **cannot** set the firmware's `BootNext`. `bless --nextonly` and `nvram …:BootNext` don't reach the firmware.
- The owner's current model (USB = known-good, internal = candidate) gives **no automatic fallback**, because the firmware boots internal first. A broken candidate means the owner presses F8.
- OpenCore reads `config.plist`, ACPI, Drivers and Kexts from the directory of its own `OpenCore.efi`, so a second, separate tree on the same ESP is possible.
- Root actions go through `/usr/local/libexec/ryzentosh-priv` (installed, owner-approved).

## Options
| | Layout | One-shot | Fallback on panic/hang | Cost |
|---|---|---|---|---|
| A | Keep today's layout: internal `EFI/OC` = candidate, USB = known-good | none (always boots the candidate) | owner presses F8 | No change. No unattended recovery |
| B | BIOS: USB first. Candidate on internal, chosen once via firmware `BootNext` | needs firmware BootNext, so `RequestBootVarRouting=false` on the USB config | automatic: the USB is the default | BIOS change + quirk change; the USB must stay plugged in |
| **C** | Internal `EFI/OC` = **known-good** (the default today). Candidate in `EFI/OC-TEST/` with its own `OpenCore.efi`. USB = offline copy of the previous known-good | `ryzentosh-priv oneshot-internal-test` sets firmware `BootNext` to an entry for `\EFI\OC-TEST\OpenCore.efi` | **automatic**: BootNext is consumed once, so any reboot after a panic returns to `EFI/OC` | `RequestBootVarRouting=false` in the known-good config |

## Decision (accepted 2026-11-27): B-manual
- **The owner sets the BIOS to boot the USB first.** The default boot is always the USB known-good.
- The **internal `EFI/OC` is the candidate.** The staging session stages it (`tools/efi-stage`, EFI lock held; since ADR-0008 the EFI PR thread's tester or developer, previously the Orchestrator), then the PR thread asks the owner: "candidate staged, please boot internal". The owner picks the internal entry with F8.
- **Fallback is automatic in practice:** the F8 choice is a one-time choice, so any reboot after a panic, and any power-cycle after a hang, comes back up on the USB known-good. No OpenCore config change is needed: `RequestBootVarRouting` stays as it is.
- **Promotion** = copy the tested internal `EFI/OC` to the USB (the previous USB tree becomes `EFI/OC.prev` on the USB), regenerate `KNOWN-GOOD.*`, tag Ryzentosh-EFI. **Rollback** = restore `EFI/OC.prev` on the internal ESP (or just leave the USB as it is and re-stage).
- The boot reporter's `booted_from` (internal | usb) is the proof of which tree a test ran on. A test result counts only with `booted_from: internal`. A boot without it is a known-good boot.
- **First check:** the owner's first USB-first boot is also the first real boot test of the USB known-good. The staging session verifies `booted_from: usb` and no flags in that boot report before staging anything.
- Cost: every candidate test needs the owner at the machine for one F8 press. So test boots are batched, and Project Architects keep their experiment lists short. The USB must stay plugged in.

## Optional later step (needs the owner's approval first)
Remove the F8 step by having an agent set the firmware `BootNext` to the internal OpenCore entry (one boot only, then back to the USB). That needs `RequestBootVarRouting=false` in the **USB** config (its own EFI PR) and the `Boot####` number from bridge task 0001 (`efibootmgr -v`). Risk as described for option C: macOS could rewrite `BootOrder`. `tools/boot-report` already flags BootOrder changes.

## Superseded proposal: option C (not adopted)
- Promotion = copy `EFI/OC-TEST` → `EFI/OC` (the old `EFI/OC` goes to `EFI/OC.prev` and to the USB as the offline previous state). This keeps the owner's rule "USB holds the previous EFI", and makes rollback automatic instead of F8-only.
- Risk with routing off: macOS can rewrite the firmware `BootOrder` (Startup Disk pane, installers) to `Boot0080` = boot.efi without OpenCore. Mitigations: never use the Startup Disk pane; OS updates stay off and `BlacklistAppleUpdate` stays true; `tools/boot-report` checks `BootOrder` after every boot and pings if it changed. Recovery = F8 → USB.
- A hang (no reboot) still needs the owner to power-cycle. After that the machine is back on the known-good automatically.

### Its implementation plan (not adopted)
1. Bridge task 0001: `efibootmgr -v` (find the OpenCore entry).
2. Known-good change (its own EFI PR, the first one): `RequestBootVarRouting=false`, plus removing the leftover boot-args. Tested the current F8 way, with the USB as fallback.
3. `ryzentosh-priv oneshot-internal-test` (bless `--file /Volumes/NO NAME/EFI/OC-TEST/OpenCore.efi --setBoot --nextonly`), `tools/efi-stage` targeting `EFI/OC-TEST`, guard writable paths += `EFI/OC-TEST`.
4. A dry run, then the first real one-shot boot of an unchanged copy (OC-TEST = copy of OC) to prove the mechanism.
