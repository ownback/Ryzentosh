#!/usr/bin/python3
"""PreToolUse guard for writes to ESPs, /System and /Library/Extensions.

Rules (see .agents/skills/ryzentosh/references/efi-and-boot.md; ADR-0008, ADR-0010, fail closed):
- Internal ESP (macOS /Volumes/NO NAME; Linux /boot or /efi): never-touch paths (Limine/Linux) are always blocked with
  "never allowed". Every other write is blocked for every session too, except the Linux bridge mailbox
  RYZENTOSH-BRIDGE/. Agents stage only through tools/efi-stage, which writes in-process (not through a tool call)
  after checking the EFI lock and --pr.
- USB known-good ESP (/Volumes/BIOS, /run/media/<user>/BIOS, /media/<user>/BIOS): always blocked; agents promote
  only through tools/efi-stage --promote, which writes in-process (ADR-0012). An unlabelled ESP (/Volumes/EFI): always blocked.
- /System: always blocked. /Library/Extensions, /Library/LaunchDaemons, /Library/LaunchAgents: always blocked (owner step).
- The same rules apply to commands sent over ssh (the remote command is parsed the same way).
- Parsing (ADR-0010): a quote-aware lexer and parser (operators and redirections only when unquoted; heredoc bodies
  skipped, also inside $(...); function bodies checked in place; braces expanded; globs that could match a protected
  root checked as that root). Relative targets resolve against the hook input `cwd` (fallback: os.getcwd()). The guard keeps a set of
  possible cwds: a cd applies to the rest of its `&&` chain; after `||`, `;`, the end of the list, a pipeline, a
  background job or an if/while condition the earlier cwds stay candidates. Every target is checked against every
  candidate, normalised and through os.path.realpath (symlinks into protected roots). `( )` never changes the outer
  cwd; a group's redirections resolve against the outer cwd. Literal assignments (`V=...`, `export V=...`) in the
  same command are expanded in targets and cd arguments; `$(mktemp ...)` is a temp path; any other `$(...)`, backtick
  or unknown variable makes the value unknown. `env -C`, `sudo -D` and `git -C` change one command's directory; git
  subcommands that write the work tree (also via --work-tree, -c core.worktree=, GIT_WORK_TREE/GIT_DIR assigned in
  the command) are writes to it. `sh|bash|zsh|dash -c` strings, `eval`, `flock -c`, `env -S`, `$(...)`, backticks,
  `<(...)`/`>(...)` and ssh remote commands are parsed recursively; ssh's local redirections are checked locally.
  `find -delete/-exec/-fprint` and `xargs CMD` are checked (absolute targets; `{}` = the find start paths). Wrappers
  (sudo, doas, env, nice, timeout, nohup, setsid, flock, ionice, stdbuf, time, busybox, command, exec) are stripped.
  An unknown prefix, cwd or root-ancestor directory blocks a target naming an ESP path or mount root (EFI, OC, BOOT,
  BIOS, loader, limine*, Volumes, boot, efi); an unknown suffix behind a known unprotected directory is allowed;
  inside a protected root `..` or a literal ESP component after the unknown part blocks (see _unknown_verdict).
  Remote (ssh) commands start in the remote home and `~` paths must stay inside it. Reads (the Read tool, cat, ls, plutil -p) stay unguarded.
- Destructive disk commands (diskutil erase*/partition*/apfs delete*, newfs, dd of=, gpt, nvram -c) are blocked:
  they need recorded owner approval, and the owner runs them or prefixes RYZENTOSH_OWNER_APPROVED=1 after approving in chat.
  The prefix applies only to this check, which runs after the path checks; it never unlocks a path block.
- Copy tools (cp, install, rsync, scp, ditto): the destination is the last operand and sources are not checked
  (backups from an ESP are rollback workflow). Known option values are consumed; path-valued ones (-t/--target-
  directory, rsync -T/--temp-dir/--backup-dir/--partial-dir/--log-file/--write-batch) are checked as targets.
  An unknown option, a link-making copy (cp -s/-l/--link/--symbolic-link, rsync --link-dest/--copy-dest/
  --compare-dest), install -d or fewer than two operands: every path argument is checked, sources included.
  ln: every argument. sed/perl -i: file operands only (attached -e/-f scripts and -i suffixes parsed per letter).
  mv, rsync --remove-source-files, tar --remove-files/extract, cpio, pax, 7z, curl and wget: every path argument.
  tar create checks only its -f archive; unzip its -d directory and members; dd its of=; plutil -o its output.
- Fail closed: if evaluating a tool call raises, the call is blocked ("guard error, blocked for safety"). A payload
  that is not a JSON object, or a Bash call without a command, is not guarded (as before).
This is a guard rail against mistakes, not a security boundary.
"""
import os
import re
import sys
from fnmatch import fnmatchcase

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from ryz_common import (ESP_INTERNAL_MOUNTS, ESP_NEVER, ESP_UNKNOWN, ESP_USB_PATTERNS, ESP_WRITABLE,  # noqa: E402
                        ESP_WRITABLE_RE, block, read_input)

data = read_input()
if not isinstance(data, dict):
    sys.exit(0)  # not a tool-call payload: nothing to guard (benign, as before)
tool = data.get("tool_name", "")
inp = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
TEST_FAULT = os.environ.get("RYZENTOSH_GUARD_TEST_FAULT") == "1"  # tests only; a fault can only cause a block


def _test_fault(where):
    if TEST_FAULT:
        raise RuntimeError("injected test fault in %s" % where)


USB_RE = re.compile(r"^(?:%s)(?=/|$)" % "|".join(ESP_USB_PATTERNS))


def esp_rel(path):
    """Return (kind, base, rel) for a path on an ESP; kind is 'internal', 'usb' or 'unknown'."""
    for base in ESP_INTERNAL_MOUNTS:
        if path == base or path.startswith(base + "/"):
            return "internal", base, path[len(base):].lstrip("/")
    for base in ESP_UNKNOWN:
        if path == base or path.startswith(base + "/"):
            return "unknown", base, path[len(base):].lstrip("/")
    m = USB_RE.match(path)
    if m:
        return "usb", m.group(0), path[m.end():].lstrip("/")
    return None, None, None


REF = "See .agents/skills/ryzentosh/references/efi-and-boot.md."


def check_path(path, how):
    _test_fault("check_path")
    path = os.path.normpath(os.path.expanduser(path))
    kind, base, rel = esp_rel(path)
    if kind == "internal":
        if any(rel == n or rel.startswith(n + "/") for n in ESP_NEVER) or rel in ("", "EFI"):
            block("%s on '%s' is never allowed: the internal ESP is shared with Linux (Limine). "
                  "Only EFI/OC*, opencore-*.txt and RYZENTOSH-BRIDGE are ever writable, and only RYZENTOSH-BRIDGE "
                  "directly." % (how, path))
        ok = any(rel == w or rel.startswith(w + "/") for w in ESP_WRITABLE) or ESP_WRITABLE_RE.match(rel)
        if not ok:
            block("%s on '%s' is outside the writable ESP paths." % (how, path))
        if rel.startswith("RYZENTOSH-BRIDGE"):
            return
        block("%s on '%s' is blocked for every session: agents write the internal ESP only through tools/efi-stage "
              "(EFI lock + --pr). %s" % (how, path, REF))
    if kind == "usb":
        block("%s on the known-good USB '%s' is blocked for every session: agents promote to the USB only through "
              "tools/efi-stage --promote (EFI lock + --pr, ADR-0012). %s" % (how, path, REF))
    if kind == "unknown":
        block("%s on '%s' is blocked for every session: an ESP mounted without its label has an unknown identity "
              "(the internal ESP is /Volumes/NO NAME on macOS and /boot on Linux; the USB is BIOS). %s"
              % (how, path, REF))
    if path.startswith("/System/") or path == "/System":
        block("%s on '%s': /System is sealed. Never write there." % (how, path))
    for p in ("/Library/Extensions", "/Library/LaunchDaemons", "/Library/LaunchAgents"):
        if path == p or path.startswith(p + "/"):
            block("%s on '%s' changes the live system and is blocked for every session: it is an owner step. %s"
                  % (how, path, REF))


DESTRUCTIVE = re.compile(
    r"\bdiskutil\s+(erase\w*|partitionDisk|zeroDisk|secureErase|reformat|apfs\s+(delete\w*|eraseVolume)|"
    r"splitPartition|mergePartitions|resizeVolume|addPartition)\b|\bnewfs_\w+|\bgpt\s+(add|remove|destroy|create)\b|"
    r"\bdd\b[^|;]*\bof=/dev/|\bnvram\s+-c\b|\bfdisk\b.*-[ey]|\bcsrutil\s+(disable|enable|clear)\b|"
    r"\bmkfs(\.\w+)?\b|\bwipefs\b|\bsfdisk\b|\bblkdiscard\b|\bsgdisk\b[^|;]*\s-[Zzodn]\b|"
    r"\bparted\b[^|;]*\b(mklabel|mkpart|rm|resizepart)\b|\befibootmgr\b[^|;]*\s-[BbnoCc]\b")
PROT = re.compile(r"^(?:%s|/System|/Library/(?:Extensions|LaunchDaemons|LaunchAgents))(?:/|$)" % "|".join(
    [re.escape(b) for b in ESP_INTERNAL_MOUNTS + ESP_UNKNOWN] + list(ESP_USB_PATTERNS)))
ALL_ARGS_ARE_TARGETS = {"rm", "rmdir", "mkdir", "touch", "chmod", "chown", "chflags", "tee", "truncate", "bless",
                        "PlistBuddy", "/usr/libexec/PlistBuddy", "plutil", "sed", "perl", "xattr", "kmutil", "launchctl",
                        "mktemp", "mkfifo", "sponge"}
# Copy tools whose destination is the last operand. Their sources are exempt only when the destination is
# unambiguous: no target-directory option (-t, bundled `-vt`, --t... abbreviations), no option after the first operand,
# and at least two operands. Otherwise every path argument is checked, sources included (fail closed): bundled short
# options and GNU long-option abbreviations make "which token is the target" unreliable. Commands that modify their
# sources (mv, rsync --remove-source-files, tar --remove-files) always check them.
COPY_DEST_LAST = {"cp", "gcp", "install", "ginstall", "rsync", "scp", "ditto"}
WRITERS = {"cp", "gcp", "mv", "gmv", "ln", "gln", "install", "ginstall", "rsync", "scp", "ditto", "tar", "gtar",
           "bsdtar", "unzip", "dd", "cpio", "pax", "7z", "7za", "curl", "wget"}
WRITER_HOW = ("Bash copy/write (every path argument of a copy, archive or download tool is checked when the "
              "destination is ambiguous or sources are modified)")
CD_VERBS = ("cd", "pushd", "popd")
# Words that may precede a command. CONTROL_KEYWORDS make what follows conditional (it may not run).
CONTROL_KEYWORDS = {"if", "then", "else", "elif", "do", "while", "until", "!", "for", "case", "select"}
SHELL_KEYWORDS = CONTROL_KEYWORDS | {"{", "(", "nohup", "noglob", "nocorrect", "busybox"}
DECLARE = {"export", "declare", "typeset", "local", "readonly"}
SHELLS = {"sh", "bash", "zsh", "dash", "ksh", "mksh"}
SHELL_OPTS_WITH_VALUE = {"-o", "+o", "-O", "+O", "--rcfile", "--init-file"}
SUDO_OPTS_WITH_VALUE = set("ugpChrtTUR")
SUDO_LONG_WITH_VALUE = {"--user", "--group", "--prompt", "--close-from", "--host", "--role", "--type", "--other-user",
                        "--command-timeout"}
ENV_OPTS_WITH_VALUE = {"-u", "-P", "--unset"}
GIT_OPTS_WITH_VALUE = {"--git-dir", "--namespace", "--exec-path", "--config-env", "--super-prefix"}
# git subcommands that write the work tree (checked as a write to the work tree directory).
GIT_WRITES = {"checkout", "switch", "restore", "reset", "clean", "rm", "mv", "apply", "am", "merge", "pull", "stash",
              "init", "clone", "worktree", "cherry-pick", "revert", "rebase", "submodule"}
XARGS_OPTS_WITH_VALUE = {"-I", "-n", "-P", "-L", "-s", "-d", "-E", "-a", "-J", "-R", "-S", "--arg-file", "--max-args",
                         "--max-procs", "--delimiter", "--replace", "--max-lines", "--max-chars", "--eof"}
SSH_OPTS_WITH_VALUE = set("bcDEeFIiJLlmOopQRSWw")
# Unknown cwd or unknown value: a target naming an ESP path or a protected mount root (component-anchored,
# case-insensitive) is blocked; other targets stay allowed (`cd "$dir" && make` must keep working).
# Bare top-level never-touch directories from ESP_NEVER (the Linux machine-id directory): one source of truth.
_NEVER_DIRS = "|".join(re.escape(n) for n in ESP_NEVER if "/" not in n and "." not in n and n != "loader")
EFI_LIKE = re.compile(r"(^|/)(EFI|OC|BOOT|BIOS|loader|Volumes|efi|%s)(/|$)|(^|/)limine" % _NEVER_DIRS, re.I)
# A literal component after an unknown part inside a protected root that names an ESP or never-touch path.
NEVER_COMPONENT = re.compile(r"^(EFI|OC|OC\.\w+|BOOT|loader|Linux|arch|limine.*|%s)$" % _NEVER_DIRS, re.I)
# Concrete protected roots (with * for a user-name component), for globs and ancestor checks.
PROT_ROOTS = list(ESP_INTERNAL_MOUNTS) + list(ESP_UNKNOWN) + [
    "/Volumes/BIOS", "/run/media/*/BIOS", "/media/*/BIOS", "/System", "/Library/Extensions", "/Library/LaunchDaemons",
    "/Library/LaunchAgents"]
UNKNOWN = object()  # resolve() marker: EFI-like target with an unknown directory or value
# Markers inside expanded words: a command substitution result, an unknown variable, a literal '$'.
SUBC, UNK, LIT, TOP = "\x01", "\x02", "\x03", "\x04"  # TOP: $(git rev-parse --show-toplevel)
MAX_NEST = 8
OPS = ("&&", "||", ";;", "|&", ";", "|", "&", "\n", "(", ")")
WRITE_REDIRS = (">", ">>", ">|", ">!", ">>!", "&>", "&>>", "<>", ">&")


# ---------------------------------------------------------------- lexer
class ShellSyntaxError(ValueError):
    """Unparseable shell text (an unclosed substitution in arithmetic or `${...}`)."""


class Word(object):
    """A shell word after quote removal. `$` that the shell would expand stays '$'; quoted or escaped dollars are LIT;
    each command/process substitution is SUBC (or the temp path of a `$(mktemp ...)`) and its body is in `subs`."""

    def __init__(self):
        self.parts, self.subs, self.quoted = [], [], False
        self.arith = []  # `((...))` / `$((...))` bodies: also checked as commands (sh/dash nested subshells)

    @property
    def text(self):
        return "".join(self.parts)


def _heredoc_delim(c, j):
    """The delimiter word of a heredoc starting at c[j] (quotes removed) and the index after it."""
    out, n = [], len(c)
    while j < n and c[j] not in " \t\n;&|()<>":
        if c[j] in "'\"":
            k = c.find(c[j], j + 1)
            k = n if k < 0 else k
            out.append(c[j + 1:k])
            j = k + 1
        elif c[j] == "\\" and j + 1 < n:
            out.append(c[j + 1])
            j += 2
        else:
            out.append(c[j])
            j += 1
    return "".join(out), j


def _skip_heredocs(c, i, heredocs):
    """Skip the bodies of pending heredocs starting at c[i] (just after a newline); return the index after them."""
    n = len(c)
    for delim, strip_tabs in heredocs:
        while i < n:
            j = c.find("\n", i)
            line = c[i:] if j < 0 else c[i:j]
            i = n if j < 0 else j + 1
            if (line.lstrip("\t") if strip_tabs else line) == delim:
                break
    return i


def _match_close(c, i):
    """Index of the ')' closing a '(' that ends just before c[i] (quote, nesting and heredoc aware); len(c) if
    unclosed. Heredoc bodies (`<<EOF`, `<<'EOF'`, `<<-EOF`) inside the substitution are skipped."""
    depth, q, heredocs = 1, None, []
    while i < len(c):
        ch = c[i]
        if q == "'":
            if ch == "'":
                q = None
        elif ch == "\\":
            i += 2
            continue
        elif q == '"':
            if ch == '"':
                q = None
            elif c.startswith("$(", i):
                i = _match_close(c, i + 2) + 1
                continue
        elif ch in "'\"":
            q = ch
        elif ch == "`":
            i = _backtick_end(c, i + 1) + 1
            continue
        elif c.startswith("((", i) and _arith_end(c, i) is not None:
            i = _arith_end(c, i) + 1
            continue
        elif c.startswith("<<", i) and not c.startswith("<<<", i):
            j = i + 2
            strip = c.startswith("-", j)
            j += 1 if strip else 0
            while j < len(c) and c[j] in " \t":
                j += 1
            delim, i = _heredoc_delim(c, j)
            if delim:
                heredocs.append((delim, strip))
            continue
        elif ch == "\n" and heredocs:
            i = _skip_heredocs(c, i + 1, heredocs)
            heredocs = []
            continue
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return len(c)


def _arith_end(c, i):
    """For `((` at c[i]: index of the closing `))` when it is an arithmetic command/expansion, else None (then it is
    nested subshells, like bash decides). Quote aware; `<<` inside is a shift, never a heredoc."""
    depth, j, n = 0, i, len(c)
    while j < n:
        ch = c[j]
        if ch == "\\":
            j += 2
            continue
        if ch in "'\"":
            k = c.find(ch, j + 1)
            if k < 0:
                return None
            j = k + 1
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 1:
                return j + 1 if c.startswith(")", j + 1) else None
        j += 1
    return None


def _backtick_end(c, i):
    while i < len(c):
        if c[i] == "\\":
            i += 2
            continue
        if c[i] == "`":
            return i
        i += 1
    return len(c)


def _brace_end(c, i):
    """Index of the '}' closing a `${` whose body starts at c[i]."""
    depth = 1
    while i < len(c):
        if c[i] == "\\":
            i += 2
            continue
        if c[i] == "{":
            depth += 1
        elif c[i] == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return len(c)


def _mktemp_value(body):
    """`$(mktemp ...)` is a fresh temp path; its template, if it has a directory, says where."""
    toks = split_words(body)
    if not toks or os.path.basename(toks[0]) not in ("mktemp", "gmktemp"):
        return None
    for i, t in enumerate(toks[1:], 1):
        if t in ("-p", "--tmpdir") and i + 1 < len(toks):
            return toks[i + 1].rstrip("/") + "/ryz-mktemp"
        if t.startswith("--tmpdir="):
            return t.split("=", 1)[1].rstrip("/") + "/ryz-mktemp"
        if not t.startswith("-") and "/" in t:
            return os.path.dirname(t) + "/ryz-mktemp"
    return "/tmp/ryz-mktemp"


def _sub(word, body):
    word.subs.append(body)
    if re.match(r"^\s*git\s+rev-parse\s+--show-toplevel\s*$", body):
        word.parts.append(TOP)
        return
    tmp = _mktemp_value(body)
    word.parts.append(tmp if tmp else SUBC)


def lex(c):
    """Tokens: ("W", Word), ("OP", op), ("R", op, Word or None). Quote-aware: operators and redirections are only
    recognised unquoted. Heredoc bodies are skipped. `#` starts a comment at a word start."""
    toks, i, n, word, heredocs = [], 0, len(c), None, []

    def end_word():
        if word is not None:
            toks.append(("W", word))
        return None

    while i < n:
        ch = c[i]
        if ch in " \t":
            word = end_word()
            i += 1
            continue
        if ch == "\\" and i + 1 < n and c[i + 1] == "\n":
            i += 2  # line continuation
            continue
        if word is None and ch == "#":
            while i < n and c[i] != "\n":
                i += 1
            continue
        if word is None and c.startswith("((", i) and _arith_end(c, i) is not None:
            j = _arith_end(c, i)
            toks.append(("W", _arith_word(c[i + 2:j - 1])))
            i = j + 1
            continue
        # redirection: [digits]op, &>, &>>; only at a word start or after an all-digit word
        if ch in "<>" or (ch == "&" and c.startswith("&>", i)):
            if word is not None and not re.match(r"^\d+$", word.text) or (word is not None and word.quoted):
                word = end_word()
            elif word is not None:
                word = None  # the fd number belongs to the redirection
            if ch in "<>" and c.startswith("(", i + 1):  # process substitution
                word = Word()
                j = _match_close(c, i + 2)
                _sub(word, c[i + 2:j])
                i = j + 1
                continue
            m = re.match(r"&>>|&>|>>!|>>|>!|>\||>&|<<<|<<-|<<|<>|<&|>|<", c[i:])
            op = m.group(0)
            i += len(op)
            while i < n and c[i] in " \t":
                i += 1
            start = i
            tw, i = _lex_word(c, i)
            toks.append(("R", op, tw))
            if op in ("<<", "<<-"):
                delim, _ = _heredoc_delim(c, start)
                heredocs.append((delim, op == "<<-"))
            continue
        op = next((o for o in OPS if c.startswith(o, i)), None)
        if op:
            word = end_word()
            i += len(op)
            op = {"|&": "|", ";;": ";"}.get(op, op)
            toks.append(("OP", op))
            if op == "\n" and heredocs:
                i = _skip_heredocs(c, i, heredocs)
                heredocs = []
            continue
        if word is None:
            word = Word()
        i = _lex_into(c, i, word)
    end_word()
    return toks


def _arith_word(body):
    """A `(( ... ))` command as one word "((" (see _arith_into)."""
    w = Word()
    w.parts.append("((")
    _arith_into(w, body)
    return w


def _arith_into(w, body):
    """The `((...))` command: bash reads it as arithmetic, sh/dash/busybox as nested subshells, so both readings are
    checked (its substitutions, and the body as commands)."""
    w.arith.append(body)
    _subs_in(w, body)


def _subs_in(w, body):
    """Keep the command substitutions ($(...), backticks) inside an arithmetic or `${...}` body for checking. An
    unclosed one makes the text unparseable: blocked (fail closed)."""
    k = 0
    while k < len(body):
        if body.startswith("$((", k):
            k += 3
        elif body.startswith("$(", k):
            j = _match_close(body, k + 2)
            if j >= len(body):
                raise ShellSyntaxError("unclosed $( in arithmetic or ${...}")  # blocked (fail closed)
            _sub(w, body[k + 2:j])
            k = j + 1
        elif body[k] == "`":
            j = _backtick_end(body, k + 1)
            if j >= len(body):
                raise ShellSyntaxError("unclosed backtick in arithmetic or ${...}")
            _sub(w, body[k + 1:j])
            k = j + 1
        else:
            k += 2 if body[k] == "\\" else 1


def _dollar_arith(c, i, w):
    """`$((...))` at c[i]: an unknown value, read as arithmetic only; its substitutions are checked. Not closed by
    `))`: a command substitution whose body starts with a subshell. Returns the index after it."""
    w.parts.append(SUBC)
    e = _arith_end(c, i + 1)
    if e is None:
        j = _match_close(c, i + 2)
        _sub(w, c[i + 2:j])
        return j + 1
    _subs_in(w, c[i + 3:e - 1])
    return e + 1


def _lex_word(c, i):
    """Lex one word starting at c[i] (used for redirection targets)."""
    if i >= len(c) or c[i] in " \t\n;&|()<>":
        return None, i
    w = Word()
    while i < len(c) and c[i] not in " \t\n;&|()<>":
        i = _lex_into(c, i, w)
    return w, i


def _lex_into(c, i, w):
    """Append one unit (char, quoted string, substitution) starting at c[i] to word w; return the next index."""
    ch, n = c[i], len(c)
    if ch == "\\":
        if i + 1 < n:
            w.quoted = True
            w.parts.append(LIT if c[i + 1] == "$" else c[i + 1])
        return i + 2
    if ch == "'":
        j = c.find("'", i + 1)
        j = n if j < 0 else j
        w.quoted = True
        w.parts.append(c[i + 1:j].replace("$", LIT))
        return j + 1
    if ch == '"':
        w.quoted = True
        i += 1
        while i < n and c[i] != '"':
            if c[i] == "\\" and i + 1 < n:
                nx = c[i + 1]
                w.parts.append(LIT if nx == "$" else (nx if nx in '`"\\\n' else "\\" + nx))
                i += 2
            elif c.startswith("$((", i):
                i = _dollar_arith(c, i, w)
            elif c.startswith("$(", i):
                j = _match_close(c, i + 2)
                _sub(w, c[i + 2:j])
                i = j + 1
            elif c[i] == "`":
                j = _backtick_end(c, i + 1)
                _sub(w, c[i + 1:j])
                i = j + 1
            elif c.startswith("${", i):
                j = _brace_end(c, i + 2)
                w.parts.append(c[i:j + 1])
                _subs_in(w, c[i + 2:j])  # ${x:-$(...)}
                i = j + 1
            else:
                w.parts.append(c[i])
                i += 1
        return i + 1
    if c.startswith("$((", i):
        return _dollar_arith(c, i, w)
    if c.startswith("$'", i):  # ANSI-C quoting: never decoded, the value is unknown
        j = i + 2
        while j < n and c[j] != "'":
            j += 2 if c[j] == "\\" else 1
        w.quoted = True
        w.parts.append(UNK)
        w.parts.append(c[i + 2:j].replace("$", LIT))
        return j + 1
    if c.startswith('$"', i):  # locale translation: unknown value, the string itself is lexed next
        w.parts.append(UNK)
        return i + 1
    if c.startswith("$(", i):
        j = _match_close(c, i + 2)
        _sub(w, c[i + 2:j])
        return j + 1
    if c.startswith("${", i):
        j = _brace_end(c, i + 2)
        w.parts.append(c[i:j + 1])
        _subs_in(w, c[i + 2:j])  # ${x:-$(...)}
        return j + 1
    if ch == "`":
        j = _backtick_end(c, i + 1)
        _sub(w, c[i + 1:j])
        return j + 1
    w.parts.append(ch)
    return i + 1


def split_words(s):
    """Plain word texts of a string (quotes removed, '$' kept), for re-splitting option strings."""
    return [t[1].text.replace(LIT, "$") for t in lex(s) if t[0] == "W"]


# ---------------------------------------------------------------- parser
class Simple(object):
    def __init__(self):
        self.words, self.redirs = [], []


class Group(object):
    def __init__(self, kind, body):
        self.kind, self.body, self.redirs = kind, body, []


def parse(toks):
    """List := [(andor, sep)]; andor := [(pipeline, op_before)]; pipeline := [command]; command := Simple | Group."""
    pos = [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def is_word(t, text):
        return t is not None and t[0] == "W" and not t[1].quoted and t[1].text == text

    def parse_list(closer):
        items = []
        while True:
            t = peek()
            if t is None:
                return items
            if closer == ")" and t == ("OP", ")"):
                pos[0] += 1
                return items
            if closer == "}" and is_word(t, "}"):
                pos[0] += 1
                return items
            if t[0] == "OP" and t[1] in (";", "\n", "&", ")"):
                pos[0] += 1  # empty command or stray ')' (case patterns): skip
                continue
            andor = parse_andor(closer)
            t = peek()
            sep = None
            if t is not None and t[0] == "OP" and t[1] in (";", "\n", "&"):
                sep = t[1]
                pos[0] += 1
            items.append((andor, sep))

    def parse_andor(closer):
        out, op = [], None
        while True:
            out.append((parse_pipeline(closer), op))
            t = peek()
            if t is not None and t[0] == "OP" and t[1] in ("&&", "||"):
                op = t[1]
                pos[0] += 1
                while peek() == ("OP", "\n"):
                    pos[0] += 1
                continue
            return out

    def parse_pipeline(closer):
        cmds = []
        while True:
            cmds.append(parse_command(closer))
            t = peek()
            if t == ("OP", "|"):
                pos[0] += 1
                while peek() == ("OP", "\n"):
                    pos[0] += 1
                continue
            return cmds

    def parse_command(closer):
        t = peek()
        if t == ("OP", "("):
            pos[0] += 1
            g = Group("(", parse_list(")"))
            return redirs_after(g)
        if is_word(t, "{"):
            pos[0] += 1
            g = Group("{", parse_list("}"))
            return redirs_after(g)
        if is_word(t, "function"):  # function name [()] body
            pos[0] += 2
            if peek() == ("OP", "(") and pos[0] + 1 < len(toks) and toks[pos[0] + 1] == ("OP", ")"):
                pos[0] += 2
            while peek() == ("OP", "\n"):
                pos[0] += 1
            return parse_command(closer)
        s = Simple()
        while True:
            t = peek()
            if t is None or t[0] == "OP" and t[1] != "(":
                return s
            if closer == "}" and is_word(t, "}") and not s.words:
                return s
            pos[0] += 1
            if t[0] == "OP":  # name() body: a function definition; its body is checked as a group in place
                if peek() == ("OP", ")"):
                    pos[0] += 1
                    if len(s.words) == 1 and not s.redirs:
                        while peek() == ("OP", "\n"):
                            pos[0] += 1
                        return parse_command(closer)
                continue
            if t[0] == "R":
                s.redirs.append((t[1], t[2]))
            else:
                s.words.append(t[1])

    def redirs_after(g):
        while True:
            t = peek()
            if t is not None and t[0] == "R":
                g.redirs.append((t[1], t[2]))
                pos[0] += 1
            elif t is not None and t[0] == "W" and not is_word(t, "}"):
                pos[0] += 1  # words after a group: a syntax error in the shell, ignored
            else:
                return g

    return parse_list(None)


# ---------------------------------------------------------------- context and resolution
def _remote_home(p):
    return p == "~" or p.startswith("~/")


def is_unknown(t):
    return SUBC in t or UNK in t


class Ctx(object):
    """Possible working directories (paths, "~..." for the remote home, None for unknown) and the literal values of
    variables assigned earlier in the same command (values may contain markers)."""

    def __init__(self, cwds, remote=False, stack=None, vars_=None):
        self.cwds = set(cwds)
        self.remote = remote
        self.stack = [set(s) for s in (stack or [])]
        self.vars = dict(vars_ or {})

    def copy(self):
        return Ctx(self.cwds, self.remote, self.stack, self.vars)

    def chdir(self, dirs):
        c = self.copy()
        for d in dirs:
            c.cwds = {resolve_dir(d, w, self.remote) for w in c.cwds}
        return c


# Names whose static resolution needs them unassigned: $HOME, $PWD, and the git work-tree inputs of
# `$(git rev-parse --show-toplevel)`. scan_special marks a name when the command may set it.
ENV_NAMES = ("HOME", "PWD", "GIT_DIR", "GIT_WORK_TREE")
SPECIAL_NAMES = ENV_NAMES + ("core.worktree",)
SPECIAL_MENTIONED = set()
NAME_SETTERS = {"declare", "typeset", "local", "export", "readonly", "unset", "let", "read", "getopts", "mapfile",
                "readarray", "wait"}
OPAQUE_VERBS = {"eval", "source", "."}  # run text the guard cannot see: every special name becomes unknown
NAMEREF_SETTERS = {"declare", "typeset", "local"}
LOOP_VERBS = {"for", "select"}
SCAN_SKIP = {"if", "then", "else", "elif", "do", "while", "until", "!", "{", "time", "command", "builtin", "exec",
             "nohup", "sudo", "doas", "env"}


def scan_special(c, depth=0):
    """Mark SPECIAL_NAMES the command may set, on lexed words after quote removal (`export "HO"ME=x` counts),
    recursing into substitutions and quoted shell strings. A name counts as set when it is assigned (NAME=, NAME+=),
    is the variable of for/select, or an argument of read/getopts/mapfile/readarray/declare/typeset/local/export/
    readonly/unset/let (or printf -v). Plain mentions do not count. All names become unknown for a setter with a
    quoted or dynamic name, a nameref (declare/typeset/local -n), `wait -p`, any eval/source/. command, and a
    `((...))` body naming one of them. command/builtin/exec are skipped before the verb. Any mention of core.worktree
    counts."""
    if depth > MAX_NEST:
        SPECIAL_MENTIONED.update(SPECIAL_NAMES)  # too deep to tell: all unknown
        return
    verb, nargs, printf_v = None, 0, False
    for t in lex(c):
        if t[0] == "OP":
            verb, nargs, printf_v = None, 0, False
            continue
        w = t[1] if t[0] == "W" else t[2]
        if w is None:
            continue
        for body in w.subs:
            scan_special(body, depth + 1)
        text = w.text.replace(LIT, "$")
        if re.search(r"(?<![\w.])core\.worktree(?![\w.])", text, re.I):
            SPECIAL_MENTIONED.add("core.worktree")
        m = re.match(r"^([A-Za-z_]\w*)(\[[^\]]*\])?\+?=", w.text)
        if m and m.group(1) in ENV_NAMES:
            SPECIAL_MENTIONED.add(m.group(1))  # an assignment, in any position (env prefix, export, env X=)
        if t[0] == "W":
            for body in w.arith:  # `(( HOME = 1 ))` and friends
                bare = re.sub(r"\$\{?\w+", "", body)
                SPECIAL_MENTIONED.update(n for n in ENV_NAMES if re.search(r"(?<!\w)%s(?!\w)" % n, bare))
            if verb is None:
                if not m and text not in SCAN_SKIP and not text.startswith("-"):
                    verb = os.path.basename(text)
                    if verb in OPAQUE_VERBS:
                        SPECIAL_MENTIONED.update(SPECIAL_NAMES)  # eval/source/. with any argument
            else:
                nargs += 1
                setter = verb in NAME_SETTERS or (verb == "printf" and printf_v)
                base = re.match(r"^([A-Za-z_]\w*)(\[|\+?=|$)", w.text)  # HOME, HOME[0]=, HOME+=
                base = base.group(1) if base else None
                if (setter or (verb in LOOP_VERBS and nargs == 1)) and base in ENV_NAMES:
                    SPECIAL_MENTIONED.add(base)
                if verb == "let":
                    bare = re.sub(r"\$\{?\w+", "", text)
                    SPECIAL_MENTIONED.update(n for n in ENV_NAMES if re.search(r"(?<!\w)%s(?!\w)" % n, bare))
                elif setter and not text.startswith("-") and not re.match(r"^[A-Za-z_]\w*(=|\+=|\[|$)", w.text):
                    SPECIAL_MENTIONED.update(SPECIAL_NAMES)  # quoted or dynamic name
                if verb in NAMEREF_SETTERS and re.match(r"^-[a-zA-Z]*n", text):
                    SPECIAL_MENTIONED.update(SPECIAL_NAMES)  # nameref
                if verb == "wait" and text.startswith("-p"):
                    SPECIAL_MENTIONED.update(SPECIAL_NAMES)  # wait -p VAR
                if verb == "printf" and text.startswith("-v"):
                    printf_v = True
                    rest = re.match(r"^([A-Za-z_]\w*)(\[|$)", w.text[2:])
                    if w.text[2:] and not rest:
                        SPECIAL_MENTIONED.update(SPECIAL_NAMES)
                    elif rest and rest.group(1) in ENV_NAMES:
                        SPECIAL_MENTIONED.add(rest.group(1))
        if w.quoted and re.search(r"\s", text):
            scan_special(w.text.replace(LIT, "$"), depth + 1)  # a shell string (`sh -c '...'`, eval)


def expand(w, ctx):
    """Expand $NAME / ${NAME} from ctx.vars; anything else unknown becomes UNK. A leading ~ is kept (resolved later)."""
    s = w.text if isinstance(w, Word) else w
    if TOP in s:
        s = s.replace(TOP, _toplevel(ctx))
    if "$" not in s:
        return s

    def var(m):
        name = m.group(1) or m.group(2)
        if name and name in ctx.vars:
            return ctx.vars[name]
        if name in ("HOME", "PWD") and name in SPECIAL_MENTIONED:
            return UNK  # the command may assign it (for/read/select, env prefix, ...)
        if name == "HOME":
            return "~" if ctx.remote else os.path.expanduser("~")
        if name == "PWD":
            only = list(ctx.cwds)
            return only[0] if len(only) == 1 and only[0] is not None else UNK
        return UNK  # also a lone unquoted `$` (e.g. the start of `$'...'`)
    return re.sub(r"\$\{([A-Za-z_]\w*)\}|\$([A-Za-z_]\w*)|\$\{[^}]*\}|\$[0-9#?@*$!-]|\$", var, s)


def _toplevel(ctx):
    """`$(git rev-parse --show-toplevel)` without running git: walk up from the single known cwd to a .git entry."""
    only = list(ctx.cwds)
    if ctx.remote or len(only) != 1 or only[0] is None:
        return SUBC
    git_env = ("GIT_DIR", "GIT_WORK_TREE")
    if (any(n in ctx.vars or n in os.environ or n in SPECIAL_MENTIONED for n in git_env)
            or "core.worktree" in SPECIAL_MENTIONED):
        return SUBC  # the work tree may be redirected: unknown
    d = only[0]
    while True:
        if os.path.exists(os.path.join(d, ".git")):
            return d
        up = os.path.dirname(d)
        if up == d:
            return SUBC
        d = up


def final(s):
    return s.replace(LIT, "$")


def _norm(p):
    p = os.path.normpath(p)
    return "/" + p.lstrip("/") if p.startswith("//") else p  # POSIX keeps a leading //; macOS treats it as /


def _candidates(path, remote):
    """The normalised path, plus its realpath for local paths (symlinks into protected roots)."""
    out = [_norm(path)]
    if not remote:
        real = _norm(os.path.realpath(path))
        if real not in out:
            out.append(real)
    return out


def _root_parent(d):
    """True if directory d is a proper ancestor of a protected root (e.g. /, /Volumes, /run/media/<user>)."""
    dc = [c for c in d.split("/") if c]
    for root in PROT_ROOTS:
        rc = [c for c in root.split("/") if c]
        if len(dc) < len(rc) and all(fnmatchcase(dc[k], rc[k]) for k in range(len(dc))):
            return True
    return False


def glob_roots(p):
    """Protected paths an absolute glob pattern may expand into (`/Volumes/*/EFI/OC` -> `/Volumes/BIOS/EFI/OC`)."""
    comps, out = p.split("/"), []
    for root in PROT_ROOTS:
        rc = root.split("/")
        n = min(len(comps), len(rc))
        if all(fnmatchcase(rc[k], comps[k]) or fnmatchcase(comps[k], rc[k]) for k in range(n)):
            concrete = [comps[k] if rc[k] == "*" and not re.search(r"[*?\[]", comps[k]) else
                        (rc[k] if rc[k] != "*" else "user") for k in range(len(rc))]
            out.append("/".join(concrete + comps[len(rc):]))
    return out


BRACE_LIMIT, BRACE_MAX_LEN = 64, 4096


def _brace_groups(w):
    """One linear pass: (open, close, [top-level commas]) for every balanced `{...}`, in order of the open brace.
    Unbalanced braces stay literal."""
    stack, groups = [], []
    for i, ch in enumerate(w):
        if ch == "{":
            stack.append([i, None, []])
        elif ch == "}" and stack:
            g = stack.pop()
            g[1] = i
            groups.append(g)
        elif ch == "," and stack:
            stack[-1][2].append(i)
    return sorted((g for g in groups if g[2]), key=lambda g: g[0])


def _brace_glob(w):
    """The word with every outermost comma group replaced by `*` (linear): the fail-closed form."""
    out, last = [], 0
    for o, c, _ in _brace_groups(w):
        if o >= last:
            out.append(w[last:o] + "*")
            last = c + 1
    return "".join(out) + w[last:]


def brace_expand(w, limit=BRACE_LIMIT):
    """Shell brace expansion of {a,b} groups (sequences like {1..3} stay literal). Words without a comma group are
    returned as they are. Past the limit or the length cap the word becomes a glob (each group -> `*`), which the
    glob check treats as possibly matching a protected root (fail closed)."""
    if "{" not in w or "," not in w:
        return [w]
    if len(w) > BRACE_MAX_LEN:
        return [_brace_glob(w)]
    if not _brace_groups(w):
        return [w]
    done, todo = [], [w]
    while todo:
        x = todo.pop()
        groups = _brace_groups(x)
        if not groups:
            done.append(x)
        else:
            o, c, commas = groups[0]
            cuts = [o] + commas + [c]
            todo.extend(x[:o] + x[p + 1:q] + x[c + 1:] for p, q in zip(cuts, cuts[1:]))
        if len(done) + len(todo) > limit:
            return [_brace_glob(w)]
    return done


def _resolve_one(t, cwd, remote):
    if os.path.isabs(t):
        return _candidates(t, remote)
    if t.startswith("~"):  # ~user (or a remote ~ path): resolved below only when it stays in the remote home
        if not (remote and _remote_home(t)):
            return [UNKNOWN] if EFI_LIKE.search(t) else []
        p = t
    elif cwd is None:
        return [UNKNOWN] if EFI_LIKE.search(t) else []
    else:
        p = os.path.join(cwd, t)
    if os.path.isabs(p):
        return _candidates(p, remote)
    n = os.path.normpath(p)
    if _remote_home(n):
        return []  # stays inside the remote home: never a protected root
    return [UNKNOWN] if EFI_LIKE.search(n) or EFI_LIKE.search(t) else []  # climbed out of the remote home


def _unknown_verdict(t, ctx):
    """For a target with an unknown part ($(...), backticks, unknown variable): True if it must be UNKNOWN.

    - Unknown prefix (the target starts with the unknown part), or an unknown cwd: UNKNOWN if it names an ESP path.
    - Known directory that is an ancestor of a protected root (/, /Volumes, /run/media/<user>): same.
    - Known directory inside a protected root: UNKNOWN if `..` or a literal ESP/never-touch component follows the
      unknown part (the path rules then decide the rest, e.g. RYZENTOSH-BRIDGE/$f is allowed).
    - Known, unprotected directory: allowed unless `..` follows the unknown part and it names an ESP path.
    """
    k = min(t.index(m) for m in (SUBC, UNK) if m in t)
    prefix, raw = t[:k], t.replace(SUBC, "$S").replace(UNK, "$U")
    rest = t[k:].split("/")[1:]
    climbs, efi = ".." in rest, bool(EFI_LIKE.search(raw))
    if not ctx.remote and prefix.startswith("~"):
        if not _remote_home(prefix):
            return efi  # ~user: unknown
        prefix = os.path.expanduser("~") + prefix[1:]
    if k == 0:
        return efi
    pdir = prefix.rpartition("/")[0] if "/" in prefix else ""
    if prefix.startswith("/"):
        bases = {pdir or "/"}
    elif ctx.remote and _remote_home(prefix):
        return climbs and efi  # inside the remote home
    else:
        bases = {(os.path.join(c, pdir) if pdir else c) if c is not None else None for c in ctx.cwds}
    for d in bases:
        if d is None or d.startswith("~"):
            if efi and (d is None or climbs):
                return True
            continue
        for dd in _candidates(d, ctx.remote):
            if PROT.match(dd):
                if climbs or any(NEVER_COMPONENT.match(c) for c in rest if not is_unknown(c)):
                    return True
            elif _root_parent(dd) or climbs:
                if efi:
                    return True
    return False


def resolve(tgt, ctx):
    """Candidate absolute paths for a target over every possible cwd; UNKNOWN for an EFI-like unresolvable one.
    A target with an unknown part is checked as written, plus the _unknown_verdict rules."""
    out = []
    t = tgt
    if not ctx.remote and _remote_home(t) and "HOME" in SPECIAL_MENTIONED:
        t = UNK + t[1:]  # `~` follows $HOME, which the command may assign
    if is_unknown(t):
        if _unknown_verdict(t, ctx):
            out.append(UNKNOWN)
        t = t.replace(SUBC, "$S").replace(UNK, "$U")
    if not ctx.remote and t.startswith("~"):
        t = os.path.expanduser(t)
    for cwd in ctx.cwds:
        for p in _resolve_one(t, cwd, ctx.remote):
            if not any(p is q or p == q for q in out):
                out.append(p)
    return out


def resolve_dir(arg, cwd, remote):
    """New cwd for `cd arg` from one cwd, or None when it cannot be resolved statically."""
    if arg == "-" or is_unknown(arg) or re.search(r"[$`*?\[]", arg):
        return None
    if arg.startswith("~"):
        if not _remote_home(arg) or (not remote and "HOME" in SPECIAL_MENTIONED):
            return None  # ~user, or $HOME may be assigned: unknown
        if not remote:
            arg = os.path.expanduser(arg)
    if not os.path.isabs(arg) and not _remote_home(arg):
        if cwd is None:
            return None
        arg = os.path.join(cwd, arg)
    if remote:
        n = os.path.normpath(arg)
        return n if (os.path.isabs(n) or _remote_home(n)) else None  # climbed out of the remote home: unknown
    return os.path.realpath(arg)


def check_target(tgt, how, ctx):
    for t in brace_expand(tgt):
        _check_one(t, how, ctx)


def _check_one(tgt, how, ctx):
    for p in resolve(tgt, ctx):
        if p is not UNKNOWN and re.search(r"[*?\[]", p):  # a glob may expand into a protected root
            for g in glob_roots(p):
                check_path(g, how + " (glob)")
        if p is UNKNOWN:
            shown = tgt.replace(SUBC, "$(...)").replace(UNK, "$?")
            block("%s on '%s' with an unknown directory or value ($VAR, $(...), backticks, ~user, cd -, a path "
                  "outside the remote home): it looks like an ESP path, so it is blocked. Use an absolute path. %s"
                  % (how, shown, REF))
        if PROT.match(p):
            check_path(p, how)


# ---------------------------------------------------------------- command analysis
def strip_prefixes(toks):
    """Drop shell keywords and wrappers (sudo/doas, env, nice, timeout, nohup, setsid, flock, ionice, stdbuf, time,
    busybox, command, exec) with their options. Returns (tokens, chdirs, shell_string): `sudo -D dir` and
    `env -C dir` change the directory of that one command; `flock ... -c 'cmd'` runs a shell string."""
    i, chdirs = 0, []
    toks = list(toks)
    while i < len(toks):
        t = toks[i]
        base = os.path.basename(t)
        if re.match(r"^[A-Za-z_]\w*=", t) or t in SHELL_KEYWORDS:
            i += 1
        elif base in ("sudo", "doas"):
            i += 1
            while i < len(toks) and toks[i].startswith("-"):
                o = toks[i]
                i += 1
                if o == "--":
                    break
                if o in ("-D", "--chdir"):
                    if i < len(toks):
                        chdirs.append(toks[i])
                    i += 1
                elif o.startswith("--chdir="):
                    chdirs.append(o.split("=", 1)[1])
                elif o.startswith("-D"):
                    chdirs.append(o[2:])
                elif len(o) == 2 and o[1] in SUDO_OPTS_WITH_VALUE or o in SUDO_LONG_WITH_VALUE:
                    i += 1
        elif base == "env":
            i += 1
            while i < len(toks) and (toks[i].startswith("-") or re.match(r"^[A-Za-z_]\w*=", toks[i])):
                o = toks[i]
                i += 1
                if o == "--":
                    break
                if o in ("-C", "--chdir"):
                    if i < len(toks):
                        chdirs.append(toks[i])
                    i += 1
                elif o.startswith("--chdir="):
                    chdirs.append(o.split("=", 1)[1])
                elif o.startswith("-C") and len(o) > 2:
                    chdirs.append(o[2:])
                elif o in ("-S", "--split-string") or o.startswith(("-S", "--split-string=")):
                    s = (toks[i] if i < len(toks) else "") if o in ("-S", "--split-string") else \
                        (o[2:] if o.startswith("-S") else o.split("=", 1)[1])
                    if o in ("-S", "--split-string"):
                        i += 1
                    toks = toks[:i] + split_words(s) + toks[i:]
                elif o in ENV_OPTS_WITH_VALUE:
                    i += 1
        elif base in ("timeout", "gtimeout"):
            i += 1
            while i < len(toks) and toks[i].startswith("-"):
                i += 2 if toks[i] in ("-s", "-k", "--signal", "--kill-after") else 1
            i += 1  # the duration
        elif base == "nice":
            i += 1
            while i < len(toks) and toks[i].startswith("-"):
                i += 2 if toks[i] == "-n" else 1
        elif base == "ionice":
            i += 1
            while i < len(toks) and toks[i].startswith("-"):
                if toks[i] in ("-p", "-P", "-u"):
                    return [], chdirs, None  # applies to running processes: no command
                i += 2 if toks[i] in ("-c", "-n") else 1
        elif base == "stdbuf":
            i += 1
            while i < len(toks) and toks[i].startswith("-"):
                i += 2 if toks[i] in ("-i", "-o", "-e") else 1
        elif base == "caffeinate":
            i += 1
            while i < len(toks) and toks[i].startswith("-"):
                i += 2 if toks[i] in ("-t", "-w") else 1
        elif base == "setsid":
            i += 1
            while i < len(toks) and toks[i].startswith("-"):
                i += 1
        elif base == "time":
            i += 1
            while i < len(toks) and toks[i] in ("-p", "-v", "-l", "-h"):
                i += 1
        elif base == "flock":
            i += 1
            while i < len(toks) and toks[i].startswith("-"):
                o = toks[i]
                if o in ("-c", "--command"):
                    return [], chdirs, (toks[i + 1] if i + 1 < len(toks) else "")
                i += 2 if o in ("-w", "--wait", "--timeout", "-E", "--conflict-exit-code") else 1
            i += 1  # lock file or fd
            if i < len(toks) and toks[i] in ("-c", "--command"):
                return [], chdirs, (toks[i + 1] if i + 1 < len(toks) else "")
        elif base in ("command", "exec", "builtin"):
            i += 1
            while i < len(toks) and toks[i].startswith("-"):
                if toks[i] in ("-v", "-V"):
                    return [], chdirs, None  # lookup only
                i += 2 if toks[i] == "-a" else 1
        else:
            break
    return toks[i:], chdirs, None


def writer_candidates(toks):
    """Every non-option argument, every `opt=value` / `--opt=value` value and every `-Xvalue` path suffix."""
    out = []
    for tok in toks[1:]:
        if tok in ("-", "--"):
            continue
        if not tok.startswith("-"):
            out.append(tok)
        elif not tok.startswith("--"):
            for k in range(2, len(tok)):
                if tok[k] in "/~":
                    out.append(tok[k:])  # -vt/Volumes/... or -C/Volumes/...
                    break
        if "=" in tok:
            out.append(tok.split("=", 1)[1])  # --target=DIR, --direc=DIR, dd of=FILE
    return out


# Copy-tool options: short letters that take a value (attached or next word), the subset whose value is a path the
# tool writes, long options with a value (non-path / written path), and long options known to take none. Values are
# consumed, so the destination stays the last operand. Unknown options, link-making copies (cp -s/-l, --link,
# --symbolic-link, rsync --link-dest/--copy-dest/--compare-dest), install -d and --remove-source-files make the
# destination ambiguous: then every path argument is checked.
COPY_SHORT_VALUES = {"cp": "St", "gcp": "St", "install": "mogStBfNlhMT", "ginstall": "mogStBfNlhMT",
                     "rsync": "eTBfM@", "scp": "iPoFcSlJDX", "ditto": ""}
COPY_SHORT_PATHS = {"cp": "t", "gcp": "t", "install": "t", "ginstall": "t", "rsync": "T"}
COPY_LONG_VALUES = {
    "cp": {"suffix", "sparse", "no-preserve"},
    "install": {"mode", "owner", "group", "suffix", "strip-program"},
    "rsync": {"rsh", "exclude", "include", "filter", "files-from", "exclude-from", "include-from", "chmod", "chown",
              "port", "rsync-path", "block-size", "max-size", "min-size", "max-delete", "timeout", "contimeout",
              "bwlimit", "compress-level", "compress-choice", "zc", "checksum-choice", "cc", "usermap", "groupmap",
              "sockopts", "iconv", "password-file", "out-format", "log-file-format", "protocol", "address",
              "skip-compress", "remote-option", "suffix", "modify-window", "outbuf", "stop-at", "stop-after",
              "max-alloc", "read-batch", "copy-as", "early-input", "info", "debug"},
    "ditto": {"arch", "bom", "zlibCompressionLevel"},
}
COPY_LONG_PATHS = {"cp": {"target-directory"}, "install": {"target-directory"},
                   "rsync": {"backup-dir", "temp-dir", "log-file", "partial-dir", "write-batch", "only-write-batch"}}
COPY_LINKS = {"cp": "sl", "gcp": "sl", "install": "l", "ginstall": "l"}  # BSD install -l: link instead of copy
# Short letters known to take no argument (GNU and BSD/macOS man pages). Any other letter has an uncertain arity:
# the destination is then ambiguous. (install -S is a value in GNU, a flag in BSD: consuming it only adds checks.)
COPY_SHORT_BOOL = {"cp": "abcdfHilLnNPpRrsTuvxXZ", "gcp": "abcdfHilLnNPpRrsTuvxXZ", "install": "bcCdDpsvUZ",
                   "ginstall": "bcCdDpsvUZ", "rsync": "vqcarRbudlLkKHpEAXogDtUNOJSnWxyCFzPhi80s46Im",
                   "scp": "346ABCpqrRTvO", "ditto": "hvVXcxzjk"}
# Long options that never take an argument.
COPY_LONG_BOOL = {
    "cp": {"recursive", "archive", "verbose", "force", "interactive", "no-clobber", "parents", "dereference",
           "no-dereference", "one-file-system", "remove-destination", "strip-trailing-slashes", "attributes-only",
           "no-target-directory", "copy-contents", "debug", "keep-directory-symlink", "help", "version"},
    "install": {"directory", "compare", "preserve-timestamps", "strip", "verbose", "no-target-directory", "debug",
                "preserve-context", "help", "version"},
    "rsync": {"archive", "recursive", "verbose", "delete", "delete-before", "delete-during", "delete-delay",
              "delete-after", "delete-excluded", "progress", "partial", "dry-run", "checksum", "compress",
              "human-readable", "stats", "itemize-changes", "update", "times", "perms", "owner", "group", "links",
              "hard-links", "devices", "specials", "no-perms", "no-owner", "no-group", "no-times", "inplace", "append",
              "whole-file", "sparse", "ignore-existing", "existing", "size-only", "quiet", "mkpath", "relative",
              "no-relative", "copy-links", "safe-links", "executability", "acls", "xattrs", "numeric-ids",
              "one-file-system", "prune-empty-dirs", "force", "ignore-times", "cvs-exclude", "from0", "protect-args",
              "list-only", "no-motd", "omit-dir-times", "omit-link-times", "crtimes", "atimes", "backup",
              "no-inc-recursive", "no-implied-dirs", "secluded-args", "fsync", "8-bit-output", "append-verify",
              "ignore-errors", "ignore-missing-args", "delete-missing-args", "fuzzy", "blocking-io", "msgs2stderr",
              "ipv4", "ipv6", "help", "version"},
    "scp": set(),
    "ditto": {"keepParent", "sequesterRsrc", "rsrc", "norsrc", "extattr", "noextattr", "qtn", "noqtn", "acl", "noacl",
              "persistRootless", "nopersistRootless", "clone", "noclone", "hfsCompression", "nohfsCompression",
              "preserveHFSCompression", "nopreserveHFSCompression", "nocache", "cache"},
}
# GNU long options whose argument is optional: it can only be attached with `=`, never taken from the next word.
COPY_LONG_OPTIONAL = {"cp": {"backup", "preserve", "reflink", "update", "context"}, "install": {"backup", "context"}}
for _v in ("gcp", "ginstall"):
    for _t in (COPY_LONG_BOOL, COPY_LONG_OPTIONAL, COPY_LONG_VALUES, COPY_LONG_PATHS):
        _t[_v] = _t[_v[1:]]


def copy_targets(verb, toks):
    """Destination (last operand) plus path-valued option values; every path argument when ambiguous."""
    sv, sp = COPY_SHORT_VALUES.get(verb, ""), COPY_SHORT_PATHS.get(verb, "")
    lv, lp = COPY_LONG_VALUES.get(verb, set()), COPY_LONG_PATHS.get(verb, set())
    longs, links = COPY_LONG_BOOL.get(verb, set()), COPY_LINKS.get(verb, "")
    optional, sbool = COPY_LONG_OPTIONAL.get(verb, set()), COPY_SHORT_BOOL.get(verb, "")
    operands, paths, tdir, ambiguous, end, i = [], [], False, False, False, 1
    while i < len(toks):
        tok = toks[i]
        i += 1
        if end or tok == "-" or not tok.startswith("-"):
            operands.append(tok)
            continue
        if tok == "--":
            end = True
            continue
        if tok.startswith("--"):
            name, eq, val = tok[2:].partition("=")
            if name in lp or name in lv:
                if not eq:
                    val, i = (toks[i] if i < len(toks) else ""), i + 1
                if name in lp:
                    paths.append(val)
                    tdir = tdir or name == "target-directory"
            elif not (name in longs or (name in optional)) or name.startswith("remove"):
                ambiguous = True  # unknown arity, abbreviated, link-making, --remove-source-files
            continue
        for k in range(1, len(tok)):
            ch = tok[k]
            if ch in links or (verb in ("install", "ginstall") and ch == "d"):
                ambiguous = True  # cp -s/-l make links to the sources; install -d creates every operand
            if ch not in sv and ch not in sbool:
                ambiguous = True  # a letter of uncertain arity
                break
            if ch in sv:
                val = tok[k + 1:]
                if not val:
                    val, i = (toks[i] if i < len(toks) else ""), i + 1
                if ch in sp:
                    paths.append(val)
                    tdir = tdir or ch == "t"
                break
    if ambiguous:
        return writer_candidates(toks) + paths
    if tdir:
        return paths  # -t DIR / --target-directory: every operand is a source
    if len(operands) < 2:
        return writer_candidates(toks) + paths
    return [operands[-1]] + paths


TAR_LONG = {  # GNU tar / bsdtar long options -> takes a separate value
    "create": 0, "append": 0, "update": 0, "catenate": 0, "concatenate": 0, "extract": 0, "get": 0, "delete": 0,
    "list": 0, "diff": 0, "compare": 0, "remove-files": 0, "to-command": 1, "to-stdout": 0, "file": 1, "directory": 1,
    "gzip": 0, "gunzip": 0, "bzip2": 0, "xz": 0, "zstd": 0, "lzma": 0, "lzip": 0, "auto-compress": 0, "verbose": 0,
    "exclude": 1, "exclude-from": 1, "files-from": 1, "null": 0, "transform": 1, "xform": 1, "strip-components": 1,
    "owner": 1, "group": 1, "mode": 1, "mtime": 1, "numeric-owner": 0, "no-same-owner": 0, "same-owner": 0,
    "preserve-permissions": 0, "same-permissions": 0, "keep-old-files": 0, "overwrite": 0, "wildcards": 0,
    "anchored": 0, "totals": 0, "sort": 1, "format": 1, "posix": 0, "warning": 1, "one-file-system": 0,
    "dereference": 0, "hard-dereference": 0, "sparse": 0, "absolute-names": 0, "ignore-failed-read": 0,
    "use-compress-program": 1, "no-recursion": 0, "recursion": 0, "xattrs": 0, "acls": 0, "selinux": 0,
    "no-xattrs": 0, "label": 1, "blocking-factor": 1, "record-size": 1, "keep-newer-files": 0, "unlink-first": 0,
    "recursive-unlink": 0, "touch": 0, "exclude-vcs": 0, "exclude-caches": 0, "checkpoint": 0, "newer": 1,
    "options": 1, "uid": 1, "gid": 1, "uname": 1, "gname": 1, "include": 1, "fast-read": 0, "no-mac-metadata": 0,
    "mac-metadata": 0, "disable-copyfile": 0, "help": 0, "version": 0, "show-transformed-names": 0}


def _tar_long(tok):
    """Full name of a (possibly abbreviated) tar long option, or None when unknown or ambiguous."""
    name = tok[2:].split("=", 1)[0]
    if name in TAR_LONG:
        return name
    hits = [k for k in TAR_LONG if k.startswith(name)]
    return hits[0] if len(hits) == 1 else None


def tar_targets(toks):
    """Create: only the -f archive. Extract: every path argument plus the extraction directory (-C, or the cwd).
    Source-modifying, unknown or ambiguous long options: like extract (fail closed). List/compare: nothing."""
    args = toks[1:]
    modes = args[0] if args and not args[0].startswith("-") else ""  # old-style bundle: tar czf archive ...
    modes += "".join(a[1:] for a in args if a.startswith("-") and not a.startswith("--"))
    longs = [_tar_long(a) for a in args if a.startswith("--") and a != "--"]
    has_dir = "C" in modes or "directory" in longs

    def extract_like():
        return writer_candidates(toks) + ([] if has_dir else ["."])
    if None in longs or "x" in modes or set(longs) & {"extract", "get", "delete", "remove-files", "to-command"}:
        return extract_like()
    if not (set(modes) & set("cruA") or set(longs) & {"create", "append", "update", "catenate", "concatenate"}):
        return []  # list / compare: reads only
    for i, a in enumerate(args):
        if a.startswith("--") and _tar_long(a) == "file":
            v = a.split("=", 1)[1] if "=" in a else (args[i + 1] if i + 1 < len(args) else "-")
            return [] if v == "-" else [v]
        if (i == 0 and not a.startswith("-") or a.startswith("-") and not a.startswith("--")) and "f" in a:
            if a.startswith("-f") and len(a) > 2:
                return [] if a[2:] == "-" else [a[2:]]
            if not a.endswith("f"):
                return extract_like()  # f not last in the bundle: ambiguous
            if i + 1 >= len(args):
                return []
            return [] if args[i + 1] == "-" else [args[i + 1]]
    return []  # no -f: the archive goes to stdout or the default tape device


SED_SPEC = {"script": "ef", "value": "l", "rest": "", "digits": "", "long_script": ("expression", "file"),
            "long_value": ("line-length",)}
PERL_SPEC = {"script": "eE", "value": "IMm", "rest": "ixCdDF", "digits": "0l", "long_script": (), "long_value": ()}
SUFFIX_RE = re.compile(r"^\.[\w~-][\w.~-]*$")  # a BSD sed -i suffix: `.bak`, never a path like ./x


def script_file_targets(toks, spec, bsd_i):
    """File operands of sed/perl, parsing option bundles letter by letter: a script letter (-e/-f, perl -e/-E) takes
    the rest of the bundle or the next word; perl -i/-x/-F/... take only the rest; -l/-0 digits. sed -i: the rest of
    the bundle is the GNU suffix; a lone -i followed by '' or a `.suffix` word is BSD sed's suffix, which is still
    checked as an operand (when unsure, check it). The first operand is the script unless one was given."""
    args, files, suffixes, script_given, i = toks[1:], [], [], False, 0
    backups = []  # attached -i suffixes (GNU sed, perl): the backup file is written too
    while i < len(args):
        a = args[i]
        i += 1
        if a == "--":
            files.extend(args[i:])
            break
        if a.startswith("--"):
            name, eq, val = a[2:].partition("=")
            if bsd_i and eq and val and name and "in-place".startswith(name):  # --in-place and abbreviations
                backups.append(val)
            if name in spec["long_script"] or name in spec["long_value"]:
                script_given = script_given or name in spec["long_script"]
                i += 0 if eq else 1
            continue
        if not a.startswith("-") or a == "-":
            files.append(a)
            continue
        k = 1
        while k < len(a):
            ch = a[k]
            if ch in spec["script"] or ch in spec["value"]:
                script_given = script_given or ch in spec["script"]
                if k + 1 == len(a):
                    i += 1  # the value is the next word
                break
            if ch in spec["rest"]:
                if ch == "i" and a[k + 1:]:
                    backups.append(a[k + 1:])
                break
            if ch in spec["digits"]:
                k += 1
                while k < len(a) and re.match(r"[0-9a-fA-FxX]", a[k]):
                    k += 1
                continue
            if bsd_i and ch == "i":
                if a[k + 1:]:
                    backups.append(a[k + 1:])
                if k + 1 == len(a) and i < len(args) and (args[i] == "" or SUFFIX_RE.match(args[i])):
                    if args[i]:
                        suffixes.append(args[i])  # maybe a file named like a suffix: checked anyway
                    i += 1
                break
            k += 1
    files = files if script_given else files[1:]
    out = suffixes + files
    for suf in backups:  # `*` is the file's name; a suffix with `/` puts the backup elsewhere
        if "/" in suf:
            out.append(suf)  # as a glob: covers every file name, even when no file operand was recognised
        for f in files:
            base = os.path.basename(f)
            name = suf.replace("*", base) if "*" in suf else base + suf
            out.append(name if "/" in suf else os.path.join(os.path.dirname(f), name))
    return out


def unzip_targets(toks):
    args, exdir, operands, skip, excl = toks[1:], ".", [], False, False
    for i, a in enumerate(args):
        if skip:
            skip = False
            continue
        if a == "-d":
            exdir = args[i + 1] if i + 1 < len(args) else "."
            skip = True
        elif a.startswith("-d") and len(a) > 2:
            exdir = a[2:]
        elif a == "-P":
            skip = True
        elif a == "-x":
            excl = True
        elif a.startswith("-"):
            excl = False
        elif not excl:
            operands.append(a)
    members = operands[1:]
    return [exdir] + [os.path.join(exdir, m) for m in members]


def plutil_targets(toks, args):
    for i, a in enumerate(toks[1:], 1):
        if a == "-o":
            out = toks[i + 1] if i + 1 < len(toks) else "-"
            return [] if out == "-" else [out]
    if re.search(r"(^|\s)-(replace|insert|remove|convert|create)\b", " ".join(toks[1:])):
        return args
    return []


def git_targets(toks, ctx, env):
    """For git subcommands that write the work tree: the work tree (after -C, --work-tree, -c core.worktree,
    GIT_WORK_TREE/GIT_DIR assigned in this command) plus explicit destinations."""
    i, chdirs, extra = 1, [], [env[k] for k in ("GIT_WORK_TREE", "GIT_DIR") if k in env]
    while i < len(toks) and toks[i].startswith("-"):
        o = toks[i]
        i += 1
        if o == "-C":
            if i < len(toks):
                chdirs.append(toks[i])
            i += 1
        elif o == "-c":
            if i < len(toks) and toks[i].lower().startswith("core.worktree="):
                extra.append(toks[i].split("=", 1)[1])
            i += 1
        elif o in ("--work-tree", "--git-dir"):
            if i < len(toks):
                extra.append(toks[i])
            i += 1
        elif o.startswith(("--work-tree=", "--git-dir=")):
            extra.append(o.split("=", 1)[1])
        elif o in GIT_OPTS_WITH_VALUE:
            i += 1
    if i >= len(toks) or toks[i] not in GIT_WRITES:
        return []
    gctx = ctx.chdir(chdirs)
    tg = ["."] + extra
    if toks[i] in ("clone", "init", "worktree", "submodule"):
        tg += [a for a in toks[i + 1:] if not a.startswith("-")]
    return [(t, "Bash git %s (writes the work tree)" % toks[i], gctx) for t in tg]


def find_targets(toks, ctx, depth):
    """find: start paths with -delete; -exec/-execdir/-ok commands (absolute targets, or {} = the start paths);
    -fprint/-fls files."""
    args, i = toks[1:], 0
    while i < len(args) and args[i] in ("-H", "-L", "-P") or i < len(args) and args[i].startswith("-O"):
        i += 1
    starts = []
    while i < len(args) and not args[i].startswith("-") and args[i] not in ("(", "!", ","):
        starts.append(args[i])
        i += 1
    starts = starts or ["."]
    out = []
    while i < len(args):
        a = args[i]
        i += 1
        if a == "-delete":
            out += [(s, "Bash find -delete", ctx) for s in starts]
        elif a in ("-fprint", "-fprint0", "-fls", "-fprintf") and i < len(args):
            out.append((args[i], "Bash find %s" % a, ctx))
        elif a in ("-exec", "-execdir", "-ok", "-okdir"):
            j = i
            while j < len(args) and args[j] not in (";", "+"):
                j += 1
            sub = args[i:j]
            i = j + 1
            out += sub_command_targets(sub, ctx, depth, "find " + a, starts)
    return out


def xargs_targets(toks, ctx, depth):
    args, i = toks[1:], 0
    while i < len(args) and args[i].startswith("-"):
        a = args[i]
        i += 2 if a in XARGS_OPTS_WITH_VALUE else 1
    return sub_command_targets(args[i:], ctx, depth, "xargs", [])


def sub_command_targets(sub, ctx, depth, how, starts):
    """Targets of a command run by find -exec or xargs: absolute ones, `{}` as the find start paths; a shell string
    is checked recursively."""
    sub, chdirs, shell = strip_prefixes(sub)
    if shell is not None:
        check_command(shell, ctx.copy(), depth + 1)
        return []
    if not sub:
        return []
    inner = shell_c_string(sub)
    if inner is not None:
        check_command(inner, ctx.chdir(chdirs), depth + 1)
        return []
    out = []
    for t, h, c in command_targets(sub, ctx.chdir(chdirs), {}, depth):
        if "{}" in t:
            out += [(s, "Bash %s %s" % (how, h), ctx) for s in starts]
        elif os.path.isabs(t) or t.startswith("~"):
            out.append((t, "Bash %s %s" % (how, h), c))
    return out


def command_targets(toks, ctx, env, depth):
    """(path, how, ctx) for every path the command (prefixes already stripped) may write."""
    verb = os.path.basename(toks[0])
    args = [a for a in toks[1:] if not a.startswith("-")]
    joined = " ".join(toks[1:])
    conditional = {
        "PlistBuddy": re.search(r"-c\s+['\"]?\s*(Set|Add|Delete|Merge|Import|Clear|Save|Copy)\b", joined, re.I),
        "sed": re.search(r"(^|\s)(-[a-zA-Z]*i|--(i|in|in-|in-p|in-pl|in-pla|in-plac|in-place)(?==|\s|$))", joined),
        "perl": re.search(r"(^|\s)-[a-zA-Z]*i", joined),
        "kmutil": re.search(r"\b(install|load|unload|create|rebuild)\b", joined),
        "launchctl": re.search(r"\b(load|unload|bootstrap|bootout|enable|disable)\b", joined),
        "bless": re.search(r"--(folder|file|mount|device|setBoot|nextonly|bootefi)\b", joined),
    }
    if verb == "plutil":
        return [(a, "Bash write", ctx) for a in plutil_targets(toks, args)]
    if verb in ("sed", "gsed"):
        files = script_file_targets(toks, SED_SPEC, True)
        return [(a, "Bash write", ctx) for a in files] if conditional["sed"] else []
    if verb == "perl":
        files = script_file_targets(toks, PERL_SPEC, False)
        return [(a, "Bash write", ctx) for a in files] if conditional["perl"] else []
    if verb in conditional:
        return [(a, "Bash write", ctx) for a in args] if conditional[verb] else []
    if verb in ALL_ARGS_ARE_TARGETS or toks[0] in ALL_ARGS_ARE_TARGETS:
        return [(a, "Bash write", ctx) for a in args]
    if verb in COPY_DEST_LAST:
        return [(a, WRITER_HOW, ctx) for a in copy_targets(verb, toks)]
    if verb in ("tar", "gtar", "bsdtar"):
        return [(a, WRITER_HOW, ctx) for a in tar_targets(toks)]
    if verb == "unzip":
        return [(a, WRITER_HOW, ctx) for a in unzip_targets(toks)]
    if verb == "dd":
        return [(a[3:], WRITER_HOW, ctx) for a in toks[1:] if a.startswith("of=")]
    if verb in WRITERS:
        return [(a, WRITER_HOW, ctx) for a in writer_candidates(toks)]
    if verb == "git":
        return git_targets(toks, ctx, env)
    if verb == "find":
        return find_targets(toks, ctx, depth)
    if verb == "xargs":
        return xargs_targets(toks, ctx, depth)
    return []


def shell_c_string(toks):
    """The command string of `sh|bash|zsh|dash -c '<string>'`, else None."""
    if os.path.basename(toks[0]) not in SHELLS:
        return None
    k, found = 1, False
    while k < len(toks):
        tok = toks[k]
        if tok in SHELL_OPTS_WITH_VALUE:
            k += 2
            continue
        if not found and re.match(r"^-[a-zA-Z]*c[a-zA-Z]*$", tok):
            found = True
            k += 1
            continue
        if tok.startswith(("-", "+")):
            k += 1
            continue
        return tok if found else None  # without -c: `bash script.sh ...`
    return None


def ssh_remote(toks):
    """(host, remote command) for `ssh [opts] host cmd...` (wrappers already stripped), else (None, None)."""
    if os.path.basename(toks[0]) != "ssh":
        return None, None
    i = 1
    while i < len(toks) and toks[i].startswith("-"):
        i += 2 if (len(toks[i]) == 2 and toks[i][1] in SSH_OPTS_WITH_VALUE) else 1
    if i >= len(toks) - 1:
        return None, None
    return toks[i], " ".join(toks[i + 1:])


def apply_cd(toks, ctx, definite):
    """Update ctx for cd/pushd/popd. A cd that may not run (conditional, piped) keeps the old cwds too."""
    verb = toks[0]
    args = [a for a in toks[1:] if a == "-" or not a.startswith("-")]
    if verb == "popd":
        new = ctx.stack.pop() if ctx.stack else {None}
    elif not args:
        if verb == "cd":
            new = {"~" if ctx.remote else (None if "HOME" in SPECIAL_MENTIONED else
                                             os.path.realpath(os.path.expanduser("~")))}
        else:
            new = {None}  # pushd without a directory swaps the top two stack entries
    else:
        new = {resolve_dir(args[0], c, ctx.remote) for c in ctx.cwds}
    if verb == "pushd":
        ctx.stack.append(set(ctx.cwds))
    ctx.cwds = set(new) if definite else ctx.cwds | set(new)


def _assign_value(raw, w, ctx):
    """Expanded value of an assignment word NAME=value (tilde expanded like the shell does)."""
    v = expand(raw.split("=", 1)[1], ctx)
    if v.startswith("~") and not ctx.remote and (v == "~" or v.startswith("~/")):
        v = (UNK if "HOME" in SPECIAL_MENTIONED else os.path.expanduser("~")) + v[1:]
    return v


def eval_simple(cmd, ctx, depth, certain):
    sfx = " (remote)" if ctx.remote else ""
    for w in cmd.words + [t for _, t in cmd.redirs if t is not None]:
        for body in w.subs:  # command/process substitutions run in a subshell that starts in the current cwd
            check_command(body, ctx.copy(), depth + 1)
        for body in w.arith:
            check_arith_body(body, ctx, depth)
    for op, t in cmd.redirs:  # redirections open files in the shell's cwd, before the command runs
        if t is None or op not in WRITE_REDIRS:
            continue
        tgt = final(expand(t, ctx))
        if op == ">&" and re.match(r"^(\d+|-)$", tgt):
            continue  # descriptor duplication
        check_target(tgt, "Bash write" + sfx, ctx)
    words = [final(expand(w, ctx)) for w in cmd.words]
    raws = [w.text for w in cmd.words]
    # Leading NAME=value words: shell assignments (no command) or this command's environment.
    k, env = 0, {}
    while k < len(words) and re.match(r"^[A-Za-z_]\w*=", raws[k]):
        env[raws[k].split("=", 1)[0]] = final(_assign_value(raws[k], cmd.words[k], ctx))
        k += 1
    if k == len(words):
        for name, v in env.items():
            set_var(ctx, name, v, certain)
        return
    toks = words[k:]
    if toks and toks[0] in DECLARE:
        for raw in raws[k + 1:]:
            if re.match(r"^[A-Za-z_]\w*=", raw):
                set_var(ctx, raw.split("=", 1)[0], final(_assign_value(raw, None, ctx)), certain)
        return
    keyword_led = bool(toks) and toks[0] in CONTROL_KEYWORDS
    toks, chdirs, shell = strip_prefixes(toks)
    if shell is not None:
        check_command(shell, ctx.chdir(chdirs), depth + 1)
        return
    if not toks:
        return
    host, rcmd = ssh_remote(toks)
    if host:
        check_command(rcmd, Ctx({"~"}, remote=True), depth + 1)
        return
    if toks[0] in CD_VERBS:
        definite = certain and not keyword_led and not chdirs
        apply_cd(toks, ctx, definite)
        return
    cctx = ctx.chdir(chdirs)
    inner = shell_c_string(toks)
    if inner is not None:
        check_command(inner, cctx.copy(), depth + 1)
        return
    if os.path.basename(toks[0]) == "eval":
        check_command(" ".join(toks[1:]), cctx.copy(), depth + 1)
        return
    verb = os.path.basename(toks[0])
    for tgt, how, tctx in command_targets(toks, cctx, env, depth):
        if verb in ("scp", "rsync") and re.match(r"^[\w.@-]+:", tgt):
            tgt = tgt.split(":", 1)[1] or "~"
            tctx = Ctx({"~"}, remote=True)
            how += " (remote)"
            if not (os.path.isabs(tgt) or tgt.startswith("~")):
                tgt = "~/" + tgt
        check_target(tgt, how + sfx, tctx)


def set_var(ctx, name, value, certain):
    """An assignment that may not run makes the variable unknown unless the value is unchanged."""
    if certain or ctx.vars.get(name) == value:
        ctx.vars[name] = value
    else:
        ctx.vars[name] = UNK


def eval_list(items, ctx, depth):
    for andor, sep in items:
        eval_andor(andor, ctx, depth, background=(sep == "&"))


def eval_andor(andor, ctx, depth, background):
    """In `a && b && c` each element runs only if the previous succeeded, so a cd or assignment applies to the rest of
    the && chain. After `||`, at the end of the list (a cd can fail; `;` does not stop) and for background jobs, the
    earlier cwds stay candidates; assignments behind `&&`/`||` become unknown afterwards if they changed a value.
    No cd (absolute, existing, local or remote) drops the old cwds beyond its `&&` chain."""
    seen = set(ctx.cwds)
    start_vars = dict(ctx.vars)
    late = set()
    for k, (pipe, op) in enumerate(andor):
        if op == "||":
            ctx.cwds |= seen  # an earlier cd may have failed
        before = dict(ctx.vars)
        eval_pipeline(pipe, ctx, depth, certain=not background)
        if k > 0 or background:
            late |= {n for n in ctx.vars if ctx.vars.get(n) != before.get(n)}
        seen |= ctx.cwds
    ctx.cwds |= seen
    for n in late:
        if ctx.vars.get(n) != start_vars.get(n):
            ctx.vars[n] = UNK


def eval_pipeline(cmds, ctx, depth, certain):
    piped = len(cmds) > 1
    for cmd in cmds:
        eval_command(cmd, ctx, depth, certain and not piped)


def eval_command(cmd, ctx, depth, certain):
    if isinstance(cmd, Group):
        for op, t in cmd.redirs:  # a group's redirections resolve against the cwd outside the group
            for body in (t.subs if t is not None else []):
                check_command(body, ctx.copy(), depth + 1)
            for body in (t.arith if t is not None else []):
                check_arith_body(body, ctx, depth)
            if t is None or op not in WRITE_REDIRS:
                continue
            tgt = final(expand(t, ctx))
            if op == ">&" and re.match(r"^(\d+|-)$", tgt):
                continue
            check_target(tgt, "Bash write" + (" (remote)" if ctx.remote else ""), ctx)
        if cmd.kind == "(":
            eval_list(cmd.body, ctx.copy(), depth + 1)  # a subshell never changes the outer cwd or variables
        else:
            outer = set(ctx.cwds)
            eval_list(cmd.body, ctx, depth + 1)
            if not certain:
                ctx.cwds |= outer
        return
    eval_simple(cmd, ctx, depth, certain)


def check_arith_body(body, ctx, depth):
    """A `((...))` body read as nested subshells (sh, dash, busybox). A body that is not valid command syntax cannot
    run that way (it is then only arithmetic), so a parse failure is ignored; evaluation errors still block."""
    if depth + 1 > MAX_NEST:
        raise ValueError("command nesting deeper than %d" % MAX_NEST)
    try:
        items = parse(lex(body))
    except ShellSyntaxError:
        return
    eval_list(items, ctx.copy(), depth + 1)


def check_command(c, ctx, depth=0):
    """Walk every simple command of a shell string, tracking possible cwds and literal variables (fail closed)."""
    _test_fault("check_command")
    if depth > MAX_NEST:
        raise ValueError("command nesting deeper than %d" % MAX_NEST)
    if depth == 0:
        scan_special(c)  # recursive itself: substitutions and shell strings
    eval_list(parse(lex(c)), ctx, depth)


def hook_cwd():
    c = data.get("cwd")
    if not isinstance(c, str) or not os.path.isabs(c):
        c = os.getcwd()
    return os.path.realpath(c)


def evaluate():
    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        fp = inp.get("file_path") or inp.get("notebook_path") or ""
        if isinstance(fp, str) and fp:
            _test_fault("evaluate")
            check_target(fp, tool, Ctx({hook_cwd()}))
        return
    if tool != "Bash":
        return
    cmd = inp.get("command")
    if not isinstance(cmd, str) or not cmd.strip():
        return  # no command: nothing to guard (benign, as before)
    # Path checks first: no prefix or approval ever unlocks ESP/USB/Library writes or the Limine/Linux never-touch
    # paths. A parse error must not skip the destructive check below, so it is remembered and blocks afterwards.
    parse_error = None
    try:
        check_command(cmd, Ctx({hook_cwd()}))
    except Exception as e:  # block() exits via SystemExit, which is not caught here
        parse_error = e
    # RYZENTOSH_OWNER_APPROVED=1 applies only to this destructive-command check (plain regex on the raw command).
    if DESTRUCTIVE.search(cmd) and "RYZENTOSH_OWNER_APPROVED=1" not in cmd:
        block("Destructive disk/NVRAM/SIP command needs explicit owner approval first (see efi-and-boot.md approval "
              "matrix). After the owner approves in chat, re-run it with RYZENTOSH_OWNER_APPROVED=1. The prefix only "
              "covers this destructive-command check; it never unlocks ESP, USB or /Library path writes.")
    if parse_error is not None:
        raise parse_error


try:
    evaluate()
except Exception as e:  # fail closed: a guard bug must never let a write through
    block("guard error (%s: %s); blocked for safety. Simplify the command or ask the owner. %s"
          % (type(e).__name__, e, REF))
sys.exit(0)
