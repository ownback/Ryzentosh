# Control-plane architecture

```
owner ── T3 push (PushNotification) ◀── Root Orchestrator (thread, cwd ~/Projects/Ryzentosh)
                                          │ t3_thread_launch / t3_thread_send / t3_thread_read
                    ┌─────────────────────┼──────────────────────────┐
             Project Lead (dGPU #n)   Project Lead (EFI #m)   Project Lead (...)
             cwd Ryzentosh-dGPU wt    cwd Ryzentosh-EFI wt
                    │ Agent tool (.claude/agents/*)
          cartographer · researcher · reverse-engineer · architect · implementer
          test-engineer · builder · reviewer(Fable) · license-auditor · doc-writer · release-manager
```

## State (files are memory)
| File | Owner | Purpose |
|---|---|---|
| docs/LLMs/STATE.md | Orchestrator | Global state, in flight, blockers |
| docs/LLMs/ROADMAP.md | Orchestrator | Milestones |
| .agents/state/threads.yaml | Orchestrator | Live T3 threads ↔ repo/issue/branch/PR/model |
| .agents/state/efi-state.yaml + efi-history.jsonl | Orchestrator | Known-good/candidate EFIs, UUIDs, history |
| .agents/state/locks/efi.lock | Orchestrator | One EFI change at a time |
| .agents/state/machine-state.yaml | tools/inventory.py | Sanitized hardware facts |
| .agents/registry/{projects,forks,upstreams}.yaml | Orchestrator | Repos, T3 project ids, forks, upstream licenses |
| .agents/policies/models.yaml | owner/Orchestrator | Model + effort per role |
| Ryzentosh-X/docs/LLMs/{BRIEF,STATE,ARCHITECTURE,INTERFACES,TESTPLAN}.md | Project Lead | Per-project memory |

## Enforcement (.claude/hooks, Python 3.9)
- `session_start.py`: role banner + STATE excerpt.
- `guard_paths.py` (PreToolUse Bash/Write/Edit): never-touch Linux files on the shared ESP. EFI/OC*, the USB and /Library/{Extensions,LaunchDaemons,LaunchAgents} need the lock + root cwd. /System is blocked. Destructive disk/NVRAM/SIP commands need owner approval (`RYZENTOSH_OWNER_APPROVED=1`).
- `guard_secrets.py` (PreToolUse Bash): `git commit` / `git push` / `gh repo|release create` are scanned for private patterns, SMBIOS values, MACs, home paths, keys and tokens.
- `stop_state.py` (Stop): a one-time block if STATE.md is older than this session's work.
- `reindex.py` (PostToolUse Bash): background code-graph reindex after `git commit`.
- Tests: `tests/hooks/test_guards.py`.

Project repos get the same hooks through `.claude/settings.json`, which points at `$HOME/Projects/Ryzentosh/.claude/hooks`, plus symlinks made by `tools/link-shared.sh`.

## Tools
`tools/inventory.py` · `tools/efi-lock` · `tools/efi-stage` (dry run by default; `--apply`; `--rollback --apply`) · `tools/ping` (fallback) · `tools/link-shared.sh` · `tools/bin/ocvalidate` (local, from OpenCore 1.0.8, gitignored).

## Tooling (MCP / plugins)
See ADR-0002. codebase-memory (code graph, auto-reindexed on commit), REA + Ghidra 12.2 (reverse engineering), T3 Code (orchestration). Plugins: clangd-lsp, pr-review-toolkit, security-guidance, and swift-lsp (POST).
