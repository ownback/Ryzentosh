# RYZENTOSH-BRIDGE: macOS ⇄ Omarchy (Linux) task mailbox

Lives on the shared ESP: macOS `/Volumes/NO NAME/RYZENTOSH-BRIDGE/`, Linux `/boot/RYZENTOSH-BRIDGE/` (Omarchy mounts the ESP at /boot; check with `findmnt /boot`).
Source of truth for task texts: `ownback/Ryzentosh` → `tools/bridge/inbox/`. The thread that owns the bridge task copies them to the ESP with `tools/bridge-sync`.

## For the agent running in Linux (T3 Code in Omarchy)
1. Read this README, then every `inbox/NNNN-*.md` that has no matching `outbox/NNNN-*/DONE`.
2. Each task says whether it is **read-only** or **changes something**. Run read-only tasks straight away. For tasks that change something, show the owner the exact plan and wait for an explicit "yes" in chat.
3. Write results to `outbox/NNNN-<slug>/` (plain text or JSON). Finish with `outbox/NNNN-<slug>/DONE`, a 5-line summary: what ran, what was found, anything unexpected.
4. Keep outbox data small: the ESP has about 1.5 GB free and is shared with the bootloaders. Anything over 50 MB goes to `~/ryzentosh-bridge/NNNN/` on the Linux disk. Write a pointer to it in DONE.
5. **Privacy:** no serial numbers, MAC addresses or SMBIOS identity in outbox files. Redact them as `<redacted>`.
6. **Never touch** `/boot/EFI/OC*`, `/boot/EFI/BOOT`, `/boot/limine*`, `/boot/EFI/Linux` and `/boot/loader`, unless a task explicitly says so and the owner approved it.
