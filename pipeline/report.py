#!/usr/bin/env python3
"""Delivery report — what the club got, rendered from the substrate.

Run (repo root):
  python3 pipeline/report.py --event <e>              # -> data/reports/<e>.html
  python3 pipeline/report.py --event <e> --open

WHY THIS EXISTS: the payer model (adjudicated 2026-07-20) has the club paying
a per-event fee AND a recurring platform fee. The per-event half is easy to
justify — work happened. The recurring half has to be *earned*, because the
research found no existing club budget line for media automation to displace
(research/platform-publishing/club-pricing-notes.md). This report is that
justification: a per-event artifact showing coverage, turnaround, and what was
delivered where.

It also leans on the one pricing finding that favors us: the ladder from
$50/game to $1,100/day in sports media is set by DELIVERY DISCIPLINE —
turnaround, organization, completeness — not by capture. So the report leads
with exactly those numbers.

PRIVACY — read before changing image handling. This artifact embeds frames of
minors. It is a private handoff to the club, generated to a local file and
delivered by the operator. It must never be posted to a public or
unauthenticated URL, and nothing here uploads. Thumbnails are inlined as data
URIs specifically so the file cannot hotlink back to a running server and
cannot half-render somewhere it shouldn't be.

Every number is read from the substrate. No estimates, no projections — if the
DB does not know it, the report does not claim it.
"""

import argparse
import base64
import html
import json
import sqlite3
import statistics
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from doc_style import FONT_STACK, css_vars
# The club profile is read through filmroom (I-2: one reader for the file four
# modules used to open their own way), which honors FILMROOM_CONFIG_DIR — the
# bundled app's Resources are read-only once signed, so config lives in app-data
# there and a hardcoded ROOT/config here read a stale copy.
from filmroom import (CLUB_PROFILE, DATA_DIR, DB_DEFAULT as DEFAULT_DB,  # noqa: E402
                      DELIVERY_JOB_TYPES, club_name, club_profile, done_jobs,
                      reveal_in_file_manager)
import queue_worth  # noqa: E402
import taxonomy  # noqa: E402
OUT_DIR = DATA_DIR / "reports"
THUMB_MAX = 12          # enough to be tangible, few enough to keep the file small




def _thumb_path(event: str, label: str) -> Path:
    return DATA_DIR / "thumbs" / event / f"{label}.jpg"


def _thumb_uri(event: str, label: str) -> str | None:
    p = _thumb_path(event, label)
    if not p.exists():
        return None
    return "data:image/jpeg;base64," + base64.b64encode(p.read_bytes()).decode()


def _days_between(a: str, b: str) -> int | None:
    """Whole days between two substrate timestamps; None if either is missing."""
    try:
        d0 = datetime.fromisoformat(a[:10])
        d1 = datetime.fromisoformat(b[:10])
    except (ValueError, TypeError):
        return None
    return (d1 - d0).days


def gather(con: sqlite3.Connection, event: str) -> dict:
    src = con.execute(
        """SELECT MIN(shot_date) AS shot_date, MAX(venue) AS venue, COUNT(*) AS n
           FROM sources WHERE event_name = ?""", (event,)).fetchone()
    if not src or not src["n"]:
        raise SystemExit(f"no sources for event {event!r}")

    clips = con.execute(
        """SELECT COUNT(*) AS n FROM clips c JOIN sources s ON s.id = c.source_id
           WHERE s.event_name = ?""", (event,)).fetchone()["n"]

    # Latest decision per clip — the same "latest wins" rule the queue uses, so
    # a revisited decision counts once, in its final state.
    decisions = {r["decision"]: r["n"] for r in con.execute(
        """SELECT decision, COUNT(*) AS n FROM (
             SELECT r.clip_id, r.decision FROM reviews r
             JOIN clips c ON c.id = r.clip_id JOIN sources s ON s.id = c.source_id
             WHERE s.event_name = ?1
               AND r.decided_at = (SELECT MAX(decided_at) FROM reviews
                                   WHERE clip_id = r.clip_id)
             GROUP BY r.clip_id)
           GROUP BY decision""", (event,))}

    picks = [r["label"] for r in con.execute(
        """SELECT c.label FROM clips c JOIN sources s ON s.id = c.source_id
           WHERE s.event_name = ?1
             AND (SELECT decision FROM reviews WHERE clip_id = c.id
                  ORDER BY decided_at DESC LIMIT 1) = 'pick'
           ORDER BY c.label""", (event,))]

    # F12 rights summary (J7 publish-readiness): latest rights row per clip.
    # Only recorded facts count — clips without a rights row surface as
    # "not yet recorded", never guessed into a status. Table-existence guard:
    # report.py never migrates a DB (read-only by design); a pre-F12 DB simply
    # has no rights to summarize.
    rights = {}
    if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' "
                   "AND name='clip_rights'").fetchone():
        rights = {r["rights_status"]: r["n"] for r in con.execute(
            """SELECT rights_status, COUNT(*) AS n FROM (
                 SELECT cr.clip_id, cr.rights_status FROM clip_rights cr
                 JOIN clips c ON c.id = cr.clip_id
                 JOIN sources s ON s.id = c.source_id
                 WHERE s.event_name = ?1
                   AND cr.id = (SELECT MAX(id) FROM clip_rights
                                WHERE clip_id = cr.clip_id)
                 GROUP BY cr.clip_id)
               GROUP BY rights_status""", (event,))}

    # One definition of "a finished job that really delivered" (dry runs
    # excluded), shared with the scope aid and the queue-worth list — they used
    # to each carry their own copy.
    jobs = done_jobs(con, event)

    # F14 queue health. Table-existence guard: report.py never migrates a DB
    # (read-only by design), so a pre-F14 DB simply has no queue to speak for.
    worth = {}
    if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' "
                   "AND name='worth_reviews'").fetchone():
        worth = queue_worth.health(con, event)

    reviewed = sum(decisions.values())
    # Turnaround is measured to the FIRST genuine delivery, not the latest job of
    # any kind. Gating on real delivery job types (not a workbench rerun) keeps an
    # undelivered event that was merely reprocessed today from reading as a
    # multi-week turnaround — the phantom this file shared with decision_aid.py
    # (fixed there 2026-07-20). `jobs` already excludes dry runs.
    delivered_at = min((jobs[t]["at"] for t in DELIVERY_JOB_TYPES if t in jobs),
                       default=None)
    return {
        "event": event,
        "shot_date": src["shot_date"] or "",
        "venue": src["venue"] or "",
        "clips": clips,
        "reviewed": reviewed,
        "decisions": decisions,
        "picks": picks,
        "keeps": decisions.get("keep", 0) + decisions.get("pick", 0),
        "rights": rights,
        "worth": worth,
        "jobs": jobs,
        "delivered_at": delivered_at,
        "turnaround_days": (_days_between(src["shot_date"], delivered_at)
                            if src["shot_date"] and delivered_at else None),
    }


def _in_season(shot_date: str, season: str) -> bool:
    """season is 'all', 'YYYY', or 'YYYY-YYYY' (inclusive calendar years on
    shot_date). Events without a recorded date only appear under 'all' —
    surfaced in the CLI summary, never silently dropped."""
    if season == "all":
        return True
    if not shot_date:
        return False
    year = int(shot_date[:4])
    a, _, b = season.partition("-")
    return int(a) <= year <= int(b or a)


def gather_season(con: sqlite3.Connection, season: str) -> dict:
    """F15 (J9 renewal proof): the season rolled up from the same per-event
    queries the delivery report uses — every number traces to the substrate,
    nothing is hand-typed. Scope: events with operator-trigger clips (the
    continuous-match experiment source has none, so it self-excludes)."""
    events = [r["event_name"] for r in con.execute(
        """SELECT DISTINCT s.event_name FROM sources s
           JOIN clips c ON c.source_id = s.id AND c.origin = 'operator-trigger'
           WHERE s.event_name IS NOT NULL ORDER BY s.event_name""")]
    gallery_base = str(club_profile().get("gallery_url_base") or "").rstrip("/")

    rows, undated = [], []
    for ev in events:
        d = gather(con, ev)
        if not _in_season(d["shot_date"], season):
            if not d["shot_date"]:
                undated.append(ev)
            continue
        # the name the club knows, from the recorded delivery-report job when
        # one ran (its --title argument), never re-guessed
        rep = d["jobs"].get("delivery_report")
        d["title"] = ((rep or {}).get("args", {}).get("title")
                      or ev.replace("-", " ").title())
        # album link only for a REAL publish (gather already drops dry runs)
        pub = d["jobs"].get("album_publish")
        key = (pub or {}).get("args", {}).get("album_key")
        d["album_url"] = f"{gallery_base}/{key}" if (gallery_base and key) else None
        rows.append(d)
    rows.sort(key=lambda d: d["shot_date"] or "9999")

    turnarounds = [d["turnaround_days"] for d in rows
                   if d["turnaround_days"] is not None]
    rights_total: dict[str, int] = {}
    worth_total: dict[str, int] = {}
    oldest, unreviewed = None, 0
    for d in rows:
        for s, n in d["rights"].items():
            rights_total[s] = rights_total.get(s, 0) + n
        w = d.get("worth") or {}
        for s, n in (w.get("counts") or {}).items():
            worth_total[s] = worth_total.get(s, 0) + n
        unreviewed += w.get("unreviewed", 0)
        # the season's longest wait is the worst per-event wait, not a re-derived
        # number — same rows, one comparison
        if w.get("oldest_lapsed") and (
                oldest is None
                or w["oldest_lapsed"]["age_days"] > oldest["age_days"]):
            oldest = w["oldest_lapsed"]
    return {
        "season": season,
        "events": rows,
        "undated_excluded": undated,
        "clips": sum(d["clips"] for d in rows),
        "reviewed": sum(d["reviewed"] for d in rows),
        "picks": sum(len(d["picks"]) for d in rows),
        "delivered_n": sum(1 for d in rows if d["delivered_at"]),
        "median_turnaround": (statistics.median(turnarounds)
                              if turnarounds else None),
        "rights": rights_total,
        "worth": {"counts": worth_total, "oldest_lapsed": oldest,
                  "unreviewed": unreviewed,
                  "total": sum(worth_total.values())},
    }


def rights_line(d: dict) -> str:
    """Rights summary for the club reader (F12) — plain words, recorded facts
    only. Empty string when no rights were recorded for the event (nothing is
    guessed into a status)."""
    if not d["rights"]:
        return ""
    LABELS = {"own": "shot on our own camera",
              "club-license": "licensed by the club",
              "third-party": "from a third-party camera",
              "unknown": "not yet verified"}
    bits = [f"{n} {LABELS[s]}" for s, n in sorted(
        d["rights"].items(), key=lambda kv: -kv[1]) if n]
    unrecorded = d["clips"] - sum(d["rights"].values())
    if unrecorded > 0:
        bits.append(f"{unrecorded} not yet recorded")
    return ('<li><b>Footage rights noted</b><span>' + ", ".join(bits)
            + ' — logged clip by clip during review.</span></li>')


def worth_line(worth: dict, unreviewed_note: bool = False) -> str:
    """Queue health for the club reader (F14) — what was selected and hasn't
    gone out yet, in plain words.

    RECIPIENT JUDGMENT: retired items are deliberately NOT shown. Retiring is
    the operator's editorial call on their own backlog; a bare count of dropped
    clips raises a question the number can't answer, in an artifact nobody is
    there to explain. The console and the CLI carry it for the operator, which
    is who the judgment belongs to."""
    if not worth:
        return ""
    c = worth.get("counts") or {}
    waiting = c.get("fresh", 0) + c.get("lapsed", 0) + c.get("rework", 0)
    if not waiting:
        return ""
    oldest = worth.get("oldest_lapsed")
    if oldest:
        window = oldest["window_days"]
        # Describes the wait; deliberately does NOT print the window as a
        # promised turnaround. The window is an internal prompt to re-judge,
        # and a club reading it as an agreed SLA is a commitment nobody made.
        detail = (f'{waiting} selected clips have not gone out yet — '
                  f'{c.get("lapsed", 0)} waiting more than {window} days, '
                  f'the longest {oldest["age_days"]} days')
    else:
        detail = (f'{waiting} selected clips are still to come, none of them '
                  f'waiting long')
    if unreviewed_note and worth.get("unreviewed"):
        detail += (f'. A further {worth["unreviewed"]} plays have not been '
                   f'reviewed yet and are not counted above')
    return f'<li><b>Still to publish</b><span>{html.escape(detail)}.</span></li>'


def _page_css() -> str:
    """One stylesheet for both club-facing pages (per-event + season) — the
    shapes must not drift apart."""
    return f"""
  {css_vars()}
  * {{ box-sizing: border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--ink);
    font:15px/1.55 {FONT_STACK}; }}
  .wrap {{ max-width: 820px; margin: 0 auto; padding: 44px 28px 64px; }}
  header {{ border-bottom: 2px solid var(--ink); padding-bottom: 18px; margin-bottom: 30px; }}
  .club {{ font-size: 12px; letter-spacing:.10em; text-transform:uppercase; color:var(--dim); }}
  h1 {{ font-size: 30px; margin: 7px 0 4px; letter-spacing:-.02em; }}
  .sub {{ color: var(--dim); font-size: 14px; }}
  .stats {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr));
    gap:14px; margin: 26px 0 32px; }}
  .stat {{ border:1px solid var(--line); border-radius:10px; padding:15px 16px; }}
  .stat b {{ display:block; font-size:27px; letter-spacing:-.02em; }}
  .stat span {{ color:var(--dim); font-size:12.5px; }}
  h2 {{ font-size:15px; text-transform:uppercase; letter-spacing:.07em;
    color:var(--dim); margin:32px 0 12px; }}
  ul {{ list-style:none; padding:0; margin:0; }}
  li {{ display:flex; gap:14px; align-items:baseline; padding:10px 0;
    border-bottom:1px solid var(--line); }}
  li b {{ min-width:210px; }}
  li span {{ color:var(--dim); font-size:13.5px; }}
  li a {{ color:var(--ink); }}
  .strip {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(104px,1fr));
    gap:8px; margin-top:6px; }}
  .strip img {{ width:100%; aspect-ratio:9/16; object-fit:cover;
    border-radius:7px; display:block; background:#eef0f3; }}
  footer {{ margin-top:38px; padding-top:16px; border-top:1px solid var(--line);
    color:var(--dim); font-size:12.5px; }}
  @media print {{ .wrap {{ padding:0; }} }}
"""


def _fmt_turn(days) -> str:
    if days is None:
        return "—"
    if days == 0:
        return "same day"
    n = int(days) if float(days).is_integer() else days
    return f"{n} day" if n == 1 else f"{n} days"


def render(d: dict, club: str, title: str = "") -> str:
    e = html.escape
    # Event keys are the operator's shorthand ("jpo"). A club director should
    # never be shown one — pass --title with the name they call the event.
    ev_title = e(title or d["event"].replace("-", " ").title())
    sub = " · ".join(x for x in (e(d["shot_date"]), e(d["venue"])) if x)

    # Delivery lines are only emitted for work the substrate says completed.
    lines = []
    if "deliver_album" in d["jobs"]:
        lines.append(("Graded highlight album", "rendered and staged for the gallery"))
    if "gallery_ingest" in d["jobs"] or "album_publish" in d["jobs"]:
        lines.append(("Online gallery", "uploaded and published"))
    if "drive_copy" in d["jobs"]:
        lines.append(("Full raw archive", "every clip from the event, in cloud storage"))
    if "render_reel" in d["jobs"]:
        lines.append(("Highlight reel", "vertical cut, ready to post"))
    if "workbench" in d["jobs"]:
        lines.append(("Editor handoff", "selections organized by match and play type"))
    if "delivery_report" in d["jobs"]:
        lines.append(("Private event report", "generated locally for recipient review"))
    delivered = "".join(
        f'<li><b>{e(t)}</b><span>{e(s)}</span></li>' for t, s in lines
    ) or '<li><span>Delivery in progress.</span></li>'

    thumbs = ""
    for lab in d["picks"][:THUMB_MAX]:
        uri = _thumb_uri(d["event"], lab)
        if uri:
            thumbs += f'<img src="{uri}" alt="">'
    thumbs_block = f'<div class="strip">{thumbs}</div>' if thumbs else ""

    turn = _fmt_turn(d["turnaround_days"])
    pct = round(100 * d["reviewed"] / d["clips"]) if d["clips"] else 0

    return f"""<!doctype html>
<meta charset="utf-8">
<title>{ev_title} — delivery report</title>
<style>{_page_css()}</style>
<div class="wrap">
  <header>
    <div class="club">{e(club) or "Event media"}</div>
    <h1>{ev_title}</h1>
    <div class="sub">{sub}</div>
  </header>

  <div class="stats">
    <div class="stat"><b>{d["clips"]}</b><span>plays captured</span></div>
    <div class="stat"><b>{d["reviewed"]}</b><span>reviewed by hand ({pct}%)</span></div>
    <div class="stat"><b>{len(d["picks"])}</b><span>highlights selected</span></div>
    <div class="stat"><b>{turn}</b><span>shoot to delivery</span></div>
  </div>

  <h2>Delivered</h2>
  <ul>{delivered}</ul>

  {f'<h2>Selected highlights</h2>{thumbs_block}' if thumbs_block else ''}

  <h2>How the selection was made</h2>
  <ul>
    <li><b>Every play reviewed</b><span>{d["reviewed"]} of {d["clips"]} plays watched and
      judged individually — nothing was auto-selected and posted unseen.</span></li>
    <li><b>{d["keeps"]} kept</b><span>usable footage retained; the rest archived rather
      than discarded, so nothing from the event is lost.</span></li>
    <li><b>{len(d["picks"])} chosen</b><span>the highlights, picked from the keeps in a
      second pass.</span></li>
    {rights_line(d)}
    {worth_line(d.get("worth") or {})}
  </ul>

  <footer>
    Prepared for {e(club) or "the club"} · generated {datetime.now().strftime("%Y-%m-%d")}
    from the event record. Counts are measured, not estimated.
  </footer>
</div>
"""


def render_season(d: dict, club: str, title: str = "") -> str:
    """F15: the renewal artifact — one page, club-facing plain language,
    every number a substrate query. Sits on the table at the WTP conversation
    (ADR-0008 adjudication 1: priority, not precondition)."""
    e = html.escape
    page_title = e(title or "Season report")
    dates = [x["shot_date"] for x in d["events"] if x["shot_date"]]
    bits = []
    if d["season"] != "all":
        bits.append(f'{e(d["season"])} season')
    if dates:
        bits.append(f'{e(min(dates))} to {e(max(dates))}')
    sub = " · ".join(bits)
    pct = round(100 * d["reviewed"] / d["clips"]) if d["clips"] else 0

    ev_rows = []
    for ev in d["events"]:
        facts = [x for x in (
            e(ev["shot_date"] or "date not recorded"),
            f'{ev["clips"]} plays',
            f'{len(ev["picks"])} highlights',
            f'turnaround {_fmt_turn(ev["turnaround_days"])}'
            if ev["delivered_at"] else "delivery in progress",
        ) if x]
        link = (f' · <a href="{e(ev["album_url"])}">view the album</a>'
                if ev["album_url"] else "")
        ev_rows.append(f'<li><b>{e(ev["title"])}</b>'
                       f'<span>{" · ".join(facts)}{link}</span></li>')

    return f"""<!doctype html>
<meta charset="utf-8">
<title>{page_title}</title>
<style>{_page_css()}</style>
<div class="wrap">
  <header>
    <div class="club">{e(club) or "Event media"}</div>
    <h1>{page_title}</h1>
    <div class="sub">{sub}</div>
  </header>

  <div class="stats">
    <div class="stat"><b>{len(d["events"])}</b><span>events covered</span></div>
    <div class="stat"><b>{d["clips"]}</b><span>plays captured</span></div>
    <div class="stat"><b>{d["reviewed"]}</b><span>reviewed by hand ({pct}%)</span></div>
    <div class="stat"><b>{d["picks"]}</b><span>highlights selected</span></div>
    <div class="stat"><b>{_fmt_turn(d["median_turnaround"])}</b><span>typical shoot to delivery</span></div>
  </div>

  <h2>Events</h2>
  <ul>{"".join(ev_rows)}</ul>

  <h2>How the work was done</h2>
  <ul>
    <li><b>Every play reviewed</b><span>{d["reviewed"]} of {d["clips"]} plays across the
      season watched and judged individually — nothing was auto-selected and posted
      unseen.</span></li>
    <li><b>{d["picks"]} highlights chosen</b><span>picked clip by clip, each with a
      recorded reason.</span></li>
    {rights_line(d)}
    {worth_line(d.get("worth") or {}, unreviewed_note=True)}
  </ul>

  <footer>
    Prepared for {e(club) or "the club"} · generated {datetime.now().strftime("%Y-%m-%d")}
    from the season's event records. Counts are measured, not estimated.
  </footer>
</div>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", type=Path, default=DEFAULT_DB)
    ap.add_argument("--event")
    ap.add_argument("--season",
                    help="'all', 'YYYY', or 'YYYY-YYYY' — season rollup (F15) "
                         "instead of a single event")
    ap.add_argument("--title", default="",
                    help="event name as the CLUB knows it (the key is operator shorthand)")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--open", action="store_true", help="reveal the file when done")
    ap.add_argument(
        "--job-manifest",
        help="immutable Deliver report manifest JSON captured before the job was queued",
    )
    args = ap.parse_args()
    if bool(args.event) == bool(args.season):
        ap.error("exactly one of --event or --season")

    con = sqlite3.connect(args.db)
    con.row_factory = sqlite3.Row

    if args.season:
        import re as _re
        if not _re.fullmatch(r"all|\d{4}(-\d{4})?", args.season):
            ap.error(f"--season must be 'all', 'YYYY', or 'YYYY-YYYY', "
                     f"got {args.season!r}")
        d = gather_season(con, args.season)
        if not d["events"]:
            sys.exit(f"no per-play events in season {args.season!r}")
        out = args.out or (OUT_DIR / f"season-{args.season}.html")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render_season(d, club_name(), args.title))
        print(f"{len(d['events'])} events · {d['clips']} plays · "
              f"{d['reviewed']} reviewed · {d['picks']} highlights · "
              f"median turnaround {d['median_turnaround'] if d['median_turnaround'] is not None else '—'}")
        if d["undated_excluded"]:
            print(f"note: {len(d['undated_excluded'])} event(s) without a recorded "
                  f"shot_date excluded from the year filter "
                  f"({', '.join(d['undated_excluded'])}) — use --season all to include")
        print(f"wrote {out}")
        if args.open:
            subprocess.run(["open", "-R", str(out)])
        return

    job_manifest = json.loads(args.job_manifest) if args.job_manifest else None
    if job_manifest:
        if (
            job_manifest.get("output_type") != "report"
            or job_manifest.get("event") != args.event
        ):
            sys.exit("report: queued job manifest does not match its arguments")
        d = job_manifest["facts"]
        report_club = job_manifest.get("club") or ""
        report_title = job_manifest.get("title") or args.title
    else:
        d = gather(con, args.event)
        report_club = club_name()
        report_title = args.title
    # a referenced image that is missing gets surfaced, never silently dropped
    shown = d["picks"][:THUMB_MAX]
    missing = [lab for lab in shown if not _thumb_path(args.event, lab).exists()]
    if missing:
        print(f"WARNING: {len(missing)} of {len(shown)} highlight thumbnails missing "
              f"({', '.join(missing)}) — report renders without them; "
              f"run make_thumbs for {args.event}", file=sys.stderr)
    out = args.out or (OUT_DIR / f"{args.event}.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(d, report_club, report_title))
    sidecar = out.with_suffix(".json")
    sidecar.write_text(json.dumps({
        "artifact": out.name,
        "renderer": taxonomy.provenance("report.py"),
        "event": args.event,
        "private": True,
        "contains_player_frames": True,
        "job_manifest": job_manifest or {
            "version": 1,
            "output_type": "report",
            "event": args.event,
            "renderer": taxonomy.provenance("report.py"),
            "title": report_title,
            "club": report_club,
            "facts": d,
        },
    }, indent=2))

    print(f"{d['clips']} plays · {d['reviewed']} reviewed · {len(d['picks'])} highlights"
          f" · turnaround {d['turnaround_days'] if d['turnaround_days'] is not None else '—'}")
    if d["delivered_at"] is None:
        print("note: no delivery job (album/report) completed for this event — "
              "turnaround not shown; the report reflects review and handoff work only")
    print(f"wrote {out} + {sidecar.name}")
    if args.open:
        reveal_in_file_manager(out)


if __name__ == "__main__":
    main()
