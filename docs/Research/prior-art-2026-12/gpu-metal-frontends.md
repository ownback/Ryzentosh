# Investigation GPU-2: metal2vulkan, reims-vgpu, 780m-hackintosh (ownback/Ryzentosh#15)

Read-only, facts only, clean-room for Ryzentosh-GPU. Paths are `repositories/<name>/...`. No ChefKiss material opened.
Grep of 780m-hackintosh and the other two for "chefkiss" found no mention. 780m-hackintosh forks Cobalt64
(Almosst-DEV); Cobalt64 was NOT opened and its provenance is unchecked (see hand-off H14).
Reuse status for all three: facts-only for Ryzentosh-GPU regardless of licence.

All three were built with heavy AI agent involvement (see section 3 of each). Treat their prose "measured"
claims as author-asserted unless a test or script in the repo reproduces them.

---------------------------------------------------------------------
## A. metal2vulkan (steelbrain) @ 3c0e166

### A1. What works, claims vs evidence
- Rust workspace, 7 crates (`repositories/metal2vulkan/AGENTS.md` table). Translator (`metal2vulkan`): Metal AIR/metallib -> SPIR-V
  per stage + pipeline layout + bind interface (compute, render, tessellation, tile, mesh).
  Runtime (`metal2vulkan-runtime`): a Metal-shaped API (device, buffers, textures, samplers, queues, command
  buffers, events, compute/blit/render encoders, pipeline states, presents) run on a Vulkan 1.3 device via `ash`.
- Not an app-level thing: it is a library. It names no macOS guest build; nothing in it targets a macOS guest
  directly. Consumers (reims-vgpu, Cobalt64, 780m-hackintosh) supply the macOS side.
- Evidence is substantial and mostly authored by the owner: `crates/metal2vulkan-conformance` (one case run on real Metal and on the runtime,
  compared field by field; machines named: Apple M3 Max macOS 27.0.1, AMD Radeon Pro 5300M), `crates/metal2vulkan-validation`
  (authored cases on Metal and Vulkan), `crates/metal2vulkan-harness` (compute workloads vs CPU refs), `docs/CONFORMANCE-COVERAGE.md`,
  `docs/VALIDATION.md`, CI at `repositories/metal2vulkan/.github/workflows/ci.yml`. Runtime README quotes timings on Radeon 780M (RADV PHOENIX, Mesa 26.2.6),
  Iris Xe (ANV), Apple M3 Max (KosmicKrisp 26.3.1).
- Coverage: `docs/METAL-COVERAGE.md`: of 2135 SDK items, 650 implemented, 1061 missing, 424 out of scope.
  Missing and relevant to a real desktop: argument encoders (M, 24 items), indirect command buffers (L, 56), function tables /
  dynamic libraries (L, 24), rasterization rate maps (L), mesh pipelines (L, 33), tile pipelines (L, 20), counter sample
  buffers (M, 54), parallel render encoding (M), resource state encoder / sparse (M), shared textures/events across processes (M),
  debug groups (S). A missing call "cannot answer wrongly" (typed refusal). `docs/REFUSALS.md` lists refusals with basis
  (translator refusals: 40 device, 69 ours, 3 "metal-takes").
- Floor: Vulkan 1.3 device with bufferDeviceAddress, shaderInt64, descriptor indexing etc. (runtime README "Floor", ~line 7133). Requires
  "identity pointer" domain, so any Vulkan driver lacking those is refused at `Device::new`.
- Claim vs evidence mismatch to note: the Reddit pitch says "Metal Device API backed by Vulkan"; the repo itself says it is a Rust API shaped like Metal
  and that the consumer implements the objc `MTLDevice` (see A2). So "works on macOS" is not something this repo shows.

### A2. Architecture
- Route (AGENTS.md, `docs/ARCHITECTURE.md`): `metal2vulkan-air` parses metallib container + LLVM bitcode -> typed IR -> canonicalize;
  `metal2vulkan` stages memory/, lower/, structurize/, spirv/, pipeline/, bind/ -> SPIR-V per stage; compile under a deadline and
  budget; precision notes recorded where Metal's answer is only near-matched (stable codes).
  Accepts "AIR text" too (`.ll` via llvm-as). MSL source is NOT compiled here; it needs Apple's metal compiler to produce AIR first
  (README: input is metallib / AIR bitcode / .ll). Test tools: llvm-as >= 21, spirv-val.
- It is NOT an MTLDevice bundle and NOT an injected library. `crates/metal2vulkan-runtime/README.md` "What the consumer implements": ten
  Metal objects/getters (heaps, labels, reflection, binary archives, resource options, parent textures, ...) are left to the consumer, and
  the runtime README lists IOSurface, drawables and source compiles as consumer-owned. The macOS-visible `MTLDevice` is the consumer's: in reims-vgpu
  it is the guest bundle `RgfxMetalDevice` (section B). Contrast with AMDMTLBronzeDriver: that is Apple's own IOAccel-based
  `MTLDevice` class loaded via the accelerator's MetalPluginName; m2v supplies the Vulkan back end behind such a class, nothing more.
- Memory contract: consumer owns memory blocks, mapping hooks (`BlockMappings`), import/export of surfaces (IOSurface planes as imported blocks),
  presents via swapchain; one VkDevice shared by every guest process and the compositor; 4 runtime threads per device (block-maker, submit, completion, reaper).
- macOS-host provision: loader + Mesa KosmicKrisp/driver can be shipped in a bundle via `Instance::with_drivers` (VK_LUNARG_direct_driver_loading).

### A3. Quality and maturity
- Very high discipline: typed refusals with declared basis, generated coverage tables, golden-table CI, 0.x "Beta" (README). Single owner (git log: 1 author in the shallow clone; shallow so history is not visible).
- AI-written: yes by design. `AGENTS.md` is "Rules for any AI agent working in this repository" with "owner's rules"; style of docs (huge exhaustive READMEs, generated tables) consistent
  with agent authorship. It carries no AI-use prohibition.
- crates.io 0.1.0 is an unrelated earlier design; 0.2.0 is git-only.

### A4. Licence
- `repositories/metal2vulkan/LICENSE`: dual `GPL-2.0-or-later OR LGPL-3.0-or-later`, recipient's choice; texts in LICENSE-GPL-2.0, LICENSE-LGPL-3.0, LICENSE-GPL-3.0.
  No AI clause (grep for AI/LLM/machine in LICENSE: only "details"). No per-directory split; each published crate carries copies held equal by a test.
  Derivatives: 780m-hackintosh keeps its modified copy under LGPL-3.0 in `third-party/metal2vulkan-n48/` (separate cdylib, loaded dynamically).
- For Ryzentosh-GPU: facts only.

### A5. Hand-offs (metal2vulkan)
- H1 (RB-0004a / GPU phase "Metal"): `repositories/metal2vulkan/docs/METAL-COVERAGE.md` @3c0e166 is an authoritative list of which Metal API surface a non-Apple
  back end can answer today, and which refusals a macOS 26 system client reaches ("Reach: system" in `docs/REFUSALS.md`: 6 translator refusals a guest's CoreAnimation/CoreImage/VideoToolbox plausibly reaches). Use it as a checklist of what
  WindowServer/CoreImage need from a Metal driver, independent of who implements it.
- H2 (RB-0004b): m2v is evidence that a Metal-level (not Vulkan-level) cut is workable; our parity rule says an Apple-native Metal driver bundle must
  still sit above it. It is not a route for Navi 31 on its own (needs a Vulkan driver on macOS: RADV Darwin port, i.e. 780m-hackintosh section C).
- H3: AIR -> SPIR-V is only needed if we choose a Vulkan/RADV back end. A native-ISA Metal driver (parity target) needs an AIR -> GCN/RDNA3 compiler, which m2v does not provide.
  Fact: AIR front end (`crates/metal2vulkan-air`) is reusable knowledge for reading metallib/AIR layout (facts only for us).

---------------------------------------------------------------------
## B. reims-vgpu (steelbrain) @ 58e33ee

### B1. What works, claims vs evidence
- Claims (`repositories/reims-vgpu/README.md`): "Beta ... largely stabilized". x86-64 macOS guest on QEMU (Linux or Windows host)
  with accelerated graphics on the host's Vulkan; drivers load on macOS 26.4 and later for now (x86-64); tested macOS 26 on RTX 5080 laptop, Radeon 780M (Linux),
  Intel UHD 630 (Windows 11). arm64 macOS 14 to 27 on QEMU/"Ambrosia" firmware. Screenshots of macOS 26 Tahoe desktop on both.
  AGENTS.md says the guest side is meant to work on every x86-64 macOS 11 to 26 and arm64 14+, README says 26.4+ for now.
- Evidence: `docs/graphics-kext/design.md` (8906 lines) has measured tags ("measured on an RTX 5080 Laptop, x86-64 macOS 26.6.1: desktop composites on our Metal device and
  Safari WebGL renders, csrutil enabled"); `docs/graphics-kext/dgpu-oracle.md` (3016 lines) records a black-box oracle of real hardware
  (Radeon Pro 5300M Navi 14 on AMDRadeonX6000 / IOAcceleratorFamily2, Intel UHD 630, MacBookPro16,1, macOS 26.7.1 25G241 x86_64 (the SAME build as ours), and an M3 Max) over 52 questions (Q1..Q52);
  tests: `tests/shaders/*.metal` + .metallib (~100 shaders), guest bundle tests in `guest/bundle/tests`, probes in `guest/bundle/tools/oracle`, CI `.github/workflows`,
  `docs/accuracy-ledger.md` (intended deviations), `docs/known-issues.md` (479 lines). Prebuilt kexts are committed under `guest/prebuilt/`.
- Not verified here: we did not run anything. Known issues file shows real limits (multi-GPU selection, About This Mac naming, Wayland windows, etc.).

### B2. Architecture: what it teaches about the minimum contract (main value)
Source for all items below: `repositories/reims-vgpu/docs/graphics-kext/design.md` ("Stage 3 guest stack", ~line 8249; "Stage 3 accelerator kext", ~8435; Decided 12, 14, 15) and headers named.

**Kext (one bundle, three IOServices on one PCI device, PCI 1234:5247)** (`guest/kext/src/Info.plist`):
| Personality | IOClass | IOMatchCategory | Base class |
|---|---|---|---|
| ReimsGraphics | ReimsGraphics | IOFramebuffer | `IOFramebuffer` on x86-64 (`ReimsGraphics.hpp:102`); `IOMobileFramebufferLegacy` on arm64 (`ReimsGraphics.hpp:104`) |
| RgfxAccelerator | RgfxAccelerator | IOAccelerator | `IOAccelerator` (SDK-public, `RgfxAccelerator.hpp:370`) |
| RgfxDeviceControl | RgfxDeviceControl | RgfxDeviceControl | IOService (device control) |
- Also a fake `AppleGraphicsDeviceControl` IOService (`AppleGraphicsDeviceControl.hpp:31`) providing AGDC for the display; HID pointer device (`RgfxPointerDevice`).
- OSBundleLibraries: AppleGraphicsDeviceControl 1.0.0, IOAcceleratorFamily2 2.0.0, IOGraphicsFamily, IOHIDFamily, IOPCIFamily, IOSurface 1.0 + kpi.* (`guest/kext/src/Info.plist`).
- Probe score 30000 (above Apple's generic IONDRV match). Display match: category `IOFramebuffer`, matched by PCI `0x52471234`.
- The design's own "fork" (Decided 15): the guest x86-64 macOS 26 "carries IOGPUFamily + IOGPU.framework", WindowServer composites with Metal through an
  IOSurface display pipe on IOGPU that the driver provides; the author found IOAccelerator2 "cannot start in a kernel where IOGPU runs" and so aligns with IOGPU, yet the kext
  links against `IOAcceleratorFamily2`. The scaffold admits the exact IOGPU kernel base class is "boot-gated / Apple-private, not in SDK or KDK" and so subclasses SDK `IOAccelerator` and publishes its own user-client ABI.
  (Note: this contradicts nothing hard; the Radeon Pro 5300M oracle machine runs AMDRadeonX6000 on IOAcceleratorFamily2 under 25G241, so both Apple families exist on that build. Flag for RB-0004a: which kernel family a real discrete AMD on x86 25G241 uses is IOAccelFamily2 per dgpu-oracle.md header, not IOGPU.)

**How WindowServer/Metal finds the GPU** (design.md "Discovery/load", RgfxAccelerator.hpp header):
1. IOAccelerator service registered with registry properties set in `start` BEFORE `registerService`: `MetalPluginName = reims-graphics`, `MetalPluginClassName = RgfxMetalDevice`,
   `IOGLBundleName = AppleMetalOpenGLRenderer`, `AcceleratorProperties` (with `IOAccelDisplayPipeCapabilities`), `DisplayPortCount = 1`;
   optional `IODVDBundleName`, `IOVARendererID`, `IOGVACodec` (video). Metal finds it via `IOServiceMatching("IOAccelerator")`.
2. Bundle `/Library/GPUBundles/reims-graphics.bundle` (`guest/bundle/Info.plist`: `NSPrincipalClass = RgfxMetalDevice`, BNDL, LSMinimumSystemVersion 26.0). Metal does NOT scan that directory; it
   loads the path from MetalPluginName. => parity with how AMDMTLBronzeDriver is loaded (same two keys).
3. `RgfxMetalDevice` subclasses private `IOGPUMetalDevice` (`guest/bundle/src/RgfxMetalDevice.h:75`, chain `AGX<gpu>Device -> AGX<family>Device -> IOGPUMetalDevice -> _MTLDevice -> NSObject`
   in `RgfxMetalPrivate.h`), conforms to `<MTLDevice, MTLDeviceSPI>`; entry `-initWithAcceleratorPort:` (returns nil to decline). The base fills limit tables (zero limits make CoreImage refuse).
   Apple's IOGPUMetalDevice base opens an IOGPU device user client (type 5) and calls selector 2 (device info, 536 bytes out) then selector 0 (config, 64 bytes out), no scalars; both must succeed at exact size or the device is nil
   (`guest/kext/src/RgfxIOGPUReplies.hpp`). Config: dedicatedMemorySize u64 @0x10, shared memory u64 @0x20, rest zero; device info all zero except u32 @0x14 = table count (0). **Minimum IOGPU contract = these two replies.**
4. Other user-client types on the accelerator: type 0 = IOAccel surface client (`kIOAccelSurfaceClientType`, `RgfxSurfaceUserClient`); type 4 = display pipe (`RgfxDisplayPipeUserClient`); type 5 = IOGPU device (above);
   our own type for the Metal transport (`kRgfxAccelUserClientType`, `RgfxUserClientABI.hpp`); GL surface/drawable clients (`RgfxGLUserClients`), shared-event client, VideoToolbox paravirt service/client (`RgfxVtService`).
5. Surface user client (type 0) selectors answered (`RgfxSurfaceUserClient.hpp`): 7 SetIDMode, 0x11 SetShapeBackingAndLength, 9 SetShape, 0/3 Read/WriteLockOptions (-> IOAccelSurfaceInformation), 1/4 unlocks, 0xa Flush. Everything else refused unsupported.
6. Display pipe user client (type 4; opened by IOAccelerator.framework `IOAccelDisplayPipeCreate`, called by IOPresentment for each framebuffer naming an accelerator via `IOAccelIndex`) selectors (`RgfxDisplayPipeUserClient.hpp`):
   0 associate(fb index)->accelerator id; 1 mode scaler (struct out 24: unsupported); 2 capabilities (serialized dict); 3 notification register (VBL/transaction, async, struct in 24); 4 begin transaction -> id;
   5/6/7 gamma tables (plane / before matrix / after matrix); 8 submit transaction (struct in 280); 9 wait transaction (struct in 12); 10..13 never called by WindowServer seen (10/11 linearization/post-gamma, 12 surface copy, 13 triage).
   Semantics: plane 0 IOSurface of a submitted transaction goes to the host as PRESENT_SURFACE; transaction completes at the next refresh the host reports; at most 2 outstanding; VBL = one-shot notification with callback, refcon and 64-bit times as two 32-bit words.
7. Framebuffer must carry the 3 properties IOKit's `IOAccelFindAccelerator` reads so the fb->accelerator lookup resolves (`IOAccelIndex` etc.; named in 780m's `Navi48AccelPeer.hpp` too).
8. Metal composite path: WindowServer draws the display into the display surface; the Metal compositor uses `-newTextureWithSurface:buffer:` -> accel method `SurfaceScanout`. Before the accelerator existed (stage 2), WindowServer ran the SOFTWARE compositor on the IOFramebuffer alone
   ("Software compositor activated", reaches desktop on 26.5.2 / 26.6.1 / 26.7.1 x86-64). So **minimum for a desktop: IOFramebuffer only (software compositor); minimum for Metal desktop: + IOAccelerator service with the Metal keys + type 0/4/5 clients + the bundle.**
9. GL: the system's `AppleMetalOpenGLRenderer` is used via `IOGLBundleName`; picks vendor settings from the device's `vendorName` ("AMD"/"ATI" vs "NVIDIA"/"Intel" else `supportsFamily:` Apple7/5; unknown vendor ends the process "Unknown GPU!!"). Reims answers vendorName "AMD" on x86-64. For us an AMD vendorName is natural; notes on provoking vertex, GL_POINT polygon, texture upload paths are per-vendor behaviours of Apple's renderer.

**Trust gate (load policy, relevant to any unsigned third-party bundle with SIP on)** (design.md ~8265-8300): Metal asks the system whether the bundle path is trusted; yes only for a path with the SIP "rootless" storage class. Their kext `guest/rgfxgate` (a "Graft" client) writes the bundle and applies that class + restricted flag from kernel context, and answers
library-validation / mmap / signature MAC checks by code-directory hash, with six MAC dispatcher routes (`_mac_file_check_library_validation`, `_mac_file_check_mmap`, `_mac_vnode_check_signature`, `_mac_vnode_check_{create,open,truncate}`). No boot-args, SIP on. Sandbox note: sandboxed processes read `/Library/GPUBundles` only if their profile takes the graphics rules; on a full system they place the tree under
`/System/Library/CoreServices/CoreTypes.bundle/Contents/Library/<id>` with a symlink at `/Library/GPUBundles/...`. All measured on x86-64 26.7.x guests per the doc. This is directly relevant to Ryzentosh bundle install (RB-0004a loading chain).

**Command submission / memory / display flips** (design.md Decided 2-3, 14, "Stage 2 wire protocol", "Stage 3 wire protocol: the Metal-call stream"):
- Cut = Metal-level calls: the guest bundle encodes `MTLCommandQueue`/encoder calls into a per-queue submission ring and completion ring in device BAR2 memory (shared with the host); doorbell = BAR0 register write of ring id (`RGFX_REG_DOORBELL`), exposed as user-client method 0; interrupts only when armed, MSI-X.
  The kext's user client only maps each process's own "window" of the BAR2 region into the task and rings doorbells; it never sees command contents. Control ring owned by the framebuffer for display/present messages. Kext feature word negotiates features (`kRgfxKextFeature*`).
- Memory: IOSurfaces live in guest RAM (IOSurface.kext), accelerator keeps a per-surface device cache with sync at CPU lock/unlock ("discrete model"); optional in-place sharing of surface pages (`RGFX_FEATURE_SURFACE_PAGES`). Matches how a real dGPU Mac behaves (dgpu-oracle.md Q1).
- Display: IOFramebuffer scanout from host memory with no copy; present = display-pipe transaction (PRESENT_SURFACE) as above; colour (gamma/matrix) through pipe selectors 5-7 where the host takes `RGFX_FEATURE_DISPLAY_COLOR`; multiple displays (BAR5).

**Real-AMD oracle data (very relevant, same OS build)**: `docs/graphics-kext/dgpu-oracle.md` lists measured behaviours of an AMD Navi 14 on macOS 26.7.1: IOSurface-backed texture coherence rules (Q1), managed storage (Q2), shared (Q3), load/store (Q4), command-buffer timing/handlers (Q7), error words (Q8), limits and formats (Q9), runtime source compile (Q10), function pointers, dynamic libraries, mesh, rate maps, events, GL renderer queue depth (Q49), etc.
These are black-box Metal API results from Apple's AMD driver. Useful as ACCEPTANCE references (what apps may rely on) for a native Navi 31 Metal driver, not as code.

### B3. Quality and maturity
- Mature for a hobby project: ~39k lines of kext source in `guest/kext/src`, 158 files in `guest/bundle/src`, native tests per header (`tests/user_client_words_test.cpp`, `place_test.cpp`), `docs/lessons.md`, `docs/accuracy-ledger.md`, `docs/known-issues.md`; Rust host with testkit fake `Platform`. Beta stage declared. Prebuilt kexts committed (binary, unreviewed).
- AI-written: yes. `AGENTS.md` ("Working on this repository", rules for agents), per-change style, commit emoji conventions, huge comment blocks with measured/read/inferred tags. No ban on AI in any file read.
- Dependencies: QEMU fork (steelbrain/qemu-reims-vgpu) as submodule (not checked out), Ambrosia firmware, reims-util, Graft (in-tree at `guest/graft`, has its own LICENSE).

### B4. Licence
- `repositories/reims-vgpu/LICENSE`: `GPL-2.0-or-later OR LGPL-3.0-or-later`, applies to everything except QEMU (vendor/qemu keeps QEMU licences) and one SDL-derived 8x8 font (public domain). No AI clause found (read the full LICENSE head; `LICENSES/` = SPDX texts only). `guest/graft/` ships its own `LICENSE` and `LICENSES/` (not read for terms; check before any reuse discussion).
- Names Apple-private classes and selectors (IOGPUMetalDevice, IOGPU user-client type 5, etc.): these are interface facts, not copyrightable code, but our clean-room rule says record, do not copy.
- For Ryzentosh-GPU: facts-only.

### B5. What a bare-metal Navi 31 driver (RyzentoshGPU.kext) could mirror (RB-0004b answer)
Mirror (as interface contract, re-derived from Apple's binaries by our own reverse-engineer agent, using these facts as the checklist):
1. Same three-service shape on one PCI device: IOFramebuffer-category display service + IOAccelerator-category service carrying `MetalPluginName`/`MetalPluginClassName` set before `registerService`.
2. The accelerator must answer the IOAccel surface client (type 0), display-pipe client (type 4), and, if the bundle subclasses IOGPUMetalDevice, the type-5 device client (selectors 2 and 0 with exact sizes).
   BUT on real AMD x86 25G241 the accelerator is `AMDRadeonX6000` on IOAcceleratorFamily2 with Apple's own bundle (parity target), and the Metal base class is `MTLIOAccelDevice`, not `IOGPUMetalDevice`. Which family we use is a decision for RB-0004a; reims shows IOGPU/paravirt path is viable only because a paravirt device has no hardware command stream.
3. Display service must nominate the accelerator (framebuffer properties `IOAccelIndex`, IOAccelFindAccelerator lookup) and support the pipe transaction model; fall back to software compositor if the accelerator is absent (proven path).
4. Unsigned bundle load with SIP on needs the rootless storage-class tag and cdhash answers: the Rgfx gate design is a worked solution; the question for us is whether we would sign/notarize or reuse that approach (facts only).
5. IOSurface discrete-model sync rules and Metal coherence rules from dgpu-oracle.md.
Does NOT transfer: the paravirt ring protocol, host-side Vulkan/Metal translation, the Metal-call stream (a bare-metal driver submits PM4/IBs itself), and the decision to answer IOGPU config blobs with zeros (only valid because the device has no real memory/table topology).
Net for RB-0004b: reims shows the paravirt contract is "Metal call stream + surfaces + display pipe", all above the point where a bare-metal driver would put real command processing; so a paravirt-style shim is not a shortcut to the parity rule, but it does give a precise, tested checklist of everything ABOVE the hardware layer.

### B6. Hand-offs (reims-vgpu)
- H4 (RB-0004a): `repositories/reims-vgpu/docs/graphics-kext/design.md` @58e33ee lines ~8249-8330 document Metal bundle discovery: `MetalPluginName`/`MetalPluginClassName` on an IOAccelerator service, `/Library/GPUBundles`, no directory scan, trust gate. Fact for the loading chain.
- H5 (RB-0004a): `repositories/reims-vgpu/guest/kext/src/RgfxIOGPUReplies.hpp` @58e33ee: IOGPU type-5 user-client selectors 2 (536 B) and 0 (64 B), exact-size success required or the MTLDevice is nil. Fact for GPU phase "Metal device nil diagnosis".
- H6 (GPU display phase): `repositories/reims-vgpu/guest/kext/src/RgfxDisplayPipeUserClient.hpp` @58e33ee: display pipe type 4 selectors 0-9, sizes, completion semantics.
- H7: `repositories/reims-vgpu/guest/kext/src/RgfxSurfaceUserClient.hpp` @58e33ee: IOAccel surface client selector list and lock/flush semantics; the IOFramebuffer-scanout aliasing used by software compositor.
- H8: `repositories/reims-vgpu/guest/kext/src/Info.plist` @58e33ee: personalities, categories, probe score, OSBundleLibraries (IOAcceleratorFamily2, AGDC, IOSurface).
- H9 (SIP/bundle trust): `repositories/reims-vgpu/docs/graphics-kext/design.md` ~8265-8330 plus `repositories/reims-vgpu/guest/rgfxgate/src/` (six MAC hooks, storage class, placement under CoreTypes.bundle). Hand to the security/loader owner; check the six prototypes on 25G241.
- H10 (acceptance tests): `repositories/reims-vgpu/docs/graphics-kext/dgpu-oracle.md` @58e33ee measured on 25G241 AMD Navi 14: the oracle list is a ready acceptance matrix for Navi 31 Metal behaviour; probes in `repositories/reims-vgpu/guest/bundle/tools/oracle/` are source we should not copy but whose question list we can adopt.
- H11: GL renderer vendor switch (design.md ~8420): present AMD `vendorName` so Apple's GL renderer takes the AMD-class settings.

---------------------------------------------------------------------
## C. 780m-hackintosh (OscarrWu, MIT) @ 965d83f

### C1. What works, claims vs evidence
- Single squashed commit (965d83f "docs: move stage documentation out of the public repo", 2026-11-22), single author; the stage docs are NOT in the repo (`docs/` has only SVGs). So hardware claims cannot be read back.
- README claims: "native driver for RDNA3 iGPUs on macOS"; roadmap stages 0 forensics, 1 skeleton, 2 power-up and firmware, 3 memory and queues "complete (two-round hardware re-verification passed)", 4 display and acceleration "in progress (requirements phase)", 5 Metal planned, 6 daily driver planned.
  "Experimental preview ... only run on test PCs", "Can I install this? Not yet". `BUILDING.md`: "only been run on one x86_64 test PC with one RX 9070 XT" (the RDNA4 line).
- **Therefore: the 780M line (gfx1103, PCI 1002:15BF) reaches: PSP + SMU + GFX readiness + SDMA + MES + GART/GPUVM + IH + a compute-ring PM4 test with fence (stage 3). It has no display, no Metal, no WindowServer on 780M.** The Metal bundle, Mesa RADV Darwin patches, TTL hook, xlat12 and DCN 4.1 display are RDNA4 / Navi 48 (gfx1201, RX 9070 XT) code inherited from Cobalt64; the 780M reuses the framework but the Apple path/Metal/display files are N48-specific
  (`mesa-patches/0001` "canned gfx1201 device"; `Info-rdna3.plist` contains ONLY the `NaviR3Bringup` personality matching `0x15bf1002`, with no IOFramebuffer/IOAccelerator personality).
- Evidence in repo: 137 files under `src/navi48-bringup/tests` (host tests, "planted break" mutation tests: `tools/conductor/plant.py`, `run_planted_breaks.py`, `run_psp_planted_breaks.py`; frozen golden headers), `src/navi48-bringup/src/rdna3/tests`. These are host-side logic tests, not hardware logs. Hardware evidence is only author prose (evidence properties like `N48R3EVID-*` exist in code, logs are not shipped).
- Safety design: power-up is gated by boot-arg `n48r3bringup=1`, `n48r3-depth` (T1..T15), `n48r3-auto` hard-disabled at compile time (`NaviR3Bringup.hpp`), whitelisted writes (`rdna3_writeguard.*`), kill/latch, teardown path. Operator-triggered through a user-client selector.

### C2. Bring-up order and what transfers to Navi 31 (gfx1100) and Raphael (gfx1036)
Order in code (`src/navi48-bringup/src/rdna3/rdna3_stages.cpp` header; substep sources under `src/navi48-bringup/src/amd/`):
- Stage 0: read-only survey (IP discovery over BAR5/SMN, GCVM/IH snapshot, layout plan, write-whitelist registration). Fail closed.
- Stages 1..5 in order **PSP -> SMU -> GFX -> SDMA -> MES**, then stage-3 substeps UMA (S6), GART (S7), GPUVM0 (S8), VMID8 (S9), IH v6, MES queue (S12), ABI, compute (S13).
  - PSP 13.0.4 (`psp_v13_0.cpp`): P3 SOS alive (C2PMSG_33/81) -> create ring -> stage TOC -> LOAD_TOC (read tmr_size) -> TMR placement in a 64 MiB slot -> SETUP_TMR -> 17x LOAD_IP_FW in ucode-id order -> AUTOLOAD_RLC right after the RLC_G piece. It does NOT load SOS itself: it requires SOS already alive (SBIOS did it).
  - SMU 13.0.4 (`smu_v13_0.cpp`): check MP1_FIRMWARE_FLAGS bit0 -> mailbox config -> msgs 0x3, 0x2, 0x16(1) -> effect verdict (not response code is the gate) -> feature-mask audit 0x12.
  - GFX 11.0.1 (`gfx_v11_0.cpp`): readiness only: IMU version/status, RLC autoload bootload-complete, CP_STAT==0; writes GRBM_CNTL read timeout and per-VMID SH_MEM config/bases.
  - SDMA 6.0.1 (`sdma_v6_0.cpp`), MES 11.0 (`mes_v11_0.cpp`): CP unhalt (MEC, ME with CE halt) -> start both MES pipes by program counter from header -> read pipe versions -> KIQ and SCH queues (direct HQD form "nullarc" style, doorbells 0x18/0x16) -> SET_HW_RESOURCES -> QUERY_SCHEDULER_STATUS -> ADD_QUEUE compute (ok) and GFX (attempted, never fatal).
  - GMC v11 (`gmc_v11_0.cpp`): UMA aperture, flat GART (512K x 8B), VMID0 four-level page tables and TLB invalidate, VMID8 per-VMID; verified through SDMA WRITE_LINEAR.
  - Compute (`compute_v11.cpp`): PM4 chain SET_UCONFIG_REG, WRITE_DATA, INDIRECT_BUFFER with RELEASE_MEM fence, polled; this is the "hello world" of a native submit.
- Firmware set for RDNA3 target (`BUILDING.md`): psp_13_0_4_toc/ta, gc_11_0_1_{imu,rlc,pfp,me,mec,mes_2,mes1}, sdma_6_0_1 from linux-firmware (not vendored).
- Sources named: ports of Linux amdgpu (MIT-licensed files cited per offset), `nullarc` (luuumi-dev) hardware measurements for 780M, `mac-amdgpu` (lemonade-sdk, MIT) for Navi 48.

Transfer assessment (inference from the code plus our knowledge of Linux amdgpu; verify per IP version on real hardware):
| Piece | Navi 31 (gfx1100, GC 11.0.0, discrete) | Raphael iGPU (gfx1036, GC 10.3.6, RDNA2) |
|---|---|---|
| Stage-0 survey / IP discovery pattern, write-whitelist, kill/latch, evidence discipline | Transfers fully (process, not register values) | Transfers (process) |
| PSP flow | Partially: discrete dGPU has PSP 13.0.0 and different firmware names/boot; here SOS is assumed alive, which also holds after VBIOS POST on a dGPU, but TOC/TMR/IP-fw list differs (needs its own firmware set) | Different: GC 10.3 / PSP 13.0.5-class; firmware list differs |
| SMU mailbox | Same mailbox mechanism family (SMU 13), different message set/versions (13.0.0/13.0.7); effect-verdict principle transfers | SMU 13.0.x variant for Raphael/Rembrandt-class; separate |
| GFX/RLC/IMU/MES | GC 11 programming and MES 11 queue protocol transfer closely (same major IP); register offsets/bases come from IP discovery, which the survey resolves at run time | GC 10.3: no MES in the same form (uses KIQ/HIQ path, gfx10 `CP`); this code does not cover it. Note Apple's AMDRadeonX6000 speaks gfx10.3 natively |
| GMC / GART / GPUVM | GMC v11 shapes transfer; Navi 31 has real VRAM (BAR0 aperture, rebar), not a UMA carveout: the UMA step (S6) does not apply | GC 10.3 GMC v10: different hub registers |
| SDMA 6.0.1 | SDMA 6.0 family; Navi 31 is 6.0.0: close | SDMA 5.2 |
| IH 6.0 | transfers | IH 5.x |
| DCN | DCN 3.1.4 headers for 780M (`src/dcn314`, read-only survey only, bases unmeasured, write gate deny-by-default); Navi 31 is DCN 3.2.x, so not reusable | Raphael is a different DCN 3.1.x; verify |
| xlat11 (gfx10.3 PM4 -> gfx11) | Relevant to Navi 31 because Apple's X6000 stack emits gfx10.3 dialect (63 seed registers, 31 identical, 12 field-repack, 11 absent, 7 legacy_vs; generated against Mesa 4519cc5 and Linux v7.2) | Not needed: Raphael is gfx10.3 = Apple's dialect; this is a key reason Raphael may be the easier Apple-native target |
Net: for Navi 31 the repo transfers as a worked sequence of *what has to happen and what verdicts to check* (and as 7.x Linux-version register provenance), not as register values; for Raphael it transfers as method only.

### C3. How Metal and display reach WindowServer (Navi 48 path, the part that exists)
- Hybrid. Display and desktop composition reuse Apple's own accelerator upper layer: Info.plist of `Navi48Bringup` matches against `com.apple.kext.AMDRadeonX6000` class `AMDRadeonX6000_AMDNavi21GraphicsAccelerator` and `AMDRadeonX6000HWServices` (`src/navi48-bringup/Info.plist` lines ~41-67), i.e. Apple's own IOAccelerator subclass (IOAcceleratorFamily2) is started on our hardware.
  Below it, a "TTL" boundary (the name used in the repo; its expansion is not stated): hook `Navi48Ttl`/`AppleTtlHook` swaps one slot in Apple's HWServices function table so `getTtl()` returns our object (README); `AppleHardwareHook.cpp` patches Apple's `Hardware` vtable (e.g. slot 93 VM manager accessor, GART flush calls that otherwise poll GFX10 registers and hang on gfx12); command streams come in gfx10.3 dialect and are translated per packet by `xlat11`/`xlat12`.
  This is Apple-native upper stack plus binary patching/vtable surgery of Apple's kext: a shim at the bottom, not at the top. It is runtime hook on Apple code, so it breaks per macOS build (BUILDING/README: "work around one specific macOS build").
- Framebuffer: `Navi48AccelPeer` claims `IOMatchCategory ATIFramebuffer` (which AMDRadeonX6000's `initLinkToPeer` prefers over `IOFramebuffer`) and answers `callPlatformFunction("SpecialAMDKey")`; a later display service `Navi48Framebuffer` (aux KC kext `tools/native/navi48accel`) matches `IOFramebuffer` category under a `Navi48DisplayNub`. Display engine is driven natively (DCN 4.1 / `src/dcn41`, DMUB). Stage 4 on 780M is not done.
- Metal: `tools/native/navi48metal/Navi48Device.m` is a Metal bundle (`NSPrincipalClass Navi48Device`, LSMinimumSystemVersion 26.6) subclassing Apple's exported `MTLIOAccelDevice` (declared without ivars, linked with -framework Metal; the author notes AppleParavirtGPUMetal does the same), implements Metal over **Vulkan (Mesa RADV Darwin port, `mesa-patches/0001..0009`) with AIR -> SPIR-V by an in-process `libn48xlate.dylib` derived from metal2vulkan**. The accelerator service is registered by a separate aux-KC kext `navi48accel` (`IOMatchCategory IOAccelerator`, personality carries `MetalPluginClassName`/`MetalPluginName`, depends on IOAcceleratorFamily2) whose provider is a software `Navi48MetalNub`
  published on demand by a user-client selector; that kext's rebuilds need user approval each time (per header comment). So Metal discovery is the Apple-normal mechanism (IOAccelerator service + MetalPluginName), but the driver behind it is Vulkan-on-RADV, i.e. a shim by our parity rule. App rendering goes through the `N48N` user client (the only door into the kernel), desktop composition through the Apple path. Two paths run side by side.
- None of C3's Metal/display exists for the 780M line yet (stage 4/5 planned).

### C4. Code quality and maturity
- Careful and defensive: fail-closed gates, write whitelists, planted-break mutation tests, evidence properties, golden headers, generated register tables with Linux provenance. But: one huge file (`AppleHardwareHook.cpp` has lines past 18,000), hundreds of numbered ad-hoc gfx_* guards, private notes ("notes 880", "an internal design note") that are not in the repo, stage docs removed, single commit, and only one RDNA4 test PC. High reverse-engineering content, low reproducibility.
- AI-written: very likely (no AGENTS.md, but "tech plan", "porting-charter PC-8", numbered milestones, Chinese-language markers `补遗`, `实施文档`, "planted breaks" and "conductor" tooling point to agent-driven workflow); undeclared.

### C5. Licence
- `repositories/780m-hackintosh/LICENSE` MIT (c) 2026 OscarrWu; `src/navi48-bringup/LICENSE` and `NOTICE` cover reuse of RDNA4FB (BSD-3, verbatim `ipdiscovery.*`) and mac-amdgpu (MIT); Linux amdgpu used as reference (GPL-2.0, "no GPL code copied" per NOTICE); `third-party/THIRD-PARTY-LICENSES.txt`; `third-party/metal2vulkan-n48/` LGPL-3.0-or-later (separate); Mesa patches MIT; AMD firmware not included (linux-firmware licence). No AI clause. Forked from Cobalt64 (licence not checked, not opened).
- Reuse for Ryzentosh-GPU: facts-only.

### C6. Hand-offs (780m-hackintosh)
- H12 (GPU phase "power-up / firmware", Navi 31): `repositories/780m-hackintosh/src/navi48-bringup/src/amd/psp_v13_0.cpp` @965d83f documents the order PSP LOAD_TOC -> TMR -> SETUP_TMR -> LOAD_IP_FW (17, ucode-id order) -> AUTOLOAD_RLC after RLC_G, with SOS-alive precondition; and `smu_v13_0.cpp`: effect-based verdict, not response code. Process/ordering facts only; register values must be re-derived for gc 11.0.0 from IP discovery.
- H13 (GPU phase "queues"): `repositories/780m-hackintosh/src/navi48-bringup/src/amd/mes_v11_0.cpp` documents the MES 11 bring-up (CP unhalt, pipe start by header PC, KIQ then SCH queues via direct HQD, SET_HW_RESOURCES, QUERY_SCHEDULER_STATUS) and `compute_v11.cpp` a minimal PM4 fence test. Mirrors GC 11 closely, so applies to Navi 31.
- H14 (license-auditor / RB-0004a): `repositories/780m-hackintosh/src/navi48-bringup/Info.plist` + `src/navi48-bringup/src/apple/AppleHardwareHook.hpp` @965d83f: documents the Apple-native personality path (AMDRadeonX6000_AMDNavi21GraphicsAccelerator, HWServices) and failure mode: Apple's GART flush polls GFX10 offsets and hangs silently on a different gfx level (a concrete risk for Navi 31 using Apple's X6000 upper layer; Navi 31 is gfx11). Flag: this approach is hook/patch based; Cobalt64's own provenance (does it descend from NootedRed/ChefKiss?) was NOT examined. Have a license-auditor check provenance of the TTL-hook idea before anyone mentions its design in a Ryzentosh doc. We did not read any ChefKiss code.
- H15 (display): `repositories/780m-hackintosh/src/navi48-bringup/src/apple/Navi48AccelPeer.hpp`: AMDRadeonX6000 discovers its framebuffer via the first client of the PCI nub with `IOMatchCategory = ATIFramebuffer` (fallback `IOFramebuffer`) and then `callPlatformFunction("SpecialAMDKey")` blocks forever if unanswered (VGA node busy). Fact for any Ryzentosh display service sitting under Apple's accelerator; also the 3 properties `IOAccelFindAccelerator` reads, stamped by a `kReqAccelStarted` handler.
- H16 (xlat): `repositories/780m-hackintosh/src/xlat11/xlat11_provenance.h` @965d83f: counts of gfx10.3 -> gfx11 register classes (63 seed registers: 31 identical, 2 moved, 12 field_repack, 11 absent, 7 legacy_vs) with Linux v7.2 base cross-check; and `xlat12_reused.h`: addresses gfx12 reuses for different registers (0x28b94/0x28b98), gfx12 has no CLEAR_STATE. If we reuse Apple's X6000 for Navi 31, a gfx10.3->gfx11 PM4/register translation layer is required below it (parity rule: this is the shim to avoid or minimise).
- H17 (Raphael): per C2, Raphael (gfx1036, GC 10.3.6) speaks Apple's gfx10.3 dialect natively, so no xlat layer would be needed, but this repo has no GC 10.3 bring-up code; it only informs method.
- H18: 780M's own Metal route (Vulkan/RADV shim) fails the parity rule; useful as a fallback/oracle only.

---------------------------------------------------------------------
## D. Cross-repo summary for RB-0004a/b
1. Minimum Apple-stack contract seen in a working third-party x86 macOS 26 GPU (reims, 26.4+): IOFramebuffer service + IOAccelerator service (Metal keys set before registration) + bundle in `/Library/GPUBundles` subclassing a private Metal base class + IOAccel surface client (0), display pipe client (4) and, if IOGPU-derived, device client (5); plus trust-gate handling. Software compositor needs only the framebuffer.
2. Two Apple Metal base classes appear in prior art: `IOGPUMetalDevice` (reims; IOGPU family) and `MTLIOAccelDevice` (780m/Cobalt64, AMD X6000, AppleParavirtGPUMetal). Decide which one matches a real X6000 bundle on 25G241 (our reverse-engineer agent should confirm from the installed system, not from these repos).
3. m2v is a Vulkan back end behind a Metal-shaped API; it sits behind either base class but is not itself a driver bundle and is a shim by parity rule.
4. 780m-hackintosh: bring-up facts for gfx11 are the only transferable part; its macOS integration is RDNA4-only, hook-based and not reproducible from the public repo.
5. Nothing here proves a bare-metal Navi 31 under macOS; no repo shows Navi 31 or Raphael at all.
