#!/usr/bin/env python3
"""Exercise SDL against the current machine's real kpsewhich installation."""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

from scripts import ltx_deps


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("texfile", type=Path)
    parser.add_argument("--skill", default="engineering-capstone-report")
    parser.add_argument("--task-prefix", default="integration")
    args = parser.parse_args()

    texfile = args.texfile.resolve()
    with tempfile.TemporaryDirectory(prefix="ltx-deps-integration-") as temporary:
        root = Path(temporary)
        for suffix in ("a", "b"):
            task = f"{args.task_prefix}-{suffix}"
            namespace = argparse.Namespace(
                root=root,
                texfile=str(texfile),
                skill=args.skill,
                task=task,
                install=False,
            )
            result = ltx_deps.do_ensure(namespace)
            if result != 0:
                raise SystemExit(f"SDL integration check failed for {task}")

        ledger = json.loads((root / ltx_deps.LEDGER_NAME).read_text(encoding="utf-8"))
        entries = ledger["entries"]
        expected_tasks = {f"{args.task_prefix}-a", f"{args.task_prefix}-b"}
        actual_tasks = {entry["task_id"] for entry in entries}
        if actual_tasks != expected_tasks:
            raise SystemExit(f"task isolation failed: {actual_tasks!r} != {expected_tasks!r}")
        for entry in entries:
            for package, info in entry["packages"].items():
                if info["status"] not in {"present", "installed"}:
                    raise SystemExit(
                        f"package did not resolve for {entry['task_id']}: {package}={info}"
                    )
        print(f"[OK] real SDL check preserved tasks: {', '.join(sorted(actual_tasks))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
