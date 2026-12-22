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

    def test_parked_cards_native_flags_and_review_load_from_col_crt(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "collection.anki2"
            con = sqlite3.connect(db)
            cur = con.cursor()
            crt = 1_700_000_000  # day 0
            now_ts = crt + 100 * 86400 + 3600  # today_day == 100
            cur.execute("CREATE TABLE col (id INTEGER PRIMARY KEY, crt INTEGER)")
            cur.execute("INSERT INTO col VALUES (1, ?)", (crt,))
            cur.execute("CREATE TABLE decks (id INTEGER PRIMARY KEY, name TEXT)")
            cur.execute("CREATE TABLE notes (id INTEGER PRIMARY KEY, tags TEXT, flds TEXT)")
            cur.execute(
                "CREATE TABLE cards (id INTEGER PRIMARY KEY, nid INTEGER, did INTEGER, "
                "type INTEGER, queue INTEGER, due INTEGER, ivl INTEGER, lapses INTEGER, "
                "reps INTEGER, flags INTEGER, mod INTEGER)"
            )
            cur.execute(
                "CREATE TABLE revlog (id INTEGER PRIMARY KEY, cid INTEGER, ease INTEGER, time INTEGER)"
            )

            cur.execute("INSERT INTO decks VALUES (1, 'OS\x1fCh1-Memory')")
            cur.execute("INSERT INTO decks VALUES (2, 'Networks\x1fCh2-Link')")

            rows = [
                # (cid, nid, did, code, ctype, q, tags, type, queue, due, ivl, lapses, reps, flags, mod)
                # 1) Suspended + Red flag (1), most recently modified
                (101, 1, 1, "OS-01", "qa", "What is a page fault?", " leech ", 2, -1, 100, 10, 4, 8, 1, 1_700_050_000),
                # 2) User buried (-3), older mod
                (102, 2, 1, "OS-02", "qa", "What is thrashing?", "", 2, -3, 100, 5, 1, 3, 0, 1_700_020_000),
                # 3) Active review overdue (due=98 <= 100) + Orange flag (2), middle mod
                (103, 3, 1, "OS-03", "fill", "TLB hit {{c1::fast}}", "", 2, 2, 98, 7, 0, 4, 2, 1_700_040_000),
                # 4) Active review due in 3 days (due=103 <= 107)
                (104, 4, 1, "OS-04", "qa", "Page table size?", "", 2, 2, 103, 12, 0, 5, 0, 1_700_010_000),
                # 5) Active review far future (due=120 > 107)
                (105, 5, 2, "NET-01", "qa", "CSMA/CD backoff?", "", 2, 2, 120, 30, 0, 6, 0, 1_700_010_000),
                # 6) New card (queue=0) + Purple flag (7)
                (106, 6, 2, "NET-02", "qa", "VLAN tagging?", "", 0, 0, 1, 0, 0, 0, 7, 1_700_030_000),
                # 7) Intraday learning card (queue=1, due is epoch seconds) -> due_today
                (107, 7, 2, "NET-03", "qa", "ARP cache timeout?", "", 1, 1, now_ts + 600, 0, 0, 1, 0, 1_700_015_000),
                # 8) Sched buried (-2)
                (108, 8, 2, "NET-04", "qa", "STP root bridge?", "", 2, -2, 101, 4, 0, 2, 0, 1_700_018_000),
            ]
            for cid, nid, did, code, ctype, q, tags, card_type, queue, due, ivl, lapses, reps, flags, mod in rows:
                flds = "\x1f".join([code, ctype, q, "", "ans", "", ""])
                cur.execute("INSERT INTO notes VALUES (?, ?, ?)", (nid, tags, flds))
                cur.execute(
                    "INSERT INTO cards VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (cid, nid, did, card_type, queue, due, ivl, lapses, reps, flags, mod),
                )
            con.commit()
            con.close()

            report = anki_leech_audit.run_audit(db, "", now_ts=now_ts)

            # Parked cards: OS-01 (susp+red), OS-03 (orange), NET-02 (purple), OS-02 (buried), NET-04 (sched buried)
            parked_codes = [c["code"] for c in report["parked_cards"]]
            self.assertEqual(parked_codes, ["OS-01", "OS-03", "NET-02", "OS-02", "NET-04"])
            self.assertEqual(report["parked_cards"][0]["status"], ["suspended", "flag:red"])
            self.assertTrue(report["parked_cards"][0]["modified_at"].endswith("Z"))

            ps = report["parked_summary"]
            self.assertEqual(ps["total"], 5)
            self.assertEqual(ps["suspended"], 1)
            self.assertEqual(ps["buried"], 2)
            self.assertEqual(ps["flagged"], 3)
            self.assertEqual(ps["flags"]["red"], 1)
            self.assertEqual(ps["flags"]["orange"], 1)
            self.assertEqual(ps["flags"]["purple"], 1)
            self.assertEqual(ps["flags"]["green"], 0)
            self.assertEqual(ps["by_flag_num"]["1"], 1)
            self.assertEqual(ps["by_flag_num"]["7"], 1)

            # Review load: due_today = OS-03 (due 98) + NET-03 (queue 1) = 2
            # due_next_7d = OS-03 + NET-03 + OS-04 (due 103) = 3; avg_daily_7d = round(3/7, 1) = 0.4
            rl = report["review_load"]
            self.assertEqual(rl["today_day"], 100)
            self.assertEqual(rl["due_today"], 2)
            self.assertEqual(rl["due_next_7d"], 3)
            self.assertEqual(rl["avg_daily_7d"], 0.4)
            self.assertEqual(rl["new_cards"], 1)
            self.assertEqual(rl["suspended_cards"], 1)
            self.assertEqual(rl["buried_cards"], 2)

            self.assertEqual(rl["by_top_deck"]["OS"]["due_today"], 1)
            self.assertEqual(rl["by_top_deck"]["OS"]["due_next_7d"], 2)
            self.assertEqual(rl["by_top_deck"]["OS"]["suspended_cards"], 1)
            self.assertEqual(rl["by_top_deck"]["Networks"]["due_today"], 1)
            self.assertEqual(rl["by_top_deck"]["Networks"]["new_cards"], 1)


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
