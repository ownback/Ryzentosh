# 0007: Omarchy session with the iGPU on: GPU probes, iGPU VBIOS, and non-GPU baselines for the first release (read-only, except one optional step)

**Status: scheduled. The owner boots Omarchy with the iGPU enabled in the BIOS and starts a T3 agent with the message in "Owner's message" below.**

Who: the T3 Code agent in Omarchy (Linux on this machine, booted from the internal disk via the BIOS boot menu (F8) → Limine). The macOS dev bench is down while this runs. README.md applies (privacy, outbox, never touch EFI/limine/loader files).

Why:
- RB-0010 (GPU API matrix, `ownback/Ryzentosh` → `docs/Hardware/GPU_API_MATRIX.md`) needs the Linux column measured on this machine, for both GPUs. Cells U2–U7.
- Ryzentosh-GPU#46 needs the iGPU's VBIOS facts, which are only readable with the iGPU on.
- **The first non-GPU release** (owner, 2026-12-07: ACPI, PLATFORM, CPU, EFI first) needs Linux-side ground truth for the hardware. Linux sees the hardware without any macOS patches.

Root: several reads below need root. First try `sudo -n true`.
- If it works, do the root parts.
- If it doesn't, **don't ask the owner for a password**. Do every non-root part, list the root parts you skipped in DONE, and keep the session running. The Orchestrator (on the Dell) will try to run them over Tailscale ssh.

Files: `files/probes/` next to this inbox (`linux-gpu-probe.sh`, `web-gpu-report.html`). Copy them to `~/ryzentosh-bridge/0007/` and run them from there; bulky output goes there too.

## Part A: GPU (RB-0010, GPU#46), read-only, about 15 min
1. `sh linux-gpu-probe.sh > gpu-user.txt 2>&1`. If root works, also `sudo sh linux-gpu-probe.sh --no-media > gpu-root.txt 2>&1`.
   - The probe lists missing tools. **Don't install anything**; the list is the result.
2. Open `web-gpu-report.html` in Chromium and in Firefox, in real windows (not headless), and save each page's text output. Also save the text of `chrome://gpu`.
   - If you can't drive a browser, write "browser part skipped" in DONE.
3. iGPU facts for GPU#46:
   - `lspci -nnk -s` for both GPUs (1002:744c and 1002:164e) and the iGPU's audio function;
   - `cat /sys/class/drm/card*/device/{vendor,device,boot_vga}` with the card mapping;
   - with root: the iGPU VBIOS size, `sha256sum` and the first 64 bytes as hex, from `/sys/kernel/debug/dri/<N>/amdgpu_vbios` if present, or the VFCT table. **Never commit or outbox the VBIOS binary itself**; keep it in `~/ryzentosh-bridge/0007/` and put only the size and hash in the outbox;
   - `cat /sys/kernel/debug/dri/<N>/amdgpu_firmware_info` for both GPUs (root).
4. Which connector the monitor is on, and which GPU drives it (`/sys/class/drm/card*-*/status` and `enabled`). Don't move cables.

## Part B: non-GPU baselines for the first release, read-only, about 15 min
Write each item to its own file. Redact serials, UUIDs of disks/boards and MAC addresses as `<redacted>`.
1. **ACPI (Ryzentosh-ACPI):**
   - with root: `acpidump -b` into `~/ryzentosh-bridge/0007/acpi/` (binaries stay local), then `iasl -d` there if iasl exists;
   - for the outbox: the table list with OEM IDs and lengths (`acpidump -s`), and `grep -l` hits for `_PRW`, `SBUS`, `PNP0C09`/`EC`, `_S3`, and `GPP0`/`GPP7` in the .dsl files;
   - without root: `ls /sys/firmware/acpi/tables/` and `dmesg | grep -i acpi | head -100`.
   - Answer Ryzentosh-ACPI#5: does Linux see the Darwin-only gate in our SSDTs as inactive? Our SSDTs are loaded only by OpenCore, so under Limine they should be absent. Confirm they don't appear in the table list.
2. **USB (Ryzentosh-PLATFORM, port map):**
   - `lsusb -t` and `lsusb`;
   - for each bus/port: `/sys/bus/usb/devices/*/{product,manufacturer,speed,removable}` and the port `connect_type`, from `/sys/bus/usb/devices/*/port/connect_type` or the `usb*-port*` paths;
   - the xHCI controllers with PCI addresses.
   - This is the reference for checking `src/usb/b650e-i.json` against the real topology.
3. **NVMe (PLATFORM):**
   - `nvme id-ctrl /dev/nvme0 -H | grep -iE 'apsta|apst|ps [0-9]|npss|model|firmware'` (root; skip if not installed);
   - `cat /sys/module/nvme_core/parameters/default_ps_max_latency_us`;
   - with root: `lspci -vv` for the NVMe's LnkCap/LnkSta and ASPM lines.
4. **Ethernet I225-V and audio:**
   - `lspci -nnk` for the I225-V;
   - `ethtool -i <iface>` (driver and firmware only);
   - `aplay -l`, `arecord -l` and `lsusb` for the USB audio `0b05:1a5c`.
5. **CPU (Ryzentosh-CPU):**
   - `lscpu`, `lscpu -e`;
   - `cat /sys/devices/system/cpu/cpu*/cache/index3/size` (the V-Cache CCD), `/sys/devices/system/cpu/amd_pstate/status` and `cpu0/cpufreq/*`;
   - `cpupower frequency-info` if present;
   - `ls /sys/devices/system/cpu/cpu0/acpi_cppc/` and their values;
   - `grep -m1 -E 'flags' /proc/cpuinfo`, and whether the `svm` and `npt` flags are there (for Hypervisor.framework);
   - `ls /dev/kvm`.
6. **Sensors (CPU and PLATFORM):** `sensors` (lm_sensors) and `ls /sys/class/hwmon/*/name` with the values. Note which chip carries the board fans and voltages.
7. **Wi-Fi and Bluetooth (Ryzentosh-WIRELESS):**
   - `lspci -nnk -s` for 14c3:0616;
   - `dmesg | grep -iE 'mt79|mt7921|mt7922|btmtk|firmware'`;
   - `iw dev`, `iw phy | grep -A20 'Supported interface modes'`, `iw reg get`;
   - `modinfo mt7921e | head`;
   - `btmgmt info` if present.
8. **Sleep:** `cat /sys/power/mem_sleep`, `cat /proc/acpi/wakeup`, `journalctl -b -1 | grep -iE 'suspend|resume' | tail -20`.

## Part C: optional, CHANGES something: show the owner the plan and wait for "yes"
For WIRELESS #4 (ownback/Ryzentosh#4): on macOS, a private Wi-Fi MAC loses only the path to the router (10.0.0.1) for 2–4 min after the join. Linux uses a different driver (mt7921e). If Linux with a random MAC shows the same outage, the router is the cause.
1. Save the active NetworkManager Wi-Fi profile name.
2. `nmcli connection modify <profile> 802-11-wireless.cloned-mac-address random`, then `nmcli connection up <profile>`.
3. For 8 min: `ping -i 1 -D 10.0.0.1` with timestamps, plus `ping -c 3 1.1.1.1` every 30 s.
4. Then `nmcli connection modify <profile> 802-11-wireless.cloned-mac-address preserve`, `nmcli connection up <profile>`, and check that the connection is back.
5. Record the gaps, but no addresses.
Run it with `setsid`/`nohup` so the revert happens even if the terminal is lost.

## DONE (5 lines)
- what ran (A, B, C), and the root parts skipped;
- both GPUs seen? the iGPU VBIOS size and hash;
- anything that contradicts our maps (USB, ACPI);
- the Part C result: outage yes or no;
- anything unexpected.

## Owner's message (paste into the T3 agent in Omarchy)
> You are a Ryzentosh session agent on Omarchy (Linux). Mount check: `findmnt /boot`. Read `/boot/RYZENTOSH-BRIDGE/README.md`, then run task `/boot/RYZENTOSH-BRIDGE/inbox/0007-omarchy-igpu-session.md`. Parts A and B are read-only; run them straight away. Ask me only before Part C. Results go to `/boot/RYZENTOSH-BRIDGE/outbox/0007-omarchy-igpu-session/` plus DONE. Don't touch any EFI, limine or loader files.
