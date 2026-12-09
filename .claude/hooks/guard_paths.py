#!/usr/bin/python3
"""PreToolUse guard for writes to ESPs, /System and /Library/Extensions.

Rules (see .agents/skills/ryzentosh/references/efi-and-boot.md):
- Internal ESP: never-touch paths are always blocked. Writable paths need the EFI lock and a control-plane main-checkout session.
- USB known-good ESP: writes need the EFI lock (promotion only).
- /System: always blocked. /Library/Extensions, /Library/LaunchDaemons: need the EFI lock and a main-checkout session.
- Policy (ADR-0008) is stricter: agents stage only via tools/efi-stage; promotion and other direct ESP/USB/Library writes
  are owner steps until a lock-checking tool exists.
- Destructive disk commands (diskutil erase*/partition*/apfs delete*, newfs, dd of=, gpt, nvram -c) are blocked:
  they need recorded owner approval, and the owner runs them or prefixes RYZENTOSH_OWNER_APPROVED=1 after approving in chat.
This is a guard rail against mistakes, not a security boundary.
"""
import os
import re
import shlex
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from ryz_common import (ESP_INTERNAL, ESP_USB, ESP_NEVER, ESP_WRITABLE, ESP_WRITABLE_RE,  # noqa: E402
                        block, lock_held_by_root, read_input, role_for)

data = read_input()
tool = data.get("tool_name", "")
inp = data.get("tool_input", {}) or {}
cwd = data.get("cwd") or os.getcwd()


def esp_rel(path):
    for base in (ESP_INTERNAL, ESP_USB):
        if path == base or path.startswith(base + "/"):
            return base, path[len(base):].lstrip("/")
    return None, None


def check_path(path, how, lock_ok=None):
    lock_ok = lock_ok or (lambda: lock_held_by_root(cwd))
    path = os.path.normpath(os.path.expanduser(path))
    base, rel = esp_rel(path)
    if base == ESP_INTERNAL:
        if any(rel == n or rel.startswith(n + "/") for n in ESP_NEVER) or rel in ("", "EFI"):
            block("%s on '%s' is never allowed: the internal ESP is shared with Linux (Limine). "
                  "Only EFI/OC*, opencore-*.txt and RYZENTOSH-BRIDGE are writable." % (how, path))
        ok = any(rel == w or rel.startswith(w + "/") for w in ESP_WRITABLE) or ESP_WRITABLE_RE.match(rel)
        if not ok:
            block("%s on '%s' is outside the writable ESP paths." % (how, path))
        if rel.startswith("RYZENTOSH-BRIDGE"):
            return
        if not lock_ok():
            block("%s on '%s' is blocked: agents write the internal ESP only through tools/efi-stage with the EFI lock held. "
                  "See .agents/skills/ryzentosh/references/efi-and-boot.md." % (how, path))
        return
    if base == ESP_USB:
        if not lock_ok():
            block("%s on the known-good USB '%s' is blocked: promotion is an owner step until a lock-checking tool exists. "
                  "See .agents/skills/ryzentosh/references/efi-and-boot.md." % (how, path))
        return
    if path.startswith("/System/") or path == "/System":
        block("%s on '%s': /System is sealed. Never write there." % (how, path))
    for p in ("/Library/Extensions", "/Library/LaunchDaemons", "/Library/LaunchAgents"):
        if path.startswith(p):
            if not lock_ok():
                block("%s on '%s' changes the live system and is blocked: it is an owner step until a lock-checking tool exists. "
                      "See .agents/skills/ryzentosh/references/efi-and-boot.md." % (how, path))


if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
    fp = inp.get("file_path") or inp.get("notebook_path") or ""
    if fp:
        check_path(fp, tool)
    sys.exit(0)

if tool != "Bash":
    sys.exit(0)

cmd = inp.get("command", "")
if "RYZENTOSH_OWNER_APPROVED=1" in cmd:
    sys.exit(0)

DESTRUCTIVE = re.compile(
    r"\bdiskutil\s+(erase\w*|partitionDisk|zeroDisk|secureErase|reformat|apfs\s+(delete\w*|eraseVolume)|"
    r"splitPartition|mergePartitions|resizeVolume|addPartition)\b|\bnewfs_\w+|\bgpt\s+(add|remove|destroy|create)\b|"
    r"\bdd\b[^|;]*\bof=/dev/|\bnvram\s+-c\b|\bfdisk\b.*-[ey]|\bcsrutil\s+(disable|enable|clear)\b|"
    r"\bmkfs(\.\w+)?\b|\bwipefs\b|\bsfdisk\b|\bblkdiscard\b|\bsgdisk\b[^|;]*\s-[Zzodn]\b|"
    r"\bparted\b[^|;]*\b(mklabel|mkpart|rm|resizepart)\b|\befibootmgr\b[^|;]*\s-[BbnoCc]\b")
if DESTRUCTIVE.search(cmd):
    block("Destructive disk/NVRAM/SIP command needs explicit owner approval first "
          "(see efi-and-boot.md approval matrix). After the owner approves in chat, re-run with RYZENTOSH_OWNER_APPROVED=1.")

PROT = re.compile(r"^(/Volumes/NO NAME|/Volumes/BIOS|/System|/Library/(Extensions|LaunchDaemons|LaunchAgents))(/|$)")
ALL_ARGS_ARE_TARGETS = {"rm", "rmdir", "mkdir", "touch", "chmod", "chown", "chflags", "tee", "truncate", "bless",
                        "PlistBuddy", "/usr/libexec/PlistBuddy", "plutil", "sed", "perl", "xattr", "kmutil", "launchctl"}
LAST_ARG_IS_TARGET = {"cp", "rsync", "ditto", "install", "ln", "scp"}
SOURCE_AND_TARGET = {"mv"}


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


def targets_of(seg):
    t = []
    for m in re.finditer(r">>?\s*(\"[^\"]+\"|'[^']+'|(?:\\ |\S)+)", seg):
        t.append(m.group(1).strip("\"'").replace("\\ ", " "))
    seg_nr = re.sub(r"\d*>>?\s*(\"[^\"]+\"|'[^']+'|\S+)", " ", seg)
    try:
        toks = shlex.split(seg_nr)
    except ValueError:
        toks = seg_nr.split()
    while toks and (re.match(r"^\w+=", toks[0]) or toks[0] in ("sudo", "-S", "-p", "''", "env", "command", "exec", "time")):
        toks = toks[1:]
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
            t += [a for a in args if a.startswith("/")]
    elif verb in ALL_ARGS_ARE_TARGETS or toks[0] in ALL_ARGS_ARE_TARGETS:
        t += args
    elif verb in LAST_ARG_IS_TARGET and args:
        t.append(args[-1])
    elif verb in SOURCE_AND_TARGET:
        t += args
    elif verb == "tar" and "-C" in toks:
        t.append(toks[toks.index("-C") + 1])
    elif verb == "unzip" and "-d" in toks:
        t.append(toks[toks.index("-d") + 1])
    elif verb == "dd":
        t += [a[3:] for a in toks if a.startswith("of=")]
    return t


SSH_OPTS_WITH_VALUE = set("bcDEeFIiJLlmOopQRSWw")
MAC_LOCK = "Projects/Ryzentosh/.agents/state/locks/efi.lock"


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


def remote_lock(host):
    """Lock check for a remote (ssh) write: the session is the control-plane main checkout by cwd and the EFI lock exists in
    the remote main checkout (tools/efi-lock runs there). Logic unchanged by ADR-0008."""
    def ok():
        if role_for(cwd)[0] != "root-orchestrator":
            return False
        try:
            r = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", host, "test -f " + MAC_LOCK],
                               capture_output=True, timeout=20)
            return r.returncode == 0
        except Exception:
            return False
    return ok


def check_command(c, lock_ok=None, depth=0):
    # A remote command is one shell string; split it on ';', '&&', '|' like a local one.
    for seg in segments(c):
        host, rcmd = ssh_split(seg)
        if host and depth < 2:
            check_command(rcmd, remote_lock(host), depth + 1)
            continue
        for tgt in targets_of(seg):
            tp = os.path.normpath(os.path.expanduser(tgt))
            if PROT.match(tp):
                check_path(tp, "Bash write" + (" (remote)" if lock_ok else ""), lock_ok)


check_command(cmd)
sys.exit(0)
