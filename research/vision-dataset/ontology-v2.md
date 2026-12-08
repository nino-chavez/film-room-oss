# Film Room Vision annotation ontology v2

Status: provisional for disposable calibration only

Policy ID: `frv-ontology/2`

## Geometry

All boxes use normalized top-left-origin coordinates in storage and tight
visible-pixel boundaries in the UI. Do not infer hidden limbs or a full body.
Use the UI's source-pixel dimensions and 1:1 view when a mark is near a
minimum threshold.

### Person

Box every resolvable real human when the visible box is at least 8 pixels wide
and 32 pixels high in the extracted frame.

Assign one context:

- `participant-or-official`: an on-court participant or game official;
- `other-person`: coach, staff, spectator, bystander, or person on an adjacent
  court; or
- `uncertain`: a real person whose role cannot be resolved.

Occluded and frame-edge-truncated people are labeled when their visible extent
meets the minimum and remains identifiable. Do not cap the number of people at
the incumbent track limit.

Individually box every primary-court participant or official who qualifies.
Also box a separable foreground or isolated `other-person`. For a dense
secondary/background group where complete, repeatable individual coverage is
not feasible, draw a person ignore region with `crowd` or
`individuation-impossible`. Do not add an individual box whose visible extent
is mostly inside that same-class ignore region.

### Volleyball

Box only the volleyball involved in the primary target-court rally when its
visible diameter is at least 6 pixels and identity and boundary are
distinguishable at native resolution. Use the tight visible boundary.

A visible volleyball on an adjacent court, a spare ball, or a spectator-held
or resting ball that is not part of the target rally is a
`non-game-volleyball` lookalike, not a positive. If target-rally association
cannot be resolved, use `uncertain` ball state and localize the candidate with
a volleyball ignore region.

Record motion context when it is knowable:

- `airborne`;
- `ground-or-held`; or
- `uncertain`.

Transient serve, hit, set, or block contact remains `airborne`.
`ground-or-held` means resting on a surface or deliberately
controlled/supported outside transient play contact.

Printed balls and other round objects are not volleyball labels.

## Observed scene

Every attempt records what the pixels show:

- `active-play`;
- `post-play`; or
- `uncertain`.

The manifest phase is a temporal sampling anchor, not a semantic assertion. A
frame sampled from the `post` anchor may still show active play. Pose work
follows the attempt's observed scene, not the manifest anchor.

## Ball state

Every submitted attempt chooses exactly one:

- `present`: at least one volleyball box exists;
- `absent`: no volleyball box exists and the reviewer found no plausible game
  ball; or
- `uncertain`: no confirmed volleyball exists, but one or more localized
  candidates cannot be resolved, or the frame is globally unreviewable.

`uncertain` always routes to adjudication and never enters positive or
certain-negative denominators.

For a wholly obstructed or globally unreviewable frame, choose observed scene
`uncertain`, choose ball state `uncertain`, add no object boxes, and draw one
approximately full-frame ignore region for both classes with reason
`frame-unreviewable`.

## Lookalikes

Localize plausible volleyball false-positive targets as `non_targets`:

- overhead light;
- non-game volleyball;
- printed ball or ball graphic;
- clothing;
- sign or logo;
- bottle or equipment;
- round background object; or
- other.

Lookalikes are evaluation evidence and are excluded from detector training.
Localize only an object that a careful native-resolution inspection could
plausibly confuse with the target-rally ball. Repeated, unmistakable ceiling
lights do not require exhaustive boxes.

## Ignore regions

Use a class-specific ignore region when a target cannot be reliably labeled:

- `below-minimum`;
- `ambiguous-identity`;
- `individuation-impossible`;
- `boundary-uncertain`; or
- `crowd`; or
- `frame-unreviewable`.

Individually label resolvable people that meet the minimum. Use a crowd region
only when individual boxes cannot be separated.

A prediction with at least 50% of its own area inside a same-class ignore
region is excluded from true/false-positive matching and reported separately.

## Pose

When the attempt's observed scene is `post-play`, link pose evidence to each
`participant-or-official` person:

- left/right shoulder point;
- left/right wrist point;
- visibility for each point; and
- `pose_evaluable`.

Left and right mean the person's anatomical left and right. A pose is
evaluable only when both shoulders and both wrists are visible and can be
associated with that person. Otherwise record a reason such as occlusion,
truncation, below-detail-threshold, or ambiguous association. Raised-wrist
state is derived from visible wrist and shoulder points, not entered as model
ground truth by a checkbox.

## Human procedure

1. Inspect the native-resolution frame.
2. Draw, move, and resize every eligible person and volleyball box.
3. Localize ignore regions and volleyball lookalikes.
4. Choose the observed scene and ball state explicitly.
5. Complete participant/official pose evidence when the observed scene is
   post-play.
6. Complete fresh attempt-specific attestations.
7. Submit and seal the attempt.

Blind reviewers start from no labels, counts, notes, or inherited checks.
Uncertain targets, policy disagreements, and comparison failures go to
adjudication.

These rules are not final human guidance until the disposable calibration
exercise is observed and approved.
