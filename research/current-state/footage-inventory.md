# Footage inventory — sample corpus (operator-provided)

**Source:** Google Drive folder shared by operator 2026-07-16 — https://drive.google.com/drive/u/0/folders/1kXI-nnJntj1GNBehojOuWkQyLejNFiQH
**Local staging:** `footage/samples/` (gitignore candidate — do not commit media)

## What the corpus is (verified by download + ffprobe, 2026-07-16)

- ~50 camera-native Sony XAVC clips, `C1870.MP4` … `C1979.MP4`, all shot 2026-06-07 (Drive `modifiedTime` spans ~18:03–20:59 UTC — one tournament/shoot day).
- Probed sample (`C1870.MP4`): **1920×1080 @ 119.88 fps, h264 ~90 Mbps, PCM s16be audio, duration 6.006 s.**
- File sizes cluster at ~67 / ~134 / ~201 / ~268 MB. Measured durations across the staged 14: **6.0–26.5 s** (median ~14 s) — short per-play clips, not size-proportional (VBR within XAVC size classes).
- Gaps of minutes between consecutive files' timestamps (e.g., C1911 18:42 → C1912 18:49) → **discrete start/stop captures, not chapters of a continuous recording.**
- Audio check (`C1870`): present and real-time, but quiet — mean −52 dB, max −21 dB. Whistle/crowd-cue viability must be measured, not assumed.

## The load-bearing finding

This corpus is **per-play, high-frame-rate capture** — the operator already pulls the trigger on moments (120 fps for slow-motion use). It is NOT continuous locked-off match footage. Two consequences:

1. **Exp 2 (VLM clip ranking) runs directly on this corpus as-is.** The clips are exactly the "candidate moments" the cascade would produce — here the photographer's finger was the cheap gate.
2. **Exp 1 (rally segmentation of continuous video) cannot run on this corpus.** It needs continuous match footage (a locked-off full set/match). Whether the operator has that mode of footage — or would start capturing it if the pipeline justified it — is an open question flagged to him. Until then, the identified biggest technical risk (segmentation) is untested, but also possibly *less critical than assumed*: if the operator's real workflow is per-play capture, the pipeline's first job is **classify/rank/select among already-cut clips**, not segment a 90-minute recording.

## Implications for the pipeline (adjustments, not rewrites)

- **120 fps input:** CV/VLM models assume normal-speed video. Proxy step must conform: decimate to 24–30 fps for analysis (`ffmpeg -vf fps=30` or select-filter), full-rate original kept for slow-motion renders. The HFR original is an ASSET for output (broadcast-look slo-mo verticals) and a preprocessing wrinkle for analysis.
- **Audio:** real-time PCM exists on every clip; levels are low. Exp 2 should log per-clip audio peaks alongside VLM scores to test audio as a cheap excitement signal at clip granularity.
- **Storage math:** ~90 Mbps ≈ 40 GB/hour of held footage. A shoot day like this one (~50 clips × ~12 s avg ≈ 10 min of footage) ≈ 7 GB. Full-match continuous capture at this bitrate would be ~60 GB/90-min match — proxy-then-archive discipline matters from day one.

## Staged Exp 2 subset

14 clips staged locally in `footage/samples/` spanning the shoot day and all size classes, durations 6.0–26.5 s: C1870, C1893, C1898, C1911, C1913, C1918, C1921, C1927, C1935, C1943, C1955, C1964, C1973, C1979.
