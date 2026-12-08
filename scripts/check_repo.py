#!/usr/bin/env python3
"""Deterministic repository hygiene & SSOT gate for agile-learning-example.

Verifies:
1. Every top-level skill directory's SKILL.md has valid YAML frontmatter whose `name`
   matches the directory name and carries a non-empty `description`.
2. Every relative Markdown link in README.md and all skill SKILL.md files resolves on disk.
3. No tracked text file contains hardcoded personal home paths (/Users/... or /home/...).
4. License invariant: root LICENSE is GNU AGPLv3; checked-out submodule LICENSE is GNU GPLv3.
5. Python unit tests under tests/ pass.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUBMODULE_DIR = ROOT / "anki-open-template"

_FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
_MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
_FENCED_CODE_RE = re.compile(r"```.*?```", re.DOTALL)
_ABS_HOME_RE = re.compile(r"(/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/)")


def _parse_frontmatter(text: str) -> dict[str, str] | None:
    match = _FRONTMATTER_RE.match(text)
    if not match:
        return None
    fields: dict[str, str] = {}
    current_key: str | None = None
    for line in match.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line[0].isspace() and ":" in line:
            key, _, val = line.partition(":")
            current_key = key.strip()
            fields[current_key] = val.strip().strip('"').strip("'")
        elif current_key is not None and line[0].isspace():
            fields[current_key] = (fields[current_key] + " " + line.strip()).strip()
    return fields


def check_skills(root: Path = ROOT) -> list[str]:
    """Contract: every top-level <skill>/SKILL.md declares matching name & non-empty description."""
    failures: list[str] = []
    skill_files = sorted(
        p for p in root.glob("*/SKILL.md") if p.parent.name != "anki-open-template"
    )
    if not skill_files:
        return ["No top-level <skill>/SKILL.md files found."]
    for skill_md in skill_files:
        rel = skill_md.relative_to(root)
        fm = _parse_frontmatter(skill_md.read_text(encoding="utf-8"))
        if fm is None:
            failures.append(f"{rel}: missing YAML frontmatter block.")
            continue
        name = fm.get("name", "")
        desc = fm.get("description", "")
        if name != skill_md.parent.name:
            failures.append(
                f"{rel}: frontmatter name={name!r} does not match directory {skill_md.parent.name!r}."
            )
        if not desc or desc in {">", ">-", "|", "|-"}:
            failures.append(f"{rel}: frontmatter description is empty.")
    return failures


def check_relative_links(root: Path = ROOT) -> list[str]:
    """Contract: all relative markdown links in README.md and top-level skills resolve cleanly.

    Links pointing inside the optional `anki-open-template/` submodule are skipped when that
    submodule has not been initialized (Route A plain `git clone`), and validated whenever checked out.
    """
    failures: list[str] = []
    sub_root = (root / "anki-open-template").resolve()
    submodule_checked_out = (sub_root / "LICENSE").is_file() or (sub_root / "README.md").is_file()
    md_files = [root / "README.md"] + sorted(
        p for p in root.glob("*/SKILL.md") if p.parent.name != "anki-open-template"
    )
    for md_file in md_files:
        if not md_file.is_file():
            continue
        stripped = _FENCED_CODE_RE.sub("", md_file.read_text(encoding="utf-8"))
        for match in _MD_LINK_RE.finditer(stripped):
            raw_target = match.group(1)
            if raw_target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            clean_target = raw_target.split("#", 1)[0].split("?", 1)[0]
            if not clean_target:
                continue
            resolved = (md_file.parent / clean_target).resolve()
            if not submodule_checked_out and (resolved == sub_root or resolved.is_relative_to(sub_root)):
                continue
            if not resolved.exists():
                failures.append(
                    f"{md_file.relative_to(root)}: broken relative link -> {raw_target}"
                )
    return failures


def check_no_hardcoded_home_paths(root: Path = ROOT) -> list[str]:
    """Contract: no tracked or authored text file in root contains /Users/<name>/ or /home/<name>/."""
    failures: list[str] = []
    exts = {".md", ".py", ".yaml", ".yml", ".json", ".toml", ".txt"}
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        if rel.parts[0] in {".git", "anki-open-template", "__pycache__", ".pytest_cache"}:
            continue
        if path.suffix.lower() not in exts:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        match = _ABS_HOME_RE.search(text)
        if match:
            failures.append(
                f"{rel}: contains hardcoded personal absolute path {match.group(1)!r}."
            )
    return failures


def check_licenses(root: Path = ROOT) -> list[str]:
    """Contract: parent repo uses AGPL-3.0; submodule uses GPL-3.0; upstream MIT notice preserved."""
    failures: list[str] = []
    root_lic = root / "LICENSE"
    if not root_lic.is_file() or "GNU AFFERO GENERAL PUBLIC LICENSE" not in root_lic.read_text(encoding="utf-8")[:200]:
        failures.append("LICENSE: expected GNU AFFERO GENERAL PUBLIC LICENSE (AGPL-3.0-or-later).")
    sub_lic = root / "anki-open-template" / "LICENSE"
    if sub_lic.is_file() and "GNU GENERAL PUBLIC LICENSE" not in sub_lic.read_text(encoding="utf-8")[:200]:
        failures.append("anki-open-template/LICENSE: expected GNU GENERAL PUBLIC LICENSE (GPL-3.0-only).")
    soc_dir = root / "socratic-tutor"
    if soc_dir.is_dir():
        up_lic = soc_dir / "LICENSE.upstream.txt"
        if not up_lic.is_file():
            failures.append("socratic-tutor/LICENSE.upstream.txt: missing required upstream Jane Street MIT notice.")
        else:
            up_text = up_lic.read_text(encoding="utf-8")
            if "Jane Street Group, LLC" not in up_text or "MIT License" not in up_text:
                failures.append("socratic-tutor/LICENSE.upstream.txt: must preserve Jane Street MIT copyright notice.")
    return failures


def run_unit_tests(root: Path = ROOT) -> list[str]:
    tests_dir = root / "tests"
    if not tests_dir.is_dir():
        return []
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", str(tests_dir), "-p", "test_*.py"],
        cwd=str(root),
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        detail = (proc.stdout + "\n" + proc.stderr).strip()
        return [f"Unit tests failed:\n{detail}"]
    return []


def main() -> int:
    failures: list[str] = []
    failures.extend(check_skills(ROOT))
    failures.extend(check_relative_links(ROOT))
    failures.extend(check_no_hardcoded_home_paths(ROOT))
    failures.extend(check_licenses(ROOT))
    failures.extend(run_unit_tests(ROOT))

    if failures:
        print("agile-learning-example check_repo failed:\n", file=sys.stderr)
        for item in failures:
            print(f"  - {item}", file=sys.stderr)
        return 1

    print("agile-learning-example check_repo OK (skills, links, portability, licenses, unit tests).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
