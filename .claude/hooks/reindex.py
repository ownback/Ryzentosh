#!/usr/bin/python3
"""PostToolUse(Bash): after a `git commit`, refresh the code-graph index of that repo in the background."""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from ryz_common import git, read_input  # noqa: E402

CBM = os.path.expanduser("~/.local/opt/codebase-memory-mcp/codebase-memory-mcp")
data = read_input()
cmd = (data.get("tool_input") or {}).get("command", "")
if data.get("tool_name") != "Bash" or not re.search(r"\bgit\b[^;&|]*\bcommit\b", cmd) or not os.access(CBM, os.X_OK):
    sys.exit(0)
cwd = data.get("cwd") or os.getcwd()
m = re.search(r"git\s+-C\s+(\"[^\"]+\"|'[^']+'|\S+)", cmd) or re.search(r"\bcd\s+(\"[^\"]+\"|'[^']+'|\S+)", cmd)
if m:
    cand = os.path.expanduser(m.group(1).strip("\"'"))
    cwd = cand if os.path.isabs(cand) else os.path.join(cwd, cand)
top = git(["rev-parse", "--show-toplevel"], cwd).strip()
if top:
    subprocess.Popen([CBM, "cli", "--quiet", "index_repository", '{"repo_path": "%s"}' % top],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
sys.exit(0)
