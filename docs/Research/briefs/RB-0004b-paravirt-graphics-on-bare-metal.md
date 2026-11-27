# RB-0004b: ParavirtualizedGraphics guest stack on bare metal (ADR-0004 option C)

ADR: ADR-0004, research item (2). Repo: Ryzentosh-dGPU. Queued after RB-0004a (it reuses 0004a's process and bundle inventory).

## Why
Option C would let an **Apple-signed** guest Metal plugin talk to a Ryzentosh kext that implements the paravirtual GPU device on RDNA3. If it works, no third-party code enters WindowServer and AMFI stays intact.

## Questions
1. Does 25G241 (x86_64) ship the paravirtual GPU guest pieces at all (kext, Metal/IOGPU user-space bundle)? Names, paths, build IDs. If not, option C is dead on this build: stop and report.
2. What does the guest stack match on (PCI IDs, ACPI, IOGPU/IOAccelerator class, properties) and what VMM or platform checks does it make (hypervisor CPUID bit, `kern.hv_vmm_present`, board-id, ACPI tables)? Would a bare-metal kext presenting the device pass them, or do the checks make option C a disguise (which the parity rule forbids)?
3. What is the guest↔host protocol (command format, shader representation, memory sharing)? Where is shader compilation expected to happen (host side)? On bare metal that "host" would have to be our kext or a user-space service: which, and would it be a background-daemon workaround?
4. What feature level does the guest plugin advertise (Metal GPU family, limits)? Is it close enough to a MacPro7,1 AMD GPU that apps see parity, or is it visibly a virtual GPU (`MTLDevice.name`, `isLowPower`, feature sets)?

## Method
REA on the installed guest binaries; Apple's public ParavirtualizedGraphics.framework docs (host side); xnu open source for the VMM checks. No boot-config changes; experiments go to the Orchestrator as one-shot requests.

## Output
`Ryzentosh-dGPU/docs/LLMs/re/RB-0004b-paravirt.md`, same evidence rules as RB-0004a. Verdict: viable / viable with named blockers / not viable, with reasons.
