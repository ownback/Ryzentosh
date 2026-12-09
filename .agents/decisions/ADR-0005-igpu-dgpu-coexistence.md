# ADR-0005: iGPU and dGPU coexistence

Status: **proposed, leaning to B (owner, 2026-11-27). Bridge 0005 is in, but the suspended-dGPU power is still unmeasured, so it is not accepted.** Seeded by the Set-Up Agent Helper, 2026-11-27. The owner's numbers point to option B with A as the fallback (see "Owner data"). It's accepted once bridge task 0004 confirms the idle power and RB-0005b confirms that an iGPU output reaches 1440p@240. This starts after the dGPU milestone (M5 in the roadmap). Enabling the iGPU in the BIOS is an owner step.

## Facts
- The iGPU is the Raphael integrated GPU (gfx1036, RDNA2, 2 CUs, DCN 3.1.5). **It's disabled in the BIOS today**, so `1002:164e` isn't on the bus.
- Owner wish: the iGPU drives the desktop and the dGPU works on demand. A manual switch is an acceptable fallback.
- This desktop has no display mux. The monitor is connected to one GPU's outputs: the board's rear I/O for the iGPU, or the card for the dGPU. *(Verify which board outputs exist and their link rates against the LG 27GR95QE-B's 1440p/240 Hz.)*
- Apple precedents:
  - **MacBookPro16,1**: Intel + AMD with a hardware mux (gmux), automatic graphics switching (AGDC/AppleMuxControl). It needs the mux, so it doesn't apply here.
  - **MacPro7,1 and eGPU Macs**: several GPUs, each display owned by the GPU it's wired to. Apps choose a `MTLDevice` (`isLowPower`, `isHeadless`, `isRemovable`, "Prefer External GPU") and macOS moves the frames to the display's GPU. This matches a mux-less desktop.

## Parity question to the owner (open, 2026-11-27)
The owner asked: "is this how a real Mac does it?" The answer they got: only MacBook Pros (with a hardware mux) put the desktop on the iGPU and switch to the dGPU. Desktop Intel Macs drive the display from the dGPU. Some iMacs (iMac19,x/20,x) keep the Intel iGPU enabled but **headless**, for media encode/decode (Quick Sync). Mac Pros have no iGPU. The owner may change the target. Option D below is the real-Mac desktop pattern.

## Owner motivation and how this gets decided (2026-11-27)
The owner's goal is **power saving**: they like the iGPU driving the desktop while the dGPU isn't needed, and are unsure about option D. Option B (Mac Pro / eGPU model) is parity-compatible: macOS itself supports displays on one GPU while apps render on another. So the question is whether B pays off on this hardware. It is decided with numbers, and the ADR stays proposed until they exist:
1. **dGPU idle power** at 1440p/240 Hz with the monitor on the dGPU (RDNA3 is known for high idle draw at high refresh rates), and with the dGPU headless and runtime-suspended. Linux ground truth: bridge task 0004 (part A now; part C once the iGPU is enabled).
2. **Board outputs:** can the ROG STRIX B650E-I's rear I/O drive 2560×1440@240 from the Raphael iGPU (RB-0005b)?
3. **Frame-copy cost** of rendering on the dGPU and scanning out on the iGPU over PCIe: bandwidth, added latency and fps for games (RB-0005c, measured with Linux PRIME once the iGPU is enabled).
Proposed decision rule, for the owner to confirm with the numbers: choose B if headless dGPU idle saves a meaningful amount (order of 20 W or more), an iGPU output reaches 1440p@240 (or the owner accepts its limit), and the copy cost for games is small or avoidable by moving the cable. Otherwise ship A (one GPU per boot) and keep the dGPU driving the display.
Enabling the iGPU in the BIOS is an owner step. The GPU Project Architect asks for it when part C is next.

## Owner data (measured by the owner in Linux, relayed 2026-11-27; to be verified)
- RX 7900 XTX idle at 2560×1440@240 Hz: **30–50 W**.
- With the iGPU enabled, the CPU package draws about the same 30–40 W.
- The owner's estimate: the dGPU only on demand brings idle power to **about 40% of today's**. They value that for thermals and longevity.
- The owner believes the board can drive 1440p@240 from the iGPU (untested) and considers the dGPU→iGPU frame-copy latency **negotiable**.
- Verification: bridge task 0004 (logged samples, part A; refresh-rate sweep, part B; headless dGPU runtime power-down with the iGPU enabled, part C) and RB-0005b (board outputs). RB-0005c (frame-copy cost) is still measured, but per the owner it is no longer a deciding factor.

## Measured: bridge 0005 (Linux, 2026-11-29 to 12-01; from the GPU Lead's RB-0006)
- **Power and wake:** iGPU as boot GPU: the dGPU suspends 6.3–7.0 s after last use (3 cycles); the next use costs 0.65 s. dGPU as boot GPU driving the display: 43.5 W mean (120 samples), never suspended. **The suspended watts were not measured.** Bridge 0004's headless-idle numbers are a powered dGPU, not a suspended one. So B's power saving is still an estimate.
- **Motherboard HDMI (today's cable):** SDR to 1440p@240 works. HDR works to 120 Hz; HDR@240 was black 3 of 3 on the iGPU and 2 of 2 on the dGPU HDMI; VRR+HDR@240 was unstable on both. dGPU DisplayPort does both. Cause not isolated (cable, monitor input or Linux driver). Consequence for B today: no HDR or VRR+HDR at 240 Hz over that path.
- **Copy cost:** GravityMark 1440p, rendered on the 7900 XTX: Vulkan 355.1 through the iGPU (3 runs, median) vs 448.2 with the monitor on the 7900 XTX (1 run), −20.8 %. OpenGL 461.7 vs 438.7, the other way, unexplained. Unequal samples and sessions, so no significance claim.
- **USB-C / DP-4:** Linux lists a second iGPU connector, and the board has a rear USB-C with display output. If it carries HBR3 x4 with DSC, HDR@240 may work there. Untested; needs a USB-C to DP cable.
- **Effect on the options:** B's cost is now "no HDR/VRR+HDR at 240 Hz over motherboard HDMI with today's cable, and −20.8 % Vulkan in the one measured case". The decision rule's "20 W or more" can't be checked until the suspended watts exist. Nothing here says anything about macOS.
- **Captures that would close it (one more Linux boot):** F4 suspended watts (wall meter or telemetry), F2 (4:2:2 10-bit at 240 over HDMI, no purchase), F3 (USB-C to DP cable needed), F7 (≥3 GravityMark runs with the monitor on the dGPU, same session). Full list: RB-0006 §10.

## Options
| | Model | Parity anchor | Notes |
|---|---|---|---|
| A | One GPU per boot (BIOS or EFI profile) | any single-GPU Mac | Simplest fallback. Switching needs a reboot |
| B | Mac Pro / eGPU style: iGPU owns the display (`isLowPower`), dGPU headless and available as a second `MTLDevice`; the dGPU powers down when idle (BACO / runtime D3) | MacPro7,1 multi-GPU + eGPU "prefer this GPU" | Default apps land on the iGPU. Heavy apps opt in, or the Ryzentosh-POST app exposes the per-app GPU preference the way macOS does for eGPUs. Needs cross-GPU present in IOAccelerator/WindowServer, which is RE work |
| D | iMac style: the dGPU drives every display, the iGPU stays **headless** for media (VCN on Raphael) or as a second `MTLDevice` | iMac19,x/20,x (headless iGPU) | The real-Mac desktop pattern. Needs an iGPU driver without a framebuffer, and RB-0005a's facts on how macOS uses a headless GPU |
| C | Automatic switching (MBP style) | MacBookPro16,1 | Needs a mux this hardware doesn't have, so it's rejected under the parity rule |

## Decision (proposed, leaning B)
Target **B** (iGPU owns the display, dGPU headless and on demand as a second `MTLDevice`, with runtime power-down when idle). Ship **A** (one GPU per boot) first as the fallback. Option D isn't pursued unless B fails verification. Accept once bridge 0004 and RB-0005b confirm the owner's numbers. Runtime power-down of the dGPU (BACO/BOCO, how macOS powers down an idle headless GPU: RB-0005a question 4) becomes a dGPU requirement under M1.5/M2. Prerequisites: a working dGPU stack (ADR-0004 path), an iGPU driver for gfx1036 in Ryzentosh-GPU (Ryzentosh-iGPU was merged into it), RE of how macOS 25G241 handles multi-GPU presentation and eGPU preference, and dGPU runtime power-down. The owner enables the iGPU in the BIOS when the GPU Project Architect asks, and that's recorded as a new hardware inventory run.
