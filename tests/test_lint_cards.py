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
                "extra": {
                    "priority": "p1",
                    "mindmap": [{"text": "强缓存", "children": [{"text": "核心指令：{{c1::max-age}}"}]}],
                },
            },
            {
                "id": "F-P1-01",
                "type": "fill",
                "question": (
                    "[TCP 拥塞] 慢启动每 RTT 翻倍到 {{c1::ssthresh}}，进入 {{c2::拥塞避免}} 线性探测，"
                    "收到 {{c3::3个重复ACK}} 触发快速重传并减半窗口。"
                ),
                "answer": "ssthresh||拥塞避免||3个重复ACK",
                "extra": {"priority": "p1", "tier": "fuzzy", "role": "consolidation"},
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

    def test_mindmap_and_p1_fill_guardrails(self) -> None:
        cards = [
            {
                "id": "M02",
                "type": "mindmap",
                "question": "纯展示导图",
                "extra": {"mindmap": [{"text": "节点A", "children": [{"text": "没有挖空的纯文本节点"}]}]},
            },
            {
                "id": "F-P0-LONG",
                "type": "fill",
                "question": (
                    "[P0 超长题干] 这里是一段明显超过六十五个非空可见正文字符但未标注为 P1 串联卡的"
                    "{{c1::普通填空}}和{{c2::第二个挖空}}用来验证 P0 依然严格收紧在六十五字上限以内。"
                ),
                "answer": "普通填空||第二个挖空",
            },
        ]
        rules = {i.rule for i in lint_cards.lint_cards(cards)}
        self.assertIn("mindmap-cloze-missing", rules)
        self.assertIn("question-length", rules)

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

    def test_length_excludes_whitespace_and_latex_math(self) -> None:
        cards = [
            {
                "id": "F-MATH-01",
                "type": "fill",
                "question": (
                    "[计网·Ch6 P2P] 大小 $F$ 文件分给 $N$ 节点，P2P 最小分发时间下界为 "
                    r"{{c1::$\max\{F/u_s,\ F/d_{\min},\ NF/(u_s+\sum_{i=1}^{N} u_i)\}$::表达式}}。"
                ),
                "answer": r"$\max\{F/u_s,\ F/d_{\min},\ NF/(u_s+\sum_{i=1}^{N} u_i)\}$",
            },
            {
                "id": "Q-MATH-02",
                "type": "qa",
                "question": (
                    "[计网·Ch4] 设首部 $L_{\\text{hdr}} = 20\\ \\text{B}$ 与链路 $\\text{MTU} = M$，"
                    "求非末片最大载荷？"
                ),
                "answer": (
                    "非末片载荷必须为 8 B 整数倍："
                    r"$$d_{\max} = \left\lfloor \frac{M - L_{\text{hdr}}}{8} \right\rfloor \times 8$$"
                ),
            },
        ]
        self.assertEqual(lint_cards.lint_cards(cards), [])
        self.assertEqual(lint_cards._effective_len("  a b  $x^2 + y^2$  $$\\sum_{i=1}^n i$$  "), 2)

    def test_fill_variants_and_random_one_mode(self) -> None:
        valid = [
            {
                "id": "F-VAR-01",
                "type": "fill",
                "question": "[OS·页表] 快表 {{c1::TLB::缩写}} 缓存 {{c2::虚页号到物理页框号}} 的近期映射。",
                "answer": "TLB || 虚页号到物理页框号",
                "extra": {
                    "cloze_mode": "random_one",
                    "variants": [
                        "[OS·页表] MMU 中用于缓存近期页表项的高速相联缓存是 {{c1::TLB::缩写}}。"
                    ],
                },
            }
        ]
        self.assertEqual(lint_cards.lint_cards(valid), [])

        invalid = [
            {
                "id": "F-VAR-BAD",
                "type": "fill",
                "question": "[OS·页表] 只有一个空 {{c1::TLB}}。",
                "answer": "TLB",
                "extra": {
                    "cloze_mode": "random_one",
                    "variants": ["[OS·页表] 缺少挖空的变体"],
                },
            }
        ]
        rules = {issue.rule for issue in lint_cards.lint_cards(invalid)}
        self.assertIn("fill-random-one-count", rules)
        self.assertIn("fill-cloze-missing", rules)


if __name__ == "__main__":
    unittest.main()
