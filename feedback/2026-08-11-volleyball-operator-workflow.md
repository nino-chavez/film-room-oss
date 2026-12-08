# Volleyball operator coding workflow

Status: retained workflow evidence; not a product decision, feature request, or
validation study.

Date: 2026-08-11

Evidence class: secondhand report from a private customer conversation supplied
by the operator. The source conversation and identities are intentionally not
reproduced here. The report is not independently verified.

## What was reported

- An experienced volleyball media operator with technical scouting experience
  prefixes clip filenames with compact VolleyStation-style codes. The source
  does not establish which app they use to preview or rename the clips.
- The code is personal professional shorthand. It can combine player, action,
  match-side, and play-detail information, but the exact meaning of every
  character depends on the operator's learned codebook.
- Its job is later retrieval during music-led recap editing. The operator uses
  the code to connect a play type with the timing needed in an edit.
- The operator values keeping the workflow on the keyboard and said a cue made
  at capture time would be faster than adding it later.
- The operator reported that current AI tools do not reliably label or identify
  plays at the level of detail needed for this work.

## What this informs

This supports, but does not change, the current product boundary:

- Analysis may order attention; it must not claim the operator's editorial or
  sport-specific judgment.
- Keyboard-first review should be assessed as a complete loop: play, decide,
  move, and optionally record a short cue without reaching for the pointer.
- If a future retrieval cue is investigated, it has a different job from
  operator rationale. Rationale answers why a clip was kept; a retrieval cue
  helps the operator recognize or find it later. They should not be conflated.
- The desire to mark a clip at capture is a research signal about context
  freshness. It is not authority to add camera integration.

## What this does not authorize

- VolleyStation integration or replication of its coding grammar;
- player identification, volleyball play identification, coaching, recruiting,
  or tactical analysis;
- a sports-specific tagging taxonomy;
- source-file renaming; or
- a new product field, shortcut, camera workflow, or AI capability.

## Follow-up evidence needed

Before prototyping any retrieval metadata, observe independent editors doing a
real retrieval task. Ask them to show the last time they needed a particular
kind of clip, what they used to find it, what information they entered, and
what time or mistakes it avoided. Repeated observed use and a clear output use
case are required before a design decision.

## Disposition

Retained as product-research input in [`TRIAGE.md`](TRIAGE.md). No product
baseline, decision, implementation, or taxonomy changes follow from this
record.
