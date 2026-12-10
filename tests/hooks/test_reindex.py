"""reindex.py from the checkout under test: which Bash commands trigger a background re-index, and where.

The indexer is never started: `reindex.spawn` and `reindex.git` are replaced in every test that reaches them.
"""
import contextlib
import importlib
import json
import sys
import unittest
from unittest import mock

from ryz_testutil import PY, REPO, run

sys.path.insert(0, str(REPO / ".claude/hooks"))
reindex = importlib.import_module("reindex")

W = "/w/repo"


def dirs(cmd, cwd=W):
    return reindex.trigger_dirs(cmd, cwd)


class Triggers(unittest.TestCase):
    def test_each_verb(self):
        for cmd in ("git commit -m x", "git pull", "git pull --ff-only", "git merge main", "git switch -c b",
                    "git checkout main", "git reset --hard origin/main", "gh pr merge 79 --squash"):
            with self.subTest(cmd):
                self.assertEqual(dirs(cmd), [W])

    def test_git_dash_c(self):
        self.assertEqual(dirs("git -C /x/y pull"), ["/x/y"])
        self.assertEqual(dirs('git -C "/x/with space" commit -m m'), ["/x/with space"])
        self.assertEqual(dirs("git -C sub pull"), [W + "/sub"])
        self.assertEqual(dirs("git -C /a -C b pull"), ["/a/b"])
        self.assertEqual(dirs("git --no-pager -c core.x=1 -C /x switch main"), ["/x"])

    def test_commit_dash_C_is_not_a_directory(self):
        self.assertEqual(dirs("git commit -C HEAD~1"), [W])

    def test_compound_commands(self):
        self.assertEqual(dirs("cd /x && git pull"), ["/x"])
        self.assertEqual(dirs("cd sub; git merge main"), [W + "/sub"])
        self.assertEqual(dirs("git status && git pull"), [W])
        self.assertEqual(dirs("git add -A && git commit -m x && git push"), [W])
        self.assertEqual(dirs("cd /a && git pull && cd /b && git checkout x"), ["/a", "/b"])
        self.assertEqual(dirs("git -C /a pull; git -C /b pull"), ["/a", "/b"])
        self.assertEqual(dirs("false || git pull"), [W])
        self.assertEqual(dirs("(cd /x && git pull)"), ["/x"])
        self.assertEqual(dirs("echo hi\ngit pull"), [W])
        self.assertEqual(dirs("FOO=1 git pull"), [W])
        self.assertEqual(dirs("cd /x && gh pr merge 5 --squash"), ["/x"])
        self.assertEqual(dirs("git pull && git merge main"), [W])  # one dir, listed once

    def test_keywords_and_wrappers(self):
        for cmd in ("for r in a b; do git -C /x pull; done", "if true; then git pull; fi", "sudo git pull",
                    "sudo -u bob git pull", "env FOO=1 git pull", "env git pull", "time git merge main",
                    "nohup git pull", "exec git pull", "command git pull", "! git pull", "{ git pull; }",
                    "while ! git pull; do sleep 1; done", "if git pull; then echo ok; fi", "else git pull",
                    "FOO=1 sudo -E git pull"):
            with self.subTest(cmd):
                self.assertEqual(dirs(cmd), [W] if " -C " not in cmd else ["/x"])

    def test_wrapper_flags(self):
        for cmd in ("time -p git pull", "env -u FOO git pull", "env -u FOO -u BAR FOO=1 git pull",
                    "env --unset FOO git pull", "sudo --user bob git pull", "sudo -u bob git pull",
                    "sudo --user=bob git pull", "sudo -E -u bob -H git pull", "sudo -- git pull"):
            with self.subTest(cmd):
                self.assertEqual(dirs(cmd), [W])
        self.assertEqual(dirs("time -p git -C /x pull"), ["/x"])
        self.assertEqual(dirs("env -u git ls"), [])  # `git` here is the unset variable's name

    def test_oversized_command_skipped_unparsed(self):
        big = "git pull; echo '" + "a" * reindex.MAX_CMD + "'"
        with mock.patch.object(reindex.shlex, "shlex", side_effect=AssertionError("tokenized")):
            self.assertEqual(dirs(big), [])
        self.assertEqual(dirs("git pull; echo '" + "a" * 100 + "'"), [W])

    def test_wrappers_alone_do_not_trigger(self):
        for cmd in ("sudo ls", "env FOO=1", "time ls", "command -v git", "if true; then echo git pull; fi", "do"):
            with self.subTest(cmd):
                self.assertEqual(dirs(cmd), [])

    def test_env_vars_in_dirs(self):
        with mock.patch.dict("os.environ", {"RZ_REPO": "/e/repo"}):
            self.assertEqual(dirs("git -C $RZ_REPO pull"), ["/e/repo"])
            self.assertEqual(dirs("git -C ${RZ_REPO}/sub pull"), ["/e/repo/sub"])
            self.assertEqual(dirs("cd $RZ_REPO && git pull"), ["/e/repo"])
        self.assertEqual(dirs("git -C $RZ_UNSET_VAR pull"), [])  # unresolved: skipped silently
        self.assertEqual(dirs("for r in a b; do git -C $r pull; done"), [])
        self.assertEqual(dirs("cd $RZ_UNSET_VAR && git pull"), [])  # unknown dir stays unknown
        self.assertEqual(dirs("cd $RZ_UNSET_VAR && cd /x && git pull"), ["/x"])

    def test_hash_is_not_a_comment(self):
        self.assertEqual(dirs("echo a#b; git pull"), [W])
        self.assertEqual(dirs("git commit -m fix#12 && git -C /q pull"), [W, "/q"])

    def test_subshell_cd_does_not_leak(self):
        self.assertEqual(dirs("(cd /x && git pull) && git commit -m m"), ["/x", W])
        self.assertEqual(dirs("(cd /x); git pull"), [W])
        self.assertEqual(dirs("(cd /x && (cd /y && git pull); git merge m)"), ["/y", "/x"])
        self.assertEqual(dirs("cd /x; (cd /y); git pull"), ["/x"])
        self.assertEqual(dirs(") git pull"), [W])  # stray close paren never raises

    def test_commit_message_heredoc(self):
        cmd = "git commit -m \"$(cat <<'EOF'\nfix: don't break; a && b\nEOF\n)\""
        self.assertEqual(dirs(cmd), [W])

    def test_unbalanced_quote_falls_back(self):
        self.assertEqual(dirs("echo it's; git pull"), [W])

    def test_negatives(self):
        for cmd in ("git status", "git log --oneline", "git diff", "git push", "git fetch", "git add -A",
                    "echo git pull", "grep \"git pull\" notes.md", "echo 'git commit' && ls", "cat git-pull.txt",
                    "gh pr view 79", "gh pr list", "gh issue merge", "ls", "", "git", "git -C", "cd", "git commit-tree x",
                    "git stash pop", "git worktree add x"):
            with self.subTest(cmd):
                self.assertEqual(dirs(cmd), [])


class Handle(unittest.TestCase):
    def setUp(self):
        self.spawned = []
        for target, new in (("spawn", self.spawned.append), ("git", lambda args, cwd: cwd + "/top\n"),
                            ("have_indexer", lambda: True)):
            p = mock.patch.object(reindex, target, new)
            p.start()
            self.addCleanup(p.stop)

    def payload(self, cmd, tool="Bash"):
        return {"tool_name": tool, "cwd": W, "tool_input": {"command": cmd}}

    def test_spawns_toplevel_per_distinct_dir(self):
        reindex.handle(self.payload("cd /a && git pull && git -C /b merge main && git -C /a reset --hard"))
        self.assertEqual(self.spawned, ["/a/top", "/b/top"])

    def test_no_spawn_for_negatives(self):
        for cmd in ("git status", "echo git pull", 'grep "git pull" x'):
            reindex.handle(self.payload(cmd))
        reindex.handle(self.payload("git pull", tool="Read"))
        self.assertEqual(self.spawned, [])

    def test_caps_spawns(self):
        reindex.handle(self.payload("; ".join("git -C /r%d pull" % i for i in range(20))))
        self.assertEqual(len(self.spawned), reindex.MAX_SPAWNS)

    def test_caps_probes(self):
        probes = []
        with mock.patch.object(reindex, "git", lambda args, cwd: probes.append(cwd) or ""):
            reindex.handle(self.payload("; ".join("git -C /not/repo%d pull" % i for i in range(300))))
        self.assertEqual((len(probes), self.spawned), (reindex.MAX_PROBES, []))
        self.assertLessEqual(reindex.MAX_PROBES, 8)

    def test_oversized_command_makes_no_git_call(self):
        calls = []
        with mock.patch.object(reindex, "git", lambda args, cwd: calls.append(cwd) or "/t"):
            reindex.handle(self.payload("git pull; echo '" + "a" * reindex.MAX_CMD + "'"))
        self.assertEqual((calls, self.spawned), ([], []))

    def test_missing_binary_checked_before_any_git_call(self):
        calls = []
        with mock.patch.object(reindex, "have_indexer", lambda: False), \
                mock.patch.object(reindex, "git", lambda args, cwd: calls.append(cwd) or "/t"):
            reindex.handle(self.payload("git pull"))
        self.assertEqual((calls, self.spawned), ([], []))

    def test_not_a_repo_spawns_nothing(self):
        with mock.patch.object(reindex, "git", lambda args, cwd: ""):
            reindex.handle(self.payload("git pull"))
        self.assertEqual(self.spawned, [])

    def run_main(self, data, **patches):
        with mock.patch.object(reindex, "read_input", lambda: data):
            with (mock.patch.multiple(reindex, **patches) if patches else contextlib.nullcontext()):
                with self.assertRaises(SystemExit) as cm:
                    reindex.main()
        return cm.exception.code

    def test_main_exits_zero_when_spawn_raises(self):
        def boom(top):
            raise OSError("no indexer")
        self.assertEqual(self.run_main(self.payload("git pull"), spawn=boom), 0)

    def test_main_exits_zero_on_malformed_input(self):
        for data in ({}, [1, 2], {"tool_name": "Bash", "tool_input": None}, {"tool_name": "Bash", "tool_input": {"command": 5}},
                     {"tool_name": "Bash", "tool_input": {"command": "git pull"}, "cwd": 7}):
            with self.subTest(repr(data)):
                self.assertEqual(self.run_main(data), 0)

    def test_main_exits_zero_when_parser_raises(self):
        def boom(cmd, cwd):
            raise RuntimeError("parser bug")
        self.assertEqual(self.run_main(self.payload("git pull"), trigger_dirs=boom), 0)
        self.assertEqual(self.spawned, [])


class Spawn(unittest.TestCase):
    def test_popen_arguments(self):
        with mock.patch.object(reindex.subprocess, "Popen") as popen:
            reindex.spawn('/w/a "b"')
        popen.assert_called_once_with(
            [reindex.CBM, "cli", "--quiet", "index_repository", json.dumps({"repo_path": '/w/a "b"'})],
            stdout=reindex.subprocess.DEVNULL, stderr=reindex.subprocess.DEVNULL, start_new_session=True)
        self.assertEqual(json.loads(popen.call_args[0][0][-1]), {"repo_path": '/w/a "b"'})

    def test_have_indexer_follows_access(self):
        with mock.patch.object(reindex.os, "access", return_value=False) as acc:
            self.assertFalse(reindex.have_indexer())
        acc.assert_called_once_with(reindex.CBM, reindex.os.X_OK)
        with mock.patch.object(reindex.os, "access", return_value=True):
            self.assertTrue(reindex.have_indexer())

    def test_no_popen_when_binary_missing(self):
        payload = {"tool_name": "Bash", "cwd": W, "tool_input": {"command": "git pull"}}
        with mock.patch.object(reindex.os, "access", return_value=False), \
                mock.patch.object(reindex.subprocess, "Popen") as popen:
            reindex.handle(payload)
        popen.assert_not_called()

    def test_handle_reaches_popen_when_binary_present(self):
        payload = {"tool_name": "Bash", "cwd": W, "tool_input": {"command": "git pull"}}
        with mock.patch.object(reindex.os, "access", return_value=True), \
                mock.patch.object(reindex, "git", lambda args, cwd: "/w/top\n"), \
                mock.patch.object(reindex.subprocess, "Popen") as popen:
            reindex.handle(payload)
        popen.assert_called_once()
        self.assertEqual(json.loads(popen.call_args[0][0][-1]), {"repo_path": "/w/top"})


class Subprocess(unittest.TestCase):
    """Whole-script runs; only payloads that never reach the indexer."""
    HOOK = REPO / ".claude/hooks/reindex.py"

    def test_quiet_exit_zero(self):
        for raw in ("not json", "[1, 2]", "", json.dumps({"tool_name": "Bash", "tool_input": {"command": "git status"}}),
                    json.dumps({"tool_name": "Bash", "tool_input": {"command": "echo git pull"}})):
            with self.subTest(raw[:30]):
                p = run([PY, str(self.HOOK)], REPO, inp=raw)
                self.assertEqual((p.returncode, p.stdout, p.stderr), (0, "", ""))


if __name__ == "__main__":
    unittest.main()
