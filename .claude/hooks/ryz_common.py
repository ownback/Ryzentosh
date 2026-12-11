"""Shared helpers for Ryzentosh Claude Code hooks. Python 3.9 compatible (/usr/bin/python3)."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # ~/Projects/Ryzentosh
LOCK = ROOT / ".agents/state/locks/efi.lock"
PRIVATE = ROOT / ".private"

ESP_INTERNAL = "/Volumes/NO NAME"
ESP_USB = "/Volumes/BIOS"
# Other mount points of the same ESPs (ADR-0010). Linux (Omarchy/Limine) mounts the shared internal ESP at /boot
# (`findmnt /boot`: vfat); /efi is the other common Linux ESP mount point. Same rules as ESP_INTERNAL.
ESP_INTERNAL_MOUNTS = (ESP_INTERNAL, "/boot", "/efi")
# The known-good USB (FAT label BIOS) on macOS and on Linux (udisks: /run/media/<user>/BIOS, older: /media/<user>/BIOS).
ESP_USB_PATTERNS = (re.escape(ESP_USB), r"/run/media/[^/]+/BIOS", r"/media/[^/]+/BIOS")
# An ESP mounted without a label (macOS default name /Volumes/EFI): identity unknown, every write is blocked.
ESP_UNKNOWN = ("/Volumes/EFI",)
# EFI/OC.lock is the ESP-visible EFI lock marker and EFI/OC.lock.tmp its atomic-write temp file (ADR-0011); both are
# written only by tools/efi-lock and tools/efi-stage. There is deliberately no EFI/OC.history (history lives in the marker).
ESP_WRITABLE = ("EFI/OC", "EFI/OC.prev", "EFI/OC.bad", "EFI/OC.lock", "EFI/OC.lock.tmp", "RYZENTOSH-BRIDGE")
ESP_WRITABLE_RE = re.compile(r"^opencore-[^/]*\.txt$")
ESP_NEVER = ("EFI/BOOT", "EFI/limine", "EFI/Linux", "EFI/arch", "limine.conf", "loader",
             "666a6cbfa3c24f47a6865da2e07f2d64")


def read_input():
    try:
        return json.load(sys.stdin)
    except Exception:
        return {}


def block(msg):
    """Exit code 2: Claude Code blocks the tool call and shows stderr to the model."""
    sys.stderr.write("[ryzentosh-guard] " + msg + "\n")
    sys.exit(2)


def role_for(cwd):
    p = Path(cwd).resolve()
    try:
        rel = p.relative_to(ROOT)
    except ValueError:
        # Worktrees live outside ROOT (T3: ~/Projects/worktrees/<project>/<branch>). Identify them by remote.
        # A control-plane worktree (origin ownback/Ryzentosh, no -<X> suffix) is a control-plane Project Architect
        # (ADR-0008); only the main checkout ROOT is the Root Orchestrator.
        url = git(["remote", "get-url", "origin"], str(p)).strip()
        m = re.search(r"(?:^|[/:])ownback/Ryzentosh(?:-([A-Za-z0-9]+))?(?:\.git)?/?$", url, re.I)
        if m:
            return "project-architect", ("Ryzentosh-" + m.group(1)) if m.group(1) else "Ryzentosh"
        return "outside", None
    parts = rel.parts
    if not parts:
        # ROOT itself is a linked worktree only when a worktree's own copy of this file runs (tests, manual runs).
        return ("project-architect", "Ryzentosh") if is_linked_worktree(str(p)) else ("root-orchestrator", None)
    if parts[0].startswith("Ryzentosh-"):
        return "project-architect", parts[0]
    if parts[0] == ".worktrees" and len(parts) > 1:
        return "project-architect", parts[1].split("--")[0]
    if parts[:2] == (".claude", "worktrees"):
        # Claude Code worktrees of the control plane are never the Root Orchestrator.
        return "project-architect", "Ryzentosh"
    if is_linked_worktree(str(p)):
        # T3 may nest a control-plane worktree directly in the main checkout (~/Projects/Ryzentosh/<branch>-<hash>).
        # A linked worktree (git-dir differs from git-common-dir) is never the main checkout.
        return "project-architect", "Ryzentosh"
    return "root-orchestrator", None


def is_linked_worktree(cwd):
    """True when cwd is inside a linked git worktree (its git dir differs from the common dir)."""
    gd = git(["rev-parse", "--path-format=absolute", "--git-dir"], cwd).strip()
    cd = git(["rev-parse", "--path-format=absolute", "--git-common-dir"], cwd).strip()
    return bool(gd and cd) and os.path.realpath(gd) != os.path.realpath(cd)


def lock_info():
    if not LOCK.exists():
        return None
    try:
        return json.loads(LOCK.read_text())
    except Exception:
        return {"holder": "unreadable"}


def git(args, cwd):
    try:
        return subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True, timeout=20).stdout
    except Exception:
        return ""
