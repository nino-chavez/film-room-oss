#!/usr/bin/env python3
"""Exp 2 Leg D — hosted Gemini on the 14 clip proxies (video-native).

Run via: GEMINI_API_KEY=$(op read "op://Developer Secrets/<item>/<field>") uv run --with google-genai gemini_leg.py
Writes derived/gemini-hosted-read.json. Never prints the key.
"""
import json, os, re, sys, time
from pathlib import Path

from google import genai

HERE = Path(__file__).parent
PROXIES = sorted((HERE / "derived" / "proxies").glob("C*.mp4"))
OUT = HERE / "derived" / "gemini-hosted-read.json"

PROMPT = """This is one short clip of outdoor grass volleyball (tournament, per-play capture), shot by a sports photographer.
Describe the play sequence factually — only actions you can actually see.
Then output a JSON object on its own line:
{"action_tags": [from: serve, receive, set, attack, block, dig, dive, rally, celebration, warmup, dead_time, unclear],
 "rally_complete": bool,
 "excitement": <single integer 1-10: gameplay drama — 10 for a diving save or match point with celebration, 5 for a clean rally with no drama, 1 for walking/dead time>,
 "craft_score": <single integer 1-10: judge as the PHOTOGRAPHER choosing a reel-opener, gameplay drama counts for NOTHING here — how large and close is the key subject at the peak action, how isolated from background clutter, is the ball visibly frozen at an action apex, how clean is the background, and does the camera/subject MOTION itself read as cinematic (smooth tracking, slow-motion potential)>,
 "craft_moment_s": <seconds into the clip of the single best reel frame/moment>,
 "best_moment": "which part",
 "caption": "one social-media caption"}
excitement and craft_score are independent axes — a boring standing serve filmed beautifully can be craft 8 / excitement 2, a distant diving save can be excitement 9 / craft 3."""

def pick_model(client):
    names = [m.name for m in client.models.list()]
    # newest flash first; fall back to any flash, then any gemini
    for pat in (r"gemini-3.*flash", r"gemini-2\.5-flash(?!-lite)", r"gemini.*flash", r"gemini"):
        cands = sorted((n for n in names if re.search(pat, n)), reverse=True)
        cands = [c for c in cands if "lite" not in c and "8b" not in c and "image" not in c and "tts" not in c and "live" not in c]
        if cands:
            return cands[0]
    sys.exit(f"no usable model among {len(names)} models")

def parse_json_block(text):
    m = re.findall(r"\{[^{}]*\}", text, re.S)
    for block in reversed(m):
        try:
            return json.loads(block)
        except json.JSONDecodeError:
            continue
    return None

def main():
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        sys.exit("GEMINI_API_KEY not set")
    client = genai.Client(api_key=key)
    model = pick_model(client)
    fallback = "models/gemini-2.5-flash"
    print(f"model: {model} (fallback: {fallback})", file=sys.stderr)

    # resume: keep prior successes, redo failures
    results = {"_meta": {"model": model, "mode": "video-native", "date": "2026-07-16"}}
    if OUT.exists():
        prior = json.loads(OUT.read_text())
        for k, v in prior.items():
            if not k.startswith("_") and isinstance(v, dict) and v.get("parsed"):
                results[k] = v

    def generate_with_retry(f):
        last = None
        for attempt, (m, delay) in enumerate(
            [(model, 0), (model, 30), (model, 60), (fallback, 15), (fallback, 45)]
        ):
            if delay:
                time.sleep(delay)
            try:
                return m, client.models.generate_content(model=m, contents=[f, PROMPT])
            except Exception as e:
                last = e
                if "503" not in str(e) and "429" not in str(e):
                    raise
        raise last

    for p in PROXIES:
        name = p.stem
        if name in results and results[name].get("parsed"):
            print(f"skip (done): {name}", file=sys.stderr)
            continue
        t0 = time.time()
        try:
            f = client.files.upload(file=p)
            while f.state and f.state.name == "PROCESSING":
                time.sleep(2)
                f = client.files.get(name=f.name)
            used_model, resp = generate_with_retry(f)
            text = resp.text or ""
            usage = getattr(resp, "usage_metadata", None)
            results[name] = {
                "raw_output": text,
                "parsed": parse_json_block(text),
                "model": used_model,
                "wall_seconds": round(time.time() - t0, 1),
                "tokens": {"in": getattr(usage, "prompt_token_count", None),
                           "out": getattr(usage, "candidates_token_count", None)} if usage else None,
            }
            print(f"done: {name} ({results[name]['wall_seconds']}s)", file=sys.stderr)
        except Exception as e:  # keep going; a per-clip failure is data
            results[name] = {"error": str(e), "wall_seconds": round(time.time() - t0, 1)}
            print(f"FAIL: {name}: {e}", file=sys.stderr)

    OUT.write_text(json.dumps(results, indent=2))
    print(f"wrote {OUT}", file=sys.stderr)

if __name__ == "__main__":
    main()
