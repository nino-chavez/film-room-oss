# Decision 0041 — record Undecided without deleting review history

Status: accepted independently as the append-only representation of an
operator-cleared decision. Retained by Decision
[0042](0042-product-and-desktop-review-rebaseline.md).

## Context

Desktop Review lets the operator press `U` to return the current clip to
Undecided and use standard undo to restore a clip's prior decision. Film Room's
`reviews` table is append-only: every correction is retained because the
operator's decision history is evidence.

The existing closed decision vocabulary has no value that means “this clip has
no current editorial decision.” Deleting prior review rows would make the UI
look correct by destroying that history. Reusing Keep, Highlight, or Reject
would falsely claim an editorial judgment.

## Decision

1. Add `undecided` to the closed review-decision vocabulary and the database
   `CHECK` constraint.
2. Bump the database schema from version 2 to version 3. Opening an older
   database keeps the existing pre-migration recovery copy, rebuilds only the
   constrained `reviews` table, copies every row unchanged, and then admits
   the new value.
3. Clearing a decision appends an `undecided` review row. It never deletes or
   rewrites an earlier row.
4. `latest_review` maps a latest `undecided` row to no current review for
   operator-facing state. Full exports and review history retain the row.
5. Delivery, reels, handoff membership, captions, and Library filters continue
   to derive from the latest row. `undecided` matches no decided output.
6. Undo appends the prior decision again, or appends `undecided` when the prior
   state had no decision. Undo therefore remains auditable and reversible.

## Evidence required

- a version-2 database migrates to version 3 with every existing review row
  intact and one pre-migration recovery copy;
- a migration failure rolls back without modifying the original database;
- the API accepts `undecided`, returns no current review, and preserves both
  rows in history;
- restoring the prior decision appends a third row and makes that decision
  current again; and
- output membership excludes a clip whose latest row is `undecided`.

## Rollback

Use the existing verified pre-migration restore flow to return to the version-2
database. A version-2 application must not open the newer database because its
closed vocabulary cannot interpret `undecided`. No source media, adjustments,
or output files are migrated.
