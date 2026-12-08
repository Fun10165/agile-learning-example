from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import lint_cards


class LintCardsTests(unittest.TestCase):
    def test_valid_cards_pass(self) -> None:
        cards = [
            {
                "id": "C01",
                "type": "choice",
                "question": "[POSIX] 目录上的执行位 x 实际控制哪项操作？",
                "options": "列出目录文件名||按路径进入目录访问文件||新建或删除目录项||修改目录内文件内容",
                "answer": "2",
                "notes": "r 列表，w 增删，x 路径穿越。",
                "extra": json.dumps({"variants": ["[POSIX] 只有 x 无 r 时还能做什么？"]}),
            },
            {
                "id": "Q01",
                "type": "qa",
                "question": "[C语言] 为什么对 INT_MIN 取负会触发 UB？",
                "answer": "二补码范围不对称，-INT_MIN 无法用同位宽有符号整数表示。",
            },
            {
                "id": "F01",
                "type": "fill",
                "question": "[Rust] 新建空字符串调用 {{c1::String\\::new()::构造方法}}。",
                "answer": "String::new()",
            },
            {
                "id": "O01",
                "type": "occlusion",
                "question": "标注缓存结构",
                "occlusion_image": '<img src="cache.png">',
                "extra": {"image": "cache.png", "masks": [{"id": "1", "x": 10, "y": 10, "w": 20, "h": 20}]},
            },
            {
                "id": "M01",
                "type": "mindmap",
                "question": "HTTP 缓存分支",
                "extra": {"mindmap": [{"text": "强缓存", "children": [{"text": "max-age"}]}]},
            },
        ]
        self.assertEqual(lint_cards.lint_cards(cards), [])

    def test_catches_length_duplicate_and_surface_cues(self) -> None:
        cards = [
            {
                "id": "C01",
                "type": "choice",
                "question": "这是一段故意写得特别长特别啰嗦违背最小信息原则并且把所有背景定义与括号说明都强行塞进正面题干的超长示例文本用来可靠触发超过六十五字符上限的确定性检查",
                "options": "短错项A||短错项B||这是一条故意写得特别长特别详细超过二十八字上限且一看就是正确答案的典型表层线索选项",
                "answer": "3",
            },
            {
                "id": "C01",
                "type": "choice",
                "question": "选出编程语言",
                "options": "Python||Banana||Rust",
                "answer": "1||3",
            },
        ]
        issues = lint_cards.lint_cards(cards)
        rules = {i.rule for i in issues}
        self.assertIn("question-length", rules)
        self.assertIn("choice-option-length", rules)
        self.assertIn("choice-length-cue", rules)
        self.assertIn("id-duplicate", rules)
        self.assertIn("choice-multiselect-cue", rules)

    def test_catches_unescaped_cloze_double_colon_and_bad_answer_count(self) -> None:
        cards = [
            {
                "id": "F02",
                "type": "fill",
                "question": "调用 {{c1::String::new()::hint}} 并返回 {{c2::String}}。",
                "answer": "String::new()",
            }
        ]
        rules = {i.rule for i in lint_cards.lint_cards(cards)}
        self.assertIn("fill-cloze-escape", rules)
        self.assertIn("fill-answer-count", rules)

    def test_allow_long_skips_length_checks_only(self) -> None:
        cards = [
            {
                "id": "Q02",
                "type": "qa",
                "question": "超长题干" * 20,
                "answer": "超长答案" * 25,
            }
        ]
        self.assertTrue(len(lint_cards.lint_cards(cards)) >= 2)
        self.assertEqual(lint_cards.lint_cards(cards, allow_long=True), [])


if __name__ == "__main__":
    unittest.main()
