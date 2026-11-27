# ADR-0003: SMBIOS model and T2 services

Status: **accepted** for the T2 policy (owner confirmed the reworked text exactly, 2026-11-27: every T2 service that involves no cryptography is implemented for real; explicitly no Apple Pay, no Touch ID, no forged Secure Enclave or FairPlay identities). The model choice stays proposed until RB-0003a/c. Seeded by the Set-Up Agent Helper (2026-11-27). Reworked by the Root Orchestrator on 2026-11-27 after the owner's decision on T2 parity ("we must fake the T2"), which replaces the earlier "absent, never faked" policy. The SMBIOS model may change (owner).

## Facts
- Today: `MacPro7,1`. The private identity lives in `.private/smbios.json` and `tools/efi-stage` inserts it. The public repo has placeholders only.
- macOS 26 Tahoe is the last release for Intel Macs. Every Tahoe-supported Intel model (MacPro7,1, iMac20,x, MacBookPro16,x and the four-port MacBookPro 13" 2020) has a T2. *(RB-0003b verifies the list against Apple's compatibility page.)* So every usable SMBIOS claims a T2 that this machine doesn't have.
- What the T2 does on a real Mac: Secure Enclave (Touch ID, Apple Pay, FileVault key wrapping, keychain protection), Apple Secure Boot, the SSD controller, HEVC/H.264 encode, the audio controller, the FaceTime camera ISP, and key handling on some DRM paths.

## Decision: T2 policy (accepted, owner 2026-11-27)
The owner wants T2 parity. The parity rule applies service by service:

1. **Provide the service for real** wherever this hardware and our software can actually do the work, so macOS gets the same result it gets from a T2:
   - Apple Secure Boot through OpenCore `SecureBootModel` / ApECID (EFI).
   - HEVC/H.264 encode (and decode) on VCN 4 through VideoToolbox (dGPU, roadmap M4).
   - The audio path (USB audio `0b05:1a5c` in place of the T2 audio controller) and the storage path (NVMe in place of the T2 SSD controller), with the features a T2 Mac exposes (PLATFORM).
   - FileVault and other features whose non-T2 path macOS still supports, done the way macOS does them without a Secure Enclave (RB-0003f decides which exist on 25G241).
2. **Report the T2's presence in a form macOS accepts only where that involves no cryptographic identity**, and only for services from point 1 that actually work. Any presence signal must be truthful about what it backs. It must never make macOS route a DRM, payment or attestation flow into something that pretends to be a Secure Enclave.
3. **Never forge Apple-provisioned keys, certificates or attestation.** That covers the Secure Enclave identity, FairPlay key handling, Apple Pay, Touch ID pairing, and anything else that Apple's servers or Apple-signed code verify cryptographically. Faking those would be DRM or payment circumvention, and Ryzentosh doesn't do it. Those features are documented in `docs/Hardware/COMPATIBILITY_MATRIX.md` as "not available: needs Apple-provisioned T2 keys", with the behaviour macOS shows without them.

### Applications of the policy (Root Orchestrator, 2026-11-27, from RB-0003b / ownback/Ryzentosh-EFI#8)
- **SMC (VirtualSMC):** on T2 Macs the SMC lives inside the T2. An SMC implemented in software counts as a point-1 service **only if every key it serves is backed by real hardware state** (sensors, fans and power through its plugins such as SMCProcessorAMD) or is absent as on a Mac. Static or invented sensor values are defects.
- **Services under Apple class names:** a stand-in that publishes an Apple class name or answers an Apple protocol to steer an Apple consumer is a workaround, even when it only reports "not supported". Example: RyzentoshSSE publishing `AppleSSE` (ownback/Ryzentosh-PLATFORM#4). The fix goes to the source of the consumer's behaviour.
- **bridgeOS presence** (`BridgeOSHardwareModel` → `bridge-model` → `hw.target`, consumer SoftwareUpdateCoreSupport): **not reported.** No point-1 service needs it, and it would invite bridgeOS update payloads.
- **Apple Secure Boot:** Medium (`SecureBootModel` j160, no ApECID) is the target. It's blocked until AMFIPass, VermilionTrust, the custom SIP value and the unsigned auxiliary-KC kexts are gone (G-AMFI / G-Switchover / E4). **Full Security with `ApECID` is an owner decision**, asked when Medium works: it has Apple's server sign a personalization ticket for a self-chosen ECID, which sits close to the "no forged identities" line. The Orchestrator's recommendation is to stay at Medium.
- **FairPlay:** any step that needs Secure Enclave keys counts as "unavailable" (RB-0004d's stop condition). It is never worked around.

One research brief per service (`docs/Research/briefs/`): RB-0003d Secure Boot, RB-0003e presence reporting, RB-0003f Secure Enclave features (FileVault, Touch ID, Apple Pay, keychain), RB-0003g media encode/decode, RB-0003h audio and storage. RB-0003b is the survey that classifies every T2 service into points 1, 2 or 3 and checks what the live kexts (RyzentoshSSE and others) do today under the same three classes.

## Questions for the model choice (RB-0003a, RB-0003c)
1. Which Tahoe code paths branch on the board-id/model, as opposed to on hardware present (IORegistry match)? Examples: GPU policy (AGDP board-id config), power management (`X86PlatformPlugin` frequency vectors), audio, the Displays pane, Sidecar/AirPlay eligibility.
2. Which model gives the best parity for a desktop with one external display, a discrete AMD GPU and no internal panel? MacPro7,1 (AMD GPUs native, multi-GPU, no built-in display) is the leading candidate. iMac20,x expects an internal panel and a Navi 1x GPU.

## Decision: model (proposed)
Keep **MacPro7,1** until RB-0003a/c show a concrete parity gain from another model. Any change is its own EFI PR (one change at a time), with a regression boot.
