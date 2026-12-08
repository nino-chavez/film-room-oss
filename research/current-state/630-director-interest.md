# 630 Volleyball director conversation — the ADR-0003 trigger event

**2026-07-20** · Current-state capture, written the day of. This is the "first time film-room is shown to a second person as a product" that ADR-0003 §5 names as the promotion trigger (full PRD + midstream Blueprint run). Operator's report, verbatim:

> "i spoke to the 630 director and showed the current browser app solution. there is heavy interst in expanding the solution to see if we can fully automate media and content generation and social media an dmarketing automation for the club"

## What this fires and what it doesn't

- **Fired**: ADR-0003's second-person showing → the midstream initiative is now due (new initiative, fresh pilot-profile lock — never a mutation of this repo's blueprint.yml, per ADR-0001).
- **Not yet fired**: ADR-0001's revisit trigger is two-part — proves-out on real footage AND a concrete second party asks to pay. "Heavy interest" is not a willingness-to-pay data point, and the console still hasn't run one full event end to end (jpo ran pre-console).

## What the club actually asked for vs what film-room is

The director's ask — "fully automate media and content generation and social media and marketing automation" — is wider than film-room's current footprint on both ends:

- **Covered today**: ingest → analyze → review → graded renders → gallery/Drive publish → editor handoff.
- **Named but parked in this initiative**: caption drafts (R6, blocked on platform targets), FCPXML/EDL export (S5).
- **Not in any spec**: social scheduling/posting, marketing automation, channel management. This is a new product layer, not a feature of the console — and it reshapes the buyer question (the club buying *outcomes* vs the club operating *tooling*).

Note the shape: this ask is closest to commercial shape 2 (per-team/club content packages — operator runs the tool, club buys the automated output), not shape 3 (club-operated). That matters because shape 2 was the zero-blocking-work shape in the portability audit.

## Open questions that gate the pilot-profile lock (operator input needed)

1. What does "fully automate" mean to the director — approved-by-human-then-posted, or hands-off? (The review pass is the product's spine; U5 forbids invisible work.)
2. Who pays and from what budget — club operations, marketing, or per-team fees? Who has signing authority?
3. What channels does the club actually run today (Instagram/TikTok/site/email?), who operates them now, and what does that cost in hours or dollars?
4. Volume expectation: every event? every team? tournament-weekends only?
5. Consent/minors governance: what does the club's media-release cover for automated social posting of youth footage? (Local-first analysis is the easy half; automated *publishing* of minors' footage is the hard half.)
6. The willingness-to-pay ask itself — deliberately not made yet. It belongs in the next conversation, framed against whatever answers 1–5 produce.

These answers become the walkthrough citations the pilot-profile-lock reviewer requires; without them, Stage 1 buyer research would be fabrication.
