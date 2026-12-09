"""Shared helpers for tools/efi-lock and tools/efi-stage (ADR-0008). Python 3.9 compatible (/usr/bin/python3).

- Both tools run only from the control-plane main checkout on the staging machine, never from a worktree copy.
- The EFI lock names one PR; staging, rollback and release must name the same PR (--pr).
- Live EFI state is local-only under .agents/state/local/ (gitignored). The tracked files in .agents/state/ are
  frozen history; their content seeds the local copy on first use.
"""
import datetime
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / ".agents/state/locks/efi.lock"
LOCAL = ROOT / ".agents/state/local"
PR_RE = re.compile(r"^(?:https://github\.com/)?([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)(?:/pull/|#)(\d+)/?$")


def utc_now(fmt="%Y-%m-%dT%H:%M:%SZ"):
    return datetime.datetime.now(datetime.timezone.utc).strftime(fmt)


def _rev_parse(flag):
    try:
        p = subprocess.run(["git", "rev-parse", flag], cwd=str(ROOT), capture_output=True, text=True, timeout=20)
    except Exception:
        return None
    out = p.stdout.strip()
    return (ROOT / out).resolve() if p.returncode == 0 and out else None


def require_main_checkout(tool):
    """Exit unless this copy of the tool lives in a main checkout (git dir == common dir)."""
    gd, cd = _rev_parse("--git-dir"), _rev_parse("--git-common-dir")
    if gd is None or cd is None:
        sys.exit("%s: git rev-parse failed in %s. Run it from the control-plane main checkout (a git clone) on the "
                 "staging machine, e.g. cd ~/Projects/Ryzentosh." % (tool, ROOT))
    if gd != cd:
        sys.exit("%s: refusing to run from a worktree copy (%s). Run it from the control-plane main checkout on the "
                 "staging machine, e.g. cd ~/Projects/Ryzentosh." % (tool, ROOT))


def require_cwd_root(tool, what):
    if Path.cwd().resolve() != ROOT:
        sys.exit("%s: run from the control-plane main checkout (cwd %s) to %s." % (tool, ROOT, what))


def valid_pr(ref):
    return bool(PR_RE.match((ref or "").strip()))


def pr_key(ref):
    """Normalise https://github.com/O/R/pull/N, O/R/pull/N and O/R#N to 'o/r#n'."""
    m = PR_RE.match((ref or "").strip())
    return ("%s/%s#%s" % m.groups()).lower() if m else (ref or "").strip().lower()


def require_lock_pr(tool, pr):
    """Exit unless the EFI lock is held and names the same PR as --pr. Returns the lock dict."""
    if not LOCK.exists():
        sys.exit("%s: EFI lock not held. Acquire it before staging: tools/efi-lock acquire --pr <PR> --reason <...>."
                 % tool)
    try:
        data = json.loads(LOCK.read_text())
    except Exception:
        sys.exit("%s: the lock file %s is unreadable; the owner must inspect and remove it by hand." % (tool, LOCK))
    held = data.get("pr") if isinstance(data, dict) else None
    if not held:
        sys.exit("%s: the lock file %s has no PR (legacy lock); the owner must inspect and remove it by hand."
                 % (tool, LOCK))
    if not pr:
        sys.exit("%s: --pr <the PR that holds the lock> is required. Lock:\n%s" % (tool, LOCK.read_text()))
    if pr_key(held) != pr_key(pr):
        sys.exit("%s: the lock is held for %s, not %s. Only a session of the same PR may do this." % (tool, held, pr))
    return data


def local_state(name):
    """Path of the live local-only state file; seeded from the frozen tracked copy on first use."""
    path = LOCAL / name
    if not path.exists():
        LOCAL.mkdir(parents=True, exist_ok=True)
        tracked = ROOT / ".agents/state" / name
        if tracked.exists():
            shutil.copy2(str(tracked), str(path))
        else:
            path.touch()
    return path
