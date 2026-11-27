# RB-0005b: B650E-I display outputs vs 1440p@240

ADR: ADR-0005 ("verify which board outputs exist and their link rates"). Repo: Ryzentosh-iGPU. Queued until M1.

Which rear-I/O display outputs does the ASUS B650E-I have (HDMI, USB-C DP alt mode), at which versions and link rates, and can any of them drive the LG 27GR95QE-B at 2560×1440@240 with or without DSC? Sources: the board manual and spec page, the monitor's EDID (bridge task 0001 output), the Raphael DCN 3.1.5 limits from the amdgpu headers. Output: a short table in `Ryzentosh-iGPU/docs/LLMs/re/RB-0005b-outputs.md`. If no output reaches 240 Hz, ADR-0005 option B loses its main benefit for this monitor and that gets recorded.
