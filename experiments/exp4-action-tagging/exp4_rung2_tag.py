#!/usr/bin/env python3
"""Exp 4 rung 2 — hosted-VLM constrained action tagging.

Per proxy clip: sample a small set of frames (apex-anchored + serve/aftermath
bookends), send them to claude-sonnet-5 via OpenRouter (the exp1c winner), and
ask for a STRICT-JSON verdict constrained to `taxonomy.ACTION_TAGS`:

    {"tags": [<subset of ACTION_TAGS>], "pick_probability": <0..1>,
     "reason": "<one line>"}

Design decisions (see exp4-rung23-results.md for the full justification):

  * Vocabulary is IMPORTED from pipeline.taxonomy at runtime, never hand-copied
    (the drift lesson: schema.sql, prompts, and data all derive from that one
    tuple). The per-tag GLOSS dict is asserted to cover EXACTLY set(ACTION_TAGS)
    so a taxonomy edit hard-fails this script instead of silently drifting.
    Tag groups are parsed from taxonomy.py's own section comments.

  * Frame placement targets what rung 1 could NOT localize (DP-7: handheld
    cameras track the ball, so kinematic apex height is meaningless — the VLM
    has to judge from pixels). We take 2 context bookends (serve ~5%, aftermath
    ~95%) + the rest spread across `apex_times_s` (peak-motion instants from
    features-raw.json). Fixed frame count => predictable per-clip cost.

  * pick_probability is primed with the OPERATOR'S stated reel policy (rare /
    skilled / funny / story picks; routine rallies + errors + unusable rejected)
    — it is a policy+pixels estimate, NOT a per-clip-label signal. Tag glosses
    stay neutral.

Cost control:
  * `--sample N` (or `--only C1,C2,...`) runs a probe first; the script prints a
    measured-usage projection to the full 113-clip run and refuses nothing on
    its own — the caller reads the projection against the $5 cap.
  * Per-clip raw responses are checkpointed to derived/rung2-raw.jsonl as they
    return (a paid run must survive a crash at clip 100); a resume skips clips
    already in the jsonl. derived/rung2-raw.json is assembled at the end.
  * OpenRouter `usage.cost` can be null on some routes; if it is while tokens>0
    we fall back to a list-price token estimate and FLAG it, so a null field can
    never green-light the cap.

Secret: OPENROUTER_API_KEY from the environment only. Never printed/logged.

Usage:
  OPENROUTER_API_KEY=... python3 exp4_rung2_tag.py \
      [--only C1848,C1872,C1859] [--sample N] [--frames 8] [--conc 4]
"""
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
REPO = HERE.parent.parent
D = HERE / "derived"
D.mkdir(exist_ok=True)

# taxonomy is the single source of truth for the vocabulary (never hand-copied).
sys.path.insert(0, str(REPO))
from pipeline import taxonomy  # noqa: E402

API = "https://openrouter.ai/api/v1/chat/completions"
# List-price fallback for the null-cost trap only (claude-sonnet-5, $/token).
# Intro pricing is cheaper ($2/$10) so this over-estimates — safe for a cap check.
RATE_IN, RATE_OUT = 3.0 / 1e6, 15.0 / 1e6

# ---- vocabulary: imported list + validated glosses + source-parsed groups ----

# VLM-facing one-line meaning per tag. Derived from taxonomy.py section comments
# and the exp4-spec.md triage "Signal" column, authored for a vision model.
GLOSS = {
    # play shape
    "pass_set_kill": "a standard completed three-contact sequence (pass, set, attack/kill) — the routine textbook rally play",
    "rally": "an extended multi-exchange rally, ball crossing the net several times before the point ends",
    "defensive_play": "a notable dig or defensive save that keeps a hard-driven ball alive",
    "solo_block": "a single blocker stuffs the attack at the net",
    "block": "a block at the net (one or more blockers) that stops or slows the attack",
    "block_touch": "a block that deflects or tips the ball rather than cleanly stopping it",
    "missed_block": "a blocker jumps to block but fails; the ball gets past",
    "ace_serve": "a serve that scores directly — untouched or shanked with no clean return",
    "sky_ball": "the ball is sent extremely high, a very high arc / long hang time well above normal play",
    "bounce_kill": "a hard-driven attack that bounces sharply up off the floor",
    "joust": "two opposing players contact the ball simultaneously above the net",
    "setter_play": "the setter attacks the second contact themselves (dump/tip) instead of setting",
    "one_handed_set": "a set delivered with a single hand",
    "broken_play": "an out-of-system scramble; players improvising outside normal structure",
    # moment / story
    "was_it_in": "a close in/out call — the ball lands very near a boundary line",
    "humor": "something funny or amusing — a blooper, a funny reaction, an unexpected moment",
    "lowlight": "a notable blunder or bad moment, memorable as a lowlight",
    "celebration": "players celebrating a point afterwards — group energy, cheering, embraces",
    "team_coverage": "the whole team collapsing to cover their hitter (needs team context)",
    # errors (reject-side, but queryable)
    "service_error": "a serve that fails — into the net or out of bounds",
    "serve_receive_error": "a botched serve-receive — a shank or misplay on the pass",
    "player_error": "a general unforced player error — a mishit or ball-handling fault",
    "point_on_error": "the point ends on an error rather than a clean winner",
    "net_violation": "a net touch or center-line violation (usually a referee call)",
    # craft / routing
    "clean_camera": "a clean, stable, well-framed single-camera shot",
    "camera_issues": "camera problems — shake, motion blur, obstruction, out of focus, whip pans",
    "slow_mo_candidate": "a moment that would look good replayed in slow motion",
    "unusable": "the clip is unusable — wrong subject, too far, too obstructed, or not worth keeping",
    "b_roll": "incidental non-action footage (warmups, sidelines) useful only as b-roll",
    "compilation_cut": "a fragment useful only spliced into a compilation, not standalone",
    "too_short": "the clip is too short to stand on its own",
}
ALLOWED = set(taxonomy.ACTION_TAGS)
missing = ALLOWED - set(GLOSS)
extra = set(GLOSS) - ALLOWED
assert not missing and not extra, f"GLOSS drift vs taxonomy.ACTION_TAGS: missing={missing} extra={extra}"


def parse_groups():
    """Split ACTION_TAGS into its taxonomy.py comment-delimited sections.

    Reads taxonomy.py source, walks the ACTION_TAGS tuple body, and buckets the
    string literals under the most recent `# comment` line. Validated against the
    imported tuple so a source/format change fails loudly rather than mislabels.
    """
    src = (REPO / "pipeline" / "taxonomy.py").read_text().splitlines()
    body, inside = [], False
    for ln in src:
        if ln.startswith("ACTION_TAGS = ("):
            inside = True
            continue
        if inside:
            if ln.startswith(")"):
                break
            body.append(ln)
    groups, cur = {}, None
    for ln in body:
        s = ln.strip()
        if s.startswith("#"):
            cur = s.lstrip("# ").strip()
            groups.setdefault(cur, [])
        for tag in re.findall(r'"([a-z_]+)"', ln):
            if tag in ALLOWED:
                groups.setdefault(cur or "other", []).append(tag)
    flat = [t for g in groups.values() for t in g]
    assert flat == list(taxonomy.ACTION_TAGS), \
        f"group parse != ACTION_TAGS order:\n{flat}\n{list(taxonomy.ACTION_TAGS)}"
    return groups


GROUPS = parse_groups()


def build_vocab_block():
    lines = []
    for group, tags in GROUPS.items():
        lines.append(f"  [{group}]")
        for t in tags:
            lines.append(f"    {t}: {GLOSS[t]}")
    return "\n".join(lines)


PROMPT = """You are tagging a short clip of outdoor, grass-court recreational/club volleyball played over a portable net, filmed handheld on a phone in a vertical (9:16) frame. This casual outdoor setting is normal and expected — do NOT treat the grass court, portable net, or casual dress as wrong-subject, low-quality, or `unusable`; reserve `unusable` for clips that are genuinely too far, too obstructed, or off-subject. The camera operator FOLLOWS THE BALL, so it stays roughly centred no matter how high or where it truly goes — judge height, landing, and in/out from the visible court, net lines, and ground, not from where the ball sits in the frame.

The clip is {dur:.1f}s long. You are given {n} still frames in chronological order at these timestamps (seconds from clip start): {ts}. Frame 1 is near the serve/start, the last frame is near the aftermath; the middle frames are the peak-action moments.

TAG VOCABULARY (you may ONLY use tags from this list; anything else is invalid):
{vocab}

The operator is building a highlight REEL. They PICK plays that are rare, skillful, funny, or tell a story — aces, solo blocks, sky balls, close in/out calls, jousts, great defensive saves, celebrations, and humor. They REJECT routine pass-set-kill rallies, every error play (service errors, serve-receive errors, general player errors, points that end on an error), and clips that are unusable, too short, or camera-broken. `pick_probability` is YOUR estimate (0..1) that THIS operator adds THIS clip to the reel, judging from the pixels and that policy.

Respond with STRICT JSON only, no prose, no code fence:
{{"tags": [<zero or more tags copied verbatim from the vocabulary above>], "pick_probability": <float 0..1>, "reason": "<one short line naming what decided it>"}}
- Include every tag that genuinely applies (a clip can carry several); omit tags you are unsure of rather than guessing.
- Every tag MUST be spelled exactly as in the vocabulary. Do not invent tags."""


def b64_frame(clip: Path, t: float, max_edge: int) -> str | None:
    """Extract one JPEG at time t (accurate seek), scaled to max_edge long edge."""
    cmd = ["ffmpeg", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(clip),
           "-frames:v", "1", "-vf", f"scale=-2:'min({max_edge},ih)'",
           "-q:v", "3", "-f", "mjpeg", "-"]
    try:
        out = subprocess.run(cmd, capture_output=True, timeout=60).stdout
    except Exception:
        return None
    return base64.b64encode(out).decode() if out else None


def pick_frame_times(dur: float, apex: list[float], n: int) -> list[float]:
    """2 context bookends (~5%, ~95%) + (n-2) spread across apex instants.

    Falls back to uniform fill when there are too few apex times; dedupes within
    0.15s and backfills uniformly so exactly ~n distinct timestamps come out.
    """
    lo, hi = 0.05, max(0.06, dur - 0.05)
    times = [max(lo, 0.05 * dur), min(hi, 0.95 * dur)]
    inner = n - 2
    apex = sorted(t for t in apex if lo <= t <= hi)
    if len(apex) >= inner and inner > 0:
        # spread across the apex distribution (percentile picks, not clustered)
        idx = [round(i * (len(apex) - 1) / (inner - 1)) if inner > 1 else len(apex) // 2
               for i in range(inner)]
        times += [apex[j] for j in dict.fromkeys(idx)]
    else:
        times += apex
        need = n - len(set(round(t, 1) for t in times))
        if need > 0:  # uniform fill across the clip
            times += [lo + (hi - lo) * (k + 1) / (need + 1) for k in range(need)]
    # dedupe within 0.15s, sort, then backfill uniformly if we dropped below n
    uniq: list[float] = []
    for t in sorted(times):
        if not uniq or t - uniq[-1] >= 0.15:
            uniq.append(round(t, 2))
    k = 1
    while len(uniq) < n and k <= 4 * n:
        cand = round(lo + (hi - lo) * k / (n + 1), 2)
        if all(abs(cand - u) >= 0.15 for u in uniq):
            uniq.append(cand)
        k += 1
    return sorted(uniq)[:n]


def call(payload: dict, key: str, timeout: int = 300) -> dict:
    req = urllib.request.Request(
        API, data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    last = None
    for attempt in range(4):  # transport retries (429/5xx), separate from parse retry
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as ex:
            body = ex.read()[:300]
            last = f"HTTP {ex.code}"  # never surface response body (could echo prompt)
            if ex.code in (429, 500, 502, 503, 520, 524):
                time.sleep(3 * (attempt + 1))
                continue
            raise RuntimeError(last)
        except Exception as ex:
            last = type(ex).__name__
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"transport failed after retries: {last}")


def parse_reply(text: str):
    """Return (record_dict, ok_bool, invalid_tags_list) — validates JSON + vocab."""
    if not text:
        return None, False, []
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None, False, []
    try:
        obj = json.loads(m.group(0))
    except Exception:
        return None, False, []
    tags = obj.get("tags")
    if not isinstance(tags, list):
        return None, False, []
    tags = [str(t) for t in tags]
    invalid = [t for t in tags if t not in ALLOWED]
    try:
        pp = float(obj.get("pick_probability"))
    except Exception:
        pp = None
    if pp is None or not (0.0 <= pp <= 1.0):
        return None, False, invalid
    rec = {"tags": tags, "pick_probability": round(pp, 4),
           "reason": str(obj.get("reason", ""))[:300]}
    return rec, (not invalid), invalid


def tag_clip(job: dict, key: str, model: str, max_edge: int) -> dict:
    label, clip, dur, apex, n = (
        job["label"], Path(job["clip"]), job["dur"], job["apex"], job["frames"])
    ts = pick_frame_times(dur, apex, n)
    frames = [(t, b64_frame(clip, t, max_edge)) for t in ts]
    frames = [(t, b) for t, b in frames if b]
    ts_used = [t for t, _ in frames]
    content = [{"type": "text", "text": PROMPT.format(
        dur=dur, n=len(frames), ts=", ".join(f"{t:.1f}" for t in ts_used),
        vocab=build_vocab_block())}]
    for _, b in frames:
        content.append({"type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{b}"}})
    payload = {"model": model, "temperature": 0, "max_tokens": 700,
               "messages": [{"role": "user", "content": content}],
               "usage": {"include": True}}
    rec = {"label": label, "duration_s": dur, "frame_times": ts_used,
           "n_frames": len(frames), "cost": 0.0, "tokens_in": 0, "tokens_out": 0,
           "attempts": [], "invalid_tags": [], "retried": False}
    result = None
    for attempt in range(2):  # parse/vocab level: 1 retry
        try:
            resp = call(payload, key)
        except RuntimeError as ex:
            rec["attempts"].append(str(ex))
            continue
        u = resp.get("usage") or {}
        rec["cost"] += u.get("cost") or 0.0
        rec["tokens_in"] += u.get("prompt_tokens") or 0
        rec["tokens_out"] += u.get("completion_tokens") or 0
        text = ((resp.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        parsed, ok, invalid = parse_reply(text)
        rec["attempts"].append({"raw": text[:1200], "ok": ok, "invalid": invalid})
        if parsed is not None:
            result = parsed
            rec["invalid_tags"] = invalid
            if ok:
                break
        rec["retried"] = attempt == 0  # a second pass happened
    if result is not None:
        rec.update(result)
        rec["status"] = "ok" if not rec["invalid_tags"] else "invalid_tags"
    else:
        rec["status"] = "failed"
        rec["tags"], rec["pick_probability"], rec["reason"] = [], None, ""
    return rec


def load_jobs(args):
    import sqlite3
    con = sqlite3.connect(args.db)
    dur = {l: round(e - s, 2) for l, s, e in con.execute(
        "SELECT label, start_s, end_s FROM clips WHERE proxy_path IS NOT NULL")}
    con.close()
    feats = {f["clip"]: f for f in json.loads(Path(args.features).read_text())}
    clips = sorted(p.stem for p in Path(args.clips_dir).glob("C*.mp4"))
    if args.only:
        want = set(args.only.split(","))
        clips = [c for c in clips if c in want]
    elif args.sample:
        clips = clips[:args.sample]
    jobs = []
    for c in clips:
        d = feats.get(c, {}).get("duration_s") or dur.get(c)
        if d is None:
            continue
        jobs.append({"label": c, "clip": str(Path(args.clips_dir) / f"{c}.mp4"),
                     "dur": float(d), "apex": feats.get(c, {}).get("apex_times_s", []),
                     "frames": args.frames})
    return jobs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips-dir", default=str(REPO / "data/proxies/bell-pepper-2026"))
    ap.add_argument("--features", default=str(REPO / "data/analysis/bell-pepper-2026/features-raw.json"))
    ap.add_argument("--db", default=str(REPO / "data/filmroom.db"))
    ap.add_argument("--model", default="claude-sonnet-5")
    ap.add_argument("--frames", type=int, default=8)
    ap.add_argument("--max-edge", type=int, default=1024)
    ap.add_argument("--conc", type=int, default=4)
    ap.add_argument("--sample", type=int, default=None)
    ap.add_argument("--only", default=None, help="comma-separated clip labels")
    ap.add_argument("--total-clips", type=int, default=113, help="for cost projection")
    ap.add_argument("--jsonl", default=str(D / "rung2-raw.jsonl"))
    ap.add_argument("--out", default=str(D / "rung2-raw.json"))
    args = ap.parse_args()

    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        sys.exit("OPENROUTER_API_KEY not set")

    jobs = load_jobs(args)
    jsonl = Path(args.jsonl)
    done = {}
    if jsonl.exists():  # resume: skip clips already recorded
        for line in jsonl.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                done[r["label"]] = r
    todo = [j for j in jobs if j["label"] not in done]
    print(f"jobs={len(jobs)} already_done={len(done)} todo={len(todo)} "
          f"model={args.model} frames={args.frames}")

    t0 = time.time()
    with jsonl.open("a") as fh:
        def run(j):
            rec = tag_clip(j, key, args.model, args.max_edge)
            return rec
        with ThreadPoolExecutor(max_workers=args.conc) as ex:
            for rec in ex.map(run, todo):
                fh.write(json.dumps(rec) + "\n")
                fh.flush()  # checkpoint every clip — a paid run must survive a crash
                done[rec["label"]] = rec
                print(f"  {rec['label']:6} {rec['status']:12} "
                      f"pp={rec['pick_probability']} tags={rec['tags']}")

    recs = [done[j["label"]] for j in jobs]
    cost = sum(r["cost"] for r in recs)
    tin = sum(r["tokens_in"] for r in recs)
    tout = sum(r["tokens_out"] for r in recs)
    est = tin * RATE_IN + tout * RATE_OUT  # list-price fallback (null-cost guard)
    n = len(recs)
    per_measured = cost / n if n else 0.0
    per_est = est / n if n else 0.0
    # If OpenRouter reported ~zero cost while tokens flowed, trust the estimate.
    cost_source = "openrouter.usage.cost"
    per_for_proj = per_measured
    if cost <= 1e-9 and (tin + tout) > 0:
        cost_source = "LIST-PRICE ESTIMATE (usage.cost was null/0 — FLAG)"
        per_for_proj = per_est
    proj_total = per_for_proj * args.total_clips

    meta = {
        "model": args.model, "frames": args.frames, "max_edge": args.max_edge,
        "n_clips": n, "wall_s": round(time.time() - t0, 1),
        "cost_measured_usd": round(cost, 4), "cost_estimate_listprice_usd": round(est, 4),
        "tokens_in": tin, "tokens_out": tout,
        "per_clip_measured_usd": round(per_measured, 5),
        "per_clip_estimate_usd": round(per_est, 5),
        "cost_source": cost_source,
        "projected_total_usd": round(proj_total, 3),
        "projected_over_113": args.total_clips,
        "status_counts": {s: sum(r["status"] == s for r in recs)
                          for s in ("ok", "invalid_tags", "failed")},
        "n_retried": sum(r.get("retried") for r in recs),
    }
    Path(args.out).write_text(json.dumps({"meta": meta, "records": recs}, indent=1))
    print("\n=== COST PROJECTION ===")
    print(json.dumps(meta, indent=2))
    print(f"\nprojected full-113 spend: ${proj_total:.2f}  (source: {cost_source})")
    if proj_total > 5.0:
        print("!! PROJECTION EXCEEDS $5 CAP — reduce --frames or abort before full run")


if __name__ == "__main__":
    main()
