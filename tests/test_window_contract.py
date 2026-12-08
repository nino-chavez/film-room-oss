#!/usr/bin/env python3
"""Properties the clip-map export must hold, on cases the golden fixture cannot reach.

    python3 tests/test_window_contract.py

The golden baseline (tests/golden/) is a same-outcome net: it catches any change
against ONE recorded corpus. It cannot catch a bug the corpus never exercises,
and jpo does not exercise much — every clip starts at 0.0 and not one of its 292
reel reviews carries a trim. Two real defects hid in exactly that blind spot:

  * the export published the first apex candidate unclamped, which put 8 rows
    outside the reference mapper's own `clip_in < moment_time < clip_out` rule
    and started the window before the clip on 72 of 138 clips (fixed v1.2);
  * `resolve_window` took clip bounds as a parameter, so the renderer clamped to
    the raw span while the export clamped to the reviewer-adjusted one — invisible
    without a trimmed clip (fixed by `clip_bounds`).

Decision 0070 (contract v1.3) moved the anchor from historical apex candidates
to the operator's moment, the latest one strictly inside the trim. The substrate
keeps its historical apex, play-end, and celebration rows so every check below
also proves they no longer shape a window.

So this file builds its own substrate, small and adversarial, and asserts the
properties rather than a recorded output. It needs no fixture, no Drive mount and
no renders. The two layers answer different questions and both are load-bearing:
golden says "did anything change?", this says "is the change legal?".
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))

from export_clipmap import export_rows, to_edit_plan  # noqa: E402
from filmroom import (POST_ROLL_S, PRE_ROLL_S, clip_bounds, init_db,  # noqa: E402
                      resolve_window)

PROV = "test_window_contract@1"
# Operator moments per clip, in insertion order (the latest inserted wins).
MOMENTS: dict[str, list[float]] = {}


def substrate() -> sqlite3.Connection:
    """One event, five clips, each an edge the corpus lacks."""
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    init_db(con)

    def clip(label, start, end, apexes, play_end, *, adjusted=None, celeb=None,
             post=None, decision="pick", moments=()):
        sid = con.execute(
            "INSERT INTO sources (path, mode, event_name, duration_s) "
            "VALUES (?, 'per-play', 'unit', ?) RETURNING id",
            (f"footage/{label}.MP4", end)).fetchone()[0]
        cid = con.execute(
            "INSERT INTO clips (source_id, label, start_s, end_s, origin) "
            "VALUES (?, ?, ?, ?, 'operator-trigger') RETURNING id",
            (sid, label, start, end)).fetchone()[0]
        for a in apexes:
            con.execute("INSERT INTO events (source_id, clip_id, type, start_s, provenance)"
                        " VALUES (?, ?, 'apex', ?, ?)", (sid, cid, a, PROV))
        if play_end is not None:
            con.execute("INSERT INTO events (source_id, clip_id, type, start_s, provenance)"
                        " VALUES (?, ?, 'play_end', ?, ?)", (sid, cid, play_end, PROV))
        if post is not None:
            con.execute("INSERT INTO events (source_id, clip_id, type, start_s, end_s,"
                        " provenance) VALUES (?, ?, 'post_window', ?, ?, ?)",
                        (sid, cid, post[0], post[1], PROV))
        if celeb is not None:
            con.execute("INSERT INTO features (clip_id, name, value, provenance)"
                        " VALUES (?, 'celebration_energy', ?, ?)", (cid, celeb, PROV))
        for m in moments:
            con.execute("INSERT INTO events (source_id, clip_id, type, start_s, end_s,"
                        " provenance) VALUES (?, ?, 'moment', ?, ?, 'operator')",
                        (sid, cid, m, m))
        MOMENTS[label] = list(moments)
        con.execute("INSERT INTO reviews (clip_id, queue, decision, adjusted_start_s,"
                    " adjusted_end_s) VALUES (?, 'reel', ?, ?, ?)",
                    (cid, decision, *(adjusted or (None, None))))
        return cid

    # the shape that broke: candidates cluster early, the decisive one is late.
    # First-candidate would anchor at 0.4 -> window start -1.6. The operator
    # marked early, then re-marked the decisive beat; the latest mark wins.
    clip("EARLY", 0, 15.5, [0.4, 0.9, 1.2, 8.6], 10.0, moments=(0.4, 8.6))
    # the moment sits inside the lead-in: no rule can produce a 2s pre-roll
    clip("TIGHT", 0, 4.0, [0.2, 0.5], 1.5, moments=(0.5,))
    # the tail runs past the end of the footage
    clip("SHORTTAIL", 0, 9.0, [3.0, 7.4], 8.0, moments=(7.4,))
    # a reviewer trimmed it — the case jpo has zero of
    clip("TRIMMED", 0, 20.0, [2.0, 12.0, 17.5], 18.0, adjusted=(11.0, 15.0),
         moments=(12.0,))
    # historical celebration rows once extended the tail to post_window's end;
    # they must not any more
    clip("CELEB", 0, 30.0, [5.0, 12.0, 19.0], 14.0, celeb=1.0, post=(15.0, 22.0),
         moments=(12.0,))
    # the trim cuts AWAY the latest mark (3.0, inserted last) and keeps an
    # earlier one. Taking the latest mark over the unfiltered list anchors on a
    # moment the clip no longer contains, so the rule must filter by the trim
    # before choosing, not clamp after.
    clip("TRIMLATE", 0, 20.0, [2.0, 3.0, 13.0], 4.0, adjusted=(10.0, 16.0),
         moments=(13.0, 3.0))
    # every mark sits exactly ON a boundary. The mapper's rule is strict, so
    # anchoring on one would be rejected just as hard as anchoring outside; the
    # clip must fall back to no moment at all.
    clip("BOUNDARY", 0, 10.0, [0.0, 10.0], 5.0, moments=(0.0, 10.0))
    # analyzed before Decision 0070 and never marked: its historical apexes and
    # play_end must not anchor anything
    clip("UNMARKED", 0, 12.0, [3.0, 6.0], 8.0)
    con.commit()
    return con


def main() -> int:
    con = substrate()
    rows = export_rows(con, "unit")
    plan = to_edit_plan(rows, "unit")
    by_id = {c["clip_id"]: c for c in plan["clips"]}
    failures: list[str] = []

    def check(name, ok, detail=""):
        print(f"  {'ok  ' if ok else 'FAIL'}  {name}{'' if ok else f'  — {detail}'}")
        if not ok:
            failures.append(name)

    print(f"{len(rows)} clips exported\n")
    for c in plan["clips"]:
        cid, lo, hi = c["clip_id"], c["clip_in_s"], c["clip_out_s"]
        ws, we, anchor = c["window_start_s"], c["window_end_s"], c["apex_s"]

        # 1. the window is a span of footage that exists. This is what failed on
        #    72 of 138 jpo clips before v1.2 and what no golden diff would flag,
        #    because the baseline recorded the broken value as "expected".
        check(f"{cid}: window inside the clip",
              lo <= ws < we <= hi, f"clip {lo}-{hi}, window {ws}-{we}")

        # 2. the reference consumer's own validation (clip-plan-core.mjs):
        #    a moment ON the boundary is a hard error there, not a warning, while
        #    a BLANK moment is only a warning — so no-moment is the safe fallback.
        check(f"{cid}: moment blank or strictly inside the clip",
              anchor is None or lo < anchor < hi, f"moment {anchor} against {lo}-{hi}")

        # 3. the anchor rule itself (Decision 0070): the latest operator moment
        #    the clip still contains. Moments are timed on the source, so a trim
        #    can put some outside the clip; only the ones inside can anchor it.
        label = cid.removeprefix("unit-").upper()
        kept = [m for m in MOMENTS[label] if lo < m < hi]
        expect = kept[-1] if kept else None
        check(f"{cid}: anchor is the latest moment inside the clip",
              anchor == expect, f"got {anchor}, expected {expect} of {MOMENTS[label]}")
        # 3b. and the window is exactly the pre/post roll around it, clamped.
        if expect is not None:
            want = (max(lo, expect - PRE_ROLL_S), min(hi, expect + POST_ROLL_S))
            check(f"{cid}: window is the roll around the moment, clamped",
                  (ws, we) == want, f"window {ws}-{we}, expected {want}")

    # 4. a trim is a decision: it moves the exported span AND the window it
    #    contains. jpo cannot test this — no clip in it is trimmed.
    t = by_id["unit-trimmed"]
    check("TRIMMED: exported span is the reviewer's, not the detector's",
          (t["clip_in_s"], t["clip_out_s"]) == (11.0, 15.0),
          f"got {t['clip_in_s']}-{t['clip_out_s']}, expected 11.0-15.0")
    check("TRIMMED: window respects the trim and is non-empty",
          11.0 <= t["window_start_s"] < t["window_end_s"] <= 15.0,
          f"window {t['window_start_s']}-{t['window_end_s']}")
    check("TRIMMED: anchor is a moment the trim kept",
          11.0 <= t["apex_s"] <= 15.0, f"anchor {t['apex_s']} outside 11.0-15.0")

    # 5. boundary-only candidates leave no usable moment: blank, whole clip.
    bnd = by_id["unit-boundary"]
    check("BOUNDARY: no moment rather than a boundary moment",
          bnd["apex_s"] is None, f"anchor {bnd['apex_s']}")
    check("BOUNDARY: falls back to the whole clip",
          (bnd["window_start_s"], bnd["window_end_s"]) == (0.0, 10.0),
          f"window {bnd['window_start_s']}-{bnd['window_end_s']}")
    check("BOUNDARY: CSV moment_time is blank, which the mapper only warns on",
          next(r for r in rows if r["clip_id"] == "unit-boundary")["moment_time"] == "",
          "expected empty moment_time")

    # 5b. historical analysis no longer anchors or extends anything.
    un = by_id["unit-unmarked"]
    check("UNMARKED: historical apexes do not anchor",
          un["apex_s"] is None, f"anchor {un['apex_s']}")
    check("UNMARKED: the whole clip is the window",
          (un["window_start_s"], un["window_end_s"]) == (0.0, 12.0),
          f"window {un['window_start_s']}-{un['window_end_s']}")
    ce = by_id["unit-celeb"]
    check("CELEB: celebration rows no longer extend the window",
          ce["window_end_s"] == 12.0 + POST_ROLL_S, f"window end {ce['window_end_s']}")

    # 6. both helpers agree — the divergence that shipped in v1.2's first cut was
    #    exactly this pair disagreeing for a trimmed clip.
    cid = con.execute("SELECT id FROM clips WHERE label = 'TRIMMED'").fetchone()[0]
    b, w = clip_bounds(con, cid), resolve_window(con, cid)
    check("clip_bounds and resolve_window clamp to the same span",
          b[0] <= w[0] and w[1] <= b[1], f"bounds {b}, window {w[:2]}")

    print()
    if failures:
        print(f"FAILED: {len(failures)}")
        return 1
    print("all window-contract properties hold")
    return 0


if __name__ == "__main__":
    sys.exit(main())
