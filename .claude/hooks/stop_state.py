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
import tempfile

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from ryz_common import git, read_input, role_for  # noqa: E402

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

# One reminder per session: remember it in a marker under this repo's git dir (falls back to the system temp dir).
# Without a session_id, stop_hook_active (above) still limits it to one block per stop.
sid = re.sub(r"[^A-Za-z0-9_-]", "", str(data.get("session_id") or ""))[:80]
if sid:
    name = "ryzentosh-stop-%s" % sid
    gitdir = git(["rev-parse", "--absolute-git-dir"], top).strip()
    dirs = [d for d in (gitdir, tempfile.gettempdir()) if d]
    if any(os.path.exists(os.path.join(d, name)) for d in dirs):
        sys.exit(0)
    for d in dirs:
        try:
            with open(os.path.join(d, name), "w") as fh:
                fh.write("1\n")
            break
        except OSError:
            continue

print(json.dumps({
    "decision": "block",
    "reason": "Uncommitted changes in this worktree. Commit and push them via the developer subagent, write the "
              "handoff on the issue/PR (.agents/templates), and settle the thread when its stage is done. "
              "If you are waiting for the owner, end with one precise question or test request. Then stop."}))
sys.exit(0)
