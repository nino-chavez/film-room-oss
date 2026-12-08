# Hudl — Competitive Analysis

**Verification date:** July 2026. Load-bearing claims tagged `[verified hudl.com Jul-2026]`, `[third-party]`, or `[not publicly verifiable]`.

## Positioning

The incumbent, team-priced video platform for sport programs. Hudl is a full stack — capture, hosting, analyst-supported breakdowns, AI stats, recruiting exposure — sold to **teams, clubs, and programs**, not individuals. For volleyball, Hudl's analysis is now branded **Hudl Assist** and is **powered by Balltime AI** (Hudl acquired Balltime; see `balltime.md`). Hudl is the nearest-neighbor incumbent the pilot is escaping: it *can* ingest arbitrary uploaded footage, but wraps it in the deepest lock-in of the set.

## 1. Capability inventory

Analysis is a **blend of automated AI and human-in-the-loop**:

- **AI breakdowns (automated, "New: AI breakdowns for even faster insights")** — computer-vision tagging: ball speed, trajectories, action classification, stat generation. Marketed as "working 24/7 to tag games as they're played." Enabled via Balltime integration for club and practice analysis. `[verified hudl.com/products/assist/volleyball Jul-2026]`
- **Analyst-supported breakdowns (human-in-the-loop)** — Hudl staff manually tag and compile analysis into interactive reports; historically the core of "Hudl Assist." Present on the Plus tier and above. `[verified hudl.com/pricing/club/volleyball Jul-2026]`
- **Priority queue (human-ops artifact)** — "Standard Priority" (data in request order) vs "Express Priority" (jump the queue). The existence of a queue is the tell that human/heavy-compute breakdown is still in the loop. `[third-party — Hudl Assist FAQ summary]`

**Volleyball stat surface extracted** `[verified hudl.com/products/assist/volleyball Jul-2026]`:
- Offense: Attack Attempts, Kills, Attack Errors, Hitting %, First-Ball/Transition results, Assists, Ball-Handling Errors
- Defense: Solo/Assisted/Total Blocks, Digs
- Serving: Service Attempts, Aces, Service Errors, Serve Quality Rating, Serving %
- Serve-Receive: Receptions, Receiving Errors, Pass Quality Rating
- Rotational: Service/Reception Points Won/Lost, Service Win %, Side-Out %
- Reports: Setter Tendencies (zone-based), Attack Tendencies (location/success), Box Scores, Trends, Goals, 3D stat maps, heatmaps (Premier tier)

**Availability by level** `[verified/third-party Jul-2026]`: Club match+practice breakdowns available now; college practice available (match via Volleymetrics or Assist); **high-school match+practice breakdowns "coming in 2026."**

## 2. Volleyball: first-class

**First-class sport.** Hudl runs a dedicated volleyball Assist product line, volleyball-specific stat taxonomy, setter/attack tendency reports, and owns Balltime (a volleyball-native AI) and Volleymetrics (college volleyball). Volleyball is a strategic vertical, not an afterthought.

## 3. Pricing + packaging

**Buyer = team / club (coach-administered).** Athletes get sub-profiles for recruiting; parents are not the buyer. Club volleyball single-team tiers `[verified hudl.com/pricing/club/volleyball Jul-2026]`:

| Tier | Price/yr | Includes |
|---|---|---|
| Core | **$500** | 50 hrs storage, 1080p, mobile capture, livestream |
| Plus | **$1,400** | 100 hrs storage, analyst-supported breakdowns, rotational stats, scouting reports |
| Premier | **$1,600** | 200 hrs storage, advanced analytics (3D stat maps, tendencies, heatmaps), college-matching tools |

Multi-team / club-wide = **opaque** ("discounts up to 25%," contact sales). Hudl's own sport/level/opponent-scouting factors mean the real number is quote-driven. `[verified Jul-2026]`

## 4. Lock-in surface — LOAD-BEARING

This is where Hudl is worst for the pilot's independence motive.

- **Ingest model: accepts arbitrary uploaded footage** (via Balltime path — camera roll, any device). So it *could* serve owned footage. `[verified — see balltime.md]`
- **Ownership + license grant:** Hudl "does not claim ownership" of uploaded content, **but** the Org "grants Hudl and its Affiliates and each of their service providers a license … to use, hold, maintain, reproduce, modify, and distribute such Content." That is a broad distribution license over your footage. `[verified hudl.com/terms/streaming (Streaming Terms) Jul-2026]`
- **Export is subscription-gated and revocable:** "Organization agrees that it will download Content **only as permitted by the Platform** and will **delete and promptly stop using such downloaded Content upon the conclusion of the Subscription Term.**" Your access to your own footage/data ends when you stop paying. `[verified hudl.com terms Jul-2026]`
- **Data export (touch events, stat CSV, timestamps):** limited; third-party integrators (e.g. Just Play) document friction exporting from Hudl. `[third-party — justplayss.zendesk.com]`

**Net:** hosted, license-granting, delete-on-cancel. Structurally the opposite of "own your footage and analysis."

## 5. What Hudl deliberately does NOT serve

- **No solo media-producer / content-asset workflow.** Everything is framed for coach performance analysis and athlete recruiting. No brand-templated deliverables, no social-vertical export pipeline for a club's media operator, no copy generation.
- **No local / self-hosted option.** Cloud-only, subscription-only.
- **Not sold to an individual who owns footage** — the unit of sale is a team/club seat.

## 6. R-dimensions (see visual-voice-motion-research.md)

- R-2 voice: product-declarative, performance-outcome framed ("Power Your Team with AI Volleyball Stats"). `[verified hudl.com Jul-2026]`
- R-1 / R-4 / R-5 in-app: mostly **behind login** — recorded as not-observable in the R file except where marketing/app-store surfaces show it.

## Sources
- https://www.hudl.com/products/assist/volleyball
- https://www.hudl.com/products/assist/volleyball/ai
- https://www.hudl.com/pricing/club/volleyball
- https://www.hudl.com/products/balltime
- https://www.hudl.com/hudl-balltime
- https://www.hudl.com/terms/streaming
- https://www.hudl.com/eula
- https://justplayss.zendesk.com/hc/en-us/articles/221265888-Exporting-From-Hudl
