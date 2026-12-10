# ADR-0010: Hook hardening (#78 PR B)

- **Status:** Accepted (pending owner approval of PR #83)
- **Date:** 2026-12-10
- **Refs:** ownback/Ryzentosh#78. Builds on ADR-0008 (EFI safety, fail closed). Where they differ, this ADR wins for hooks.

## Context

`guard_paths.py` checked only absolute targets. A relative write after a `cd` (`cd /Volumes/EFI && cp x EFI/OC/y`), a symlink into a protected root, or a write from a protected session cwd got through. The Linux mount of the shared ESP (`/boot`) and the Linux USB mount were not protected. `role_for()` called a control-plane worktree nested in the main checkout the Root Orchestrator. Long test logs filled context, and nothing checked that a tester actually ran tests.

## Threat model (triage rule for this and every later guard finding)

- `guard_paths.py` is an **accident guard for cooperative agents, not a sandbox**.
- A gap gets fixed when it shows up in real usage (the tester's replay corpus of past commands) or is a common agent idiom.
- Everything else goes on the residual list below.
- **Residual (not handled, by design):**
  - interpreters, and piping into `sh`/`bash` (`… | sh`, `bash -s`, `python script.py`);
  - file writes from `python -c`/`perl -e`/`node -e` code;
  - base64 and eval-of-data (`eval "$(…)"`, decoded payloads);
  - rsync `-M`/`--remote-option` values (options passed to the remote rsync);
  - `$HOME`/`$PWD` rewrites through eval of literal strings built at run time, `mapfile`/nameref indirection or sourced files beyond the setter rules in Decision 2 below;
  - unicode separators and zero-width characters;
  - `CDPATH`;
  - `GIT_WORK_TREE`/`GIT_DIR` inherited from the outer environment for git write commands (the toplevel emulation already turns unknown when they are set);
  - script files and make recipes;
  - variables that are not literal assignments in the same command (inherited, `read`, loops), and assignments that may not run (a known value becomes unknown);
  - heredocs fed to shells (`bash <<EOF … EOF`) and `$(…)` inside unquoted heredoc bodies;
  - `$'…'` ANSI-C and `$"…"` locale quoting: decoded only as unknown (never decoded);
  - an unknown variable whose value contains `..` or `/` under a known, non-protected directory (S1 trade-off: deliberate, keeps backup/staging forms usable);
  - relative targets inside `find -exec`/`xargs` commands when the cwd is on an ESP;
  - a prompt-injected agent deliberately evading the guard.
- **What still holds against the residuals:**
  - The Edit-tool `permissions.deny` rules. They were verified enforced in bypassPermissions mode with headless `claude -p`.
  - Promotion and direct ESP/USB writes are owner-only steps.
  - The known-good USB is the rollback.
  - OS permissions on the mounts: the ESP needs root (`ryzentosh-priv`), and Linux mounts `/boot` with `fmask=0077`.

## Decision

1. **Hook commands keep the main-checkout path** (`$HOME/Projects/Ryzentosh/.claude/hooks/...`), not `$CLAUDE_PROJECT_DIR`. A branch cannot weaken the guard it runs under. Consequence: hook changes take effect only after merge and a pull on each machine (bench Mac included).
2. **Parsing and target resolution** (`guard_paths.py`):
   - **Lexing and parsing:** a quote-aware lexer and parser. Operators and redirections count only when unquoted. Heredoc bodies (`<<EOF`, `<<'EOF'`, `<<-EOF`) are skipped, including inside `$(…)` when finding its closing paren, so `git commit -m "$(cat <<'EOF' … EOF)"` with quotes or parens in the body parses correctly. Function bodies (`f() { …; }`, `function f { …; }`) are checked in place.
   - **Base directory:** relative targets resolve against the hook input `cwd`, which follows `cd` between calls (fallback `os.getcwd()`).
   - **Set of possible cwds:**
     - A `cd`/`pushd`/`popd` applies to the rest of its `&&` chain: inside the chain only its new directory counts, because the chain stops if the cd fails.
     - After `||`, `;`, a newline, the end of the list, a pipeline, a background job or an `if`/`while` condition, the earlier cwds stay candidates: a failed cd leaves the shell where it was. Every candidate is checked. This holds for every cd, `cd /abs` to an existing directory included, locally and over ssh (the round-3 "abs cd drops the old cwds" exception is gone).
     - `( … )` never changes the outer cwd, and a group's redirections resolve against the cwd outside the group.
   - **Symlinks:** every target is checked normalised and via `os.path.realpath`.
   - **Variables:**
     - Literal assignments in the same command (`V=…`, `export V=…`) are expanded in targets and cd arguments, and `X=$(mktemp …)` is a temp path.
     - `$HOME`/`~`, `$PWD` (from a single known cwd) and `$(git rev-parse --show-toplevel)` (walk up to `.git`, no git process) resolve too, but only if the command never mentions the name other than as a `$NAME` reference (assignment, export, env prefix, for/read/select target). The check runs on lexed words after quote removal (`export "HO"ME=`), recursing into substitutions and quoted shell strings. A name counts as set when it is assigned (`NAME=`, `NAME+=`, `NAME[i]=`), is the variable of for/select, or is an argument (base name, `HOME[0]` included) of read/getopts/mapfile/readarray/declare/typeset/local/export/readonly/unset/let or `printf -v`. Plain mentions (`git commit -m "explain the HOME variable"`) do not count. A setter with a quoted or dynamic name, a nameref (`declare -n`), `wait -p`, a `((…))` body naming one of them, and any `eval`/`source`/`.` command (whatever its argument) make all of them unknown; `command`/`builtin`/`exec` are skipped before the verb; any mention of `core.worktree` counts. The toplevel also needs `GIT_DIR`, `GIT_WORK_TREE` and `core.worktree` unset in the command and in the hook's environment. Otherwise the value is unknown.
     - `$'…'`, `$"…"` and a lone unquoted `$` are unknown values.
     - Any other `$(…)`, backtick or unknown variable makes the value unknown.
     - An assignment behind `&&`/`||` becomes unknown after its list.
   - **Unknown directory or value:**
     - An unknown prefix (the target starts with the unknown part), an unknown cwd, or a known directory that is an ancestor of a protected root (`/`, `/Volumes`, `/run/media/<user>`): the target is blocked if it names an ESP path or mount root (`EFI`, `OC`, `BOOT`, `BIOS`, `loader`, `limine*`, `Volumes`, `boot`, `efi`, or the Linux machine-id directory on the ESP).
     - An unknown suffix behind a known, unprotected directory is allowed (`backups-local/esp-$(date +%F)/EFI`, `staging/EFI/OC/Kexts/$k.kext`, `/tmp/stage-$$/EFI/OC`), unless `..` follows the unknown part and the path names an ESP path.
     - Inside a protected root the path rules decide: an unknown component directly under an ESP root is blocked, while an unknown final part under `RYZENTOSH-BRIDGE/` is allowed. A later literal ESP or never-touch component, or any `..`, after the unknown part is blocked.
     - Other unknown targets stay allowed, so `cd "$dir" && make` keeps working.
   - **Globs and braces:** brace groups (`{a,b}`) are expanded (linear-time matching; words without a comma group are skipped), and a glob that could expand into a protected root (`/Volumes/*/EFI/OC`, `/Vol*`) is checked as that root. Past 64 expansions or 4096 characters a word fails closed: each brace group becomes `*` and the glob rule applies.
   - **Arithmetic:** `(( … ))` and `$(( … ))` are arithmetic, so `<<` inside is a shift, not a heredoc. `$(…)` and backtick substitutions inside both forms (and inside `${…}`, e.g. `${x:-$(…)}`) are checked, and an unclosed one blocks (guard error, fail closed). The `((…))` command is read both ways: sh/dash/busybox treat it as nested subshells, so its body is also checked as commands (union); a body that is not valid command syntax is only arithmetic. A `$((…))` expansion is arithmetic only (`echo $(( 2 > 1 ))` is no redirection). A `$((` not closed by `))` is a command substitution.
   - **One-command directory changes:** `env -C`, `sudo -D` and `git -C` change one command's directory.
   - **git:** subcommands that write the work tree count as writes to it. This includes `--work-tree`, `-c core.worktree=` and `GIT_WORK_TREE`/`GIT_DIR` assigned in the command.
   - **Recursion:** `sh|bash|zsh|dash -c` strings (option values such as `-o pipefail` skipped), `eval`, `flock -c`, `env -S`, command and process substitutions, and ssh remote commands are parsed recursively. ssh's local redirections are checked locally, and wrappers before ssh are stripped.
   - **ssh remote paths:** ssh commands start in the remote home, and remote `~` paths must stay inside it. `scp`/`rsync` `host:path` operands are checked as remote paths.
   - **find and xargs:** `find -delete/-fprint/-exec/-execdir` and `xargs CMD` are checked: absolute targets, with `{}` meaning the find start paths.
   - **Wrappers:** sudo (also `--user X`), doas, env, nice, timeout, nohup, setsid, flock, ionice, stdbuf, time, busybox, caffeinate, command and exec are stripped. zsh `>!`/`>>!` count as redirections; a leading `//` is normalised to `/`.
   - **Copy sources:** reading from an ESP to back it up is core rollback workflow. The old "every argument, sources too" rule existed only because the destination can be ambiguous (code comment; no ADR states a read risk). Now:
     - Copy tools (cp, install, rsync, scp, ditto) check the last operand. The values of known options are consumed (scp `-o/-i/-P/-F/-c/-l/-J/-S`, rsync `-e/--rsh/--exclude/--include/--filter/-f/--files-from/--chmod/--chown/--port`, cp `-S/--suffix`, and so on). Path-valued options are checked as write targets: `-t`/`--target-directory` (then every operand is a source), rsync `-T`/`--temp-dir`, `--backup-dir`, `--partial-dir`, `--log-file`, `--write-batch`.
     - Arity comes from the man pages (GNU and BSD/macOS): a short letter or long option counts as a flag only if it never takes an argument (cp `--sparse`/`--no-preserve` and rsync `--info`/`--debug` take values; GNU optional `=`-only arguments such as `--preserve[=LIST]` never take the next word).
     - Every path argument is checked when the destination is ambiguous: an option of uncertain arity (unknown or abbreviated long option, unlisted short letter), a link-making copy (cp `-s`/`-l`, `--link`, `--symbolic-link`; install `-l`; rsync `--link-dest`/`--copy-dest`/`--compare-dest`), `install -d`, or fewer than two operands. `ln` always checks every argument and option value.
     - Tools that modify their sources (mv, `rsync --remove-source-files`, `tar --remove-files`, tar extract) always check every argument.
     - tar create checks its `-f` archive. tar extract checks every argument plus the extraction directory (`-C`, else the cwd candidates). GNU long-option abbreviations (`--ext`, `--rem`, `--cr`) are resolved; an unknown or ambiguous long option is treated like extract.
     - unzip checks its `-d` directory and members, dd its `of=`, and `plutil -o` its output.
     - `sed -i`/`perl -i` check only their file operands: the script (`-e`, `-f`, or the first operand) is not a path. Option bundles are parsed per letter, so attached scripts (`-e's/x/y/'`, `-es/a/b/`) and suffixes (`-i.bak`, perl `-pi`) are recognised. BSD `sed -i SUFFIX` takes the next word only if it is `''` or looks like `.bak` (never `./x`), and that word is still checked. An attached suffix (`-i'bak/*'`, `--in-place=`, perl `-i`) also checks the backup path: `*` becomes each file's name, and a suffix with `/` is also checked as a glob.
     - `sponge FILE` checks FILE.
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
8. **`guard_secrets` `if` filter: rejected because of coverage loss (#78 item 4d).**
   - The tester showed that `"if": "Bash(git *)"` / `"Bash(gh *)"` misses `/usr/bin/git commit`, `env FOO=1 git commit` and `bash -c 'git commit'`, all of which `guard_secrets.py` scans.
   - So there is one unfiltered entry, and the script filters internally.
9. **`trim_output.py`** (PreToolUse Bash) rewrites plain test/build commands via `updatedInput`, without a `permissionDecision`.
   - The new command is a POSIX sh wrapper. It logs to `mktemp`, echoes the log path first, keeps `cd` in the current shell, preserves the exit code, and prints the view of `tools/trim-output` from the hook file's own checkout (`cat` if that tool is missing).
   - `tools/trim-output` shows logs of 150 lines or fewer in full. Longer logs get a header, every failure block (FAIL, ERROR, `error:`, `error[E`, `npm ERR!`, `fatal:`, Traceback, …; at most 40 lines each, 300 lines in total; a cap that hits is reported) and the last 100 lines. Each run deletes `ryz-trim.*` logs older than 7 days.
   - `RYZ_NO_TRIM=1` opts out.
   - **Mac pending a zsh verification:** on Darwin the hook is a no-op unless `RYZ_TRIM_DARWIN=1`, because the bench Mac was unreachable.
10. **`tester_gate.py`** (SubagentStop) acts only when `agent_type` is tester (or `*:tester`).
    - If the tester's transcript has no Bash command that executes a test, build or on-target check, it blocks once (`stop_hook_active` allows the second stop).
    - Matching is on the command head after `&&`/`;`/`|`, assignments and wrappers, so a mention such as `grep -rn unittest docs/` does not count. Counted: `python -m unittest|pytest`, pytest, `tools/ci.sh`, make, xcodebuild, `swift build|test`, `cargo build|test`, ctest, `npm test`, `go test|build`, ninja, `cmake --build`, and the on-target checks kextstat, kmutil, ioreg, `log show|stream` and system_profiler (locally and over ssh). `sh -c`, `bash -lc` and `ssh '…'` strings are searched recursively; heredoc body lines are ignored.
    - It fails open.
    - With `RYZ_HOOK_DEBUG` or `RYZ_HOOK_DEBUG_LOG` set, it logs input keys (never values) to `$RYZ_HOOK_DEBUG_LOG`, else to `logs-local/hook-debug.jsonl`.
11. **Owner attention (#78 item 7):**
    - The T3 sidebar is the channel.
    - Workflows `ask(...)` gates are trial only.
    - No Notification hook is installed. If one is added later, its matcher is `permission_prompt|agent_needs_input`.
    - See `t3-workflow.md`.
12. **Role detection and `stop_state.py` (behaviour change):** `role_for()` treats any linked worktree (git-dir ≠ git-common-dir, including one nested in the main checkout) as a Project Architect.
    - `stop_state.py` therefore now reminds every linked-worktree thread once per session about uncommitted work.
    - It never blocks the main checkout.
    - Covered by `tests/hooks/test_stop_state.py`.

## Verification in T3

Collected in the PR #83 T3 thread, using a gitignored `settings.local.json` with hot-reload confirmed:
- **Trim:** the rewrite was applied without a `permissionDecision`; `[trim] full log:` was shown.
- **SubagentStop:** it fired with `agent_type: "tester"`. The gate allowed a tester that had run the tests. In headless `claude -p`, it blocked once for a tester that had not.
- **Notification:** no Notification event was logged during the session, so item 7 stays docs-only and the hook stays disabled.
- **Guard replay:** the guard was replayed against 3000 real past commands (tester corpus, not committed). Compared with `origin/main`:
  - No false positive is newly blocked.
  - The newly blocked commands are true writes that the old guard missed through variables or `sh -c`: a USB promotion, ESP `rm`, and a Preboot write.
  - There are no guard errors.

## Consequences

- Relative, symlinked, variable-based and cwd-based writes to ESPs, the USB, `/System` and `/Library` are blocked on macOS and Linux for the common idioms. The residual list above is accepted: this is a guard rail, not a security boundary.
- Backups from an ESP or the USB with `cp`/`rsync`/`tar` work again when the destination is unambiguous.
- New hooks and guard changes need merge plus pull before they act. Tests (`tests/hooks/`) run the checkout's own copies.
