#!/usr/bin/env python3
"""Golden-master capture/check for the delivery pipeline.

  python3 tools/capture_golden.py capture --event jpo
  python3 tools/capture_golden.py check   --event jpo

The golden master is the same-outcome contract for portability remediation:
one codebase, refactored in place — every seam extraction is proven against
this baseline instead of a parallel second build.

Three layers, committed under tests/golden/<event>/:
  substrate.json        full-event selection contract — which clips are keeps,
                        their content hashes and dimensions. Deterministic.
  render-baseline.json  deliver_album manifest for a fixed clip subset
                        (+ full-file sha256, env snapshot). Structural fields
                        are the contract; byte hashes are informational only
                        (x264/ffmpeg builds differ across machines).
  interchange-baseline.json
                        F10 clip-map export snapshot — infrastructure item I-1,
                        required by ADR-0009 §6 ("no export code change ships
                        without the baseline passing"). Column set and the
                        structural columns are contract; the free-text columns
                        (notes / footage_tone / caption_action) and the edit
                        plan's rationale + caption_draft are informational.

Renders land under data/golden*/ (gitignored). `check` re-renders the same
subset into a scratch dir and diffs the layers against the committed baseline.
mid_luma tolerance ±3 follows the console-build grade acceptance (channel-mean
delta <= 2.7/255).

The interchange layer is DB-only — no renders, no Drive mount — so an exporter
change can be gated on its own:

  python3 tools/capture_golden.py check --event jpo --layer interchange
"""
import argparse
import json
import platform
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
from filmroom import DB_DEFAULT, ROOT, connect  # noqa: E402
from export_clipmap import (  # noqa: E402
    COLUMNS, CONTRACT_VERSION, export_rows, to_csv, to_edit_plan,
)

GOLDEN_DIR = ROOT / "tests" / "golden"
# ADR-0009 §6 splits the interchange snapshot: structural columns are the
# contract (a diff fails check), free text is informational (reported only).
# Free text is what a human writes or the pipeline drafts — it is expected to
# churn without the contract having changed.
INFORMATIONAL_COLUMNS = ("footage_tone", "caption_action", "notes")
INFORMATIONAL_PLAN_FIELDS = ("rationale", "caption_draft")


def notes_contract(notes: str) -> str:
    """The structural skeleton of the `notes` column.

    `notes` is free text in the main, but it is also the CSV's ONLY carrier of
    the decision — the schema has no decision column (export_clipmap docstring;
    ADR-0009 §2 "adopt, don't invent"). Treating the whole cell as
    informational would let a refactor that drops the "<decision> — " prefix
    ship a 138-row CSV with no decisions on it and still pass the gate, which
    is precisely the duplicate-review failure the contract exists to prevent.

    So: the decision token and the tag segment are contract; only the
    operator's rationale prose is informational.
    """
    segments = notes.split(" · ")
    head = segments[0].split(" — ", 1)[0]          # decision token, prose dropped
    return " · ".join([head] + segments[1:])       # tag segments ride along


def csv_contract_text(rows: list[dict]) -> str:
    """`to_csv` output with the free-text columns blanked.

    The row-level diff compares the pre-serialization dicts, so it never
    exercises the serializer itself: a change to to_csv that drops the header
    row or alters the line terminator would break the sole consumer
    (parseCsv reads row 1 as the header, no tolerance) with the gate green.
    Blanking free text first keeps this byte-exact without failing on prose.
    """
    scrubbed = [{**r, **{c: "" for c in INFORMATIONAL_COLUMNS}} for r in rows]
    return to_csv(scrubbed)
# First 8 keeps by label + the event's two 4K keeps (scale-path coverage).
# Fixed, not queried: the subset must not drift when the DB gains clips.
# Gap, recorded: jpo has no vertical keeps, so the vertical-watermark path
# is uncovered until an event with vertical footage gets a golden entry.
SUBSET = {"jpo": ["C2260", "C2262", "C2263", "C2265", "C2266", "C2268",
                  "C2269", "C2271", "C2398", "C2399"]}
LUMA_TOL = 3.0
DUR_TOL = 0.15


def keeps_rows(con, event: str) -> list[dict]:
    return [dict(r) for r in con.execute(
        """SELECT c.label, r.decision, s.content_hash, s.mode,
                  s.width, s.height, round(s.duration_s, 2) AS duration_s
           FROM clips c JOIN sources s ON s.id = c.source_id
           JOIN reviews r ON r.id = (SELECT MAX(id) FROM reviews
                                     WHERE clip_id = c.id AND queue = 'reel')
           WHERE s.event_name = ? AND c.origin = 'operator-trigger'
             AND r.decision IN ('keep', 'pick')
           ORDER BY c.label""", (event,))]


def substrate(con, event: str) -> dict:
    rows = keeps_rows(con, event)
    return {"event": event,
            "keeps_n": len(rows),
            "picks_n": sum(1 for r in rows if r["decision"] == "pick"),
            "keeps": rows}


def interchange(con, event: str) -> dict:
    """F10's export rendered to its committed shape. Deterministic: no renders,
    no filesystem, no clock — the exporter is read-only over the substrate."""
    rows = export_rows(con, event)
    return {"contract_version": CONTRACT_VERSION,
            "columns": list(COLUMNS),
            "rows_n": len(rows),
            "csv_contract_text": csv_contract_text(rows),
            "csv_rows": [{c: r.get(c, "") for c in COLUMNS} for r in rows],
            "edit_plan": to_edit_plan(rows, event)}


def diff_interchange(base: dict, now: dict) -> tuple[list[str], list[str]]:
    problems, info = [], []
    if base["contract_version"] != now["contract_version"]:
        problems.append(f"contract_version: {base['contract_version']} -> "
                        f"{now['contract_version']} (ADR-0009 §1: record the reason)")
    if base["columns"] != now["columns"]:
        problems.append(f"columns: {base['columns']} -> {now['columns']} "
                        f"(ADR-0009 §2: schema deviations are contract changes)")
        return problems, info  # per-row diffing is meaningless once columns move
    if base["rows_n"] != now["rows_n"]:
        problems.append(f"row count: {base['rows_n']} -> {now['rows_n']}")
    if base.get("csv_contract_text") != now["csv_contract_text"]:
        b_lines = base.get("csv_contract_text", "").splitlines()
        n_lines = now["csv_contract_text"].splitlines()
        if b_lines[:1] != n_lines[:1]:
            problems.append(f"CSV header row: {b_lines[:1]} -> {n_lines[:1]}")
        else:
            problems.append("CSV serialization changed (quoting, line terminator, "
                            "or a structural cell) — to_csv output is contract")

    base_by = {r["clip_id"]: r for r in base["csv_rows"]}
    now_by = {r["clip_id"]: r for r in now["csv_rows"]}
    for clip_id in sorted(set(base_by) | set(now_by)):
        b, n = base_by.get(clip_id), now_by.get(clip_id)
        if b is None or n is None:
            problems.append(f"{clip_id}: {'added' if b is None else 'removed'}")
            continue
        for col in COLUMNS:
            if b[col] == n[col]:
                continue
            if col == "notes":
                # Free text in the main, but the CSV's only decision carrier.
                if notes_contract(b[col]) != notes_contract(n[col]):
                    problems.append(f"{clip_id}.notes: decision/tags changed — "
                                    f"{notes_contract(b[col])!r} -> "
                                    f"{notes_contract(n[col])!r}")
                else:
                    info.append(f"{clip_id}.notes: rationale prose changed")
            elif col in INFORMATIONAL_COLUMNS:
                info.append(f"{clip_id}.{col}: free text changed")
            else:
                problems.append(f"{clip_id}.{col}: {b[col]!r} -> {n[col]!r}")

    bp = {c["clip_id"]: c for c in base["edit_plan"]["clips"]}
    np_ = {c["clip_id"]: c for c in now["edit_plan"]["clips"]}
    for clip_id in sorted(set(bp) | set(np_)):
        b, n = bp.get(clip_id), np_.get(clip_id)
        if b is None or n is None:
            problems.append(f"edit_plan {clip_id}: "
                            f"{'added' if b is None else 'removed'}")
            continue
        for field in sorted(set(b) | set(n)):
            if b.get(field) == n.get(field):
                continue
            if field in INFORMATIONAL_PLAN_FIELDS:
                info.append(f"edit_plan {clip_id}.{field}: free text changed")
            else:
                problems.append(f"edit_plan {clip_id}.{field}: "
                                f"{b.get(field)!r} -> {n.get(field)!r}")
    return problems, info


def render(event: str, out_dir: Path, db: Path) -> dict:
    labels = SUBSET[event]
    subprocess.run(
        [sys.executable, str(ROOT / "pipeline" / "deliver_album.py"),
         "--db", str(db), "--event", event, "--labels", ",".join(labels),
         "--grade", "--force", "--jobs", "2", "--out-dir", str(out_dir)],
        check=True)
    album = out_dir / event / "album"
    manifest = json.loads((album / "manifest.json").read_text())
    for entry in manifest["clips"]:
        entry["sha256_full"] = subprocess.run(
            ["shasum", "-a", "256", str(album / entry["file"])],
            capture_output=True, text=True, check=True).stdout.split()[0]
    return manifest


def env_snapshot() -> dict:
    return {"ffmpeg": subprocess.run(["ffmpeg", "-version"], capture_output=True,
                                     text=True).stdout.splitlines()[0],
            "platform": platform.platform(),
            "machine": platform.machine(),
            "git_rev": subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
                                      capture_output=True, text=True).stdout.strip()}


def capture(event: str, db: Path, layer: str) -> None:
    dest = GOLDEN_DIR / event
    dest.mkdir(parents=True, exist_ok=True)
    con = connect(db)
    if layer in ("all", "interchange"):
        (dest / "interchange-baseline.json").write_text(json.dumps(
            interchange(con, event), indent=2) + "\n")
    if layer in ("all", "render"):
        (dest / "substrate.json").write_text(
            json.dumps(substrate(con, event), indent=2) + "\n")
        manifest = render(event, ROOT / "data" / "golden", db)
        (dest / "render-baseline.json").write_text(json.dumps(
            {"env": env_snapshot(), "subset": SUBSET[event], "manifest": manifest},
            indent=2) + "\n")
    print(f"golden master captured ({layer}) -> {dest}")


def check(event: str, db: Path, layer: str) -> None:
    dest = GOLDEN_DIR / event
    problems, info = [], []

    if layer in ("all", "interchange"):
        base_ix = json.loads((dest / "interchange-baseline.json").read_text())
        now_ix = interchange(connect(db), event)
        ix_problems, ix_info = diff_interchange(base_ix, now_ix)
        problems += ix_problems
        info += ix_info

    if layer == "interchange":
        _report(problems, info,
                f"interchange ({now_ix['rows_n']} rows, "
                f"v{now_ix['contract_version']}) matches baseline")
        return

    base_sub = json.loads((dest / "substrate.json").read_text())
    base = json.loads((dest / "render-baseline.json").read_text())

    now_sub = substrate(connect(db), event)
    if now_sub["keeps"] != base_sub["keeps"]:
        base_by = {r["label"]: r for r in base_sub["keeps"]}
        now_by = {r["label"]: r for r in now_sub["keeps"]}
        for label in sorted(set(base_by) | set(now_by)):
            if base_by.get(label) != now_by.get(label):
                problems.append(f"substrate: {label} "
                                f"{base_by.get(label)} -> {now_by.get(label)}")

    manifest = render(event, ROOT / "data" / "golden-check", db)
    b, n = base["manifest"], manifest
    if b["settings"] != n["settings"]:
        problems.append(f"settings: {b['settings']} -> {n['settings']}")
    if b["assets"] != n["assets"]:
        problems.append(f"brand asset hashes: {b['assets']} -> {n['assets']}")
    for be, ne in zip(b["clips"], n["clips"]):
        lab = be["label"]
        if ne["label"] != lab:
            problems.append(f"clip order: expected {lab}, got {ne['label']}")
            continue
        bq, nq = be["qa"], ne["qa"]
        if (bq["width"], bq["height"]) != (nq["width"], nq["height"]):
            problems.append(f"{lab}: frame {bq['width']}x{bq['height']} -> "
                            f"{nq['width']}x{nq['height']}")
        if abs(bq["duration_s"] - nq["duration_s"]) > DUR_TOL:
            problems.append(f"{lab}: duration {bq['duration_s']} -> {nq['duration_s']}")
        if abs(bq["mid_luma"] - nq["mid_luma"]) > LUMA_TOL:
            problems.append(f"{lab}: mid_luma {bq['mid_luma']} -> {nq['mid_luma']}")
        if be.get("overlay") != ne.get("overlay"):
            problems.append(f"{lab}: overlay {be.get('overlay')} -> {ne.get('overlay')}")
        if be.get("grade", {}).get("mode") != ne.get("grade", {}).get("mode"):
            problems.append(f"{lab}: grade mode changed")
        if be["sha256_full"] != ne["sha256_full"]:
            info.append(f"{lab}: bytes differ (informational — encoder builds vary)")

    _report(problems, info,
            f"substrate ({now_sub['keeps_n']} keeps) + {len(n['clips'])} "
            f"rendered clips match baseline")


def _report(problems: list[str], info: list[str], summary: str) -> None:
    for line in info:
        print(f"  note: {line}")
    if problems:
        print("GOLDEN CHECK FAILED:")
        for p in problems:
            print(f"  {p}")
        sys.exit(1)
    print(f"golden check passed: {summary} "
          f"({len(info)} informational diffs)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["capture", "check"])
    ap.add_argument("--event", default="jpo")
    ap.add_argument("--db", type=Path, default=DB_DEFAULT)
    ap.add_argument("--layer", choices=["all", "interchange", "render"], default="all",
                    help="interchange is DB-only (no renders, no Drive mount) — "
                         "the gate an exporter change must pass (ADR-0009 §6)")
    args = ap.parse_args()
    # A verification tool must never CREATE the thing it verifies. sqlite3.connect
    # happily makes an empty file, which then (a) fails deep inside a query with an
    # opaque "no such table: clips" and (b) permanently wedges the cold walk, since
    # bootstrap_golden.sh sees a file and declines to install the fixture.
    if not args.db.exists():
        sys.exit(f"no database at {args.db} — run tools/bootstrap_golden.sh first")
    if args.layer != "interchange" and args.event not in SUBSET:
        sys.exit(f"no golden subset defined for event {args.event!r} — add it to SUBSET")
    (capture if args.mode == "capture" else check)(args.event, args.db, args.layer)


if __name__ == "__main__":
    main()
