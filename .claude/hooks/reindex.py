#!/usr/bin/python3
"""PostToolUse(Bash): after a command that changes a checkout, refresh that repo's code-graph index in the background.

Triggers: `git commit|pull|merge|switch|checkout|reset` and `gh pr merge`. Honours `git -C <dir>`, `cd <dir>` and
compound commands (`;`, `&&`, `||`, `|`, newlines, subshells). Never blocks, fails or prints: any error exits 0.
"""
import os
import re
import shlex
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from ryz_common import git, read_input  # noqa: E402

CBM = os.path.expanduser("~/.local/opt/codebase-memory-mcp/codebase-memory-mcp")
GIT_VERBS = {"commit", "pull", "merge", "switch", "checkout", "reset"}
# git global options that take a separate argument (-C is handled on its own)
GIT_ARG_OPTS = {"-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--super-prefix", "--config-env"}
SEPARATORS = {";", ";;", "&", "&&", "|", "||", "|&", "(", ")", "\n"}
ENV_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")


def split_segments(cmd):
    """Split a shell command line into token lists, one per simple command (quote-aware, fallback to a crude split)."""
    try:
        lex = shlex.shlex(cmd, posix=True, punctuation_chars=";&|()\n")
        lex.whitespace = " \t\r"
        lex.whitespace_split = True
        toks = list(lex)
    except ValueError:
        return [c.split() for c in re.split(r"[;&|()\n]+", cmd) if c.strip()]
    segs, cur = [], []
    for t in toks:
        if t in SEPARATORS or (t and set(t) <= set(";&|()\n")):
            if cur:
                segs.append(cur)
            cur = []
        else:
            cur.append(t)
    if cur:
        segs.append(cur)
    return segs


def _join(base, d):
    d = os.path.expanduser(d)
    return d if os.path.isabs(d) else os.path.join(base, d)


def trigger_dirs(cmd, cwd):
    """Directories in which a trigger command runs (git -C / cd applied), in order, without duplicates."""
    out, cur = [], cwd
    for seg in split_segments(cmd):
        i = 0
        while i < len(seg) and ENV_ASSIGN.match(seg[i]):
            i += 1
        seg = seg[i:]
        if not seg:
            continue
        head = os.path.basename(seg[0])
        if head == "cd" and len(seg) > 1 and seg[1] not in ("-", "--") and not seg[1].startswith("-"):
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
            if j < len(seg) and seg[j] in GIT_VERBS and where not in out:
                out.append(where)
        elif head == "gh" and seg[1:3] == ["pr", "merge"] and cur not in out:
            out.append(cur)
    return out


def spawn(top):
    if not os.access(CBM, os.X_OK):
        return
    subprocess.Popen([CBM, "cli", "--quiet", "index_repository", '{"repo_path": "%s"}' % top],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def handle(data):
    cmd = (data.get("tool_input") or {}).get("command", "")
    if data.get("tool_name") != "Bash" or not isinstance(cmd, str) or "git" not in cmd and "gh" not in cmd:
        return
    seen = []
    for d in trigger_dirs(cmd, data.get("cwd") or os.getcwd()):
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
