# 0002: Make room for a macOS dev volume (CHANGES THE DISK: owner approval + backup first)

Goal: about 250 GB more for macOS development by shrinking the Omarchy partition (`disk0s2`, LUKS2 → btrfs, about 890 GB) and leaving **unallocated space directly after partition 2**, where macOS then creates a separate APFS container "Ryzentosh-Dev".

**Update 2026-12-04 (owner is in Omarchy for this):** Step A was done on 2026-11-27 (`outbox/0002-disk-resize/plan.txt`, keep it). The owner now wants Step B. The new space becomes a separate APFS container for a macOS **test installation** (GPU driver tests) and development. Order:
1. **Re-check Step A today, read-only:** the same commands as below. Write `outbox/0002-disk-resize/recheck-20261204.txt`. If any number differs from plan.txt (used space, LUKS offset/size, partition starts/ends, swapfile resume_offset), recompute the sizes and show the owner the differences.
   Also run these read-only checks and write them into the same file. Mask UUIDs, PARTUUIDs and the username, and leave out salts and digests:
   `lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS` · `sudo parted /dev/nvme0n1 unit s print free` · `sudo cryptsetup luksDump /dev/nvme0n1p2 | grep -v -i -e salt -e digest` · `cat /etc/crypttab /etc/fstab` · `grep -E '^(HOOKS|MODULES)' /etc/mkinitcpio.conf` · `cat /proc/cmdline` · `sudo btrfs device stats /` · `sudo btrfs qgroup show /` · `sudo btrfs balance status /` · `sudo btrfs scrub status /` · `swapon --show` · `sudo btrfs inspect-internal map-swapfile -r /swap/swapfile` · `systemctl list-timers --all | grep -i -E 'snapper|btrfs|scrub|balance|trim'` · `sudo nvme smart-log /dev/nvme0n1` · `sudo journalctl -k -b | grep -i -E 'btrfs|nvme|i/o error|csum' | tail -50`.
   **Stop before Step B if:** any btrfs device-stats counter is non-zero, SMART shows media errors or critical warnings, a balance or scrub is running, or the kernel log shows I/O or checksum errors. Pause snapper and scrub/balance/trim timers that would fire during the resize, and restart them afterwards.
2. Show the owner the exact Step B commands with today's numbers. Ask them to confirm that **personal files are backed up** and wait for an explicit "yes" in chat.
3. Run Step B one command at a time, run each check, and **stop at the first warning or mismatch**. A mismatch in step 4 (resume_offset) means: stop, don't edit `/boot/limine.conf`, report.
4. Write `outbox/0002-disk-resize/DONE` with the final `parted ... unit MiB print`, `cryptsetup status root`, `btrfs filesystem show /`, and whether Omarchy rebooted and mounted fine.

**Step A: plan only (read-only).** Write `outbox/0002-disk-resize/plan.txt` with:
- `btrfs filesystem usage /` and `df -h /`: is there enough free space? Need ≥ 250 GB free, plus 20% headroom.
- `cryptsetup status root` (LUKS2 header and segment size), `lsblk`, `sudo parted /dev/nvme0n1 unit MiB print`.
- The exact command sequence with computed sizes:
  1. `btrfs filesystem resize -260G /` (shrink the FS first, with a margin)
  2. `cryptsetup resize root --size <sectors>` (the LUKS mapping, slightly larger than the FS)
  3. `parted /dev/nvme0n1 resizepart 2 <new-end-MiB>` (the partition; end ≥ the LUKS end)
  4. Verify: `btrfs check --readonly` is not possible while mounted, so `btrfs scrub start -B /` and a reboot into Omarchy.
- Whether the btrfs snapshots (snapper) have to be pruned first.

**Step B: execute, only after the owner says "yes" in chat** and has a backup of the personal files. Run the steps one at a time, and stop at the first warning. Record every command and its output in `outbox/0002-disk-resize/log.txt`. Do not touch partitions 1 and 3.

macOS side, done by the Orchestrator afterwards: `diskutil addPartition disk0s2 APFS Ryzentosh-Dev 0` (owner-approved; the guard needs `RYZENTOSH_OWNER_APPROVED=1`).
