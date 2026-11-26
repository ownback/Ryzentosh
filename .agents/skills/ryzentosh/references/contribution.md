# Contribution model (adapted from pingdotgg/t3code)

- Bug reports go in issues, using the templates. **Hardware reports** use the hardware-report template: GPU subsystem ID + VBIOS, board + BIOS, monitor EDID, macOS build, OpenCore version and a sanitized boot report.
- Ideas and questions go in GitHub Discussions.
- Small, focused PRs are preferred. Large changes (new component, new interface, security change) need an issue or ADR first.
- PRs are auto-labelled `size:XS…XL`. A first-time contributor's PR carries `vouch:unvouched` until a maintainer adds them to `.github/VOUCHED.td`. Unvouched PRs get review but are not merged until vouched.
- External AI agents follow `AGENTS.md` in each repo, which carries the same rules as this skill (parity, no workarounds, licensing, privacy).
- Evidence beats opinion: a PR claiming a fix attaches a test or boot report from real hardware.
