# Hosted calibration review progress — 2026-08-09

## Result

The operator completed the assigned hosted Vision review. The project can
continue with unrelated product and mechanical Vision work. The human
calibration gate still needs one separate person to complete the same 30-frame
task in a distinct active seat.

## Evidence observed

The operator reported completion and supplied a workstation screenshot showing
`30 of 30 frames sealed`. The screenshot was inspected in the product session
and is not stored in the repository.

A read-only remote state check at `2026-08-10T02:48:25Z` observed campaign
`campaign-a803e2d628b24863a17fddb5cd477647`:

- campaign status: `open`;
- active reviewer seats: one;
- `Reviewer 4`: `complete`, 30 sealed attempts;
- `Reviewer 1`, `Reviewer 2`, and `Reviewer 3`: `removed`.

The check read campaign and aggregate seat state. It did not print or retain a
capability, label payload, private image, reviewer name, or feedback text.

## What it means

The completed seat is retained. The operator does not need to repeat the task.
It is not enough to close the blind gate because removed seats do not count as
active independent reviews.

The next human action is one new seat used by one genuinely different person.
After that seat seals all 30 frames, the owner can close the campaign, inspect
pairwise disagreement, assign separate adjudication if needed, and run the
fail-closed exporter and local promoter. The no-overwrite creation command is
documented in
[`docs/launch/vision-multi-review-campaign.md`](../../vision-multi-review-campaign.md);
building and testing that command does not create the live seat.

## Limits

This receipt records the operator's report and point-in-time remote state. It
does not verify legal identity, prove independence, approve the ontology,
establish label quality, authorize training or evaluation, select a model, or
approve product cutover.
