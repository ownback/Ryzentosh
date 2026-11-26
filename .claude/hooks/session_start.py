#!/usr/bin/python3
"""SessionStart: tell the agent its role and give a short STATE summary. Stdout goes into the context."""
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from ryz_common import ROOT, read_input, role_for, lock_info  # noqa: E402

data = read_input()
cwd = data.get("cwd") or os.getcwd()
role, project = role_for(cwd)


def head(path, n):
    try:
        return "\n".join(Path(path).read_text().splitlines()[:n])
    except Exception:
        return "(missing: %s)" % path


out = ["# Ryzentosh session"]
if role == "root-orchestrator":
    out.append("Role by directory: ROOT ORCHESTRATOR (unless your brief says you are a worker or the setup helper).")
    out.append("Run /ryzentosh first. STATE excerpt (docs/LLMs/STATE.md):")
    out.append(head(ROOT / "docs/LLMs/STATE.md", 40))
elif role == "project-lead":
    out.append("Role by directory: PROJECT LEAD for %s (unless you were started as a worker)." % project)
    out.append("Run /ryzentosh first. Project STATE excerpt:")
    out.append(head(Path(cwd) / "docs/LLMs/STATE.md", 30))
    out.append("Global STATE headline:")
    out.append(head(ROOT / "docs/LLMs/STATE.md", 12))
else:
    sys.exit(0)

lock = lock_info()
out.append("EFI lock: %s" % ("HELD %s" % lock if lock else "free"))
print("\n".join(out))
