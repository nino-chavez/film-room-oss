# Album ingestion + brand assets — S3 grounding (scouted 2026-07-18)

Read-only workspace scout, findings verified in-file by the scout agent. Consumed by `pipeline/deliver_album.py` (which embeds the paths and prints the upload command).

## Ingestion mechanism (answers output-layer-design "open input 1")

Let's Pepper (`apps/letspepper`, Next.js) is **read-only** over a **shared Supabase gallery DB** owned by the photography project; albums surface when `album_settings.gallery_scope = 'lpo'`. The producer is `apps/photography/scripts/ingest-video-local.ts`: point it at a directory of `.mp4` files (filename = clip title) with `--album-key/--album-name`; per file it uploads to Cloudflare Stream, enables MP4 download, inserts a `video_metadata` row, and writes a stream-map JSON (which `letspepper/scripts/social-publish/` later reuses for the Instagram drip). Idempotent by title. Creds: `photography/.env.local` (Supabase service role + CF Stream token).

**Boundary chosen (2026-07-18):** film-room renders the directory; the upload runs in the operator's own credential context (the script prints the exact command). Two manual steps stay with the operator: running the ingest command, and the one-time `INSERT INTO album_settings (album_key, gallery_scope) VALUES ('<event>','lpo')` — ingest-video-local does NOT write album_settings.

## Overlay assets (verified transparency)

- **Drop-in reel watermark (vertical 1080×1920)**: `letspepper/scripts/story-assets/highlights/watermark-reel.png` — pre-composed LP+flickday co-brand, clean RGBA. In use by deliver_album.py.
- **Corner bug (horizontal)**: `flickdaymedia/flickday-assets/wordmarks/wordmark-play-white.png` (4000×1477, clean alpha). In use for horizontal sources.
- Full overlay kit (`letspepper/scripts/story-assets/render-highlight-overlays.mjs`: intro/lower-third/outro cards) is **un-runnable**: `mascot-pep-{hero,spike,celebrate}.png` and `flickday-assets/outro/aperture-icon-transparent.png` missing from disk; mascots regenerate via `tools/gen-images/scripts/lpo-pep-poses.mjs`. Revisit only if the static watermark proves insufficient.
- NOT overlay-ready: `letspepper/public/images/mascots/bell-pepper-logo.png` (opaque background).
- Palette: flickday yellow `#facc15`, LP bell-green `#4ade80`; co-brand fonts Bebas Neue / Anton / Space Mono / JetBrains Mono.

## The operator's grade, measured (2026-07-19)

Derived by diffing 4 published Bell Pepper Open gallery videos (Cloudflare Stream, public site) against their raw originals, matched by luma-structure perceptual hash (hamming 6–23/256): the published look is **per-clip exposure normalization toward ~155 mean luma** (raws 132–172 all land 151–162 — not a fixed lift), a **consistent warm shift** (blue down vs R/G in 3 of 4), and **saturation +0.10–0.16**. Not present: WB creativity, contrast curves. Encoded in `pipeline/deliver_album.py --grade` as `exposure` (per-clip stops, clamped ±0.5, sampled once per clip — no frame-adaptive pumping), `eq=saturation=1.13`, `colortemperature=6900`; per-clip params land in the manifest.

## Known-thin metadata contract

Ingest hardcodes `title=filename`, `video_category='highlights'`, `sport_type='volleyball'`. Fine for v1 (labels as titles); if curated titles/play-tags should reach the gallery, extend the ingest contract or post-insert UPDATE — deferred until the operator wants it.

## Publish-flip gap + ingest facts (mined 2026-07-20 from photography session 7562b1fd)

Verified against the photography repo by the mining agent, not just the transcript:

- **No script writes `gallery_scope` — the publish flip is manual.** Ingest leaves
  `album_settings.visibility='unlisted'`, `gallery_scope=NULL`; the operator published jpo
  by hand: `PATCH /rest/v1/album_settings?album_key=eq.jq1Rp7 {"visibility":"public","gallery_scope":"lpo"}`
  (service-role key from photography/.env.local). letspepper shows an album only when
  `gallery_scope='lpo'`; ninochavez when `visibility='public'`. **Video-only albums have no
  `album_settings` row at all** unless photo ingest or a manual step created one. → film-room's
  Publish chain owns this flip as a first-class step (console-build-plan P2).
- **Album keys are 5–8 alphanumerics, no hyphens** (SmugMug-style base62; `ingest-album.ts:89`
  hard-rejects hyphens). Auto-generated FNV-1a over folder name when omitted — deterministic,
  so photo re-runs resume; checkpoint at `.temp/ingest-<key>.checkpoint.json`.
- **Gallery order is filename-numeric** (`localeCompare(numeric:true)`, `ingest-video-local.ts:106`);
  no `display_order` column. Our `-NN` staging names are the ordering mechanism — keep them.
- **Black-thumbnail problem is solved upstream** (commit `bc874a6`): `scripts/lib/video-thumbnail.ts`
  brightness-picks a frame (fractions .5/.35/.65/.25/.75, sharp, black threshold 25) and
  `ingest-video-local.ts` now calls `fixThumbnail` per upload; backfill script exists
  (`backfill-video-thumbnails.ts`). film-room needs no poster logic for gallery videos.
- **Idempotency confirmed at the source**: video skip on `album_key`+`title`
  (`ingest-video-local.ts:114-116`); photos via deterministic key + checkpoint.
- **Analytics semantics gotcha** (operator hit it as "bugs"): per-album views list is top-20 by
  recency-weighted popularity — fresh albums can be absent; lightbox views now tracked
  (commit `4c64d5b`). Any film-room analytics surface must not inherit the cutoff confusion.
