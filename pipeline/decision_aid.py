#!/usr/bin/env python3
"""Client-safe decision aid — what exists, what it does not do, what is yours to decide.

Run (repo root):
  python3 pipeline/decision_aid.py                 # -> data/reports/decision-aid.html
  python3 pipeline/decision_aid.py --open

WHY THIS EXISTS: the delivery report answers "what did I get for this event."
It does not answer "what should we build." A club decision-maker weighing scope
needs a different document: current capability with real numbers, an honest
statement of what the tool does NOT cover, and the short list of choices that
are genuinely theirs. Declared in actor-output.yml as `scope-decision-aid`,
serving club-director.decide-scope.

RECIPIENT SAFETY — this artifact is written to be READ BY THE CLIENT, and it
may be forwarded inside their organization. Three rules hold it there:

1. No commercial strategy. No pricing, no competitor names, no negotiating
   posture, no market analysis. That material lives in research/commercial/
   and research/platform-publishing/ and is internal. `npm run lint:portal`'s
   sibling gate checks this file for leakage.
2. No player frames. Unlike the delivery report, this document embeds no
   footage-derived images at all — so it is safe to forward to a board or a
   committee without circulating pictures of minors.
3. Scope limits stated up front, not buried. The research found that
   footage-derived content is a minority of what a club publishes; a decision
   aid that hides that is selling, not informing.

Numbers come from the substrate. Nothing here is estimated.
"""

import argparse
import html
import sqlite3
import statistics
import subprocess
from datetime import datetime
from pathlib import Path

from doc_style import FONT_STACK, css_vars
from filmroom import DELIVERY_JOB_TYPES, done_jobs
from report import club_name, DEFAULT_DB, OUT_DIR, _days_between


def gather(con: sqlite3.Connection) -> dict:
    """Totals across events that have actually been reviewed."""
    rows = con.execute(
        """SELECT s.event_name AS ev,
                  MIN(s.shot_date) AS shot_date,
                  COUNT(DISTINCT c.id) AS clips,
                  SUM(CASE WHEN (SELECT decision FROM reviews WHERE clip_id = c.id
                                 ORDER BY decided_at DESC LIMIT 1)
                           IS NOT NULL THEN 1 ELSE 0 END) AS reviewed,
                  SUM(CASE WHEN (SELECT decision FROM reviews WHERE clip_id = c.id
                                 ORDER BY decided_at DESC LIMIT 1) = 'pick'
                           THEN 1 ELSE 0 END) AS picks
           FROM sources s JOIN clips c ON c.source_id = s.id
           GROUP BY s.event_name""").fetchall()

    worked = [r for r in rows if r["reviewed"]]
    if not worked:
        raise SystemExit("no reviewed events yet — nothing honest to report")

    # Real shoot-to-delivery turnaround, per event that was ACTUALLY delivered.
    # Gate on true delivery jobs (album_publish / delivery_report) and measure from
    # the FIRST one — not MAX over every job type. MAX-over-all-types would count a
    # review-bench rerun today as a "delivery" and turn an event's footage age into a
    # phantom turnaround (e.g. an undelivered event reprocessed today reads as 43 days).
    # done_jobs is the shared predicate — it also EXCLUDES DRY RUNS, which this
    # query used to miss: a dry-run album_publish (jpo carries one) counted here
    # as a delivery while the delivery report correctly ignored it, so the two
    # club-facing documents could disagree about whether an event went out.
    turns = []
    for r in worked:
        jobs = done_jobs(con, r["ev"])
        ats = [jobs[t]["at"] for t in DELIVERY_JOB_TYPES
               if t in jobs and jobs[t]["at"]]
        if ats and r["shot_date"]:
            d = _days_between(r["shot_date"], min(ats))
            if d is not None and d >= 0:
                turns.append(d)
    turns.sort()
    return {
        "events": len(worked),
        "clips": sum(r["clips"] for r in worked),
        "reviewed": sum(r["reviewed"] for r in worked),
        "picks": sum(r["picks"] for r in worked),
        "delivered": len(turns),
        "turn_fastest": turns[0] if turns else None,
        "turn_typical": statistics.median(turns) if turns else None,
    }


def _fmt_days(v) -> str:
    if v is None:
        return "—"
    v = round(v)
    return "same day" if v == 0 else f"{v} day" if v == 1 else f"{v} days"


def _turnaround(d: dict) -> tuple[str, str]:
    """(stat-cell html, prose) for shoot-to-delivery — honest about how many events
    have actually been delivered end to end. Fastest alone oversells; with two or more
    delivered events we show the typical alongside it, and with fewer we say so plainly
    rather than dressing a single number up as a distribution."""
    n = d["delivered"]
    fast, typ = _fmt_days(d["turn_fastest"]), _fmt_days(d["turn_typical"])
    if n >= 2:
        cells = (f'<div class="stat"><b>{typ}</b><span>typical shoot-to-delivery</span></div>'
                 f'<div class="stat"><b>{fast}</b><span>fastest shoot-to-delivery</span></div>')
        prose = (f"Across {n} delivered events, typical shoot-to-delivery is {typ}; the "
                 f"fastest was {fast} from the last whistle to finished assets.")
    elif n == 1:
        cells = f'<div class="stat"><b>{fast}</b><span>shoot-to-delivery</span></div>'
        prose = (f"One event has been delivered end to end so far — {fast} from the last "
                 f"whistle to finished, delivered assets.")
    else:
        cells = '<div class="stat"><b>—</b><span>shoot-to-delivery</span></div>'
        prose = ("No event has been delivered end to end through the tool yet; turnaround "
                 "is measured from the event record once one has been.")
    return cells, prose


def render(d: dict, club: str) -> str:
    e = html.escape
    turn_cells, turn_prose = _turnaround(d)
    pct = round(100 * d["reviewed"] / d["clips"]) if d["clips"] else 0

    return f"""<!doctype html>
<meta charset="utf-8">
<title>Event media — what exists and what's next</title>
<style>
  {css_vars()}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--ink);
    font:15.5px/1.6 {FONT_STACK}; }}
  .wrap {{ max-width:780px; margin:0 auto; padding:44px 28px 64px; }}
  header {{ border-bottom:2px solid var(--ink); padding-bottom:18px; margin-bottom:28px; }}
  .club {{ font-size:12px; letter-spacing:.10em; text-transform:uppercase; color:var(--dim); }}
  h1 {{ font-size:29px; margin:7px 0 6px; letter-spacing:-.02em; }}
  .lede {{ color:var(--dim); font-size:14.5px; }}
  .omit {{ margin:18px 0 0; padding:12px 16px; background:var(--soft);
           border-left:3px solid var(--ink); border-radius:0 8px 8px 0; font-size:14px; }}
  .omit b {{ color:var(--ink); }}
  h2 {{ font-size:14px; text-transform:uppercase; letter-spacing:.07em;
        color:var(--dim); margin:34px 0 12px; }}
  .stats {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(140px,1fr)); gap:13px; }}
  .stat {{ border:1px solid var(--line); border-radius:10px; padding:14px 15px; }}
  .stat b {{ display:block; font-size:25px; letter-spacing:-.02em; }}
  .stat span {{ color:var(--dim); font-size:12.5px; }}
  ul {{ list-style:none; padding:0; margin:0; }}
  li {{ padding:11px 0; border-bottom:1px solid var(--line); }}
  li b {{ display:block; margin-bottom:2px; }}
  li span {{ color:var(--dim); font-size:14px; }}
  .box {{ background:var(--soft); border:1px solid var(--line);
          border-radius:10px; padding:17px 19px; margin-top:10px; }}
  .box p {{ margin:0 0 9px; }} .box p:last-child {{ margin:0; }}
  ol {{ padding-left:20px; margin:0; }}
  ol li {{ border:0; padding:7px 0; }}
  footer {{ margin-top:36px; padding-top:15px; border-top:1px solid var(--line);
            color:var(--dim); font-size:12.5px; }}
  @media print {{ .wrap {{ padding:0; }} }}
</style>
<div class="wrap">
  <header>
    <div class="club">{e(club) or "Event media"}</div>
    <h1>Event media — what exists, and what's next</h1>
    <div class="lede">A working tool already runs. This is what it does today, what it
      deliberately does not do, and the decisions that need your input before it goes further.</div>
  </header>

  <p class="omit"><b>One thing this leaves out on purpose:</b> what it would cost and how
    much effort it is. Those aren't a number on a page — they turn on the scope choices
    below, so they're a conversation for our meeting, not this document.</p>

  <h2>Where it stands today</h2>
  <div class="stats">
    <div class="stat"><b>{d["events"]}</b><span>events processed</span></div>
    <div class="stat"><b>{d["clips"]}</b><span>plays captured</span></div>
    <div class="stat"><b>{pct}%</b><span>reviewed by hand</span></div>
    <div class="stat"><b>{d["picks"]}</b><span>highlights selected</span></div>
    {turn_cells}
  </div>

  <h2>What it does now</h2>
  <ul>
    <li><b>Finds the plays automatically</b><span>Footage from an event is processed
      into individual plays, each scored for how usable it is. No one scrubs a timeline.</span></li>
    <li><b>A person judges every play</b><span>Each one is watched and kept or rejected
      individually. Nothing is auto-selected and published unseen.</span></li>
    <li><b>Produces finished assets</b><span>Colour-corrected highlight albums, vertical
      clips sized for social, an organized archive of every raw file, and drafted post
      captions ready to edit.</span></li>
    <li><b>Delivers fast</b><span>{turn_prose} Each delivery comes with a per-event report
      of exactly what was produced.</span></li>
  </ul>

  <h2>What it does not do — worth being clear before we scope</h2>
  <div class="box">
    <p><b>It handles game footage, not your whole content calendar.</b> Most of what a club
      posts across a year is not game footage: tryout and registration promotion, schedules
      and results, roster and commitment announcements, sponsor recognition. Those are design
      and scheduling work, and this tool does none of it. If the goal is a complete content
      operation, that is a considerably larger piece of work and worth deciding on
      deliberately rather than assuming it is included.</p>
    <p><b>It does not post by itself, and mostly cannot.</b> Most social platforms require a
      person to approve each item before it publishes — that is their rule, not our
      limitation. TikTok blocks it outright: by its own rules a single-club tool counts as
      private use, which its content-posting API does not permit. In practice: the tool
      prepares everything and a person taps publish. Given the subjects are minors, that gate
      is worth keeping regardless.</p>
    <p><b>It does not know who anyone is.</b> No facial recognition and no player
      identification, by design. That keeps it well clear of biometric-privacy questions, and
      it means the tool cannot currently exclude a specific player from published clips — see
      the consent question below.</p>
  </div>

  <h2>Decisions that are yours</h2>
  <ol>
    <li><b>Scope.</b> Is this the tournament-and-highlights piece that fits alongside whatever
      you use for graphics and scheduling — or are you looking for the full content operation?
      These are different sizes of undertaking.</li>
    <li><b>What "automated" should mean.</b> Prepared-and-approved, or genuinely hands-off?
      Platform rules push firmly toward the first.</li>
    <li><b>Channels.</b> Which accounts actually matter — Instagram, TikTok, YouTube, the
      website? Each behaves differently and some are easier than others.</li>
    <li><b>Consent and exclusions.</b> Has any family asked that their child not appear in
      club media? If so, that needs to be a built feature before we publish anything, and
      it is better designed now than retrofitted.</li>
    <li><b>Names.</b> May athlete names appear alongside images, and at what level — full
      name, first name only, or jersey number?</li>
  </ol>

  <h2>What I need from you to plan properly</h2>
  <ul>
    <li><b>Which media release your families actually sign</b><span>The club's own form, or
      only the national membership agreement? They cover different things, and it determines
      what we can publish and where.</span></li>
    <li><b>Who runs the channels today</b><span>And whether that is a paid role or a
      volunteer one — it changes what "help" usefully means.</span></li>
    <li><b>What you publish across a season</b><span>A rough sense of the mix tells us how
      much of your actual need this covers, and how much sits outside it.</span></li>
  </ul>

  <footer>
    Prepared for {e(club) or "the club"} · {datetime.now().strftime("%Y-%m-%d")} ·
    figures measured from the event record, not estimated.
  </footer>
</div>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", type=Path, default=DEFAULT_DB)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--open", action="store_true")
    args = ap.parse_args()

    con = sqlite3.connect(args.db)
    con.row_factory = sqlite3.Row
    d = gather(con)
    out = args.out or (OUT_DIR / "decision-aid.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(d, club_name()))

    print(f"{d['events']} events · {d['clips']} plays · {d['reviewed']} reviewed "
          f"· {d['picks']} highlights · {d['delivered']} delivered "
          f"(fastest {_fmt_days(d['turn_fastest'])}, typical {_fmt_days(d['turn_typical'])})")
    print(f"wrote {out}  (client-safe: no pricing, no player frames)")
    if args.open:
        subprocess.run(["open", "-R", str(out)])


if __name__ == "__main__":
    main()
