# RB-0005c: Cost of rendering on the dGPU and scanning out on the iGPU

ADR: [ADR-0005](../../../.agents/decisions/ADR-0005-igpu-dgpu-coexistence.md), measurement 3. Repo: Ryzentosh-iGPU. Queued: the analysis can start any time; the measurement needs the iGPU enabled in the BIOS (owner).

## Why
Under option B, a game rendered on the 7900 XTX reaches the monitor through the iGPU, so every frame crosses PCIe into system memory and the iGPU scans it out. The owner's goal is power saving, and this is its price.

## Questions
1. Bandwidth: 2560×1440 × 4 B × 240 Hz ≈ 3.5 GB/s each way (more for 10-bit/HDR formats). Compare with the dGPU's negotiated link (bridge task 0001 `lspci-dgpu.txt`: PCIe gen and width) and with DDR5 bandwidth shared with the iGPU's scanout.
2. Latency: the added time per frame (copy + synchronisation) at 240 Hz, where a frame lasts 4.17 ms.
3. Measurement (needs the iGPU enabled): Linux PRIME offload (`DRI_PRIME=1`) with the monitor on the iGPU output vs. the monitor on the dGPU. fps, frame-time percentiles and input-to-photon if a tool is available, in 2–3 games or benchmarks the owner uses, plus idle and video playback power.
4. Real-Mac precedent: what Apple documents about eGPU performance when frames are copied back to the internal display vs. a monitor attached to the eGPU, and how macOS lets the user choose.

## Output
`Ryzentosh-iGPU/docs/LLMs/re/RB-0005c-frame-copy.md`: the numbers, the method, and a statement of whether the copy cost is small, or avoidable for games by connecting the monitor to the dGPU.
