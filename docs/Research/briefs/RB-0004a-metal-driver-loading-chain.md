# RB-0004a: Metal driver loading chain and library validation on 25G241

ADR: [ADR-0004](../../../.agents/decisions/ADR-0004-user-space-driver-delivery.md), research item (1). Repo: Ryzentosh-dGPU. Thread profile: `dgpu-architecture` (models.yaml). Priority: **first**. Every later ADR-0004 decision rests on this one.

## Why
On a real Mac the GPU's user-space driver is Apple-signed and loads into every Metal client, WindowServer included. Ryzentosh has to ship a user-space driver for RDNA3 that Apple never wrote. Before choosing a delivery path (ADR-0004 options A–E) we need the facts of the loading chain on **this exact build (25G241)**: which code decides what bundle loads, from where, into which processes, and which signature checks gate each step. Today's live system only works because AMFI is relaxed (AMFIPass + VermilionTrust), which is the state ADR-0004 exists to end.

## What we believe today (verify every line; none of it is established for 25G241)
- Metal.framework enumerates GPUs by matching IOAccelerator (and possibly IOGPU) services in the IORegistry and reads the bundle name from a service property (believed: `MetalPluginName`, `MetalPluginClassName`, plus GL/CL/statistics bundle keys such as `IOGLBundleName`, `MetalStatisticsName`).
- The bundle is loaded from `/System/Library/Extensions/<name>.bundle`. Unknown: whether any other directory is ever searched.
- WindowServer and most Metal clients are platform binaries with library validation, so AMFI only lets them map Apple-signed (platform) code.
- nullarc documents that `amfi=0x80` was needed to load its plugin into WindowServer and that it broke FairPlay (claim, not verified here; RB-0004d measures it).

## Questions
1. **Discovery.** On 25G241, which functions in Metal.framework (and MTLCompilerService, CoreAnimation/QuartzCore, SkyLight, CoreImage, OpenCL, OpenGL) turn an IORegistry service into a loaded bundle? Exact property keys, matching classes (IOAccelerator, IOGPU, others), search paths, the principal-class contract, and the fallback when the key is missing or the bundle fails to load.
2. **Signature gates.** For each loading step: which check applies (dyld library validation, AMFI `cs_require_lv`, platform-binary/Apple-anchor requirement, trust cache, SSV seal, sandbox file-read rules, TCC)? Which entitlements on the *host* process relax which check (`com.apple.security.cs.disable-library-validation`, `com.apple.private.*`), and which hosts carry them?
3. **Process inventory.** Every process on a freshly booted 25G241 desktop that maps the Metal driver bundle today (use the live Vermilion stack as the probe: `vmmap`/`lsof`/`footprint` facts only). For each: path, platform binary yes/no, hardened runtime, library validation, sandbox profile, entitlements relevant to LV. Include WindowServer, the poster extensions (DynamicBackgroundPosterExtension, MercuryPosterExtension), MTLCompilerService, VTDecoderXPCService, WebKit GPU process, and a Developer ID app.
4. **Out-of-process seams.** Are there Apple-designed seams where driver work happens in a separate process or in the kernel instead of inside the client (shader compilation in MTLCompilerService, an IOGPU user client with a generic Apple-signed front end, XPC services)? For each: who loads what, and could a third-party binary sit behind it without relaxing AMFI on the client.
5. **What AMFIPass and VermilionTrust change.** Describe at the level of behaviour (which check is bypassed, for which processes), from public docs, OpenCore/Lilu-level facts and observation. Vermilion is study-only: read for facts, copy nothing.
6. **No-Metal behaviour.** What does 25G241 do when no IOAccelerator/IOGPU service offers a loadable Metal bundle (framebuffer only)? Does WindowServer come up with software compositing, which apps fail, and how do the poster extensions behave? This decides whether a display-only M1 build is bootable at all.
7. **Poster-extension crash.** From the crash reports already on disk (`~/Library/Logs/DiagnosticReports`, sanitize before quoting), which call path into the Metal driver crashes? Record it as the first dGPU parity regression test.

## Method and sources
- Installed 25G241 binaries via REA (Metal, IOKit, QuartzCore, SkyLight, CoreImage, MTLCompilerService, WindowServer, dyld). Extract frameworks from the dyld shared cache first. The kernel side (AppleMobileFileIntegrity, IOAcceleratorFamily2, IOGPUFamily) needs the **KDK for 25G241**; until the owner has downloaded it, do the user-space half and mark the kernel half blocked.
- Live observation on the running system: `ioreg -l -w0`, `codesign -d --entitlements - --xml`, `log show --predicate 'subsystem == "com.apple.MobileFileIntegrity"' --last boot`, `vmmap`, `lsof`. Read-only. **No EFI, SIP, AMFI or boot-arg changes** in this brief: any experiment that needs a different boot config is written up as a request to the Orchestrator (one-shot boot after ADR-0006).
- Apple open source (dyld, xnu, Security) for the generic mechanisms. Public Apple docs and WWDC sessions.
- Study-only, facts only: Vermilion, nullarc, NullMoth. **Never** NootRX/NootedRed.

## Evidence format
`Ryzentosh-dGPU/docs/LLMs/re/RB-0004a-metal-loading-chain.md`: one section per question. Every claim cites `binary (UUID or sha256, build 25G241) + symbol/offset` or an observation command with sanitized output. Mark each claim **verified** or **inferred**. Diagrams welcome. No decompiled listings, only names, offsets and behaviour (licensing.md §7).

## Must not
Change the boot config, install anything into `/System` or `/Library/Extensions`, disable SIP further, write to an ESP, or commit Apple binaries or decompiled code. No identity data (serials, UUIDs of the Mac, MACs) in the output.

## Done when
All seven questions are answered or explicitly marked unanswerable with the reason, the reviewer (a different model, per models.yaml) has checked the citations, and the Lead has sent the Orchestrator a summary with a recommendation: which ADR-0004 options survive, and which experiments (with exact boot configs) would decide between them.
