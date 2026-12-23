#!/usr/bin/env python3
"""Deterministic concept-to-card coverage, contrast, bidirectional, and source-backlink linter.

Mechanically enforces:
1. Glossary completeness: every concept has full_name, zh_name, unit, definition.
2. Card coverage + anti-cheating: every must_test concept must appear in the
   question/answer (NOT notes) of >=1 card; atomic cards claim <=2 concepts.
3. Acronym decoder gate: every uppercase acronym in glossary (must_test=true) has >=1
   card directly testing its zh_name or full_name as the answer.
4. Relation gates:
   - same_quantity_as=B requires >=1 bridge card connecting A and B.
   - contrast_with=B (or [B, C]) requires >=1 card contrasting both together.
   - bidirectional=true requires >=2 covering cards, extra.variants, or multi-cloze.
5. Anti-monoculture gate: batches of >=15 cards cannot be 100% single-cloze `fill`
   with 0 variants, 0 multi-cloze, and 0 non-fill cards (use --allow-monoculture for legacy).
6. Principle 1/6/7 + Math safety + optional source-backlink & PDF acronym fence checks.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

STRICT_UNIT_WHITELIST = frozenset({
    "HZ", "KHZ", "MHZ", "GHZ", "DB", "BPS", "KBPS", "MBPS", "GBPS",
    "KB", "MB", "GB", "TB", "MS", "US", "NS", "HW", "PDF", "PPT",
})

ACRONYM_RE = re.compile(r"(?<![A-Za-z0-9_])(?:[0-9]+-)?([A-Z]{2,})(?![A-Za-z0-9_])")
CLOZE_RE = re.compile(r"\{\{c\d+::(.*?)\}\}", re.DOTALL)
BLOCK_MATH_RE = re.compile(r"\$\$([^$]+)\$\$")
MATH_SPAN_RE = re.compile(r"(?<!\$)\$(?!\$)([^$\n]+?)(?<!\$)\$(?!\$)")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
DOMAIN_PREFIX_RE = re.compile(r"^\[[^\[\]]+\]")
CORE_TOKEN_RE = re.compile(r"[\u4e00-\u9fff]{2,}|[A-Za-z][A-Za-z0-9_]{2,}")
VALID_PRIORITIES = (
    "p0_misconception",
    "p1_exam_core",
    "p2_union",
    "p3_extension",
)
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
SESSION_REF_RE = re.compile(r"^[a-z]{2,12}:[0-9a-fA-F-]{8,64}#\d+$")


def strip_cloze(text: str) -> str:
    return CLOZE_RE.sub(lambda m: m.group(1).split("::", 1)[0], text)


def _parse_extra_dict(card: dict) -> dict:
    raw = card.get("extra")
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str) and raw.strip():
        try:
            obj = json.loads(raw)
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            pass
    return {}


def concept_matches_text(concept: dict, text: str) -> bool:
    candidates = [concept["symbol"], concept["zh_name"], *concept.get("aliases", [])]
    for tok in candidates:
        tok = tok.strip()
        if not tok:
            continue
        if len(tok) == 1 and tok.isascii():
            if re.search(rf"(?<![A-Za-z0-9_]){re.escape(tok)}(?![A-Za-z0-9_])", text):
                return True
        elif tok in text:
            return True
    return False


def validate_glossary(glossary: dict) -> tuple[dict[str, dict], set[str], list[str]]:
    errors: list[str] = []
    concepts_list = glossary.get("concepts")
    if not isinstance(concepts_list, list) or not concepts_list:
        return {}, set(), ["glossary.concepts must be a non-empty list"]

    cmap: dict[str, dict] = {}
    for idx, c in enumerate(concepts_list):
        prefix = f"concepts[{idx}]"
        cid = c.get("id")
        if not isinstance(cid, str) or not cid.strip():
            errors.append(f"{prefix}: missing id")
            continue
        if cid in cmap:
            errors.append(f"duplicate concept id: {cid}")
        cmap[cid] = c
        for req in ("symbol", "full_name", "zh_name", "unit", "definition"):
            val = c.get(req)
            if not isinstance(val, str) or not val.strip():
                errors.append(f"concept '{cid}' missing required field '{req}'")
        if not c.get("must_test") and not str(c.get("exclude_reason") or "").strip():
            errors.append(f"concept '{cid}' has must_test=false without exclude_reason")

    for cid, c in cmap.items():
        sq = c.get("same_quantity_as")
        if sq is not None and sq not in cmap:
            errors.append(f"concept '{cid}'.same_quantity_as references unknown '{sq}'")
        cw = c.get("contrast_with")
        if cw is not None:
            targets = [cw] if isinstance(cw, str) else cw if isinstance(cw, list) else None
            if targets is None or not all(isinstance(t, str) and t.strip() for t in targets):
                errors.append(f"concept '{cid}'.contrast_with must be a concept id or list of concept ids")
            else:
                for t in targets:
                    if t not in cmap:
                        errors.append(f"concept '{cid}'.contrast_with references unknown '{t}'")
                    elif t == cid:
                        errors.append(f"concept '{cid}'.contrast_with cannot reference itself")
        bidir = c.get("bidirectional")
        if bidir is not None and not isinstance(bidir, bool):
            errors.append(f"concept '{cid}'.bidirectional must be a boolean")
        prio = c.get("priority")
        if prio is not None:
            if prio not in VALID_PRIORITIES:
                errors.append(f"concept '{cid}'.priority must be one of {list(VALID_PRIORITIES)}, got {prio!r}")
            elif prio in {"p0_misconception", "p1_exam_core"} and not c.get("must_test"):
                errors.append(f"concept '{cid}' has priority={prio!r} so must_test MUST be true")

    deferred_terms: set[str] = set()
    for item in glossary.get("deferred", []):
        if (
            not isinstance(item, dict)
            or not str(item.get("term") or "").strip()
            or not str(item.get("reason") or "").strip()
        ):
            errors.append("each glossary.deferred item must have non-empty 'term' and 'reason'")
        else:
            deferred_terms.add(str(item["term"]).strip().upper())

    return cmap, deferred_terms, errors


def _extract_variant_entries(extra: dict) -> list[dict]:
    raw_variants = extra.get("variants")
    if not isinstance(raw_variants, list):
        return []
    out: list[dict] = []
    for item in raw_variants:
        if isinstance(item, str) and item.strip():
            out.append({"question": item.strip(), "answer": ""})
        elif isinstance(item, dict):
            q = str(item.get("question") or "").strip()
            if q:
                ans = item.get("answer")
                ans_str = " ".join(str(x) for x in ans) if isinstance(ans, list) else str(ans or "").strip()
                out.append({"question": q, "answer": ans_str})
    return out


def _card_testable_text(card: dict) -> str:
    parts = [strip_cloze(str(card.get("question") or "")), str(card.get("answer") or "")]
    extra = _parse_extra_dict(card)
    for v in _extract_variant_entries(extra):
        parts.append(strip_cloze(v["question"]))
        if v["answer"]:
            parts.append(v["answer"])
    if card.get("type") == "mindmap":
        parts.append(str(card.get("extra") or ""))
    return "\n".join(parts)


def _card_variant_count(card: dict) -> int:
    """Count distinct retrieval stems/combinations (matches anki-open-template resolveQuestionVariant)."""
    extra = _parse_extra_dict(card)
    variants = [v["question"] for v in _extract_variant_entries(extra)]
    ctype = str(card.get("type") or "").strip().lower()
    if ctype == "fill":
        valid_variants = [v for v in variants if CLOZE_RE.findall(v)]
        base_pool = [str(card.get("question") or ""), *valid_variants]
        if str(extra.get("cloze_mode") or "").strip().lower() == "random_one":
            total = 0
            for stem in base_pool:
                n_clozes = len(CLOZE_RE.findall(stem))
                total += n_clozes if n_clozes >= 2 else 1
            return max(1, total)
        n_q_clozes = len(CLOZE_RE.findall(str(card.get("question") or "")))
        return max(len(base_pool), n_q_clozes if n_q_clozes >= 2 else 1)
    return 1 + len(variants)


def _card_has_multi_angle(card: dict) -> bool:
    return _card_variant_count(card) >= 2


def _card_priority_tier(card: dict) -> str:
    tags = [str(t).strip().lower() for t in (card.get("tags") or [])]
    extra = _parse_extra_dict(card)
    raw_extra = str(extra.get("priority") or "").strip().lower()
    for tier in VALID_PRIORITIES:
        if f"priority::{tier}" in tags or raw_extra == tier:
            return tier
    return ""


def check_batch_diversity(cards: list[dict], *, min_batch: int = 15) -> list[str]:
    """Catch single-cloze monoculture and enforce multi-variant coverage on P0/P1 batches."""
    errors: list[str] = []
    if len(cards) >= min_batch:
        non_fill = 0
        multi_cloze = 0
        with_variants = 0
        for c in cards:
            ctype = str(c.get("type") or "")
            extra = _parse_extra_dict(c)
            if _extract_variant_entries(extra):
                with_variants += 1
            if ctype != "fill":
                non_fill += 1
            else:
                if len(CLOZE_RE.findall(str(c.get("question") or ""))) >= 2:
                    multi_cloze += 1
                    if extra.get("cloze_mode") == "random_one":
                        with_variants += 1
        if non_fill == 0 and multi_cloze == 0 and with_variants == 0:
            errors.append(
                f"CARD MONOCULTURE: batch has {len(cards)} cards and 100% are single-cloze 'fill' "
                f"with 0 variants, 0 multi-cloze, and 0 qa/choice/occlusion/mindmap cards! "
                f"Add extra.variants, cloze_mode='random_one', contrast qa, or choice cards "
                f"(or pass --allow-monoculture for legacy batches)."
            )

    # Priority-aware multi-variant guard for modern tagged batches (>= 8 priority-tagged cards)
    core_cards = [c for c in cards if _card_priority_tier(c) in {"p0_misconception", "p1_exam_core"}]
    if len(core_cards) >= 8:
        multi_core = [c for c in core_cards if _card_variant_count(c) >= 2]
        ratio = len(multi_core) / len(core_cards)
        if ratio < 0.80:
            lacking = [str(c.get("id") or "?") for c in core_cards if _card_variant_count(c) < 2]
            errors.append(
                f"LOW MULTI-VARIANT COVERAGE: only {len(multi_core)}/{len(core_cards)} ({ratio*100:.0f}%) "
                f"P0/P1 cards have >=2 retrieval variants (minimum 80%); single-stem cards: {', '.join(lacking[:8])}."
            )
        for c in core_cards:
            if _card_priority_tier(c) == "p0_misconception":
                vc = _card_variant_count(c)
                if vc < 3:
                    errors.append(
                        f"WEAK P0 VARIANT COUNT [{c.get('id')}]: P0 misconception card has only {vc} "
                        f"retrieval combination(s) (minimum 3 via extra.variants and/or random_one multi-cloze)."
                    )
    return errors


def check_card_principles(cards: list[dict]) -> list[str]:
    errors: list[str] = []
    seen_sig: dict[tuple[str, str], str] = {}

    for card in cards:
        cid = str(card.get("id") or "?")
        ctype = str(card.get("type") or "")
        question = str(card.get("question") or "").strip()

        if not DOMAIN_PREFIX_RE.match(question):
            errors.append(f"[{cid}] Principle 1 violation: question missing '[域标签]' prefix")

        for field in ("question", "options", "answer", "notes", "extra"):
            val = str(card.get(field) or "")
            for m in BLOCK_MATH_RE.finditer(val):
                if CJK_RE.search(m.group(1)):
                    errors.append(f"[{cid}] CJK inside block LaTeX math in '{field}': {m.group(0)!r}")
            val_no_block = BLOCK_MATH_RE.sub("", val)
            for m in MATH_SPAN_RE.finditer(val_no_block):
                if CJK_RE.search(m.group(1)):
                    errors.append(f"[{cid}] CJK inside LaTeX math in '{field}': {m.group(0)!r}")

        if ctype == "fill":
            outside = CLOZE_RE.sub(" ", question)
            for raw_inner in CLOZE_RE.findall(question):
                ans_span = raw_inner.split("::", 1)[0]
                if not (ans_span.startswith("$") and ans_span.endswith("$")):
                    for tok in CORE_TOKEN_RE.findall(ans_span):
                        if tok in outside:
                            errors.append(
                                f"[{cid}] Principle 6 self-leak: cloze token {tok!r} also appears verbatim outside cloze in question"
                            )

        ans_norm = str(card.get("answer") or "").strip()
        if ctype in {"fill", "qa"} and ans_norm:
            sig = (ctype, ans_norm)
            if sig in seen_sig:
                prev_id = seen_sig[sig]
                prev_q = next(
                    (str(x.get("question") or "") for x in cards if str(x.get("id")) == prev_id), ""
                )
                s1, s2 = set(question), set(prev_q)
                jacc = len(s1 & s2) / max(1, len(s1 | s2))
                if jacc > 0.75:
                    errors.append(
                        f"[{cid}] Principle 7 possible duplicate of {prev_id}: same ({ctype}, answer) and high prompt overlap ({jacc:.2f})"
                    )
            else:
                seen_sig[sig] = cid

    return errors


def check_cards_coverage(
    cmap: dict[str, dict], cards: list[dict], coverage_map: dict[str, list[str]] | None = None
) -> tuple[dict[str, list[str]], list[str]]:
    errors: list[str] = []
    covered_by: dict[str, list[str]] = {cid: [] for cid in cmap}

    for card in cards:
        cid_label = str(card.get("id") or "?")
        card_type = str(card.get("type") or "")
        testable = _card_testable_text(card)
        explicit = coverage_map.get(cid_label) if coverage_map is not None else card.get("tests_concepts")

        if explicit is not None:
            if not isinstance(explicit, list):
                errors.append(f"[{cid_label}] tests_concepts must be a list")
                continue
            if card_type in {"fill", "qa"} and len(explicit) > 2:
                errors.append(f"[{cid_label}] atomic {card_type} card claims {len(explicit)} concepts (max 2)")
            for target in explicit:
                if target not in cmap:
                    errors.append(f"[{cid_label}] tests_concepts unknown id '{target}'")
                    continue
                if not concept_matches_text(cmap[target], testable):
                    errors.append(
                        f"[{cid_label}] claims to test '{target}' but symbol/zh_name/alias "
                        f"does not appear in question or answer (notes do NOT count)"
                    )
                else:
                    covered_by[target].append(cid_label)
        else:
            for concept_id, concept in cmap.items():
                if concept_matches_text(concept, testable):
                    covered_by[concept_id].append(cid_label)

    for concept_id, concept in cmap.items():
        if concept.get("must_test") and not covered_by[concept_id]:
            errors.append(
                f"UNCOVERED CONCEPT: '{concept_id}' ({concept['symbol']} / {concept['zh_name']}) "
                f"is in glossary with must_test=true, but 0 cards test it in question/answer!"
            )

    for concept_id, concept in cmap.items():
        sym = str(concept.get("symbol") or "").strip()
        if not concept.get("must_test") or not re.fullmatch(r"[A-Z]{2,}", sym):
            continue
        zh = str(concept.get("zh_name") or "").strip()
        full = str(concept.get("full_name") or "").strip()
        has_decoder = False
        for c in cards:
            if c.get("type") not in {"fill", "qa"}:
                continue
            q_raw = str(c.get("question") or "")
            ans_raw = str(c.get("answer") or "")
            if sym in strip_cloze(q_raw):
                ans_low = ans_raw.lower()
                if (zh and (zh in ans_raw or (ans_raw in zh and len(ans_raw) >= 2))) or (
                    full and (full.lower() in ans_low or (ans_low in full.lower() and len(ans_low) >= 4))
                ):
                    has_decoder = True
                    break
        if not has_decoder:
            errors.append(
                f"MISSING ACRONYM DECODER CARD: '{sym}' ({full} / {zh}) has no card "
                f"testing its zh_name or full_name as the answer!"
            )

    for concept_id, concept in cmap.items():
        target = concept.get("same_quantity_as")
        if not target:
            continue
        shared_cards = [
            c["id"]
            for c in cards
            if concept_matches_text(concept, _card_testable_text(c))
            and concept_matches_text(cmap[target], _card_testable_text(c))
        ]
        if not shared_cards:
            errors.append(
                f"MISSING BRIDGE CARD: '{concept_id}' ({concept['symbol']}) declares "
                f"same_quantity_as='{target}' ({cmap[target]['symbol']}), but no card explicitly "
                f"connects both in question/answer!"
            )

    for concept_id, concept in cmap.items():
        cw = concept.get("contrast_with")
        if not cw:
            continue
        targets = [cw] if isinstance(cw, str) else list(cw)
        for target in targets:
            if target not in cmap:
                continue
            shared_cards = [
                c["id"]
                for c in cards
                if concept_matches_text(concept, _card_testable_text(c))
                and concept_matches_text(cmap[target], _card_testable_text(c))
            ]
            if not shared_cards:
                errors.append(
                    f"MISSING CONTRAST CARD: '{concept_id}' ({concept['symbol']}) declares "
                    f"contrast_with='{target}' ({cmap[target]['symbol']}), but no card explicitly "
                    f"contrasts both in question/answer!"
                )

    card_by_id = {str(c.get("id") or ""): c for c in cards}
    for concept_id, concept in cmap.items():
        if not concept.get("bidirectional"):
            continue
        cids = covered_by.get(concept_id, [])
        has_multi = any(_card_has_multi_angle(card_by_id[cid]) for cid in cids if cid in card_by_id)
        if len(set(cids)) < 2 and not has_multi:
            errors.append(
                f"MISSING BIDIRECTIONAL/VARIANT COVERAGE: '{concept_id}' ({concept['symbol']}) "
                f"declares bidirectional=true, but only {len(set(cids))} single-angle card covers it "
                f"(add a reverse card, extra.variants, or multi-cloze / cloze_mode='random_one')!"
            )

    # Gate 8: p0_misconception concepts must be escalated with explicit priority tag and multi-angle/contrast check
    for concept_id, concept in cmap.items():
        if concept.get("priority") != "p0_misconception":
            continue
        cids = covered_by.get(concept_id, [])
        has_p0_tag = any(
            "priority::p0_misconception" in (card_by_id[cid].get("tags") or [])
            or _parse_extra_dict(card_by_id[cid]).get("priority") == "p0_misconception"
            for cid in cids
            if cid in card_by_id
        )
        if not has_p0_tag:
            errors.append(
                f"MISSING P0 ESCALATION TAG: misconception concept '{concept_id}' must have >=1 covering card "
                f"tagged 'priority::p0_misconception' (or extra.priority='p0_misconception')!"
            )

    return covered_by, errors


def check_misconceptions_coverage(
    misconceptions_payload: dict | list,
    cmap: dict[str, dict],
    cards: list[dict],
    covered_by: dict[str, list[str]],
) -> tuple[list[dict], list[str]]:
    """Enforce that every recorded misconception is escalated to p0_misconception and covered by >=1 P0 card."""
    errors: list[str] = []
    entries = (
        misconceptions_payload.get("entries", [])
        if isinstance(misconceptions_payload, dict)
        else misconceptions_payload
        if isinstance(misconceptions_payload, list)
        else []
    )
    card_by_id = {str(c.get("id") or ""): c for c in cards}
    results: list[dict] = []

    for idx, item in enumerate(entries):
        if not isinstance(item, dict):
            errors.append(f"misconceptions[{idx}] must be an object")
            continue
        mid = str(item.get("id") or f"M#{idx+1}")
        cid = str(item.get("concept_id") or "").strip()
        if not cid or cid not in cmap:
            errors.append(
                f"MISCONCEPTION UNLINKED [{mid}]: concept_id={cid!r} is missing from glossary.json!"
            )
            continue
        concept = cmap[cid]
        if concept.get("priority") != "p0_misconception" or not concept.get("must_test"):
            errors.append(
                f"MISCONCEPTION NOT ESCALATED [{mid}]: concept '{cid}' in glossary must have "
                f"priority='p0_misconception' and must_test=true!"
            )
        covering = sorted(set(covered_by.get(cid, [])))
        p0_cards = [
            card_id
            for card_id in covering
            if card_id in card_by_id
            and (
                "priority::p0_misconception" in (card_by_id[card_id].get("tags") or [])
                or _parse_extra_dict(card_by_id[card_id]).get("priority") == "p0_misconception"
            )
        ]
        if not p0_cards:
            errors.append(
                f"UNCOVERED MISCONCEPTION [{mid}]: concept '{cid}' has 0 cards tagged 'priority::p0_misconception'!"
            )
        has_multi = any(_card_has_multi_angle(card_by_id[x]) for x in p0_cards if x in card_by_id)
        if len(covering) < 2 and not has_multi:
            errors.append(
                f"WEAK MISCONCEPTION GUARD [{mid}]: concept '{cid}' needs >=2 cards or a variant/multi-cloze P0 card to prevent relapse!"
            )
        results.append({"id": mid, "concept_id": cid, "p0_cards": p0_cards, "all_cards": covering})

    return results, errors


def build_priority_summary(cmap: dict[str, dict], covered_by: dict[str, list[str]]) -> dict[str, dict]:
    summary: dict[str, dict] = {}
    for tier in VALID_PRIORITIES:
        items = [cid for cid, c in cmap.items() if c.get("priority") == tier]
        if not items:
            continue
        covered = [cid for cid in items if covered_by.get(cid)]
        summary[tier] = {
            "total": len(items),
            "covered": len(covered),
            "coverage_pct": round(100.0 * len(covered) / len(items), 1),
            "uncovered": [cid for cid in items if not covered_by.get(cid)],
        }
    return summary


def check_text_fence(
    cmap: dict[str, dict],
    covered_by: dict[str, list[str]],
    deferred_terms: set[str],
    text: str,
    *,
    require_card_coverage: bool,
    allow_deferred: bool,
    label: str,
) -> list[str]:
    errors: list[str] = []
    alias_to_cid: dict[str, str] = {}
    for cid, c in cmap.items():
        for tok in [c["symbol"], *c.get("aliases", [])]:
            clean = tok.replace("{", "").replace("}", "").replace("\\", "")
            alias_to_cid[clean] = cid
            alias_to_cid[clean.upper()] = cid

    for acr in sorted(set(ACRONYM_RE.findall(text))):
        if acr in STRICT_UNIT_WHITELIST:
            continue
        if allow_deferred and acr in deferred_terms:
            continue
        cid = alias_to_cid.get(acr)
        if not cid:
            errors.append(
                f"UNREGISTERED ACRONYM in {label}: '{acr}' is not in glossary.json (or deferred list)!"
            )
        elif require_card_coverage and not covered_by.get(cid):
            errors.append(
                f"UNTESTED TERM LEAK in {label}: uses '{acr}' (concept '{cid}'), "
                f"which has 0 covering Anki cards!"
            )
    return errors


def check_source_backlinks(
    cards: list[dict],
    *,
    workspace_root: Path,
    pdf_dirs: list[Path] | None = None,
    require_source: bool = False,
) -> list[str]:
    """Verify SuperMemo-style `extra.source` backlinks exist and resolve cleanly."""
    errors: list[str] = []
    heading_cache: dict[Path, list[str]] = {}
    search_pdf_dirs = [workspace_root, *(pdf_dirs or [])]

    def get_headings(path: Path) -> list[str]:
        if path not in heading_cache:
            titles: list[str] = []
            for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
                m = HEADING_RE.match(line)
                if m:
                    titles.append(m.group(2).strip().casefold())
            heading_cache[path] = titles
        return heading_cache[path]

    for card in cards:
        cid = str(card.get("id") or "?")
        extra_obj = _parse_extra_dict(card)
        source = extra_obj.get("source")
        if source is None:
            if require_source:
                errors.append(
                    f"[{cid}] MISSING SOURCE BACKLINK: extra.source is required "
                    f"(anchor back to file/section, pdf/page, or session + offline excerpt)"
                )
            continue
        if not isinstance(source, dict):
            errors.append(f"[{cid}] extra.source must be a JSON object")
            continue

        label = str(source.get("label") or "").strip()
        excerpt = str(source.get("excerpt") or "").strip()
        file_ref = str(source.get("file") or "").strip()
        section = str(source.get("section") or "").strip()
        pdf_ref = str(source.get("pdf") or "").strip()
        page = source.get("page")
        session_ref = str(source.get("session") or "").strip()

        if not label:
            errors.append(f"[{cid}] extra.source.label must be non-empty")
        if not excerpt:
            errors.append(f"[{cid}] extra.source.excerpt must be non-empty (offline fallback)")
        if not (file_ref or pdf_ref or session_ref):
            errors.append(f"[{cid}] extra.source must specify at least one anchor: file, pdf, or session")

        if file_ref:
            try:
                resolved = (workspace_root / file_ref).resolve()
                resolved.relative_to(workspace_root.resolve())
            except (OSError, ValueError):
                errors.append(f"[{cid}] extra.source.file escapes workspace root: {file_ref!r}")
                resolved = None
            if resolved is not None:
                if not resolved.is_file():
                    errors.append(f"[{cid}] extra.source.file does not exist: {file_ref!r}")
                elif section:
                    sec_low = section.casefold()
                    if not any(sec_low == t or sec_low in t for t in get_headings(resolved)):
                        errors.append(
                            f"[{cid}] extra.source.section {section!r} not found as heading in {file_ref!r}"
                        )

        if pdf_ref:
            if not pdf_ref.lower().endswith(".pdf"):
                errors.append(f"[{cid}] extra.source.pdf must end with .pdf: {pdf_ref!r}")
            elif pdf_dirs is not None:
                found = False
                for root in search_pdf_dirs:
                    try:
                        cand = (root / pdf_ref).resolve()
                        cand.relative_to(root.resolve())
                        if cand.is_file():
                            found = True
                            break
                    except (OSError, ValueError):
                        continue
                if not found:
                    errors.append(f"[{cid}] extra.source.pdf not found: {pdf_ref!r}")
            if page is not None and (not isinstance(page, int) or isinstance(page, bool) or page <= 0):
                errors.append(f"[{cid}] extra.source.page must be a positive integer, got {page!r}")

        if session_ref and not SESSION_REF_RE.match(session_ref):
            errors.append(f"[{cid}] extra.source.session must match '<tool>:<id>#<step>', got {session_ref!r}")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--glossary", type=Path, required=True)
    parser.add_argument("--cards", type=Path, required=True)
    parser.add_argument("--misconceptions", type=Path, default=None, help="Optional misconceptions.json ledger")
    parser.add_argument("--coverage-map", type=Path, default=None)
    parser.add_argument("--workspace-root", type=Path, default=Path.cwd())
    parser.add_argument("--pdf-dir", type=Path, action="append", default=None)
    parser.add_argument("--prompt-text", type=str, default="")
    parser.add_argument("--require-source", action="store_true")
    parser.add_argument("--allow-monoculture", action="store_true")
    parser.add_argument("--summary", action="store_true", help="Print coverage x priority summary table")
    args = parser.parse_args()

    glossary = json.loads(args.glossary.read_text(encoding="utf-8"))
    cards = json.loads(args.cards.read_text(encoding="utf-8"))
    cov_map = (
        json.loads(args.coverage_map.read_text(encoding="utf-8"))
        if args.coverage_map and args.coverage_map.is_file()
        else None
    )

    cmap, deferred_terms, errors = validate_glossary(glossary)
    errors.extend(check_card_principles(cards))
    if not args.allow_monoculture:
        errors.extend(check_batch_diversity(cards))
    errors.extend(
        check_source_backlinks(
            cards,
            workspace_root=args.workspace_root,
            pdf_dirs=args.pdf_dir,
            require_source=args.require_source,
        )
    )
    covered_by, cov_errors = check_cards_coverage(cmap, cards, cov_map)
    errors.extend(cov_errors)
    misc_results: list[dict] = []
    if args.misconceptions and args.misconceptions.is_file():
        misc_payload = json.loads(args.misconceptions.read_text(encoding="utf-8"))
        misc_results, misc_errors = check_misconceptions_coverage(misc_payload, cmap, cards, covered_by)
        errors.extend(misc_errors)

    for c in cards:
        errors.extend(
            check_text_fence(
                cmap,
                covered_by,
                deferred_terms,
                _card_testable_text(c),
                require_card_coverage=False,
                allow_deferred=False,
                label=f"card {c.get('id')}",
            )
        )

    if args.prompt_text.strip():
        errors.extend(
            check_text_fence(
                cmap,
                covered_by,
                deferred_terms,
                args.prompt_text,
                require_card_coverage=True,
                allow_deferred=False,
                label="practice prompt",
            )
        )

    if errors:
        for e in errors:
            print(f"[ERROR] {e}", file=sys.stderr)
        return 1

    print(
        f"[OK] lint_coverage passed: {len(cmap)} concepts, {len(cards)} cards, "
        f"bridges, contrasts, variants, priority escalation, self-leak, CJK-in-math, and acronym fence verified."
    )
    prio_sum = build_priority_summary(cmap, covered_by)
    if args.summary and prio_sum:
        print("\nCoverage x Priority Summary:")
        for tier, info in prio_sum.items():
            print(f"  - {tier:<18}: {info['covered']}/{info['total']} ({info['coverage_pct']}%)")
    if args.summary and misc_results:
        print("\nMisconception Ledger (P0 Escalation):")
        for mr in misc_results:
            print(f"  - [{mr['id']}] {mr['concept_id']} -> P0 cards: {', '.join(mr['p0_cards'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
