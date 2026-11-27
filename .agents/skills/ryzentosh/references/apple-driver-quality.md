# What "indistinguishable from Apple's" means in code

This is a reference for implementers and reviewers. Apple's own drivers are the model. Where this sheet says **VERIFY**, confirm against the 25G241 binaries with the reverse-engineer agent (REA) or against the matching Kernel Debug Kit before relying on it. Record each confirmation in the project's `docs/LLMs/` with the binary, build and offset.

## 1. IOKit lifecycle

- Use matching, not hacks. Personalities in `Info.plist` (`IOPCIMatch`/`IOPCIPrimaryMatch` with the exact `1002:744C`-class IDs, `IOProbeScore`, `IOProviderClass`) decide who drives a device. Don't steal a device in `start()` from another driver, and don't rely on load order.
- Implement `probe → start → stop → free` symmetrically. Everything acquired in `start` is released in `stop`, in reverse order. A failing `start` cleans up and returns false without leaving half-registered services. `terminate`/`willTerminate`/`didTerminate` must handle surprise removal and driver unload without a panic.
- `registerService()` only after the object is fully usable. Publish properties (`setProperty`) that Apple's clients actually read; RE what WindowServer, `system_profiler` and IOAccelerator clients look for.
- Never block in `start` waiting for hardware with sleeps. Use `IOWorkLoop` + `IOTimerEventSource`/`IOInterruptEventSource` and complete asynchronously.

## 2. Concurrency

- One `IOWorkLoop` per hardware block, or a shared one with clear ownership. Protect state with `IOCommandGate::runAction` or locks (`IOLock`, `IORWLock`, `IOSimpleLock` only for interrupt-context data).
- **No busy-waits.** Register polls go through a bounded helper with a timeout and a logged failure, never `while (!(rd(reg) & bit));`. No `IOSleep`/`IODelay` as synchronization. Delays only where the hardware programming guide requires them, with a comment citing the source (amdgpu function or register spec).
- Interrupts: filter in primary context, handle on the work loop (`IOFilterInterruptEventSource`). MSI/MSI-X via `IOPCIDevice` interrupt index selection.

## 3. Memory and DMA

- `IOBufferMemoryDescriptor` / `IOMemoryDescriptor::prepare()`/`complete()` around DMA. `IODMACommand` for segment generation with the device's addressing limits. Respect the IOMMU (`IOMapper`). No physical addresses smuggled in from elsewhere.
- Map BARs with `IOPCIDevice::mapDeviceMemoryWithRegister` / `IODeviceMemory`. Use the correct cache mode (write-combined for VRAM apertures).
- Every allocation has an owner and a free path. Leaks across sleep/wake or GPU reset are bugs. Use `OSSharedPtr` / `OSPtr` (or careful retain/release); no raw `new` without ownership.
- User-client memory: validate every size, offset and handle from user space. Never trust a user pointer. `IOUserClient::externalMethod` with a dispatch table and checked scalar/struct sizes.

## 4. Power management

- `PMinit()`, `joinPMtree()`, `registerPowerDriver()` with a real `IOPMPowerState` table (at least off/on; GPUs typically off/idle/on). `setPowerState()` returns `kIOPMAckImplied` or `acknowledgeSetPowerState()` later, within the time it promises.
- System sleep: save state on the way down and restore it on the way up through the PM callbacks, **not** with a wake-time script. Display sleep and dark wake work like a Mac's.
- GPU idle power (clock gating, BACO/BOCO if appropriate, SMU-managed DPM) is driver policy, not a daemon.

## 5. Graphics families (VERIFY on 25G241)

- **Display:** `IOFramebuffer` subclass, or `IOMobileFramebuffer`-style if RE shows WindowServer on Tahoe x86 requires it. Responsibilities: `enableController`, `getDisplayModes`/`getInformationForDisplayMode`/`getTimingInfoForDisplayMode` built **from EDID/DisplayID at runtime** (never replayed captures), `setDisplayMode`, connection attributes (`kConnectionEnable`, `kConnectionCheckEnable`, `kConnectionFlags`, hot-plug via `kIOFBConnectInterruptType`), `getDDCBlock` for EDID, vblank interrupts, gamma/CLUT, cursor, HDR/EDR attributes, VRR (Adaptive-Sync min/max from EDID), DP/HDMI audio endpoints for AppleGFXHDA.
- **Acceleration:** Apple's x86 stack uses the `IOAccelerator`/`IOGraphicsAccelerator2` families with shared, device and command-queue user clients, surfaces and resources. Metal drivers are user-space bundles loaded by `MTLCreateSystemDefaultDevice`. The exact class names and the user-client selectors the bundles expect must be taken from RE of 25G241.
- **How Apple's AMD stack is laid out** (the reference architecture, from Navi 2x Macs; VERIFY names on 25G241): `AMDSupport.kext` (shared support), `AMDRadeonX6000Framebuffer.kext` (display/DAL), `AMDRadeonX6000.kext` (accelerator), `AMDRadeonX6000HWServices.kext` (firmware, power, hardware services), plus user space `AMDMTLBronzeDriver.bundle` (Metal), `AMDRadeonX6000GLDriver.bundle` (OpenGL), `AMDRadeonVADriver2.bundle` (VideoToolbox), `AMDShared.bundle`. Ryzentosh-GPU ships one kext (RyzentoshGPU.kext, for the dGPU and the iGPU) but should mirror this **separation of responsibilities** inside it as separate components (framebuffer / HW services / accelerator) plus separate user-space drivers, with its own code, not copy it.

## 6. Networking and other families

- Wi-Fi: `IO80211Family` + Skywalk (`IOSkywalkFamily`) on Tahoe. The interface must show in the Wi-Fi menu, System Settings and `airportd`/`wifid` like an AirPort card. AWDL is a separate `awdl0`-class interface (RE `IO80211P2PPeerManager`).
- Bluetooth: the USB transport must look like an Apple-supported controller to `bluetoothd`/BlueTool. Firmware upload happens in the driver, not in a script.
- Audio: Core Audio drivers via `AudioDriverKit` or kernel `IOAudioFamily` legacy only if required. AppleHDA was removed in Tahoe, so check how real Tahoe Macs route audio before deciding.

## 7. DriverKit vs kext

Prefer **DriverKit (dext)** where Apple does it that way on Tahoe and the family exists in DriverKit (USB, HID, serial, networking via NetworkingDriverKit, audio via AudioDriverKit, PCI via PCIDriverKit). Kernel extensions are justified for families with no DriverKit equivalent (IOFramebuffer/IOAccelerator, IO80211 on x86, hypervisor). Write the reason in an ADR. Note: dexts need entitlements that Apple grants. Document what is possible without them and do not fake them.

## 8. Signing, loading, delivery

- Boot-critical kexts are injected by OpenCore from `EFI/OC/Kexts`. Others go into the Auxiliary Kernel Collection (`kmutil`, user approval). Validate every kext with `kmutil` against the pinned KDK before it ships.
- Never require SSV breaks or root patching for shipped functionality. Loading a user-space Metal driver without relaxing AMFI is an open research item (ADR-0004), because AMFI relaxation breaks FairPlay DRM.

## 9. Logging and diagnostics

- `os_log` with subsystem `com.ryzentosh.<project>` and categories per component. Levels: `debug` for verbose, `info`, `default`, `error`, `fault`. No `IOLog` spam in shipping paths. No register dumps unless a debug flag is set.
- Errors return `IOReturn`/`kern_return_t` codes that mean something. Every failure path logs once, with context.
- Diagnostics are on demand (a `sysctl`/user-client query or an `ioreg` property), never periodic background polling.

## 10. Code style and robustness

- C++ in kexts uses Apple's IOKit subset (no exceptions, no RTTI, no STL). Clear ownership, `OSDynamicCast` for casts, `static_assert` on register-struct layouts.
- Register definitions come from MIT-licensed amdgpu headers (generated or imported with provenance), not magic numbers.
- `-Wall -Wextra -Werror`, clang static analyzer clean, and host-side unit tests for every pure-logic component (EDID parsing, mode validation, timing math, ring and fence math, firmware header parsing).
- A GPU hang is handled by a reset path (ring timeout → engine reset → full adapter reset → re-init → client notification), not by a kernel panic.
