# 0008: CPU power management and SVM ground truth (Part A READ-ONLY with sudo reads; Part B CHANGES idle states and runs a load for a few minutes)

Why: Ryzentosh-CPU phase 2 (FINDINGS F-0002/F-0003 in ownback/Ryzentosh-CPU). macOS idles this 7900X3D at 28–30 W package with `hlt` (C1) only. Linux on this exact machine is the reference for what the firmware offers (`_CST`, `_CPC`), what deep C-states save, how CPPC ranks the cores (V-cache CCD vs frequency CCD), and whether SVM is usable. Write everything to `outbox/0008-cpu-pm-svm/`.

`sudo` is needed for MSR reads, `acpidump` and turbostat. These are reads; nothing is written to MSRs, firmware or disk outside the outbox. If `msr-tools`, `acpica` (iasl/acpidump), `turbostat` or `cpuid` are missing, list them in DONE and **don't install anything in Part A**. Use what exists.

## Part A (read-only, run straight away)
1. **Topology and caches** → `topology.txt`: `lscpu`, `lscpu -e=CPU,CORE,SOCKET,NODE,CACHE,MAXMHZ,MINMHZ`, and for every CPU `cache/index3/{id,size,shared_cpu_list}`.
2. **CPU flags** → `cpuinfo-flags.txt`: the `flags` line of CPU 0 (`grep -m1 ^flags /proc/cpuinfo`). We look for `svm npt nrip_save vmcb_clean flushbyasid decodeassists pausefilter pfthreshold avic x2avic v_vmsave_vmload vgif vnmi tsc_scale lbrv arat cppc constant_tsc nonstop_tsc`.
3. **SVM state** → `svm.txt`:
   - `sudo modprobe msr` (loads the read interface only), then `sudo rdmsr -a 0xC0010114` (VM_CR: bit 4 = SVMDIS, bit 3 = lock) and `sudo rdmsr -a 0xC0000080` (EFER: bit 12 = SVME).
   - If `cpuid` exists: `cpuid -1 -l 0x8000000a -r`.
   - `lsmod | grep kvm`, `ls -l /dev/kvm`, `grep . /sys/module/kvm_amd/parameters/* 2>/dev/null`, `sudo dmesg | grep -i -e svm -e kvm`.
4. **CPPC and amd-pstate** → `cppc.csv` + `pstate.txt`:
   - `cat /sys/devices/system/cpu/amd_pstate/status /sys/devices/system/cpu/amd_pstate/prefcore 2>/dev/null` and `cpu0/cpufreq/scaling_driver`, `scaling_governor`, `energy_performance_preference`, `energy_performance_available_preferences` → `pstate.txt`.
   - One CSV row per CPU: cpu, `cpufreq/amd_pstate_highest_perf`, `amd_pstate_max_freq`, `amd_pstate_lowest_nonlinear_freq`, `amd_pstate_prefcore_ranking`, `amd_pstate_hw_prefcore`, `cpuinfo_min_freq`, `cpuinfo_max_freq`, and `acpi_cppc/{highest_perf,nominal_perf,lowest_nonlinear_perf,lowest_perf,nominal_freq,lowest_freq,reference_perf}` (blank where missing).
5. **Power MSRs** → `msr.txt` (`sudo rdmsr -a -x <msr>`, note "unreadable" on error; don't stop):
   - CPPC: 0xC00102B0 (CAP1), 0xC00102B1 (ENABLE), 0xC00102B2 (CAP2), 0xC00102B3 (REQ).
   - P-states: 0xC0010061 (limit), 0xC0010062 (control), 0xC0010063 (status), 0xC0010064 … 0xC001006B (definitions 0–7).
   - Other: 0xC0010015 (HWCR), 0xC0010073 (C-state base address), 0xC0010292, 0xC0010293, 0xC0010294, 0xC0010296 (power and C-state config), 0xC0010299 (RAPL units).
   - PAT: 0x277 (firmware PAT; decides whether AMD_Vanilla's "Fix PAT" patch is needed, see Ryzentosh-EFI#39). Also `cat /sys/kernel/debug/x86/pat_memtype_list 2>/dev/null | head -40` with sudo.
6. **ACPI** → `acpi/`:
   - `sudo acpidump -b` in a temp dir, then `iasl -d *.dat`.
   - Copy into the outbox **only** the `.dsl` files that contain `_CST`, `_CPC`, `_PSD`, `_PSS`, `_PCT`, `_LPI` or a `Processor`/`ACPI0007` device, plus `FACP.dsl` and `APIC.dsl`.
   - **Never copy MSDM, SLIC or SSDT tables with OEM keys** (MSDM holds the Windows licence key).
   - Also write `acpi/grep.txt`: `grep -n -A30 -e "_CST" -e "_CPC" -e "_PSD" -e "_LPI" *.dsl`.
7. **cpuidle** → `cpuidle.txt`: `cpuidle/current_driver` and `current_governor`, then for CPU 0 and CPU 23 every `cpuidle/state*/{name,desc,latency,residency,disable,usage,time}`.
8. **Idle power with all C-states** → `idle-all.csv`: desktop idle (no apps, don't touch input, screen on), wait 60 s, then sample once a second for 120 s.
   - Preferred: `sudo turbostat --quiet --interval 1 --num_iterations 120 --show Busy%,Bzy_MHz,PkgWatt,CorWatt,PkgTmp,POLL%,C1%,C2%,C3%`.
   - Else: the package `energy_uj` of `/sys/class/powercap/intel-rapl:0` (it is also the AMD package domain), as W per second.
   - Also log `sensors k10temp-*` once at the start and once at the end.

## Part B (changes idle states and runs a load; approved: the owner said "do stuff there, whatever you want" for Linux on 2026-12-07. Installing stress-ng from the distro repo is OK; re-enable all idle states afterwards)
1. **Idle with C1 only** (what macOS does today) → `idle-c1only.csv`.
   - `sudo cpupower idle-set -D 2` (disables states with latency > 2 µs; check `cpuidle.txt` that only POLL/C1 remain), or write 1 to each `state2+/disable`.
   - Repeat Part A step 8.
   - **Re-enable all states afterwards** (`sudo cpupower idle-set -E`) and confirm in DONE.
2. **Vector-load PPT check** → `load-avx.csv`:
   - If `stress-ng` exists: `stress-ng --cpu 24 --cpu-method matrixprod -t 60s` (and, if available, an AVX-512 FMA method), with turbostat sampling Busy%, Bzy_MHz, PkgWatt and PkgTmp each second.
   - Record peak and median PkgWatt and the all-core MHz. This is the Linux reference for "does macOS reach PPT (~162 W)" (F-0001 item 3).
   - If stress-ng is missing, install it from the distro repo (pacman), then run.
3. **Per-CCD single-thread clock** → `ccd-1t.txt`: pin a single busy loop (`taskset -c N stress-ng --cpu 1 -t 10s`, or `taskset -c N sh -c 'while :; do :; done'` with `timeout 10`) on CPU 0 and on the first CPU of the other CCD (from `topology.txt`), and record Bzy_MHz for each.

## Part C (SMU mailbox check; approved under the owner's Linux grant. Read and query only)
Goal: confirm the Raphael (family 19h model 61h) SMU mailbox before any SMU code ships. Expected (DrogaBox @ba44362 `:2199-2239`, amkillam/ryzen_smu `smu.c`): RSMU msg/arg/rsp = 0x3B10524 / 0x3B10A40 / 0x3B10570; MP1 msg/arg/rsp = 0x3B10530 / 0x3B109C4 / 0x3B1057C. Output → `smu.txt`.
1. Read-only facts:
   - `lscpu | grep -E '^(Model name|CPU family|Model|Stepping):'`
   - `grep -m1 microcode /proc/cpuinfo`
   - `cat /sys/class/dmi/id/{board_name,bios_version,bios_date}`
   - If the iGPU (1002:164e) is enabled: `sudo dmesg | grep -i -E 'smu|amdgpu'` and the SMC line of that card's `/sys/kernel/debug/dri/N/amdgpu_firmware_info`. Skip the 7900 XTX, which reports its own SMU.
2. `ryzen_smu` (amkillam fork, GPL; record the commit):
   - Build and load it (DKMS or a manual `make`).
   - `sudo xxd` each of `/sys/kernel/ryzen_smu_drv/{drv_version,codename,version,mp1_if_version,pm_table_version,pm_table_size}`.
   - `sudo dmesg | grep -i ryzen_smu`, looking for timeouts.
   - Save one `pm_table` read as `pm_table.bin`.
   - Copy the `CODENAME_RAPHAEL` mailbox constants from its `smu.c` with file:line, and note which mailbox each sysfs file uses (`drv.c`).
   - Then `sudo modprobe -r ryzen_smu`.
   - **Never** write `smu_args`, `rsmu_cmd`, `mp1_smu_cmd` or `hsmp_smu_cmd`, and run no ryzenadj/ZenStates set commands.
   - Pass: codename Raphael, non-zero versions, no timeouts, and the constants match the triples above.

Then DONE (5 lines): (+1 line for Part C: SMU pass/fail) SVM usable or not (VM_CR.SVMDIS), the cpuidle driver and states, idle W with all C-states vs C1 only, the CCD map (which CCD has the 96 MB L3, the prefcore ranking), and peak PkgWatt under the vector load.
