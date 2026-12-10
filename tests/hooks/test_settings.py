""".claude/settings.json of the checkout under test: guard wiring, lockout-safe new hooks, permissions.deny (ADR-0010)."""
import json
import unittest

from ryz_testutil import REPO, run, tmpdir

SETTINGS = json.loads((REPO / ".claude/settings.json").read_text())
MAIN = "$HOME/Projects/Ryzentosh/.claude/hooks/"


def commands(event):
    return [h for group in SETTINGS["hooks"].get(event, []) for h in group["hooks"]]


class Settings(unittest.TestCase):
    def test_guards_point_at_main_checkout_unwrapped(self):
        # A branch must not weaken the guard it runs under: guards stay on the main-checkout path and fail closed.
        pre = SETTINGS["hooks"]["PreToolUse"]
        guard = [g for g in pre if any("guard_paths.py" in h["command"] for h in g["hooks"])]
        self.assertEqual(len(guard), 1)
        self.assertEqual(guard[0]["matcher"], "Bash|Write|Edit|MultiEdit|NotebookEdit")
        for h in commands("PreToolUse"):
            if "guard_" in h["command"]:
                self.assertEqual(h["command"].split()[0], "/usr/bin/python3")
                self.assertIn(MAIN, h["command"])
                self.assertNotIn("[ -f", h["command"])

    def test_new_hooks_are_lockout_safe(self):
        # A missing script makes python3 exit 2, which would block every PreToolUse call; new hooks are wrapped so a
        # checkout without the script (main before merge) exits 0. With the script present, the wrapper runs it.
        wrapped = [h["command"] for ev in SETTINGS["hooks"] for h in commands(ev)
                   if any(n in h["command"] for n in self.NEW_HOOKS)]
        self.assertEqual(len(wrapped), len(self.NEW_HOOKS))
        for cmd in wrapped:
            with self.subTest(cmd):
                self.assertTrue(cmd.startswith("/bin/sh -c '"))
                self.assertIn('[ -f "$f" ] || exit 0;', cmd)
                home = tmpdir(self)
                p = run(["/bin/sh", "-c", cmd], REPO, extra_env={"HOME": str(home)}, inp="{}")
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertEqual(p.stdout, "")
                hooks = home / "Projects/Ryzentosh/.claude/hooks"
                hooks.mkdir(parents=True)
                name = [n for n in self.NEW_HOOKS if n in cmd][0]
                (hooks / name).write_text("import sys\nprint('ran')\nsys.exit(0)\n")
                p = run(["/bin/sh", "-c", cmd], REPO, extra_env={"HOME": str(home)}, inp="{}")
                self.assertEqual((p.returncode, p.stdout.strip()), (0, "ran"), p.stderr)

    NEW_HOOKS = ("tester_gate.py", "trim_output.py")

    def test_guard_secrets_unfiltered(self):
        # ADR-0010 4d: an `if` filter (Bash(git *), Bash(gh *)) missed /usr/bin/git, `env X=1 git` and `bash -c 'git'`,
        # which guard_secrets.py itself scans. One unfiltered entry; the script filters internally.
        secrets = [h for h in commands("PreToolUse") if "guard_secrets.py" in h["command"]]
        self.assertEqual(len(secrets), 1)
        self.assertNotIn("if", secrets[0])

    def test_deny_rules(self):
        deny = SETTINGS["permissions"]["deny"]
        for rule in ("Edit(//Volumes/EFI/**)", "Edit(//Volumes/BIOS/**)", "Edit(//System/**)", "Edit(//Library/**)",
                     "Edit(//Volumes/NO NAME/EFI/**)", "Edit(//boot/EFI/**)", "Edit(//boot/limine*)",
                     "Edit(//run/media/*/BIOS/**)"):
            self.assertIn(rule, deny)
        self.assertFalse([r for r in deny if r.startswith("Read(")], "no Read denies (ADR-0010)")
        # The bridge mailbox on the internal ESP stays writable: never deny the whole ESP root.
        for root in ("//Volumes/NO NAME", "//boot", "//efi"):
            self.assertNotIn("Edit(%s/**)" % root, deny)


if __name__ == "__main__":
    unittest.main()
