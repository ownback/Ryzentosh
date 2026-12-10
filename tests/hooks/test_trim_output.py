"""trim_output.py (PreToolUse rewrite) and tools/trim-output from the checkout under test. Temp dirs only."""
import importlib
import json
import os
import shutil
import sys
import unittest

from ryz_testutil import PY, REPO, run, tmpdir

sys.path.insert(0, str(REPO / ".claude/hooks"))
trim_output = importlib.import_module("trim_output")
HOOK = REPO / ".claude/hooks/trim_output.py"
TRIMMER = REPO / "tools/trim-output"
SHELLS = [s for s in ("sh", "bash", "zsh") if shutil.which(s)]


def bash(cmd, **extra):
    inp = {"command": cmd, "description": "d", "timeout": 600000}
    inp.update(extra)
    return {"tool_name": "Bash", "tool_input": inp}


class RewriteDecision(unittest.TestCase):
    WRAP = ["python3 -m unittest discover -s tests", "/usr/bin/python3 -m pytest -q", "pytest tests/x.py",
            "tools/ci.sh", "./tools/ci.sh", "make", "make -j8 test", "xcodebuild -scheme X build", "swift build",
            "swift test", "cargo build --release", "cargo test", "ctest", "npm test", "npm run test", "go test ./...",
            "cd /tmp && make", "cd a && cd b && FOO=1 pytest", "make # build it", "make;"]
    SKIP = ["git status", "ls", "python3 x.py", "python3 -m http.server", "swift run", "npm install", "cd /tmp",
            "make | tail -20", "make 2>&1", "make > log", "pytest < in", "cat <<EOF\nx\nEOF", "make &", "make & wait",
            "make && tail log", "make; head -5 x", "RYZ_NO_TRIM=1 make", "make || true", "echo make", "ssh h make",
            "exec make", "make; exit 1", 'make "unbalanced', ""]

    def test_wraps_runners(self):
        for cmd in self.WRAP:
            with self.subTest(cmd):
                self.assertTrue(trim_output.should_trim(cmd))

    def test_skips(self):
        for cmd in self.SKIP:
            with self.subTest(cmd):
                self.assertFalse(trim_output.should_trim(cmd))

    def test_darwin_noop_unless_opted_in(self):
        payload = bash("tools/ci.sh")
        saved = os.environ.pop("RYZ_TRIM_DARWIN", None)
        self.addCleanup(lambda: os.environ.__setitem__("RYZ_TRIM_DARWIN", saved) if saved is not None
                        else os.environ.pop("RYZ_TRIM_DARWIN", None))
        self.assertIsNone(trim_output.decide(payload, platform="darwin"))
        self.assertIsNotNone(trim_output.decide(payload, platform="linux"))
        os.environ["RYZ_TRIM_DARWIN"] = "1"
        self.assertIsNotNone(trim_output.decide(payload, platform="darwin"))

    def test_hook_output(self):
        p = run([PY, str(HOOK)], REPO, extra_env={"RYZ_TRIM_DARWIN": "1"}, inp=json.dumps(bash("tools/ci.sh")))
        self.assertEqual(p.returncode, 0, p.stderr)
        out = json.loads(p.stdout)["hookSpecificOutput"]
        self.assertEqual(out["hookEventName"], "PreToolUse")
        self.assertNotIn("permissionDecision", out)
        self.assertEqual((out["updatedInput"]["description"], out["updatedInput"]["timeout"]), ("d", 600000))
        self.assertIn("tools/ci.sh", out["updatedInput"]["command"])
        self.assertIn(str(TRIMMER), out["updatedInput"]["command"])  # resolved from the hook file's checkout
        for raw in (json.dumps(bash("git status")), json.dumps(bash("make", run_in_background=True)), "not json",
                    "[1]", json.dumps({"tool_name": "Write", "tool_input": {"command": "make"}})):
            with self.subTest(raw[:40]):
                p = run([PY, str(HOOK)], REPO, inp=raw)
                self.assertEqual((p.returncode, p.stdout), (0, ""), p.stderr)


def long_log(n=500, err_at=200):
    lines = ["line %d ok" % i for i in range(n)]
    lines[err_at:err_at] = ["Traceback (most recent call last):", '  File "x.py", line 3, in t',
                            "    boom()", "ValueError: mid-log failure", ""]
    return lines


class Trimmer(unittest.TestCase):
    def trim(self, lines):
        t = tmpdir(self)
        log = t / "log.txt"
        log.write_text("\n".join(lines) + "\n")
        p = run([PY, str(TRIMMER), str(log)], REPO)
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stdout.splitlines(), str(log)

    def test_new_failure_patterns_and_old_log_cleanup(self):
        t = tmpdir(self)
        old, fresh, other = t / "ryz-trim.AAAAAA", t / "ryz-trim.BBBBBB", t / "unrelated.txt"
        for f in (old, fresh, other):
            f.write_text("x\n")
        os.utime(str(old), (1, 1))
        os.utime(str(other), (1, 1))
        log = t / "ryz-trim.CCCCCC"
        lines = ["ok %d" % i for i in range(400)]
        lines[50], lines[100], lines[150] = "error[E0425]: cannot find value", "npm ERR! missing", "fatal: bad ref"
        log.write_text("\n".join(lines) + "\n")
        p = run([PY, str(TRIMMER), str(log)], REPO)
        for s in ("error[E0425]", "npm ERR! missing", "fatal: bad ref"):
            self.assertIn(s, p.stdout)
        self.assertFalse(old.exists())
        self.assertTrue(fresh.exists() and other.exists() and log.exists())

    def test_short_output_untouched(self):
        lines = ["x %d" % i for i in range(150)] + []
        out, _ = self.trim(lines)
        self.assertEqual(out, lines)

    def test_long_output_keeps_traceback_and_tail(self):
        lines = long_log()
        out, log = self.trim(lines)
        self.assertIn(log, out[0])
        self.assertIn("505 lines", out[0])
        i = out.index("Traceback (most recent call last):")
        self.assertEqual(out[i + 3], "ValueError: mid-log failure")
        self.assertEqual(out[-100:], lines[-100:])
        self.assertLess(len(out), 120)

    def test_block_and_total_caps_are_reported(self):
        lines = ["ok %d" % i for i in range(2000)]
        for k in range(20):  # 20 failure blocks of 60 indented lines each, all before the tail
            at = 50 + k * 90
            lines[at:at + 61] = ["FAIL: block %d" % k] + ["  ctx %d" % m for m in range(60)]
        out, log = self.trim(lines)
        text = "\n".join(out)
        self.assertIn("block cut at 40 lines", text)
        self.assertIn("error excerpt cap (300 lines) reached", text)
        self.assertIn(log, text.split("error excerpt cap")[1])
        shown = sum(1 for l in out if l.startswith("FAIL: block"))
        listed = text.split("at lines ")[1].splitlines()[0].count(",") + 1
        self.assertEqual(shown + listed, 20)  # every block is shown or listed by line number


@unittest.skipUnless(SHELLS, "no POSIX shell")
class Wrapper(unittest.TestCase):
    def setUp(self):
        self.t = tmpdir(self)
        fake = self.t / "fake_runner.py"
        fake.write_text("import sys\nfor i in range(500):\n    print('line %d' % i)\n    if i == 250:\n"
                        "        print('Traceback (most recent call last):')\n        print('  File \"f\", line 1')\n"
                        "        print('AssertionError: planted')\n        print('')\nsys.exit(3)\n")
        self.cmd = "cd %s && %s %s" % (self.t, PY, fake)

    def run_shell(self, shell, script):
        return run([shell, "-c", script], REPO, extra_env={"TMPDIR": str(self.t)})

    def test_exit_code_error_log_and_cd(self):
        script = trim_output.wrap(self.cmd, str(TRIMMER)) + '\necho "rc=$? pwd=$(pwd)"'
        for shell in SHELLS:
            with self.subTest(shell):
                p = self.run_shell(shell, script)
                lines = p.stdout.splitlines()
                self.assertTrue(lines[0].startswith("[trim] full log: %s/ryz-trim." % self.t), p.stdout[:200])
                log = lines[0].split(": ", 1)[1]
                self.assertTrue(os.path.isfile(log))
                self.assertIn("AssertionError: planted", p.stdout)
                self.assertIn("line 499", p.stdout)
                self.assertNotIn("line 100\n", p.stdout)  # trimmed
                self.assertEqual(lines[-1], "rc=3 pwd=%s" % self.t)
                p = self.run_shell(shell, trim_output.wrap(self.cmd, str(TRIMMER)))
                self.assertEqual(p.returncode, 3)

    def test_cat_fallback_when_trimmer_missing(self):
        script = trim_output.wrap(self.cmd, str(self.t / "missing/trim-output"))
        for shell in SHELLS:
            with self.subTest(shell):
                p = self.run_shell(shell, script)
                self.assertEqual(p.returncode, 3)
                self.assertIn("line 100\n", p.stdout)  # untrimmed
                self.assertIn("AssertionError: planted", p.stdout)

    def test_trailing_comment_and_success(self):
        script = trim_output.wrap("cd %s && true # done" % self.t, str(TRIMMER))
        for shell in SHELLS:
            with self.subTest(shell):
                p = self.run_shell(shell, script)
                self.assertEqual(p.returncode, 0, p.stderr)


if __name__ == "__main__":
    unittest.main()
