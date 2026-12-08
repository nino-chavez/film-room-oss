# Decision 0066 — prototype isolated multi-review calibration campaigns

Date: 2026-07-26
Status: durable campaign deployed; human calibration open
Repository base: `3e681743dd4c0ad80836ce4bbdc2c9026d694f50`

## Problem

The hosted Vision Lab currently runs one server-selected role and actor at a
time. A public URL is therefore one reviewer seat, not a multi-review portal.
Sharing it with several people would collapse their work into one asserted
identity, share transient browser state, and make the resulting evidence
unusable as an independent blind review.

The operator wants to invite several people before completing their own review.
That requires isolated assignments and persistence, not instructions around the
single-seat service.

## Product requirements

1. An owner creates one campaign pinned to an exact dataset and policy.
2. A campaign has two to five reviewer seats. The owner may occupy a seat but
   does not receive special access while reviewing.
3. Each seat receives a distinct, revocable, unguessable capability link.
   Production stores only a hash of the capability. The link identifies a seat,
   not a legally proven person.
4. Drafts and sealed attempts persist server-side per campaign, seat, and frame.
   A reviewer can resume from another browser using the same invite.
5. Reviewers never receive another seat's labels, counts, decisions, notes, or
   frame-level completion state. They see only their own work and the campaign's
   frozen instructions.
6. Before reveal, the owner sees invitation state and aggregate completion
   counts, not label content. The owner can revoke or replace an invite without
   exposing another seat.
7. The blind gate can close only when every active seat has sealed every
   assigned frame or the owner explicitly removes an unstarted seat. Removing a
   seat that has authored work preserves its records and requires a recorded
   campaign decision.
8. After the gate closes, the service computes pairwise agreement and a
   per-frame consensus summary. Disagreements stay unresolved until a separately
   assigned adjudicator authors a resolution.
9. Each reviewer may submit short workstation feedback after finishing. This is
   stored separately from frame labels and identified as reviewer-authored
   qualitative feedback.
10. Owner, reviewer, comparison, and adjudication routes remain distinct. A
    reviewer invite cannot call owner endpoints.

## Hosted implementation boundary

The durable implementation should use the established Cloudflare account:

- an unlisted Worker or Pages application for the portal;
- R2 for the bounded authorized frame images;
- D1 for campaign, seat, hashed invite, draft, sealed attempt, audit,
  comparison, and feedback records; and
- exact-origin, no-store, CSP, rate-limit, request-size, optimistic-revision,
  append-only attempt, and audit checks equivalent to or stronger than the
  local v2 server.

The first hosted campaign remains limited to the authorized 30-frame
calibration set. It does not expose raw videos, the 1,008-frame source pool,
validation or locked-test media, model artifacts, or unrelated application
data.

## Prototype decision

Create a click-through prototype before implementing or deploying the durable
campaign service. It must demonstrate:

- owner progress without label leakage;
- unique invite management and revocation;
- a cold reviewer landing page that explains the job and privacy boundary;
- reviewer resume and completion states;
- the labeling workstation handoff;
- a separate post-completion feedback prompt; and
- the locked and ready-to-reveal blind-gate states.

Prototype state is browser-local, explicitly synthetic, and never reads or
writes the real calibration dataset. It is UX decision material, not product,
security, hosting, or human-review evidence.

## Approval gate

Do not implement the durable backend or share reviewer invitations until the
operator reviews the live prototype and approves or revises the campaign flow.

The synthetic prototype deployment is recorded in
`docs/launch/receipts/vision/2026-07-26-multi-review-prototype-deploy.md`.
Deployment proves transport and rendered behavior only. It does not satisfy
this approval gate.

## Operator approval and durable candidate

The operator reviewed the flow and replied `next` on 2026-07-26. Film Room
Steering treated that as approval to implement the previously gated durable
campaign service without changing the desktop application, Blueprint
semantics, or the authorized media boundary.

The candidate adds:

- one same-origin Cloudflare Worker for owner, reviewer, workstation, and
  separately scoped adjudicator routes;
- a D1 schema for exact campaign identity, hashed capabilities, isolated
  drafts, append-only attempts, separately stored qualitative feedback,
  pairwise comparisons, adjudications, audit events, and rate windows;
- a private R2 binding whose keys are pinned to the exact campaign and frame;
- fragment-carried capabilities that are converted to Bearer authorization in
  the browser and stored only as SHA-256 hashes in D1;
- optimistic per-seat draft revisions and immutable one-attempt-per-seat/frame
  constraints;
- a blind-gate close operation that requires every active seat to finish every
  frame before it computes pairwise comparison;
- explicit unstarted-seat removal, authored-seat capability rotation, and
  separate disagreement adjudication; and
- remote draft persistence and authenticated blob rendering in the existing
  cold-entry annotation workstation.

The exact source workspace accepted by the campaign-preparation tool is:

- manifest SHA-256
  `7783bfa0c857e0fa7ec73f602c939bc986388127258bb5ee82ad98980c99b255`;
- authorization SHA-256
  `e3b5fddaac6611317c365c57f7eafc184360be2ff67bef1075411fea40575096`;
- 30 train-only calibration frames; and
- 30 pristine `unreviewed` annotation documents with zero attempts,
  comparisons, resolutions, or audit entries.

The local R2 experiment workspace was not used because it contains one prior
authored attempt. The preparation tool fails closed if the exact hashes,
transfer/human-annotation authority, image bytes, frame count, or pristine
annotation state differ.

## Results export and local promotion decision

Completed hosted labels need a path back into the canonical local v2
calibration workspace. Three shapes were compared.

1. Add an owner API endpoint that returns raw label results. This would widen
   the live service while the human campaign is active and would require a new
   Worker deployment. It was rejected.
2. Export the full D1 database and promote from that dump. This would copy
   capability hashes, rate-limit windows, drafts, and unrelated operational
   state that the local calibration record does not need. It was rejected.
3. Run an allowlisted, local Wrangler query twice, require identical normalized
   results, and feed the private no-overwrite bundle to a separate Python
   promoter. This is the chosen boundary.

The exporter accepts only the pinned first campaign after it reaches a terminal
state. Promotion v1 also requires exactly two completed active reviewers. The
hosted service supports larger panels, but the local v2 annotation contract
allows one primary attempt and one verification attempt per round. Silently
discarding a third review would weaken the evidence.

For agreement frames, the left comparison seat becomes the local primary and
the right seat becomes the blind verifier. For disagreement frames, the sealed
hosted adjudication becomes the canonical local attempt. Hosted adjudication
IDs are mapped to schema-valid local attempt IDs and recorded in the promotion
receipt.

The promoter rechecks the pristine manifest, authorization, policies, image
bytes, attempt payloads, comparison details, and terminal adjudication state.
It writes a new gitignored workspace and leaves the source unchanged. Its
receipts remain machine evidence: they do not assert reviewer identity, human
approval, model readiness, or production cutover.

## Candidate verification boundary

The local candidate passed:

- JavaScript validator and pairwise-comparison tests, including equivalence
  with the canonical Python v2 comparator on a tolerant-geometry fixture;
- schema/source security contracts for no raw capability storage, exact
  origin, private frame access, request limits, rate windows, append-only
  attempts, blind-gate completion, and distinct role routes;
- a disposable two-seat API campaign with 60 synthetic control attempts,
  cross-seat draft isolation, exact private-frame hash verification, no
  pre-reveal label fields, 30 computed pairwise comparisons, and correct gate
  closure; and
- a headless cold browser encounter covering owner invite creation, reviewer
  explanation, authenticated real-frame rendering, independently scrollable
  cold-entry controls, server-side draft resume after reload, and a 390-pixel
  reviewer landing page without horizontal overflow.

These are synthetic implementation checks. They do not count as human
calibration, reviewer identity proof, UX approval, inter-annotator agreement,
model readiness, or product cutover evidence. Those outcomes begin only when
distinct people use the deployed campaign invitations.

## Deployed campaign boundary

The durable service was deployed from exact product/operations revision
`8b77b3a4c99f0e2571992150c1c8c61dfb927b79` without merging to `main` or
changing the Film Room desktop application. Its exact Cloudflare boundary is
recorded in
`docs/launch/receipts/vision/2026-07-27-multi-review-campaign-deploy.md`.

The first real campaign contains the authorized 30-frame pristine calibration
set and three distinct reviewer capabilities. At handoff, all three seats
remain `invited`, and the database contains zero reviewer drafts, attempts,
feedback records, comparisons, or adjudications.

Deployment and pristine-state verification are system evidence only. They do
not show that three people received the links, understood the task, completed
independent reviews, agreed, or produced usable training evidence. The active
gate is now external human participation followed by a frozen reveal and, if
necessary, separately authored adjudication.

## Rollback

Delete the isolated Worker deployment, D1 database, R2 bucket, and the
campaign's local private invitation file; then remove the Worker application
and revert the remote-only workstation hooks. The current desktop product,
Blueprint evidence, local single-seat server, source calibration workspaces,
raw videos, and model artifacts remain outside this change.
