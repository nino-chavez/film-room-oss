# Decision 0062 — harden calibration policy after a synthetic blind rehearsal

Date: 2026-07-26
Status: accepted for a second disposable calibration workspace only
Repository base: `fcbf33a231fbfc79d990cb9658913eb21cebdf73`

## Evidence boundary

Two independent Codex sessions inspected the 30 train-only frames in the
disposable calibration workspace. Each session began without the other
session's labels or report. A third session compared only the two completed
reports.

This was synthetic agent evidence. It was not human annotation, human IAA,
approval, ground truth, or model-readiness evidence. No validation or locked
test media was opened. No attempt was submitted to the annotation store, and
the original workspace remained at 30 `unreviewed` frames with zero attempts,
comparisons, and resolutions.

Claude was not given the frames. The private authorization denies third-party
transfer, so a proposed Claude pass was stopped at that boundary. A future
Claude review may inspect redacted policy or aggregate disagreement data, but
not the private media without separate operator authorization.

## Synthetic rehearsal result

The two passes agreed on the categorical volleyball count/state for 27 of 30
frames:

- 16 shared `present` / `airborne` calls;
- 11 shared `absent` calls; and
- three disagreements in which one pass chose `uncertain` and the other chose
  a certain state.

Those three cases were a tiny or motion-blurred candidate, a ground ball whose
relationship to the target rally was unclear, and a wholly obstructed frame.
There was no direct `present` versus `absent` conflict.

The person-count reports were not valid IAA because one pass deliberately
reported conservative lower bounds while the other attempted exhaustive
counts. Even with that limitation, they exposed the policy problem: numeric
participant counts matched on 19 of 30 frames, other-person counts matched on
5 of 30, and the second pass counted a median of six additional people per
frame. Dense spectators, adjacent courts, edge fragments, and overlapping
groups dominated the divergence.

Both passes independently identified the same calibration risks:

1. target-rally versus adjacent, spare, held, or ground volleyballs;
2. no honest state for a fully obstructed frame;
3. unstable foreground/background person and crowd boundaries;
4. pose work applied to non-participants and to temporal `post` anchors that
   visibly still show active play;
5. undefined lookalike exhaustiveness; and
6. insufficient zoom and source-pixel feedback for the 8×32 person and
   6-pixel volleyball thresholds.

Source inspection also confirmed that ignore and lookalike comparisons used
exact rounded box tuples. Two semantically matching regions could therefore
force adjudication because of harmless drawing differences.

## Decision

Before any real person performs calibration:

1. Require an attempt-specific observed scene state: `active-play`,
   `post-play`, or `uncertain`. The manifest phase remains a sampling anchor,
   not a semantic assertion.
2. Require pose evidence only for `participant-or-official` people when the
   observed scene is `post-play`. Left and right are anatomical. An evaluable
   pose requires all four visible shoulder/wrist points; otherwise the
   annotator records a reason.
3. Define the positive volleyball as the ball involved in the primary
   target-court rally. A visible volleyball outside that rally is a
   `non-game-volleyball` lookalike. When association cannot be resolved, use
   `uncertain` plus localized ignore evidence.
4. Treat transient serve, hit, or block contact as `airborne`.
   `ground-or-held` means resting on a surface or deliberately
   controlled/supported outside transient play contact.
5. Add an explicit fully obstructed route: observed scene `uncertain`, ball
   state `uncertain`, no object boxes, and one approximately full-frame ignore
   region for both classes with reason `frame-unreviewable`.
6. Individually box primary participants/officials and separable foreground or
   isolated other people. Use a class-specific `crowd` or
   `individuation-impossible` region for a dense secondary group when complete,
   repeatable individual coverage is not feasible. Do not double-label an
   object mostly inside a same-class ignore region.
7. Localize a lookalike only when a careful native-resolution inspection could
   plausibly confuse it with the target-rally ball. Repeated, unmistakable
   ceiling lights do not require exhaustive boxes.
8. Compare lookalike and ignore regions with matching semantics and tolerant
   IoU geometry rather than exact rounded coordinates.
9. Add Fit, 2×, and source-pixel 1:1 zoom with scroll/pan, displayed source
   dimensions, threshold feedback, an observed-scene control, an obstructed
   frame action, and policy copy that exposes the rules above.
10. Preserve the first calibration workspace unchanged. Prepare a new
    disposable workspace with the hardened tracked policy. This revision does
    not make the main campaign ready and does not authorize training,
    evaluation, transfer, or weight distribution.
11. Permit the preparer to read an older embedded schema only when the entire
    source pool is revision-zero, `unreviewed`, and contains no attempt,
    comparison, resolution, or audit evidence. That compatibility view is
    read-only; submission and reopening remain prohibited.

## Human gate

After the hardened workspace passes its mechanical and rendered checks, two
real, distinct people must still complete the blind 30-frame calibration.
They must reconcile policy examples and an operator must approve the exact
computed resolution snapshot before the main annotation campaign can advance.

Synthetic agreement, agent judgment, source tests, and UI automation cannot
issue that approval.

## Rollback

Tracked rollback removes this decision and the bounded ontology, schema,
comparison, calibration-preparation, UI, and test changes introduced with it.
Private rollback removes only the new disposable workspace. The pristine
first calibration workspace, the 1,008-frame unreviewed source pool, source
media, validation assignment, and locked test assignment remain unchanged.
