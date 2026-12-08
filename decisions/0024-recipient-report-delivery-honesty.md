# Decision 0024 — Recipient report delivery honesty

Status: accepted for the isolated assisted-beta launch-kit branch

## Context

Generating the recipient-safe synthetic proof report exposed an internal
contradiction. The substrate correctly treated a completed `delivery_report`
job as a genuine delivery and calculated same-day turnaround, but the report's
Delivered list did not recognize that job type and rendered **Delivery in
progress**.

The same artifact cannot claim measured delivery timing and no delivered
artifact. This is not cosmetic marketing copy; it is recipient-facing product
truth.

## Decision

1. A completed, non-dry-run `delivery_report` job appears in the Delivered list
   as **Private event report — generated locally for recipient review**.
2. The report still lists only job types present in the substrate. It does not
   infer an album, reel, upload, or editor handoff.
3. A deterministic synthetic database must prove the completed report produces
   a same-day measured result, names the report as delivered, and does not say
   delivery is in progress.

## Evidence boundary

This proves report/substrate consistency. The synthetic report is not customer,
founder, real-event, performance, or willingness-to-pay evidence.

## Rollback

Revert this decision, the `delivery_report` rendering line, and its regression
test. No database, operator configuration, or generated customer artifact is in
the rollback boundary.
