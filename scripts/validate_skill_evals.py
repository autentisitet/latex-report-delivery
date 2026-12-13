#!/usr/bin/env python3
"""Validate the fixed train/validation routing eval datasets for repository skills."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
DEFAULT_FILES = (
    ROOT / "evals" / "train_queries.json",
    ROOT / "evals" / "validation_queries.json",
)
SPLITS = {"train", "validation"}
CATEGORIES = {"direct", "indirect", "embedded", "boundary"}
MIN_PER_LABEL = 8
SECRET_RE = re.compile(
    r"(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{16,}|"
    r"(?:api[_-]?key|token|password|authorization)\s*[:=]\s*[^ <$\n]{8,})",
    re.IGNORECASE,
)


def main(argv: list[str] | None = None) -> int:
    """Validate train/validation routing datasets and print a summary.

    中文：校验 train/validation 路由数据集的 schema、标签覆盖、划分比例与凭据模式，并返回退出码。
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", type=Path, default=list(DEFAULT_FILES))
    parser.add_argument("--json", action="store_true", help="write the summary as JSON")
    args = parser.parse_args(argv)

    skills = {path.name for path in SKILLS_DIR.iterdir() if (path / "SKILL.md").is_file()}
    errors: list[str] = []
    ids: set[str] = set()
    prompts: set[str] = set()
    counts: dict[str, dict[bool, int]] = defaultdict(lambda: defaultdict(int))
    split_counts: dict[str, dict[str, dict[bool, int]]] = defaultdict(
        lambda: defaultdict(lambda: defaultdict(int))
    )
    total = 0

    for path in args.files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"{path}: cannot read JSON -> {exc}")
            continue
        if not isinstance(data, dict):
            errors.append(f"{path}: top-level value must be an object")
            continue
        split = data.get("split")
        queries = data.get("queries")
        if split not in SPLITS:
            errors.append(f"{path}: split must be train or validation")
        if not isinstance(queries, list):
            errors.append(f"{path}: queries must be an array")
            continue
        for index, case in enumerate(queries, start=1):
            location = f"{path}:{index}"
            if not isinstance(case, dict):
                errors.append(f"{location}: query must be an object")
                continue
            case_id = case.get("id")
            skill = case.get("skill")
            query = case.get("query")
            label = case.get("should_trigger")
            category = case.get("category")
            if not isinstance(case_id, str) or not case_id:
                errors.append(f"{location}: missing id")
            elif case_id in ids:
                errors.append(f"{location}: duplicate id -> {case_id}")
            else:
                ids.add(case_id)
            if skill not in skills:
                errors.append(f"{location}: unknown skill -> {skill}")
                continue
            if category not in CATEGORIES:
                errors.append(f"{location}: category must be one of {', '.join(sorted(CATEGORIES))}")
            if not isinstance(query, str) or not query.strip():
                errors.append(f"{location}: query must not be empty")
                continue
            normalized = " ".join(query.casefold().split())
            if normalized in prompts:
                errors.append(f"{location}: query duplicates another case")
            prompts.add(normalized)
            if SECRET_RE.search(query):
                errors.append(f"{location}: query appears to contain a real credential")
            if not isinstance(label, bool):
                errors.append(f"{location}: should_trigger must be boolean")
                continue
            counts[skill][label] += 1
            split_counts[split][skill][label] += 1
            total += 1

    for skill in sorted(skills):
        for label in (True, False):
            found = counts[skill][label]
            if found < MIN_PER_LABEL:
                errors.append(
                    f"{skill}: should_trigger={str(label).lower()} requires at least "
                    f"{MIN_PER_LABEL} cases; found {found}"
                )
            for split in SPLITS:
                if split_counts[split][skill][label] == 0:
                    errors.append(
                        f"{skill}: {split} lacks should_trigger={str(label).lower()} cases"
                    )

    train_total = sum(sum(labels.values()) for labels in split_counts["train"].values())
    ratio = train_total / total if total else 0
    if total and not 0.55 <= ratio <= 0.65:
        errors.append(f"train ratio must be 55%-65%; found {ratio:.1%}")

    summary = {
        "ok": not errors,
        "queries": total,
        "skills": len(skills),
        "train_ratio": round(ratio, 4),
        "errors": errors,
    }
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    elif errors:
        for error in errors:
            print(f"- {error}", file=sys.stderr)
    else:
        print(f"Validated {total} routing evals across {len(skills)} skills; train ratio {ratio:.1%}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
