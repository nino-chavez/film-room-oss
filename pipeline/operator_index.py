#!/usr/bin/env python3
"""Operator index — one internal place to see the whole output library.

Run (repo root):
  python3 pipeline/operator_index.py            # -> derived/operator-index.html
  python3 pipeline/operator_index.py --open

WHY THIS EXISTS: the actor-output contract (Blueprint decisions/05) deliberately
declines a universal presentation layer — a club director, a cold agent, and
future-you each get a differently-projected artifact, and stamping one portal
for all three was the bug. That is right for RECIPIENTS. But the maintainer has
intrinsic clearance over everything, and "operators steer" starts with the
operator being able to SEE everything. This is that surface: the whole output
library in one place, links included — the live console, the public portal, and
the recipient-safe steer/receive docs.

CLEARANCE — INTERNAL. This page is never handed over. It LINKS the recipient-safe
packages (scope aid, delivery reports) so the operator can open them; each of
those keeps its own projection when it is actually issued. This index carries no
recipient content of its own — only links + manifest status.

Sources: actor-output.yml (canonical outputs/actors/account) + derived/boot-packet.json
(the derived verdict + decision index). No hand-maintained state; rerun after
`npm run manifest:check`/`derive` to refresh.
"""

import argparse
import html
import json
import subprocess
from datetime import datetime
from pathlib import Path

import yaml

from doc_style import FONT_STACK, css_vars

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "actor-output.yml"
BOOT = ROOT / "derived" / "boot-packet.json"
OUT = ROOT / "derived" / "operator-index.html"

# Live surfaces resolve to a URL, not a file. Everything else links to its
# artifact path (relative to derived/, hence the "../" prefix applied below).
LIVE_URLS = {
    "console": "http://127.0.0.1:8765",
    "provenance-portal": "https://film-room-portal.pages.dev/",
}


def rel(path: str) -> str:
    """Repo-relative path -> href that resolves from derived/operator-index.html."""
    return "../" + path.lstrip("./")


def links_for(o: dict) -> list[tuple[str, str]]:
    """[(label, href), ...] for one output."""
    oid = o["id"]
    if oid in LIVE_URLS:
        out = [("open (live)", LIVE_URLS[oid])]
        for v in o.get("views", []) or []:
            out.append((v.get("label", v["path"]), LIVE_URLS[oid].rstrip("/") + v["path"]))
        return out
    art = o.get("artifact")
    if not art:
        return []
    p = ROOT / art
    if p.is_dir():
        # e.g. event-delivery-report -> data/reports/ ; list its reports, but the
        # scope aid lives in the same dir and is its OWN output — don't double-list it.
        aid = "decision-aid.html"
        files = sorted(f for f in p.glob("*.html") if f.name != aid)
        return [(f.name, rel(f"{art}/{f.name}")) for f in files] or [(art + "/", rel(art))]
    return [(Path(art).name, rel(art))]


def diataxis_html() -> str:
    """The learn/use family through the Diátaxis lens (tutorial / how-to / reference /
    explanation). This is a DIFFERENT axis than 'who reads it' — it classifies the
    doc-shaped surfaces by purpose so an onboarding collaborator can navigate by need.
    Honest about gaps: we fill three quadrants from existing material and name the empty
    one rather than manufacturing it. Per the steering-loop convention, learn/use only
    truly activates when a second user exists (ADR-0001 is solo-first) — this panel is the
    doc landscape you'd hand a collaborator, and tutorial is the first thing to write."""
    pb = LIVE_URLS["provenance-portal"].rstrip("/")
    quads = [
        ("Tutorial", "learning-oriented — a first guided pass", [
            ('<span class="muted">absent — write this first when you onboard someone: '
             '"your first event, capture to delivered"</span>', None)]),
        ("How-to", "task-oriented — get a specific thing done", [
            ("Event-day runbook", rel("docs/event-day-runbook.md")),
            ("Portal · Running it", pb + "/operate")]),
        ("Reference", "information-oriented — look it up", [
            ("This operator index", None),
            ("Portal · Under the hood (seams + ADR catalog)", pb + "/build"),
            ("boot-packet.json", "boot-packet.json")]),
        ("Explanation", "understanding-oriented — why it is this way", [
            ("Decision record (ADRs 0001–0006)", rel("decisions")),
            ("Portal · Decisions", pb + "/strategy")]),
    ]
    e = html.escape
    cells = []
    for name, sub, items in quads:
        lis = "".join(
            (f'<li><a href="{e(h)}">{e(lbl)}</a></li>' if h else f"<li>{lbl}</li>")
            for lbl, h in items)
        cells.append(f'<div class="quad"><h3>{e(name)}</h3>'
                     f'<div class="qsub">{e(sub)}</div><ul>{lis}</ul></div>')
    return f"""  <section class="learn">
    <h2>Learn / use — the Diátaxis lens <span class="ev">a second axis: docs by purpose, for onboarding</span></h2>
    <p class="muted" style="margin:0 0 12px">film-room is solo-first (ADR-0001), so this family is dormant —
      shown here as the doc landscape you'd hand a collaborator. Three quadrants fill from what exists;
      <b>tutorial is the gap</b>. Don't build all four by reflex — build the quadrant the reader needs.</p>
    <div class="diataxis">{''.join(cells)}</div>
  </section>"""


def render(m: dict, boot: dict) -> str:
    e = html.escape
    v = boot.get("verdict", {})
    state = v.get("state", "?")
    pendings = v.get("pendings", [])
    errors = v.get("errors", [])
    actors = {a["id"]: a for a in m.get("actors", [])}
    outputs = m.get("outputs", [])
    # outcome statement lookup: actor.outcome -> statement
    stmt = {}
    for a in m.get("actors", []):
        for oc in a.get("outcomes", []) or []:
            s = (oc.get("success", {}) or {}).get("statement", "")
            stmt[f"{a['id']}.{oc['id']}"] = s

    by_actor: dict[str, list] = {}
    for o in outputs:
        aid = (o.get("serves", ["?.?"])[0]).split(".")[0]
        by_actor.setdefault(aid, []).append(o)

    ACTOR_ORDER = ["maintainer", "next-agent", "club-director"]  # build-evaluator withdrawn (ADR-0006)
    ordered = [a for a in ACTOR_ORDER if a in by_actor] + [a for a in by_actor if a not in ACTOR_ORDER]

    def clearance_pill(c: str) -> str:
        cls = "int" if c == "internal" else "rs"
        return f'<span class="pill {cls}">{e(c)}</span>'

    def status_pill(s: str) -> str:
        return f'<span class="pill st-{e(s)}">{e(s)}</span>'

    sections = []
    for aid in ordered:
        a = actors.get(aid, {})
        ev_raw = a.get("evidence", {})
        ev = ev_raw.get("status", "?") if isinstance(ev_raw, dict) else (ev_raw or "?")
        ev_note = {"assumed": "assumed — no observed reader yet",
                   "observed": "observed", "intrinsic": "intrinsic"}.get(ev, ev)
        rows = []
        for o in by_actor[aid]:
            serves = o.get("serves", [])
            job = e(stmt.get(serves[0], "")) if serves else ""
            link_html = " · ".join(
                f'<a href="{e(h)}">{e(lbl)}</a>' for lbl, h in links_for(o)
            ) or '<span class="muted">— no artifact —</span>'
            rows.append(f"""    <tr>
      <td><b>{e(o['id'])}</b><br><span class="muted">{e(o.get('type',''))}</span></td>
      <td>{status_pill(o.get('status','?'))} {clearance_pill(o.get('clearance','?'))}</td>
      <td>{job}</td>
      <td class="links">{link_html}</td>
    </tr>""")
        sections.append(f"""  <section class="actor">
    <h2>{e(aid)} <span class="ev">{e(a.get('kind',''))} · {e(ev_note)}</span></h2>
    <table>{''.join(rows)}</table>
  </section>""")

    ver_cls = "ok" if state == "PENDING" and not errors else ("bad" if errors else "ok")
    pend_html = "".join(f"<li>{e(p)}</li>" for p in pendings) or "<li>none</li>"
    err_html = ("".join(f"<li>{e(x)}</li>" for x in errors)) if errors else ""
    dec_html = "".join(
        f'<li><a href="{rel(d["file"])}">{e(d["title"])}</a></li>'
        for d in boot.get("decisions", [])
    )
    recent_html = "".join(f"<li>{e(r)}</li>" for r in boot.get("recent", []))
    acct = m.get("account", {})
    acct_html = "".join(
        f"<li><b>{e(k)}</b> → <code>{e(str(val))}</code></li>" for k, val in acct.items()
    )

    return f"""<!doctype html>
<meta charset="utf-8">
<title>film-room — operator index</title>
<style>
  {css_vars({"int": "#0b6b3a", "rs": "#8a5a00", "bad": "#b3261e"})}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--ink);
    font:14.5px/1.55 {FONT_STACK}; }}
  .wrap {{ max-width:1000px; margin:0 auto; padding:36px 26px 72px; }}
  header {{ border-bottom:2px solid var(--ink); padding-bottom:16px; margin-bottom:8px; }}
  h1 {{ font-size:23px; margin:0 0 4px; letter-spacing:-.01em; }}
  .sub {{ color:var(--dim); font-size:13px; }}
  .banner {{ background:#fff8e6; border:1px solid #ecd9a0; border-radius:8px;
    padding:10px 14px; margin:16px 0 26px; font-size:13px; }}
  .banner b {{ color:var(--rs); }}
  .verdict {{ display:flex; gap:22px; flex-wrap:wrap; align-items:baseline; margin:0 0 8px; }}
  .badge {{ font-weight:700; font-size:13px; padding:2px 10px; border-radius:20px; }}
  .badge.ok {{ background:#e7f4ec; color:var(--int); }}
  .badge.bad {{ background:#fbe9e7; color:var(--bad); }}
  h2 {{ font-size:15px; margin:30px 0 8px; }}
  h2 .ev {{ color:var(--dim); font-weight:400; font-size:12.5px; }}
  table {{ width:100%; border-collapse:collapse; }}
  td {{ padding:9px 10px; border-top:1px solid var(--line); vertical-align:top; font-size:13.5px; }}
  td:first-child {{ width:180px; }} td:nth-child(2) {{ width:170px; white-space:nowrap; }}
  .links a {{ color:#0a58ca; text-decoration:none; }} .links a:hover {{ text-decoration:underline; }}
  .muted {{ color:var(--dim); font-size:12px; }}
  .pill {{ display:inline-block; font-size:11px; padding:1px 7px; border-radius:20px; border:1px solid var(--line); }}
  .pill.int {{ color:var(--int); border-color:#bfe3cd; }}
  .pill.rs {{ color:var(--rs); border-color:#ecd9a0; }}
  .pill.st-issued {{ background:var(--soft); }}
  .pill.st-ready {{ background:#e7f4ec; color:var(--int); border-color:#bfe3cd; }}
  .cols {{ display:grid; grid-template-columns:1fr 1fr; gap:26px; margin-top:34px; }}
  .cols h2 {{ margin-top:0; }}
  .learn {{ margin-top:34px; border-top:1px solid var(--line); padding-top:8px; }}
  .diataxis {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; }}
  .quad {{ border:1px solid var(--line); border-radius:8px; padding:12px 14px; }}
  .quad h3 {{ margin:0; font-size:13.5px; }}
  .qsub {{ color:var(--dim); font-size:11.5px; margin:1px 0 6px; }}
  .quad ul {{ margin:0; padding-left:16px; }} .quad li {{ font-size:12.5px; margin:2px 0; }}
  ul {{ margin:6px 0 0; padding-left:18px; }} li {{ margin:3px 0; }}
  a {{ color:#0a58ca; }} code {{ font-size:12px; background:var(--soft); padding:1px 5px; border-radius:4px; }}
  footer {{ margin-top:40px; padding-top:14px; border-top:1px solid var(--line); color:var(--dim); font-size:12px; }}
</style>
<div class="wrap">
  <header>
    <h1>film-room — operator index</h1>
    <div class="sub">The whole output library, one place. Derived from <code>actor-output.yml</code>
      + <code>derived/boot-packet.json</code> · as of <code>{e(boot.get('as_of',''))}</code></div>
  </header>

  <div class="banner"><b>Internal — do not hand this over.</b> This is the operator's view.
    It links the recipient-safe steer/receive packages so you can open them; each keeps its own
    projection when it is actually issued. This page carries no recipient content, only links + status.</div>

  <div class="verdict">
    <span class="badge {ver_cls}">manifest: {e(state)}</span>
    <span class="muted">{len(errors)} errors · {len(pendings)} pending</span>
  </div>
  {'<ul>' + err_html + '</ul>' if err_html else ''}
  <ul class="muted">{pend_html}</ul>

{''.join(sections)}

{diataxis_html()}

  <div class="cols">
    <div>
      <h2>Decision record</h2>
      <ul>{dec_html}</ul>
    </div>
    <div>
      <h2>The account (canonical truth)</h2>
      <ul>{acct_html}</ul>
      <h2>Recent movement</h2>
      <ul>{recent_html}</ul>
    </div>
  </div>

  <footer>Generated {datetime.now().strftime('%Y-%m-%d %H:%M')} by pipeline/operator_index.py ·
    rerun after <code>npm run derive</code> · internal clearance, never issued.</footer>
</div>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--open", action="store_true")
    args = ap.parse_args()

    m = yaml.safe_load(MANIFEST.read_text())
    boot = json.loads(BOOT.read_text()) if BOOT.exists() else {}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(render(m, boot))

    n_out = len(m.get("outputs", []))
    print(f"{n_out} outputs across {len(m.get('actors', []))} actors → wrote {OUT}  (INTERNAL — never issued)")
    if args.open:
        subprocess.run(["open", str(OUT)])


if __name__ == "__main__":
    main()
