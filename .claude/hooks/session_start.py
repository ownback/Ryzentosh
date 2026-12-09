#!/usr/bin/python3
"""SessionStart: inject a compact role banner; detailed state stays on demand."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from ryz_common import read_input, role_for, lock_info  # noqa: E402

data = read_input()
cwd = data.get("cwd") or os.getcwd()
role, project = role_for(cwd)
if role == "root-orchestrator":
    message = "ROOT ORCHESTRATOR: route issues, coordinate fresh component threads, track status, and merge only after explicit owner approval. Delegate investigation and engineering. Read .agents/skills/ryzentosh/SKILL.md."
elif role == "project-architect":
    message = "PROJECT ARCHITECT (%s): own technical investigation and plan; delegate bounded research, implementation, testing, and review. Wait for required reports. Read the shared Ryzentosh skill and this project's brief/state. Never merge." % project
else:
    sys.exit(0)
lock = lock_info()
message += " EFI lock: %s." % ("held" if lock else "free")
print(message)
