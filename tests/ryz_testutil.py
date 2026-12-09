"""Shared helpers for the control-plane tests. Python 3.9 compatible; stdlib only; no network, no real ESP."""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]          # the checkout under test (not the live control plane)
PY = "/usr/bin/python3" if os.path.exists("/usr/bin/python3") else "python3"


def env(extra=None):
    e = dict(os.environ)
    e.update({"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t",
              "GIT_COMMITTER_EMAIL": "t@example.invalid", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})
    e.update(extra or {})
    return e


def run(args, cwd, extra_env=None, inp=None, timeout=60):
    return subprocess.run(args, cwd=str(cwd), env=env(extra_env), input=inp, capture_output=True, text=True,
                          timeout=timeout)


def git(args, cwd):
    p = run(["git"] + args, cwd)
    if p.returncode:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), p.stderr))
    return p.stdout.strip()


def tmpdir(case):
    d = Path(os.path.realpath(tempfile.mkdtemp(prefix="ryz-test-")))
    case.addCleanup(shutil.rmtree, str(d), True)
    return d


def init_repo(path, origin=None):
    path.mkdir(parents=True, exist_ok=True)
    git(["init", "-q", "-b", "main"], path)
    if origin:
        git(["remote", "add", "origin", origin], path)
    (path / "README").write_text("x\n")
    git(["add", "-A"], path)
    git(["commit", "-qm", "init"], path)
    return path


def fake_bin(dirpath, name, script):
    dirpath.mkdir(parents=True, exist_ok=True)
    p = dirpath / name
    p.write_text("#!/bin/sh\n" + script)
    p.chmod(0o755)
    return p


def write_json(path, data):
    path.write_text(json.dumps(data))
