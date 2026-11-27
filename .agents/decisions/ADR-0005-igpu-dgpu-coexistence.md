# ADR-0005: iGPU and dGPU coexistence

Status: **proposed** (seed by the Set-Up Agent Helper, 2026-11-27). This starts after the dGPU milestone (M5 in the roadmap). Enabling the iGPU in the BIOS is an owner step.

## Facts
- The iGPU is the Raphael integrated GPU (gfx1036, RDNA2, 2 CUs, DCN 3.1.5). **It's disabled in the BIOS today**, so `1002:164e` isn't on the bus.
- Owner wish: the iGPU drives the desktop and the dGPU works on demand. A manual switch is an acceptable fallback.
- This desktop has no display mux. The monitor is connected to one GPU's outputs: the board's rear I/O for the iGPU, or the card for the dGPU. *(Verify which board outputs exist and their link rates against the LG 27GR95QE-B's 1440p/240 Hz.)*
- Apple precedents:
  - **MacBookPro16,1**: Intel + AMD with a hardware mux (gmux), automatic graphics switching (AGDC/AppleMuxControl). It needs the mux, so it doesn't apply here.
  - **MacPro7,1 and eGPU Macs**: several GPUs, each display owned by the GPU it's wired to. Apps choose a `MTLDevice` (`isLowPower`, `isHeadless`, `isRemovable`, "Prefer External GPU") and macOS moves the frames to the display's GPU. This matches a mux-less desktop.

## Options
| | Model | Parity anchor | Notes |
|---|---|---|---|
| A | One GPU per boot (BIOS or EFI profile) | any single-GPU Mac | Simplest fallback. Switching needs a reboot |
| B | Mac Pro / eGPU style: iGPU owns the display (`isLowPower`), dGPU headless and available as a second `MTLDevice`; the dGPU powers down when idle (BACO / runtime D3) | MacPro7,1 multi-GPU + eGPU "prefer this GPU" | Default apps land on the iGPU. Heavy apps opt in, or the Ryzentosh-POST app exposes the per-app GPU preference the way macOS does for eGPUs. Needs cross-GPU present in IOAccelerator/WindowServer, which is RE work |
| C | Automatic switching (MBP style) | MacBookPro16,1 | Needs a mux this hardware doesn't have, so it's rejected under the parity rule |

## Decision (proposed)
Target **B**, and ship **A** first as the fallback. Prerequisites: a working dGPU stack (ADR-0004 path), an iGPU driver for gfx1036 in Ryzentosh-iGPU, RE of how macOS 25G241 handles multi-GPU presentation and eGPU preference, and dGPU runtime power-down. The owner enables the iGPU in the BIOS when the iGPU Lead asks, and that's recorded as a new hardware inventory run.
