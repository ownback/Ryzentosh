"""Shared helpers for tools/efi-lock and tools/efi-stage (ADR-0008). Python 3.9 compatible (/usr/bin/python3).

- Both tools run only from the control-plane main checkout on the staging machine, never from a worktree copy.
- The EFI lock names one PR; staging, rollback and release must name the same PR (--pr).
- The lock has two halves (ADR-0011): the clone-local file under .agents/state/locks/ and an ESP-visible marker
  EFI/OC.lock on the shared internal ESP, so a clone on the other macOS install sees it. Rollback may run from any
  Ryzentosh clone for the PR the marker names.
- Live EFI state is local-only under .agents/state/local/ (gitignored). The tracked files in .agents/state/ are
  frozen history; their content seeds the local copy on first use.
- Two volumes are checked by UUID and exact mount point before any access (volume_problem): the internal ESP
  (partition UUID) and the known-good USB (volume UUID), the latter for tools/efi-stage --promote (ADR-0012).
"""
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / ".agents/state/locks/efi.lock"
LOCAL = ROOT / ".agents/state/local"
# ESP identity. RYZENTOSH_ESP_MOUNT overrides the mount point for tests only; verify_esp() still checks the partition
# UUID of whatever it points to, so it cannot redirect a write to another volume.
ESP_PARTUUID = "63F7967D-8567-4B43-A507-CEB98095FF48"
ESP_MOUNT_DEFAULT = "/Volumes/NO NAME"
ESP_MOUNT = Path(os.environ.get("RYZENTOSH_ESP_MOUNT") or ESP_MOUNT_DEFAULT)
# Known-good USB (MBR/FAT32, volume "BIOS"). RYZENTOSH_USB_MOUNT likewise moves only the mount point, for tests; the
# volume UUID check always runs (ADR-0012).
USB_VOLUUID = "09529A66-EA62-3722-B753-6172ED2D3E2F"
USB_MOUNT_DEFAULT = "/Volumes/BIOS"
USB_MOUNT = Path(os.environ.get("RYZENTOSH_USB_MOUNT") or USB_MOUNT_DEFAULT)
# role -> (name in messages, UUID, UUID kind, mount point, test-only override variable, ryzentosh-priv mount argument)
VOLUMES = {
    "internal": ("internal ESP", ESP_PARTUUID, "partition UUID", ESP_MOUNT, "RYZENTOSH_ESP_MOUNT", "internal"),
    "usb": ("known-good USB", USB_VOLUUID, "volume UUID", USB_MOUNT, "RYZENTOSH_USB_MOUNT", "usb"),
}
# ESP-visible lock marker, inside the EFI/OC* write boundary (ADR-0011). The temp file for the atomic write too.
MARKER_REL, MARKER_TMP_REL = "EFI/OC.lock", "EFI/OC.lock.tmp"
INSTALLS = ("dev", "daily")
MARKER_STATES = ("held", "rolled-back")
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


def record(entry):
    """Append to the clone-local history (live, local-only; the tracked .agents/state copy is frozen history)."""
    log = local_state("efi-history.jsonl")
    with open(str(log), "a") as f:
        # never record the home path (privacy rule): write it as ~
        f.write(json.dumps(entry).replace(str(Path.home()), "~") + "\n")


# --- volume identity (internal ESP, known-good USB) ------------------------------------------------------------------
def _uuid_found(info, uuid):
    """True when `uuid` is the value of a `... UUID:` field. Tolerates the label variants of `diskutil info`
    (`Partition UUID`, `Disk / Partition UUID`, `Volume UUID` on an MBR FAT32 volume)."""
    for line in info.splitlines():
        label, sep, value = line.partition(":")
        if sep and "UUID" in label.upper() and value.strip().upper() == uuid:
            return True
    return False


# (role, sudo) for each volume this process mounted through the root helper (a mount point that did not exist before the call and did after).
# Only these are ever unmounted again (unmount_what_this_run_mounted); an already mounted volume never is.
MOUNTED_HERE = []


def volume_problem(role):
    """None when the role's mount point is that volume (UUID and exact mount point match), else a one-line reason.
    Never raises. role: "internal" (the shared ESP) or "usb" (the known-good USB).

    A missing mount point is mounted through the root helper (`ryzentosh-priv mount <role>`); an already mounted
    volume (e.g. FSKit's auto-mount of the USB at login) is used as it is, but its UUID and mount point are still
    checked. Production calls /usr/bin/sudo and /usr/sbin/diskutil by absolute path (no PATH lookup); only the test
    override variable resolves them through PATH, which the fake harness depends on."""
    name, uuid, kind, mount, var, verb = VOLUMES[role]
    override = bool(os.environ.get(var))
    sudo, diskutil = ("sudo", "diskutil") if override else ("/usr/bin/sudo", "/usr/sbin/diskutil")
    if override:
        # The override takes sudo/diskutil from PATH, so it must never reach a real volume. Refused before any helper
        # or diskutil call: a realpath with a `Volumes` component (any case: APFS is case-insensitive; symlinks
        # resolved; also /System/Volumes/Data/Volumes/...) or a path that is itself a mount point.
        real = os.path.realpath(str(mount))
        if "volumes" in [c.casefold() for c in Path(real).parts] or os.path.ismount(real):
            return ("%s is under /Volumes or a mount point: %s is a test-only override and never points at a real "
                    "volume." % (mount, var))
    elif sys.platform != "darwin":
        return "the %s is only reachable on the Ryzentosh Mac (this machine is not macOS)." % name
    try:
        if not mount.exists():  # not mounted before this run: mount it, and remember that this run did
            subprocess.run([sudo, "-n", "/usr/local/libexec/ryzentosh-priv", "mount", verb], check=False,
                           capture_output=True)  # no stray sudo/helper stderr (status must stay quiet)
            if mount.exists() and role not in [m[0] for m in MOUNTED_HERE]:
                MOUNTED_HERE.append((role, sudo))  # unmounted later through the same sudo
        if not mount.exists():
            return ("%s is not mounted: the %s is not attached or could not be mounted (ryzentosh-priv mount %s)."
                    % (mount, name, verb))
        info = subprocess.run([diskutil, "info", str(mount)], capture_output=True, text=True).stdout
    except OSError as e:
        return "cannot check %s (%s); the %s is only reachable on the Ryzentosh Mac." % (mount, e.__class__.__name__,
                                                                                         name)
    if not _uuid_found(info, uuid):
        return "%s is not the %s (%s %s not found)." % (mount, name, kind, uuid)
    # `diskutil info <path>` resolves to the volume that CONTAINS the path, so a subdirectory of the volume would pass
    # the UUID check. Require the volume's own mount point to be exactly the path we write under (no EFI/EFI/OC...,
    # no second volume at "/Volumes/BIOS 1").
    mount_points = [l.split(":", 1)[1].strip() for l in info.splitlines() if l.strip().startswith("Mount Point:")]
    if mount_points != [os.path.realpath(str(mount))]:
        return ("%s is not the mount point of the %s (diskutil reports %s)."
                % (mount, name, mount_points[0] if mount_points else "no mount point"))
    return None


def unmount_what_this_run_mounted(tool):
    """Best effort, for atexit: unmount through the root helper (`ryzentosh-priv unmount <role>`, the same `sudo -n`
    path as the mount) only the volumes this process mounted, newest first, and say so in one line on stderr. A volume
    that was already mounted (e.g. FSKit's auto-mount of the USB) is never unmounted. Never raises, so it never masks
    the run's exit code."""
    done, failed = [], []
    while MOUNTED_HERE:
        role, sudo = MOUNTED_HERE.pop()
        name, _uuid, _kind, mount, _var, verb = VOLUMES[role]
        try:
            subprocess.run([sudo, "-n", "/usr/local/libexec/ryzentosh-priv", "unmount", verb], check=False,
                           capture_output=True, timeout=120)
            (failed if mount.exists() else done).append("%s (%s)" % (name, mount))
        except Exception:
            failed.append("%s (%s)" % (name, mount))
    try:
        if done or failed:
            print("%s: %s." % (tool, "; ".join(
                (["unmounted what this run mounted: " + ", ".join(done)] if done else []) +
                (["could not unmount " + ", ".join(failed) + " (this run mounted it; ryzentosh-priv unmount)"]
                 if failed else []))), file=sys.stderr)
    except Exception:
        pass


def esp_problem():
    return volume_problem("internal")


def overrides_mixed():
    """True when only one of the two test-only mount overrides is set (tools/efi-stage --promote refuses that)."""
    return len({bool(os.environ.get(v[4])) for v in VOLUMES.values()}) > 1


def verify_volume(tool, role):
    problem = volume_problem(role)
    if problem:
        sys.exit("%s: %s Refusing." % (tool, problem))


def verify_esp(tool):
    verify_volume(tool, "internal")


# --- EFI trees and history -------------------------------------------------------------------------------------------
def sha_tree(p):
    """{relative path: sha256} of every file under one tree (EFI/OC, or the USB's EFI/BOOT for KNOWN-GOOD.sha256). Only
    that directory is read, so the siblings EFI/OC.prev, OC.bad, OC.new and OC.lock are never part of a tree. macOS
    `._*` (AppleDouble) and `.DS_Store` files are skipped; other dotfiles (e.g. BOOT/.contentVisibility) are kept."""
    out = {}
    for f in sorted(Path(p).rglob("*")):
        if f.is_file() and not f.name.startswith("._") and f.name != ".DS_Store":
            out[str(f.relative_to(p))] = hashlib.sha256(f.read_bytes()).hexdigest()
    return out


def tree_manifest(hashes):
    """`shasum -a 256` lines for a tree, sorted by path, paths as OC/<relpath> (the KNOWN-GOOD.sha256 body)."""
    return "".join("%s  OC/%s\n" % (hashes[k], k) for k in sorted(hashes))


def tree_digest(hashes):
    """sha_tree: the OC-only tree hash used by the gates, history and KNOWN-GOOD.txt. Defined as the sha256 of the
    sorted `<hex>  OC/<relpath>` lines of the OC tree (tree_manifest); stable, and independent of EFI/BOOT and of the
    KNOWN-GOOD.sha256 file format (ADR-0012)."""
    return hashlib.sha256(tree_manifest(hashes).encode()).hexdigest()


def update_record(entry):
    """Replace the newest history line with the same utc/action/pr as `entry` by `entry` (tmp + rename), or append it.
    Used to finalise a promote entry that was recorded before the USB swap."""
    log = local_state("efi-history.jsonl")
    lines = log.read_text().splitlines()
    key = (entry.get("utc"), entry.get("action"), entry.get("pr"))
    for i in range(len(lines) - 1, -1, -1):
        try:
            e = json.loads(lines[i])
        except ValueError:
            continue
        if isinstance(e, dict) and (e.get("utc"), e.get("action"), e.get("pr")) == key:
            lines[i] = json.dumps(entry).replace(str(Path.home()), "~")
            tmp = log.with_name(log.name + ".tmp")
            tmp.write_text("".join(l + "\n" for l in lines))
            os.replace(str(tmp), str(log))
            return
    record(entry)


def read_history():
    """Parsed entries of the live local history (else the frozen tracked copy); malformed lines are skipped. Read
    only: never seeds the local file."""
    path = LOCAL / "efi-history.jsonl"
    if not path.exists():
        path = ROOT / ".agents/state/efi-history.jsonl"
    out = []
    try:
        lines = path.read_text().splitlines()
    except OSError:
        return out
    for line in lines:
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if isinstance(e, dict):
            out.append(e)
    return out


def entry_pr(e):
    """The PR of a history entry: its own `pr`, else (stage entries from before ADR-0012) the lock's or marker's."""
    for v in (e.get("pr"), (e.get("lock") or {}).get("pr") if isinstance(e.get("lock"), dict) else None,
              (e.get("marker") or {}).get("pr") if isinstance(e.get("marker"), dict) else None):
        if isinstance(v, str) and v.strip():
            return v
    return ""


# --- local lock and ESP marker --------------------------------------------------------------------------------------
def read_local_lock():
    """('absent'|'unreadable'|'nopr'|'ok', data). 'nopr' is a legacy lock."""
    if not LOCK.exists():
        return "absent", None
    try:
        data = json.loads(LOCK.read_text())
    except Exception:
        return "unreadable", None
    if not isinstance(data, dict) or not data.get("pr"):
        return "nopr", data
    return "ok", data


def marker_path():
    return ESP_MOUNT / MARKER_REL


def _marker_valid(d):
    if not isinstance(d, dict):
        return False
    if not (isinstance(d.get("pr"), str) and valid_pr(d["pr"])):
        return False
    if d.get("state") not in MARKER_STATES or d.get("install") not in INSTALLS:
        return False
    if not isinstance(d.get("created"), str) or d.get("holder") != "staging-session":
        return False
    ev = d.get("events", [])
    return isinstance(ev, list) and all(isinstance(e, dict) for e in ev)


def read_marker():
    """('absent'|'corrupt'|'ok', data). Call verify_esp() first."""
    p = marker_path()
    if not p.exists():
        return "absent", None
    try:
        data = json.loads(p.read_text())
    except Exception:
        return "corrupt", None
    return ("ok", data) if _marker_valid(data) else ("corrupt", None)


def new_marker(pr, install):
    # Role values only: no hostname, user name, path, serial or MAC (privacy); the free-text reason stays local.
    return {"holder": "staging-session", "pr": pr.strip(), "install": install, "state": "held",
            "created": utc_now(), "events": []}


def write_marker(data):
    """Atomic write inside EFI/OC*: EFI/OC.lock.tmp, fsync, then replace EFI/OC.lock. Call verify_esp() first."""
    final, tmp = ESP_MOUNT / MARKER_REL, ESP_MOUNT / MARKER_TMP_REL
    with open(str(tmp), "w") as fh:
        fh.write(json.dumps(data, indent=1) + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(str(tmp), str(final))


def remove_marker():
    try:
        marker_path().unlink()
    except FileNotFoundError:
        pass


def marker_summary(m):
    return "PR %s, install %s, state %s, created %s" % (m["pr"], m["install"], m["state"], m["created"])


def corrupt_marker_exit(tool):
    sys.exit("%s: the ESP lock marker %s is corrupt or unreadable. Refusing; the owner must inspect it by hand "
             "(it is not an agent step)." % (tool, MARKER_REL))


def authorize_rollback(tool, pr):
    """Who may roll back (ADR-0011). Needs a verified ESP. Returns (basis, marker, local) or exits.

    - marker names this PR            -> allowed from any clone, whatever the local lock says
    - marker names another PR         -> refused (breaking another PR's lock is an owner step)
    - marker corrupt                  -> refused
    - no marker (whatever the local lock says) -> refused. A lock from before the marker existed is adopted first with
      `efi-lock acquire --pr N` (writes the missing marker), then rolled back.
    - marker already rolled back      -> refused (a second swap would overwrite OC.bad with the good tree)
    """
    if not pr or not valid_pr(pr):
        sys.exit("%s: --pr <the PR that holds the EFI lock> is required for a rollback." % tool)
    mstat, marker = read_marker()
    lstat, local = read_local_lock()
    if mstat == "corrupt":
        corrupt_marker_exit(tool)
    if mstat == "ok":
        if pr_key(marker["pr"]) != pr_key(pr):
            sys.exit("%s: the ESP lock marker names %s, not %s. Only a session of the same PR may roll back; "
                     "breaking another PR's lock is an owner step." % (tool, marker["pr"], pr))
        if marker["state"] == "rolled-back":
            sys.exit("%s: the ESP marker says PR %s was already rolled back (EFI/OC.bad holds the failed tree). "
                     "Release the lock with tools/efi-lock release --pr %s, or re-stage." % (tool, pr, pr))
        return "marker", marker, (local if lstat == "ok" else None)
    hint = ""
    if lstat == "ok" and pr_key(local["pr"]) == pr_key(pr):
        hint = (" This clone holds a local lock for the PR from before the ESP marker existed: adopt it with "
                "tools/efi-lock acquire --pr %s --reason <...>, which writes the missing marker, then roll back." % pr)
    sys.exit("%s: there is no ESP lock marker EFI/OC.lock for %s: nothing authorises a rollback.%s If the lock is for "
             "another PR, only that PR's session may roll back; otherwise the owner decides." % (tool, pr, hint))
