#!/usr/bin/env python3
"""Clip-map interchange export (F10) — the substrate rendered to the contract.

Contract: decisions/0009. v1 adopts the existing 25-column downstream
clip-map CSV verbatim so the reference clip-mapper consumes it with zero
hand-tweaks. Two artifacts per export:

  <event>-clip-map-v1.3.csv   the desk contract (25 columns, no extras)
  <event>-edit-plan-v1.3.json the same facts machine-shaped, decision and
                              rationale first-class

v1.1 (additive, ADR-0009 clause 1) — the edit plan gains the timing facts a
renderer needs; the CSV's 25 columns are untouched, because clause 2 adopted
that schema verbatim and adding columns to it is a contract change against the
desk's own mapper. Added: play_end_s, post_window_start_s, post_window_end_s,
apex_candidates_s. Cause: a render pilot compiling a highlight from this export
could not compute the R4 window (apex-2s -> play_end+2.5s) without going back
to the DB, and found that `apex_s` silently collapses a multi-valued detection
to its first candidate.

v1.2 (additive fields + one corrected value) — the export now publishes the
window `render_reel` actually cuts, via the shared `filmroom.resolve_window`.
Added to the edit plan: window_start_s, window_end_s (clamped to the clip).
Corrected: moment_time / apex_s were the first apex candidate by insertion id
while the renderer anchored on the last candidate at or before play_end and
clamped both ends. The export was wrong on its own terms, not merely different:
applied literally its window started before the clip on 72 of 138 jpo clips,
and 8 rows violated the reference mapper's own `clip_in < moment_time <
clip_out` validation (verified in clip-plan-core.mjs 2026-07-22) — rows the
desk's importer rejects. Nothing downstream wanted first-candidate; it was an
unexamined default. Column set, order, and header are unchanged, so this is a
value fix under clause 1's minor bump, not a schema deviation under clause 2.

v1.3 (one changed value, Decision 0070) — moment_time / apex_s / the window
now come from the operator's moment instead of historical apex candidates,
because the product no longer runs video analysis and the renderer no longer
anchors on them. An event with no marked moments exports blank moments and
whole-clip windows, which the reference mapper accepts with a warning. Column
set, order, and header are unchanged: clause 1 (minor), as v1.2 was.

Contract-version placement: the reference consumer's parseCsv treats row 1 as
the header (verified against clip-plan-core.mjs 2026-07-21 — no comment-row
tolerance), so the CSV cannot carry an embedded version without breaking its
only consumer. The version rides the filename and the edit-plan JSON instead;
ADR-0009 clause 1 records this constraint.

Column truths (ADR-0009):
  - identity columns (players, participant_handles) are operator-typed only —
    the substrate holds no operator-typed player names, so they export blank.
    Never detector output (ADR-0002 enforcement surface).
  - footage_credit / rights_status come from clip_rights (F12), latest row
    wins; clips with no rights row export blank — blank, never guessed.
  - rights_status is enum-typed by the consumer as PUBLISH CLEARANCE
    (RIGHTS_OPTIONS: approved/owned/licensed/pending/restricted/unknown, with
    READY_RIGHTS = {approved, owned, licensed} gating their queue — verified
    against clip-plan-core.mjs 2026-07-21). The substrate vocabulary is
    PROVENANCE (own/club-license/third-party/unknown), so the boundary maps:
    own->owned, club-license->licensed, third-party->unknown (correctly held
    from their queue; the third-party fact rides in footage_credit + notes),
    unknown->unknown. Emitting our vocabulary verbatim would false-block
    cleared clips at their rights gate. The edit-plan JSON carries the
    substrate value verbatim.
  - asset_cue carries the F11 editorial role (this consumer overwrites
    asset_cue at import; other consumers read it — nothing breaks).
  - caption_action carries ONLY approved captions (F13): status must be
    'approved' AND the text must pass the copy gate at export time — a
    blocklist entry added after an approval demotes the caption out of the
    artifact (reported, never silent). Drafts export blank with
    copy_status 'draft'.

Contract history (ADR-0009 clause 1):
  1.0  2026-07-21  F10 initial: adopted 25-column downstream schema,
                   decisions in notes, edit-plan JSON sidecar.
  1.1  2026-07-21  additive (minor bump): F11/F12/F13 fill footage_credit /
                   rights_status / asset_cue / copy_status in the CSV; edit
                   plan gains role, rights_status (substrate vocabulary),
                   footage_credit, copy_status. Column set unchanged.
  1.2  2026-07-21  additive (minor bump): F17 edit plan gains captured_at,
                   camera_body, lens from the camera sidecar. CSV UNCHANGED —
                   the 25-column schema is the desk's contract and widening it
                   is a coordinated change; this bump exists because the edit
                   plan is versioned by the same constant, and 1.1 already set
                   the precedent that edit-plan field additions bump it. A
                   consumer reading only the CSV sees nothing new.
  - the CSV has no decision column (adopt, don't invent): decision + rationale
    ride in `notes`; the edit-plan JSON carries them structured.
  - play_type is enum-typed by the consumer (PLAY_OPTIONS editorial stamps,
    verified against clip-plan-core.mjs): only tags that map cleanly are
    emitted there ('rally' today); the full mined-tag list rides in notes and
    the edit-plan JSON. Free-texting our taxonomy into their enum would flag
    every row "unsupported play type".
  - clip_in / clip_out / moment_time are m:ss.ss timecodes (parseTimecode in
    the reference consumer rejects raw seconds).
  - moment_time is the window anchor `render_reel` actually cuts on, resolved by
    the shared `filmroom.resolve_window`: since v1.3, the operator's moment, the
    latest one strictly inside the trim, else blank (Decision 0070). v1.2 used
    the last historical apex candidate at or before play_end, and v1.1 and
    earlier the first one, which contradicted the renderer (see the notes
    above). The historical candidates, play_end, and post_window still ride in
    the edit plan as recorded history; nothing uses them to cut.

Direction of truth is substrate -> export. Nothing here writes the DB.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sqlite3
import sys
from pathlib import Path

import copy_gate

sys.path.insert(0, str(Path(__file__).resolve().parent))
# The window function is shared, not duplicated (one impl — trim-is-the-cut,
# decisions/0009 v1.2); the same import supplies DATA_DIR, so the writable
# data root is no longer env-mirrored here (that mirror existed only while
# this module was stdlib-only).
from filmroom import DATA_DIR, DB_DEFAULT, clip_bounds, resolve_window  # noqa: E402

CONTRACT_VERSION = "1.3"

# Substrate rights provenance -> the consumer's clearance enum (see module
# docstring; ADR-0009 clause 2 note). Additive column FILLS are not contract
# changes; changing this mapping is.
RIGHTS_STATUS_EXPORT = {
    "own": "owned",
    "club-license": "licensed",
    "third-party": "unknown",   # lossy on purpose: clearance not established
    "unknown": "unknown",
}

# The adopted 25 columns, verbatim order (reference CSV header).
COLUMNS = [
    "clip_id", "file", "event", "event_date", "team_a", "team_b", "players",
    "participant_handles", "court", "round", "play_type", "outcome", "score",
    "clip_in", "moment_time", "clip_out", "footage_tone", "ball_visibility",
    "footage_credit", "editor_credit", "rights_status", "copy_status",
    "caption_action", "asset_cue", "notes",
]

def timecode(seconds: float | None) -> str:
    """m:ss.ss — the shape the reference consumer's parseTimecode accepts."""
    if seconds is None:
        return ""
    m, s = divmod(float(seconds), 60)
    return f"{int(m)}:{s:05.2f}"


def export_rows(con: sqlite3.Connection, event: str) -> list[dict]:
    """One row per reviewed clip of the event, latest reel decision wins.

    Rejects are included with their decision in notes — the consumer filters;
    the decided corpus crossing the boundary whole is the point (the Footage
    Desk re-reviewed 138 clips because these facts were unreachable).
    """
    con.row_factory = sqlite3.Row
    clips = con.execute(
        """SELECT c.id, c.label, c.start_s, c.end_s,
                  s.path, s.shot_date, s.event_name,
                  s.captured_at, s.camera_body, s.lens
           FROM clips c JOIN sources s ON s.id = c.source_id
           WHERE s.event_name = ? ORDER BY c.label""",
        (event,)).fetchall()

    rows: list[dict] = []
    for c in clips:
        review = con.execute(
            """SELECT decision, rationale, adjusted_start_s, adjusted_end_s
               FROM reviews WHERE clip_id = ? AND queue = 'reel'
               ORDER BY id DESC LIMIT 1""", (c["id"],)).fetchone()
        if review is None:
            continue  # unreviewed clips carry no decisions to hand off

        tags = [json.loads(e["payload"])["tag"] for e in con.execute(
            "SELECT payload FROM events WHERE clip_id = ? AND type = 'action_tag'",
            (c["id"],)) if e["payload"]]
        seen: set[str] = set()
        tags = [t for t in tags if not (t in seen or seen.add(t))]

        teams = [t["name"] for t in con.execute(
            """SELECT t.name FROM clip_teams ct JOIN teams t ON t.id = ct.team_id
               WHERE ct.clip_id = ? AND t.name IS NOT NULL ORDER BY t.id""",
            (c["id"],))]

        # Apex is MULTI-valued: exp2e_features emits every candidate peak it
        # finds (jpo C2355 has 11, spanning 4.3s-8.6s) with no score to rank
        # them. The full list ships so a consumer is not silently handed one of
        # eleven equally-plausible moments (v1.1) — ordered by TIME, matching
        # the renderer, where v1.1 ordered by insertion id (v1.2).
        apex_candidates = [r["start_s"] for r in con.execute(
            "SELECT start_s FROM events WHERE clip_id = ? AND type = 'apex' "
            "ORDER BY start_s", (c["id"],))]

        # play_end and post_window are single-valued (verified: exactly one row
        # per clip across all 484 clips that carry them). Without these the R4
        # highlight window — apex-2s to play_end+2.5s — cannot be computed from
        # the export alone, which forced a renderer back to the DB (v1.1).
        play_end = con.execute(
            "SELECT start_s FROM events WHERE clip_id = ? AND type = 'play_end' "
            "ORDER BY id LIMIT 1", (c["id"],)).fetchone()
        post_window = con.execute(
            "SELECT start_s, end_s FROM events WHERE clip_id = ? "
            "AND type = 'post_window' ORDER BY id LIMIT 1", (c["id"],)).fetchone()

        # Prefer an approved caption over a newer draft on another platform —
        # the artifact wants shippable words, not the latest keystroke.
        caption = con.execute(
            "SELECT text, status, status_note FROM captions WHERE clip_id = ? "
            "ORDER BY (status = 'approved') DESC, updated_at DESC LIMIT 1",
            (c["id"],)).fetchone()
        # Approved ships when the text passes the gate NOW, or when the flags
        # were seen and overridden with a recorded rationale (status_note) —
        # the human's judgment outranks the list they overrode. Approved with
        # no note but blocked now = the blocklist grew AFTER approval; that
        # approval never saw these flags, so it demotes (surfaced in main()).
        cap_ok = bool(caption and caption["status"] == "approved"
                      and (caption["status_note"]
                           or not copy_gate.lint(caption["text"])))
        cap_regressed = bool(caption and caption["status"] == "approved"
                             and not cap_ok)

        role = con.execute(
            "SELECT role FROM editorial_roles WHERE clip_id = ? "
            "ORDER BY id DESC LIMIT 1", (c["id"],)).fetchone()
        rights = con.execute(
            "SELECT footage_credit, rights_status FROM clip_rights "
            "WHERE clip_id = ? ORDER BY id DESC LIMIT 1", (c["id"],)).fetchone()
        adjustment = con.execute(
            """SELECT exposure, temperature, saturation, contrast
               FROM clip_adjustments WHERE clip_id = ?""", (c["id"],)).fetchone()

        # Both of these come from the same helpers render_reel uses, so the
        # exported clip span and window are the ones that would be cut.
        # Publishing a second opinion here is what made v1.1 disagree with the
        # renderer (see v1.2 note).
        clip_in, clip_out = clip_bounds(con, c["id"])
        win_start, win_end, anchor = resolve_window(con, c["id"])
        decision, rationale = review["decision"], review["rationale"]

        rows.append({
            "clip_id": f"{event}-{c['label'].lower()}",
            "file": Path(c["path"]).name,
            "event": c["event_name"],
            "event_date": c["shot_date"] or "",
            "team_a": teams[0] if len(teams) > 0 else "",
            "team_b": teams[1] if len(teams) > 1 else "",
            "players": "",               # operator-typed only; none exist (ADR-0009 §4)
            "participant_handles": "",   # same
            "court": "", "round": "", "score": "",
            "play_type": "rally" if "rally" in tags else "",
            "outcome": "",
            "clip_in": timecode(clip_in),
            "moment_time": timecode(anchor),
            "clip_out": timecode(clip_out),
            "footage_tone": "", "ball_visibility": "",
            "footage_credit": (rights["footage_credit"] or "") if rights else "",
            "editor_credit": "",
            "rights_status": RIGHTS_STATUS_EXPORT[rights["rights_status"]] if rights else "",
            "copy_status": ("approved" if cap_ok else "draft") if caption else "",
            "caption_action": caption["text"] if cap_ok else "",
            "asset_cue": role["role"] if role else "",
            "notes": " · ".join(
                [f"{decision} — {rationale}" if rationale else decision]
                + ([f"tags: {', '.join(tags)}"] if tags else [])
                # the lossy mapping case: the provenance fact the clearance
                # column can't carry travels in prose
                + (["rights: third-party footage"]
                   if rights and rights["rights_status"] == "third-party" else [])),
            # extra facts for the edit plan only (stripped from the CSV):
            "_decision": decision,
            "_rationale": rationale or "",
            "_clip_in_s": clip_in,
            "_clip_out_s": clip_out,
            "_apex_s": anchor,
            "_window_start_s": win_start,
            "_window_end_s": win_end,
            "_apex_candidates_s": apex_candidates,
            "_play_end_s": play_end["start_s"] if play_end else None,
            "_post_window_start_s": post_window["start_s"] if post_window else None,
            "_post_window_end_s": post_window["end_s"] if post_window else None,
            "_tags": tags,
            "_teams": teams,
            "_role": role["role"] if role else None,
            "_rights_status": rights["rights_status"] if rights else None,
            "_caption_text": caption["text"] if caption else "",
            "_copy_regressed": cap_regressed,
            # F17 capture provenance — edit plan only. Deliberately NOT new CSV
            # columns: the 25-column schema is the consumer's contract and
            # widening it is a coordinated version change (ADR-0009 clause 1),
            # while the edit plan is film-room's own shape.
            "_captured_at": c["captured_at"] or "",
            "_camera_body": c["camera_body"] or "",
            "_lens": c["lens"] or "",
            "_adjustment": dict(adjustment) if adjustment else None,
        })
    return rows


def to_csv(rows: list[dict]) -> str:
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=COLUMNS, extrasaction="ignore",
                       lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return out.getvalue()


def to_edit_plan(rows: list[dict], event: str) -> dict:
    """Machine shape: decision/rationale first-class. Deterministic — no
    timestamps, so the golden interchange baseline (I-1) can byte-diff it."""
    return {
        "contract_version": CONTRACT_VERSION,
        "kind": "film-room-edit-plan",
        "event": event,
        "counts": _counts(rows),
        "clips": [{
            "clip_id": r["clip_id"],
            "file": r["file"],
            "decision": r["_decision"],
            "rationale": r["_rationale"],
            "clip_in_s": r["_clip_in_s"],
            "clip_out_s": r["_clip_out_s"],
            "apex_s": r["_apex_s"],
            "window_start_s": r["_window_start_s"],
            "window_end_s": r["_window_end_s"],
            "apex_candidates_s": r["_apex_candidates_s"],
            "play_end_s": r["_play_end_s"],
            "post_window_start_s": r["_post_window_start_s"],
            "post_window_end_s": r["_post_window_end_s"],
            "tags": r["_tags"],
            "teams": r["_teams"],
            "role": r["_role"],
            # substrate vocabulary verbatim (own/club-license/third-party/
            # unknown) — the CSV column carries the consumer's clearance enum
            "rights_status": r["_rights_status"],
            "footage_credit": r["footage_credit"],
            # the working text regardless of approval (it is named draft);
            # copy_status says whether the CSV shipped it
            "caption_draft": r["_caption_text"],
            "copy_status": r["copy_status"],
            "captured_at": r["_captured_at"],
            "camera_body": r["_camera_body"],
            "lens": r["_lens"],
            **({"clip_adjustment": r["_adjustment"]} if r["_adjustment"] else {}),
        } for r in rows],
    }


def _counts(rows: list[dict]) -> dict:
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["_decision"]] = counts.get(r["_decision"], 0) + 1
    return counts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", type=Path, default=DB_DEFAULT)
    ap.add_argument("--event", help="sources.event_name to export")
    ap.add_argument("--list-events", action="store_true")
    ap.add_argument("--out-dir", type=Path, default=None,
                    help="default: data/exports/<event>/")
    args = ap.parse_args()

    if not args.db.exists():
        print(f"no database at {args.db}", file=sys.stderr)
        return 2
    con = sqlite3.connect(args.db)
    con.row_factory = sqlite3.Row
    try:
        if args.list_events:
            for r in con.execute(
                    "SELECT event_name, COUNT(*) n FROM sources "
                    "WHERE event_name IS NOT NULL GROUP BY event_name ORDER BY 1"):
                print(f"{r['event_name']}  ({r['n']} sources)")
            return 0
        if not args.event:
            ap.error("--event required (or --list-events)")
        rows = export_rows(con, args.event)
        if not rows:
            print(f"no reviewed clips for event '{args.event}'", file=sys.stderr)
            return 1
        regressed = [r["clip_id"] for r in rows if r["_copy_regressed"]]
        if regressed:
            print(f"WARNING: {len(regressed)} approved caption(s) now hit the "
                  f"copy blocklist and were demoted to draft in this export "
                  f"({', '.join(regressed)}) — re-approve or fix in Handoff",
                  file=sys.stderr)
        out_dir = args.out_dir or (DATA_DIR / "exports" / args.event)
        out_dir.mkdir(parents=True, exist_ok=True)
        csv_path = out_dir / f"{args.event}-clip-map-v{CONTRACT_VERSION}.csv"
        json_path = out_dir / f"{args.event}-edit-plan-v{CONTRACT_VERSION}.json"
        csv_path.write_text(to_csv(rows))
        json_path.write_text(json.dumps(to_edit_plan(rows, args.event), indent=2) + "\n")
        print(f"{len(rows)} clips ({_counts(rows)}) ->")
        print(f"  {csv_path}")
        print(f"  {json_path}")
        return 0
    finally:
        con.close()


if __name__ == "__main__":
    sys.exit(main())
