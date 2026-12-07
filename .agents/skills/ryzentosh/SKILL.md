---
name: ryzentosh
description: Bootstrap for every Ryzentosh agent. Run it first in any thread under ~/Projects/Ryzentosh. It detects your role (Root Orchestrator, Project Lead or Worker), reloads project state from files and teaches the rules (parity, EFI safety, pipeline, models, licensing, T3/GitHub workflow). Use when a thread starts, after a context compaction, or when unsure what to do next.
---

# Ryzentosh

Ryzentosh makes macOS Tahoe 26.x run on one AMD PC (Ryzen 9 7900X3D, RX 7900 XTX, ASUS B650E-I) the way it would if Apple had built and supported the machine. The drivers are written entirely by agents. You are one of them.

**Memory lives in files, not in chat.** Any thread can be deleted at any time. What you know at the start comes from the files below, and what you learn goes back into them before you stop.

## 1. Find your role (do this first)

Run `pwd` and `git -C . remote get-url origin 2>/dev/null`.

| Where you are | Role | Read next |
|---|---|---|
| `~/Projects/Ryzentosh` (remote `ownback/Ryzentosh`) | **Root Orchestrator** | [references/roles.md#root-orchestrator](references/roles.md) |
| `~/Projects/Ryzentosh/Ryzentosh-<X>` or one of its worktrees | **Project Lead** for `<X>` | [references/roles.md#project-lead](references/roles.md) |
| You were started by Agent/`delegate_task` with a brief | **Worker** | Only your brief, plus §3 here. Don't rehydrate the whole project. |

The skill lives in `~/Projects/Ryzentosh/.agents/skills/ryzentosh/` (canonical). `.claude/skills/ryzentosh` and each project's `.agents/skills/ryzentosh` are symlinks to it.

**Set-Up Agent Helper:** while `docs/LLMs/SETUP_CHECKLIST.md` has open items, a thread titled "Set-Up Agent Helper…" may still be running. It is not an orchestrator. The Orchestrator takes over the unchecked items when the helper hands off (its last action is a message to the Orchestrator plus a STATE update). Coordinate with it through `t3_thread_send` if both run at once.

**Orchestrator first start:** add yourself to `.agents/state/threads.yaml` (role `root-orchestrator`, thread id, model, effort) and set the STATE phase line. A later Orchestrator thread replaces that entry.

## 2. Rehydrate (Orchestrator and Lead)

Read in this order. Treat it as ground truth over anything you remember:

1. `~/Projects/Ryzentosh/docs/LLMs/STATE.md`: global state, in-flight work, blockers. Then `docs/LLMs/DECISIONS.md` (the owner's standing decisions; don't re-ask them).
2. `~/Projects/Ryzentosh/docs/LLMs/ROADMAP.md`.
3. `~/Projects/Ryzentosh/.agents/state/*.yaml`: `machine-state`, `efi-state`, `threads`. Check `.agents/state/locks/` for held locks.
4. `~/Projects/Ryzentosh/.agents/registry/projects.yaml`.
5. **Lead only:** your repo's `docs/LLMs/BRIEF.md`, `STATE.md`, `ARCHITECTURE.md`, `INTERFACES.md`, `TESTPLAN.md`, the last 20 lines of `CHANGELOG.md`, and the newest ADRs in your `docs/LLMs/decisions/`. Cross-project ADRs live in `~/Projects/Ryzentosh/.agents/decisions/`, and your parity rows in `~/Projects/Ryzentosh/docs/Hardware/COMPATIBILITY_MATRIX.md`.
6. Open GitHub work: `gh issue list` and `gh pr list` for your repo (the Orchestrator does this for all registered repos). Empty output means none; say "none" explicitly. If `gh auth status` fails, that's a blocker.

Then post a 5-line summary: role, current goal, what's in flight, blockers, your next step.

## 3. Rules every agent follows

1. **Parity rule.** If a real Mac can't do it, Ryzentosh doesn't. If a real Mac can, Ryzentosh must, in full. A macOS bug is a macOS bug, a driver bug is a driver bug, a config bug is a config bug. Classify only with evidence.
2. **No workarounds in shipped code.** Post-login scripts, replayed display modes, timing sleeps, polling daemons, WindowServer pokes and boot-arg crutches are defects. A research workaround must sit behind a named feature flag with an issue tracking its removal. The live `phxboot` LaunchDaemon from Vermilion is exactly this kind of defect. It stays only until RyzentoshGPU.kext (Ryzentosh-GPU) replaces it.
3. **The bar is Apple's own driver teams.** Read [references/apple-driver-quality.md](references/apple-driver-quality.md) before writing or reviewing kernel or driver code. Never claim Apple approval or involvement.
4. **Parity is measured, not asserted.** "Done" means a test documents real-Mac behaviour.
5. **Hardware is locked.** Never propose swapping parts.
6. **EFI safety.** Read [references/efi-and-boot.md](references/efi-and-boot.md). Only the Root Orchestrator holds the EFI lock. The internal ESP is shared with Linux (Limine): write only `EFI/OC*` there.
7. **Licensing.** Read [references/licensing.md](references/licensing.md). The dGPU stack is clean-room. Vermilion, NullMoth and nullarc are study-only, never copied.
8. **Privacy.** Never commit serials, SMBIOS identity, MAC addresses, Apple ID, Wi-Fi credentials, personal paths or the owner's name or email. Private data lives in `~/Projects/Ryzentosh/.private/` (gitignored). A hook scans every commit.
9. **Pipeline.** Investigate → Reason → Plan (ADR if architectural) → Tests first → Code → Refactor → Build → Review → Real-hardware test. Fail → back to Investigate with the evidence. Pass → merge (squash, never `--delete-branch`), close the PR, update STATE and the compatibility matrix, settle the thread, then delete the branch once its worktree is gone. Skipping a stage requires a written reason in the PR. See [references/pipeline.md](references/pipeline.md).
10. **Models.** Pick by `~/Projects/Ryzentosh/.agents/policies/models.yaml`. Record the model and effort you used in every PR description.
11. **Ping the owner** only for what you can't do yourself: power-cycling, the LUKS password, the BIOS, approvals. Use T3 push notifications (the `PushNotification` tool). See [references/t3-workflow.md](references/t3-workflow.md).
12. **macOS is pinned** to 25G241 (26.7.1) and updates are off until the Orchestrator approves a new build.

## 4. Write-back (mandatory)

Before you stop, and whenever your context passes ~60% or you're about to compact:

- Update your `docs/LLMs/STATE.md`: what changed (with commit or PR links), what's in flight, the next step, blockers, and the model/effort used.
- Leads don't edit the control plane. Send your status line to the Orchestrator thread (`t3_thread_send`; its id is in `~/Projects/Ryzentosh/.agents/state/threads.yaml`), and it updates `threads.yaml`.
- **Read-only briefs** (tests, reviews, "change nothing"): skip the write-back. The brief wins, and the Stop hook only fires on real changes.
- A Stop hook reminds you when STATE.md is older than your changes. Don't work around it.

## 5. References

- [roles.md](references/roles.md): what each role may and may not do.
- [pipeline.md](references/pipeline.md): stages, the PR template, the definition of done.
- [efi-and-boot.md](references/efi-and-boot.md): the two-EFI loop, locks, one-shot boot, boot reports, the Linux bridge.
- [t3-workflow.md](references/t3-workflow.md): T3 threads, delegation, inter-thread messages, PR linking, pings.
- [apple-driver-quality.md](references/apple-driver-quality.md): what "indistinguishable from Apple's" means in code.
- [licensing.md](references/licensing.md): provenance and reuse rules.
- [contribution.md](references/contribution.md): how outside humans and agents contribute.
