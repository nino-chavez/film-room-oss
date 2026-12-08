# Decision 0027 — make analysis legible as preparation, not judgment

Status: accepted for the isolated analysis-guidance candidate based on exact
product base `d6fe40fb967accae0ad1b16ecebefea44897ca3e`.

## Context

Film Room's functional sequence was present, but a cold operator still had to
infer the product:

- Setup said footage was “prepared” without naming the useful work performed.
- Ingest exposed implementation stages such as features, scoring, and detector
  tags instead of the review media and ordering they produce.
- Review exposed “beauty/story arms” and a “strongest” sort before explaining
  that the signals are experimental starting points rather than verdicts.
- Help named proxies and a ranker but did not explain the measured signals or
  their limits.
- The layout separated workflow destinations but did not visibly connect
  analysis output to the operator's decision and downstream deliverables.

The comparable-app audit consistently favors a legible job map, a dominant
current action, visible progress, and human approval before consequential work.
Wideframe's task/review boundary is especially relevant, while Lightroom,
Premiere, Resolve, CapCut, Descript, and Traktor reinforce stable task context
and explicit source/output structure.

## Decision

1. The desktop experience must visibly express **camera card → Film Room first
   pass → operator decision → local output or editor handoff**.
2. Ingest presents the source as Input, analysis as Film Room's first pass, and
   the library result as a ranked review queue. The source form and Analyze
   action remain one connected work card.
3. Progress labels name operator-visible results—Review copies, Visual scan,
   Queue order, Library, Thumbnails, and Action hints—while backend stage
   identifiers and resume behavior remain unchanged.
4. A completed analysis presents an adjacent **Open Review** action when the
   queue is loaded, or **Load review queue** when a refresh is still required.
5. Review visibly teaches the loop: start with the queue, inspect the footage
   and context, then make the editorial call. Sorts use capture order, analysis
   order, visual signal, and story signal rather than “strongest” or
   “beauty arm.”
6. Setup, Help, Release Information, and the marketing/distribution surface use
   the same functional explanation. Analysis makes review copies and
   thumbnails, measures visible signals, orders clips within the event, and may
   add unconfirmed hints.
7. Every explanation states the authority boundary. Film Room does not identify
   athletes, know who won a play, or decide whether a clip is good or finished.
   Keep, Highlight, and Reject remain operator decisions.
8. This tranche does not change media analysis, scores, tags, database schema,
   output membership, source files, or Blueprint semantics.

## Evidence boundary

Automated evidence must prove the shared explanation, operator-facing stage and
sort labels, human-authority boundary, completed-analysis transition, keyboard
navigation, supported-window layout, rendered-data/CSP safety, release-profile
staging, and clean packaged start/stop. Updated current visual receipts must
retain their exact candidate lineage.

Automated browser evidence can establish layout and interaction behavior. It
does not prove that a new cold operator understands the model; the assisted
beta and second-operator encounters remain human gates.

## Rollback

Revert this decision with the app, Setup, Help, Release Information, reader
contract, focused tests, audit ledger, and current-candidate visual receipts.
Backend analysis data and prior human/Blueprint evidence remain untouched.
