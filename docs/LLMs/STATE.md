# STATE (control plane)

Updated: 2026-12-12 by control-plane PR #88 (ADR-0012 agent-run USB promotion). Previous: 2026-12-11 by control-plane PR #87 (ADR-0011 boot roles and cross-install rollback). Entries below are preserved historical snapshots and may describe superseded roles or stale thread status; workflow authority is ADR-0008 (amending ADR-0007) as amended by ADR-0009, and the live ledger is the T3 sidebar plus GitHub issues/PRs. This file changes only through control-plane PRs.

## 2026-12-12 00:02Z — Agent-run USB promotion, #73 (control-plane PR #88, draft, opus-5-5)

- **Tool:** `tools/efi-stage --promote --pr <PR> [--daily-config <plist>] [--apply]` and `--promote --rollback --pr <PR> [--apply]` (ADR-0012). The USB gets the **daily** profile: payload byte-identical to the tested internal tree, `config.plist` differing only at `PROFILE_KEYS`, the USB's `InstanceIdentifier` and SMBIOS identity kept (compared by key name, values never printed). Gates: lock + marker `held` for the PR, internal `sha_tree` == the PR's last stage entry (stage entries now carry `pr`, `utc`, `sha_tree`; older ones mean "restage first"), `ocvalidate` clean (fails closed when missing), free space. Write order backup → `OC.new` → swap → verify → `KNOWN-GOOD.*` → sync → history; `EFI/BOOT` never touched; the lock stays held until the owner confirms the F8 daily boot.
- **Volumes:** `efi_common.volume_problem(internal|usb)` checks the USB volume UUID and exact mount point through the existing `ryzentosh-priv mount usb` (FSKit auto-mount tolerated); `RYZENTOSH_USB_MOUNT` for tests only.
- **Architect round:** one promote per PR until rolled back (and "nothing to promote"); test overrides under `/Volumes` refused before any helper call; the USB rollback restores only the tree the PR's promote replaced (USB `KNOWN-GOOD.txt`, else local history); a SIP/SecureBootModel change on the daily install is always refused (owner step; no approval flag, ADR-0011 "No override" unchanged).
- **Review round (fable/high):** the promote entry is recorded before the USB swap (`state` swapping → done/failed/aborted) and steps 4-8 are one critical section with deferred signals; gate A also honours a rollback from the other clone; no home path in `daily_config`; KNOWN-GOOD write failures exit non-zero; both overrides or neither, never under `/Volumes` or a mount point; backup hash check; `os.sync()`.
- **Round 3 (01:03Z):** an unfinished `promote-rollback` entry (`swapping`/`failed`) counts only when the USB `EFI/OC` equals its restored digest (a killed rollback can be rerun; the promote still blocks); the swap's failure branch judges from the disk; the signal handler never raises; SIGHUP deferred too; `--promote --rollback --apply` recovers a USB with no `EFI/OC` when `OC.prev` matches the record (else OWNER STEP with the backup path); deferred-signal success message; `sha_tree` skips `._*` and `.DS_Store`.
- **Mac dry-run fix:** promote unmounts on exit only the volumes it mounted itself (the internal ESP was left at `/Volumes/NO NAME`); an already mounted USB stays mounted. Runbook step 2: `--daily-config` and `--kernel-patches` from a fresh Ryzentosh-EFI checkout at the PR's commit.
- **KNOWN-GOOD format confirmed** against the real USB (read-only, 2026-12-12): `<hex>  ./BOOT/<rel>` and `./OC/<rel>` lines (BOOT hashed read-only, dotfiles kept, `._*`/`.DS_Store` excluded), re-verified after writing; `.txt` starts `Ryzentosh known-good EFI` / `Contains SMBIOS identity: do not publish.` then `key: value` fields. `sha_tree` stays the OC-only digest. Versions print only from a real REL stamp ("unknown (no REL stamp)" otherwise); an `OpenCore.efi` change warns (never refuses).
- **Docs:** efi-and-boot.md (table, fail-closed, step 6, approval matrix), CLAUDE.md, SKILL.md, tester/developer agents, roles.md, GLOSSARY.md, runbooks (new `promote-to-usb.md`), ADR-0006/0011 amendment notes; `guard_paths.py` USB message text only. Tests: test matrix rows 1-21 in `tests/tools/test_efi_tools.py` and `tests/hooks/test_guards.py`.
- **Next:** review; human test on the Mac (real-USB dry run refused for RZTEST without `--daily-config`, and shown with it; `tools/ci.sh`). The first real promotion follows the runbook with the owner present.

## 2026-12-11 22:38Z — Boot roles and cross-install EFI rollback, #84 (control-plane PR #87, draft, sonnet-5-5)

- **Docs:** every boot-role statement (efi-and-boot.md, CLAUDE.md, SKILL.md, efi-state.yaml, session_start.py, ROADMAP G-EFI) now matches DECISIONS "Boot roles": internal `EFI/OC` is boot #1 (dev/candidate), the daily install boots from the USB via F8, nothing falls back by itself; reboots carry the three conditions. Also F4 (serial/SSH wording), F6 (the one bluetoothd exception, linked), F7, F11 and F12 (the stale `local.t3code.autostart` line was still in efi-and-boot.md). New DECISIONS row: the dev install exists.
- **ADR-0011** (amends ADR-0006): the ESP lock marker `EFI/OC.lock` and rules (a) rollback needs a marker (a pre-marker lock is adopted with `efi-lock acquire`), (b) stage without a marker is refused, (c) rollback marks the marker rolled-back, (d) history lives in the marker's `events`. Review fixes: marker order in stage and rollback, same-PR acquire keeps state, absolute `/usr/sbin/diskutil` in production.
- **Tools:** `efi-lock` acquire/release/status and `efi-stage --rollback --install dev|daily` work across both Mac clones; `RYZENTOSH_ESP_MOUNT` (tests only) with the UUID check kept. Tests: `tests/tools/test_efi_tools.py`, `tests/hooks/test_guards.py`.
- **Rollout after merge (owner-confirmed):** pull the dev clone and, the next time the daily runs, the daily clone (`rollback-from-daily.md`, `t3-workflow.md`); release the stale PR #25 lock in the daily clone. Hardware test: one daily-install rollback.

## 2026-12-10 17:12Z — Hook hardening, #78 PR B (control-plane PR #83, opus-5-5)

- PR #83 (draft, Refs #78): guard_paths resolves relative/cd/symlink targets and protects the Linux mounts (`/boot`, `/run/media/*/BIOS`); role_for fixes nested worktrees (were shown as Orchestrator); permissions.deny; guard_secrets `if` filter tried and rejected (coverage loss); quote-aware guard parser with literal-variable tracking, ESP backups allowed again; SubagentStop tester gate; test-output trimming; owner-attention docs; ADR-0010 (renumbered: #81 took 0009). Rebased on #79/#81/#82; round 4 closed the review findings (in-chain-only abs cd, copy option values, arithmetic, sed/perl bundles, assigned $HOME/$PWD/git toplevel, fail-closed braces, ANSI-C quoting, link-making copies). Takes effect after merge + pull on both machines.

## 2026-12-10 14:36Z — ADR-0009: issue first, then PR (control-plane PR, sonnet-5-5)

- **Owner rule** (2026-12-10): "It's always going to be an issue first and then a PR. The issue gathers information, the PR fixes the issue!" `.agents/decisions/ADR-0009-issue-first-then-pr.md` amends ADR-0008 decisions 2, 5, 6 and 10 (issue ownback/Ryzentosh#80).
- **Flow:** the Issue thread only investigates, writes the handoff and launches `<COMP>: PR (Issue #N) - <title>` (worktree from `origin/main`, new `fix/`/`feat/<N>-<slug>` branch); no branch, commit, push, PR or worktree detach in the Issue stage. The PR thread's developer makes the first commit and opens the draft PR; the PR Architect then renames the thread `<COMP>: PR #M - <title>`. Orchestrator routing of an existing PR link is unchanged.
- **`/goal`:** a done condition never depends on a successful PushNotification or ping; word it "a PushNotification (or `tools/ping`) was attempted"; a push failure is reported once, never looped.
- **`tools/prune-worktrees`:** `--apply` also CAS-deletes (on the marker's HEAD) the local branch of a marked worktree that has no PR, no upstream and no commits beyond `origin/main`, and never deletes `main`, the default branch or a branch checked out in another worktree; `--mark-settled` now records `no_pr`, older markers keep their branch.

## 2026-12-10 13:59Z — #77 graph-first code reading (PR #79, draft, opus-5-5)

- Six profiles get the 11 read-only `codebase-memory` tools plus allow rules in `.claude/settings.json`; SKILL.md/t3-workflow/profiles carry the graph-first rule; `reindex.py` also fires after git pull/merge/switch/checkout/reset and `gh pr merge` (tests in `tests/hooks/test_reindex.py`); `.gitignore` keeps nested worktrees out of the index; ADR-0002 amended. Permissions (verified): bypass-permission sessions (T3 threads) need no allow entries; default mode does, and a project `settings.json` allow is honoured only in a trusted workspace. Component `settings.json` copies have no entry; a user-scope allow is pending an owner decision. Orphan worktree index DBs are a follow-up. Next: owner review.

## 2026-12-09 18:19Z — ADR-0008: settle-driven short threads (control-plane PR, opus-5-5)

- **Owner rules recorded** in `.agents/decisions/ADR-0008-settle-driven-threads.md`: "Work until fixed and settled; keep conversations short for the sake of the context." The sidebar is an inbox: every thread settles, or ends with one precise owner question, or is still working.
- **Flows:** human issues start with an owner-opened `<COMP>: Issue #N` thread in the component project; AI issues (here, one or more targets incl. `Ryzentosh (control plane)`) go to a short `Ryzentosh Orchestrator` thread that launches one Issue thread per target and settles. The Issue Architect launches the `<COMP>: PR #N` thread itself; the PR Architect merges after explicit owner approval, deletes the remote branch, and settles; `tools/prune-worktrees` cleans local worktrees.
- **Lazy roles:** Orchestrator (haiku/low) routes links only and runs `tools/prune-worktrees`; Architects only reason and delegate. One worktree per thread; one writing subagent at a time per thread; parallelism across threads. Close-out: squash merge → main checkout `pull --ff-only` (+ bench Mac clone when EFI tools/hooks change) → multi-target issue check (`Refs`; close only when every target merged) → delete remote branch → `prune-worktrees --mark-settled` → settle. Cleanup is marker-only.
- **State:** `.agents/state/threads.yaml` frozen. Component STATE rides in component PRs. `/goal` first line in launch prompts; `/advisor` opus enabled as experimental (control plane; components via their sync PRs); models.yaml and agent frontmatter updated.
- **EFI:** the staging session (tester/developer, sonnet or above) holds the lock via `tools/efi-lock`/`tools/efi-stage`, which now refuse worktree copies; `release` needs the same `--pr`. Promotion and direct ESP/USB/Library writes are owner steps until a lock-checking promote tool exists; `guard_paths.py` blocks ESP/USB/Library writes for every session (the owner-approval prefix covers only destructive commands); `efi-stage --apply` needs `--pr` matching the lock. Live EFI state moved to local-only `.agents/state/local/`; the tracked files are frozen history. Tests in `tests/` run via `tools/ci.sh` in CI.
- **Next:** owner review of this PR. The component repos' CLAUDE/AGENTS/BRIEF still carry ADR-0007 wording (listed in the PR report); they change through component Issue/PR threads.

## 2026-12-09 17:41Z — Owner-approved docs merges (Root Orchestrator, opus-5-5/high)

- **Merged (squash, branches kept):** ACPI#8 875f0f5, GPU#57 0bb7f89, WIRELESS#31 379aed3, PLATFORM#19 11b5be2, ACPI#10 96ff654, EFI#41 e164c87, POST#3 87f00b9, CPU#12 d2a65bb.
- **In flight:** EFI#39 had a STATE.md conflict; a developer merged main into the branch (0cd627f, docs only, both sides kept). Merge after its CI check passes.
- **Owner:** don't start CPU#10 yet. Next when the owner says so: CPU#10 PR thread (see threads.yaml ADR-0007 entries).
- **After merges:** remove worktrees ~/Projects/worktrees/Ryzentosh-<X>/adr0007-doc-sync.
- **Blockers / owner tests:** Omarchy boot (bridge 0008 A/B/C + 0007), T2a iPhone Hotspot. Bench Mac off.

## 2026-12-09 14:22Z — ADR-0007 migration completed (owner: "migrate completely")

- **Issues:** all 50 open component-repo issues were AI-filed and moved here (map: `docs/LLMs/history/issue-transfer-2026-12-09.md`), labelled `agent-discovered` + `component:<X>`, with a Target component header. #1/#4/#14/#18 got a Target component; #2 closed as superseded. Component repos now hold no open issues (human reports only from here on).
- **Legacy threads:** all 15 pre-ADR-0007 Lead threads and their 36 review/worker children settled in T3. Open work did not move with them: each open PR has an ADR-0007 entry (thread id null until launched) at the end of `.agents/state/threads.yaml`, resuming from the handoff on its branch. Order: CPU#10, then WIRELESS#29, then GPU#55/#19 (EFI#27/#28 are GPU#55's test-only candidates), EFI#22 when the GPU test install is needed.
- **Awaiting owner approval (docs only):** ACPI#8, EFI#39, and the doc-sync follow-ups GPU#57, WIRELESS#31, PLATFORM#19, ACPI#10, EFI#41, POST#3, CPU#12 (old role names in live docs; Fable review findings applied).
- **Control plane:** ADR-0002/0005/0006 role wording; threads.yaml header. Stale worktrees removed (research-15, research-17, gpu-api-matrix, release-0.1.0-alpha draft/final; branches kept).
- **Owner tests still pending:** Omarchy boot (bridge 0008 A/B/C + 0007), T2a iPhone Personal Hotspot. Bench Mac off.

## 2026-12-09 11:3xZ — Root Orchestrator re-set up for ADR-0007

- Read the migration thread (854d35ad) in full and loaded the new `/ryzentosh` skill. From now on this thread only routes issue links, launches and tracks fresh Issue/PR threads, and merges **only after the owner's explicit approval**. Technical decisions belong to each thread's Architect.
- Dell tooling restored (ADR-0002 "Dell host"): user MCPs `codebase-memory` (0.12.1 portable build; all 8 repos indexed) and `rea` (6.10.1, Ghidra 12.2, JDK 25) both connected. `clangd` is present.
- Paused legacy Leads are marked `blocked` in threads.yaml, with resume notes. On resume:
  - a fresh `CPU: PR #10` Architect thread on `feature/14-b1-cstates`;
  - a fresh WIRELESS Issue thread for W6 O1–O9;
  - the bench Mac powered on first.
- `/tmp` (tmpfs, 2.9 GB) is 72% full of old agent-session temp folders; downloads now go to `~/.cache/ryzentosh-dl/`.
- Timestamps in STATE come from `date -u` only.

## 2026-12-09 — Agent workflow migration

- Implemented the accepted low-context workflow in `chore/agent-workflow-v2` across the control plane and seven active component repositories. Product source and EFI contents are untouched.
- Current authority: `.agents/decisions/ADR-0007-agent-workflow.md`, `.agents/skills/ryzentosh/SKILL.md`, and its role/pipeline/T3 references. Root Orchestrator routes and coordinates only; component Project Architect leads technical work; no separate Planner persona.
- Root AI issue intake now requires a target component. Human issue forms remain in component repos. New component PRs use cross-repo closing keywords for central AI issues and local closing keywords for human issues.
- Issue and PR stages use separate fresh T3 threads with compact durable handoffs. Driver planning requires Apple behavior reverse engineering first; the Reviewer receives the same findings.
- Existing component issues and PRs were not moved, closed, or settled. Existing T3 records remain preserved as a historical snapshot. The GitHub connector has no issue-transfer operation, so no issue migration was attempted.
- Focused validation passed: hook guard scenarios (0 failures), Python hook syntax/role-banner smoke checks, YAML parsing for model and issue-form files, and `git diff --check` in all eight repos.
- Legacy issue-origin review remains outstanding. No existing issue was moved, closed, or rewritten; preserve ambiguous reports until they can be classified safely.
- Committed locally on `chore/agent-workflow-v2`: control plane `1237d02`; CPU `f957b22`; GPU `08b687d`; WIRELESS `866eddd`; PLATFORM `150f914`; ACPI `365dfa0`; EFI `b9a1038`; POST `18edbf8`.
- Merged with owner approval: [control plane #21](https://github.com/ownback/Ryzentosh/pull/21), [CPU #11](https://github.com/ownback/Ryzentosh-CPU/pull/11), [GPU #56](https://github.com/ownback/Ryzentosh-GPU/pull/56), [WIRELESS #30](https://github.com/ownback/Ryzentosh-WIRELESS/pull/30), [PLATFORM #18](https://github.com/ownback/Ryzentosh-PLATFORM/pull/18), [ACPI #9](https://github.com/ownback/Ryzentosh-ACPI/pull/9), [EFI #40](https://github.com/ownback/Ryzentosh-EFI/pull/40), [POST #2](https://github.com/ownback/Ryzentosh-POST/pull/2). All checks passed with no unresolved review threads.
- The workflow migration is active on each default branch. The migration thread is settled; the component PRs remain as the review/audit record.
- Models: workflow documentation and policy edits; Claude-only role defaults are recorded in `.agents/policies/models.yaml`.

## 2026-12-08
**06:4xZ PAUSED by the owner (weekly usage limit).** The bench Mac is shut down (`shutdown -h`, EFI lock free, dev EFI postrc 425f0c29 unchanged). The CPU Lead (93e39ba6) and the WIRELESS Lead (c3ee72db) were interrupted.
**Resume from here:**
- **CPU Lead:** B1 on `feature/14-b1-cstates`, draft CPU#10. Part 1 is done (088a69d, 86 host tests). Part 2 is next: the masked-shape SHA-256 build check, the shared decoder, H3 layouts, H4 CPU join, then H5 gates, kext glue, bench build, Fable code review, and the C0 dry-run candidate (path and sha256) to me.
- **WIRELESS Lead:** W6, closing O1–O9 by RE and host tests (new branch from main, draft PR), then the kernel-side awdl0 classes. T2a goes first once the owner gives the timestamp.
- **Owner:** the Omarchy boot (bridge 0008 Parts A/B/C, and 0007), and T2a.
- **When the owner restarts:** power on the Mac (it boots the USB daily EFI by default), check SSH, then send each Lead "resume from your STATE".

**Later 12-08:**
- **CPU#8 MERGED (5854592):** ADR-0004 rev 5 (Fable approved with nits, §3.2.2 deviation accepted, O15 mlock preflight, microcode via MSR 0x8B), plus #17 facts: QEMU doesn't read kern.hv_support, but UTM does through VZ's `isSupported` in its wizard (corrected after Fable's delta re-check); no named client needs A2, which is still owed for parity.
- **CPU#9 MERGED (689f28e):** ADR-0002 rev 3, Fable approved with nits (applied in fe448de). The PM PlugIn links kpi.private for `_mh_execute_header`, accepted since delivery is by OC injection. C0 dry run covers callbacks-only plus the table build. The Lead is now implementing the B1 host side (implementer at Opus/high, tests H1–H7 first); the C0 candidate comes to me with path and sha256. History: rev 2 got Fable REQUEST CHANGES. B1: key by `processor-number`, not IOCPUNumber. B2: callbacks before the gate. My rulings: **pmDispatch by decoding `pmCPUControl`, no Lilu** (a plan deviation, fail-closed); **A2 in phase 2, last in track A** (A1 may ship first, rows partial); the amdhv no-issue covers all contributors (unshallow, PROVENANCE lists the authors). One Fable re-check for both fix sets. **Rev 3 at 22e799e** (Lead): the B1 worker is a kernel thread and the PlugIn never unloads (no `thread_call_cancel_wait` in public KPI; a new build needs a reboot anyway). First candidate: the C0 dry-run build.
- **WIRELESS#27 MERGED (5ad7405); ADR-0003 ACCEPTED by me** (W6 awdl0 datapath with the per-frame hooks, as Apple's bus kext does). **WIRELESS#28 MERGED (90ae6af):** acceptance recorded, O1–O9 tracked (all must close before the first candidate), the ABI table and returns.json, and the pure awdl0 datapath with mock host tests. Next: close O1–O9, then the kernel-side awdl0 classes. Requirements: the packet class derives from IO80211NetworkPacket and overrides getVirtualAddress; awdl0 overrides slots 486/487.

**01:2xZ WIRELESS #26 MERGED (6cf1742):** the W6 RE is in `docs/LLMs/re/RE-W6-awdl-accounting.md`. RX `inputPacket` is called from `rxCompRingDrain`; TX `logSkywalkTxReqPacket` with isUnicast. ADR-0001 R-AWDL-DATA now says how. #24 stays open until a W6 candidate holds Data. The Lead now does the W6 design (per-packet info/scratch layout RE, then a draft PR) while T2a waits on the owner.

**01:1xZ (real UTC, 12-08) WIRELESS #25 MERGED (39bacb1)** (#24 RCA, R-AWDL-DATA/R-AWDL-HOME, RB-W2 §17, ADR-0002 accepted, T2a script). The W6 RE write-up is on draft WIRELESS#26, in Fable review. T2a still waits on the owner.
**CPU Lead answers, with my rulings:**
- `_CST`: option (a), generic. The order is provider `_CST`, then the ACPI0007 device whose `_UID` equals `processor-id`, then HLT. No SSDT change.
- B1 doesn't depend on ACPI#3. They go in **separate candidate boots**.
- **O15 (a) revised:** xnu's wire limits bind only user wiring, and `prepare()` pins are unlimited. Each pin is checked with xnu's mlock preflight: `vm_page_wire_count` plus the request must be ≤ `vm.global_user_wire_limit`; otherwise HV_NO_RESOURCES. No budget of ours.
- Next: CPU#8 (docs) and the ADR-0002 revision, both through Fable, then the B1 host side, tests first.

**22:0xZ (real UTC) CPU#7 MERGED (123e7da), docs only:** the r/Ryzentosh field reports are folded into ADR-0004 §2/§7/§12 and F-0002.
- UTM needs `kern.hv_support` (A1).
- Parallels needs AMFI off, which breaks DRM; the native path avoids that.
- amdhv's author's client list includes VirtualBox 7.2.22, a possible A2 client.
- New **T15**: speed against Linux KVM on the same machine (CPU-bound within 10%; a gap above 2× must be explained). The KVM half is a later bridge task.
- After the T3 restart I sent the CPU Lead my decisions again (amdhv: no issue; O15 a/b; SMU = bridge 0008 Part C), and I'm waiting on its `_CST` (a)/(b) choice and the PblkAddress answer.

**21:55Z (real UTC) correction:** the entries labelled 20:5xZ through 00:3xZ, including the "2026-12-08" header, were stamped about 2 hours fast. Everything happened on 2026-12-07 before 21:55Z. Status at 21:55Z:
- **CPU Lead:** working through ADR-0004 rev 2 and ADR-0002 on CPU#6 (draft, updated 21:40), with 4 of my messages queued.
- **WIRELESS PR #25:** in its final Fable re-check.
- **Waiting on the owner:** T2a (iPhone PAN) and the Omarchy boot.

**00:0xZ #20 MERGED (12413b7): #17 Reddit gap pass.** Report: Intel firmware opens AWDL ch 149 only once it knows a regulatory country, else it falls back to ch 6; forwarded to WIRELESS for W5/W6. The #17 thread is settled; its branches are kept.
- Running: the CPU Lead (93e39ba6: CPU#6 ADR-0004 rev 2 in the Fable re-check; ADR-0002 being reworked for the `_CST` location) and the WIRELESS Lead (c3ee72db: #12 iPhone BT next, then the W6 RE).
- Waiting on the owner: an Omarchy boot (bridge 0008/0007), and the optional IDA licence question.
- EFI lock free; the bench is on postrc 425f0c29.

**00:3xZ WIRELESS W6 RE answered.**
- On 25G241 the Family counts AWDL frames only through per-frame hooks that the driver calls itself on awdl0: `inputPacket` (+0xb50) for RX, `logSkywalkTxReqPacket` (+0xb60) or `logTxPacket` (+0xb38) for TX, and `logTxCompletionPacket` (+0xb40) on completion.
- Apple's AppleBCMWLANBusInterfacePCIeMac makes exactly these calls from its Skywalk queues. 1.1.3 never does, so the count is 0.
- RX counts only for a known AWDL peer.
- updateInterfaceDataStats isn't needed. That's the R-AWDL-DATA design for RyzentoshWireless.
- WIRELESS PR #25: the Fable delta re-check is running, then the Lead merges it.
- T2a (iPhone BT PAN) waits on the owner.

**22:2xZ CPU#6 MERGED (e751ac7):**
- **ADR-0004** (HVF on AMD SVM) passed Fable review; rev 4 applies the nits.
  - §3.2 records the deviation: `hv_get_support` is decoded with bounds checks, without Lilu.
  - **It fails closed to D.**
  - amdhv is the A1 base, with license-auditor conditions.
  - A2 has no client: QEMU uses HV_VM_DEFAULT too.
  - ADR-0002 is a draft.
- **My calls:**
  - No upstream issue to amdhv (the MIT LICENSE covers it).
  - O15: no custom wire budget (xnu's limits apply); a boot whose start() comes after the root mount takes D (T1 measures how often).
- Bridge 0008 gets **Part C**: the SMU mailbox check with ryzen_smu, read and query only.

## 2026-12-07
**23:5xZ WIRELESS #18 milestone 3: v2.4.x verdict is no rebase** (it's v2.3.x relabelled: own awdl0 queues, AWDL only on a non-DFS AP channel, so none at all on the owner's ch-100 AP). 1.1.3 stays the interim set; RB-W2 §17 is on WIRELESS PR #25 (draft).
- **Decision (mine):** no interim updateInterfaceDataStats patch to 1.1.3. It would be a workaround (Apple never calls +0xe28), it's GPL-2.0-only code we'd have to fork, and it'd reach only ~1 MB/s. So no rustup on the bench.
- Next: #12 iPhone BT, then the W6 RE of where the Family counts AWDL traffic on a driver-owned Skywalk queue.
- Release-note wording: "AirDrop works but is slow (~0.3 MB/s) until the native AWDL data path (W6)".

**23:5xZ #19 MERGED (1e7e4df): assumption audit + tooling scout done.**
- ASSUMPTIONS-2026-12.md (49 items with verdicts), TOOLING-2026-12.md, per-track notes, 21 registry entries.
- I resolved the append conflicts against #16 and deduped `vermilion-upstream`.
- The efi-state `current_boot` block is marked as the old USB daily tree. The dev EFI ships OpenHfsPlus.
- The #17 thread is settled.
- Tooling next: lldb-mcp (check on the bench whether Xcode ships it). IDA MCP only if the owner has an IDA licence (question asked).

**23:3xZ WIRELESS #18 milestone 2.**
- offchan=0 is already gone from the dev/release EFI (EFI#37). Only the USB daily (b2b2252) still has it, so it's recorded as pending in efi-state.yaml for the next USB promotion.
- New requirement R-AWDL-HOME: 1.1.3 rejects every AWDL sequence that contains a DFS channel.
- WIRELESS#17 folded into fix/24-awdl-data-mode (ADR-0002 accepted, option 3), pushed 8e979ea.
- The v2.4.x verdict is running.

**23:2xZ #17 CPU findings forwarded to the CPU Lead:**
- **`_CST` lives on `\_SB.PLTF.C000-C017`** (ACPI0007, the "AMD CPU" SSDT), not on our SSDT-CPUR `PRxx` (only `_STA`). B1 has to read it there, or ACPI adds forwarders.
- C-state ports: C1 FFH MWAIT, C2 SystemIO 0x414 (18 µs), C3 0x415 (350 µs).
- SSDT-CPUR PblkAddress 0x810 is a Dortania leftover and should be 0/0 (ACPI#3).
- **SMU mailbox correction:** RSMU cmd 0x3B10524 / rsp 0x3B10570 / args 0x3B10A40; MP1 cmd 0x3B10530 / rsp 0x3B1057C / args 0x3B109C4. Earlier notes had rsp and args swapped.
- The VERW gate needs a microcode check (≥ 0x0A60120A).
- **~112 W is the stock X3D voltage cap; macOS isn't losing PPT** (F-0004 answered).
- A2's in-kernel APIC has no client.

ACPI routing waits on the CPU Lead's (a)/(b) choice.

**23:0xZ #16 MERGED (f7a53fe): prior-art survey done** (71 registry entries, 54 clones, PRIOR-ART-2026-12.md + per-track notes + Reddit posts table). The #15 thread is settled; its branch is kept until the worktree is gone. Reddit stays rate-limited (429 even after a 10-minute pause), so #17 uses it sparingly. I removed a ChefKiss binary (SMCRadeonSensors.kext) from the local clone `repositories/AMD-Ryzen-Hackintosh` (marker `.RYZENTOSH-CHEFKISS-REMOVED`). CPU#6 (ADR-0004 rev 2) is in its Fable re-check; I asked that the deviation (decoding `hv_get_support` instead of Lilu symbol resolution) be explicit and fail closed, with PHASE2-PLAN updated to match.

**22:4xZ WIRELESS Lead launched (#18, `mcp:launch:c3ee72db…`, Opus xhigh).**
- **#24 AirDrop:** the likely root cause is that `updateInterfaceDataStats` is never called, so AWDL never enters Data mode (from #17 via ax210-airdrop-awdl). DFS is likely a red herring.
- **#1:** offchan=0 is a workaround to remove.
- Also: the AirportMtkWlan v2.4.0 diff, and BtRpaFix for #12.
- Pacing correction: the 2–3 cap counts only Opus threads at max/xhigh. Now CPU (max) and WIRELESS (xhigh); #15 and #17 run at high.

**22:3xZ Tooling: ipsw installed on the Dell** (#17 pick). blacktop/ipsw v3.1.752 (MIT; the checksum-verified release tarball, ~12 days old rather than today's v3.1.759) is at `~/.local/bin/ipsw`. Its Claude skill (docs only, reviewed, MIT, from tag v3.1.759, targets 3.1.752+) is at `~/.claude/skills/ipsw` with a `.provenance` file. Smoke test on the 25G241 KDK kernel: `macho info` works; `kernel cpp` gives nothing on a bare kernel (it needs a kernelcache/KC). lldb-mcp is still to check on the bench.
**#17 GPU-phase facts (held for the GPU Lead):**
- The PAT change isn't a one-step test. AMD_Vanilla PR #216: PA6 = WC alone hung a Navi 21 on 25G241 (GFX ring timeouts). A variant that also patches `pmap_set_cache_attributes` to keep RAM write-back works: VRAM WC stores 0.74 vs 0.09 GB/s. Community numbers, Zen 4 unmeasured.
- Confirmed:
  - G1: Metal 4 is Apple-silicon only.
  - G2: the 25G241 X6000 IDs stop at Navi 21/23.
  - G3: the x86 bundles use MTLIOAccelDevice.
  - G5: /Library/GPUBundles is searched first.

**22:1xZ #15 GPU/WIRELESS flags. Held for when those Leads restart (Opus cap: CPU, #15 and #17 are running):**
- **GPU phase input:**
  - icex/macos-raphael-igpu "RaphaelGPU" (BSD-3): Apple's Navi2x stack on the gfx1036 Raphael iGPU, default build 25G241. It claims Metal, HW enc/dec, HDMI and audio. Facts: Navi2x parameter-cache oversubscription deadlocks Raphael; the VRAM free cache only empties on sleep. It patches Apple kexts via byte patterns: a parity question.
  - Rembrandt ports: 660m-Metal (GPL-2), Radeonized (MIT).
  - RDNA4 9070XT (MIT); VCN decoders (MIT); RedNavi at milestone 6.
  - leolivm/vermilion upstream: study-only; a 7900 XTX user reports freezes and reboots.
- **WIRELESS:** Arxusion/AirportMtkWlan v2.4.0 (2026-12-02) claims native Wi-Fi 6, BT Continuity and two-way AirDrop on RZ616 on Tahoe. The WIRELESS Lead should diff it against our base (#24 AirDrop, #12 BT). Also laobamac/SimpleMtkBtFw (GPL-3).
- **Safety note:** r/Ryzentosh 1x45wgk, an R7 7700 + B650M that froze on restart and then never POSTed (RMA, cause unproven). Keep "never hard reset / never NVRAM reset" as is.

**22:0xZ Owner: "go crazy".** Launched **Research #17** (`mcp:launch:e218d7d6…`, issue #17, Opus high): an assumption audit across all repos, plus a tooling scout (MCPs/skills/plugins; shortlist only, I install after vetting). #15 (PR #16) is still on its five-subreddit sweep. Cobalt64 provenance came back clean (license-auditor). The HV Reddit read confirms F-0002 (Parallels = build-locked shim + AMFI off, which breaks DRM); amdhv's VZ works natively as of 11-21. Both forwarded to the CPU Lead.

**21:4xZ Reddit unblocked via a logged-in browser.** The owner's Reddit account is now logged in in the T3 preview browser. Anonymous access redirects to login everywhere, and the API app route needs a CAPTCHA plus registration. The #15 survey reads old.reddit.com HTML through preview tools, read-only. First finds: the r/Ryzentosh HV posts of 2026-10-29/30 (Windows 11 in Parallels, Docker, VirtualBox on AMD), which challenge F-0002, and an iGPU Metal-on-Tahoe post (5800HS, 2026-12-07). EFI#39 (docs: PENRYN applies, PAT enabled and makes WC uncached-minus; GPU phase to test it) is noted. Bridge 0008 now also reads PAT MSR 0x277.

**21:1xZ #15 survey findings forwarded.**
- Scout: 48 candidate rows (~75 repos), 37 clones, 6 study-only. NootedRed, its fork and MetalCyan skipped (AI-prohibited licence). Reddit blocks direct fetches; PullPush covers r/Ryzentosh up to 2026-10-12.
- **HV, to the CPU Lead:** RyzenHV, AMDVirt and amdhv all use hv_set_traps, but all three also evict AppleHV and decode hv_get_support. **amdhv @627b9f1 (MIT) is a candidate A1 base** (14+14 traps, VZ on 26.7.3 for Zen 2). VZ needs no in-kernel APIC, so VZ moves into A1's exit criteria and A2 is QEMU/UTM only.
- Track B: SMU AM5 mailbox addresses (DrogaBox, unverified on Zen 4) need a Linux check. F-0003 correction (HWCR bit 30, I/O 0xF2).
- **To the EFI Lead (desk check):** the AMD_Vanilla PENRYN patch may never match (trailing space in `_cpuid_set_info `). The PAT patch makes WC mappings uncached-minus (matters for the GPU).

**20:5xZ Owner request: prior-art survey.** Issue #15. Launched [Research #15] `mcp:launch:e96f21e4…`, top-level in the control-plane project, worktree `research/15-prior-art-survey`, Opus high. It sweeps Reddit (r/ryzentosh, r/hackintosh, more) and GitHub, clones into `repositories/` per licensing.md (nothing with an AI-prohibited licence), investigates per track and opens a PR with the registry and `docs/Research/PRIOR-ART-2026-12.md`. Seed: summythq/anathema, kept for a possible future Ryzentosh-ARM route (parked owner idea). CPU Lead 93e39ba6 is drafting ADR-0004. Actions is back on the control plane (6124bc1 green).

**20:4xZ OWNER CORRECTION: Leads must be top-level threads in their own project.** The CPU Lead had been started with `delegate_task` as a child of the Orchestrator thread, under the control-plane project. The Set-Up Helper (ce3a7d54) confirmed the fix and found more drift. Applied:
- **CPU#5 merged (squash bfbbaa7)**: the CI build of tools/pcheck, the old Lead's handoff STATE, and the A0 RE notes (`docs/LLMs/re/A0-applehv-hvf-abi.md`). Merged on bench build evidence because no CI ran.
- Control-plane issue **#14 (CPU phase 2)** filed.
- **New CPU Lead launched**: top-level `mcp:launch:93e39ba6…` in project mcp:9161f515, worktree `research/14-cpu-phase2` from origin/main, Opus max. The old delegated Lead and the helper are settled.
- projects.yaml: the root `t3_project_id` is now the Dell's mcp:8db380eb (the old 995d0ba9 is gone).
- Skill docs (SKILL.md rule 9, roles.md, pipeline.md, t3-workflow.md): Leads are always `t3_thread_launch` with the issue filed first. Merge squash, never `--delete-branch`; the branch is deleted only after the thread is settled. threads.yaml rebuilt.
- **GitHub Actions hold since ~19:05Z UTC** on all repos (all public). One control-plane run is stuck in queued and one hit startup_failure; no runs since. The workflow YAML is valid, so the owner has to check the Actions tab, email and account flags.

**20:3xZ CPU#4 MERGED (2775e28): B0 macOS baseline on rc1 without CPU PM** (F-0004): idle 28.3 W package / 48 °C; AVX-512 FMA 24T ~105 W (max 111), ~4.8 GHz all-core, 78 °C; AVX2 ~112 W; 1T 5.0–5.1 GHz. The package tops out around 112 W, well under the 162 W PPT and not thermal: likely firmware TDC/EDC or the X3D voltage cap. Bridge 0008 Part B decides whether macOS has a gap. Lesson: loads with converging operands under-report power (87 W at the same clock), so vecload iterates a chaotic map. The PR's CI rollup was empty at merge; the CPU Lead is checking that CI runs on tools/ changes. Next: ADR-0004 (A1/A2), then ADR-0002 (B1) after 0008.

**20:2xZ RELEASE 0.1.0-alpha PUBLISHED: https://github.com/ownback/Ryzentosh/releases/tag/v0.1.0-alpha** (pre-release, tag on #13's squash eb65561, owner OK). Assets: zip f1bc9c10…, MANIFEST e58618a7…, NVMeFix + BrcmPatchRAM source archives, SHA256SUMS. A re-download verifies against SHA256SUMS. Fable final check: PUBLISH AFTER SMALL FIXES, fixes applied (reltest Timeout wording, helix RPSL §3(e) notice). #13's own CI didn't trigger on the last head (only the labels workflow); the same checks were run locally on fabafcc and pass, and main CI is green. Next: CPU phase 2 (B0 bench sample and A0 RE running; bridge 0008 waits for an Omarchy boot), then GPU.

**19:3xZ Final build PR ownback/Ryzentosh#13** (head 3872cce, zip 9688e7e4…, 49 files plus the manifest; assets in gitignored `artifacts/release-0.1.0-alpha/`; publish command prepared, not run). Fable quick check running. **CPU#3 merged (0a5d175):** phase-2 plan. RyzenHV's native trap path (`hv_set_traps`/`hv_set_callbacks`) is Apple's path; its shim, in-memory app patches and kern.hv_support hack are workarounds and won't be taken. On 25G241 AppleHV (Intel VMX) holds the trap table, and hv_support_available comes from CPUID.VMX. Order: **B (C-states via pmKextRegister/MachineIdle) first**, A0 (RE of AppleHV/HV/VZ) in parallel; X3D CCD steering dropped (no preferred-core scheduler on x86 macOS = parity). B0 (load tool + idle sample, no EFI change) approved on the bench. **Bridge 0008 committed (2ebf80b)**, Part B pre-approved. Needs an Omarchy boot; only the bench macOS is linked in T3 so far, so Omarchy gets linked when it's up.

**19:1xZ EFI#37 MERGED (squash cacd04d, branch kept): release config + RC overlay are on Ryzentosh-EFI main** (tree 7d282c60 and config 2a03d962 verified). The EFI Lead closes #29–#36, #30, #19 and #25 as superseded/folded; #27/#28/#22 stay open (GPU). Release-manager final build briefed (efi_commit cacd04d, the RC/reltest evidence, the limitation lines, RPSL/RCSL texts, assets + gh command; it doesn't publish). Then Fable quick check → I publish v0.1.0-alpha (owner OK given). The CPU Lead has read-only bench access for REA (approved: Apple binaries stay in gitignored temp/, never committed).

**19:0xZ OWNER DECISIONS: "Publish" (publish OK for 0.1.0-alpha, given now for the final build; the MediaTek fetch default is accepted) and "work on CPU first, then GPU".** The owner also offers Linux boots on the bench for ground truth.
- The CPU Lead is briefed for RyzentoshCPU phase 2: (A) AMD-V backend for Hypervisor.framework from RyzenHV (MIT); the first question is whether it uses Apple's XNU path or a shim (shim = workaround, needs an ADR exception, not approved by default); (B) CPU PM (F-0001: C-states, CPPC/EPP, X3D CCD-aware), with the SMU interface designed for later GPU use. First deliverable: a plan with the A/B order, the licence survey and bridge tasks.
- Release: waiting for the EFI Lead's merge list (#30/#37) → release-manager final build → Fable quick check → publish (owner OK in hand).

**18:5xZ POST-SOAK SESSION DONE, EFI LOCK RELEASED. Dev EFI = postrc, staged 425f0c29 (OC.prev = rc-rel-fetched 5368108a).**
- Reltest: `rc-rel-nowifi` (39e89156) passed shutdown + cold boot. **Recovery reached under Secure Boot** (owner). macOS boots without the MtkWireless kexts (silently skipped, no halt). The owner ran `stage-wifi.sh` offline → 5368108a; the 18:41:30Z boot had 9 kexts, Wi-Fi up, SIP on, policy %01.
- Postrc boot 18:47:48Z: csrutil Custom, csr %03%0a%00%00, policy %00, 9 kexts, Wi-Fi/BT up, usbmap ok, CPU 0 failed, 0 panics. The helper's aux KC kext install works again for development.
- Not tested: BOOTx64 stick boot (no spare stick), efibootmgr command, HFS+ installer.
- Next: the EFI Lead posts the results in #37 and names the PRs to merge (#30, #37) → release-manager final build (efi_commit, CHECKSUMS, NOTES limitation lines, soak 12h27, RPSL/RCSL texts) → Fable quick check → owner OK → pre-release.

**18:3xZ RC SOAK ENDED (owner, early) at T+12h27 (18:28:26Z), 29 samples, all clean** (boottime 1796623254 constant, WindowServer 199, 0 reports/panics, Wi-Fi/BT/usbmap/CPU OK). Sampler stopped, scheduled check 687b2a7b deleted.
- **Owner scope for the post-soak session:** no spare stick (BOOTx64 stick boot stays untested), no BIOS photos. The owner does restart/shutdown/cold boot/Recovery, then the release files without and with Wi-Fi, then back to development.
- **fetch-wireless.py --download on macOS reproduces rc-rel byte for byte** (ff7646b9).
- **Staged now: `rc-rel-nowifi`** (release config, Target 0, no MtkWireless), live lines 39e89156, OC.prev = rc-a df00102e. The bench is offline in that boot (no Wi-Fi, no Ethernet), so the owner runs `sh ~/e1-tests/stage-wifi.sh` (efi-stage works offline: local AMD_Vanilla clone), which stages rc-rel-fetched (expected 5368108a), then reboots. Then postrc: the EFI Lead synced and dry-ran `Ryzentosh-EFI/temp/rc-postrc` (package 1f7578f0), **expected staged lines 425f0c29**. Only 2 keys differ from rc: SecureBootModel Disabled, csr 030a0000. Exit checks: csrutil custom (%03%0a%00%00), policy ≠ %01, 10 kexts, Wi-Fi/BT up.

**18:1xZ Owner decision: stop the RC soak early when the owner gets home** (about T+12–14h instead of 24h), then run the post-soak bench session. The release notes must state the real soak length. All samples through 17:57Z are clean.

**07:5xZ PLATFORM#17 MERGED (07173d9, squash, branch kept): USB per-port rows closed by desk evidence.** 10/17 confirmed physically; the 6 SS nodes and the pairing are firmware/spec only (never seen with USB 3); front panel unmapped by design. The rc1 tag stays valid (zip/Info.plist unchanged). The release matrix wording is in RELEASE-0.1.md.

**07:4xZ Soak T+1:42, monitor off (OLED; the owner is away until the post-soak session).** Sample clean: boottime unchanged, WindowServer 199, no reports, Wi-Fi/BT up, pings 0 % loss, usbmap ok, CPU 0 failed. The klog count rose to 430 from AWDL chatter after the AirDrop/AirPlay tests ("changing" slipped past the filter). Filter fixed (abecf20), and the **sampler restarted as pid 8430** (log unchanged); new count 3. The display was turned off with `pmset displaysleepnow`. If the picture doesn't return after the monitor is powered on, that's expected on the GOP framebuffer; restart remotely at the post-soak session, never a hard reset.

**08:4xZ AirPlay to the Mac WORKS (Music audio + screen mirroring), no bug.** The alert's Accept/Decline actions only appear on interaction. The owner long-clicked the lower right of the alert, usernoted logged `action: accept`, and ControlCenter "allowed to proceed / Activation succeeded" (08:36, 08:37Z). Removed from the limitations; only P2P AirPlay (AWDL advertiser -6735, WIRELESS#9) stays. Mirroring works on the GPU-neutral framebuffer.

**08:4xZ WIRELESS Lead findings on the RC (read-only on the bench):**
- **AirDrop slow = driver** (WIRELESS#24). AWDL stays in Low Power (22 % duty), and IO80211 rejects the channel sequence that includes the infra channel 100 (DFS) about once a second. Untested with the AP on a non-DFS channel.
- **iPhone BT:** pairing completes (link key, encryption, CTKD); the profile connect then fails (108/119). Possibly parity: no profile → "Not Connected". Test: Personal Hotspot over BT (WIRELESS#12).
- **AirPlay prompt = not WIRELESS.** The `connect` category with accept/decline is registered and localized (stock bundle, `UNSettingModalAlertStyle`), but NotificationCenter draws the alert **without buttons** (owner photo 08:34Z). Discriminator: hover, and whether any other actionable notification (Reminders) shows buttons. If none do, it's NotificationCenter/WindowServer rendering → PLATFORM (maybe the GPU-less framebuffer). WIRELESS keeps the AWDL advertiser `-6735` (P2P AirPlay, #9).
- Release-note wording for the limitations received (AirDrop, iPhone BT, AirPlay to Mac, #4).
- Remote screenshots over ssh fail (no Screen Recording permission), so visual checks need the owner.

**07:5xZ (superseded 08:4x: not a bug) AirPlay-to-Mac = BUG (owner: "needs fixing, there is no pop-up").** Log trace: advertising and pair-verify work over infrastructure Wi-Fi. ControlCenter posts the permission request as a UserNotification (`com.apple.controlcenter.notifications.airplay`, category `connect`), and usernoted presents it as an alert. The only responses are `action: contents` (body click) or `closed`, never an accept, so after 15 s: "Delegate reply timed out → User denied" (400). Also `_APAdvertiserUpdateSocialChannelForAWDL → kUnsupportedErr`. Routed to the WIRELESS Lead as a fix target: root cause, whether E-1 (SSE removal), MacPro7,1, no-iCloud or AWDL plays in, and who owns it. For 0.1 this is a known issue unless fixed before publishing.

**07:4xZ Owner checklist, part 2:** display sleep **works** (turns off after idle, wakes on the mouse). iPhone Bluetooth pairing fails (both see each other); AirPods untested (flat). **AirPlay:** with the receiver set to "Everyone", the phone reaches the Mac, but each attempt ends after 15 s with "Delegate reply timed out → User denied". The Mac's "Allow?" prompt went unanswered, so the owner retries while watching the Mac. Also `_APAdvertiserUpdateSocialChannelForAWDL … kUnsupportedErr` (AWDL advertiser, driver).
- **Owner won't redo:** per-port USB plugging (done in an old session; UTBMap came from it) and Ethernet (no cable, don't ask again). Memory saved. **PLATFORM Lead** closes the USB rows by desk evidence (board manual, CPU vs chipset ports, public EFIs for the same board, data comparison only) → a PR. **WIRELESS Lead:** AirDrop speed, BT pairing, AirPlay/AWDL findings, plus release-note wording (read-only on the bench during the soak).
- BIOS settings (iGPU off, BAR, RAM): the owner sends them later.

**07:1xZ Owner checklist on the RC (soak T+1:15), part 1:**
- Safari, Wallet and Music all open quickly: **E-1 UI check passes**, no stall.
- Audio over the USB Realtek card works.
- **AirDrop works both ways** (devices visible, files sent and received). Throughput is low: 100 MB in about 5 min (~0.3 MB/s). This is a WIRELESS finding (AWDL data path) for the WIRELESS Lead, and a known limitation for 0.1.
- Handoff: N/A, needs iCloud (the bench is signed out).
- **AirPlay to the Mac: not visible on the phone** (screen mirroring and Music audio). The Mac advertises no `_airplay`/`_raop` Bonjour service; `_companion-link` is seen, so mDNS works. First suspect is the receiver setting ("Current User" can't work without iCloud). The owner checks System Settings next. Screen mirroring may fail anyway without GPU video decode.
- A USB plug logger runs on the bench for 45 min (`~/usbwatch/log.txt`, 07:18Z start, no serials) for the per-port checks.

**07:0xZ #12 MERGED (649d584, squash, branch kept).** The 0.1.0-alpha draft (notes, MANIFEST, LICENSES incl. Lilu/OpenCore/OpenHfsPlus notices, matrix, `tools/release/`, `fetch-wireless.py`) is on main. Round-4 zip 99e854d6… (47 files plus the manifest); the final build rebuilds it with `inputs.efi_commit` bumped. On main I also fixed CI: dropped a home path from STATE (2e364f9; older commits still hold it, and history stays unrewritten unless the owner asks), allowed upstream upstream runner build paths (`/Users/runner/…`), and moved the SPDX line of `tools/probes/macos-gpu-probe.m` to the top (64da43b).
- Open before publishing: `efibootmgr` boot-entry verification; BOOTx64 stick boot; no-kext boot on reltest bytes only, then fetch+boot; the full RPSL/RCSL texts (the OC tag only links them); the BIOS settings list; the owner checklist; the soak end (~12-08 06:00Z); the owner's OK.

**06:5xZ #12 round 3 in (head 70b7b90, zip 929c0097…, 46 files plus the manifest).** All Fable must-fix and should-fix items are done; ocvalidate is clean with and without the kexts. Round 4 (the OpenCore RPSL/RCSL, zlib and lodepng notice texts; the Vermilion MIT attribution confirmed through per-file SPDX; config.plist attributed to Sample.plist BSD-3) goes out, then the merge. Soak T+0:47: 3 samples, all clean, bench lock held (root-orchestrator, EFI#37).

**06:4xZ Fable review of #12: READY AFTER SMALL FIXES.** The package reproduces byte for byte (zip b110db23…, 3.13 MB, 45 files plus the manifest), all upstream pins and provenance check out, and privacy is clean. One fix round is out to the release-manager: missing-kext wording, BIOS 4005 prerequisite, install how-to and shared-ESP warning, Secure Boot failure modes, Lilu/OpenHfsPlus/APSL/OpenCore notices, overstated claims, release.py hardening.
- **Bench rule from M1:** with logging on (Target ≠ 0, as in the rc and postrc overlays), a missing Kernel/Add kext hits HaltLevel 0x80000000 → "Halting on critical error". **The "boot without the MtkWireless kexts" test runs only on reltest/release bytes (Target 0)**, never on rc or postrc.
- I verify the `efibootmgr` boot-entry command on the reference machine before publishing (it goes in install step 6).

**07:xxZ Release draft PR ownback/Ryzentosh#12 (release-manager, Sonnet): notes, MANIFEST (45 files), LICENSES, matrix, reproducible zip tool `tools/release/release.py`. Nothing published.**
- MediaTek firmware in MtkWireless: redistributable per linux-firmware LICENCE.mediatek, but that licence excludes forms that put the files under the GPL, and here they're embedded in GPL kexts. **Decision (Orchestrator default, owner may overrule at the publish OK): drop the MtkWireless kexts from the zip and add a user-run `fetch-wireless.py`** (pinned upstream 1.1.3 zip).
- NVMeFix is effectively GPL-2.0 (Linux-derived files), so it ships with a source archive. Lilu/VirtualSMC contain APSL-2.0 files (noted).
- BOOTx64.efi is the unmodified OC 1.0.8 binary, hash-checked; not boot-tested (the bench boots OpenCore.efi directly). Listed as an open item.
- Then a Fable review of #12 → merge → publish only with the owner's OK after the soak and the checklist.

**06:0xZ RC SOAK STARTED. T0 = 06:00:54Z (boottime 1796623254), tree `rc-a`, staged df00102e (OC.prev = #32 5e137708). The EFI lock is held for the soak (#37).**
- Order changed from #37: the reltest boot (shipped release bytes, picker open, owner at the screen) and the owner's reboot items (boot screen, picker, Recovery under Secure Boot, HFS+ installer, desktop time) move to **after T+24h**, together with restart/shutdown/cold boot. Fable allows "before T0 or after T+24h", and the owner is asleep.
- Auto-updates off on the bench (AutomaticCheckEnabled/Download/Install/Critical = 0).
- Sampler `tools/soak/rc-soak.sh` runs on the bench (`loop 1800`, pid 1364 → 8430 since 07:4xZ, log `~/rc-soak/samples.log`). First sample: all checks good.
- A scheduled check every 4 h reviews the samples (scheduled-task 687b2a7b), until 12-08 06:00Z.
- **Soak revert target = #32** (restage `temp/bootargs-c`, expect 5e137708). `--rollback` would land on reltest.
- Owner items during the soak (no reboot): Safari → Wallet → Music (first PassKit call ~21 s, known), display/display sleep, audio + BT audio + AirDrop/Handoff, the per-port USB moves (PLATFORM USB-PCHECKS).
- Release blocker for the release-manager: licence of the MediaTek firmware inside MtkWireless.

**05:4xZ #32 boot-args KEPT. Dev EFI = bootargs-c, staged 5e137708 (OC.prev = sip-a 08dac14a). All candidate steps for 0.1 are done; next is the RC.**
- First non-verbose boot: reboot at 05:41:07Z, boottime 05:40:59Z, ssh after ~40 s. `kern.bootargs` and `nvram boot-args` both read `pci=0x8000000`; WindowServer up, 2560×1440; SIP enabled, policy %01; all kexts loaded; Wi-Fi/BT up; USB verify-live ok; CPU p-checks 0 failed; one banner; `last reboot` shows exactly one boot since staging; no RestrictEvents warnings.
- Next: the EFI Lead builds the RC tree (release config #30 + RC overlay, SIP on). Then I stage it, boot it and start a 24 h soak, and the owner's checklist runs during the soak.

**05:3xZ 3c (EFI#36) KEPT: SIP on + Apple Secure Boot. Dev EFI = sip-a, staged 08dac14a (OC.prev = usb-a 62bdd36c).**
- Boot 05:29:25Z: csrutil enabled, authenticated-root enabled, csr %00%00%00%00, AppleSecureBootPolicy %01, HardwareModel j160ap, boot.efi log SB:P 0x1 with the j160ap.im4m KC manifest. Aux KC hash unchanged (119bfd4b…).
- All third-party kexts load under Secure Boot (MtkWireless, RyzentoshCPU, NVMeFix, Lilu, VirtualSMC, RestrictEvents, BlueToolFixup). Wi-Fi/BT up, USB verify-live ok, CPU p-checks 0 failed, no panic.
- The helper's `kext install` (aux KC, ad-hoc) won't work while SIP is on. That's fine until after the RC; then the dev overlay goes to csr 0x0A03 + SecureBootModel Disabled.
- Next: #32 boot-args rebuild on sip-a → RC (release config + overlay, SIP on) → 24 h soak with the owner's hands-on checklist (E-1 UI, per-port USB, Recovery under Secure Boot, HFS+ installer, picker).

**05:1xZ CPU#2 MERGED (205e641, no branch delete).** New P5 (99fb2dd) passes on the live USB+CPU tree: all-core 4958 MHz median, single-thread 5268 MHz (TSC 4400). **The CPU boosts under macOS without OS power management**, so my "no boost" reading was wrong; the ~75 W is just a light ALU load. F-0001 (Ryzentosh-CPU FINDINGS) lists the post-0.1 power-management items: idle 29 W / C-states, CPPC/X3D CCD-aware scheduling, a vector-load PPT check, EPP. The bench scratch dir is deleted. Next: 3c (EFI#36) once the EFI Lead's dry run and Fable are in.

**05:1xZ USB candidate EFI#35 KEPT. Dev EFI = usb-a, staged 62bdd36c (OC.prev = cpu-a 90a53a8b).**
- Boot 05:04:05Z. `usbmap.py verify-live` (PLATFORM rc1) ok. On the old UTBMap boot it showed 12 companion/name differences, as expected. All 5 devices (BT, Cruzer, mouse, keyboard, USB Audio) present before and after; USBToolBox/UTBMap gone; BT On, Wi-Fi up, no panic; CPU P0–P4 still PASS. The per-port stick moves go into the RC checklist (human).
- CPU: one thread boosts to 5226 MHz without OS power management (TSC 4400). The all-core number is being measured in a 10-minute slot. P5 recalibrated in script 99fb2dd (no rc2). CPU#2 gets merged after that report.
- **3c (EFI#36, csr 0 + SecureBootModel Default):** decided to test the release values; the RC runs with SIP on; after the RC the bench overlay goes back to csr 0x0A03 for kext development. Failure means the bench stays down until the owner does F8 → USB, then rollback.

**05:0xZ CPU candidate EFI#34 KEPT. Dev EFI = cpu-a, staged 90a53a8b (OC.prev = hygiene b5ba07d2).**
- Fable short pass "ready". Boot 04:55:58Z. p-checks (CPU 7b7ea45): P0–P4 PASS: both kexts loaded, SMCProcessorAMD/AppleMCEReporterDisabler gone, SMCKeys PCPT TCXc (sp78/spa5, 0x81), MCE block attached, AppleIntelMCE* absent, idle 58 °C / 29.7 W.
- **P5 load: 3 FAILs on thresholds only.** 24× yes gives PCPT 72 W and TCXc +1.4 °C, and the readings fall back to 29 W. The keys track the load. Likely the CPU doesn't boost under macOS (xcpm.mode 0, no CPU PM). The CPU Lead is verifying with an independent number and recalibrating P5; logged as a post-0.1 performance finding.
- AppleACPICPU ×24: publisher changed from the disabler to **com.apple.driver.AppleACPIPlatform** (better parity). X86PlatformPlugin and xcpm unchanged. Wi-Fi/BT/display/Electron OK; no panic. Lock free.
- PLATFORM caught up: rc1 hashes verified, E-1 posted in PLATFORM#4, docs PR #16 merged (no branch delete). USB candidate on cpu-a is next.
- CPU#2 merge after the CPU Lead confirms the P5 reading.

**04:5xZ PLATFORM thread repaired; tags; CPU candidate EFI#34 waits for Fable.**
- **Cause of "workspace folder no longer exists" (owner report):** my `gh pr merge 15 --delete-branch` removed the PLATFORM Lead's worktree, so its messages from 02:02 failed. Recreated the Lead's worktree folder (same path, under `worktrees/Ryzentosh-PLATFORM/`) on `lead/platform-after-15` (origin/main) and resent the brief. **Rule: never merge with --delete-branch** (memory saved). GPU#52–54 may have broken the GPU Lead's worktree the same way: check before messaging it.
- **PLATFORM v0.1.0-rc1** annotated tag pushed by the Orchestrator on 40be0e7 (zip 0a370fc7…, no GitHub Release).
- **CPU v0.1.0-rc1** tagged by the CPU Lead (9ccab28, zip b050e5a3…). PR CPU#2 stays open until hardware P1–P8 pass. P-check `tools/pcheck/p-checks.sh` @7b7ea45 (sha c29f2371…).
- **EFI#34 CPU candidate:** package `temp/cpu-a` (sha_tree 43d1986e…), staged expected **90a53a8b…**, ocvalidate clean. Fable short pass running since 04:51Z. Order: CPU → USB → 3c → #32 → RC.
- ACPI: release v0.1.0 SSDTs are byte-identical to the dev EFI, so no boot needed (ACPI#8 open, parity doc).
- The 5-hour usage limit hit the children at about 03:xxZ and reset at 04:50Z.

**02:0xZ NVMe (#31) and hygiene (#33) KEPT; dev EFI = hygiene b5ba07d2; GPU-neutral = no sleep.**
- WIRELESS captures done (bench free at 01:47Z): **#4 = router-side outage after any re-association (hardware MAC too, 112 s silence on 01:27Z), driver unlikely**. The WIRELESS Lead posts it in #4. Proof needs the owner (router client table during an outage).
- **Sleep:** `pmset -g assertions` → `System sleep preventers: .Display_boot`. The firmware framebuffer blocks system sleep; `pmset sleepnow` + RTC wake did nothing. Sleep checks are N/A for 0.1 → known limitation in the notes.
- **#31 NVMe built-in** (boot 01:57:41Z, live e088b613): P1–P4 and P6 PASS (diskutil Internal, IOPolledInterface), P5 N/A. Kept.
- **#33 hygiene** (boot 02:01:57Z, staged b5ba07d2, ocvalidate OK): BAR0 1 GB → 256 MB at the same base 0xC80000000, BAR2 → 2 MB, desktop 2560×1440; AMFIPass gone, 0 AMFI denials; boot-args `-v keepsyms=1 debug=0x100 pci=0x8000000`; Electron app OK; Wi-Fi/BT up; no panic. Kept. **Lock free; OC.prev = e088b613.**
- Info: a shutdown_stall report on every helper reboot (pre-existing).
- Next: USB (PLATFORM tag v0.1.0-rc1 not pushed yet, pinged) → CPU (CPU#2, Fable re-check) → 3c SIP/SecureBoot → #32 boot-args → RC.

**01:2xZ E-1 KEPT, v4 verified, PLATFORM#15 merged; the bench is with WIRELESS for captures.**
- **Helper v4 hardware test** (00:59Z, static then off 5 s apart): the race happened ("static, expected off, writing again" at 01:00:33) and v4 fixed it, ending "off", rc 0. Posted in #9.
- **E-1 (EFI#29, RyzentoshSSE removed):**
  - Baseline on d079c0c: PASS. Staged under the lock: live **cdbb9206**, config 1d57a57d; OC.prev = 763f63cb. Rebooted at 01:08:30Z (back in 25 s).
  - e1-check: **PASS WITH COST**. The first PassKit call waits 20.7 s (passd retries 29.6 s once); the warm call is instant; the result is the same false as the baseline; no crashes or panics.
  - PLATFORM e1-sse.sh: INCONCLUSIVE, only because no human saw the screen. That check moves to the RC soak.
  - **Kept as the dev baseline. The lock is free.** Evidence: bench `~/Library/Logs/ryzentosh-e1/`.
- **GPU 1C-b deferred** (GPU parked; EFI#28 stays as the record).
- **PLATFORM#15 merged** (40be0e7): USB P-checks, E-1 collector, NVMe doc, rc1 manifest (zip 0a370fc7…). v0.1.0-rc1 = git tag only, no public release.
- **CPU#2 open** (ADR-0001): TCXc + PCPT keys, MCE personality on IOPlatformExpertDevice (score 1000). Fable review running. TC0P loss accepted for 0.1. Registry rows added (c4c3e55).
- **EFI order now:** USB → #31 NVMe → #33 hygiene → CPU → 3c SIP/SecureBoot → #32 boot-args → RC (`RELEASE-0.1.md` updated). Licence blockers are listed there. EFI#30 = release skeleton (`release/prepare-config.py`).
- Next on the bench: WIRELESS captures (≤45 min), then USB or #31.

**00:46Z Root read, bench known-networks (scheduled, before the soak's off):** UserSetting=static (set 20:40:29Z), cached private MAC present. **ModeSystemSetting, EvaluationState and EvaluatedAt are absent**, so nothing was evaluated during the static soak. Sent to WIRELESS.

**00:4xZ Owner: non-GPU release first. Plan `docs/LLMs/RELEASE-0.1.md` (0.1.0-alpha, GPU-neutral EFI).**
- Owner: "focus on everything else that's not the GPU: ACPI, PLATFORM, CPU, EFI ... and a release out". The GPU is parked after rung 1C-b (already packaged).
- Bench order: 1C-b → E-1 (SSE out) → USB (RyzentoshPlatform in, USBToolBox/UTBMap out) → NVMe built-in + boot-args cleanup → RyzentoshCPU v0.1 (sensors + MCE personality) → RC + 24 h soak → release-manager → owner OK → pre-release.
- Owner-booted sessions are ready (8000eb6): the daily (`.agents/runbooks/session-daily-macos.md`) and Omarchy with the iGPU on (bridge 0007). Both add non-GPU baselines for the release. The owner pastes the messages; collect the outboxes at the next bench boot with `tools/bridge-sync`.
- Leads briefed 00:5xZ: EFI (bb5969…: E-1, USB, NVMe+boot-args candidates, release config skeleton), PLATFORM (kext v0.1.0-rc1 tag + P-checks, NVMe property), ACPI (v0.1.x assets + sha match, #5 via 0007). New CPU Lead = delegated child thread `thread:delegated-task:…1af60493…` (Opus high): RyzentoshCPU v0.1 design → PR → Fable → v0.1.0-rc1.

**00:3xZ RB-0010 MERGED (ownback/Ryzentosh#11, 0c6b436): `docs/Hardware/GPU_API_MATRIX.md` + `tools/probes/`.**
- Fable: REQUEST CHANGES (5 probe blockers) → fixed → APPROVE WITH NITS. 52/62 sampled cells matched on the first pass.
- **Key results for the macOS plan:**
  - **Metal 4 is unreachable on x86** [D+RE]: the family is granted only to Apple-GPU profiles and its features are gated on "is Apple GPU". It stays parked.
  - **Metal 3 target = Navi 21's set:** Metal3/Mac2/Mac1/Common1–3, RT, mesh shaders, function pointers, argument buffers tier 2; no sparse textures.
  - **Safari/WebKit's GPU process can't map code from /Library/GPUBundles (sandbox)** → **M3d needs an owner decision later:** system volume (breaks the seal), Safari without GPU, or an Apple-sanctioned path.
  - OpenGL 4.1 via Apple's GL-on-Metal [I]; OpenCL 1.2.
  - VideoToolbox on AMD = H.264/HEVC only (no VP9/AV1).
  - Vulkan via a RADV port gives 1.4 with RT and Video, but needs a macOS winsys; MoltenVK works on our Metal; KosmicKrisp is out.
  - VRR is DisplayPort Adaptive-Sync (parity, M1.3). MetalFX spatial/temporal only.
  - Not achievable on x86 macOS: ROCm/HIP, D3DMetal/GPTK.
- **Probe runs still to do:**
  - The daily (Vermilion): the probe must run in the GUI session. Plan: `launchctl asuser` over ssh, so the owner types nothing.
  - Omarchy dGPU: user plus root plus browser.
  - The iGPU session (BIOS change, owner).
  - Bench Safari items.
  - Batch them with the next owner boots.

**2026-12-07 00:3xZ RB-0010 worker (GPU API matrix, PR ownback/Ryzentosh#11, branch `research/gpu-api-matrix` @ c2fcaa7, claude-opus-5-5/high): Fable REQUEST CHANGES addressed; re-check APPROVE WITH NITS, nits folded in; report sent to the Orchestrator.**
- Fable (claude-fable-5-2/high) on b3553a3: REQUEST CHANGES. 52 of 62 cells OK; Metal 4 conclusion holds; 5 probe blockers (home-path leak, Vulkan extensions not per device, EDID never read, wrong ip_discovery names, 10-bit y4m).
- c2fcaa7 fixes everything: per-GPU Vulkan extensions, per-render-node ffmpeg round trips, a watchdog on each macOS area, VP9/AV1 supplemental registration, HEVC Main10, a display/EDR area, full scrub (MAC and private IPv4), tag corrections, Windows [I] cells → [U] (lead), owner-summary wording.
- Smoke-tested on the Dell (Intel only). Bench (read-only, niced): v2 binary rebuilt `-Wall -Wextra` clean in `~/tmp-rb0010-probe`; all areas exit 0.
- Bench leftovers: `~/tmp-rb0010` (RE tools), `~/tmp-rb0010-probe` (probe + prebuilt v2 binary for the daily), one `dyld_info` crash log.
- Fable re-check of c2fcaa7: **APPROVE WITH NITS**. The should-fix (headless `--browser` truncation → prints INCOMPLETE; U6 uses a manual window) and nits 2–4, 6, 7, 9, 10 are fixed in the follow-up commit. Left as nits: two scrub edge cases (adjacent IPs, `10.x` four-part versions), grep/sed block buffering on Ctrl-C, orphaned watchdog `sleep`.
- Next: the Orchestrator merges and runs the probes. Probe runs (daily macOS, Omarchy dGPU/root/browser, iGPU session, bench Safari) are listed in the PR body. Don't merge; the Orchestrator merges.

**00:1xZ Helper v5 merged and installed (includes v4); RB-0010 resumed.**
- **ownback/Ryzentosh#10 merged** (85b5e04), helper sha256 **42afdbb2…762d**, installed on the bench at 00:13Z from a fresh clone (stored password).
  - `capture-router SECS`: pcap to stdout; filter router + ARP + DHCP; `-p`; pid-checked watchdog; rc 70 on start failure or early end.
  - Review history: an automated security finding (symlink attack under /Users/Shared) → stdout design; Fable CHANGES REQUESTED on the first version, then APPROVE WITH NITS on 7f6329e, nits folded in.
- **Bench test:** 15 s capture rc 0, 10 packets, 0 dropped, reads back. **Observation [V]:** the router probes the Mac with TCP SYNs on 80/8080 (a new-client scan), which fits #4 candidate (a). Passed to WIRELESS.
- **v4 hardware test** (two wifi-privmac calls 5 s apart): after the soak; result goes in #9.
- **RB-0010** resumed after the usage limit (state commit 64b14e5 on research/gpu-api-matrix; Fable check of 30+ cells running).
- **USB /Volumes/BIOS** still mounted on the bench (status shows it); release after the soak.

## 2026-12-06
**23:1xZ Usage limit hit; helper v5 security fix; #4 comment posted.**
- **The 5-hour usage limit stopped the RB-0010 child and the Fable review of #10** (reset 23:50Z). A scheduled task at 23:55Z resumes RB-0010 and starts a new Fable review of #10.
- **Helper v5 (#10) security finding, HIGH, automated review:** the first version wrote under world-writable /Users/Shared with a predictable name and then chowned the file (symlink attack). **Fixed in 3316a76:** capture-router streams pcap to stdout and the caller redirects as itself; a terminal on stdout is refused. `/bin/sh -n` passes on the bench.
- **WIRELESS:** router-path finding posted on ownback/Ryzentosh#4 (comment 7467361566). Soak clean since 22:53; it ends about 00:59Z.
- **Scheduled:** 00:45Z root read of EvaluationState (before the soak's `off`).

**23:0xZ #4 narrowed: only the router path fails [V]; helper v5 (capture-router) PR.**
- **WIRELESS analysis of the 22:49–22:53 event:** private MAC .64, link up.
  - Mac → router 0/5 for 4 min, and with it everything routed (internet, DNS).
  - **But Dell ↔ Mac unicast through the AP worked both ways**; the router's ARP entry was unchanged; driver counters clean (no deauth, RxFillFail 0); RX kept counting. It recovered on its own.
  - Candidates [I]: (a) the router's IP stack ignores or misbinds the new private MAC/lease for a few minutes after the join; (b) 1.1.3 drops frames whose source is the AP itself.
- **The daily's 08:19 event was a different signature** (router ping fine, throughput collapsed): kept separate from #4.
- **Helper v5, ownback/Ryzentosh#10:** `capture-router SECS` (headers-only tcpdump, router plus ARP, 10–900 s, local file mode 600). Fable is reviewing. v4 and v5 install together after the soak.
- **Order after the soak (about 00:59Z):** helper install plus hardware test → GPU 1C-b (EFI#28) boot, evidence, rollback → WIRELESS capture runs (static plus capture-router 600, 2–3 repetitions). If the router stays silent: the router admin table, which is owner-only.

**22:5xZ 1C-b package ready (EFI#28); soak stall recovered on its own; USB auto-mounted.**
- **EFI#28** (draft, never merge): head 6cea74c; candidate sha_tree 7860c26a…, bench dry run staged 36b9bd07…, config 72b8f3ad = spec.
  - The path was checked against the bench's IODeviceTree: GPP0@1,1 → SWUS 1002:1478 → SWDS 1002:1479 → VGA 1002:744C, single root UID 0.
  - Fable "ready". Stage after the soak; rollback target 763f63cb.
- **Soak:** the 22:49:30 stall (router unreachable) lasted about 3 min; at 22:52:45 the 2 MB download ran at 7.5 MB/s, so it recovered without a fix. The WIRELESS Lead analyses the capture.
- **USB known-good EFI (/Volumes/BIOS, 09529A66) was mounted on the bench** despite fstab `rw,noauto`; presumably FSKit auto-mounts at login on 26 [I]. `ryzentosh-priv unmount usb` was refused by loginwindow (PID 202). Nothing writes there; unmount later. Open: a lasting fix (e.g. fstab `ro`, or a nobrowse/never-mount mechanism that works with FSKit).

**22:5xZ Valid soak running and possibly hitting #4; helper v4 merged; 1C-b to EFI.**
- **Soak soak-20261206T224447Z is valid:** the 22:47:24Z precondition passed (read-back static, private MAC, own lease .64). It samples until about 00:47Z, then `off`, then 10 min on the hardware MAC; it ends about 00:59Z.
  - **22:49:30 BAD sample**, and my read-only check at 22:50Z found: router 10.0.0.1 3/3 lost, 1.1.1.1 replying at 12–895 ms, a github.com DNS failure, Tailscale ssh fine.
  - Possibly the first reproduction of #4 on the private address [I]. Capture only, no fix.
  - Root read of EvaluationState is scheduled for 00:45Z (scheduled task, this thread).
- **Helper v4 merged** (ownback/Ryzentosh#9, 2cb8d38; helper sha256 42b1e874…). Fable APPROVE WITH NITS; nits 1–4, 7, 8, 10 fixed, 5 and 6 deferred. Stub-tested: 0/0/71/70/71.
  - **Not installed yet:** the bench's GitHub clone failed (DNS) during the soak. Install after the soak, then the hardware test (two calls 5 s apart, result in #9).
- **GPU 1C-b:** spec sent 1:1 to the EFI Lead: config 72b8f3ad = 1C-a plus `DeviceProperties/Add` `PciRoot(0x0)/Pci(0x1,0x1)/Pci(0x0,0x0)/Pci(0x0,0x0)/Pci(0x0,0x0)` `rgpu-gate`=<01>; same kext. Boot after the soak.
- 1C-a recorded in Ryzentosh-GPU#55 (T-0014, 1ba407d).

**22:4xZ GPU RUNG 1C-a PASSED [V]; soak invalid, restarting; helper v4 PR.**
- **WIRELESS soak-20261206T223344Z invalid:** the helper reported `setting after rejoin: off` with rc=0. The bench ran on the hardware address (.54), and the "STALL" was the rejoin gap. Cause [I]: the Wi-Fi daemon wrote its in-memory "off" back over the edit, 5 s after the old run's restore. Stopped at 22:40:02Z.
- **Helper v4, ownback/Ryzentosh#9:** read-back check; on a mismatch, one rewrite plus rejoin, else restore the backup and exit 71. `/bin/sh -n` passes on the bench. A Fable review is running; install after merge with the stored password.
- **1C-a (EFI#27 a20f864):**
  - Staged under the lock at 22:40Z; live sha_tree 53fa84fc = dry run.
  - Reboot: boottime 22:41:09Z.
  - **GPU Lead: P1–P8 pass.** One plain RyzentoshGPUIdentify, no gated object, no `rgpu-gate`. Base 0xC80000000 / BaseFlags 1 (#39 fixed on hardware). VFCT paths = RB-0008. No panic.
  - Kernel log lines are not observable on this bench: dmesg has wrapped by 40 s after boot, and the unified log has 0 lines. Accepted as "not judged".
- **Rollback:** to 763f63cb at about 22:42Z; boottime 22:43:47Z; lock released.
- **Next:**
  - The WIRELESS soak (with precondition and 120 s spacing) now runs for about 2 h 10 min.
  - In parallel: the 1C-b spec (GPU Lead), then the EFI candidate PR, then Fable.
  - The 1C-b boot comes after the soak.

**22:3xZ RB-0010 started; GPU 1C-a to EFI; privacy fix; soak restarted.** (heading time corrected: this was 22:3xZ, not 23:3xZ)
- **Owner request: full cross-platform GPU API matrix** (graphics, web, compute, RT, media, display, translation layers; dGPU + iGPU; Windows/Linux/macOS incl. the Vermilion daily). Brief RB-0010 (6992337).
  - Worker: delegated child (Opus high, worktree), [RB-0010 thread](t3-thread://v2/8204b8ea-2182-4690-afb2-c8d47f839bc2/thread:delegated-task:command%3Amcp%3Ac0761777-09db-4a8a-bcff-13b9beeed60e%3Adelegate-task%3A276a12c3-f6c2-4246-9dde-2c62bdd4108b).
  - Output: `docs/Hardware/GPU_API_MATRIX.md` plus `tools/probes/`, PR plus Fable.
  - Probe runs are batched into owner boots: Linux via Limine, the daily via F8.
  - ROADMAP gained "Parked owner ideas": Metal 4, macOS 27, "Armintosh".
- **GPU 1C-a:** Fable "ready for head 0b2d987" (the 7859d75 merge doesn't touch src/tests/tools). Spec sent 1:1 to the EFI Lead (bb5969…) for the candidate PR, dry run and Fable. The config must be byte-identical to 1B (fd27d725); kext eca46be8 / ef66e9fb.
- **Privacy [V]:**
  - 25 control-plane commits on main (12-05 19:14 to 12-06 23:22) and today's branch commits from the Dell (GPU #52–#55, #19, …) carry the owner's personal git name and email.
  - **Fixed forward:** `user.name=ownback`, `user.email=<id>+ownback@users.noreply.github.com` set locally in every Ryzentosh repo on the Dell.
  - **Owner decision: fix forward only**, no history rewrite. Optional owner step: GitHub "Block command line pushes that expose my email".
- **WIRELESS soak restarted** 22:34Z, ends about 00:45Z. The first trigger was wrong: about 200 Ierr/min is 1.1.3's normal background on this AP (the hardware MAC is the same), so the stall marker is now dl < 200 KB/s or ≥ 2/5 router pings lost. The run adds 10 min on the hardware MAC at the end. **1C-a staging after about 00:45Z.**

**22:3xZ GPU #55 built on the bench; WIRELESS soak running.**
- **GPU #55 at 0b2d987 (bench, Tailscale, niced):**
  - OpenCorePkg 1.0.8 (6fe4d15c) read-only clone.
  - make test 122/0/9 skipped; kextcheck, analyze, kext ok; symbols 309/309 exported.
  - **kclink: TestKextInject "Success", 309/309 resolved.**
  - 1C-a binary eca46be8…, Info.plist ef66e9fb…
  - Fable is checking 0b2d987, then the GPU Lead sends the 1C-a spec, then the EFI Lead does the candidate PR.
  - **1C-a staging and reboot only after the WIRELESS soak (about 00:25Z).**
- **WIRELESS #4 soak:** 22:24Z–about 00:25Z on `static`, detached, ends with `off`. Root read of EvaluationState at the end (Orchestrator).
- **Owner Q&A:** the API targets are Metal 3 (the ceiling on x86; Metal 4 is Apple-silicon only [I], to verify from 25G241), OpenGL 4.1, OpenCL 1.2, Vulkan via the RADV ICD, and VideoToolbox. The user-space bundles go to /Library/GPUBundles via Ryzentosh-POST, so POST is required.

**22:2xZ WIRELESS #4 not reproducible; new hypothesis: RX stall, not the private address [I].**
- **Cold boot with `static` (22:13–22:17Z):** healthy. Private address at all 36 samples, peer 20/20, LAN ssh, Tailscale direct, 105/50 Mbps, EvaluationState unset (root read). The bench is back on `off`.
- **All four runs on 1.1.3 are healthy [V]:** default, static while running, rotating while running, static + cold boot.
- **The original measurement was from the Mac itself [V]:** ping 10.0.0.1 and a Cloudflare download, on the **same** private address (f2:88…, .64) that works today. 47 KB/s, 5 % ping loss, en1 Ierrs 3 %. The inbound ARP loss was against the real address. So the DHCP lease move explains none of it.
- **Hypothesis [I]:** it was the intermittent 1.1.3 RX stall (as on the daily at 08:19: 11–55 KB/s, about 4 % Ierrs, cured by a re-association). The MAC change re-associated and cured it (a confound). The stored routability_timeout fits a stall at that moment.
- **Decided:**
  - #4 is downgraded to "not reproducible, with the RX-stall hypothesis" and stays open. R-PMAC is unchanged.
  - Next: a 2-hour detached soak on `static`, sampling every 60 s; on the first bad sample, save dmesg, arp and counters without fixing it.
  - If the soak is clean, the question is closed as intermittent and goes to our own driver's RX path.
- **GPU:** bench build window granted in parallel (OpenCorePkg 1.0.8 clone, build plus kclink at #55 0b2d987, then Fable). No reboots or kext/Wi-Fi changes during the soak.

**22:1xZ WIRELESS #4 cold-boot test started; GPU #54 merged.**
- **Reboot:** announced to GPU, sent 22:11:54Z; boottime 22:12:46Z; ssh back 22:13:19Z.
- **Before the reboot:** wifi-privmac static had been set at 22:08Z.
- **`rotating` (22:01–22:07Z):** healthy, so both private modes work when set while Wi-Fi runs. The open hypothesis is a change during bring-up.
- **Root read about 90 s after boot:** UserSetting static, EvaluationState/EvaluatedAt unset; en1 private on 10.0.0.64; the Dell reaches it. No fallback so far.
- **Address note:** with the private address the bench gets its own DHCP lease (10.0.0.64; hardware address = .54). The `ryzentosh-dev` alias is pinned to .54 and fails with "No route to host" then. Use Tailscale <bench Mac tailnet address> with the ryzentosh_mac key. Told WIRELESS to rule out "address moved" as part of the original #4 symptom.
- **Next:** WIRELESS post-boot run (sampler, peer test, `off`), then a second root read, then the GPU bench build window for #55 at 0b2d987.
- **Merged** Ryzentosh-GPU#54 (Q4 answered, Q7a/Q7b split; squash 2ba997c).

**22:4xZ WIRELESS #4: macOS recorded the bug itself; helper v3.**
- **CoreWiFi 25G241 (WIRELESS Lead, study-only):**
  - PrivateMACAddressModeUserSetting takes "off", "rotating" or "static".
  - EvaluationState 0–5. The bench shows **3 = routability_timeout**: at first join on the private address the reachability check timed out, so macOS disabled private by evaluation and fell back to the hardware address. A re-evaluation only happens after 86400 s.
- **Helper v3** (ownback/Ryzentosh#8, 5acee79, sha256 fde63211, installed with the stored password): `wifi-privmac off|static|rotating|default`. off/static/rotating clear the evaluation keys.
- **WIRELESS detached run:** static → samples → peer test → off. Auto-restore applies.
- **GPU:** PR #55 (Identify 0.1.1) is getting a gated second personality (Fable's #54 finding 3); kclink after an OpenCorePkg 1.0.8 clone on the bench; then Fable, then the 1C-a spec. #54 and the ADR-0001 note on #19 are in progress.

**21:4xZ GPU Q4 CLOSED [V].**
1. A saved aux KC can be copied back from inside the install. kernelmanagerd accepted 119bfd4b unchanged at the next boot: no rebuild, our kext gone. The only remnant is history noise ("Couldn't load bundle … from history").
2. kernelmanagerd self-heals an aux KC with an unapproved kext: refuse, delete, rebuild from history (≈ +0.7 s of boot).
3. The system KC (IONDRV) waits for aux activation, so the framebuffer is delayed when aux is slow (Decision 5).
4. An aux install needs approval; 0x0A03 doesn't skip it; UI approval for an unsigned kext is open.

- **Q7a:** via rung 1C (the next Identify code PR + one DeviceProperties entry, EFI candidate).
- **Q7b:** parked; it needs an approved aux kext. That's an owner decision later (assisted approval attempt vs. Developer ID).
- The bench went back to WIRELESS (read-only strings research). Every helper restart leaves a shutdown_stall report (a bench property).

**21:4xZ Q4 correction: NOT approved [V].**
- **At the 21:38:47Z boot** kernelmanagerd logged "Validate approval … RyzentoshGPU.kext in auxKC: not approved", "auxiliary kext collection did not load", then cleaned up and rebuilt the KC from history. The result, 14a249f0…, holds only the HighPoint kexts: same content as stock, not byte-equal to it.
- **So the 22:33 click was not an approval that counts.** Whether an unsigned kext can be UI-approved is OPEN again. The earlier "approved by hand" entry is withdrawn.
- **Finding:** the system KC (with IONDRV) loads only after aux activation (6.1 s vs 5.4 s at rung 0b). The framebuffer opened at 4.7 s vs 3.1 s.
- **Step 5:** restore-stock put 119bfd4b back (restricted flag kept; pre-restore state kept).
- **Reboot 2:** boottime 21:41:33Z, no panic. The GPU Lead is running step 7: does kernelmanagerd accept the copied-back KC?

**21:5xZ Q4 took a turn: the owner approved our kext at the bench.**
- **What happened:** after rc 27 a "blocked" alert appeared on the auto-logged-in console. Someone at the bench (the owner) clicked through System Settings. The aux KC was rebuilt with com.ryzentosh.gpu (66f6c461), so **an unsigned kext CAN be approved through the normal UI** (one owner approval, as on a real Mac).
- `kext remove` then asked for approval again (60 s timeout) → rc 250; the KC still has our kext.
- **Decided (iii) then (ii):**
  - Rebooted with the approved aux KC (21:38:47Z, no panic) for the step 4 evidence.
  - Next: `kext restore-stock` (the copy-back test), then my reboot, then step 7.
- **Helper #7 (d261683) installed** (sha256 d9494880): SIP folders are recorded, not copied; copy_or_die; data-only KC overwrite; no clear-staging.
- **Merged** Ryzentosh-GPU#53 (rung 1B result docs).
- **WIRELESS:**
  - My unannounced reboot cut its read-only strings scan. **New rule:** announce every bench reboot to all Leads.
  - The known-network keys show `PrivateMACAddressEvaluationState = 3`, EvaluatedAt and CachedPrivateMACAddress. airportd has a private-MAC failure fallback, which likely explains "unset → hardware address".
  - The WIRELESS Lead is extracting the value meanings before the helper gets an explicit mode.
- **Bench pitfall:** under sudo, env reset makes the CLT shims (`/usr/bin/python3`) pop the "install developer tools" dialog on screen. Pass `env DEVELOPER_DIR=…`. I closed one such dialog.

**21:4xZ Q4: the aux-KC route needs approval [V].**
- `kext install` placed the bundle, but `kmutil load` returned rc 27: "com.ryzentosh.gpu not approved to load". Aux KC and KextPolicy unchanged.
- On 25G241, csr 0x0A03 (with 0x200) does not bypass kernelmanagerd's user approval. An unsigned kext has no Team ID, so System Settings approval is very likely impossible.
- **Decided:** back to clean (`kext remove`, no reboot needed if the KC is still 119bfd4b). Q4 = "aux-KC path unavailable without approval"; the copy-back part is moot. Q7 is replanned through OpenCore injection.
- **Parity note:** a real Mac needs the same approval for a third-party kext. Our ship path (OpenCore injection, as in 1A/1B) isn't affected.

**21:3xZ Q4 started; helper fix #7 for SIP folders.**
- **Q4 step 1 (save-stock):** the aux KC file was saved (119bfd4b). ditto printed "Operation not permitted" for KernelExtensionManagement and StagedExtensions (SIP restricted + com.apple.rootless xattr) yet exited 0, so save-stock reported success.
- **Decided (b):** the GPU Lead runs install → reboot → check → `kext remove` (rebuild) → reboot → compare with 119bfd4b. The copy-back variant (restore-stock) waits for the helper fix.
- **Fix in review (ownback/Ryzentosh#7, Fable delta):** record those folders and never copy them; fail on ditto stderr; restore the KC in place. Reinstall with the stored password, no owner step.

**21:2xZ GPU RUNG 1B PASSED (P1–P6); rolled back; auto-login on.**
- **GPU Lead verdict (evidence in logs-local/rung1b/boot-20261206-212449Z on the GPU side):** all six checks passed.
  - P2: our object is matched at boot before `.Display_boot`.
  - P4: answers Ryzentosh-GPU#39. The console base is 0xC80000001 even without Vermilion, so bit 0 comes from the booter/kernel. The mask stays as planned.
  - P5: VFCT and the four display paths equal RB-0008.
  - **Finding:** no `os_log` line from an OpenCore-injected kext arrives, even on a clean system. The ioreg dictionary stays the evidence; IOLog is to be decided in the next code PR.
- **Rollback [V]:** efi-stage --rollback --apply; live tree 763f63cb (d079c0c), OC.bad = 9512cfd0 (1B). Reboot 21:26:57Z, back after 50 s, bootargs without -rgpuidentify. EFI lock released.
- **Auto-login (owner request) [V]:** FileVault off; autoLoginUser ryzentosh + /etc/kcpassword (root 600). After the reboot the console session, Finder and T3 came up without input.
- **Ryzentosh-EFI#26** stays a draft test-only record (never merge).

In flight: GPU docs PR (T-0012 etc.) with Fable; then the Q4 aux-KC restore test through ryzentosh-priv v2. WIRELESS step 2 (privmac live) can run now with `ryzentosh-priv wifi-privmac` + `dmesg`. Lock free. Blockers: none.

**00:2x local (21:2xZ) GPU RUNG 1B BOOTED on the bench.**
- **Passwords:** the owner gave the Ryzentosh/Dell/omarchy passwords and told me to store them; they're in ~/.config/ryzentosh on the Dell (700/600, outside the repos), sudo stdin only. This replaces the request_secret-each-time rule.
- **Helper v2:**
  - PR #5 (e839248) was installed, but macOS /bin/sh (bash 3.2) couldn't parse it (case inside `$(...)`), so every subcommand failed.
  - Fixed in PR #6 (90e97fb), which also switched to `kmutil inspect -A` (`--aux-collection` doesn't exist).
  - Tested on the bench under bash 3.2, then reinstalled (sha256 ccf7a16b…).
  - fstab noauto now also covers the USB stick.
  - **Lesson:** syntax-check root helpers with the target's /bin/sh before installing.
- **Gates:**
  - vermilion/ on the internal ESP: an empty flags/ dir and benchmark files, unchanged since Nov 25. It was already present during the daily's boots, so no new risk; not touched.
  - Bench checkout provisioned: .private/smbios.json, tools/bin/ocvalidate, the AMD_Vanilla clone.
  - Package hash-equal Dell ↔ bench; config fd27d725… equals the PR #26 head.
- **Staged under the lock** (ownback/Ryzentosh-EFI#26, 733c800):
  - live tree 763f63cb → 9512cfd0, equal to the EFI Lead's dry run; Kernel/Patch identical; ocvalidate E3 only.
  - OC.prev = 763f63cb; backup in the bench's backups-local/efi/20261206-222344.
- **Reboot:** ryzentosh-priv reboot at 21:23:57Z; ssh back at 21:25:11Z. bootargs end in `-rgpuidentify`, 0 panic reports. caffeinate holds the bench awake for 30 min.
- **The GPU Lead is collecting P1–P6 (T-0012).**

In flight: the rung 1B verdict, then rollback to d079c0c (exit: live 763f63cb) + reboot, then release the lock. Lock held on the bench clone (root-orchestrator, EFI#26).

**23:4x USB stick in the bench [V]** ("BIOS", disk5s1). macOS auto-mounted it read-write; checked read-only (no `vermilion/` on it), then unmounted. A future fstab noauto for its UUID needs root (the next helper window). Helper v2: Fable's delta items fixed in 9901fe5 (newline names, verified put_back, whole-id match, Wi-Fi setting re-read, lock age); final check running. Waiting for the EFI Lead's "package ready" for rung 1B.

**23:3x RUNG 1B BEING PACKAGED; helper v2 in review; dev Mac agents native.**
- **Merged:**
  - Ryzentosh-GPU#52 (a823293; T-0011 rung 0b passed, T-0012 rung 1B spec).
  - Ryzentosh-WIRELESS#23 (0402a60; R-PMAC requirement and the privmac-capture tool).
  - The WIRELESS Lead corrected its hypothesis: 1.1.3 re-sends DEV_INFO on a running change but drops a change during bring-up (kIOReturnBusy), so the cause is still [U].
- **Rung 1B:** the EFI Lead (bb5969…) is building the Ryzentosh-EFI candidate PR. Exact config hash fd27d725…; kext binary 9a780c96… (rebuilt on the bench from 60595c0, same bytes as 1A). Dry run, then Fable, then "package ready". The GPU Lead's evidence script and P1–P6 checker are ready (logs-local/rung1b/tools).
- **Boot preconditions:** USB stick in the bench (NOT yet), owner reachable, nothing under `vermilion/` on either ESP, staging creates OC.prev. Evidence collected right after boot (the bench sleeps after 10 min).
- **ryzentosh-priv v2 (ownback/Ryzentosh#5):**
  - Fable's first review: not approved (5 blocking). The security scan also flagged setuid passthrough.
  - All fixed in 5bc86e7: tree hash plus layout allow-list, lock, mktemp, absent-KC marker, safe restore, Wi-Fi traps and rollback, validated arguments, read-only dmesg. install.sh now takes the expected sha256.
  - Fable delta review running. Install needs the owner's password once, after merge.
- **Dev Mac T3:** the owner signed in to Claude (Max) and Codex. Agents can now run natively on env b750287d (canRunChildTask true).

**23:0x GPU rung 0b probes done; rung 1B approved; USB stick missing.**
- **GPU Lead, Ryzentosh-GPU#52 (draft, docs; Fable checking):** read-only probes on the bench show rung 0b passes (T-0011):
  - IONDRV `.Display_boot` holds IOFramebuffer with one mode, 2560×1440×32; software compositor; "Unknown Display" (no EDID).
  - WindowServer waits for the framebuffer (system KC at 49.97 s, aux KC 18 ms later).
  - The iGPU is off in the BIOS. AMDSupport attaches without competing.
- **Decided:** rung 1B = dev EFI d079c0c + the exact 1A binary (60595c0) at Kernel/Add 13 + `-rgpuidentify`. Exit test P1–P6 checked over ssh, then back to d079c0c. The EFI Lead makes the candidate PR after Fable passes #52.
- **The GOP mode list is deferred**, to the next EFI change that needs a boot anyway.
- **ryzentosh-priv v2 planned:** fixed subcommands for aux KC load/restore (GPU Q4/Q7) and `wifi-privmac` (WIRELESS #4); installed in the next owner root window.
- **Boot precondition not met [V]:** the USB known-good stick isn't attached to the bench. A panic would leave the bench down until the owner boots F8 → USB. Asked the owner to plug it in.

**22:5x DEV BENCH READY; GPU + WIRELESS Leads briefed.**
- **Toolchain [V]:** the CLT and KDK_26.7.1_25G241 were copied from the daily's Data volume (mounted read-only, then unmounted) to ~/Developer on the dev install. ~/.zshenv sets `DEVELOPER_DIR` and `KDK`; no root install. Ryzentosh-GPU on main: `make test` 121 ok / 9 skip; `make kextcheck kext symbols` OK (305 imports resolved).
- **Repos:** the control plane and all Ryzentosh-* repos are cloned read-only over HTTPS (all public) to ~/Projects/Ryzentosh on the dev install. **Decided:** GitHub writes stay on the Dell. The dev install is the build/load/measure bench and pulls; no GitHub token on the bench.
- **Claude Code 2.1.337** installed in ~/.local/bin (PATH in .zshenv/.zprofile). T3 restarted and finds it. **Not signed in yet (owner):** until then the Leads use the bench over ssh from the Dell.
- **Briefed:** the GPU Lead (6b2d56…: fold the bench into the M1 plan, read-only probes now, first rung-1 candidate on the dev EFI) and the WIRELESS Lead (52186421…: #4 private MAC in the base-choice criteria, repro on the bench).

In flight: GPU and WIRELESS Lead replies. Next: owner signs in Claude Code in T3 on the dev install (optional, makes agents there native); first dev-EFI candidate (GPU rung 1) under the EFI lock. Blockers: none.

**22:4x DEV MAC LINKED IN T3; O7 CLEANUP DONE.**
- **T3 link [V]:** the dev install is a linked environment, "Ryzentosh's Mac Pro", env b750287d-caa7-4091-97b6-26815aad31cd, full access, T3 0.1.15 nightly. The old daily-Mac link (1b2ac41d…) was removed at the owner's request (device limit). To make the link work, `linkedEnvironmentsEnabled: true` was set in the dev Mac's ~/.t3/userdata/settings.json.
- **Tailscale [V]:** it was stopped on the dev install and is running now; the Dell reaches <bench Mac tailnet hostname> (<bench Mac tailnet address>) **directly** via 10.0.0.54, not through a DERP relay. This also confirms the private-MAC finding (#4).
- **O7, owner-approved in chat:**
  - Scratch volume "Ryzentosh-Installer" (DF643392…) deleted; the dev install has 236 GB free.
  - Root helper installed for user ryzentosh with tools/priv/install.sh; its sha256 matches the repo (fcc5da97…).
  - /etc/fstab: noauto for the daily Data (0CE349F0…) and System (801D6944…) volumes. Both were mounted read-write until now, which is a corruption risk; I unmounted them right away.
  - The dev password file was shredded after use.
  - efi-state.yaml now records the permanent dev EFI (PR #25).
- **EFI lock:** the Dell lock is free. The Mac's copy of the control plane on the daily disk still holds a stale lock for PR #25 (staging finished at 20:10). Release it the next time the daily is booted, or ignore it, since the control plane now lives on the Dell. **Update 2026-12-11 (PR #87, ADR-0011):** the stale lock no longer blocks a rollback from the daily clone (the ESP marker decides); it is released with `efi-lock release --pr ownback/Ryzentosh#25` after the owner confirms.
- **Observation:** macOS reports disk0 (the NVMe) as "external, physical". That's why the daily auto-mounted. This is a cosmetic or ACPI/port issue, noted here for the PLATFORM/ACPI work.
- **Linux check via F8 → Limine:** still open (needs a boot).

In flight: nothing. Next: start the joint driver work on the dev install (Xcode first). Blockers: none.

**22:0x WI-FI FIXED ON THE DEV INSTALL; SSH IN; T3 NIGHTLY INSTALLED.**
- **Root cause [V]:** MtkWirelessWifi 1.1.3 doesn't handle macOS "Private Wi-Fi address" (randomized MAC). With it on: about 13–47 KB/s, 10–40% loss, inbound ARP broken. With `PrivateMACAddressModeUserSetting = off` for the home SSID (in /Library/Preferences/com.apple.wifi.known-networks.plist on the dev install): 11.1 MB/s, 0% loss, direct LAN from the Dell works. This was a system setting change, not a driver change. The daily (10.0.0.61) shows the same inbound ARP failure, so it probably also uses a private address; not changed there (owner's iCloud install). Filed as a control-plane issue for the WIRELESS Lead.
- **Remote access [V]:** the dev install is at 10.0.0.54 (it got a new lease after the MAC change). Dell `~/.ssh/config` host `ryzentosh-dev`, user ryzentosh, key login (the Dell key is in authorized_keys). The host key was first recorded for .64, so use `-o HostKeyAlias=10.0.0.64` until known_hosts is fixed. When ARP fails, a workaround is `nmcli device modify wlp2s0 +ipv4.routes "IP/32 10.0.0.1"` (route through the router, no sudo), and `avahi-browse -rpt _ssh._tcp` finds the Mac.
- **T3 Code Nightly 0.1.15-nightly.20261206.5825 [V]:** DMG sha256 matched GitHub; installed to /Applications, `codesign --verify --deep --strict` OK, spctl "Notarized Developer ID", running on the console session. **The owner links the environments (Ryzentosh ↔ Dell).**
- **Secrets:** the dev password file was shredded after use.
- **Xcode:** removed from the daily earlier; install it on the dev install for driver builds.

In flight: environment linking (owner). Next: O7 over SSH (fstab noauto for the daily volumes, delete the scratch volume, efi-state.yaml), then joint driver work on the dev install. EFI lock state on the Mac: held for PR #25 (verify). (2026-12-11: ADR-0011 adds the ESP marker `EFI/OC.lock`; both Mac clones need the new tools.) Blockers: none.

**21:2x DEV MACOS ON THE DESKTOP; parked at the owner's request.**
- **Result:** the dev install "Ryzentosh" (container 1D582BDF…) finished and reached the desktop via the dev EFI (autostart). Picture without acceleration (rung 0b). Local account "ryzentosh", no Apple ID.
- **Wi-Fi problem in the dev install:** connected, but the web is very slow (owner).
- **LAN finding [V]:** from the Dell, ARP to the dev Mac (10.0.0.64) fails, and so does ARP to the daily's 10.0.0.61. Both macOS installs on MtkWireless 1.1.3 don't answer ARP requests (broadcast RX). This explains the "Tailscale never goes direct" note (not Local Network privacy). The owner reports that ping from the dev Mac to the Dell also fails.
- **Causes not separated** (CPU-only Safari rendering vs. a driver RX problem vs. AWDL): the owner declined typing commands and rebooting tonight.
- **Not done yet (O7):** SSH key and remote access to the dev install (needs either LAN inbound fixed or Tailscale there, which needs the owner's approval), fstab noauto for the daily volumes, removal of the Ryzentosh-Installer scratch volume, efi-state.yaml update, Linux check via F8 → Limine.
- **EFI lock still held** (PR #25 live on internal, verified).
- **Next time the owner boots the daily anyway (F8 → USB):** do the offline O7 items from there, and read the dev install's Wi-Fi logs offline.

In flight: nothing. Blockers: owner availability (by choice).

**20:5x INSTALL RUNNING; RUNG 0b PICTURE CONFIRMED (owner).**
- **Installer phase:** after the GUI pick of "Ryzentosh" (the volume was renamed from Ryzentosh-Test at the owner's request), preparing finished at 20:50 and the Mac restarted at 20:51. The dev EFI auto-started "macOS Installer". **The owner sees a picture without acceleration in the installer**, so IONDRV/GOP gives a framebuffer with no Vermilion stack: ADR-0001 rung 0b holds [V, owner observation; the boot report comes later].
- **Space freed on the daily for the GUI installer's boot-volume staging (needs about 20.3 GB; the owner said "get rid of Xcode, anything"):** Go build cache 1.3 GB, Xcode Preview simulators 1.6 GB, the Mac's clones of repositories/linux-amdgpu and mesa (identical copies on the Dell), an old dry-run tree, and /Applications/Xcode.app 4.4 GB. xcode-select now points to the CommandLineTools. The staging (~19 GB) is on the daily and is purged at the next daily boot.
- **Black screen at idle** on the daily (C′, Vermilion) at 20:1x; recovered with a restart via F8 → USB.
- **RB updated** on PR #22 (83cf6ed).

In flight: the installer phases, then Setup Assistant (local account, no Apple ID). Next (O7): boot report from the new install, fstab noauto for the daily volumes, remove the scratch volume, efi-state + lock, Linux check via F8. Lock held. Blockers: none.

**20:1x DEV EFI STAGED; installer GUI open for the owner's disk pick.**
- **Installer package verified [V]:** Apple signature; the catalog Digest is the SHA-1 of the xar TOC (matches); all 1753 chunklist chunks match.
- **Hiding files [V]:** both `.contentVisibility` files (`RZTEST:Disabled`, 15 B, xxd-checked) written to the daily Preboot (folder 0CE349F0…: the file at the folder root and in System/Library/CoreServices).
- **EFI lock:** held (ownback/Ryzentosh-EFI#25).
- **C′ manifest:** recorded in logs-local/test-install-20261206-200759.
- **Stage [V]:** `efi-stage` applied PR #25 d079c0c with `--accept-issues` E3. The ESP equals the dry-run tree file for file. Live: 13 kexts (no Vermilion), Timeout 5, RZTEST, HideAuxiliary, ScanPolicy 0x80103, AllowSetDefault false. C′ backup in backups-local/efi/20261206-200826 and EFI/OC.prev.
- **Route 2 failed: Apple bug in `link_shared_support.bash`.** `${3}Applications` has no slash, so it copied into `/Volumes/Ryzentosh-InstallerApplications` on the **daily** volume and filled it (105 MB free for about 1 min). The 15 GB partial copy was removed right away; the daily is back at 16.2 GB free. Fix for later: route 2 needs a target path with a trailing slash, or skip route 2.
- **Route 2b done [V]:** `pkgutil --expand-full`, the app copied with ditto, and the .pkg hard-linked as SharedSupport.dmg exactly as the script intends. `codesign --verify --no-strict` OK (`--strict` rejects Apple's own app for its "custom omit rules"; the app is identical to the payload). SharedSupport names 25G241 / 26.7.1.
- **`startosinstall` in 25G241 rejects `--volume` [V]** (it prints usage, also without `--nointeraction`). Stop rule hit; nothing was installed.
- **Decided (Orchestrator):** use Apple's supported path, the installer app's disk picker, with the owner at the screen choosing "Ryzentosh-Test" (never "Macintosh HD"). This overrides RB §2.4's "never pick a target in a GUI installer", with a briefing in its place. The app was opened over ssh.
- **Password:** the owner's sudo password file was deleted after use.

In flight: the owner's GUI pick, the copy, then the automatic restart into the dev EFI ("macOS Installer" is the only entry). Next: the picture/dark report (rung 0b), Setup Assistant, then O7 (fstab noauto, scratch volume cleanup, efi-state). Lock held. Blockers: none.

**19:4x TEST INSTALL APPROVED (O1), window now.** Owner: "approved, we can do it now". The USB (known-good, F8) is the recovery and boots the daily 100 GB macOS with iCloud; the **internal EFI/OC becomes the permanent dev EFI** that boots only the new installation (no Apple ID). So the T-EFI of RB-TEST-INSTALL stays on internal after the install (no §6.A rollback to C′; the RZTEST hiding stays). O2 read-only pass (19:38): BootOrder 0080, Boot0080 "Macintosh HD" on the C3F0D09D partition. **Disk numbers changed again:** test container = disk1 on disk0s3 (container 1D582BDF…, Ryzentosh-Test 683623C6…), daily = disk2 on disk0s4 (165E0022…, **16.2 GB free**, so route 2/2b). Done: scratch volume "Ryzentosh-Installer" (disk1s2) created in the test container; 25G241 InstallAssistant.pkg (product 142-28081) downloading there (~30 min, curl under caffeinate). EFI Lead (bb5969…) briefed: update RB-TEST-INSTALL on PR #22 for the permanent layout, build the dev EFI candidate from the live C′ tree, Fable review, then "package ready". In flight: the download, the EFI Lead's package. Next: SHA-1 + signature check, route 2 or 2b, efi-stage dry run, then O3 with the owner. Blockers: none.

**18:3x MOVE COMPLETE; Mac T3 emptied (owner confirmed: "we got everything").** Final merge at 16:44 brought the Mac thread's last runs over; T3 restarted healthy. **Active Root Orchestrator is now the original thread a7693a… ("Ryzentosh Root Orchestrator"), resumed on the Dell**. The owner archived "Ryzentosh Root Orchestrator (Dell)" (cb4ec455), and the "not to be resumed" note below no longer applies. On owner request the Mac's T3 was emptied: 16 projects deleted with their threads (folders on disk kept); the one thread in the built-in "No project" can't be deleted via MCP, so it's archived (owner can delete it in the Mac UI). The Mac is linked to the Dell's T3 (env 1b2ac41d…, full access). Dell check: 5,532 Mac messages missing on the Dell all belong to 210 threads already deleted on the Mac in November; T3's own compaction purged them, and every live thread is complete. Owner asked to wake every thread with "okey": 18/19 top-level threads replied (CPU docs thread refused the agent-sent line, by design); subagent threads not woken; settled state restored. 10 worktrees removed on the Mac before the move (merged PRs) were re-created on the Dell at their original paths and branches so those threads open (local only). In flight: nothing. Blockers: the owner's test-install "approved" + window.

**00:xx T3 merge done (Mac thread, owner request; recorded by the Dell orchestrator).** The Dell's T3 now holds all of the Mac's T3 threads (17 projects, 246 threads incl. subagents, settled state as on the Mac), including the old Mac "Ryzentosh Root Orchestrator" thread (a7693a…): read-only history, last run marked interrupted, **not to be resumed**. All 114 Mac Claude conversation folders are under the Dell's ~/.claude/projects (-home-dell-*). A raw private archive of the Mac's ~/.t3 and ~/.claude sits outside the repo on the Dell (never commit); move tools and backups in ~/ryzentosh-move/t3/. The Mac thread has stopped. Installed the Mac's Claude plugins on the Dell (user scope, claude-plugins-official): clangd-lsp, pr-review-toolkit, security-guidance, swift-lsp (clangd is present; sourcekit-lsp isn't, so swift-lsp is idle on the Dell; Swift work runs on the Mac). **Network:** the Mac's userspace tailscaled can't send to the LAN (probably macOS Local Network privacy), so Dell↔Mac goes through the DERP relay (fra, ~25 ms; works). Lasting fix needs the owner at the Mac: allow Local Network for tailscaled, or use the signed Tailscale app. caffeinate keeps the Mac awake until ~04:30. In flight: nothing. Blockers: the owner's test-install "approved" + window.

## 2026-12-05
**23:5x owner home; boot roles changed (relayed from the Mac thread).** Owner: internal EFI OpenCore is BIOS boot #1 and is the **work** EFI; the daily "Macintosh HD" (iCloud etc.) now boots from the **USB "BIOS" with F8**. Recorded in DECISIONS ("Boot roles") and efi-state.yaml. It's the RB-TEST-INSTALL §2.3 layout made permanent, but not the install approval (O1 still needs "approved" + a window): asked the owner. Read-only pre-checks over ssh: **O2 pass**: OpenCore BootOrder = 0080 only, Boot0080 = "Macintosh HD", HD node partition **4**, start LBA 1743806464, GUID C3F0D09D… = the daily container. **Disk numbering changed since the runbook:** the daily container is now **disk1 on disk0s4** (was disk0s3), the test container is **disk2 on disk0s3** (was disk6 on disk0s5), offsets and UUIDs unchanged, so the GPT entries were renumbered (cause unknown; Boot0080 already follows). RB-TEST-INSTALL's disk refs (`disk6`, "partition 3") are stale: the EFI Lead fixes them to UUIDs before the window. disk1 free space dropped to **17.4 GB** (was 30.1); route 2 on the test container is unaffected. Mac booted ~13:20 (uptime 10.5 h), /Volumes: BIOS, Macintosh HD, Ryzentosh-Test. In flight: nothing. Next: on "approved": fetch + verify the installer onto the scratch volume (route 2/2b), EFI Lead builds the T-EFI and fixes the disk refs, Fable package review, dry run, then O3 with the owner. Blockers: the owner's approval + window.

**19:4x DELL ORCHESTRATOR READY (Root Orchestrator on the Dell, claude-opus-5-5, effort high; thread "Ryzentosh Root Orchestrator (Dell)", in threads.yaml).** Discarded the copy helper's uncommitted 19:09 STATE line (superseded by cd73691); control plane and all nine Ryzentosh-* repos fast-forwarded, clean, on main. Readiness: **gh** pass (ownback, scopes repo/workflow; `gh pr list -R ownback/Ryzentosh-EFI` shows #24, #22, #21 drafts). **Tailscale** pass (ryzentosh-mac online, ping 24 ms via DERP fra, no direct path). **ssh ryzentosh-mac** pass (Mac checkout at cd73691, `sudo -n ryzentosh-priv` answers, diskutil works). **Hooks** pass on Linux (/usr/bin/python3 3.14, SessionStart ran) after three fixes in this commit: (1) guard_paths only saw local commands, so an EFI write sent as `ssh ryzentosh-mac '…'` went unchecked; it now parses the remote command (quote-aware split) and checks the EFI lock **in the Mac checkout** (tools/efi-lock runs there); Linux destructive disk commands (mkfs, wipefs, sfdisk, sgdisk -Z/-o/-z/-d/-n, parted mklabel/mkpart/rm, blkdiscard, efibootmgr writes) added to the owner-approval list; 21 cases tested. (2) guard_secrets matched only the local home, so a Mac home path got through on the Mac push: it now catches any `/Users/<u>` (not Shared), `/home/<u>` and Claude project-dir names; CI (and the new-project template) now checks `/home/` too. (3) stop_state used st_birthtime, which Linux lacks; it reads the transcript's first timestamp instead. **CI was red on cd73691** (Mac home path in the handover entry); scrubbed here; the old commit stays in history (rewriting public main needs the owner). Noted, not fixed: reindex.py's codebase-memory-mcp binary isn't installed on the Dell, so the code-graph refresh after commits is a silent no-op here. The remote-lock pass case (lock held on the Mac) is untested until the next staging.
**Working model in force:** git/GitHub/orchestration on the Dell; efi-lock/efi-stage, ryzentosh-priv, xcodebuild/kmutil, ioreg, log show run on the Mac over ssh after a `git pull` there. After an agent restart: watch `tailscale ping ryzentosh-mac`/ssh; no return within ~5 min → ping the owner (F8 → USB). In flight: nothing (lock free, C′ live, all Leads stopped). Next: owner answers (test-install "approved" + window, GPU firmware source, J3 CPU name, optional bridge 0006), then the EFI queue (test-install window → USB map → SSE removal E-1 → NVMe built-in → APST A/B). Blockers: owner answers only.

**19:1x HANDOVER: the Root Orchestrator moves to the Dell (owner request).** Owner approved the Mac in Tailscale (<bench Mac tailnet hostname> <bench Mac tailnet address>, via a DERP relay; Dell <Dell tailnet hostname> <Dell tailnet address>). Dell pulled everything over ssh (Dell → Mac user sshd on 127.0.0.1:2222 via the userspace tailscaled netstack): 23 Claude conversation folders (renamed -home-dell-…, memory included), ~/Projects/Ryzentosh (control plane + nested repos + logs-local/backups-local/temp/.private/repositories), ~/Projects/worktrees, vermilion, ryzentosh-sse. 18:39–19:08; file counts and bytes match on every tree; HEAD/branch/status match on 22 repos and worktrees; worktree gitdir paths rewritten (Mac home → Dell home); 7 stale worktree entries pointing into old /private/tmp scratchpads (EFI ewifi3b, wacpi, wB7, wC, wD, wW7; GPU wt32) left unpruned. Log ~/ryzentosh-move/copy.log on the Dell.
**New Mac-side infrastructure (user level, no sudo, both LaunchAgents):** com.ryzentosh.tailscaled (~/.local/tailscale, userspace networking, SOCKS5 127.0.0.1:1055) and com.ryzentosh.sshd (~/.ssh/ryzentosh-sshd/, port 2222, key-only, only the Dell key). Both start at login. The Dell's own sshd is NOT enabled (sudo needs a password).
**Working model from now on:** the Dell holds the orchestrator, git work and GitHub. GitHub is the sync for code: anything that must run on macOS (efi-lock/efi-stage, ryzentosh-priv, xcodebuild/kmutil, ioreg/log show, boot reports) runs on the Mac over `ssh ryzentosh-mac` after a `git pull` there. Mac-only artifacts (EFI backups, boot evidence, packages) are produced on the Mac and pulled to the Dell when needed. The Mac copy of the repos is a worker checkout, not the master. **Mac restarts no longer stop the orchestrator**; the Dell sees the Mac go away and come back over Tailscale.
**This Mac thread stops after the Dell orchestrator reports ready.**

**17:2x move to the Dell: waiting for the owner's Tailscale approval.** Mac: Tailscale 1.104.7 built from source into ~/.local/tailscale (userspace networking, user LaunchAgent com.ryzentosh.tailscaled, hostname <bench Mac tailnet hostname>), logged out until the owner opens the login link (same link still valid at 17:26). Mac: user-level sshd (LaunchAgent com.ryzentosh.sshd, 127.0.0.1:2222, key-only, config in ~/.ssh/ryzentosh-sshd/, only the Dell key ryzentosh-dell-to-mac authorised); tailscale netstack forwards tailnet connections to it. Dell (<Dell tailnet hostname>, <Dell tailnet address>): ~/.ssh/ryzentosh_mac key + ssh config Host ryzentosh-mac (port 2222, host key pinned in ~/.ssh/known_hosts_ryzentosh); Dell sshd NOT enabled (sudo needs a password; the Mac key in the Dell authorized_keys is unused). Next after approval: Dell pulls via tar over ssh in order: Claude conversations+memory (rename the Mac-home prefix to the Dell-home prefix) and logs-local/.private → ~/Projects/Ryzentosh (over the clone) → backups-local/temp → ~/Projects/worktrees/Ryzentosh-*, vermilion, ryzentosh-sse; then git worktree repair, verify, start the Dell orchestrator thread, stop this one.

**~14:5x MOVING THE ORCHESTRATOR TO THE DELL (owner: "transfer your threads to the Linux machine").** Dell "dev" linked to the Mac's T3 (full access). Cloned ownback/Ryzentosh to ~/Projects/Ryzentosh (T3 project "Ryzentosh") and all nine Ryzentosh-* repos inside it (https). Not copied yet: logs-local/, backups-local/, artifacts/, temp/, worktrees (need a network path Mac↔Dell), .private/ (only with owner permission), the Mac's Claude memory (summarised in the Dell thread's brief). **One orchestrator at a time:** the Mac thread stays orchestrator until the Dell thread reports ready (git + gh auth + hooks OK); then the Mac thread stops and the Dell thread takes over. Mac-side work (EFI lock/stage, ryzentosh-priv, builds, ioreg/logs) needs SSH Dell→Mac: owner, when home, plugs in Ethernet and turns on Remote Login; then the Dell sets up a key and checks one read-only command. Until then all Mac-side steps wait (nothing is in flight).

**~14:xx owner away; test install when they are back.** Explained the RB-TEST-INSTALL process (startosinstall from the daily, owner picks entries at O5, Setup Assistant O6; no macrecovery). Proposed the Dell (Linux, SSH into the Mac) as an always-on control box; owner hasn't chosen. T3 phone link failed 13:26–13:28 because of Wi-Fi loss (relay fell back to HTTP/2, back at 13:28); Wi-Fi still 10–20 % loss to the gateway; Ethernet (en0) works but no cable: asked the owner to plug one in. Nothing running, lock free.

**Status for the owner (Root Orchestrator, claude-opus-5-5, effort low).** Sent the working/not-working table + to-do list. Committed efi-history.jsonl (rung 1A stage + rollback). In flight: nothing (all Leads stopped, lock free, C′ live). Next: owner answers (test-install "approved" + window, firmware source, J3 CPU name, optional bridge 0006), then the EFI queue: test-install window → USB map → SSE removal (E-1) → NVMe built-in → APST A/B. Blockers: owner answers only.

## 2026-12-04
**00:xx (12-05) GPU issue cleanup done:** #30, #32, #43 closed. Leftovers: #45 DDC/HPD/transmitter (rung 4), #46 iGPU image, #47 no VFCT entry, #48 findVfctImage test gap, #49 256-record bound (all linked from #23); #50 mode-ID device checks (first framebuffer rung); #42 EDR packet, #51 rung-7 HDR packet. All Leads stopped. Waiting for the owner: test-install approval + window, firmware source, J3 CPU name, optional bridge 0006.

**23:xx PLATFORM #14 MERGED (NVMe research, 7c552d5). Platform Lead final report; stopped.** Apple never sets APST on x86; NVMeFix's APST isn't parity. SSD shows External only because `built-in` is missing → config-only DeviceProperties `built-in`=<00> at PciRoot(0x0)/Pci(0x1,0x2)/Pci(0x0,0x0) (EFI Lead to confirm). ASPM impossible (GPP1 advertises none; no -nvmefaspm). APST: A/B at idle (NVMeFix vs -nvmefoff, wall power + SSD temps) decides whether NVMeFix leaves. **EFI queue (one at a time): test-install window → USB map → SSE removal (E-1) → NVMe built-in → APST A/B.** projects.yaml PLATFORM scope updated.

**23:xx GPU #44 MERGED (#43 display defaults: VRR floor from the EDID, HDMI HDR10 ≤120 Hz and FRL 6G x3; e43b0c2). GPU Lead 1 final report in:** #29/#31 closed; #30/#32 being closed with their leftovers split into specific hardware-rung issues (owner: closed = fixed). Owner items left: firmware source (Decision 4), when to run bridge 0006 (HDMI HDR@240 capture), read #19/ADR-0001. "PR labels" workflow startup_failure on every branch since 14:44 UTC (external, unchanged).

**23:xx GPU #41 MERGED (#31 HDR metadata RE, docs; head 25fbb0f, lines = 88c6426; Fable ready on 52baf19 + 4 wording notes).** Nothing in 25G241 sends 'hdrm'; Apple's handler stores then returns Unsupported; CoreDisplay's only packet is Apple's EDR packet (#42 parity open). ADR-0001 Decision 3 wording + owner answers on research/m1-display-adr f4d63c9 (#19 draft). #43 (default policy) in review.

**23:xx PLATFORM #12 MERGED (RestrictEvents research, 9ca19b8).** RestrictEvents 1.1.6 on defaults: J1 blocks the Mac Pro memory/expansion-slot notifications, J2 patches "MacPro7," in About/System Information, J3 rewrites the CPU name. J1/J2 exist only because SMBIOS = MacPro7,1 → the real replacement is the SMBIOS model decision (RB-0003c/ADR-0003); USB map `models` must change in step. **J3 needs an owner choice** (keep RestrictEvents revcpuname ≤20 chars / Intel name / "Unknown" / flagged patch). RestrictEvents added to upstreams.yaml. Platform Lead on NVMe research. GPU #41 (#31 HDR metadata RE) ready on 52baf19, stacked on #37; Decision-3 wording OK'd by me for #19's branch.

**23:xx GPU #37 MERGED (#30, mode IDs in user space; rebased head ab04d28, lines identical to reviewed dce73d7, CI green).** Decision: hashed, stable IODisplayModeIDs (CoreDisplay restores a saved mode by ID first). Open: T-0007 device check, twin dictionaries beyond ID/IOFlags, 25G241 IOGraphicsFamily kernel side. GPU Lead 1 on #31 (HDR metadata), Decision-3 wording proposal follows.

**23:xx Rung 1A judged PASS (P1–P6) by GPU Lead 2; GPU #40 merged (result docs).** Base+1 = xnu's physical-address flag in v_baseAddr bit 0 (set by VermilionBoot's squatter or the booter [I]), not an offset bug; masking tracked in GPU #39. #32: getACPITableData("VFCT",0) from a boot-KC kext under OpenCore works; register mapping, iGPU items and no-VFCT fallback stay open. GPU Lead 2 stopped.

**22:44 RUNG 1A BOOTED AND RAN (first Ryzentosh-GPU code on the card).** Boot 22:44:22 internal, cause 5, no panic; com.ryzentosh.gpu 0.1.0 loaded next to the full Vermilion stack; desktop 1440p@240, Metal 3; phxboot fails=0 last=full. ioreg `RyzentoshGPU Identify`: Status ok; PCI 3:0.0 1002:744c rev 0xc8, subsys 1eae:7901, class 0x030000, 5 BARs (0x10 1 GiB @0xC80000000); Console 2560×1440×32, rowbytes 10240, BAR 0x10, Offset 1 (Base = BAR+1: to be judged); VFCT ok (57856/57988); VBIOS checksum ok, IDs match, 4 paths (DP A/E/B, HDMI D), 21 GPIO, clocks 625000/100000/50000. No unified-log lines (expected). Evidence logs-local/rung1a/. **Rolled back to C′ at once (OC re-hash == 02d91cab…), no restart needed (next boot is C′). Lock released.** OC.bad now = rung-1A tree. GPU #38 merged (checklist). Sent to GPU Lead 2 for P1–P6.

**22:4x RUNG 1A STAGED on internal (lock moved from #18 to EFI PR #24).** USB stick attached (disk7s1 BIOS). Pre-hook checks clean on both ESPs (vermilion/flags empty on internal, absent on USB; no run-once.sh; phxboot-desktop/off/pending absent; fails=0). Package 42/42 manifest OK (0cc7df2d…). Staged config = live + Kernel/Add[16] RyzentoshGPU + boot-args " -rgpuidentify"; ESP kext 9a780c96…. C′ live tree hash 02d91cab… (logs-local/cprime-live-tree-20261204.sha256) == EFI/OC.prev hash; backup backups-local/efi/20261204-224200. **Rollback: tools/efi-stage --rollback --apply, then re-hash OC = 02d91cab….** Leads told to save; restart after their replies. If it loops: owner F8 → USB, then rollback. Note: disk numbers changed (test container disk1, daily disk2).

**23:xx GPU Lead 2: test-install checklist PR #38 (docs, head 6afe025, conflicts after #34 → rebasing).** rgpu-observe.sh (read-only, output to /Users/Shared on disk6) for boots B1–B3/C/C′; rung 0b observations; Q1–Q7 baselines; 13 rung-2 prerequisites; proposed Q7 probe (later, own review). Agreed: route (i) candidate windows, kexts into the test aux KC only from inside it, boot reporter ESP step read-only/skipped there → fold into RB-TEST-INSTALL before the window. Rung 1A uses the packaged artifact 9a780c96… (60595c0), never main's build.

**23:xx GPU #34 MERGED (#32, VBIOS parser rules + tests; rebased head 64dda0a, CI 47429820347 green; parser files byte-identical to the reviewed 85633a8).** Kext built from main now differs from the packaged rung-1 artifact (d9341188… vs 9a780c96…, parser changes only); rung 1A boots the packaged, reviewed artifact. #32's open items stay in the issue (no-VFCT fallback, iGPU address/sum/mapping, hardware checks).

**22:5x PLATFORM #10 MERGED (reproducible build script, 7c3cdcd; tooling only, read by me, no Fable).** My rebuild from 7c3cdcd matches the Lead: RyzentoshPlatform.kext.zip 0a370fc7…, Info.plist 5fb24f41… (codeless). Use these for the USB-map EFI candidate.

**22:4x PLATFORM #9 MERGED (USB map as codeless personalities in RyzentoshPlatform.kext, squash 5eae85d; reviewed e39e7c5).** Its EFI candidate (−USBToolBox −UTBMap +RyzentoshPlatform) is queued: rung 1A → test-install window → USB map → SSE removal (E-1), one at a time. Checks for it: SMBIOS model must equal the map's `models` (MacPro7,1); never both maps; after boot verify-live, USB 3 on chipset ports 1/5, sleep/wake ×3. #8 stays open until then. **GPU #34 is ready but conflicts with main after #36**; Lead rebasing (delta Fable only if the resolution changes code).

**22:3x Mac was shut down normally at 17:13 (owner, cause 5, shutdown-stall report only) and booted again 22:25/22:27 on internal C′ (config 367f1c0e…, unchanged). Leads were cut off at 17:13 and are resuming by themselves. GPU #36 MERGED (rung 1 kext, squash 91cb670, reviewed code 30af8d2, CI green on 60595c0).** Rung-1A package ready: EFI PR #24 head a084e0e, manifest 0cc7df2d…, package temp/gpu-rung1A in the EFI worktree. Still waiting for the owner: USB stick attached (not attached at 22:28), test-install approval + window.

**17:xx GPU rung 1 READY: GPU PR #36 head 60595c0 (Fable ready for 30af8d2; only STATE after it), CI queued (no runner yet).** RB-0009: VermilionBoot does NOT need removing. **I chose variant A** (known-good stack + RyzentoshGPU.kext + -rgpuidentify), with no change to the installation, under the restart rules. Kext sha256 9a780c96…, Info.plist 0e80282c…. EFI Lead packages it on C′ (EFI PR pending). **Staging needs the USB stick attached** (it isn't: panic-loop rollback = F8 → USB). Pre-hook checks at staging. Order: rung 1A boot (owner present), rollback to C′, then the test-install window. GPU Lead 2 next: test-install checklist (Q1–Q7, rung 0b, rung 2 prereqs).

**17:xx test-install plan READY FOR THE OWNER: EFI PR #22 head 455d8db** (Fable "ready for the owner" at cafd5c7; only two fail-safe wording fixes after it). Route 2 or 2b (pkgutil expand if rootVolumeOnly refuses the scratch target) is settled by me before O3. One EFI stage per window; C′ tree hash recorded at O3 and re-checked after rollback. Owner pinged for approval + window. EFI Lead stopped.

**17:xx catalog check: InstallAssistant.pkg 25G241 EXISTS** (product 142-28081, 18.38 GB, SHA-1 digest + chunklist in the catalog; signature to be checked with pkgutil after download). Risk 1 cleared. AllowSetDefault proposal moved to EFI issue #23. PR #22 head ff2e8e6, Fable delta pass running (part 2 pending), then ping the owner.

**17:xx test-install plan: Ryzentosh-EFI PR #22 (draft, head 223cb1b).** Fable: not yet → ready after small fixes (cac4c3d); last fixes 8a77119 not re-reviewed, so a delta pass was asked for. Also asked: read-only catalog check that InstallAssistant 25G241 exists (no full installer in softwareupdate), and AllowSetDefault for daily/USB moved out of scope. My choices: Route 2 installer, hide the daily entry in the T-EFI picker, offline-account fallback, fstab noauto. Owner: approval + time window (1.5–3 h, F8 → USB at the start, picker choices at 1–3 restarts). The #18 lock gets released at O3 (C′ stays the daily base). Ping the owner when the delta pass and the catalog check are in.

**16:3x owner asked about PLATFORM and the AMFI/SSE kexts. Decisions (mine, technical):** no new repo. RyzentoshSSE: PLATFORM's RB-0003e verdict = remove without replacement; E-1 (PLATFORM#4 plan) is one EFI change I run (candidate = current tree minus RyzentoshSSE), sequenced with rung 1, one change at a time. AMFIPass/VermilionTrust stay until G-Switchover (Vermilion's Metal needs them); their replacement (ADR-0004 targeted AMFI exception) is designed under Ryzentosh-GPU (RB-0004d); whether it needs its own repo is decided after that design (new repo = owner). **PLATFORM Lead launched (sonnet/high)**, thread mcp:launch:a1330d024853bcb07465e773a5c17826934488d912aa4d2bfd967748734b58fb: USB map → RestrictEvents research → NVMe research.

**15:58 back in macOS (boot 15:57): bridge 0002 Step B DONE** (p2 now 2049–588000 MiB, btrfs 569.5 GiB ~82 % used; SMART/scrub clean; resume_offset unchanged; limine.conf untouched; Omarchy rebooted fine after the resize, owner confirmed). **New APFS container created by me with owner approval: disk0s5 → disk6, 276.3 GB, empty volume Ryzentosh-Test.** Order on disk: s1 ESP, s2 Linux, s5 test APFS, s3 daily APFS. All three Leads resumed (GPU-1 restarts Fable on #34; rung-1; EFI finishes the test-install plan on option L). Nothing installed on Ryzentosh-Test until the owner approves the plan.

**16:1x owner boots Omarchy to shrink Linux (bridge 0002 Step B, updated: re-check, backup, owner yes in chat, stop on any mismatch; synced to the ESP, nothing else synced; 0006 stays unscheduled).** Space goes to a separate APFS container for the test installation; the macOS partition step comes afterwards (owner-approved, see task 0002). Leads told to save: rung-1 saved (ownback/adr-0001-rung1-readonly-probe a66d974); GPU-1 (Fable on #34 running) and EFI pending.

**16:0x owner: plan the test install (plan only), VRR floor 48 Hz, HDMI HDR@240 off** (DECISIONS). Test-install plan → EFI Lead; GPU Lead 1 records the answers in ADR-0001 (#19) and checks the code defaults.

**15:50 owner: internal EFI becomes BIOS boot #1, agent restarts allowed (DECISIONS); "Continue work on the GPU driver. I want things done by today."** Second GPU Lead launched for ADR-0001 rung 1 (read-only identification kext + phxboot daemon read-through + candidate description), thread mcp:launch:cdd4e45350d5600ef49c527347f43a1dc2ca53bb64c98b7f23edae49a79063d2 (opus/xhigh). First GPU Lead continues #32/#30/#31. Rung 1 boot needs my lock + possibly the owner's Decision 6 agreement.

**15:35 status:** Mac restarted 15:34 (SMC shutdown cause 5 = normal, no panic report; booted internal C′, config 367f1c0e…, OpenCore log 2026-12-04-143417, no USB attached). Wi-Fi up (C′ ping spikes to 418 ms). The GPU Lead hit the usage limit 12-01 23:36 and resumed today 15:34: PR #34 (#32, VBIOS) at 42d79b7, CI green, Fable review restarting. Nothing happened 12-02/12-03. Lock still held for EFI #18. Owner asks still open: WIRELESS go on/wait, iPhone Wi-Fi during the stalls, pairing attempt with time.

## Today (2026-12-01, read this first)
**Night 12-01/02: GPU #33 MERGED (#29, FRL tests and hardening; head 36fc64d).** CI on main's 1bea4e7 was red only for lack of a runner (attempt 2 green). Lead on #32; live VFCT this boot has only the dGPU entry (iGPU off the PCI bus). Pass/fail re-run of ground_truth_vbios on the .private dump allowed after #32's code is final.

**23:57 owner AFK ("Continue working on the GPU driver", "Maybe fix the known issues"): new GPU Lead launched**, thread mcp:launch:58fa22646ee1a78eead74e38cfc7acb127721ad2f107f8d6e0b123dcdb102067 (opus/xhigh, worktree from origin/main 1bea4e7): CI on main (run 46657071279 failed, cause unchecked), then #29, #32, #30, #31; host code/tests/read-only RE only, no ADR Decision 1, no kext. It replaces the paused GPU Lead thread 6b2d56b2…; I merge its PRs. WIRELESS TX ring/DMA still waits for "go on"/"wait" (the owner answered about GPU only).

**22:58 two Wi-Fi stalls on C′ (AP ch 100):** DPS/DNS-failure symptoms 22:30:40–22:38:03 and 22:55:01–22:56:58 (edges approximate). During the second: link "active", ch 100/867, router ARP entry present, 30/30 router pings and 10/10 internet pings lost, so not the internet line; Mac side vs router side not separated. Recovered without action by 22:57:13 (ping 1.6 ms, GitHub 200); bluetoothd 163 unchanged. Same kind of symptom as on 1.1.3 with the arg (08:19, 13:14), so not shown to be C′'s fault. Evidence: logs-local/netfix-20261201/stall-225635. Not yet given to the WIRELESS Lead (paused).

**21:xx WIRELESS #22 MERGED (CI builds and tests now).** Lead paused; all Leads idle. Waiting for the owner: TX ring/DMA ("go on"/"wait"), iPhone pairing attempt with time, C′ or roll back.

**20:4x WIRELESS #22 (tools/ci.sh + workflow):** Fable: diff approved, merge only after one hosted run is green; GitHub assigns no macOS runner so far. The Lead watches and pauses otherwise. Never use a self-hosted runner there (public repo, fork PRs). TX ring/DMA still waits for the owner ("go on"/"wait").

**20:15 W3 bring-up MERGED (Ryzentosh-WIRELESS #21, 29df08f).** Lead does tools/ci.sh next, then pauses; TX ring/DMA (about the size of #19) waits for the owner's OK because of the weekly budget.

**20:xx W3 part 1 MERGED (Ryzentosh-WIRELESS #19, dc5289c).** #21 (bring-up sequence) approved, rebase + two low findings pending; then tools/ci.sh. Lead asked to pause new large coding to save the weekly budget.

**19:4x W2 MERGED (Ryzentosh-WIRELESS #18, ec3dd95).** #19 (W3 rings/parsers: 4 GB DMA-mask blocker fixed, not re-reviewed) and #21 (bring-up sequence, simulated chip) are drafts; one Fable pass over 396d211 + #21 next. CI there has no build/test step (asked for tools/ci.sh). Own driver still isn't loadable.

**19:27 W2 PR #18 at 162ef07 (delta review approve-with-conditions; one more small pass on af2499e..162ef07 required before I merge); OpenCore link test on KC copies passed 441/441 slots (kmutil not proven, negative control weak). W3 draft PR #19 (b6fcaa7) stacked on W2, Fable review next. First-boot checklist: make symbols + OpenCore log, Family UUIDs, kern.uuid set before probe.**

**W2 (WIRELESS #5) draft PR Ryzentosh-WIRELESS #18 (head 7e8418b):** 25G241 headers, guard, skeleton kext that matches nothing; first Fable review "changes requested" (two serious findings, fixed, not re-reviewed). Full link to be done by the Lead on copies of the KCs in temp/ (guard_paths hook unchanged); delta re-review approved; ADR-0001 amendment (kernel UUID guard key) accepted as proposed; W3 (#6) host parts started as draft.

**19:0x WIRELESS root cause (RB-W2 §16, 7deadec):** RxFillFail is NOT buffer refill (counts RX descriptor rejects, mostly not addressed to us; my buffer theory was wrong). Slow AirDrop: macOS stays in AWDL Low Power, 2 windows of 66 ms/s on ch 44 at 20 MHz; ping spikes: ROC grant latency ~139 ms, AP told asleep 202–236 ms per window; decay: the iPhone was removed for missing action frames. **Small patch can't reach the real-Mac bar; patch steps dropped. Own driver: W2 (#5) started (headers/guard/host tests, no kext load).** Interim choice for the owner: C′ (AirDrop ~0.5 MB/s, ping spikes) or 1.1.3 with the arg (clean Wi-Fi, no AirDrop); C′ stays unless they say otherwise.

**18:50 OWNER DECISION: "If it's not like a real Mac's we just make our own driver."** ADR-0001 option C stays the target; W2–W11 come off hold once the WIRELESS Lead's diagnosis says a small patch on 1.1.3 can't reach the real-Mac bar (recorded in DECISIONS.md).

**18:45 C′ running (1.1.3, offchan on, AP ch 100): AirDrop transfers but slow (0.72 MB/s, second file decays to 10–30 KB/s); speed and ping worse than 1.1.3 with the arg (87/36/268, ping 49 ms); RxFillFail grows fast (13,445 in 18 min).** Owner: no rollback, "I need it fixed". WIRELESS Lead tasked with root cause + local-only patch on 1.1.3 (GPL-2.0, never published here), Fable review, then EFI packages C″. B7 is in EFI/OC.bad. Lock held (PR #18). Continue from the Lead's report; owner is at the machine.

**18:23 owner said "shutdown" for the C′ boot; all Leads saved and stopped (WIRELESS bbfea8e, RB-W2 §15 draft).** After the boot: check 1.1.3 kexts + no amtk arg, Wi-Fi band/channel (it was on 2.4 GHz ch 1 after the router went back to Auto), then the tests from WIRELESS's list (bt_pcie_srs absent before any AirPods call; AirDrop 100 MB each way; §12 counters; pairing from the iPhone with time; speed after 30 min). C′ needs 5 GHz ch 52.

**18:18 C′ STAGED on internal (PR Ryzentosh-EFI #18, lock held for #18); B7 tree kept as EFI/OC.bad.** Owner delegated the choice ("I need everything working"). Sequence: known-good restored from OC.prev (9b97bf4a) and then C′ staged over it, so OC.prev = known-good. Verified after the write: 39/39 other files match, identity unchanged, Linux hash unchanged, one boot-arg removed. Owner: full power-off, PSU off ~30 s, F8 → internal; router must be back on Auto/52 (C′ reviewed only there) before testing.

**18:20 EFI judgement:** the two bluetoothd restarts ARE an abort (PR #20 comment); B7 not adopted, no AirPods calls until rollback; W7's condition (B7's BT fails) is met. Hypothesis: bt_pcie_srs=1 makes bluetoothd send ENA_WBS; 1.1.3 says "WBS / mSBC disabled by defaults write". 1.1.3 had one different restart on 11-27 (reason 654). Package trees re-hashed after the reboot: see below. WIRELESS corrected T1-on-36 as uninformative; next test is C′ (or W7), owner chooses.

**18:15 WIRELESS on B7 (RB-W2 §14): recommends NOT adopting B7.** The 17:34 bluetoothd restarts were triggered by an outgoing call with AirPods (mSBC/WBS vendor command unanswered, reason 3602; 2 of 2 calls), an abort criterion; "AirPods + mic OK" isn't confirmed by logs. AirDrop slowness: driver never leaves the AP primary (no off-channel); the iPhone was on 36 in 6 of 16 slots; primary 44 not required. Next proposed: (a) optional 30 s AirPods mic test on B7, (b) roll back to 1.1.3 with the AP left on ch 36 and run T1, (c) then AP back to Auto and C′. Waiting for the owner's choice; EFI Lead's judgement on abort pending. Lock held.

**18:02 AirDrop works on B7 with the router on ch 36–48, very slow (first transfers on this machine):** sharingd Mac→iPhone 155 B/s (1M bucket), iPhone→Mac 363 KB/s (20M bucket). Kernel logs AWDL channel mismatch (sequence expects 44/6, driver on 36): inferred cause of the slowness, sent to WIRELESS. iPhone Bluetooth and Continuity Camera unchanged. bluetoothd restarted 17:34/17:35 (none in 9 h of 1.1.3). B7 left running, lock held; results sent to WIRELESS and EFI.

**17:52 router moved by the owner's request to 5 GHz channel 36–48 (80 MHz; was Auto = 52–64), only that setting changed; Mac reconnected on ch 36.** Flag: bluetoothd pid 163 → 57532 (17:34:43) → 58260 (17:35:13), no crash report, exits after STATUS 712 events; stable since. Abort criterion in PR #20 ("bluetoothd pid changes"); compare with 1.1.3 logs. Owner asked about and retests AirDrop and iPhone Bluetooth now. Set the router channel back to Auto later (value 0).

**17:30 B7 owner results (ch 52, 35 min uptime, internal, boot report clean, bluetoothd pid 163 unchanged, 0 panics/crashes, 0 ping loss):** plain networkQuality x3 medians down 94.96 / up 42.4 / 360 RPM (runs up 38.3–43.9, RPM 228–402) vs 1.1.3 ch 52 baseline 98.8 / 45.5 / 377 → within the 90 % limits; Tx 576 MCS 5 (1.1.3: 867). Owner: AirDrop sees each other, not arriving (ch 52, expected); Clipboard 10/10 both ways; Handoff, AirPods + mic, AirPlay OK (Apple TV app AirPlay no, expected DRM); iPhone Bluetooth: iPhone sees the Mac, Mac doesn't see it, can't connect (1.1.3: same class of failure); mouse feels smoother; no stall in 35 min (not proof). Router still on ch 52: retest AirDrop and iPhone BT on ch 44. en1 Ierrs 0 (2.3.7 counts differently). Files: logs-local/ewifi3/b7/run.txt. Not adopted; lock held.

**16:57 B7 IS RUNNING** (boot 16:55:26; AirportMtkWlan/BtFw/BtPatcher 2.3.7 loaded, no Mtk 1.1.3 kexts; owner's shutdown at 16:54 took effect). Boot log shows Tx 432, ch 52, Bluetooth On, chipset SRS_7922, USB transport, bluetoothd pid 163, Wi-Fi up, first 2 MB download 6.9 MB/s. The stick is still mounted and the boot came ~40 s after the shutdown, so the "stick out, PSU off 30 s" conditions were probably not met: judge any wedge-like symptom with that in mind. Lock still held (PR #20). Next: owner's tests; abort criteria in PR #20; rollback on request.

**16:46 B7 STAGED on internal EFI/OC (owner present, go-ahead "let's try out your work"). EFI lock HELD by Root Orchestrator for Ryzentosh-EFI PR #20.** Verified after the write: config 5f255fc3…, 37/37 other files match, identity unchanged, Linux files unchanged (aggregate hash same), USB still 9b97bf4a…, vermilion/flags empty. Previous tree: EFI/OC.prev (9b97bf4a…) + backups-local/efi/20261201-164434. Settings backup made 16:5x in `.private/bt-backup-root` (root copy incl. pairing DBs, ownership.txt; chown to the user, so a restore must set owners back). Owner's screen is black (monitor, Mac still up on 1.1.3, macOS says display online); router still ch 52 at 16:50. Owner asked for a shutdown (~16:55, black screen); the next boot should be B7 from internal via F8, after PSU off ~30 s. Owner boots: full power-off, PSU off ~30 s, stick + backup disks out, F8 → internal. After the boot: read the boot report, check loaded kexts, run abort criteria from PR #20. Rollback: F8 → USB, then `tools/efi-stage --rollback --apply`, then release the lock. Leads idle (EFI, WIRELESS, GPU).

Control-plane issue: ownback/Ryzentosh#2. Owner budget at 08:00: session 97%, weekly 31% (reset in ~28 h, may be used up today), Fable 56% + one refill. Three Leads running, all report by t3_thread_send to this thread:
- **WIRELESS** (opus/high): re-evaluate AirportMtkWlan v2.3.5-awdl-beta1 + open PRs #42/#44. Candidate verdict ~12:00. The owner thinks we may return to it; an ADR-0001 change is the owner's call.
- **EFI** (opus/high): E-WiFi3 package due 15:30. I stage under the lock by ~16:30 after all reviews; the owner tests at 17:00.
- **GPU** (opus/xhigh): bridge 0005 RB, display-driver ADR, EDID parser with host tests.
Progress (Leads' reports, not re-checked by me):
- EFI M1: v2.3.5 imports all resolve on 25G241; AWDL ABI slot 300 still to check. Two packages: (1) Wi-Fi only with today's MtkWirelessBT, (2) plus the BT chain. v2.3.5's BT patcher has the #44 crash loop, so package 2 is not stageable without a WIRELESS-built fix. Nothing gets staged before the WIRELESS verdict; at most one package today. `amtk_awdl_offchan` drops with either package.
- DFS (code reading): AWDL is disallowed while associated on ch 52–144. WIRELESS asked to confirm. T1 (AP on ch 36–48) is the real AirDrop test; tell the owner at 17:00.
- **WIRELESS verdict (Ryzentosh-WIRELESS#16): B, full** = AirportMtkWlan PR #44 head a6e9098 (own build, without #42), conditional on two Fable reviews (code in WIRELESS, package in EFI). Binaries aren't redistributable (incomplete notices): hashes only in public. D (MtkWirelessWifi 1.1.3 without offchan=0 + Airport BT kexts) is prepared as the next candidate, dry run only. C (1.1.3) is the rollback. Test order at 17:00: step 0 without a reboot (AP ch 44 / 80 MHz on live 1.1.3, AirDrop + networkQuality), then B with a full power-off. ADR-0001 direction = owner.
- Boot-args bt_pcie_srs=1 bt-transport-override=0 (in that order) go into B as a test-only assumption; benefit unproven. New smallest candidate **C′** = today's tree minus amtk_awdl_offchan=0 (dry run; code reading says it allows AirDrop with the AP on ch 52, known cost: speed/disassociation risk). D = C′ + Airport BT kexts. Nobody has measured C′, D or B on this machine.
- **WIRELESS code review of B (Fable): GO with conditions** for one supervised boot (Ryzentosh-WIRELESS PR #17 draft, RB-W2 §11): BlueToolFixup/MtkWirelessBT/MtkWirelessWifi off; only keyboard+mouse on USB during the test; bt_pcie_srs=1 bt-transport-override=0 needed by code (not measured); Wi-Fi here is en1. Trap: the live bluetoothd has pages patched in memory by the loaded BT kexts, so check patterns against CodeDirectory pages. B still needs EFI's package review. WIRELESS ADR-0002 (proposed, option 3: keep ADR-0001 and use upstream facts plus interim kexts) goes to the owner at 17:00.
- **08:40 STAGING ON HOLD, do not stage B.** (1) C′/D review: C′ GO with conditions, D NO-GO; its D blockers sit in the BT pair that B also has (the MtkWireless maintainer attributes two kernel panics to AirportMtkBtPatcher, MtkWireless#11, 2026-11-23; version unknown), so B's GO is not unanimous. (2) Upstream published **v2.3.7-awdl-beta1** (and Wi-Fi-only v2.3.6) at 08:26 CET today. Per its notes it contains #44 and #42, so B (a6e9098, diverged) is superseded. My check: upstream AirportMtkBtPatcher 2.2.1 had a USB-descriptor panic, fixed by 347551f (PR #18, 11-21), which is an ancestor of B; not shown to be the same panics. Asked WIRELESS to re-evaluate v2.3.7, EFI to prepare **B7** only after that. Staging waits for the owner at 17:00 (panic risk accepted or C′ chosen). **No reboot or shutdown while the owner is AFK** (they said I may reboot, but nothing needs it, a reboot picks no disk, and the USB is the owner's only rollback).
- **C′ ready to stage if the owner picks it:** draft PR Ryzentosh-EFI #18, head d802e4f; my check: tree manifest 40/40, diff is exactly one token (`amtk_awdl_offchan=0` gone), BINARIES unchanged. Conditions and success/stop counters: RB-W2 §12 (AP stays on ch 52, own 1.1.3 baseline first; EFI Lead is recording the ch 52 baseline to logs-local/ewifi3/baseline-ch52/). Not staged.
- **Owner (phone, ~08:40):** keyboard and mouse are wired USB; "when the PC reboots it boots into the USB automatically"; work until 17:00. Evidence conflict, not to be raised as a question again: OpenCore logs are the test of which ESP booted, and today's 06:51Z and the 11-29 16:42Z logs exist only on the internal ESP (the USB has just one, 11-27). So don't rely on USB-first while a candidate is staged on internal, and stage only when the owner is at the machine. **Panic risk for the full v2.3.7 test accepted by the owner (~08:42: "If it panics, it panics").** That covers the supervised test; it doesn't replace the WIRELESS re-evaluation or the package review, and staging still waits until the owner is at the machine. GPU queue: display ADR, PR #18 review, RB-0004c, RB-0004d; EFI queue: ch 52 baseline, draft docs PR (acpi/*.dsl), B7 packages; stop 16:30.
- **1.1.3 baseline, ch 52** (2026-12-01 08:42, logs-local/ewifi3/baseline-ch52/, same session as the tests it must be compared with; owner not at the machine): down 98.8 / up 45.5 Mbps / 377 RPM medians of 3 (up ranged 42.4–51.1), Tx 867, MCS 9, ping 0/120 lost avg 1.60 ms, 0 deauth/disassoc, AWDL off-channel counters 0. Thresholds for B7/C′: 90 % of that session's own baseline (down 89, up 41, RPM 339), not the fixed 45/277. EFI docs PR Ryzentosh-EFI #19 (draft, removes acpi/*.dsl, not reviewed, no merge today).
- **v2.3.7 verdict (WIRELESS RB-W2 §13): B7 (official v2.3.7, Wi-Fi+BT) GO with conditions; W7 (v2.3.7 Wi-Fi + today's BT) GO with conditions, lower risk.** Panic report traced to patcher 2.2.1, fixed upstream and in B7. EFI Lead packages B7 (new PR) and W7 with their own Fable package reviews, gate 15:30. Order: T1 (1.1.3, ch 44) → B7 → W7 only if B7's BT fails; C′ (ch 52) is the alternative. Expectation: upstream v2.3.5 reporters still had no iPhone→Mac discovery.
- **Backup condition for B7/W7 is NOT fully met:** no Time Machine destination is configured on this Mac. I copied com.apple.Bluetooth.plist, SystemConfiguration and what NVRAM a non-root process can read to `.private/bt-backup-20261201-pre-B7` (gitignored); /Library/Bluetooth databases need root, and the NVRAM copy is partial. The owner does a root copy before the test (or accepts going without), see the 17:00 list.
- **B7 packaged** (draft PR Ryzentosh-EFI #20, head 980fd22, tree temp/ewifi3-B7 in the EFI worktree) and **W7** (draft PR #21, head 826569c, no bt args). Dry runs E3 only (Lead). Fable package reviews running, due 15:30; PR #16 superseded. Not staged.
- **B7 and W7 VERIFIED by me 09:12, ready to stage when the owner is at the machine** (package reviews APPROVE, no blockers; B7 not for adoption yet, W7 docs need fixes before merge). B7: PR #20 head 1569fb0, manifest 38/38, BINARIES 34/34, staged config 5f255fc3…, CI green. W7: PR #21 head 826569c, 40/40, 36/36, staged config 61837a2d…, CI green. Dry runs: E3 only, Kernel/Patch identical. Stage B7: `tools/efi-lock acquire --pr https://github.com/ownback/Ryzentosh-EFI/pull/20 --reason "E-WiFi3 B7: AirportMtk 2.3.7 Wi-Fi+BT"` then `tools/efi-stage ~/Projects/worktrees/Ryzentosh-EFI/feat-ewifi3-airportmtk-2f42a6cd59db4094/temp/ewifi3-B7/EFI/OC --apply --accept-issues "E3: known ResizeAppleGpuBars warning"`; W7 = pull/21 + ewifi3-W7 only after B7 is rolled back; C′ = pull/18 + ewifi3-C. Then re-hash every file on /Volumes/NO NAME. Heads must not move.
- FSCK0000.000 again in live MtkWirelessBT/Resources on internal (same bytes as google-libsbc-LICENSE.txt, dated 11-27 21:24). Harmless for boot; staging B7 removes that kext. No filesystem check by us (shared with Linux, owner decision).
- **12:30 check:** the 5-hour usage limit stopped the agents at 09:19; it reset at 12:30 and the GPU Lead resumed by itself (PRs #18/#19/#24–#27 all still draft, #18 fixes and ADR rewrite under way). EFI and WIRELESS are stopped as planned, verdict and packages were in before the limit. Wi-Fi watch had a gap 10:13–12:30, restarted to ~14:30 (no stall logged before the gap). Nothing to merge, lock free, both ESPs unchanged (9b97bf4a…). Next: 15:35 staging check, 17:00 owner.
- **Rescue fact (GPU Lead 12:45):** today's known-good runs with NVRAM `phxfb-squat=1` (EFI-injected PhxFBSquatter holds the framebuffer; the picture comes from VermilionAccel in the aux KC). Recovery/Safe Mode through it probably shows no picture [I, untested]; **Do NOT use Reset NVRAM or Safe Mode** (Lead's correction 13:20: the daemon log warns Reset NVRAM deletes phxfb-squat, which macOS can't set again; Safe Mode may count as a failed start). If a boot is dark: power-cycle and boot the USB. Normal rollback (full power-off, F8 → USB) doesn't depend on it. GPU: #18 fixed 1f413f5; ADR re-check running on c3ba106, status due 16:15.
- **14:35: GPU #27 merged; the display chain (#18, #24, #26, #25, #27) is complete.** #19 (ADR/RB docs) stays draft.
- **14:15: GPU main CI red at fb5bcec only because GitHub assigned no macOS runner (re-queued); #25 (d054cfc, Fable ready) waits for green CI, #27 after it; if no runner by 16:15 both wait for tomorrow.**
- **13:55: GPU #26 merged (fb5bcec): mode-ID defect of #24 fixed, #28 and #21 closed; user-space ID handling still open.** Next #25, #27.
- **13:40: GPU #24 merged (d0f3689).** Next #26, #25, #27; the mode-ID collision was a real defect in merged #24 (GPU #28; host code only, unused), fixed in #26 (1c5d69c, review running).
- **13:25: GPU #18 merged** (squash 2d3cb13, reviewed head e887c38; branch kept for the stack). Children order #24, #26, #25, #27, each with its own Fable ready on the final head. ADR-0001 re-check 3 "not yet" (two text blockers being fixed), status by 16:15. `.private` VFCT re-run for #27 allowed (pass/fail only).
- **Pre-boot check 13:40 (Vermilion hook):** no `run-once.sh` and nothing in `vermilion/flags` on internal or USB; DisableVariableWrite true and VermilionBoot present in live internal, live USB, B7, W7 and C′ trees. Repeat right before the owner boots. ADR-0001 (GPU): ready to be *shown*, Decision 1 "not ready for a decision"; 17:00 list: optional Recovery look (no Reset NVRAM, no Safe Mode), separate macOS test install (plan first), VRR floor, HDMI HDR@240 off, firmware source. #24 check running; #19 docs stay draft.
- The entry below is the earlier state, kept for its verification facts: 
- **B ACCEPTED as staging candidate** (Ryzentosh-EFI PR #16, head e90b048; Fable package review APPROVE for one supervised test boot; merge waits for its should-fixes and the owner's test). Verified by me 08:33: manifest 38/38, BINARIES 34/34, config diff exactly the 3 kext swaps + 3 boot-arg tokens, kernel-patches unchanged, dry run only E3. **Stage ~16:15 (not earlier)**: `tools/efi-lock acquire --pr https://github.com/ownback/Ryzentosh-EFI/pull/16 --reason "E-WiFi3 B"`, then `tools/efi-stage ~/Projects/worktrees/Ryzentosh-EFI/feat-ewifi3-airportmtk-2f42a6cd59db4094/temp/ewifi3-B/EFI/OC --apply --accept-issues "E3: known ResizeAppleGpuBars warning"`. Then re-check hashes on /Volumes/NO NAME; keep the lock during the test. Live before: both ESPs config 9b97bf4a…. Open reviewer points: USB class-out hook with a rare use-after-free, unmerged PR #44, unread parts of the Wi-Fi HAL, sleep/wake untested, wired USB keyboard+mouse needed.
- EFI Lead stopped (checkpointed). Owner rollback block and abort criteria are in the PR #16 body; after a rollback boot from the USB, **I** run `tools/efi-stage --rollback --apply` before anyone boots internal again.
- WIRELESS checkpoint: PR #17 draft (RB-W2, ADR-0002 proposed); doc review findings applied; decision table RB-W2 §8, failure signatures §11. **C′ and D need their own code review before staging** (C′ review requested, due ~15:00). bluetoothd identity: CDHash 4aa1a455… (the ceebf25e… hash in older text was wrong). 
- GPU milestone 2: PR #18 head c677d25, CI green (Lead), Fable review next. Owner command: `cd ~/Projects/worktrees/Ryzentosh-GPU/feat-17-edid-mode-list && make show` (expected last line starts "Summary: MATCH"; today's `make live` EDID is Vermilion's copy without the DisplayID 240 Hz block). Benchmark wording: through the iGPU loses 20.8 % Vulkan FPS (448.2 → 355.1); through-iGPU numbers are 3 runs, direct dGPU and iGPU-only are single runs.
- GPU milestone 3: RB-0006 pushed (branch research/m1-display-adr, 937bb22); ADR-0005 updated with the bridge 0005 facts and **stays proposed** because suspended-dGPU watts are unmeasured (captures F2/F3/F4/F7 would need one more Linux boot; owner to decide).
- Bridge task 0006 (HDMI HDR@240 4:2:2, measured bpc, GravityMark x3) is in tools/bridge/inbox, **not synced to the ESP and not scheduled**; ~12 min with the owner + ~17 min unattended. F4 (suspended watts) is a separate 0006b: BIOS change, cable move, wall meter.
- **GPU milestone 4:** draft PR Ryzentosh-GPU #19 (head 17b7925): GPU ADR-0001 display driver (proposed), RB-0006, RB-0007; Fable reviews of #18 and #19 running. **RETRACTED by the Lead after Fable review (both PRs "not yet"): do NOT put the (a)/(b)/(c) recommendation or G1/G2 to the owner.** G2 isn't inert (rebuilds the auxiliary KC that holds org.vermilion.accel, the known-good framebuffer); (a) can't work as described and G1 doesn't test it; the ADR missed boots without the auxiliary KC (Recovery would lose the picture with a static ignore-ndrv). The Lead rewrites the ADR; corrected owner text needs a fresh re-check. The list below is the old version, items 1 and 2 withdrawn: **Owner decisions to put at 17:00** (nothing picked): (1) display driver layout (a) EFI only with run-time class lookup / (b) one auxiliary-KC kext / (c) split, incl. SIP bits; (2) approve experiments G1/G2 (they build and load kexts); (3) VRR floor 48 (EDID) or 60; (4) HDMI HDR@240 off by default until a capture shows a picture; (5) firmware source (POST download with checksum or user-supplied); (6) `phxboot-off` during candidate boots. Facts for EFI-END-STATE when decided: `AAPL,iokit-ignore-ndrv` on the GPU path (never ship it statically: Recovery could lose the picture); macOS HDMI VRR/FRL flags are off by default.
- GPU progress 08:46 (recommendation since RETRACTED, see milestone 4): display ADR has plain-words half page and the Lead's labelled recommendation (G1/G2 first; then (b), (c) only if the base must start before the data volume mounts, (a) only if G2 fails); RB-0004c (Raphael iGPU via Apple's bundle: not recommended, doesn't block option A) and RB-0004d part 1 (FairPlay; Step 0 = 15-min owner playback checklist, no boot) written, unreviewed. Reviews of #18/#19 running. Fold RB-0004c/d into ADR-0004/0005 after review.
- GPU progress 09:10: draft PRs Ryzentosh-GPU #24–#27 (VRR/HDR variants, HDR packets, FRL selection, VBIOS connector table), host code, unreviewed. Lead read one file in .private (VFCT from the legacy dump): fine, ask first next time. Raphael VBIOS marks its DisplayPort output as USB-C, HBR3 capable (firmware statement; lanes/DSC/240 Hz untested).
- **Open architecture point (Lead, not yet checked by me):** IOGraphicsFamily, IOAcceleratorFamily2, IONDRVSupport, AppleGraphicsDeviceControl and IOAudioFamily are only in the System KC, and OpenCore links injected kexts against the Boot KC only. So the EFI-END-STATE rule "one GPU kext in EFI/OC/Kexts" may not be able to subclass IOFramebuffer/IOAccelerator. The display ADR compares options; changing EFI-END-STATE is then an owner decision.
- **EFI B package ready for review:** Ryzentosh-EFI PR #16 head a89d54d (binaries not in the repo, checked). All 9 AWDL vtable slots match; bluetoothd's 5 patterns occur once on clean pages; BlueTool's x86_64 skip string is unverified (open question for the review). C′ head d802e4f and D head 72beb92 are dry runs. Gate: Fable package review must cover the patched-page and conditions updates. I verify head, diff and hashes before staging; target ~16:30.
- GPU: M1 done as draft PR Ryzentosh-GPU#18 (EDID/CTA/DisplayID parser + link planner; issues #15–#17). Lead reports modes.txt reproduced 12/12 DP, 31/31 HDMI; privacy grep of the diff clean (93debf7); CI running, Fable review pending. Next: RB-0006, ADR-0005 text, display ADR.
- **Wi-Fi RX stall on live 1.1.3 (08:19):** downloads 11–55 KB/s, about 28 min after boot; Safari and T3 Connect were dead. A Wi-Fi off/on fixed it (12.7 MB/s). Cause unknown, one occurrence, not shown to be the driver. The ~4% en1 input errors also occur while downloads are fine (3.9% at 6.3 MB/s), so they do not explain it. Evidence in logs-local/netfix-20261201/, handed to WIRELESS. A temporary watch (`watch.sh`, reconnects after two bad readings) runs until ~10:17; restart it at each check until 17:00, then stop it (not a product).
- **Second stall, 13:14–13:16 (real):** airportd logged "Broken backhaul … tcp friction (strong)" and DNS failures at 13:14:56; two watch tests got 0 B/s, the watch cycled Wi-Fi and it recovered (6.1 MB/s). The 08:19 stall's metrics show L2DatapathStallCount 61. Association stayed up. Earlier notes that the stall hadn't come back, and that the logs were silent (zsh `log` builtin, use /usr/bin/log), were wrong. Slices: logs-local/netfix-20261201/syslog-*.txt (local only), handed to WIRELESS.
- **Owner (08:15):** the BIOS puts the USB first; a restart would boot the USB. This conflicts with the last two boot reports (booted_from: internal), so candidates are still picked by name with F8. I do not restart the machine. The owner is reachable via T3 Connect on their phone.
Facts: bridge 0005 is DONE (A, B, C + benchmarks, synced to logs-local/bridge/). **The last two boots (2026-11-29, 2026-12-01) report booted_from: internal**, so a USB fallback can't be assumed. Ask the owner whether that was F8 or the BIOS order; until then every boot instruction names the disk. Lead threads can finish without their report reaching me: check each Lead if a milestone time passes.

## Resume after the pause (2026-11-28, superseded by "Today")
The owner paused the project at 2026-11-28 ~00:25 to save tokens for other projects. All Leads are idle and checkpointed, and the EFI lock is free. **Internal EFI/OC = USB EFI/OC** = Ryzentosh-EFI b2b2252 (MtkWireless 1.1.3), tag known-good-2026-11-28. Normal boots use the USB, and no candidate is staged.
Decided just before the pause: **ADR-0004 = option A** (our own Metal drivers; AMFI relaxed as narrowly as possible; targeted exceptions are the aim; FairPlay stays a goal); MtkWireless 1.1.3 adopted (soak waived).
When the owner is back:
1. The owner runs **bridge 0005** in Omarchy (dGPU DP → dGPU HDMI → BIOS iGPU on + motherboard HDMI; then BIOS restored, cable back to DP, boot macOS normally). Then `tools/bridge-sync`; hand `logs-local/bridge/0005-display-outputs/` to the GPU Lead and the headless-dGPU power to ADR-0005.
2. GPU Lead (opus/high): the **display-driver ADR** (M1.0, ~1–1.5 sessions) using the 0005 data; then RB-0004c for the Raphael iGPU (ADR-0005); then RB-0004d (what AMFI relaxation breaks in FairPlay/DRM) and a design note on a targeted AMFI exception (possible Ryzentosh-AMFI; needs an owner decision on a new repo).
3. WIRELESS Lead: launch W2 (#5, ABI headers + guard). Give it the owner's T3 result (Universal Clipboard 10/10 both ways on 1.1.3).
4. PLATFORM: RyzentoshSSE removal as one EFI change, using the test plan on PLATFORM#4; FileVault one-shot test (owner decision).
5. EFI Lead: the small docs PR that removes acpi/*.dsl. ACPI Lead: its follow-up issues. Later: RB-0003c (SMBIOS), CPU/HV (max effort), POST.
6. Pacing: weekly budget is back to 100% at the reset. Keep ≤2–3 Opus at max/xhigh; briefs at high.

## Phase
**M0 → M1: Root Orchestrator in charge** (thread `mcp:launch:a7693a13…`, since 2026-11-27). Setup is complete and the Set-Up Agent Helper is settled. Current goal: RB-0004a and RB-0003a/b research, first EFI PR (E1, EFI#4), the owner's first USB-first boot.

## Done
- USB known-good seeded at `/Volumes/BIOS` (`EFI/KNOWN-GOOD.*`). **It hasn't been boot-tested yet.** ADR-0006 B-manual: the owner switches the BIOS to USB-first, and that first boot is the test.
- Legacy Vermilion evidence archived to `backups-local/legacy-vermilion/` (MANIFEST + SHA256SUMS). vermilion-xtx archived, ryzentosh-sse deleted (owner).
- `/ryzentosh` skill and references; models policy; registry; state; 11 subagents; hooks: path guard, secret guard, session banner, STATE write-back, reindex. Hook tests: 17/17 pass.
- Tools: `inventory.py`, `efi-lock`, `efi-stage` (dry run by default), `boot-report` (+ LaunchAgent `org.ryzentosh.boot-report`, verified), `ping`, `link-shared.sh`, `new-project.py`, `bootstrap.sh`, `bridge-sync`. Root helper `/usr/local/libexec/ryzentosh-priv` (passwordless sudo for that script only, owner-approved).
- Tooling (ADR-0002): codebase-memory-mcp, REA + Ghidra 12.2 / JDK 25, pr-review-toolkit, security-guidance, swift-lsp, MacPorts.
- Upstreams: 18 license-verified shallow clones in `repositories/` (`.agents/registry/upstreams.yaml`). **NootRX/NootedRed forbid AI use**, so they're never read.
- ADRs: 0001, 0002, 0006 (B-manual) and 0003 (T2 policy; the model is still proposed) accepted. 0004 bar accepted, delivery path proposed. 0005 proposed, leaning B.
- Linux bridge: `RYZENTOSH-BRIDGE/` on the internal ESP. Tasks 0001–0004 are waiting for an Omarchy boot.

## In flight (Root Orchestrator, 2026-11-27)
Threads and PRs: `.agents/state/threads.yaml`. Briefs and their issues: `docs/Research/briefs/README.md`.

- **E1 MERGED 2026-11-27 (PR ownback/Ryzentosh-EFI#7 squash 351b169; accepted by hash, no test boot; live on internal EFI/OC; lock still held for E-WiFi).** History below kept for reference. Dry run passed 14:11 on 9f5f681. The heads since then (9ecfae5, 452ff89) are docs only: the diff over EFI/OC, kernel-patches.json and BINARIES.sha256 is empty, so the dry run holds. The staged config.plist is byte-identical to the live one; the only tree difference is the empty, unused `EFI/OC/Resources/`. Boot-args: none dropped (`debug=0x100` until EFI#6; `phxdebug=1` until G-Switchover/E4; `amtk_awdl_offchan=0` → WIRELESS#1; `pci=0x8000000`, `ipc_control_port_options=0` → E4). AMD_Vanilla patches are injected by `tools/efi-stage` from the pinned recipe, never committed. **Waiting for the owner's USB-first boot** (the last boot, 12:52, was internal, BootOrder `%80%00`). Then: verify `booted_from: usb` → `tools/efi-lock acquire` → `tools/efi-stage <C>/EFI/OC --kernel-patches <W>/kernel-patches.json --apply --accept-issues "E3: known ResizeAppleGpuBars warning"` → ping "candidate staged, please boot internal" → check the report against the Lead's list. W = `~/Projects/worktrees/Ryzentosh-EFI/feat-4-import-live-efi-8ffeeda903979462`, C = `W/temp/e1-candidate`. Merge as **squash only** (early commits contain AMD_Vanilla entries).
- **RB-0003a/b done:** PR ownback/Ryzentosh-EFI#8 squash-merged (db9dea5) after two Fable reviews, issues #1/#2 closed, thread settled. Findings: no T2 device is emulated on the live system. RyzentoshSSE is an `AppleSSE`-named stand-in, ruled a workaround (→ PLATFORM#4). VirtualSMC is allowed if keys are backed by real hardware state. bridgeOS presence is not reported. Secure Boot Medium is blocked until E4, and Full/ApECID becomes an owner question then. MacPro7,1 still looks best (RB-0003c unblocked). All recorded in ADR-0003 "Applications of the policy".
- **AGDP (RB-0003a §1):** the live IOPlatformExpertDevice has `board-ix` and no `board-id`, but kernel patch 25 probably can't apply (AGDP is in the SystemKC), so the renamer is unknown and load-bearing. Restoring board-id may re-arm AppleIntelMCEInterruptController (panic risk). Its two test boots are queued as ROADMAP **E-AGDP** after E1. Prerequisite done 2026-11-27: the ESP's `OpenCore.efi` (9ef21f9d…) and `OpenRuntime.efi` are byte-identical to the official OpenCore 1.0.8 RELEASE, so the patcher is stock. The Lead's note: the existing RELEASE OC log (WARN level, runs past kernel load) has no failure line for patch 25, which argues against a no-op.
- **RB-0004a (dGPU#1)**, checkpointed (opus/max): the user-space half of Q1–Q7 is in draft PR ownback/Ryzentosh-dGPU#6 (head faaa679), the REA session is closed, and the raw evidence is in the worktree's gitignored `.private/`. The kernel half starts on resume. **KDK 25G241 installed 2026-11-27**, so the kernel half is unblocked (Lead told). The KDK includes AppleParavirtGPUIOGPUFamily, which matters for RB-0004b / option C.
- **Owner decisions recorded 2026-11-27** (`docs/LLMs/DECISIONS.md`): study policy (NootRX/NootedRed excepted); ADR-0006 B-manual; ADR-0003 accepted (no Apple Pay, Touch ID or forged SEP/FairPlay identity); ADR-0004 bar (stable = AMFI fully on); Ryzentosh-WIRELESS relicensed to GPL-3.0-only (WIRELESS PR #2, squash-merged 0244058); ADR-0005 decided by measurement (power-saving motivation; bridge 0004, RB-0005b/c).
- Tooling: `tools/efi-stage` refuses placeholder identity and a missing recipe, checks recipe edits, and with `--apply` refuses a Kernel/Patch that differs from live unless `--accept-patch-change` (8707257, cde59b1).
- **ADR-0005 leaning B** (owner data 2026-11-27: dGPU idle 30–50 W at 1440p/240, B ≈ 40% of today's idle, copy latency negotiable). It's accepted after bridge 0004 + RB-0005b verify. dGPU runtime power-down becomes an M1.5/M2 requirement.
- **Pacing (owner):** ≤2–3 Opus threads at max/xhigh at once, briefs at high, ping before the weekly limit runs out. Owner budget at 2026-11-27 ~14:30: session 58% (resets ~3.5 h), weekly 47%, weekly Fable 64% (reset ~4 d 21 h). Running now: dGPU#1 opus/max, EFI#4 and EFI#1+#2 opus/high (both nearly done). New threads: RB-0003c opus/high, PLATFORM sonnet/high.
- Bridge: tasks 0001–0004 are on the ESP (0002 needs the owner's yes; 0004 part B changes the refresh rate briefly and needs a yes).
- ownback/Ryzentosh#1: optional agent-set BootNext (owner approval first). Not scheduled.

**Docs alignment (owner request ~23:10):** control-plane README + docs/Humans/STATUS + skill references updated (e51c79f). All Leads (EFI, GPU, WIRELESS, PLATFORM, ACPI) told to open docs-only PRs; haiku docs Workers launched for CPU and POST. I merge each PR when it reports. Merged: WIRELESS#15 (88c6449), GPU#11 (a014d26), PLATFORM#7 (e93d08c), ACPI#7 (c6b1221), CPU#1 (87b9dbe), POST#1 (13669e8), EFI#14 (85c8a62; the EFI Lead rebases #13 next, then removes acpi/*.dsl in a follow-up). WIRELESS issues W2–W11 = #5–#14 (#10 tracks the bluetoothd workaround); #3 closed. W2 (#5, ABI headers + guard) is not launched yet: waiting for budget headroom after the docs round and the GPU gate check.

**Bridge 0005 (owner idea, 2026-11-27 ~23:55): display ground truth on all three outputs (dGPU DP, dGPU HDMI, iGPU HDMI), every mode + HDR/VRR, plus headless-dGPU power with the iGPU driving the display.** Synced to the ESP. Owner session: Omarchy → A → cable to dGPU HDMI → B → BIOS iGPU on + motherboard HDMI → C → BIOS restored, cable back → macOS with F8 → Internal (counts as soak boot #1). GPU PR #13 (B/C gate) + #14 merged (839d101, 6ed500d): B dead for gfx11, possible for the iGPU; C possible but huge; owner asked for a pros/cons list before deciding ADR-0004.

## Work plan (owner asked 2026-11-27 ~22:15; budget: session 70% left, weekly 40% for 4.5 d, Fable 60% + one refill kept in reserve)
GPU stays the main track (critical path; nothing else can replace Vermilion/AMFIPass), the smaller projects run in parallel on cheaper settings. Running: GPU Lead (opus/high, finishing RB-0004a, then proposes M1.0 next steps for my OK), WIRELESS #3 (opus/high, architecture + base choice), PLATFORM #1+#2 (sonnet/high, RB-0003e/f for PLATFORM#4), ACPI #1 (sonnet/high, import SSDTs). EFI Lead idle. **E-WiFi2 (MtkWireless 1.1.3) on internal, under test:** boot clean, both kexts 1.1.3, 97.9/50.7 Mbps (vs 94.5/42.5), 308 RPM (vs 418), Tx 867; 30-min ping 0/1800 lost, no resets/stalls, RxIRQRescues 5→14, RxFillFail 45412→47534 (logs-local/ewifi2/). Owner: AirDrop same, Clipboard both ways, BT same, AirPlay same, **Handoff failed once**; the owner says Continuity is flaky on every driver, so they're retrying Handoff. **Handoff works on retry (owner 23:0x) → PASS; results handed to the EFI Lead; the 24 h soak started** (every soak boot = F8 → internal; 3 cold + 3 warm; I check each boot report). Lock held for PR #13. **WIRELESS #3 result (PR WIRELESS#4, head 57f1919):** RB-W1 + ADR-0001 option C (our own driver; mt76/btmtk ISC ports + net80211; own host AWDL engine; MtkWireless 1.1.3 = study-only baseline; firmware embedded, licence check before first release). ADR-0001 **accepted** and PR WIRELESS#4 squash-merged (d386004); the Lead files W2–W11 and closes #3. W2 (ABI headers + guard) starts only when I launch it. AirDrop root cause: DFS ch 52 + offchan=0 → AWDL has no channel. Continuity Camera → GPU/RB-0003g (VideoToolbox: HEVC decode true, H.264 false). Optional owner tests: T1 (AP to ch 36–48) and T2 (iPhone pairing + HCI trace) open; **T3 done on 1.1.3: Clipboard 10/10 each way** (give it to the WIRELESS Lead with the W2 launch). owl registry entry lifted to copy-per-file (c4c3208). **Merged ~23:00:** GPU#6 RB-0004a (c63e4ee); PLATFORM#5 RB-0003e/f (e4d9cd1): RyzentoshSSE works by registry presence; libAppleSSE waits 30 s per call without AppleSSE; recommendation: remove the stand-in (EFI change after the Wi-Fi test; Lead posts the user-visible test on PLATFORM#4); FileVault provisionally class 1 (needs an owner one-shot test). ACPI#2 (3a32487): the two SSDTs imported, live ESP hashes identical; the Lead cuts v0.1.0. GPU Lead now on the B/C gate check (RB-0004b/c) + rename PR, sequential; display ADR next after my OK; X1 boot later (batched EFI candidate). Deferred: RB-0003c (SMBIOS model), CPU/HV (max-effort, after the GPU's M1.0), POST. Owner rule: Linux reboots unlimited; awake=ping, AFK=ping+wait, asleep=wait.

## Project layout change (owner, 2026-11-27 ~22:05)
Ryzentosh-dGPU → **Ryzentosh-GPU** (GitHub rename, local folder moved, worktree repaired, T3 project renamed; PR #6 kept). Ryzentosh-iGPU archived (issues → GPU #7-#9) and Ryzentosh-AIR archived (merged into WIRELESS); both T3 projects archived. **Ryzentosh-ACPI** created (MIT, public, T3 project mcp:8929991c…). Target EFI tree: `docs/Architecture/EFI-END-STATE.md`. TODO: tell the GPU Lead on its next resume (repo renamed; it now owns the iGPU briefs RB-0005a-c); EFI Lead later moves `acpi/` + SSDTs to Ryzentosh-ACPI (one EFI PR, after E-WiFi2 is settled).

## Reboot window (planned 2026-11-27)
Purpose: one owner session covers the BIOS change (USB first), the Omarchy bridge tasks (0001, 0003, 0004 part A) and the first boot test of the USB known-good. Leads were told to checkpoint (commit, push, update STATE, end their turn). **All Leads idle at ~14:42; the owner was pinged "Reboot window open".**
**Progress 20:18:** step 1 passed (boot-20261127-201549: booted_from usb; the two flags are the intended BIOS order change; no panics/crashes, same 15 kexts, 1440p@240), so known_good.boot_tested = true. Step 2: bridge 0001/0003/0004 (A+B) DONE, in logs-local/bridge/ (idle power follows mclk: ~10-14 W at 96 MHz, ~37-38 W at 456 MHz; 240 Hz mean 21-34 W; refresh rate barely matters). **E1 staged on internal EFI/OC at 20:17, lock held (EFI#7)**; **E1 accepted without a test boot** (owner rule 2026-11-27, DECISIONS "Test reboots": boot-relevant bytes identical to live). Next EFI change: E-WiFi (AirportMtkWlan v2.3.3-awdl-beta1 replacing MtkWirelessWifi), prepared by the EFI#4 Lead; its boot is the next owner reboot. Staged config.plist == previous (9b97bf4a…); only diff: restores MtkWirelessBT google-libsbc-LICENSE.txt, which the live tree had lost to a FAT fsck (FSCK0000.000). **E-WiFi (Ryzentosh-EFI#9, PR #10, head 3192937) staged on internal at 20:33, lock re-taken for PR #10**: AirportMtkWlan 2.3.3 AWDL beta (bundle com.flxxxxddd.AirportMtkWlan) replaces MtkWirelessWifi 1.1.1 (bundle com.dinovn.MtkWirelessWifi; note both publish IOClass `AirportMtkWlan`, so check bundle IDs), `amtk_awdl_offchan=0` dropped. Config diff verified: only Kernel/Add[5] + boot-args. Baseline on the old driver: logs-local/ewifi/ (down 94.5 / up 42.5 Mbps, RPM 418, ch 52 80 MHz ax, 867 Mbps). Fable review pending. Fable review (head e56fa02): CHANGES-REQUESTED on the test plan, no boot blocker. **Hold the reboot until the owner records an AWDL/Handoff/BT/sleep baseline on the old driver** (upstream AirportMtkWlan#24: AirDrop invisible on this build). Rule: anything worse than baseline → roll back, no merge. Promotion to USB needs a ≥24 h soak of normal use with 3 cold + 3 warm boots accumulated (no sleep test: sleep is turned off on this system; sleep/wake waits for M1.5). **Step 0 baseline posted** (EFI PR #10 issuecomment-7227118231; matrix updated e824e34): AirDrop discovery OK / no transfer, Handoff OK, Clipboard OK, BT AirPods OK / iPhone can't connect, AirPlay receive OK, Continuity Camera wired-only, no image (hypothesis: no HW HEVC decode, M4). **E-WiFi FAILED and was rolled back (21:20).** Internal boot 21:08 (boot-20261127-210900): clean boot, AirportMtkWlan 2.3.3 loaded. vs step 0: Universal Clipboard Mac→iPhone regressed, uplink 42.5→36.3 Mbps, responsiveness 418→245 RPM, Tx rate 867→432; the rest unchanged (AirDrop discovery yes, transfer no). `tools/efi-stage --rollback --apply`: internal EFI/OC = E1 again (config 9b97bf4a…), failed tree in EFI/OC.bad, the older OC.bad copied to backups-local/efi/OC.bad-before-ewifi-rollback. PR #10 comment issuecomment-7227370725, PR back to draft, lock released. **ESP cleanup (owner request, 2026-11-27 ~21:40, lock held and released):** 84 old opencore-*.txt logs removed from the ESP root (all 85 archived in backups-local/esp-cleanup-20261127/internal-opencore-logs.tar.gz; only this boot's log kept), EFI/OC.bad (rejected AirportMtkWlan tree) archived there and removed, redundant EFI/OC.prev (== OC) removed (efi-stage recreates it at the next staging). EFI/OC still = E1 (config 9b97bf4a…). Legacy `vermilion/` (208 KB: old Linux handoff notes, flags, benches) left on the ESP root: outside the writable paths, owner decides. Duplicate local boot report boot-20261127-132814 deleted. Note: the internal ESP isn't auto-mounted after boot; mount with `sudo -n /usr/local/libexec/ryzentosh-priv mount internal`. **E-WiFi2 (Ryzentosh-EFI#12, PR #13, head b1bb57b) STAGED on internal 21:26, lock held for PR #13.** Only the 4 MtkWireless files changed (1.1.3), config.plist byte-identical (9b97bf4a…), amtk_awdl_offchan=0 kept. Fable (medium) APPROVED for hardware test (S1: AP on DFS ch 52 + offchan=0 → no AWDL data channel, likely the 'discovery, no transfer' cause; posted on WIRELESS#1). All agents idle; owner pinged "reboot now, F8 → Internal" (owner asked to be told when and which disk). Test list + abort rules in PR #13. USB/internal MtkWireless 1.1.1 verified byte-identical to the official RELEASE zip (no hidden fork). Owner plan: pick the WIRELESS fork base from the tested candidates (ROADMAP M5), then our own MT7922 kexts, then AIR. Effort for the next review: medium. dGPU#1 checkpointed at cfb3316 (kernel half done; citation review to re-run from its .private/rb-0004a/review-brief.md). Not yet launched: RB-0003c (EFI#3) and PLATFORM threads; bridge 0005 (dGPU HDMI + iGPU HDMI) to draft. System volume renamed to "Macintosh HD" (owner request; it was "i have to reboot", which I misread as a message). Owner declined nothing on the c86e137 home-path leak ("it's alright"): scrubbed forward in 1bf8eb9, no history rewrite. Model/effort: Root Orchestrator claude-opus-5-5/high; EFI#4 Lead opus/high (E-WiFi), dGPU#1 opus/max. TODO: bridge 0005 (dGPU HDMI + iGPU HDMI captures, ROADMAP M1.0); kext currency review (MtkWirelessBT 1.1.3 out; Ethernet en0 has only IOSkywalkLegacyEthernet, no I225-V driver).
**After macOS is back (Orchestrator resume steps):**
1. `ls -td logs-local/boot-*` and read the newest `report.json`: it must show `booted_from: usb` and empty `flags`. If so, set `known_good.boot_tested: true` (+ date) in `.agents/state/efi-state.yaml`. If not, stop and diagnose before staging anything.
2. `tools/bridge-sync` → `logs-local/bridge/`. Read each `DONE`. Hand EDID/DCN/firmware facts to dGPU#1, the 0004 power numbers to ADR-0005, and `efibootmgr.txt` to ownback/Ryzentosh#1.
3. (Done: KDK 25G241 installed 2026-11-27 and dGPU#1 told.)
4. Resume dGPU#1 (RB-0004a, kernel half with the KDK). Launch RB-0003c (EFI#3, efi-config opus/high) and the PLATFORM thread (sonnet-5-5/high: RB-0003e/f + PLATFORM#4).
5. Stage E1 (see the E1 bullet above) and ping "candidate staged, please boot internal".

## Next (Orchestrator)
1. When the owner's USB-first boot report is in: set `known_good.boot_tested: true` if it's clean, then stage E1 (above).
2. After the reboot window: launch RB-0003c (EFI#3) and the PLATFORM thread (RB-0003e/f + PLATFORM#4). RB-0003d waits for E4.
3. After the owner's Omarchy session: `tools/bridge-sync` to pull outboxes 0001/0003/0004 into `logs-local/bridge/`; hand EDID/DCN/firmware facts to the dGPU Lead and the power numbers to ADR-0005.
4. When RB-0004a reports: re-decide ADR-0004's delivery path (with the architect), then queue RB-0004b/c.
5. When bridge 0004 (and later part C, RB-0005b/c) report: put the numbers in ADR-0005 and ask the owner to decide. Ryzentosh-AIR's license (GPL-2.0-only) is decided in its first ADR if it shares code with WIRELESS.

## Known issues on the live system (evidence for the roadmap)
- **Poster extensions crash-loop on the Vermilion graphics stack:** DynamicBackgroundPosterExtension (Messages backgrounds) and MercuryPosterExtension (wallpaper). This loads the CPU and spins the fans. The owner keeps Messages closed as a workaround. It's a dGPU parity test case, and the boot reporter counts it under `crashes_since_boot`.
- `amfi_relaxed: true` (AMFIPass + VermilionTrust loaded). ADR-0004 targets removing this.
- `ocvalidate`: `Booter/Quirks/ResizeAppleGpuBars = 10` ("unstable with sleep-wake").
- Live workaround: `/Library/LaunchDaemons/local.phxboot.plist` → `~/gpu/phxboot-navi31.sh`. Remove it together with its replacement.
- Leftover boot-args: `debug=0x100 amtk_awdl_offchan=0 phxdebug=1` (plus `-v keepsyms=1 pci=0x8000000 ipc_control_port_options=0`).
- The iGPU is disabled in the BIOS.
- `board-ix` instead of `board-id` on IOPlatformExpertDevice; X86PlatformPlugin runs the "Placeholder" profile (RB-0003a). The renamer is unknown; don't change it outside E-AGDP.
- Wi-Fi (MtkWirelessWifi, en1) dropped the link to the gateway for about 1–2 min on 2026-11-27 (gateway ping 100% loss, then recovered on its own). WIRELESS evidence; check `log show` around that time when the WIRELESS Lead starts.

## Owner asks (open)
- **BIOS: boot order USB first** (ADR-0006 B-manual). That reboot is also the first boot test of the USB known-good. The reboot interrupts running Lead threads; T3 autostarts and the Orchestrator resumes them.
- **Boot Omarchy** (F8 → internal Limine, LUKS) and run bridge tasks **0001, 0003 and 0004 part A** (read-only); 0004 part B changes the refresh rate briefly and needs the owner's yes. 0002 waits for a later decision.
- Low priority: accept the `xcode` plugin (M7).
- Answers pending: the iGPU target (ADR-0005, after the 0004 numbers), veto or keep the Vermilion board-config exception, and (optional) may I ask AMD-OSX for a license via an issue from the owner's account.

Model/effort this session: claude-opus-5-5 / high.
