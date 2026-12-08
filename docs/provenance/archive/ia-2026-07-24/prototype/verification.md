# IA prototype verification

Date: 2026-07-24

Source boundary:
`3e5d3a411767639355cccc00c95316783fbc15e2`

Surface:
`docs/provenance/archive/ia-2026-07-24/prototype/index.html`

The prototype was served only on loopback and exercised in a desktop browser.
It did not connect to Film Room runtime, media, operator profiles, jobs, or
Blueprint evidence.

## Interaction results

| Scenario | Result |
|---|---|
| Change active event from **Northside Finals** to **Friday Pool Play**, then open Deliver | PASS — window title, scenario readout, stage eyebrow, and active selector all changed to Friday Pool Play. |
| Move from Deliver to Handoff | PASS — the same active event remained in the title and Handoff. |
| Deliver artifact ownership | PASS — proposed mode visibly contains reviewed clips, highlight reel, private event report, and caption drafts; the hidden current-only clip-map action is not visible. |
| Handoff artifact ownership | PASS — proposed mode visibly contains clip map, editor folder package, and source-reference check; no reel, report, or caption action is visible. |
| Library exception | PASS — Library changes the persistent scope to **All events** and the window title to **Film Room — Library**. |
| Library → event stage | PASS — opening the Northside clip in Deliver sets **Northside Finals** as the active event and title before entering Deliver. |
| Contextual Settings route | PASS — **Set delivery identity** opens Settings with **Back to Deliver**. |
| Deep-scroll recovery | PASS — at internal Settings scrollTop 535, the return bar remained at the top of the app scroll surface. |
| Settings return | PASS — returning restored Deliver, **Northside Finals**, and the event-aware title. |
| Trim & Color discovery | PASS — activating the selected-clip edit summary opened **Trim & Color** and moved keyboard focus to `trim-in`. |
| Current/proposed comparison | PASS — current mode restores the static title, removes shared event scope, uses **Publish**, and exposes the current **Choose the handoff / Export clip map** duplication. |

## Layout results

At an explicit 1440×900 viewport:

- no horizontal overflow;
- native/mock app header ended at y=202;
- the populated Review working surface began at y=266;
- only 64 pixels of page context appeared between app header and working
  surface, inside the 150-pixel target.

At an explicit 1280×720 viewport:

- no horizontal overflow;
- workflow stage controls and scope control were visible in the header;
- **Analyze footage** was visible within the viewport;
- the contextual **Review setup** recovery action was visible within the
  viewport; and
- the collapsed six-stage analysis explanation preserved repeat-use density.

At a 640×360 high-zoom-equivalent viewport:

- document client width and scroll width were both 625 pixels;
- no page-level horizontal overflow remained;
- workflow stage controls and active-event scope remained present; and
- Review switched to the stacked one-column workspace.

This is a structural approximation only. Exact 200-percent native zoom remains
an exact-package verification item; this prototype does not relabel that
existing human/accessibility gate.

Browser console result: zero error or warning entries.

## Open operator review

Mechanical verification does not settle:

- whether **Deliver** is the right word;
- whether the active-event scope is immediately understood;
- whether the output-stage distinction is meaningful to a creator;
- whether the current Cutting Room accent feels native enough; or
- VoiceOver quality in the exact package.
