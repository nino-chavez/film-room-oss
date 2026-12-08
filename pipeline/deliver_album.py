#!/usr/bin/env python3
"""Batch album renderer (S3, D2): keeps -> stabilized, faded, branded mp4s.

  python3 pipeline/deliver_album.py --event jpo [--limit N] [--labels C1,C2]
                                    [--out-dir data/deliver] [--force]

Per kept clip (latest reel decision keep|pick), from the RAW original:
  1. ffmpeg vidstab two-pass stabilization (at output fps, so passes match)
  2. scale to delivery frame (vertical 1080x1920 / horizontal 1920x1080)
  3. 0.5s fade in/out (video + audio)
  4. operator-supplied brand overlay: vertical reel watermark or horizontal
     wordmark corner bug
  5. manifest.json sidecar (R5): clips, settings, asset hashes, provenance

Produces a local delivery directory. This script never uploads; downstream
delivery remains an explicit operator-owned action.
Idempotent: existing outputs are skipped unless --force.
"""
import argparse
import concurrent.futures
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

from filmroom import (DATA_DIR, DB_DEFAULT, clip_bounds, connect, ffprobe,
                      resolve_stored_path)
import club
import taxonomy

def _brand_assets() -> tuple[Path, Path]:
    """The two marks, by role (club.py owns the resolution and the roles).
    Called from main(), never at import — serve.py imports grade_chain from
    this module and must not need brand config just to start."""
    try:
        found = club.assets()
    except (FileNotFoundError, club.BrandConfigError) as e:
        sys.exit(str(e))
    return found["watermark_vertical"], found["corner_bug_horizontal"]


WATERMARK_V: Path | None = None      # resolved by main() via _brand_assets()
CORNER_BUG_H: Path | None = None
FPS = 30
FADE_S = 0.5
CRF = 19
# Grade derived from the operator's own published BPO edits (4 raw-vs-published
# pairs, 2026-07-19: research/current-state/album-ingestion-and-brand-assets.md
# gets the trail): per-clip exposure normalized toward a mean-luma target
# (sampled once per clip — fixed gain, no frame-adaptive pumping), fixed warm
# shift, fixed saturation boost.
GRADE_TARGET_LUMA = 155.0     # published clips land 151-162 from raws 132-172
GRADE_MAX_STOPS = 0.5
GRADE_SATURATION = 1.13
GRADE_TEMPERATURE = 6900      # ffmpeg colortemperature: >6500 = warmer


def sample_luma(src: Path, dur: float, tmp: Path, start_s: float = 0.0,
                fracs: tuple[float, ...] = (0.3, 0.5, 0.7)) -> float:
    vals = []
    for i, frac in enumerate(fracs):
        p = tmp / f"luma-{src.stem}-{i}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss",
                        f"{start_s + dur * frac:.2f}",
                        "-i", str(src), "-frames:v", "1", "-vf", "scale=160:-2", str(p)],
                       check=True)
        px = list(Image.open(p).convert("L").getdata())
        vals.append(sum(px) / len(px))
    return sum(vals) / len(vals)


def keeps(con, event: str, labels: list[str] | None) -> list[dict]:
    if labels:  # dress run: explicit labels bypass the review requirement
        qmarks = ",".join("?" * len(labels))
        rows = [dict(r) for r in con.execute(
            f"""SELECT c.id AS clip_id, c.label, s.path AS source_path, s.captured_at,
                       s.camera_body, s.lens
                FROM clips c JOIN sources s ON s.id = c.source_id
                WHERE s.event_name = ? AND c.label IN ({qmarks})
                ORDER BY c.label""", (event, *labels))]
    else:
        rows = [dict(r) for r in con.execute(
            """SELECT c.id AS clip_id, c.label, s.path AS source_path, s.captured_at,
                      s.camera_body, s.lens
               FROM clips c JOIN sources s ON s.id = c.source_id
               JOIN reviews r ON r.id = (SELECT MAX(id) FROM reviews
                                         WHERE clip_id = c.id AND queue = 'reel')
               WHERE s.event_name = ? AND c.origin = 'operator-trigger'
                 AND r.decision IN ('keep', 'pick')
               ORDER BY c.label""", (event,))]
    for row in rows:
        row["trim_start_s"], row["trim_end_s"] = clip_bounds(con, row["clip_id"])
        adjustment = con.execute(
            """SELECT exposure, temperature, saturation, contrast
               FROM clip_adjustments WHERE clip_id = ?""",
            (row["clip_id"],),
        ).fetchone()
        row["clip_adjustment"] = dict(adjustment) if adjustment else None
    return rows


def display_dims(path: Path) -> tuple[int, int]:
    """Width/height AFTER rotation side-data is applied (ffmpeg autorotates)."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height:stream_side_data=rotation",
         "-of", "json", str(path)], capture_output=True, text=True, check=True).stdout
    st = json.loads(out)["streams"][0]
    w, h = st["width"], st["height"]
    rot = next((int(d.get("rotation", 0)) for d in st.get("side_data_list", [])), 0)
    return (h, w) if rot % 180 else (w, h)


def frame_for(src: Path) -> str:
    w, h = display_dims(src)
    return "1080:1920" if h > w else "1920:1080"


QA_LUMA_MIN, QA_LUMA_MAX = 8.0, 247.0   # mid-clip mean outside this = black/blown frame


def verify_output(out: Path, frame: str | None, tmp: Path) -> dict:
    """Post-render gate: probe what was actually written. An exit code of 0 is
    not evidence the album is deliverable — a wrong-size, empty, or black
    output must fail the render here, not surface in a delivered album.
    Every failure mode raises RuntimeError — a truncated or zero-byte file
    (probe/decode errors) is a QA failure like any other, so the caller's
    single except covers the whole class. frame None accepts either delivery
    frame — the skipped-existing path judges the output alone because its raw
    may already be archived."""
    try:
        meta = ffprobe(out)
        wants = ([tuple(int(x) for x in frame.split(":"))] if frame
                 else [(1080, 1920), (1920, 1080)])
        got = (meta["width"], meta["height"])
        problems = []
        if got not in wants:
            problems.append(f"frame {got[0]}x{got[1]} != "
                            + " or ".join(f"{w}x{h}" for w, h in wants))
        if not meta["duration_s"] or meta["duration_s"] <= 0:
            problems.append("zero duration")
        luma = None
        if not problems:
            # same 3-frame average as the grade path — a single frame is too
            # brittle for a gate that can fail a clip
            luma = sample_luma(out, meta["duration_s"], tmp)
            if not QA_LUMA_MIN <= luma <= QA_LUMA_MAX:
                problems.append(f"mid-clip luma {luma:.0f} outside "
                                f"{QA_LUMA_MIN:.0f}-{QA_LUMA_MAX:.0f}")
    except (subprocess.CalledProcessError, OSError, KeyError, IndexError,
            ValueError) as e:
        raise RuntimeError(f"output QA failed for {out.name}: unreadable "
                           f"({e.__class__.__name__}: {e})") from e
    if problems:
        raise RuntimeError(f"output QA failed for {out.name}: " + "; ".join(problems))
    return {"width": got[0], "height": got[1],
            "duration_s": round(meta["duration_s"], 2), "mid_luma": round(luma, 1)}


def grade_chain(p: dict) -> str:
    """Manual/reference grade (R8): the operator's four gestures applied
    uniformly — no per-clip normalize; what the operator set IS the look.
    Same filter semantics as the truth-frame endpoint in serve.py."""
    return (f"exposure=exposure={p['exposure']:.3f},"
            f"eq=saturation={p['saturation']:.3f}:contrast={p['contrast']:.3f},"
            f"colortemperature=temperature={int(p['temperature'])},")


def render_one(src: Path, out: Path, trf: Path, grade: bool, tmp: Path,
               params: dict | None = None, trim_start_s: float = 0.0,
               trim_end_s: float | None = None,
               clip_params: dict | None = None) -> dict:
    source_dur = ffprobe(src)["duration_s"]
    trim_start_s = max(0.0, float(trim_start_s))
    trim_end_s = min(source_dur, float(trim_end_s if trim_end_s is not None else source_dur))
    if trim_end_s <= trim_start_s:
        raise RuntimeError(
            f"invalid trim {trim_start_s:.3f}-{trim_end_s:.3f} for {src.name}")
    dur = trim_end_s - trim_start_s
    fade_out_at = max(0.0, dur - FADE_S)
    frame = frame_for(src)
    vertical = frame == "1080:1920"
    overlay_png = WATERMARK_V if vertical else CORNER_BUG_H
    gmeta, gchain = {}, ""
    if clip_params:
        gchain += grade_chain(clip_params)
        gmeta["clip_adjustment"] = dict(clip_params)
    if params:                       # reference mode: uniform operator look
        gchain += grade_chain(params)
        gmeta["grade"] = {"mode": "reference", **params}
    elif grade:                      # auto mode: derived look, per-clip normalize
        luma = sample_luma(src, dur, tmp, trim_start_s)
        stops = max(-GRADE_MAX_STOPS,
                    min(GRADE_MAX_STOPS, math.log2(GRADE_TARGET_LUMA / max(luma, 1.0))))
        gchain += (f"exposure=exposure={stops:.3f},eq=saturation={GRADE_SATURATION},"
                   f"colortemperature=temperature={GRADE_TEMPERATURE},")
        gmeta["grade"] = {"mode": "auto", "measured_luma": round(luma, 1),
                          "exposure_stops": round(stops, 3),
                          "saturation": GRADE_SATURATION, "temperature": GRADE_TEMPERATURE}
    source_args = ["-ss", f"{trim_start_s:.3f}", "-t", f"{dur:.3f}",
                   "-i", str(src)]
    # pass 1 — detect at output fps so transforms line up with pass 2
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", *source_args,
         "-vf", f"fps={FPS},scale={frame},vidstabdetect=result={trf}",
         "-f", "null", "-"], check=True)
    # pass 2 — transform, grade, fade, overlay, encode
    if vertical:  # pre-composed full-frame watermark, 1:1
        ov = "[v1][1:v]overlay=0:0[vout]"
    else:         # corner bug: 18% of frame width, bottom-right, 40px margin
        ov = "[1:v]scale=346:-1[bug];[v1][bug]overlay=W-w-40:H-h-40[vout]"
    fc = (f"[0:v]fps={FPS},scale={frame},vidstabtransform=input={trf}:zoom=1:smoothing=15,"
          f"{gchain}"
          f"fade=t=in:d={FADE_S},fade=t=out:st={fade_out_at:.2f}:d={FADE_S}[v1];{ov}")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", *source_args, "-i", str(overlay_png),
         "-filter_complex", fc, "-map", "[vout]", "-map", "0:a?",
         "-af", f"afade=t=in:d={FADE_S},afade=t=out:st={fade_out_at:.2f}:d={FADE_S}",
         "-c:v", "libx264", "-crf", str(CRF), "-preset", "medium",
         "-c:a", "aac", "-movflags", "+faststart", str(out)], check=True)
    return {"duration_s": dur, "source_in_s": trim_start_s,
            "source_out_s": trim_end_s, "frame": frame,
            "overlay": overlay_png.name, **gmeta}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()[:16]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", type=Path, default=DB_DEFAULT)
    ap.add_argument("--event", required=True)
    ap.add_argument("--out-dir", type=Path, default=DATA_DIR / "deliver")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--labels", help="comma list — render only these (dress runs)")
    ap.add_argument(
        "--delivery-name",
        default="",
        help="operator-facing output name recorded in manifest.json",
    )
    ap.add_argument(
        "--job-manifest",
        help="immutable Deliver manifest JSON captured before the job was queued",
    )
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--grade", action="store_true",
                    help="operator-look grade: per-clip exposure normalize + warm + sat "
                         "(derived from published BPO edits)")
    ap.add_argument("--grade-params",
                    help="reference-mode grade (R8): JSON with exposure (stops), "
                         "temperature (K), saturation, contrast — uniform, overrides --grade")
    ap.add_argument("--jobs", type=int, default=1,
                    help="concurrent clip renders (encoders use ~2 cores each)")
    ap.add_argument("--skip-qa", action="store_true",
                    help="downgrade post-render QA failures to warnings, recorded "
                         "per clip as qa_waived (event-day escape hatch — e.g. a "
                         "legitimately dark clip tripping the luma floor)")
    ap.add_argument("--stage-name",
                    help="stage an upload/ dir of hardlinks renamed to the gallery "
                         "pattern '<name>-NN.mp4' (BPO precedent: 'Bell Pepper 2026-22.mp4'); "
                         "writes upload-map.json (label -> upload name)")
    args = ap.parse_args()

    if args.stage_name and (args.labels or args.limit):
        # upload names are positional over THIS run's rows — staging a subset
        # would rename clip N's encode under clip 1's gallery name
        sys.exit("--stage-name stages positional gallery names for the FULL "
                 "event — rerun without --labels/--limit")
    global WATERMARK_V, CORNER_BUG_H
    WATERMARK_V, CORNER_BUG_H = _brand_assets()
    for asset in (WATERMARK_V, CORNER_BUG_H):
        if not asset.exists():
            sys.exit(f"overlay asset missing: {asset}")
    con = connect(args.db)
    rows = keeps(con, args.event, args.labels.split(",") if args.labels else None)
    job_manifest = json.loads(args.job_manifest) if args.job_manifest else None
    if job_manifest:
        snapshots = {
            item["label"]: item for item in job_manifest.get("clips") or []
        }
        if [row["label"] for row in rows] != sorted(snapshots):
            sys.exit("job manifest does not match the renderer clip set")
        for row in rows:
            snapshot = snapshots[row["label"]]
            row["source_path"] = snapshot["source_path"]
            row["trim_start_s"] = snapshot["trim_start_s"]
            row["trim_end_s"] = snapshot["trim_end_s"]
            adjustment = snapshot.get("adjustment_revision")
            row["clip_adjustment"] = (
                {
                    key: adjustment[key]
                    for key in ("exposure", "temperature", "saturation", "contrast")
                }
                if adjustment
                else None
            )
    if args.limit:
        rows = rows[:args.limit]
    if not rows:
        sys.exit(f"no kept clips for event {args.event!r} — run the triage pass first "
                 f"(or pass --labels for a dress run)")
    out_dir = args.out_dir / args.event / "album"
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = {"event": args.event,
                "settings": {"fps": FPS, "fade_s": FADE_S, "crf": CRF, "graded": args.grade,
                             "grade_params": json.loads(args.grade_params) if args.grade_params else None,
                             "delivery_name": args.delivery_name or args.event,
                             "skip_qa": args.skip_qa},
                "assets": {WATERMARK_V.name: sha256(WATERMARK_V),
                           CORNER_BUG_H.name: sha256(CORNER_BUG_H)},
                "job_manifest": job_manifest,
                "provenance": taxonomy.provenance("deliver_album.py"), "clips": []}
    done = skipped = 0
    with tempfile.TemporaryDirectory() as td:
        entries = [None] * len(rows)

        def unstage(label: str):
            """A hardlink under upload/ is a SECOND deliverable name for the
            same bytes — every cleanup of album/<label>.mp4 must strip the
            staged name too, or the failed encode stays shippable there."""
            up = out_dir.parent / "upload"
            try:
                umap = json.loads((up / "upload-map.json").read_text())
            except (OSError, ValueError):
                return
            if umap.get(label):
                (up / umap[label]).unlink(missing_ok=True)

        def qa_or_waive(out, frame, existing=False):
            try:
                return {"qa": verify_output(out, frame, Path(td))}
            except RuntimeError as e:
                if not args.skip_qa:
                    # the delivery dir is uploaded wholesale — a clip that
                    # failed QA must not stay in it looking deliverable. A
                    # pre-existing clip may be the only local copy (raw
                    # archived), so it is quarantined, never deleted; a fresh
                    # render's raw provably exists, so deletion is safe.
                    if existing:
                        out.rename(out.with_name(out.name + ".qa-failed"))
                    else:
                        out.unlink(missing_ok=True)
                    unstage(out.stem)
                    raise
                print(f"  QA WAIVED: {e}", flush=True)
                return {"qa_waived": str(e)}

        def work(i, r):
            src = resolve_stored_path(r["source_path"])
            out = out_dir / f"{r['label']}.mp4"
            quarantined = out.with_name(out.name + ".qa-failed")
            if quarantined.exists():
                # an un-dispositioned quarantine is a hard stop even with
                # --skip-qa: re-rendering may be impossible (raw archived),
                # and only the operator can judge the file
                raise RuntimeError(
                    f"quarantined output exists: {quarantined.name} — inspect "
                    f"it; rename back to {out.name} to keep it (rerun with "
                    f"--skip-qa if waiving), or delete it to re-render from "
                    f"the raw")
            if out.exists() and not args.force:
                # the idempotent path is where a corrupt earlier render would
                # silently ship — skipped outputs pass the same gate, judged
                # from the output alone: the raw may already be archived
                # (drive_copy), so this path must not probe the source
                return i, {"label": r["label"], "file": out.name,
                           "skipped_existing": True,
                           **qa_or_waive(out, None, existing=True)}
            print(f"  [{i + 1}/{len(rows)}] {r['label']} …", flush=True)
            try:
                meta = render_one(
                    src, out, Path(td) / f"{r['label']}.trf", args.grade, Path(td),
                    json.loads(args.grade_params) if args.grade_params else None,
                    r["trim_start_s"], r["trim_end_s"], r["clip_adjustment"])
            except subprocess.CalledProcessError:
                out.unlink(missing_ok=True)   # partial pass-2 encode
                unstage(out.stem)
                raise
            return i, {"label": r["label"], "file": out.name, **meta,
                       **qa_or_waive(out, meta["frame"])}

        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as ex:
                for i, entry in ex.map(lambda a: work(*a), list(enumerate(rows))):
                    entries[i] = entry
                    if entry.get("skipped_existing"):
                        skipped += 1
                    else:
                        done += 1
        except (RuntimeError, subprocess.CalledProcessError) as e:
            # any abort — QA failure or a failed encode — must not leave a
            # complete-looking delivery dir: a prior run's manifest would
            # describe clips this run has re-rendered
            (out_dir / "manifest.json").unlink(missing_ok=True)
            sys.exit(f"{e}\naborted: failed clip removed (or quarantined as "
                     f"*.qa-failed if pre-existing) and stale manifest.json "
                     f"removed so the delivery dir cannot look complete — fix "
                     f"and rerun (--skip-qa waives QA failures only)")
        # F17: what shot it, from the camera's own sidecar. The manifest is the
        # render's provenance record, and "which body and lens made this" is a
        # question a hand editor and a rights conversation both ask later.
        # Absent for clips ingested before the sidecar was read — blank, never
        # inferred from a neighbouring clip.
        manifest["clips"] = [
            dict(e, capture={k: rows[i].get(k) for k in
                             ("captured_at", "camera_body", "lens")})
            for i, e in enumerate(entries)]
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"\nalbum render: {done} rendered, {skipped} skipped -> {out_dir}")
    if args.stage_name:
        up = out_dir.parent / "upload"
        up.mkdir(exist_ok=True)
        umap = {}
        for n, entry in enumerate(entries, 1):
            src = out_dir / entry["file"]
            uname = f"{args.stage_name}-{n:02d}.mp4"
            dst = up / uname
            # a failure-path unlink + re-render leaves dst on the old inode;
            # bare existence would silently keep staging the stale encode
            if dst.exists() and dst.stat().st_ino != src.stat().st_ino:
                dst.unlink()
            if not dst.exists():
                dst.hardlink_to(src)
            umap[entry["label"]] = uname
        (up / "upload-map.json").write_text(json.dumps(umap, indent=2))
        print(f"staged {len(umap)} gallery-named hardlinks -> {up}")
    print(f"\ndelivery files ready -> {out_dir}")


if __name__ == "__main__":
    main()
