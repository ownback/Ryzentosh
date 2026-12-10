"""ryz_common.role_for from the checkout under test, with ROOT pointed at a scratch control plane."""
import importlib
import sys
import unittest

from ryz_testutil import REPO, git, init_repo, tmpdir

sys.path.insert(0, str(REPO / ".claude/hooks"))
ryz_common = importlib.import_module("ryz_common")


class RoleFor(unittest.TestCase):
    def setUp(self):
        self.t = tmpdir(self)
        self.root = init_repo(self.t / "Ryzentosh", "git@github.com:ownback/Ryzentosh.git")
        self.saved = ryz_common.ROOT
        ryz_common.ROOT = self.root
        self.addCleanup(setattr, ryz_common, "ROOT", self.saved)

    def role(self, path):
        path.mkdir(parents=True, exist_ok=True)
        return ryz_common.role_for(str(path))

    def test_main_checkout_is_orchestrator(self):
        self.assertEqual(self.role(self.root), ("root-orchestrator", None))
        self.assertEqual(self.role(self.root / "docs"), ("root-orchestrator", None))

    def test_paths_inside_root(self):
        self.assertEqual(self.role(self.root / "Ryzentosh-GPU"), ("project-architect", "Ryzentosh-GPU"))
        self.assertEqual(self.role(self.root / ".worktrees/Ryzentosh-EFI--x"), ("project-architect", "Ryzentosh-EFI"))
        self.assertEqual(self.role(self.root / ".claude/worktrees/agent-1"), ("project-architect", "Ryzentosh"))

    def test_nested_linked_worktree_is_architect(self):
        # T3 nests control-plane worktrees in the main checkout (<root>/<branch>-<hash>); they are not the main checkout.
        wt = self.root / "feat-issue-78-hooks-0123abcd"
        git(["worktree", "add", "-q", "-b", "feat/x", str(wt)], self.root)
        self.assertEqual(ryz_common.role_for(str(wt)), ("project-architect", "Ryzentosh"))
        self.assertEqual(self.role(wt / "docs"), ("project-architect", "Ryzentosh"))
        self.assertEqual(self.role(self.root / "docs"), ("root-orchestrator", None))
        self.assertTrue(ryz_common.is_linked_worktree(str(wt)))
        self.assertFalse(ryz_common.is_linked_worktree(str(self.root)))

    def test_worktrees_outside_root_by_remote(self):
        cases = [
            ("git@github.com:ownback/Ryzentosh.git", ("project-architect", "Ryzentosh")),
            ("https://github.com/ownback/Ryzentosh", ("project-architect", "Ryzentosh")),
            ("https://github.com/ownback/Ryzentosh/", ("project-architect", "Ryzentosh")),
            ("https://github.com/ownback/Ryzentosh-WIRELESS.git", ("project-architect", "Ryzentosh-WIRELESS")),
            ("https://github.com/OWNBACK/Ryzentosh-GPU", ("project-architect", "Ryzentosh-GPU")),
            ("https://github.com/notownback/Ryzentosh", ("outside", None)),
            ("https://github.com/ownback/Ryzentosh-GPU-fork/extra", ("outside", None)),
        ]
        for i, (url, expected) in enumerate(cases):
            with self.subTest(url):
                repo = init_repo(self.t / ("wt%d" % i), url)
                self.assertEqual(ryz_common.role_for(str(repo)), expected)

    def test_plain_directory_is_outside(self):
        self.assertEqual(self.role(self.t / "plain"), ("outside", None))


if __name__ == "__main__":
    unittest.main()
