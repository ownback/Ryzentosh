# RB-0010: Cross-platform graphics, compute and media API matrix (RX 7900 XTX + Raphael iGPU)

Requested by the owner 2026-12-06. Feeds the scope and order of M2–M4 and M6 (ROADMAP) and the GPU rows of `docs/Hardware/COMPATIBILITY_MATRIX.md`. No ADR question; it is a scope document.

## Goal
One evidence-backed matrix of every graphics, compute, rendering, media and display API or standard that is realistically supportable on this machine's two GPUs, on Windows, Linux and macOS, with the macOS column split into what Apple provides, what the live third-party stack (Vermilion) does today, and what Ryzentosh can deliver.

GPUs:
- **dGPU:** RX 7900 XTX, Navi 31, `1002:744c`, GC 11.0.0 (gfx1100), DCN 3.2, VCN 4.0, PSP 13, SMU 13.
- **iGPU:** Raphael, gfx1036 (RDNA2, 2 CU), DCN 3.1.5, VCN 3.x. **Disabled in the BIOS** today (enabling it is owner-only).

## Technologies in scope (owner's list; add missing relevant ones, drop none silently)
- **Graphics/rendering:** Direct3D 12/11/10/9, Metal (incl. Metal 3 and Metal 4), Vulkan, OpenGL, OpenGL ES, Direct2D, Core Graphics, Core Animation, Core Image, Skia, Cairo.
- **Web:** WebGL 1/2, WebGPU, Canvas 2D, SVG, WebXR (per browser: Safari, Chrome, Firefox).
- **Compute:** OpenCL, HIP, ROCm, SYCL, oneAPI, DirectCompute, Metal compute, Vulkan compute (plus DirectML/Core ML/MPS where relevant).
- **Ray tracing:** DXR 1.0/1.1, Vulkan RT (KHR ray query/pipeline), Metal ray tracing, RDNA3 RT hardware specifics.
- **Media:** VideoToolbox, Media Foundation (+ DXVA/D3D12 Video), VA-API, Vulkan Video, AMF, FFmpeg hwaccels, OpenMAX where applicable; codec by codec (H.264, HEVC 8/10-bit, VP9, AV1, ProRes) decode and encode.
- **Display/windowing:** EGL, GLX, WGL, CGL, HDR (HDR10, EDR on macOS), DisplayPort 2.1 / HDMI 2.1, DSC, EDID/DisplayID, VRR (FreeSync, Adaptive-Sync, macOS ProMotion-style VRR), multi-monitor.
- **Translation layers:** MoltenVK, KosmicKrisp (Mesa Vulkan-on-Metal) if relevant, ANGLE, Zink, DXVK, vkd3d-proton, D3DMetal / Game Porting Toolkit, CrossOver/Wine, Rosetta-related limits.

## For each technology × platform × GPU, establish
1. Supported on Windows / Linux / macOS?
2. Provider: native OS, AMD driver (Adrenalin/AMDGPU-PRO/ROCm), Apple, Mesa (RADV/radeonsi/rusticl/Zink), or a translation layer.
3. Exact API version and feature level (e.g. D3D12 FL 12_2 + SM 6.x, Vulkan 1.x + key extensions, OpenGL 4.x, OpenCL 2.x/3.0, Metal GPU family).
4. Hardware-accelerated on this GPU?
5. Navi 31 / gfx1036 limitations (e.g. RDNA3 RT tier, AV1 encode limits, ROCm support status for gfx1100 vs gfx1036).
6. **macOS today (Vermilion, macOS 26.7.1 25G241, the owner's daily):** does it work? Black-box only (what the APIs report and what runs). Vermilion is coexistence-only: never read, disassemble or copy its code. Older AMD GPUs on real Macs (Navi 21 in the Mac Pro 2019 / W6800X) are the reference for what Apple's own stack offers.
7. What extra drivers, libraries, frameworks or configuration it needs.
8. **Ryzentosh path:** which component delivers it (RyzentoshGPU.kext, a user-space bundle via Ryzentosh-POST, Apple's framework on top of our Metal driver, a third-party layer) and the milestone (M2/M3/M4/M6), or "not achievable" with the reason.

## Specific questions to answer, not assume
- **Metal 4:** is it gated to Apple silicon on macOS 26, or can an x86 Metal driver report a Metal 4 family? Answer from 25G241's Metal.framework (RE on the bench, read-only), not from memory.
- **The Metal 3 ceiling:** which `MTLGPUFamily` values does Apple's AMD driver report for Navi 21 (Mac2 + Metal3)? Which features (mesh shaders, MetalFX, ray tracing, sparse textures) need what from the driver?
- **WebGPU/WebGL in Safari 26 on an x86 Mac:** do they run on any Metal device, and what do they need from it?
- **Vulkan on macOS:** the native RADV ICD (our plan, ADR) vs MoltenVK vs KosmicKrisp: what each gives (Vulkan version, conformance) and what each needs from our driver.
- **ROCm/HIP on macOS:** realistic or not (no AMD support; what would it take)?
- **D3DMetal/GPTK on x86:** Apple ships it for Apple silicon; state the facts for x86.

## Evidence rules
- Tag every cell: **[V]** verified on this machine (command + output in the evidence log), **[D]** documented by the vendor or project (link to the exact page or source file + version/date), **[I]** inferred (say from what), **[U]** unknown.
- Primary sources first: AMD product pages and driver release notes, Khronos conformance database (`vulkan.gpuinfo.org` / Khronos adopters), Microsoft D3D docs, Apple developer docs and the Metal feature set tables, Mesa source and docs (`repositories/mesa`), the Linux amdgpu source (`repositories/linux-amdgpu`), ROCm compatibility matrix, WebKit/Chromium/Firefox source or docs. Forum posts only as [I] leads.
- Distinguish "works" from "theoretically possible". A row with no [V] or [D] for the claimed support is [U].
- No identity data (serials, MACs, SMBIOS) in output. No Apple binaries or decompiled code committed; cite symbols and offsets.

## On-device probes (prepare now, run later in batched owner boots)
No reboots by the researcher. Write two read-only scripts and put them in the PR:
- **Linux (Omarchy on this machine):** `vulkaninfo --summary`, `eglinfo`/`glxinfo -B`, `clinfo`, `vainfo`, `rocminfo`/`hipconfig` if present, `ffmpeg -hwaccels` plus a tiny encode/decode per codec, the display's DRM properties (VRR, HDR, max bpc, DSC), and a browser `chrome://gpu`-equivalent dump. Only install packages if the owner approves; record what is missing instead.
- **macOS (the daily with Vermilion, and the dev bench without it):** `system_profiler SPDisplaysDataType`, a small Swift/ObjC Metal probe (families, features, max sizes, RT support), `vulkaninfo` if a loader is present, OpenGL/OpenCL info, VideoToolbox hardware decode/encode per codec (`VTIsHardwareDecodeSupported`, a test encode), Safari WebGL/WebGPU report page. The Orchestrator runs them on the next owner-assisted boots (Linux via Limine, the daily via F8).
- Windows is not installed on this machine: the Windows column is [D] only.

## Output
- `docs/Hardware/GPU_API_MATRIX.md` (control plane): the matrix, one table per area, dGPU and iGPU columns, with tags and footnoted sources; a short "what Ryzentosh can deliver, in which milestone" summary at the top; a list of [U] cells with the test that would settle each.
- The probe scripts under `tools/probes/` (read-only, no identity output).
- A one-page plain summary for the owner at the top of the matrix.
- One PR in ownback/Ryzentosh, reviewed by Fable (claude-fable-5-2) for source accuracy before the Orchestrator merges.

## Must not
Change any EFI, boot setting, NVRAM or kext; reboot anything; install system software on the bench or the daily; read Vermilion, NootRX or NootedRed code; commit Apple bytes or identity data.

## Done when
Every in-scope row has a tagged cell for each platform and GPU, sources are linked, the probe scripts exist, Fable has checked a sample of at least 30 cells against their sources, and the owner summary is written.

## Parked owner ideas (recorded, not in scope now)
Metal 4 on our driver (answer the gating question above first), macOS 27 support, and an "Armintosh" idea. See ROADMAP "Parked owner ideas".
