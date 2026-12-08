# Let's Pepper workflow encounter — Jalapeño Open, 2026-07-18

What this is: a read of what a real solo/small-team media operator actually did to turn
138 raw camera clips into a publishable, rights-checked Reel queue for one event (Jalapeño
Open, July 18, 2026, Nature Meadows Park, Aurora IL — 19.58 GiB, Sony ILCE-7M5, 7 capture
blocks, 9:22 AM–3:45 PM). It exists to compare against film-room's current scope, not to
recommend building any of it inside film-room.

All file paths below are under `/Users/operator/Workspace/dev/apps/letspepper/` unless noted.
Everything marked "verified" was opened and read in this session (2026-07-21).

## 1. The workflow, in order, with the artifact each step produced

1. **Card ingest / archival** — 138 source MP4s land in a read-only master directory
   (`/Users/operator/Workspace/create/import/video/jpo`, external to the repo). No step in this
   corpus modifies the originals. *(verified: `creative/editor-kits/capcut/jpo-review/README.md`)*

2. **Deterministic inventory build** — `node scripts/media-kit/build-jpo-review.mjs --source
   <jpo-dir>` reads each MP4's Sony XML sidecar and produces `inventory.json` /
   `inventory.csv` (per-clip capture time, duration, resolution, rotation flag, fps, codec,
   camera, lens, shoot block) plus three representative thumbnail frames per clip and
   contact sheets (midpoint + three-frame filmstrip) covering the whole library in capture
   order. *(verified: `creative/editor-kits/capcut/jpo-review/README.md`,
   `inventory.csv` header)*

3. **First-pass visual triage (the JPO Footage Desk, browser tool)** — a local page at
   `creative/editor-kits/capcut/jpo-review/` lets the operator page through thumbnails,
   play source MP4s (via a one-time local folder handle, never uploaded), and assign an
   editable A/B/pass rating plus a `contentType` and a free-text `keepReason` per clip. This
   is explicitly a **visual/editorial** judgment, not a match-fact judgment — it does not
   touch team, score, round, or rights. Decisions persist in browser storage; the operator
   must export review JSON periodically or lose them on a browser-data clear. Output:
   `review-seed.json`. *(verified: `jpo-review/README.md`, `review-seed.json` header)*

4. **Dense storyboards for high-potential candidates** — for a shortlist, `node
   scripts/media-kit/build-jpo-storyboards.mjs --clips C2260,C2285,...` builds denser
   12-frame review sheets in `storyboards/`, used to firm up the A-selections before they
   go further. *(verified: `jpo-review/README.md`)*

5. **Editorial starters written by hand** — `EDITORIAL-STARTERS.md` is a human-authored
   first-pass edit map layered on top of the 138-clip review: role groupings ("Fast action
   open", "Full-rally anchor", "Defensive hero", "Serve transition", "Net action",
   "Character / breath", "Reaction / close"), a "B selections" support list, a "Clear
   passes" reject list with named reasons, and five fully-scripted example edits (shot
   order, speed-ramp cues, where NOT to stamp a graphic). It explicitly states the other
   104 of 138 clips are "intentionally unreviewed rather than silently rejected" — the
   triage is deliberately partial, and team-coverage balance still needs a separate manual
   check before final selection. *(verified: `EDITORIAL-STARTERS.md`)*

6. **Match-fact enrichment (prefilled skeleton)** — `jpo-clip-map.csv`, one row per source
   clip, prefilled only with known/derivable event metadata (event, date, footage credit,
   capture timestamp, source duration) and blank match-fact columns (team_a/b, players,
   court, round, play_type, outcome, score, clip in/out points, rights_status="unknown",
   copy_status="draft"). This is the handoff artifact from bulk review to per-clip editorial
   work. *(verified: `jpo-clip-map.csv` header + rows)*

7. **Per-clip verified edit planning (the Clip Desk, browser tool)** — a second local page
   at `creative/editor-kits/capcut/clip-mapper/` previews the actual video, walks the
   operator through four labeled question groups — "Which clip is this?" (identify),
   "What happened?" (moment), "Where does the edit land?" (in/out points, ball
   visibility/tone), "Can this be published?" (footage credit, editor credit, rights,
   copy status, notes) — and produces a recommended edit plan plus an approved caption
   draft. It writes a searchable clip map and JSON edit plans; it does not upload video or
   publish anything. *(verified: `clip-mapper/index.html` field labels,
   `capcut/README.md`)*

8. **Batch edit-plan / queue-draft generation (deterministic)** — `node
   scripts/media-kit/build-edit-plan.mjs --input <filled clip-map.csv> --output
   edit-plans.json [--queue-output queue-draft.json]` re-runs the same completeness/rights
   rules programmatically over a saved CSV and emits a "ready" queue draft containing only
   clips whose match context, score, footage credit, permission, and copy review are all
   recorded. *(verified: `capcut/README.md`, `build-edit-plan.mjs` lines 23–84,
   `clip-plan-core.mjs` lines 303–337: required fields = clip_id, file, event, event_date,
   team_a, team_b, court, round, play_type, outcome, score, footage_credit, rights_status,
   copy_status; `copy_status` must literally equal `approved`)*

9. **Manual CapCut edit** — the human edits in CapCut using the recommended track stack
   (moment stamp/mascot sting → lower third → optional ball tracker → persistent corner bug
   → footage credit → color grade → source), placing overlays only on cuts/dead
   ball/reactions, never over a live touch. Uses the JPO 9:16 placement system (ball
   corridor, safe zones for Reels UI) as guardrails. *(verified: `capcut/README.md`
   "Recommended track stack" and "9:16 placement system")*

10. **Deterministic pre-publish gate (`preflight.mjs`)** — before anything is treated as
    ready to ship, `node scripts/media-kit/preflight.mjs` runs the copy lint, a clip-planner
    self-test, checks the Clip Desk's four required files exist, and validates static PNG
    assets and mascot alpha-anchor derivatives against dimension/alpha/WebP requirements.
    *(verified: `preflight.mjs` lines 1–52)*

11. **Manual export check** — a written checklist the operator runs by eye before export:
    watch once muted (every graphic legible without sound), watch once at arm's length
    (headline readable), confirm no tracker covers a face or the contact point, confirm the
    losing player isn't framed as the joke, confirm event/date/URL/score/credit against the
    verified event record, remove the safe-zone guide layer. *(verified: `capcut/README.md`
    "Export check")*

12. **Scheduled publish, gated separately** — finished Reels get appended to a per-event
    JSON queue file under `scripts/social-publish/queue/` with a `scheduledAt` timestamp and
    `status: pending`; a separate publisher flips them to `posted` (or records an `error`,
    as with one accidental-duplicate delete-and-log in `adhoc.json`). This queue step is
    outside the four files named in the task brief but sits at the very end of the same
    pipeline — see §3. *(verified: `scripts/social-publish/queue/*.json`, read this
    session; not covered by CLAUDE.md or the task's named-file list, flagging as
    supplementary)*

## 2. The gates, and what each actually checks

| Gate | Mechanism | What it actually checks | What it does NOT check |
|---|---|---|---|
| **Copy gate** | `scripts/media-kit/lint-copy.mjs`, run standalone or inside `preflight.mjs` | Every entry in `creative/copy/approved-copy.json` has `status: approved` and a non-empty label; scans `src/`, `scripts/`, `creative/config/` (and, separately, the publish queue JSON files) for ~15 hard-blocked phrases (e.g. "link in bio" baked into evergreen art, "absolute cinema", "main character") via regex; flags repeated `!!` as a warning, not an error. *(verified: `lint-copy.mjs` lines 1–80)* | Tone, accuracy of claims about the play (e.g. calling something a "block" that wasn't verified), whether a caption is boring/generic — those are human judgment calls documented in `COPY-AUDIT.md`, not linted. |
| **Clip-plan readiness gate** | `clip-plan-core.mjs` `ready` flag, exercised by both the Clip Desk UI and `build-edit-plan.mjs` | 14 required fields present and non-placeholder (clip_id, file, event, event_date, team_a, team_b, court, round, play_type, outcome, score, footage_credit, rights_status, copy_status); score must contain two numbers separated by non-digits; `copy_status` must equal `approved` exactly. *(verified: `clip-plan-core.mjs` lines 303–337)* | Whether the score/teams/round are actually *correct* — only that the fields are filled and not a placeholder string. Garbage-in passes if it's non-placeholder text. |
| **Preflight (asset) gate** | `scripts/media-kit/preflight.mjs` | Copy gate passes; clip-planner self-test passes; Clip Desk's 4 required files exist on disk; every asset in `manifest-static.json` is a real PNG matching declared width/height/alpha; all 8 mascot alpha anchors exist, are ≥1000px, have alpha mean between .08–.55, and have both 1024px/256px WebP derivatives. *(verified: `preflight.mjs` lines 1–52)* | Whether the mascot placement is tasteful, whether the anchor art itself looks right — pure mechanical file/geometry validation. |
| **Rights/credits (manual, not scripted)** | Operator judgment during Clip Desk fill-in + export checklist | Footage credit is `FOOTAGE · FLICKDAY MEDIA` only when Flickday actually supplied the clip, otherwise the real creator's handle; no cropping/stylizing a partner logo without permission; `rights_status` field exists but its correctness is asserted by the human, not derived. *(verified: `capcut/README.md` "Copy and credits", `clip-plan-core.mjs` required-field list includes `rights_status` but only checks non-placeholder, not truth)* | There is no automated rights verification anywhere in this corpus — the gate is a required *field*, not a required *proof*. |
| **Mascot/graphics placement (manual, not scripted)** | Operator judgment against the 9:16 placement system and track-stack ordering documented in `capcut/README.md` | Ball corridor and safe zones stay clear; overlays enter on cuts/dead-ball/reactions, never over a live touch; corner bug fades to 18–28% opacity after intro. *(verified: `capcut/README.md`)* | Nothing enforces this in code — it's a documented convention the human applies by eye, checked again at export time ("watch once at arm's length"). |
| **Publish-queue gate (deterministic, but binary — see §3)** | A JSON `status` field per queue item, flipped by a separate publisher script | Item has `status: pending` and a `scheduledAt`. *(verified: `scripts/social-publish/queue/bell-pepper-2026.json` schema)* | Whether the item is *still worth posting* by the time its schedule passes — see §3, this is the central "gates measure compliance, not worth" finding. |

## 3. Labor sinks and redos

**138-clip triage vs. film-room's existing substrate.** The JPO Footage Desk (`jpo-review/`)
independently reimplements a keyed structure that looks like film-room's review substrate:
per-clip `rating` (A/B/pass — film-room's keep/pick vocabulary), `contentType`, and a
`keepReason` free-text rationale, persisted first in browser storage and only durable once
exported to JSON. It was built as a standalone browser tool for one event's 138 clips rather
than routed through film-room's SQLite-backed review flow, even though film-room's stated
job (J2 review: keeps/picks with recorded rationales) is the same job. That is a real,
encountered duplicate build of the same capability, done because the event needed it now and
film-room's pipeline wasn't the tool reached for. *(verified: `review-seed.json` schema
matches `rating`/`contentType`/`keepReason`/`suggestedRole` per clip; cross-referenced against
the JTBD list supplied in this task's product-context block, not independently re-verified
against film-room's schema in this session)*

Only 34 of 138 clips got an individual editorial decision at all (15 rated A, 10 rated B, 9
passed — `review-seed.json`); of those, the 25 A+B selections are the ones named in
`EDITORIAL-STARTERS.md`. The remaining 104 are explicitly logged as "intentionally unreviewed,"
with a stated follow-up risk that team-coverage balance still needs manual checking before
final selection — i.e., the triage pass optimized for finding *some* good material fast, not
for completeness, and left a known gap for a human to close later.

**The 74-past-due-reel queue.** `scripts/social-publish/queue/bell-pepper-2026.json` holds 82
items; 74 are `status: pending`, `media_type: REELS`, every one with a `scheduledAt`
timestamp already in the past relative to today (2026-07-21) — verified by loading all 6
queue files and computing `scheduledAt < now` per pending item in this session (bell-pepper-2026:
74/74 pending items past-due; flickday-grass-drip: 4/4 past-due; jpo-teams: 7 pending, none
past-due yet; adhoc/jalapeno-reminder/raiders-flickday-test: 0 pending). These 74 items *pass*
every mechanical gate in §2 — they have a real video URL, an approved-format caption, correct
hashtag count, no blocked phrases — but nobody has judged whether they are still worth posting
months after the event they document. This is the corpus's clearest instance of "gates measure
compliance, not worth" — but not for lack of staleness detection: the copy-lint report
(`copy-lint.json`) does mechanically warn "74 pending item(s) with a past schedule time," so the
`status`/timestamp gate and that lint warning both *notice* the staleness. What's absent is the
worth-judgment on top of it — keep/retire/rework — the actual question the operator needs
answered: *should this still go out?*
*(verified in-session: computed from the queue JSON files themselves, not from any doc that
asserts the count; this item sits outside the four files named in the task brief, flagged as
supplementary because it directly answers the "past-due-reel queue judgment" the task asked
for)*

**Rebuild cost.** Storyboards and thumbnails are cached and reused unless `--force-thumbnails`
is passed, and `--inventory-only` skips thumbnail regeneration — a direct acknowledgment that
regenerating review derivatives for 138 clips is expensive enough to guard against accidental
re-runs. *(verified: `jpo-review/README.md` "Rebuild the inventory")*

## 4. Vocabulary the workflow invented

- **`suggestedRole`** — a per-clip editorial slot name distinct from `contentType`. Partial
  list, not the full vocabulary (15 distinct values recorded in the file, including unset):
  `fast-open`, `support`, `hero-rally`, `character-beat`, `long-rally`, `hero-save`,
  `transition-hit`, `serve-build` — plus at least `texture`, `hero-net`, `hero-hit`,
  `anchor-rally`, `reaction-payoff`, `closer`, not enumerated above. Answers "where in an edit
  does this clip go," not "what is this clip." *(verified: `review-seed.json`)*
- **`contentType`** — a visual/action category independent of role: `net-play`,
  `full-rally`, `player-cutaway`, `defense`, `serve`. *(verified: `review-seed.json`)*
- **A/B/pass rating** — explicitly scoped as "editorial usefulness only," with an explicit
  disclaimer that it does not identify teams, players, score, round, outcome, or permissions
  — a clean separation of visual judgment from match-fact judgment that maps directly onto
  film-room's ADR-0002 constraint (detectors never identify players). *(verified:
  `EDITORIAL-STARTERS.md` opening paragraph)*
- **Capture blocks** — the 7 discrete recording sessions spanning 9:22 AM–3:45 PM, tracked
  per-clip as `shootBlock` in the inventory; a scheduling/continuity unit, not an editorial
  one. *(verified: `jpo-review/README.md` "Technical read", `inventory.csv` `shootBlock`
  column)*
- **"Ready"** — a derived boolean on a clip-plan record (all 14 required fields non-placeholder
  + `copy_status === 'approved'`), the actual gate value that decides Clip Desk → queue-draft
  inclusion. *(verified: `clip-plan-core.mjs` line 337)*
- **Queue draft vs. queue** — `build-edit-plan.mjs --queue-output` produces a *draft* of ready
  clips; the real publish queue (`scripts/social-publish/queue/*.json`) is a separate,
  hand-maintained structure the draft presumably feeds, though no script in the four named
  paths writes directly into `scripts/social-publish/queue/`. *(verified: `build-edit-plan.mjs`
  lines 74–84; the connection from queue-draft to the actual publish queue was not traced
  further in this session — flagged as an open question)*

## 5. What the operator judged by hand, with no tool coverage

- **Whether a clip is actually worth including** beyond the "ready" mechanical gate — the
  104-of-138 unreviewed clips and the explicit note that team-coverage balance needs a manual
  check before final selection (§3).
- **Whether a past-due queued Reel is still worth posting** — no gate asks this; 74 items sit
  fully gate-passed and unjudged (§3).
- **Truth of rights/credit fields** — `rights_status` and `footage_credit` are required
  *present* by the clip-plan gate but never verified *correct* by any script; the operator
  attests it by filling the field.
- **Tone and accuracy of language the copy lint can't catch** — the copy audit
  (`copy/COPY-AUDIT.md`) blocks or revises phrases like "built for the queens of the court,"
  "Unhinged energy," "Menace to society," and "Jump serve at 110% — it's all or nothing" for
  reasons the lint's regex list doesn't encode (patronizing framing, mental-health-coded
  slang, rewarding playing through injury/ignoring physical limits) — these are editorial/
  values judgments made once and then hard-coded into the blocked-phrase list, not derived
  from any rule.
- **Whether a play claim is verified before it's stamped** — `EDITORIAL-STARTERS.md`
  repeatedly instructs "Do not stamp 'ace' unless the full outcome is watched and verified"
  and "Do not call a clip a block, kill, or stuff until the touch and outcome are confirmed in
  playback" — a per-clip factual-accuracy check that exists only as prose instruction to the
  human editor, with no mechanical enforcement.
- **Graphic placement relative to the live action** — the 9:16 placement system and "do not
  place a large mascot over a live touch" rule are conventions applied by eye during editing
  and re-checked once at export ("watch once at arm's length"); nothing renders or measures
  overlay position against the ball corridor automatically.
- **Which of the current graphic assets are actually strong enough to use as-is** — the "How
  the current JPO graphics fit" section of `EDITORIAL-STARTERS.md` is a hand-written critique
  of existing assets (e.g., "A full-screen logo card is not the strongest first frame") that
  directly informs a prioritized backlog of new asset needs — an encountered gap surfaced by
  using the assets on a real event, not from any spec.

## Notes on scope and confidence

- Item 3's 74-past-due figure and the publish-queue mechanics come from
  `scripts/social-publish/queue/`, which is outside the four file paths the task named. It was
  pulled in because it's the direct, verifiable source of the "74 past-due reels" judgment
  the task asked me to extract — I computed the count myself against today's date rather than
  taking any doc's word for it.
- I did not open `scripts/media-kit/build-edit-plan.mjs` end-to-end or trace how (or whether)
  a queue-draft JSON actually becomes an entry in `scripts/social-publish/queue/*.json`; that
  linkage is inferred from naming, not confirmed.
- Film-room's own review-substrate schema was not opened in this session; the "138-clip
  duplicate review" comparison in §3 rests on the JTBD description supplied in the task
  prompt, not on a direct read of film-room's SQLite schema.
