#!/usr/bin/env python3
"""Read-only Anki leech, parked-card, review-load, and diversity auditor.

Scans local Anki SQLite (`collection.anki2`) safely via read-only immutable URI
(works while Anki Desktop is running) and surfaces:
1. Card-type & variant diversity per subdeck (catches 100% single-fill monoculture).
2. Parked cards across all devices synced via AnkiWeb: native suspended (`queue=-1`),
   buried (`queue=-2/-3`), and flagged (`flags 1..7`) cards sorted by `mod` desc.
3. Review load & backlog telemetry (`due_today`, `due_next_7d`, `avg_daily_7d`,
   `new_cards`, `suspended_cards`, and per-top-deck breakdown) from `col.crt` + `cards.due`.
4. Leech & high-friction cards: suspended, buried, flagged, `tag:leech`, Again>=N,
   Hard>=N, or slow avg response time.
5. Native Anki Custom Study / Filtered Deck search strings for targeted review.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import time
from typing import Any

CLOZE_RE = re.compile(r"\{\{c(\d+)::(.*?)\}\}", re.DOTALL)

NATIVE_FLAG_NAMES: dict[int, str] = {
    1: "red",
    2: "orange",
    3: "green",
    4: "blue",
    5: "pink",
    6: "turquoise",
    7: "purple",
}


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
    if "col" not in tables:
        return {}
    row = cur.execute("SELECT decks FROM col").fetchone()
    if not row:
        return {}
    raw = json.loads(row[0])
    return {int(k): str(v.get("name", "")) for k, v in raw.items()}


def load_collection_crt(cur: sqlite3.Cursor) -> int | None:
    tables = {r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "col" not in tables:
        return None
    cols = {r[1] for r in cur.execute("PRAGMA table_info(col)")}
    if "crt" not in cols:
        return None
    row = cur.execute("SELECT crt FROM col LIMIT 1").fetchone()
    if not row or row[0] is None:
        return None
    return int(row[0])


def format_mod_iso(mod_ts: int) -> str:
    if mod_ts <= 0:
        return ""
    return datetime.fromtimestamp(mod_ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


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


def _empty_load_bucket() -> dict[str, Any]:
    return {
        "total": 0,
        "due_today": 0,
        "due_next_7d": 0,
        "new_cards": 0,
        "suspended_cards": 0,
        "buried_cards": 0,
    }


def _record_card_load(
    bucket: dict[str, Any],
    *,
    queue: int,
    due: int,
    has_due: bool,
    today_day: int | None,
) -> None:
    bucket["total"] += 1
    if queue == 0:
        bucket["new_cards"] += 1
    elif queue == -1:
        bucket["suspended_cards"] += 1
    elif queue in (-2, -3):
        bucket["buried_cards"] += 1
    elif queue == 1:
        # Intraday learning cards are due today (and within the 7-day window).
        bucket["due_today"] += 1
        bucket["due_next_7d"] += 1
    elif queue in (2, 3) and has_due and today_day is not None:
        # Review (queue=2) and day-learn (queue=3) store due as day index since col.crt.
        if due <= today_day:
            bucket["due_today"] += 1
            bucket["due_next_7d"] += 1
        elif due <= today_day + 7:
            bucket["due_next_7d"] += 1


def run_audit(
    db_path: Path,
    deck_prefix: str,
    *,
    min_again: int = 2,
    min_hard: int = 2,
    min_avg_sec: float = 25.0,
    now_ts: int | None = None,
    attempts_log: Path | None = None,
) -> dict[str, Any]:
    con = sqlite3.connect(f"file:{db_path.resolve()}?mode=ro&immutable=1", uri=True)
    cur = con.cursor()
    decks = load_decks(cur)
    col_crt = load_collection_crt(cur)
    ref_now = int(now_ts if now_ts is not None else time.time())
    today_day = max(0, (ref_now - col_crt) // 86400) if col_crt is not None else None

    target_dids: dict[int, str] = {}
    for did, dname in decks.items():
        if not deck_prefix or dname == deck_prefix or dname.startswith(f"{deck_prefix}::"):
            target_dids[did] = dname

    card_cols = {r[1] for r in cur.execute("PRAGMA table_info(cards)")}
    has_due = "due" in card_cols
    due_expr = "due" if has_due else "0"
    type_expr = "type" if "type" in card_cols else "0"
    flags_expr = "flags" if "flags" in card_cols else "0"
    mod_expr = "mod" if "mod" in card_cols else "0"

    cards_map: dict[int, dict[str, Any]] = {}
    for cid, nid, did, ivl, lapses, reps, queue, due, ctype_num, flags, mod_ts in cur.execute(
        f"SELECT id, nid, did, ivl, lapses, reps, queue, {due_expr}, {type_expr}, {flags_expr}, {mod_expr} FROM cards"
    ):
        if did in target_dids:
            flag_num = int(flags) & 7
            cards_map[int(cid)] = {
                "card_id": int(cid),
                "note_id": int(nid),
                "deck": target_dids[did],
                "ivl": int(ivl),
                "lapses": int(lapses),
                "reps": int(reps),
                "queue": int(queue),
                "due": int(due),
                "card_type": int(ctype_num),
                "flag": flag_num,
                "flag_name": NATIVE_FLAG_NAMES.get(flag_num, ""),
                "mod": int(mod_ts),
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
        notes_field = parts[5].strip() if len(parts) > 5 else ""
        extra = parts[6].strip() if len(parts) > 6 else ""
        notes_map[int(nid)] = {
            "code": card_code,
            "type": ctype,
            "question": question,
            "answer": answer,
            "notes": notes_field,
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
    parked_cards: list[dict[str, Any]] = []
    mistake_notes: list[dict[str, Any]] = []
    parked_suspended = 0
    parked_buried = 0
    parked_flagged = 0
    flag_counts: Counter[int] = Counter()

    overall_load = _empty_load_bucket()
    top_deck_loads: dict[str, dict[str, Any]] = defaultdict(_empty_load_bucket)

    for cid, c in cards_map.items():
        n = notes_map.get(c["note_id"])
        if not n:
            continue
        ctype = n["type"]
        dname = c["deck"]
        top_deck = dname.split("::", 1)[0]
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

        _record_card_load(
            overall_load,
            queue=c["queue"],
            due=c["due"],
            has_due=has_due,
            today_day=today_day,
        )
        _record_card_load(
            top_deck_loads[top_deck],
            queue=c["queue"],
            due=c["due"],
            has_due=has_due,
            today_day=today_day,
        )

        mod_iso = format_mod_iso(c["mod"])
        flag_num = c["flag"]
        flag_name = c["flag_name"]

        mistake_lines = re.findall(r"\[错因[^\]]*\][^<\n]+", n.get("notes", ""))
        if mistake_lines:
            mistake_notes.append({
                "card_id": cid,
                "note_id": c["note_id"],
                "code": n["code"],
                "deck": dname,
                "modified_at": mod_iso,
                "entries": [ln.strip() for ln in mistake_lines],
                "question": n["question"][:110],
            })

        parked_status: list[str] = []
        if c["queue"] == -1:
            parked_status.append("suspended")
            parked_suspended += 1
        elif c["queue"] in (-2, -3):
            parked_status.append("buried")
            parked_buried += 1
        if flag_num > 0:
            parked_status.append(f"flag:{flag_name}")
            parked_flagged += 1
            flag_counts[flag_num] += 1

        if parked_status:
            parked_cards.append({
                "card_id": cid,
                "note_id": c["note_id"],
                "code": n["code"],
                "type": ctype,
                "card_type": c["card_type"],
                "deck": dname,
                "queue": c["queue"],
                "status": parked_status,
                "flag": flag_num,
                "flag_name": flag_name,
                "mod": c["mod"],
                "modified_at": mod_iso,
                "due": c["due"],
                "ivl_days": c["ivl"],
                "lapses": c["lapses"],
                "reps": c["reps"],
                "tags": n["tags"],
                "question": n["question"][:140],
                "answer": n["answer"][:80],
            })

        reasons: list[str] = []
        severity = 0
        if c["queue"] in (-2, -3):
            reasons.append("BURIED")
            severity += 100
        if c["queue"] == -1:
            reasons.append("SUSPENDED")
            severity += 100
        if flag_num > 0:
            reasons.append(f"FLAG={flag_name}({flag_num})")
            severity += 60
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
                "flag": flag_num,
                "flag_name": flag_name,
                "modified_at": mod_iso,
                "tags": n["tags"],
                "question": n["question"][:110],
                "answer": n["answer"][:60],
            })

    flagged.sort(key=lambda x: (-x["severity"], -x["again"], -x["avg_sec"], x["code"]))
    parked_cards.sort(key=lambda x: (-x["mod"], x["deck"], x["code"], x["card_id"]))

    monoculture_decks = [
        d for d, st in sorted(subdeck_stats.items())
        if st["total"] >= 15
        and st["types"].get("fill", 0) == st["total"]
        and st["multi_cloze"] == 0
        and st["variants"] == 0
    ]

    by_top_deck = {
        td: {
            **bucket,
            "avg_daily_7d": round(bucket["due_next_7d"] / 7.0, 1),
        }
        for td, bucket in sorted(top_deck_loads.items())
    }

    parked_summary = {
        "total": len(parked_cards),
        "suspended": parked_suspended,
        "buried": parked_buried,
        "flagged": parked_flagged,
        "flags": {name: flag_counts[num] for num, name in NATIVE_FLAG_NAMES.items()},
        "by_flag_num": {str(num): flag_counts[num] for num in NATIVE_FLAG_NAMES},
    }

    review_load = {
        "today_day": today_day,
        "due_today": overall_load["due_today"],
        "due_next_7d": overall_load["due_next_7d"],
        "avg_daily_7d": round(overall_load["due_next_7d"] / 7.0, 1),
        "new_cards": overall_load["new_cards"],
        "suspended_cards": overall_load["suspended_cards"],
        "buried_cards": overall_load["buried_cards"],
        "by_top_deck": by_top_deck,
    }

    attempt_summary: dict[str, Any] = {
        "log_path": str(attempts_log) if attempts_log else "",
        "total_attempts": 0,
        "wrong_or_review": 0,
        "by_code": {},
    }
    if attempts_log is not None and attempts_log.is_file():
        by_code: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for raw_ln in attempts_log.read_text(encoding="utf-8", errors="ignore").splitlines():
            raw_ln = raw_ln.strip()
            if not raw_ln:
                continue
            try:
                rec = json.loads(raw_ln)
            except json.JSONDecodeError:
                continue
            if not isinstance(rec, dict):
                continue
            rec_deck = str(rec.get("deck") or "")
            if deck_prefix and rec_deck and rec_deck != deck_prefix and not rec_deck.startswith(f"{deck_prefix}::"):
                continue
            attempt_summary["total_attempts"] += 1
            outcome = str(rec.get("outcome") or "")
            if outcome in {"wrong", "self"}:
                attempt_summary["wrong_or_review"] += 1
            code = str(rec.get("code") or "?")
            by_code[code].append({
                "ts": str(rec.get("ts") or "")[:16],
                "outcome": outcome,
                "confidence": str(rec.get("confidence") or ""),
                "items": rec.get("items") or [],
            })
        attempt_summary["by_code"] = {k: v[-5:] for k, v in sorted(by_code.items())}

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
        "parked_summary": parked_summary,
        "parked_cards": parked_cards,
        "mistake_notes": mistake_notes,
        "attempt_summary": attempt_summary,
        "review_load": review_load,
        "flagged_count": len(flagged),
        "flagged": flagged,
        "native_cram_queries": {
            "weak_and_unseen": f"{deck_query}(is:new OR is:buried OR rated:14:1 OR rated:14:2)",
            "fsrs_low_stability": f"{deck_query}(prop:s<5 OR prop:d>6)",
            "pitfall_and_contrast": f"{deck_query}(tag:pitfall OR tag:contrast OR tag:variant)",
            "parked_and_flagged": f"{deck_query}(is:suspended OR is:buried OR -flag:0)",
        },
    }


def _format_flag_breakdown(flags: dict[str, int]) -> str:
    parts = [f"{num}={name}:{flags.get(name, 0)}" for num, name in NATIVE_FLAG_NAMES.items() if flags.get(name, 0) > 0]
    return ", ".join(parts) if parts else "none"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deck", default="", help="Deck name prefix (omit for all decks)")
    parser.add_argument("--db", type=Path, default=None, help="Explicit path to collection.anki2")
    parser.add_argument("--min-again", type=int, default=2, help="Flag cards with Again >= N (default: 2)")
    parser.add_argument("--min-hard", type=int, default=2, help="Flag cards with Hard >= N (default: 2)")
    parser.add_argument("--min-avg-sec", type=float, default=25.0, help="Flag cards with avg answer time >= N s (default: 25)")
    parser.add_argument("--top", type=int, default=25, help="Max cards to print in text mode")
    parser.add_argument("--attempts-log", type=Path, default=None, help="Optional desktop attempt_history.jsonl path")
    parser.add_argument("--parked-only", action="store_true", help="Show only native parked cards (suspended, buried, flagged)")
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
            attempts_log=args.attempts_log,
        )
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    if args.parked_only:
        if args.json:
            slim = {
                "db": report["db"],
                "deck_prefix": report["deck_prefix"],
                "total_cards": report["total_cards"],
                "parked_summary": report["parked_summary"],
                "parked_cards": report["parked_cards"],
                "review_load": report["review_load"],
            }
            print(json.dumps(slim, ensure_ascii=False, indent=2))
            return 0
        ps = report["parked_summary"]
        rl = report["review_load"]
        print(f"=== Anki Parked Cards ({report['deck_prefix']}) ===")
        print(
            f"Parked: {ps['total']} (suspended={ps['suspended']}, buried={ps['buried']}, "
            f"flagged={ps['flagged']}) | Flags: {_format_flag_breakdown(ps['flags'])}"
        )
        print(
            f"Review Load: due_today={rl['due_today']} | due_next_7d={rl['due_next_7d']} "
            f"(avg {rl['avg_daily_7d']}/d) | new={rl['new_cards']} | suspended={rl['suspended_cards']}"
        )
        shown = min(args.top, len(report["parked_cards"]))
        if shown == 0:
            print("\nNo suspended, buried, or flagged cards found.")
        else:
            print(f"\nMost recently modified parked cards (showing {shown}/{len(report['parked_cards'])}):")
            for idx, item in enumerate(report["parked_cards"][: args.top], 1):
                st_str = ",".join(item["status"])
                mod_str = item["modified_at"][:10] if item["modified_at"] else "unknown"
                tags_str = f" tags={' '.join(item['tags'])}" if item["tags"] else ""
                print(
                    f"  {idx:2d}. [{item['code']}|{item['type']}] ({st_str}) "
                    f"mod={mod_str} lapses={item['lapses']} reps={item['reps']} {item['deck']}{tags_str}"
                )
                print(f"      Q: {item['question']}")
        return 0

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    rl = report["review_load"]
    ps = report["parked_summary"]
    print(f"=== Anki Leech & Diversity Audit ({report['deck_prefix']}) ===")
    print(f"Cards: {report['total_cards']} | Revlog: {report['total_revlog']} {report['ease_totals']}")
    print(f"Types: {report['type_totals']}")
    print(
        f"Review Load: due_today={rl['due_today']} | due_next_7d={rl['due_next_7d']} "
        f"(avg {rl['avg_daily_7d']}/d) | new={rl['new_cards']} | "
        f"suspended={rl['suspended_cards']} | buried={rl['buried_cards']}"
    )
    if rl["by_top_deck"]:
        for td, b in rl["by_top_deck"].items():
            print(
                f"  - {td}: total={b['total']} due_today={b['due_today']} "
                f"due_7d={b['due_next_7d']} ({b['avg_daily_7d']}/d) new={b['new_cards']} "
                f"susp={b['suspended_cards']}"
            )
    print(
        f"Parked: {ps['total']} (suspended={ps['suspended']}, buried={ps['buried']}, "
        f"flagged={ps['flagged']}) | Flags: {_format_flag_breakdown(ps['flags'])}"
    )
    if report["mistake_notes"]:
        print(f"Mistake Notes ([错因] in native notes): {len(report['mistake_notes'])} card(s)")
        for mn in report["mistake_notes"][:10]:
            print(f"  - [{mn['code']}] {mn['deck']}: {' ; '.join(mn['entries'])}")
    att = report["attempt_summary"]
    if att["total_attempts"] > 0:
        print(
            f"Desktop Attempts: {att['total_attempts']} total, "
            f"{att['wrong_or_review']} wrong/review across {len(att['by_code'])} card(s)"
        )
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
