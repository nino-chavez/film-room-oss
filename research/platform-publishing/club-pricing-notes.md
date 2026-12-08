# Club pricing — who actually pays, and how

**2026-07-20** · Partial research, retried after an initial round in which three delegated agents failed. Vendor pricing below was fetched in-session and is cited; anything unfetchable is labeled so rather than asserted. Demand-side numbers (club dues, videographer rates) are still open.

## Finding 1 — the club-software category hides its prices

Verified by direct fetch: **LeagueApps** ([pricing](https://www.leagueapps.com/pricing/)) publishes no dollar figures — the model is "a small % of your online transactions," no cost for offline payments, one-time setup fee, no subscription or contract. **Hudl** ([products](https://www.hudl.com/products/hudl)) shows no pricing at all and routes to Contact Sales. **SportsRecruits** redirects its pricing path to a login portal. **SportsEngine** and **TeamSnap** returned 403/404.

So public research cannot answer "what would Club One pay" — the category prices per account. That number comes from the director conversation, not the web. It moves pricing from a research task to a sales-discovery task, which is where the six open questions already point (`research/current-state/club-one-director-interest.md`).

**The structural signal**: LeagueApps taking a percentage of registration transactions rather than a subscription means the club never writes a check against an operating-budget line — the money rides a flow it already collects. A flat annual SaaS fee asks Club One to do exactly what its incumbent vendors avoid asking.

## Finding 2 — the closest comparable monetizes the FAMILY, not the club

**Trace** ([pricing](https://www.traceup.com/pricing), fetched — the one competitor publishing real numbers):

| | Monthly | Yearly |
|---|---|---|
| AI camera + tripod lease | $99 one-time | **free** |
| PlayerFocus Basic (last 5 games, 2 family members) | $25/mo | **$180/yr** |
| PlayerFocus Pro (all games, analytics, own edits, 4 family members) | $35/mo | **$300/yr** |

Two things matter more than the numbers. First, **hardware is given away and the subscription is the business** — the reverse of how a club would naively price a media service. Second, and decisive: the unit is a *player's family*, not a club. Trace records "unlimited teams, games, and players" but sells personalized player highlights shared with 2–4 family members.

At $180–300/year/family, a club of 10–30 teams (roughly 100–300 families) sits on **$18k–90k/year of demonstrated family willingness-to-pay** in the immediately adjacent category. That is an order of magnitude more than a club would plausibly move from an operating budget — and it converges with Finding 1: both incumbents route around the club's checkbook.

**Veo** publishes tiers including a "Club" plan (unlimited hours, 10 teams, 300 users) but renders prices client-side; raw HTML carries no figures. Unverified, noted only for the shape: a club-level tier exists in this market.

## Finding 3 — generic AI clipping is cheap, which sets a ceiling

**Opus Clip** ([pricing](https://www.opus.pro/pricing), fetched): Free / **$15 mo Starter** / **$29 mo Pro** / Business custom. Pro includes multi-platform posting to Shorts, TikTok, and Reels. **Eklipse** 403'd (unverified).

A general-purpose clipper costs a club $29/month. Anything we sell has to be worth a visible multiple of that, and the justification can't be "it makes clips" — it has to be the volleyball-specific understanding, the operator's curation, and the club's own branding. Generic automation is a commodity with a published price.

## ADJUDICATED 2026-07-20 — the club pays, both ways

**Operator decision: per-event fee AND flat annual club fee. Per-family is out.**

This is contractor-services-with-tooling, not a SaaS product with a services arm: the club pays a recurring fee for the platform and per-event fees for the work, and the operator keeps running the tool.

**What the decision buys — the reason it's the right call beyond revenue:**

- **ADR-0001 survives intact.** No multi-tenancy, no auth, no per-tenant storage, no billing infrastructure. The club is a customer of *outcomes*, not an operator of software, so "local-first, single-operator" stays true rather than becoming a thing to apologize for.
- **The consent surface stays small.** Per-family would have required per-player identity — exactly what ADR-0002 refuses and what `bipa-and-minors.md` identifies as the risk boundary. Declining that revenue declines the hardest legal problem with it.
- **Zero blocking engineering** (portability audit): the operator-runs-it shape needs none of the CONFIG/SEAM/PLATFORM remediation that a distributed product would.

**The honest objection to carry into the conversation.** This is the shape with the *weakest* external evidence — both incumbents deliberately avoid asking a club to write a budget-line check (LeagueApps rides transactions; Trace bills families). The counter is that those are cold software vendors selling into a club with no relationship. Nino is already an incumbent service provider delivering work Club One pays for; the annual fee attaches to an existing relationship rather than opening a new procurement conversation. That's a real difference, but it's an argument to *make*, not an assumption to hold — and it's why the per-event component matters: it keeps revenue tied to work the club already values while the recurring fee is being earned.

**Pricing has to clear the Opus Clip floor.** A club can buy generic AI clipping for $29/month. The annual fee is defensible only as the whole media operation — volleyball-specific selection, operator curation, club branding, delivered assets — never as "software that makes clips."

**Build implication, named here so it isn't lost**: a flat annual fee needs *visible* value at renewal time. The substrate already knows everything a season-value report would contain (events covered, clips reviewed, highlights delivered, albums published, captions drafted). A per-event delivery summary is cheap to render and is the artifact that justifies renewal — the one genuinely new surface this payer model implies.

## Finding 4 — the demand-side numbers, including Club One's own

Fetched and verified:

**Club One's published girls full-season pricing** ([source](https://clubone.com/girls/full-season-pricing-2/)): $3,400 season fees + $400 apparel + $70 practice ball + $80 AAU/USAV memberships ≈ **$3,950 base**, with travel tournaments invoiced separately ($255–510 each). A national-track player lands **$4,900–5,500 all-in per season**. No tier differentiation — all teams pay the same base.

**Volleyball recruiting video, per athlete** ([VolleyVideo](https://www.volleyvideo.com/plans-pricing)): $450 single video, $600 starter, $1,000 advanced, $1,350 premium. One-time purchases with validity windows, not subscriptions. No club/bulk rate published.

**Sports media day rates** ([practitioner source](https://www.coachtak.com/Blog/How-Much-Does-Sports-Photography-Cost)): ~$1,100/day for university work with strict turnaround, metadata tagging, and organized delivery; ~$50/game for tournament coverage with slow turnaround and generic file naming; ~$75 for a single 30-minute game.

### The finding that cuts against the annual fee

A 20-team club moves roughly **$680K/year in dues** — but that is coaching, gym, travel, entry fees, and uniforms. Media is a rounding error inside it. The realistic media-adjacent pool is on the order of **$10–25K/year per club**, or 1.5–3.5% of what those families already spend, and it has three properties hostile to a club-billed subscription:

1. **It doesn't flow through the club.** It flows family → third-party editor, one athlete at a time. There is no club budget line for an automation service to displace; we would be *creating* one, which is a harder sale than replacing one.
2. **It's one-time, not recurring** — VolleyVideo sells validity windows, not subscriptions.
3. **The willingness-to-pay signal points at families**, who demonstrably absorb $4–5.5K/season and then pay another $450–1,350 for a reel.

Caveat on the pool estimate: it rests on an assumed 25–50% recruiting-video attach rate among 15–18U athletes. **No public attach-rate figure was found**, and that number breaks the tie — at 10% attach the pool is ~$4K/club and dead; at 60% it's ~$30K/club. Ask Club One directly rather than researching further.

## Finding 5 — there IS an incumbent, and it caps the software price at ~$3,000/yr

**Gipper** ([pricing](https://www.gipper.com/pricing), [youth club sports](https://www.gipper.com/youth-club-sports)) sells this category to youth clubs today: **Basic $625/yr, Pro $1,500/yr, Premier $3,000/yr**, annual billing, accepts POs. Graphics/newsletter templates, one-click club-brand application, social scheduling to unlimited channels. Operated by **club staff**, not a vendor. Named customers include **OVR USA Volleyball**.

**Box Out Sports** ([pricing](https://boxoutsports.com/pricing)) confirms the band from the adjacent school/college segment at $480–$2,400/yr.

**The hinge: Gipper has no video production from footage.** It brands and distributes media the user brings. The sports-video-AI tools in `research/competitive/2026-07-16-gap-sweep.md` produce clips but do no club-branded multi-team distribution. So the unoccupied slot is not the category — it is the **seam**: footage → auto-highlight → club-branded → distributed. Gipper owns the back half only.

### The contradiction, resolved

The JVA's own model budget for a 15-team club ([financial plan](https://jvavolleyball.org/financial-plan-15-team-club/)) shows $266,400 revenue and $49,825 net with **zero line items** for media, photography, videography, social, or content — the only adjacent entries are Advertising $2,000 and Website $3,000. Yet Gipper sells to volleyball clubs at $625–3,000.

Both are true: this is **discretionary spend drawn from the advertising/website lines or from net, not a dedicated budget line.** Willingness to pay is real and capped low.

### Consequences for the model

- **The annual fee has a ceiling.** A club prices our software against Gipper's ~$3,000/yr, which sits right on top of JVA's combined $5,000 advertising + website allocation. The *services* half is a different ladder (contractor rates, or volunteer labor) — which is why the per-event fee, not the platform fee, carries the revenue.
- **The sale is split, and half is category creation.** Clubs already on Gipper are a displacement sale. Clubs staffing social with volunteers are not: Big City Volleyball advertises its social-media coordinator role compensated in "flexible schedule, staff outings, complimentary open plays, apparel" ([posting](https://www.bigcityvolleyball.com/social-media-coordinator)) — barter, no wages. Displacing free labor is the harder half.
- **Revenue-share is dead on arrival.** Club sponsorship inventory is venue-based — Absolute Volleyball Academy sells $1,250–$15,000/yr packages built on wall murals, banners, and live-stream ads ([sponsorships](https://avatexas.com/sponsorships/)) with **social media not a named benefit at any tier**. There is no content inventory to attach a share to.

### The three blocked vendors, closed

- **SportsEngine — verified.** The `sportsengine.com` 403 is real, but a second host is not blocked: [discover.sportsengineplay.com pricing](https://discover.sportsengineplay.com/solutions/pricing/in-app/). Free tier $0; Premium **$69/month**. *The page contradicts itself on the annual figure — the plan card says $749/yr, the comparison table says $595/yr — so quote the monthly only.* Premium includes websites and unlimited team notifications; **sponsorship finder tools sit in the FREE tier**. No highlight video, no social graphics, no social posting in either tier. (The circulating "3.25% + $2 per transaction" rate remains **unverified** — the help center 403s and returned empty through a real browser on three attempts. Do not ship it as fact.)
- **SidelineHQ — a decoy, drop it from the competitor set.** The reachable product is at `sidelinehq.co` (not `.com`, which is why earlier fetches died) and sells **athletic equipment inventory management** — jersey and gear check-in/out, serialized tracking, loss audits — at $800/yr first sport, capped at $1,600/yr. Not club ops, not content, not media. Three unrelated companies share the name (Pinger's second-phone-number app, sidelineHD livestreaming, and this equipment tracker); whichever landed on the list, none is a competitor.
- **BallerTV — partially closed, and the wall is the finding.** `/clubs` and `/organizers` 404 because those paths do not exist; the real organizer funnel is a separate site ([partnerships](https://partnerships-ballertv.webflow.io/)). It claims partnerships with "hundreds of organizations" to capture and stream every court, then drops to a contact form. **No revenue share, no fee structure, no percentages published** — the organizer relationship is negotiated per event, not productized. Monetization is parent-facing subscriptions; there is no club-facing SKU. A contractor pipeline is verified, including [videographer signup](https://www.ballertv.com/videographer-sign-up-account). (The circulating "$300/day" contractor rate is aggregator-only — **unverified**.)

## Finding 7 — nobody sells service AND tool, which is exactly the adjudicated shape

The clearest structural result in the whole research set:

- **BallerTV is service WITHOUT tool** — paid contractors and cameras in venues, subscriptions sold to families. The club gets exposure, not software. Note they already hold USA Volleyball and regional association relationships, so the staffed-media-operation half is well established in volleyball specifically.
- **Gipper and Box Out are tool WITHOUT service** — they sell templates; the club's own staff makes the graphics.
- **LeagueApps is a partial exception**: its pricing names custom website design and branded team apps as annually-priced add-ons — done-for-you service attached to software, but a one-time build, not recurring media production.

**The combination — the operator runs capture and edit while the club gets tooling on top — appears from no vendor reached.** That is precisely the model adjudicated on 2026-07-20. Hold it loosely given how many partnership pages are quote-walled, but the gap reads as real rather than an artifact of incomplete searching.

### The sponsorship corollary

**TeamSnap pays clubs rather than charging them**: guaranteed sponsorship minimums from $250 scaling to $5,000 by registration volume, at [no additional cost](https://www.teamsnap.com/for-business/guaranteed-sponsorships), roughly a 200-player minimum. Across every club-ops platform reached, sponsorship and monetization tooling is a **free inducement riding on registration and transaction revenue** — nobody charges for it.

Two consequences: it reinforces Finding 5's conclusion that revenue-share has no inventory to attach to, and it sharpens the pricing warning — a club's mental model of "monetization features" is *free*, because every platform gives them away to win the registration business. **And nobody in the set sells highlight video at all.**

## Finding 6 — the attach-rate tie-breaker resolves against per-family

The open question from Finding 4 — what share of recruiting-age athletes buy a recruiting video — has no published figure. A bounded estimate from participation data, arithmetic shown:

- Recruiting-age (15–18U) club girls, US: **~120,000**; graduating cohort **~30,000/yr**.
- College volleyball participants across NCAA + NAIA + NJCAA: **28,419** ([scholarshipstats](https://scholarshipstats.com/varsityodds)) → **~7,100** freshman spots/yr → **~6,465** club-sourced (91% of college players played club).
- Commit rate: **~21%** against the graduating cohort, **~5.4%** against the full 15–18U pool. Same fact, two denominators — mixing them is what inflates the model.

Two independent framings converge: an annual-subscription shape (5.4% realized × 2–3x aspiration multiplier) gives **11–16%**; a one-time senior-year shape (25% of pool graduating × ~40% senior attach) gives **~10%**. Both land at **~10–15% of the recruiting-age pool per year**.

For a 20-team club: ~220 athletes, ~90–110 recruiting-age, **9–16 paying families/yr**, at $300–500 blended → **$2,700–8,000/yr**.

**The 60% scenario is dead.** It would require 11x the realized college rate and exceeds even the 49% of youth-sports parents who believe their child is scholarship-worthy (NY Life Wealth Watch 2025, snippet-level — a *belief* ceiling, and paying is a far higher bar than believing).

Two consequences beyond the number:

- **Tier mix beats team count.** Attach concentrates in top-tier national 16–18U teams and is near-zero on local/regional teams. "10–30 teams" is the wrong sizing variable; a 12-team national-tier club outperforms a 25-team regional one.
- **$4–8K/yr cannot fund a service on its own** — at or below a single season's videographer contract. Per-family recruiting revenue is an *attach* to a club-funded product, never the primary line.

This independently confirms the adjudication: the payer model that was rejected on principle (identity, consent, PRD non-goals) also fails on arithmetic. Do not revisit it on revenue grounds.

Downgraded and not to be used: NCSA's "175,000 premium members" (absent from [NCSA's own page](https://www.ncsasports.org/who-is-ncsa) when fetched); SportsRecruits' "400,000 athletes" (snippet-only, all-sports, free profiles).

### Why this does not overturn the adjudication

The "money is with families" conclusion points at a pool the PRD already declares permanently out of scope: *"No coach, parent, or recruiting persona — ever (non-goal)"* and *"recruiting artifacts"* among the non-goals (`docs/content/product-requirements.md`). The operator's rejection of per-family is consistent with the product's own stated boundaries, not a revenue oversight — and it independently avoids the identity/consent surface (`bipa-and-minors.md`).

What the data *does* change is the risk weighting inside the adjudicated model:

- **Per-event fee: strengthened.** The ladder from $50/game to $1,100/day is set by **delivery discipline — metadata, naming, turnaround** — not by capture. That is precisely the axis the console automates, so the tool is an argument for billing at the premium tier while delivering faster. This is the best-evidenced revenue line in the entire research set.
- **Flat annual club fee: weakened, not dead.** There is no existing budget line to displace. It has to be created, and created against a club whose media spend today is plausibly near zero. That makes the per-event component the anchor and the annual fee the thing that must be *earned* into existence — which is what the delivery-report surface is for.

## Finding 8 — the club media market is free-to-club, and parents already pay

The open question was whether "club pays a media contractor an ongoing fee" is established practice with a going rate. **It is not, and the dominant model runs the opposite direction.**

**The free-to-club vendor model, verbatim** ([Micheal Hall Photography, shoots club volleyball + SCVA/AAU](https://www.vbpics.com/teams.html)): *"There is no cost to the club to have us photograph, we rely on high quality products to generate interest and purchases from families."* Team packages start at $35, parent-paid — **and the club still receives digital files "for use on the club website, social media and in recruiting materials."** The club gets its content for $0.

Same structure at tournament level: [Glossy Finish](https://www.glossyfinish.com/aau/), an AAU official photographer, charges families $295 for two matches ($395 on-site). The organizer is not the customer; exclusive access is the consideration.

The one genuine counter-case has the wrong buyer: [Andrew Miller Photography](https://www.amillerjpg.com/mn-sports-photographer/twin-cities-volleyball-photographer) offers flat-rate full-season team contracts, but its testimonials cite booster clubs and *school athletic departments*, and pricing is quote-walled. School ADs do buy this way; club volleyball evidence is absent.

**Club media labor, where it is not a free vendor, is volunteer or barter.** Big City Volleyball's [media coordinator role](https://www.bigcityvolleyball.com/media-coordinator) pays in flexible scheduling, staff outings, complimentary open plays, and apparel — **no wages** — for consistent weekend and weeknight shifts. Reading this earlier as a single datapoint was too generous: the sweep says it is typical. VOLT Volleyball's [approved board minutes](https://cdn1.sportngin.com/attachments/document/c767-2906386/1-9-23_BOD_Meeting_Minutes_-_APPROVED.pdf) bundle photography with apparel under a **named volunteer board portfolio**, with no dollar figure and no contractor discussion. The [Badger Region's official 12-category junior club budget guide](https://badgervolleyball.org/sample-junior-club-budget/) has **no photography, video, media, marketing, or content category at all** — independent corroboration of the JVA model-budget finding.

### IRS primary data — the strongest evidence in the set

1,299 volleyball-club EINs joined against the IRS SOI FY2023 Form 990 bulk extract; **139 clubs matched with full financials**:

| Line | Share of sector expenses | Median where reported |
|---|---|---|
| Advertising & promotion | **0.3%** ($320,941 of $92.5M) | **$1,630/yr** (60% report nonzero) |
| Information technology | 0.3% | $2,966 (30% report) |
| Salaries | 16.9% | — |
| Occupancy | 13.1% | — |
| Officer compensation | 7.9% | — |
| Travel | 7.6% | — |
| Fees for services — other | 6.3% | **$70,676** |

The largest single club advertising budget in the entire dataset is **$26,197**. The IT median ($2,966) matches the verified vendor pricing almost exactly — SportsEngine $69/mo, Gipper $625–3,000/yr — so a club's entire software budget is one or two products.

**The line that matters most**: a media contractor is paid from "fees for services — other," which means **it competes with coaches**, not with a marketing budget.

Limits, stated: 139 clubs is the visible slice. Another 119 filed 990-EZ (no advertising field in that schema); roughly 1,000 more file 990-N postcards or are for-profit LLCs with no public financials — **including Club One itself**, which returns zero results in the IRS nonprofit database. The EIN list only catches orgs with "volleyball" in the legal name, so clubs like Munciana are missed. None of this rules out an individual club choosing to pay; it rules out an established practice with a discoverable rate.

### The finding that cuts hardest at the premise

**The free-to-club photographers already hand clubs digital files explicitly licensed for website, social, and recruiting use.** So the club's content gap is narrower than "heavy interest" implies. What is scarce is **editing and publishing throughput, not raw footage.**

That reframes the value proposition — and it happens to align with what the console actually does: it does not solve a footage shortage, it collapses the labor between footage and published output. Either the pitch **displaces the free-to-club vendor**, in which case revenue comes from families and the price to beat is Glossy Finish's $295 rather than a club budget line; or it attaches to the club's existing content operation — see Finding 9, which narrows how much of that operation we touch.

> **CORRECTION 2026-07-20** (same day, superseded by primary sources). An earlier version of this paragraph named **sponsorship fulfillment** as "the only place found where club media output ties to money the club actually collects." That is **wrong** and is retracted. Two real club sponsorship pages were subsequently fetched — [AVA Texas](https://avatexas.com/sponsorships/) (six tiers to $15,000/yr) and [AVC](https://avcvolleyball.com/sponsorship/) (four tiers to $10,000) — and **neither names social media posts as a deliverable in any tier**. What sponsors buy is wall murals, outdoor banners, court decals, uniform logos, livestream and big-screen ads, plaques, and newsletter placement. Physical signage and event presence, not content production. Search results claiming clubs promise "social media shoutouts" per tier are snippet-only and are contradicted by both primary sources. Sponsorship is not a content-revenue channel.

## Finding 9 — highlights are one of six content categories, and none of the revenue ones

The hardest finding in the set, and it constrains what "fully automate our media" can honestly mean.

**The JVA's own guidance to member clubs on what to post does not include game footage at all.** Its four canonical content types ([source](https://jvavolleyball.org/business-solutions-4-ways-to-boost-your-clubs-exposure-with-social-media-content/)) are match-day/tournament announcements, player spotlights, club updates (tryouts, fundraisers), and final score updates — every one described as **branded graphics, not video**. When JVA names tools ([source](https://jvavolleyball.org/business-solutions-6-ways-to-efficiently-execute-your-clubs-marketing-strategy/)) it names Canva, Google Drawing, CoSchedule, and Meta Business Suite. Graphics and scheduling. **No video editor anywhere in the recommended stack.**

### The two buckets

- **Calendar / promotional / operational** — tryout and registration promotion, schedules, roster reveals, score graphics, commitment announcements, sponsor recognition, culture posts. Templated graphics. Runs all twelve months. This is where the volume is.
- **Footage-derived** — tournament recaps and highlight reels. Seasonal, roughly a 4–5 month competitive window.

Estimated share for footage-derived work: **~15–20% of annual volume, one of about six recurring categories, and close to 0% of the content that drives club revenue.** The structural split is more defensible than the percentage — lead with the split.

Category detail worth carrying into the conversation:

- **Tryout/registration is the revenue push and is entirely graphics and logistics.** Zero footage. One nuance: JVA tells clubs to avoid DMing athletes and instead post reels and stories promoting *club culture* — so the video need in tryout season is culture content, not game highlights.
- **Commitments** recur at real volume ([TAV](https://www.tavvolleyball.com/college-commitments) lists 60+ across three classes; [Virginia Elite](https://www.vaelite.com/college-commitments) ~200 across ~20 classes), timed to the mid-November signing period. Format is a posed photo plus a graphic. Not footage.
- **Roster/schedule/results** is routine, high-frequency template work — JVA recommends score graphics that celebrate wins and pivot to individual performances after losses. Automated nowhere in the club tier.
- **Sponsor fulfillment** is physical signage, not content (see the correction above).

### The qualification that cuts both ways

Throughput *is* the scarce resource — JVA's whole recommended stack is production and scheduling tooling, and its advice to hand social duties to one coach "so accounts stay active without anyone feeling overwhelmed" states the problem outright. TAV's website news section returns "No news articles published" while the club stays active on social: publishing capacity is scarce enough that a whole channel dies.

But throughput is scarce **across the graphics-and-calendar bucket, which is the majority**. A footage-only throughput tool addresses the minority bucket. And the peer finding that no vendor sells highlight video to clubs reads two ways — a genuine gap, *or* a market that already discovered clubs won't pay for a seasonal minority category. **Gipper winning club business at $625–3,000/yr with templates and scheduling and no video production is consistent with the second reading.** This evidence cannot resolve which.

### Method limits, stated

This is a bounded estimate from prescriptive association guidance plus partial real-club evidence, **not a counted content audit** — no real club Instagram feed was enumerated (fetch access). One JVA article was member-gated and unread. A national volleyball media outlet's content mix was deliberately **excluded** from the ratio because it measures an editorial outlet's behavior, not a club's own publishing — including it would have produced clean-looking percentages answering the wrong question.

### The strategic fork this opens

Does the product need a graphics-and-calendar layer to be credible as a "club media solution," or does it position honestly as the **tournament-recap component that plugs into a club's existing Canva/Gipper workflow**?

On this evidence, **"fully automate our media" is not a claim this product can currently support** — and saying so first is stronger than being found out on it later.
