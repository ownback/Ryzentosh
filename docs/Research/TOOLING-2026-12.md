# Tooling scout, December 2026 (issue #17, part 2)

This scout looked for MCP servers, Claude Code skills, plugins and agents that would help agents build macOS drivers for AMD hardware. Detail, with commits and file:line evidence for every claim, is in [assumptions-2026-12/tooling.md](assumptions-2026-12/tooling.md).

**Rules:** this was a read-only survey. Workers installed and ran nothing; installs are the Orchestrator's job. Stars and last-push dates come from the GitHub API on 2026-12-07.

## What we already have, and the gap

- **Installed today:**
  - REA (skill v63, 263 tools: Ghidra/IDA/Rizin providers, Mach-O and signature inspection, Frida, GDB, an LLDB launch-observe tool).
  - codebase-memory-mcp.
  - `gh`.
  - The T3 PR, issue and preview tools.
  - User plugins `clangd-lsp`, `pr-review-toolkit`, `security-guidance` and `swift-lsp` from `claude-plugins-official`.
  - ADR-0002 (accepted 2026-11-27) covers all of this.
- **Gap, Apple-firmware side:** nothing handles the kernelcache, KC fileset or dyld shared cache, dumps IOKit C++ classes and vtables, dumps KDK CTF types, or diffs kexts between macOS builds.
- **Gap, kernel debugging:** nothing attaches to the kernel over KDP.
- **Consequence:** every generic Ghidra, IDA, radare2 or Binary Ninja MCP mostly duplicates REA.

## Ranked shortlist

| # | Tool | Fit | Status / install (Orchestrator) | Security notes |
|---|---|---|---|---|
| 1 | **[blacktop/ipsw](https://github.com/blacktop/ipsw)** CLI + its Claude skill (MIT, ~4.0k★, release v3.1.759 2026-12-07, single long-running maintainer, GoReleaser releases with SBOMs) | **High.** `ipsw kernel cpp` (IOKit class/vtable dumps), `kernel ctfdump` (KDK types as C), `kernel kexts --diff` (point-release diffs), `macho disass --fileset-entry`, `dyld` tools, class-dump, entitlements | ✅ **Installed 2026-12-07 by the Orchestrator:** the checksum-verified release **v3.1.752** (v3.1.759 skipped as < 1 day old) plus the skill at user level, `~/.claude/skills/ipsw`. Smoke test: `macho info` works on the 25G241 KDK kernel; `kernel cpp` returns nothing on a bare kernel (it needs a KC fileset; still to try on a copy of the bench's `BootKernelExtensions.kc`). | Local file commands are offline. `--remote` and download commands fetch from Apple CDNs. No MCP, no listener. Don't run the separate `ipswd` daemon. App Store download commands take Apple credentials: never use them. Pin by tag and checksum. |
| 2 | **LLDB's own MCP server, `lldb-mcp`** (LLVM, Apache-2.0 with LLVM exception) | **High** for kext/kernel debugging (`kdp-remote` with KDK symbols); REA can't attach | **Check availability first on the bench (read-only):** `xcrun --find lldb-mcp; lldb -b -o 'protocol-server get MCP'`. A community note says it ships only from Xcode 27; the bench has Xcode 26.5 (unverified). If present: `claude mcp add --scope project lldb-bench -- ssh -T <bench-host> <path>/lldb-mcp` (SSH stdio is our inference, not documented) | Its `command` tool is unrestricted (`platform shell`, `script`, memory writes). Bench Mac only, never the control plane. Loopback listener by default; never pass a non-loopback `listen://`. |
| 3 | **[blacktop/ida-mcp-rs](https://github.com/blacktop/ida-mcp-rs)** (MIT, 920★, pushed 2026-12-03) | High **only if an IDA Pro 9.2–9.5 licence exists**: Apple-aware (universal slice choice, DSC module loading, dSYM) | **Owner question:** is there an IDA licence? ADR-0002 says IDA isn't needed. If yes: `claude mcp add ida -- ida-mcp --profile=lean` (check flags with `--help`) | Stdio, local only. Check whether the lean profile exposes IDAPython eval before enabling it. |
| 4 | **[clearbluejar/pyghidra-mcp](https://github.com/clearbluejar/pyghidra-mcp)** 0.3.0 (Apache-2.0, 474★, pushed 2026-11-24) | Medium: headless Ghidra with one persistent multi-binary project and semantic search across every binary in it (e.g. all AMD kexts) | Optional, only if REA's Ghidra provider proves awkward for cross-binary search. `claude mcp add pyghidra -e GHIDRA_INSTALL_DIR=… -- uvx --from 'pyghidra-mcp==0.3.0' pyghidra-mcp` (check the PyPI version first; stdio only) | Fixed tool list, no eval or script tool. HTTP mode binds 127.0.0.1. About 10 PyPI dependencies including chromadb, which may download an embedding model, so treat it as outbound network. Pin with a lockfile; no bare `uvx`. |
| 5 | **`github@claude-plugins-official`** / github/github-mcp-server (MIT) | Low–medium | Keep rejected (ADR-0002). Revisit only if `gh search code` rate limits block research. Token: read-only, fine-grained | The PAT sits in `~/.claude.json` via env. |

Read for patterns, not to install: [OwenPawl/cerberus-re-skill](https://github.com/OwenPawl/cerberus-re-skill) (Apache-2.0; evidence-report format for Apple RE; its installer pulls Frida, so don't run it).

## Rejected

| Candidate | Reason |
|---|---|
| LaurieWired/GhidraMCP (12.2k★) | GUI plugin only (its HTTP bridge binds loopback, so it's safe enough); no headless Linux use; duplicates REA. |
| mrexodia/ida-pro-mcp (13.7k★), HexRaysSA/ida-mcp | Need IDA. ida-pro-mcp exposes `py_eval` and debugger tools and can bind 0.0.0.0. Hex-Rays installs through an unpinned `uvx ida-hcli`. If IDA is ever licensed, prefer #3. |
| bethington/ghidra-mcp, mrphrazer/ghidra-headless-mcp, cyberkaida ReVa | 200+ tool surfaces, `eval`/`script` by design ("100 % vibe coded", GPL-2.0), ReVa's GUI listens on :8080. All duplicate REA. ReVa is the fallback if REA's Ghidra provider breaks. |
| Binary Ninja MCPs, Hopper MCPs | Commercial tools we don't license; Hopper MCPs are stale. |
| radareorg/radare2-mcp | Weak kernelcache/KC support; Rizin is already in REA. |
| Third-party LLDB/GDB MCPs | Stale or tiny, unrestricted exec; superseded by `lldb-mcp`. |
| SSH MCPs (classfang/ssh-mcp-server and others) | `--password` as a CLI argument (the secret lands in config and the process list); remote exec the guard hooks (`guard_paths.py`, EFI safety) can't see. `ssh` through Bash is already policed. |
| Serial MCPs (es617, qarnet, sbrunner-atx) | No serial console in the bench setup; tiny projects. |
| RenderDoc MCPs | RenderDoc doesn't capture Metal. |
| Apple-docs MCPs (kimsungwhee/apple-docs-mcp, xdocs.dev, BingoWon/apple-rag-mcp) | SwiftUI/UIKit-level docs, thin IOKit/DriverKit coverage. kimsungwhee is 9 months stale with unpinned `npx @latest`. The other two are hosted, so every query goes to a third party. ADR-0002 stands. |
| context7 | Library docs; queries go to Upstash. Already rejected in ADR-0002. |
| amd-skills, official general plugins (`feature-dev`, `hookify`, `superpowers` …) | Nothing for kexts. `superpowers` brings process rules that conflict with `/ryzentosh`. |
| 0xmortuex/acpi-mcp (registry) | 0★, two months old; `iasl`/`acpidump` through Bash already do this. |
| ACPI/PCI/USB/ioreg/`log show`/kmutil/kernel-source MCPs | None maintained exists. Use the CLIs over SSH (`ioreg`, `log show`, `kmutil`, `iasl`, `lspci`), wrapped in checked-in scripts if needed. |

## Watch list

- `lldb-mcp` once the bench gets Xcode 27, or if `protocol-server` works on 26.5.
- ipsw on an x86_64 KC fileset: a 5-minute test on a copy of `BootKernelExtensions.kc`.
- An IDA licence would bring in #3 or the Hex-Rays MCP.
- REA releases: they may absorb kernelcache, DSC and LLDB attach. Drop overlapping tools then.
- johnzfitch/pyghidra-lite (registry; Mach-O/ObjC focus, no licence file).
- zhuyansen/awesome-ai-reverse-engineering, a curated RE-MCP index: skim quarterly, and treat its "security" ratings as untrusted.

## Where we looked

- GitHub search: topics `mcp-server`, `ghidra`, `ida-pro`, plus keyword searches.
- modelcontextprotocol/servers and the awesome-mcp-servers lists.
- `claude-plugins-official` and the blacktop/ipsw marketplace manifest.
- The official MCP registry API (`registry.modelcontextprotocol.io/v0/servers?search=…` for ghidra, ida, binja, radare, lldb, macos, kernel, acpi, serial, ioreg, usb, pci, xnu, apple; the Lead's pass, 2026-12-07). Most hits are unrelated SaaS. Only the four candidates above were relevant.
- Not queried: mcp.so, smithery.ai, glama.ai.
- Reddit tooling threads: blocked by an HTTP 429 at sweep time (see [ASSUMPTIONS-2026-12.md](ASSUMPTIONS-2026-12.md), limits).
