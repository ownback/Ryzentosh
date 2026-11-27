# RB-0005a: Multi-GPU presentation and GPU selection on 25G241

ADR: [ADR-0005](../../../.agents/decisions/ADR-0005-igpu-dgpu-coexistence.md), prerequisite "RE of how macOS handles multi-GPU presentation and eGPU preference". Repo: Ryzentosh-iGPU. Queued until M1 is done (pure RE, no iGPU needed, so it can start earlier if a thread is free).

## Questions
1. How does WindowServer/SkyLight present a frame rendered on GPU A to a display owned by GPU B (IOSurface sharing across `MTLDevice`s, the copy path, who performs the blit)?
2. How are `MTLDevice.isLowPower`, `isHeadless`, `isRemovable`, `MTLCopyAllDevices` order and the default device decided? Which IORegistry properties feed them?
3. How do the per-app GPU preference (eGPU "Prefer External GPU", `GPUSelectionPolicy`, `GPUEjectPolicy`, `NSSupportsAutomaticGraphicsSwitching`) and the MacPro7,1 multi-GPU behaviour work, and what would the kernel side of each GPU have to expose for option B in ADR-0005?
4. What does a headless GPU need to power down when idle on a real Mac (eGPU disconnect, AGPM policies), as input for dGPU runtime power-down?

## Output
`Ryzentosh-iGPU/docs/LLMs/re/RB-0005a-multi-gpu.md`, evidence rules as in RB-0004a.
