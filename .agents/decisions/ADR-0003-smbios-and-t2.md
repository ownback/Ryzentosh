# ADR-0003: SMBIOS model and T2 dependence

Status: **proposed** (seed by the Set-Up Agent Helper, 2026-11-27). Owner: SMBIOS may change. The Root Orchestrator assigns the open research to a reverse-engineer and a web-researcher.

## Facts
- Today: `MacPro7,1`. The private identity lives in `.private/smbios.json` and `tools/efi-stage` inserts it. The public repo has placeholders only.
- macOS 26 Tahoe is the last release for Intel Macs. Every Tahoe-supported Intel model (MacPro7,1, iMac20,x, MacBookPro16,x and the four-port MacBookPro 13" 2020) has a T2. *(Verify the list against Apple's Tahoe compatibility page.)* So every usable SMBIOS claims a T2 that this machine doesn't have.
- What the T2 does on a real Mac: Secure Enclave (Touch ID, Apple Pay, FileVault key wrapping), secure boot, the SSD controller, HEVC/H.264 encode, the audio controller, the FaceTime camera ISP, and HDR/FairPlay-related key handling on some paths. Missing T2 services have to be *absent cleanly*, the way a Mac without that feature behaves. They must never be faked.

## Questions (each one becomes a research brief)
1. Which Tahoe code paths branch on the board-id/model, as opposed to on hardware present (IORegistry match)? Examples: GPU policy (`AppleGraphicsDevicePolicy` / AGDP board-id config), power management (`X86PlatformPlugin` frequency vectors), audio, the Displays pane, and Sidecar/AirPlay eligibility.
2. Which features *require* a T2, and fail or hide when none is present? Examples: Apple TV app 4K/HDR, FairPlay hardware decode, Continuity Camera, and HEVC encode in VideoToolbox (the T2 encoder vs the AMD VCN encoder).
3. Which model gives the best parity for a desktop with one external display, a discrete AMD GPU and no internal panel? MacPro7,1 (AMD GPUs native, multi-GPU, no built-in display) is the leading candidate. iMac20,x expects an internal panel and a Navi 1x GPU.

## Decision (proposed)
Keep **MacPro7,1** until the research above shows a concrete parity gain from another model. Any change is its own EFI PR (one change at a time), with a regression boot. Missing T2 features are documented in `docs/Hardware/COMPATIBILITY_MATRIX.md` as "absent, like a Mac without T2 hardware". They're never emulated with fake devices.
