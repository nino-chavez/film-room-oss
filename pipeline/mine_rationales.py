#!/usr/bin/env python3
"""Mine operator review rationales into action_tag events.

Deterministic regex pass over the latest-wins reel reviews. The vocabulary is
taxonomy.ACTION_TAGS — sourced from the operator's own words in the 113-clip
review pass; this script normalizes spelling/typos, it never invents terms.
Every event payload preserves the matched substring so the mapping is auditable.

Idempotent: rows carrying this script's provenance are replaced on re-run.

  python3 pipeline/mine_rationales.py [--db data/filmroom.db]
"""
import argparse
import json
import re
import sqlite3
from pathlib import Path

import taxonomy
from filmroom import DB_DEFAULT

PROV = taxonomy.provenance("mine_rationales.py")

# tag -> pattern over the lowercased rationale. Alternatives cover the operator's
# actual spellings ("emition", "almos tin", "double conact", "humourous").
RULES = {
    # play shape
    "pass_set_kill":      r"pass,? set,? kill",
    "rally":              r"\brally\b",
    "defensive_play":     r"defensive play",
    "solo_block":         r"solo block",
    "block_touch":        r"block touch",
    "missed_block":       r"missed block",
    "block":              r"\bblock",
    "ace_serve":          r"\bace\b",
    "sky_ball":           r"sky ?ball",
    "bounce_kill":        r"bounce kill",
    "joust":              r"\bjoust\b",
    "setter_play":        r"setter (kill|point)",
    "one_handed_set":     r"one handed set",
    "broken_play":        r"broken play",
    # moment / story
    "was_it_in":          r"was it in|landing in bounds|land(ed|s) in|almos ?tin"
                          r"|\balmost in\b|questionable|double con[t]?act",
    "humor":              r"humou?rous",
    "lowlight":           r"lowlight|\bfail\b",
    "celebration":        r"celebrat|emition|emotion|player reaction",
    "team_coverage":      r"hasn'?t had a highlight",
    # errors
    "service_error":      r"service error",
    "serve_receive_error": r"serve receive error",
    "player_error":       r"player error",
    "point_on_error":     r"won by (an )?error|earned on an error|point on error"
                          r"|errorless point",
    "net_violation":      r"net violation",
    # craft / routing. (?<!or ) keeps "no shake or jumpy camera" (a compliment,
    # C1960) from firing camera_issues.
    "clean_camera":       r"clean single|clean camera|no camera jumps|no shake"
                          r"|camera composition|close composition|single frame",
    "camera_issues":      r"shaky cam|sporadic focus|focus issues|(?<!or )jumpy camera",
    "slow_mo_candidate":  r"slow mo",
    "unusable":           r"unusable|nothing in frame",
    "b_roll":             r"b-roll",
    "compilation_cut":    r"compilation cut",
    "too_short":          r"too short",
}

assert set(RULES) <= set(taxonomy.ACTION_TAGS), \
    f"rules outside taxonomy: {set(RULES) - set(taxonomy.ACTION_TAGS)}"
COMPILED = {tag: re.compile(pat) for tag, pat in RULES.items()}
# a specific block tag makes the generic one redundant noise
BLOCK_SPECIFIC = {"solo_block", "block_touch", "missed_block"}


def tag_rationale(text: str) -> dict[str, str]:
    """Return {tag: matched substring} for one rationale."""
    low = text.lower()
    hits = {}
    for tag, rx in COMPILED.items():
        m = rx.search(low)
        if m:
            hits[tag] = m.group(0)
    if hits.keys() & BLOCK_SPECIFIC:
        hits.pop("block", None)
    return hits


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", type=Path, default=DB_DEFAULT)
    args = ap.parse_args()

    con = sqlite3.connect(args.db)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")

    rows = con.execute("""
        WITH latest AS (
          SELECT clip_id, MAX(id) AS max_id FROM reviews
          WHERE queue = 'reel' GROUP BY clip_id
        )
        SELECT r.id AS review_id, r.decision, r.rationale,
               c.id AS clip_id, c.label, c.source_id, c.start_s, c.end_s
        FROM reviews r
        JOIN latest l ON r.id = l.max_id
        JOIN clips c ON c.id = r.clip_id
        ORDER BY c.label
    """).fetchall()

    con.execute("DELETE FROM events WHERE provenance = ?", (PROV,))

    counts: dict[str, list[int]] = {t: [0, 0] for t in RULES}   # [picks, rejects]
    untagged, no_rationale = [], []
    n_events = 0
    for r in rows:
        if not (r["rationale"] or "").strip():
            no_rationale.append((r["label"], r["decision"]))
            continue
        hits = tag_rationale(r["rationale"])
        if not hits:
            untagged.append((r["label"], r["decision"], r["rationale"]))
            continue
        for tag, matched in hits.items():
            payload = json.dumps({"tag": tag, "decision": r["decision"],
                                  "matched": matched, "review_id": r["review_id"]})
            con.execute(
                "INSERT INTO events (source_id, clip_id, type, start_s, end_s,"
                " payload, provenance) VALUES (?, ?, 'action_tag', ?, ?, ?, ?)",
                (r["source_id"], r["clip_id"], r["start_s"], r["end_s"],
                 payload, PROV))
            counts[tag][r["decision"] == "reject"] += 1
            n_events += 1
    con.commit()

    print(f"{n_events} action_tag events from {len(rows)} reviewed clips "
          f"(provenance {PROV})\n")
    print(f"{'tag':<20} {'picks':>5} {'rejects':>7}")
    for tag, (p, rej) in sorted(counts.items(), key=lambda kv: -sum(kv[1])):
        if p + rej:
            print(f"{tag:<20} {p:>5} {rej:>7}")
    if untagged:
        print(f"\nno tag matched ({len(untagged)}) — carries no action info or "
              "needs a new rule:")
        for label, dec, txt in untagged:
            print(f"  {label} [{dec}] {txt}")
    if no_rationale:
        print(f"\nno rationale ({len(no_rationale)}): "
              + ", ".join(f"{l} [{d}]" for l, d in no_rationale))


if __name__ == "__main__":
    main()
