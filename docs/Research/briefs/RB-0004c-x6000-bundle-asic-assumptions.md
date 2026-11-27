# RB-0004c: ASIC assumptions in Apple's AMD X6000 user-space drivers (ADR-0004 option B)

ADR: ADR-0004, research item (3). Repo: Ryzentosh-dGPU. Queued after RB-0004a. Uses the KDK (installed 2026-11-27: AMDRadeonX6000, X6000HWServices, X6000Framebuffer, IOAcceleratorFamily2) for the kernel interface.

## Why
Option B reuses Apple's own Navi 2x user-space drivers (`AMDRadeonX6000MTLDriver.bundle`, the GL driver, `AMDRadeonX6000HWServices`) unchanged, with a Ryzentosh kernel driver behind them. It keeps AMFI intact and is the most "Apple" path, but Apple's code emits gfx10.3 ISA and Navi 2x PM4. RDNA3 (gfx11) differs in ISA encoding, MES/queue model and several packets. This brief measures how deep the gap is before anyone designs around it.

## Questions
1. The kernel↔user interface: which user-client selectors and shared-memory layouts the bundles use (IOAccelerator2 contexts, command buffers, resource/VM calls). What would our kext have to implement to look like `AMDRadeonX6000` to them?
2. How does the bundle pick an ASIC (device ID tables, `IOAccelerator` properties, ASIC family enum)? Is there any gfx11 path, stub or table entry at all on 25G241?
3. Shader path: where is ISA generated (in-bundle compiler, MTLCompilerService plugin), and in what form does it reach the kernel? Could a kernel-side or compiler-side translation from gfx10.3 to gfx11 be correct and fast, or is it a dead end? Name the ISA differences that matter (wave32/64 defaults, encoding changes, removed or added instructions, export/GS/NGG changes), citing Mesa/ACO and the amdgpu headers.
4. PM4/queue differences between Navi 2x and Navi 31 that the bundle would hit (MES vs. legacy KIQ/HIQ, packet changes).

## Output
`Ryzentosh-dGPU/docs/LLMs/re/RB-0004c-x6000-assumptions.md`, evidence rules as in RB-0004a. Verdict with an effort estimate (S/M/L/XL) per gap.
