"""stop_state.py from the checkout under test, run from a scratch control plane (temp dirs only).

Since ADR-0009 4b a linked worktree (also one nested in the main checkout) is a Project Architect, so stop_state.py
reminds it once per session about uncommitted work; the main checkout (Root Orchestrator) is never blocked.
"""
import json
import shutil
import unittest

from ryz_testutil import PY, REPO, git, init_repo, run, tmpdir


class StopState(unittest.TestCase):
    def setUp(self):
        t = tmpdir(self)
        self.root = init_repo(t / "Ryzentosh", "git@github.com:ownback/Ryzentosh.git")
        hooks = self.root / ".claude/hooks"
        hooks.mkdir(parents=True)
        for name in ("stop_state.py", "ryz_common.py"):
            shutil.copy(str(REPO / ".claude/hooks" / name), str(hooks / name))
        self.hook = hooks / "stop_state.py"
        self.nested = self.root / "feat-issue-1-x-0123abcd"
        git(["worktree", "add", "-q", "-b", "feat/x", str(self.nested)], self.root)
        self.outside = t / "worktrees/Ryzentosh/feat-y"
        git(["worktree", "add", "-q", "-b", "feat/y", str(self.outside)], self.root)

    def stop(self, cwd, sid="s1", active=False):
        payload = {"hook_event_name": "Stop", "cwd": str(cwd), "session_id": sid, "stop_hook_active": active}
        p = run([PY, str(self.hook)], cwd, inp=json.dumps(payload))
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout) if p.stdout.strip() else None

    def test_linked_worktree_blocks_once_per_session(self):
        for wt in (self.nested, self.outside):
            with self.subTest(str(wt.name)):
                self.assertIsNone(self.stop(wt, sid="clean-" + wt.name))  # clean: nothing to remind
                (wt / "work.txt").write_text("uncommitted\n")
                out = self.stop(wt, sid="dirty-" + wt.name)
                self.assertEqual(out["decision"], "block")
                self.assertIn("Uncommitted changes", out["reason"])
                self.assertIsNone(self.stop(wt, sid="dirty-" + wt.name))  # once per session
                self.assertIsNone(self.stop(wt, sid="other-" + wt.name, active=True))  # stop_hook_active

    def test_main_checkout_never_blocks(self):
        (self.root / "work.txt").write_text("uncommitted\n")  # plus the untracked .claude/hooks copies
        for sid in ("a", "b"):
            self.assertIsNone(self.stop(self.root, sid=sid))


if __name__ == "__main__":
    unittest.main()
