# RB-0003a: Where 25G241 branches on model/board-id

ADR: [ADR-0003](../../../.agents/decisions/ADR-0003-smbios-and-t2.md), question 1. Repo: Ryzentosh-EFI. Thread profile: `efi-config`. Ready now (read-only).

## Questions
1. Inventory every place on 25G241 that branches on `model`, `board-id` or `target-type` rather than on hardware present. Start with: AppleGraphicsDevicePolicy / AGDP board-id configs, X86PlatformPlugin frequency vectors, AppleGraphicsPowerManagement, AppleHDA/USB audio policies, AppleGVA/VideoToolbox codec policy plists, Displays pane features (HDR, refresh rates, reference modes), Sidecar/AirPlay-to-Mac/Universal Control eligibility lists, Continuity Camera, sleep/hibernate policy.
2. For each hit: the key, the value for MacPro7,1 and for the other Tahoe-supported Intel models, and what changes for the user.

## Method
Plist search under `/System/Library/Extensions` and the frameworks (`plutil`, `grep` for board-ids, which are public values), REA on the frameworks for reads of `IOPlatformExpertDevice` properties. Web research for public model-gating lists. No boot-config changes.

## Output
`Ryzentosh-EFI/docs/LLMs/re/RB-0003a-board-id-branching.md`: a table (component, key, MacPro7,1 value, alternatives, user-visible effect, evidence). No identity data from this machine (serials, system UUID, ROM, MLB).
