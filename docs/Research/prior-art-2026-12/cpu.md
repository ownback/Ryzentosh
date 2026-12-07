# #15 prior-art survey: CPU-HV and CPU-PM (Investigator report, 2026-12-07)

Scope: read-only source survey of 10 repos under `repositories/` (shallow clones; commits below). Compared against
RyzenHV `repositories/ryzen-hypervisor.framework` @99627c6 (v0.7.9) and the Ryzentosh-CPU docs
(`docs/LLMs/PHASE2-PLAN.md`, `docs/LLMs/re/A0-applehv-hvf-abi.md`, `docs/LLMs/FINDINGS.md` F-0002/F-0003).
GitHub metadata via read-only `gh api`. Nothing from ChefKissInc was opened (one ChefKissInc binary kext,
`SMCRadeonSensors.kext`, sits in `repositories/AMD-Ryzen-Hackintosh/EFI/OC/Kexts/`; it was not read).
Model: claude-opus-5-5 (Investigator).

## Headline: does this change CPU phase 2?

**Partly. The order stays (B first, A0 in parallel), but track A's base and scope change, and two B facts move.**

- **No backend uses Apple's native path without workarounds.** Every HVF-compatible SVM backend here (AMDVirt,
  amdhv, and RyzenHV they both derive from) registers through `hv_set_traps`/`hv_set_callbacks`, which is the Apple
  path. But all three also:
  - evict AppleHV at run time with `hv_release_traps`/`hv_release_callbacks`;
  - find `hv_support_available` by **decoding the machine code of `hv_get_support()`** and writing it.
  None of them suppresses AppleHV by IOMatchCategory. So ADR-0004's parity design is still needed, and none of them
  is "drop-in shippable".
- **amdhv (nofendian17, MIT, RyzenHV derivative) is a much better A1 base than RyzenHV 0.7.9.**
  - It implements all 14 Apple task traps and all 14 thread traps: addrspace, PIO notifiers, MSI, in-kernel
    APIC/IOAPIC/ATPIC (APIC opt-in).
  - It honours `run_until` deadlines, derives its VMX capability words from the controls it actually implements,
    enforces the hypervisor entitlement, and handles S3 with a live guest.
  - Its validation records (Zen 2, Ryzen 5 3600) show **Virtualization.framework guests (Docker Desktop, Kiri,
    colima) running on macOS 26.7.3**, including a live VZ guest across S3. That is the exact exit where RyzenHV
    fails on 26.7.1 (RyzenHV #14, SIGILL).
  - Recommendation: A1 should start from amdhv @627b9f1, not from RyzenHV.
- **VZ does not need A2.** amdhv's live trap log of a VZ VM (`docs/CAPABILITIES.md:40-60`) shows only
  `vcpu_create`, `run_until(FOREVER)`, `read_vmcs` and `vcpu_interrupt` after setup. VZ emulates its own APIC. That
  matches our own A0 Q7 (`hv_vm_create(0)`).
  - PHASE2-PLAN's line "A2: in-kernel APIC, addrspace ... for Virtualization.framework and UTM" is wrong for VZ.
  - VZ (exit items 4/5) belongs in A1. A2 serves QEMU/UTM with `HV_VM_ACCEL_APIC` and similar clients.
- **The VZ entitlement question (A0 open Q1) has strong indirect evidence.** AMDVirt and amdhv both refuse
  `hv_vm_create` without `com.apple.security.hypervisor` (or legacy `com.apple.vm.hypervisor`), and VZ guests still
  run on both. So VZ's XPC service passes AppleHV's check. Confirm with a full `codesign -d --entitlements`.
- **Zen 4 SMU mailbox (B / SMU single owner).** PHASE2-PLAN says the only public Zen 4 addresses are the Droga
  fork's unverified placeholders. That is out of date.
  - `ryzenstatus-utils` 3.42.0 maps family 19h model 61h (Raphael) to RSMU `{0x3B10524, 0x3B10A40, 0x3B10570}` and
    MP1 `{0x3B10530, 0x3B109C4, 0x3B1057C}`, sourced from ryzen_smu/ZenMaster.
  - Still unverified on Zen 4 (the author says the app "has not run on Zen 4 or Zen 5 yet"). Facts only (GPL
    sources). Confirm on the Linux bridge.
- **CC6 idle prior art exists (B1), but not the Apple way.** `ryzenstatus-utils` 3.42.0 registers `MachineIdle` and
  enters CC6 with an I/O read of `CStateAddr+1`. It reads `C001_0073` and never overwrites it.
  - The problems: CC6 is switched on from a user-space app; there is no `_CST`, no latency/deadline check and no
    ARAT check; it force-unregisters any existing `pmDispatch`; and it is untested on Zen 4.
  - Useful as a fact to check against bridge 0008's `_CST` ("is the CC6 port `CStateAddr+1`?"), not as code to take.
- **F-0003 correction (small):**
  - trulyspinach's start-up rendezvous sets HWCR **bit 30** (IRPerfEn), not bit 25. CPB (bit 25) is toggled only on
    a user-client request.
  - Its shipped idle method is the I/O C-state (`inw 0xF2` after relocating CStateAddr to 0xF0), chosen in the Xcode
    project. It is not `hlt`.

## Ranked lists

### CPU-HV (usefulness for Ryzentosh A0/A1/A2)
1. **amdhv** (nofendian17, MIT) @627b9f1: most complete trap set, tested on Tahoe 26.7.3, VZ working, host tests and
   ADRs. Same two workarounds as RyzenHV. **A1 base.**
2. **AMDVirt** (liamhnam, MIT) @84c6a49: RyzenHV with the shim and patcher removed, entitlement added, and lazy
   2 MiB guest pinning with a global limit. Lacks the APIC/space/PIO traps. Tested only on Zen 2 with macOS 15.1.
   **Study its lazy-pin NPT and race guards.**
3. **ryzen-hypervisor.framework** (RyzenHV, MIT) @99627c6: the ancestor of both. Fails VZ/UTM on 26.7.1 (#14, #15).
   Superseded as a base by amdhv.
4. **graft** (milouk, BSD-2 + NetBSD/DragonFly NVMM BSD) @15e1f2a: not Hypervisor.framework at all (its own
   `/dev/nvmm` and VMM). It uses only exported KPIs and builds its own NPT with pin-on-first-touch. **A clean-licence
   SVM engine and NPT reference** for A1, and evidence for the A0 Q5 design.
5. **AMD-Ryzen-Hackintosh** (milouk, MIT) @4d0033d: a Zen+ / Sequoia EFI. It says HVF apps do not work and points to
   graft. No HV content of its own.

### CPU-PM (usefulness for B1/B2/sensors/SMU)
1. **ryzenstatus-utils** (DrogaBox) @ba44362, kext source in `SMCAMDProcessor_Source/` (BSD-3 per its own LICENSE,
   inside a GPL-3.0 repo):
   - newest code: CC6 through `CStateAddr+1`, a clean CPPC MSR write routine, AM5 SMU mailbox and commands,
     per-CCD Zen 4 temperatures;
   - not run on Zen 4; policy lives in the app; it also ships a scheduler-hooking kext (AMDCCDScheduler, a
     workaround).
2. **SMCAMDProcessor-personal** (DrogaBox, BSD-3) @c214eed: older snapshot of the same line. Zen 4 is
   telemetry-only, EPP is a no-op, it overwrites `C001_0073`=0xF0, and its Zen 4 mailbox values are placeholders.
   Superseded by (1).
3. **SMCAMDProcessor** (trulyspinach, BSD-3) @029ef3a: the original `pmKextRegister` user. I/O C-state at 0xF2 after
   relocating CStateAddr, P0/P1 stepping inside `MachineIdle`, rewrites the PStateDef P1 MSR. Zen 1–3 era.
   Historical reference only.
4. **SMCProcessorAMD** (macos86/lorys89, BSD-3) @9852d55: VirtualSMC sensor plugin only (Tctl via SMN 0x59800,
   RAPL). Hard-gated to family 17h, so **no Zen 4**. Derived from trulyspinach without its notice.
5. **pstate-probe** (misaka5202, no licence, study-only) @25c0378: a user-space Swift probe of trulyspinach's
   governor through its IOUserClient. No B relevance beyond confirming the governor design.

---

## CPU-HV repos

### 1. amdhv (nofendian17/amdhv @627b9f1, v0.6.2, GitHub fork of OverlordDev/ryzen-hypervisor.framework)

**1. What works (claims vs evidence).**

Claims (`README.md`):
- Docker Desktop 4.100 (VZ), Kiri (VZ), colima (VZ), VirtualBox 7.2.22 (Windows 10 to the desktop), the Android
  emulator, and QEMU 11.1.3 `-accel hvf` (Windows to Setup; Linux with `tsc=reliable`).
- Host: Ryzen 5 3600 (Zen 2), macOS 15.8.3, re-validated on **macOS 26.7.3**.
- Parallels unsupported (it refuses AuthenticAMD before any `hv_*` call).

Evidence (`docs/COMPATIBILITY_CHECKLIST.md:51,370-394`). These are dated run records with kext UUIDs and counters,
written by the author. There are no raw logs in the repo.
- Tahoe 26.7.3 on 2026-11-28: `hvf-smoke` PASS, `hvf-probe --matrix` 79/79, `kern.hv_support=1`.
- A 32-minute VZ guest (6 vCPU / 4 GiB): 36M VM runs, 0 invalid exits.
- S3 cycles on 2026-12-06 with a live VZ guest surviving (`docs/SLEEP_S3.md`).
- Merged PRs #1–#18 carry per-PR verification notes.

Credibility: medium-high. Detailed and self-consistent, but from one host, one author, Zen 2 only. No Zen 4. The
build is 26.7.3, not our pinned 26.7.1. The README says the x86 Hypervisor.framework headers are unchanged since
15.4.

**2. Approach.**
- Native trap path:
  - `kext/Source/core/Frontend.cpp:1853-1862` registers 16-entry task/thread tables. Slots 14/15 are logging stubs;
    Apple has 14 entries.
  - Every Apple index 0–13 is real: task 2/3 spaces, 8/9 PIO notifiers, 10 `tIntCtl` (IOAPIC/ATPIC), 11 MSI; thread
    6 set_space, 13 APIC sub-ops; thread 8/9 are success no-ops.
- **Workarounds still present:**
  - (a) `registerTraps()` (`Frontend.cpp:1925-1960`) releases AppleHV's live traps and callbacks before
    registering. That is run-time eviction. `kext/Info.plist` uses its own IOMatchCategory `com_amdhv_AMDHV`, so it
    does not suppress AppleHV.
  - (b) `kern.hv_support`: `Frontend.cpp:2001-2108` decodes `hv_get_support()`'s `mov eax,[rip+disp]` and writes the
    int.
    - It cross-checks through `sysctlbyname` and `hv_get_support()` and rolls back on a mismatch, which is careful.
    - But it is still decoding kernel code, which F-0002 rules out.
  - (c) Boot-args are required: `start()` returns unless `amdhv_hv=1` (`Frontend.cpp:2136`), and SVM needs
    `amdhv_enable_svm=1` (README "Boot-args").
- Callbacks (`Frontend.cpp:1944-1952`):
  - dispatch, preempt, thread_destroy and volatile_state are no-ops. No VMCB/host state is saved on a context
    switch; the run loop does VMRUN inside the trap with preemption handling of its own.
  - suspend and resume feed the sleep policy; task_destroy frees the VM.
- Entitlement: `callerIsEntitled()` (`Frontend.cpp:411-422`) checks `com.apple.security.hypervisor` or
  `com.apple.vm.hypervisor` via `IOCurrentTaskHasEntitlement`, and `vm_create` returns HV_DENIED (`:427-430`).
  There is no SDK-version/sandbox branch, no `hv_disable` check and no mitigation/identity policy (AppleHV has all
  of these, A0 Q3).
- VMX on SVM:
  - The same VMCS-cache/slot ABI as RyzenHV (`memory/HvSlots.hpp`, 4 diff lines vs RyzenHV) with
    VMCS→VMCB translation (`vmcs/VmcsState.hpp`, `memory/VmxMap.hpp`).
  - The capability words are derived from the controls actually implemented (`vmcs/VmcsCaps.hpp`, PR #2), and
    unimplemented bits are refused on write.
  - Exit reason 52 is used for deadlines (`Frontend.cpp:1384-1386`).
  - 0xfae94008 is named `HV_FAULT` (`Frontend.cpp:119`). That answers A0 open Q4; verify it against the SDK's
    `hv_error.h`.
- NPT: hand-built 4 KiB-leaf NPT, with `hv_vm_map` wiring the backing on map (`core/VmShared.cpp:319-352`).
  - Per-VM caps: 256K backings, 75 % of `max_mem` mapped, a table-page cap (CHANGELOG 0.5.1).
  - Read-only file mappings fall back to read-only wiring. That is the fix for RyzenHV #14's first failure.
- TSC:
  - VMCB TSC offset; `vm_sync_tsc` uses a generation counter.
  - The commpage is a per-VM page with generation=1 and base=0 (`core/Frontend.cpp:340-344`). Unlike AppleHV's
    global page (A0 Q4), it has no suspend/resume clock adjustment.
  - The guest TSC is kept monotonic across sleep in the run loop.
- Multi-core and late CPUs:
  - `svm/SVM.cpp:317-332` probes with `mp_rendezvous_no_intrs`.
  - `rescan()` (`:689-730`) enables SVM on CPUs that came online later. It is called at `vm_create`
    (`Frontend.cpp:543`) and from the run loop (`core/VmRun.cpp:189-193`).
  - At most 64 host CPUs (README "Limits").
- Sleep/wake: SVM is disabled and re-enabled around S3. `hv_vcpu_run` waits out a suspend instead of failing
  (`policy/SleepPolicy.hpp`, CHANGELOG 0.6.0).
- VZ: works with only task 12/13 plus thread 1/7 after setup, with no in-kernel APIC (`docs/CAPABILITIES.md:40-60`).
- Differences from RyzenHV:
  - Native mode only: no shim, no `HvPatch.cpp`, no per-process special cases.
  - Adds all of A0's "RyzenHV lacks" list (spaces, PIO, MSI, APIC, deadline), real caps, the entitlement check,
    trap lifetime fixes (`VmTargetPolicy.hpp`) and S3 handling.

**3. Code quality.**
- Structure: grouped sources (core/svm/memory/vmcs/arch/policy/diag, ADR-001) and 23 host tests (ADR-002) with ASan
  and gcov.
- Process: CI release workflow, careful PR descriptions, an honest gap register in COMPATIBILITY_CHECKLIST.
- Problems:
  - `Frontend.cpp` is 2165 lines in one file.
  - It still carries RyzenHV-era global state (`gMode`, `gSupportPtr`).
  - The no-op dispatch/preempt callbacks are a design choice that differs from AppleHV.
  - The code-decoding sysctl write and the AppleHV eviction would fail an Apple review.
- Impression: well above hobby level; a credible starting point that needs the parity-rule changes from ADR-0004.

**4. Licence.** MIT, `LICENSE` names only "Copyright (c) 2026 Illia Haidai" (RyzenHV's author). The fork author added
no notice. The README says "Ported from RyzenHV (MIT), keep that copyright". **Copyable** with attribution after a
license-auditor pass. No AI clause.

**5. Helps.** Ryzentosh-CPU **A1/A2** (the backend core and the missing traps), and **A0** facts (the VZ trap set,
HV_FAULT, the entitlement evidence).

**6. Phase-2 impact.** Yes, for A: switch A1's base to amdhv, and pull VZ into A1's exit. It does not affect B's
order.

### 2. AMDVirt (liamhnam/AMDVirt @84c6a49, 0.1.0 unreleased, not a GitHub fork; 3 stars, no issues)

**1. What works.**
- Claims (`README.md`): Docker Desktop, Lima `vz`, UTM Apple Virtualization (Linux), UTM QEMU (Linux; Windows
  partly). "No boot-args, kern.hv_support on at every boot".
- Evidence: `docs/TESTING.md` is a results table on **one machine: Ryzen 7 4800HS (Zen 2), macOS 15.1**.
  - Known failures: Linux guest "TSC warped" (host TSCs drift between cores), and a guest that reboots can hang in
    its firmware.
  - "Other Ryzen generations, macOS 26: not tested", and sleep with a running VM not tested.
- No raw logs. No Tahoe evidence.

**2. Approach.**
- **Derived from RyzenHV, not clean-room.**
  - `LICENSE:3-4` names both Ho Hoang Nam and Illia Haidai, and the README credits OverlordDev for "the SVM core,
    VMX-on-SVM translation".
  - The file set mirrors RyzenHV's 1:1. After renaming rhv→amdvirt, `SvmRun.S` is identical, `SVM.cpp` differs by 2
    lines, `HvSlots.hpp` by 6, `VmxMap.hpp` by 8 and `Npt.hpp` by 19.
  - `docs/legacy/RYZENTOSH.md` still targets RyzenHV's Ryzen 7 5800H and `rhv_*` boot-args.
- Trap path: the same as RyzenHV.
  - `kext/Source/HvFrontend.cpp:58` has 16-entry tables.
  - `:1566-1571`: stubs at task 2/3/8/9/10/11 and thread 6/8/13. No spaces, PIO, MSI or in-kernel APIC; `run_until`
    ignores the deadline.
  - `:1594-1630` releases Apple's traps and callbacks, then registers. Callbacks are no-ops except task_destroy.
  - `kext/Info.plist` has its own IOMatchCategory, so it does not suppress AppleHV.
- Workarounds:
  - The `hv_get_support()` code decode plus the write (`HvFrontend.cpp:1664-1743`), **plus a polling thread_call
    that re-writes `kern.hv_support` every 5 s for 5 minutes** (`:1746-1785`).
    - Its stated reason, that AppleHV may store 0 at start, contradicts our A0 RE: AppleHV::start never writes it.
    - It is a polling workaround either way.
  - Defaults are on whenever SVM is active on every CPU (`:1952-1973`), so there are no boot-args. Apart from the
    eviction and the decode, that is closer to parity than amdhv.
- Entitlement: `HvFrontend.cpp:445-457` (`IOTaskHasEntitlement` with security.hypervisor or vm.hypervisor). The
  comment says "Every client seen so far has it (Virtualization.framework's VM service, QEMU, Docker's HyperKit,
  Parallels)".
- NPT: **lazy pinning** (`kext/Source/Vm.cpp:84-124, 600+`):
  - `hv_vm_map` records the range; the first nested page fault pins the 2 MiB chunk around the page.
  - A global pin limit (default half the RAM); clock eviction over the NPT accessed bits.
  - This is the best page-lifetime design in the set for A0 open Q5.
- TSC: guest TSC writes are trapped into an offset, and `set_tsc_relative` / `write_msr(TSC)` are honoured
  (CHANGELOG). The commpage is a per-VM page with generation=1 (`HvFrontend.cpp:375-384`).
- Late CPUs: `AMDVirt.cpp:188` notes "on some systems (macOS 26) only one [CPU] is online" at start; `svm::rescan()`
  is called from the user client and at VM creation (`AMDVirtUserClient.cpp:314,347`). That is a useful Tahoe hint
  for A1 SVM enabling.
- Sleep: `AMDVirt.cpp` `sleepWakeHandler` disables and enables SVM. VMs across sleep are untested.
- Shim and app patching are gone (CHANGELOG 0.1.0). `docs/ARCHITECTURE.md` still describes the old shim design.

**3. Code quality.**
- 8 host tests (npt, vmcs_state, vmx_map, msr_map, fpu, regions, vmcb layout) and a race test
  (`tools/hvf-race-test`).
- Trap guards hold the VM during a trap (CHANGELOG).
- Single-file frontend (1990 lines), heavy debug machinery (flight recorder, stage bisect boot-args).
- Impression: a pragmatic clean-up fork, a bit behind amdhv.

**4. Licence.** MIT (two copyright holders). **Copyable** after a license-auditor pass. No AI clause.

**5. Helps.** **A1:** the lazy-pin NPT plus the global pin limit (`Vm.cpp`), the race guards and the late-CPU rescan.
**A0:** the entitlement evidence.

**6. Phase-2 impact.** No change to the order. Its lazy-pin design is an input to ADR-0004 (NPT page lifetime).

### 3. ryzen-hypervisor.framework (RyzenHV, OverlordDev @99627c6, known)

Covered by F-0002 and A0 §"RyzenHV vs AppleHV". New from `gh api`:
- Issue #14 (Apple's "Running GUI Linux" VZ sample, 5900X, 26.7.1):
  - 0.7.8 failed with "cannot pin the buffer: 0x2" on the read-only firmware map at 0xfff00000.
  - 0.7.9 maps it read-only, but VZ then dies with **SIGILL** (comment by the reporter, 2026-11).
- 18 forks. Only nofendian17/amdhv has diverged substantially. The others are byte-level forks pushed in
  Oct–Dec 2026 and were not inspected further.

Phase-2 impact: superseded by amdhv as the A1 base. The reasons in F-0002 for not taking its workarounds still
apply to both derivatives.

### 4. graft (milouk/graft @15e1f2a, 2026-10-13)

**1. What works.**
- Claims (`README.md`): Docker-style containers (containerd/docker/podman flavors) in a Linux VM on macOS on AMD,
  through its own VMM `graft-run` and QEMU's `nvmm` accelerator.
- Evidence:
  - Test machinery: `test/baremetal` (the engine under an emulated AMD-V), `test/mutation`, `test/image`,
    `vmm/test.sh` for an AMD Mac.
  - `tools/build-qemu.sh:15-17` says QEMU 7.2 "has booted Linux under this driver on macOS 10.15".
  - The sister repo `AMD-Ryzen-Hackintosh` (Zen+ 2700, Sequoia) uses it for Docker.
- No CPU or macOS test matrix, and no Tahoe evidence.

**2. Approach.**
- **Not Hypervisor.framework.** NVMM (NetBSD/DragonFly) runs as `NVMM.kext` with a `/dev/nvmm` cloning device and
  libnvmm. Hypervisor.framework clients (Docker Desktop, UTM-HVF, VZ) do not work on it, and none of them would.
- No trap-table registration, no `kern.hv_support`, no AppleHV interaction.
- Uses **only exported KPIs** (`darwin/nvmm_darwin.c:1-13`; `tools/check-kpi.sh` checks the import list against the
  xnu export lists; `darwin/Info.plist` libs are bsd/iokit/libkern/mach/unsupported, with no kpi.private).
- NPT: hand-built (`port/npt.c`), guest RAM = process memory pinned on first touch (`darwin/nvmm_darwin_mem.cpp`).
- Preemption is held off with per-CPU spin locks, because macOS does not export the preemption-disable primitive
  (`darwin/nvmm_darwin.c:152-198`).
- The vCPU loop is bounded and returns to userland on host interrupts. Sleep/wake is handled
  (`nvmm_darwin.c:438-450`).
- Needs SIP's kext-signing part off (unsigned kext), loaded at run time by `kmutil load`.

**3. Code quality.**
- The best test strategy in the set: a bare-metal emulator harness, mutation testing and a KPI check.
- Imported NVMM code is kept pristine under `upstream/` and diffable against `src/`.
- Small, readable glue (about 2.2k lines in darwin/ + port/).

**4. Licence.** BSD-2 for the port. The imported NVMM files (src/, lib/, upstream/) keep the NetBSD/DragonFly BSD
notices of Maxime Villard and the DragonFly Project (`LICENSE:1-14`). **Copyable** with notices. No AI clause.

**5. Helps.**
- **A1** design reference: an SVM engine with a clean-licence lineage (NVMM's `nvmm_x86_svm.c`, 3142 lines), NPT
  built from exported KPIs, the spin-lock preemption trick, and a bare-metal test harness for SVM code.
- Not a front end for HVF.

**6. Phase-2 impact.** None on the order. It is an alternative core if the RyzenHV lineage's provenance or quality
fails the license-auditor or reviewer.

### 5. AMD-Ryzen-Hackintosh (milouk @4d0033d)

**1.** A Zen+ Ryzen 7 2700 / MSI B450M / RX 460 EFI on Sequoia 15 with OpenCore 1.0.8 (`README.md`).
- "CPU power management and sensors" are claimed via trulyspinach AMDRyzenCPUPowerManagement 0.7.2 and
  SMCAMDProcessor 1.0.1. There is no measurement.
- It lists HVF apps as **not working** (README "What is not working") and runs Docker through graft.
- It needs `csr-active-config 03080000` (partial SIP) and AMFIPass for its Wi-Fi.

**2.** No HV code. PM is the off-the-shelf trulyspinach kext. **3.** Tidy tooling (`tools/verify-efi.sh`,
`install-efi.sh`). **4.** MIT (2020 Michael Loukeris). It contains third-party binaries (ChefKissInc
SMCRadeonSensors and others), which were not read. **5./6.** No Ryzentosh value beyond pointing at graft. No
phase-2 impact.

---

## CPU-PM repos

### 6. ryzenstatus-utils (DrogaBox @ba44362; kext source `SMCAMDProcessor_Source/`, kext 3.42.0)

**1. What works.**
- Claims (`SMCAMDProcessor_Source/README.md:17-49`): it "owns the idle loop on every family", CC6 deep idle, EPP
  via CPPC MSRs or ACPI CPPC, per-family SMU including "AM5" for 19h 61h, per-CCD temperatures and Super I/O fans.
- Evidence:
  - **`CHANGELOG.md:71`: "RyzenStatus has not run on Zen 4 or Zen 5 yet".** The reference hardware is a Ryzen 9
    5900XT (Zen 3) on macOS 26.7.3 (`CHANGELOG.md:518-540`).
  - PM-table decoding is validated against live 5900XT captures only (`CHANGELOG.md:2078`).
  - The README thanks community testers on Zen 4/5 (`README.md:105`), but no Zen 4 results are recorded.
  - No idle-power measurement for CC6 is recorded.

**2. Approach.**
- `pmKextRegister`: `AMDRyzenCPUPowerManagement/pmAMDRyzen.c:157-183`.
  - If a `pmDispatch` exists it is **force-unregistered** (`:177`), then the kext registers `MachineIdle` and
    `pmChooseCPU` only.
  - The dispatch is registered on every family unless `-amdnoidle` (`AMDRyzenCPUPowerManagement.cpp:606-608`).
    For Zen 4, `ZEN4_PROFILE` (`.hpp:728-732`) has supportsCPPC=1 and pmDispatchAllowed=0. That flag only gates
    legacy P-state control.
- Idle (`pmAMDRyzen.c:290-330`): `cli`; if a CC6 port is set, `inb(CStateAddr+1)` then `sti`; else `sti; hlt`.
  - The CC6 port is the firmware's CStateAddr read from MSR C001_0073, rejected if below 0x100, never written
    (`AMDRyzenCPUPowerManagement.cpp:743-756`). It is re-checked on resume (`:1283-1290`).
  - CC6 is switched on and off **from the app** through the user client (`setC6Idle`, `:3474-3480`). `amdcstate=1`
    forbids it (`:552-555`).
  - No `_CST`, no exit-latency vs `pmCPUGetDeadline` check, no ARAT check. P-state stepping inside `MachineIdle` runs
    only on Zen 1/2.
- CPPC/EPP (`AMDRyzenCPUPowerManagement.cpp:1430-1495`, `applyEPPMsr`):
  - A rendezvous sets CPPC_ENABLE (C001_02B1) bit 0, reads CAP1 (C001_02B0) for highest/lowest, and writes CPPC_REQ
    (C001_02B3) = max | min<<8 | desired 0 (autonomous) | EPP<<24, keeping bits 63:32.
  - An ACPI `_CPC` path exists for Zen 3 desktop. EPP policy ("Auto EPP") comes from the app.
- SMU (`:2131-2250`): per-family command sets, and the mailbox triples {msg, arg, rsp} "from ZenMaster mailbox.py
  and ryzen_smu smu.c" (`:2199-2207`).
  - Model 0x61 → `kSmuAM5` with RSMU `{0x3B10524, 0x3B10A40, 0x3B10570}` and MP1 `{0x3B10530, 0x3B109C4, 0x3B1057C}`
    (`:2238-2239`).
  - AM5 commands (`:2174-2182`): PPT 0x56, TDC 0x57, EDC 0x58, Tctl 0x59, PM table version/base/transfer
    0x05/0x04/0x03.
  - A thermal interlock refuses SMU writes when the CPU is hot.
- Sensors: Tctl SMN 0x59800, per-CCD SMN 0x59800+0x308+4·ccd on Zen 4 (k10temp facts), RAPL C001_0299/029A/029B.
  SVI3 voltages are not decoded on Zen 4.
- **AMDCCDScheduler.kext** (`SMCAMDProcessor_Source/AMDCCDScheduler/AMDCCDScheduler.cpp:1-30`): a Lilu hook of
  xnu's `choose_starting_pset`, byte-checked against 26.7.2/26.7.3 only.
  - It is a kernel function patch with no Apple counterpart, so the parity rule says no (F-0003 verdict).
  - Useful fact for B3: "xnu builds one processor set (pset) per last-level cache on x86, so a 2-CCD Ryzen has two
    psets", and new threads alternate psets via `task->pset_hint` (`AMDCCDScheduler.cpp:5-13`). The cross-CCD
    round trip on a 5900XT is about 155 ns vs about 65 ns (`CHANGELOG.md:522`). Our B3 (correct L3/CCD topology)
    should check how many psets XNU builds on the bench under AMD_Vanilla's cache patches.

**3. Code quality.**
- Large (3829 + 2609 lines in two files) but much hardened: integer-only idle path with an FPU checker
  (`Tools/check-kext-fpu.py`), privilege checks, bounds guards, a rendezvous lock.
- Still uses its own kernel symbol walker (`symresolver/kernel_resolver.c`) for `_pmDispatch`, `_pmUnRegister` and
  `_tscFreq`.
- Force-unregistering a foreign `pmDispatch` is the opposite of our "refuse if non-NULL" rule. The policy belongs to
  a user-space app, which the parity rule treats as a workaround.
- Impression: competent hobby driver, far from Apple-driver quality, untested on Zen 4.

**4. Licence.**
- Repo top level: GPL-3.0-or-later (`LICENSE`).
- `SMCAMDProcessor_Source/LICENSE`: BSD-3 (trulyspinach 2020 + Droga 2026).
- No AI clause in either.
- **Treat as study-only until the license-auditor confirms the subfolder's BSD-3 governs those files.** If it does,
  `applyEPPMsr` and the SMU tables are copyable with notices. The mailbox and command numbers are facts from GPL
  sources (ryzen_smu, ZenStates-Core); take them as facts only and confirm them against the PPR or the Linux bridge.

**5. Helps.** **B1** (fact to verify: is the CC6 I/O port CStateAddr+1, against `_CST` from bridge 0008). **B2**
(the CPPC_REQ field layout and enable sequence). **SMU single owner** (AM5 mailbox triples, command numbers).
**Sensors** (per-CCD Zen 4 temperature offset). **B3** (the pset-per-LLC fact).

**6. Phase-2 impact.** Small but real.
- Update PHASE2-PLAN's SMU bullet: the candidate Zen 4 addresses now come from ryzenstatus-utils, citing
  ryzen_smu; the Droga fork's placeholders are superseded. Add them to bridge 0008 for Linux confirmation.
- Add "CC6 port = CStateAddr+1?" to the `_CST` check.

### 7. SMCAMDProcessor-personal (DrogaBox @c214eed, "Tahoe Edition")

**1.**
- README claims Zen 1–5 on macOS 13–26 and "Hardware-Autonomous CPPC & EPP" (`README.md:6,50`).
- The code (consistent with F-0003):
  - The idle strategy defaults to `hlt` (`AMDRyzenCPUPowerManagement/pmAMDRyzen.c:24`).
  - On Zen 3+ it calls `pmKextRegister(NULL)` (`pmAMDRyzen.c:158-163`; the profile sets pmDispatchAllowed=false).
  - `applyEPPControl` is a no-op (`AMDRyzenCPUPowerManagement.cpp:1053-1057`).
  - `C001_0073` is set to 0xF0 on every core (`:233-239`).
  - The Zen 4 SMU mailbox is a "placeholder ... UNVERIFIED", with writes blocked (`:652-657`).
- `CHANGELOG.md:270`: "Build verified ... on macOS 26 Tahoe SDK". Compile only, no runtime evidence.

**2.** The same trulyspinach skeleton. Per-CCD Zen 4 temperatures via SMN 0x59800+0x308 (`:466-485, 1133-1154`).

**3.** `smuSendCmd` (`:1186-1232`) unlocks `smuCmdLock` before its timeout-reset path, and a `#pragma mark` sits
inside the function body. That is a sloppy lock scope.

**4.** BSD-3 (trulyspinach + Droga). Copyable, no AI clause, but **superseded by ryzenstatus-utils 3.42.0**.

**5./6.** Sensors only (per-CCD offset). No phase-2 impact beyond F-0003. Retire it from the plan's citation in
favour of (6).

### 8. SMCAMDProcessor (trulyspinach @029ef3a, last commit 2024-09)

**1.**
- Claims Ryzen PM and sensors. Supported families 17h and 19h (`AMDRyzenCPUPowerManagement.cpp:278`; temperature
  offset table for Zen 1/+ only, `:8-13`).
- No test evidence in the repo. Dortania calls it unstable (F-0003). It is used by `AMD-Ryzen-Hackintosh` on Zen+
  with Sequoia.

**2.**
- Symbol lookup: `_pmDispatch`, `_pmUnRegister`, `_tscFreq`, `_wrmsr_carefully`, ... via its own Mach-O walker
  (`AMDRyzenCPUPowerManagement.cpp:40-70`).
- `pmRyzen_init` **unregisters any existing `pmDispatch`** (`pmAMDRyzen.c:161`) and then calls `pmKextRegister`
  with `MachineIdle` and `pmChooseCPU` (`:162`). `exitIdle` is used only in the MWAIT build (`pmAMDRyzen.c:69-104`).
- **Shipped idle = `PMRYZEN_IDLE_IO_CSTATE`** (`SMCAMDProcessor.xcodeproj/project.pbxproj:828,876`): `sti; inw 0xF2;
  cli` (`pmAMDRyzen.c:289-295`), after a start-up rendezvous writes CStateAddr C001_0073 = 0xF0
  (`AMDRyzenCPUPowerManagement.cpp:127`). That moves the firmware's C-state I/O window onto legacy ports.
- **HWCR bit 30 (IRPerfEn) is set at start** (`:137-141`). CPB (HWCR bit 25) is toggled only by `setCPBState` from
  the user client (`:586-605`). This corrects F-0003's "writes HWCR bit 25".
- P-states:
  - `pmRyzen_init_PState` rewrites PStateDef P1's FID to 80 % of P0 (`pmAMDRyzen.c:108-115`).
  - `set_PState` writes PStateCtl from inside `MachineIdle` on load thresholds (`:331-345`; `PSTATE_LIMIT 1`, so
    only P0/P1).
  - A 50–1200 ms IOTimer samples APERF/MPERF/energy (`AMDRyzenCPUPowerManagement.cpp:116-203`).
- SMC keys (`SMCAMDProcessor/SMCAMDProcessor.cpp:17-53`): TCxE/TCxF/TCxJ/TCxP/TCxT/TCxp, PCPR, PSTR. No SMU, no
  CPPC.

**3.** `panic("...wtf?")` on an MSR read failure (`AMDRyzenCPUPowerManagement.cpp:138,591`), float math in kernel
paths, and racy globals. Below Apple quality.

**4.** BSD-3 (2020 trulyspinach). Copyable, no AI clause. Nothing worth copying.

**5./6.** Historical reference for the `pmKextRegister` mechanics only. No impact beyond the F-0003 correction
above.

### 9. SMCProcessorAMD (macos86 / lorys89 @9852d55)

**1.** A VirtualSMC sensor plugin (README: Catalina to Sonoma, "AMD CPU temperature"). **Family 17h only**:
`cpuSupportedByCurrentVersion = (cpuFamily == 0x17)` (`SMCProcessorAMD/SMCProcessorAMD.cpp:166`). No Zen 4, no
Tahoe claim, no evidence.

**2.**
- Tctl via SMN 0x59800 through the root-complex config index/data pair 0x60/0x64 (`SMCProcessorAMD.cpp:317-318`).
- RAPL MSRs (`SMCProcessorAMD.hpp:75-84`).
- Keys PCPR/PCPT/PCTR, TCxE/F/G/J/P/T/p, FCPE/FCxE (`SMCProcessorAMD.cpp:38-65`).
- No PM, no SMU mailbox.

**3.** Small (818 lines) and plain.

**4.** BSD-3, "Copyright (c) 2023, lorys89" (`LICENSE.txt`). The code is visibly derived from trulyspinach (the same
tctl offset table at `:8-13`) **without trulyspinach's notice**, a provenance gap. Study-only in practice; if
anything is taken, attribute trulyspinach too. No AI clause.

**5./6.** Nothing beyond what the v0.1 sensors already cover. No impact.

### 10. pstate-probe (misaka5202 @25c0378, created 2026-11-09, no licence)

**1.** A user-space Swift tool (`PStateProbe.swift`, 287 lines) that polls trulyspinach/htmambo's IOUserClient
selectors 0/1/4/9/11 to see whether the in-`MachineIdle` P-state governor moves. The README's sample output is
illustrative (3000/2200/1400 MHz), and no real run is recorded.

**2.** Facts (cited, not quoted):
- The governor sits in `pmRyzen_machine_idle()`, with a 150 ms window.
- Two silent kill switches exist: `pmRyzen_pstatelimit == 0`, and a missing `_tscFreq` (a guard added in htmambo's
  0.7.6).
- All selectors return through structureOutput.
- The README's thresholds (45 %/25 %) differ from trulyspinach's 0.38/0.12 (`pmAMDRyzen.h:31-32`), presumably
  htmambo's values.

**3.** Fine for a diagnostic.

**4.** **No licence: study-only** (`gh api` license=null). No AI clause, because there is no licence text.

**5./6.** None for Ryzentosh. We do no P-state stepping (F-0001).

---

## Hand-off table

| Ryzentosh target | Repo @ commit | Path | Implements | Licence | Status |
|---|---|---|---|---|---|
| CPU **A1** backend core (replace RyzenHV as the base) | nofendian17/amdhv @627b9f1 | `kext/Source/{svm,memory,vmcs,core}/` (VmRun.cpp, VmShared.cpp, Npt.hpp, VmcsState.hpp, VmcsCaps.hpp, VmxMap.hpp, HvSlots.hpp) | VMCS-on-VMCB, real cap words, NPT with per-VM caps, run loop with deadline, S3 suspend-wait, late-CPU `rescan()` | MIT (Illia Haidai) | copyable after license-auditor + PROVENANCE. Drop: `Frontend.cpp:1925-1960` eviction, `:2001-2108` code-decode sysctl write, boot-arg gating `:2136`. Add: callbacks as AppleHV (dispatch/preempt/thread_destroy), AppleHV's full client policy, the commpage clock |
| CPU **A1/A2** missing traps | nofendian17/amdhv @627b9f1 | `core/Frontend.cpp:1853-1862` + handlers; `arch/ApicState.hpp`, `ApicMmio.hpp`; `memory/SpacePool.hpp` | addrspace (T2/T3, th6), PIO notifiers (T8/T9), IOAPIC/ATPIC (T10), MSI (T11), vCPU APIC (th13) | MIT | copyable after audit. Reconcile with A0's exact op encodings (A0 Q1 tables) |
| CPU **A0** facts | amdhv @627b9f1 | `docs/CAPABILITIES.md:40-60`; `core/Frontend.cpp:119,411-430` | VZ trap set (T12, T13, th1, th7 after setup; no APIC); 0xfae94008 = HV_FAULT; entitlement evidence | MIT (docs) | facts. Verify HV_FAULT in the SDK `hv_error.h`; verify VZ entitlements with a full codesign dump |
| CPU **A1** NPT page lifetime (A0 Q5) | liamhnam/AMDVirt @84c6a49 | `kext/Source/Vm.cpp:84-124, 600+` | lazy 2 MiB pin on first NPF, global pin limit, clock eviction over NPT A-bits | MIT (Ho Hoang Nam, Illia Haidai) | copyable after audit (design input to ADR-0004) |
| CPU **A1** alternative SVM engine / test harness | milouk/graft @15e1f2a | `src/x86/nvmm_x86_svm.c`, `port/npt.c`, `darwin/nvmm_darwin.c:152-198`, `test/baremetal/` | NVMM SVM engine, exported-KPI-only NPT, spin-lock preemption-off, bare-metal emulated AMD-V tests | BSD-2 + NetBSD/DragonFly BSD | copyable with notices. Reference if RyzenHV-lineage provenance or quality fails review |
| CPU **B1** CC6 entry fact | DrogaBox/ryzenstatus-utils @ba44362 | `SMCAMDProcessor_Source/AMDRyzenCPUPowerManagement/pmAMDRyzen.c:290-310`; `AMDRyzenCPUPowerManagement.cpp:743-756,1283-1290` | CC6 by I/O read of CStateAddr(C001_0073)+1, base never rewritten, re-checked on resume | BSD-3 subfolder in a GPL-3 repo | **study-only** pending the licence check; use as a hypothesis to verify against `_CST` (bridge 0008) |
| CPU **B2** CPPC/EPP MSR write | ryzenstatus-utils @ba44362 | `AMDRyzenCPUPowerManagement.cpp:1430-1495` (`applyEPPMsr`) | CPPC_ENABLE bit0, CAP1 range, CPPC_REQ = max \| min<<8 \| desired 0 \| EPP<<24, keep 63:32 | BSD-3 subfolder (confirm) | copyable if the auditor confirms BSD-3, else facts only. Policy must come from IOPMrootDomain, not an app |
| CPU **SMU single owner** (Zen 4 mailbox) | ryzenstatus-utils @ba44362 | `AMDRyzenCPUPowerManagement.cpp:2174-2182, 2199-2207, 2238-2239` | AM5: RSMU {0x3B10524, 0x3B10A40, 0x3B10570}, MP1 {0x3B10530, 0x3B109C4, 0x3B1057C}; PPT/TDC/EDC/Tctl 0x56–0x59; PM table 0x05/0x04/0x03 | facts (upstream GPL ryzen_smu / ZenStates-Core) | facts only. Confirm on Linux (bridge) before use. Supersedes the Droga-fork placeholders cited in PHASE2-PLAN |
| CPU **sensors** (per-CCD temperatures, v0.1 Q2 deferral) | SMCAMDProcessor-personal @c214eed / ryzenstatus-utils @ba44362 | `AMDRyzenCPUPowerManagement.cpp:466-485,1133-1154` (personal) | Zen 4 CCD temperature at SMN 0x59800+0x308+4·ccd, valid bit 11, (v & 0x7FF)·0.125−49 | BSD-3 (facts from k10temp, GPL) | facts. Re-derive from the PPR/k10temp |
| CPU **B3** topology fact | ryzenstatus-utils @ba44362 | `SMCAMDProcessor_Source/AMDCCDScheduler/AMDCCDScheduler.cpp:1-30`; `CHANGELOG.md:518-540` | xnu x86 builds one pset per LLC; `task->pset_hint` alternates psets | BSD-3 subfolder | fact only. The kext itself (a scheduler hook) is a parity-rule **no** |
| F-0003 correction | trulyspinach/SMCAMDProcessor @029ef3a | `AMDRyzenCPUPowerManagement.cpp:127,137-141,586-605`; `project.pbxproj:828,876`; `pmAMDRyzen.c:161,289-295` | start-up sets HWCR bit 30 (IRPerfEn), not bit 25; shipped idle is I/O C-state 0xF2 after CStateAddr=0xF0; force-unregisters `pmDispatch` | BSD-3 | fact (update FINDINGS F-0003) |
| none | AMD-Ryzen-Hackintosh @4d0033d, SMCProcessorAMD @9852d55, pstate-probe @25c0378 | n/a | Zen+ EFI / 17h-only sensors / governor probe | MIT / BSD-3 (provenance gap) / none (study-only) | no hand-off |

Open checks this survey raises (none run here, read-only):
1. Full `codesign -d --entitlements -` of `com.apple.Virtualization.VirtualMachine.xpc` on 25G241, to confirm it
   carries `com.apple.security.hypervisor` (A0 Q1).
2. `HV_FAULT` = 0xfae94008 in the 26.x SDK `hv_error.h` (A0 Q4).
3. Bridge 0008: does `_CST`'s CC6 entry use SystemIO at CStateAddr+1? Do the AM5 SMU mailbox triples respond (Linux
   ryzen_smu, read-only)?
4. Bench (B3): how many psets/LLC groups XNU builds under the current AMD_Vanilla cache patch (`sysctl hw.cacheconfig`,
   `hw.perflevel*`).
