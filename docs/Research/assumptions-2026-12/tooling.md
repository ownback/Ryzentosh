# Tooling scout (issue #17), 2026-12-07

Read-only survey. Nothing installed or run. Evidence tags: [D] documented, [S] source (repo@commit:path), [C] community, [I] inferred.
Stars/pushes via `gh api repos/OWNER/REPO` on 2026-12-07.

## Current state (what we already have)

- Installed Claude plugins (user scope): `clangd-lsp`, `pr-review-toolkit`, `security-guidance`, `swift-lsp` from `claude-plugins-official` @ 669039194 [installed_plugins.json]. No user-level MCP servers in `~/.claude.json` beyond what T3 injects. REA is a skill at `~/.claude/skills/reverse-engineer-anything` (v63, 263 tools); its MCP is registered outside `~/.claude.json` as the plugin/setup-owned `rea` server.
- ADR-0002 (accepted 2026-11-27): codebase-memory-mcp, REA 6.10.1 + Ghidra 12.2 + JDK 25, KDK 25G241, `gh` instead of GitHub MCP, "no dependable Apple-docs MCP", Context7/XcodeBuildMCP/GitHub MCP rejected as redundant.
- What REA already covers [D: REA skill refs `native-and-artifacts.md`, `runtime-observation.md`]: Ghidra and IDA providers (decompile, xrefs, rename), Rizin, `inspect_macho`, `inspect_signature`, `inspect_binary_hardening`, `trace_dylib_resolution`, `observe_native_calls` (launches a NEW process under LLDB on macOS, never attaches), Frida sessions, GDB/Rizin debug sessions (Linux-only persistent debuggers). Gaps I could see: no kernelcache/KC fileset or dyld shared cache extraction, no IOKit C++ class/vtable dump, no KDK CTF type dump, no kernel-version diff, no attach-to-kernel (KDP) debugging.
- Consequence: every generic Ghidra/IDA/radare2/Binja MCP below mostly duplicates REA. The real gaps are Apple-firmware-specific (ipsw) and kernel debugging (LLDB).

## Ranked shortlist

Install commands are for the Orchestrator to run, not workers.

### 1. ipsw CLI + its bundled Claude skill (blacktop/ipsw) — fit HIGH, fills a real REA gap
- **Status: installed 2026-12-07 by the Orchestrator** (checksum-verified release v3.1.752, v3.1.759 skipped as < 1 day old; skill at user level `~/.claude/skills/ipsw`). Smoke test: `macho info` works on the 25G241 KDK kernel; `kernel cpp` returns nothing on a bare kernel (needs a KC fileset).
- What: Apple firmware Swiss Army knife. The skill (v2.2.0, matches ipsw 3.1.752/3.1.759) documents `ipsw kernel kexts|cpp|extract|ctfdump|symbolicate|syscall|mach|mig`, `ipsw kernel kexts --diff OLD NEW`, `ipsw macho disass KC --fileset-entry <bundle-id>`, `ipsw dyld info|a2s|symaddr|disass|xref`, `ipsw ent`, `ipsw sb`, `ipsw diff`, class-dump (`references/class-dump.md`) [S: blacktop/ipsw@206dfd8:skills/ipsw/SKILL.md, references/kernel.md, dyld.md, diffing.md, class-dump.md].
- Why for us: `ipsw kernel cpp KC --class X --methods --inheritance` dumps IOKit class sizes and vtable slots from a fileset KC; `ipsw kernel ctfdump KDK-kernel` emits kernel types as C; `kexts --diff` is the macOS 26.x point-release diff we need for AMD kext churn. Covers jtool2/class-dump/DSC-extractor needs in one MIT binary.
- Maintainer blacktop (Blacktop, long-running single maintainer, 4042 stars). Licence MIT. Last push 2026-12-07 (v3.1.759 same day). Go binary, no runtime deps. Release assets include linux_x86_64 `.tar.gz`, `.deb`, `.rpm`, `.pkg.tar.zst` and macOS x86_64/arm64, each with SBOM [D: GitHub release v3.1.759].
- Network: download/remote commands fetch from Apple CDNs (`--remote`); `ipsw kernel`/`macho`/`dyld` on local files are offline. No MCP server, no listener (a tree search of master found no `mcp` path). `idev` commands need USB devices; ignore. There is an `ipswd` daemon (separate release asset); do not run it.
- Exec: the skill is Markdown; ipsw itself does not shell out for analysis. The skill tells the agent to call the CLI via Bash (already permitted).
- Secrets: none required. App Store/TestFlight download commands take Apple credentials; avoid, not needed (`references/apps.md`).
- Supply chain: single maintainer, but signed GoReleaser releases with SBOMs; repo has an AI policy (AI_POLICY.md) that governs contributions, not use. Pin by release tag and verify checksum like Ghidra.
- Caveat [I, still open]: macOS Intel has no IPSW; the x86_64 kernel collection comes from the bench Mac (`/System/Library/KernelCollections/*.kc`) or the KDK, not from `ipsw extract`. Whether `ipsw kernel cpp/kexts` parse an x86_64 `BootKernelExtensions.kc` / KDK `kernel` needs a 5 minute test on a copy of the file. The tool is arm64-first (examples are iPhone/arm64e). Test before relying on it.
- Install (Orchestrator):
  1. CLI on Linux control plane: download `ipsw_3.1.759_linux_x86_64.tar.gz` (or `.pkg.tar.zst`) from https://github.com/blacktop/ipsw/releases/tag/v3.1.759, verify against the release checksums, `pacman -U` or unpack to `~/.local/opt/ipsw`. On the bench Mac: `ipsw_3.1.759_macOS_x86_64.tar.gz` (MacPorts has no recipe known to me; Homebrew refuses Intel per ADR-0002).
  2. Skill (preferred, offline from the binary): `ipsw skill install --agent claude` (writes `~/.claude/skills/ipsw`; or `--local` for one project). Re-run after upgrades.
  3. Alternative as a plugin: `claude plugin marketplace add blacktop/ipsw` then `claude plugin install ipsw@ipsw` [S: .claude-plugin/marketplace.json, plugin source `./skills`]. Avoid `npx skills add blacktop/ipsw --skill ipsw` (unpinned npx).
- Duplicates REA? Partly overlaps `inspect_macho`; the kernelcache/KC/DSC/KDK-type parts are new.

### 2. LLDB's own MCP server (`lldb-mcp`, LLVM) — fit HIGH for kext/kernel debug, availability UNVERIFIED
- What: stdio MCP binary shipped with LLDB; tools `session_create`, `command` (any LLDB command), `sessions_list`, `session_close`. Can also attach to a running LLDB that ran `protocol-server start MCP` (loopback TCP or Unix socket by default) [D: llvm-project main `lldb/docs/use/mcp.md`].
- Why for us: remote kernel debugging with `kdp-remote`/KDK dSYMs and kext symbolication through the real debugger, which REA does not do (REA's LLDB use is launch-only). Also lets an agent drive an LLDB session the owner already has open.
- Maintainer: LLVM project (Apache-2.0 with LLVM exception). Runtime: part of the LLDB build. Footprint: nothing extra if present.
- Availability [C/I, unconfirmed]: a community page says a standalone `xcrun lldb-mcp` exists only in Xcode 27; Xcode 26.x has a community backport PR (llvm/llvm-project#160619, Python) [WebSearch result, unverified]. Our bench Mac has Xcode 26.5, so the binary is probably absent; `protocol-server start MCP` inside LLDB 26.5 may or may not exist. Check first on the bench Mac (read-only): `xcrun --find lldb-mcp; lldb -b -o 'protocol-server get MCP'`. If absent, fall back to plain `ssh bench lldb -b -s script` through Bash.
- Security: `command` is unrestricted. LLDB can run `platform shell`, `script` (Python), write memory/registers, and attach to or kill any process the user can reach. Run it only on the bench Mac, not on the control plane. Listener is loopback by default; never pass a non-loopback `listen://`. Sessions start async; the docs note a `script lldb.debugger.SetAsync(False)` workaround.
- Install (Orchestrator, only after the check above passes), stdio tunnelled over SSH from Linux: `claude mcp add --scope project lldb-bench -- ssh -T BENCH-HOST /path/to/lldb-mcp` (`BENCH-HOST` from `~/.ssh/config`). SSH-stdio is [I]; the doc only shows a local stdio example.
- Duplicates REA? No for kernel/KDP and attach; yes for plain process breakpoints (REA `observe_native_calls`).

### 3. blacktop/ida-mcp-rs — fit HIGH only if an IDA Pro licence exists, otherwise skip
- What: headless IDA (idalib) MCP in Rust, built for Apple targets: universal Mach-O slice selection, dSYM/DWARF loading, dyld_shared_cache module loading in one call; 28-tool `--profile=lean` [D: README]. MIT, 920 stars, pushed 2026-12-03, maintainer blacktop (same as ipsw). Needs IDA 9.2 to 9.5 with idalib (commercial). Install via `brew install blacktop/tap/ida-mcp` (Linux Homebrew) or a release binary or Nix.
- ADR-0002 says IDA is not needed and no licence is mentioned anywhere, so this is a "ask the owner" item. REA already has an `ida` provider, so the extra value is Apple-slice ergonomics and speed.
- Security: native binary, stdio; IDA executes arbitrary IDAPython only if a scripting tool is exposed (not verified in the lean profile). Local only.
- Install (if licensed): `claude mcp add ida -- ida-mcp --profile=lean` (flags per README; verify with `--help`).

### 4. clearbluejar/pyghidra-mcp 0.3.0 — fit MED, headless Ghidra on Linux with a persistent multi-binary project
- What: Python CLI MCP over PyGhidra. Tools are a fixed curated list: decompile, search symbols/code/strings, imports/exports, xrefs, disassemble, callgraph, rename/retype/comment, save, `import_binary`, `delete_project_binary` [S: clearbluejar/pyghidra-mcp@1f0cb51:src/pyghidra_mcp/server.py:121-141]. No eval or script tool. ChromaDB gives semantic search across every binary in a project, handy for "all AMD kexts in one project".
- Apache-2.0, 474 stars, pushed 2026-11-24, single maintainer. Runtime: Python 3.10+, Ghidra install (we have 12.2 + JDK 25; ReVa notes Ghidra 12.2 needs Java 25 [D]), pyghidra, chromadb (heavy dep tree, may download an embedding model on first use: unverified, treat as outbound network).
- Network: default transport stdio; HTTP mode default host 127.0.0.1:8000 [S: server.py:279-284]. Secrets: none.
- Supply chain: pulls ~10 PyPI deps incl. `chromadb`, `ghidrecomp`; pin versions in a lockfile, do not use bare `uvx`.
- Install: `claude mcp add pyghidra -e GHIDRA_INSTALL_DIR=$GHIDRA_INSTALL_DIR -- uvx --from 'pyghidra-mcp==0.3.0' pyghidra-mcp` (verify 0.3.0 exists on PyPI first). Use stdio, do not pass `--transport http`.
- Duplicates REA's Ghidra provider; keep only if REA's session model proves awkward for many-binary cross-search. Low priority.

### 5. github/github-mcp-server (official) — fit LOW-MED, already rejected by ADR; keep rejected
- MIT, 35054 stars, pushed 2026-12-07, GitHub. Remote hosted or Docker; token via `GITHUB_PERSONAL_ACCESS_TOKEN` (env, ends up in `~/.claude.json`), or OAuth for remote [D: README]. `gh` plus the T3 `mcp__t3-code__*` PR/issue tools already do the job. Official Claude plugin `github@claude-plugins-official` exists (`external_plugins/github`). Only revisit if we need code search across orgs with higher rate limits than `gh search code`.
- If ever wanted: `claude plugin install github@claude-plugins-official` and scope the token to read-only fine-grained.

### 6. cellebrite-labs/ghidra-rpc, OwenPawl/cerberus-re-skill (Ghidra + LLDB + Frida Apple workbench) — fit LOW-MED, read as patterns
- cerberus-re: Apache-2.0, 224 stars, pushed 2026-08-30 (3 months idle), Python CLI, Apple-focused loop (Ghidra export, LLDB trace, Frida, XPC graphs) with evidence reports; recommends companion `long-run-agent`. Its installer script (`scripts/install_dependencies.py --execute`) creates a venv and installs Frida; do NOT run. Overlaps REA almost entirely. Mine its report/evidence formats if useful. Not recommended to install.

## Rejected (with reasons)

| Candidate | Why rejected |
|---|---|
| LaurieWired/GhidraMCP (12.2k stars, Apache-2.0, pushed 2026-10-10) | Needs the Ghidra GUI plugin and a Python bridge; the plugin's HTTP server binds loopback only [S: LaurieWired/GhidraMCP@1e98025:extension/.../http/BackendHttpServer.java: `InetAddress.getLoopbackAddress()`, ALLOWED_HOSTS] so security is fine, but GUI-only means no headless Linux use, and REA already drives Ghidra. Duplicate. |
| mrexodia/ida-pro-mcp (13.7k, MIT) | IDA GUI plugin HTTP server; exposes `py_eval` (`@unsafe`-gated) and 22 `@unsafe` debugger tools; can be bound `0.0.0.0` (code handles that case) [S: ida-pro-mcp@HEAD:src/ida_pro_mcp/ida_mcp/api_python.py:113-190, http.py:104-213]. Needs IDA. REA has an IDA provider. |
| HexRaysSA/ida-mcp (official, MIT, 1.7k) | Good if IDA 9.4+ is licensed; installs via `uvx ida-hcli mcp install` (unpinned remote install script, installs GUI plugin and agent plugins). Prefer ida-mcp-rs for Apple ergonomics. Same IDA-licence gate. |
| bethington/ghidra-mcp (6.4k, 200+ tools) | Huge tool surface (bundled convention enforcement, batch ops), single maintainer, GUI plugin plus headless; not audited; REA covers Ghidra. Watch only. |
| mrphrazer/ghidra-headless-mcp (200 stars, GPL-2.0, 212 tools) | README says "100% vibe coded"; exposes `ghidra.eval/call/script` arbitrary execution by design; GPL-2.0 (fine as a tool, copying code is not). Duplicate of REA/pyghidra-mcp. |
| cyberkaida/reverse-engineering-assistant "ReVa" (1.0k, Apache-2.0) | Solid and supports Ghidra 12.x headless (`mcp-reva`), but GUI mode listens on port 8080 and it duplicates REA's Ghidra provider. Reasonable fallback if REA's Ghidra provider breaks. |
| fosdickio/binary_ninja_mcp (495, GPL-3.0), mrphrazer/binary-ninja-headless-mcp | Binary Ninja is commercial and unlicensed here; ADR says Hopper/IDA not needed. |
| radareorg/radare2-mcp (395, MIT, r2pm install) | Stdio, has readonly (`-R`) and sandbox modes [D: README], but kernelcache/KC support in r2 is weak and Rizin is already in REA. Duplicate. |
| LLDB/GDB third-party MCPs (stass/lldb-mcp 114 stars, last push 2025-03; FYTJ, etc.) | Stale or tiny, unrestricted command execution, superseded by LLVM's native `lldb-mcp`. GDB MCPs irrelevant to macOS kexts (REA has GDB for Linux). |
| Hopper MCPs (MxIris HopperMCP 163 stars, last push 2025-04-13; others <5) | Stale or hobby; Hopper unlicensed; ADR says not needed. |
| SSH MCPs (classfang/ssh-mcp-server 1.1k, slepp, overklassniy, etc.) | Duplicates `ssh` through Bash which the hooks already police; classfang takes `--password` as a CLI arg in the MCP config (secret in `~/.claude.json` and process list); arbitrary remote exec through a tool the guard hooks (`guard_paths.py`, EFI safety) cannot see. Reject. |
| Serial MCPs (es617/serial-mcp-server 30, qarnet/serial-mcp 22, ser2mcp 7) | No serial console is part of the bench setup (per `bench` constraints in memory); tiny projects. Watch only if a UART/debug header gets used. |
| RenderDoc MCPs (JiaboLi 397 stars, Linkingooo 190) | RenderDoc does not capture Metal; irrelevant to a Metal-on-AMD driver on macOS. Vulkan is a research track only. |
| Apple docs MCPs: kimsungwhee/apple-docs-mcp (1394 stars, MIT, last push 2026-03-17), Averyy/apple-dev-docs "xdocs" (30 stars, hosted at `xdocs.dev`) | Cover SwiftUI/UIKit-level docs; IOKit/DriverKit coverage is thin and the legacy IOKit docs are archived. kimsungwhee is 9 months stale, uses unpinned `npx -y ...@latest`. xdocs is a third-party hosted endpoint that sees every query. ADR-0002's stance stands: use the KDK/headers plus web-researcher. |
| context7 (`context7@claude-plugins-official`, hosted by Upstash) | Library docs; our subjects are xnu/IOKit/AMD kexts, not npm/PyPI APIs. Queries go to a third party. Already rejected in ADR-0002. |
| amd-skills (official marketplace) | Ryzen AI / LLM serving skills, nothing for kexts. |
| Official marketplace general plugins (`code-review`, `feature-dev`, `hookify`, `plugin-dev`, `superpowers`) | Not hardware/RE; we already have pr-review-toolkit plus a model-separated `reviewer` subagent and a project hook layer. `superpowers` (obra) would add process opinions that conflict with the `/ryzentosh` skill and roles. |
| Hardware MCPs for ACPI/PCI/USB/IOKit/`log show`/kmutil/KDK | Searched GitHub by topic and keywords (acpi, iasl, ioreg, kext, unified log, xnu, hackintosh, linux kernel source, elixir/bootlin, datasheet PDF): no maintained MCP found. Do these with CLIs over SSH (`ioreg`, `log show`, `kmutil`, `iasl`, `lspci`), optionally wrapped in a checked-in script or skill. |

## Watch list

| Item | Why watch | Trigger to revisit |
|---|---|---|
| lldb-mcp in Xcode 27 / LLVM 22 | Possible native kernel/kext debugging path. | Bench Mac gets Xcode 27, or `lldb -b -o 'protocol-server get MCP'` works on 26.5. |
| ipsw x86_64 kernel/KC parsing | Needed for #1 to be fully useful on an Intel macOS KC. | Result of the 5-minute test above. |
| Hex-Rays IDA MCP and blacktop/ida-mcp-rs | Best Apple-aware RE if IDA gets licensed. | Owner buys or already has IDA 9.4+. |
| REA updates (morluto/rea, skill v63) | May absorb lldb attach, kernelcache, DSC support. | Check release notes at each upgrade; delete overlapping tools from our plan if so. |
| kimsungwhee/apple-docs-mcp | Maintenance gap since 2026-03. | New release plus IOKit/DriverKit coverage. |
| bethington/ghidra-mcp, cyberkaida ReVa | Large Ghidra MCPs, could outgrow REA's Ghidra provider. | REA's Ghidra provider fails on kext or KC fileset input. |
| zhuyansen/awesome-ai-reverse-engineering (179 stars, updated 2026-12-06) | Curated 74-MCP index, tracks new RE MCPs and "security" ratings from a third party (treat ratings as untrusted). | Quarterly skim. |
| OwenPawl/cerberus-re-skill + long-run-agent | Evidence-report patterns for Apple RE. | If we want durable run-artifact formats for RE Leads. |

## New upstreams looked at (no clones; read via `gh api` and raw.githubusercontent.com)

| Repo | SPDX | ai_use | reuse | cloned | commit |
|---|---|---|---|---|---|
| blacktop/ipsw | MIT | allowed (no prohibition; AI_POLICY.md covers contributions) | copy ok (MIT), use as tool | no | 206dfd8 |
| clearbluejar/pyghidra-mcp | Apache-2.0 | allowed | tool only | no | 1f0cb51 |
| LaurieWired/GhidraMCP | Apache-2.0 | allowed | study | no | 1e98025 |
| mrexodia/ida-pro-mcp | MIT | allowed | study | no | HEAD 2026-12-02 |
| HexRaysSA/ida-mcp | MIT | allowed | study | no | HEAD |
| blacktop/ida-mcp-rs | MIT | allowed | tool only | no | a6a9b55 |
| mrphrazer/ghidra-headless-mcp | GPL-2.0 | unclear | study-only | no | 307b461 |
| OwenPawl/cerberus-re-skill | Apache-2.0 | allowed | study | no | 3116c94 |
| cyberkaida/reverse-engineering-assistant | Apache-2.0 | allowed | study | no | HEAD |
| radareorg/radare2-mcp | MIT | allowed | study | no | HEAD |
| github/github-mcp-server | MIT | allowed | tool | no | HEAD |
| llvm/llvm-project (lldb/docs/use/mcp.md only) | Apache-2.0 w/ LLVM exc. | allowed | doc read only | no | main 2026-12-07 |

## Blocked sources / not done

- registry.modelcontextprotocol.io, mcp.so, smithery.ai, glama.ai were not queried (GitHub search plus the awesome-list index used instead); the GitHub topic searches may miss servers not tagged. No MCP found for the ACPI/PCI/USB/IOKit/log categories either way.
- Did not execute or install anything, including `lldb-mcp`, so its presence in Xcode 26.5 and ipsw's handling of an x86_64 macOS KC are untested.
- PyPI pin versions (pyghidra-mcp 0.3.0) were taken from `pyproject.toml` at HEAD, not from PyPI.
