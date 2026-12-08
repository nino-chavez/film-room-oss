---
surface: desktop-review-inspect
kind: cold
build: candidate-0070@ffc5b0ea
device: "Chromium 149.0.7827.55 via Playwright, headless; 1440x900, 800x600, 720x450 (200% zoom equivalent); dark; scale 1; reduced motion off. Not the packaged app's WKWebView."
reviewer: "Claude subagent (general-purpose), given only the cold packet folder"
implementer: "Codex worker on branch impl-0070-moment (Operator route gpt-5.6-terra) and the Claude orchestrator session"
cold: true
states: [s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11]
verdict: revise
---

# Cold screen review — Desktop Review and Inspect, Decision 0070 candidate

**This is agent evidence, not operator approval.** The judged-screen pattern
requires a cold review before a judged surface is done. It does not replace
the operator's own encounter, which the product baseline requires before
production adoption.

## What was judged

- **Build:** `candidate-0070` at `ffc5b0ea`. Fixes made after this review are
  listed under Dispositions; the reviewed frames predate them.
- **Footage:** none of the operator's. The Club One event is youth volleyball, and
  `recipient-safety.yml` treats player frames as images of minors. Every clip
  in the throwaway capture library was replaced with a portrait crop of the
  app's own synthetic sample (`pipeline/sample/film-room-sample.mp4`), so the
  board keeps the event's layout (32 vertical clips, real labels) with no real
  frames.
- **Load integrity:** each capture came from a page load that lost no
  resource. Getting clean loads took retries, because the local server resets
  static files intermittently; that defect predates this candidate and is
  tracked separately.
- **Packet:** the reviewer read only `QUESTIONS.md`, `manifest.json`, and
  `s01.png`–`s11.png`, with neutral IDs. The state names below were withheld
  until the review was finished.
- **Where the captures are:** not committed, per Decision 0069. They are kept
  with the operator's encounter copy at
  `~/Library/Application Support/com.filmroom.shell-encounter-0070/review-evidence/review-inspect-ffc5b0ea/`,
  together with `state-mapping.json` and the capture script. The first 16
  characters of each SHA-256 are listed below so the files can be checked.

| ID | Viewport | State (withheld from the reviewer) | SHA-256 prefix |
|---|---|---|---|
| s01 | 1440x900 | review board, nothing decided | `16bce11c1a10057f` |
| s02 | 1440x900 | inspect, highlight clip, no moment yet | `c11017307a650e6d` |
| s03 | 1440x900 | inspect, highlight clip, moment just marked | `c4cdc099d5fc75b8` |
| s04 | 1440x900 | inspect, keep clip, A refused | `eaf7ac3c44091c86` |
| s05 | 1440x900 | keys reference open over review | `f1b57c699520611d` |
| s06 | 1440x900 | ingest, add footage | `2c2627a8916c4ee3` |
| s07 | 1440x900 | help, what preparing footage does | `1e41d44cc37d14f1` |
| s08 | 1440x900 | settings, machine check (invalid, see Dispositions) | `b2680a7585ab9e4b` |
| s09 | 800x600 | review board, two decided | `4dd0d5019787b931` |
| s10 | 720x450 (200% zoom equivalent) | review board, two decided | `a9658804f3b55cd0` |
| s11 | 720x450 (200% zoom equivalent) | inspect, highlight clip with a marked moment | `1b6c750191c7f02f` |

## Verdict

**Revise.** The reviewer's most important reason: the one action specific to
this job, marking the instant on a Highlight clip, works against Highlight's
auto-advance, and nothing durable confirms that the mark landed.

## Dispositions

| Finding | Captures | Disposition |
|---|---|---|
| Marking a moment needs a round trip: H saves and advances, so the operator must go back; nothing flags a Highlight clip that still needs its moment | s02–s04 | **Operator decision.** It is an interaction-model choice inside Decision 0070 and is put to the operator with options |
| The moment is confirmed only by a transient status line | s02, s03 | **Addressed** in `e49d49b`, not yet cold re-reviewed: a Moment line in Inspect's Current clip panel states the marked time or that none is marked |
| The Highlight-only rule is invisible before A is pressed; the refusal is easy to miss | s04 | **Addressed** in `e49d49b`, not yet cold re-reviewed: the same line reads "Moment · Highlight clips only" on other clips |
| The moment marker sits under the playhead right after marking | s03 | **Mitigated** by the Moment line; marker placement unchanged |
| A is filed under Playback in the key reference | s05 | **Addressed** in `e49d49b`, not yet cold re-reviewed: moved to Decide |
| Decision controls, card IDs, and Inspect's Decide panel drop below the fold at 800x600 and 720x450 | s09–s11 | **Predates 0070.** Decision 0043's compact behavior puts Clip Work below the media; not changed here. Needs its own follow-up |
| One status line carries success, error, and routine notes; the Activity strip never changes | s01–s05 | **Predates 0070.** Not changed here; follow-up |
| Amber marks the tab, the selected tile, the video frame, and the chosen decision | s02–s04 | **Predates 0070** (the approved one-accent system). The new Moment line deliberately uses no accent |
| "⌘Z / Ctrl Z" shown together; U named "clear" in one place and "Return to Undecided" in another; one position shown four ways; repeated trust copy; key reference pinned to a corner and labelled "operator" | various | **Predates 0070.** Not changed here |
| Help's search placeholder is truncated, a bare "/" floats beside it, and Done outweighs the heading | s07 | **Predates 0070.** Not changed here |
| Settings opened the first-launch wizard | s08 | **Invalid capture.** The script loaded `/setup` directly, while the app opens `/setup?mode=window&from=…`, and `setup.html` shows the wizard whenever it is not the Settings window (`firstRunWizard = !settingsWindow`). Settings was not cold-reviewed in this round |
| Clip IDs skip (2559, 2563, 2565) | s01 | **Not a defect.** Those are the camera's file numbers; deleted takes leave gaps |

**What "addressed" rests on.** The implementer (not a cold reviewer) opened
Inspect at `ce705cb` on a copy of the `jpo` fixture, which has no media and so
no player frames, and pressed the real keys. A Highlight clip without a moment
read "Moment not marked · press A at the key instant". A Highlight clip marked
at 2.5 s read "Moment 0:02.50" in body text, with the timeline marker at 45%.
A Reject clip read "Moment · Highlight clips only", and pressing A there was
refused. That shows the fix renders and behaves; whether it reads well is the
second cold review's question.

**The gate is still open.** The verdict is revise. A second cold review of the
revised build is owed after the operator decides the Highlight-then-mark round
trip, and it should recapture Settings the way the app opens it.

## Reviewer's answers (verbatim)

### S01 — Review grid, initial state (C2557, 0 of 32 reviewed)

1. **Job questions.** Current clip is clear: C2557 has a gold border, an "Inspect ⏎" pill, and the subheader names it "Capture 1 of 32 · Undecided." What's next is weak — nothing marks which card is "next undecided" other than reading grid order. Which event/position: "Club One" top right, "0 of 32 reviewed," "32 left" — answered. What can I do: Keep/Highlight/Reject buttons with letter shortcuts on every card, "Enter opens Inspect" hint — answered. Did it work: n/a, nothing decided yet.
2. **Eye order.** First: the gold-bordered focus card with its "Inspect" pill. Second: the orange ball-and-dashed-line graphic repeating inside every thumbnail. Third: "0 of 32 reviewed / 32 left" top right.
3. **Competes.** The gold focus border on card 1 and the gold "02 Review" tab underline share the same color for two different facts. The repeating orange footage graphic (ball, pennant, dashed trajectory, partial text "…ou"/"…atters.") competes with real state indicators for attention even though it's identical on every card and carries no information yet.
4. **Remove/combine/disclose.** "Optional rationale — press T to type" repeats as dead grey text on all 32 cards; the mini transport (J/K/Space/L) appears only under the focused card, inconsistent with the other four visible cards.
5. **Classify.** Gold focus border + Inspect pill: correct. Decide buttons w/ shortcuts on every card: correct. "0 of 32 reviewed" + bar + "32 left": correct but paired redundantly. Per-card empty rationale placeholder: usable but weak. "⌘Z / Ctrl Z" together in the footer: defect (Windows modifier on what the rest of the packet implies is a Mac app). Bottom "Activity — Idle · last: preparation · Club One → done": unnecessary — static text occupying the primary feedback position.

### S02 — Inspect, C2557, Highlight decided, moment not yet marked

1. **Job questions.** Current clip answered four times over (breadcrumb, Nearby tile, "Current Clip" label, "1 of 32"). What's next: a "↓ Next" control exists but never names the next clip. Which event/position: "Club One" in the top bar, "1 of 32"/"30 left" — but "30 left" means two clips are already decided (32−30=2), and the only two decided anywhere in this packet are C2557 and C2558 — so this frame is a *return visit* to C2557 after the editor had already moved on. What can I do: Decide buttons, rationale field, Group/Trim rows — all present, most inert. Did it work: the Highlight button is filled gold, but nothing else says "already decided."
2. **Eye order.** First: the gold video-frame border (largest, most central). Second: the gold "Highlight" button. Third: the gold Nearby-list tile. Same color, three different facts.
3. **Competes.** Amber/gold is doing four jobs at once on this screen: active app tab, active sidebar tile, video focus frame, selected decision. Nothing besides position distinguishes them.
4. **Remove/combine/disclose.** "AFTER A DECISION" explanatory paragraph and "Group context: No saved match context" / "Trim & Color: No adjustments" are static, empty-state rows repeated on every clip — candidates for one-time disclosure, not permanent panel space.
5. **Classify.** Rationale field: correct. Highlight button state: correct concept, weak execution (color overload). "AFTER A DECISION" box: unnecessary after first use. Group/Trim empty rows: usable but weak. Center video preview showing no visible frame content, just dark + play icon: unclear on sight — not enough here to call it broken. "30 left" counter: correct, and the detail that exposes the return-trip pattern below.

### S03 — Inspect, C2557, moment marked at 0:02.50

1. **Job questions.** What's happening: the scrubber has moved to 0:02.50/0:06.00 and a bottom-left status line reads "C2557 moment marked at 0:02.50" — but the "Current Clip" panel is otherwise identical to S02: still "Highlight / Capture order · No grouping," still an empty rationale field, no line anywhere reporting the marked time. Did it work / how can I tell: this is the question this screen exists to answer, and the answer is weak — the only proof is that one transient sentence, far from the video and the Decide panel.
2. **Eye order.** First: the paused play/pause button sitting directly on top of the ball icon at frame-center. Second: the cyan bracket shape around it. Third: the scrubber's new handle position. The moment-marked confirmation text, bottom-left, is last or missed.
3. **Competes.** The transport control (play/pause button) sits on top of the exact subject the editor is trying to inspect at the marked instant — chrome occluding content on the one screen labeled "PRECISION WORK."
4. **Remove/combine/disclose.** Surface "Moment marked at 0:02.50" as a persistent line in the Current Clip panel, not only as a toast. Let the pause icon fade or shrink after pause so it stops sitting on the frame content during review.
5. **Classify.** Bottom-left confirmation toast: usable but weak (correct content, poor placement/persistence). Play/pause button covering the marked subject: defect. Current Clip panel unchanged after marking: defect by omission — nothing durable acknowledges the action.

### S04 — Inspect, C2558, Keep decided, moment-mark rejected

1. **Job questions.** Current clip: clear (C2558). What can I do: Decide buttons clear, Keep selected. But the bottom-left line — "Mark a moment only after this clip is Highlight." — reveals the editor pressed the mark-moment key on a non-Highlight clip and it silently failed everywhere except that one small sentence. Did it work: for the Keep decision, yes (gold button). For the attempted mark, no, and that fact is easy to miss entirely.
2. **Eye order.** First: gold Keep button. Second: gold Nearby tile for C2558. Third: video border. The rejection message is last-or-never in a fast scan, despite being the one thing on screen explaining a failed keypress.
3. **Competes.** Nothing competes with the rejection message — the opposite problem: it doesn't compete enough to be seen.
4. **Remove/combine/disclose.** Promote this message nearer the transport controls, or grey out/disable a moment-marking affordance so the constraint is visible before the shortcut is pressed blind.
5. **Classify.** Rejection message: usable but weak, borderline defect given keyboard-speed workflow. Keep button/decision state: correct. Repeated After-a-decision/Group/Trim rows: usable but weak, same as S02.

### S05 — Keyboard reference modal

1. **Job questions.** Mostly n/a by design (this is help, not work) — reasonable. "What can I do" is answered exhaustively. Behind the dimmed modal, the grid shows C2557 "Highlight" and C2558 "Keep" with the Keep button highlighted gold — confirming decided cards do carry a distinct label and button state.
2. **Eye order.** First: "Keyboard reference" title, corner-pinned rather than centered. Second: the four gold column headers (Decide/Move/Playback/Trim), evenly weighted. Third: the ~20 individual key caps, flat hierarchy.
3. **Competes.** Every shortcut competes equally — nothing distinguishes Space/J/K/L/P/H/X (used constantly) from I/O/? (used rarely).
4. **Remove/combine/disclose.** "A — Mark the Highlight clip's moment" sits under Playback; it's a decide-adjacent action, not a transport control. "?" sits under Trim with no relation to trimming. Center the modal. Drop "operator" — the product calls itself "Cutting Board" everywhere else.
5. **Classify.** Column layout: usable but weak (complete, miscategorized). Corner-pinned position: defect. "DESKTOP REVIEW" / "operator" labels: unnecessary — internal naming leaking into user-facing copy. Decided-state grid glimpsed behind: correct.

### S06 — Ingest, new event

1. **Job questions.** Current state: clear, appropriately different from Review. What's next: "Prepare footage" is the obvious primary action, reinforced by "Next: prepare locally." Which event: reads "New event · draft," not "Club One" — correct for this state in isolation, but see cross-capture finding. What can I do: choose folder, name event, prepare — clear. Did it work: n/a.
2. **Eye order.** First: gold "Prepare footage" button, bottom right. Second: the large dashed footage-source drop zone, top left. Third: "Preparation setup · Ready" status card.
3. **Competes.** The visually dominant drop-zone (size) and the visually dominant CTA (color) sit far apart, splitting a mostly empty layout.
4. **Remove/combine/disclose.** Bottom ~50% of the screen is empty; "What Cutting Board prepares" is correctly collapsed by default.
5. **Classify.** Prepare footage CTA: correct. Drop zone: correct. Empty lower page: unnecessary. Trust footer line ("Local preparation · Originals unchanged…"): usable but weak, repetitive across the packet.

### S07 — Operator guide (help)

1. **Job questions.** Reference material, appropriately n/a for moment-to-moment questions. It does document real mechanics — the "press A in Inspect to mark the moment" line matches the action seen in S03.
2. **Eye order.** First: the oversized "Done" pill, top right. Second: the page heading. Third: the three-item numbered callout.
3. **Competes.** "Done" (a close action) outweighs the heading for attention on a screen whose job is reading.
4. **Remove/combine/disclose.** Search placeholder is truncated ("Search review, trim, ba…"); a bare "/" floats next to it with no label; "Done" could be visually quieter.
5. **Classify.** Sidebar topic list: correct. Numbered callout: correct, matches app behavior. Truncated search placeholder: defect. Orphaned "/": defect. Oversized Done button: appealing but wrong. "Help loaded. Search or choose a topic." toast: unnecessary — restates what's already visible.

### S08 — Settings, First launch · Step 1 of 4

1. **Job questions.** Reached via a breadcrumb reading "Cutting Board — settings and machine check," but the visible content is "FIRST LAUNCH · STEP 1 OF 4 — Start with a rehearsal or your footage," offering a sample-clip rehearsal to what the rest of the packet shows is an editor already mid-event on Club One with 32 real clips. No settings or machine-check content is visible in this frame. Unclear on sight whether Settings and first-run onboarding are deliberately the same route or this is the wrong screen.
2. **Eye order.** First: the gold-bordered "RECOMMENDED" card. Second: the page heading. Third: the 1–4 step tracker.
3. **Competes.** The two option cards are near-equal in weight aside from the badge; neither reads as "what an existing user came here for."
4. **Remove/combine/disclose.** If reachable from Settings by a returning user, default to an actual settings/machine-check view and demote the rehearsal to a secondary link. Same empty lower-page pattern as S06.
5. **Classify.** Step tracker/heading: correct for a true first run. Breadcrumb-vs-content mismatch: defect. Two option cards: usable but weak for a returning user. Empty lower page: unnecessary.

### S09 — Review grid, 800×600

1. **Job questions.** Current clip: named in the header text (C2560) and echoed by a gold border on the third thumbnail, but no card shows its own ID. What's next / what can I do: unanswerable — no card footer, no Keep/Highlight/Reject button is visible anywhere in the frame. Which event/position: header text still present, event selector still visible. Did it work: "2 of 32 reviewed" confirms prior decisions persisted.
2. **Eye order.** First: the gold-bordered "Inspect" card. Second: the header clip/count text. Third: the repeating orange footage graphic.
3. **Competes.** Not competition — absence. The decision UI simply isn't there to compete.
4. **Remove/combine/disclose.** Nothing to trim; the missing elements (IDs, decision buttons) need to survive this width or the layout needs a denser card, not a cropped full-size one.
5. **Classify.** Header/progress info: correct. Grid area: defect — every card loses its entire footer with no scroll cue.

### S10 — Review grid, 720×450 (200% zoom equivalent)

1. **Job questions.** Current clip: header text still says C2560, but neither of the two visible thumbnails carries an ID or a focus border — the actual current card is off-screen. What's next / what can I do: unanswerable, zero buttons visible. Which event: "Club One" still visible, small.
2. **Eye order.** First: the top nav text (only crisp, full-width element). Second: "C2560 · Capture 3 of 32." Third: two mostly-dark partial thumbnails.
3. **Competes.** Absence again, not competition.
4. **Remove/combine/disclose.** At minimum, the focused card's identity should be the last thing to disappear, not among the first — right now job question 1 ("which clip is current") fails outright at this size.
5. **Classify.** Top nav/header text: correct, survives compression. Grid/cards: defect — loses focus indicator, IDs, and every decision affordance.

### S11 — Inspect, 720×450 (200% zoom equivalent)

1. **Job questions.** Current clip: "C2557" and "1 of 32" both shown — answered. What can I do: severely reduced to play/pause/scrub/step-frame; Keep/Highlight/Reject, rationale, and the Nearby list are all gone with no visible affordance suggesting they still exist. Did it work: a small downward-pointing marker glyph sits at roughly 43% along the scrubber, separate from the playhead — the single clearest, most legible "moment marked" confirmation anywhere in this packet.
2. **Eye order.** First: the large centered video player. Second: the bold "C2557" title. Third: the scrubber and its marker glyph.
4. **Remove/combine/disclose.** The Decide panel and Nearby list need a reachable path at this size (even collapsed/tabbed) — nothing on screen hints they're one tap away.
5. **Classify.** Video + transport: correct, usable at this size. Moment-marker glyph: correct — worth reusing elsewhere in the flow, since it's the best-surfaced confirmation in the whole packet. Missing Decide/Nearby/rationale panels with no on-screen sign they exist: defect.

### Cross-capture findings

- **Footage, not chrome.** The orange ball, dashed trajectory line, cyan corner-bracket box, orange pennant, and partial text fragments ("…ou," "…atters.") are part of the synthetic sample clip, not the interface — confirmed by the bracket box moving with the scrubber in S03 and appearing on an untouched, undecided card in S01/S09. Noted once here; not scored per element per capture.
- **The Highlight-then-mark workflow requires an un-cued round trip.** S02's own copy says "Choice advances" and "the next undecided clip opens here." S02 shows C2557 back in focus with Highlight already set and "30 left" — meaning two clips (C2557, C2558) were already decided before this return visit, so the editor had to navigate back specifically to mark the moment. Nothing on the grid (S01, S09, S10) or in the Decide panel flags a Highlight clip as "still needs its moment."
- **Confirmation of the marked moment lives in one place, and it's the least durable one.** The Current Clip panel text is identical before (S02) and after (S03) marking. The only proof is a small bottom-left status sentence, which also carries an unrelated rejection (S04) and a routine navigation note (S05) — three message types, one undifferentiated channel. The scrubber's own marker glyph is legible only in S11, where it happens to sit apart from the playhead; in S03 the two overlap.
- **The Activity bar never moves.** "Activity — Idle · last: preparation · Club One → done" is identical in all eleven captures, including ones where a decision, a mark, and an error just happened. It occupies the same bottom strip as the one line that does change, and contributes nothing at the moment it would matter.
- **Shrinking the window loses the job before the chrome.** Top navigation and the event selector survive at every size tested. The actual work disappears in stages: card footers/decision buttons first (S09, 800px), the focused card's identity next (S10, 720px), then the entire Decide panel and Nearby list (S11, 720px Inspect) — with no scroll cue or affordance at the smallest size suggesting any of it still exists.
- **One fact, four labels.** A clip's position in capture order reads "C01" on the grid card, "Capture 1" in the Inspect sidebar, and "1 of 32" in the Inspect header — plus the separate, adjacent "0 of 32 reviewed" progress count. None cross-reference.
- **ID gaps with no explanation.** Visible IDs across the packet: 2557, 2558, 2560, 2561, 2562, 2564, 2566. 2559, 2563, and 2565 never appear, and nothing on any screen accounts for the gap.
- **Same key, two names.** The persistent footer calls "U" "clear"; the full shortcut modal (S05) calls it "Return to Undecided."
- **Event identity is thin and inconsistent.** "Club One" is the only value ever shown for "which event," with no descriptive name. The Ingest header (S06) instead reads "New event · draft" in the same slot — the Help panel (S07) explains this is intentional, but that explanation is three clicks from the screen where the question actually arises.
- **Amber/gold carries four meanings at once** in Inspect (S02–S04): active app tab, active sidebar tile, video focus frame, selected decision. Only position distinguishes them.
- **Trust copy repeats near-verbatim** across Review ("decisions remain yours"), Ingest ("You make every Review decision," "Originals unchanged," "Nothing uploaded"), and Settings ("Cutting Board works locally and leaves every editorial decision to you") — established once, then re-stated on every screen at the expense of other information.

### Top 5

1. **Fix the Highlight → mark-moment round trip.** (S02, S03, S04) Auto-advance moves the editor off a just-marked-Highlight clip before they can mark it; nothing anywhere flags a Highlight clip as still needing its moment. This is the one action that differentiates this tool from a plain sorter, and it's the one most likely to get skipped under speed.
2. **Confirm the marked moment where the editor is already looking.** (S02 vs. S03) The Current Clip panel is unchanged by marking; the only proof is a transient bottom-left sentence and a scrubber position indistinguishable from the playhead. Put "Moment: 0:02.50" as a persistent line next to Decide.
3. **Stop losing the decision controls at smaller sizes.** (S09, S10, S11) Card footers, then card identity, then the entire Decide panel disappear as the window shrinks, while navigation chrome survives untouched. Preserve the job before the wrapper.
4. **Differentiate success, error, and routine status.** (S03, S04, S05) One small, identically styled line carries all three, next to an Activity bar that never changes regardless of what just happened.
5. **Route "Settings" to settings.** (S08) A "settings and machine check" breadcrumb opens a first-launch rehearsal wizard with no visible settings content, for an editor who already has a real event loaded.
