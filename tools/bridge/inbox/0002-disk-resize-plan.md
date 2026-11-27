# 0002: Make room for a macOS dev volume (CHANGES THE DISK: owner approval + backup first)

Goal: about 250 GB more for macOS development by shrinking the Omarchy partition (`disk0s2`, LUKS2 → btrfs, about 890 GB) and leaving **unallocated space directly after partition 2**, where macOS then creates a separate APFS container "Ryzentosh-Dev".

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
