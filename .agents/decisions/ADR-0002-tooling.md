# ADR-0002: Tooling (MCPs, plugins, packages)

Status: accepted (2026-11-27). Check everything with `tools/bootstrap.sh --check`.

## Decisions

| Need | Choice | Where | Why / alternatives |
|---|---|---|---|
| Code understanding (token saver) | **codebase-memory-mcp 0.12.1** (DeusData, MIT, single C binary, darwin-amd64 build, SHA-256 verified) | user MCP `codebase-memory` → `~/.local/opt/codebase-memory-mcp/`. Indexes in `~/.cache/codebase-memory-mcp`. Reindexed in the background after every `git commit` (PostToolUse hook `reindex.py`) | Respects .gitignore and is local-only (its "telemetry" strings are local process stats for its UI). Alternatives: colbymchenry/codegraph (anonymous telemetry on by default), sdsrss/code-graph-mcp. Big upstreams (Mesa, amdgpu) get indexed when cloned into `repositories/` |
| Reverse engineering | **REA 6.10.1** (already installed) + **Ghidra 12.2** (SHA-256 matches the GitHub release digest) + **JDK 25** (Ghidra 12.2 needs ≥25) | REA MCP env `GHIDRA_INSTALL_DIR`, `JAVA_HOME` in `~/.claude.json`. `rea doctor`: ghidra available | Hopper/IDA not needed. REA's other providers stay unconfigured |
| C/C++ intelligence | `clangd-lsp` plugin (user) + Xcode 26.5 clangd | already installed | |
| Reviews | `pr-review-toolkit`, `security-guidance` (official plugins, user scope) + our `reviewer` subagent (Fable) | user | Complements, not replaces, the independent-model review |
| Swift / Xcode (POST app) | `swift-lsp` (project scope, Ryzentosh-POST). The official `xcode` plugin needs the owner to accept its `xcrun agent` install command once | Ryzentosh-POST | Official `xcode` plugin preferred over third-party XcodeBuildMCP |
| GitHub | `gh` CLI (authenticated) | | The GitHub MCP isn't needed |
| Apple docs | `scout-web` for current public sources + mandatory `reverse-engineer` for Apple implementation behavior | | Public docs explain contracts; matching binaries/KDK establish observed implementation behavior |
| Packages | **MacPorts** (`tools/ports.txt`, groups: base, mesa) | `/opt/local` | Homebrew's installer refuses Intel Macs (Tier 3 since 2026-09) |
| Kernel Debug Kit | **KDK 25G241**, downloaded by the owner from developer.apple.com | `/Library/Developer/KDKs/KDK_26.7.1_25G241.kdk` | **Installed 2026-11-27** (owner; pkgs `com.apple.pkg.KDK.25G241` + `KDK_SDK.25G241`). x86_64 `kernel`, `kernel.development`, `kernel.kasan` + dSYMs; extensions include AMDRadeonX4000/X5000/X6000 (+HWServices, X6000Framebuffer), AMD9500/AMD10000Controller, AMDSupport, AMDFramebuffer, AMDRadeonServiceManager, IOAcceleratorFamily2, IOGPUFamily, AppleParavirtGPUIOGPUFamily, IOGraphicsFamily (+dSYM), IO80211Family. Apple-sourced only (Dortania's KdkSupportPkg mirror isn't used) |
| OpenCore validation | `ocvalidate` 1.0.8 | `tools/bin/` (gitignored) | |
| Owner pings | T3 `PushNotification`; `tools/ping` as a fallback | | owner decision |

## Not chosen
- Ultracode by default (see models.yaml).
- XcodeBuildMCP, GitHub MCP, Context7: redundant for now. Revisit per project if a Project Architect needs them.

## Dell host (Linux, 2026-12-09)

The control plane moved to the Dell on 2026-12-06. The table above is the Mac setup; on the Dell the same pinned versions are installed under `~/.local/opt/` and registered as user MCPs:
- **codebase-memory-mcp 0.12.1**, the `linux-amd64-portable` (static) build, checked against the release `checksums.txt`. The glibc `linux-amd64` build segfaults at start on this Arch system. MCP `codebase-memory`; `reindex.py` finds it at the same path.
- **Ghidra 12.2** (SHA-256 matches the GitHub release digest) with the system JDK 25.
- **REA 6.10.1** (`npm i -g rea-agents@6.10.1`; frida install scripts not allowed), registered via `rea setup --client claude_code` with `GHIDRA_INSTALL_DIR`/`JAVA_HOME`. `rea doctor`: Ghidra available.
- `clangd-lsp` uses `/usr/bin/clangd`. `swift-lsp` has no Swift toolchain on Linux; POST's Swift work runs on the bench Mac.
- Downloads go to `~/.cache/ryzentosh-dl/`, not the agent temp folder (`/tmp` is a small tmpfs).
