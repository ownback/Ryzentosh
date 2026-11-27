# 0003: amdgpu firmware inventory for Navi 31 (READ-ONLY)

Why: the clean-room dGPU driver (Ryzentosh-dGPU, roadmap M1.1) loads PSP/SMU/DMCUB and other firmware from the user's own system, verified by checksum. This records exactly which firmware files Linux uses on this card, so the macOS side can verify the same files. Nothing is changed on the Linux system.

Run in the same Omarchy session as task 0001. Write each output to `outbox/0003-amdgpu-firmware/<name>.txt`:
1. `pacman -Qi linux-firmware linux-firmware-amdgpu 2>/dev/null | grep -E '^(Name|Version)'` → `package.txt`
2. `dmesg | grep -iE 'amdgpu.*(firmware|fw|ucode|loading)'` (root) → `dmesg-fw.txt` (which files the kernel actually requested)
3. `ls -l /usr/lib/firmware/amdgpu/ | grep -E 'gc_11_0_0|psp_13_0_0|smu_13_0_0|dcn_3_2_0|vcn_4_0_0|sdma_6_0_0'` → `files.txt`
4. `sha256sum /usr/lib/firmware/amdgpu/{gc_11_0_0,psp_13_0_0,smu_13_0_0,dcn_3_2_0,vcn_4_0_0,sdma_6_0_0}*` → `sha256.txt` (hash the files as stored, compressed or not, and say which)
5. Copy those same files into `outbox/0003-amdgpu-firmware/files/` (a few MB in total). They stay on the ESP bridge and in gitignored local folders only. They are never committed or redistributed.
6. `cat /sys/kernel/debug/dri/*/amdgpu_firmware_info` (root) → `firmware_info.txt` (skip if task 0001 already wrote it; then note that in DONE)

Then DONE, with the total size of `files/`.
