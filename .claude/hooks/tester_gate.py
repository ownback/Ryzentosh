#!/usr/bin/python3
"""SubagentStop gate for the tester (ADR-0010): block once if the tester's transcript shows no test or build run.

- Acts only when the input agent_type is "tester" (or ends in ":tester"). If stop_hook_active is true, it allows.
- Reads agent_transcript_path (JSONL) and looks for a Bash tool_use that actually executes a test, build or
  on-target check: the head of a simple command (after `&&`, `;`, `|`, VAR=value and wrappers such as sudo, env,
  timeout, nice, time) is python -m unittest|pytest, pytest, tools/ci.sh, make, xcodebuild, swift build|test,
  cargo build|test, ctest, npm test, go test|build, ninja or cmake --build. On-target checks (kextstat, kmutil,
  ioreg, log show|stream, system_profiler) count locally and over ssh. `sh -c '...'`, `bash -lc '...'` and
  `ssh <host> '...'` are searched recursively; heredoc body lines are ignored. A mere mention
  (`grep -rn unittest docs/`) does not count. None found: one block asking for the run or a reason.
- Fails open: any error or missing field exits 0. With RYZ_HOOK_DEBUG or RYZ_HOOK_DEBUG_LOG set, the input keys
  (never values) are appended to $RYZ_HOOK_DEBUG_LOG, else logs-local/hook-debug.jsonl (gitignored).
"""
import json
import os
import re
import sys

import shlex

SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
WRAPPERS = {"sudo", "doas", "env", "nice", "nohup", "time", "command", "exec", "caffeinate", "stdbuf", "ionice",
            "setsid", "xcrun"}
ON_TARGET = {"kextstat", "kmutil", "ioreg", "system_profiler"}


HEREDOC = re.compile(r"(?<![<\d])<<(-?)\s*(['\"]?)([A-Za-z_][\w.-]*)\2")


def _strip_heredocs(cmd):
    """Drop heredoc body lines (`<<EOF ... EOF`, `<<-'EOF'`): their text is data, not commands."""
    out, pending = [], []
    for line in cmd.split("\n"):
        if pending:
            strip, delim = pending[0]
            if (line.lstrip("\t") if strip else line) == delim:
                pending.pop(0)
            continue
        out.append(line)
        if "((" not in line:  # `(( n << 4 ))` is arithmetic
            pending = [(bool(m.group(1)), m.group(3)) for m in HEREDOC.finditer(line)]
    return "\n".join(out)


def _segments(cmd):
    """Simple commands of a shell string as token lists (operators split, newlines treated as `;`)."""
    lx = shlex.shlex(_strip_heredocs(cmd).replace("\n", " ; "), posix=True, punctuation_chars=";&|()<>")
    lx.whitespace_split = True
    seg = []
    for tok in lx:
        if tok and all(ch in ";&|()<>" for ch in tok):
            if seg:
                yield seg
            seg = [] if tok not in ("<", ">", ">>", "<<") else seg
            continue
        seg.append(tok)
    if seg:
        yield seg


def _head(toks):
    """Drop VAR=value words, timeouts and wrappers with their options; return the remaining tokens."""
    i = 0
    while i < len(toks):
        t, base = toks[i], os.path.basename(toks[i])
        if re.match(r"^[A-Za-z_]\w*=", t) or t.startswith("-") or re.match(r"^\d+[smh]?$", t):
            i += 1
        elif base in WRAPPERS or base in ("timeout", "gtimeout"):
            i += 1
        else:
            break
    return toks[i:]


def runs_tests(cmd, remote=False, depth=0):
    """True if cmd executes a test/build (or, over ssh, an on-target check) as a command, not just mentions one."""
    if depth > 4:
        return False
    try:
        segs = list(_segments(cmd))
    except ValueError:
        return False
    for seg in segs:
        toks = _head(seg)
        if not toks:
            continue
        v, a = os.path.basename(toks[0]), toks[1:]
        if v == "ssh":
            k = 0
            while k < len(a) and a[k].startswith("-"):
                k += 2 if len(a[k]) == 2 and a[k][1] in "bcDEeFIiJLlmOopQRSWw" else 1
            if k + 1 < len(a) and runs_tests(" ".join(a[k + 1:]), True, depth + 1):
                return True
            continue
        cflag = [k for k, x in enumerate(a[:3]) if re.match(r"^-[a-zA-Z]*c[a-zA-Z]*$", x)]
        if v in SHELLS and cflag:  # sh -c, bash -lc, zsh -ic
            k = cflag[0]
            if k + 1 < len(a) and runs_tests(a[k + 1], remote, depth + 1):
                return True
            continue
        if v in SHELLS and a and a[0].endswith("ci.sh"):
            return True
        if re.match(r"^python[0-9.]*$", v) and len(a) >= 2 and a[0] == "-m" and a[1] in ("unittest", "pytest"):
            return True
        if v in ("pytest", "py.test", "make", "gmake", "xcodebuild", "ctest", "ninja") or toks[0].endswith("ci.sh"):
            return True
        if v in ("swift", "cargo") and a[:1] and a[0] in ("build", "test"):
            return True
        if v == "npm" and (a[:1] == ["test"] or a[:2] == ["run", "test"]):
            return True
        if v == "go" and a[:1] and a[0] in ("test", "build"):
            return True
        if v == "cmake" and "--build" in a:
            return True
        if v in ON_TARGET or v == "log" and a[:1] and a[0] in ("show", "stream"):
            return True
    return False
REASON = ("Tester gate: no test run found in this tester's transcript. Run the tests named in your brief, "
          "or state explicitly why none apply.")


def is_tester(agent_type):
    return isinstance(agent_type, str) and (agent_type == "tester" or agent_type.endswith(":tester"))


def bash_commands(obj):
    """Yield the command of every Bash tool_use anywhere in a parsed transcript line (nesting varies by version)."""
    stack = [obj]
    while stack:
        o = stack.pop()
        if isinstance(o, dict):
            if o.get("type") == "tool_use" and o.get("name") == "Bash":
                cmd = (o.get("input") or {}).get("command") if isinstance(o.get("input"), dict) else None
                if isinstance(cmd, str):
                    yield cmd
            stack.extend(o.values())
        elif isinstance(o, list):
            stack.extend(o)


def transcript_has_test_run(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except ValueError:
                continue
            for cmd in bash_commands(obj):
                if runs_tests(cmd):
                    return True
    return False


def debug_log(data):
    if not (os.environ.get("RYZ_HOOK_DEBUG") or os.environ.get("RYZ_HOOK_DEBUG_LOG")):
        return
    try:
        path = os.environ.get("RYZ_HOOK_DEBUG_LOG")
        if not path:
            root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
            path = os.path.join(root, "logs-local", "hook-debug.jsonl")
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "a") as fh:
            fh.write(json.dumps({"hook": "tester_gate", "keys": sorted(data.keys())}) + "\n")  # keys only
    except Exception:
        pass


def decide(data):
    """Return the block payload, or None to allow."""
    if not isinstance(data, dict):
        return None
    debug_log(data)
    if data.get("stop_hook_active") or not is_tester(data.get("agent_type")):
        return None
    path = data.get("agent_transcript_path")
    if not isinstance(path, str) or not path or not os.path.isfile(path):
        return None
    if transcript_has_test_run(path):
        return None
    return {"decision": "block", "reason": REASON}


def main():
    try:
        out = decide(json.load(sys.stdin))
        if out:
            print(json.dumps(out))
    except Exception:
        pass  # fail open: this gate is a reminder, not a safety guard
    sys.exit(0)


if __name__ == "__main__":
    main()
