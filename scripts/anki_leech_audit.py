#!/usr/bin/env python3
"""Read-only Anki leech, high-friction, and card-diversity auditor.

Scans local Anki SQLite (`collection.anki2`) safely via read-only immutable URI
(works while Anki Desktop is running) and surfaces:
1. Card-type & variant diversity per subdeck (catches 100% single-fill monoculture).
2. Leech & high-friction cards: buried, suspended, tag:leech, Again>=N, Hard>=N, or slow avg time.
3. Native Anki Custom Study / Filtered Deck search strings for targeted review.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
from typing import Any

CLOZE_RE = re.compile(r"\{\{c(\d+)::(.*?)\}\}", re.DOTALL)


def _candidate_anki_roots() -> list[Path]:
    home = Path.home()
    roots = [
        home / "Library" / "Application Support" / "Anki2",  # macOS
        home / ".local" / "share" / "Anki2",                 # Linux
    ]
    appdata = os.environ.get("APPDATA")
    if appdata:
        roots.append(Path(appdata) / "Anki2")                # Windows
    return roots


def find_anki_db(explicit: Path | None = None) -> Path:
    if explicit is not None:
        if not explicit.is_file():
            raise FileNotFoundError(f"Anki database not found: {explicit}")
        return explicit
    candidates: list[Path] = []
    for base in _candidate_anki_roots():
        if base.is_dir():
            candidates.extend(p for p in base.glob("*/collection.anki2") if p.is_file())
    if not candidates:
        raise FileNotFoundError(
            "No Anki collection.anki2 found in default OS profile paths; pass --db <path>."
        )
    candidates.sort(key=lambda p: p.stat().st_size, reverse=True)
    return candidates[0]


def load_decks(cur: sqlite3.Cursor) -> dict[int, str]:
    tables = {r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "decks" in tables:
        return {
            int(did): str(name).replace("\x1f", "::")
            for did, name in cur.execute("SELECT id, name FROM decks")
        }
    row = cur.execute("SELECT decks FROM col").fetchone()
    if not row:
        return {}
    raw = json.loads(row[0])
    return {int(k): str(v.get("name", "")) for k, v in raw.items()}


def inspect_variant_features(question: str, extra_raw: str) -> tuple[bool, bool]:
    """Return (has_multi_cloze, has_extra_variants)."""
    cloze_matches = CLOZE_RE.findall(question)
    has_multi_cloze = len(cloze_matches) >= 2
    has_variants = False
    if extra_raw.strip():
        try:
            obj = json.loads(extra_raw)
            if isinstance(obj, dict):
                v = obj.get("variants")
                if isinstance(v, list) and len(v) > 0:
                    has_variants = True
                if obj.get("cloze_mode") == "random_one" and has_multi_cloze:
                    has_variants = True
        except json.JSONDecodeError:
            pass
    return has_multi_cloze, has_variants


def run_audit(
    db_path: Path,
    deck_prefix: str,
    *,
    min_again: int = 2,
    min_hard: int = 2,
    min_avg_sec: float = 25.0,
) -> dict[str, Any]:
    con = sqlite3.connect(f"file:{db_path.resolve()}?mode=ro&immutable=1", uri=True)
    cur = con.cursor()
    decks = load_decks(cur)

    target_dids: dict[int, str] = {}
    for did, dname in decks.items():
        if not deck_prefix or dname == deck_prefix or dname.startswith(f"{deck_prefix}::"):
            target_dids[did] = dname

    cards_map: dict[int, dict[str, Any]] = {}
    for cid, nid, did, ivl, lapses, reps, queue in cur.execute(
        "SELECT id, nid, did, ivl, lapses, reps, queue FROM cards"
    ):
        if did in target_dids:
            cards_map[int(cid)] = {
                "card_id": int(cid),
                "note_id": int(nid),
                "deck": target_dids[did],
                "ivl": int(ivl),
                "lapses": int(lapses),
                "reps": int(reps),
                "queue": int(queue),
            }

    needed_nids = {c["note_id"] for c in cards_map.values()}
    notes_map: dict[int, dict[str, Any]] = {}
    for nid, tags_str, flds in cur.execute("SELECT id, tags, flds FROM notes"):
        if int(nid) not in needed_nids:
            continue
        parts = str(flds).split("\x1f")
        card_code = parts[0].strip() if len(parts) > 0 else str(nid)
        ctype = parts[1].strip() if len(parts) > 1 else "unknown"
        question = parts[2].strip() if len(parts) > 2 else ""
        answer = parts[4].strip() if len(parts) > 4 else ""
        extra = parts[6].strip() if len(parts) > 6 else ""
        notes_map[int(nid)] = {
            "code": card_code,
            "type": ctype,
            "question": question,
            "answer": answer,
            "extra": extra,
            "tags": [t for t in str(tags_str).split() if t],
        }

    again_cnt: Counter[int] = Counter()
    hard_cnt: Counter[int] = Counter()
    total_cnt: Counter[int] = Counter()
    time_ms_sum: defaultdict[int, int] = defaultdict(int)
    ease_totals: Counter[int] = Counter()

    for cid, ease, time_ms in cur.execute("SELECT cid, ease, time FROM revlog"):
        icid = int(cid)
        if icid not in cards_map:
            continue
        iease = int(ease)
        ease_totals[iease] += 1
        total_cnt[icid] += 1
        time_ms_sum[icid] += int(time_ms)
        if iease == 1:
            again_cnt[icid] += 1
        elif iease == 2:
            hard_cnt[icid] += 1

    con.close()

    type_totals: Counter[str] = Counter()
    subdeck_stats: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"total": 0, "types": Counter(), "multi_cloze": 0, "variants": 0, "unseen": 0}
    )
    flagged: list[dict[str, Any]] = []

    for cid, c in cards_map.items():
        n = notes_map.get(c["note_id"])
        if not n:
            continue
        ctype = n["type"]
        dname = c["deck"]
        has_mc, has_var = inspect_variant_features(n["question"], n["extra"])

        type_totals[ctype] += 1
        st = subdeck_stats[dname]
        st["total"] += 1
        st["types"][ctype] += 1
        if has_mc:
            st["multi_cloze"] += 1
        if has_var:
            st["variants"] += 1
        if c["reps"] == 0:
            st["unseen"] += 1

        reasons: list[str] = []
        severity = 0
        if c["queue"] == -3:
            reasons.append("BURIED")
            severity += 100
        if c["queue"] == -1:
            reasons.append("SUSPENDED")
            severity += 100
        if "leech" in n["tags"]:
            reasons.append("LEECH_TAG")
            severity += 90
        ag = again_cnt[cid]
        hd = hard_cnt[cid]
        tot = total_cnt[cid]
        avg_s = round((time_ms_sum[cid] / tot) / 1000.0, 1) if tot > 0 else 0.0
        if ag >= min_again:
            reasons.append(f"AGAIN={ag}")
            severity += ag * 25
        if hd >= min_hard:
            reasons.append(f"HARD={hd}")
            severity += hd * 10
        if tot >= 2 and avg_s >= min_avg_sec:
            reasons.append(f"SLOW={avg_s}s")
            severity += int(avg_s)

        if reasons:
            flagged.append({
                "severity": severity,
                "code": n["code"],
                "type": ctype,
                "deck": dname,
                "reasons": reasons,
                "again": ag,
                "hard": hd,
                "reviews": tot,
                "lapses": c["lapses"],
                "ivl_days": c["ivl"],
                "avg_sec": avg_s,
                "question": n["question"][:110],
                "answer": n["answer"][:60],
            })

    flagged.sort(key=lambda x: (-x["severity"], -x["again"], -x["avg_sec"], x["code"]))

    monoculture_decks = [
        d for d, st in sorted(subdeck_stats.items())
        if st["total"] >= 15
        and st["types"].get("fill", 0) == st["total"]
        and st["multi_cloze"] == 0
        and st["variants"] == 0
    ]

    deck_query = f'deck:"{deck_prefix}" ' if deck_prefix else ""
    return {
        "db": str(db_path),
        "deck_prefix": deck_prefix or "(all)",
        "total_cards": len(cards_map),
        "total_revlog": sum(ease_totals.values()),
        "ease_totals": {
            "again": ease_totals[1],
            "hard": ease_totals[2],
            "good": ease_totals[3],
            "easy": ease_totals[4],
        },
        "type_totals": dict(type_totals),
        "monoculture_decks": monoculture_decks,
        "subdecks": {
            d: {
                "total": st["total"],
                "types": dict(st["types"]),
                "multi_cloze": st["multi_cloze"],
                "variants": st["variants"],
                "unseen": st["unseen"],
            }
            for d, st in sorted(subdeck_stats.items())
        },
        "flagged_count": len(flagged),
        "flagged": flagged,
        "native_cram_queries": {
            "weak_and_unseen": f"{deck_query}(is:new OR is:buried OR rated:14:1 OR rated:14:2)",
            "fsrs_low_stability": f"{deck_query}(prop:s<5 OR prop:d>6)",
            "pitfall_and_contrast": f"{deck_query}(tag:pitfall OR tag:contrast OR tag:variant)",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deck", default="", help="Deck name prefix (omit for all decks)")
    parser.add_argument("--db", type=Path, default=None, help="Explicit path to collection.anki2")
    parser.add_argument("--min-again", type=int, default=2, help="Flag cards with Again >= N (default: 2)")
    parser.add_argument("--min-hard", type=int, default=2, help="Flag cards with Hard >= N (default: 2)")
    parser.add_argument("--min-avg-sec", type=float, default=25.0, help="Flag cards with avg answer time >= N s (default: 25)")
    parser.add_argument("--top", type=int, default=25, help="Max flagged cards to print in text mode")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args()

    try:
        db = find_anki_db(args.db)
        report = run_audit(
            db,
            args.deck.strip(),
            min_again=args.min_again,
            min_hard=args.min_hard,
            min_avg_sec=args.min_avg_sec,
        )
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    print(f"=== Anki Leech & Diversity Audit ({report['deck_prefix']}) ===")
    print(f"Cards: {report['total_cards']} | Revlog: {report['total_revlog']} {report['ease_totals']}")
    print(f"Types: {report['type_totals']}")
    if report["monoculture_decks"]:
        print(
            f"\n[WARN] Single-fill monoculture decks (>=15 cards, 0 variants/multi-cloze): "
            f"{len(report['monoculture_decks'])}"
        )
        for d in report["monoculture_decks"]:
            print(f"  - {d} ({report['subdecks'][d]['total']} fill)")

    print(
        f"\nFlagged high-friction / leech cards: {report['flagged_count']} "
        f"(showing top {min(args.top, report['flagged_count'])})"
    )
    for idx, item in enumerate(report["flagged"][: args.top], 1):
        tags = ",".join(item["reasons"])
        print(f"  {idx:2d}. [{item['code']}|{item['type']}] ({tags}) {item['deck']}")
        print(f"      Q: {item['question']}")

    print("\nNative Anki Custom Study / Filtered Deck queries:")
    for name, q in report["native_cram_queries"].items():
        print(f"  - {name}: {q}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
