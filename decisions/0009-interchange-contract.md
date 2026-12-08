# ADR-0009 — Substrate exports are a versioned public contract

**Status:** accepted · 2026-07-21 · written with ADR-0008 (memo delta 11)
**Context:** the hub shape (ADR-0008) makes export artifacts the product's composition surface — the letspepper Footage Desk re-reviewed 138 clips film-room had already adjudicated because the decisions were unreachable from that context (a full duplicate review pass, paid in labor: `research/current-state/2026-07-21-letspepper-workflow-encounter.md` §3). What crosses that boundary is now a contract, not a convenience dump. Deltas 1, 3, and 9 (clip-map CSV, rights fields, FCPXML/EDL) all build against this ADR.

## In plain words

**The files we hand to editing tools follow one written, promised format**
When this tool hands work to an editor, it writes a file in a fixed, numbered
format — a promise, not a habit. We adopted the exact spreadsheet layout a real
editor already built for themselves instead of inventing our own, so their tool
opens our file with zero rework. Three rules protect people and the work. Player
names only ever come from a person typing them — the software never guesses a
name into a file that leaves the machine. Anything an outside tool sends back is
treated as a suggestion until a person confirms it. And every change to the
format is tested against a saved known-good copy, so a software update cannot
quietly break the handoff. Formats tied to one vendor's product wait until a
paying customer's contract covers their upkeep.

## Decision

1. **Exports carry a contract version.** Every interchange artifact embeds a `contract_version` (FCPXML metadata; JSON field). Consumers can detect drift; producers can evolve without silent breakage. Additive changes bump minor; column renames/removals bump major and require a recorded reason here. *Constraint discovered at F10 build (2026-07-21): the reference consumer's `parseCsv` treats row 1 as the header with no comment-row tolerance (verified against `clip-plan-core.mjs`), so the CSV cannot embed the version inline without breaking its only consumer — for CSV the version rides the filename (`<event>-clip-map-v<version>.csv`, e.g. `v1.2` today) and the edit-plan JSON sidecar until the mapper learns comment rows. The version history itself lives in `pipeline/export_clipmap.py`'s docstring, next to the constant it describes.*

2. **The clip-map CSV v1 adopts the letspepper 25-column schema — adopt, don't invent.** The schema a real editor hand-built under deadline (`creative/editor-kits/capcut/jpo-review/jpo-clip-map.csv`: identity / match-facts / edit-marks / tone / rights columns) is the de-facto contract; film-room fills it from substrate instead of making a human type 14 of its facts. Deviations from that schema are contract changes under clause 1, not silent edits. *Constraint discovered at F12 build (2026-07-21): the consumer's `rights_status` column is enum-typed as publish CLEARANCE (`approved/owned/licensed/pending/restricted/unknown`, with a `READY_RIGHTS` gate — verified against `clip-plan-core.mjs`), while the substrate records rights PROVENANCE (`own/club-license/third-party/unknown`, taxonomy.py). Emitting substrate vocabulary verbatim would false-block cleared clips at their rights gate, so the boundary maps (`RIGHTS_STATUS_EXPORT` in `export_clipmap.py`): own→owned, club-license→licensed, third-party→unknown (deliberately lossy — clearance is not established, and the third-party fact rides in `footage_credit` + notes), unknown→unknown. The edit-plan JSON carries the substrate value verbatim. Changing this mapping is a contract change; filling a previously blank column is not.*

3. **Vendor-agnostic formats are first-class; vendor-specific formats are trigger-gated.** CSV now; FCPXML/EDL with apex/play-end markers at W3. A vendor-specific format (e.g. CapCut project files) requires a named paying customer whose contract covers its upkeep — PAFACA/ByteDance exposure and the treadmill budget both point the same way.

4. **Identity columns are operator-typed only — never detector output.** The letspepper schema has `players` and `participant_handles` columns; this is ADR-0002's new enforcement surface. Film-room fills identity columns exclusively from operator-entered names (team resolution, operator captions). Detector-derived identity never crosses the boundary, in either direction.

5. **Direction of truth is substrate → export. Import-back is unconfirmed-hint class.** Anything read back from an external tool (a desk's ratings, an editor's marks) lands as unconfirmed hints requiring operator confirmation before touching decisions — the principle `blueprint.yml`'s "Caption drafts (R6)" item and `docs/content/output-layer-design.md`'s caption section already establish for detector guesses. (ADR-0005 itself contains no hint-class language; the attribution matters because this file is now the contract's home.)

6. **A golden interchange baseline gates the contract** — a full-event export snapshot under `tests/golden/` with contract-vs-informational diff rules, same shape as the render baseline: structural columns are contract (byte-exact), free-text fields informational. No export code change ships without the baseline passing.

7. **The treadmill budget is a standing cost cap.** Format maintenance is recurring, not one-time. Kill trigger (armed in ADR-0008 §Triggers 9): two consecutive quarters where format maintenance costs more operator-hours than the duplicate-review hours it deletes → kill import-back first, then FCPXML/EDL.

## Version log

Clause 1 requires a recorded reason for anything that moves the contract. The
golden interchange gate (clause 6) prints that requirement when it sees the
version change, so this list is written from a failing gate, not from memory.

- **v1.1 (2026-07-21, additive).** Edit plan gains `play_end_s`,
  `post_window_start_s`, `post_window_end_s`, `apex_candidates_s`. A render
  pilot could not compute the R4 window from the export alone and had to query
  the DB — which is the contract failing its purpose. CSV untouched.
- **v1.2 (2026-07-22, additive + one corrected value).** Edit plan gains
  `window_start_s` / `window_end_s`, and `moment_time` / `apex_s` now carry the
  anchor `render_reel` actually cuts on, resolved by a window function the
  renderer and the exporter share (`filmroom.resolve_window`). Reason: the
  export had been publishing the *first* apex candidate by insertion id while
  the renderer anchored on the *last* candidate at or before `play_end` and
  clamped both ends to the clip. That is not a defensible difference of
  opinion — applied literally the exported window began before the clip existed
  on 72 of 138 jpo clips, and 8 rows failed the reference mapper's own
  `clip_in < moment_time < clip_out` validation (`clip-plan-core.mjs`, read
  2026-07-22), i.e. the desk's importer rejects them. Nothing downstream
  depended on first-candidate; it was an unexamined default, and the contract
  was describing something film-room does not do. Column set, order and header
  are unchanged, so this sits under clause 1 (minor), not clause 2.
  - *Evidence, stated precisely (corrected — 709f66b's own commit message got
    this wrong).* The claim to support is that the extraction changed the
    export without changing the renderer. The **render** golden baseline does
    not support it: that layer runs `deliver_album`, which renders album clips
    full-length and never calls `render_reel` or `resolve_window`, so its
    staying byte-identical was guaranteed by not touching `deliver_album` and
    evidences nothing about this change. Citing it was the same error this
    contract's gate exists to catch — treating a green check as proof of
    something it does not check. What does support the claim: the window logic
    was relocated verbatim (the 2.0/2.5 literals became `PRE_ROLL_S` /
    `POST_ROLL_S`, the no-apex path still returns the clip unchanged), and
    `resolve_window`'s output is verified across all 138 rows *through the
    export* — 0 windows falling outside their clip, 0 rows violating the
    mapper, C2355 resolving to 6.6–12.5s. The interchange baseline moving and
    being re-captured is the other half, and that half was always sound.
  - *Follow-up the same day, from review of 709f66b:* sharing the anchor was
    not enough. Each caller still passed its own clip bounds — `render_reel`
    the raw `clips` span, the exporter the reviewer-adjusted one — so a trimmed
    clip would have produced two different windows from the one function, and
    the fixture could not catch it because all 292 of its reel reviews have
    null adjusted bounds. `resolve_window` now resolves bounds itself via
    `clip_bounds`, which prefers the reviewer's trim, so the caller cannot
    supply them at all. Two fixes in one: the drift becomes unrepresentable
    rather than merely avoided, and `render_reel` stops discarding an operator
    decision it was never reading. Verified on a synthetic trim (in/out
    7.5–11.0 → window 7.5–11.0, anchor unchanged at 8.6) since the corpus has
    no trimmed clip to test against.
    - *Which way that second fix should go is a product question, and the
      answer is taken from the repo rather than from taste.* Making the trim
      govern the render assumes a trim means "this is the clip", not "this is a
      marker for later". Three existing statements say it does: the rally queue
      exists to correct spans because detector boundaries over-extend (~58%
      predicted play-time against 41% true), which makes "trim a first-class
      decision alongside accept/reject" (`demo-storyboard.md`); F10's own column
      mapping already defines `clip_in` / `clip_out` as the adjusted span, latest
      decision wins (`north-star-feature-plan.md`); and F18 hands trims to Final
      Cut and Resolve as trim marks. Nothing anywhere states that the reel
      renderer should cut the raw span, so `render_reel` reading `clips` directly
      reads as an oversight predating the trim control rather than a decision.
      The alternative — leave the renderer alone and have the export publish raw
      bounds instead — is behaviour-neutral but would put the contract back to
      describing an un-decided span. **Ratified by the operator 2026-07-22: a
      trim is the cut.** `reviews.adjusted_start_s` / `adjusted_end_s` are the
      clip's real extent everywhere it is used, rendering included, and
      `render_reel` ignoring them for its whole history was an oversight, not a
      policy. The alternative reading — trim as a marker for the editor only —
      is closed.
  - *Known gap this exposed:* `render_reel` has no golden coverage at all — the
    reel path was never in the harness. Pre-existing, not introduced here, and
    the reason the evidence above has to route through the export.
- **v1.3 (2026-09-25, one changed value; on the Decision 0070 candidate, not
  yet accepted).** `moment_time`, `apex_s`, and the edit plan's window now
  carry the operator's moment, the latest one strictly inside the trim, or are
  blank and whole-clip when none is marked. Reason: Decision 0070 retires video
  analysis, and the renderer no longer anchors on historical apex candidates,
  so publishing them as the anchor would describe a cut film-room does not
  make — the v1.2 failure in the other direction. Measured on the jpo fixture:
  all 138 rows change from an apex anchor to a blank moment, because that
  corpus predates the moment. The historical `apex_candidates_s`, `play_end_s`,
  and `post_window_*` fields stay in the edit plan as recorded history. Column
  set, order, and header are unchanged, so this sits under clause 1 (minor),
  as v1.2 did.

## Consequences

- `pipeline` gains an exporter that renders the substrate to clip-map CSV v1 (feature F10); rights fields (F12) and roles (F11) land as columns the moment they exist in substrate.
- The golden harness grows an interchange snapshot (infrastructure item I-1 in the feature plan) before the exporter's second consumer appears.
- The brand-asset seam generalizes with this work (`config/brand-assets.json`, `config/club-profile.json`: one implicit club → N named clubs) so exports and renders resolve brand per club, not per install (infrastructure item I-2).
- Rejected alternative: inventing a film-room-native export schema. Rejected because the encounter already produced a consumer-proven one, and a second schema would force every downstream desk to write a mapper — the exact labor this contract exists to delete.
