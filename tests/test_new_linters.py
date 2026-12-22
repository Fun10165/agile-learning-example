"""Unit tests for anki_leech_audit.py and lint_coverage.py."""

from __future__ import annotations

import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import anki_leech_audit  # noqa: E402
import lint_coverage  # noqa: E402


class TestAnkiLeechAudit(unittest.TestCase):
    def test_detects_monoculture_and_high_friction_cards(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "collection.anki2"
            con = sqlite3.connect(db)
            cur = con.cursor()
            cur.execute("CREATE TABLE decks (id INTEGER PRIMARY KEY, name TEXT)")
            cur.execute(
                "CREATE TABLE notes (id INTEGER PRIMARY KEY, tags TEXT, flds TEXT)"
            )
            cur.execute(
                "CREATE TABLE cards (id INTEGER PRIMARY KEY, nid INTEGER, did INTEGER, "
                "ivl INTEGER, lapses INTEGER, reps INTEGER, queue INTEGER)"
            )
            cur.execute(
                "CREATE TABLE revlog (id INTEGER PRIMARY KEY, cid INTEGER, ease INTEGER, time INTEGER)"
            )

            cur.execute("INSERT INTO decks VALUES (1, 'OS\x1fCh1-Memory')")
            cur.execute("INSERT INTO decks VALUES (2, 'OS\x1fCh2-Sched')")

            # 16 plain single-cloze fill cards in Ch1-Memory -> triggers monoculture
            for i in range(1, 17):
                nid = 100 + i
                cid = 1000 + i
                flds = "\x1f".join([f"F-{i:02d}", "fill", f"[OS] 题目 {i} {{{{c1::答{i}}}}}", "", f"答{i}", "", ""])
                tags = " leech " if i == 1 else ""
                queue = -3 if i == 2 else 2
                cur.execute("INSERT INTO notes VALUES (?, ?, ?)", (nid, tags, flds))
                cur.execute("INSERT INTO cards VALUES (?, ?, 1, 3, ?, 4, ?)", (cid, nid, 2 if i == 1 else 0, queue))

            # 2 reviews with Again on F-01 and slow reviews on F-03
            cur.execute("INSERT INTO revlog VALUES (1, 1001, 1, 12000)")
            cur.execute("INSERT INTO revlog VALUES (2, 1001, 1, 15000)")
            cur.execute("INSERT INTO revlog VALUES (3, 1003, 3, 30000)")
            cur.execute("INSERT INTO revlog VALUES (4, 1003, 3, 32000)")

            # 1 diverse card with random_one in Ch2-Sched
            flds_var = "\x1f".join([
                "F-VAR",
                "fill",
                "[OS] {{c1::TLB}} 缓存 {{c2::页表项}}",
                "",
                "TLB || 页表项",
                "",
                json.dumps({"cloze_mode": "random_one"}),
            ])
            cur.execute("INSERT INTO notes VALUES (201, '', ?)", (flds_var,))
            cur.execute("INSERT INTO cards VALUES (2001, 201, 2, 5, 0, 2, 2)")
            con.commit()
            con.close()

            report = anki_leech_audit.run_audit(db, "OS")
            self.assertEqual(report["total_cards"], 17)
            self.assertEqual(report["monoculture_decks"], ["OS::Ch1-Memory"])
            self.assertEqual(report["subdecks"]["OS::Ch2-Sched"]["variants"], 1)
            flagged_codes = {item["code"]: item["reasons"] for item in report["flagged"]}
            self.assertIn("LEECH_TAG", flagged_codes["F-01"])
            self.assertIn("AGAIN=2", flagged_codes["F-01"])
            self.assertIn("BURIED", flagged_codes["F-02"])
            self.assertTrue(any(r.startswith("SLOW=") for r in flagged_codes["F-03"]))


class TestLintCoverage(unittest.TestCase):
    def test_contrast_bidirectional_and_monoculture_gates(self) -> None:
        glossary = {
            "concepts": [
                {
                    "id": "tlb",
                    "symbol": "TLB",
                    "full_name": "Translation Lookaside Buffer",
                    "zh_name": "快表",
                    "unit": "无",
                    "definition": "页表项高速缓存",
                    "must_test": True,
                    "contrast_with": "pt",
                    "bidirectional": True,
                },
                {
                    "id": "pt",
                    "symbol": "PT",
                    "full_name": "Page Table",
                    "zh_name": "页表",
                    "unit": "无",
                    "definition": "虚页到物理页框映射表",
                    "must_test": True,
                },
            ]
        }
        cmap, _, gerrs = lint_coverage.validate_glossary(glossary)
        self.assertEqual(gerrs, [])

        cards_missing = [
            {"id": "F1", "type": "fill", "question": "[OS] TLB 中文名是 {{c1::快表}}。", "answer": "快表"},
            {"id": "F2", "type": "fill", "question": "[OS] PT 中文名是 {{c1::页表}}。", "answer": "页表"},
        ]
        _, errs = lint_coverage.check_cards_coverage(cmap, cards_missing)
        self.assertTrue(any("MISSING CONTRAST CARD" in e for e in errs))
        self.assertTrue(any("MISSING BIDIRECTIONAL" in e for e in errs))

        cards_ok = cards_missing + [
            {
                "id": "Q1",
                "type": "qa",
                "question": "[OS] 比较 TLB 与 PT 的存放位置与命中失败后的访问路径。",
                "answer": "TLB 在 MMU 硬件相联缓存中，未命中再查内存中的 PT。",
            }
        ]
        _, errs2 = lint_coverage.check_cards_coverage(cmap, cards_ok)
        self.assertEqual(errs2, [])

        mono = [
            {"id": f"M{i}", "type": "fill", "question": f"[OS] 题 {i} {{{{c1::答{i}}}}}", "answer": f"答{i}"}
            for i in range(15)
        ]
        self.assertEqual(len(lint_coverage.check_batch_diversity(mono)), 1)
        mono[0]["extra"] = {"variants": ["[OS] 变体 {{c1::答0}}"]}
        self.assertEqual(lint_coverage.check_batch_diversity(mono), [])


if __name__ == "__main__":
    unittest.main()
