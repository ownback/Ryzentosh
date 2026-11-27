# RB-0003h: Audio and storage paths in place of the T2 controllers

ADR: ADR-0003 T2 policy, point 1. Repo: Ryzentosh-PLATFORM. Queued (roadmap M5).

## Questions
1. Audio: on T2 Macs the T2 hosts the audio controller (internal speakers, mics, "Hey Siri", headphone jack detection). MacPro7,1 also has it. What does 25G241 expect from it under a MacPro7,1 SMBIOS, and what does this machine's USB audio (`0b05:1a5c`, ALC4080) plus DP/HDMI audio give instead? Which features must work for parity (output/input selection, sample rates, jack sensing, the Sound pane), and which are absent hardware (no internal mic)?
2. Storage: on T2 Macs the internal SSD sits behind the T2 (encryption at rest, `AppleANS`-style NVMe). Here it's a plain NVMe (Phison E26, `1987:5026`). What does macOS do differently (TRIM, power states/APST, SMART, the Storage pane, encryption at rest), and what does parity need?

Output: `Ryzentosh-PLATFORM/docs/LLMs/re/RB-0003h-audio-storage.md`.
