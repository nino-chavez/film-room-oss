# ADR-0010 — The desktop design pass runs now: its trigger fired

**Status:** accepted · 2026-07-21 · operator-adjudicated (G0 decision sheet, this date)
**Context:** `docs/content/tool-ux-design.md` §Still-missing deferred the full design pass (signal-frontend-designer Triad + a real design system) behind "the same second-person trigger as ADR-0003's PRD promotion." That trigger fired 2026-07-20 — the Club One director demo is, verbatim, "the first time film-room is shown to a second person as a product" (`research/current-state/club-one-director-interest.md`). The PRD half of the trigger was honored (ADR-0007 midstream redeclaration); the design-pass half had neither a recorded run nor a recorded skip. This ADR closes that gap: the pass runs, as the D-series (`docs/content/desktop-experience-plan.md`).

## In plain words

**The app now gets the design work we deliberately postponed, because a buyer is about to see it**
When only its builder used this app, spending effort on visual polish was waste,
and we wrote down exactly what would change that: someone else using it. That
happened — the Club One director was shown the app as a product. So the
postponed work is now owed: one visual language instead of sixteen hand-copied
button styles, screens that say something when they are empty or broken instead
of going blank, real Mac behaviors (a menu, folder pickers, drag-and-drop), and
a video player that belongs to the app instead of the browser's. Nothing about
what the app does changes — this is the difference between a workshop jig and a
product someone is asked to pay for.

## Decision

1. **Scope is codification, not rebrand.** The pass codifies the existing dark idiom into a system — DESIGN.md rule 1 ("match the existing product") binds the design candidates. The product's look survives; its sixteen button recipes do not.
2. **Tokens live in `packages/design-tokens` as a dark/desktop scheme,** with the tokens.json → CSS codegen the package README already promises finally built. One token infrastructure serves portal (light) and desktop (dark); `pipeline/doc_style.py` stays a deliberate print fork.
3. **Pages progressively enhance under the shell.** When `window.__TAURI__` exists, native affordances (pickers, drag-and-drop) appear; in a plain browser the same pages keep typed paths. The browser fallback is a dev-rig surface — a DMG install has no :8765 console.
4. **Native-desktop grammar source is macOS HIG + the operator's daily tools.** The media-tool teardown (`research/competitive/analogous-media-production-tools.md`) never covered menus, file dialogs, or drag-and-drop — a named research gap, closed by the D3 affordance list rather than a new research phase, because these are convention-track behaviors every Mac app shares.
5. **Human gates run for real.** G1 = operator picks from 2–3 developed design directions served at `/design` on live APIs (the mock-pass pattern). G2 = encounter walk of the restyled app. G3 = cold walk #2 on the rig. G4 = transport encounter walk before any event build, with the tournament rate as acceptance. Dispositions land in `feedback/` per the steering loop.

## G0 adjudications (operator, 2026-07-21)

1. **Segmentation QA refiles into Review as a third mode** (triage / curate / QA). This SUPERSEDES ADR-0004 adjudication 3's default (QA behind the rail drawer's history page). The revisit condition recorded there — "after the job system lands" — fired when the rail/Jobs demotion shipped. Implementation lands with D2's restyle of Review; the rail drawer keeps job history only.
2. **Titlebar stays native.** No overlay traffic lights, no drag-region markup, no extra capability. Lightroom and Resolve ship standard bars; a pro tool does not need chrome tricks to read as native.
3. **"Save as selection" gets wired** (D2): append-only `selections` table storing named facet-state; list + apply in Library. Grammar delta 3's demand, and the dead `cursor:not-allowed` stub fails the buyer demo either way.

Not re-opened (each rides its already-adjudicated trigger): role-chord placement (tournament measurement), /classic retirement (first clean event), 4x compilation pacing (operator veto), brand-kit editor R7 (first client deliverable).
