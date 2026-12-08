# Technical feasibility — local/self-hosted volleyball video analysis

**Initiative**: film-room · **Stage**: 1 (feasibility) · **Date**: 2026-07-16
**Question being answered**: Can a solo sports-media operator build a local or self-hosted pipeline that analyzes his own volleyball footage and produces highlight reels, social verticals, and copy — without Hudl/BallerTV-class hosted tooling?
**Hardware envelope assumed**: Apple Silicon Mac (M-series, macOS/Darwin) as default; rented cloud GPU as priced fallback.

**Confidence legend** (applied to every primitive):
- **proven-OSS** — a maintained 2025-2026 repo/model does this specific thing today; wire it up.
- **assemble-from-parts** — the pieces exist and are proven individually, but nobody ships the exact combination; integration is the work.
- **research-grade-risky** — active research problem; works in papers/benchmarks, brittle on amateur single-camera footage.

---

## Verdict up front

**Partially yes — and the reliable path is smaller than the ambition.** A solo operator on an M-series Mac can build the outputs he actually named (highlight reels, 9:16 social verticals, captions/copy) from proven open-source parts. The *deep tactical analytics* Hudl sells (per-player stats, full action taxonomy, positional data) is assemble-from-parts-to-research-grade and is **not on the critical path to the first shippable output**. Do not build it to ship reels.

The single evaluation the whole verdict pivots on — "can a video VLM just timestamp every rally-ending spike across a 90-minute match?" — resolves to **not reliably, not end-to-end, not yet**. The most recent benchmark in this exact space (SVHighlights, June 2026) states the failure directly: "models trained on short clips fail to generalize to hour-long content, and their clip-level scoring lacks the broader context needed to identify highlights" ([arXiv:2606.06926](https://arxiv.org/abs/2606.06926)). Its winning method does not point a video-LLM at the whole match — it **segments the video first, then scores short segments** using captions + transcripts + audio volume + an LLM. That architecture — cheap segmentation first, VLM/CV scoring on short candidate clips second — is the 80/20 path this document recommends, and it is what current research converged on independently.

---

## 1. Analysis primitives, ranked by necessity-to-outputs

Ranked by *how load-bearing each is for the operator's named outputs* (reels, verticals, copy), not by raw CV difficulty. The first three are the critical path. The rest are richer metadata that improve ranking/copy but are not required to ship a reel.

### Critical path (needed for the 80/20 outputs)

**A. Rally / point segmentation — assemble-from-parts (this is the hard part, see §Risk).**
Turning a continuous single-camera match into candidate rally windows. Three cheap signals combine:
- **Scene/shot cuts**: PySceneDetect ([github.com/Breakthrough/PySceneDetect](https://github.com/Breakthrough/PySceneDetect), maintained, v0.7) — reliable on *broadcast* footage with camera cuts; weak on a locked-off single-camera court shot (no cuts to detect).
- **Audio cues**: whistle (rally start/end), ball-contact, and crowd/cheer peaks. A Jan-2025 paper detects sport highlights from **audio Mel-spectrograms at 89% vs. 83% for video frames**, ensemble more robust ([arXiv:2501.16100](https://arxiv.org/abs/2501.16100)) — audio slightly *beats* video for locating the exciting moment, and is cheap to compute. For volleyball specifically, the referee whistle is a near-deterministic rally-boundary marker.
- **Game-state classifier**: SERVICE / PLAY / NO-PLAY via VideoMAE — shipped and working in `masouduut94/volleyball_analytics` (106★, 235 commits; [github](https://github.com/masouduut94/volleyball_analytics)).
- **Prior art for the whole segmentation goal**: "Court-Based Volleyball Video Summarization Focusing on Rally Scene" ([CVPR-W 2017](https://openaccess.thecvf.com/content_cvpr_2017_workshops/w2/papers/Itazuri_Court-Based_Volleyball_Video_CVPR_2017_paper.pdf)) — detects rally scenes and rally-ranks them for priority. Old, but proves the shape.

**B. Ball tracking — proven-OSS (volleyball-specific, current).**
`asigatchov/fast-volleyball-tracking-inference` (61★, **first release March 2026**) — VballNet ONNX models, **141 FPS at 82.35% accuracy (5px threshold) on CPU**, up to 271 FPS on the fast variant. Critically, it already does **rally extraction and ball-centered 9:16 vertical reel generation** with trajectory smoothing ([github](https://github.com/asigatchov/fast-volleyball-tracking-inference)). Its model repo `asigatchov/vball-net` builds on TrackNetV4 ([github](https://github.com/asigatchov/vball-net)). This is the closest single artifact to what the operator wants. The TrackNet family ([yastrebksv/TrackNet](https://github.com/yastrebksv/TrackNet)) is the lineage.

**C. Player detection/tracking + auto-reframe — proven-OSS.**
- Detection+tracking: YOLO11 / RF-DETR + ByteTrack via Roboflow's `supervision` and `trackers` libraries ([roboflow/sports](https://github.com/roboflow/sports), [roboflow/trackers](https://github.com/roboflow/trackers)). Roboflow published a 2026 volleyball-specific walkthrough: RF-DETR on a volleyball dataset + ByteTrack + trace overlay ([blog](https://blog.roboflow.com/automate-volleyball-tracking/)).
- Auto-reframe to 9:16: multiple current OSS tools — `KazKozDev/auto-vertical-reframe` (YOLOv11 seg + MediaPipe + smoothed virtual-camera path), `kamilstanuch/Autocrop-vertical` (YOLOv8 + PySceneDetect), and Google's older AutoFlip/MediaPipe ([research.google](https://research.google/blog/autoflip-an-open-source-framework-for-intelligent-video-reframing/)). For a court-centric sport, ball- or player-centroid-driven crop (the ball-tracking repo already does this) is often enough.

### Richer metadata (improves ranking/copy; NOT required to ship a reel)

**D. Action recognition (serve/spike/block/dig) — assemble-from-parts → research-grade for fine-grained.**
Coarse game-state (VideoMAE, proven in `volleyball_analytics`) is enough to find "a rally is happening." Fine per-touch classification leans on group-activity datasets: the classic Volleyball/HierVolleyball-v2 dataset (4,830 frames, 9 action classes: set/dig/spike/block/etc.; [arXiv survey 2206.01038](https://arxiv.org/pdf/2206.01038), [DECOMPL arXiv:2303.06439](https://arxiv.org/pdf/2303.06439)). These are broadcast-trained and frame-level — expect brittleness on amateur single-camera angles.

**E. Court detection / homography — assemble-from-parts.**
Keypoint→homography for court position: Roboflow's sports-calibration keypoint approach ([blog](https://blog.roboflow.com/camera-calibration-sports-computer-vision/), `roboflow/sports` includes pitch/court keypoint tooling). Proven for soccer/basketball; adaptable to volleyball but needs a labeled court-keypoint set.

**F. Player identity (jersey OCR + re-ID) — research-grade-risky for this pilot.**
`mkoshkina/jersey-number-pipeline` reports **91.4% (hockey), 87.4% (soccer tracklets)** ([github](https://github.com/mkoshkina/jersey-number-pipeline), [arXiv:2405.13896](https://arxiv.org/html/2405.13896v1)); SoccerNet `sn-reid` / `sn-gamestate` provide re-ID baselines (updated 2025). But amateur volleyball numbers are small, back-facing, and motion-blurred — accuracy will be well below those broadcast figures. Only worth it if per-player highlight compilations become a named requirement.

---

## 2. The VLM shortcut — evaluated honestly as the potential 80/20 path

**Claim under test**: a video-capable VLM can watch a match and reliably timestamp rally-ending events on downscaled proxy video, making most of the classical stack unnecessary.

**Where VLMs are strong**: short-clip understanding, captioning, and *ranking/describing* a candidate segment. Qwen2.5-VL-72B scores mIoU 50.9 on Charades-STA temporal grounding, beating GPT-4o; Qwen3-VL-8B is competitive with the 72B via timestamp-grounded localization ([Qwen2.5-VL report arXiv:2502.13923](https://arxiv.org/pdf/2502.13923), [Qwen3-VL report arXiv:2511.21631](https://arxiv.org/pdf/2511.21631)).

**Where they are weak — and why this matters here**:
- **Temporal reasoning is shallow.** Dedicated benchmarks exist precisely because video-LLMs underperform on spatio-temporal reasoning: V-STaR ([arXiv:2503.11495](https://arxiv.org/pdf/2503.11495)) and "Lost in Time" ([BMVC 2025](https://bmva-archive.org.uk/bmvc/2025/assets/papers/Paper_857/paper.pdf)) both show SOTA models lean on spatial/semantic cues over true temporal order. Concretely, mIoU ~50 on Charades-STA means predicted windows overlap ground truth by ~half — fine for "a rally happens around 12:30-12:50," useless for "spike contact at 12:47.3."
- **Long video breaks it.** SVHighlights (320 videos averaging 2h, [arXiv:2606.06926](https://arxiv.org/abs/2606.06926)) exists *because* clip-trained models don't generalize to hour-long content; even its purpose-built SOTA beats grounding baselines by only +2.5 HIT@1 / +2.95 IoU — modest, on a solved-in-principle-but-hard task.
- **Hallucination on fine-grained event QA.** VideoHallu ([arXiv:2505.01481](https://arxiv.org/html/2505.01481v4)) and the LVLM-hallucination literature ([awesome list](https://github.com/NishilBalar/Awesome-LVLM-Hallucination)) show SOTA VLMs (incl. Gemini-2.5-Pro) invent events under visual noise. A VLM asked to enumerate spikes *will* return spikes that didn't happen.

**Honest conclusion**: the VLM is **not** a drop-in replacement for segmentation, and pointing it at a full match to get an event timeline is **unvalidated and risk-prone** — this is the #1 thing to prototype (see §6). But the VLM *is* the 80/20 unlock in a specific role: **after cheap segmentation produces short candidate clips, use the VLM to rank/caption/describe them** (rally excitement, "cross-court spike," draft social copy). That is exactly the segment-then-score architecture SVHighlights validates, and it plays to the VLM's strength (short clips) while sidestepping its weakness (long-video event timing).

**Cost — hosted (Gemini), worked math (verified against canonical Google docs).** Gemini samples video at **1 fps by default**, consuming **258 tokens/frame at default media resolution (~300 tokens/sec incl. audio)** or **66 tokens/frame at low resolution (~100 tokens/sec)** ([ai.google.dev/video-understanding](https://ai.google.dev/gemini-api/docs/video-understanding)). One match-hour at default res ≈ 3,600 s × ~300 = **~1.08M input tokens/hr** (low-res ≈ ~0.36M). Input rates per canonical pricing ([ai.google.dev/pricing](https://ai.google.dev/gemini-api/docs/pricing)): Flash-Lite $0.10/M, Flash $0.30/M, **Pro $1.25/M ≤200k tokens but $2.50/M >200k** — and a whole-match prompt exceeds 200k, so the higher Pro tier applies.
| Model | Input $/1M | Per match-hour, default res (~1.08M tok) | Per match-hour, low res (~0.36M tok) |
|---|---|---|---|
| Gemini 2.5 Flash-Lite | $0.10 | **~$0.11** | **~$0.04** |
| Gemini 2.5 Flash | $0.30 | **~$0.32** | **~$0.11** |
| Gemini 2.5 Pro | $2.50 (>200k tier) | **~$2.70** | **~$0.90** |
Output (an event list / caption set, a few K tokens) adds cents. **The sampling + resolution assumptions dominate**: 1 fps risks missing sub-second spike contact, and going to 2-5 fps multiplies input cost linearly; low media resolution cuts it ~3×. Running the VLM *only on pre-segmented candidate clips* (~20% of match runtime) cuts it a further ~5×. Practical band: **~$0.05-0.35 per match-hour** for the sane config (Flash, low-res or pre-segmented); whole-match-on-Pro-at-default-res tops out **~$2.70**. ([Gemini 2026 pricing corroboration](https://www.tldl.io/resources/google-gemini-api-pricing).)

**Cost — local VLM (Apple Silicon).** Qwen3-VL runs on MLX: 30B-A3B 4-bit ≈ 68 tok/s on M4 Max; video analysis (64 frames) gets a 24.7× cache speedup, multimodal latency dropping from 21.7s to <1s with prefix caching ([arXiv:2601.19139 "Native LLM/MLLM Inference at Scale on Apple Silicon"](https://arxiv.org/html/2601.19139v2); [Qwen3-VL-8B on HF](https://huggingface.co/Qwen/Qwen3-VL-8B-Instruct)). Marginal cost ≈ electricity only → **effectively $0.00/match-hour**; the cost is wall-clock time and one-time hardware.

---

## 3. Assembly layer — all proven-OSS

- **Cutting/concat/encode**: ffmpeg (the spine of every stage — clip extraction, concat, crop, overlay burn-in, encode).
- **Scene detection**: PySceneDetect ([github](https://github.com/Breakthrough/PySceneDetect)) — proven, but see §Risk re: single-camera footage.
- **Auto-reframe 9:16**: `KazKozDev/auto-vertical-reframe`, `kamilstanuch/Autocrop-vertical`, AutoFlip (§1C) — proven-OSS.
- **Captions/subtitles**: whisper.cpp ([ggml-org/whisper.cpp](https://github.com/ggml-org/whisper.cpp)) — large-v3-turbo runs **~10× real-time on M2 Pro** (a 60s clip transcribes in ~6s), Core ML/ANE gives 3×+ over CPU, outputs SRT/VTT directly ([Apple Silicon Whisper benchmark](https://www.voicci.com/blog/apple-silicon-whisper-performance.html)). Proven-OSS. (Note: useful mainly if the operator adds voiceover/commentary; a silent rally clip has nothing to transcribe — captions here are more for the *copy* output than the reel.)
- **Motion graphics / templates**: ffmpeg `drawtext`/overlay for burn-in; for template-driven titles, a headless render (Remotion-class, or ffmpeg + generated PNG overlays). Proven but bespoke.

---

## 4. End-to-end prior art — read honestly for difficulty signal

| Repo | Stars / activity | Does | Signal |
|---|---|---|---|
| [masouduut94/volleyball_analytics](https://github.com/masouduut94/volleyball_analytics) | 106★, 235 commits, maintained | VideoMAE game-state + YOLOv8 actions + court seg + FastAPI | **Most complete volleyball CV base.** No accuracy metrics disclosed, no auto-reel feature. |
| [asigatchov/fast-volleyball-tracking-inference](https://github.com/asigatchov/fast-volleyball-tracking-inference) | 61★, release Mar 2026 | Ball track → rally extract → **9:16 reels** | **Closest to the actual goal**, and current. |
| [shukkkur/VolleyVision](https://github.com/shukkkur/VolleyVision) | web app | ball/player/court detection + stats | Broader but shallower. |
| [openvolley/ovmlpy](https://github.com/openvolley/ovmlpy) | R/py ecosystem | YOLO-based volleyball ML tools | Analytics-oriented, not reels. |
| General sports auto-highlight repos ([immuno121](https://github.com/immuno121/Automatic-highlight-generation-from-Sports-Videos), [ChakradharG/AuViS](https://github.com/ChakradharG/AuViS), [swoolf/autoHighlight](https://github.com/swoolf/autoHighlight)) | small, mostly stale one-offs | scoreboard-OCR or audio-spike highlight cuts | **The stalls cluster at rally-segmentation robustness and last-mile assembly polish**, not at detection — confirming where the difficulty actually is. |

**Difficulty read**: detection/tracking/reframe/caption are all solved and shipped. The graveyard of abandoned highlight one-offs is concentrated at *segmenting continuous non-broadcast footage into the right moments* and *making the final cut look intentional* — the two ends of the pipeline, not the middle.

---

## 5. Hardware reality check

**Apple Silicon throughput (per stage, faster-than-realtime or close):**
- YOLO11n: **~108 FPS via MPS at 384×640**, ~30-60 FPS CoreML; M4 ≈ 3× M1 Max ([Ultralytics CoreML](https://docs.ultralytics.com/integrations/coreml/), [Roboflow M4 benchmark](https://blog.roboflow.com/putting-the-new-m4-macs-to-the-test/)).
- Ball tracking (VballNet): 141 FPS on CPU (faster with ANE).
- whisper.cpp turbo: ~10× real-time.
- VLM scoring of short clips (Qwen3-VL MLX): sub-second per clip with caching.
**Net**: on a downscaled 1080p proxy, the full local pipeline runs **faster-than-real-time to a few-×-real-time**. A 90-minute match ≈ 30-90 min wall-clock on a current M-series. Detection on *every* frame of native 1080p**60** is the one stage that can dip below real-time — solved by sampling frames or downscaling the proxy, which the pipeline does anyway.

**Cloud GPU fallback (priced per hour of footage):** RTX 4090 **$0.34-0.40/hr** (RunPod community / Vast.ai), L4 **$0.39/hr** ([Vast.ai](https://vast.ai/pricing), [RunPod](https://www.runpod.io/pricing)). At ~3-5× real-time processing, that's **~$0.07-0.13 per match-hour** of GPU time. Rarely needed given local throughput; useful only for large batch backfills.

**Storage math (tournament weekend):** 1080p60 H.264 at good bitrate ≈ 8-12 GB/hr. A weekend ≈ 2 days × ~6 matches × ~1.5 hr ≈ **~18 hr → ~150-220 GB** at 1080p; **~600 GB-1 TB at 4K**. Proxy transcodes (720p, ~2-3 GB/hr) add ~40-55 GB. Fits comfortably on a portable SSD; a NAS/external-SSD archive workflow covers the season. Storage is a logistics line item, not a blocker.

---

## 6. Candidate architecture sketch

Staged pipeline, tool per stage, confidence tagged. Follows the **segment-first, score-second** shape validated by SVHighlights.

| Stage | Tool candidate | Confidence |
|---|---|---|
| **Ingest** | ffmpeg — normalize, extract audio track | proven-OSS |
| **Proxy** | ffmpeg — 720p downscale + keyframe-dense transcode for fast analysis | proven-OSS |
| **Segment** (candidate rallies) | whistle/cheer audio detection (Mel-spectrogram classifier, [arXiv:2501.16100](https://arxiv.org/abs/2501.16100)) + VideoMAE game-state ([volleyball_analytics](https://github.com/masouduut94/volleyball_analytics)) + PySceneDetect for any cuts | **assemble-from-parts — the make-or-break stage** |
| **Detect/track** | YOLO11/RF-DETR + ByteTrack (`supervision`/`trackers`); ball via VballNet ([roboflow/sports](https://github.com/roboflow/sports), [fast-volleyball-tracking](https://github.com/asigatchov/fast-volleyball-tracking-inference)) | proven-OSS |
| **Classify/rank** | VLM (Gemini hosted **or** Qwen3-VL local MLX) scores/captions *short candidate clips only* — excitement rank + description | plausible (VLM strong on short clips) |
| **Event timeline** | merge audio boundaries + game-state + VLM rank → ranked rally list with in/out points | assemble-from-parts |
| **Render — reel** | ffmpeg concat of top-ranked rallies | proven-OSS |
| **Render — 9:16 social** | ball/player-centroid auto-reframe ([auto-vertical-reframe](https://github.com/KazKozDev/auto-vertical-reframe), [fast-volleyball reels](https://github.com/asigatchov/fast-volleyball-tracking-inference)) | proven-OSS |
| **Copy/captions** | whisper.cpp (if audio) + VLM clip descriptions → draft social copy | proven-OSS + plausible |

**What to prototype FIRST (de-risk before any UI, per build-order discipline):**

> **Experiment 1 — Rally segmentation on the operator's *own* single-camera footage.** Take one real match Nino shot. Build only the segment stage: whistle/audio-peak detection + VideoMAE game-state → candidate rally list with in/out timestamps. Measure precision/recall of rally boundaries against a hand-labeled ground truth for that match. This is the make-or-break stage and the one the prior-art graveyard says is hardest on non-broadcast footage. Nothing downstream matters if this is unreliable.

> **Experiment 2 (parallel) — VLM reliability check.** On 10-15 hand-cut rally clips from the same match, ask both Gemini (hosted) and Qwen3-VL (local MLX) to (a) rank excitement and (b) identify the rally-ending action. Score against ground truth for **hallucination rate and ranking correlation**. This resolves the single biggest open question — whether the VLM can do the scoring role reliably — at a cost of a few dollars and an afternoon.

Only after both pass on real footage does detection/tracking/reframe (all proven) and any UI become worth building.

---

## Biggest technical risk

**Rally segmentation on continuous single-camera amateur footage.** Every proven detection/tracking/reframe/caption part assumes you already know *which* seconds matter. The prior-art stalls, the SVHighlights "clip-scoring lacks broader context" finding, and the audio-beats-video result all point at the same place: cutting a locked-off, cut-free, variable-audio court recording into the right rally windows is the assemble-from-parts stage with no drop-in solution. If Experiment 1 hits usable precision/recall, the rest is proven-OSS integration. If it doesn't, the whole pipeline degrades to manual scrubbing — which is the status quo the operator is trying to escape.
