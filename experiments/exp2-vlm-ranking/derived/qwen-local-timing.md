# Exp 2 — Leg B: Local Qwen-VL inference (setup, timing, throughput)

Tests ADR-0001's load-bearing claim: can a video-capable VLM run LOCALLY on this
Apple Silicon Mac and usefully analyze volleyball clips? **Yes.** Details below.

- Machine: Apple Silicon (Darwin), 36 GB unified memory, 14 cores.
- Input: 14 conformed proxies (`derived/proxies/C####.mp4`), h264, 30fps, stored 1280x720, 6–26 s each, 189.2 s total footage.
- Output data: `derived/qwen-local-read.json` (14/14 clips parsed).

## Verdict (one line)

Local VLM inference **works and produces usable, mostly-sensible reads** at a steady
**~17.7 s/clip** (8-frame read, ~34.5 tok/s), independent of clip length. This is a
viable offline batch-ranking engine, not real-time.

> Primary metric is **s/clip**, not s/footage. With a fixed 8 frames/clip the wall time
> is ~constant regardless of footage (C1870 6 s → 17.4 s; C1918 26.5 s → 17.8 s), so any
> "per second of footage" figure is an artifact of this batch's clip-length mix
> (~1.3 s/s here at a 13.5 s mean clip). Report s/clip; derive s/footage only for planning.

Frames were verified **correctly oriented** — read one extracted frame directly: players
upright, net horizontal, sky on top. The proxies carry no rotation metadata (empty
`side_data_list`, no `rotate` tag) and decode as true landscape 1280x720; the brief's
"portrait-rotated 720x1280" note does not apply to these *conformed* proxies. So sideways
input is ruled out as a cause of the quality issues below.

## Model chosen

`mlx-community/Qwen2.5-VL-7B-Instruct-4bit` (~4.3 GB download, ~11 GB peak runtime).
- Video-capable VL family, best quality that fits comfortably in 36 GB.
- 4-bit quant keeps peak memory ~11 GB, leaving headroom while other agents run.
- Ran at 30–37 tok/s generation uncontended — good enough for ~90-token structured outputs.

## Mode used: FRAMES (multi-image), NOT native video — and why

Native `--video` input **is** exposed in current mlx-vlm (0.6.4), but that version
has a **generation regression**: for Qwen2.5-VL *and* Qwen2-VL, across video, single-image
and multi-image inputs, it prefills correctly then emits 1–2 garbage tokens and stops
(e.g. `"The"`, `"addCriterion"`, or "No text generated"). Confirmed it is the framework,
not the model (both model sizes fail identically on 0.6.4).

The version where generation is **not** broken among the two I tested (mlx-vlm 0.1.27)
predates the `--video` CLI/native-video path. I did **not** test the 0.2–0.5 line, where
`--video` landed and generation may or may not be affected — native video here is
*not exhausted*, just not the fastest path to a working result. So the working
configuration does frame sampling:

**8 frames per clip, evenly spaced at segment midpoints, downscaled to 640 px long edge**,
passed as a multi-image prompt. Downscaling was essential — full-res 1280x720 frames
produce ~1180 visual tokens each (~10 k-token prompt for 8) and, combined with concurrent
memory pressure, caused hard swap thrashing (a clip stalled >8 min). At 640 px each frame
is ~294 tokens → a flat **2500-token prompt per clip**, ~11 GB peak.

## Setup steps that worked (exact commands)

Python 3.14 (system default) has no mlx wheels — pin 3.12. The current PyPI mlx-vlm (0.6.4)
is broken for generation; pin the older working combo and add torchvision (transformers
4.52's Qwen2.5-VL processor imports `AutoVideoProcessor`, which needs torchvision even for
image inputs).

```bash
uv venv --python 3.12 mlxvlm2
uv pip install --python mlxvlm2/bin/python "mlx-vlm==0.1.27" "transformers==4.52.4"
uv pip install --python mlxvlm2/bin/python torchvision     # satisfies AutoVideoProcessor
```

Per-clip call pattern (model loaded ONCE, then loop — the CLI reloads 4 GB per call):

```python
from mlx_vlm import load, stream_generate
from mlx_vlm.prompt_utils import apply_chat_template
model, processor = load("mlx-community/Qwen2.5-VL-7B-Instruct-4bit")
prompt = apply_chat_template(processor, model.config, PROMPT, num_images=len(frames))
for chunk in stream_generate(model, processor, prompt, image=frames,
                             max_tokens=512, temperature=0.0):
    text += chunk.text     # stream_generate yields deltas; last chunk carries *_tps/tokens
```

Frame extraction (per clip, N=8, midpoint timestamps, 640 px):

```bash
ffmpeg -y -loglevel error -ss <t> -i clip.mp4 -frames:v 1 -q:v 3 \
  -vf "scale=w=640:h=640:force_original_aspect_ratio=decrease" f_XX.jpg
```

Driver + patch scripts (scratchpad, reproducible from the commands above):
`run_qwen_frames.py`, `patch_failures.py`.

## Per-clip timing

Model load: **1.6 s** (weights cached; excluded from per-clip numbers below).
Every clip = 8 frames @ 640 px = 2500 prompt tokens. `R` = re-run with repetition penalty.

| clip  | footage s | wall s | gen tok/s | gen tok | parsed |
|-------|----------:|-------:|----------:|--------:|--------|
| C1870 |   6.0 | 16.5 | 36.2 |  91 | ok |
| C1893 |  11.5 | 17.3 | 34.4 |  94 | ok |
| C1898 |   6.0 | 17.5 | 37.1 |  91 | ok |
| C1911 |  15.0 | 18.3 | 32.5 |  86 | ok |
| C1913 |  10.0 | 19.2 | 30.4 |  78 | ok |
| C1918 |  26.5 | 18.5 | 32.7 |  79 | ok |
| C1921 |  20.5 | 32.6 | 14.8 | 121 | ok (R) |
| C1927 |  11.5 | 29.2 | 17.7 |  97 | ok (R) |
| C1935 |  15.5 | 31.2 | 14.9 | 128 | ok |
| C1943 |   8.0 | 38.4 |  7.5 |  80 | ok |
| C1955 |  16.0 | 45.2 |  6.5 |  85 | ok |
| C1964 |  14.5 | 60.1 |  5.4 |  95 | ok |
| C1973 |  14.0 | 48.5 |  7.1 |  76 | ok |
| C1979 |  14.0 | 41.1 |  8.4 |  95 | ok |

## Throughput verdict

Primary number: **~17.7 s/clip** at a steady **~34.5 tok/s** — constant across clip
lengths (fixed 8 frames + ~90 output tokens). Re-timed in isolation after the batch, with
no other VLM running:

| clip  | footage | wall  | tok/s |
|-------|--------:|------:|------:|
| C1870 |   6.0 s | 17.4 s | 34.6 |
| C1913 |  10.0 s | 17.8 s | 34.9 |
| C1918 |  26.5 s | 17.8 s | 34.3 |

The **full 14-clip batch** (table above) was slower and bimodal because two other agents
ran heavy jobs concurrently and drove system swap to ~13 GB: clips 1–6 held ~18 s, clips
7–14 degraded to 35–60 s (5–8 tok/s) as unified memory thrashed. Total 433.8 s wall.
The degradation is **graceful — slower, never OOM/crash** — and disappears when the machine
isn't memory-contended (the isolated re-time above).

Peak memory 11.2 GB. Planning rule: budget **~18 s per clip** solo on this machine;
for a match of ~200 per-play clips that's ~1 hour of unattended processing — comfortably
fast for film-room's overnight/offline ranking use case. Model load is a one-time 1.6 s.

## Output quality (sensible vs hallucinated)

Structured JSON was clean on 12/14 first pass; the other 2 (C1921, C1927) collapsed into a
greedy-decode **repetition loop** ("man in shorts falling / running / diving" repeated to the
512-token cap, leaving unterminated JSON). A **repetition penalty (1.15)** fixed both — worth
baking into the production call.

- **Sensible:** correctly identifies outdoor grass volleyball, players, and the serve→hit→block
  arc across frames; excitement and captions are plausible; C1918 read a 26 s rally reasonably.
- **Hallucination / shallowness:** tags trend generic (serve/hit/block/rebound on nearly every
  clip); `rally_complete` is stuck at `false` for all 14 (the model isn't judging outcome);
  excitement clusters at 7. On hard clips the model misreads objects/actions — C1921 called the
  ball a **"frisbee"**, C1927 described players **"catching"** the ball. The 640 px downscale
  degrades small-ball detail and contributes to this.

**Bottom line for the local leg:** technically viable and useful as a first-pass excitement/
tag ranker; not accurate enough for unattended highlight selection. If quality matters more
than the last bit of speed, raise frame resolution toward 896–1024 px and add the repetition
penalty; if a newer mlx-vlm fixes the 0.6.4 generation bug, switch to native `--video` for
denser temporal sampling.

---

# Exp 2b — higher-fidelity rerun + anchored rubric

Tests whether input fidelity + an anchored excitement rubric fix the first run's dead
score: **all 14 clips scored excitement 7** (zero variance, no ranking power). Four changes
requested: higher-res frames, 12 frames/clip, repetition penalty from the start, and an
anchored 1–10 rubric in the prompt.

**Canonical file: `derived/qwen-local-read-2b.json`** — the complete 14-clip run (896 px / 8
frames, fixed prompt); comparator scripts should read this name. Companions: `-896x8f.json`
(identical byte-for-byte backup), `-896x12-partial.json` (the 4 clips that completed at the
requested 12 frames before the machine re-contended — C1870=3, C1893=5, C1898=5, C1911=5),
and `-anchorlist-attempt.json` (the broken `N = ` rubric that made excitement come back as a
list). Note: no 1024 px/12 data survives — those attempts stalled before writing a completed
clip, so the only 12-frame data point is the 896 px partial.

## Config actually run (deviation from spec — memory-forced)

Spec was **896–1024 px, 12 frames**. That footprint would not run: **1024 px/12 frames**
(~9500 prompt tokens, ~22 GB peak) and **896 px/12 frames** both **hard-stalled** (clip
stuck >15 min at ~3 % CPU) because a concurrent `Virtualization.framework` VM (~70–110 % CPU)
plus the Exp 1 job had driven system swap to ~14–15 GB — *less* free memory than during the
first run. The full 14-clip result below is **896 px / 8 frames**: 4804 prompt tokens, **15.6 GB peak**,
~34 s/clip. Resolution held at the spec floor (896, 2× the first run's 640); frame count
trimmed 12→8 for headroom. Repetition penalty 1.15 and the rubric were kept.

**Frame-count confound check (the requested 12 frames, partial).** When contention briefly
eased I reran at **896 px / 12 frames** with the fixed prompt. It completed **4 of 14** clips
before the VM/swap returned and stalled it (`qwen-local-read-2b-896x12-partial.json`): C1870=3,
C1893=5, C1898=5, C1911=5 — **the same 3/5 band, still no 7+**. So on the clips where the
denser sampling *did* run, it did not lift scores into the highlight range. This substantially
(not completely — 4/14, and not the full 1024 px) addresses the "8 frames missed the peak
instant" confound.

## Prompt-design failure found (and fixed)

The rubric phrased as `10 = ...; 7 = ...; 5 = ...` made the model **echo the anchor numbers
as a list** — `"excitement": [5, 7, 3]` — for **10 of 14 clips** (permutations of 3/5/7,
no per-clip signal). Preserved as `qwen-local-read-2b-anchorlist-attempt.json`. Reworded to
"excitement MUST be a single integer … 10 for a diving save, 7 for a big spike/block …" →
clean scalars. **Takeaway: never give a 7B an anchor rubric as a bare `N = ` list; it lists
the anchors back.**

## Timing (896 px / 8 frames, 4804 prompt tokens)

Mean **34.5 s/clip** (27.8–45.3 s; the spread is contention, not clip length), ~37 tok/s,
peak 15.6 GB, model load 1.5 s. ~2× the first run's 17.7 s/clip — the cost of 2× resolution
under a contended machine.

## Excitement distribution — the actual result

| value | count | clips |
|------:|------:|-------|
| 3 | 6 | C1911, C1913, C1918, C1927, C1955, C1979 |
| 5 | 8 | C1870, C1893, C1898, C1921, C1935, C1943, C1964, C1973 |

All 14: `[5,5,5,3,3,3,5,3,5,5,3,5,5,3]` — min 3, max 5, mean 4.14, **stdev 0.99, only 2
distinct values**. The model **never uses 1 or 7–10**, even on clips whose own descriptions
name spikes, blocks, and dives (the rubric's 7- and 10-point cases). The 4-clip 12-frame
partial sits in the same band.

## Verdict

**Variance appeared but is too compressed to rank with.** The rubric moved the model off the
flat 7 into a **binary 3/5 split** — enough to two-bucket clips, but it never surfaces a
highlight (nothing scores ≥7) and can't order within a bucket. Against the Claude frame-read
leg's 3–9 spread, local Qwen-7B is a weak excitement ranker even with fidelity + rubric.

**Honest confound (stated, not buried):** the full spec was 896–1024 px **/ 12 frames**; the
14-clip run is **8 frames**, and 12-frame only completed 4/14. The compression could in
principle be an under-sampling artifact (8 frames over a 20 s clip is one frame per ~2.5 s;
the scored instant can fall between samples). Two things cut against that being the whole
story: the 6 s clips sample densely and still score 3/5, and the 4 completed 12-frame clips
also stayed 3/5. So the compression is *probably* genuine model conservatism, but the
12-frame case is not proven on all 14. Read this as **"local-7B excitement ranking looks weak
at the fidelity this machine could sustain,"** not a clean kill of local ranking.

**Bigger issue than variance (from operator validation, `exp2-results.md`):** the operator's
own reel picks are **C1870, C1964, C1955**, chosen on *photographic craft of the peak frame*
(subject proximity, clean background, frozen ball) — not gameplay drama. This run scores his
#1 pick **C1870 = 3** (bottom band). So even a perfectly spread excitement score would rank
the wrong axis. The fix is not more fidelity or a bigger model for *excitement* — it's a
different objective (craft rubric / cheap CV on subject-size + ball-at-peak), which is Exp 2c.
