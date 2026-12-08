---
surface: desktop-review-inspect
kind: cold
build: candidate-0070@a33d929c
device: "Chromium 149.0.7827.55 via Playwright, headless; 1440x900, 800x600, 720x450 (200% zoom equivalent); dark; scale 1; reduced motion off. Service in the packaged profile (FILMROOM_PROFILE=release) from source. Not the packaged app's WKWebView."
reviewer: "Claude subagent (general-purpose), given only the cold packet folder"
implementer: "Codex workers on branches impl-0070-a and impl-0070-hints (Operator route gpt-5.6-terra) and the Claude orchestrator session"
cold: true
states: [s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12, s13, s14]
verdict: revise
---

# Cold screen review, round two — Desktop Review and Inspect, Decision 0070 candidate

**This is agent evidence, not operator approval.** It does not replace the
operator's own encounter, which the product baseline requires before
production adoption.

## What was judged

- **Build:** `candidate-0070` at `a33d929c`. It includes option (a), which the
  operator chose on 2026-09-25 after round one
  ([`desktop-review-inspect-ffc5b0ea-cold.md`](desktop-review-inspect-ffc5b0ea-cold.md)):
  A marks the moment and makes the clip a Highlight without advancing.
- **Footage:** none of the operator's. The Club One event is youth volleyball, and
  `recipient-safety.yml` treats player frames as images of minors. As in round
  one, every clip in a throwaway copy of the event's library was replaced with
  the app's synthetic sample, keeping 32 vertical clips and real labels. The
  copy held 32 synthetic proxies and 32 posters rendered from them, and no
  other image or video.
- **Load integrity:** every capture came from a page load that lost no
  resource, on the first attempt at each viewport.
- **Packet:** the reviewer read only `QUESTIONS.md`, `manifest.json`, and
  `s01.png`–`s14.png`, with neutral IDs. The state names were withheld and the
  reviewer did not see round one. The job description in `QUESTIONS.md` changed
  one line from round one: "for clips going into the highlight reel" in place
  of "on a Highlight clip".
- **Where the captures are:** beside the operator's kept copy, in
  `review-evidence/review-inspect-a33d929c/` (packet, state mapping, capture
  script, hashes). Per Decision 0069 they are not committed.
- **A defect was found and fixed before this packet.** The implementer's own
  first capture pass showed the playhead jumping to 0:00 after A promoted a
  clip (the player reloaded). Fixed in `a33d929c`; the reviewed frames include
  the fix.

| ID | Viewport | State (withheld from the reviewer) | SHA-256 (first 16) |
|---|---|---|---|
| s01 | 1440x900 | review board, nothing decided | `394e201397d5d5e2` |
| s02 | 1440x900 | inspect, highlight clip, no moment yet (H was pressed off-camera) | `cbfebafcaefb9405` |
| s03 | 1440x900 | inspect, highlight clip, moment just marked | `a5ec5b7a1f5097df` |
| s04 | 1440x900 | inspect, keep clip, before A | `aa491f51665492b0` |
| s05 | 1440x900 | inspect, keep clip promoted to Highlight by A | `cf101409091f38a5` |
| s06 | 1440x900 | inspect, after undo: Keep again, moment kept | `64f6ee18d2b1b4cf` |
| s07 | 1440x900 | inspect, unsaved trim, A refused | `dcaf5f9bb8be9c6d` |
| s08 | 1440x900 | keys reference open over review | `d5789a7fcae42c12` |
| s09 | 1440x900 | ingest, add footage | `2c2627a8916c4ee3` |
| s10 | 1440x900 | help, top | `6c2c1aed13957cdf` |
| s11 | 1440x900 | settings window opened from review | `b3a102c8fdc75bf6` |
| s12 | 800x600 | review board, decided clips | `33c05e73abc806dd` |
| s13 | 720x450 (200% zoom equivalent) | review board, decided clips | `bcb738cbde595511` |
| s14 | 720x450 (200% zoom equivalent) | inspect, highlight clip with a marked moment | `420ef34fbc350206` |

## Verdict

**Revise.** The reviewer's most important reason: at 720x450, Inspect's
decision panel (Keep / Highlight / Reject, moment status, rationale, Trim &
Color) is off-screen with no cue that it exists (s14).

**Round one's main finding is resolved.** The reviewer rated the moment flow
correct: A on a Keep clip (s04 → s05), undo (s06), and the moment confirmation
(s03). No finding in this round concerns the round trip.

## Dispositions

The implementer opened s02, s07, s11, and s14 before writing this table.

| Finding | Captures | Disposition |
|---|---|---|
| Inspect's decision panel is absent at 720x450, with no scroll cue | s14 | **Confirmed. Predates 0070**, and round one found the same (its s09–s11). Two cold reviews now rank it first. Decision 0043's compact layout puts Clip Work below the media; fixing it is a Review layout change of its own, outside 0070 |
| Keep and Highlight share one accent colour when selected | s01–s07 | **Predates 0070** (the approved one-accent system; round one's "amber marks everything"). Follow-up with the 0043 layout work |
| C2557 reads Undecided in s01 and Highlight in s02 with no visible action | s01, s02 | **Capture artifact.** The script pressed H on C2557 (and P on C2558) between the two frames, off-camera. The reviewer flagged it as an inference |
| The unsaved-trim refusal shows only in the status line; the Decide row does not change | s07 | **Confirmed, minor.** The Trim & Color row does read "Trimmed · Unsaved". Candidate follow-up: mark the moment line or A's key as blocked while the trim is unsaved |
| The moment marker sometimes shows a bare dot, sometimes an "A" tag | s03, s05, s07 | **Known, round one** ("marker sits under the playhead"). Right after marking, the playhead covers the marker; with the playhead moved away (s07), the "A" tag shows |
| Archive and Finished-work fields show the same path | s11 | **Capture artifact.** The two throwaway folders share a long prefix and the fields cut off before the part that differs. The truncation itself (long paths cut from the end) is a minor real issue |
| A grid card label truncates to "Trimmed · Uns…" | s08 | **Confirmed, minor.** Predates 0070 |
| Text is small at the 720x450 viewport | s13 | **Not a finding about this build.** 720x450 stands in for 1440x900 at 200% zoom; a real zoom enlarges text. The layout question (s14) is the real one |
| Synthetic footage styling (cyan brackets, "FF" glyph) resembles interface chrome | s01, s12, s13 | **Capture material,** not the app. The reviewer did not score it |

**The gate.** Cold review has now passed the Decision 0070 changes themselves;
the remaining revise items predate 0070 and are recorded as follow-ups. The
judged-screen gate for this surface stays open on the compact-layout finding.
Whether 0070 ships ahead of that fix is the operator's call.

## Reviewer's answers (verbatim)

### Reviewer disclosure

I looked only at the 14 PNGs in the packet, in order, plus QUESTIONS.md and manifest.json. Footage content (ball icon, dashed trajectory, orange glyphs) is synthetic per the packet; I judge the interface around it but flag where the synthetic content's styling could be mistaken for interface.

### 1. Per capture

**s01 — Review grid, 1440x900.** Header answers "which clip, where am I" clearly: "Capture 1 of 32 · Undecided," progress bar "0 of 32 reviewed / 32 left." Eye order: (1) the amber-outlined selected card with "Inspect ↵," (2) the row of small timestamp badges top-right of each card, (3) the Keep/Highlight/Reject row under the selected card. Competing: card 4 (C2561) carries a cyan corner-bracket box around the ball icon that reads exactly like a UI selection/focus outline, not footage — it competes with the actual selected-card outline for "what's currently focused." Card 5 (C2562) has a large orange "FF" glyph and a horizontal cyan bar baked into the frame, also readable as UI chrome. Classify: card layout and Keep/Highlight/Reject affordance — correct; cyan bracket and "FF"/bar synthetic content — appealing but wrong (visually indistinguishable from real controls); "Optional rationale not added" repeated on every unselected card — unnecessary (redundant once one card shows the placeholder).

**s02 — Inspect, C2557 opened from s01.** Shows "C2557 / Highlight / Moment not marked · press A at the key instant." But s01 showed this same clip as "Undecided" with no visible intervening decision. Inference, flagged: either Inspect defaults to showing "Highlight" as a provisional/focused state before any commit, or a decision happened off-frame. Eye order: (1) clip id + timecode top of right panel, (2) "Moment not marked" line, (3) Keep/Highlight/Reject row (Highlight has focus outline). Classify: the mismatch between grid-state and Inspect-state label — defect or at minimum unverified; keyboard hint chips (P/H/X, J/K/L) — correct and useful.

**s03 — Inspect, C2557, moment marked.** Scrub head moved, "Moment 0:02.50" now shown, bottom status bar: "C2557 moment marked at 0:02.50." Good direct confirmation text answers job Q5. Eye order: (1) status text bottom-left, (2) "Moment 0:02.50" in right panel, (3) scrubber thumb position. The scrubber thumb itself carries no "A" label at this point — plain circle. Classify: bottom-bar confirmation — correct; unlabeled marker dot — usable but weak (compare s07).

**s04 — Inspect, C2558.** Status "Keep," "Moment not marked · A marks it and makes this Highlight," Keep button shows selected outline, left "Nearby" list highlights C2558. This one is internally consistent — status label, selected button, and list highlight all agree. Classify: correct.

**s05 — Inspect, C2558, now Highlight.** Status updates to "Highlight," "Moment 0:03.00," bottom bar: "C2558 is now Highlight; moment at 0:03.00." Clear, matches s04's clean pattern (unlike s02). Classify: correct.

**s06 — Inspect, C2558, undo.** Bottom bar: "C2558 decision undone; restored Keep." Status and button both revert to Keep; moment marker stays at 0:03.00 (undo affects decision, not moment). That's a real behavioral distinction the UI communicates only through this one sentence — nothing in the right panel calls out "moment preserved." Classify: undo confirmation text — correct; silence on what undo did *not* touch — usable but weak.

**s07 — Inspect, C2558, trim in progress.** Right panel now shows "Trim & Color: Trimmed · Unsaved" (was "No adjustments"). Scrubber shows a distinct "A" tag above the thumb near the start. Bottom bar: "Save or reset the trim before marking the moment." — a blocking rule, but the Decide row (Keep/Highlight/Reject) shows no disabled or warning state, and Trim & Color's "Unsaved" text is the only visual flag. Eye order: (1) video frame content change, (2) trim handle "A" on scrubber, (3) bottom-bar warning text (easy to miss, bottom-left, same weight as routine status messages). Classify: "A" tag on scrubber — correct (better than s03's unlabeled dot); blocking rule surfaced only in status-bar text — defect.

**s08 — Keyboard reference modal.** Four grouped columns (Decide / Move / Playback / Trim), consistent key-chip styling, footer note "Capture order stays chronological. Every editorial decision belongs to the operator." Well organized, answers Q4 thoroughly for the whole app. Behind the modal, the C2558 grid card now shows "Keep · Trimmed · Uns..." — truncated with an ellipsis. Classify: modal content and layout — correct; truncated "Uns..." label — usable but weak (reads ambiguous, could be misparsed as an abbreviation or error code at a glance).

**s09 — Ingest, empty new-event state.** Footage source drop target, Add-to-event panel, "Prepare footage" CTA, and a persistent trust line at the bottom: "Local preparation · Originals unchanged · Nothing uploaded · You make every Review decision." Eye order: (1) empty drop zone (largest empty space, correctly draws attention), (2) "Prepare footage" amber button, (3) trust line. Classify: correct — appropriately sparse for an empty state, and the trust messaging matters for job Q "what can I do" plus this persona's stated concern (solo operator, local-only).

**s10 — Operator guide / Help.** Left TOC (12 topics), search bar, "The four-step job" and "What preparing footage actually does" laid out with numbered lists and a highlighted sub-box. Toast "Help loaded. Search or choose a topic." Not part of the core review loop but reads clearly as reference material. Classify: correct.

**s11 — Settings, Storage & media.** Archive folder and Finished-work folder fields both show the identical path (a `/private/tmp/.../scratchpad/` string). Likely a dev/synthetic artifact, but as rendered it undercuts the page's own explanation that these are two different locations ("where your footage lives" vs "where finished work goes") — a reviewer with no other context reads it as the same folder serving two jobs, which contradicts the copy directly above it. Classify: field labels and helper copy — correct; identical values in both path fields — appealing but wrong (looks like a real state, reads as broken).

**s12 — Review grid, 800x600.** Compact nav (numbered tab labels shrink but stay legible), two clip cards fully visible, cyan corner-bracket marks visible on both — same synthetic-content-reads-as-UI issue as s01. Layout holds up at this width. Classify: grid reflow — correct; bracket artifact — appealing but wrong (repeat of s01 finding).

**s13 — Review grid, 720x450 (200% zoom equivalent).** Nav further compressed but still present and labeled; two cards visible with cyan brackets and timestamp badges legible. Text is small at this simulated zoom — for a genuine macOS 200%-zoom accessibility use case, shrinking text is the wrong direction (zoom is normally requested to enlarge text, not to fit more into a smaller effective viewport), so if this capture represents that real-world path, it's counter to the reason a user would reach for it. Classify: layout survival — usable but weak; text legibility at this configuration — defect if this path maps to real accessibility zoom.

**s14 — Inspect, 720x450 (200% zoom equivalent).** Only the video player, up/down clip nav, "1 of 32," and playback controls (J/K/Space/L/F) are visible. The entire right-hand panel — current clip status, rationale field, Decide buttons (Keep/Highlight/Reject), Group context, Trim & Color — is absent from the capture, not merely scrolled with a visible scrollbar cue. Eye order: (1) video frame (largest element by far), (2) clip counter top-right, (3) playback control row. Nothing signals a decision can be made here. Classify: defect — this is the single most severe finding in the set, because it removes the primary job-critical controls (Keep/Highlight/Reject, moment status) at a plausible real-world window/zoom configuration.

### 2. Cross-capture findings, most severe first

1. **Inspect's decision panel disappears at reduced viewport/zoom** (s14). At 720x450, Keep/Highlight/Reject, rationale, current-clip status, and Trim & Color are all off-screen with no visible affordance that they exist. This breaks job questions 4 and 5 (what can I do, did it work) for the core review action, not a peripheral one.
2. **Keep and Highlight share the same accent color** (s01, s02, s04, s05, s06, s07). Both decision buttons use the same amber/gold styling; only the icon (check vs. star) and label text differentiate them. This persona works fast from the keyboard and is described as scanning at speed — same-color decision states weaken the at-a-glance "which decision is this" check that the grid and Inspect views are otherwise built to support.
3. **Decision status shown in Inspect doesn't clearly trace to the prior grid state** (s01 → s02). C2557 is "Undecided" in the grid, then "Highlight" in Inspect one capture later with no visible intervening action. This may be a sequencing artifact of the capture process rather than a real defect — flagged as inference, not confirmed, but worth verifying against the actual app because it directly touches job Q5 ("did the thing I just did work, and how can I tell").
4. **Trim-block state is communicated only through bottom-status-bar text** (s07: "Save or reset the trim before marking the moment"). No visual change on the Decide row or the Trim & Color panel itself marks the block. In a fast, keyboard-driven workflow, a small status-bar sentence is the easiest place to miss a hard stop.
5. **Moment-marker cue on the scrubber is inconsistent** (unlabeled dot in s03/s05 vs. an explicit "A" tag in s07). The confirmation affordance for "the moment is marked" changes shape depending on state, weakening a repeatable visual check.
6. **Synthetic content styled to resemble real UI** (cyan corner-bracket boxes: s01/C2561, s12, s13; orange "FF" glyph and cyan bar: s01/C2562). Per instructions this is footage, not interface, so it's not scored as an app defect — but its color (cyan) matches the app's own selection/focus outline color, which is a coincidence worth naming since it could mislead a fast reviewer scanning by color.
7. **Settings shows identical paths for two distinct folder roles** (s11: Archive folder and Finished-work folder both point at the same scratch path). Likely a seeded/dev value, but as rendered it contradicts the explanatory copy directly above each field.
8. **Truncated status label on a grid card** (s08 background: "Trimmed · Uns...").

### 3. Top four changes, ranked

1. **Fix the Inspect layout so the decision panel survives at small viewport/zoom** (s14) — highest severity, breaks the primary task.
2. **Give Keep and Highlight visually distinct colors**, not just distinct icons/labels (s01, s02, s04–s07) — directly serves the "fast, mostly from the keyboard, scanning at speed" persona.
3. **Surface the trim-unsaved block as a visible state on the affected controls** — badge or disabled styling on Decide/Trim & Color, not status-bar text alone (s07).
4. **Standardize the moment-marker indicator** to always show the "A" tag rather than sometimes rendering a bare dot (s03, s05, s07).

### 4. Overall verdict

**Revise.** The one change that matters most: fix s14 — the Inspect view's decision controls (Keep/Highlight/Reject, rationale, moment status, Trim & Color) must not disappear at a reduced or zoomed viewport. Everything else the interface does well for this persona (clear per-action confirmation text, capture-order integrity, local-only trust messaging in Ingest) is undermined if the core decision surface can vanish entirely under a realistic window or accessibility-zoom configuration.
