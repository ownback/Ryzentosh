# Research briefs

A research brief turns one open question from a proposed ADR into a scoped job. Since ADR-0008 a brief is filed as an AI issue in `ownback/Ryzentosh` with its target component(s); the Orchestrator only routes it. The component's `<COMP>: Issue #N` thread (Project Architect) runs it through subagents (reverse-engineer, scout-web, repo-scout), has a developer write the findings into its own repo under `docs/LLMs/re/`, and re-decides the ADR through a PR. A control-plane PR links or summarises the result here.

Each brief states: the ADR question it answers, what is known, the questions, the method and allowed sources, the evidence format, what it must not do, and when it's done.

| Brief | ADR | Repo / issue | Status | Depends on |
|---|---|---|---|---|
| [RB-0004a](RB-0004a-metal-driver-loading-chain.md): Metal driver loading chain and library validation on 25G241 | 0004 | [dGPU#1](https://github.com/ownback/Ryzentosh-dGPU/issues/1) | **running** | KDK 25G241 for the kernel half |
| [RB-0004b](RB-0004b-paravirt-graphics-on-bare-metal.md): ParavirtualizedGraphics guest stack on bare metal (option C) | 0004 | [dGPU#2](https://github.com/ownback/Ryzentosh-dGPU/issues/2) | queued after 0004a | 0004a's process/bundle inventory |
| [RB-0004c](RB-0004c-x6000-bundle-asic-assumptions.md): ASIC assumptions in Apple's AMD X6000 bundles (option B) | 0004 | [dGPU#3](https://github.com/ownback/Ryzentosh-dGPU/issues/3) | queued after 0004a | KDK |
| [RB-0004d](RB-0004d-what-breaks-fairplay.md): What exactly disables FairPlay on this machine | 0004 (+0003) | [dGPU#4](https://github.com/ownback/Ryzentosh-dGPU/issues/4) | needs owner-assisted F8 boots (ADR-0006 B-manual), batched | 0004a |
| [RB-0003a](RB-0003a-board-id-branching.md): Where 25G241 branches on model/board-id | 0003 | [EFI#1](https://github.com/ownback/Ryzentosh-EFI/issues/1) | **done** (EFI PR #8, `docs/LLMs/re/RB-0003a-board-id-branching.md`) | none |
| [RB-0003b](RB-0003b-t2-dependent-features.md): T2 services survey and classification | 0003 | [EFI#2](https://github.com/ownback/Ryzentosh-EFI/issues/2) | **done** (EFI PR #8, `docs/LLMs/re/RB-0003b-t2-features.md`) | none |
| [RB-0003c](RB-0003c-smbios-model-choice.md): SMBIOS model choice | 0003 | [EFI#3](https://github.com/ownback/Ryzentosh-EFI/issues/3) | ready (thread after the reboot window) | 0003a, 0003b |
| [RB-0003d](RB-0003d-apple-secure-boot.md): Apple Secure Boot via OpenCore | 0003 | [EFI#5](https://github.com/ownback/Ryzentosh-EFI/issues/5) | queued after 0003b | 0003b |
| [RB-0003e](RB-0003e-t2-presence-reporting.md): T2 presence reporting without cryptographic identity | 0003 | [PLATFORM#1](https://github.com/ownback/Ryzentosh-PLATFORM/issues/1) | queued after 0003b | 0003b |
| [RB-0003f](RB-0003f-secure-enclave-features.md): Secure Enclave features (FileVault, keychain, Touch ID, Apple Pay) | 0003 | [PLATFORM#2](https://github.com/ownback/Ryzentosh-PLATFORM/issues/2) | queued after 0003b | 0003b |
| [RB-0003g](RB-0003g-media-encode-decode.md): Media encode/decode the T2 does | 0003 | [dGPU#5](https://github.com/ownback/Ryzentosh-dGPU/issues/5) | queued (M4) | M2 |
| [RB-0003h](RB-0003h-audio-and-storage.md): Audio and storage paths | 0003 | [PLATFORM#3](https://github.com/ownback/Ryzentosh-PLATFORM/issues/3) | queued (M5) | none |
| [RB-0005a](RB-0005a-multi-gpu-presentation.md): Multi-GPU presentation and GPU selection on 25G241 | 0005 | [iGPU#1](https://github.com/ownback/Ryzentosh-iGPU/issues/1) | queued (after M1) | none (RE only) |
| [RB-0005b](RB-0005b-board-display-outputs.md): B650E-I display outputs vs 1440p@240 | 0005 | [iGPU#2](https://github.com/ownback/Ryzentosh-iGPU/issues/2) | queued (after M1) | none |
| [RB-0005c](RB-0005c-pcie-frame-copy-cost.md): Cost of dGPU render + iGPU scanout over PCIe | 0005 | [iGPU#3](https://github.com/ownback/Ryzentosh-iGPU/issues/3) | analysis any time; measurement needs the iGPU enabled | bridge 0001 (lspci) |
| [RB-0010](RB-0010-gpu-api-matrix.md): Cross-platform graphics/compute/media API matrix, dGPU + iGPU (owner request) | none (scope for M2–M4, M6) | ownback/Ryzentosh PR (`docs/Hardware/GPU_API_MATRIX.md`, `tools/probes/`) | **desk research done**; Fable review: REQUEST CHANGES on v1 (52/62 cells OK, probe blockers), fixes in the same PR, re-check pending; on-device cells (Vermilion column, Linux [U] cells) pending the batched probe runs | none |

