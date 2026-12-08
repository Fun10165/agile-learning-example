#!/usr/bin/env python3
"""Link top-level skills from this repository into any agent skill directory (SSOT).

Dry-run by default. Pass `--apply` to create symlinks; existing non-symlink directories
are backed up with an ISO-8601 timestamp suffix before replacing.

Usage:
    python3 scripts/link_skills.py --target ~/.gemini/config/skills
    python3 scripts/link_skills.py --target ~/.gemini/config/skills --target ~/.omp/agent/managed-skills --apply
"""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
from typing import Sequence

ROOT = Path(__file__).resolve().parents[1]


def discover_skills(root: Path = ROOT) -> list[Path]:
    """Return sorted top-level skill directories containing SKILL.md (excluding submodules)."""
    return sorted(
        p.parent
        for p in root.glob("*/SKILL.md")
        if p.parent.name != "anki-open-template"
    )


def plan_and_link(
    skills: Sequence[Path],
    target_dir: Path,
    *,
    apply: bool = False,
) -> list[str]:
    """Plan (or apply) symlinks from target_dir/<skill> -> <repo>/<skill>."""
    actions: list[str] = []
    target = target_dir.expanduser()
    if apply:
        target.mkdir(parents=True, exist_ok=True)

    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    backup_root = target.parent / f"{target.name}.backups"
    for src in skills:
        dest = target / src.name
        if dest.is_symlink() and dest.resolve() == src.resolve():
            actions.append(f"OK      {dest} -> {src}")
            continue
        if dest.is_symlink():
            actions.append(f"RELINK  {dest} -> {src} (was {dest.readlink()})")
            if apply:
                dest.unlink()
                dest.symlink_to(src)
        elif dest.exists():
            backup = backup_root / f"{dest.name}.bak.{ts}"
            actions.append(f"BACKUP  {dest} -> {backup} && LINK {dest} -> {src}")
            if apply:
                backup_root.mkdir(parents=True, exist_ok=True)
                dest.rename(backup)
                dest.symlink_to(src)
        else:
            actions.append(f"LINK    {dest} -> {src}")
            if apply:
                dest.symlink_to(src)
    return actions


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Symlink repo skills into agent skill directories")
    parser.add_argument(
        "--target",
        action="append",
        required=True,
        help="Destination skills directory (repeatable)",
    )
    parser.add_argument(
        "--skill",
        action="append",
        help="Optional subset of skill folder names to link (defaults to all top-level skills)",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply changes (omit for dry-run preview)",
    )
    args = parser.parse_args(argv)

    all_skills = discover_skills(ROOT)
    if args.skill:
        wanted = set(args.skill)
        skills = [s for s in all_skills if s.name in wanted]
        missing = wanted - {s.name for s in skills}
        if missing:
            raise SystemExit(f"Unknown skill(s): {sorted(missing)}")
    else:
        skills = all_skills

    mode = "APPLY" if args.apply else "DRY-RUN"
    print(f"[{mode}] {len(skills)} skill(s): {[s.name for s in skills]}")
    for t in args.target:
        for line in plan_and_link(skills, Path(t), apply=args.apply):
            print(f"  {line}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
