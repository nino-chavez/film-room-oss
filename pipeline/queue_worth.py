#!/usr/bin/env python3
"""Queue-worth governance (F14) — which decided clips have been sitting too
long, and what the operator said about them.

  python3 queue_worth.py [--db ...] [--event jpo]      # the list, as text

WHY THIS EXISTS: every gate film-room ships measures COMPLIANCE — rights
recorded, copy approved, files on the mount. Nothing measures WORTH. The
evidence is a neighbouring queue where 74 of 82 reels sat past due, each one
green on every mechanical check, none of them ever judged
(the 2026-07-21 workflow encounter, §3). A flag and a review list —
never an ML worth-scorer. Judgment stays human (the ranker's AUC 0.546 is the
standing negative result).

DESIGN NOTE — what counts as "a deliverable" (the join the feature plan asked
to have written down):

  The plan's unit was "approved caption + rendered artifact." The substrate says
  otherwise: there are ZERO caption rows in any DB — the development one, the
  golden fixture, the operator's real 526-clip library. Anchoring the queue on
  captions would have shipped a list that is empty by construction, which is the
  same failure as the past-due queue nobody looked at.

  So the unit is THE DECIDED CLIP, and its destination comes from the decision
  the operator already makes in the review pass:
      pick -> social   (posted one at a time — the drip that lapsed)
      keep -> album    (delivered to the club's gallery as a batch)

  The queue is DERIVED, never stored. A registry table would need every producer
  path to remember to write to it, and the first path that forgot would make the
  queue quietly wrong. Decisions and jobs are already in the substrate; this
  module is a reader over them (DP-4).

  THE CLOCK RUNS ON THE FOOTAGE, NOT ON THE DECISION. An item's age is measured
  from the event's shot date, because the operator's actual question is "is this
  still worth posting," and what decays is the footage's moment — a clip triaged
  today from a tournament six weeks ago is already late, and a decided_at clock
  would call it brand new. Once a human judges an item, the clock re-arms from
  THAT date: we looked, we said it still matters, ask again in a window.

  "Shipped" is per destination and reuses filmroom.done_jobs (dry runs excluded,
  one definition shared with the delivery report and the scope aid). Unreviewed
  footage is NOT in this queue — 234 clips of event-03 have no decisions
  at all, which is an ingest backlog, a different question, and the report says
  so out loud rather than leaving them silently uncounted.
"""
import argparse
import datetime
import sqlite3
import sys
from pathlib import Path

import taxonomy
from filmroom import DB_DEFAULT, connect, done_jobs, freshness_windows

# What has to have happened for an item to have left the machine. Distinct from
# filmroom.DELIVERY_JOB_TYPES (which answers "did the CLUB receive something",
# the turnaround question): a rendered reel has not reached the club, but the
# picks in it are out of the queue — they became an artifact.
SHIP_JOBS = {"social": ("render_reel",),
             "album": ("album_publish", "drive_copy")}

DEST_OF_DECISION = {"pick": "social", "keep": "album"}


def _days_between(d0: str, d1: str) -> int | None:
    try:
        a = datetime.date.fromisoformat(str(d0)[:10])
        b = datetime.date.fromisoformat(str(d1)[:10])
    except (ValueError, TypeError):
        return None
    return (b - a).days


def _shipped(con: sqlite3.Connection, event: str) -> dict:
    """Per destination: when this event's items left the machine (or None)."""
    jobs = done_jobs(con, event)
    out = {}
    for dest, types in SHIP_JOBS.items():
        ats = [jobs[t]["at"] for t in types if t in jobs and jobs[t]["at"]]
        out[dest] = min(ats) if ats else None
    return out


def queue(con: sqlite3.Connection, event: str | None = None,
          today: datetime.date | None = None) -> list[dict]:
    """Every decided-and-unshipped item with its state. `today` is a parameter
    so the lapse logic is testable without waiting for the calendar."""
    # UTC, matching the substrate's own clock (every decided_at is SQLite's
    # datetime('now'), which is UTC) — a local today() reads a verdict recorded
    # minutes ago as being from tomorrow, and the item's age goes negative.
    today = today or datetime.datetime.now(datetime.timezone.utc).date()
    windows = freshness_windows()
    rows = con.execute(
        """SELECT c.id, c.label, c.proxy_path, s.event_name AS event, s.shot_date,
                  (SELECT decision FROM reviews WHERE clip_id = c.id
                   ORDER BY decided_at DESC, id DESC LIMIT 1) AS decision
           FROM clips c JOIN sources s ON s.id = c.source_id
           WHERE (?1 IS NULL OR s.event_name = ?1)
           ORDER BY s.event_name, c.label""", (event,)).fetchall()

    verdicts = {}
    for v in con.execute(
            """SELECT clip_id, destination, verdict, rationale, window_days,
                      decided_at FROM worth_reviews w
               WHERE w.id = (SELECT MAX(id) FROM worth_reviews
                             WHERE clip_id = w.clip_id
                               AND destination = w.destination)"""):
        verdicts[(v["clip_id"], v["destination"])] = dict(v)

    ship_cache, out = {}, []
    for r in rows:
        dest = DEST_OF_DECISION.get(r["decision"])
        if not dest:
            continue                      # rejected, or never decided
        ev = r["event"]
        if ev not in ship_cache:
            ship_cache[ev] = _shipped(con, ev)
        shipped_at = ship_cache[ev][dest]
        v = verdicts.get((r["id"], dest))

        # The clock: footage age, re-armed by the last human look.
        anchor = (v["decided_at"] if v else r["shot_date"]) or r["shot_date"]
        window = (v["window_days"] if v and v["window_days"] else windows[dest])
        age = _days_between(anchor, today.isoformat()) if anchor else None

        if shipped_at:
            state = "shipped"
        elif v and v["verdict"] == "retire":
            state = "retired"
        elif age is None:
            # No shot date and never judged — undatable, so it can neither be
            # called fresh nor lapsed. Surfaced, never silently dropped.
            state = "undated"
        elif age > window:
            state = "lapsed"
        elif v and v["verdict"] == "rework":
            state = "rework"
        else:
            state = "fresh"
        out.append({
            "clip_id": r["id"], "label": r["label"], "event": ev,
            # the console shows the clip while asking whether it is still worth
            # publishing — a worth pass over labels alone is a rubber stamp
            "proxy_path": r["proxy_path"] or "",
            "shot_date": r["shot_date"] or "", "destination": dest,
            "decision": r["decision"], "state": state, "age_days": age,
            "window_days": window, "shipped_at": shipped_at,
            "verdict": v["verdict"] if v else None,
            "verdict_at": v["decided_at"] if v else None,
            "rationale": (v or {}).get("rationale") or "",
        })
    return out


def health(con: sqlite3.Connection, event: str | None = None,
           today: datetime.date | None = None) -> dict:
    """Queue health for the delivery and season reports: counts by state, the
    oldest lapsed item, and the unreviewed footage this queue deliberately
    cannot speak for."""
    items = queue(con, event, today)
    counts = {}
    for it in items:
        counts[it["state"]] = counts.get(it["state"], 0) + 1
    lapsed = [i for i in items if i["state"] == "lapsed"]
    lapsed.sort(key=lambda i: i["age_days"], reverse=True)
    unreviewed = con.execute(
        """SELECT COUNT(*) AS n FROM clips c JOIN sources s ON s.id = c.source_id
           WHERE (?1 IS NULL OR s.event_name = ?1)
             AND NOT EXISTS (SELECT 1 FROM reviews WHERE clip_id = c.id)""",
        (event,)).fetchone()["n"]
    return {"counts": counts, "total": len(items),
            "oldest_lapsed": lapsed[0] if lapsed else None,
            "unreviewed": unreviewed}


def record(con: sqlite3.Connection, clip_id: int, destination: str,
           verdict: str, rationale: str = "",
           window_days: int | None = None) -> None:
    """Append a worth judgment. Vocabulary is validated here as well as by the
    schema CHECK so a bad word fails as a message, not a constraint trace."""
    if destination not in taxonomy.WORTH_DESTINATIONS:
        raise ValueError(f"unknown destination {destination!r}")
    if verdict not in taxonomy.WORTH_VERDICTS:
        raise ValueError(f"unknown verdict {verdict!r}")
    if verdict == "retire" and not rationale.strip():
        raise ValueError("retiring an item needs a reason — it leaves the "
                         "queue for good")
    con.execute(
        """INSERT INTO worth_reviews (clip_id, destination, verdict, rationale,
                                      window_days)
           VALUES (?, ?, ?, ?, ?)""",
        (clip_id, destination, verdict, rationale.strip() or None, window_days))
    con.commit()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", type=Path, default=DB_DEFAULT)
    ap.add_argument("--event")
    args = ap.parse_args()
    con = connect(args.db)
    h = health(con, args.event)
    order = ("lapsed", "rework", "fresh", "shipped", "retired", "undated")
    print("queue worth: " + " · ".join(
        f"{h['counts'].get(k, 0)} {k}" for k in order if h["counts"].get(k)))
    for it in queue(con, args.event):
        if it["state"] in ("lapsed", "rework", "undated"):
            print(f"  {it['state']:8} {it['label']:22} {it['destination']:6} "
                  f"{it['event']:24} {it['age_days']} days "
                  f"(window {it['window_days']})")
    if h["unreviewed"]:
        print(f"  ({h['unreviewed']} clips never reviewed — an ingest backlog, "
              f"not a worth question; this queue can't speak for them)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
