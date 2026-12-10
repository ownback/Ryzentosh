#!/usr/bin/python3
"""PostToolUse(Bash): after a command that changes a checkout, refresh that repo's code-graph index in the background.

Triggers: `git commit|pull|merge|switch|checkout|reset` and `gh pr merge`. Honours `git -C <dir>`, `cd <dir>` and
compound commands (`;`, `&&`, `||`, `|`, newlines, `if/for/while` bodies, wrappers such as `sudo`/`env`/`time`, and
subshells, whose `cd` does not leak out). `$var` in a directory is expanded with `os.path.expandvars` where possible;
an unresolved one is skipped silently. Never blocks, fails or prints: any error exits 0.
"""
import json
import os
import re
import shlex
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from ryz_common import git, read_input  # noqa: E402

CBM = os.path.expanduser("~/.local/opt/codebase-memory-mcp/codebase-memory-mcp")
MAX_SPAWNS = 8
GIT_VERBS = {"commit", "pull", "merge", "switch", "checkout", "reset"}
# git global options that take a separate argument (-C is handled on its own)
GIT_ARG_OPTS = {"-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--super-prefix", "--config-env"}
# Shell keywords and wrappers that may precede the real command head.
KEYWORDS = {"then", "do", "else", "elif", "{", "!", "if", "while", "until"}
WRAPPERS = {"sudo", "command", "env", "exec", "nohup", "time"}
# Wrapper options whose next token is their argument: `sudo -u bob git pull`, `env -u X git pull`.
WRAPPER_ARG_OPTS = {
    "sudo": {"-u", "--user", "-g", "--group", "-h", "--host", "-p", "--prompt", "-C", "-U", "--other-user",
             "-D", "--chdir", "-r", "--role", "-t", "--type", "-T", "--command-timeout"},
    "env": {"-u", "--unset", "-C", "--chdir"},
}
MAX_CMD = 64 * 1024  # longer commands are skipped unparsed (shlex is quadratic on long quoted tokens)
MAX_PROBES = 8  # directories probed with `git rev-parse` per call
PUNCT = ";&|()\n"
ENV_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
OPEN, CLOSE = "(", ")"  # subshell markers in the segment list


def split_segments(cmd):
    """Split a command line into token lists (one per simple command) with OPEN/CLOSE markers for parentheses.

    Quote-aware; `#` is not a comment (so `fix#12` survives); falls back to a crude split on an unbalanced quote.
    """
    if len(cmd) > MAX_CMD:
        return []
    try:
        lex = shlex.shlex(cmd, posix=True, punctuation_chars=PUNCT)
        lex.whitespace = " \t\r"
        lex.whitespace_split = True
        lex.commenters = ""
        toks = list(lex)
    except ValueError:
        toks = []
        for part in re.split(r"([;&|()\n]+)", cmd):
            toks.extend([part] if part and set(part) <= set(PUNCT) else part.split())
    segs, cur = [], []
    for t in toks:
        if t and set(t) <= set(PUNCT):
            if cur:
                segs.append(cur)
            cur = []
            segs.extend(c for c in t if c in (OPEN, CLOSE))
        else:
            cur.append(t)
    if cur:
        segs.append(cur)
    return segs


def _join(base, d):
    """`d` relative to `base`, with ~ and $VARS expanded; None when base is unknown or a $var stays unresolved."""
    d = os.path.expandvars(os.path.expanduser(d))
    if "$" in d:
        return None
    if os.path.isabs(d):
        return d
    return None if base is None else os.path.join(base, d)


def _head(seg):
    """Index of the real command in a segment, after env assignments, shell keywords and wrappers."""
    i = 0
    while i < len(seg):
        t = seg[i]
        if ENV_ASSIGN.match(t) or t in KEYWORDS:
            i += 1
        elif os.path.basename(t) in WRAPPERS:
            arg_opts = WRAPPER_ARG_OPTS.get(os.path.basename(t), ())
            i += 1
            while i < len(seg) and (seg[i].startswith("-") or ENV_ASSIGN.match(seg[i])):
                i += 2 if seg[i] in arg_opts else 1
        else:
            break
    return i


def trigger_dirs(cmd, cwd):
    """Directories in which a trigger command runs (git -C / cd applied), in order, without duplicates."""
    out, cur, stack = [], cwd, []
    for seg in split_segments(cmd):
        if seg == OPEN:
            stack.append(cur)
            continue
        if seg == CLOSE:
            cur = stack.pop() if stack else cur
            continue
        seg = seg[_head(seg):]
        if not seg:
            continue
        head = os.path.basename(seg[0])
        if head == "cd" and len(seg) > 1 and not seg[1].startswith("-"):
            cur = _join(cur, seg[1])
        elif head == "git":
            where, j = cur, 1
            while j < len(seg) and seg[j].startswith("-"):
                if seg[j] == "-C" and j + 1 < len(seg):
                    where = _join(where, seg[j + 1])
                    j += 2
                elif seg[j] in GIT_ARG_OPTS:
                    j += 2
                else:
                    j += 1
            if where and j < len(seg) and seg[j] in GIT_VERBS and where not in out:
                out.append(where)
        elif head == "gh" and seg[1:3] == ["pr", "merge"] and cur and cur not in out:
            out.append(cur)
    return out


def have_indexer():
    return os.access(CBM, os.X_OK)


def spawn(top):
    subprocess.Popen([CBM, "cli", "--quiet", "index_repository", json.dumps({"repo_path": top})],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def handle(data):
    cmd = (data.get("tool_input") or {}).get("command", "")
    if data.get("tool_name") != "Bash" or not isinstance(cmd, str) or "git" not in cmd and "gh" not in cmd:
        return
    if not have_indexer():
        return
    if len(cmd) > MAX_CMD:
        return
    seen = []
    for probes, d in enumerate(trigger_dirs(cmd, data.get("cwd") or os.getcwd())):
        if probes >= MAX_PROBES or len(seen) >= MAX_SPAWNS:
            break
        top = git(["rev-parse", "--show-toplevel"], d).strip()
        if top and top not in seen:
            seen.append(top)
            spawn(top)


def main():
    try:
        handle(read_input())
    except Exception:
        pass
    sys.exit(0)


if __name__ == "__main__":
    main()
