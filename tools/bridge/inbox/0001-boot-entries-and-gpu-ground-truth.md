# 0001: Boot entries + GPU/display ground truth (READ-ONLY)

Why: macOS can't see the real firmware boot entries (OpenCore redirects them), and Linux amdgpu on this exact machine is the reference for the new clean-room dGPU driver.

Run as root where noted, and write each output to `outbox/0001-ground-truth/<name>.txt`:
1. `efibootmgr -v` → `efibootmgr.txt` (needed for ADR-0006: which Boot#### starts `\EFI\OC\OpenCore.efi`, and the current BootOrder)
2. `uname -a; cat /proc/cmdline` → `kernel.txt`
3. `lspci -nnvvv -s $(lspci -nn | grep -m1 744c | cut -d' ' -f1)` (root) → `lspci-dgpu.txt` (link speed/width, AER, BARs/ReBAR)
4. `lspci -nn` → `lspci.txt`
5. `dmesg | grep -iE 'amdgpu|drm|psp|smu|dcn|vcn|dmub'` (root) → `dmesg-amdgpu.txt`
6. `cat /sys/kernel/debug/dri/*/amdgpu_firmware_info` (root, debugfs) → `amdgpu_firmware_info.txt`
7. `cat /sys/class/drm/card*/device/vbios_version` → `vbios_version.txt`
8. For every connected output: `cp /sys/class/drm/card*-*/edid` → `edid-<connector>.bin` (EDID; the serial descriptor is fine to keep only on the ESP, never commit it)
9. `cat /sys/kernel/debug/dri/*/amdgpu_dm_dtn_log` (root, if present) → `dm_dtn_log.txt` (display pipe state)
10. `cat /sys/class/drm/card*/device/pp_dpm_sclk /sys/class/drm/card*/device/pp_dpm_mclk /sys/class/drm/card*/device/pp_dpm_fclk 2>/dev/null` → `dpm.txt`
11. `ls /boot /boot/EFI` → `esp-layout.txt`; `findmnt /boot` → `esp-mount.txt`
12. `lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS,PARTUUID` and `btrfs filesystem usage /` (root) → `disks.txt` (input for task 0002)

Then DONE.
