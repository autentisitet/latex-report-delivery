#!/usr/bin/env python3
"""Validate Codex skills in this repository.

Exit code 0 means every skill under skills/ passes the checks below. This does
not prove the skill makes good decisions; it only proves the skill will not be
rejected for syntax, encoding, truncation, or directive-like text.

Checks per skill:
- SKILL.md is UTF-8 and has parseable frontmatter.
- frontmatter `name` and `description` match Codex constraints.
- description and openai.yaml UI strings contain no `!` (avoids YAML tag and
  directive misreads).
- body has no unfinished TODO placeholders and no line starting with `!`.
- body stays under the truncation limit.
- agents/openai.yaml is UTF-8, parseable YAML, with quoted strings and a
  short_description length between 25 and 64 characters.
"""

from __future__ import annotations

import argparse
import re
import sys
import tempfile
import shutil
from pathlib import Path

import yaml

MAX_NAME_LEN = 64
MAX_DESCRIPTION_LEN = 1024
MAX_BODY_CHARS = 16000
SHORT_DESC_MIN = 25
SHORT_DESC_MAX = 64
ALLOWED_FRONTMATTER = {"name", "description", "license", "allowed-tools", "metadata"}
ALLOWED_OPENAI_TOP = {"interface", "dependencies", "policy"}


class SkillError(Exception):
    """A skill fails one of the structural checks."""


def read_utf8(path: Path) -> str:
    raw = path.read_bytes()
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SkillError(f"{path}: not valid UTF-8 ({exc})") from exc


def parse_frontmatter(text: str, path: Path) -> tuple[dict, int]:
    if not text.startswith("---"):
        raise SkillError(f"{path.name}: missing YAML frontmatter")
    match = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.DOTALL)
    if not match:
        raise SkillError(f"{path.name}: invalid frontmatter delimiter")
    try:
        data = yaml.safe_load(match.group(1))
    except yaml.YAMLError as exc:
        raise SkillError(f"{path.name}: invalid YAML frontmatter: {exc}") from exc
    if not isinstance(data, dict):
        raise SkillError(f"{path.name}: frontmatter must be a mapping")
    return data, match.end()


def check_no_bang(value: str, label: str) -> None:
    if "!" in value:
        raise SkillError(
            f"{label} contains '!': {value[:80]!r}; remove or reword it"
        )


def validate_skill_md(skill_dir: Path) -> None:
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        raise SkillError(f"{skill_dir.name}: SKILL.md not found")

    text = read_utf8(skill_md)
    frontmatter, body_start = parse_frontmatter(text, skill_md)

    unexpected = set(frontmatter) - ALLOWED_FRONTMATTER
    if unexpected:
        raise SkillError(
            f"{skill_dir.name}: unexpected frontmatter key(s): {sorted(unexpected)}"
        )

    if "name" not in frontmatter:
        raise SkillError(f"{skill_dir.name}: frontmatter missing 'name'")
    if "description" not in frontmatter:
        raise SkillError(f"{skill_dir.name}: frontmatter missing 'description'")

    name = frontmatter["name"]
    if not isinstance(name, str):
        raise SkillError(f"{skill_dir.name}: name must be a string")
    name = name.strip()
    if not name:
        raise SkillError(f"{skill_dir.name}: name must not be empty")
    if not re.fullmatch(r"[a-z0-9-]+", name):
        raise SkillError(
            f"{skill_dir.name}: name {name!r} must be lowercase letters, digits and hyphens"
        )
    if name.startswith("-") or name.endswith("-") or "--" in name:
        raise SkillError(f"{skill_dir.name}: name {name!r} has invalid hyphen placement")
    if len(name) > MAX_NAME_LEN:
        raise SkillError(
            f"{skill_dir.name}: name is {len(name)} chars, max {MAX_NAME_LEN}"
        )
    if skill_dir.name != name:
        raise SkillError(
            f"{skill_dir.name}: directory name must equal frontmatter name {name!r}"
        )

    description = frontmatter["description"]
    if not isinstance(description, str):
        raise SkillError(f"{skill_dir.name}: description must be a string")
    description = description.strip()
    if not description:
        raise SkillError(f"{skill_dir.name}: description must not be empty")
    if description.startswith("[TODO:"):
        raise SkillError(f"{skill_dir.name}: description has unfinished TODO")
    if len(description) > MAX_DESCRIPTION_LEN:
        raise SkillError(
            f"{skill_dir.name}: description is {len(description)} chars, "
            f"max {MAX_DESCRIPTION_LEN}"
        )
    if "<" in description or ">" in description:
        raise SkillError(f"{skill_dir.name}: description must not contain angle brackets")
    check_no_bang(description, f"{skill_dir.name} description")

    body = text[body_start:]
    if len(body) > MAX_BODY_CHARS:
        raise SkillError(
            f"{skill_dir.name}: body is {len(body)} chars, max {MAX_BODY_CHARS} "
            "(truncation risk)"
        )

    fence_marker: str | None = None
    fence_length = 0
    for lineno, line in enumerate(body.splitlines(), 1):
        fence = re.match(
            r"^[ \t]*(?:(?:[-+*]|\d+[.)])[ \t]+)?(`{3,}|~{3,})(.*)$", line
        )
        if fence:
            marker = fence.group(1)
            if fence_marker is None:
                fence_marker = marker[0]
                fence_length = len(marker)
            elif (
                marker[0] == fence_marker
                and len(marker) >= fence_length
                and not fence.group(2).strip()
            ):
                fence_marker = None
                fence_length = 0
            continue

        stripped = line.lstrip()
        if fence_marker is None:
            if re.fullmatch(r"[ ]{0,3}\[TODO:[^\n]*\][ \t]*", stripped):
                raise SkillError(
                    f"{skill_dir.name}: unfinished TODO in body (line {lineno})"
                )
            if stripped.startswith("!"):
                raise SkillError(
                    f"{skill_dir.name}: body line {lineno} starts with '!'; "
                    "reword so it cannot be misread as a directive"
                )

    if fence_marker is not None:
        raise SkillError(f"{skill_dir.name}: unclosed fenced code block")


def validate_openai_yaml(skill_dir: Path, name: str) -> None:
    path = skill_dir / "agents" / "openai.yaml"
    if not path.exists():
        return

    text = read_utf8(path)
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise SkillError(f"{path}: invalid YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise SkillError(f"{path}: must be a mapping")

    unexpected = set(data) - ALLOWED_OPENAI_TOP
    if unexpected:
        raise SkillError(f"{path}: unexpected top-level key(s): {sorted(unexpected)}")

    interface = data.get("interface")
    if interface is None:
        raise SkillError(f"{path}: missing 'interface'")
    if not isinstance(interface, dict):
        raise SkillError(f"{path}: 'interface' must be a mapping")

    for field in ("display_name", "short_description", "default_prompt"):
        if field not in interface:
            raise SkillError(f"{path}: interface missing '{field}'")
        value = interface[field]
        if not isinstance(value, str):
            raise SkillError(f"{path}: interface.{field} must be a string")
        check_no_bang(value, f"{path} interface.{field}")

    short = interface["short_description"].strip()
    if not (SHORT_DESC_MIN <= len(short) <= SHORT_DESC_MAX):
        raise SkillError(
            f"{path}: short_description length {len(short)} not in "
            f"[{SHORT_DESC_MIN}, {SHORT_DESC_MAX}]"
        )

    default_prompt = interface["default_prompt"]
    if f"${name}" not in default_prompt:
        raise SkillError(f"{path}: default_prompt must mention ${name}")


def check_skill(skill_dir: Path) -> None:
    validate_skill_md(skill_dir)
    skill_md = skill_dir / "SKILL.md"
    name: str | None = None
    if skill_md.exists():
        text = read_utf8(skill_md)
        frontmatter, _ = parse_frontmatter(text, skill_md)
        name = frontmatter.get("name")
    if name:
        validate_openai_yaml(skill_dir, name)


def discover_skills(root: Path) -> list[Path]:
    skills_root = root / "skills"
    if not skills_root.is_dir():
        return []
    return sorted(
        p for p in skills_root.iterdir() if p.is_dir() and (p / "SKILL.md").exists()
    )


def _write_skill(base: Path, name: str, skill_md: str, openai_yaml: str | None = None) -> Path:
    skill_dir = base / name
    (skill_dir / "agents").mkdir(parents=True, exist_ok=True)
    (skill_dir / "SKILL.md").write_text(skill_md, encoding="utf-8")
    if openai_yaml is not None:
        (skill_dir / "agents" / "openai.yaml").write_text(openai_yaml, encoding="utf-8")
    return skill_dir


def run_self_tests() -> int:
    base = Path(tempfile.mkdtemp(prefix="validate-skills-"))
    failures = 0
    try:
        good_md = (
            "---\n"
            "name: good-skill\n"
            "description: Does something useful without any bang.\n"
            "---\n"
            "# Good Skill\n\nBody text.\n"
        )
        good_yaml = (
            'interface:\n'
            '  display_name: "Good Skill"\n'
            '  short_description: "Help with good skill tasks and workflows"\n'
            '  default_prompt: "Use $good-skill to do the thing."\n'
        )
        ok_dir = _write_skill(base, "good-skill", good_md, good_yaml)
        try:
            check_skill(ok_dir)
        except SkillError as exc:
            failures += 1
            print(f"self-test good-skill failed unexpectedly: {exc}", file=sys.stderr)

        cases = [
            (
                "bad-bang-desc",
                "---\nname: bad-bang-desc\ndescription: Something with a bang! now.\n---\n# x\n",
                None,
                "description contains '!'",
            ),
            (
                "bad-name",
                "---\nname: Bad_Name\ndescription: Fine description here.\n---\n# x\n",
                None,
                "must be lowercase",
            ),
            (
                "bad-body-bang",
                "---\nname: bad-body-bang\ndescription: Fine description here.\n---\n# x\n\n! directive line\n",
                None,
                "starts with '!'",
            ),
            (
                "bad-short-desc",
                "---\nname: bad-short-desc\ndescription: Fine description here.\n---\n# x\n",
                'interface:\n  display_name: "X"\n  short_description: "too short"\n  default_prompt: "Use $bad-short-desc now."\n',
                "short_description length",
            ),
        ]
        for name, md, yml, expected in cases:
            skill_dir = _write_skill(base, name, md, yml)
            try:
                check_skill(skill_dir)
                failures += 1
                print(f"self-test {name} did not fail as expected", file=sys.stderr)
            except SkillError as exc:
                if expected not in str(exc):
                    failures += 1
                    print(
                        f"self-test {name} failed with unexpected message: {exc}",
                        file=sys.stderr,
                    )
    finally:
        shutil.rmtree(base, ignore_errors=True)

    if failures:
        print(f"self-test: {failures} failure(s)", file=sys.stderr)
        return 1
    print("self-test: all checks passed")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="repository root (default: parent directory of this script)",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="run built-in fixtures and exit",
    )
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_tests()

    root = (args.root or Path(__file__).resolve().parent.parent).resolve()
    skills = discover_skills(root)
    if not skills:
        print(f"No skills found under {root / 'skills'}")
        return 1

    failures = 0
    for skill_dir in skills:
        try:
            check_skill(skill_dir)
            print(f"[OK] {skill_dir.name}")
        except SkillError as exc:
            failures += 1
            print(f"[FAIL] {skill_dir.name}: {exc}", file=sys.stderr)

    if failures:
        print(f"{failures} skill(s) failed validation", file=sys.stderr)
        return 1
    print(f"Validated {len(skills)} skill(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
