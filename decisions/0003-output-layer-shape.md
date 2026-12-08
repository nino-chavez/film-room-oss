# ADR-0003 — Output layer ships in the local web app; native and hosted are trigger-gated

**Status:** accepted · 2026-07-17
**Context:** the output-layer design (`docs/content/output-layer-design.md`, via
`feedback/archive/2026/07/17/2026-07-17-output-routing.md`) raised the app-shape
question: hosted app, local web app, or native macOS app? Also raised: what
document class governs this slice.

## In plain words

**Delivery goes in the app we already have; a Mac app can wait**

The screens for handing work over go into the web app that already runs on the operator's own computer. No second program to build or learn. Footage, the analysis, and the finished clips all stay on that machine — putting them online is not a "later" option, it is rejected, because every rival is already online and blind to the sport, and that is the whole reason this exists. A real Mac app is a packaging job, not a new ability, and we would only do it the day the tool goes to a second person. Websites and social accounts are where finished clips go; this tool sends to them and never becomes one. One thing we found along the way: the screens were never the slow part. What needs work is the part that runs long jobs in the background — starting them, showing progress, and letting you cancel.

## Decision

1. **The Deliver surface ships in the existing localhost web app** (`pipeline/serve.py` + `queue.html`). No new runtime.
2. **Substrate, analysis, and renderers stay local** — reaffirms ADR-0001. A hosted substrate is not a deferred option; it is rejected: the initiative's whitespace claim is "every sports-capable option is hosted; every local option is sports-blind" — hosting is the one shape that erases the position.
3. **Native macOS is a packaging decision, not a capability decision.** Trigger: distribution of the *tool* to a second user (no-terminal startup, signed app). The UI being browser-rendered makes a Tauri/WKWebView wrap mechanical when that day comes. Wideframe ($100/mo, Apple-Silicon-native, local) is the existence proof for the commercial endgame; it is not tomorrow's work.
4. **Hosted surfaces carry deliverables only** — the letspepper album site and social platforms are where artifacts go; film-room exports to them and never becomes them.
5. **Document class for this slice: PRD-lite design brief inside Stage 7 iterate.** Promotion trigger: the first time film-room is shown to a second person as a product, the output layer re-enters Blueprint as a midstream slice (diagnose → prescription → gates) with a full PRD. Until a second audience exists, heavier ceremony is cost without a reader.

## Addendum (2026-07-17, operator pushback on stack balance)

The operator asked what balances speed-to-launch vs performance vs scalability, and whether in-browser is optimal for the UX **orchestration** layer. Resolution: split view from orchestration.

- **View = browser, and that's optimal, not just expedient.** `<video>` is hardware-decoded AVFoundation; a native shell rides the same decoder. The review/deliver UI stays vanilla HTML/JS served locally.
- **Orchestration = the local Python server, which must grow up.** Today's gap is real but server-side: no job queue, no progress, no cancel, no artifact registry — renders are fire-and-forget subprocesses. S2 (Deliver tab) is therefore a *job system* with a UI, not a UI with buttons: `jobs` table in the existing SQLite + worker running render/analyze subprocesses + SSE progress endpoint. The browser was never the orchestrator candidate; compute (YOLO/ffmpeg) already lives in native processes.
- **Scalability routes through existing seams** (HTTP API, SQLite+files, JSON export, pluggable-backend P-11) — none depend on the shell.
- **Known near-term perf hotspot is the grid, not the stack**: 347 `<video preload="metadata">` cards hold decoder sessions. Fix in-browser (poster thumbnails + intersection-lazy mount) before the 234-clip review pass.
- **Promotion triggers**: stdlib server → framework server when the orchestrator needs websockets/auth/uploads; browser → Tauri wrap on tool distribution (unchanged); substrate never leaves the machine (unchanged).

## Consequences

- S1–S5 build against `serve.py`/`queue.html`/`filmroom.py` directly; no framework or app-shell migration.
- Any future "should this be an app?" question resolves by checking the triggers in (3) and (5), not by re-arguing shape.
- If the native trigger fires, the wrap must not fork the UI: one HTML surface, two shells.
