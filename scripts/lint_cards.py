#!/usr/bin/env python3
"""Deterministic Anki card linter for the 9-field anki-open-template contract.

Moves mechanically verifiable card constraints (field integrity, Wozniak minimum-information
length ceilings, choice surface-cue balance, cloze syntax escaping, JSON/HTML safety) out of
prose prompts into a fast, zero-dependency CLI gate.

Usage:
    python3 scripts/lint_cards.py path/to/cards.json [...]
    python3 scripts/lint_cards.py --allow-long path/to/cards.json
    cat cards.json | python3 scripts/lint_cards.py -
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

VALID_TYPES = frozenset({"choice", "qa", "fill", "occlusion", "mindmap"})
KNOWN_FIELDS = frozenset({
    "id",
    "type",
    "question",
    "options",
    "answer",
    "notes",
    "extra",
    "audio",
    "occlusion_image",
    "tags",
})

MAX_QUESTION_CHARS = 65
MAX_CHAINED_FILL_CHARS = 95
MAX_CHOICE_OPTION_CHARS = 28
MAX_QA_ANSWER_CHARS = 75
MAX_MINDMAP_NODES = 10
MAX_MINDMAP_NODE_CHARS = 48
CHOICE_LENGTH_RATIO_LIMIT = 2.2
CHOICE_LENGTH_DIFF_MIN = 10

_CLOZE_RE = re.compile(r"\{\{c\d+::(.*?)\}\}", re.DOTALL)
_UNESCAPED_DOUBLE_COLON_RE = re.compile(r"(?<!\\)(?:\\\\)*::")
_BLOCK_MATH_RE = re.compile(r"\$\$[\s\S]*?\$\$|\\\[[\s\S]*?\\\]")
_INLINE_MATH_RE = re.compile(r"(?<!\\)\$[^$\n]+?(?<!\\)\$|\\\([\s\S]*?\\\)")
_WHITESPACE_RE = re.compile(r"\s+")
_MULTI_SELECT_HINT_RE = re.compile(
    r"(多选|哪些|哪几|哪几项|全部|所有|多个|multiple|all that apply|select all)",
    re.IGNORECASE,
)
_UNSAFE_HTML_RE = re.compile(r"(<\s*script\b|javascript:|on[a-z]+\s*=)", re.IGNORECASE)


@dataclass(frozen=True)
class LintIssue:
    card_id: str
    rule: str
    message: str

    def format(self) -> str:
        return f"[{self.card_id}] ({self.rule}) {self.message}"


def _split_items(raw: Any) -> list[str]:
    text = str(raw or "").strip()
    if not text:
        return []
    parts = text.split("||") if "||" in text else text.splitlines()
    return [p.strip() for p in parts if p.strip()]


def _parse_extra(raw: Any, card_id: str) -> tuple[dict[str, Any], list[LintIssue]]:
    """Contract: extra is either empty, a JSON object string, or a dict."""
    if raw is None or raw == "":
        return {}, []
    if isinstance(raw, dict):
        return raw, []
    if not isinstance(raw, str):
        return {}, [LintIssue(card_id, "extra-json", "extra 必须是 JSON 对象或空字符串。")]
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        return {}, [LintIssue(card_id, "extra-json", f"extra 不是合法 JSON：{exc.msg}。")]
    if not isinstance(parsed, dict):
        return {}, [LintIssue(card_id, "extra-json", "extra 的顶层必须是 JSON 对象（{...}）。")]
    return parsed, []


def _visible_cloze_question(question: str) -> str:
    def _strip(match: re.Match[str]) -> str:
        inner = match.group(1)
        parts = _UNESCAPED_DOUBLE_COLON_RE.split(inner, maxsplit=1)
        return parts[0].replace(r"\::", "::")

    return _CLOZE_RE.sub(_strip, question)


def _effective_len(text: str) -> int:
    """Measure prose length excluding LaTeX math spans and whitespace."""
    no_math = _INLINE_MATH_RE.sub("", _BLOCK_MATH_RE.sub("", text))
    return len(_WHITESPACE_RE.sub("", no_math))


def _lint_choice_card(
    card_id: str,
    question: str,
    options: list[str],
    answers: list[str],
    allow_long: bool,
) -> list[LintIssue]:
    issues: list[LintIssue] = []
    if len(options) < 2:
        issues.append(LintIssue(card_id, "choice-options", "选择题至少需要 2 个选项（用 || 或换行分隔）。"))
        return issues

    if not allow_long:
        for idx, opt in enumerate(options, start=1):
            opt_len = _effective_len(opt)
            if opt_len > MAX_CHOICE_OPTION_CHARS:
                issues.append(
                    LintIssue(
                        card_id,
                        "choice-option-length",
                        f"选项 {idx} 长度 {opt_len} 字（不含空格与公式）超过 {MAX_CHOICE_OPTION_CHARS} 字；长句对比建议改用 qa 或 fill 卡。",
                    )
                )

    parsed_indices: list[int] = []
    seen_idx: set[int] = set()
    for ans in answers:
        if not ans.isdigit():
            issues.append(LintIssue(card_id, "choice-answer-index", f"选择题 answer 必须是从 1 开始的选项序号，收到：{ans!r}。"))
            continue
        val = int(ans)
        if val < 1 or val > len(options):
            issues.append(
                LintIssue(card_id, "choice-answer-range", f"选项序号 {val} 超出范围（1..{len(options)}）。")
            )
            continue
        if val in seen_idx:
            issues.append(LintIssue(card_id, "choice-answer-dup", f"answer 包含重复选项序号 {val}。"))
            continue
        seen_idx.add(val)
        parsed_indices.append(val)

    if not parsed_indices:
        issues.append(LintIssue(card_id, "choice-answer-empty", "选择题必须至少指定 1 个有效正确选项序号。"))
        return issues

    if len(parsed_indices) > 1 and not _MULTI_SELECT_HINT_RE.search(question):
        issues.append(
            LintIssue(
                card_id,
                "choice-multiselect-cue",
                "多选题题干未明确提示可多选（如「多选」「哪些」「哪几项」）。",
            )
        )

    correct_lens = [_effective_len(options[i - 1]) for i in parsed_indices]
    distractor_lens = [_effective_len(opt) for i, opt in enumerate(options, start=1) if i not in seen_idx]
    if correct_lens and distractor_lens:
        avg_correct = statistics.mean(correct_lens)
        med_distractor = statistics.median(distractor_lens)
        if (
            med_distractor > 0
            and avg_correct >= med_distractor * CHOICE_LENGTH_RATIO_LIMIT
            and (avg_correct - med_distractor) >= CHOICE_LENGTH_DIFF_MIN
        ):
            issues.append(
                LintIssue(
                    card_id,
                    "choice-length-cue",
                    f"正确选项平均长度（{avg_correct:.0f} 字）远高于干扰项中位长度（{med_distractor:.0f} 字），存在表层长度线索。",
                )
            )
    return issues


def _lint_cloze_text(card_id: str, text: str, label: str = "填空题题干") -> tuple[list[str], list[LintIssue]]:
    issues: list[LintIssue] = []
    tokens = _CLOZE_RE.findall(text)
    if text.count("{{c") != len(tokens):
        issues.append(LintIssue(card_id, "fill-cloze-unclosed", f"{label}存在未闭合或格式错误的 {{{{cN::...}}}} 标记。"))
    if not tokens:
        issues.append(LintIssue(card_id, "fill-cloze-missing", f"{label}必须至少包含一个 {{{{c1::答案}}}} 挖空。"))
        return tokens, issues
    for idx, inner in enumerate(tokens, start=1):
        splits = _UNESCAPED_DOUBLE_COLON_RE.split(inner)
        if len(splits) > 2:
            issues.append(
                LintIssue(
                    card_id,
                    "fill-cloze-escape",
                    f"{label}第 {idx} 个挖空包含超过 1 处未转义的 ::；答案内部的双冒号必须写成 \\::。",
                )
            )
        if not splits[0].strip():
            issues.append(LintIssue(card_id, "fill-cloze-empty", f"{label}第 {idx} 个挖空的答案为空。"))
    return tokens, issues


def _lint_fill_card(
    card_id: str,
    question: str,
    answers: list[str],
    extra: dict[str, Any] | None = None,
) -> list[LintIssue]:
    extra = extra or {}
    tokens, issues = _lint_cloze_text(card_id, question, "填空题题干")
    if answers and len(answers) != len(tokens):
        issues.append(
            LintIssue(
                card_id,
                "fill-answer-count",
                f"填空题题干有 {len(tokens)} 个挖空，但 answer 字段给了 {len(answers)} 项。",
            )
        )
    cloze_mode = extra.get("cloze_mode")
    if cloze_mode is not None:
        if cloze_mode not in {"all", "random_one"}:
            issues.append(
                LintIssue(
                    card_id,
                    "fill-cloze-mode",
                    f"extra.cloze_mode 仅支持 'all' 或 'random_one'，收到：{cloze_mode!r}。",
                )
            )
        elif cloze_mode == "random_one":
            variants = extra.get("variants")
            variant_has_multi = isinstance(variants, list) and any(
                isinstance((v.get("question") if isinstance(v, dict) else v), str)
                and len(_CLOZE_RE.findall(v.get("question") if isinstance(v, dict) else v)) >= 2
                for v in variants
            )
            if len(tokens) < 2 and not variant_has_multi:
                issues.append(
                    LintIssue(
                        card_id,
                        "fill-random-one-count",
                        "extra.cloze_mode='random_one' 要求题干（或变体）至少包含 2 个挖空。",
                    )
                )
    variants = extra.get("variants")
    if isinstance(variants, list):
        for v_idx, variant in enumerate(variants, start=1):
            v_q = variant.get("question") if isinstance(variant, dict) else variant
            if not isinstance(v_q, str) or not v_q.strip():
                issues.append(LintIssue(card_id, "fill-variant-empty", f"填空变体 {v_idx} 必须提供非空 question 字符串。"))
                continue
            _, v_issues = _lint_cloze_text(card_id, v_q, f"填空变体 {v_idx}")
            issues.extend(v_issues)
    return issues


def _lint_occlusion_card(card_id: str, occlusion_image: str, extra: dict[str, Any]) -> list[LintIssue]:
    issues: list[LintIssue] = []
    if not occlusion_image.strip():
        issues.append(LintIssue(card_id, "occlusion-image", "图片遮挡卡缺少 occlusion_image 字段。"))
    masks = extra.get("masks")
    if not isinstance(masks, list) or not masks:
        issues.append(LintIssue(card_id, "occlusion-masks", "图片遮挡卡必须在 extra.masks 中提供至少 1 个遮挡区域。"))
        return issues
    for idx, mask in enumerate(masks, start=1):
        if not isinstance(mask, dict):
            issues.append(LintIssue(card_id, "occlusion-mask-type", f"extra.masks[{idx}] 必须是对象。"))
            continue
        for coord in ("x", "y", "w", "h"):
            val = mask.get(coord)
            if not isinstance(val, (int, float)) or isinstance(val, bool):
                issues.append(LintIssue(card_id, "occlusion-mask-coord", f"extra.masks[{idx}].{coord} 必须是数值。"))
            elif coord in ("w", "h") and val <= 0:
                issues.append(LintIssue(card_id, "occlusion-mask-size", f"extra.masks[{idx}].{coord} 必须大于 0。"))
            elif val < 0 or val > 100:
                issues.append(LintIssue(card_id, "occlusion-mask-bounds", f"extra.masks[{idx}].{coord} 必须在 0..100 百分比范围内。"))
    return issues


def _is_p1_consolidation(card: dict[str, Any], extra: dict[str, Any]) -> bool:
    raw_prio = str(card.get("priority") or extra.get("priority") or "").strip().lower()
    if raw_prio in {"p1", "low", "fuzzy", "consolidation"}:
        return True
    if str(extra.get("tier") or "").strip().lower() == "fuzzy":
        return True
    if str(extra.get("role") or "").strip().lower() == "consolidation":
        return True
    tags = card.get("tags") or []
    return isinstance(tags, list) and "priority::p1" in tags


def _walk_mindmap_nodes(
    nodes: Any,
    card_id: str,
    issues: list[LintIssue],
    texts: list[str],
    *,
    depth: int = 0,
) -> None:
    if depth > 8:
        issues.append(LintIssue(card_id, "mindmap-depth", "思维导图节点嵌套超过 8 层。"))
        return
    if not isinstance(nodes, list):
        issues.append(LintIssue(card_id, "mindmap-children", "思维导图节点列表必须是数组。"))
        return
    for raw_node in nodes:
        if not isinstance(raw_node, dict):
            issues.append(LintIssue(card_id, "mindmap-node-type", "思维导图每个节点必须是含 text 字段的对象。"))
            continue
        text = str(raw_node.get("text") or "").strip()
        if not text:
            issues.append(LintIssue(card_id, "mindmap-node-empty", "思维导图存在空文本节点。"))
            continue
        texts.append(text)
        children = raw_node.get("children")
        if children is not None:
            _walk_mindmap_nodes(children, card_id, issues, texts, depth=depth + 1)


def _lint_mindmap_card(card_id: str, extra: dict[str, Any], allow_long: bool) -> list[LintIssue]:
    tree = extra.get("mindmap")
    if not isinstance(tree, list) or not tree:
        return [LintIssue(card_id, "mindmap-tree", "思维导图卡必须在 extra.mindmap 中提供非空节点数组。")]
    issues: list[LintIssue] = []
    texts: list[str] = []
    _walk_mindmap_nodes(tree, card_id, issues, texts)
    if not allow_long and len(texts) > MAX_MINDMAP_NODES:
        issues.append(
            LintIssue(
                card_id,
                "mindmap-node-count",
                f"思维导图节点数 {len(texts)} 超过 {MAX_MINDMAP_NODES} 个；串联卡请控制在 2–4 个紧密关联点以内。",
            )
        )
    cloze_total = 0
    for idx, txt in enumerate(texts, start=1):
        tokens = _CLOZE_RE.findall(txt)
        if txt.count("{{c") != len(tokens):
            issues.append(
                LintIssue(card_id, "mindmap-cloze-unclosed", f"导图节点 {idx} 存在未闭合的 {{{{cN::...}}}} 标记。")
            )
        cloze_total += len(tokens)
        visible = _visible_cloze_question(txt)
        vis_len = _effective_len(visible)
        if not allow_long and vis_len > MAX_MINDMAP_NODE_CHARS:
            issues.append(
                LintIssue(
                    card_id,
                    "mindmap-node-length",
                    f"导图节点 {idx} 长度 {vis_len} 字（不含空格与公式）超过 {MAX_MINDMAP_NODE_CHARS} 字；请精简为短语。",
                )
            )
    if texts and cloze_total == 0:
        issues.append(
            LintIssue(
                card_id,
                "mindmap-cloze-missing",
                "思维导图卡至少需要 1 处 {{c1::...}} 节点挖空，避免复习退化为纯被动浏览。",
            )
        )
    return issues


def lint_cards(cards: Sequence[dict[str, Any]], *, allow_long: bool = False) -> list[LintIssue]:
    """Validate a sequence of card dicts against deterministic template & Wozniak rules.

    Precondition: cards is a sequence of mapping objects representing candidate notes.
    Postcondition: returns an empty list iff every deterministic rule passes; never mutates input.
    """
    issues: list[LintIssue] = []
    seen_ids: set[str] = set()

    for idx, card in enumerate(cards, start=1):
        if not isinstance(card, dict):
            issues.append(LintIssue(f"#{idx}", "card-type", "每张卡片必须是 JSON 对象。"))
            continue

        card_id = str(card.get("id") or "").strip()
        if not card_id:
            card_id = f"#{idx}"
            issues.append(LintIssue(card_id, "id-missing", "缺少非空 id 字段。"))
        elif card_id in seen_ids:
            issues.append(LintIssue(card_id, "id-duplicate", f"卡片 id 重复：{card_id}。"))
        else:
            seen_ids.add(card_id)

        card_type = str(card.get("type") or "").strip().lower()
        if card_type not in VALID_TYPES:
            issues.append(
                LintIssue(card_id, "type-invalid", f"不支持的 type={card_type!r}，必须为 {sorted(VALID_TYPES)} 之一。")
            )
            continue

        extra, extra_issues = _parse_extra(card.get("extra"), card_id)
        issues.extend(extra_issues)

        question = str(card.get("question") or "").strip()
        if not question:
            issues.append(LintIssue(card_id, "question-empty", "缺少非空 question 字段。"))

        visible_question = _visible_cloze_question(question) if card_type == "fill" else question
        is_random_one_fill = card_type == "fill" and extra.get("cloze_mode") == "random_one"
        max_question_chars = (
            MAX_CHAINED_FILL_CHARS
            if (
                card_type == "fill"
                and (_is_p1_consolidation(card, extra) or is_random_one_fill)
                and len(_CLOZE_RE.findall(question)) >= 2
            )
            else MAX_QUESTION_CHARS
        )
        q_len = _effective_len(visible_question)
        if not allow_long and q_len > max_question_chars:
            issues.append(
                LintIssue(
                    card_id,
                    "question-length",
                    f"题干长度 {q_len} 字（不含空格与公式）超过 {max_question_chars} 字；请将背景叙述与补充定义移至 notes。",
                )
            )

        raw_answer = str(card.get("answer") or "").strip()
        if _UNSAFE_HTML_RE.search(raw_answer):
            issues.append(LintIssue(card_id, "answer-unsafe-html", "answer 字段包含可执行 HTML/脚本片段。"))

        variants = extra.get("variants")
        if variants is not None:
            if not isinstance(variants, list):
                issues.append(LintIssue(card_id, "variants-type", "extra.variants 必须是字符串或变体对象数组。"))
            else:
                for v_idx, variant in enumerate(variants, start=1):
                    if isinstance(variant, str):
                        v_text = variant.strip()
                        v_ans_raw = ""
                        v_opts_raw: Any = None
                    elif isinstance(variant, dict):
                        v_text = str(variant.get("question") or "").strip()
                        v_ans_raw = str(variant.get("answer") or "").strip()
                        v_opts_raw = variant.get("options")
                    else:
                        issues.append(
                            LintIssue(card_id, "variants-item-type", f"变体 {v_idx} 必须是字符串或包含 question 的对象。")
                        )
                        continue
                    if not v_text:
                        issues.append(LintIssue(card_id, "variant-empty", f"变体 {v_idx} 缺少非空 question。"))
                        continue
                    if v_ans_raw and _UNSAFE_HTML_RE.search(v_ans_raw):
                        issues.append(LintIssue(card_id, "variant-answer-unsafe-html", f"变体 {v_idx} answer 包含可执行 HTML/脚本。"))
                    if not allow_long:
                        v_visible = _visible_cloze_question(v_text) if card_type == "fill" else v_text
                        v_max = (
                            MAX_CHAINED_FILL_CHARS
                            if (
                                card_type == "fill"
                                and (_is_p1_consolidation(card, extra) or is_random_one_fill)
                                and len(_CLOZE_RE.findall(v_text)) >= 2
                            )
                            else MAX_QUESTION_CHARS
                        )
                        v_len = _effective_len(v_visible)
                        if v_len > v_max:
                            issues.append(
                                LintIssue(
                                    card_id,
                                    "variant-length",
                                    f"变体 {v_idx} 长度 {v_len} 字（不含空格与公式）超过 {v_max} 字。",
                                )
                            )
                    if card_type == "qa" and v_ans_raw and not allow_long and _effective_len(v_ans_raw) > MAX_QA_ANSWER_CHARS:
                        issues.append(
                            LintIssue(
                                card_id,
                                "variant-qa-answer-length",
                                f"变体 {v_idx} QA 答案长度 {_effective_len(v_ans_raw)} 字超过 {MAX_QA_ANSWER_CHARS} 字。",
                            )
                        )
                    if card_type == "choice" and (v_opts_raw is not None or v_ans_raw):
                        v_opts = (
                            [str(x).strip() for x in v_opts_raw if str(x).strip()]
                            if isinstance(v_opts_raw, list)
                            else _split_items(v_opts_raw)
                            if v_opts_raw is not None
                            else _split_items(card.get("options"))
                        )
                        v_ans = _split_items(v_ans_raw) if v_ans_raw else _split_items(raw_answer)
                        issues.extend(
                            _lint_choice_card(f"{card_id}#v{v_idx}", v_text, v_opts, v_ans, allow_long)
                        )

        if card_type == "choice":
            issues.extend(
                _lint_choice_card(
                    card_id,
                    question,
                    _split_items(card.get("options")),
                    _split_items(raw_answer),
                    allow_long,
                )
            )
        elif card_type == "qa":
            if not raw_answer:
                issues.append(LintIssue(card_id, "qa-answer-empty", "问答题缺少非空 answer 字段。"))
            elif not allow_long and _effective_len(raw_answer) > MAX_QA_ANSWER_CHARS:
                issues.append(
                    LintIssue(
                        card_id,
                        "qa-answer-length",
                        f"QA 答案长度 {_effective_len(raw_answer)} 字（不含空格与公式）超过 {MAX_QA_ANSWER_CHARS} 字；核心结论压到 1 句，展开解析放 notes。",
                    )
                )
        elif card_type == "fill":
            issues.extend(_lint_fill_card(card_id, question, _split_items(raw_answer), extra))
        elif card_type == "occlusion":
            issues.extend(_lint_occlusion_card(card_id, str(card.get("occlusion_image") or ""), extra))
        elif card_type == "mindmap":
            issues.extend(_lint_mindmap_card(card_id, extra, allow_long))

    return issues


def load_cards_from_text(text: str) -> list[dict[str, Any]]:
    payload = json.loads(text)
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict) and isinstance(payload.get("cards"), list):
        return payload["cards"]
    raise ValueError("输入 JSON 必须是卡片数组 [...] 或包含 cards 数组的对象。")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Deterministic Anki card linter")
    parser.add_argument("files", nargs="+", help="JSON card file(s), or '-' for stdin")
    parser.add_argument("--allow-long", action="store_true", help="Skip length ceiling checks")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit machine-readable JSON")
    args = parser.parse_args(argv)

    all_issues: list[LintIssue] = []
    total_cards = 0

    for item in args.files:
        raw = sys.stdin.read() if item == "-" else Path(item).read_text(encoding="utf-8")
        cards = load_cards_from_text(raw)
        total_cards += len(cards)
        all_issues.extend(lint_cards(cards, allow_long=args.allow_long))

    if args.as_json:
        print(
            json.dumps(
                {
                    "ok": not all_issues,
                    "cards": total_cards,
                    "issues": [issue.__dict__ for issue in all_issues],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    elif all_issues:
        for issue in all_issues:
            print(issue.format(), file=sys.stderr)
        print(f"\nlint_cards failed: {len(all_issues)} issue(s) across {total_cards} card(s).", file=sys.stderr)
    else:
        print(f"lint_cards OK ({total_cards} card(s) checked).")

    return 1 if all_issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
