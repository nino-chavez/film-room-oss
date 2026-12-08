# Console build plan — north star → shipped

**2026-07-19** · Solution-architecture doc · executes `tool-ux-design.md § North star` under the method chain (mock → operator pass → slices). Reconciles the existing T/S numbering into phases; T1/T2 are shipped and stay. Ground rule unchanged: **the CLI stages remain the substrate of truth** — every phase wires proven scripts to surfaces, so a real event never blocks on app work.

> **2026-09-25:** Decision 0070 retired this plan's analysis, segmentation, detector, ranker, and apex-marker mechanisms; they remain historical implementation evidence.

## Phase 0 — North-star mock + operator pass *(method gate; ~half session)*

Revise `pipeline/mock.html` to the console IA: pipeline page bar (Ingest · Review · Publish · Handoff, Library persistent, activity rail), Publish as chain-of-stage-cards with manifest-confirm and the release-gate checklist, Handoff grids, grade-module sliders (static), Ingest form. Read-only against live APIs, PROPOSED tags on everything new.

**Operator pass adjudicates**: page order; Jobs demotion timing; F22 revisit (QA under Review as third mode vs Jobs); grade-module placement; `/classic` retirement.
**Exit**: pass survives with no blocking markup. Nothing below starts on a surface the pass rejected.

**ADJUDICATED 2026-07-20 — pass survived, defaults on all five** (operator: "mock looks right. proceed with defaults"): (1) page order as shown — Ingest → Review → Publish → Handoff, Library set apart; (2) Jobs demotes to the activity rail — rail ships live with P1, page removal lands at P6; (3) Segmentation QA stays a rail row until the job system, revisit as third Review mode after; (4) grade module lives in the Publish render stage; (5) `/classic` retires at P6 after one more full event with no fallback use.

## Phase 1 — Job system (T3/S2, the keystone; ~1–2 sessions)

- `jobs` table + runner in the server: job types = the six proven scripts (`analyze`, `deliver_album`, `drive_copy`, `gallery_ingest`, `workbench`, `clean_local`), each a subprocess with parsed progress.
- Precondition framework per type (Drive-app-running for `drive_copy`/`clean_local`; ffmpeg filters present; collision guard surfaced, not just thrown).
- Progress endpoint (SSE or 2s poll) + **activity rail** in app.html (strip → expandable queue drawer).
- **Acceptance**: launch analyze on a scratch event from the UI, watch stages, cancel mid-run, rerun resumes. U5 holds: no invisible work, no fabricated state.

**LANDED 2026-07-20** — `pipeline/jobs.py` (runner: process-group subprocesses, jobs table as state of record, orphan-marking on server start, `partial` as a first-class outcome per the jpo uplink incident) + `pipeline/drive_copy.py` (the sixth stage, previously ad hoc) + `/api/jobs` endpoints + the activity rail in app.html (strip → drawer with cancel/rerun/log; dev-grade analyze launcher until P4). Acceptance ran scratch-first on a second server + fresh DB: UI launch → stages observed → drawer cancel mid-features (0 orphaned processes) → rerun resumed past proxies, done in 31 s, clips in queue. Also verified live: precondition 409s (bad dir, GPU-exclusive), runtime failures land as failed rows with logs, same-dir re-analyze under a different event name is a safe no-op (sources are path-keyed; the label guard protects new-path collisions).

## Phase 2 — Publish page (~1–2 sessions; needs P1)

- Deliver → Publish: each stage card fires its job type; **"Publish event"** runs the supervised sequence (graded render → Drive copy → gallery ingest → workbench → disk release), manifest-before-commit at every stage, skippable per stage.
- Release gates as a literal checklist (raws-in-cloud ✓ / stream-map ✓ / Drive app ✓), execute dead until green.
- **S1 scoped renders** land here: renders are event-scoped everywhere; the render button stops meaning "all events."
- **Album publish flip is a chain stage** (mined 2026-07-20, photography session 7562b1fd): no photography script writes `gallery_scope` — jpo went public via a hand-typed REST PATCH (`visibility='public'` + `gallery_scope='lpo'` on `album_settings`), and video-only albums have no settings row at all. The gallery-upload stage grows a "publish album" step that owns the flip (small script in the photography repo beside `ingest-video-local.ts`, invoked as a job — same credential boundary). Related facts now in `research/current-state/album-ingestion-and-brand-assets.md`: album keys 5–8 alphanumerics no hyphens; gallery order = filename-numeric (our `-NN` staging names are the ordering mechanism); black thumbnails solved upstream at ingest.
- Artifacts list + stream-map row naming its consumer (letspepper drip seam).
- **Manifest drift surfaced per stage** (from the C2364 incident): each stage card diffs current membership vs its last-run manifest and shows "N decisions newer than last render" instead of silently agreeing.
- **Chain serializes Drive copy and gallery upload** (jpo uplink contention: 37 fetch-failures when both ran).
- **Acceptance**: a full jpo-shaped publish run from the UI against a scratch DB + scratch dirs.

**LANDED 2026-07-20** — Deliver became Publish: five stage cards + scoped highlight-reel card, every button a job launch, inputs prefilled from the last run's args (the jobs table doubles as per-event publish config). New: `photography/scripts/publish-album.ts` owns the visibility+scope flip (dry-run verified against live jq1Rp7 row, uncommitted in that repo); `album_publish` + `render_reel` job types; `drive_copy` derives its file list from `sources.path` (the DB knows where raws live — the convention path broke on the scratch rig); relative job args resolve against repo ROOT, never server cwd (bug caught by acceptance); transfers serialize via precondition; drift line live ("N decisions newer than the last render"); release button enables only after a green clean_local dry-run this session. S1: `render-reel --event` + no all-events option anywhere. Acceptance ran scratch-first on port 8766: analyze → triage → stage-1 render (2 graded files staged) → DB-derived Drive copy to a scratch mount → gallery dry-run ("would upload" both) + flip dry-run → workbench → failed gate check rendered ✗✗ with release locked → drift warning fired after a post-render decision. External writes exercised only via dry-run forms; UI validation blocks malformed album keys client-side. Smoke 7/7.

## Phase 3 — Light-edit module (R8; ~1 session; needs P1 for batch-as-job)

- Reference-clip picker (2–3 from keeps), four sliders (exposure/warmth/saturation/contrast — the measured gesture inventory), live preview via CSS filters, ffmpeg truth-frame endpoint on pause, in-UI before/after contact sheet, "apply to event" → graded batch job with fitted params in the manifest. Alternate input (`grade-ref/` fitted exports) kept.
- **Acceptance**: grade an event end to end without leaving the app; truth frames match batch output.

**LANDED 2026-07-20** — grade module lives in the Publish render card (P0 adjudication): none · auto · reference toggle; reference mode = ref-clip strip (first 8 members), four sliders, CSS-approximate live preview (brightness 2^stops · saturate · contrast + soft-light temperature tint), ffmpeg truth frame on pause/on demand via `/api/grade/frame` (shares `grade_chain()` with the batch — one source of truth for the filter semantics), before/after contact sheet, apply = the render button with `grade_params` in the job args. `deliver_album --grade-params` renders the uniform operator look (no per-clip normalize — what the operator set IS the look) and records mode+params in the manifest per clip. Acceptance scratch-first: full UI loop, then truth frame vs batch output at the same timestamp — channel-mean delta ≤ 2.7/255 (residual = vidstab crop + overlay). Same session: drift re-scoped to membership-changing decisions via slim `review_history` in the queue payload — decision as-of-render vs now, so flip+revert nets to zero (verified in all three directions on the rig; note the era rule derives from current latest decisions, so a corpus whose only 'keep' flips away reverts to legacy membership — irrelevant at real corpus sizes, documented here for the next scratch rig).

## Phase 4 — Ingest page (~half session; needs P1)

Dump-path picker + event/date/venue form → analyze job with per-stage progress; label-collision guard and junk-clip notices surfaced in UI. Kills the last terminal step; the runbook's command section becomes reference, not procedure.

**LANDED 2026-07-20** — Ingest page first in the nav: form (event auto-fills from the dir basename, date prefilled), six-stage chain with live per-stage state + running detail, prior-runs list, "reload to review" on completion; the P1 drawer launcher now just routes here. Runtime refusals render inline — failed stage marked red, log tail on the page, collision/error lines highlighted. Acceptance scratch-first from the form: full run observed proxies→done; a byte-identical re-dump correctly DEDUPED by content hash ("identical content already ingested — reusing", not a collision — the guard is for different content claiming an existing label); a real wrap (different clip renamed C2300) failed at ingest with the collision message and rename fix surfaced inline. Smoke 8/8.

## Phase 5 — Handoff page (~1 session; independent of P2)

Workbench as in-app grids (reuse Library tile machinery): highlights / pools (provenance-suffixed) / by-match / all-keeps; reveal-in-Finder + open-in-Premiere (server shells `open`); auto-rebuild on decision/mark change. Then S5 FCPXML/EDL export with apex/play-end markers; R6 caption drafts when platform targets are named. Page shrinks over time per U7.

**LANDED 2026-07-20** (S5/R6 stay later, per scope) — Handoff page: highlights as tiles with per-clip finder/premiere buttons, pools + by-match + all-keeps as folder cards with open-folder buttons, detector hints merged from `/api/detector-fires` ('-detected', never substrate). Auto-rebuild = rebuild-on-visit-when-stale (newest decided_at vs last workbench job — no job spam mid-triage-pass). `/api/reveal` shells `open` with paths only from the substrate or the constrained workbench tree. `workbench.py` now links `sources.path` per clip instead of assuming the jpo mount (same substrate-knows fix as drive_copy). Also caught: `serve.sh` restarts could orphan the python child, which held the port and silently served stale routes for 47 min — serve.sh now port-kills first (idempotent boot).

## Phase 6 — Consolidation (~half session)

Nav reorder to phase order; Jobs page demotes to rail (per P0 adjudication); `/classic` retires (ditto); encounter-audit cold walk over every surface (the METHODOLOGY-AMENDMENTS reviewer, run manually until upstreamed); smoke suite covers every page and the publish chain.

**LANDED 2026-07-20** — nav is the pipeline: Ingest → Review → Publish → Handoff, Library set apart (dashed); Jobs button gone — the page survives as "history + QA" behind the rail drawer (Segmentation QA keeps its home per adjudication 3 until it refiles under Review). **`/classic` did NOT retire**: the adjudicated trigger — one full event through the console with no fallback use — hasn't happened yet (jpo ran pre-console); it retires after the next event clears. Encounter cold walk over Ingest / Review / Publish (grade module open) / Handoff / Library / drawer / demoted Jobs / /classic / /mock: all render live and read clean; one cosmetic (event-name placeholder truncates). Smoke: 9 specs — every page, the chain, the rail, the drawer path, /classic, /mock.

## Sequencing + forcing function

P0 → P1 → {P2, P4} → P3 · P5 anytime after P0 · P6 last. **Next-tournament-ready = P0–P2** (publish from the app); P3–P5 make it the one-stop shop. Parked inputs that gate nothing: match team names (enriches by-match + D6), platform targets (R6), compilation pacing (S1 default 4x stands).

## Standing risks, named

- **Job runner vs HTTP server lifecycle**: serve.py is a foreground process; jobs must survive page reloads (runner owns subprocesses, DB is the state — same pattern as render_status today, generalized).
- **The mock is not optional**: P1's rail and P2's chain are new grammar; skipping the pass reproduces the exact failure the amendments file documents twice.
- **Scratch-first acceptance**: every phase's acceptance runs against scratch DB/dirs before touching live — the session's own verification discipline, made policy.
