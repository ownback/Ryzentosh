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
- Target resolution (ADR-0009): relative targets resolve against the hook input `cwd` (fallback: os.getcwd()), and
  `cd`/`pushd`/`popd` are tracked through compound commands (`&&`, `||`, `;`, newlines). Every target is checked both
  normalised and through os.path.realpath, so a symlink into a protected root is caught. After a `cd` whose target
  cannot be resolved (`$VAR`, backticks, `~user`, `cd -`), relative targets that look like EFI paths are blocked.
  `sudo`/`doas`/`env`/`nohup`/`time`/`timeout` prefixes and shell keywords (`then`, `do`, ...) are stripped first.
  Remote (ssh) commands start in the remote home. Reads (the Read tool, cat, ls, plutil -p) stay unguarded.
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
SHELL_KEYWORDS = {"if", "then", "else", "elif", "do", "while", "until", "!", "{", "(", "time", "command", "exec",
                  "builtin", "nohup", "noglob"}
SUDO_OPTS_WITH_VALUE = set("ugpChDrtTUR")
ENV_OPTS_WITH_VALUE = {"-u", "-C", "-S", "-P", "--unset", "--chdir", "--split-string"}
# A relative path that looks like an EFI path (component-anchored, case-insensitive): blocked when the cwd is unknown.
EFI_LIKE = re.compile(r"(^|/)(EFI|OC)(/|$)", re.I)
UNKNOWN = object()  # resolve() marker: relative EFI-like target, cwd unknown


def segments(c):
    """Split on unquoted &&, ||, ;, | and newlines (quotes kept, so `ssh host 'a && b'` stays one segment)."""
    out, cur, q, i = [], [], None, 0
    while i < len(c):
        ch = c[i]
        if q:
            if ch == "\\" and q == '"' and i + 1 < len(c):
                cur.append(c[i:i + 2])
                i += 2
                continue
            if ch == q:
                q = None
            cur.append(ch)
        elif ch == "\\" and i + 1 < len(c):
            cur.append(c[i:i + 2])
            i += 2
            continue
        elif ch in "'\"":
            q = ch
            cur.append(ch)
        elif ch in ";|\n" or c.startswith("&&", i):
            out.append("".join(cur))
            cur = []
            if c.startswith("&&", i) or c.startswith("||", i):
                i += 1
        else:
            cur.append(ch)
        i += 1
    out.append("".join(cur))
    return [x for x in out if x.strip()]


def strip_prefixes(toks):
    """Drop VAR=val assignments, shell keywords and sudo/doas/env/timeout wrappers (with their options)."""
    i = 0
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
                if len(o) == 2 and o[1] in SUDO_OPTS_WITH_VALUE:
                    i += 1
        elif base == "env":
            i += 1
            while i < len(toks) and (toks[i].startswith("-") or re.match(r"^\w+=", toks[i])):
                o = toks[i]
                i += 1
                if o == "--":
                    break
                if o in ENV_OPTS_WITH_VALUE:
                    i += 1
        elif base in ("timeout", "gtimeout", "nice"):
            i += 1
            while i < len(toks) and (toks[i].startswith("-") or re.match(r"^\d+(\.\d+)?[smhd]?$", toks[i])):
                i += 1
        else:
            break
    return toks[i:]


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


def command_tokens(seg):
    """Tokens of the segment's command with redirections, assignments and wrappers removed."""
    seg_nr = re.sub(r"\d*>>?\s*(\"[^\"]+\"|'[^']+'|\S+)", " ", seg).lstrip(" \t({")
    return strip_prefixes(split_tokens(seg_nr))


def targets_of(seg):
    """Return (path, how) pairs for every path the segment may write."""
    t = []
    for m in re.finditer(r">>?\s*(\"[^\"]+\"|'[^']+'|(?:\\ |\S)+)", seg):
        tgt = m.group(1).strip("\"'").replace("\\ ", " ")
        if tgt and not tgt.startswith("&"):  # 2>&1 duplicates a descriptor, it names no file
            t.append((tgt, "Bash write"))
    toks = command_tokens(seg)
    if not toks:
        return t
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
        if conditional[verb]:
            t += [(a, "Bash write") for a in args]
    elif verb in ALL_ARGS_ARE_TARGETS or toks[0] in ALL_ARGS_ARE_TARGETS:
        t += [(a, "Bash write") for a in args]
    elif verb in WRITERS:
        t += [(a, WRITER_HOW) for a in writer_candidates(toks)]
    return t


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


class Ctx(object):
    """Working directory while walking one command: a path, or None when it cannot be known."""

    def __init__(self, cwd, remote=False):
        self.cwd = cwd
        self.stack = []
        self.remote = remote


def _candidates(path, remote):
    """The normalised path, plus its realpath for local paths (symlinks into protected roots)."""
    out = [os.path.normpath(path)]
    if not remote:
        real = os.path.realpath(path)
        if real not in out:
            out.append(real)
    return out


def _remote_home(p):
    return p == "~" or p.startswith("~/")


def resolve(tgt, ctx):
    """Absolute candidate paths for a target, or [UNKNOWN] for an EFI-like relative target with an unknown cwd.

    A remote (ssh) command starts in the remote home, written "~"; paths that stay under it are never protected.
    """
    t = tgt
    if not ctx.remote and t.startswith("~"):
        t = os.path.expanduser(t)
    if os.path.isabs(t):
        return _candidates(t, ctx.remote)
    if ctx.remote and _remote_home(t):
        return []
    if ctx.cwd is not None:
        p = os.path.join(ctx.cwd, t)
        if os.path.isabs(p):
            return _candidates(p, ctx.remote)
        if _remote_home(os.path.normpath(p)):
            return []
    return [UNKNOWN] if EFI_LIKE.search(t) else []


def resolve_dir(arg, ctx):
    """New cwd for `cd arg`, or None when it cannot be resolved statically."""
    if arg == "-" or re.search(r"[$`*?\[]", arg):
        return None
    if arg.startswith("~"):
        if not _remote_home(arg):
            return None  # ~user: unknown
        if not ctx.remote:
            arg = os.path.expanduser(arg)
    if not os.path.isabs(arg) and not _remote_home(arg):
        if ctx.cwd is None:
            return None
        arg = os.path.join(ctx.cwd, arg)
    if ctx.remote:
        n = os.path.normpath(arg)
        return n if (os.path.isabs(n) or _remote_home(n)) else None  # climbed out of the remote home: unknown
    return os.path.realpath(arg)


def apply_cd(toks, ctx):
    verb = toks[0]
    args = [a for a in toks[1:] if a == "-" or not a.startswith("-")]
    if verb == "popd":
        ctx.cwd = ctx.stack.pop() if ctx.stack else None
        return
    if not args:
        if verb == "cd":
            ctx.cwd = "~" if ctx.remote else os.path.realpath(os.path.expanduser("~"))
        else:
            ctx.cwd = None  # pushd without a directory swaps the top two stack entries
        return
    new = resolve_dir(args[0], ctx)
    if verb == "pushd":
        ctx.stack.append(ctx.cwd)
    ctx.cwd = new


def check_target(tgt, how, ctx):
    for p in resolve(tgt, ctx):
        if p is UNKNOWN:
            block("%s on relative path '%s' after a cd whose target cannot be resolved ($VAR, backticks, ~user, cd -, "
                  "remote shell): it looks like an EFI path, so it is blocked. Use an absolute path. %s"
                  % (how, tgt, REF))
        if PROT.match(p):
            check_path(p, how)


def check_command(c, ctx, depth=0):
    # A remote command is one shell string; split it on ';', '&&', '|' like a local one.
    _test_fault("check_command")
    for seg in segments(c):
        host, rcmd = ssh_split(seg)
        if host and depth < 2:
            check_command(rcmd, Ctx("~", remote=True), depth + 1)
            continue
        toks = command_tokens(seg)
        if toks and toks[0] in CD_VERBS:
            apply_cd(toks, ctx)
            continue
        for tgt, how in targets_of(seg):
            check_target(tgt, how + (" (remote)" if ctx.remote else ""), ctx)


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
            check_target(fp, tool, Ctx(hook_cwd()))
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
        check_command(cmd, Ctx(hook_cwd()))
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
