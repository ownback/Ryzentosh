# ADR-0004: Delivering the user-space GPU driver (AMFI policy)

Status: **accepted: option A** (owner, 2026-11-28). This **replaces** the bar accepted on 2026-11-27 ("stable builds keep AMFI fully intact"). Evidence: RB-0004a (Ryzentosh-GPU #6) and the B/C gate (Ryzentosh-GPU #13): Apple's AMD stack on 25G241 has no gfx11 path (B dead for the 7900 XTX), D is dead, and C (paravirt guest) costs more than a native driver and shows "Paravirtual device". Seeded by the Set-Up Agent Helper 2026-11-27; decided by the owner.

## Problem
On a real Mac, Metal reaches the GPU through Apple-signed user-space bundles. For AMD these are `AMDRadeonX6000MTLDriver.bundle` and the GL driver, plus `AMDRadeonX6000HWServices`. IOAccelerator's IORegistry properties name the bundles, and Metal.framework loads them into every Metal process, **WindowServer included**. Those processes are platform binaries with library validation, so a third-party bundle only loads if AMFI is weakened (`amfi=0x80`, AMFIPass). The research snapshot reports that weakening AMFI **breaks FairPlay DRM**, and the owner wants FairPlay. Apple ships no RDNA3 (gfx11) user-space driver, so Apple's own bundles can't drive a 7900 XTX as-is.

The live system today runs AMFIPass and VermilionTrust (see `.agents/state/efi-state.yaml`), which is the relaxed state this ADR exists to end.

## Options to evaluate
| | Path | AMFI intact? | Notes / unknowns |
|---|---|---|---|
| A | Third-party MTLDriver bundle + AMFI relaxation | no | Fastest to a working desktop, but breaks DRM and isn't Mac-like. Allowed **only in research/alpha candidates**, marked as such in the release manifest |
| B | Reuse Apple's AMD bundles, with the kernel side presenting a gfx10.3-compatible interface | yes | Apple's driver emits Navi 2x PM4 and gfx10.3 ISA. RDNA3 differs (gfx11 ISA, MES). Probably needs kernel-side shader translation, so feasibility is doubtful. RE: how deep the ASIC assumptions in the X6000 bundle go |
| C | Apple's ParavirtualizedGraphics guest stack (Apple-signed guest Metal plugin) with a kext that implements the paravirt device on top of RDNA3 | yes | RE: does the guest stack load on bare metal (VMM checks)? What is the wire protocol? Shader compilation would happen outside the kernel, so where does it run without becoming a background-script workaround? |
| D | Code signing route: Developer ID + entitlements for a bundle loaded by non-platform apps only, while WindowServer composites through another path | partly | RE: can WindowServer composite on a GPU whose Metal plugin it can't load? Probably not |
| E | DriverKit / dext | yes | Today there is no public GPU or IOAccelerator DriverKit family. Watch for one |

## Decision (proposed)
- **Released "stable" builds must keep AMFI fully intact.** That's the parity and DRM bar. *(Accepted by the owner, 2026-11-27.)*
- Development may use option A behind an explicit release stage (research/alpha), never in the USB known-good, and the boot reporter records the AMFI state on every boot.
- Research briefs: `docs/Research/briefs/RB-0004a` … `RB-0004d` (issues ownback/Ryzentosh-dGPU#1–4). Originally: (1) the loading chain from IOAccelerator properties to Metal.framework to the bundle, plus WindowServer's library-validation rules on 25G241; (2) the feasibility of option C (VMM checks, protocol); (3) whether option B can work at all (ASIC assumptions in the X6000 MTLDriver).
- Re-decide when (1) and (2) are answered. Record the outcome in `docs/Research/` and supersede this ADR.


## Decision (owner, 2026-11-28)
**Option A: our own Metal (and GL/Vulkan/VideoToolbox) user-space drivers, with AMFI relaxed as narrowly as possible.** The owner's words: "A fully functional RX 7900 XTX with AMFI OFF is preferable to a crippled GPU with AMFI ON, provided the security implications are understood and the rest of macOS works correctly. I'd still aim for targeted AMFI exceptions eventually, but I wouldn't let AMFI become the reason you abandon native Metal acceleration." Metal performance matters for Apple's pro apps (Logic Pro, Final Cut Pro).

Consequences:
- Stable releases may ship with AMFI relaxed. The relaxation must be **documented, targeted and honest**: the goal is library-validation exceptions only for our own signed bundles (a possible future component, e.g. Ryzentosh-AMFI, that replaces AMFIPass/VermilionTrust with a narrow, auditable exception). Global `amfi=0x80`-style relaxation is a fallback, never the goal.
- **FairPlay/DRM stays a goal** (owner): find out exactly which DRM paths the relaxation breaks (RB-0004d) and look for a middle ground. Never forge keys or attestation (ADR-0003).
- E4 changes from "retire AMFIPass" to "replace AMFIPass/VermilionTrust with our own targeted AMFI exception". Apple Secure Boot (E-SB) is re-evaluated against that.
- The iGPU option B research (RB-0004c for Raphael) continues for ADR-0005, but it is no longer the Metal plan of record.
