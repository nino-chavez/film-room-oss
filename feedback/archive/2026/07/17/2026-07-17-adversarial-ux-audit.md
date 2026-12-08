# Adversarial UX/CX audit — mock click-through prototype

Date: 2026-07-17. Surface: `pipeline/mock.html` (live at `/mock`), contrasted against production `pipeline/queue.html`. Method: seven independent audit lenses (IA/nav, JTBD coverage, see-know-do, CX flow, copy/terms, research provenance) plus five scenario walks (crunch night, scale, cold start, deadline, failure), each finding independently re-derived by two verifiers against source, live APIs, and the SQLite substrate. Findings are operator decisions, not auto-applied changes.

---

## 1. Headline

The mock's IA skeleton survived attack: the M1–M5 → four-destination mapping is coherent, every displayed count that claims to come from the live API actually does (with two exceptions noted below), the operator's vocabulary holds throughout, the persona fence (no coach/parent/recruiting leakage) holds, and the validated review-loop terminology (pick/reject, no rally-verb leakage) is intact. What did not survive is the **Deliver surface's data model** and **J4's find promises**. Deliver computes every destination count globally across all events with no scoping (F05, F11, F25), and its "usable" membership rule conflates "vetted as fine" with "never looked at" — 234 of 340 clips it presents as ship-ready have no review record (F06/F07/F10/F28, one defect confirmed four independent ways). J4's two named example queries — "that one clip from Saturday" and "everything of team X" — are both unanswerable end-to-end (F01, F02): the data exists in the substrate but is dropped before the UI. Jobs, the surface built to be trustworthy (U5), carries a fabricated count (F15) and a status strip that is inert markup (F16/F18). Eight blockers, none of which is a dead-button complaint — all are wrong-model or dropped-data defects the read-only mock surfaces despite its interactivity constraints. The mock is not ready for the operator pass until the Deliver membership/scoping model and the two U5 trust breaks are fixed; the rest is major-tier friction that can ride along.

---

## 2. Confirmed findings

### Blockers (8)

**F01 — J4's "that one clip from Saturday" is unanswerable: shot_date never reaches the UI.**
Evidence: `schema.sql:18-19` defines `sources.shot_date`, populated in the DB ('2026-06-07' for mens-grass-tournament); `serve.py:46-48` `queue_reel()` SELECT omits it (re-verified: `SELECT c.*, s.event_name` only); live API response carries no date field; `mock.html:100-109` has no date facet. Blocks J4-find.
Fix: add `shot_date` to the SELECT and expose a date facet/sort in Library, or strike the example from J4's acceptance criteria. Note: shot_date is null for 2 of 3 seed events — wiring it through also needs a data-quality pass.

**F02 — J4's "everything of team X" is unanswerable: 0 of 84 team_sightings resolved, no team facet anywhere.**
Evidence: DB shows teams=0, clip_teams=0, team_sightings=84; `filmroom.py:289-328` `resolve_team()` is CLI-only, no HTTP route; `mock.html:100-109` facets are event/decision/tag/text only. Blocks J4-find. One verifier flags severity as arguable (J4 vs J1-J3 priority) — operator adjudicates blocker vs major.
Fix: surface the 84 unresolved sightings and a placeholder team facet so the gap is at least visible and resolution discoverable.

**F03 — 14 clips carry stale experiment-dir proxy_paths that break thumbnails silently, with no fallback and no reconciliation surface.**
Evidence: live `/api/queue/reel` has 14 clips with `proxy_path='experiments/exp2-vlm-ranking/derived/proxies-2e/...'`; `thumbOf()` (`mock.html:145`) only rewrites a literal `/proxies/` segment, which these paths lack; no `onerror` handler anywhere; no Jobs/Library asset-health view. Same thumbOf logic is duplicated in production `queue.html`, so this isn't mock-only. Blocks J1 (trust in the reel): operator can't distinguish broken asset from network hiccup.
Fix: canonicalize proxy_path at ingest; add onerror fallback; add an "assets incomplete" reconciliation line to Jobs.

**F05 — Deliver aggregates across ALL events with no scoping control.**
Evidence: `mock.html:200-216` — picks/usable/comp() run over the full unscoped `clips` array (Review's own `scope` at line 196 does event-scope, proving the omission is real, not universal); `output-layer-design.md:38-42` requires "grouped by event"; live corpus spans 113+234 clips across two events, so manifests silently mix client footage. Blocks J3 / funnel stage 5.
Fix: scope Deliver cards by event (default: last event with decisions), explicit all-events toggle, per-event counts before sign-off.

**F06 / F07 / F10 / F28 — one defect, confirmed four independent ways: destination membership ignores review status.**
`usable = clips.filter(c => !(c.tags||[]).some(t => t.tag === 'unusable'))` (`mock.html:201`) treats never-reviewed as usable-by-default. Live: 340 "usable" clips of which 234 (69%) have no review record; event-03 shows 234 ready with 0 reviewed. Album export's card renders "340 clips" with no vetted/unreviewed split; `output-layer-design.md` R1/R4 assume "everything usable" is already vetted, and the doc's own D2 worked example (106) can't be reconciled with the rule as stated (computes to 340) — the membership rule is under-specified in the doc itself. Blocks J3: the operator could ship an entirely unreviewed event believing it was curated. F28 (major-graded variant: no readiness banner) folds into the same fix.
Fix: gate destination membership on "decided AND not unusable"; surface the split (106 vetted vs 234 unreviewed) on every card before any count reads as ship-ready.

**F09 — Manifest preview omits est. duration/size, the one field R3 exists to provide.** *(one verifier recommends downgrade to major — spec-vs-mock gap, nothing shipped yet; operator adjudicates)*
Evidence: `output-layer-design.md:37-43` (R3: "manifest before render... est. duration, est. size" — written specifically against the 18.5-min surprise-render baseline, itself confirmed live at `duration_s=1107.9`); `mock.html:204-206` destination cards show only clip counts. Blocks the trust story behind R3.
Fix: put estimated duration/size on the destination card design itself, not only a future manifest modal.

**F11 — Deliver has no event/scope selector at all.**
Same root as F05 but distinct fix surface: Library has `#f-event` (`mock.html:101`); Deliver has nothing. Blocks J3 — "9 picks ready" doesn't correspond to the event being delivered.
Fix: reuse Library's `#f-event` control in Deliver.

### Majors (18)

**F12 — Editor-handoff promises "any selection from Library" but Library has no selection mechanism.** `mock.html:214-216` vs `:163-174` (single-clip alert only; no checkbox/counter/selection state anywhere). The Selection→Artifact edge of the object model has zero UI representation. Decide whether "selection" = saved facet query or item multi-select; prototype a minimal affordance.

**F14 — Review's default focus ignores the spec's "newest event with undecided clips" rule.** `tool-ux-design.md:42` vs `mock.html:188-189` (`undecided[0]` in plain array order); the API carries no recency field to sort by, so the spec rule is currently unimplementable. Current data happens to land on the right event by accident of API order. Expose `sources.created_at`/`shot_date` and sort, or correct the spec.

**F15 — Jobs' Segmentation QA line fabricates "3 reviewed"; live rally API shows 0 of 41.** `mock.html:137` (re-verified verbatim, labeled "today's rally queue, unchanged") vs `/api/queue/rally` (41 candidates, all review:null). A false status number on the one surface built to be trustworthy (U5). Wire the line to the live API or drop the number.

**F16 / F18 — the U5 status strip is 100% static markup.** `mock.html:140` (re-verified: hardcoded "idle — last: analyze event-03 finished..."), `id="strip"` never referenced by any script, `st.rendering` from the already-fetched `/api/render/status` never read (only `st.last`, lines 218-224), no click affordance. The literal answer to "no invisible work" never shows live state. Bind it to `rendering` and make it click through to the relevant job.

**F17 — Segmentation QA's "open QA list →" looks like a link but is a bare span, not a .jobrow, not even a dead-stub.** `mock.html:135-137` vs the `.jobrow` treatment (CSS:74-78) and the mock's own dead-button convention. The one live J5 workflow gets the least-affordanced treatment on the page. One verifier flags major/minor as borderline. Give it the .jobrow + dead-stub treatment.

**F19 — free-text search does raw substring match against underscored slugs.** `mock.html:159-161`; typing "camera issues" returns 0 despite `camera_issues`-tagged clips existing; live repro also showed rationale search finding 1/5 of `was_it_in` members. Silently false-empty results against a placeholder that invites natural language. Normalize underscores/spaces on both sides.

**F20 — Library hard-caps at 120 tiles with no pagination.** `mock.html:163` `.slice(0,120)`, `:173` "showing first 120" with no control. Live repro: event-03 undecided = 234, so 114 matching clips (49%) are unreachable. One verifier argues this is blocker-adjacent for a full review pass. Add pagination/load-more; current corpus already exceeds the cap.

**F22 — Segmentation QA's filing under Jobs contradicts the design's own U1.** `tool-ux-design.md:48` ("Jobs monitors. No screen asks two questions.") vs `:44` (files an M5 decide/trim loop under Jobs); the doc itself calls the prior placement "misfiled" and the new placement is asserted, not evidenced. Validate placement with the operator or give M5 its own surface.

**F23 — Review card claims "today's validated loop, unchanged" but drops scores, rank, feature table, and rationale box.** `mock.html:114` vs `:190-194` (label/event/chips only); production `queue.html:339-360` renders all of it. The redesign isn't evaluable against a card this thin, and the "unchanged" claim is false. Render full fidelity or drop the claim.

**F24 — "Progress lives in the header" is DOM-false.** `#revprog` sits inside section#review's body (`mock.html:123`), not `<header>` (86-96); headless-Chrome confirmed `header.contains(#revprog) === false`. Move it or fix the copy.

**F25 — header stat ("347 clips · 113 decided") blends a fully-decided event with a fully-undecided one.** `mock.html:198`, computed once in boot() with no scoping, adjacent to Review's correctly-scoped "event-03: 0/234 decided". Scope it or show per-event breakdown.

**F26 — R5's provenance sidecar exists on disk but the API strips it.** `data/renders/reel.json` has renderer version, speed, window rule, per-clip rationale; `/api/render/status` returns only `{rendering, last:{clips[], duration_s, url}}`. R5's "already the render-reel pattern" framing is false for anything downstream of the API. Pass provenance through or correct R5.

**F27 / F30 — Compilations card hardcodes 4 of 5 D3 tag scopes, dropping 'rally' and 'lowlight'.** `mock.html:207-209` vs `output-layer-design.md:16`. Derive the card list from the D3 rule/live tag frequency instead of a hardcoded array. Rally semantics need operator input first (see F29).

**F29 — D3's 'rally (11)' baseline is stale by an order of magnitude.** Live: ~250 rally tag instances (239 detector-sourced + 11 operator — the doc's 11 is exactly the operator subset, i.e., the rule was authored pre-detector and never reconciled). A rally-scoped compilation built on the doc's rule would silently include 239 unvetted detector clips. Qualify the D3 rule by tag source or exclude the detector tag.

### Minors (2) — downgraded from major by verifier consensus

**F13 — Jobs labels the corpus 'bell-pepper-2026' (folder slug) while Library/Deliver call it 'mens-grass-tournament'.** `mock.html:229` vs live `event_name`; `analyze.sh:16` defaults event to dir basename. Real copy-consistency defect; downgraded because it's a single hardcoded demo row causing momentary confusion, not misdirected action. Key Jobs rows off `event_name`.

**F21 — job rows have zero affordances, not even the dead-stub treatment Library tiles get for the same job→Review handoff.** `mock.html:226-229` vs `:169-170`. Downgraded: the operator reaches the same clips via Library's event filter; missing-affordance consistency gap, not a broken job. Add dead illustrative "view clips" / "review" stubs per job.

### Questions (0)

None graded as pure questions, but two confirmed findings embed operator questions: F02 (is J4 team-find critical-path enough for blocker?), F27/F29 (what should a 'rally' compilation mean now that the detector tag dominates?).

---

## 3. Contested findings (operator adjudicates)

**F04 — "Jobs has no failure/partial/in-progress state designed."** Verifier A refutes: the evidence citations are false on two checkable points — grep for "progress" does match (`mock.html:123`), and CSS:78 defines a `.run` (running) class alongside `.ok`, so an in-progress state IS styled. Verifier B confirms the residual core: no error/failed/partial state exists anywhere, all three hardcoded rows render done, and failure is the single most important J1 state — but agrees the evidence is overstated and severity should drop to major. Residual truth worth acting on: mock an illustrative failed row before T3. The finding as written does not survive; the gap it points at does.

**F08 — "The manifest-preview screen doesn't exist; every button is dead."** Verifier A refutes: this is the excluded dead-button category, and each dcard already renders a static inline summary manifest (counts, blocked-on notes) satisfying preview-before-render intent. Verifier B confirms with reframe: the mock never shows even a *static example* of manifest content (clip list, duration, size) for the one screen that answers the flagship "no surprise renders" value prop, while Review does show real content — a content gap, not an interactivity gap; grades it major. Overlaps heavily with confirmed F09; if F09 is accepted, F08 adds little.

---

## 4. What survived attack

Evidence FOR the current IA, from the attempted-breaks log (~80 documented attacks):

- **M1–M5 → destination mapping**: complete, 1:1, no orphaned mode, no duplicate ingress paths (audit:ia-nav).
- **Live-data honesty of displayed counts**: every count claiming API provenance re-derived exactly — 347 clips, 113 decided, 46 picks, sky_ball 4 / ace_serve 7 / bounce_kill 2 / humor 6; Jobs' event-03 234 and render 46/18.5-min rows match the APIs precisely (audit:research-audit, audit:copy-terms). The two exceptions (F15's "3 reviewed", F13's slug) are filed above.
- **Library filter correctness**: four-facet AND-composition driven live against the 347-clip corpus — composes correctly; zero-result path degrades cleanly; dropdowns build dynamically from the API so taxonomy drift is structurally impossible (audit:cx-flow, walk:scale).
- **Vocabulary and persona fencing**: no research-tier jargon (IoU, VLM, arms, nominator) in visible copy; pick/reject matches the glossary and the live decision space exactly; rally-QA verbs don't leak into Review; no coach/parent/recruiting affordances anywhere (audit:copy-terms, audit:research-audit).
- **Deliver vocabulary grounding**: "highlight post", "letspepper album", "compilation reel" all trace to the operator's verbatim words in
  `feedback/archive/2026/07/17/2026-07-17-output-routing.md` — could not break
  the grounding (audit:research-audit).
- **The 18.5-minute baseline**: duration_s=1107.9 matches the feedback capture and the mock's copy — the funnel's flagship number is real (audit:research-audit).
- **Render artifact freshness**: the 46 rendered clip IDs match the 46 current picks byte-for-byte — no stale-artifact defect today (audit:cx-flow).
- **Scale posture**: label uniqueness is DB-enforced; taxonomy is closed-vocabulary so tag splinter at 40 events is foreclosed; full-corpus payload extrapolates to ~6.8MB at 40 events, acceptable for local-first (walk:scale).
- **Dead-control honesty**: no dead action ever gave false-positive feedback or a fake confirmation; every inert control is honestly marked (walk:crunch).
- **Two entry paths to Review** (nav = global, tile-click = scoped) are documented design, not a defect (walk:cold-start).

---

## 5. Refuted findings

No finding reached synthesis fully refuted by both verifiers; the two partial refutations (F04's false evidence citations, F08's dead-button scope violation) are recorded in §3. Additionally killed before synthesis, per the attempted-breaks log: "Album export leaks rejected clips" (reject-in-album is the documented, load-bearing D2 design — caught by mid-audit advisor check); "347/347 thumbnails missing" (false positive from the dev server not implementing HEAD); "9:16 tiles crop landscape subjects" (sources are natively 720x1280 portrait); "stale reel.mp4" (byte-for-byte match with current picks).

---

## 6. Recommended next actions

Method chain holds: mock iterates until the operator pass, then T1/T2. No implementation work below.

**(a) Mock revisions**
1. Deliver: add event scoping (F05/F11), gate membership on decided-AND-not-unusable with vetted/unreviewed split (F06/F07/F10/F28), add est. duration/size to cards (F09), derive Compilations from the D3 rule (F27/F30).
2. Trust surfaces: wire the status strip to `rendering` + make it clickable (F16/F18); wire or drop Jobs' "3 reviewed" (F15); fix the "bell-pepper-2026" slug (F13); mock one illustrative failed job row (F04 residual).
3. Library: pagination past 120 (F20); normalize search (F19); prototype a minimal selection affordance for editor handoff (F12).
4. Review: full-fidelity card or drop "unchanged" (F23); move #revprog or fix the copy (F24); scope or break down the header stat (F25).
5. Jobs: .jobrow + dead-stub treatment for Segmentation QA (F17); dead per-job "view clips"/"review" stubs (F21).

**(b) Requirements / UX-doc updates**
1. `output-layer-design.md`: specify D2 membership precisely (the stated rule computes to 340, the worked example says 106 — F10); correct or implement R5's "already" framing (F26); reconcile D3's rally count and qualify by tag source (F29).
2. `tool-ux-design.md`: either make "newest event with undecided clips" implementable (expose a recency field) or restate it (F14); resolve the U1-vs-IA contradiction on Segmentation QA's placement, with operator input (F22).
3. J4 acceptance criteria: either commit to shot_date and team plumbing (F01/F02) or strike the example queries. F02's blocker-vs-major grading rides on this decision.

**(c) Research corrections**
1. Reconcile D3 baseline counts against the live substrate; note the detector-tag contamination of 'rally' as a provenance hazard for any future tag-scoped rule (F29).
2. Ingest hygiene: 14 clips with experiment-dir proxy_paths and 2 of 3 sources with null shot_date are substrate debt that will re-surface in any UI built on this data (F01/F03) — worth a one-time cleanup pass before the operator pass so mock findings aren't confounded by seed-data artifacts.

---

Finding count: 8 blockers, 18 majors, 2 minors, 0 questions, 2 contested. Root-cause count is smaller: the eight blockers reduce to four defects (J4 date plumbing, J4 team plumbing, asset-path drift, and the Deliver scoping+membership model), which is what makes this fixable in one revision pass.

---

## 7. Revision pass applied — 2026-07-17 (post-audit, pre-operator-pass)

Executed on operator "go". Three adjudications ran on defensible defaults, **all overridable at the operator pass**:

- **F02 (default: major, gap-visible)** — team plumbing stays out; Library shows a visible-disabled team facet ("84 sightings await resolution") so the gap is discoverable, not hidden. J4's team query stays in acceptance.
- **F10 (default: decided AND not unusable)** — the only reading that doesn't ship unreviewed footage; live-verified: scoped Deliver computes exactly the doc's worked-example 106. Rejects ride in the album by design (full-record destination); never-reviewed excluded until decided. Doc rule made precise.
- **F22 (default: QA under Jobs)** — jobrow treatment + J/K/L + I/O named; teardown grammar supports job-adjacency. Revisit at the pass.

**Mock revisions landed** (all verified live against the running APIs; smoke suite 2/2 green): Deliver event scoping + membership split + est. duration/size from the measured render profile + compilations derived from live operator-sourced tags (F05/F06/F07/F09/F10/F11/F25/F27/F28/F29/F30); status strip live-bound to /api/render/status and click-through to Jobs (F16/F18); Jobs rows derived from live event names — slug fixed (F13) — QA count live 0/41 (F15), jobrow + stubs treatment (F17/F21), illustrative failed row (F04 residual); Library date facet (F01), search normalization (F19), pagination past 120 (F20), save-as-selection affordance (F12), disabled team facet (F02), poster onerror fallback + assets reconciliation row (F03); Review full-fidelity card with measured-feature chips + rationale rail of real decisions (F23), progress moved into the header (F24).

**Substrate fixes** (§6(c), so mock findings aren't confounded by seed debt): 14 stale experiment-dir proxy_paths repointed to canonical `data/proxies/` after verifying all 14 proxy+thumb pairs exist (F03 root); `shot_date` added to the queue_reel SELECT (F01 root).

**Doc updates** (§6(b)): output-layer-design D2 membership precise + D3 operator-tags-only + R5 disk-only framing (F10/F29/F26); tool-ux-design F14 rule restated implementably + F22 default recorded.

**Not done, by design**: no T1–T4 implementation; every new mock affordance is dead; F26's API pass-through and F02's resolution UI are implementation-slice work. Next gate: the operator click-through of the revised mock.
