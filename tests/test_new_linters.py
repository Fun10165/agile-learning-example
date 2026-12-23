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

    def test_priority_escalation_gate_and_summary(self) -> None:
        glossary = {
            "concepts": [
                {
                    "id": "kstack_switch",
                    "symbol": "k-stack",
                    "full_name": "Kernel Stack Switch",
                    "zh_name": "内核栈切换",
                    "unit": "无",
                    "definition": "switch() 须将栈指针切到目标进程内核栈",
                    "must_test": True,
                    "priority": "p0_misconception",
                },
                {
                    "id": "lde",
                    "symbol": "LDE",
                    "full_name": "Limited Direct Execution",
                    "zh_name": "受限直接执行",
                    "unit": "无",
                    "definition": "双特权级加陷阱表与时钟中断协议",
                    "must_test": True,
                    "priority": "p1_exam_core",
                },
            ]
        }
        cmap, _, gerrs = lint_coverage.validate_glossary(glossary)
        self.assertEqual(gerrs, [])

        cards_no_tag = [
            {"id": "F1", "type": "fill", "question": "[OS] LDE 中文是 {{c1::受限直接执行}}。", "answer": "受限直接执行"},
            {"id": "Q1", "type": "qa", "question": "[OS] switch() 漏切内核栈切换 k-stack 会怎样？", "answer": "从旧内核栈弹出旧进程现场。"},
        ]
        _, errs = lint_coverage.check_cards_coverage(cmap, cards_no_tag)
        self.assertTrue(any("MISSING P0 ESCALATION TAG" in e for e in errs))

        cards_no_tag[1]["tags"] = ["priority::p0_misconception"]
        covered_by, errs2 = lint_coverage.check_cards_coverage(cmap, cards_no_tag)
        self.assertEqual(errs2, [])
        ps = lint_coverage.build_priority_summary(cmap, covered_by)
        self.assertEqual(ps["p0_misconception"]["coverage_pct"], 100.0)
        self.assertEqual(ps["p1_exam_core"]["coverage_pct"], 100.0)

    def test_misconceptions_ledger_coverage_gate(self) -> None:
        glossary = {
            "concepts": [
                {
                    "id": "kstack_switch",
                    "symbol": "k-stack",
                    "full_name": "Kernel Stack Switch",
                    "zh_name": "内核栈切换",
                    "unit": "无",
                    "definition": "switch() 须将栈指针切到目标进程内核栈",
                    "must_test": True,
                    "priority": "p0_misconception",
                },
                {
                    "id": "trap_table",
                    "symbol": "IDT",
                    "full_name": "Interrupt Descriptor Table",
                    "zh_name": "中断描述符表",
                    "unit": "无",
                    "definition": "保存异常向量与处理程序入口",
                    "must_test": True,
                    "priority": "p1_exam_core",
                },
            ]
        }
        cmap, _, gerrs = lint_coverage.validate_glossary(glossary)
        self.assertEqual(gerrs, [])

        # 1. Unlinked or unescalated misconception fails
        bad_ledger = {
            "entries": [
                {"id": "M-1", "concept_id": "missing_id"},
                {"id": "M-2", "concept_id": "trap_table"},
            ]
        }
        _, errs = lint_coverage.check_misconceptions_coverage(bad_ledger, cmap, [], {"kstack_switch": [], "trap_table": []})
        self.assertTrue(any("MISCONCEPTION UNLINKED" in e for e in errs))
        self.assertTrue(any("MISCONCEPTION NOT ESCALATED" in e for e in errs))

        # 2. Single-angle P0 card triggers WEAK MISCONCEPTION GUARD
        single_p0 = [
            {
                "id": "Q1",
                "type": "qa",
                "question": "[OS] switch() 漏切 k-stack 会怎样？",
                "answer": "从旧内核栈弹出旧进程现场。",
                "tags": ["priority::p0_misconception"],
            }
        ]
        covered_by = {"kstack_switch": ["Q1"], "trap_table": []}
        ledger_ok = {"entries": [{"id": "M-U01-01", "concept_id": "kstack_switch"}]}
        _, errs_weak = lint_coverage.check_misconceptions_coverage(ledger_ok, cmap, single_p0, covered_by)
        self.assertTrue(any("WEAK MISCONCEPTION GUARD" in e for e in errs_weak))

        # 3. Adding extra.variants satisfies multi-angle guard cleanly
        single_p0[0]["extra"] = {"variants": ["[OS] 反向追踪：为何不切 k-stack 就回到进程 A？"]}
        res, errs_pass = lint_coverage.check_misconceptions_coverage(ledger_ok, cmap, single_p0, covered_by)
        self.assertEqual(errs_pass, [])
        self.assertEqual(res[0]["p0_cards"], ["Q1"])

    def test_priority_batch_multi_variant_and_p0_floor_gates(self) -> None:
        # 8 priority-tagged cards: 1 P0 (only 2 combos) + 7 P1 (only 4 multi-variant -> 62.5% < 80%)
        batch = [
            {
                "id": "P0-1",
                "type": "qa",
                "question": "[OS] P0 主干",
                "answer": "答",
                "tags": ["priority::p0_misconception"],
                "extra": {"variants": ["[OS] P0 变体1"]},
            }
        ]
        for i in range(1, 8):
            card = {
                "id": f"P1-{i}",
                "type": "qa",
                "question": f"[OS] P1 题 {i}",
                "answer": "答",
                "tags": ["priority::p1_exam_core"],
            }
            if i <= 4:
                card["extra"] = {"variants": [f"[OS] P1 变体 {i}"]}
            batch.append(card)
        errs = lint_coverage.check_batch_diversity(batch)
        self.assertTrue(any("LOW MULTI-VARIANT COVERAGE" in e for e in errs))
        self.assertTrue(any("WEAK P0 VARIANT COUNT" in e for e in errs))

        # Upgrade P0 to 3 combos and 2 more P1 cards to multi-variant (7/8 = 87.5% >= 80%) -> passes
        batch[0]["extra"]["variants"].append("[OS] P0 变体2")
        batch[5]["extra"] = {"variants": ["[OS] P1 变体 5"]}
        batch[6]["extra"] = {"variants": ["[OS] P1 变体 6"]}
        self.assertEqual(lint_coverage.check_batch_diversity(batch), [])

        # Combinatorial fill: 2 stems x 2 clozes with random_one == 4 combos
        combo_fill = {
            "id": "F-COMBO",
            "type": "fill",
            "question": "[OS] {{c1::A}} 到 {{c2::B}}",
            "answer": "A || B",
            "extra": {"cloze_mode": "random_one", "variants": ["[OS] {{c1::B}} 来自 {{c2::A}}"]},
        }
        self.assertEqual(lint_coverage._card_variant_count(combo_fill), 4)

        # Structured multi-answer variants on QA & Choice
        import lint_cards

        struct_qa = {
            "id": "Q-STRUCT",
            "type": "qa",
            "question": "[OS] 主干问法",
            "answer": "主干答案",
            "extra": {
                "variants": [
                    {"question": "[OS] 反向问法", "answer": "专属反向答案", "notes": "专属解析"},
                ]
            },
        }
        self.assertEqual(lint_cards.lint_cards([struct_qa]), [])
        self.assertEqual(lint_coverage._card_variant_count(struct_qa), 2)
        self.assertIn("专属反向答案", lint_coverage._card_testable_text(struct_qa))

        struct_ch_bad = {
            "id": "C-STRUCT",
            "type": "choice",
            "question": "[OS] 主干单选",
            "options": "A||B",
            "answer": "1",
            "extra": {
                "variants": [
                    {"question": "[OS] 变体单选", "options": ["X", "Y"], "answer": "9"},
                ]
            },
        }
        self.assertTrue(any(i.rule == "choice-answer-range" for i in lint_cards.lint_cards([struct_ch_bad])))

    def test_anki_audit_reads_mistake_notes_and_attempts_log(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "collection.anki2"
            con = sqlite3.connect(db)
            cur = con.cursor()
            cur.execute("CREATE TABLE col (crt INTEGER)")
            cur.execute("INSERT INTO col VALUES (1700000000)")
            cur.execute("CREATE TABLE decks (id INTEGER PRIMARY KEY, name TEXT)")
            cur.execute("CREATE TABLE notes (id INTEGER PRIMARY KEY, tags TEXT, flds TEXT)")
            cur.execute(
                "CREATE TABLE cards (id INTEGER PRIMARY KEY, nid INTEGER, did INTEGER, "
                "ivl INTEGER, lapses INTEGER, reps INTEGER, queue INTEGER, due INTEGER, type INTEGER, flags INTEGER, mod INTEGER)"
            )
            cur.execute("CREATE TABLE revlog (id INTEGER PRIMARY KEY, cid INTEGER, ease INTEGER, time INTEGER)")
            cur.execute("INSERT INTO decks VALUES (1, 'OS::u01')")
            flds = "\x1f".join([
                "F-01", "fill", "[OS] 测试 {{c1::FIN}}", "", "FIN",
                "原解析<br>[错因 12-23] 写成了报文", "",
            ])
            cur.execute("INSERT INTO notes VALUES (10, '', ?)", (flds,))
            cur.execute("INSERT INTO cards VALUES (100, 10, 1, 1, 1, 2, 2, 1, 2, 0, 1700000100)")
            con.commit()
            con.close()

            att = Path(td) / "attempt_history.jsonl"
            att.write_text(
                json.dumps({
                    "ts": "2026-12-23T05:10:00Z",
                    "code": "F-01",
                    "deck": "OS::u01",
                    "outcome": "wrong",
                    "items": [{"user": "报文", "expected": "FIN", "status": "wrong"}],
                }, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            report = anki_leech_audit.run_audit(db, "OS", attempts_log=att)
            self.assertEqual(len(report["mistake_notes"]), 1)
            self.assertIn("[错因 12-23] 写成了报文", report["mistake_notes"][0]["entries"][0])
            self.assertEqual(report["attempt_summary"]["total_attempts"], 1)
            self.assertEqual(report["attempt_summary"]["wrong_or_review"], 1)


if __name__ == "__main__":
    unittest.main()
