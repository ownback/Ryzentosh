# Prior-art survey #15: EFI / own-loader / macOS 27 / ARM track

Investigator: read-only pass over shallow clones in `repositories/`, 2026-12-07. Nothing was built or run.
"Claim" means the repo says it; "evidence" means a log, measurement, test or screenshot reference in the repo.
Licences were re-read from the LICENSE texts. No licence in this set has an AI clause.

## Headline findings

1. **Apple still ships an x86_64 kernel for macOS 27.** Three independent projects boot the *same file*:
   `System/Library/Kernels/kernel`, xnu-13432.41.4~25 RELEASE_X86_64 (27.2.1, 26B131), sha256 `3c931751...`.
   - anathema pins it: `repositories/anathema/crates/anathema-media/src/kdk/pin.rs` (`KERNEL_SHA256`, taken from the 26B131 KDK).
   - hao-patcher pins it: `repositories/hao-patcher/patches/darwin27-kernel/README.md` says the 27.x IPSWs "still ship" the Intel kernel but no x86_64 kexts.
   - liberator pins it: `repositories/liberator/kit/v3-kit.json` `patches_27_kernel_sha256`.

   "Apple-silicon only" therefore describes the kexts and userspace, not the kernel.
2. **The x86_64 userspace for 27 also exists, in part.** The Rosetta cryptex in the arm64 IPSW (`141-12278-173.dmg`, `Cryptex1,RosettaOS`) holds x86_64 dyld shared caches, for both DriverKit and the system (`repositories/liberator/docs/apple-binaries-census.md:16,134`; anathema README "The macOS 27 userspace"). About 600 programs are arm64-only. Each project fills that gap differently:
   - anathema: Tahoe stand-ins plus an AOT arm64e→x86_64 recompiler.
   - liberator: an exec-hook kext plus an arm64 interpreter (`source/interp`).
   - hao-patcher: hao-runtime, which embeds launch stubs and routes through the HaoExec kext.
3. **macOS 27's x86 kernel collection lacks the Intel platform layer.** liberator writes its own: "macOS 27 ships no Intel platform expert, ACPI driver, PCI host bridge or interrupt controller" (`repositories/liberator/realmac27/README.md`). Its kit adds its own ACPI platform (ACPICA-based), IOAPIC, RTC, EFI runtime, NVRAM, SMBIOS, CPU PM and Sandbox policy kexts (`kit/v3-kit.json` `kexts`). hao-patcher and anathema relink **Tahoe's** Intel kexts against the 27 kernel instead. 27's own `kmutil` refuses to build x86_64 collections ("unsupported arch: x86_64"), so both use Tahoe's kmutil or their own linker (hao `darwin27-kernel` r8; liberator realmac27 README).
4. **No project does anything smarter than AMD_Vanilla-style byte patches for AMD CPUs.** Nobody virtualises CPUID.
   - anathema patches at fixed VAs, spoofs Haswell and runs **one core** on a real Ryzen.
   - liberator carries 14 AMD_Vanilla entries forward to Darwin 27 and adds 2 of its own (16 total).
   - The only CPUID/sysreg trapping design in this set is Snapintosh's EL2 monitor, and that runs on ARM.
5. **Navi 31 on 27:** "macOS 27 for Intel has no graphics drivers of its own" (`repositories/liberator/docs/IGPU-GOLDEN-GATE.md:3`). The only Apple route is to carry Tahoe's drivers forward, and Tahoe has no Navi 31 driver. Community RDNA3 work is named but not cloned here (details in section 6).
6. **MT7922 on 27:** nobody has it working. liberator's claim that only the RTL8922AE works on 27 is explained in its code and docs (section 6).
7. **Snapintosh-adamikoo's "validated" claims are false by its own evidence.** In `evidence/linux-macos27-boot/logs/boot-validation-report.txt`, q1n1 was missing, the macOS assets were absent, and XNU and WindowServer are marked "BLOCKED / FAIL". Yet `docs/VALIDATION-REPORT.md` labels M3–M5 "Validated in Emulation".

---

## Track A: EFI / boot (ranked by value to Ryzentosh-EFI)

### A1. anathema: `anathema-xboot` (summythq, MIT, commit 6045985)

- **What works.**
  - Claim (README table, 2026-12-06): on QEMU/KVM with a Haswell CPU, the own loader boots the 27.3 kernel, then launchd, WindowServer, loginwindow, and a partial desktop with Dock, Finder and TextEdit (screenshot `.github/assets/desktop-27-3.png`). There is no menu bar.
  - On a real Ryzen 5 5500 (B550, 27.2): the kernel, the kext collection and most daemons come up. WindowServer fails with `posix_spawn` ENOENT, cause unconfirmed (`TODO.md`).
  - Evidence: the README screenshot and the long dated logs in `docs/notes-windowserver.md` and `docs/notes-qemu-devices.md`. There are no raw serial logs in the repo.
  - The repo arrived as one "Add files via upload" commit, so there is no history to audit. The 27.3 userspace and recompiler are on unpushed or unmerged branches (README, "This work lives on branches").
- **Approach** (`crates/anathema-xboot/src/main.rs` 848 lines, `patches.rs` 552, `boot_data.rs`, `dt.rs`, `macho.rs`, `acpi.rs`; summary in `ARCHITECTURE.md`):
  - **No Apple boot.efi and no OpenCore.** It loads `\anathema\xkernel` (the raw Mach-O kernel) and synthesises a minimal `MH_FILESET` boot-KC header (one `com.apple.kernel` entry, empty `__PRELINK_INFO`, plus `__LINKEDIT`) so the kernel takes its boot-KC code paths. Kexts come as a separate `xkc.bin` that `anathema-kc` links offline, a pure-Rust port of `tools/kcbuild.py` with byte parity checked by `tools/kc_parity.sh`. It links KDK Intel kexts (Tahoe 25G342 for platform drivers, 27 26B131 for corecrypto, Image4 and the rest) without kmutil.
  - **Device tree** (`dt.rs`, `main.rs` step 5):
    - `/chosen`: memory-map, random-seed.
    - `/efi/platform`: FSBFrequency, system-id.
    - `/options`: platform-uuid.
    - One `/efi/configuration-table/<GUID>` node per firmware table, so AppleACPIPlatform finds ACPI and SMBIOS.
  - **boot_args:** the UEFI GOP framebuffer, the memory map patched in after ExitBootServices, an identity map of the first 4 GB and its own GDT.
  - **EFI runtime is a stub** (`boot_data.rs::write_runtime_stub`): a valid header, but every service returns `EFI_NOT_FOUND`. There is no SetVirtualAddressMap. NVRAM is therefore fake, and the platform-UUID wait is patched out.
  - **Secure Boot / img4 / AMFI / trust cache:** none. AMFI is a function-pointer table that returns 0, `trust_cache_runtime_init` is skipped, the Sandbox is a stand-in MAC policy registered from a code cave (`tools/loadkexts.c`), and a kernel patch makes "every process look signed".
  - **Commpage:** the 27 x86_64 kernel has no code that creates or maps the commpage. anathema injects blobs (`tools/commpage_stub.c`, `commpage_enter.c`) and hooks `vm_map_exec`. hao-patcher found the same gap and solves it with an IntelCommpage kext (`patches/hao-opencore/README.md`).
  - **Early-VM repairs:** both anathema ("Early VM stub & PV repair") and hao-opencore ("early VM range initialization, ascending early kernel-map bounds") patch the same early-boot bugs in this kernel.
  - **AMD** (`patches.rs` `AMD_PATCHES`, `install_amd_cpuid_spoof`, review in `docs/notes/amd-patches-review-ee87577.md`): the same patch classes as AMD_Vanilla.
    - Removes the vendor check.
    - Cache-line fallback, because leaf 4 is missing on AMD.
    - Spoofs family 6 / model 0x3C / stepping 3 (Haswell).
    - Returns early from `xcpm_bootstrap` and the mitigation setup.
    - Disables PCIe 10-bit tags.
    - Writes the PAT default, which drops write-combining: every WC mapping becomes UC-, "that is what amd_vanilla does too".
    - Measures the TSC ratio against the firmware timer, because AMD has no `MSR_PLATFORM_INFO`.
    - Adds a generated CPU SSDT.
    - **Topology is pinned to 1 core / 1 thread** to avoid a divide-by-zero, so a real Ryzen runs on one core.
  - Every patch is `Patch{va, expect, replace, why}` with an expect-guard, but at **fixed VAs for one kernel build**. The review finds 1-byte guards (`0x55`) and no kernel-UUID gate.
- **Code quality.**
  - The README warns it is "fully vibe coded … every line was written by an AI (Claude Code)".
  - The loader is small and readable. Host tests: 15 in xboot, 25 in anathema-kc, 51 in media, 30 in xlat. CI is claimed in `TODO.md`.
  - The patch tables are build-specific magic numbers. The internal review (above) found a dead patch and an Intel #GP risk.
  - Mostly real code, not stubs, but the "security" stubs are total.
- **Licence:** MIT, so copyable with attribution. Provenance caveat: it is AI-written and reverse-engineered against Apple binaries. The repo holds no Apple bytes, but each patch encodes Apple kernel offsets.
- **Helps.**
  - **Ryzentosh-EFI**, study only: the boot_args, DT and fake-system-table construction, the MH_FILESET header trick, and the offline KC linker.
  - Parity cost: anathema skips Apple's `boot.efi` entirely. OpenCore → Apple boot.efi is *closer* to a real Mac than an own loader. Use it as a reference, not as a replacement.
  - **Ryzentosh-CPU:** one concrete item, the PAT write-combining loss (review §5). If our AMD_Vanilla set includes the `mtrr_update_action` PAT patch, every WC mapping (GOP framebuffer, future GPU BARs) is UC-. That matters for Ryzentosh-GPU performance and is worth an issue.

### A2. xnu-loader (PureDarwin / Vali0004, BSD-3-Clause, commit 8295cd8)

- **What works.** Claim: boots a self-built PureDarwin XNU (raw Mach-O or a `kc-tools` kernel collection) on x86-64 QEMU. There are no logs. The last commit disables ramdisk netboot as "unreliable on real hardware", so someone has tried real hardware.
- **Approach** (`src/main.c` 793, `boot.c` 1005, `devtree.c` 1412, `macho.c` 1019, `jump.S`; GNU-EFI, about 6.7k lines):
  - Builds `boot_args` and a full device tree.
  - Derives root UUIDs from HFS+ Finder info or ext4 (an MD5-based UUID scheme).
  - Estimates the TSC.
  - Handles KC fileset headers (`main.c:653-668`: KC rebase when `KC_hdrs_vaddr` is set).
  - **Real EFI runtime hand-off**: a relocated system and runtime table copy in a runtime page, CRC recomputed, runtime-page ranges recorded for SetVirtualAddressMap (`boot.c:313-407`). anathema stubs this out.
  - No AMD patches. It targets open-source XNU, not Apple's kernel.
- **Quality:** hand-written C. The README says "I made it to work, not to be clean." No tests. Small and auditable.
- **Licence:** BSD-3, copyable.
- **Helps:** Ryzentosh-EFI as a clean reference for EFI runtime-services hand-off and boot_args/DT layout on x86, if we ever need our own loader or a boot-report shim. It covers the gap anathema leaves.

### A3. DarwinBoot (UniXNU, BSD-2-Clause-Patent, commit 59fcf5d)

- arm64/arm64e `MH_EXECUTE` only. `MH_FILESET` is "still unsupported" (README).
- Highlights:
  - Memory-window hand-off with excluded DRAM ranges (`DarwinBootPkg/Driver/MemoryWindow.h`).
  - Trust-cache validation.
  - Python host tests for the window and parsers (`Test/`).
  - The excluded-range hand-off has "not run on hardware".
- **Helps:** only the future ARM track, and as an example of host-testing loader logic on synthetic memory maps (a pattern Ryzentosh-EFI tooling could copy). Copyable.

### A4. efi-emulation (PureDarwin / J. McAvin, MIT OR MPL-2.0, commit 6fd5656)

- Supplies EFI boot and runtime services on top of multiboot2 or the Linux/arm64/riscv boot protocols, so xnu-loader runs unchanged without firmware (`src/firmware.c` 1500 lines, `kernel/`).
- **Helps:** nothing directly. Our board has real UEFI. It is a curiosity for a "boot XNU from Limine/kexec" Linux-bridge experiment. Copyable.

### A5. liberator `loader/` (nullmoth, PolyForm-NC, study-only)

- An experimental Rust UEFI layer, QEMU only. `docs/HOW-IT-WORKS.md` §8 says it does not verify the APFS driver signature and needs Secure Boot off. Sticks still boot OpenCore.
- **Helps:** nothing. Study-only.

---

## Track B: macOS 27 on x86 (ranked)

### B1. liberator (nullmoth, PolyForm Noncommercial 1.0.0, ea74e99 "Beta 8": STUDY-ONLY)

- **What works.**
  - Claims (README, CHANGELOG):
    - macOS 27 on **one** Intel desktop with an RTX 50.
    - A real Mac Pro 6,1 on 27.2 (26B123) with FirePro D300 acceleration, Ethernet, USB, BT and audio (status table in `realmac27/README.md`).
    - "Other boards, AMD processors and laptops are untried."
  - Evidence: a community hardware matrix (`docs/hardware-works-matrix.md`, all macOS 15/26 rows with log-report IDs), 305 test files, and a QEMU-HVF proof for the stock-27 payload (`stock27/README.md` "Proof in the VM").
  - `docs/AMD-CPU-27-AUDIT.md`: "the hardware proof (a Ryzen PC reaching the desktop on 27) is still open".
- **Approach.**
  - **Boots through OpenCore** with Tahoe's boot.efi and kernel collections relinked on the user's machine from the 27.2 KDK. It does not use an own loader in production.
  - **x86_64 dyld caches** come from the Rosetta cryptex.
  - **arm64-only programs** go through `a2x_exec_hook.kext` and an interpreter (`source/interp`, about 40k lines of C; tables built by `source/translator/arm2x86.py`). `a2xbootarm=1` arms it before launchd.
  - **Platform kexts it writes itself**, because 27 has none for Intel (`kit/v3-kit.json` `kexts`, all `min_kernel 27.0.0`):
    - `A2XACPIPlatform` (ACPICA plus an XNU layer)
    - `NetArm2x86IOAPIC`, `AppleRTC`/NMXRTC
    - `efiruntime`, `efinvram`, `smbios`
    - `A2XCPUPM`
    - `NativeUSBHIDRoute`
  - Sandbox policy for 27 on Intel in `source/sandbox` ("macOS 27 ships none for Intel").
  - **AMD CPU on 27** (`docs/AMD-CPU-27-AUDIT.md`, `tools/build/kernel_patches_27.py`, `patches_27.json`, `tests/test_amd_darwin27_coverage.py`):
    - Every pinned AMD_Vanilla patch (a174cca8) stops at Darwin 25.99.99.
    - 14 still match on the 27 kernel and are carried forward. One of them is a fixed PENRYN entry: upstream has a trailing space in `_cpuid_set_info `, so OpenCore never found that symbol, on 26 either. Worth checking in our own config.
    - Two of liberator's own patches replace Visual's "non-monotonic time" patch, one each for `_thread_block_reason` and `_thread_dispatch`. The idea is credited to GoldenAlcatraz (`NOTICE.md`).
  - **Security:** SIP lowered and AMFI enforcement off on 27 (README "Known limits").
- **Quality.** Large and process-heavy: offline census docs, pinned hashes, tests. Much of it says "offline only / UNVERIFIED". It is explicitly partly agent-driven (`AGENTS.md` "Notes for AI assistants").
- **Licence:** PolyForm-NC, already study-only (`repositories/liberator/.RYZENTOSH-STUDY-ONLY`). Cite facts only.
- **Helps.**
  - **Ryzentosh-CPU:** the PENRYN trailing-space bug. Check our `config.plist` for `_cpuid_set_info ` with a trailing space; if present, that AMD_Vanilla entry is dead on 26 too.
  - The fact that two scheduler "non-monotonic time" checks are what AMD needs removed on 27.
  - For **Ryzentosh-GPU**, a list of community RDNA3 projects (section 6).

### B2. hao-patcher (lythka, MIT, commit eb2beab)

- **What works.**
  - Claim plus photos (`docs/images/desktop-intel.jpg`, `docs/gallery.md`): a full 27.2.1 desktop on a **2012 MacBookPro9,2** (Ivy Bridge, HD 4000) with accelerated Metal, Wi-Fi, BT, sleep/wake, USB3 and App Store.
  - Validation lines in each recipe README, e.g. `patches/darwin27-kernel/README.md` "Validation: Laptop 2026-11-19 … boots to the desktop".
  - "Other Intel Macs and PCs (hackintoshes): Untested."
- **Approach** (`docs/architecture.md`):
  - System and Data volumes from the 27 IPSW.
  - The IPSW's own x86_64 kernel (26A428 xnu-13432.1.9 or 26B131).
  - **Tahoe** installer and KDK Intel kexts, with boot and system KCs built by Tahoe's kmutil. On an Intel host, a thin kmutil loads Tahoe's `libKernelCollectionBuilder` (`src/kmutil_builder.py`).
  - OCLP legacy overlays, OpenCore 1.0.5.
  - hao-runtime (a separate repo, not cloned) for arm64-only binaries.
  - **Kernel repairs are bound per BootKC** by a binder that verifies UUIDs, segment hashes and Find patterns and refuses on mismatch (`patches/hao-opencore/README.md`, `src/kernel/kc-binder`). This is better than anathema's fixed VAs.
  - Metal on the HD 4000 needs AIR fixes, because 27's precompiled metallibs use newer forms than the legacy compiler accepts (`src/cache/metallib`). liberator hit the same problem with Tahoe's AMD compiler (`realmac27/README.md` `gpu/amdil_rtfix`).
  - No AMD CPU support.
- **Quality.** The most rigorous of the three: 61 recipes, each with a README, revisions and validation lines; 362 `test_*.py` files; reproducible, signed releases (`docs/reproduce.md`, `docs/verify.md`). AI involvement is not stated.
- **Licence:** MIT, copyable. Third-party pieces (LLVM, Apple dyld APSL, MacKernelSDK APSL, Swift) keep their own licences (`NOTICE.md`).
- **Helps:**
  - Ryzentosh-EFI: a KC-binder pattern that binds kernel patches to a specific collection by hash and refuses otherwise. That is the right shape for any boot-byte change gate.
  - A future macOS-27 investigation: the cleanest recipe, but Intel-only.

### B3. anathema (see A1 for the loader)

- The 27-specific contribution is the userspace assembly: the Rosetta-cryptex cache re-signed to 4 KiB pages, about 600 Tahoe stand-ins with weakened imports, and an AOT recompiler for Dock, Finder, SystemUIServer, WallpaperAgent and WindowManager. It is on unlanded branches and not reviewable here.
- WindowServer analysis in `docs/notes-windowserver.md`, update 22: on 27, `bluetoothd` blocks in `WiFiManagerClientCopyDevices` → `-[CWWiFiClient interfaces]` (a synchronous XPC that never returns when no Wi-Fi driver is present). The Language Chooser hangs on bluetoothd behind it. That is a concrete hazard for any 27 boot without a working Wi-Fi driver.
- Rank 3: the furthest from usable, and the only one that tried a Ryzen.

---

## Track C: ARM (ranked by value to Ryzentosh, including a hypothetical Ryzentosh-ARM)

### C1. Snapintosh (Snapintosh org, MIT with GPL-2.0 parts, commit 940eeb9)

- **What works.**
  - Claim plus measurements (`docs/STATUS.md`): stock macOS 27 (26A428, the J700/T8140 kernelcache, *unmodified*) on an ASUS Zenbook A16 (Snapdragon X2 Elite), 6 vCPUs, booted from internal NVMe.
  - The desktop is GPU-accelerated. A pixel probe over 14 scenes / 36 frames shows 0 mismatching tiles. 46–60 presents/s, Adreno up to 1185 MHz. 25–30 minute sessions without panic.
  - Wi-Fi works only through a host proxy. No audio, BT or sleep. Needs a Mac host over USB-C (q1n1) for every boot.
- **Approach** (`docs/ARCHITECTURE.md`):
  - An **EL2 monitor** emulates SPTM/TXM calls, checked against a QEMU SPTM oracle (`tools/qemu-sptm-oracle/`).
  - **16 KiB guest → 4 KiB shadow page tables**: X2 cores lack the 16K granule (`shadow/`).
  - Emulated **AIC** (IPIs, Apple timebase) with fast paths for timer ticks and IPIs; physical IRQs forwarded.
  - Emulated ANS2 NVMe, DART and SMMU mediation.
  - GPU: an `AdrenoX2` IOGPU kext plus `AdrenoDisplay` (IOMobileFramebuffer), the `AdrenoMetal.bundle` Metal plug-in, and **`air2ir3`**: Apple AIR → Mesa NIR → ir3. "There is no software, CPU or paravirtual rendering path."
- **Quality.** Serious: a strict `AGENTS.md` (agent-driven), host test tools, documented contracts. Hardware-specific to one laptop.
- **Licence:** MIT, but a kext built with `compat/adreno-ib-tables.h` (from Linux msm) is GPL-2.0 (`THIRD_PARTY_NOTICES.md`). The `air2ir3` compiler builds against Mesa (MIT) and LLVM. Copyable with care.
- **Helps.**
  - **Ryzentosh-GPU Metal frontend**: air2ir3 proves AIR→NIR is workable. For Navi 31 the analogous route is AIR → NIR → ACO/RADV backend, a compiler path instead of an API translation.
  - Future ARM: the reference design for "stock Apple kernel on non-Apple ARM". It needs an ARM CPU with EL2, so it does not transfer to a Ryzen.

### C2. anathema-xlat / anathema-rt (arm64 → x86-64 research track, MIT)

- **What works.**
  - Measured claims (README "Status of the arm64 research track"): the `vma2macosap` VirtualMac2,1 27.2 kernel (`RELEASE_ARM64_VMAPPLE`) boots under translation in a Linux harness, through IOKit, PCI, the AES accelerator, AMFI and sandbox. The restore ramdisk mounts as APFS root.
  - It then **fails to exec launchd (errno 8)** and panics. No user-mode arm64 has run. One CPU. "The harness takes minutes."
  - No GPU: the vmapple paravirtual GPU's host side is Apple's private ParavirtualizedGraphics framework.
  - The `anathema-boot` "Boot macOS" entry has run only under QEMU/OVMF.
- **Design.**
  - `anathema-xlat` (`decode.rs` 1022, `trans.rs` 1933, `trans/vec.rs`, `x86.rs`): integer, FP, much of NEON, atomics, crypto.
  - Fuzzed per instruction against `qemu-aarch64` (`rt-boot fbcheck`), plus `anathema-hwcheck`, which records random programs on a real M-series CPU and replays them.
  - Claimed speed: about 9.7 bytes of x86 per arm64 instruction, and 106–128 ns **translation** time per instruction ("our numbers on our machine").
  - "Exit" memory model: every guest load and store leaves translated code for a **software MMU** (16K granule walker, TLB). "simple and correct and also slow."
  - `anathema-rt` models GICv3, the generic timer with Apple-style FIQ delivery, PL011, ECAM PCIe with virtio-blk, and the Apple AES engine, plus a DT and boot_args builder.
  - The project itself has moved off this track: "the native Intel path above is what's moving fast."
- **Quality:** AI-written; good differential testing for the decoder; the runtime is far from performant.
- **Helps:** the only artefact in this set that runs Apple arm64 code on an x86 host. It is the realistic upper bound for a Ryzentosh-ARM route today (see the final section).

### C3. UniXNU (BSD-2-Clause-Patent, commit 0ae5817)

- **What works.**
  - A large community ecosystem: about 400 device pages under `docs/devices/`, mostly iPadOS 17 on Snapdragon phones and tablets.
  - Per-device evidence links, e.g. `docs/devices/alioth-yang232138.md` records a desktop with lock screen, touch and GPU, and links dated evidence files.
  - macOS on sheng (SM8550): launchd and recovery services, but "WindowServer repeatedly exits" (`docs/devices/sheng-macos.md`).
- **Approach.**
  - Android bootloader → BootShim → Mu-Silicium UEFI → `UniXNU.efi` (an OpenCore-like config, driver and kit loader) → DarwinBoot → XNU at EL1 (`docs/concepts/boot-chain.md`). **No hypervisor.**
  - The kernel is **built from Apple's open-source XNU**. The `macos-27.3-26C5035r` profile runs **xnu-12377.121.6 (Darwin 25)** patched with the Darwin 26 syscalls and the macOS target, and prelinks **Apple's kexts out of the Mac17,11 kernelcache** (`profiles/os/macos-27.3-26C5035r/profile.toml`). Comment there: "No Darwin 26 XNU source is published yet."
  - GPU: `Adreno740` kext plus **AdrenoMetal**, which publishes a device via `MTLAddDevice`, translates AIR through **metal2vulkan** (the UniXNU fork, Rust) → SPIR-V → **Turnip** (`docs/drivers/adreno-metal.md`).
- **Quality:** heavily agent-driven (the `UniXNU/LLM-Docs` tracker is mandatory for GPU PRs). Wide but uneven.
- **Licence:** BSD-2-Patent, copyable. metal2vulkan's own licence was not checked here: verify it before reuse.
- **Helps: Ryzentosh-GPU.** AdrenoMetal and metal2vulkan are a working Metal-frontend-over-Vulkan design, the same shape as a "Metal plug-in over RADV" for Navi 31. Its interface notes (MSAA policy, IOSurface YCbCr, heap aliasing, queue capacity) are a checklist of what a Metal frontend must implement. Contrast with C1's compiler-level route.

### C4. macOS-DroidVM (no licence: STUDY-ONLY, commit 524d27b)

- **What works.** Claims (`TODO.md`, in Chinese, dated 2026-10-28): a macOS 27.0.1 (26A434) arm64 guest under crosvm on **Gunyah** (Android phone hypervisor), on the self-built xnu-12377 kernel with UniXNU patches. Desktop, Dock, Finder and loginwindow. Heavy-scene drag at **about 115–118 updates/s** after many WindowServer/CoreAnimation tunings.
- **Approach.**
  - GPU: Metal → NativeMetal/metal2vulkan → Turnip (`tu_knl_darwin`) → guest kext → crosvm KGSL proxy.
  - A plan to move to **virtio-gpu native context (capset 6, drm2kgsl)** (`docs/k27-virtio-gpu-3d-plan.md`).
- **Licence:** none, so study-only, facts only.
- **Helps:**
  - The closest analogue to a "PC host + arm64 macOS guest + host GPU" design. The guest-Metal → host-Vulkan via virtio-gpu native context pattern is what a Ryzen host would need (host RADV on Navi 31).
  - Facts worth keeping for Ryzentosh-GPU:
    - SkyLight's `WS::Updater::UpdateDisplays` wakeup rule capped frames at about 100 until `nextWakeupTime` was answered differently.
    - 27's libmalloc needs zero-on-free for xzone.

### C5. SnapAdreno (MIT; built kext GPL-2.0 via the umbrella table, commit a2d43d0)

- The `AdrenoX2` IOGPU kext (submission, residency, recovery) and `AdrenoDisplay` (IOMobileFramebuffer, beam-synced present), about 10k lines in `src/`.
- Useful facts for **Ryzentosh-GPU** present pacing (README `ADRENO_PRESENT_EARLY_DONE`): WindowServer keeps at most two swaps outstanding and starts a frame when one completes, so completing at scanout-copy time instead of the next tick recovers a frame.
- Headers reconstructed from the KDK are "not distributed".
- Copyable source (MIT); watch the GPL-2.0 combined-binary rule.

### C6. DarwinBoot: see A3 (arm64 loader, BSD-2-Patent).

### C7. macOS-ForSheng (Jelly10086, GPL-3.0-or-later, commit ca57db7)

- macOS 26.5 (25F71) on sheng at EL1, self-built xnu-12377 arm64e (`docs/status.md`, Chinese).
- On hardware, a photo shows the Recovery Language window, but the language list is empty. No GPU acceleration. Development paused and resumed (device repartitioned 2026-10-30).
- **Licence:** GPL-3 means study-only for our clean-room kernel code. **Helps:** nothing.

### C8. Snapintosh-adamikoo (MIT fork, commit 656b183)

- Adds an X1 Elite profile, a "fast preload", and a QEMU-TCG/FEAT_NV2 harness. It is a Jules (Google agent) PR.
- **Its own evidence shows nothing booted** (`evidence/linux-macos27-boot/logs/boot-validation-report.txt`):
  - `BOOTLOADER … q1n1.efi payload missing`
  - `XNU_BOOTSTRAP … BLOCKED / FAIL`
  - `qemu-execution.log` is one line: a missing `vgabios-ramfb.bin`.
- `docs/VALIDATION-REPORT.md`'s "Certified Test Report" / "Validated in Emulation" claims are unsupported.
- **Helps:** nothing. A cautionary example for our own evidence rules.

---

## 6. MT7922 / MT7925 / Navi 31 on macOS 27

**Why liberator says only RTL8922AE Wi-Fi works on 27** (from `repositories/liberator/docs/wifi-bt-status-1202.md`, `docs/bar0-bridge-plan.md`, `kit/v3-kit.json`, `docs/oclp-pending-sources.md`):

- The Hackintosh Wi-Fi stack does not carry over to 27. `kit/v3-kit.json` `caps` limits these to `max_kernel 26.99.99`, so they are off on 27:
  - IO80211FamilyLegacy, IOSkywalkFamily (the OCLP downgrade)
  - AirportItlwm, AirportBrcmFixup
  - RTW89Bridge/Legacy/Wifi
- `IO80211FamilyLegacy` is absent from both 26.5.1 and 27.0 (`oclp-pending-sources.md:30-31`). The only Apple x86 Broadcom driver in 27.2 matches `pci14e4,4425` alone (`docs/REAL-MAC-WIFI-27.md`).
- Their 27 route is a **port of Linux rtw89 into a userspace daemon** (`rtw89d`) over a LinuxKPI-style compat layer, with a small `RTW89Bridge` kext.
  - The kext exposes BAR 2 and DMA buffers to the daemon through an IOUserClient (`bar0-bridge-plan.md` table: `IOPCIMatch` is the single id `0x892210ec`; `pci_iomap` refuses any `bar != 2`).
  - The rtw89-macos tree itself is not in this clone.
  - Measured on 27 per the CHANGELOG (Beta 6): 22–25 MB/s on 5 GHz, in the normal Wi-Fi menu.
- **MediaTek mt7921/mt7922/mt7925** on the same compat layer:
  - mt7921 compiles 31/31 and mt7925 32/32. The link census went to 0 missing of 417 after patch -8.
  - Still **blocked on BAR 0**: mt76 maps BAR 0 and the bridge maps only BAR 2. Patch -9 adds BAR 0 (ABI 3), but the MediaTek PCI ids stay commented out ("Adding match ids is the owner's call").
  - "No hardware ran anything. No row is 'works'."
  - Licence verdict there: mt76 is ISC-class; MediaTek firmware is redistributable but not inside GPL works.
- So the restriction comes from engineering status (only one ported driver plus the BAR plumbing), not from anything MediaTek-specific in macOS 27.
- **Relevance to us on 26.7.1:**
  - liberator lists `AirportMtkWlan` (MT7921/MT7922/RZ616, "native Wi-Fi menu on macOS 26", CHANGELOG 2.5.3).
  - It also builds `SimpleMtkWlan` (laobamac, **GPL-2.0**; `tools/build/build_mtkwlan.sh`, pinned commit `37ba676a…`). That build needs MacKernelSDK because Apple dropped `IONetworkController::outputStart` from public headers.
  - Both are GPL, so study-only for Ryzentosh-Wireless. Our `repositories/MtkWireless` is already marked study-only and is outside this track.
- **27 hazard:** with no Wi-Fi driver, `bluetoothd` can block forever in `CWWiFiClient interfaces` and stall setup UI (anathema `docs/notes-windowserver.md` update 22).

**Navi 31 on 27:**

- 27 x86 has no GPU drivers. liberator's "apple" path copies the machine's own Tahoe drivers forward, and Tahoe has no Navi 31 driver.
- Tahoe's AMD shader compiler rejects 27's newer AIR render-target forms and needed a hook (`realmac27/README.md` `gpu/amdil_rtfix`). Any Ryzentosh Metal frontend must version its AIR reader per OS.
- Community RDNA3 prior art, named in `repositories/liberator/docs/COMMUNITY-DRIVERS.md:45,47` (facts only; not cloned, licences per that doc):
  - **Helemen7/RedNavi** (BSD-3-Clause, "assistant-aided"): its own DCN 3.2 display kext, an accelerator and a Metal plug-in on RADV. Its Metal suite passes on an RX 7600 (Navi 33); also targets the RX 7800 XT (Navi 32). Navi 31 uses the same DCN 3.2 family, so this is the closest public prior art for Ryzentosh-GPU.
  - **OscarrWu/780m-hackintosh** (MIT): PSP/SMU/GMC power-up and RADV Darwin patches. The PSP/SMU/GMC bring-up order is relevant to Navi 31.
  - **Cobalt64** (RDNA4, kernel driver + RADV + Metal-on-Vulkan), from `repositories/anathema-ideas/npcplayz-14599/amd-gpu-support-rx-6700-7000-9000.md`.
- Recommend the Orchestrator queue RedNavi for licence and evidence review by the GPU track.

---

## Hand-off table

| # | Target repo / track | Source | What it does | Licence | Use |
|---|---|---|---|---|---|
| 1 | Ryzentosh-CPU (patch audit) | liberator @ ea74e99, `docs/AMD-CPU-27-AUDIT.md`, `tools/build/patches_27.json` | AMD_Vanilla PENRYN entry has a trailing space in `_cpuid_set_info `, so it never matches (on 26 too). Also: which AMD_Vanilla patches survive on 27, plus 2 replacement scheduler patches. | PolyForm-NC | study-only (facts): check our config.plist for the dead entry |
| 2 | Ryzentosh-CPU / Ryzentosh-GPU | anathema @ 6045985, `docs/notes/amd-patches-review-ee87577.md` §5 | AMD_Vanilla-style PAT patch turns all WC mappings into UC- (framebuffer, GPU BARs). | MIT | copyable notes; open an issue to measure and replace with a WC-preserving PAT value |
| 3 | Ryzentosh-EFI | hao-patcher @ eb2beab, `patches/hao-opencore/src/repair_binding.py`, `src/kernel/kc-binder` | Binds kernel patches to one exact BootKC by UUID, segment hashes and Find patterns; refuses otherwise. | MIT | copyable pattern for our boot-byte change gate |
| 4 | Ryzentosh-EFI | xnu-loader @ 8295cd8, `src/boot.c:313-407`, `src/devtree.c` | Real EFI runtime-services hand-off (relocated ST/RT copy, CRC, SVAM page ranges), boot_args and DT build for x86 XNU. | BSD-3 | copyable reference |
| 5 | Ryzentosh-EFI | anathema @ 6045985, `crates/anathema-xboot/src/{dt.rs,boot_data.rs,macho.rs}`, `crates/anathema-kc` | Apple DT serialiser, boot_args/fake system table, MH_FILESET header synthesis, kmutil-free KC linker. | MIT (AI-written) | copyable but study-first; parity says keep Apple boot.efi |
| 6 | Ryzentosh-GPU (Metal frontend) | Snapintosh @ 940eeb9, `gpu/air2ir3` (submodule air2ir3) | AIR → Mesa NIR → ir3 shader compiler; maps directly to AIR → NIR → ACO for Navi 31. | MIT (Mesa MIT, LLVM Apache) | copyable design; check the submodule licence on fetch |
| 7 | Ryzentosh-GPU (Metal frontend) | UniXNU @ 0ae5817, `drivers/AdrenoMetal`, `docs/drivers/adreno-metal.md`, `scripts/data/gpu-metal-vulkan-inputs.json` | Metal device via `MTLAddDevice`, AIR → metal2vulkan → SPIR-V → Turnip; interface checklist. | BSD-2-Patent (metal2vulkan: verify) | copyable design; alternative to #6 |
| 8 | Ryzentosh-GPU (display/present) | SnapAdreno @ a2d43d0, README `ADRENO_PRESENT_EARLY_DONE`, `src/AdrenoDisplay/frame_latch.cpp` | WindowServer's two-outstanding-swap behaviour; complete at scanout copy. | MIT (built kext GPL-2 via umbrella table) | copyable idea |
| 9 | Ryzentosh-GPU (perf) | macOS-DroidVM @ 524d27b, `TODO.md` (2026-10-28 hand-off) | SkyLight `UpdateDisplays` / `nextWakeupTime` frame cap; libmalloc zero-on-free / xzone facts. | none | study-only (facts) |
| 10 | Ryzentosh-GPU (RDNA3) | liberator @ ea74e99, `docs/COMMUNITY-DRIVERS.md:45,47` | Points to RedNavi (DCN 3.2 + RADV Metal, BSD-3) and 780m-hackintosh (MIT) | PolyForm-NC (the doc) | study-only; queue RedNavi for its own licence and evidence review |
| 11 | Ryzentosh-Wireless | liberator @ ea74e99, `docs/wifi-bt-status-1202.md`, `docs/bar0-bridge-plan.md` | Linux-driver-in-userspace-daemon + BAR/DMA bridge-kext architecture; mt7921/7925 link status; why RTL8922AE only. | PolyForm-NC | study-only (architecture facts) |
| 12 | future ARM | anathema @ 6045985, `crates/anathema-xlat`, `crates/anathema-rt`, `crates/anathema-hwcheck` | arm64 → x86-64 translator with qemu/M-series differential testing; vmapple machine model. | MIT | copyable; research only |
| 13 | future ARM | Snapintosh @ 940eeb9, `compat/`, `shadow/`, `docs/ARCHITECTURE.md` | SPTM/TXM call emulation, 16K→4K shadow tables, AIC/timebase model. | MIT (+GPL-2 table) | copyable design, but needs an ARM host |
| 14 | macOS-27 watch (parked) | hao-patcher @ eb2beab, `patches/darwin27-kernel/`, `docs/architecture.md` | Cleanest x86 27 recipe: IPSW x86_64 kernel + Tahoe kexts via Tahoe kmutil + runtime for arm64-only binaries. | MIT | reference if the owner un-parks 27 |

---

## What this means for a Ryzentosh-ARM route

Every ARM project here that reaches a desktop runs on an **ARM CPU**:
- Snapintosh: an EL2 monitor on a Snapdragon X2.
- DroidVM: Gunyah/crosvm on a phone.
- UniXNU/ForSheng: EL1 on Snapdragon.

Their device-tree, AIC, SPTM and GPU work does not transfer to a Ryzen, which has no arm64 execution. On x86 the only route is full-system translation, and the one attempt here (anathema-xlat/rt) stalls before the first user-mode instruction. That attempt:
- takes minutes to reach `exec launchd`;
- sends every guest memory access through a software MMU and handles the 16K→4K granule in software;
- runs one vCPU;
- has no GPU path, because Apple's paravirtual GPU host side is private.

A usable Ryzentosh-ARM would need three things, each a multi-year project: a Rosetta-class JIT with a hardware-assisted memory model, an SPTM/AIC/timebase machine model in the spirit of Snapintosh, and a guest Metal → host-Vulkan/RADV channel in the style of DroidVM's virtio-gpu native context. It would also sit further from the parity rule than anything we ship now.

Meanwhile three projects independently show that macOS 27 already has an **x86_64 kernel and x86_64 dyld caches**. "macOS 27 on x86" is therefore a missing-kexts and arm64-only-userspace problem, not an ISA problem. But each of those projects lowers SIP, stubs or disables AMFI, translates Apple binaries, and relinks Tahoe kexts, all of which are parity violations.

Recommendation: keep both owner ideas parked, keep Ryzentosh on 26.7.1, and mine these repos only for the hand-offs above. GPU-frontend design (#6, #7, #10) and the two CPU patch findings (#1, #2) are the most valuable.
