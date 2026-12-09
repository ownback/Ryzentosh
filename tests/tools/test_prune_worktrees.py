"""tools/prune-worktrees: marker-only removal, cleanliness, in-use detection, CAS branch delete. Scratch repos only;
`gh` is faked on PATH."""
import json
import os
import subprocess
import unittest

from ryz_testutil import PY, REPO, env, fake_bin, git, init_repo, run, tmpdir

TOOL = REPO / "tools/prune-worktrees"


class PruneWorktrees(unittest.TestCase):
    def setUp(self):
        self.t = tmpdir(self)
        self.main = init_repo(self.t / "main")
        self.gh = self.t / "gh"
        self.gh.mkdir()
        fake_bin(self.t / "bin", "gh", 'f="%s/$(echo "$3" | tr / _).json"; [ -f "$f" ] && cat "$f" || exit 1\n'
                 % self.gh)
        self.path = "%s:%s" % (self.t / "bin", env()["PATH"])

    def wt(self, name, branch=None, commit=True):
        path = self.t / name
        if branch:
            git(["worktree", "add", "-q", "-b", branch, str(path)], self.main)
        else:
            git(["worktree", "add", "-q", "--detach", str(path)], self.main)
        if commit:
            (path / ("f-" + name)).write_text(name)
            git(["add", "-A"], path)
            git(["commit", "-qm", name], path)
        return path

    def merged(self, branch, path, number=7):
        head = git(["rev-parse", "HEAD"], path)
        (self.gh / (branch.replace("/", "_") + ".json")).write_text(
            json.dumps({"number": number, "state": "MERGED", "headRefOid": head}))
        return head

    def tool(self, *args, cwd=None):
        return run([PY, str(TOOL)] + list(args), cwd or self.main, extra_env={"PATH": self.path})

    def mark(self, path):
        p = self.tool("--mark-settled", cwd=path)
        self.assertEqual(p.returncode, 0, p.stderr)

    def branches(self):
        return git(["branch", "--format=%(refname:short)"], self.main).split()

    def test_marked_clean_removed_with_cas_branch_delete(self):
        a = self.wt("a", "feat/a")
        self.merged("feat/a", a)
        self.mark(a)
        dry = self.tool(str(self.main))
        self.assertIn("REMOVE", dry.stdout)
        self.assertTrue(a.exists())                      # dry run changes nothing
        p = self.tool("--apply", str(self.main))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertFalse(a.exists())
        self.assertNotIn("feat/a", self.branches())

    def test_branch_moved_after_merge_is_kept(self):
        b = self.wt("b", "feat/b")
        self.merged("feat/b", b)
        self.mark(b)
        (b / "late").write_text("x")
        git(["add", "-A"], b)
        git(["commit", "-qm", "late"], b)
        p = self.tool("--apply", str(self.main))
        self.assertFalse(b.exists())
        self.assertIn("feat/b", self.branches())
        self.assertIn("KEPT", p.stdout)

    def test_no_merged_pr_keeps_branch(self):
        c = self.wt("c", "feat/c")
        self.mark(c)                                      # fake gh has no PR for feat/c
        p = self.tool("--apply", str(self.main))
        self.assertFalse(c.exists())
        self.assertIn("feat/c", self.branches())
        self.assertIn("KEPT", p.stdout)

    def test_unmarked_never_touched(self):
        u = self.wt("u", "feat/u")
        self.merged("feat/u", u)
        p = self.tool("--apply", str(self.main))
        self.assertTrue(u.exists())
        self.assertNotIn(str(u), p.stdout)
        p = self.tool("--list-unmarked", str(self.main))
        self.assertIn("unmarked %s" % u, p.stdout)

    def test_dirty_kept(self):
        d = self.wt("d", "feat/d")
        self.merged("feat/d", d)
        self.mark(d)
        (d / "untracked").write_text("x")
        p = self.tool("--apply", str(self.main))
        self.assertTrue(d.exists())
        self.assertIn("uncommitted", p.stdout)

    def test_cwd_in_use_kept(self):
        e = self.wt("e", "feat/e")
        self.merged("feat/e", e)
        self.mark(e)
        proc = subprocess.Popen(["sleep", "60"], cwd=str(e))
        self.addCleanup(proc.wait)
        self.addCleanup(proc.kill)
        p = self.tool("--apply", str(self.main))
        self.assertTrue(e.exists())
        self.assertIn("cwd inside", p.stdout)

    def test_callers_cwd_kept(self):
        f = self.wt("f", "feat/f")
        self.merged("feat/f", f)
        self.mark(f)
        p = self.tool("--apply", str(self.main), cwd=f)
        self.assertTrue(f.exists())
        self.assertIn("caller's own cwd", p.stdout)

    def test_detached_marked_removed(self):
        g = self.wt("g", None, commit=False)
        self.mark(g)
        p = self.tool("--apply", "--quiet", str(self.main))
        self.assertFalse(g.exists())
        self.assertIn("removed", p.stdout)
        self.assertNotIn("keep", p.stdout)

    def test_mark_refuses_main_checkout(self):
        p = self.tool("--mark-settled", cwd=self.main)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("main checkout", p.stderr)
        self.assertFalse(os.path.exists(os.path.join(git(["rev-parse", "--absolute-git-dir"], self.main),
                                                     "ryzentosh-settled")))


if __name__ == "__main__":
    unittest.main()
