from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
EVAL_FILE = ROOT / "evals" / "skill-routing.json"
SKILLS = {
    "engineering-capstone-report",
    "engineering-research-report",
    "startup-funding-application",
}
CATEGORIES = {"direct", "indirect", "embedded", "boundary"}
MIN_CASES_PER_SKILL = 2
MIN_BOUNDARY_PER_SKILL = 1


class SkillEvalFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(EVAL_FILE.read_text(encoding="utf-8"))

    @classmethod
    def skill_text(cls, skill: str) -> str:
        return (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")

    def test_fixture_schema_and_unique_ids(self) -> None:
        self.assertEqual(self.data["schema_version"], 2)
        cases = self.data["cases"]
        self.assertGreaterEqual(len(cases), 6)
        ids = [case["id"] for case in cases]
        self.assertEqual(len(ids), len(set(ids)))
        for case in cases:
            self.assertIn(case["expected_skill"], SKILLS)
            self.assertIn(case["category"], CATEGORIES)
            self.assertIsInstance(case["should_trigger"], bool)
            self.assertTrue(case["prompt"].strip())
            prioritize = case["must_prioritize"]
            reframe_as = case["must_not_reframe_as"]
            self.assertIsInstance(prioritize, list)
            self.assertGreaterEqual(len(prioritize), 3)
            self.assertTrue(all(isinstance(item, str) and item for item in prioritize))
            self.assertIsInstance(reframe_as, list)
            self.assertTrue(reframe_as)
            self.assertTrue(all(isinstance(item, str) and item for item in reframe_as))

    def test_each_skill_has_direct_and_boundary_cases(self) -> None:
        counts = {skill: 0 for skill in SKILLS}
        boundary_counts = {skill: 0 for skill in SKILLS}
        for case in self.data["cases"]:
            skill = case["expected_skill"]
            counts[skill] += 1
            if case["category"] == "boundary":
                boundary_counts[skill] += 1
        self.assertTrue(
            all(count >= MIN_CASES_PER_SKILL for count in counts.values()), counts
        )
        self.assertTrue(
            all(count >= MIN_BOUNDARY_PER_SKILL for count in boundary_counts.values()),
            boundary_counts,
        )

    def test_priorities_and_guardrails_are_grounded_in_skill(self) -> None:
        for case in self.data["cases"]:
            skill = case["expected_skill"]
            text = self.skill_text(skill)
            for phrase in case["must_prioritize"]:
                self.assertIn(
                    phrase,
                    text,
                    f"{case['id']}: must_prioritize phrase not in {skill}: {phrase!r}",
                )
            for phrase in case["must_not_reframe_as"]:
                self.assertIn(
                    phrase,
                    text,
                    f"{case['id']}: must_not_reframe_as phrase not in {skill}: {phrase!r}",
                )

    def test_referenced_skill_packages_exist(self) -> None:
        for skill in SKILLS:
            self.assertTrue((ROOT / "skills" / skill / "SKILL.md").is_file())
            self.assertTrue((ROOT / "skills" / skill / "agents" / "openai.yaml").is_file())


if __name__ == "__main__":
    unittest.main()
