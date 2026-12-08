# Decision 0061 — integrate hosted human calibration without restoring the divergent product line

Status: accepted for bounded integration and continued mechanical development
on 2026-08-09. A second independent human review, campaign close or
adjudication, operator calibration approval, training, model selection, and
product cutover remain separate gates.

Current product base:
`1ca438f25c7660a60b45515abac28cb4d4f93094`

Imported implementation tip:
`d1fb1104789fd5800e90bba949a75626df818691`

## The divergent branch cannot be merged as a product update

Decision 0050 records that the earlier Vision branch diverged before the
approved Desktop Review, shared shell, native utilities, and beta-site rebuild.
It requires isolated Vision mechanisms to be restored from the current desktop
base. Merging the old branch would revive obsolete desktop files and competing
decision numbers.

The hosted calibration work is still useful. It contains a pristine 30-frame
campaign, an unlisted capability-based review service, independent reviewer
seats, append-only attempts, blind comparison, adjudication, invite recovery,
and a fail-closed result exporter and local promoter. Those mechanisms can be
integrated without adopting the divergent branch as product authority.

## Historical authority is preserved, not promoted

The original campaign decisions numbered 0061 through 0066 remain verbatim
under `docs/provenance/archive/vision-program-2026-07-25/decisions/`. Their
original revision identifiers and evidence boundaries remain historical
provenance. This decision is the current authority for the integrated
implementation.

The operator authorization recorded by historical Decision 0063 applies only
to the exact pristine 30-frame calibration workspace whose manifest SHA-256 is
`7783bfa0c857e0fa7ec73f602c939bc986388127258bb5ee82ad98980c99b255`
and whose authorization SHA-256 is
`e3b5fddaac6611317c365c57f7eafc184360be2ff67bef1075411fea40575096`.
It does not create general third-party-transfer authority for the 1,008-frame
pool, raw videos, validation or locked-test media, model providers, weights, or
product data.

## Current human evidence

On 2026-08-09, the operator reported completing the hosted Vision review and
provided a workstation screenshot showing 30 of 30 frames sealed. A read-only
remote state check at `2026-08-10T02:48:25Z` observed:

- campaign `campaign-a803e2d628b24863a17fddb5cd477647` remained `open`;
- `Reviewer 4` was the only active seat and was `complete` with 30 sealed
  attempts; and
- `Reviewer 1`, `Reviewer 2`, and `Reviewer 3` were `removed`.

The operator report and stored attempts establish one completed reviewer seat.
They do not verify a legal identity, establish independence from another
person, approve the ontology, or close calibration. The operator does not need
to repeat the same 30-frame review.

## Decision

1. Integrate only the campaign worker, isolated prototype, exact-authorized
   calibration preparation, local Vision Lab changes, tests, runbook, receipts,
   exporter, and no-overwrite local promoter onto the Decision 0050 product
   line.
2. Keep the Worker unlisted and capability-scoped. Keep raw capabilities,
   private paths, images, labels, and promoted workspaces outside Git.
3. Preserve the exact 30-frame transfer authorization. Do not infer broader
   rights from the deployed service or from completion of one seat.
4. Preserve the completed `Reviewer 4` attempt set. Do not ask the operator to
   repeat it or replace it with agent or synthetic labels.
5. Add one separate active seat for a genuinely different person. The v1
   promotion path requires exactly two active seats, both complete across all
   30 frames.
6. Keep the campaign open until the second seat finishes. Then freeze blind
   review, compute every pairwise comparison, and complete separate
   adjudication for every disagreement before export.
7. Permit unrelated product work and generated-only mechanical Vision work to
   continue while the second human review remains open. Do not start real-data
   training or claim calibration, model, cutover, or release readiness.
8. Export and promote only through the read-only D1 exporter and no-overwrite
   local promoter. Their output remains machine-computed evidence until the
   operator explicitly approves the exact resolved calibration snapshot.

## Mechanical gate

Before this integration advances its branch:

- the Worker tests and syntax checks pass;
- the next-reviewer handoff refuses any state except the exact one-complete-seat
  campaign, never overwrites its private share file, and persists the returned
  capability before checking remote postconditions;
- the complete Vision v2 check passes from the current product base;
- the exporter refuses an open, incomplete, inconsistent, or unadjudicated
  campaign without writing output;
- promotion revalidates the exact export, source manifest, source image hashes,
  attempts, comparisons, and local v2 histories;
- historical decisions remain under the archive boundary; and
- the product baseline, development plan, and provenance register name one
  completed seat and the remaining second-human gate without claiming identity
  or approval.

## What this does not approve

This decision does not approve reviewer identity, reviewer independence before
a second person participates, ontology quality, human calibration, the full
annotation campaign, validation or locked-test evaluation, a training freeze,
real training, an eligible model, derived-weight distribution, engine cutover,
or release readiness.

## Rollback

Revert the bounded integration commit while retaining the historical campaign
decisions and deployment receipts in the archive. Do not delete or rewrite the
completed remote attempts. If the service must be retired, export its audit and
authored state first and preserve the private evidence under the campaign's
retention boundary.
