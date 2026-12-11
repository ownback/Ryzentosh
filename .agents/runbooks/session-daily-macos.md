# Session: the owner's daily macOS (Vermilion), read-only data collection

For the T3 Code agent on the owner's **daily** macOS: the iCloud install, booted from the USB known-good EFI via the BIOS boot menu (F8) → `BIOS` stick → OpenCore picker. The dev install ("Ryzentosh", internal EFI = BIOS boot #1) is not running meanwhile. The Root Orchestrator runs on the Dell and isn't linked to this machine in T3; results travel through the shared ESP mailbox (RYZENTOSH-BRIDGE).

**This is the owner's personal install. Everything here is read-only.** Never:
- install, uninstall or update anything; never change a system setting, NVRAM or SIP;
- write to any EFI partition other than `RYZENTOSH-BRIDGE/outbox/` on the internal ESP;
- touch the `BIOS` USB stick; never reboot;
- read `.private/` or the owner's personal files (mail, photos, documents).
Privacy: no serial numbers, hardware UUIDs, MAC addresses, Apple ID or personal names in any output; redact them as `<redacted>`.

## 0. Sync (2 min)
1. `cd` to the control-plane clone on this disk (normally `~/Projects/Ryzentosh`), then `git pull --ff-only`. Run `/ryzentosh`. **You're a session worker with the brief below, not an Orchestrator or Architect.**
2. That clone holds a stale EFI lock from PR #25 (2026-12-05). Run `tools/efi-lock status`; if the local lock still shows PR #25, `tools/efi-lock release --pr <the PR shown by status>` (only after the owner confirms; this clone must never adopt it, and it comes before any other use of `efi-lock` or `efi-stage` here, per the ADR-0011 rollout order). Releasing the local lock removes the ESP marker only when it names the same PR, so it leaves another PR's marker alone. A rollback does not need this step: it works for the PR the ESP marker names, with or without a local lock (`.agents/runbooks/rollback-from-daily.md`). For a **bad boot** use that runbook instead of this one.
3. Mount the internal ESP: `sudo -n /usr/local/libexec/ryzentosh-priv mount internal`. It shows up as `/Volumes/NO NAME`. If the helper refuses, write "no ESP access" in your final message and keep results in `~/ryzentosh-session/` instead.
4. `mkdir -p ~/ryzentosh-session && cp -R "/Volumes/NO NAME/RYZENTOSH-BRIDGE/files/rb0010" ~/ryzentosh-session/`. That folder holds the prebuilt `macos-gpu-probe` binary, `macos-gpu-probe.sh` and `web-gpu-report.html`.

## 1. GPU probe (RB-0010 cell U1), about 5 min
- In this T3 terminal (it runs in the logged-in GUI session, which the display section needs): `cd ~/ryzentosh-session/rb0010 && sh macos-gpu-probe.sh > gpu-daily.txt 2>&1`.
- Safari page (optional): `open -a Safari web-gpu-report.html`. If you can read the result without changing any setting, save its text as `web-safari.txt`; otherwise write "Safari part skipped".
- This is the first run of the Metal code paths on a real Metal device. If the probe binary crashes, keep the crash report name and the last 30 lines, and continue.

## 2. Non-GPU baselines for the first release, about 10 min
The daily runs the live stack the owner uses every day: Vermilion, UTBMap/USBToolBox, SMCProcessorAMD, MtkWireless and so on. What works here is the parity reference for the release. One file per item, all redacted.
1. **USB (PLATFORM port map):**
   - `system_profiler SPUSBDataType -detailLevel mini`;
   - `ioreg -p IOService -lw0 -r -c AppleUSBHostPort | grep -E '"(port|UsbConnector|kUSBSleepPortCurrentLimit|name)"|AppleUSBHostPort'` (port names, connector types, which are populated).
2. **NVMe:** `system_profiler SPNVMeDataType`, plus `ioreg -lw0 -r -c IONVMeController | grep -iE 'built-in|Physical Interconnect Location|APST|power'`.
3. **Audio, Ethernet, Bluetooth:**
   - `system_profiler SPAudioDataType SPEthernetDataType SPBluetoothDataType`. Redact MACs and paired device names.
4. **Power and sleep:**
   - `pmset -g`, `pmset -g cap`, `pmset -g assertions`;
   - `pmset -g log | grep -E 'Sleep|Wake|DarkWake' | tail -40`.
5. **CPU and sensors:**
   - `sysctl machdep.cpu | grep -vE 'serial'`;
   - `ioreg -lw0 -r -c SMCProcessorAMD | head -80`, if the class is present;
   - `kextstat -l | grep -v com.apple` (third-party kexts loaded).
6. **Continuity readiness, read-only:**
   - `system_profiler SPAirPortDataType`, with MACs and the network name redacted;
   - `defaults read ~/Library/Preferences/ByHost/com.apple.coreservices.useractivityd.plist 2>/dev/null | head`.
7. **Boot facts:**
   - `nvram -p | grep -E 'boot-args|csr-active-config'`;
   - `csrutil status`;
   - `sysctl kern.osversion kern.bootargs`;
   - `system_profiler SPSoftwareDataType | grep -E 'System Version|Kernel|Secure|Boot Mode'`.

## 3. Results
- Put everything into `"/Volumes/NO NAME/RYZENTOSH-BRIDGE/outbox/daily-20261207/"`, under 20 MB.
- Finish with `DONE`, five lines:
  - what ran;
  - whether the Metal probe ran and which GPU families it reported;
  - Safari done or skipped;
  - anything that looks broken compared with a real Mac;
  - anything unexpected.
- Then `sudo -n /usr/local/libexec/ryzentosh-priv unmount internal`.
- Tell the owner in chat that you're done. The thread that owns this bridge task collects the outbox at the next dev-bench boot.

## Owner's message (paste into the T3 agent on the daily macOS)
> You are a Ryzentosh session agent on my daily macOS (read-only, it's my personal install). In the control-plane clone run `git pull --ff-only`, then follow `.agents/runbooks/session-daily-macos.md` exactly. Don't change, install or reboot anything; ask me only if something needs a change. Tell me when DONE is written.
