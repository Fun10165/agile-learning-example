from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_repo
import link_skills


class CheckRepoTests(unittest.TestCase):
    def test_real_repo_checks_pass(self) -> None:
        self.assertEqual(check_repo.check_skills(check_repo.ROOT), [])
        self.assertEqual(check_repo.check_relative_links(check_repo.ROOT), [])
        self.assertEqual(check_repo.check_no_hardcoded_home_paths(check_repo.ROOT), [])
        self.assertEqual(check_repo.check_licenses(check_repo.ROOT), [])

    def test_catches_broken_link_and_mismatched_skill_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "LICENSE").write_text("GNU AFFERO GENERAL PUBLIC LICENSE\n", encoding="utf-8")
            (root / "README.md").write_text("See [missing](./nope.md)\n", encoding="utf-8")
            skill_dir = root / "my-skill"
            skill_dir.mkdir()
            (skill_dir / "SKILL.md").write_text(
                "---\nname: wrong-name\ndescription: test\n---\n\nBody\n",
                encoding="utf-8",
            )
            self.assertTrue(check_repo.check_skills(root))
            self.assertTrue(check_repo.check_relative_links(root))

    def test_uninitialized_submodule_links_pass_route_a(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "LICENSE").write_text("GNU AFFERO GENERAL PUBLIC LICENSE\n", encoding="utf-8")
            (root / "anki-open-template").mkdir()  # Empty dir, simulating plain git clone without submodules
            (root / "README.md").write_text(
                "See [tpl](./anki-open-template/README.md) and [lic](./anki-open-template/LICENSE).\n",
                encoding="utf-8",
            )
            self.assertEqual(check_repo.check_relative_links(root), [])
            self.assertEqual(check_repo.check_licenses(root), [])

            # Regular broken links outside the uninitialized submodule still fail
            (root / "README.md").write_text(
                "See [tpl](./anki-open-template/README.md) and [bad](./does-not-exist.md).\n",
                encoding="utf-8",
            )
            self.assertTrue(check_repo.check_relative_links(root))

    def test_catches_hardcoded_personal_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake_home = "/" + "Users" + "/alice/secret/file.txt"
            (root / "notes.md").write_text(f"See {fake_home}\n", encoding="utf-8")
            self.assertTrue(check_repo.check_no_hardcoded_home_paths(root))

    def test_link_skills_dry_run_and_apply_with_backup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            fake_skill = tmp_path / "repo" / "demo-skill"
            fake_skill.mkdir(parents=True)
            (fake_skill / "SKILL.md").write_text("---\nname: demo-skill\ndescription: x\n---\n", encoding="utf-8")
            target = tmp_path / "agent-skills"
            existing = target / "demo-skill"
            existing.mkdir(parents=True)
            (existing / "old.txt").write_text("keep", encoding="utf-8")

            # Dry run leaves existing directory untouched
            dry_actions = link_skills.plan_and_link([fake_skill], target, apply=False)
            self.assertTrue(dry_actions[0].startswith("BACKUP"))
            self.assertFalse(existing.is_symlink())

            # Apply creates timestamped backup outside skill discovery dir and symlinks to repo skill
            link_skills.plan_and_link([fake_skill], target, apply=True)
            self.assertTrue(existing.is_symlink())
            self.assertEqual(existing.resolve(), fake_skill.resolve())
            self.assertEqual(list(target.glob("demo-skill.bak.*")), [])
            backups = list((tmp_path / "agent-skills.backups").glob("demo-skill.bak.*"))
            self.assertEqual(len(backups), 1)
            self.assertEqual((backups[0] / "old.txt").read_text(encoding="utf-8"), "keep")


if __name__ == "__main__":
    unittest.main()
