#!/usr/bin/python3
"""SessionStart: inject a compact role banner; detailed state stays on demand."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from ryz_common import git, read_input, role_for, lock_info  # noqa: E402

data = read_input()
cwd = data.get("cwd") or os.getcwd()
role, project = role_for(cwd)
if role == "root-orchestrator":
    message = ("ROOT ORCHESTRATOR (ADR-0008): route links only, launch Issue thread(s), settle. Read issue/PR metadata only; "
               "no investigation, code, state files or merges. Read .agents/skills/ryzentosh/SKILL.md.")
elif role == "project-architect":
    message = ("PROJECT ARCHITECT (%s, ADR-0008): reason and delegate only; work until fixed and settled. Subagents read code, "
               "edit, commit, build, test, review and reverse-engineer. Merge only after explicit owner approval. "
               "Read the shared Ryzentosh skill." % project)
else:
    sys.exit(0)
if role == "project-architect":
    gd = git(["rev-parse", "--absolute-git-dir"], cwd).strip()
    cd = git(["rev-parse", "--path-format=absolute", "--git-common-dir"], cwd).strip()
    if gd and gd == cd:
        message = ("MAIN CHECKOUT: relaunch this task as a new thread (workspaceStrategy worktree, same project, "
                   "pass the link) and settle. " + message)
if sys.platform == "darwin":
    message += " EFI lock (this clone): %s; the ESP marker is in tools/efi-lock status." % ("held" if lock_info() else "free")
else:
    message += " EFI lock: lives on the staging Mac (tools/efi-lock status there)."
message += (" Boot roles: internal EFI/OC is BIOS boot #1 (dev/candidate); the daily install boots from the USB only via F8; "
            "nothing falls back to the USB by itself; rollback may run from either install's clone (ADR-0011).")
print(message)
