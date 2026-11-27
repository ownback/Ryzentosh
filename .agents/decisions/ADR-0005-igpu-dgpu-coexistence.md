# ADR-0005: iGPU and dGPU coexistence

Status: **proposed, waiting for the owner** (seed by the Set-Up Agent Helper, 2026-11-27). Don't finalize it until the owner answers the parity question below. This starts after the dGPU milestone (M5 in the roadmap). Enabling the iGPU in the BIOS is an owner step.

## Facts
- The iGPU is the Raphael integrated GPU (gfx1036, RDNA2, 2 CUs, DCN 3.1.5). **It's disabled in the BIOS today**, so `1002:164e` isn't on the bus.
- Owner wish: the iGPU drives the desktop and the dGPU works on demand. A manual switch is an acceptable fallback.
- This desktop has no display mux. The monitor is connected to one GPU's outputs: the board's rear I/O for the iGPU, or the card for the dGPU. *(Verify which board outputs exist and their link rates against the LG 27GR95QE-B's 1440p/240 Hz.)*
- Apple precedents:
  - **MacBookPro16,1**: Intel + AMD with a hardware mux (gmux), automatic graphics switching (AGDC/AppleMuxControl). It needs the mux, so it doesn't apply here.
  - **MacPro7,1 and eGPU Macs**: several GPUs, each display owned by the GPU it's wired to. Apps choose a `MTLDevice` (`isLowPower`, `isHeadless`, `isRemovable`, "Prefer External GPU") and macOS moves the frames to the display's GPU. This matches a mux-less desktop.

## Parity question to the owner (open, 2026-11-27)
The owner asked: "is this how a real Mac does it?" The answer they got: only MacBook Pros (with a hardware mux) put the desktop on the iGPU and switch to the dGPU. Desktop Intel Macs drive the display from the dGPU. Some iMacs (iMac19,x/20,x) keep the Intel iGPU enabled but **headless**, for media encode/decode (Quick Sync). Mac Pros have no iGPU. The owner may change the target. Option D below is the real-Mac desktop pattern.

## Options
| | Model | Parity anchor | Notes |
|---|---|---|---|
| A | One GPU per boot (BIOS or EFI profile) | any single-GPU Mac | Simplest fallback. Switching needs a reboot |
| B | Mac Pro / eGPU style: iGPU owns the display (`isLowPower`), dGPU headless and available as a second `MTLDevice`; the dGPU powers down when idle (BACO / runtime D3) | MacPro7,1 multi-GPU + eGPU "prefer this GPU" | Default apps land on the iGPU. Heavy apps opt in, or the Ryzentosh-POST app exposes the per-app GPU preference the way macOS does for eGPUs. Needs cross-GPU present in IOAccelerator/WindowServer, which is RE work |
| D | iMac style: the dGPU drives every display, the iGPU stays **headless** for media (VCN on Raphael) or as a second `MTLDevice` | iMac19,x/20,x (headless iGPU) | The real-Mac desktop pattern. Needs an iGPU driver without a framebuffer, and RB-0005a's facts on how macOS uses a headless GPU |
| C | Automatic switching (MBP style) | MacBookPro16,1 | Needs a mux this hardware doesn't have, so it's rejected under the parity rule |

## Decision (proposed, on hold)
Until the owner answers: target **B**, ship **A** first as the fallback, and keep **D** as the parity-preferred alternative. Prerequisites: a working dGPU stack (ADR-0004 path), an iGPU driver for gfx1036 in Ryzentosh-iGPU, RE of how macOS 25G241 handles multi-GPU presentation and eGPU preference, and dGPU runtime power-down. The owner enables the iGPU in the BIOS when the iGPU Lead asks, and that's recorded as a new hardware inventory run.
