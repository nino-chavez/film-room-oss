# ADR-0002 — Photography repo as internal reference: four adoptions, one deliberate divergence

**Date:** 2026-07-16 · **Status:** accepted · **Context:** Stage 3 substrate built same day; operator asked whether `~/Workspace/dev/apps/photography`'s ingest/tagging pipeline informs it. It does — that repo solved adjacent problems a rebuild ago and wrote down why (its `blueprint/decisions/0002-know-vs-infer-domain-model.md`, `0003-product-model-find-my-photos.md`).

## In plain words

**We borrowed from the photography tool: four ideas, one change**

We reused four ideas from the photography tool: the software spots a player, then a person confirms who it is; one shared list of names, checked for drift; skip duplicate files by their content; and tag each result with the version that made it. We did one thing differently: a person reviews every clip. Their tool is about finding things; this one is about picking the best clips.

## Adopted into `pipeline/`

1. **Two-layer identity (sightings → human resolution).** Detectors write `team_sightings` (color, verbatim jersey text, confidence, provenance) freely; only the operator resolves a sighting to a `teams` row. The photography rule transfers verbatim: *the AI never creates a team or names a player — naming is human.* Corollary carried with it: subjects are frequently minors; if player naming ever lands here, it arrives consent-gated the way photography's `players`/`player_consent` tables are (fail-closed).
2. **Controlled taxonomy, single source, drift-checked.** `pipeline/taxonomy.py` owns every enum-like vocabulary (queues, decisions, event types, clip origins); `filmroom.py init` hard-fails if `schema.sql`'s CHECK lists drift. Photography's version of this bug: the vision prompt knew 9 sports while the data had 13, because the same list lived in three hand-maintained places. The action-tag vocabulary is deliberately EMPTY until the tagging experiment posts accuracy numbers.
3. **Content-hash identity.** `sources.content_hash` (SHA-256, UNIQUE) — re-importing identical footage under a different filename dedupes at ingest. Photography's dedup is filename-derived only; its own ADR lists `UNIQUE(content_hash)` as a locked contract that was never implemented. At 40 GB/hr of continuous footage, retrofitting identity is the expensive path.
4. **Versioned extraction provenance.** Feature/event provenance is `"<script>@<version>"` (`taxonomy.EXTRACTION_VERSION`), mirroring photography's `extraction_version='ingest-v2:<model>'`. Bumping the version on semantic change is what makes selective re-processing possible instead of full re-ingest.

Also noted as already-aligned (no change needed): shoot-level facts are source-authoritative and clips inherit them (photography's KNOW-vs-INFER tiering — its per-photo `sport_type` produced 41 conflicts before being made album-authoritative); ingest is idempotent and checkpoint-free at this scale.

## Deliberate divergence — per-clip operator review

**Canonical (internal):** photography *dropped* all per-photo keeper/pick/rating flags (its two-bucket migration) — curation there is AI quality scores driving automatic collections, with the only human decision at album-publish level.

**Why not canonical here:** the product models are opposite. Photography's audit concluded its job is *findability* ("find my photos"), so editorial flags were dead weight. Film-room's job IS the editorial pick — the operator's eye is the objective function (DP-3), and that is measured, not aesthetic preference: no automated ranker has exceeded weak directional agreement with the operator's picks (Exp 2 series, best ~2/3 with tie-luck; measured CV #6/#8/#13). The `reviews` table (append-only decisions + rationales) is therefore the core asset, not clutter.

## Finding flowing the other direction

Photography's `quality_score` (four AI-emitted sub-scores from `gemini-2.5-flash-lite`) drives hero images and collections **unattended**. Film-room just measured that VLM-emitted aesthetic scores match this same operator's eye 0/3 (Exp 2c/Leg D). Photography's keeper score has never been validated against the operator's actual picks — flagged as a known risk in that repo's terms, detected from this one.
