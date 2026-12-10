#!/usr/bin/python3
"""PreToolUse guard for writes to ESPs, /System and /Library/Extensions.

Rules (see .agents/skills/ryzentosh/references/efi-and-boot.md; ADR-0008, ADR-0009, fail closed):
- Internal ESP (macOS /Volumes/NO NAME; Linux /boot or /efi): never-touch paths (Limine/Linux) are always blocked with
  "never allowed". Every other write is blocked for every session too, except the Linux bridge mailbox
  RYZENTOSH-BRIDGE/. Agents stage only through tools/efi-stage, which writes in-process (not through a tool call)
  after checking the EFI lock and --pr.
- USB known-good ESP (/Volumes/BIOS, /run/media/<user>/BIOS, /media/<user>/BIOS): always blocked (promotion is an
  owner step until a lock-checking promote tool exists). An unlabelled ESP (/Volumes/EFI): always blocked.
- /System: always blocked. /Library/Extensions, /Library/LaunchDaemons, /Library/LaunchAgents: always blocked (owner step).
- The same rules apply to commands sent over ssh (the remote command is parsed the same way).
- Target resolution (ADR-0009): relative targets resolve against the hook input `cwd` (fallback: os.getcwd()).
  The guard keeps a set of possible cwds: a plain `cd`/`pushd`/`popd` replaces it; a cd that may not run (behind
  `&&`/`||`, in `( )`/`{ }`, a pipeline, `&`, or after if/while) adds to it. Every target is checked against every
  candidate, normalised and through os.path.realpath (symlinks into protected roots). `env -C`, `sudo -D` and
  `git -C` change the directory of one command; git subcommands that write the work tree are checked as writes to
  it. Redirections on every segment are checked (`>`, `>>`, `>|`, `>&file`, `&>file`; fd duplication is skipped).
  `sh|bash|zsh|dash -c` strings, `eval`, `$(...)`, backticks and `<(...)`/`>(...)` are parsed recursively from the
  current cwds. An unresolvable directory (`$VAR`, backticks, `~user`, `cd -`, leaving the remote home) makes
  relative targets that name an ESP path or mount root (EFI, OC, BOOT, loader, limine*, Volumes, boot, efi) block.
  `sudo`/`doas`/`env`/`nohup`/`time`/`timeout` prefixes and shell keywords are stripped. Remote (ssh) commands start
  in the remote home. Reads (the Read tool, cat, ls, plutil -p) stay unguarded.
- Destructive disk commands (diskutil erase*/partition*/apfs delete*, newfs, dd of=, gpt, nvram -c) are blocked:
  they need recorded owner approval, and the owner runs them or prefixes RYZENTOSH_OWNER_APPROVED=1 after approving in chat.
  The prefix applies only to this check, which runs after the path checks; it never unlocks a path block.
- Copy/archive/download tools (cp, mv, ln, install, rsync, scp, ditto, tar, unzip, dd, ...): every path argument is
  checked, sources included, plus every --opt=value and -Xvalue suffix, because bundled short options and GNU
  long-option abbreviations hide which token is the target. Reading from a protected path with them is blocked too.
- Fail closed: if evaluating a tool call raises, the call is blocked ("guard error, blocked for safety"). A payload
  that is not a JSON object, or a Bash call without a command, is not guarded (as before).
This is a guard rail against mistakes, not a security boundary.
"""
import os
import re
import shlex
import sys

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
        block("%s on the known-good USB '%s' is blocked for every session: promotion is an owner step until a "
              "lock-checking promote tool exists. %s" % (how, path, REF))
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
                        "PlistBuddy", "/usr/libexec/PlistBuddy", "plutil", "sed", "perl", "xattr", "kmutil", "launchctl"}
# Copy, move, link, archive and download tools: bundled short options (`cp -vt DIR`, `tar -xvC DIR`) and GNU long-option
# abbreviations (`--target=DIR`, `--direc=DIR`) make "which token is the target" unreliable, so every path argument is
# checked, sources included (fail closed). Reading from a protected path with these tools is therefore blocked too;
# use cat, plutil -p, ls or the Read tool for reads. RYZENTOSH-BRIDGE/ stays usable (check_path allows it).
WRITERS = {"cp", "gcp", "mv", "gmv", "ln", "gln", "install", "ginstall", "rsync", "scp", "ditto", "tar", "gtar",
           "bsdtar", "unzip", "dd", "cpio", "pax", "7z", "7za", "curl", "wget"}
WRITER_HOW = ("Bash copy/write (every path argument of a copy, archive or download tool is checked, "
              "sources too)")
CD_VERBS = ("cd", "pushd", "popd")
# Words that may precede a command. CONTROL_KEYWORDS make a following cd conditional (it may not run).
CONTROL_KEYWORDS = {"if", "then", "else", "elif", "do", "while", "until", "!"}
SHELL_KEYWORDS = CONTROL_KEYWORDS | {"{", "(", "time", "command", "exec", "builtin", "nohup", "noglob"}
SHELLS = {"sh", "bash", "zsh", "dash", "ksh", "mksh"}
SUDO_OPTS_WITH_VALUE = set("ugpChrtTUR")
ENV_OPTS_WITH_VALUE = {"-u", "-S", "-P", "--unset", "--split-string"}
GIT_OPTS_WITH_VALUE = {"-c", "--git-dir", "--namespace", "--exec-path", "--config-env", "--super-prefix"}
# git subcommands that write the work tree (checked as a write to the work tree directory).
GIT_WRITES = {"checkout", "switch", "restore", "reset", "clean", "rm", "mv", "apply", "am", "merge", "pull", "stash",
              "init", "clone", "worktree", "cherry-pick", "revert", "rebase", "submodule"}
# Unknown cwd: a relative target naming an ESP path or a protected mount root (component-anchored, case-insensitive)
# is blocked; other relative targets stay allowed (`cd "$dir" && make` must keep working).
EFI_LIKE = re.compile(r"(^|/)(EFI|OC|BOOT|loader|Volumes|efi|666a6cbfa3c24f47a6865da2e07f2d64)(/|$)|(^|/)limine", re.I)
UNKNOWN = object()  # resolve() marker: relative EFI-like target, cwd unknown
SUB = "$__ryzsub"  # placeholder for a command/process substitution (parsed separately; its value is unknown)
MAX_NEST = 8
TARGET = r"(\"[^\"]+\"|'[^']+'|(?:\\ |\S)+)"
REDIR_RE = re.compile(r">>?\|?(&?)\s*" + TARGET)  # >, >>, >|, >&file, &>file, &>>file, 2>file
REDIR_STRIP_RE = re.compile(r"\d*&?>>?\|?&?\s*" + TARGET)


def _match_close(c, i):
    """Index of the ')' closing a '(' that ends just before c[i] (quote and nesting aware); len(c) if unclosed."""
    depth, q = 1, None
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
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return len(c)


def _backtick_end(c, i):
    while i < len(c):
        if c[i] == "\\":
            i += 2
            continue
        if c[i] == "`":
            return i
        i += 1
    return len(c)


class Seg(object):
    def __init__(self, text, op_before, op_after, grouped, subs):
        self.text, self.op_before, self.op_after, self.grouped, self.subs = text, op_before, op_after, grouped, subs
        self.first = op_before in (None, ";", "\n", "&")
        self.piped = op_before == "|" or op_after == "|"
        self.background = op_after == "&"
        self.list_has_or = False


def scan(c):
    """Split a command into simple-command segments on unquoted &&, ||, |, |&, ;, & and newlines.

    $(...), backticks, <(...) and >(...) are replaced by a placeholder and returned as `subs` for recursion.
    `( ... )` and `{ ... }` groups mark their segments `grouped`. `>|` and `>&`/`&>`/`2>&1` are not separators.
    """
    segs, cur, subs, q, depth, grouped, op_before, i, n = [], [], [], None, 0, False, None, 0, len(c)
    while i < n:
        ch = c[i]
        if q == "'":
            cur.append(ch)
            if ch == "'":
                q = None
            i += 1
            continue
        if ch == "\\" and i + 1 < n:
            cur.append(c[i:i + 2])
            i += 2
            continue
        if c.startswith("$(", i) or (q is None and c[i:i + 2] in ("<(", ">(")):
            j = _match_close(c, i + 2)
            subs.append(c[i + 2:j])
            cur.append(SUB)
            i = j + 1
            continue
        if ch == "`":
            j = _backtick_end(c, i + 1)
            subs.append(c[i + 1:j])
            cur.append(SUB)
            i = j + 1
            continue
        if q == '"':
            cur.append(ch)
            if ch == '"':
                q = None
            i += 1
            continue
        if ch in "'\"":
            q = ch
            cur.append(ch)
            i += 1
            continue
        text = "".join(cur)
        if ch in "()":
            depth = depth + 1 if ch == "(" else max(0, depth - 1)
            grouped = True
            i += 1
            continue
        if ch in "{}" and not text.strip() and (i + 1 >= n or c[i + 1] in " \t\n;&|)"):
            depth = depth + 1 if ch == "{" else max(0, depth - 1)
            grouped = True
            i += 1
            continue
        op, adv = None, 1
        if c[i:i + 2] in ("&&", "||", "|&"):
            op, adv = c[i:i + 2], 2
        elif ch == "|" and not text.endswith(">"):
            op = "|"
        elif ch in ";\n":
            op = ch
        elif ch == "&" and not text.endswith((">", "<")) and not c.startswith("&>", i):
            op = "&"
        if op:
            op = "|" if op == "|&" else op
            segs.append(Seg(text, op_before, op, grouped, subs))
            cur, subs, op_before, grouped = [], [], op, depth > 0
            i += adv
            continue
        cur.append(ch)
        i += 1
    segs.append(Seg("".join(cur), op_before, None, grouped, subs))
    lst = []
    for s in segs + [None]:
        if s is None or (s.first and lst):
            has_or = any(x.op_after == "||" for x in lst)
            for x in lst:
                x.list_has_or = has_or
            lst = []
        if s is not None:
            lst.append(s)
    return segs


def strip_prefixes(toks):
    """Drop VAR=val assignments, shell keywords and sudo/doas/env/timeout wrappers (with their options).

    Returns (tokens, chdirs): `sudo -D dir` and `env -C dir` change the directory of that one command.
    """
    i, chdirs = 0, []
    while i < len(toks):
        t = toks[i]
        base = os.path.basename(t)
        if re.match(r"^\w+=", t) or t in SHELL_KEYWORDS:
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
                elif len(o) == 2 and o[1] in SUDO_OPTS_WITH_VALUE:
                    i += 1
        elif base == "env":
            i += 1
            while i < len(toks) and (toks[i].startswith("-") or re.match(r"^\w+=", toks[i])):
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
                elif o in ENV_OPTS_WITH_VALUE:
                    i += 1
        elif base in ("timeout", "gtimeout", "nice"):
            i += 1
            while i < len(toks) and (toks[i].startswith("-") or re.match(r"^\d+(\.\d+)?[smhd]?$", toks[i])):
                i += 1
        else:
            break
    return toks[i:], chdirs


def split_tokens(s):
    try:
        return shlex.split(s)
    except ValueError:
        return s.split()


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


def redirect_targets(seg):
    """Files a segment's output redirections open. `>&2`, `2>&1`, `>&-` duplicate descriptors and name no file."""
    out = []
    for m in REDIR_RE.finditer(seg):
        tgt = m.group(2).strip("\"'").replace("\\ ", " ")
        if tgt.startswith("&"):
            tgt = tgt[1:]
            if re.match(r"^(\d+|-)$", tgt):
                continue
        elif m.group(1) and re.match(r"^(\d+|-)$", tgt):
            continue
        if tgt:
            out.append(tgt)
    return out


def git_targets(toks, ctx):
    """For git subcommands that write the work tree: the work tree (after -C) plus explicit destinations."""
    i, chdirs, extra = 1, [], []
    while i < len(toks) and toks[i].startswith("-"):
        o = toks[i]
        i += 1
        if o == "-C":
            if i < len(toks):
                chdirs.append(toks[i])
            i += 1
        elif o == "--work-tree":
            if i < len(toks):
                extra.append(toks[i])
            i += 1
        elif o.startswith("--work-tree="):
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


def command_targets(toks, ctx):
    """(path, how, ctx) for every path the command (prefixes already stripped) may write."""
    verb = os.path.basename(toks[0])
    args = [a for a in toks[1:] if not a.startswith("-")]
    joined = " ".join(toks[1:])
    conditional = {
        "PlistBuddy": re.search(r"-c\s+['\"]?\s*(Set|Add|Delete|Merge|Import|Clear|Save|Copy)\b", joined, re.I),
        "plutil": re.search(r"-(replace|insert|remove|convert|create)\b", joined),
        "sed": re.search(r"(^|\s)-[a-zA-Z]*i", joined),
        "perl": re.search(r"(^|\s)-[a-zA-Z]*i", joined),
        "kmutil": re.search(r"\b(install|load|unload|create|rebuild)\b", joined),
        "launchctl": re.search(r"\b(load|unload|bootstrap|bootout|enable|disable)\b", joined),
        "bless": re.search(r"--(folder|file|mount|device|setBoot|nextonly|bootefi)\b", joined),
    }
    if verb in conditional:
        return [(a, "Bash write", ctx) for a in args] if conditional[verb] else []
    if verb in ALL_ARGS_ARE_TARGETS or toks[0] in ALL_ARGS_ARE_TARGETS:
        return [(a, "Bash write", ctx) for a in args]
    if verb in WRITERS:
        return [(a, WRITER_HOW, ctx) for a in writer_candidates(toks)]
    if verb == "git":
        return git_targets(toks, ctx)
    return []


def shell_c_string(toks):
    """The command string of `sh|bash|zsh|dash -c '<string>'`, else None."""
    if os.path.basename(toks[0]) not in SHELLS:
        return None
    for k, tok in enumerate(toks[1:], 1):
        if re.match(r"^-[a-zA-Z]*c[a-zA-Z]*$", tok):
            rest = [t for t in toks[k + 1:] if not t.startswith("-")]
            return rest[0] if rest else None
        if not tok.startswith(("-", "+")):
            return None  # `bash script.sh ...`
    return None


SSH_OPTS_WITH_VALUE = set("bcDEeFIiJLlmOopQRSWw")


def ssh_split(seg):
    """Return (host, remote command) for an `ssh [opts] host cmd...` segment, else (None, None)."""
    try:
        toks = shlex.split(seg)
    except ValueError:
        return None, None
    while toks and (re.match(r"^\w+=", toks[0]) or toks[0] in ("env", "command", "exec", "time", "timeout")
                    or re.match(r"^\d+[smh]?$", toks[0])):
        toks = toks[1:]
    if not toks or os.path.basename(toks[0]) != "ssh":
        return None, None
    i = 1
    while i < len(toks) and toks[i].startswith("-"):
        i += 2 if (len(toks[i]) == 2 and toks[i][1] in SSH_OPTS_WITH_VALUE) else 1
    if i >= len(toks) - 1:
        return None, None
    return toks[i], " ".join(toks[i + 1:])


def _remote_home(p):
    return p == "~" or p.startswith("~/")


class Ctx(object):
    """Possible working directories while walking one command: paths, "~..." (remote home) or None (unknown)."""

    def __init__(self, cwds, remote=False, stack=None):
        self.cwds = set(cwds)
        self.remote = remote
        self.stack = [set(s) for s in (stack or [])]

    def copy(self):
        return Ctx(self.cwds, self.remote, self.stack)

    def chdir(self, dirs):
        c = self.copy()
        for d in dirs:
            c.cwds = {resolve_dir(d, w, self.remote) for w in c.cwds}
        return c


def _candidates(path, remote):
    """The normalised path, plus its realpath for local paths (symlinks into protected roots)."""
    out = [os.path.normpath(path)]
    if not remote:
        real = os.path.realpath(path)
        if real not in out:
            out.append(real)
    return out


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


def resolve(tgt, ctx):
    """Candidate absolute paths for a target over every possible cwd; UNKNOWN for an EFI-like unresolvable one."""
    t = tgt if ctx.remote or not tgt.startswith("~") else os.path.expanduser(tgt)
    out = []
    for cwd in ctx.cwds:
        for p in _resolve_one(t, cwd, ctx.remote):
            if not any(p is q for q in out):
                out.append(p)
    return out


def resolve_dir(arg, cwd, remote):
    """New cwd for `cd arg` from one cwd, or None when it cannot be resolved statically."""
    if arg == "-" or re.search(r"[$`*?\[]", arg):
        return None
    if arg.startswith("~"):
        if not _remote_home(arg):
            return None  # ~user: unknown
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


def apply_cd(toks, ctx, definite):
    """Update ctx for cd/pushd/popd. A cd that may not run (conditional, grouped, piped) keeps the old cwds too."""
    verb = toks[0]
    args = [a for a in toks[1:] if a == "-" or not a.startswith("-")]
    if verb == "popd":
        new = ctx.stack.pop() if ctx.stack else {None}
    elif not args:
        if verb == "cd":
            new = {"~" if ctx.remote else os.path.realpath(os.path.expanduser("~"))}
        else:
            new = {None}  # pushd without a directory swaps the top two stack entries
    else:
        new = {resolve_dir(args[0], c, ctx.remote) for c in ctx.cwds}
    if verb == "pushd":
        ctx.stack.append(set(ctx.cwds))
    ctx.cwds = set(new) if definite else ctx.cwds | set(new)


def check_target(tgt, how, ctx):
    for p in resolve(tgt, ctx):
        if p is UNKNOWN:
            block("%s on '%s' with an unresolvable directory ($VAR, backticks, ~user, cd -, a path outside the "
                  "remote home): it looks like an ESP path, so it is blocked. Use an absolute path. %s"
                  % (how, tgt, REF))
        if PROT.match(p):
            check_path(p, how)


def check_command(c, ctx, depth=0):
    """Walk every simple command of a shell string, tracking the possible cwds (fail closed)."""
    _test_fault("check_command")
    if depth > MAX_NEST:
        raise ValueError("command nesting deeper than %d" % MAX_NEST)
    sfx = " (remote)" if ctx.remote else ""
    for s in scan(c):
        for sub in s.subs:  # command/process substitutions run in a subshell that starts in the current cwd
            check_command(sub, ctx.copy(), depth + 1)
        if not s.text.strip():
            continue
        host, rcmd = ssh_split(s.text)
        if host:
            check_command(rcmd, Ctx({"~"}, remote=True), depth + 1)
            continue
        for tgt in redirect_targets(s.text):  # redirections open files in the shell's cwd, before the command runs
            check_target(tgt, "Bash write" + sfx, ctx)
        raw = split_tokens(REDIR_STRIP_RE.sub(" ", s.text))
        toks, chdirs = strip_prefixes(raw)
        if not toks:
            continue
        if toks[0] in CD_VERBS:
            definite = (s.first and not s.grouped and not s.piped and not s.background and not s.list_has_or
                        and not (raw and raw[0] in CONTROL_KEYWORDS) and not chdirs)
            apply_cd(toks, ctx, definite)
            continue
        cctx = ctx.chdir(chdirs)
        inner = shell_c_string(toks)
        if inner is not None:
            check_command(inner, cctx.copy(), depth + 1)
            continue
        if os.path.basename(toks[0]) == "eval":
            check_command(" ".join(toks[1:]), cctx.copy(), depth + 1)
            continue
        for tgt, how, tctx in command_targets(toks, cctx):
            check_target(tgt, how + sfx, tctx)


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
