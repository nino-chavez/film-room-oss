# Output layer — features, requirements, UX

**Draft for iteration** · 2026-07-17 · triggered by
`feedback/archive/2026/07/17/2026-07-17-output-routing.md`
**Document class:** PRD-lite design brief (Stage 7 iterate slice). App shape + promotion-to-full-PRD triggers: `decisions/0003-output-layer-shape.md`.

**Current composition authority (2026-07-27):** Decision
[0045](../../decisions/0045-desktop-deliver-manifest-workspace.md) supersedes
this document's destination-card page composition and build sequence as the
Desktop Deliver UI foundation. Retain its manifest-before-render,
decision-derived routing, immutable-source, renderer, sidecar, caption-draft,
and no-auto-publish requirements where they do not conflict with Decision
0045. Preserve the remainder as product rationale and capability history.

> **2026-09-25:** Decision 0070 makes all analysis-derived mechanisms below historical; current output work uses capture order and the operator-marked moment.

The historical question this answered: a corpus had been analyzed, tagged, and reviewed — what happened to it next? At the time, the only answer was one button that rendered every pick into one long reel. The design below preserves the evidence available then.

## The load-bearing observation: routing is already decided

The operator's own review pass defined the destinations. His reject boilerplate was "we'd keep the clip but it wouldn't be a **highlight post**" — naming one destination and implying others. His rationales tagged `b_roll`, `compilation_cut`, and `unusable` — three more. Nothing needs a second review pass; **routing derives from decisions + tags the substrate already holds.**

**Two-pass revision (2026-07-18, operator-defined the morning after jpo).** The review model is two passes on the append-only substrate: **triage** first — `keep` (usable for anything) vs `reject` (truly unusable, archive only) — then **curate** later, layering `pick` (social highlight) over the keep pool as newer review rows. The reason: the operator's real first need after a shoot is the *breadth* outputs (album + team share) which want every usable clip fast, not the curated few. Consequences: `keep` added to the decision taxonomy (schema migrated, era-aware membership below); D2 gets concrete batch requirements — stabilization, fade in/out, letspepper + flickday brand overlays — which **fires the R7 trigger** (two real brand kits are now required, the seam stops being speculative); D6 added. Membership era rule: events containing any `keep` exclude rejects from the album (new semantics); legacy events keep the old F10 rule because their rejects meant "not a highlight," not "unusable."

| Destination | Membership rule (derived, not re-decided) | Today's count (mens-grass-tournament) |
|---|---|---|
| D1 Highlight posts | decision = pick, event-scoped | 46 |
| D2 Album site (letspepper) | **decided AND not tagged `unusable`**, event-scoped — rejects ride (the album's job is the full record); never-reviewed clips are excluded until decided. Precision added 2026-07-17 (audit F10): the earlier "all clips minus unusable" wording computed 340 on a multi-event corpus by silently counting unreviewed clips as usable | 106 |
| D3 Compilation reels | tag-scoped, **operator-sourced tags only** (audit F29: the detector `rally` tag now carries ~239 unvetted instances — detector tags are excluded from compilation scope by provenance rule): `sky_ball`, `bounce_kill`, `ace_serve`, `rally`, `humor`/`lowlight` | 4/2/7/11/8 |
| D4 Editor handoff | any selection, exported as timeline | on demand |
| D5 Archive only | `unusable` | 7 |
| D6 Raw archive + team share | **full raw dump** (rejects included — archive role), flat, original camera names → `Drive/Photography/lets-pepper/media-<pepper>-<year>-vids/`, shared as one folder link. Precedent: BPO's 113-file folder, 2026-06-09. Per-team subfolders deferred until a team asks (match marks make them derivable). Revised 2026-07-19 from keeps-only | per event |

A clip belongs to several destinations at once (a pick is also an album clip and maybe a compilation member). That's DP-4 working as designed: one substrate, many renderers.

## Requirements

- **R1 — No second review.** Routing is computed from existing decisions + tags. The operator adjusts membership by exception (kick a clip out of a compilation), never by re-deciding the corpus.
- **R2 — Every destination is a renderer** (DP-4). The substrate and raw files are never modified; each destination has its own render/export shape. Raw files stay where ingest put them (DP-1 ownership).
- **R3 — Manifest before render** (DP-3: queue, not verdicts — applied to output). Each destination shows *what it would produce* ("46 posts · 4-clip sky-ball comp · 106 album clips") and the operator confirms or trims the manifest before any encode or export runs. No surprise 18.5-minute renders.
- **R4 — Per-destination window rules.** Highlight posts and compilations use the measured moment window (apex −2s → play-end +2.5s, celebration-extended); album clips export full-length (the album's job is completeness, not punch); editor handoff exports both (clip + markers).
  - *Note added 2026-07-21, corrected 2026-07-22 (measured on jpo, n=138): the renderer
    implements this rule defensibly; the **export** of it does not, and the two disagree.*
    "Apex" is not a single moment — 136 of 138 clips carry multiple candidates (median 8, max
    23) and the detector scores none of them. `render_reel` (pipeline/filmroom.py) resolves
    that itself: it anchors on the **last** candidate at or before `play_end` and clamps both
    ends to the clip (`max(start, anchor−2)`, `min(end, …+2.5)`). That is a principled choice
    — the last candidate sits a median 0.6s before `play_end`, i.e. on the decisive beat,
    where the first sits 4.6s before it, early in the rally. So R4 is *not* arbitrary as
    rendered, and exp2's ranking is a refinement of it, not a prerequisite.
  - The F10 export publishes a different convention: `apex_s` / `moment_time` is the first
    candidate **by insertion id** (the exporter also orders by `id`, the renderer by
    `start_s`), unclamped. Applied literally by a downstream consumer, that yields a window
    start *before the clip begins* on 72 of 138 clips — the median first candidate is 1.90s
    against a 2.0s lead-in — where the renderer's rule does so on 14, all of which it then
    clamps away. Independently of apex, `play_end + 2.5` overruns the file end on 50 of 138
    (median 0.95s, max 2.40s); the renderer clamps that too, the export does not say so.
  - **Closed 2026-07-22 (contract v1.2).** The open question was whether the CSV's adopted
    `moment_time` could move, or whether the letspepper mapper depended on first-candidate.
    Reading `clip-plan-core.mjs` settled it: the mapper validates `clip_in < moment_time <
    clip_out` as a hard error and tells the editor to "place the stamp on the first clean
    frame after" the moment — it wants the decisive beat and nothing wanted first-candidate,
    which was in fact producing 8 rows it rejects. So both callers now share
    `filmroom.resolve_window`; the export publishes the anchor and the clamped window
    (`window_start_s` / `window_end_s`) and 0 of 138 rows violate the mapper. The full
    `apex_candidates_s` list still ships, because the anchor remains a principled convention
    rather than a ranked verdict — that part is still exp2's to settle.
- **R5 — Provenance sidecars on every artifact** (the render-reel pattern on disk — `data/renders/reel.json` carries clips/windows/settings/substrate version; note added 2026-07-17 per audit F26: the status API currently strips the sidecar, so "already" holds for the disk artifact only — API pass-through lands with the Deliver slice): which clips, which windows, which settings, which substrate version.
- **R6 — Copy is a renderer** (research P-9). Captions/hashtags per platform are generated from event metadata: tags, event, teams-when-resolved. Evidence this is in the VLM's proven lane: Exp 4 showed the VLM reads clip-level *state* reliably (pass_set_kill 37/41) even though it can't *rank* — describing a clip for a caption is a state task, not a ranking task. Drafts only; the operator edits before anything ships (DP-3, DP-5).
- **R8 — Grading is a three-mode ladder; the in-app light-edit module is the primary input** (operator, 2026-07-19, revised same day under U7 — the one-stop-shop correction). Modes per event: **none** (as-shot) · **auto** (the derived look: per-clip exposure normalize + fixed warm/sat — today's `--grade`) · **reference** (grade-by-example). Reference's default input is **in-app**: pick 2–3 reference clips, four sliders (exposure / warmth / saturation / contrast — the operator's BPO-measured gesture inventory, nothing speculative), live preview via CSS filters on the playing clip, ffmpeg-rendered true frame on pause, "apply to event" runs the batch. Alternate input: hand-graded exports dropped in `data/deliver/<event>/grade-ref/`, fitted by measurement (grade_probe generalized) — for when the operator is already in an edit. Contact-sheet approval gates every graded batch; fitted params land in the manifest. The gesture inventory grows per U7 (by observed use, a session away), not by matching Premiere's feature list.
- **R7 — Brand templating is a named seam, deferred** (research P-10). Every renderer takes a `template` parameter that currently has one value ("plain"). The brand-kit editor is a later slice gated on the first real client deliverable — not built speculatively.

## UX — the Deliver surface

One new tab next to the two queues: **Deliver**. The review queue stays the deciding surface; Deliver is the routing surface. It shows destination cards, each with a live-derived manifest:

```
[ Highlight posts ]    [ Compilations ]        [ Album export ]      [ Editor handoff ]
46 picks · windowed    sky_ball (4)            106 clips, full       FCPXML/EDL
9:16 · 4x slow-mo      bounce_kill (2)         grouped by event      picks + tags as
caption drafts: 0/46   ace_serve (7)           → export manifest     markers
[ preview manifest ]   rally (11) humor (8)    [ preview manifest ]  [ export ]
[ render all ]         [ render selected ]
```

Per card: manifest preview (clip list with thumbnails, est. duration, est. size) → confirm → render/export with progress → artifact list with view links + sidecars. The existing render strip in the reel queue becomes a shortcut into the Highlight-posts card.

Interaction grammar stays the queue's: nothing auto-publishes, everything previews, every artifact traces back. Design bar per the audience rule: the Deliver *tool* is operator-only (working bar); the *artifacts it emits* face letspepper followers and clients (those clear the flagship bar — which is why captions and brand templating are requirements, not nice-to-haves).

## Explicitly not building

- **Auto-publish to platforms.** The operator posts; the tool prepares. **Re-scoped 2026-07-20 from an assumption to a decision** (`research/platform-publishing/api-feasibility.md`, primary-source API research): this is "not yet" on Instagram and Facebook Page Reels (reachable pending a half-day test of whether Meta Standard Access covers a client's account) and on YouTube Shorts (reachable after a compliance audit with no published SLA). It is **permanently blocked on TikTok public posting** for a tool like ours — the audit that unlocks public posts requires a client "intended for a wide audience, not limited to internal groups/private use," and a single-club tool is private use by TikTok's own definition; the honest TikTok path is draft-to-inbox with a human tap. Note the reinforcement: YouTube and TikTok policies both *require* express per-item consent and final user control, so the review-then-approve loop is the compliance mechanism on three of four platforms, not an obstacle to automation.
- **Re-ranking or "smart ordering" inside destinations.** The ranker is a proven coin flip (AUC 0.546/0.552); order within a reel is operator-arrangeable (drag in manifest), machine-suggested at best.
- **A public gallery surface.** The letspepper site already exists as the audience surface; film-room exports *to* it rather than becoming it. (Counter-evidence would be the album export proving too lossy — then revisit.)
- **Brand-kit editor** (R7 — seam only).

## Build sequence (each slice ships alone)

1. **S1 — Scoped renders**: `render-reel --tag <tag> --top N --picks-only` + manifest print. Unlocks D3 today; smallest slice; the 18.5-minute-render feedback is directly fixed by the manifest step.
2. **S2 — Deliver tab** with live manifest cards for D1/D3 (render) and D5 (visibility).
3. **S3 — Album export (D2)**: manifest → files + JSON index. *Blocked on one operator input: what does the letspepper album site ingest today (folder of files? JSON? SmugMug-style upload?).*
4. ~~**S4 — Caption drafts (D1)**~~ — **SHIPPED 2026-07-20** as `pipeline/captions.py` + the Handoff caption section. Platform targets were named by the club conversation: instagram, tiktok, youtube_short, x, with the shape as data so a channel is a dict entry. Drafts compose only from substrate facts — hooks from operator-confirmed tags, context from event/venue/resolved teams — and never from detector guesses, which surface as unconfirmed hints instead. No VLM state description was needed; the tag vocabulary already carries the play shape. Club branding is `config/club-profile.json`, not code.
5. **S5 — Editor handoff (D4)**: FCPXML/EDL renderer with tags as markers (Wideframe/Jumper pattern — the third portability seam from the gap sweep).
6. **S6 — Team raw share (D6)** (added 2026-07-18): upload kept raw originals to Google Drive, one folder per event. *Blocked on: Drive destination (folder/account) + auth choice (rclone vs API).*

S3 is re-scoped by the two-pass revision: the album render is now a batch chain — stabilize (ffmpeg vidstab) → fade in/out → brand overlay (letspepper + flickday kits via the R7 template seam) → album upload. Still blocked on the album ingestion shape; overlay assets are being inventoried from the letspepper/flickdaymedia repos.

## Open operator inputs

1. ~~Album-site ingestion shape (blocks S3)~~ — **answered 2026-07-18** by workspace scout: `research/current-state/album-ingestion-and-brand-assets.md`. `pipeline/deliver_album.py` renders the directory; upload + `album_settings` INSERT stay in the operator's credential context.
2. ~~Platform targets + caption voice constraints (blocked S4)~~ — **answered 2026-07-20** by the club conversation and `research/platform-publishing/api-feasibility.md`. Targets: IG, TikTok, YT Shorts, X. Voice note that survives: club captions are the *club's* voice, not Nino's, so the Signal Dispatch guide deliberately does not govern them — it governs copy carrying his byline.
3. Compilation pacing taste: straight cuts at 4x, or mixed-speed? (S1 ships with the current 4x rule; flag if wrong.)
