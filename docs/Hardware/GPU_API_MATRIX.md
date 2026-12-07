# GPU API matrix: RX 7900 XTX + Raphael iGPU on Windows, Linux and macOS (RB-0010)

Brief: [`docs/Research/briefs/RB-0010-gpu-api-matrix.md`](../Research/briefs/RB-0010-gpu-api-matrix.md). Desk research and static RE, 2026-12-06. On-device cells wait for the probe runs listed in [§11](#11-unknown-cells-and-the-test-that-settles-each).

## Owner summary

**What it means for Ryzentosh's macOS plan, in plain words.**

1. **Metal 4 is out of reach on this machine as macOS stands.** Apple says Metal 4 needs a Mac with Apple silicon, and calls Tahoe the last macOS for Intel Macs. The x86 copy of macOS 26.7.1 does ship the Metal 4 programming interfaces. The bench RE shows how it is closed: Metal gives the Metal 4 family only to Apple-GPU feature profiles, every Metal 4 feature check also requires an "is Apple GPU" flag, and the base Metal 4 factories return nothing. Apple's AMD and Intel drivers don't touch Metal 4 at all. A third-party driver could in theory override all of it, but that would mean claiming Metal 4 against Apple's own family policy and implementing all of Metal 4 ourselves. It stays parked.
2. **Metal 3 is our ceiling and our target (M3a).** A Mac Pro 2019 with a Radeon Pro W6800X (Navi 21) is the reference: Apple lists it for Metal 3. Our Metal driver should report the same families as Apple's AMD driver does for Navi 21. The RE confirms what that is: Apple's AMD driver reports Metal3, Mac2, Mac1 and Common1–3, says yes to ray tracing, mesh shaders, function pointers and dynamic libraries, Tier 2 argument buffers and read-write textures, and no to sparse textures. MetalFX upscaling works on AMD; frame interpolation and the denoising upscaler need Apple GPUs.
3. **OpenGL should come almost for free once Metal works.** macOS 26 has an Apple OpenGL renderer that runs on top of Metal: the live system names `AppleMetalOpenGLRenderer` in the registry [V]. That it offers GL 4.1 on x86 and works on our Metal is [I] until the daily probe answers it. OpenCL stays at 1.2 (Apple's ceiling); how its GPU path finds a driver is still open.
4. **Vulkan would be better than on any real Mac.** Our planned native Vulkan driver (Mesa's RADV, ported; not built yet, so [I]) would give Vulkan 1.4 with hardware ray tracing and mesh shaders on the 7900 XTX. Real Intel/AMD Macs only get MoltenVK, which will also run on top of our Metal driver. KosmicKrisp (the new Vulkan-on-Metal driver) is Apple-silicon-only and needs Metal 4, so it is not an option.
5. **Safari is the hard case.** Safari's GPU process may only load GPU code from system paths. A Metal driver installed in `/Library/GPUBundles` (our plan) can load in WindowServer and in apps only with the ADR-0004 option A AMFI library-validation exception (RB-0004a: AMFI rejects a third-party bundle in all six library-validation processes, WindowServer included). Even then it does not load in Safari's GPU process, whose sandbox forbids mapping code from there, so Safari's WebGL and WebGPU would not get hardware acceleration from it. Chrome and Firefox are not affected. This needs a decision before M3d (§9.3).
6. **Video: H.264 and HEVC decode and encode are the parity target (M4).** The RE shows Apple's AMD video driver carrying H.264/HEVC encode and decode (plus MPEG-2, VC-1, JPEG and an AV1 decode processor), while AppleGVA routes only H.264/HEVC to AMD; from that we infer [I] that AMD Macs expose H.264/HEVC in hardware and no VP9 or AV1. The bench, which has no GPU driver, lists no AV1 encoder. HEVC 10-bit on AMD is still [U] (U12). The 7900 XTX's VCN 4 can also decode VP9 and AV1 and encode AV1 (Linux). ProRes stays a software codec on AMD Macs (Afterburner only decodes).
7. **Display features are real-Mac features.** Apple supports Adaptive-Sync (VRR) on a Mac Pro 2019 with W5500X–W6900X modules (DisplayPort only, macOS 12+), and HDR/EDR. So VRR and HDR are parity work for M1.3, not extras.
8. **Not achievable on macOS x86:** ROCm/HIP (AMD supports only Linux and Windows), D3DMetal/Game Porting Toolkit (Apple silicon), KosmicKrisp. Windows games on Ryzentosh would go through Wine/CrossOver with DXVK/vkd3d-proton on Vulkan; CrossOver 27 reportedly dropped Intel Macs (secondary source, W44), so that path is likely community-only.
9. **Linux already has almost everything** through Mesa and the in-kernel driver: Vulkan 1.4 (RADV), OpenGL 4.6, GLES 3.2, OpenCL 3.0 (rusticl, opt-in), ROCm on the 7900 XTX (not on the iGPU), and VA-API/Vulkan Video with AV1 encode on the 7900 XTX. Linux is our ground truth for what the hardware can do.
10. **The iGPU is a smaller RDNA2 part** with hardware ray tracing and mesh shaders on Linux, AV1 decode but no AV1 encode, and no ROCm support. On macOS it follows the same plan at M6.

### What Ryzentosh can deliver, and when

| Deliverable on macOS | Component | Milestone | Confidence |
|---|---|---|---|
| Display: all EDID modes, 1440p@240, HDR/EDR, VRR (Adaptive-Sync over DP), DSC, HDMI 2.1, multi-monitor | RyzentoshGPU.kext (framebuffer) | M1.2–M1.3 | [D] VRR and HDR are real-Mac features [W7,W8]; DSC and HDMI 2.1 [I] (Mac Pro 2019 is HDMI 2.0) |
| GPU compositing in WindowServer | RyzentoshGPU.kext (accelerator) | M2 | ROADMAP |
| Metal 3 (target families: Common1–3, Mac1, Mac2, Metal3) with ray tracing and mesh shaders, as Apple's AMD driver reports [V:RE §9.2] | Metal bundle in `/Library/GPUBundles` (Ryzentosh-POST) + kext | M3a | [V] discovery chain (RB-0004a); loading needs the ADR-0004 option A AMFI exception; the driver itself [I] |
| OpenGL 4.1 | Apple's `AppleMetalOpenGLRenderer` named via `IOGLBundleName`, on our Metal | M3b | [V] mechanism, [I] that it works on our Metal |
| OpenCL 1.2 | open: own CL driver bundle or Apple's CL over Metal | M3b | [U] |
| Vulkan 1.4 (RADV ICD, native) | RADV + a macOS winsys for our kext, shipped by POST | M3c | [D] RADV caps, [I] port |
| MoltenVK, ANGLE, Chrome/Firefox WebGL+WebGPU | third-party, on our Metal | after M3a | [I] |
| Safari WebGL/WebGPU | needs our Metal code mappable by the WebKit GPU process | M3d, **blocked by a decision** | [V] sandbox rule |
| VideoToolbox H.264/HEVC decode + encode (8-bit; 10-bit [U] U12), as inferred from Apple's AMD path [I] | VT decoder plugin (VTDecoderXPCService seam) + encoder path | M4 | [V] seam (decode), [U] encoder path |
| iGPU: same APIs at RDNA2 level | same kext and bundles | M6 | [I] |
| Metal 4 | parked (owner) | parked | see §9.1 |
| ROCm/HIP, D3DMetal/GPTK, KosmicKrisp | none | not achievable | [D] |

## 1. How to read this

- **Tags** (brief): **[V]** verified on our hardware or in a 25G241 binary (command or symbol given), **[D]** documented by the vendor or project (source number in brackets, e.g. `[D:M3]`), **[I]** inferred (reason given), **[U]** unknown (settling test in §11). Secondary sources (Wikipedia, review sites, forums) never make a cell [D]; they are marked [I].
- **Columns.** *Win* and *Linux* are split into dGPU (RX 7900 XTX, Navi 31, gfx1100, `1002:744c`) and iGPU (Raphael, gfx1036, 2 CU; disabled in the BIOS today). Windows is not installed on this machine, so Windows cells are [D], or [U] with the [I] lead in brackets when only inference or secondary sources back the support.
- **macOS columns.**
  - *Real Mac (ref)*: what Apple's own stack gives a Mac Pro 2019 with a Navi 21 Radeon Pro W6800X/W6900X. That is the parity bar. Apple's AMD stack on 25G241 has **no gfx11 path and no Raphael device ID**, so it drives neither of our GPUs [V:R4].
  - *Vermilion today*: the owner's daily system. Black-box only, filled from the probe runs. Until then every cell is **[U] probe pending** (`macos-gpu-probe.sh` on the daily).
  - *Ryzentosh*: which component delivers it, and the milestone; or "not achievable" with the reason.
- dGPU and iGPU behave the same on macOS for our plan (one kext, M6 for the iGPU), so the macOS columns are not split; differences are noted in the cell.

## 2. Graphics and rendering APIs

| API | Win dGPU | Win iGPU | Linux dGPU | Linux iGPU | macOS real Mac (ref) | Vermilion today | Ryzentosh path |
|---|---|---|---|---|---|---|---|
| Direct3D 12 | [U] (lead: AMD Adrenalin at FL 12_2 / SM 6.8 per secondary W40). FL 12_2 = DX12 Ultimate: DXR 1.1, VRS tier 2, mesh shader tier 1, sampler feedback 0.9, SM ≥6.5 [D:W15] | [U] (lead: FL 12_2, SM 6.7 per secondary W41) | via vkd3d-proton on RADV (Vulkan 1.3 + listed extensions) [D:W26] | same, vkd3d-proton [D:W26] | none natively; D3DMetal is Apple-silicon-only [D:W9] | [U] probe pending | not native; Wine + vkd3d-proton on our RADV ICD [I] (M3c+, community) |
| Direct3D 11 / 10 | [U] (lead: AMD driver) | [U] (lead: AMD driver) | DXVK on RADV (DXVK 3.x wants Vulkan 1.4) [D:W27] | DXVK [D:W27] | none natively | [U] probe pending | Wine + DXVK on RADV or MoltenVK [I] |
| Direct3D 9 | AMD driver (native vs. D3D9On12 not confirmed) [U] | [U] | DXVK [D:W27]; Gallium Nine is not in this Mesa [D:M15] | same | none | [U] probe pending | Wine + DXVK [I] |
| Metal | n/a | n/a | n/a | n/a | Metal 3 on Mac Pro 2019+ (not Radeon Pro 500) [D:W1]; Metal 4 Apple silicon only [D:W1,W2] | [U] probe pending | own Metal driver bundle + kext, target Metal 3, M3a [V:R1 loading chain] |
| Vulkan | AMD driver, Vulkan 1.4 conformant (RX 7900 XTX rows, Windows 10 and Linux, 2026-01-01) [D:W16] | [U] (Raphael not found in the Khronos list) | RADV Vulkan 1.4 (gfx8+), conformanceVersion 1.4.5.3 [D:M1,M2]; Khronos lists RADV on Navi 31/32/33 at 1.4 [D:W16] | RADV Vulkan 1.4 [D:M1,M2] | MoltenVK only (Vulkan 1.4 subset, not fully compliant) [D:W6] | [U] probe pending (WindowServer maps a `libvulkan_radeon` [V:R6]) | RADV ICD with a macOS winsys, M3c [I:M13]; MoltenVK on our Metal after M3a [I] |
| OpenGL | [U] (lead: AMD driver, GL 4.6 per secondary W40) | [U] (lead: GL 4.6) | radeonsi GL 4.6 [D:M10] (core and compatibility profiles [I]) | radeonsi GL 4.6 [D:M10] | GL 4.1 core, AMD renderer "4.1 ATI-7.1.8" [V/I:RE §12.2; V:B software renderer reports major GL 4] | [U] probe pending (`IOGLBundleName = AppleMetalOpenGLRenderer` [V:R1]) | Apple's GL-on-Metal renderer over our Metal, M3b [V mechanism R1, I outcome] |
| OpenGL ES | [U] (lead: AMD via ANGLE in browsers) | [U] (lead: same) | radeonsi GLES 3.2 [D:M10] | GLES 3.2 [D:M10] | none native (ANGLE in browsers) [I] | [U] probe pending | ANGLE on Metal in Chrome [I] |
| Zink (GL on Vulkan) | n/a | n/a | GL 4.6 on RADV [D:M10,W25] | same | n/a | n/a | possible on our RADV ICD; not needed (Apple GL exists) [I] |
| Direct2D / DirectWrite | [U] (lead: Windows, D3D11-based) | same | n/a | n/a | n/a | n/a | n/a |
| Core Graphics (Quartz 2D) | n/a | n/a | n/a | n/a | CPU rasteriser; composited by WindowServer [I] | [U] probe pending | works without GPU; GPU only via compositing (M2) [V:R5] |
| Core Animation / Core Image | n/a | n/a | n/a | n/a | on Metal (QuartzCore, CoreImage consume Metal devices) [V:R1 §1.3] | [U] probe pending | come with our Metal device (M3a) [I] |
| Skia | [U] (lead: GPU via D3D/Vulkan, Chrome Graphite/Ganesh) | same | GPU via Vulkan/GL [I] | same | GPU via Metal in Chrome [I] | [U] probe pending | via Metal in Chrome after M3a [I] |
| Cairo | CPU (image), no maintained GPU backend [I] | same | same | same | same (Quartz surface) [I] | n/a | n/a (CPU) |

Notes:
- *Gallium Nine* (D3D9 on Gallium): not in Mesa @ dcf1989's `src/gallium/frontends/` (only `dri hgl lavapipe mediafoundation rusticl teflon torx va wgl`) [D:M15]. On Linux, D3D9 goes through DXVK.
- *D3D12 on Linux* also has Mesa's `d3d12` Gallium driver, but that is the reverse direction (GL on D3D12, for WSL) [D:M10].

## 3. Web (per browser)

| API | Windows (Chrome/Edge · Firefox) | Linux (Chrome · Firefox) | macOS real Mac (Safari · Chrome · Firefox) | Vermilion today | Ryzentosh path |
|---|---|---|---|---|---|
| WebGL 1/2 | Chrome: ANGLE on D3D11 [I] · Firefox: ANGLE on D3D11 [I] | Chrome: ANGLE on GL/Vulkan [I] · Firefox: native GL [I] | Safari: WebGL 2 via ANGLE-Metal in the WebKit GPU process [I] · Chrome: ANGLE-Metal [I] · Firefox [I] | [U] probe pending (Safari report page) | Chrome/Firefox on our Metal after M3a [I]; **Safari blocked (§9.3)** |
| WebGPU | Chrome 113+ (D3D12) [D:W12] · Firefox 141+ [D:W12] | Chrome 144+: Intel Gen12+ first, AMD "tentative" [D:W11] · Firefox: not shipped [D:W12] | Safari 26: on by default, needs a Mac2 or Apple4+ Metal device, no vendor filter [D:W3; V:RE §9.3] · Chrome 113+ (Metal) [D:W12] · Firefox: Apple silicon only (145 on macOS Tahoe ARM64 [D:W12]; all Apple silicon from 147 [D:W10]) | [U] probe pending | Chrome on our Metal after M3a [I]; Safari blocked (§9.3); Firefox not on Intel Macs [D:W10] |
| Canvas 2D | GPU-accelerated in all (Skia/D2D) [I] | Chrome GPU, Firefox mixed [I] | Safari: CG/Metal [I] | [U] probe pending | after M3a [I] |
| SVG | CPU/GPU raster per browser [I] | same | same | n/a | after M3a [I] |
| WebXR | Chrome via OpenXR on Windows [U: source not reached] · Firefox: none [U] | none [I] | Safari: visionOS only [I] · Chrome/Firefox: none [I] | n/a | not achievable on macOS (no Mac WebXR) [I] |

Safari 26.6.2 is what 25G241 ships [V:B]. WebKit 25G241 x86 has WebGPU on by default and only needs a Mac2/Apple4+ Metal device [V:RE §9.3].

## 4. Compute

| API | Win dGPU | Win iGPU | Linux dGPU | Linux iGPU | macOS real Mac (ref) | Vermilion today | Ryzentosh path |
|---|---|---|---|---|---|---|---|
| OpenCL | [U] (lead: AMD driver, OpenCL 2.1 platform / C 2.0 per secondary W40) | [U] (lead: OpenCL 2.0, secondary) | rusticl on radeonsi: OpenCL 3.0/3.1, opt-in (`RUSTICL_ENABLE` unless the distro enables it) [D:M11]; ROCm also ships an OpenCL runtime [I] | rusticl 3.0 [D:M11] | OpenCL 1.2 [V:B platform `OpenCL 1.2 (Aug 18 2026 …)`, CPU device only without a GPU driver; V:RE string in OpenCL.framework] | [U] probe pending | OpenCL 1.2 via Apple's framework; GPU driver hook untraced [U:U8], M3b |
| HIP / ROCm | HIP SDK for Windows (7.2, "legacy" page) lists RX 7900 XTX (gfx1100) [D:W19]; whether the ROCm 10.2 matrix's single "Windows 11 25H2" row covers the RX 7000 column is unverified [U] | gfx1036 not listed [D:W18,W19] | ROCm 10.2: gfx1100 supported (Ubuntu, RHEL) [D:W18] | gfx1036 not listed = unsupported [D:W18] | none (AMD lists Linux and Windows only) [D:W18] | n/a | **not achievable** as ROCm; see §9.5 |
| SYCL / oneAPI | AdaptiveCpp lists AMD GPUs [D:W30]; that it runs on Windows via HIP [I]; Codeplay oneAPI-for-AMD is Linux-only [I snippet] | [U] | AdaptiveCpp lists AMD GPUs [D:W30] (via ROCm/HIP [I]); Codeplay plugin (Linux; gfx1100 not confirmed) [U] | [U] | AdaptiveCpp lists Apple GPUs [D:W30]; that this is a Metal backend usable on Intel Macs [I] | n/a | AdaptiveCpp on our Metal, if its Apple-GPU backend is Metal-based and not Apple-silicon-only [I] |
| DirectCompute | [U] (lead: D3D11/12 compute) | same | via DXVK/vkd3d-proton [I] | same | n/a | n/a | Wine path [I] |
| DirectML / Windows ML | DirectML in sustained engineering, Windows ML is the path [D:W29] | same | n/a | n/a | n/a | n/a | n/a |
| Metal compute / MPS / Core ML | n/a | n/a | n/a | n/a | Metal compute on AMD Macs (MPS, `MPSRayIntersector`, MPSGraph and Core ML's MPS/Espresso path all ship in x86 25G241 [V:RE §12.2]) | [U] probe pending | with our Metal device, M3a [I] |
| Vulkan compute | AMD driver [D:W16] | [U] | RADV; `VK_KHR_cooperative_matrix` (WMMA) only on gfx11+ [D:M5] | RADV, no cooperative matrix [D:M5] | MoltenVK [D:W6] | [U] probe pending | RADV ICD, M3c [I] |

## 5. Ray tracing

| Item | Win dGPU | Win iGPU | Linux dGPU | Linux iGPU | macOS real Mac (ref) | Vermilion today | Ryzentosh path |
|---|---|---|---|---|---|---|---|
| Hardware | 96 Ray Accelerators, one per CU; BVH4 box/triangle tests; traversal runs on the WGP (shader code, LDS) [I:W23, wording seen only in fetch summaries; I:W40,W43 count/BVH4] | 2 CUs → 2 RAs [I] | same silicon | same | Navi 21 has RAs too [I] | n/a | n/a |
| DXR 1.0/1.1 | [U] (lead: DXR 1.1 via FL 12_2; FL contents [D:W15]) | [U] (lead: same) | via vkd3d-proton [I] | same | n/a | n/a | Wine path [I] |
| Vulkan RT (`KHR_ray_tracing_pipeline`, `ray_query`, `acceleration_structure`, `position_fetch`) | [U] (lead: AMD driver) | [U] | RADV: enabled where `has_image_bvh_intersect_ray` (gfx10.3+) and ACO is used [D:M3] | same, gfx10.3 qualifies [D:M3] | MoltenVK: [U] | [U] probe pending | RADV ICD, M3c [I] |
| Metal ray tracing | n/a | n/a | n/a | n/a | Apple's AMD driver: `supportsRaytracing` = YES, plus primitive motion blur, multi-level instancing, traversal metrics and acceleration structures (`newAccelerationStructureWithSize:` …) [V:RE §9.2]; `MPSRayIntersector` present [V:RE] | [U] probe pending | our Metal driver, M3a: needs `newAccelerationStructure*`, intersection functions, and an AIR→gfx11 compiler path for `metal_raytracing` [I] |

## 6. Media (decode / encode per codec)

### 6.1 What the silicon does

| Codec | dGPU VCN 4.0.0 (×2 instances) | iGPU VCN 3.1.2 | Source |
|---|---|---|---|
| H.264 decode | ≤4096×4096, level 5.2 | ≤4096×4096 | [D:K1,K2; M8] |
| H.264 encode | ≤4096×4096 (kernel) / ≤4096×2304 (Mesa caps) | ≤4096×4096 (kernel) | [D:K1,K2; M8] |
| HEVC Main/Main10 decode | ≤8192×4352 | ≤8192×4352 | [D:K1,K2; M8] |
| HEVC encode | ≤8192×4352 (kernel), Main10 on VCN ≥2 | ≤8192×4352 | [D:K1,K2; M8] |
| VP9 decode | ≤8192×4352 | ≤8192×4352 | [D:K1,K2] |
| VP9 encode | no | no | [D:K1,K2] |
| AV1 decode | ≤8192×4352 on instance 0 only; profile 2 on VCN 4.0.0 | ≤8192×4352 | [D:K1,K2; M8] |
| AV1 encode | ≤8192×4352 on instance 0 only; 64×16 alignment (1920×1080 comes out 1920×1082) | **no** | [D:K1,K2,M8,W21] |
| JPEG decode | ≤16384×16384 | ≤16384×16384 | [D:K1,K2] |
| ProRes | no hardware | no hardware | [D:K1,K2] (absent) |

AMD's AMF table agrees: VCN 4.0 (Navi 31, 2 instances) decodes AV1 8/10/12-bit and encodes AV1 8/10-bit "in one VCN instance only"; VCN 3.0/3.1 (Raphael, 1 instance) decodes AV1 8/10-bit and has AV1 encode "N/A" [D:W20, re-checked]. W20 adds that AV1 encode is in one instance only ", except Strix Halo where it is supported on both".

### 6.2 Per API

| API | Win dGPU | Win iGPU | Linux dGPU | Linux iGPU | macOS real Mac (ref) | Vermilion today | Ryzentosh path |
|---|---|---|---|---|---|---|---|
| VideoToolbox | n/a | n/a | n/a | n/a | AMD Macs: H.264 and HEVC decode + encode through AppleGVA and AMDRadeonVADriver2; no VP9, AV1 not exposed (software `AV1DecoderSW`) [V/I:RE §12.2]; no AV1 encoder in the app-visible list [V:B]; ProRes is software (+Afterburner decode) [V:B, D:W13] | [U] probe pending | VT decoder plugin hosted by VTDecoderXPCService (platform, `disable-library-validation`) [V:R3]; encoder host [U]; M4 |
| Media Foundation / DXVA / D3D12 Video | [U] (lead: AMD driver exposes DXVA/D3D11/D3D12 video decode and MF encoders; not researched, U11) | [U] (same, U11) | n/a; Mesa's `mediafoundation` frontend is a Windows frontend for the `d3d12` driver [D:M15] | n/a | n/a | n/a | n/a |
| VA-API | n/a | n/a | radeonsi VA-API: codecs as §6.1 [D:M8]; H.264/HEVC need a build with `video-codecs` beyond the default `all_free` [D:M9] | same | n/a | n/a | n/a |
| Vulkan Video | AMD driver: `VK_KHR_video_encode_av1`, `decode_vp9` in recent notes [U: snippet only] | [U] | RADV: decode H.264/H.265/AV1/VP9, encode H.264/H.265/AV1, gated on the VCN firmware supporting write-memory (VCN4 enc fw minor ≥22, VCN3 ≥33) [D:M7] | same, AV1 decode only [D:M7,M8] | n/a | [U] probe pending | through the RADV ICD (M3c/M4) [I] |
| AMF | AMF on Adrenalin: H.264/HEVC/AV1 encode [D:W20] | H.264/HEVC [D:W20] | AMF on Linux (AMDGPU-PRO stack, and "experimentally with RADV") [D:W20 README] | [D:W20] | n/a | n/a | n/a |
| FFmpeg hwaccels | [U] (lead: d3d11va/d3d12va/dxva2 + `*_amf` encoders) | same | vaapi, vulkan + `*_vaapi`, `*_vulkan` [I] (codecs as §6.1; settled by probe L7, U3) | same | videotoolbox + `*_videotoolbox` [I] | [U] probe pending | videotoolbox on our VT plugin, M4 [I] |
| OpenMAX | n/a | n/a | no: Mesa removed the OMX frontend [D:M15] | no | n/a | n/a | n/a |

## 7. Display and windowing

| Item | Win dGPU | Win iGPU | Linux dGPU | Linux iGPU | macOS real Mac (ref) | Vermilion today | Ryzentosh path |
|---|---|---|---|---|---|---|---|
| Window-system GL binding | [U] (lead: WGL) | [U] (lead: WGL) | EGL, GLX (Mesa) [I] | EGL, GLX [I] | CGL (NSOpenGL) [V: bench probe uses CGL] | [U] probe pending | CGL via Apple's GL on our Metal, M3b [I] |
| Display engine | DCN 3.2: 4 pipes, 4 DSC, 4 DP 2.x (128b/132b) stream encoders, 2 DP 2.x link encoders, 1 HDMI FRL encoder [D:K3] | DCN 3.1.5: 4 pipes, 3 DSC, 1 FRL encoder [D:K3] | same | same | Navi 21 DCN 3.0 [I] | n/a | RyzentoshGPU.kext framebuffer (DCN 3.2 / 3.1.5), M1 [I] |
| DisplayPort | [U] (lead: DP 2.1 UHBR13.5, secondary W40) | DP 1.4-class / board dependent [U] | UHBR10/13.5/20 rates in DC [D:K6]; DP→HDMI 2.1 PCON support [D:K3] | same DC caps [D:K3] | DP 1.4 + DSC on MPX modules [I] | [U] probe pending | M1.2 link training; UHBR in M1.3 [I] |
| HDMI 2.1 (FRL) | [U] (lead: yes) | board dependent [U] | **native FRL enabled by default** in this kernel tree (`DC_FRL_MASK` in the default feature mask) [D:K4] | same code path [D:K4] | Mac Pro 2019 HDMI 2.0 [I] | [U] probe pending | M1.3 [I] |
| DSC | [U] (lead: DSC 1.2a, secondary) | DSC blocks in DCN 3.1.5 [D:K3] | DC DSC blocks [D:K3]; debugfs `dsc_clock_en` [D:K7] | same | yes on Mac Pro for 6K XDR [I] | [U] probe pending | M1.3 [I] |
| EDID / DisplayID | [U] (lead: AMD driver) | same | DRM EDID parser [I] | same | IOGraphics EDID [I] | [U] probe pending | M1.2 [I] |
| HDR10 / EDR | [U] (lead: HDR10) | [U] (lead: HDR10) | `HDR_OUTPUT_METADATA`, `Colorspace`, `max bpc` 8–16 on HDMI/DP [D:K5] | same [D:K5] | HDR10 on external displays, Mac Pro 2019 listed [D:W8]; EDR | 🔴 per COMPATIBILITY_MATRIX ("vermilion known issues"); [U] probe pending | M1.3 (framebuffer HDR metadata, #25 in Ryzentosh-GPU) [I] |
| VRR | FreeSync (Premium tiers not confirmed) [U] | FreeSync [U] | `vrr_capable` property on HDMI/DP/eDP (not MST) [D:K5] | same | Adaptive-Sync on Mac Pro 2019 with W5500X/W5700X/W6800X/W6900X/W6800X Duo, macOS 12+, no HDMI [D:W7] | 🔴 per COMPATIBILITY_MATRIX; [U] probe pending | M1.3; DP only, like Apple [D:W7] |
| Multi-monitor | 4 pipes [D:K3] | 4 pipes [D:K3] | same | same | yes [I] | 🔴 per COMPATIBILITY_MATRIX | M1.3 [I] |

## 8. Translation layers

| Layer | Win | Linux | macOS real Mac (ref) | Vermilion today | Ryzentosh |
|---|---|---|---|---|---|
| MoltenVK (Vulkan→Metal) | n/a | n/a | Vulkan 1.4 subset, not fully conformant; deprecated by Khronos but still "recommended for Intel-based Macs" [D:W6,W4] | [U] probe pending | runs on our Metal after M3a [I]; superseded for us by native RADV |
| KosmicKrisp (Mesa Vulkan→Metal) | n/a | n/a | Apple silicon only, built on Metal 4, macOS 26+; "will not support Intel-based Apple platforms" [D:W4,W5] | n/a | **not achievable** (needs Metal 4 and Apple silicon) |
| ANGLE (GLES/WebGL→Metal/D3D/Vulkan) | D3D11 backend [I] | GL/Vulkan backend [I] | Metal backend in Safari and Chrome [I] | [U] probe pending | on our Metal (Chrome after M3a; Safari §9.3) [I] |
| Zink (GL→Vulkan) | n/a | GL 4.6 on RADV [D:M10] | n/a | n/a | possible on RADV, not planned [I] |
| DXVK (D3D8–11→Vulkan) | n/a | yes; DXVK 3.x wants Vulkan 1.4 [D:W27] | via MoltenVK, limited [I] | [U] | on our RADV ICD [I] |
| vkd3d-proton (D3D12→Vulkan) | n/a | yes; needs Vulkan 1.3 + descriptor indexing (1M UpdateAfterBind), robustness2, push descriptors [D:W26] | not on MoltenVK [I] | [U] | on our RADV ICD (RADV meets it on Linux) [I] |
| D3DMetal / Game Porting Toolkit | n/a | n/a | Apple-silicon framing; no Intel mention [D:W9]; not in x86 25G241 (absent: no D3DMetal, libd3dshared or Metal shader converter in the cache or on disk [V:RE]) | n/a | **not achievable** on x86 |
| CrossOver / Wine | n/a | Wine/Proton [I] | CrossOver 27 dropped Intel Macs [I: secondary W44]; Wine itself runs on Intel | [U] | community path via DXVK/vkd3d-proton on RADV [I] |
| Rosetta | n/a | n/a | Apple-silicon only (x86 code on arm64); macOS 27 is the last with full Rosetta [D:W14] | n/a | irrelevant: this machine runs x86 natively |

## 9. The brief's specific questions

### 9.1 Metal 4 on x86

**Answer: Metal 4 is gated to Apple GPUs, not to the CPU architecture, and no x86 GPU qualifies today.** Apple documents Metal 4 as Apple-silicon-only [D:W1,W2]. The bench RE (Metal.framework `1EFC99EB`, 25G241 x86_64) shows the mechanism:

- [V] **The API is all there on x86.** Metal exports 149 MTL4 symbols, including the public descriptors and the private base classes a driver subclasses (`_MTL4CommandQueue`, `_MTL4CommandBuffer`, `_MTL4CommandAllocator`, `_MTL4Compiler`, `_MTL4ArgumentTable`, `_MTL4MachineLearningCommandEncoder`, …). The SDK headers (26.5 SDK) mark `MTLGPUFamilyMetal4 = 5002` and the MTL4 APIs `API_AVAILABLE(macos(26.0))` with no architecture guard. The bench probe also found the `MTL4*` classes at runtime [V:B].
- [V] **The family list comes from the driver's feature profile.** `-[_MTLDevice supportsFamily:]` @0x7ff80f4713d9 looks the family up in a table filled by `getSupportedFamilies(featureProfile)` @0x7ff80f57c2c4. Profiles 10000–10002 (the non-Apple ones) get Common1–3, Mac1, Mac2 (plus MacCatalyst1/2 when Catalyst is enabled) and, for 10002, Metal3. **Metal4 (0x138A) is only pushed on Apple-GPU profiles** (Apple7 and newer entry points, plus 20002 and 30000–30006). No Apple x86 driver overrides `supportsFamily:`.
- [V] **A second gate: `isAGX`.** `-[_MTLDeviceFeatureQueries initWithDevice:]` @0x7ff80f46cbf5 sets `isAGX` from the profile (false for 10000–10002). Every `familySupportsMTL4*` query returns `[device supportsFamily:(isAGX ? Apple7 : 0)]` (e.g. CommandQueue @0x7ff80f65bff4, Compiler @0x7ff80f65c126).
- [V] **The base factories return nil.** `newMTL4CommandQueue` @0x7ff80f585ec4, `newCommandAllocator` @0x7ff80f585ea4, and the `…WithDescriptor:error:`, `newArgumentTableWithDescriptor:error:` and `newCompilerWithDescriptor:error:` variants (which first call `validateMetal4SupportWithError:` @0x7ff80f586cc2, "Device does not support Metal 4.") all return nil unless a driver overrides them.
- [V] **No x86 driver touches MTL4.** 0 MTL4 imports or symbols in AMDRadeonX6000MTLDriver, AMDRadeonX5000MTLDriver, AMDMTLBronzeDriver and the Intel ICL/KBL drivers.
- [I] **MSL 4.0 compiles on x86 anyway.** `_MTLGetMaxAIRAndLanguageVersions` @0x7ff80f5d4585 maps MTLCompiler 32023/32024 (both in the x86 cache) to AIR 2.8 / MSL 4.0. Whether an AMD device accepts `MTLLanguageVersion4_0` is [U] (the probe's `mslCompile` line answers it on the daily).

**What an x86 driver would need to report Metal 4** [I]: override `supportsFamily:` to include 5002 (taking an Apple-GPU profile instead would flip `isAGX` and give Apple tile-GPU semantics to dozens of other queries, so that is not viable); override every `supportsMTL4*` query; implement all `newMTL4*`/allocator/compiler/argument-table/counter-heap/archive/serializer factories with subclasses of the `_MTL4*` bases; and provide Metal 4 semantics (placement sparse, residency sets, barriers, the ML encoder, MSL 4.0). Open: whether MTLDebug, GPU tools or the MTL4 front end check `isAGX` elsewhere [U]. That would be claiming a family Apple withholds from every non-Apple GPU, so for the parity rule it is "a real Mac can't do it". **Parked** (ROADMAP "Parked owner ideas").

### 9.2 The Metal 3 ceiling: families and features on Navi 21

**Answer: {Metal3, Mac2, Mac1, Common1, Common2, Common3} (+MacCatalyst1/2), through feature profile 10002.** Evidence from AMDRadeonX6000MTLDriver `BBB186ED` (Navi 2x class `GFX10_MtlDevice : GFXAAMD_MtlDevice`):

| Feature | Navi 21 on Apple's driver | Evidence | What our driver must do |
|---|---|---|---|
| Families | Metal3, Mac2, Mac1, Common1–3; no Apple*, no Metal4 | `-[GFX10_MtlDevice featureProfile]` @0x7ffb111e98c5 returns 0x2712 (10002) [V] | return profile 10002 (or override `supportsFamily:` with the same set) |
| Ray tracing | YES; also primitive motion blur, multi-level instancing, traversal metrics | `supportsRaytracing` @0x7ffb111e98f1 = 1 and the acceleration-structure methods [V] | acceleration structures, intersection functions, compiler support |
| Mesh shaders | YES (the base class is always NO, so it comes from the driver) | `supportsMeshShaders` @0x7ffb111e85ea [V] | mesh pipelines on gfx11 NGG |
| Function pointers / dynamic libraries | YES | @0x7ffb111e98db, @0x7ffb111e98d0 [V] | linkable AIR → gfx11 |
| Barycentrics, pull-model interpolation | YES | @0x7ffb111e9907, @0x7ffb111e98fc [V] | |
| 32-bit float filtering, BC compression | YES (BC via Mac1 for non-AGX) | @0x7ffb111e57c9; base @0x7ff80f659bc0 [V] | |
| Argument buffers | Tier 2 (`indirectArgumentBufferCapabilities` = 7) | @0x7ffb110f4fb3 [V] | |
| Read-write textures | Tier 2 | `deviceSupportsFeatureSet:` @0x7ffb111e57a1 [V] | |
| Sparse textures | **NO** (tile size 0; the family gate needs Apple6) | @0x7ffb110f62dc, @0x7ff80f65b673 [V] | nothing (parity) |
| Raster order groups, Int64, FP16, vertex amplification (×2) | YES | one-line getters [V] | |
| `maxThreadgroupMemoryLength`, `maxBufferLength` | ivars set at init | [U] values: probe on a real Navi 21, or our own choice from gfx11 limits | |
| MetalFX | spatial scaler: YES for any device; temporal scaler: YES for non-Apple GPUs; denoised temporal scaler and frame interpolator: Apple7 only; `supportsMetal4FX`: needs Metal4 | MetalFX `FA3BC5AF`, `+supportsDevice:` @0x7ffb14fbd208, @0x7ffb14fa75db, @0x7ffb14f994ab, @0x7ffb14fae087 [V] | nothing extra: MetalFX's spatial/temporal paths run on our Metal device |

The device name comes from the registry property `ATY,FamilyName` (fallback "Radeon HD") [V, `familyName` @0x7ffb111e5916]. These are Apple's gfx10.x capabilities; Apple ships none for gfx11 [V:R4].

### 9.3 WebGPU and WebGL in Safari 26 on x86

**Answer: WebGPU is on by default and needs only a Metal device that reports Mac2 (or Apple4+); WebGL runs on ANGLE's Metal backend; neither filters Intel/AMD.** From the bench RE (WebKit `511758D2`, WebGPU.framework `242530C2`, libANGLE-shared `36153F9A`):
- [V] Feature defaults (`+[WKPreferences _features]`): `WebGPUEnabled` default 1 (Stable), `WebGPUHDREnabled` 1, `WebGLEnabled` 1, `UseGPUProcessForWebGLEnabled` 1, `WebXRWebGPUBindingsEnabled` 0. Whether Safari.app overrides them is [U] (`defaults read com.apple.Safari`).
- [V] `WebGPU::hardwareCapabilities(id<MTLDevice>)` @0x7ffe04dcb3a0 checks `supportsFamily:` Apple4–Apple7 and **Mac2** (0x7d2), and only `maxBufferLength` besides; no low-power, unified-memory, vendor or Intel check. `wgpuInstanceRequestAdapter` @0x7ffe04dd0940 fails only with "No adapters present" / "Device does not support WebGPU" etc. [I] So a Mac2/Metal3 device from our driver qualifies.
- [V] libANGLE-shared has only the Metal backend (44 `rx::DisplayMtl::` symbols, 0 CGL/GL/Vulkan display symbols).

**The blocker is the sandbox, not WebGPU.** The WebKit GPU process (`com.apple.WebKit.GPU`) is one of the six library-validation processes, and its sandbox profile allows `file-map-executable` only under `/System/Library/{Components,CoreServices,Extensions,Video/Plug-Ins,Frameworks,PrivateFrameworks}`, `/usr/lib` and cryptex paths; `/Library/GPUBundles` is not mappable there [V:R2, `com.apple.WebKit.GPUProcess.sb` lines 208–212, 247–250]. Vermilion's plugin lives under `/System/Library/CoreServices/…`, which needs a broken seal [V:R2 line 350]. So:
- [I] A Metal driver in `/Library/GPUBundles` (our plan, ADR-0004 option A) serves WindowServer and apps but not Safari's GPU process: Safari's WebGL and WebGPU would have no Metal device there (or Safari would fall back to software / disable WebGPU).
- [I] Options for M3d, for an ADR: (a) install the Metal bundle on the system volume (needs a broken seal, as Vermilion does; conflicts with E-SB); (b) accept "Safari without GPU acceleration" as a documented gap; (c) find an Apple-sanctioned path (none found in RB-0004a Q4). Chrome and Firefox load GPU code outside these rules [I], so they are unaffected.

### 9.4 Vulkan on macOS: RADV ICD vs MoltenVK vs KosmicKrisp

| | RADV ICD (our plan) | MoltenVK | KosmicKrisp |
|---|---|---|---|
| Vulkan version | 1.4 (gfx8+), conformance 1.4.5.3 on Linux [D:M1,M2] | 1.4 subset, not fully conformant [D:W6] | 1.3 conformant (Oct 2025), 1.4 (Sep 2026) [D:W4] |
| RT / mesh / video | hardware RT (gfx10.3+), mesh (gfx10.3+), Vulkan Video [D:M3,M4,M7] | limited by Metal features [I] | Apple silicon features [I] |
| Runs on Intel/AMD Macs | needs our kext | yes, recommended for Intel Macs [D:W6] | no [D:W4,W5] |
| Needs from us | a new RADV winsys replacing `winsys/amdgpu` + `ac_linux_drm.c` (buffer objects, contexts, command submission, fences, VM) over our kext's user client; WSI for CAMetalLayer/IOSurface [D:M13 for the current Linux-only winsys; I for the rest] | a Metal 3 device (M3a) [I] | Metal 4 + Apple GPU: impossible |
| Licence | MIT (Mesa) [I] | Apache-2.0 [I] | MIT (Mesa) [I] |

### 9.5 ROCm / HIP on macOS

- [D:W18] AMD's ROCm 10.2 matrix lists Linux and Windows only, and gfx1100 (yes) / gfx1036 (no). There is no macOS ROCm.
- [I] What it would take: the ROCm stack needs a KFD-like kernel interface (queues, doorbells, HSA signals, SVM) plus ROCr/HIP runtime ports and the LLVM AMDGPU code objects. Our kext would have to expose an amdkfd-compatible user client, and ROCr/HIP/comgr would need macOS ports. Large, unsupported, and outside parity (no real Mac runs HIP).
- [D:W28] Prior art for *compute without ROCm on macOS*: tinygrad's TinyGPU (MIT) drives "AMD RDNA3+" GPUs on macOS 13+ over USB4/Thunderbolt with a DriverKit extension and its own user-space AMD driver (`tinygrad/runtime/ops_amd.py`, `support/am/`), compiling with AMD's comgr. [I] That shows RDNA3 compute from user space is feasible, but it is tinygrad-only, not HIP, and it would compete with our kext for the device.
- Verdict: **not achievable as ROCm/HIP**; GPU compute on macOS is Metal compute (M3a), OpenCL 1.2 (M3b) and Vulkan compute (M3c).

### 9.6 D3DMetal / Game Porting Toolkit on x86

- [D:W9] Apple's GPTK page frames the toolkit around "Mac with Apple silicon" and does not mention Intel.
- [I] D3DMetal translates D3D to Metal and targets Apple-silicon GPU features (W1 and W2 do not mention D3DMetal).
- [D:W1,W2] Metal 4 is Apple-silicon-only.
- [V:RE] 25G241 x86 contains no D3DMetal, `libd3dshared`, Metal shader converter or GPTK files (shared-cache map and filesystem search).
- Verdict: **not achievable on x86.** The x86 route for Windows games is Wine + DXVK/vkd3d-proton on Vulkan (our RADV ICD), community-maintained.

## 10. Sources

Local clones (read-only), cited as path:line at the commit given.
- **M** = Mesa @ `dcf1989` (2026-11-27, 27.0.0-devel), `repositories/mesa`.
  - M1 `src/amd/vulkan/radv_instance.h:20-25` (`RADV_API_VERSION` 1.4, `RADV_API_VERSION_1_3`); `radv_physical_device.c:1836-1841` (1.4 for gfx8+).
  - M2 `radv_physical_device.c:2455-2460` (conformanceVersion 1.4.5.3); `:2809-2810` (non-conformant warning only for GFX12+).
  - M3 `radv_physical_device.c:264-284` (`radv_enable_rt`, `radv_emulate_rt`), `:702,769-772` (RT extensions); `src/amd/common/ac_gpu_info.c:351` (`has_image_bvh_intersect_ray = gfx_level >= GFX10_3 …`).
  - M4 `radv_physical_device.c:67-76` (`radv_taskmesh_enabled`: NGG, ACO, gfx10.3+, no indirect0 bug), `:902`; `ac_gpu_info.c:1066-1078` (Raphael MEC firmware < 18 bug).
  - M5 `radv_physical_device.c:189-192` (`radv_cooperative_matrix_enabled`: gfx11+), `:705`.
  - M6 `radv_physical_device.c:732` (fragment shading rate gfx10.3+).
  - M7 `radv_physical_device.c:812-837` (Vulkan Video extensions), `radv_video.c:96-112`, `radv_video_enc.c:66-84`, `src/amd/common/ac_video.c:121-136` (`write_memory_supported`: VCN4 enc minor ≥22, VCN3 ≥33).
  - M8 `ac_video.c:295-345` (decode caps: AVC 4096², HEVC Main10 8192×4352, AV1 VCN ≥3.0 except 3.0.33), `:356` (AV1 profile 2), `:494` (HEVC Main10 encode), `:515-532` (AV1 encode VCN ≥4.0, 64×16 alignment), `:418-424` (AVC encode 4096×2304).
  - M9 `meson.options:746-758` (`video-codecs` default `all_free`).
  - M10 `docs/features.txt:229` (GL 4.6: radeonsi, zink, d3d12…), `:274` (GLES 3.2), `:524` (Vulkan 1.4: radv/gfx8+), `:814` (Rusticl OpenCL 3.0).
  - M11 `docs/rusticl.rst:9-12` (`RUSTICL_ENABLE` opt-in), `meson.options:140-146`, `src/gallium/frontends/rusticl/core/device.rs:506-518` (CL 3.1 or 3.0).
  - M12 `src/amd/common/amd_family.h:115-124` (GFX10.3 group incl. Raphael), `amd_family.c:178,180` (gfx1036, gfx1100), `ac_gpu_info.c:754` (FAMILY_RPL → RAPHAEL).
  - M13 `src/amd/vulkan/winsys/` contains only `amdgpu/`; `src/amd/common/ac_linux_drm.c`.
  - (M14 is unused.)
  - M15 `src/gallium/frontends/` listing (`dri hgl lavapipe mediafoundation rusticl teflon torx va wgl`; no VDPAU, OMX or Nine).
- **K** = Linux amdgpu @ `9437ee8` (v7.4-rc5 merge, 2026-11-26), `repositories/linux-amdgpu`, under `drivers/gpu/drm/amd/`.
  - K1 `amdgpu/soc21.c:52-96` (VCN 4.0.0 encode/decode tables per instance).
  - K2 `amdgpu/nv.c:97-100` (encode: AVC 4096², HEVC 8192×4352), `:198-204` (Yellow Carp decode incl. AV1), `:254-259` (VCN 3.1.1/3.1.2 → those tables). Raphael's VCN is 3.1.2 per W22.
  - K3 `display/dc/resource/dcn32/dcn32_resource.c:702-717` (res caps), `:2423-2425` (`dp_hpo`, `dp_hdmi21_pcon_support`, `edp_dsc_support`); `dcn315/dcn315_resource.c:871-885`, `:2060-2062`.
  - K4 `amdgpu/amdgpu_drv.c:224` (default `amdgpu_dc_feature_mask` includes `DC_FRL_MASK`), `include/amd_shared.h:292-294`.
  - K5 `display/amdgpu_dm/amdgpu_dm_connector.c:3320-3347` (max bpc 8–16, colorspace, `HDR_OUTPUT_METADATA`, `vrr_capable`).
  - K6 `display/dc/dc_dp_types.h:62-64` (UHBR10/13.5/20).
  - K7 `display/amdgpu_dm/amdgpu_dm_debugfs.c:3184-3199` (DP connector debugfs: `link_settings`, `dsc_clock_en`, `dp_dsc_fec_support`, `max_bpc`).
- **R** = Ryzentosh-GPU @ `2ba997c`, `docs/LLMs/re/`.
  - R1 `RB-0004a-metal-loading-chain.md` §1.1–§1.4 (Metal discovery via `IOAccelerator` + `MetalPluginName`, `gpu_bundle_find_trusted`, `/Library/GPUBundles`; live `IOGLBundleName = AppleMetalOpenGLRenderer`; QuartzCore/CoreImage consume Metal devices).
  - R2 same file, Q2 table (sandbox `file-map-executable`, WebKit GPU process) and line 350 (Vermilion's plugin placement).
  - R3 same file, Q4 and the client table (VTDecoderXPCService: platform, `disable-library-validation`).
  - R4 `RB-0004bc-gate.md` (no gfx11 or Raphael in Apple's AMD stack; kext device IDs Navi 10/12/14/21/23; libSC newest emitter GFX10.3).
  - R5 RB-0004a Q6 (SkyLight software compositor without a Metal device).
  - R6 RB-0004a Q3 client table (WindowServer maps `NVMTLDriver`, `libnvmtl_translate`, `libvulkan_radeon`): a process-map observation, not code reading.
- **B** = bench probe run, this brief: `tools/probes/macos-gpu-probe.sh` on the dev bench (25G241, no GPU kext loaded, no Vermilion), 2026-12-06 22:44Z. Results quoted in the cells marked "bench".
- RE = reverse-engineer run on the bench, this brief (§9.1–9.3, §12.2).

Web (primary unless marked secondary; fetched 2026-12-06; "re-checked" = fetched a second time by an independent agent).
- W1 Apple, "Mac computers that support Metal 3 / Metal 4", https://support.apple.com/en-us/102894 (published 2026-03-10). Metal 3: "Mac Pro introduced in 2019 or later" (excluding Radeon Pro 500 models); Metal 4: "Mac with Apple silicon". Re-checked.
- W2 Apple, WWDC25 Platforms State of the Union, https://developer.apple.com/videos/play/wwdc2025/102/ (2025-06-09): "macOS Tahoe will be the final release for Intel Macs"; "Metal 4 is designed exclusively for Apple silicon". Re-checked.
- W3 WebKit, "WebKit features in Safari 26.0", https://webkit.org/blog/17333/webkit-features-in-safari-26-0/ (2025-09-15): WebGPU "now shipping in Safari 26.0 for macOS…"; no hardware restriction stated. Re-checked.
- W4 Khronos, "From portability to conformance…", https://www.khronos.org/blog/from-portability-to-conformance-a-new-chapter-for-layered-vulkan-on-apple (2026-11-25): "KosmicKrisp will not support Intel-based Apple platforms"; MoltenVK remains recommended there; KosmicKrisp 1.3 CTS Oct 2025, 1.4 CTS Sep 2026. Re-checked.
- W5 Mesa docs, KosmicKrisp, https://docs.mesa3d.org/drivers/kosmickrisp.html: "for macOS on Apple Silicon hardware … on top of Metal 4, which requires macOS 26". Re-checked.
- W6 MoltenVK README, https://github.com/KhronosGroup/MoltenVK (2026): "layered implementation of Vulkan 1.4", "not fully compliant", deprecated, "recommended option for Intel-based Macs". Re-checked.
- W7 Apple, "Use an Adaptive Sync external display with your Mac", https://support.apple.com/en-us/102144 (2026-07-16): Mac Pro (2019) with W5500X, W5700X, W6800X, W6900X or W6800X Duo; macOS 12+; "Do not use an HDMI cable or adapter". Re-checked (the Intel list also has some 2019–2020 MacBook Pro/Air and iMac models).
- W8 Apple, "Play HDR video on Mac", https://support.apple.com/en-us/102205 (2026-03-10): lists "Mac Pro introduced in 2019 or later"; requires "an HDR10-compatible display, TV, or projector"; the 1080p cap names only some Intel Mac mini/MacBook models. Re-checked.
- W9 Apple, Game Porting Toolkit, https://developer.apple.com/games/game-porting-toolkit/: "evaluate your unmodified Windows executable on Apple silicon"; no Intel mention. Re-checked.
- W10 Mozilla, Firefox 147 release notes, https://www.firefox.com/en-US/firefox/147.0/releasenotes/ (2026-01-13): WebGPU "enabled for devices with Apple Silicon processors". Re-checked.
- W11 Chrome, "What's New in WebGPU (Chrome 144)", https://developer.chrome.com/blog/new-in-webgpu-144 (2026-01-07): Linux "starting with support for Intel Gen12+ GPUs … tentative plan to expand it to more devices (AMD, NVIDIA)". Re-checked.
- W12 web.dev, "WebGPU is now supported in major browsers", https://web.dev/blog/webgpu-supported-major-browsers (2025-11-25): Chrome 113 on Windows (D3D12), macOS, ChromeOS; Firefox 141 on Windows; Firefox "Support for Linux, Android, and Intel-based Macs is in progress". Re-checked.
- W13 Apple, Afterburner, https://support.apple.com/en-us/101662 (2023-08-17): accelerates "decoding and playback" of ProRes and ProRes RAW; Mac Pro (2019) only. Re-checked.
- W14 Apple Developer news, https://developer.apple.com/news/?id=w5ngl9k2 (2026-09-01): "macOS 27: Final release to support Rosetta". Re-checked.
- W15 Microsoft, D3D12 Feature Level 12_2 spec, https://microsoft.github.io/DirectX-Specs/d3d/D3D12_FeatureLevel12_2.html (minimums: SM 6.5, raytracing tier 1.1, VRS tier 2, mesh shader tier 1, sampler feedback tier 0.9, WDDM 2.0), and https://devblogs.microsoft.com/directx/new-in-directx-feature-level-12_2/ (2020-08-27). Re-checked.
- W16 Khronos conformant products, https://www.khronos.org/conformance/adopters/conformant-products: AMD rows [967] (Windows 10) and [968] (Ubuntu, kernel 6.11), 2026-01-01, Vulkan 1.4, list the RX 7900 XTX; Mesa/RADV rows for RADV_NAVI32 [887] and RADV_NAVI33 [888] (2025-01-10) and RADV_NAVI31 [833] (2024-11-27) at 1.4. No Raphael row found. Re-checked.
- W17 AMDVLK discontinuation, https://github.com/GPUOpen-Drivers/AMDVLK/discussions/416 (2025-09-15): "throwing our full support behind the RADV driver as the officially supported open-source Vulkan driver". Re-checked.
- W18 ROCm compatibility matrix, https://rocm.docs.amd.com/en/latest/compatibility/compatibility-matrix.html ("ROCm 10.2.0 compatibility matrix", 2026-08-26): lists "AMD Radeon RX 7900 XTX (gfx1100)"; no gfx1036 (its Ryzen APU list is gfx1103 and gfx1150–1153); OSes are Linux distributions plus a "Windows 11 25H2" row; which GPU columns that row spans was not settled by the fetches (U11). Release notes https://rocm.docs.amd.com/en/latest/about/release-notes.html (2026-11-18). Re-checked.
- W19 HIP SDK for Windows system requirements, https://rocm.docs.amd.com/projects/install-on-windows/en/latest/reference/system-requirements.html (2026-07-31, "legacy").
- W20 AMF wiki, "GPU and APU HW Features and Support", https://github.com/GPUOpen-LibrariesAndSDKs/AMF/wiki/GPU-and-APU-HW-Features-and-Support (edited 2025-12-05): "RX 79xx | Navi31 | VCN 4.0 | 2", "Ryzen 7xxx | Raphael | VCN 3.1 | 1", per-VCN codec rows, "AV1 encoder supported in one VCN instance only, except Strix Halo where it is supported on both". AMF README for OS support (Linux: AMDGPU-PRO, "experimentally with RADV"). Re-checked.
- W21 AMF wiki, "AV1 Encoder", https://github.com/GPUOpen-LibrariesAndSDKs/AMF/wiki/AV1-Encoder (2022-12-15): 1920×1080 output "would have a resolution of 1920x1082".
- W22 Linux kernel docs, AMD hardware components, https://www.kernel.org/doc/html/latest/gpu/amdgpu/amd-hardware-list-info.html: Raphael DCN 3.1.5 / GC 10.3.6 / VCN 3.1.2; RX 7900 XT/XTX GC 11.0.0 / VCN 4.0.0 / DCN 3.2.0 (page built from 7.4.0-rc5). Re-checked.
- W23 GPUOpen, RDNA performance guide, https://gpuopen.com/learn/rdna-performance-guide/ (2023-03-22): traversal "runs on the RDNA WGP and uses LDS extensively" (both the re-check and the review saw it only in a fetch summary; exact wording unconfirmed, so cells citing it are [I]). No ray-accelerator count on the page.
- W24 Mesa docs, RADV, https://docs.mesa3d.org/drivers/radv.html: "GFX8 and newer (GCN 3-5 and RDNA): Vulkan 1.4"; `radv_emulate_rt` (default false) exposes RT "on GFX10 and below through software emulation". Re-checked.
- W25 Mesa docs, Zink, https://docs.mesa3d.org/drivers/zink.html (GL 4.6 requirements; also local `docs/drivers/zink.rst`).
- W26 vkd3d-proton README, https://github.com/HansKristian-Work/vkd3d-proton: "Vulkan 1.3", descriptor indexing "with at least 1000000 UpdateAfterBind descriptors", `VK_EXT_robustness2`, `VK_KHR_push_descriptor`; mutable descriptors and descriptor buffer "highly recommended". Re-checked.
- W27 DXVK wiki, Driver support, https://github.com/doitsujin/dxvk/wiki/Driver-support (2026-06-28): DXVK 3.x "A compatible driver should support Vulkan 1.4". Re-checked.
- W28 tinygrad @ `b832485` (local clone, MIT), `docs/tinygpu.md:3-9`, `tinygrad/runtime/ops_amd.py:816-853`, `tinygrad/runtime/support/system.py:115-125`.
- W29 Microsoft, DirectML version history, https://learn.microsoft.com/en-us/windows/ai/directml/dml-version-history (2026-01-09): "sustained engineering … moved to Windows ML".
- W30 AdaptiveCpp README, https://github.com/AdaptiveCpp/AdaptiveCpp ("GPUs from Intel, NVIDIA, AMD, and Apple"; names no backend per vendor and no OS; BSD-2-Clause).
W31–W39 are unused.
- W40 (secondary) Wikipedia, Radeon RX 7000 series (FL 12_2, SM 6.8, GL 4.6, OpenCL 2.1, 96 RAs, DP 2.1 UHBR13.5).
- W41 (secondary) Wikipedia, RDNA 2 (FL 12_2, SM 6.7).
- W42 Apple, macOS 26 release notes, https://developer.apple.com/documentation/macos-release-notes/macos-26-release-notes ("OpenGL still remains in the SDK", per the first research pass only; the re-check fetch returned no body, so this is treated as [I] and the bench probe is the evidence that OpenGL.framework is present).
- W43 (secondary) Chips and Cheese, RDNA 2/3 ray tracing (2023-03-22): BVH4 nodes.
- W44 (secondary) report of CrossOver 27 dropping Intel Macs (2026-06-12); the CodeWeavers page was not reachable.

## 11. Unknown cells and the test that settles each

Section ids refer to the probe output (`## L<n>` Linux, `## M<n>` macOS).

| # | Cell | Settling test | Where |
|---|---|---|---|
| U1 | Every *Vermilion today* cell | `sh tools/probes/macos-gpu-probe.sh` from Terminal in the GUI session (with the prebuilt `macos-gpu-probe` copied next to it) + `web-gpu-report.html` in Safari. Covers Metal, VT, GL, CL, refresh range/VRR interval and EDR headroom (`--display`). Not covered: DSC state and DP link rate on macOS (no known registry key; read them from the framebuffer's ioreg once Vermilion's keys are known) | daily (F8 → USB EFI), M0–M6 |
| U2 | Linux dGPU: actual Vulkan version/extensions, RT, mesh, video caps | `linux-gpu-probe.sh` L2 | Omarchy on this machine |
| U3 | Linux dGPU: VA-API and Vulkan Video encode/decode per codec, incl. HEVC Main10 and the AV1 1082-line padding (L7 prints `coded_height` per encode) | L6, L7 (per render node, GPU named) | Omarchy |
| U4 | Linux: rusticl OpenCL version, ROCm on gfx1100 | L4, L5 (ROCm packages may be missing: recorded, not installed) | Omarchy |
| U5 | Linux display: VRR, HDR metadata, max bpc, DSC on the LG 27GR95QE over DP; HDMI FRL on the dGPU HDMI port | L8 (run as root for debugfs `dsc_clock_en`, `link_settings`, `max_bpc`, firmware). The FRL rate has no debugfs file: read it from the EDID's Max FRL line plus `dmesg \| grep -i frl` after the cable move | Omarchy (+ cable move for HDMI) |
| U6 | Linux browsers: WebGPU on RADV in Chromium (Linux AMD is "tentative"), Firefox WebGPU | a manual Chromium/Firefox window with `web-gpu-report.html` plus `chrome://gpu` (L9 `--browser` is best effort: headless dumps often end early and print INCOMPLETE) | Omarchy |
| U7 | All iGPU Linux cells (Vulkan, RT, mesh MEC ≥18, AV1 decode, no AV1 encode, DCN 3.1.5 outputs) | full Linux probe with the iGPU enabled in the BIOS (owner) | Omarchy, iGPU session (M6 / bridge 0005) |
| U8 | macOS: OpenCL GPU driver hook (`libcl2module` key) | RE on 25G241: trace `libcl2module` / OpenCL.framework device discovery (which IOAccelerator key or bundle it loads) | bench, RE |
| U9 | macOS: VideoToolbox *encoder* hosting for a third-party hardware encoder (is there an encoder XPC seam like VTDecoderXPCService?) | RE on 25G241 (VTEncoderXPCService entitlements, CodeDirectory flags) | bench, RE |
| U10 | Safari WebGL/WebGPU behaviour without a mappable Metal driver (software fallback vs. disabled) | `web-gpu-report.html` in Safari on the bench (no Metal device) and later on a candidate with our bundle in `/Library/GPUBundles`. Safari masks the renderer string, so the page also logs a `failIfMajorPerformanceCaveat: true` context attempt and `isSecureContext` | bench now; candidate at M3d |
| U11 | Windows-only cells (D3D9 native, Media Foundation/DXVA, Vulkan Video, Work Graphs on RDNA3, Raphael Vulkan conformance, FreeSync tiers, max displays) | AMD primary pages (amd.com was unreachable from the research agents) | desk, browser |
| U12 | macOS real-Mac values that need a live Navi 21 (`maxThreadgroupMemoryLength`, `maxBufferLength`, MSL 4.0 acceptance, HEVC 10-bit on AMD) | `macos-gpu-probe` on a real Navi 21 Mac if one is ever available, or tracing the driver's init stores. On the daily, `--vt` tries an HEVC Main10 hardware encode session and M5 a Main10 decode/encode through ffmpeg | bench RE; daily for Vermilion |
| U14 | Does anything besides the factories (MTLDebug, GPU tools, MTL4 front end) check `isAGX` / the profile? (only matters if Metal 4 is ever un-parked) | xref callers of `familySupportsMTL4*` and `isAGX` in Metal and MTLDebug | bench RE |
| U15 | Where the x86 H.264 hardware encoder registers (AppleVideoEncoder is arm64e-only) | `VTCopyVideoEncoderList` on the daily with a working GPU driver; RE of VideoToolbox/AppleGVA | daily probe M3 + RE |
| U16 | Safari.app overriding WebKit's WebGPU default | `defaults read com.apple.Safari` + Develop › Feature Flags on the bench | bench |
| U13 | WebXR on Chrome/Windows, Firefox | immersiveweb.dev / MDN compat tables | desk |

## 12. Evidence log

### 12.1 Bench probe, 2026-12-06 22:44Z (dev bench, 25G241, no GPU kext, no Vermilion)

Command: `sh macos-gpu-probe.sh` (prebuilt `macos-gpu-probe`, compiled on the bench with the Command Line Tools, `-Wall` clean). Excerpts:

```
metal.deviceCount: 0
metal.systemDefault: nil
vt.hwDecode.avc1|hvc1|vp09|av01|apcn|…: no            (no GPU driver loaded)
vt.encoder: apcn …prores-422 hw=unset                 (ProRes encoders are software)
vt.encoder: avc1 com.apple.videotoolbox.videoencoder.h264 hw=unset
vt.encoder: hvc1 com.apple.videotoolbox.videoencoder.hevc.vcp hw=unset
  (no 'av01' encoder in the list)
vt.hwEncodeSession.avc1|hvc1|av01|apcn: create status -12908   (kVTCouldNotFindVideoEncoderErr-class: no HW encoder)
gl.renderer[0]: id 0x01020400 accelerated 0 online 1 vramMB 0 majorGL 4   (Apple software renderer)
cl.platform[0].version: OpenCL 1.2 (Aug 18 2026 18:56:47)
cl.device[0]: <CPU> | OpenCL 1.2 | driver 1.1 | OpenCL C 1.2 | type CPU
metal4.class.MTL4CommandQueueDescriptor|MTL4CompilerDescriptor|MTL4ArgumentTableDescriptor|
  MTL4CommandAllocatorDescriptor|MTL4RenderPassDescriptor: present
Safari: 26.6.2
```

Re-run 2026-12-07 00:20Z with probe v2 (one process per area, watchdog): all areas exit 0, results as above. Registering the VP9/AV1 supplemental decoders does not change `no` without a GPU driver; HEVC Main10 encode session: create status -12908; `--display` over ssh: 0 CoreGraphics active displays, one NSScreen at 30 Hz with EDR headroom 1.

### 12.2 RE on the bench

Static, user-level RE by the reverse-engineer subagent (claude-opus-5-5), 2026-12-06, on the dev bench (25G241 x86_64, no GPU kext). Tools: `dyld_info`, CLT `lldb` in static mode with `.tbd` stubs, small self-written resolvers; REA was not available. Addresses are unslid shared-cache VAs. Only symbol names, short strings and offsets are recorded; no Apple bytes. Images and LC_UUIDs:

| Image | LC_UUID |
|---|---|
| Metal.framework | 1EFC99EB-0C56-3592-8090-C533B987E870 |
| AMDRadeonX6000MTLDriver (x86_64h) | BBB186ED-C8E3-3641-BDED-1B0202AA2173 |
| AMDRadeonX5000MTLDriver / AMDMTLBronzeDriver | F3BBB839-608E-3F2F-BD5F-758D595245BB / E1405157-5DDF-3665-BA25-DC7AE7C6133F |
| AppleIntelICL/KBLGraphicsMTLDriver | B3DD3C3A-7A60-3027-91FB-62019822A7E6 / 3D5203DF-2E2D-3D6F-9416-7F8CBBE1289C |
| MTLCompiler 32023 / 32024 | CB2FE74F-FBB9-3BE0-B87D-E63430BF0710 / 889C9859-73F9-369A-9E65-E06DEFB79D32 |
| MetalFX | FA3BC5AF-E99C-3AD9-BD22-0A26CF8E3953 |
| WebGPU.framework / WebKit / WebCore | 242530C2-7AED-3E8A-A329-744C97DFDE1A / 511758D2-B6FE-34C1-809E-733684D684B0 / FFD8F37A-E380-3BAC-896A-71A06A9C27D0 |
| libANGLE-shared | 36153F9A-DC55-3E20-9594-73F71ED76075 |
| OpenCL / GLEngine | A53F131B-E711-3699-A035-EA564F8B2293 / 3291CC42-915A-3383-9AC0-BE22C81FD741 |
| AMDRadeonX6000GLDriver (on disk) | 3CF7E6D3-7DE7-374D-9447-61DD2EA0365E |
| AMDRadeonVADriver2 / AppleGVA / AppleGVACore | 8D3BA61E-7BC7-3BDF-ADB3-A7866360B6DE / CA5414F3-6937-3C05-9EA2-D82B35AFD4F0 / AE432F34-E493-30A0-B817-39F12EBF6AA9 |
| VideoToolbox | E7231BEA-6388-3D0A-95C0-A93CE970B96B |
| MPSRayIntersector / MPSGraph / CoreML / Espresso | 43598642-4BB7-34FA-BA7B-1A172D924B2F / B1DD16D0-DCCC-30F4-A399-13DCF0BEA9CC / C74CE72D-4BC2-3E7C-BBE0-C7C58AB42BDD / 3EC26C2D-263C-3341-BEB2-37E67A8BC36B |

Further results not quoted above:
- **OpenGL / OpenCL** [V]: GLEngine `__cstring` has "4.1" @+0x165aa2 and "4.10" @+0x165aa6; AMDRadeonX6000GLDriver carries `ATI-7.1.8` (= its bundle version), so [I] the AMD renderer string is "4.1 ATI-7.1.8". OpenCL holds "OpenCL 1.2 (Aug 18 2026 18:56:47)" @+0x4df9b (matches the bench probe).
- **Video** [V unless marked]: AMDRadeonVADriver2 has AVC and HEVC encode/decode processors, MPEG-2, VC-1, JPEG decode, and a VCN AV1 decode processor (`AvdVcnAv1DecDataProcessor`), but no VP9. AppleGVA forces AMD for AVC/HEVC decode and encode (`gvaForceAMDAVCDecode`, `gvaForceAMDHEVCEncode`, …) and has no AV1 strings, so **AV1 hardware decode is not exposed on AMD Macs** [I]. VP9 hardware decode (`AppleGVAVPXDecoder`) is [I] Intel's. Plug-ins: `AppleGVAHEVCDecoder`/`Encoder` (x86_64), `AppleVideoDecoder` (x86_64+arm64e), `AppleVideoEncoder` and `AppleProResHWDecoder` (arm64e only), `AV1DecoderSW` and an `AV1EncoderSW` bundle (software; the encoder is not in the app-visible encoder list [V:B]), `AppleAfterburnerProResDecoder`. Where the x86 H.264 hardware encoder registers is [U].
- **MPS / Core ML** [V]: `MPSRayIntersector` and `MPSGraph` exported; CoreML links MPS, MPSGraph, Espresso and Metal.
- **Commands behind the absence claims** [V]: "149 MTL4 symbols" = `dyld_info -exports` on Metal.framework filtered for `MTL4`; "0 MTL4 references" = `dyld_info -exports -imports` on each x86 MTL driver filtered for `MTL4`, plus the lldb symtab of the AMD X6000 driver, AMDRadeonX6000Shared and the Intel ICL driver; "no D3DMetal" = a grep of the x86_64 shared-cache `.map` for `d3dmetal|libd3dshared|metalshaderconverter|metalirconverter|GamePortingToolkit`, plus `find -maxdepth 4` over `/System/Library/{Frameworks,PrivateFrameworks,Extensions}`, `/usr/lib`, `/Library/Apple`, `/Library/Frameworks`, `/usr/local` and `/Applications` for those names, `*Game Porting*` and `*gptk*`. Helpers (all user-level): `dyld_info -uuid/-exports/-linked_dylibs/-load_commands`; CLT `lldb` in static mode on a stub target with `-needed_library` .tbd stubs; a small resolver that annotates RIP-relative operands; a C-string grepper over a mapped cache image; `+[WKPreferences _features]` for WebKit defaults.
- Left on the bench: `~/tmp-rb0010` (own tools only, 152 KB) and one crash log from a `dyld_info -objc` run. The bench rebooted twice during the RE (about 23:40 and 23:43, orderly shutdowns from another thread's test cycle).

## 13. Probes

- `tools/probes/linux-gpu-probe.sh` (bash): read-only; `--no-media` skips the ffmpeg round trips, `--browser` runs headless Chromium on the report page, root adds debugfs (firmware, DSC). Missing tools are listed, never installed. Identity filter on every output line (the whole body is piped through `scrub`; MACs and private IPv4 are masked). Per-device Vulkan extension lists; ffmpeg round trips per render node with the GPU named and the Vulkan device derived from that DRM node. Smoke-tested on the Dell (Intel, no AMD GPU), so the AMD-specific paths (IP discovery names, RADV, VA-API on VCN, debugfs) have not run on AMD yet.
- `tools/probes/macos-gpu-probe.sh` (POSIX sh, runs under macOS `/bin/sh` = bash 3.2) + `tools/probes/macos-gpu-probe.m` (ObjC: Metal families/features/MSL versions, a compute dispatch, mesh and RT pipeline builds, MetalFX `supportsDevice:`, Metal 4 presence and Metal 4 object creation; VideoToolbox hardware decode/encode per codec, with the VP9/AV1 supplemental decoders registered first and an HEVC Main10 session; CGL OpenGL; OpenCL; display refresh/EDR). The script runs each area (`--metal`, `--vt`, `--gl`, `--cl`, `--display`, `--metal4`) in its own process under a watchdog, so an abort or hang in one does not lose the rest. **Untested paths:** the bench has 0 Metal devices, so the Metal code (mesh and RT MSL, the dispatch, the Metal 4 factories) has compiled but never executed; the first daily run is also its test. The daily has no compiler: build the binary on the bench (`DEVELOPER_DIR=$HOME/Developer/CommandLineTools`) and copy it next to the script.
- `tools/probes/web-gpu-report.html`: WebGL 1/2 (plus a `failIfMajorPerformanceCaveat` context), WebGPU (adapter info, features, limits, a compute pipeline under a validation error scope), WebXR, Canvas colour space, `isSecureContext`; the adapter, device and WebXR awaits have timeouts and every line is written as it comes, so a hang leaves the earlier results. Open from disk in each browser.

Model/effort: claude-opus-5-5 / high (this worker), web research claude-haiku-5-5 (web-researcher, web-fetch), RE claude-opus-5-5 (reverse-engineer). Review: claude-fable-5-2 / high, REQUEST CHANGES on the first version (52 of 62 checked cells OK; 5 probe blockers, 17 should-fix, 9 nit groups); all findings addressed in c2fcaa7. Fable re-check of c2fcaa7: APPROVE WITH NITS (all blockers verified fixed); its should-fix (headless `--browser` truncation, now flagged INCOMPLETE) and most nits folded into the next commit.
