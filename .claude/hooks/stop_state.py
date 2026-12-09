#!/usr/bin/python3
"""Stop (ADR-0008): remind a thread with uncommitted work, once per session, to hand off and settle.

- Control-plane main checkout (Root Orchestrator): never blocks. The Orchestrator writes no files.
- Any other Ryzentosh checkout or worktree with uncommitted changes: one block per session asking to commit/push
  via the developer, write the handoff on the issue/PR, and settle the thread when its stage is done.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from ryz_common import ROOT, git, read_input, role_for  # noqa: E402

data = read_input()
if data.get("stop_hook_active"):
    sys.exit(0)
cwd = data.get("cwd") or os.getcwd()
role, _ = role_for(cwd)
if role != "project-architect":
    sys.exit(0)
top = git(["rev-parse", "--show-toplevel"], cwd).strip()
if not top:
    sys.exit(0)
if not git(["status", "--porcelain"], top).strip():
    sys.exit(0)

# One reminder per session: remember it in a gitignored marker (.agents/state/session-*.json).
sid = re.sub(r"[^A-Za-z0-9_-]", "", str(data.get("session_id") or ""))[:80]
marker = ROOT / ".agents/state" / ("session-%s.json" % sid) if sid else None
if marker is not None:
    if marker.exists():
        sys.exit(0)
    try:
        marker.write_text(json.dumps({"stop_reminder": True}) + "\n")
    except OSError:
        pass

print(json.dumps({
    "decision": "block",
    "reason": "Uncommitted changes in this worktree. Commit and push them via the developer subagent, write the "
              "handoff on the issue/PR (.agents/templates), and settle the thread when its stage is done. "
              "If you are waiting for the owner, end with one precise question or test request. Then stop."}))
sys.exit(0)
