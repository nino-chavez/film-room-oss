# Event-day runbook — raw dump → decided corpus → reel

> **Founder-pilot record.** The launchd, Safari Dock wrapper, source-checkout
> commands, founder gallery, Drive, and disk-release steps below document the
> existing pilot and do not ship in the release profile. A design-partner using
> the packaged app follows the in-app Ingest → Review → Publish → Handoff flow
> and `docs/distribution-runbook.md`. Keep this record for the real-event details
> and recovery lessons until a packaged-app event replaces it.

> **2026-09-25 status note.** Decision 0070 retired local vision analysis.
> The retained pilot details about YOLO weights, feature/scoring reruns, ranker
> training, apex-based playback and rendering, and score/rank fallback below no
> longer apply. The recovery lessons remain historical evidence.

Written 2026-07-17 after a full dress rehearsal (3 real clips, scratch DB: ingest → analyze → review → render all green, 49 s processing). Every command below is the exact form the rehearsal ran.

## Operating the console (launchd agent, installed 2026-07-20)

The server is supervised by a launchd LaunchAgent — up at login, resurrects on crash,
no terminal involved. The Dock icon is a Safari web app: open http://127.0.0.1:8765/
in Safari → File → Add to Dock (one-time, manual). The activity rail is the dashboard.

- **restart** `launchctl kickstart -k gui/$(id -u)/com.nino.film-room`
- **stop** `launchctl bootout gui/$(id -u)/com.nino.film-room` — NOT `kill`; KeepAlive fights kill (verified: resurrects in ~4 s)
- **start after a stop** `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.nino.film-room.plist`
- **logs** `data/serve.log` · **plist source** `ops/com.nino.film-room.plist` (reinstall = cp + bootstrap; PATH inside pins the nvm node dir — update it after an nvm upgrade or gallery jobs lose `npx`)
- A restart mid-job orphans that job honestly (`orphaned` in the rail) — rerun it; every stage is resume-safe.

## Pre-flight (already verified tonight)

- Disk: 293 GB free — enough for a full event dump + proxies.
- **Historical — superseded by Decision 0070:** YOLO weights local (`pipeline/models/yolo11n.pt`, `pipeline/models/yolo11n-pose.pt` — promoted out of `experiments/` 2026-07-20) — nothing downloads. Python deps pinned in `pyproject.toml`/`uv.lock`; extractor stages run via `uv run`.
- The live DB is **`data/filmroom.db`**. Zero-byte `filmroom.db` strays formerly
  found at repo root and in `pipeline/` were removed during the 2026-07-27
  provenance cleanup; do not recreate or use those paths.

## The path

**1. Dump the card** into a flat event directory (name it in your own vocabulary — it becomes the event name everywhere):

```bash
mkdir -p footage/events/<event-name>
cp /Volumes/<card>/**/C*.MP4 footage/events/<event-name>/
```

This exact founder-only command was Sony-specific. The packaged app instead
uses the direct-child MP4 filename patterns saved in Settings (for example Sony
`C*.MP4`, Pixel `PXL_*.mp4`, or attachment exports `att.*.mp4`) and is the
design-partner procedure.

**2. Prepare — use the Ingest page** (http://127.0.0.1:8765/ → Ingest): point at the dump dir, name the event, watch the preparation stages; failures (label collision, junk clips) surface on the page. The command below is REFERENCE (identical path, same resumability), no longer the procedure:

```bash
python3 pipeline/analyze.py footage/events/<event-name> "" 2026-07-18 "<venue>" "C*.MP4"
```

- Shot date + venue now land on every source (new tonight — they drive the Library date facet and the review default).
- **Expect ~1.5–2 h for a event-03-sized dump** (~250 clips; rehearsal measured ~2× realtime on the heavy stages). Start it and walk away.
- **Historical — superseded by Decision 0070:** GPU-heavy: don't run any other detection job alongside (the Qwen-stall lesson).
- **Historical — superseded by Decision 0070:** proxies and ingest skip existing work; features/scoring recompute the corpus on a rerun (scores are corpus-normalized, so that's correct).

**3. Review** — `bash serve.sh` → http://127.0.0.1:8765/. The newest event auto-focuses. Two passes (added 2026-07-18):

- **Triage first** (default when undecided clips exist): `p` = keep (usable for anything), `h` = highlight (obvious social clip — flags it as a pick now), `r`/`x` = reject (truly unusable, archive only). The focused clip loops its moment window automatically; scrubbing manually takes the wheel back. Rationale optional; reject reasons help most.
- **Curate later** (toolbar "pass: curate", over the keep pool only): `p` = pick for the social drip, `r` = keep only. **Historical — superseded by Decision 0070:** rationale here trains the ranker.

Shared keys: `j/k` move, `u` next undecided, `z` revisit last decision, `1–6` quick rationale, `t` free text. **Historical — superseded by Decision 0070:** playback starts 2s before the measured apex — scrub back for the full clip.

**Fallback**: `/` now serves the four-destination app shell (built + smoke-tested 2026-07-17 night). If anything feels off mid-pass, the pre-existing two-queue surface is verbatim at **http://127.0.0.1:8765/classic** — same API, same DB, decisions carry over instantly.

**4. Render** — **Historical — superseded by Decision 0070:** the queue toolbar button renders all picks (apex-windowed, 4× slow-mo, 9:16), or scoped from CLI:

```bash
python3 pipeline/filmroom.py render-reel            # data/renders/reel.mp4 + provenance sidecar
```

## Gotchas the rehearsal surfaced

- **Sub-second junk clips** (accidental trigger taps) ingest bare — **Historical — superseded by Decision 0070:** no scores, rank last, usually catch a `camera_issues`/`too_short` tag. Harmless; reject them in the queue.
- **Label collision guard** (new tonight): if the camera counter ever wraps into an existing range (current ceiling C7022), ingest now *refuses loudly* instead of silently merging. Fix: rename the new files, rerun.
- **Historical picks noise**: ingest prints `pick C18xx … skipped` lines — that's the 2026-06-07 seed file, not your event. Ignore.
- **Detector tags are hints, not verdicts**: `service_error` fired on all 3 rehearsal clips; only the four Exp-4-vetted detectors ingest, and detector tags never gate anything (compilation scope is operator-tags-only by provenance rule).

## Publish — the standard pattern (established 2026-07-19, BPO precedent)

Raw ↔ edited split: **Google Drive carries raw unedited files; the letspepper + ninochavez galleries carry edited files.** Per event:

1. **Raws → Drive** (archive + team share): full dump, flat, original camera names, into `My Drive/Photography/lets-pepper/media-<pepper>-<year>-vids/` via the local mount (`~/Library/CloudStorage/GoogleDrive-…`). **The mount accepts writes with the Drive app closed and nothing syncs** (bitten 2026-07-19) — confirm the app is running and the folder appears in the Drive *web UI* before treating raws as archived. Teams get the one folder link. DB event key ↔ Drive folder mapping lives here (jpo ↔ `media-jalapeno-2026-vids`).
2. **Graded album → letspepper gallery**: `deliver_album.py --event <e> --grade --jobs 4`, then `ingest-video-local.ts` (operator creds). **Then the publish flip — no script owns it yet** (mined 2026-07-20): the album stays invisible until `album_settings` gets `visibility='public'` (ninochavez) + `gallery_scope='lpo'` (letspepper); video-only albums have NO settings row until one is created. jpo precedent: REST PATCH on `album_settings?album_key=eq.<key>` with the photography `.env.local` service key. Don't run the Drive copy and the gallery upload at the same time — they fight for the uplink (jpo: 37 fetch-failures; the upload is idempotent by title, rerun to resume). Thumbnails are picked automatically at ingest now (photography commit `bc874a6`) — no manual poster step.
3. **Portfolio picks → ninochavez gallery**: same shared DB, different gallery scope — on demand from curate picks.
4. **Workbench** ("do the batch stuff for me, then let me easily get to the manual work" — operator, 2026-07-19): `python3 pipeline/workbench.py --event <e>` materializes the multipass selections as a browsable tree at `~/Workspace/create/edit/<e>/` — `01-highlights-for-reels` · `02-compilation-pools/<tag>-detected` (unvetted detector fires as browsing hints, never substrate) · `03-by-match/Mnn` (from `g` marks) · `04-keeps-all`. All symlinks to the Drive-mount raws: zero bytes, survives cleanup, Premiere follows them. Re-run after any re-triage or new marks.
5. **Release local disk** (nothing lingers once published): `python3 pipeline/clean_local.py --event <e> --drive-folder <media-…-vids> --stream-map /tmp/<e>-stream-map.json --execute`. Mechanically gated — holds unless every raw is verified on the Drive mount (name + size) AND the stream-map covers every album file. Repoints `sources.path` at the mount (future renders hydrate on demand), then deletes the local raw dirs + `data/deliver/<e>`. Proxies/thumbs stay (the app's working set). Rejected-clip raws ride to Drive with everything else (archive role), so nothing is lost.

## Recovery moves

- Analyze died mid-run → rerun the same command; it resumes past proxies/ingest.
- Wrong event name/date → the DB is the substrate; fix with one SQL `UPDATE sources SET …` — ask the session to do it rather than re-ingesting.
- Anything looks wrong in the queue → `python3 pipeline/filmroom.py stats` for ground truth counts.
