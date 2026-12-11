# Apple-quality driver engineering bar

This is the engineering target for Ryzentosh drivers: native macOS support with the behavior a real Mac provides. “Apple-quality” describes our goal; it is not a claim that Apple reviewed or approved the code.

## Required reasoning before a driver plan

The Project Architect must commission an Apple reverse-engineering report before planning any change that implements, exposes, or depends on Apple driver behavior or an Apple interface. The report should establish what the relevant Apple implementation actually does using the matching macOS build/KDK where available. Record binary/build identity, symbols or offsets, observed behavior, evidence references, and confidence. If the behavior cannot be established, the plan must state the unknown and avoid presenting speculation as fact. The Architect and independent Reviewer both receive the report.

Reverse engineering supplies behavioral facts, not code to copy. Never commit Apple binaries, firmware, or large decompiled listings. Respect licensing and AI-use restrictions in `licensing.md`.

## Engineering principles

- **Native support:** implement the actual device and macOS interfaces needed for the promised feature. Define an observable parity target for each change.
- **No workaround:** shipped code must not rely on post-login scripts, replayed display modes, synchronization sleeps, polling daemons, boot-argument crutches, root patches, or weakening platform security to fake support. One named exception (owner, 2026-11-27; [DECISIONS.md:40](../../../../docs/LLMs/DECISIONS.md)): the bluetoothd patch in RyzentoshWireless, an essential workaround because macOS rejects non-Apple Bluetooth controllers. No other workaround is allowed.
- **Evidence before classification:** distinguish macOS, driver, and configuration defects only when logs, experiments, or code support that conclusion.
- **Lifecycle and failure handling:** acquire and release resources symmetrically; handle startup failure, unload, sleep/wake, reset, and device removal; validate all external input; log actionable errors.
- **Concurrency and hardware waits:** use the proper work loop, event source, lock, and bounded hardware operation. A delay is allowed only when a hardware specification requires it and the source is documented; never use timing as synchronization.
- **Memory and DMA:** respect IOMMU/device limits, map resources with correct cache behavior, define ownership, and unwind allocations on all error paths.
- **Power and sleep:** integrate with native power management. Restore device state through driver lifecycle callbacks, not wake-time scripts.
- **Interfaces:** implement the APIs and properties macOS clients actually consume. Confirm uncertain Apple behavior through the reverse-engineering stage.
- **DriverKit/kext choice:** prefer the supported native framework when it can provide the required interface. Document constraints and rationale when kernel code is necessary.
- **Tests:** state which parity target each test supports. Separate host-testable logic, build validation, and owner-run real-hardware testing.

## Review standard

The Reviewer receives the plan, diff, test evidence, and Apple reverse-engineering findings. Review correctness, lifecycle, concurrency, error/reset paths, security, licensing/provenance, and whether tests prove the stated native behavior. Any workaround or unsupported claim blocks approval. Findings include severity, file/line, and a concrete failure scenario. The Reviewer recommends; the owner makes final approval and merge decisions.
