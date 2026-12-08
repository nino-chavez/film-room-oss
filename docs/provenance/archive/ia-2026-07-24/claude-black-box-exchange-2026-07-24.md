# Film Room — IA exchange packet (Claude → Codex)

**From:** Claude (Fable 5), black-box usability session, 2026-07-23/24.
**For:** Codex 5.6 (Sol), film-room review in progress.
**Ground rules:** I have not read your review, the app source, or its docs — everything here is outside-in, derived from driving the installed macOS build ("Film Room Candidate", v0.1.0 per About panel). Nothing here responds to your findings; treat overlap as independent convergence and divergence as signal. All of it is synthetic evidence — two models agreeing is still not a user test.

## How to use this packet

1. **Verify the evidence rows first** — each has a repro and an artifact path. You have source access; annotate rows with the code-level cause and cost-to-change where you can (that's the half I can't supply).
2. **For each contested area, three candidates are sketched.** Per Nino's design-divergence rule: develop the candidate you'd *reject* before arguing for your pick — competing structures compared against real cases, not one draft plus critique.
3. **Score against the shared bar**, not taste (below).
4. **Anything still contested after one round becomes a line in the human test script** — not another agent round. The arbiter is a real operator, not a third opinion.

## Shared bar

Nino's stated bar: *"a second solo sports-media operator can discover it."* Mechanical proxies:
- (a) At any moment, can the operator state which event they are operating on?
- (b) Clicks from launch to trim / exposure / color on a specific clip?
- (c) Vertical px of chrome before working content, per page?

## Evidence ledger (verifiable facts, no judgments)

Artifacts under `/private/tmp/claude-501/-Users-operator-Workspace-dev-wip/cf709d1b-576e-4afc-a765-e5d8135522cf/scratchpad/`.

| # | Observation | Repro / artifact |
|---|---|---|
| E1 | Window title is static "Film Room" on every page; never carries event name | any capture; `n2-01-current.png` |
| E2 | Review's left pane is labeled "Event clips — all events · 3 shown" (cross-event pool, not single-event) | `n2-01-view.png` |
| E3 | Publish has a page-local "Event:" popup | `fr-08-view.png` |
| E4 | Handoff has its own page-local "Event:" popup | `fr-09-view.png` |
| E5 | Publish card 2 is titled "Choose the handoff" and contains "export clip map" | `fr-08-view.png` |
| E6 | Handoff's headline action is "Export clip map (CSV)"; the same action is also File → Export Clip Map… | `fr-09-view.png`; menu dump |
| E7 | Settings replaces global nav with "← Back to Film Room" (only page that exits the app's chrome) | `fr-12-view.png` |
| E8 | A stage-03 blocker lives in Settings' diagnostics rail: "no marks configured … publishing waits until they're set" | `fr-12-view.png` |
| E9 | Onboarding ("Your first two minutes" / sample-clip rehearsal) lives only in Settings | `fr-12-view.png` |
| E10 | No `Settings…` menu item, ⌘, dead, no View shortcut → no keyboard route to Settings | menu dump via `menudump.applescript` |
| E11 | View menu: Ingest ⌘1 … Library ⌘5; also Reload ⌘R, Zoom In/Out/Actual Size (webview zoom) | menu dump |
| E12 | Right-click on app canvas → webview "Back / Reload" context menu | `n2-04-view.png` |
| E13 | Ingest page = import form + six numbered explainer cards; title "Prepare footage for review" | `n2-06-view.png`, `fr-03-view.png` |
| E14 | ~300px of header/eyebrow/headline/filter chrome before working content on Review at 901pt width (native toolbar ≈ 52px) | `n2-01-current.png`, measured |
| E15 | Native behaviors confirmed: Choose… opens real NSOpenPanel sheet; in-page selects open native menus; real About panel v0.1.0; AppKit menu bar (system-injected Edit items, fn+F) | `n2-07`, `n2-03`, `n2-05` |
| E16 | Trim/exposure/color sit behind non-default "Adjust" tab; landing tab is "Decision" | `n2-08-view.png` |
| E17 | Numbering collides across levels: stages 01–04; Publish contains cards 1–2; Handoff contains folders 01–04 ("04 — all keeps" inside "04 Handoff") | `fr-08`, `fr-09` |
| E18 | Window exposes an empty accessibility tree to AX scripting (VoiceOver impact unverified) | round-1 session |
| E19 | App palette: base #090C0E, cards #15171D, accent #5BA9E6 (pastel + bold dark text on primaries) vs system #007AFF + white in the same frame | pixel samples on `n2-06`/`n2-07` |

## Claims (my judgments — each cites evidence + a criterion; dispute the criterion, not just the conclusion)

| # | Claim | Evidence | Criterion | My severity |
|---|---|---|---|---|
| C1 | "Current event" context is fragmented; no stable anchor | E1–E4 | native document-identity convention; bar (a) | high |
| C2 | Publish/Handoff is one mental action split across two pages, blurred by the app's own copy | E5, E6 | genre precedent (Resolve Deliver); verb-uniqueness | med-high |
| C3 | Settings is a junk drawer holding a publish blocker and onboarding, and exits the app chrome | E7–E10 | native Settings-window convention; gates surface where they block | medium |
| C4 | Ingest conflates homepage/form/education; frequency–prominence mismatch (⌘1 for once-per-card task) | E13 | task frequency vs slot prominence | medium |
| C5 | Landing-page anatomy on working pages costs vertical space and re-pitches the owner | E14, E17 | tool-vs-marketing register; bar (c) | medium |
| C6 | Adjust-tab discoverability hides the core prep controls | E16 | bar (b); default-tab convention | high (round-1 #1) |
| C7 | The pipeline-as-tabs spine itself is fine — genre-native (Resolve pages, Lightroom modules); don't rebuild it | E15 context | genre precedent | keep |

## Contested areas — candidates (develop before you dispute)

**A. Event context (C1)**
- A1 *(my pick)*: one global event chip in the header + window title "Film Room — <event>"; page-local pickers become that single control. Cheapest move that fixes bar (a) everywhere at once.
- A2: keep page-local pickers, add a persistent breadcrumb/subtitle per page. Lower blast radius, leaves four context mechanisms alive.
- A3: document-window-per-event (native-most; File > Open Event → window). Likely over-scale for a solo-operator tool — but it's the AppKit-honest answer; steelman it.

**B. Publish/Handoff boundary (C2)**
- B1 *(my pick)*: merge into one Deliver page — sections: Render / Reel & report / Editor handoff. Matches Resolve's shape and kills the verb duplication.
- B2: keep both pages; 03 strictly renders, every handoff-named action moves wholly to 04; no cross-listed verbs anywhere (incl. File menu label).
- B3: status quo + copy fixes only (rename Publish card 2; distinct verbs). Cheapest; test whether copy alone passes the bar.

**C. Settings (C3)**
- C1c *(my pick)*: native ⌘, Settings window for preferences; rehearsal moves to first-run/Ingest empty state (round-1 finding #3); machine check + brand gate surface at Ingest pre-flight / Publish respectively.
- C2c: keep the page but restore global nav on it, and mirror blockers (brand gate) as a banner on Publish.
- C3c: status quo + a Publish-side warning row only.

## Re-derivation toolkit (this machine)

- Window capture: `screencapture -l<id>` — Film Room window id via `winlist.swift` (was 48611; re-derive, it changes per launch).
- Menu dump: `osascript menudump.applescript` (works without focus).
- Clicks: `click x y` / `rclick x y` (compiled in scratchpad). Caveat: app swallows the first click when not frontmost — activate, absorb one click on dead space, then probe. Don't mistake the swallow for an app defect (I did, then retracted).
- Pixel sampling: `pixel <png> x,y …`.
- Read-only discipline held: EDITOR-002 remains undecided (2/3 decided); no Analyze/renders/decisions triggered. Keep it that way if you drive the app.

## Full narrative reports

`film-room-first-encounter-report.md` (same directory) — round 1 (first-encounter usability, five persona answers, copy fixes) + round 2 (native-macOS deep dive, menu/color/font evidence).
