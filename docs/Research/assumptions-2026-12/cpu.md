# #17 assumption audit: CPU track (Ryzentosh-CPU phase 2)

Worker notes, 2026-12-07. Desk evidence only: no bench run, no ESP, no posting. Builds on #15
(`origin/research/15-prior-art-survey:docs/Research/prior-art-2026-12/cpu.md`) and does not repeat it.
Model: claude-opus-5-5 (Worker).

Pinned sources used below:
- Linux `torvalds/linux@13781efe819f` (master, 2026-12-07), shortened `linux@13781ef`.
- xnu `apple-oss-distributions/xnu@xnu-12377.121.6` (newest tag, commit `ac9718fb1af6`), shortened `xnu-12377.121.6`.
- QEMU `qemu/qemu@1774f2209b91` (master). UTM `utmapp/UTM@3d4b8d8cb1ce` (main).
- coreboot `coreboot/coreboot` main (2026-12-07); illumos `illumos/illumos-gate` master (2026-12-07).
- ryzen_smu: GitLab `leogx9r/ryzen_smu@e61177d0` (2023-06-16) and GitHub `amkillam/ryzen_smu@d2983668` (2026-08-15).
- ZenStates-Core `irusanov/ZenStates-Core@7c244b98`; RyzenAdj `FlyGoat/RyzenAdj@44438e1b`; Lilu `acidanthera/Lilu@0249c3a` (existing clone `repositories/Lilu`).
- AMD APM vol. 2 (24593) **rev 3.38, Nov 2021** (mirror, see Blocked sources; amd.com refused the download).
- **This board's own ACPI tables, BIOS 4005**: the dump kept in the control plane's private area (DSDT sha256
  `04b1c5ed…`, FACP `e9fce2c7…`, the same hashes as Ryzentosh-ACPI `docs/LLMs/re/firmware-tables-bios4005.md`).
  Read in place, decoded with a throwaway Python AML scanner in the scratchpad (no iasl on the Dell). Findings only
  (names, ports, values); no table bytes are copied here (licensing rule 7).

## Flags for the CPU Lead (read first)

1. **The firmware `_CST` is not where ADR-0002 looks for it.** It sits in SSDT `AMD CPU` under
   `\_SB.PLTF.C000`…`C017` (the `ACPI0007` devices). The `PRxx` `Processor ()` objects that `AppleACPICPU` binds to
   come from our SSDT-CPUR and contain only `_STA`. ADR-0002 §5.2 calls `evaluateObject("_CST")` on the
   `AppleACPICPU` provider (`PRxx`), so it would find no `_CST`, fall back to HLT only, and register nothing.
   Fix: evaluate `\_SB.PLTF.Cxxx._CST`, matching `PRxx` ProcessorId to `Cxxx` `_UID` (PR01 has ProcessorId 2, so it
   maps to the device with `_UID` 2, not to C001). The alternative is `_CST` forwarders in SSDT-CPUR (ACPI Lead).
2. **The deep states are ports 0x414/0x415, not 0x814/0x815.** C1 is FFH MWAIT 0x0 (1 µs), C2 is SystemIO 0x414
   (18 µs), C3 is SystemIO 0x415 (350 µs), and it is the same on all 24 CPUs. `_CST` is a static `Name`, so it
   **cannot depend on `_OSC`/`_PDC`**: there is no `_OSC` or `_PDC` in that table. No `Notify (…, 0x81)` exists; the
   only processor Notify is 0x85 (CPPC highest-performance changed). That answers ADR-0002 O1 (contents and
   `_OSC` dependence) and O6 before the bench run.
3. **SSDT-CPUR's `PblkAddress 0x810`/6 comes from Dortania's B550/A520 template** and doesn't fit this board. Its
   P_LVL2 would be 0x814, which is not the C-state port. The FADT has no P_BLK (Ryzentosh-ACPI notes). For the ACPI
   Lead: use `PblkAddress 0`, `PblkLength 0`.
4. **The brief's SMU triple labels swap the response and argument registers.** Correct, from four independent code
   bases: RSMU msg 0x3B10524, **rsp 0x3B10570**, **args 0x3B10A40**; MP1 msg 0x3B10530, **rsp 0x3B1057C**,
   **args 0x3B109C4**. (DrogaBox stores the same values in {msg, arg, rsp} order.)
5. **C9 is refuted.** Zen 3/Zen 4 hardware does not enumerate VERW_CLEAR. Linux sets it itself when the microcode is
   at least **0x0A60120A** (19h/61h stepping 2). ADR-0004's VERW-before-VMRUN rule (§4, mitigation 0x01) must gate
   on the microcode revision, not on CPUID Fn8000_0021 EAX[5]. BIOS 4005 is AGESA 1.3.0.1d (2026-10-27), later
   than the ComboAM5PI 1.2.0.3 TSA fix.
6. **C5: the ~112 W ceiling is the X3D voltage cap, not TDC/EDC.** SkatterBencher's stock 7900X3D: Prime95 AVX-512
   105.8 W at 4275 MHz, non-AVX 115.1 W at 4578 MHz. PPT/TDC/EDC peaked at 115 W/96 A/98 A against limits of
   162 W/120 A/180 A. The limiter is the V-Cache CCD's ~1.0 V cap. Tom's Hardware's highest average was 114 W. So
   F-0004's macOS 102–112 W at ~4.8 GHz is the stock envelope; expect Linux 0008 Part B to match.
7. **C12/C13: neither QEMU master nor UTM needs the in-kernel APIC. QEMU doesn't read `kern.hv_support`, but
   UTM depends on it through VZ.** QEMU creates `HV_VM_DEFAULT` VMs, runs `hv_vcpu_run_until(HV_DEADLINE_FOREVER)`
   and emulates the APIC in user space.
   - UTM's `jb_has_hypervisor()` hard-codes true. However, its new-VM wizard enables "Virtualize" only if
     `VZVirtualMachine.isSupported` (UTM@3d4b8d8 `Platform/Shared/VMWizardStartView.swift:26-27`, message at line 92),
     and that reads `kern.hv_support` (CPU A0c Q1). So UTM needs the sysctl, even for QEMU VMs. RyzenHV#4 was this
     gate.
   - *Correction 2026-12-08, from the CPU Lead's Fable delta re-check; the first version said UTM hard-codes support.*
   - Together with #15's VZ finding, **A2 has no named client on current QEMU/UTM/VZ**; it matters only for
     VirtualBox NEM or other clients that ask for `HV_VM_ACCEL_APIC`. A2 is still owed for parity (a real Mac's
     AppleHV serves both features to any program).

## Verdict table

| ID | Assumption | Verdict | Conf. | Evidence | Action (Lead) |
|---|---|---|---|---|---|
| C1 | Raphael SMU mailboxes RSMU {0x3B10524, 0x3B10A40, 0x3B10570}, MP1 {0x3B10530, 0x3B109C4, 0x3B1057C}; IDs; SMN access; public doc | **Confirmed values, brief's labels wrong** (rsp/args swapped, flag 4). No public AMD doc of the mailbox found | high | [S] ryzen_smu smu.c:342-346, 444-448 (GitLab) and amkillam smu.c:410-415, 525-531; [S] ZenStates-Core Zen4Settings.cs:11-13, 57-59; [S] RyzenAdj nb_smu_ops.c:27-29 (model 97 = 0x61, cpuid.c:82-83); [S] ryzenstatus-utils .cpp:2203-2204 | CPU: use {msg, rsp, arg} as in §C1; confirm `smu_get_version` (msg 0x02) on Linux in 0008 |
| C2 | Deep C-states are `_CST` SystemIO; Linux shows C2 0x814, C3 0x815; CStateAddr 0x813; P_BLK 0x810 → 0x814/0x815 | **Partly: mechanism confirmed, port numbers refuted.** Firmware: C2 = 0x414, C3 = 0x415 (so CStateAddr is predicted to be 0x413). No `_OSC`/`_PDC` dependence | high | [D-fw] BIOS 4005 SSDT `AMD CPU` `_CST`/`_LPI`; [S] linux acpi_processor.c:954-957, processor_idle.c:239-240, 856-868; [S] coreboot cpu_power_state.c:135; [C] zenpower#18 (C2 0x814 on TRX40); Arch BBS 313189 (C2 0x414 on AM4) | CPU: ADR-0002 §5.2 path fix (flag 1), O1/O6 answered; ACPI: P_BLK fix (flag 3); 0008: still read C001_0073 to confirm 0x413 |
| C3 | MSR CPPC (8000_0008 EBX[27]), `_CPC` exists, CPPC_REQ max/min/des/epp, CAP1/ENABLE MSRs; BIOS default; X3D ranking | **Confirmed** (layout from both Linux and the firmware's own `_CPC`). BIOS menu default still open. X3D driver binds on this board and forces "frequency" (frequency CCD first) | high (layout), med (ranking) | [S] linux msr-index.h:780-801, cpufeatures.h:342-359, amd-pstate.c:2295-2330; [D-fw] `_CPC` rev 3; [S] x3d_vcache.c:26-28,126,157-161; ABI doc (6.13) | CPU (B2): `_CPC` has NominalFreq 4401, LowestFreq 545, AutonomousSelEnable 1; 0008 reads CPUID bit + prefcore ranking |
| C4 | HWCR bit 30 = IRPerfEn (not 25) | **Confirmed** (bit 25 = CPB disable) | high | [S] linux msr-index.h:908-918; cpufeatures.h:344 (IRPERF, 8000_0008 EBX[1]) | none |
| C5 | ~112 W stop is firmware TDC/EDC or X3D voltage cap; 140 W+ at stock? | **Partly: voltage cap confirmed, TDC/EDC refuted.** No source shows 140 W+ at stock | high | [C] SkatterBencher #58 (2023-03-24); [C] Tom's Hardware 7900X3D review p.2 (114 W max avg, snippet); stock limits 162 W / 120 A / 180 A / 89 °C | CPU: F-0004 note; 0008 Part B is a confirmation, not a search |
| C6 | "SVM Mode" disabled by default on ASUS AM5 (VM_CR.SVMDIS) | **Still open** (no B650E-I statement found; ASUS server FAQ says Enabled; manuals don't list defaults). APM: SVMDIS set means "change a platform firmware setting" | low | [D] APM 3.38 §15.4 p.485-486, §15.30.1; [D] servers.asus.com FAQ 1043992; [C] Red Hat KB 7031538 (CPUID still shows SVM when disabled) | 0008 Part A step 3 decides (VM_CR bit 4) |
| C7 | SVM cannot intercept RDRAND/RDSEED | **Confirmed** | high | [D] APM 3.38 Table B-1 (vectors 3/4/5: no RDRAND/RDSEED bit; no "RDRAND" anywhere in vol. 2); [S] linux svm.h:55-121 (newest word-5 bits: INVLPGB…BUSLOCK, IDLE_HLT), svm.c has no rdrand | CPU: O9 stands; VZ must mask by cap word (RE) |
| C8 | No TSC-deadline on Zen 4; SVM has no preemption timer | **Confirmed for Zen 4 and SVM.** Which AMD generation (if any) adds TSC-deadline: **still open** (APM 3.38 has no TSC-deadline mode at all) | high / low | [D] APM 3.38 §16.4, Fig. 16-7: LVT timer mode is 1 bit (one-shot/periodic), bits 31:18 MBZ; bench CPUID 1 ECX[24]=0 (ADR-0002 §3.6); [S] linux svm.c (no `set_hv_timer`) vs vmx/main.c:818-830 | CPU: run_until deadlines need emulation (amdhv does it, #15) |
| C9 | VERW_CLEAR = 0 so TSA mitigation unavailable; BIOS 4005 predates fix | **Refuted** (flag 5) | high (Linux logic), med (AGESA mapping) | [S] linux amd.c:387-427, cpufeatures.h:485,594; [C] AMD-SB-7029 table via search snippet (ComboAM5PI 1.2.0.3); [D] ASUS BIOS list (4005 = 1.3.0.1d, 2026-10-27) | CPU: ADR-0004 §4 0x01 row; 0008: record microcode rev (`/proc/cpuinfo` microcode, `vulnerabilities/tsa`) |
| C10 | xnu facts (a)–(e) | **(a) confirmed; (b) partly; (c) confirmed; (d) confirmed; (e) confirmed** | high | [S] xnu-12377.121.6 file:line in §C10 | CPU: (b) keep the direct `pmDispatch` read in the gate |
| C11 | Lilu hands out the patcher only via `onPatcherLoad`; finalised at `PE_initialize_console(kPEEnableScreen)` | **Partly.** Finalisation confirmed. But `onKextLoad` callbacks also receive `KernelPatcher&`, and `onPatcherLoad` callbacks run later on a `thread_call`, not inside the console call | high | [S] Lilu@0249c3a kern_start.cpp:81,92-113,115-120,345-352; kern_api.cpp:35-58,112-130,236-249; kern_api.hpp:123,133,142-146,158 | CPU: ADR-0002/0004 gate must treat the patcher callback as asynchronous (they already do) |
| C12 | QEMU hvf: `kern.hv_support`? `HV_VM_DEFAULT`, `run_until(FOREVER)`, `hv_vmx_*`, fpstate, APIC accel? | **Confirmed**: no `kern.hv_support` read, `hv_vm_create(HV_VM_DEFAULT)`, `hv_vcpu_create(…, HV_VCPU_DEFAULT)`, `run_until(HV_DEADLINE_FOREVER)`, `hv_vmx_read_capability`, read/write fpstate. No in-kernel APIC; uses TPR shadow + "virtualize APIC accesses" if the caps allow | high | [S] qemu hvf.c:83-104, 188-207, 244, 299-342, 356-367, 1031; hvf-accel-ops.c:141; x86hvf.c:80,159 | CPU: A1 must offer TPR shadow + APIC-access caps (cap2ctrl drops what isn't allowed-1); A2 not needed for QEMU (flag 7) |
| C13 | amdhv: VZ guests run on 26.7.3 (Zen 2) and need no in-kernel APIC | **Still open** for independent confirmation. amdhv has issues disabled, AMDVirt has none, nothing in UTM/docker/lima issues. The APIC half agrees with our own A0 Q7 and with QEMU (C12) | med (APIC), low (VZ on 26.7.x) | [C] RyzenHV #14 (VZ SIGILL on RyzenHV 0.7.9, 26.7.1), #4, #13; GitHub issue search 2026-12-07 | CPU: treat VZ-on-26.7 as amdhv's claim until our A1 T5 |
| C14 | k10temp: Zen 4 has no Tctl offset; Tctl from SMN 0x59800 | **Confirmed** (offset table is family 17h only; Zen 4 CCD temps at 0x59800+0x308+4·n; −49 °C when the range bit is set) | high | [S] linux k10temp.c:68-77,118-131,166-176,183-195,465-468,514-516,538-546; illumos thm.h:49-72 (`SMU::THM::THM_TCON_CUR_TMP`) | none (ADR-0001 v0.1 fine) |

## Per-item detail

### C1: SMU mailboxes, message IDs, SMN access

Mailbox values (Raphael, family 19h model 61h):

| Mailbox | msg | rsp | args (first of 6) | Sources |
|---|---|---|---|---|
| RSMU | 0x3B10524 | 0x3B10570 | 0x3B10A40 | ryzen_smu GitLab smu.c:342-346; amkillam smu.c:410-415 (Raphael and Granite Ridge); ZenStates-Core Zen4Settings.cs:11-13 |
| MP1 | 0x3B10530 | 0x3B1057C | 0x3B109C4 | ryzen_smu smu.c:444-448; amkillam smu.c:525-531; ZenStates-Core Zen4Settings.cs:57-59; RyzenAdj nb_smu_ops.c:27-29 (`MP1_C2PMSG_*_4`, used for FAM_DRAGONRANGE = family 19h model 97 = 0x61, cpuid.c:82-83) |
| HSMP | 0x3B10534 | 0x3B10980 | 0x3B109E0 | ryzen_smu smu.c:387-390 |

- These are the same RSMU/MP1 addresses as Matisse/Vermeer (DrogaBox's `kRsmuAM4V2`/`kMp1AM4V2`), so the layout has
  not changed from Zen 2 to Zen 4 desktop. amkillam lists 18 Raphael PM-table versions (0x540000…0x540208,
  smu.c:1065-1107), which only real Zen 4 captures would produce. **[I] The addresses work on Zen 4 in practice**,
  which #15 left as "unverified".
- RSMU message IDs (ZenStates-Core Zen4Settings.cs; matching ryzen_smu where both have them):
  - test 0x01 and get version 0x02 (Mailbox.cs:18-19; ryzen_smu smu.c:526-535);
  - PM table: transfer 0x03, DRAM base 0x04, version 0x05 (Zen4Settings.cs:49-51; ryzen_smu smu.c:567, 675, 765);
  - limits: PPT 0x56, TDC 0x57, EDC 0x58, Tctl max 0x59;
  - PBO scalar set 0x5B / get 0x6D;
  - Curve Optimizer: per core 0x06, all cores 0x07, get 0xD5;
  - fused-limit getters 0xD9–0xDC (the comment says these "can be locked on some Zen 4 motherboards").
- MP1 has a different set (feature enable 0x03/0x04, PPT 0x3E, TDC 0x3C, EDC 0x3D, CO 0x35/0x36:
  Zen4Settings.cs:62-90).
- PM table sizes per version for the B3/sensors work: ryzen_smu (0x540104 → 0x6A8) and amkillam's list.
- **SMN access: three index/data pairs in PCI 0:0.0 config space are in use.**
  - 0x60/0x64: Linux `amd_smn_read` (arch/x86/kernel/amd_node.c:42-43, 85-121), illumos `AMDZEN_NB_SMN_ADDR/DATA`
    (amdzen.h:61-62), ZenStates-Core (SMU.cs:81-82).
  - 0xB8/0xBC: RyzenAdj (nb_smu_ops.h:27-28), and old k10temp F15h (k10temp.c:154).
  - 0xC4/0xC8: ryzen_smu (smu.h:31-32). Linux calls this pair the HSMP index/data (amd_node.c:45-46).
  - Recommendation [I]: use 0x60/0x64 as mainline Linux and illumos do, behind the single owner that PHASE2-PLAN
    already plans. A shared index register needs one lock across every SMN user, the GPU kext included.
- Linux `amd/pmc` is a different mailbox (msg 0x538, arg 0x9BC, rsp 0x980 within the MP1 MMIO window,
  pmc.h:18-20, base from SMN 0x13B102E8, pmc.h:43). It binds by root-complex ID 0x14D8 (pmc.h:179, pmc.c:195),
  which Raphael shares. It is the S0ix/OS-hint path of mobile parts, not the RSMU/MP1 that tools use. `amd/pmf`
  wasn't needed after this.
- Public AMD documentation: the Family 19h Model 61h PPR exists (**56713 Rev 3.04, 2023-01-31**, cited by illumos
  `usr/src/data/amdpmc/README:20-23`). PPRs name SMN units (`SMU::THM`, `MP1 C2PMSG_*` in RyzenAdj's naming) but
  no public source documents the SMU message protocol or IDs. amd.com refused the PDF download (Blocked sources), so
  the PPR's MP1 section was not read.

### C2: C-states, ports, P_BLK, `_OSC`

Firmware facts (BIOS 4005, SSDT OEM table ID `AMD CPU`, 29 902 bytes, inside `Scope (\_SB.PLTF.C000)`…`C017`):

| Object | Content (same on all 24 CPUs) |
|---|---|
| `_CST` (static `Name`) | 3 states. C1: FFixedHW, width 2, offset 2, address 0 (MWAIT hint 0x0), latency 1. C2: SystemIO 0x414, width 8, access 1, latency 18 (0x12). C3: SystemIO 0x415, latency 350 (0x15E). Power 0 for all |
| `_LPI` (rev 0) | the same three states: C1 FFH (wake 1), C2 0x414 (min residency 60, wake 18), C3 0x415 (min residency 300, wake 300) |
| `_CSD` | 1 entry: {6, rev 0, domain, coordination 0xFE = HW_ALL, 2 processors, index}: the two SMT siblings share one hardware-coordinated C-state domain |
| `_PCT`/`_PSS`/`XPSS`/`_PSD`/`_PPC` | legacy P-states, FFH control C001_0062 / status C001_0063 |
| `_CPC` | see C3 |
| Notify | method `NFPC` does `Notify (\_SB.PLTF.C0xx, 0x85)` for all 24 (CPPC highest-performance changed); SSDT `CPMCMN` calls it. No 0x81 anywhere |
| `_OSC`/`_PDC` | none in this SSDT (`_OSC` only in DSDT ×1 and SSDT `CPMMSOSC` ×7, platform/PCI/USB) |

- **What Linux will show (prediction for 0008 Part A step 7):** driver `acpi_idle`, states POLL, C1 "ACPI FFH MWAIT
  0x0", C2 "ACPI IOPORT 0x414", C3 "ACPI IOPORT 0x415", latencies 1/18/350 µs.
  - Linux ignores `_LPI` on x86. `acpi_processor_ffh_lpi_probe` is a weak function returning -EOPNOTSUPP that only
    arm64 overrides, and the code then falls back to `_CST` (processor_idle.c:856-868, 990-993).
  - Strings: acpi_processor.c:954-957 ("ACPI IOPORT 0x%x"), cstate.c:163-164 ("ACPI FFH MWAIT 0x%x").
- **Community dumps agree on the pattern** [C]:
  - TRX40 Threadripper 3000 (family 17h model 31h): "C1: ACPI FFH MWAIT 0x0 / C2: ACPI IOPORT 0x814"
    (ocerman/zenpower#18, 2020-01-20).
  - An AMD server: C1 FFH, C2 IOPORT 0x814, latency 30 (arthurchiao blog, mirrored in guevara/read-it-later#11543).
  - Ryzen 7 5700X3D AM4: C1 FFH, C2 IOPORT 0x414 (bbs.archlinux.org topic 313189, 2026-04-18, from the web worker).
  - No Ryzen 7000 dump was found; the board's own tables settle it anyway.
- **CStateAddr and the "+1" rule.** coreboot's AMD C-state generator (written for Phoenix/Glinda, Zen 4/5)
  computes the SystemIO address as `CStateAddr + ctype − 1` (cpu_power_state.c:97-106, 133-135). Its table is
  C1 FFH latency 1, C2 latency 0x12, C3 latency 350 (phoenix/acpi.c:82-98), the same as ASUS/AGESA's.
  - **[I] So C001_0073 should read 0x413 here**: C2 = CStateAddr+1, the port ryzenstatus-utils uses for CC6 (#15).
  - coreboot programs CStateAddr = ACPI_IO_BASE+0x10 (noncar/cpu.c:95-96, iomap.h:47-53). AGESA on this board
    evidently uses 0x413, independent of the PM1 base 0x800. 0008 step 5 confirms the value.
  - What actions 1 and 2 (0x414/0x415) select (CC6 vs CC6 plus package C6) is in C001_0294/0296 and the PPR; still
    open (ADR-0002 O4).
- **P_BLK.** Linux: P_LVL2 = P_BLK+4 and P_LVL3 = P_BLK+5 (processor_idle.c:238-240), used only when there is no
  `_CST`. Linux also rejects a PBLK length other than 6 (acpi_processor.c:388-398).
  - SSDT-CPUR's 0x810 was copied from Dortania's prebuilt `SSDT-CPUR.dsl` (dortania/Getting-Started-With-ACPI
    `extra-files/decompiled/SSDT-CPUR.dsl`:38-68, last commit `1c55826878` 2021-10-13, for B550/A520).
  - On this board 0x810+4 = 0x814 is not a C-state port. macOS doesn't read P_BLK as far as public xnu shows. A
    zero P_BLK removes the hazard and the open item (Ryzentosh-ACPI#3).
  - The ACPI 6.5 spec page was 403 for the fetcher, so the spec clause is cited through Linux, not quoted.
- **`_OSC`/`_PDC`.** `_CST` is static, so the capability bits can't change it. For the record, Linux evaluates the
  processor `_OSC` with Intel's UUID 4077A616-… on every vendor (acpi_processor.c:569-596). On Zen 4 it offers
  C_CAPABILITY_SMP | SMP_T_SWCOORD = 0x39A (arch/x86/include/asm/acpi.h:117-141, include/acpi/proc_cap_intel.h:11-38).
- **Zen specifics already in ADR-0002 §4.2 check out**: bm_check=1, bm_control=0 on Zen (cstate.c:92-105); the
  dummy-wait read is Intel-only (processor_idle.c:521-536); ARAT skips the broadcast timer (processor_idle.c:132-141).

### C3: CPPC

- Linux: CAP1 C001_02B0 (lowest[7:0], lowest-nonlinear[15:8], nominal[23:16], highest[31:24]); ENABLE C001_02B1;
  CAP2 C001_02B2; REQ C001_02B3 (max[7:0], min[15:8], desired[23:16], EPP[31:24]); STATUS C001_02B4; REQ2
  C001_02B5 (msr-index.h:780-801). The feature is CPUID 8000_0008 EBX bit 27 (cpufeatures.h:342, 359).
- **The firmware's own `_CPC` (rev 3, 23 entries) uses exactly these fields:**
  - Highest/Nominal/LowestNonlinear/Lowest come from CAP1 bits 31:24/23:16/15:8/7:0.
  - Desired/Min/Max are REQ 23:16/15:8/7:0, and EPP is REQ 31:24.
  - Reference/Delivered counters are MSRs 0xE7/0xE8 (MPERF/APERF); PerfLimited is C001_02B4 bits 1:0; CPPCEnable is
    C001_02B1 bit 0.
  - AutonomousSelectionEnable = 1, LowestFreq = 545 MHz, NominalFreq = 4401 MHz. No Guaranteed, TimeWindow or
    ReferencePerf register.
- **BIOS setting.** For family 19h models 0x40–0xAF (this one), amd-pstate expects the MSR CPPC bit and warns
  "CPPC feature is disabled in the BIOS" if it is clear (amd-pstate.c:2295-2330). So the CPUID bit follows the
  setup option. BIOS 4005 ships a full MSR `_CPC`; whether its menu default is Auto/Enabled was not found. 0008 Part A
  step 2 (`cppc` flag) settles it.
- **X3D ranking.**
  - The board exposes `AMDI0101` (`\_SB.PMF_`, `_DSM`, in SSDT `CPMAPMFD`), so `amd_x3d_vcache` (Linux 6.13+)
    binds here.
  - Its probe switches the firmware to the module default "frequency" (x3d_vcache.c:26-28, 157-161). The ABI doc
    says "frequency" ranks the cores of the faster CCD first, and "cache" ranks the larger-L3 CCD first
    (Documentation/ABI/testing/sysfs-bus-platform-drivers-amd_x3d_vcache, 6.13).
  - The firmware re-ranks through `Notify 0x85`, which amd-pstate handles (processor_driver.c:30, 80).
    `amd_detect_prefcore` enables prefcore when highest_perf differs between cores (arch/x86/kernel/acpi/cppc.c:182+).
  - **Prediction for 0008: with the driver loaded, the non-V-Cache CCD ranks highest.** Without it, firmware decides.
    Nothing 7900X3D-specific beyond the generic dual-CCD X3D text was found.
  - Parity is unchanged (F-0003: no macOS mechanism).

### C5: 7900X3D power

- Stock limits: PPT 162 W, TDC 120 A, EDC 180 A, THM 89 °C; FMAX 5150 MHz (V-Cache CCD0) and 5650 MHz (CCD1); VID
  caps 1.200 V (CCD0) and 1.400 V (CCD1) (SkatterBencher #58, 2023-03-24). The 120 W X3D class row in Tom's
  Hardware's 7800X3D review agrees (162 W / 180 A / 120 A, search snippet).
- Stock load: Prime95 Small FFT with AVX-512 gave 105.8 W, 4275 MHz, 0.933 V, 61.2 °C; without AVX, 115.1 W,
  4578 MHz, 74.5 °C. "The main limiting factor … is the maximum allowed voltage for the V-Cache CCD, which is around
  1V under a high load." With PBO, PPT/TDC/EDC peaked at 115 W/96 A/98 A.
- Tom's Hardware: "highest average power measurement for the 7900X3D was 114W" (review p.2; page body truncated for
  the fetcher, quote from the search snippet).
- **[I] F-0004 (macOS 102.7 W mean / 112.5 W max at ~4.8 GHz, 78 °C) sits inside the stock envelope.** No source
  shows 140 W+ at stock. The macOS clock is higher than Prime95's because vecload is lighter per cycle.

### C6: SVM default and SVMDIS

- APM 3.38 §15.4 (p.485-486) gives the detection algorithm: `VM_CR.SVMDIS == 0` means SVM allowed; otherwise, if
  CPUID Fn8000_000A_EDX[SVML] = 0, "the user must change a platform firmware setting to enable SVM".
- §15.30.1: SVMDIS (bit 4) makes EFER.SVME MBZ and "does not prevent CPUID from reporting that SVM is available";
  LOCK (bit 3) freezes it. Linux defines the same bits (msr-index.h:1314-1320).
- **Firmware sets SVMDIS+LOCK when setup disables SVM** [I from the APM text; the APM does not literally say
  "firmware sets it"].
- ASUS: the server FAQ 1043992 says default Enabled (server boards). The AM5 BIOS manuals list `SVM Mode
  [Disabled] [Enabled]` without a default (manualowl pages for PRIME B650M-K, X670E). No B650E-I statement was
  found. 0008 step 3 decides; the owner may also have changed it.

### C7/C8: SVM intercepts, timers

- APM Table B-1 (3.38):
  - Vector 3 (0x0C) bits 0-31: INTR…shutdown. Vector 4 (0x10): VMRUN…RDPRU, EFER/CR write traps. Vector 5 (0x14):
    INVLPGB, INVPCID, MCOMMIT, TLBSYNC.
  - No RDRAND/RDSEED intercept. The string "RDRAND" doesn't occur anywhere in vol. 2.
  - Linux master adds only BUSLOCK and IDLE_HLT after that (svm.h:113-120).
- The LVT timer register has a single TMM bit (bit 17: 1 = periodic, 0 = one-shot) with bits 31:18 reserved
  (APM §16.4, Fig. 16-7, p.609-610). The AMD architecture as of 3.38 therefore has no TSC-deadline mode.
- KVM implements the VMX preemption-timer hook only on VMX (`vt_set_hv_timer`, vmx/main.c:818-830); svm.c has no
  `set_hv_timer`. Whether Zen 5/6 report CPUID 1 ECX[24]: not found (still open, irrelevant for this CPU).

### C9: TSA

- Linux `tsa_init` (amd.c:407-427): on Zen 3/Zen 4 it **forces** `X86_FEATURE_VERW_CLEAR` only if the microcode is
  at least the per-stepping minimum in `amd_tsa_microcode[]`. For **family 19h model 61h stepping 2 the minimum is
  0x0A60120A** (amd.c:387-405). Zen 5 and others get TSA_SQ_NO/L1_NO.
- So raw CPUID Fn8000_0021 EAX[5] = 0 on this CPU is expected and says nothing about the mitigation. The kernel's
  sysfs `vulnerabilities/tsa` shows "Mitigation: Clear CPU buffers" or "Vulnerable: No microcode" (TSA commit
  `d8010d4ba43e`, via a mirror, per the web worker).
- AMD-SB-7029 (2025-07-08) lists **ComboAM5PI 1.2.0.3** for Ryzen 7000 (search snippet only; amd.com timed out).
  AMD-SB-7072 (EDK II TSA mitigations) lists later builds (1.2.0.3m, 1.1.0.3j).
- ASUS B650E-I list (web worker, paraphrased by the fetch tool): 4005 = 2026/10/27, ComboAM5 PI 1.3.0.1d; 3263 =
  1.2.0.3e (2025/06/17); 3602 and 3854 cannot be rolled back.
- **[I] 4005 carries TSA microcode.** Verify on the bench: macOS `sysctl machdep.cpu.microcode_version` (read-only)
  or Linux `/proc/cpuinfo` microcode ≥ 0x0A60120A.
- ADR-0004 §4 row 0x01 should say: "VERW before VMRUN when the microcode revision is at least the AMD-SB-7029
  minimum (0x0A60120A for 19h/61h B2), as Linux does".

### C10: xnu (xnu-12377.121.6)

- (a) **Confirmed.**
  - `pmKextRegister` panics "Version mis-match" unless `callbacks != NULL && version == 102` (pmCPU.c:964-997;
    pmCPU.h:40). It panics "Attempt to re-register power management interface" if `pmDispatch` is already set
    (pmCPU.c:999-1002).
  - A call with `cpuFuncs == NULL` only fills the callbacks, which is what DrogaBox's `pmKextRegister(NULL)` does.
  - `pmUnRegister` (pmCPU.c:1022-1027) is in no export list (config/Unsupported.x86_64.exports lists only
    `_pmCPUControl` and `_pmKextRegister`, lines 19-20; also checked Private/Mach/Libkern/BSDKernel/IOKit lists).
    `_pmDispatch` isn't exported either.
- (b) **Partly.**
  - `machine_idle` calls `MachineIdle(0x7FFFFFFFFFFFFFFF)` only if `pmInitDone && pmDispatch && MachineIdle`, else
    `pal_hlt()` = `sti; hlt` (pmCPU.c:162-176; pal_native.h:40).
  - `pmInitDone` is set only by `pmInitComplete` (pmCPU.c:310). The early-delay replay is at pmCPU.c:147-160.
  - The link "xcpm.mode 0 ⇒ `pmDispatch` NULL" isn't in public source (XCPM is closed). It rests on the 25G241
    binary (F-0003). Keep the direct `pmDispatch` read in ADR-0002's gate.
- (c) **Confirmed.**
  - `int hv_support_available = 0;` is a plain global (hv_support_kext.c:44). `hv_support_init` sets it once from
    `vmx_hv_support()` under `#if defined(__x86_64__) && CONFIG_VMX` (hv_support_kext.c:76-83).
  - `vmx_hv_support` needs CPUID VMX, then TRUE controls + secondary controls + EPT + unrestricted guest
    (vmx_cpu.c:53-56, 402-421).
  - The sysctl is `SYSCTL_INT(_kern, OID_AUTO, hv_support, CTLFLAG_RD…, &hv_support_available)`
    (kern_sysctl.c:5459-5461). `hv_get_support` returns it (hv_support_kext.c:87-90).
- (d) **Confirmed.**
  - `cpu_topology_start` creates one affinity set and one pset per distinct LLC cache (`find_cache_affinity`,
    `pset_create_smp`, cpu_topology.c:170-209). Boot-arg `cpus_per_pset` splits further (cpu_topology.c:99-102,
    187).
  - `cluster_type` is unused on x86 (cpu_topology.c:321). No AMD vendor check exists in cpuid.c, cpu_threads.c or
    cpu_topology.c, and there is no preferred-core logic.
- (e) **Confirmed.**
  - `pat_init` reads the firmware PAT and, only if PA6's type isn't already WC, runs `mtrr_update_action(CACHE_CONTROL_PAT)`
    (mtrr.c:693-711). That clears byte 6 and sets it to 0x01 = WC, keeping every other entry
    (mtrr.c:347-362).
  - With the architectural reset value 0x0007040600070406 (APM 3.38 Table A-3 "Memory-Typing MSR Cross-Reference", p.669:
    PAT 0277h reset `0007_0406_0007_0406h`; PA index Table 7-9), xnu's result is 0x0001040600070406.
  - "PA6 = WC" means PTE PAT=1, PCD=1, PWT=0 selects write-combining. Useful for EFI#39 and the 0008 PAT read.

### C11: Lilu (`repositories/Lilu`, acidanthera/Lilu@0249c3a, 2026-10-26)

- On Big Sur+ x86_64, Lilu's `registerPolicy` takes `performEarlyInit` (kern_start.cpp:345-352). That routes
  `_PE_initialize_console` (kern_start.cpp:81).
- On `op == kPEEnableScreen`, the first time, it calls `lilu.finaliseRequests()`, which sets `apiRequestsOver`
  (kern_api.cpp:236-240). From then on `requestAccess` returns `TooLate` (kern_api.cpp:55-58).
- It then fires `performCommonInit` on a **`thread_call`** (kern_start.cpp:92-113), which runs
  `processPatcherLoadCallbacks` (kern_start.cpp:115-120; kern_api.cpp:242-249).
- `onPatcherLoad` only stores the callback (kern_api.cpp:112-130). `onPatcherLoadForce` panics on failure
  (kern_api.hpp:142-146).
- Besides `t_patcherLoaded`, `t_kextLoaded` callbacks also receive `KernelPatcher&` (kern_api.hpp:158). "Only via
  onPatcherLoad" is true for a kext that doesn't also register kext-load hooks.

### C12: QEMU hvf (qemu@1774f220)

- `hvf_arch_vm_create` → `hv_vm_create(HV_VM_DEFAULT)` (target/i386/hvf/hvf.c:242-245);
  `hv_vcpu_create(&fd, HV_VCPU_DEFAULT)` (accel/hvf/hvf-accel-ops.c:141).
- The run loop calls `hv_vcpu_run_until(fd, HV_DEADLINE_FOREVER)` (hvf.c:1031).
- Caps come from `hv_vmx_read_capability` (PINBASED/PROCBASED/PROCBASED2/ENTRY, hvf.c:299-314). The controls asked
  for are ext-int + NMI + virtual-NMI exiting, HLT, MWAIT, TSC offset, TPR shadow, secondary controls, and the
  secondary "virtualize APIC accesses" + RDTSCP. All go through `cap2ctrl`, which silently drops bits the backend
  doesn't allow (hvf.c:316-342).
- Native MSRs are enabled with `hv_vcpu_enable_native_msr` (STAR…SYSENTER_ESP, TSC, TSC_AUX: hvf.c:356-367).
  `hv_vcpu_write_fpstate`/`read_fpstate` are used (x86hvf.c:80, 159).
- The APIC is QEMU's own (`vmx_update_tpr` writes `HV_X86_TPR` and `VMCS_TPR_THRESHOLD`, "TODO: need integrate
  APIC handling", hvf.c:83-104).
- sysctls read: only `machdep.tsc.frequency` and `hw.busfrequency` (hvf.c:188-207). **No `kern.hv_support`.**
- UTM: on macOS `jb_has_hypervisor()` returns `true` unconditionally (Services/UTMJailbreak.m:253-255). It feeds
  `UTMCapabilities.hasHypervisorSupport` (Platform/UTMData.swift:1315-1338).
- RyzenHV #4's "Virtualisation is not supported" therefore most likely came from AppleHV failing `hv_vm_create` on
  AMD, not from a sysctl check [I].
- ADR-0004 lines 131 and 50 (RyzenHV's author: "QEMU builds … refusing without it") may refer to older builds or
  Docker/libvirt; current QEMU/UTM don't read it.

### C13: independent confirmation of amdhv's VZ claim

- nofendian17/amdhv: issues disabled, no discussions (5 stars). liamhnam/AMDVirt: no issues.
  OverlordDev/ryzen-hypervisor.framework: 15 issues. #14 shows VZ ("Running GUI Linux" sample) failing with SIGILL
  on RyzenHV 0.7.9 / 26.7.1 (2026-11-06); #13 Docker Desktop; #15 UTM with 4 vCPUs panics the host ("Non-monotonic
  time").
- GitHub issue search in utmapp/UTM, docker/for-mac and lima-vm/lima for AMD/Hackintosh/RyzenHV/amdhv found nothing
  relevant (2026-12-07). One mention of new kexts: lzhoang2801/OpCore-Simplify#746 (a list, no test data).
- Verdict: VZ on Tahoe with an SVM backend rests on amdhv's own records (#15). "VZ needs no in-kernel APIC"
  agrees with our A0 Q7 (VZ calls `hv_vm_create(0)`) and is plausible by analogy with QEMU, but nobody outside amdhv
  has shown it.

### C14: k10temp

- Tctl: `amd_smn_read(node, 0x59800)` (k10temp.c:68, 166-171). Temperature = (reg >> 21) × 125 m°C, minus 49 °C if
  bit 19 (range select) is set or bits 17:16 = 3 (k10temp.c:75-77, 183-195, 465-468).
- The offset table has only family 0x17 Ryzen 1000/2000/TR entries (k10temp.c:124-131, 538-546), so **Zen 4 has
  `temp_offset` 0 (Tctl = Tdie)**.
- CCD temperatures: 0x59800 + 0x308 + 4·n, valid bit 11, (reg & 0x7FF) × 125 − 49000 (k10temp.c:70-73, 257,
  514-516). illumos names the register `SMU::THM::THM_TCON_CUR_TMP` (thm.h:49-72, CDDL, PPR-derived).

## New upstreams

| URL | Licence (SPDX) | AI use | Reuse | Cloned | Commit |
|---|---|---|---|---|---|
| https://gitlab.com/leogx9r/ryzen_smu | GPL-2.0 | unclear (no clause) | facts only | no (2 raw files) | e61177d0 |
| https://github.com/amkillam/ryzen_smu | GPL-2.0 | unclear (no clause) | facts only | no (raw smu.c) | d2983668 |
| https://github.com/irusanov/ZenStates-Core | GPL-3.0 | unclear (no clause) | facts only | no (gh api) | 7c244b98 |
| https://github.com/FlyGoat/RyzenAdj | LGPL-3.0 | unclear (no clause) | facts only (already named in F-0003) | no (gh api) | 44438e1b |
| https://github.com/coreboot/coreboot | GPL-2.0 | unclear (no clause) | facts only | no (gh api) | main 2026-12-07 |
| https://github.com/illumos/illumos-gate | CDDL-1.0 (per file headers; repo SPDX not reported) | unclear | study-only (CDDL is file-level copyleft) | no (gh api) | master 2026-12-07 |
| https://github.com/qemu/qemu | GPL-2.0 (repo reports NOASSERTION) | unclear | facts only | no (gh api) | 1774f220 |
| https://github.com/utmapp/UTM | Apache-2.0 | unclear | facts only (no need to copy) | no (gh api) | 3d4b8d8c |
| https://github.com/apple-oss-distributions/xnu | APSL-2.0 | unclear | facts only (as before) | no (gh api) | xnu-12377.121.6 |
| https://github.com/dortania/Getting-Started-With-ACPI | not checked (only the origin of one constant) | n/a | none | no | 1c55826878 (file) |
| https://github.com/ocerman/zenpower | GPL-2.0 | n/a | none (issue read only) | no | n/a |

torvalds/linux and acidanthera/Lilu are already registered.

## Blocked sources

- **amd.com**: the APM vol. 2 (24593) and PPR PDFs (55803, 56713) returned 404 HTML to curl. The AMD-SB-7029 bulletin
  page timed out for WebFetch (the web worker hit the same). Used instead: an APM 3.38 mirror
  (scs.stanford.edu/~zyedidia/docs/x86/amd-manual.pdf, rev 3.38 Nov 2021, older than the current 3.42+), and
  docs.amd.com (which served revision guides 57095 and 58251, but no PPR for 19h/61h was found there).
- **uefi.org ACPI 6.5 spec**: 403. P_BLK offsets cited from Linux instead.
- **bugzilla.kernel.org** (bug 206537, the AMD document archive): 403.
- **Phoronix** 7900X3D review: 403. **TechPowerUp**: 403 (web worker). **Tom's Hardware**: the article body was
  truncated for the fetcher, so its 114 W figure is from the search snippet.
- GitHub code search hit its 10-per-minute limit once; I waited for the reset, and nothing was skipped.
