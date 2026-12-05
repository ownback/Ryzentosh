#!/usr/bin/python3
"""Stop: if this repo has uncommitted or fresh work newer than docs/LLMs/STATE.md, ask once for a STATE update."""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from ryz_common import git, read_input, role_for  # noqa: E402

data = read_input()
if data.get("stop_hook_active"):
    sys.exit(0)
cwd = data.get("cwd") or os.getcwd()
role, _ = role_for(cwd)
if role == "outside":
    sys.exit(0)
top = git(["rev-parse", "--show-toplevel"], cwd).strip()
if not top:
    sys.exit(0)
state = Path(top) / "docs/LLMs/STATE.md"
changed = [l[3:] for l in git(["status", "--porcelain"], top).splitlines() if l[3:] and "docs/LLMs/STATE.md" not in l]
last_commit = git(["log", "-1", "--format=%ct"], top).strip()
newest = 0.0
for f in changed:
    try:
        newest = max(newest, (Path(top) / f).stat().st_mtime)
    except OSError:
        pass
# Count a commit only if it was made during this session (session start = transcript file creation).
session_start = 0.0
tp = data.get("transcript_path")
if tp and os.path.exists(tp):
    st = os.stat(tp)
    session_start = getattr(st, "st_birthtime", 0.0)  # macOS only
    if not session_start:  # Linux: no birth time; use the transcript's first timestamp
        try:
            from datetime import datetime
            with open(tp) as fh:
                for _, line in zip(range(200), fh):
                    ts = json.loads(line).get("timestamp")
                    if ts:
                        session_start = datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
                        break
        except Exception:
            pass
        session_start = session_start or st.st_mtime
if last_commit.isdigit() and session_start and float(last_commit) >= session_start:
    newest = max(newest, float(last_commit))
state_m = state.stat().st_mtime if state.exists() else 0.0
if newest and newest - state_m > 600 and time.time() - newest < 6 * 3600:
    print(json.dumps({
        "decision": "block",
        "reason": "Write-back required: update %s (what changed, in flight, next step, blockers, model/effort) "
                  "so a fresh thread can continue. Then stop." % state.relative_to(top)}))
sys.exit(0)
