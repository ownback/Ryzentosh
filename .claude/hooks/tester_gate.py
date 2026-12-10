#!/usr/bin/python3
"""SubagentStop gate for the tester (ADR-0009): block once if the tester's transcript shows no test or build run.

- Acts only when the input agent_type is "tester" (or ends in ":tester"). If stop_hook_active is true, it allows.
- Reads agent_transcript_path (JSONL) and looks for a Bash tool_use whose command runs tests or builds (unittest,
  pytest, tools/ci.sh, make test/check, xcodebuild ... test, swift test, cargo test, ctest, npm test, go test),
  also inside `ssh <host> '...'`. None found: one block asking for the test run or an explicit reason.
- Fails open: any error or missing field exits 0. With RYZ_HOOK_DEBUG or RYZ_HOOK_DEBUG_LOG set, the input keys (never values) are
  appended to $RYZ_HOOK_DEBUG_LOG, else logs-local/hook-debug.jsonl (gitignored), for verification inside T3.
"""
import json
import os
import re
import sys

TEST_RUN = re.compile(
    r"\bunittest\b|\bpytest\b|tools/ci\.sh|\bmake\b[^;&|]*\b(test|check)\b|\bxcodebuild\b.*\btest\b|"
    r"\bswift\s+test\b|\bcargo\s+test\b|\bctest\b|\bnpm\s+(run\s+)?test\b|\bgo\s+test\b")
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
                if TEST_RUN.search(cmd):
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
            fh.write(json.dumps({"hook": "tester_gate", "keys": sorted(data.keys()),
                                 "agent_type": data.get("agent_type")}) + "\n")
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
