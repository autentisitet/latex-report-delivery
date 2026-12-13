from __future__ import annotations

import unittest

from scripts.validate_skill_evals import main as validate_main


class SkillEvalDatasetTests(unittest.TestCase):
    def test_train_and_validation_datasets_pass_validation(self) -> None:
        self.assertEqual(validate_main([]), 0)


if __name__ == "__main__":
    unittest.main()
