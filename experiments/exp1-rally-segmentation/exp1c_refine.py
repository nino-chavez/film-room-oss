#!/usr/bin/env python3
"""Exp 1c step 2 — VLM boundary refinement of exp1b candidate windows.

For each candidate in derived/exp1c-manifest.json, send its timestamp-burned
frames to a hosted VLM via OpenRouter and ask for the true rally boundaries
inside the (over-extended) nominated window.

Guardrails:
  - refined rallies must lie within the padded extraction window [s-6, e+6]
    (0.5 s slack tolerated, then clamped); each >= 2 s; <= 4 per window
  - unparseable/invalid response: 1 retry; still bad -> keep ORIGINAL exp1b
    window (never lose coverage to harness failure), counted as `fallback`
  - {"no_rally": true} -> candidate dropped, tracked separately
  - multi-rally responses allowed (a padded candidate can span 2 true rallies;
    forcing one span would either re-extend or silently drop coverage)

Post-process: segments sorted, overlapping segments (>0 s overlap) merged —
adjacent candidates' +/-6 s pads overlap, so the same rally can be returned
twice. No gap-merge (gap-merging would re-extend into dead time).

Usage:
  OPENROUTER_API_KEY=... python3 exp1c_refine.py <model_id> <slug> [--sample N] [--conc N]

Outputs:
  derived/exp1c-raw-<slug>.json       per-candidate raw responses + usage
  derived/exp1c-segments-<slug>.json  refined segment set (score-able shape)
"""
import base64, json, os, re, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
D = HERE / "derived"
API = "https://openrouter.ai/api/v1/chat/completions"
KEY = os.environ.get("OPENROUTER_API_KEY")
if not KEY:
    sys.exit("OPENROUTER_API_KEY not set")

MODEL = sys.argv[1]
SLUG = sys.argv[2]
SAMPLE = None
CONC = 4
for i, a in enumerate(sys.argv):
    if a == "--sample":
        SAMPLE = int(sys.argv[i + 1])
    if a == "--conc":
        CONC = int(sys.argv[i + 1])

manifest = json.loads((D / "exp1c-manifest.json").read_text())
if SAMPLE:
    manifest = manifest[:SAMPLE]

PROMPT = """You are analyzing frames from a fixed single-camera recording of a high-school volleyball match (indoor gym, elevated oblique view; court recedes to the right). Each frame has its absolute video timestamp burned into the TOP-LEFT corner as 't=<seconds>s'. Frames are in chronological order, ~{dt:.2f}s apart.

A cheap motion-based detector NOMINATED the window [{s:.2f}s, {e:.2f}s] as a candidate rally. That detector is known to OVER-EXTEND into dead time (resets, huddles, substitutions, serve preparation) on both sides. The frames shown cover [{w0:.2f}s, {w1:.2f}s] (the candidate plus ~6s padding on each side).

Determine when LIVE PLAY actually starts and ends:
- Live play STARTS at the serve: one player isolated behind the baseline tosses/hits the ball. Before it you typically see a frozen receive formation.
- Live play ENDS when the ball is dead: ball hits the floor or goes out, players stop and converge/celebrate/rotate, or drift toward the bench/service position.
- Dead-time cues: players walking or huddling, rotation shuffles, someone carrying the ball to the service line, sparse or clustered court.

Respond with STRICT JSON only, no prose:
{{"rallies": [{{"start_s": <float>, "end_s": <float>, "confidence": <0-1>}}]}}
- Usually exactly one rally. If the window clearly contains more than one complete rally (serve->dead, new serve->dead), return each as its own entry.
- Timestamps are absolute video seconds read from the burned labels; they must lie within [{w0:.2f}, {w1:.2f}]. Interpolate between frames if an event falls between two frames.
- If NO live play is visible anywhere in the window, respond {{"no_rally": true}}."""


def b64(p: Path) -> str:
    return base64.b64encode(p.read_bytes()).decode()


def call(payload: dict, timeout: int = 300) -> dict:
    req = urllib.request.Request(
        API,
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"},
    )
    last = None
    for attempt in range(4):  # transport-level retries (429/5xx), separate from parse retry
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as ex:
            body = ex.read()[:300]
            last = f"HTTP {ex.code}: {body!r}"
            if ex.code in (429, 500, 502, 503, 520, 524):
                time.sleep(3 * (attempt + 1))
                continue
            raise RuntimeError(last)
        except Exception as ex:  # timeouts, resets
            last = repr(ex)
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"transport failed after retries: {last}")


def parse_reply(text: str, w0: float, w1: float):
    """Return ('no_rally', []) | ('ok', [[s,e,conf],..]) | (None, reason)."""
    if not text:
        return None, "empty"
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None, "no JSON object"
    try:
        obj = json.loads(m.group(0))
    except Exception as ex:
        return None, f"bad JSON: {ex}"
    if obj.get("no_rally") is True:
        return "no_rally", []
    if "start_s" in obj and "end_s" in obj:  # tolerate the flat single-rally shape
        obj = {"rallies": [obj]}
    rl = obj.get("rallies")
    if not isinstance(rl, list) or not 1 <= len(rl) <= 4:
        return None, "rallies not a list of 1..4"
    out = []
    for r in rl:
        try:
            a, b = float(r["start_s"]), float(r["end_s"])
            c = float(r.get("confidence", 0.5))
        except Exception:
            return None, "non-numeric fields"
        if a >= b:
            return None, f"start>=end ({a},{b})"
        if a < w0 - 0.5 or b > w1 + 0.5:
            return None, f"outside window ({a},{b}) vs [{w0},{w1}]"
        a, b = max(a, w0), min(b, w1)
        if b - a < 2.0:
            return None, f"too short ({b-a:.1f}s)"
        out.append([round(a, 2), round(b, 2), c])
    return "ok", out


def refine(m: dict) -> dict:
    i = m["cand_idx"]
    s, e = m["orig_window"]
    w0, w1 = m["extract_window"]
    dt = 1.0 / m["fps"]
    content = [{"type": "text", "text": PROMPT.format(dt=dt, s=s, e=e, w0=w0, w1=w1)}]
    for f in m["files"]:
        content.append({"type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{b64(D / f)}"}})
    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": content}],
        "temperature": 0,
        "max_tokens": 3000,
        "reasoning": {"effort": "low"},
        "usage": {"include": True},
    }
    rec = {"cand_idx": i, "orig_window": [s, e], "extract_window": [w0, w1],
           "n_frames": m["n_frames"], "attempts": [], "cost": 0.0, "tokens_in": 0, "tokens_out": 0}
    for attempt in range(2):  # parse-level: 1 retry
        try:
            resp = call(payload)
        except RuntimeError as ex:
            rec["attempts"].append({"error": str(ex)})
            continue
        u = resp.get("usage") or {}
        rec["cost"] += u.get("cost") or 0.0
        rec["tokens_in"] += u.get("prompt_tokens") or 0
        rec["tokens_out"] += u.get("completion_tokens") or 0
        text = ((resp.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        status, rallies = parse_reply(text, w0, w1)
        rec["attempts"].append({"text": text[:2000], "parse": status or rallies})
        if status == "ok":
            rec["status"], rec["rallies"] = "refined", rallies
            return rec
        if status == "no_rally":
            rec["status"], rec["rallies"] = "no_rally", []
            return rec
    rec["status"], rec["rallies"] = "fallback", [[s, e, 0.0]]  # keep original window
    return rec


t0 = time.time()
with ThreadPoolExecutor(max_workers=CONC) as ex:
    recs = list(ex.map(refine, manifest))
recs.sort(key=lambda r: r["cand_idx"])

# assemble segment set: sort, merge overlaps (adjacent pads overlap)
segs = sorted([r[0], r[1]] for rec in recs for r in rec["rallies"])
merged = []
for a, b in segs:
    if merged and a <= merged[-1][1]:
        merged[-1][1] = max(merged[-1][1], b)
    else:
        merged.append([a, b])

counts = {k: sum(r["status"] == k for r in recs) for k in ("refined", "no_rally", "fallback")}
cost = sum(r["cost"] for r in recs)
meta = {
    "model": MODEL, "date": "2026-07-17",
    "source_candidates": "derived/segments-exp1b.json via exp1c-manifest.json",
    "n_candidates": len(recs), **counts,
    "n_multi_rally": sum(len(r["rallies"]) > 1 for r in recs),
    "n_segments_premerge": len(segs), "n_segments": len(merged),
    "cost_usd": round(cost, 4),
    "tokens_in": sum(r["tokens_in"] for r in recs),
    "tokens_out": sum(r["tokens_out"] for r in recs),
    "wall_s": round(time.time() - t0, 1),
}
(D / f"exp1c-raw-{SLUG}.json").write_text(json.dumps({"meta": meta, "records": recs}, indent=1))
(D / f"exp1c-segments-{SLUG}.json").write_text(
    json.dumps({"_meta": meta, "rallies": merged}, indent=1))
print(json.dumps(meta, indent=2))
