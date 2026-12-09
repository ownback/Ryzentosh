"""tools/efi-lock and tools/efi-stage gates, in a scratch control-plane copy. No real ESP and no real lock are used:
efi-stage only reaches its ESP check with fake `sudo`/`diskutil` on PATH, which makes it stop before any write."""
import json
import shutil
import subprocess
import unittest

from ryz_testutil import PY, REPO, env, fake_bin, git, init_repo, run, tmpdir

TOOLS = ("efi-lock", "efi-stage", "efi_common.py")
PR = "https://github.com/ownback/Ryzentosh-EFI/pull/42"
PR_SHORT = "ownback/Ryzentosh-EFI#42"
OTHER = "ownback/Ryzentosh-EFI#43"


class EfiTools(unittest.TestCase):
    def setUp(self):
        self.t = tmpdir(self)
        self.root = init_repo(self.t / "cp")
        (self.root / "tools").mkdir()
        for name in TOOLS:
            shutil.copy2(str(REPO / "tools" / name), str(self.root / "tools" / name))
        state = self.root / ".agents/state"
        state.mkdir(parents=True)
        (state / "efi-history.jsonl").write_text('{"ts": "frozen"}\n')
        (state / "efi-state.yaml").write_text("# frozen state\n")
        git(["add", "-A"], self.root)
        git(["commit", "-qm", "tools"], self.root)
        git(["worktree", "add", "-q", str(self.t / "wt")], self.root)
        self.lock = self.root / ".agents/state/locks/efi.lock"
        self.bin = self.t / "bin"
        fake_bin(self.bin, "sudo", "exit 1\n")
        fake_bin(self.bin, "diskutil", "exit 0\n")

    def tool(self, name, *args, cwd=None, base=None):
        base = base or self.root
        return run([PY, str(base / "tools" / name)] + list(args), cwd or self.root,
                   extra_env={"PATH": "%s:%s" % (self.bin, env()["PATH"])})

    # --- efi-lock -----------------------------------------------------------------------------------------------
    def test_lock_refuses_worktree_copy(self):
        for args in (["status"], ["acquire", "--pr", PR, "--reason", "x"]):
            p = self.tool("efi-lock", *args, cwd=self.t / "wt", base=self.t / "wt")
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("worktree copy", p.stderr)

    def test_lock_reports_rev_parse_failure(self):
        plain = self.t / "plain"
        shutil.copytree(str(self.root / "tools"), str(plain / "tools"))
        p = self.tool("efi-lock", "status", cwd=plain, base=plain)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("git rev-parse failed", p.stderr)
        self.assertNotIn("worktree copy", p.stderr)

    def test_acquire_validates_pr(self):
        for bad in ("", "42", "PR 42", "https://example.com/x/y/pull/1"):
            p = self.tool("efi-lock", "acquire", "--pr", bad, "--reason", "x")
            self.assertNotEqual(p.returncode, 0, bad)
        self.assertFalse(self.lock.exists())

    def test_acquire_is_exclusive_and_atomic(self):
        procs = [subprocess.Popen([PY, str(self.root / "tools/efi-lock"), "acquire", "--pr", PR, "--reason",
                                   "r%d" % i], cwd=str(self.root), env=env(), stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True) for i in range(8)]
        for p in procs:
            p.communicate(timeout=60)
        codes = [p.returncode for p in procs]
        self.assertEqual(codes.count(0), 1, codes)
        data = json.loads(self.lock.read_text())
        self.assertEqual(data["pr"], PR)
        p = self.tool("efi-lock", "acquire", "--pr", OTHER, "--reason", "x")
        self.assertIn("already held", p.stderr)
        self.assertEqual(json.loads(self.lock.read_text()), data)

    def test_release_requires_matching_pr(self):
        self.assertEqual(self.tool("efi-lock", "acquire", "--pr", PR, "--reason", "x").returncode, 0)
        p = self.tool("efi-lock", "release")
        self.assertNotEqual(p.returncode, 0)
        p = self.tool("efi-lock", "release", "--pr", OTHER)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("held for", p.stderr)
        self.assertTrue(self.lock.exists())
        p = self.tool("efi-lock", "release", "--pr", PR_SHORT)  # same PR, other notation
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertFalse(self.lock.exists())

    def test_legacy_lock_without_pr(self):
        self.lock.parent.mkdir(parents=True, exist_ok=True)
        self.lock.write_text(json.dumps({"holder": "root-orchestrator"}))
        for p in (self.tool("efi-lock", "release", "--pr", PR),
                  self.tool("efi-stage", "--apply", "--pr", PR)):
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("no PR", p.stderr)
            self.assertIn("owner", p.stderr)
        self.assertTrue(self.lock.exists())

    # --- efi-stage ----------------------------------------------------------------------------------------------
    def test_stage_refuses_worktree_copy(self):
        p = self.tool("efi-stage", "--apply", "--pr", PR, cwd=self.t / "wt", base=self.t / "wt")
        self.assertIn("worktree copy", p.stderr)

    def test_stage_pr_gate(self):
        p = self.tool("efi-stage", "--apply", "--pr", PR)
        self.assertIn("EFI lock not held", p.stderr)
        self.assertEqual(self.tool("efi-lock", "acquire", "--pr", PR, "--reason", "x").returncode, 0)
        p = self.tool("efi-stage", "--apply")
        self.assertIn("--pr", p.stderr)
        for args in (["--apply", "--pr", OTHER], ["--rollback", "--apply", "--pr", OTHER]):
            p = self.tool("efi-stage", *args)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("held for", p.stderr)
        # Matching PR passes the gate and stops at the ESP identity check (fake diskutil prints nothing).
        for args in (["--apply", "--pr", PR_SHORT], ["--rollback", "--apply", "--pr", PR]):
            p = self.tool("efi-stage", *args)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("is not the internal ESP", p.stderr)
        # Passing the gate seeds both live local files from the frozen tracked copies.
        local = self.root / ".agents/state/local"
        self.assertEqual((local / "efi-history.jsonl").read_text(), '{"ts": "frozen"}\n')
        self.assertEqual((local / "efi-state.yaml").read_text(), "# frozen state\n")

    def test_local_history_seeded_from_frozen_copy(self):
        code = "import sys; sys.path.insert(0, 'tools'); import efi_common; print(efi_common.local_state('efi-history.jsonl'))"
        p = run([PY, "-c", code], self.root)
        self.assertEqual(p.returncode, 0, p.stderr)
        local = self.root / ".agents/state/local/efi-history.jsonl"
        self.assertEqual(local.read_text(), '{"ts": "frozen"}\n')
        local.write_text(local.read_text() + '{"ts": "live"}\n')
        run([PY, "-c", code], self.root)
        self.assertIn("live", local.read_text())  # never re-seeded once it exists
        self.assertEqual((self.root / ".agents/state/efi-history.jsonl").read_text(), '{"ts": "frozen"}\n')


if __name__ == "__main__":
    unittest.main()
