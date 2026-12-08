# Social publishing APIs — what "fully automate" can actually mean

**2026-07-20** · Research for the club-automation ask (`research/current-state/club-one-director-interest.md`). Every platform claim below was fetched in-session from the vendor's own developer docs, URLs inline. Scheduler behavior is mixed-confidence and labeled per source — Buffer verified, Later/Hootsuite/Sprout snippet-only (403 to fetch), per the research-provenance rule.

## The headline: one platform is structurally closed to us

**TikTok public auto-posting is unavailable to a tool built for one club — not slow, not expensive, unavailable.** Two clauses combine: unaudited clients are capped at `SELF_ONLY` privacy, and the audit requires that a client "should be intended for a wide audience, not limited to internal groups/private use" ([content-sharing guidelines](https://developers.tiktok.com/doc/content-sharing-guidelines)). A single-club tool is private use by TikTok's own definition, so it cannot pass the audit that would unlock public posting.

Buffer/Later/Hootsuite auto-publish to TikTok because they are already-audited clients serving the wide audience TikTok demands. Their existence is evidence *against* our being able to do the same, not for it.

The honest TikTok path is `video.upload` to the creator's inbox: the video lands as a draft, the club taps the notification and finishes in-app. No audit, works today, capped at 5 pending shares/24h.

## Per platform

| | Reachable? | Gate | Practical caps |
|---|---|---|---|
| Instagram Reels | Yes | IG professional account + FB Page; permissions gate (see below) | 100 API posts/24h; 300MB; 3s–15min; moov atom at front |
| Facebook Page Reels | Yes | Page access token with `CREATE_CONTENT` | 30 Reels/24h; 9x16 required; 3–90s |
| YouTube Shorts | Yes, after an audit | Uploads land **private** until a compliance audit passes | 100 uploads/day; Shorts inferred from vertical+duration |
| TikTok public | **No** (own-build) | Audit requires wide-audience client | — |
| TikTok draft-to-inbox | Yes | `video.upload` | 5 pending/24h |

Instagram gotcha to pre-check: an account subject to **Page Publishing Authorization** cannot publish via API until PPA is completed — a club Page that never went through PPA fails on first attempt.

## The Meta question worth a half-day test

Meta's App Review + Business Verification (screencast per permission, business documents, no published verification timeline) is the expensive path. There may be a cheap one: Standard Access is auto-approved for Business apps with no review, and Meta states review is unnecessary "if only users with app roles will access it" ([access-levels](https://developers.facebook.com/docs/graph-api/overview/access-levels)).

**Unverified, and load-bearing.** Whether content publishing actually succeeds under Standard Access for the *club's* account (authorized by a user holding an app role) is not stated in the access-levels doc, the permissions reference, or the content-publishing guide — all three were fetched, all three are silent. Posting to your own connected account in dev mode is well established; a client's account is exactly where Meta historically pushes toward Advanced Access.

The discriminator is empirical and cheap: stand up a dev-mode Meta app, add an app-role user, link the club's IG professional account, attempt one container→publish. Half a day, and it decides whether IG+FB are free or cost weeks of verification.

## Two doc contradictions worth knowing

- Instagram's published-post cap is **100/24h**, not the 25 or 50 figures that circulate in secondary sources.
- YouTube's own quota page contradicts itself: `videos.insert` is described both as its own bucket at cost 1 (100 uploads/day) and, in the same page's prose, as costing 1600 units against the 10,000 pool. Plan against 100/day, verify in the Cloud Console before relying on it.

Neither cap binds a club posting a handful of highlights per event.

## What this means for the product

**"Fully automate" has a ceiling set by platform policy, not by our engineering.** YouTube's developer policies prohibit clients that "automate or trigger... uploads... without the user's prior specific and express consent" and require that "users must have final control over the data that will be published." TikTok requires a content preview, an unset-by-default privacy selector, and express consent before transmission.

Every one of those policies describes the review-then-approve loop the console already has. The operator-reviewed queue is not an obstacle to automation — **on three of four platforms it is the compliance mechanism.** The caption layer shipping as drafts-only (R6, 2026-07-20) is therefore correct under platform policy, not just under our own DP-3.

**Re-scope the standing deferral.** `output-layer-design.md` says "Auto-publish to platforms. The operator posts; the tool prepares." This research adjudicates it: that's a reasonable v1 default, not a permanent constraint. Not forbidden for IG/FB (pending the Standard Access test), audit-gated but achievable for YouTube, genuinely blocked for TikTok public. The line should read "not yet — except TikTok public, where the platform forbids it," which makes the deferral a decision rather than an assumption.

## Cheapest viable path

Build **render → draft → one tap**, and run the Meta Standard Access test in parallel:

1. Ship spec-compliant vertical renders + drafted captions + a publish queue (renders and captions exist today).
2. Wire TikTok via inbox-upload — works now, no audit, human finishes in-app.
3. Run the Meta dev-app test. If Standard Access publishes to the club's IG and Page, those go fully automatic with zero review burden — and IG+FB is the majority of a volleyball club's real distribution.
4. File the YouTube audit form the week public Shorts are actually needed; no penalty for filing early, no published SLA.

Avoid budgeting for: TikTok public Direct Post from our own client (structurally closed), and Meta Advanced Access as a near-term unlock (verification has no published timeline and is worst-case for a subcontractor without a registered business entity).
