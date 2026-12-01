# 0006: HDMI HDR@240 (4:2:2), link state, measured bpc, GravityMark repeats (CHANGES display modes; owner present for part 1; no BIOS change, no purchase)

**Status: prepared, not scheduled. Run it only when the owner says so.**

Why: RB-0006 (Ryzentosh-GPU) needs to know whether the black 1440p@240 HDR over HDMI comes from the link rate (4:2:2 10-bit needs about 25.4 Gbit/s, i.e. FRL 8G x4), and what the driver really sends (bpc, pixel encoding). Also: equal sample sizes for the GravityMark rows of 0005.
Not covered here: suspended-dGPU watts (a separate 0006b: iGPU as boot GPU and a wall meter) and the USB-C to DP cable test (F3).

Rules: README.md applies. No EDID binaries, no serials in the outbox text. Save the monitor config first and restore it at the end of every part. A black picture is expected in some rows: every mode change below MUST restore the saved mode by itself after 15 s (the script sleeps and restores even if the owner sees nothing; run it with setsid/nohup so that a lost terminal doesn't stop it). Debugfs needs root, and forcing a pixel format writes to it: show the owner the full plan and the script, and wait for an explicit "yes". Never touch EFI, limine or loader files. Do not read or write raw GPU registers (`amdgpu_regs*`).

Setup: monitor on the dGPU (DP-3, iGPU disabled in the BIOS as on 2026-12-01). Part 1 needs the cable moved to the dGPU's HDMI port (HDMI-A-1), same cable as in 0005.

## Part 1: HDMI (owner moves the cable, ~12 min)
1. Find the connector's debugfs directory: `/sys/kernel/debug/dri/<N>/HDMI-A-1/`. List the file names containing `yuv`, `bpc` or `format` and the CRTC files (`crtc-*/amdgpu_current_bpc`, `amdgpu_current_colorspace`); write them to `debugfs-files.txt`. If `force_yuv_pixel_format` (or `force_yuv422_output`) doesn't exist on this kernel, say so and skip step 3's forced rows. Read the file's current value first; its default is what you restore.
2. For each state below: set it, wait 5 s, record the row, restore. Columns: label, mode, link (SCDC 0x20/0x31/0x40, dm_dtn_log HPO lines), bpc and colourspace from `crtc-*` debugfs, `max bpc`, HDR_OUTPUT_METADATA present, CRTC VRR_ENABLED, and whether each read worked. Save one `dm_dtn_log`.
   - SDR 2560x1440@239.97, SDR 3840x2160@120 (only if the monitor offers it)
   - HDR 2560x1440@120
   - HDR 2560x1440@239.97 as before (10 bpc RGB): expected black; owner says black / picture / flicker
3. The 4:2:2 test: with 10 bpc HDR at 2560x1440@239.97, force the 4:2:2 pixel encoding (the file from step 1), re-set the mode, owner reports the picture, record SCDC 0x31 (which FRL rate was used) and the readback. Then HDR 2560x1440@240 + VRR the same way (set vrr in the same mode change, a separate call is ignored). Reset the force file to its default after each row.
4. If both rows stay black: one repeat of the black row with the monitor's OSD showing the signal information (the owner types what the OSD says: resolution, refresh, format).
5. Restore the saved mode and check the picture.

## Part 2: benchmarks, unattended (~17 min; monitor on the dGPU HDMI or DP, state which)
GravityMark 1.89, 1440p, same settings and version as 0005's bench-dgpu-display.sh: Vulkan x3, OpenGL x3 (new files, not overwriting 0005's). Log power, busy and clocks per second as before. Note whether cli-proxy-api is running: run these in the same state as 0005's direct-dGPU runs (it was running there, stopped in the iGPU-path runs).

## DONE (5 lines)
black or not for each HDR@240 row; the FRL rate used in the 4:2:2 row; the measured bpc/encoding for SDR and HDR; the six GravityMark numbers; anything unexpected.
