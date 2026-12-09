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
    message = ("ROOT ORCHESTRATOR (ADR-0008): route links only, launch Issue thread(s), settle. Read issue metadata only; "
               "no investigation, code, state files or merges. Read .agents/skills/ryzentosh/SKILL.md.")
elif role == "project-architect":
    message = ("PROJECT ARCHITECT (%s, ADR-0008): reason and delegate only; work until fixed and settled. Subagents read code, "
               "edit, commit, build, test, review and reverse-engineer. Merge only after explicit owner approval. "
               "Read the shared Ryzentosh skill." % project)
else:
    sys.exit(0)
lock = lock_info()
message += " EFI lock: %s." % ("held" if lock else "free")
print(message)
