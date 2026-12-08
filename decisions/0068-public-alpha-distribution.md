# Decision 0068 — drop the invite gate; distribute the alpha publicly

Date: 2026-08-11
Status: accepted by explicit operator direction, 2026-08-11.
Supersedes clause 4 of [Decision 0064](0064-internal-alpha-distribution.md).
Clauses 1, 2, 3, 5, and 6 of that decision stand unchanged.

## Decision

1. **The download page is public.** Stop describing the channel as an internal
   alpha for invited people, and stop asking readers to share the link only with
   people they invite.
2. **Stop blocking indexing.** `X-Robots-Tag` in `apps/portal/public/_headers`
   and the `robots` meta in `BetaKitLayout.astro` both said
   `noindex, nofollow`. Both are removed. Search engines may index the page.
3. **The canonical address is `https://apps.ninochavez.co/cutting-board`.**
   Verified live on 2026-08-11: `200`, 15,584 bytes, serving this repository's
   `apps/portal` build, with the macOS DMG link answering a range request `206`.
4. **The channel is "Public alpha".** The artifact availability field moves from
   `available-for-internal-alpha` to `available-publicly`.

## What this does not change

The gate that moved is *who may have the link*, not what the software is or what
is promised with it. Each of these stays exactly as it was:

- **It is still an alpha.** The page says so plainly and says to expect rough
  edges. Removing an invite list is not a claim of readiness.
- **There is still no support channel and no response schedule.**
  `docs/launch/support-policy.md` is unchanged.
- **The Windows installer is still unsigned** and has still never been run on
  Windows. The page must keep saying so.
- **The macOS build is still the signed, notarized 0.1.0 artifact** under its
  existing hash-bound key. This decision publishes an address, not a new build.
- **Decision 0065 stands.** The product has no buyer, no price, and no tier, and
  the source is public under AGPL-3.0.

## Why

The operator directed it, and the premise the gate rested on is gone. Decision
0064 wrote the invite framing when the source was private and the name was
unsettled. Since then Decision 0065 published the source under AGPL-3.0 and
Decision 0067 named the product. A public repository with a private download page
is a gate on the least sensitive half: anyone can already read, build, and
redistribute the source, so restricting who may fetch a convenience binary
protects nothing.

The `noindex` header is removed for the same reason. A page nobody may find is
only coherent while the thing behind it is unlisted, and it is not.

## The cost, named rather than discovered

- **This is irreversible in practice.** An indexed page is cached and archived
  beyond recall, which is the same property Decision 0065 named about
  publication. The link can be withdrawn; the record of it cannot.
- **Alpha software reaches people who did not consent to alpha risk.** The
  invite list was, in effect, a filter of people who had been told what they were
  getting. Everything that filter used to convey now has to be carried by the
  page's own copy, which is why the alpha status, the unsigned-Windows warning,
  and the absence of support stay prominent rather than being softened alongside
  the invite language.
- **Support pressure has no channel to land in.** The support policy is
  unchanged and says there is no commitment. A public download raises the volume
  of people who may expect otherwise.

## Still outstanding

Legal clearance on the name remains unobtained, carried forward from Decision
0067. Publishing more widely raises the cost of a collision without changing the
obligation.
