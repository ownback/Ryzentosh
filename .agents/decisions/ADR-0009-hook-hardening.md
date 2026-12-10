# ADR-0009: Hook hardening (#78 PR B)

- **Status:** Accepted (pending owner approval of PR #83)
- **Date:** 2026-12-10
- **Refs:** ownback/Ryzentosh#78. Builds on ADR-0008 (EFI safety, fail closed). Where they differ, this ADR wins for hooks.

## Context

`guard_paths.py` checked only absolute targets. A relative write after a `cd` (`cd /Volumes/EFI && cp x EFI/OC/y`), a symlink into a protected root, or a write from a protected session cwd got through. The Linux mount of the shared ESP (`/boot`) and the Linux USB mount were not protected. `role_for()` called a control-plane worktree nested in the main checkout the Root Orchestrator. Long test logs filled context, and nothing checked that a tester actually ran tests.

## Decision

1. **Hook commands keep the main-checkout path** (`$HOME/Projects/Ryzentosh/.claude/hooks/...`), not `$CLAUDE_PROJECT_DIR`. A branch cannot weaken the guard it runs under. Consequence: hook changes take effect only after merge and a pull on each machine (bench Mac included).
2. **Target resolution:** relative targets resolve against the hook input `cwd` (it follows `cd` between calls; fallback `os.getcwd()`). `cd`/`pushd`/`popd` are tracked as a set of possible cwds: a cd that may not run (behind `&&`/`||`, in a group, pipeline or background job, or after `if`) keeps the old cwd as a candidate, and every candidate is checked (fail closed). `env -C`, `sudo -D` and `git -C` apply to one command; work-tree-writing git subcommands count as writes. Redirections on every segment (including `>&file`, `&>file`, `>|`) are checked; `sh -c` strings, `eval` and command/process substitutions are parsed recursively. Every target is checked both normalised and via `os.path.realpath`, so symlinks into protected roots are caught. After a `cd` that cannot be resolved (`$VAR`, backticks, `~user`, `cd -`), relative targets that name an ESP path or mount root (`EFI`, `OC`, `BOOT`, `loader`, `limine*`, `Volumes`, `boot`, `efi`) are blocked; other relative targets stay allowed so `cd "$dir" && make` keeps working. Remote `~` paths are allowed only while their normalised form stays inside the remote home. `sudo`/`doas`/`env`/`nohup`/`timeout` prefixes and shell keywords are stripped. ssh commands start in the remote home.
3. **Protected mounts:**
   - The shared ESP on Linux is `/boot` (`findmnt`: vfat). `/boot` and `/efi` get the internal-ESP rules: only `RYZENTOSH-BRIDGE/` is directly writable, and Limine/loader paths are never writable.
   - The USB on Linux is `/run/media/*/BIOS` (or `/media/*/BIOS`), matched by pattern, so no user names are committed.
   - `/Volumes/EFI` is an ESP mounted without its label. Its identity is unknown, so it is fully blocked.
4. **Read is not guarded.** Reads are harmless, and testers must verify staged bytes. A Read block would also push agents towards Bash workarounds.
5. **`permissions.deny`** (`Edit(//...)` rules for the USB, `/Volumes/EFI`, `/System`, `/Library`, plus `EFI/**`, `limine*` and `loader/**` under each internal-ESP mount, so the bridge stays writable) is defense in depth.
   - It lives in the branch's own `settings.json`, so a branch can edit it.
   - The main-path hook stays the authority.
   - There are no Read denies.
6. **Fail-closed vs fail-open:**
   - `guard_paths.py` fails closed: an internal error blocks the call.
   - New non-safety hooks (`trim_output.py`, `tester_gate.py`) fail open: errors exit 0.
   - python3 exits 2 for a missing script, and exit 2 blocks PreToolUse. A new hook that is not yet in main would therefore lock every session out. So every new hook entry uses `/bin/sh -c 'f=...; [ -f "$f" ] || exit 0; exec /usr/bin/python3 "$f"'`.
   - Guard entries stay unwrapped: a missing guard must block.
7. **Recovery from a guard false positive on main:** the owner edits or reverts it from a plain terminal outside Claude Code (hooks don't run there): `git revert <sha>` in the main checkout, or fix `.claude/hooks/` by hand, then pull on the other machine.
8. **`guard_secrets` `if` filter:** two entries, `Bash(git *)` and `Bash(gh *)`. A `Bash(git commit *)` filter would drop the `git -C <dir> commit` coverage, so it is not used. The script keeps its own filter. If the tester finds the coverage shrinks, the filter is dropped.
9. **`trim_output.py`** (PreToolUse Bash) rewrites plain test/build commands via `updatedInput`, without a `permissionDecision`.
   - The new command is a POSIX sh wrapper. It logs to `mktemp`, echoes the log path first, keeps `cd` in the current shell, preserves the exit code, and prints `tools/trim-output`'s view (`cat` if that tool is missing).
   - `tools/trim-output` shows logs of 150 lines or fewer in full. Longer logs get a header, every failure block (at most 40 lines each, 300 lines in total; a cap that hits is reported) and the last 100 lines.
   - `RYZ_NO_TRIM=1` opts out.
10. **`tester_gate.py`** (SubagentStop) acts only when `agent_type` is tester.
    - If the tester's transcript has no Bash test or build run, it blocks once (`stop_hook_active` allows the second stop).
    - It fails open.
    - With `RYZ_HOOK_DEBUG` set, it logs input keys to `logs-local/`.
11. **Owner attention (#78 item 7):**
    - The T3 sidebar is the channel.
    - Workflows `ask(...)` gates are trial only.
    - No Notification hook is installed. If one is added later, its matcher is `permission_prompt|agent_needs_input`.
    - See `t3-workflow.md`.

## Consequences

- Relative, symlinked and cwd-based writes to ESPs, the USB, `/System` and `/Library` are blocked on macOS and Linux. Edge cases (`git -C`, `sudo -D`, `env -C`, subshell scoping) are handled conservatively or not at all. This is a guard rail, not a security boundary.
- `role_for()` treats any linked worktree (git-dir ≠ git-common-dir) as a Project Architect. SessionStart and `stop_state.py` now behave correctly in nested control-plane worktrees.
- New hooks and guard changes need merge plus pull before they act. Tests (`tests/hooks/`) run the checkout's own copies.
