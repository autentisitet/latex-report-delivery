from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
SDL = REPO_ROOT / "scripts" / "ltx_deps.py"


class LtxDepsCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        self.project = self.root / "project"
        self.bin_dir = self.root / "bin"
        self.project.mkdir()
        self.bin_dir.mkdir()
        self.tex = self.project / "main.tex"
        self.tex.write_text(
            "\\documentclass{article}\n\\usepackage{alpha,beta}\n",
            encoding="utf-8",
        )
        self.available = self.root / "available.txt"
        self.available.write_text("alpha\nbeta\n", encoding="utf-8")
        fake = self.bin_dir / "kpsewhich"
        fake.write_text(
            "#!/usr/bin/env python3\n"
            "import os, pathlib, sys\n"
            "available = set(pathlib.Path(os.environ['FAKE_KPSE_PACKAGES']).read_text().split())\n"
            "name = pathlib.Path(sys.argv[1]).stem\n"
            "if name in available:\n"
            "    print('/fake/texmf/' + sys.argv[1])\n"
            "    raise SystemExit(0)\n"
            "raise SystemExit(1)\n",
            encoding="utf-8",
        )
        fake.chmod(0o755)
        self.env = os.environ.copy()
        self.env["PATH"] = f"{self.bin_dir}{os.pathsep}{self.env.get('PATH', '')}"
        self.env["FAKE_KPSE_PACKAGES"] = str(self.available)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def run_sdl(self, task: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(SDL),
                "--root",
                str(self.project),
                "ensure",
                "engineering-capstone-report",
                str(self.tex),
                "--task",
                task,
            ],
            env=self.env,
            text=True,
            capture_output=True,
            check=False,
        )

    def ledger(self) -> dict:
        return json.loads(
            (self.project / ".ltx-deps.json").read_text(encoding="utf-8")
        )

    def test_cli_preserves_two_tasks_for_same_file(self) -> None:
        first = self.run_sdl("cli-a")
        second = self.run_sdl("cli-b")
        self.assertEqual(first.returncode, 0, first.stderr + first.stdout)
        self.assertEqual(second.returncode, 0, second.stderr + second.stdout)
        entries = self.ledger()["entries"]
        self.assertEqual({entry["task_id"] for entry in entries}, {"cli-a", "cli-b"})
        self.assertTrue(all(entry["texfile"] == "main.tex" for entry in entries))

    def test_cli_rechecks_environment_instead_of_trusting_ledger(self) -> None:
        first = self.run_sdl("cli-a")
        self.assertEqual(first.returncode, 0, first.stderr + first.stdout)
        self.available.write_text("alpha\n", encoding="utf-8")
        second = self.run_sdl("cli-a")
        self.assertEqual(second.returncode, 1)
        self.assertIn("beta", second.stdout + second.stderr)
        packages = self.ledger()["entries"][0]["packages"]
        self.assertEqual(packages["alpha"]["status"], "present")
        self.assertEqual(packages["beta"]["status"], "missing")

    def test_cli_status_filters_by_task(self) -> None:
        self.assertEqual(self.run_sdl("cli-a").returncode, 0)
        self.assertEqual(self.run_sdl("cli-b").returncode, 0)
        result = subprocess.run(
            [
                sys.executable,
                str(SDL),
                "--root",
                str(self.project),
                "status",
                "--task",
                "cli-b",
            ],
            env=self.env,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("cli-b", result.stdout)
        self.assertNotIn("cli-a", result.stdout)


if __name__ == "__main__":
    unittest.main()
