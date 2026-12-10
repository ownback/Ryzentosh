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
        fake_bin(self.t / "bin", "gh", 'f="%s/$(echo "$3" | tr / _).json"; [ -f "$f" ] && cat "$f" || '
                 '{ echo "no pull requests found for branch \\"$3\\"" >&2; exit 1; }\n' % self.gh)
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
        # The merged PR head (recorded at --mark-settled) is not the branch tip: worktree goes, branch stays.
        b = self.wt("b", "feat/b")
        parent = git(["rev-parse", "HEAD~1"], b)
        (self.gh / "feat_b.json").write_text(json.dumps({"number": 8, "state": "MERGED", "headRefOid": parent}))
        self.mark(b)
        p = self.tool("--apply", str(self.main))
        self.assertFalse(b.exists())
        self.assertIn("feat/b", self.branches())
        self.assertIn("KEPT", p.stdout)

    def test_head_moved_after_marking_is_kept(self):
        h = self.wt("h", None, commit=False)
        self.mark(h)
        (h / "late").write_text("x")
        git(["add", "-A"], h)
        git(["commit", "-qm", "late"], h)
        p = self.tool("--apply", str(self.main))
        self.assertTrue(h.exists())
        self.assertIn("HEAD moved", p.stdout)

    def test_switched_branch_after_marking_is_kept(self):
        s = self.wt("s", "feat/s")
        self.merged("feat/s", s)
        self.mark(s)
        git(["switch", "-q", "-c", "feat/other"], s)
        other = git(["rev-parse", "feat/other"], self.main)
        p = self.tool("--apply", str(self.main))
        self.assertTrue(s.exists())
        self.assertIn("marker recorded feat/s", p.stdout)
        self.assertIn("feat/other", self.branches())
        self.assertIn("feat/s", self.branches())
        self.assertEqual(git(["rev-parse", "feat/other"], self.main), other)

    def test_corrupt_marker_is_kept(self):
        c = self.wt("k", "feat/k")
        self.merged("feat/k", c)
        self.mark(c)
        marker = os.path.join(git(["rev-parse", "--absolute-git-dir"], c), "ryzentosh-settled")
        with open(marker, "w") as fh:
            fh.write("{not json")
        p = self.tool("--apply", str(self.main))
        self.assertTrue(c.exists())
        self.assertIn("feat/k", self.branches())
        self.assertIn("does not parse", p.stdout)

    def test_no_merged_pr_keeps_branch(self):
        c = self.wt("c", "feat/c")
        self.mark(c)                                      # fake gh has no PR for feat/c
        p = self.tool("--apply", str(self.main))
        self.assertFalse(c.exists())
        self.assertIn("feat/c", self.branches())
        self.assertIn("KEPT", p.stdout)

    def origin_main(self):
        git(["update-ref", "refs/remotes/origin/main", "main"], self.main)

    def test_orphan_branch_without_commits_is_deleted_by_cas(self):
        # ADR-0009: an Issue thread leaves a zero-commit, unpushed, PR-less branch behind.
        self.origin_main()
        o = self.wt("o", "feat/o", commit=False)
        self.mark(o)
        dry = self.tool(str(self.main))
        self.assertIn("orphan, CAS delete", dry.stdout)
        self.assertIn("feat/o", self.branches())
        p = self.tool("--apply", str(self.main))
        self.assertFalse(o.exists())
        self.assertNotIn("feat/o", self.branches())
        self.assertIn("deleted (orphan", p.stdout)

    def test_orphan_branch_with_own_commit_is_kept(self):
        self.origin_main()
        c = self.wt("oc", "feat/oc")                      # one commit beyond origin/main
        self.mark(c)
        p = self.tool("--apply", str(self.main))
        self.assertFalse(c.exists())
        self.assertIn("feat/oc", self.branches())
        self.assertIn("commits beyond origin/main", p.stdout)

    def test_orphan_branch_with_upstream_is_kept(self):
        self.origin_main()
        u = self.wt("ou", "feat/ou", commit=False)
        git(["config", "branch.feat/ou.remote", "."], self.main)
        git(["config", "branch.feat/ou.merge", "refs/heads/main"], self.main)
        self.mark(u)
        p = self.tool("--apply", str(self.main))
        self.assertFalse(u.exists())
        self.assertIn("feat/ou", self.branches())
        self.assertIn("has an upstream", p.stdout)

    def test_orphan_branch_that_moved_since_marking_is_kept(self):
        self.origin_main()
        m = self.wt("om", "feat/om", commit=False)
        self.mark(m)
        (m / "late").write_text("x")
        git(["add", "-A"], m)
        git(["commit", "-qm", "late"], m)
        p = self.tool("--apply", str(self.main))
        self.assertTrue(m.exists())                       # HEAD moved: worktree kept, so is the branch
        self.assertIn("HEAD moved", p.stdout)
        self.assertIn("feat/om", self.branches())

    def test_orphan_branch_without_origin_main_is_kept(self):
        q = self.wt("oq", "feat/oq", commit=False)        # no refs/remotes/origin/main in the scratch repo
        self.mark(q)
        self.tool("--apply", str(self.main))
        self.assertIn("feat/oq", self.branches())

    def test_old_marker_without_no_pr_keeps_branch(self):
        self.origin_main()
        k = self.wt("ok", "feat/ok", commit=False)
        self.mark(k)
        marker = os.path.join(git(["rev-parse", "--absolute-git-dir"], k), "ryzentosh-settled")
        with open(marker) as fh:
            info = json.load(fh)
        del info["no_pr"]
        with open(marker, "w") as fh:
            json.dump(info, fh)
        p = self.tool("--apply", str(self.main))
        self.assertFalse(k.exists())
        self.assertIn("feat/ok", self.branches())
        self.assertIn("KEPT", p.stdout)

    def test_gh_error_is_not_no_pr_and_keeps_branch(self):
        self.origin_main()
        fake_bin(self.t / "bin", "gh", 'echo "HTTP 401: bad credentials" >&2; exit 1\n')
        e = self.wt("oe", "feat/oe", commit=False)
        self.mark(e)
        marker = os.path.join(git(["rev-parse", "--absolute-git-dir"], e), "ryzentosh-settled")
        with open(marker) as fh:
            self.assertIs(json.load(fh)["no_pr"], False)
        self.tool("--apply", str(self.main))
        self.assertFalse(e.exists())
        self.assertIn("feat/oe", self.branches())

    def test_default_branch_is_never_deleted(self):
        # The repo's default branch (origin/HEAD) is kept even when it looks like an orphan.
        self.origin_main()
        git(["update-ref", "refs/remotes/origin/develop", "main"], self.main)
        git(["symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/develop"], self.main)
        d = self.wt("od", "develop", commit=False)
        self.mark(d)
        p = self.tool("--apply", str(self.main))
        self.assertFalse(d.exists())
        self.assertIn("develop", self.branches())
        self.assertIn("main/default branch", p.stdout)

    def test_merged_pr_path_never_deletes_main(self):
        git(["switch", "-q", "--detach"], self.main)      # free `main` for a linked worktree
        m = self.t / "wm"
        git(["worktree", "add", "-q", str(m), "main"], self.main)
        self.merged("main", m)
        self.mark(m)
        p = self.tool("--apply", str(self.main))
        self.assertFalse(m.exists())
        self.assertIn("main", self.branches())
        self.assertIn("main/default branch", p.stdout)

    def test_branch_checked_out_in_second_worktree_is_kept(self):
        x = self.wt("x1", "feat/x")
        self.merged("feat/x", x)
        self.mark(x)
        y = self.t / "x2"
        git(["worktree", "add", "-q", "--force", str(y), "feat/x"], self.main)
        dry = self.tool(str(self.main))
        self.assertIn("kept (it is checked out in", dry.stdout)
        p = self.tool("--apply", str(self.main))
        self.assertFalse(x.exists())
        self.assertTrue(y.exists())
        self.assertIn("feat/x", self.branches())
        self.assertIn("checked out in", p.stdout)

    def test_open_pr_branch_is_kept(self):
        self.origin_main()
        n = self.wt("on", "feat/on", commit=False)
        (self.gh / "feat_on.json").write_text(json.dumps({"number": 9, "state": "OPEN", "headRefOid": "abc"}))
        self.mark(n)
        self.tool("--apply", str(self.main))
        self.assertIn("feat/on", self.branches())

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
