# 0005: Display ground truth on all three outputs, every mode (CHANGES display modes; owner present; Part C needs a BIOS change by the owner)

Why: Ryzentosh-GPU's display driver (M1) has to offer exactly what this monitor and these outputs can do, the way a Mac
lists it. Linux amdgpu on this machine is the reference. Owner request (2026-11-27): record **every resolution, every
refresh rate and every mode (HDR, VRR)** on three paths:
- **A:** dGPU → DisplayPort (today's cable).
- **B:** dGPU → HDMI.
- **C:** iGPU (Raphael) → motherboard HDMI.

This also answers Ryzentosh-GPU #8 (RB-0005b: can a B650E-I output drive 1440p@240?), and gives the ADR-0005 numbers for a headless dGPU while the iGPU drives the display.

Rules: README.md applies (privacy: **EDID binaries contain the monitor serial: keep them only on the ESP outbox, never
paste their contents**; parsed text must have the serial removed). Keep the outbox small (text, CSV, EDID .bin only).
Hyprland 0.56 note from 0004: `hyprctl keyword monitor …` is rejected. Use
`hyprctl eval 'hl.monitor({output="<conn>", mode="<W>x<H>@<Hz>", position="auto", scale=1, …})'` and verify with
`hyprctl monitors`. **Before you start, save the current monitor config, and restore it at the end of every part.**
Show the owner the plan for each part and wait for their "yes" before changing modes; they will be at the machine.

Tools: install read-only helpers if missing (ask the owner first): `edid-decode`, `libdrm` (`modetest`), `drm_info` if
packaged. debugfs: `/sys/kernel/debug/dri/<N>/` (needs root).

Find the cards: `for d in /sys/class/drm/card?; do echo $d $(cat $d/device/vendor) $(cat $d/device/device); done`.
dGPU = 0x744c, iGPU = Raphael (0x164e). Connector dirs are `/sys/class/drm/cardN-<CONN>`.

## Per output (do this list for A, B and C; write to `outbox/0005-display-outputs/<A-dgpu-dp|B-dgpu-hdmi|C-igpu-hdmi>/`)
1. Identification: connector name, card, `status`, `enabled`. EDID → `edid.bin` (ESP only), and `edid-decode` →
   `edid.txt` with the serial line removed. It must include CTA/DisplayID blocks, HDR static metadata, colorimetry,
   VRR range (Adaptive-Sync / HDMI VRR), DSC and FRL capabilities.
2. Connector and CRTC properties: `modetest -c` / `drm_info` for this connector → `props.txt`: `vrr_capable`,
   `max bpc`, `Colorspace`, `HDR_OUTPUT_METADATA`, `content type`, link-status. Also every mode with its exact timings
   → `modes.txt`.
3. Link capability: DP → debugfs `link_settings`, `dp_dsc_*` and the DPCD caps if exposed; HDMI → FRL/TMDS
   capability as amdgpu reports it (`dmesg`, debugfs) → `link-caps.txt`.
4. **Every mode** in `modes.txt` (every resolution × every refresh rate): set it, wait 5 s, verify with
   `hyprctl monitors`, then record one CSV row in `modes-tested.csv`:
   `mode, refresh_actual, set_ok, link (DP: lanes × rate, DSC on/off; HDMI: TMDS clock or FRL rate), bpc,
   pixel encoding`. Take these from debugfs and `dm_dtn_log`. Save one `dm_dtn_log` snapshot per resolution at its
   highest refresh rate → `dtn-<W>x<H>@<Hz>.txt`.
5. At the native mode (2560×1440 at the highest refresh rate), each for 30 s, then back to SDR / VRR off:
   - **VRR on** (`vrr=1` or the Hyprland 0.56 equivalent): record `VRR_ENABLED` on the CRTC and the reported range.
   - **HDR on** (Hyprland's HDR/colour-management mode, if this build supports it): record bpc, `Colorspace`,
     `HDR_OUTPUT_METADATA`, pixel encoding and whether the monitor shows its HDR indicator (ask the owner).
   - **HDR + VRR together.**
   → `features.txt`. If Hyprland can't enable something, say so and what it printed. Don't hack around it.
6. Restore the saved mode and confirm it in that part's notes.

## Part A: dGPU → DisplayPort (current cabling)
Run the per-output list on the dGPU DP connector (DP-3 in 0001).

## Part B: dGPU → HDMI (owner moves the cable)
Ask the owner to move the monitor cable from the GPU's DisplayPort to one of the GPU's HDMI ports (an HDMI 2.1 cable,
monitor input switched to HDMI). Wait for the hot-plug, then run the per-output list on the dGPU HDMI connector.

## Part C: iGPU → motherboard HDMI (owner changes the BIOS; a separate boot)
The owner reboots into the BIOS, **enables the integrated graphics** (dGPU stays installed and stays the primary/boot
display if the BIOS asks), plugs the monitor into the **motherboard HDMI port**, and boots Omarchy. Then:
1. `lspci -nnk` for both GPUs plus `dmesg | grep -i amdgpu` → `C-igpu-hdmi/boot.txt` (both cards bound? which one is
   the boot display?).
2. The per-output list on the iGPU HDMI connector.
3. **Headless dGPU power (ADR-0005 option B):** with the desktop on the iGPU and nothing on the dGPU, leave the desktop
   idle 60 s, then sample once a second for 120 s, as in 0004 step 3. Columns: `power1_average`,
   `$D/power/runtime_status`, the active mclk/sclk/fclk states, `gpu_busy_percent` → `C-igpu-hdmi/dgpu-headless.csv`.
   Also record `cat /sys/module/amdgpu/parameters/runpm` and whether the dGPU reaches `suspended` (BOCO/BACO).
4. Afterwards the owner reboots into the BIOS, **restores the original graphics settings** (iGPU disabled as before),
   moves the cable back to the GPU's DisplayPort, and boots macOS (the Orchestrator says which disk).

Then DONE per part: the number of modes tested and how many failed; the maximum resolution@refresh with link details;
whether VRR and HDR worked (and how); for C, the dGPU headless mean W and its runtime_status; anything unexpected.
