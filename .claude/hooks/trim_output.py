#!/usr/bin/python3
"""PreToolUse(Bash): send long test/build output to a log and show a trimmed view (ADR-0009). Fails open.

Rewrites the command (updatedInput, no permissionDecision) only when its first simple command, after leading
`cd <dir> &&` steps and VAR=value assignments, is a test/build runner (python3 -m unittest|pytest, pytest,
tools/ci.sh, make, xcodebuild, swift build|test, cargo build|test, ctest, npm test, go test) and the command has no
pipe, redirection, heredoc, background `&`, tail/head, exit/exec, and no RYZ_NO_TRIM=1. The POSIX sh wrapper echoes
the log path first (a timeout still leaves a pointer), runs the command in a brace group in the current shell (cd
persists), prints tools/trim-output's view (falls back to cat) and preserves the exit code.
"""
import json
import os
import re
import shlex
import sys

TRIMMER = "$HOME/Projects/Ryzentosh/tools/trim-output"
SKIP = re.compile(r"[|<>]|RYZ_NO_TRIM=1|ryz-trim|\b(tail|head|exit|exec)\b")


def _runner(toks):
    if not toks:
        return False
    v = os.path.basename(toks[0])
    a = toks[1:]
    if re.match(r"^python3?(\.\d+)?$", v):
        return len(a) >= 2 and a[0] == "-m" and a[1] in ("unittest", "pytest")
    if v in ("pytest", "py.test", "make", "gmake", "xcodebuild", "ctest"):
        return True
    if toks[0].endswith("tools/ci.sh"):
        return True
    if v in ("swift", "cargo"):
        return bool(a) and a[0] in ("build", "test")
    if v == "npm":
        return a[:1] == ["test"] or a[:2] == ["run", "test"]
    if v == "go":
        return a[:1] == ["test"]
    return False


def should_trim(cmd):
    if not isinstance(cmd, str) or not cmd.strip() or SKIP.search(cmd):
        return False
    if "&" in cmd.replace("&&", ""):
        return False  # background job
    for step in re.split(r"&&|;|\n", cmd):
        try:
            toks = shlex.split(step)
        except ValueError:
            return False
        while toks and re.match(r"^\w+=", toks[0]):
            toks = toks[1:]
        if not toks:
            continue
        if toks[0] == "cd":
            continue
        return _runner(toks)
    return False


def wrap(cmd, trimmer=TRIMMER):
    """POSIX sh (also bash/zsh) wrapper; `}` sits on its own line so a trailing `# comment` cannot swallow it."""
    body = cmd.rstrip().rstrip(";").rstrip()
    t = '"%s"' % trimmer
    return ('if __l=$(mktemp "${TMPDIR:-/tmp}/ryz-trim.XXXXXX"); then echo "[trim] full log: $__l"; {\n'
            + body + '\n} >"$__l" 2>&1; __rc=$?; '
            'if [ -f ' + t + ' ] && [ -x /usr/bin/python3 ]; then /usr/bin/python3 ' + t + ' "$__l" || cat "$__l"; '
            'else cat "$__l"; fi; (exit $__rc); else {\n' + body + '\n}; fi')


def decide(data):
    if not isinstance(data, dict) or data.get("tool_name") != "Bash":
        return None
    inp = data.get("tool_input")
    if not isinstance(inp, dict) or inp.get("run_in_background"):
        return None
    cmd = inp.get("command")
    if not should_trim(cmd):
        return None
    new = dict(inp)
    new["command"] = wrap(cmd)
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": new}}


def main():
    try:
        out = decide(json.load(sys.stdin))
        if out:
            print(json.dumps(out))
    except Exception:
        pass  # fail open: trimming is a convenience
    sys.exit(0)


if __name__ == "__main__":
    main()
