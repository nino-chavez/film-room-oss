# ADR-0005 — Publishing stays review-gated; the consent model is a named gap

**Status:** accepted · 2026-07-20
**Context:** the club ask ("fully automate... social media and marketing") tested against primary-source platform and release research.

## In plain words

**A person approves every post; consent is a known gap**

Nothing posts on its own. Captions are saved as drafts only. We checked the platforms' own rules, which turned a hunch into a firm decision: TikTok will not let a single-club tool post in public, ever; YouTube needs a rules check first; Instagram and Facebook depend on a permissions question we have not tested. The bigger point: YouTube and TikTok both require clear, per-clip consent. So the review-then-approve step is what keeps us compliant on three of the four platforms, not a hurdle. One more thing: the tool has no consent system yet. We wrote that down as a known gap to fix later, not an accident.

## Decision

**Nothing auto-publishes.** The operator reviews and approves every item before it leaves the machine. Caption generation ships as **drafts only** (`pipeline/captions.py`), and the standing auto-publish deferral is re-scoped from an assumption into an evidence-backed decision:

| Destination | Status | Gate |
|---|---|---|
| Instagram / Facebook Reels | not yet | untested Meta permissions question (half-day test) |
| YouTube Shorts | not yet | compliance audit, no published SLA |
| TikTok public | **permanently blocked** | audit requires a wide-audience client; a single-club tool is private use by TikTok's own definition |
| TikTok draft-to-inbox | available | human taps to finish in-app |

Separately: the product has **no consent model**, and that is recorded here as a known gap rather than an oversight.

## Why review-gating is not a limitation

YouTube's developer policies prohibit uploads "without the user's prior specific and express consent" and require users retain "final control over the data that will be published." TikTok requires a content preview, an unset-by-default privacy selector, and express consent before transmission.

**On three of four platforms, the review-then-approve loop is the compliance mechanism**, not an obstacle to automation. What DP-3 chose on craft grounds, platform policy independently requires. This should be stated to a club as a feature — they are responsible for minors' images.

## The consent gap, stated plainly

Twelve governing-body and club documents were fetched (`research/platform-publishing/bipa-and-minors.md`). Findings that bear on the product:

- **No American form reviewed names a contractor.** USA Volleyball's clause is two grants — capture "by USAV/RVA's authorized representative" and separate permission for third parties to *use* — so a club-hired operator's coverage is inferential, not written. AAU's media grant cross-references the wrong section entirely.
- **No US opt-out mechanism exists** in any of the five organizations; grants are bundled into registration, perpetual and irrevocable. UK safeguarding bodies by contrast treat exclusion as operationally mandatory.
- **JVA is the template**: it caps a media partner's rights to enumerated uses inside the partner's own platform, and credentials "content creators working on behalf of a volleyball club" with an annual application **and a background screen**.

Three product implications, deliberately *not* built yet because no client has asked and building a consent model nobody uses is speculative:

1. **A per-player consent flag defaulting to UNKNOWN**, not granted.
2. **An exclusion list that reaches the PUBLISH step**, not just the roster. This is the hard one: a rally has twelve players on court, so excluding one person may mean suppressing the whole clip — and it collides with ADR-0002's deliberate refusal to identify players, since exclusion-by-identity is the one place identity would be required.
3. **A publication gate distinct from the review gate**, because the forms draw their line at *destination* — internal review, family delivery, and public posting are three permission levels over the same footage.

**Trigger to build them:** the first time a club reports that any family has opted out, or the first engagement where the operator is not the sole publisher.

## Consequences

- BIPA is *not* the risk (740 ILCS 14/10 is a closed list of five identifiers; pose keypoints are not among them and are never used to identify). Release scope on publishing is.
- Before publishing minors' footage under a club engagement, confirm which release families signed, whether it names agents or contractors, whether anyone opted out, and at what granularity names may appear.
- An attorney should confirm this reading once before money changes hands — cheap against BIPA's $5,000-per-reckless-violation structure, even though the analysis lands outside it.
