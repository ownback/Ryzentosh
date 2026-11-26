# Ryzentosh

macOS Tahoe on one AMD PC, built to behave like a Mac that Apple designed and supports: native-quality drivers for the
RX 7900 XTX, the Ryzen 9 7900X3D (including Hypervisor.framework on AMD-V), the MediaTek RZ616 Wi-Fi/Bluetooth with
Continuity, and the platform around them. No post-login scripts, no replayed display modes, no "it's a hackintosh" caveats.

The code is written entirely by AI agents, coordinated through this repository. Apple is not involved in this project.

## Repositories

| Repo | What |
|---|---|
| [Ryzentosh](https://github.com/ownback/Ryzentosh) | This control plane: roadmap, policies, compatibility matrix, agent system |
| Ryzentosh-EFI | Hand-maintained OpenCore EFI for the reference machine (identity placeholders only) |
| Ryzentosh-dGPU | RX 7900 XTX (Navi 31) graphics stack: display, acceleration, Metal, GL, Vulkan, media |
| Ryzentosh-iGPU | Raphael integrated GPU (feasibility first) |
| Ryzentosh-CPU | Hypervisor.framework on AMD-V, CPU power management, topology, sensors |
| Ryzentosh-WIRELESS | MediaTek RZ616 / MT7922 Wi-Fi and Bluetooth |
| Ryzentosh-AIR | AWDL, AirDrop, Handoff, Continuity |
| Ryzentosh-PLATFORM | Audio, USB, Ethernet, NVMe, sensors, ACPI |
| Ryzentosh-POST | Post-install app: installer, updater, diagnostics, rollback |

Repos are created as their work starts. See [the roadmap](docs/LLMs/ROADMAP.md) and [status](docs/Humans/STATUS.md).

## Reference machine

AMD Ryzen 9 7900X3D · AMD Radeon RX 7900 XTX (XFX) · ASUS ROG STRIX B650E-I Gaming WiFi · 48 GB DDR5-6000 ·
Corsair MP700 Pro · LG UltraGear OLED 27" 1440p 240 Hz. Details: [docs/Hardware](docs/Hardware/).

## Contributing

Hardware reports from other RX 7900 XTX owners are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md). AI agents: read [AGENTS.md](AGENTS.md).

## License

Control-plane content is BSD-3-Clause. Each component repo states its own license (some wireless components are GPL-2.0).
