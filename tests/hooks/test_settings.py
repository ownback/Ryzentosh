""".claude/settings.json of the checkout under test: guard wiring, lockout-safe new hooks, permissions.deny (ADR-0009)."""
import json
import unittest

from ryz_testutil import REPO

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

    def test_guard_secrets_if_filters(self):
        # Bash(git *) keeps `git -C <dir> commit` coverage (guard_secrets.py filters internally); never Bash(git commit *).
        secrets = [h for h in commands("PreToolUse") if "guard_secrets.py" in h["command"]]
        self.assertEqual(sorted(h.get("if") for h in secrets), ["Bash(gh *)", "Bash(git *)"])

    def test_deny_rules(self):
        deny = SETTINGS["permissions"]["deny"]
        for rule in ("Edit(//Volumes/EFI/**)", "Edit(//Volumes/BIOS/**)", "Edit(//System/**)", "Edit(//Library/**)",
                     "Edit(//Volumes/NO NAME/EFI/**)", "Edit(//boot/EFI/**)", "Edit(//boot/limine*)",
                     "Edit(//run/media/*/BIOS/**)"):
            self.assertIn(rule, deny)
        self.assertFalse([r for r in deny if r.startswith("Read(")], "no Read denies (ADR-0009)")
        # The bridge mailbox on the internal ESP stays writable: never deny the whole ESP root.
        for root in ("//Volumes/NO NAME", "//boot", "//efi"):
            self.assertNotIn("Edit(%s/**)" % root, deny)


if __name__ == "__main__":
    unittest.main()
