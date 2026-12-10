"""Context-budget limits for the always-loaded docs and the skillOverrides values. Stdlib only."""
import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SKILL_OVERRIDE_VALUES = {"on", "name-only", "user-invocable-only", "off"}
KEEP_FULL = ("ryzentosh", "code-review", "artifact-design", "ipsw", "reverse-engineer-anything")


def line_count(path):
    return len(path.read_text(encoding="utf-8").splitlines())


class DocLimits(unittest.TestCase):
    def test_claude_md_under_200_lines(self):
        self.assertLess(line_count(REPO / "CLAUDE.md"), 200)

    def test_skill_md_under_500_lines(self):
        self.assertLess(line_count(REPO / ".agents/skills/ryzentosh/SKILL.md"), 500)


class Settings(unittest.TestCase):
    def setUp(self):
        self.settings = json.loads((REPO / ".claude/settings.json").read_text(encoding="utf-8"))

    def test_skill_overrides_values_are_documented(self):
        self.assertIn("skillOverrides", self.settings)
        overrides = self.settings["skillOverrides"]
        self.assertIsInstance(overrides, dict)
        for name, value in overrides.items():
            self.assertIn(value, SKILL_OVERRIDE_VALUES, "skillOverrides[%r]" % name)

    def test_ryzentosh_skills_stay_loaded(self):
        overrides = self.settings["skillOverrides"]
        for name in KEEP_FULL:
            self.assertIn(overrides.get(name, "on"), ("on", "user-invocable-only"), name)


if __name__ == "__main__":
    unittest.main()
