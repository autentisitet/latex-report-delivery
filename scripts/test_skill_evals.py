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


class SkillEvalFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(EVAL_FILE.read_text(encoding="utf-8"))

    def test_fixture_schema_and_unique_ids(self) -> None:
        self.assertEqual(self.data["schema_version"], 1)
        cases = self.data["cases"]
        self.assertGreaterEqual(len(cases), 6)
        ids = [case["id"] for case in cases]
        self.assertEqual(len(ids), len(set(ids)))
        for case in cases:
            self.assertIn(case["expected_skill"], SKILLS)
            self.assertTrue(case["prompt"].strip())
            self.assertGreaterEqual(len(case["must_prioritize"]), 3)
            self.assertTrue(case["must_not_reframe_as"])

    def test_each_skill_has_direct_and_boundary_cases(self) -> None:
        counts = {skill: 0 for skill in SKILLS}
        boundary_counts = {skill: 0 for skill in SKILLS}
        for case in self.data["cases"]:
            skill = case["expected_skill"]
            counts[skill] += 1
            if "not-" in case["id"] or "with-" in case["id"]:
                boundary_counts[skill] += 1
        self.assertTrue(all(count >= 2 for count in counts.values()), counts)
        self.assertTrue(all(count >= 1 for count in boundary_counts.values()), boundary_counts)

    def test_referenced_skill_packages_exist(self) -> None:
        for skill in SKILLS:
            self.assertTrue((ROOT / "skills" / skill / "SKILL.md").is_file())
            self.assertTrue((ROOT / "skills" / skill / "agents" / "openai.yaml").is_file())


if __name__ == "__main__":
    unittest.main()
