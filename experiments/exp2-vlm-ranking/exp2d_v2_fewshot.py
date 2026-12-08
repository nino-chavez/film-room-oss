#!/usr/bin/env python3
"""Exp 2d — few-shot exemplar ranking with operator rationales (leave-one-out).

Operator picks: C1870, C1964, C1955. Each fold holds one out, gives the other
two as positive exemplars (video + rationale), and scores the remaining 12
candidates individually. Success = held-out pick ranks high among 12.

Run: GEMINI_API_KEY=$(op read "op://<vault>/<item>/<field>") \
     uv run --with google-genai python3 exp2d_fewshot.py
Writes derived/fewshot-2d-v2.json.
"""
import json, os, re, sys, time
from pathlib import Path

from google import genai

HERE = Path(__file__).parent
PROXIES = {p.stem: p for p in (HERE / "derived" / "proxies-2e").glob("C*.mp4")}
OUT = HERE / "derived" / "fewshot-2d-v2.json"

# Provenance: C1870 rationale is the operator VERBATIM (2026-07-16).
# C1964/C1955 are observed characteristics from verified contact sheets
# (claude-craft-read + orchestrator's own sheet reads) — NOT operator quotes.
PICKS = {
    "C1870": "The operator said, verbatim: \"it shows a solo block (high value play) with an intense celebration after the play.\"",
    "C1964": "Observed characteristics of this pick: a tight, close-range leaping server with the ball frozen against clean sky — the subject large in frame, isolated, at the apex of action.",
    "C1955": "Observed characteristics of this pick: a big jump-and-swing attack at the net, shot close, subject filling the frame through the full action arc.",
}

PROMPT_HEAD = """You are ranking volleyball clips for one specific sports photographer's highlight reel. He shoots per-play clips at grass tournaments. Two examples of clips HE actually picked follow, each with why it earned the reel. Learn his taste from them — it is NOT generic 'exciting volleyball'. A clip can earn the reel through photographic craft (close subject, frozen action, clean background) or through story (a high-value play with an emotional payoff like an intense celebration)."""

PROMPT_TAIL = """Now judge the CANDIDATE clip (the last video above).
Score 1-10: how likely would THIS operator pick this clip for his reel? Judge by his demonstrated taste, not your own. Use the full scale — most clips from a shoot day do NOT make a reel (typical score 2-4); reserve 8-10 for clips you are confident he would pick.
Output JSON only: {"score": <single integer 1-10>, "reason": "<one line naming which arm (craft/story/neither) and the deciding factor>"}"""

def parse_json_block(text):
    for block in reversed(re.findall(r"\{[^{}]*\}", text, re.S)):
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
    model = "models/gemini-3.5-flash"
    fallback = "models/gemini-2.5-flash"

    # upload every proxy once; reuse handles across folds
    handles = {}
    for name, p in sorted(PROXIES.items()):
        f = client.files.upload(file=p)
        while f.state and f.state.name == "PROCESSING":
            time.sleep(2)
            f = client.files.get(name=f.name)
        handles[name] = f
        print(f"uploaded: {name}", file=sys.stderr)

    def generate_with_retry(contents):
        last = None
        for m, delay in [(model, 0), (model, 30), (model, 60), (fallback, 15), (fallback, 45)]:
            if delay:
                time.sleep(delay)
            try:
                return m, client.models.generate_content(model=m, contents=contents)
            except Exception as e:
                last = e
                if "503" not in str(e) and "429" not in str(e):
                    raise
        raise last

    results = {"_meta": {"model": model, "protocol": "RERUN on aspect-correct proxies-2e (orig proxies were SAR-squashed); leave-one-out, 2 exemplars w/ rationales, per-candidate scoring",
                         "picks": list(PICKS), "date": "2026-07-16",
                         "provenance": "C1870 rationale operator-verbatim; C1964/C1955 observed characteristics"}}
    if OUT.exists():
        prior = json.loads(OUT.read_text())
        results.update({k: v for k, v in prior.items() if not k.startswith("_")})

    for held_out in PICKS:
        fold = f"fold_holdout_{held_out}"
        results.setdefault(fold, {})
        exemplars = [p for p in PICKS if p != held_out]
        candidates = [c for c in sorted(PROXIES) if c not in exemplars]  # 12, incl. held-out
        for cand in candidates:
            if cand in results[fold] and results[fold][cand].get("score") is not None:
                continue
            contents = [PROMPT_HEAD]
            for ex in exemplars:
                contents += [handles[ex], f"EXEMPLAR (operator's actual pick). {PICKS[ex]}"]
            contents += [handles[cand], PROMPT_TAIL]
            t0 = time.time()
            try:
                used, resp = generate_with_retry(contents)
                parsed = parse_json_block(resp.text or "") or {}
                results[fold][cand] = {"score": parsed.get("score"), "reason": parsed.get("reason"),
                                       "model": used, "wall_s": round(time.time() - t0, 1)}
                print(f"{fold} {cand}: {parsed.get('score')}", file=sys.stderr)
            except Exception as e:
                results[fold][cand] = {"error": str(e)}
                print(f"{fold} {cand}: FAIL {e}", file=sys.stderr)
            OUT.write_text(json.dumps(results, indent=2))

    # summary: rank of held-out pick per fold (1 = best of the 12)
    summary = {}
    for held_out in PICKS:
        fold = results.get(f"fold_holdout_{held_out}", {})
        scored = [(c, v.get("score") or 0) for c, v in fold.items() if isinstance(v, dict)]
        scored.sort(key=lambda x: -x[1])
        rank = next((i + 1 for i, (c, _) in enumerate(scored) if c == held_out), None)
        summary[held_out] = {"rank_of_12": rank,
                             "held_out_score": dict(scored).get(held_out),
                             "top4": scored[:4]}
    results["_summary"] = summary
    OUT.write_text(json.dumps(results, indent=2))
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()
