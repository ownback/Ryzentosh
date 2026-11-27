# RB-0003g: Media encode/decode that the T2 does on real Macs

ADR: ADR-0003 T2 policy, point 1. Repo: Ryzentosh-dGPU (roadmap M4). Queued until M2.

On T2 Macs, VideoToolbox can encode HEVC/H.264 on the T2 (and MacPro7,1 also on its AMD GPU and the Afterburner card). Ryzentosh provides this for real on VCN 4.

## Questions
1. On 25G241 with a MacPro7,1 SMBIOS, which encoder and decoder does VideoToolbox pick (T2 encoder, AMD via AppleGVA/`IOGVA*` properties, software), and from which IORegistry properties and board-id policies?
2. What would a Ryzentosh VCN 4 driver have to expose so VideoToolbox uses it for HEVC/H.264/AV1 decode and HEVC/H.264 encode, the same way it uses an AMD GPU on a real MacPro7,1?
3. Which part of this is the FairPlay-protected decode path? Requirements only (RB-0004d covers what FairPlay needs). Never a bypass.

Output: `Ryzentosh-dGPU/docs/LLMs/re/RB-0003g-media.md`.
