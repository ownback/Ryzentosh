"""Context-budget limits for the always-loaded docs and the skillOverrides values. Stdlib only."""
import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SKILL_OVERRIDE_VALUES = {"on", "name-only", "user-invocable-only", "off"}


def line_count(path):
    return len(path.read_text(encoding="utf-8").splitlines())


class DocLimits(unittest.TestCase):
    def test_claude_md_at_most_200_lines(self):
        self.assertLessEqual(line_count(REPO / "CLAUDE.md"), 200)

    def test_skill_md_at_most_500_lines(self):
        self.assertLessEqual(line_count(REPO / ".agents/skills/ryzentosh/SKILL.md"), 500)


class Settings(unittest.TestCase):
    def setUp(self):
        self.settings = json.loads((REPO / ".claude/settings.json").read_text(encoding="utf-8"))

    def test_skill_overrides_values_are_documented(self):
        overrides = self.settings.get("skillOverrides", {})
        self.assertIsInstance(overrides, dict)
        for name, value in overrides.items():
            self.assertIn(value, SKILL_OVERRIDE_VALUES, "skillOverrides[%r]" % name)


if __name__ == "__main__":
    unittest.main()
