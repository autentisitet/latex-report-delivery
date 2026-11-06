from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import ltx_deps


class LtxDepsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        self.tex = self.root / "main.tex"
        self.tex.write_text(r"\documentclass{article}\usepackage{alpha}\begin{document}x\end{document}", encoding="utf-8")

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def args(self, task: str, install: bool = False) -> argparse.Namespace:
        return argparse.Namespace(
            root=self.root,
            texfile=str(self.tex),
            skill="engineering-capstone-report",
            task=task,
            install=install,
        )

    def ledger(self) -> dict:
        return json.loads((self.root / ltx_deps.LEDGER_NAME).read_text(encoding="utf-8"))

    @mock.patch.object(ltx_deps, "resolve_package", return_value=(True, "/tex/alpha.sty"))
    def test_same_file_is_separated_by_explicit_task_id(self, _resolve: mock.Mock) -> None:
        self.assertEqual(ltx_deps.do_ensure(self.args("task-a")), 0)
        self.assertEqual(ltx_deps.do_ensure(self.args("task-b")), 0)
        entries = self.ledger()["entries"]
        self.assertEqual({entry["task_id"] for entry in entries}, {"task-a", "task-b"})
        self.assertTrue(all(entry["texfile"] == "main.tex" for entry in entries))

    def test_concurrent_tasks_do_not_lose_each_others_records(self) -> None:
        package = {"alpha": {"status": "present", "resolved_by": "/tex/alpha.sty"}}
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(
                    ltx_deps.record_entry,
                    self.root,
                    task,
                    "engineering-capstone-report",
                    self.tex,
                    {name: dict(info) for name, info in package.items()},
                )
                for task in ("task-a", "task-b")
            ]
            for future in futures:
                future.result()
        entries = self.ledger()["entries"]
        self.assertEqual({entry["task_id"] for entry in entries}, {"task-a", "task-b"})

    @mock.patch.object(ltx_deps, "resolve_package", return_value=(True, "/tex/alpha.sty"))
    def test_same_task_upserts_instead_of_appending(self, _resolve: mock.Mock) -> None:
        self.assertEqual(ltx_deps.do_ensure(self.args("task-a")), 0)
        self.tex.write_text(r"\usepackage{alpha}\usepackage{beta}", encoding="utf-8")
        self.assertEqual(ltx_deps.do_ensure(self.args("task-a")), 0)
        entries = self.ledger()["entries"]
        self.assertEqual(len(entries), 1)
        self.assertEqual(set(entries[0]["packages"]), {"alpha", "beta"})

    @mock.patch.object(ltx_deps, "resolve_package", return_value=(False, "not found"))
    def test_existing_success_record_never_skips_current_verification(self, resolve: mock.Mock) -> None:
        stale = ltx_deps.empty_ledger()
        stale["entries"].append(
            {
                "task_id": "task-a",
                "skill": "engineering-capstone-report",
                "texfile": "main.tex",
                "packages": {"alpha": {"status": "present"}},
            }
        )
        ltx_deps.save_ledger(self.root, stale)
        self.assertEqual(ltx_deps.do_ensure(self.args("task-a")), 1)
        self.assertGreater(resolve.call_count, 0)
        self.assertEqual(self.ledger()["entries"][0]["packages"]["alpha"]["status"], "missing")

    @mock.patch.object(ltx_deps, "install_package", return_value=(True, "apt-get install tex-alpha"))
    @mock.patch.object(ltx_deps, "resolve_package")
    def test_install_provenance_survives_later_checks(
        self, resolve: mock.Mock, _install: mock.Mock
    ) -> None:
        resolve.side_effect = [(False, "not found"), (True, "/tex/alpha.sty")]
        self.assertEqual(ltx_deps.do_ensure(self.args("task-a", install=True)), 0)
        resolve.side_effect = None
        resolve.return_value = (True, "/tex/alpha.sty")
        self.assertEqual(ltx_deps.do_ensure(self.args("task-a")), 0)
        info = self.ledger()["entries"][0]["packages"]["alpha"]
        self.assertTrue(info["installed_by_task"])
        self.assertIn("installed_at", info)

    def test_ensure_requires_task_identifier(self) -> None:
        parser = ltx_deps.build_parser()
        with self.assertRaises(SystemExit):
            parser.parse_args(["ensure", "skill", str(self.tex)])

    def test_ensure_rejects_empty_task_identifier(self) -> None:
        with self.assertRaises(SystemExit):
            ltx_deps.do_ensure(self.args("   "))


if __name__ == "__main__":
    unittest.main()
