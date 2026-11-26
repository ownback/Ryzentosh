# Contributing to Ryzentosh

Thanks for helping. The project is developed mostly by AI agents, and outside humans and agents are welcome.

- **Bugs:** open an issue with the bug template. For anything hardware-related, use the **hardware report** template: GPU subsystem ID and VBIOS version, board and BIOS, monitor EDID (or model), macOS build, OpenCore version, and a sanitized boot report (`tools/inventory.py` output, never your serials).
- **Ideas and questions:** GitHub Discussions.
- **Pull requests:** small and focused. Larger changes (new component, new interface, security change) need an issue or ADR first. Every PR states its parity target ("a real Mac does X"), its evidence, and its provenance for third-party code.
- **Vouching:** PRs are labelled by size. A first-time contributor's PR is labelled `vouch:unvouched` until a maintainer adds them to `.github/VOUCHED.td`. Review happens either way. Merging waits for vouching.
- **AI agents:** follow [AGENTS.md](AGENTS.md).
- **Never include** serial numbers, SMBIOS identity (MLB, ROM, UUID), MAC addresses, Apple ID or Wi-Fi credentials.
