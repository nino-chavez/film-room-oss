#!/usr/bin/env python3
"""Caption drafts — copy is a renderer over the event timeline (R6 / F9).

Run (repo root):
  python3 pipeline/captions.py --event <e>                 # draft for every pick
  python3 pipeline/captions.py --event <e> --platform tiktok
  python3 pipeline/captions.py --clip C1870 --platform instagram

Design rules, each of them load-bearing:

1. NEVER FABRICATE. A caption may only state what the substrate knows: the
   event, venue, date, resolved team names, and OPERATOR-CONFIRMED play tags.
   No scores, no player names, no invented narrative ("what a comeback!"), no
   match situation. The substrate does not know those, so the drafter cannot
   say them. This is the same rule the review queue enforces on detectors,
   applied to copy.

2. HISTORICAL DETECTOR TAGS ARE NOT CAPTION FACTS. Operator-sourced tags (mined
   from review rationales) compose the hook. Historical detector rows remain in
   the timeline but are neither returned nor shown to the operator here.

3. DRAFTS ONLY. Nothing here posts anything. Output is text for the operator to
   edit and use; the edit is what ships (DP-3, DP-5).

4. THE CLUB'S VOICE, NOT THE OPERATOR'S. These captions run on a club's
   channels, so the tone config lives in config/club-profile.json — handles,
   standing hashtags, and a tone knob. Club copy is deliberately independent
   from the operator's personal voice (output-layer-design.md).

Platform profiles are data (PLATFORMS below) — adding a channel is a dict
entry, not a code path.
"""

import argparse
import json
import re
import sqlite3
from pathlib import Path

# Honors FILMROOM_CONFIG_DIR and FILMROOM_DATA_DIR (bundled app: config and
# data live in app-data, not the signed read-only Resources) — hardcoding
# ROOT-relative paths here read stale copies or write into the bundle.
from filmroom import (CLUB_PROFILE, DB_DEFAULT as DEFAULT_DB, RESOURCE_ROOT,
                      club_profile, rel)  # noqa: E402

ROOT = RESOURCE_ROOT

# Fallback when no club profile is configured — deliberately generic so an
# unconfigured install produces usable-but-plain copy instead of someone
# else's branding.
DEFAULT_CLUB = {
    "club_name": "", "handle": "", "hashtags": ["volleyball"],
    "tone": "plain",
}

# Per-platform shape. char_limit is the platform's own cap; the drafter aims
# well under it (short captions outperform long ones on every one of these).
PLATFORMS = {
    "instagram":     {"char_limit": 2200, "hashtags": 8, "block_tags": True,  "title": False},
    "tiktok":        {"char_limit": 2200, "hashtags": 5, "block_tags": False, "title": False},
    "youtube_short": {"char_limit": 5000, "hashtags": 3, "block_tags": True,  "title": True},
    "x":             {"char_limit": 280,  "hashtags": 2, "block_tags": False, "title": False},
}

# Hook phrasing per operator-confirmed play tag. Only social-worthy tags appear:
# the reject-side vocabulary (service_error, player_error, unusable, ...) has no
# entry, so a clip tagged only with those drafts a context line and no hook
# rather than celebrating an error. Phrasings stay factual — they name the play,
# they do not narrate a result the substrate can't see.
HOOKS = {
    "pass_set_kill":   "Pass, set, kill.",
    "ace_serve":       "Ace.",
    "solo_block":      "Solo block.",
    "block":           "Block at the net.",
    "block_touch":     "Block touch.",
    "bounce_kill":     "Bounce kill.",
    "sky_ball":        "Up in the lights.",
    "joust":           "Joust at the net.",
    "setter_play":     "Setter doing setter things.",
    "one_handed_set":  "One-handed set.",
    "defensive_play":  "Dig of the day.",
    "rally":           "Long rally.",
    "team_coverage":   "Whole team covering.",
    "celebration":     "Bench went up.",
    "was_it_in":       "You make the call.",
    "humor":           "Volleyball has jokes.",
    "broken_play":     "Broken play, still finished it.",
    "missed_block":    "Swing found the seam.",
}

# Tags that must never seed a hook even if operator-confirmed — routing/craft
# vocabulary and the reject side.
NO_HOOK = {"clean_camera", "camera_issues", "slow_mo_candidate", "unusable",
           "b_roll", "compilation_cut", "too_short", "lowlight",
           "service_error", "serve_receive_error", "player_error",
           "point_on_error", "net_violation"}


def load_club() -> dict:
    """Club profile over the drafter's defaults. Reader lives in filmroom (I-2:
    four modules used to each open this file their own way)."""
    return {**DEFAULT_CLUB, **club_profile()}


def _slug_tag(s: str) -> str:
    """Event/venue name -> hashtag token. Empty when nothing survives."""
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def clip_facts(con: sqlite3.Connection, clip_id: int) -> dict:
    """Everything the substrate knows about one clip that copy may use."""
    row = con.execute(
        """SELECT c.id, c.label, s.event_name, s.shot_date, s.venue
           FROM clips c JOIN sources s ON s.id = c.source_id WHERE c.id = ?""",
        (clip_id,)).fetchone()
    if not row:
        raise SystemExit(f"no clip id {clip_id}")
    f = dict(row)

    confirmed = []
    for e in con.execute(
            "SELECT payload, provenance FROM events"
            " WHERE clip_id = ? AND type = 'action_tag'", (clip_id,)):
        try:
            p = json.loads(e["payload"]) if e["payload"] else {}
        except json.JSONDecodeError:
            continue
        tag = p.get("tag")
        if not tag:
            continue
        # Mined-from-rationale is the operator speaking. Historical detector
        # rows remain in the timeline but cannot become caption facts.
        if e["provenance"].startswith("mine_rationales"):
            confirmed.append(tag)
    f["confirmed_tags"] = sorted(set(confirmed))

    f["teams"] = [r["name"] for r in con.execute(
        """SELECT t.name FROM clip_teams ct JOIN teams t ON t.id = ct.team_id
           WHERE ct.clip_id = ? AND t.name IS NOT NULL AND t.name != ''""",
        (clip_id,))]
    # The operator's own words on this clip — shown to the drafter's user as
    # raw material, never pasted into a draft (it is shorthand, not copy).
    r = con.execute(
        "SELECT rationale FROM reviews WHERE clip_id = ? AND rationale IS NOT NULL"
        " AND rationale != '' ORDER BY decided_at DESC LIMIT 1", (clip_id,)).fetchone()
    f["rationale"] = r["rationale"] if r else ""
    return f


def draft(facts: dict, platform: str, club: dict | None = None) -> dict:
    """Compose one platform draft from substrate facts. Pure function."""
    if platform not in PLATFORMS:
        raise SystemExit(f"unknown platform {platform!r} (have: {', '.join(PLATFORMS)})")
    spec = PLATFORMS[platform]
    club = club or load_club()

    hook = ""
    for t in facts.get("confirmed_tags", []):
        if t in HOOKS and t not in NO_HOOK:
            hook = HOOKS[t]
            break

    # Context: only what is known. Each clause is dropped entirely when its
    # fact is missing, which is why an unresolved-team corpus still drafts.
    bits = []
    teams = [t for t in facts.get("teams", []) if t]
    if len(teams) >= 2:
        bits.append(f"{teams[0]} vs {teams[1]}")
    elif teams:
        bits.append(teams[0])
    if facts.get("event_name"):
        bits.append(str(facts["event_name"]).replace("-", " "))
    if facts.get("venue"):
        bits.append(str(facts["venue"]))
    context = " · ".join(bits)

    # Event earns a hashtag; venue does not — venue is a place description
    # ("outdoor grass"), which reads as noise in tag form.
    tags = list(club.get("hashtags") or [])
    ev_tag = _slug_tag(facts.get("event_name"))
    if ev_tag and ev_tag not in tags:
        tags.append(ev_tag)
    tags = tags[:spec["hashtags"]]
    tagline = " ".join(f"#{t}" for t in tags)

    # Where the platform carries a separate title, the hook goes there and the
    # body starts at context — repeating it reads as a stutter.
    lines = [x for x in ((None if spec["title"] else hook), context) if x]
    if club.get("handle"):
        lines.append(club["handle"])
    body = "\n".join(lines)
    if tagline:
        body = f"{body}\n\n{tagline}" if spec["block_tags"] else f"{body} {tagline}"
    body = body.strip()[:spec["char_limit"]]

    out = {"platform": platform, "text": body,
           "rationale": facts.get("rationale", ""),
           "used_tags": facts.get("confirmed_tags", [])}
    if spec["title"]:
        title = hook or context or facts.get("label", "")
        out["title"] = title[:100]
    return out


def draft_for_clip(con, clip_id: int, platform: str, club=None) -> dict:
    return draft(clip_facts(con, clip_id), platform, club)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", type=Path, default=DEFAULT_DB)
    ap.add_argument("--event")
    ap.add_argument("--clip", help="clip label, e.g. C1870")
    ap.add_argument("--platform", default="instagram", choices=sorted(PLATFORMS))
    args = ap.parse_args()

    con = sqlite3.connect(args.db)
    con.row_factory = sqlite3.Row
    club = load_club()
    if not CLUB_PROFILE.exists():
        # `rel` because CONFIG_DIR follows FILMROOM_CONFIG_DIR: in the packaged
        # app it points at app-data, outside the repo, and relative_to() raises
        # there — this note used to crash the drafter on exactly the install
        # that most needs it (no profile yet, config not under ROOT).
        print(f"note: no {rel(CLUB_PROFILE)} — drafting without club branding\n")

    if args.clip:
        row = con.execute("SELECT id FROM clips WHERE label = ?", (args.clip,)).fetchone()
        if not row:
            raise SystemExit(f"no clip labelled {args.clip}")
        ids = [row["id"]]
    else:
        # Picks only: captions are for what ships.
        ids = [r["id"] for r in con.execute(
            """SELECT c.id FROM clips c JOIN sources s ON s.id = c.source_id
               WHERE (?1 IS NULL OR s.event_name = ?1)
                 AND (SELECT decision FROM reviews WHERE clip_id = c.id
                      ORDER BY decided_at DESC LIMIT 1) = 'pick'
               ORDER BY c.label""", (args.event,))]

    if not ids:
        print("no picks to draft for.")
        return
    for cid in ids:
        d = draft_for_clip(con, cid, args.platform, club)
        facts = clip_facts(con, cid)
        print(f"--- {facts['label']} [{args.platform}]")
        if d.get("title"):
            print(f"title: {d['title']}")
        print(d["text"])
        print()
    print(f"{len(ids)} draft(s) — edit before anything ships; nothing here posts.")


if __name__ == "__main__":
    main()
