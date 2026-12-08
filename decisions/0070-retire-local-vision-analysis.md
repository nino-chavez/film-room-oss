# Decision 0070 — retire local vision analysis and the Vision program

Date: 2026-09-24
Status: proposed. The operator gave this direction in a recorded grill session
on 2026-09-24. Items 1–5 below are resolved, and this written record awaits the
operator's acceptance. The implementation candidate is branch `candidate-0070`;
it is mechanically verified. One cold screen review has taken place, on build
`ffc5b0ea`, with verdict revise
(`docs/evidence/screen-reviews/desktop-review-inspect-ffc5b0ea-cold.md`). Its
main finding, the round trip Highlight-then-moment forced, was resolved by the
operator's choice of option (a) (item 4). A second cold review, on `a33d929c`,
rated the moment flow correct and still says revise, for a compact-layout
problem that predates this decision
(`docs/evidence/screen-reviews/desktop-review-inspect-a33d929c-cold.md`). The
operator's own encounter has not taken place.
Supersedes, as historical provenance: Decisions
[0050](0050-film-room-vision-and-windows-rebaseline.md), 0051, 0052, 0053,
0054, [0056](0056-yolox-tiny-pretraining-freeze.md),
[0057](0057-incremental-local-vision-feedback.md),
[0058](0058-local-analysis-feedback-production-contract.md),
[0060](0060-yolox-training-environment-execution.md), and
[0061](0061-hosted-human-calibration-integration.md). It also supersedes the
sentence in `docs/product-baseline.md` that "the current production analysis
remains in place while a clean, Cutting Board-owned observation engine is
developed."

## Decision

Remove local vision analysis from the product, and retire the Cutting Board
Vision program that was going to replace it.

Concretely:

1. The suggested order goes. Review opens in capture order. The
   Suggested / Capture toggle and the Inspect line that explains a suggested
   position are removed.
2. The YOLO / torch analysis stage goes from the Mac and Windows builds; the
   bundled Python stays because the app's service runs on it.
   `pipeline/analyze.py` builds proxies and posters only. The Windows vendor
   script was changed to match, but the repository holds no Windows build
   receipt for this candidate; the published Windows installer predates it.
3. The Vision program is closed: no second human calibration seat is sought,
   the hosted review campaign is closed, and no Cutting Board-trained weights
   will be produced. Its records stay as research provenance.
4. The operator marks the **moment**. One key in Inspect, `A`, records the
   instant of the key action at the playhead as an operator-authored event
   (append-only, provenance `operator`, never written by analysis). On a clip
   that is not yet Highlight, the same keypress also saves a Highlight
   decision, in one transaction, and stays on the clip; Command-Z undoes the
   decision like any other and leaves the moment in the history. The operator
   chose this on 2026-09-25 over letting `H` stop advancing and over flagging
   unmarked Highlights for a second pass, after the ffc5b0ea cold review found
   that `H`'s advance forced a round trip back to mark the moment. The
   moment that counts is the latest one strictly inside the clip's current
   trim; the reel's slow-motion window, the poster, and the Inspect timeline
   marker all apply that one rule, and saving a trim refreshes the poster. A
   moment the trim excludes stays in the history but does not count, and `A`
   waits until an edited trim is saved, because the moment is checked against
   the saved trim. Until a moment is marked, the poster comes from an early
   frame, 20% into the trim, and the reel uses the whole trimmed clip.
   Historical apex, play-end, and celebration rows anchor nothing. Posters
   already on disk are kept until the clip's moment or saved trim changes,
   so a library prepared before this change still shows its old posters
   until then. Inspect's Current clip panel states the
   moment, or that none is marked and what `A` will do. This adds exactly one key to the
   Decision 0043 Review / Inspect map; nothing else in that contract moves.
   `A` was chosen because `M`, the editing convention for a marker, is
   already the contract's mute key, and the removed `G` / `D` commands should
   not be reused.
5. The Decision 0058 analysis-feedback surfaces go with the analysis: the
   Inspect report entry and the feedback package action are removed. No
   shipped job writes analysis identities, features, feedback records, or
   analysis events any more, including the practice sample. The one remaining
   writer is `filmroom.py ingest-clips --features`, a command-line import of
   historical research records that no shipped job passes. Existing rows stay
   as history; no migration deletes operator data.
   (Agent-recommended as the predictable consequence of items 1–3; the
   operator has not separately confirmed it.)

**Design intent: preserve.** This is an agent classification, recorded so the
operator can overrule it. The approved Decision 0043 direction (direct Review
board, optional media-first Inspect, one restrained accent) stands. The change
removes a control (Suggested / Capture) and an explanation line, and adds one
timeline marker, inside that direction. If the operator judges it a refit
instead, a direction-conformance review against Decision 0043 is owed after
the cold review, per the judged-screen pattern.

## Why

**The order was a coin flip.** The equal-weights ranker scored AUC 0.546 against
the operator's own picks, where 0.5 is chance, and a hosted vision model scored
0.552 (`experiments/exp4-action-tagging/exp4-rung23-results.md`). The operator
selects on play categories the stack could not see.

**The stack is most of the app.** Measured with `du -sk` on this Mac on
2026-09-25 (commands and outputs in
`docs/evidence/decision-0070-runtime-sizes-2026-09-25.md`): the main
checkout's Mac Python runtime, which still carries torch, is 1,191,056 KB, of
which torch is 541,620 KB; its Windows runtime is 1,101,156 KB, of which torch
is 479,964 KB. The candidate's torch-free Mac runtime is 82,340 KB, and its
unsigned audit app 154,436 KB. For scale, `HANDOFF.md` records the signed DMG
of build `585bcfd8` at 568,348,301 bytes and its current replacement at
559,209,668 bytes. No candidate DMG has been built, so there is no
like-for-like DMG figure.

**The replacement never arrived.** Decisions 0050–0054, 0056, and 0060–0061
proved training, recovery, and calibration mechanisms on generated data, and
0057–0058 added a local feedback path around them. No Cutting Board-trained
weights exist, one calibration seat was still open, and the operator has said
no one is going to sit it.

**Local was for speed, not privacy.** The operator stated on 2026-09-24 that
the local-only constraint existed for speed. That removes the one argument for
keeping a heavy local model over a lighter path; it does not by itself
authorize any hosted analysis, which would need its own decision.

## What was kept, and why

- `research/vision-models/`, `experiments/exp1` through `exp4`, and
  `pipeline/vision/` stay in the repository as historical provenance under
  the retention register (`docs/provenance/README.md`). They explain why the
  product has no video analysis; deleting them would erase that answer.
- The operator's completed 30-frame reviewer seat and its records stay.
- The event timeline schema keeps the `features` and `events` tables. Events
  already written for analyzed clips remain readable; nothing rewrites them.

## What this costs, stated plainly

Measured on the `jpo` fixture (484 of 526 clips carried an apex and a
play-end): the apex sat at 19% of the clip at the median and 40% at p90; the
play-end at 81% and 99%. A fixed-fraction guess in place of the stack lands
2.0 s from the measured apex at the median and 8.1 s at p90, and 10 s from the
play-end at the median. So without a replacement the product loses:

- the 4x slow-mo window inside the reel render, which anchored on the last
  apex before play-end within the operator's trims; historical apex rows no
  longer anchor anything, so a Highlight without a marked moment renders its
  whole trimmed clip;
- the poster frame at the action instant; without a moment the poster is an
  early frame, 20% into the trim;
- Review opening two seconds before the apex, and the triage replay from apex
  to celebration;
- the Decision 0058 analysis-feedback reports and packages, which have nothing
  to report on (removed by item 5 above).
- the sunk cost of the hosted calibration campaign.

## What replaces it, if anything

The operator-marked moment (item 4). The operator chose it over two
alternatives on 2026-09-24:

- a model-free motion peak (frame difference, no torch) as an automatic seed,
  rejected because it reintroduces a per-clip analysis pass and regresses on
  the walk-off defect Exp 2e had to fix;
- nothing, with the reel rendering the whole trimmed clip and no slow-motion
  window.

The reason for the choice: which instant is the moment is an editorial
judgment, and the operator contract already assigns editorial judgment to
the operator. It costs one keystroke per Highlight clip (71 of 251 decisions
on the `jpo` event), it is exact, and it removes the last reason for any
per-clip analysis. Measured on `jpo`, a fixed early-frame default lands 2.0 s
from the measured apex at the median, which is good enough for a poster
before the moment is marked and not good enough for a slow-motion window.

## Migration

The library schema moves from version 6 to 7, because adding `moment` rebuilds
the `events` table. Before that rebuild, every existing library gets a
pre-migration recovery copy under `recovery/`, and the app's own rollback can
restore it. An older build refuses to open a version-7 library and says to
reinstall the newer app, instead of mixing vocabularies. Existing `apex`,
`play_end`, `post_window`, and feature rows are kept and never rewritten.

The clip-map export shares the reel's window function, so its moment and
window values change with it: interchange contract v1.3, reason recorded in
the ADR-0009 version log. On the jpo fixture all 138 exported moments go blank,
because that event predates the moment.

## Licensing consequence

Ultralytics and the YOLO weights were the reason the project was released under
AGPL-3.0 (`apps/shell/legal/NOTICE.md`, Decision 0065). They no longer ship, so
that reason no longer applies to builds made after this change; it continues
to apply to every build already distributed. `NOTICE.md` and the in-app
third-party panel are revised to say what ships now. The licence itself is
unchanged, and whether to keep AGPL-3.0 for new builds is the operator's
decision, not this one's.

## What deliberately does not change

The Keep / Highlight / Reject decisions, trims, the Deliver and Handoff
surfaces, and the Library facets. The operator contract gains exactly one
responsibility, marking the moment; nothing else in it changes. The privacy
commitments in `pipeline/release-info.html` and `pipeline/help.html` are
unchanged; their wording now says "preparation" where it said "analysis".
Any hosted text service is a separate decision.
