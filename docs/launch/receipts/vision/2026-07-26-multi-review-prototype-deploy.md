# Multi-review calibration prototype deployment — 2026-07-26

## Evidence boundary

This receipt covers a synthetic click-through prototype only. The deployment
contains no real frames, reviewer invitations, submissions, labels, campaign
database, or durable reviewer state. It is not human review, campaign approval,
security acceptance, or evidence that the future D1/R2 service works.

## Exact source

- Branch: `codex/film-room-multi-review-campaign`
- Prototype commit:
  `bf8a184689651d9d4b6464984d2681d9f2ee48fe`
- Prototype path: `research/vision-multi-review-prototype`
- Historical decision:
  `docs/provenance/archive/vision-program-2026-07-25/decisions/0066-multi-review-calibration-campaign.md`
- Current integration authority:
  `decisions/0061-hosted-human-calibration-integration.md`

## Cloudflare boundary

- Account: the maintainer's established Cloudflare account
- Authentication: existing Wrangler OAuth session; no credential value was
  read, printed, persisted, or committed
- Pages project: `film-room-vision-review`
- Production branch: `prototype`
- Deployment ID: `fe24a4ca-1377-4839-9072-74f71a704e2a`
- Stable URL:
  `https://film-room-vision-review.pages.dev/`
- Immutable deployment URL:
  `https://fe24a4ca.film-room-vision-review.pages.dev/`

The project is separate from `film-room-portal`. It has no custom domain. The
page and response both declare `noindex`, `nofollow`, and `noarchive`; the
deployment remains public-with-link rather than authenticated.

## Verification

Local rendered encounter:

```text
vision multi-review prototype rendered encounter: PASS
```

The local Playwright walk asserted:

- owner progress is visible while labels remain sealed;
- reviewer preview explains the private-work boundary;
- browser-local prototype progress survives reload;
- reviewer progress advances and returns to the resume screen;
- the blind gate stays locked until every synthetic seat completes;
- comparison exposes an adjudication queue only after reveal;
- the 390 × 844 layout has no horizontal overflow; and
- no page or console errors occurred.

The first public probe reached the newly created Pages project during edge
certificate propagation and received a transient TLS mismatch/522. A retry
about 20 seconds later returned HTTP 200. The stable response then proved:

```text
cache-control: no-store
content-security-policy: default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'
referrer-policy: no-referrer
x-content-type-options: nosniff
x-frame-options: DENY
x-robots-tag: noindex, nofollow, noarchive
```

A fresh Playwright walk against the stable public URL repeated the owner,
reviewer-resume, blind-gate, results, and mobile-width assertions:

```text
deployed multi-review prototype encounter: PASS
```

## Open gate

The operator must review the live click-through and approve or revise its
campaign flow. Until then:

- do not implement the Worker/D1/R2 campaign service;
- do not publish real reviewer invitations;
- do not upload the authorized 30 calibration frames to this prototype; and
- do not treat synthetic interactions as reviewer feedback.

## Rollback

Delete the `film-room-vision-review` Pages project. Tracked rollback removes
the prototype, its test, and this receipt while preserving the historical
Decision 0066 under the archive boundary. The current hosted single-seat
calibration service and every real calibration workspace remain unchanged.
