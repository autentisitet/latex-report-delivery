#!/usr/bin/env python3
"""Record and verify LaTeX dependencies for one explicit task.

The local ledger lives at ``.ltx-deps.json`` in the repository root. It is an
execution audit, not a package-resolution cache: every ``ensure`` invocation
checks the current machine again before updating the task entry.

Commands:
  scan TEXFILE                         list transitive package requirements
  verify SKILL TEXFILE                 verify packages on the current machine
  ensure SKILL TEXFILE --task TASK     verify, optionally install, then record
  status [SKILL] [--task TASK]         print matching ledger entries
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

LEDGER_NAME = ".ltx-deps.json"
LEDGER_VERSION = 2
LOCK_SUFFIX = ".lock"
LOCK_TIMEOUT_SECONDS = 10.0
STALE_LOCK_SECONDS = 300.0
MAX_INCLUDE_DEPTH = 8

USEPKG_RE = re.compile(r"\\(?:usepackage|RequirePackage)(?:\[[^\]]*\])?\s*\{([^}]+)\}")
INPUT_RE = re.compile(r"\\(?:input|include)\{([^}]+)\}")

# Conservative LaTeX package name -> Debian/Ubuntu apt package mapping. Only
# these packages are ever auto-installed by `ensure --install` on Linux.
APT_MAP = {
    "ctex": "texlive-lang-chinese",
    "xeCJK": "texlive-lang-chinese",
    "fontspec": "texlive-latex-recommended",
    "geometry": "texlive-latex-base",
    "setspace": "texlive-latex-recommended",
    "tcolorbox": "texlive-latex-extra",
    "breqn": "texlive-latex-extra",
    "adjustbox": "texlive-latex-extra",
    "enumitem": "texlive-latex-extra",
    "etoolbox": "texlive-latex-recommended",
    "graphics": "texlive-latex-base",
    "graphicx": "texlive-latex-base",
    "hyperref": "texlive-latex-base",
    "listings": "texlive-latex-recommended",
    "pgf": "texlive-pictures",
    "pgfplots": "texlive-pictures",
    "unicode-math": "texlive-latex-extra",
    "url": "texlive-latex-base",
    "xcolor": "texlive-latex-base",
    "booktabs": "texlive-latex-extra",
    "array": "texlive-latex-base",
    "tabularx": "texlive-latex-extra",
    "amsmath": "texlive-latex-base",
    "amssymb": "texlive-latex-base",
    "tikz": "texlive-pictures",
    "xparse": "texlive-latex-recommended",
    "beamer": "texlive-latex-recommended",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def scan_tex(texfile: Path, seen: set[Path] | None = None, depth: int = 0) -> set[str]:
    r"""Return transitive \usepackage and \RequirePackage names."""
    if depth > MAX_INCLUDE_DEPTH:
        return set()
    seen = seen if seen is not None else set()
    texfile = texfile.resolve()
    if texfile in seen:
        return set()
    seen.add(texfile)
    if not texfile.exists():
        raise SystemExit(f"error: not found: {texfile}")

    try:
        text = texfile.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        text = texfile.read_text(encoding="utf-8", errors="replace")

    pkgs: set[str] = set()
    for match in USEPKG_RE.finditer(text):
        pkgs.update(part.strip() for part in match.group(1).split(",") if part.strip())

    base_dir = texfile.parent
    for match in INPUT_RE.finditer(text):
        name = match.group(1).strip()
        if not name:
            continue
        candidate = Path(name)
        if candidate.suffix == "":
            candidate = candidate.with_suffix(".tex")
        if not candidate.is_absolute():
            candidate = base_dir / candidate
        pkgs |= scan_tex(candidate, seen, depth + 1)

    # Local wrappers may declare the actual distribution packages.
    for pkg in sorted(pkgs):
        for ext in (".sty", ".cls"):
            local = base_dir / f"{pkg}{ext}"
            if local.exists():
                pkgs |= scan_tex(local, seen, depth + 1)
                break

    return pkgs


def kpsewhich_available() -> bool:
    return shutil.which("kpsewhich") is not None


def resolve_package(pkg: str) -> tuple[bool, str]:
    """Return whether a package resolves on the current machine."""
    if not kpsewhich_available():
        return False, "kpsewhich not on PATH"
    for suffix in (".sty", ".cls"):
        proc = subprocess.run(
            ["kpsewhich", f"{pkg}{suffix}"],
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return True, proc.stdout.strip().splitlines()[0]
    return False, "not found"


def local_package_path(texfile: Path, pkg: str) -> str | None:
    """Return a local .sty/.cls beside the root TeX file, if present."""
    for ext in (".sty", ".cls"):
        candidate = texfile.parent / f"{pkg}{ext}"
        if candidate.exists():
            return str(candidate)
    return None


def empty_ledger() -> dict:
    return {
        "_meta": {
            "purpose": (
                "Local per-task audit of LaTeX requirements, current resolution, "
                "and packages installed by this tool."
            ),
            "version": LEDGER_VERSION,
        },
        "entries": [],
    }


def load_ledger(root: Path) -> dict:
    path = root / LEDGER_NAME
    if not path.exists():
        return empty_ledger()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"error: ledger is corrupt: {path}: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("entries"), list):
        raise SystemExit(f"error: ledger schema invalid: {path}")
    data.setdefault("_meta", {})
    data["_meta"]["version"] = LEDGER_VERSION
    data["_meta"].setdefault("purpose", empty_ledger()["_meta"]["purpose"])
    return data


def save_ledger(root: Path, data: dict) -> Path:
    """Atomically replace the ledger after a complete JSON write."""
    path = root / LEDGER_NAME
    root.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=f"{LEDGER_NAME}.", suffix=".tmp", dir=root)
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, path)
    finally:
        temporary_path.unlink(missing_ok=True)
    return path


@contextmanager
def ledger_lock(root: Path) -> Iterator[None]:
    """Serialize short ledger updates across tasks sharing one repository."""
    lock_path = root / f"{LEDGER_NAME}{LOCK_SUFFIX}"
    deadline = time.monotonic() + LOCK_TIMEOUT_SECONDS
    while True:
        try:
            fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(f"pid={os.getpid()} created={utc_now()}\n")
            break
        except FileExistsError:
            try:
                age = time.time() - lock_path.stat().st_mtime
                if age > STALE_LOCK_SECONDS:
                    lock_path.unlink(missing_ok=True)
                    continue
            except FileNotFoundError:
                continue
            if time.monotonic() >= deadline:
                raise SystemExit(f"error: timed out waiting for ledger lock: {lock_path}")
            time.sleep(0.05)
    try:
        yield
    finally:
        lock_path.unlink(missing_ok=True)


def _is_root() -> bool:
    return hasattr(os, "geteuid") and os.geteuid() == 0


def install_package(pkg: str) -> tuple[bool, str]:
    """Attempt to install one missing package."""
    if sys.platform.startswith("win"):
        mpm = shutil.which("mpm")
        if not mpm:
            return False, "mpm not on PATH"
        proc = subprocess.run([mpm, f"--install={pkg}"], capture_output=True, text=True)
        return proc.returncode == 0, f"mpm --install={pkg}"

    apt = APT_MAP.get(pkg)
    if not apt:
        return False, "no apt mapping"
    if not shutil.which("apt-get"):
        return False, "apt-get not on PATH"
    cmd = ["apt-get", "install", "-y", "--no-install-recommends", apt]
    if not _is_root() and shutil.which("sudo"):
        cmd = ["sudo", *cmd]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    return proc.returncode == 0, f"apt-get install {apt}"


def ledger_texfile(root: Path, texfile: Path) -> str:
    """Prefer a repository-relative path so local checkout paths do not leak."""
    try:
        return texfile.relative_to(root).as_posix()
    except ValueError:
        return str(texfile)


def source_fingerprint(texfile: Path) -> str:
    return hashlib.sha256(texfile.read_bytes()).hexdigest()


def entry_matches(entry: dict, task_id: str, skill: str, texfile: str) -> bool:
    return (
        entry.get("task_id") == task_id
        and entry.get("skill") == skill
        and entry.get("texfile") == texfile
    )


def record_entry(
    root: Path,
    task_id: str,
    skill: str,
    texfile: Path,
    packages: dict[str, dict[str, object]],
) -> Path:
    """Upsert one task/document record while preserving installation provenance."""
    texfile_key = ledger_texfile(root, texfile)
    now = utc_now()
    with ledger_lock(root):
        ledger = load_ledger(root)
        existing = next(
            (
                entry
                for entry in ledger["entries"]
                if entry_matches(entry, task_id, skill, texfile_key)
            ),
            None,
        )
        previous_packages = existing.get("packages", {}) if existing else {}
        for pkg, info in packages.items():
            previous = previous_packages.get(pkg, {})
            if previous.get("installed_by_task") and not info.get("installed_by_task"):
                info["installed_by_task"] = True
                info["installed_at"] = previous.get("installed_at")
        entry = {
            "task_id": task_id,
            "skill": skill,
            "texfile": texfile_key,
            "source_sha256": source_fingerprint(texfile),
            "first_recorded_at": existing.get("first_recorded_at", now) if existing else now,
            "last_checked_at": now,
            "packages": packages,
        }
        if existing is None:
            ledger["entries"].append(entry)
        else:
            ledger["entries"][ledger["entries"].index(existing)] = entry
        return save_ledger(root, ledger)


def do_scan(args: argparse.Namespace) -> int:
    for pkg in sorted(scan_tex(Path(args.texfile))):
        print(pkg)
    return 0


def do_verify(args: argparse.Namespace) -> int:
    texfile = Path(args.texfile).resolve()
    pkgs = sorted(scan_tex(texfile))
    missing = [
        pkg
        for pkg in pkgs
        if not local_package_path(texfile, pkg) and not resolve_package(pkg)[0]
    ]
    if missing:
        print(f"[verify] missing for {args.skill}: {', '.join(missing)}", file=sys.stderr)
        return 1
    print(f"[verify] all {len(pkgs)} package(s) resolve for {args.skill}")
    return 0


def do_ensure(args: argparse.Namespace) -> int:
    root = args.root.resolve()
    if not args.task.strip():
        raise SystemExit("error: --task must not be empty")
    texfile = Path(args.texfile).resolve()
    pkgs = sorted(scan_tex(texfile))
    results: dict[str, dict[str, object]] = {}
    missing: list[str] = []

    # Always check the current environment. A ledger entry from another venv,
    # container, runner, or earlier system state must never suppress this pass.
    for pkg in pkgs:
        local = local_package_path(texfile, pkg)
        if local:
            results[pkg] = {"status": "present", "resolved_by": local}
            continue
        present, detail = resolve_package(pkg)
        if present:
            results[pkg] = {"status": "present", "resolved_by": detail}
        else:
            missing.append(pkg)
            results[pkg] = {"status": "missing", "detail": detail}

    if missing:
        print(f"[missing] {args.skill}: {', '.join(missing)}")
        if args.install:
            for pkg in missing:
                installed, install_detail = install_package(pkg)
                if not installed:
                    results[pkg] = {"status": "missing", "detail": install_detail}
                    print(f"[install] {pkg}: failed ({install_detail})", file=sys.stderr)
                    continue
                resolved, resolved_by = resolve_package(pkg)
                if not resolved:
                    results[pkg] = {
                        "status": "missing",
                        "detail": f"{install_detail}; installer succeeded but package is unresolved",
                    }
                    print(f"[install] {pkg}: installed but unresolved", file=sys.stderr)
                    continue
                results[pkg] = {
                    "status": "installed",
                    "resolved_by": resolved_by,
                    "install_command": install_detail,
                    "installed_by_task": True,
                    "installed_at": utc_now(),
                }
                print(f"[install] {pkg}: {install_detail}")
    else:
        print(f"[present] {args.skill}: all {len(pkgs)} package(s) resolve")

    path = record_entry(root, args.task, args.skill, texfile, results)
    print(f"[record] task={args.task} ledger={path}")
    still_missing = [pkg for pkg in pkgs if results[pkg]["status"] == "missing"]
    return 1 if still_missing else 0


def do_status(args: argparse.Namespace) -> int:
    ledger = load_ledger(args.root.resolve())
    entries = ledger["entries"]
    if args.skill:
        entries = [entry for entry in entries if entry.get("skill") == args.skill]
    if args.task:
        entries = [entry for entry in entries if entry.get("task_id") == args.task]
    if not entries:
        print("no ledger entries")
        return 0
    for entry in entries:
        print(
            f"{entry.get('task_id', '<legacy>')} | {entry.get('skill')} | "
            f"{entry.get('texfile')} | {entry.get('last_checked_at', entry.get('timestamp'))}"
        )
        for pkg in sorted(entry.get("packages", {})):
            info = entry["packages"][pkg]
            installed = " (installed by task)" if info.get("installed_by_task") else ""
            print(f"  - {pkg}: {info.get('status')}{installed}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="repository root (default: parent directory of this script)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_scan = sub.add_parser("scan", help="list transitive LaTeX requirements")
    p_scan.add_argument("texfile")
    p_scan.set_defaults(func=do_scan)

    p_verify = sub.add_parser("verify", help="verify packages on this machine")
    p_verify.add_argument("skill")
    p_verify.add_argument("texfile")
    p_verify.set_defaults(func=do_verify)

    p_ensure = sub.add_parser("ensure", help="verify, optionally install, and record")
    p_ensure.add_argument("skill")
    p_ensure.add_argument("texfile")
    p_ensure.add_argument(
        "--task",
        required=True,
        help="stable task identifier; separates concurrent or repeated deliverables",
    )
    p_ensure.add_argument(
        "--install",
        action="store_true",
        help="install missing packages before recording the final state",
    )
    p_ensure.set_defaults(func=do_ensure)

    p_status = sub.add_parser("status", help="print matching ledger records")
    p_status.add_argument("skill", nargs="?")
    p_status.add_argument("--task", help="filter by task identifier")
    p_status.set_defaults(func=do_status)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.root = (args.root or Path(__file__).resolve().parent.parent).resolve()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
