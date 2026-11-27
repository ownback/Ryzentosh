# 0004: RX 7900 XTX idle power at the desktop (Part A READ-ONLY; Part B CHANGES the display mode temporarily)

Why: ADR-0005 (iGPU/dGPU) is decided on power numbers. The owner's goal is power saving. The owner has already seen **30–50 W** at desktop idle at 1440p@240. This task records it properly (logged samples plus the memory-clock state) so the ADR can cite it. Linux amdgpu on this exact machine is the reference for what the hardware can do at idle.

Find the card first: `for d in /sys/class/drm/card*/device; do [ "$(cat $d/device)" = "0x744c" ] && echo $d; done` → call it `$D`. The hwmon dir is `$D/hwmon/hwmon*`. Write everything to `outbox/0004-dgpu-idle-power/`.

## Part A (read-only, run straight away, in the same session as 0001/0003 if possible)
1. `hyprctl monitors` → `monitors.txt` (connector, mode, refresh rate, VRR state).
2. `cat $D/power_dpm_force_performance_level $D/pp_power_profile_mode` → `pm-state.txt`.
3. Leave the desktop idle (no apps open, don't touch the mouse or keyboard, screen on, no screensaver), wait 60 s, then sample once a second for 120 s: timestamp, `power1_average` (and `power1_input` if present; both are in µW), the `*` lines of `pp_dpm_sclk`, `pp_dpm_mclk` and `pp_dpm_fclk`, and `gpu_busy_percent`. Write it as CSV → `idle-240hz.csv`.
4. Summary → `summary.txt`: the mean, min and max power in W, and the dominant mclk state (a high idle mclk is the usual cause of high idle draw at high refresh rates).

## Part B (changes the display mode for a few minutes; show the owner this plan and wait for a "yes")
Repeat step 3 at 144 Hz and at 60 Hz (`hyprctl keyword monitor <connector>,2560x1440@144,auto,1`, then `@60`), writing `idle-144hz.csv` and `idle-60hz.csv`. **Restore the original mode from `monitors.txt` afterwards** and confirm it in DONE.

## Part C (later: only after the owner has enabled the iGPU in the BIOS, as its own session)
Not now. It will measure the dGPU headless (monitor on the iGPU output) and its runtime-PM state (`$D/power/runtime_status`, `power1_average`). The task text will be updated before then.

Then DONE: mean idle W per refresh rate, and anything unexpected.
