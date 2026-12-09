# Ryzentosh

macOS Tahoe on one AMD PC, built to behave like a Mac that Apple designed and supports: native-quality drivers for the
RX 7900 XTX, the Ryzen 9 7900X3D (including Hypervisor.framework on AMD-V), the MediaTek RZ616 Wi-Fi/Bluetooth with
Continuity, and the platform around them. No post-login scripts, no replayed display modes, no "it's a hackintosh" caveats.

The code is written by AI agents, coordinated through this repository. This repo is the control plane for agent policy, research, and AI-discovered work; each component repo owns its code and human-created issues. Apple is not involved in this project.

## Repositories

One repository ships one component, named after it (owner decision, 2026-11-27).

| Repo | Ships | What |
|---|---|---|
| [Ryzentosh](https://github.com/ownback/Ryzentosh) | — | This control plane: roadmap, policies, compatibility matrix, agent system |
| [Ryzentosh-EFI](https://github.com/ownback/Ryzentosh-EFI) | `EFI/OC` | Hand-maintained OpenCore EFI for the reference machine (identity placeholders only) |
| [Ryzentosh-ACPI](https://github.com/ownback/Ryzentosh-ACPI) | `SSDT-*.aml` | ACPI tables for the B650E-I, one SSDT per purpose |
| [Ryzentosh-GPU](https://github.com/ownback/Ryzentosh-GPU) | `RyzentoshGPU.kext` | One clean-room driver for the RX 7900 XTX (Navi 31) and the Raphael iGPU: display, acceleration, Metal, GL, Vulkan, media, HDMI/DP audio |
| [Ryzentosh-CPU](https://github.com/ownback/Ryzentosh-CPU) | `RyzentoshCPU.kext` | Hypervisor.framework on AMD-V, CPU power management, topology, sensors |
| [Ryzentosh-WIRELESS](https://github.com/ownback/Ryzentosh-WIRELESS) | `RyzentoshWireless.kext` | MediaTek RZ616 / MT7922 Wi-Fi and Bluetooth, plus AWDL: AirDrop, Handoff, Universal Clipboard, Continuity |
| [Ryzentosh-PLATFORM](https://github.com/ownback/Ryzentosh-PLATFORM) | `RyzentoshPlatform.kext` | NVMe power, USB port map, sensors, platform services |
| [Ryzentosh-POST](https://github.com/ownback/Ryzentosh-POST) | `.pkg` | Post-install app: installer, updater, diagnostics, rollback; installs the user-space GPU drivers |

Archived on 2026-11-27: `Ryzentosh-dGPU` (renamed to Ryzentosh-GPU), `Ryzentosh-iGPU` (merged into Ryzentosh-GPU) and
`Ryzentosh-AIR` (merged into Ryzentosh-WIRELESS).

The target `EFI/OC` once the project is done (four Ryzentosh kexts plus Lilu and VirtualSMC, SIP fully on, Apple Secure
Boot Medium, no boot-args) is in [docs/Architecture/EFI-END-STATE.md](docs/Architecture/EFI-END-STATE.md). See also
[the roadmap](docs/LLMs/ROADMAP.md), [the decisions](docs/LLMs/DECISIONS.md) and [status](docs/Humans/STATUS.md).

## Reference machine

AMD Ryzen 9 7900X3D · AMD Radeon RX 7900 XTX (XFX) · ASUS ROG STRIX B650E-I Gaming WiFi · 48 GB DDR5-6000 ·
Corsair MP700 Pro · LG UltraGear OLED 27" 1440p 240 Hz. Details: [docs/Hardware](docs/Hardware/).

## Contributing

Human bug reports and hardware reports belong in the owning component repository. AI-discovered work is tracked here with a target component. See [CONTRIBUTING.md](CONTRIBUTING.md). AI agents: read [AGENTS.md](AGENTS.md).

## License

Control-plane content is BSD-3-Clause. Each component repo states its own license: Ryzentosh-WIRELESS is GPL-3.0-only, Ryzentosh-ACPI and Ryzentosh-CPU are MIT, the others are BSD-3-Clause.
