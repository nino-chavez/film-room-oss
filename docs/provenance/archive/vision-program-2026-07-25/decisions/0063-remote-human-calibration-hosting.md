# Decision 0063 — host a pristine calibration workspace for remote humans

Date: 2026-07-26
Status: accepted for the 30-frame human calibration exercise only
Repository base: `67cf36a0584969e2e238ce8695c6632e5d9f348d`

## Operator authorization

The operator stated that the event footage may be hosted for this exercise,
that the events are public paid events, and that the operator's club or event
agreements cover capturing and sharing the content.

This is an operator rights assertion, not an agent legal conclusion. It
supersedes the earlier no-third-party-transfer boundary only for the pristine
30-frame calibration workspace, its human-authored labels, and the annotation
service needed to collect them. It does not authorize validation or locked-test
evaluation, model-provider uploads, raw-event hosting, derived-weight
distribution, or product cutover.

## Decision

1. Preserve both prior calibration workspaces byte-for-byte.
2. Prepare a third pristine workspace from the same 1,008-frame source pool,
   the exact Decision 0062 policy, and a new exact authorization record whose
   `third_party_transfer` scope is `allowed`.
3. Add an optional authorization input to the calibration preparer. Validate
   the record before creating output, require the same dataset plus allowed
   local-analysis and human-annotation scopes, copy its exact bytes, and pin its
   SHA-256 in the manifest and all 30 annotation stubs.
4. Expose the exact verified local annotation server through a temporary
   Cloudflare tunnel rather than reimplementing its validation and append-only
   state machine in a second hosted application.
5. Run one role at a time. The primary reviewer receives an `annotate` service.
   After all 30 attempts are sealed, stop that service and publish a new
   `blind-verify` service under a distinct actor identifier for a genuinely
   different person. Only after blind verification may an adjudicator see both
   attempts.
6. The public URL is a transport affordance, not evidence. Only sealed attempts,
   computed comparisons, human adjudications, and the later operator approval
   may advance calibration.
7. Keep the Mac online while a tunnel is active. Stop each tunnel immediately
   after its assigned role is complete. Do not expose the source v2 pool,
   validation media, locked-test media, raw videos, unrelated application data,
   or model artifacts.

## Mechanical gate

Before sharing a URL:

- the new workspace contains the same ordered 30 frame IDs and exact image
  hashes as the Decision 0062 workspace;
- all frames are `unreviewed`, revision zero, round one, and empty of attempts,
  comparisons, resolutions, and audit events;
- the manifest, schema, ontology, IAA policy, and authorization hashes validate;
- the full Vision v2 mechanism suite passes; and
- the tunnel targets only the role-specific loopback listener.

## Human gate

Two distinct real people must still complete the blind exercise. A public URL,
agent inspection, browser automation, computed agreement, or an operator rights
assertion is not a human annotation or approval receipt.

## Rollback

Stop the tunnel and local listener, then remove only the third ignored
calibration workspace and its separate authorization file. Tracked rollback
removes this decision and the optional authorization-input mechanism. The
source pool and both prior calibration workspaces remain unchanged.
