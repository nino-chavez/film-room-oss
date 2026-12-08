# Film Room naming market and architecture screen

**Date:** 2026-07-26<br>
**Status:** market screen complete. Both named hypotheses eliminated — Film Room on
collision, Flickday on channel conflict (operator adjudication 2026-07-26, §Flickday
rejection). The later recommendation that an abstract mark should carry no category
meaning was superseded by the operator's 2026-08-10 comprehension requirement. See
`03-category-bearing-direction.md`.
**Product revision inspected:** `206f40cfc321aa7c3ac6a92abbb4f3438a8fb958`

This is a naming study, not a name-generation exercise. It records what the
product is, where the current name came from, which market language is already
occupied, and which brand architecture survives the product's commercial shape.
It does not treat domain availability, an agent score, or a synthetic persona
as human validation.

## Decision to make

Choose a public master brand for the local Mac application that turns event
footage into a faster, human-directed path from camera card to reviewed outputs
and editor handoff.

The name must support:

- a native desktop application;
- a public product and distribution site;
- a private review/training surface;
- packages, support material, release notes, and future model profiles; and
- expansion beyond one volleyball operator without implying that the product
  coaches athletes or replaces a finishing editor.

The current application keeps **Film Room** as an internal codename until a
standalone mark is selected. Public renaming should not begin until that mark
clears professional legal review.

## Product truth the name must carry

Film Room is a focused local assistant editor for sports and event footage. It:

1. reads a folder of camera-card clips;
2. makes local review copies and thumbnails;
3. measures visible and action signals to create a starting order;
4. leaves every Keep, Highlight, Reject, trim, and correction decision to the
   operator;
5. renders local reviewed outputs; and
6. packages decisions and source references for continued work in Premiere,
   Resolve, Final Cut, or another editor.

It is not a coach, autonomous taste-maker, cloud uploader, social scheduler,
live-capture system, or full nonlinear editor.

The repository's earlier and still accurate shorthand is **the day-after-the-
shoot console**: substrate, decisions, batch production, and organized handoff.

## Where “Film Room” came from

The earliest tracked initiative commit is
`76c2012879b15338ab256a642a0055bc021d44f4`, dated 2026-07-16. Its stamped
`blueprint.yml` already names the project `film-room` and describes it as
“Local, independent sports-video analysis for owned volleyball content.”

No naming brief, audience study, candidate screen, or naming decision predates
that stamp in this repository. **Film Room was a useful working title, not a
validated public brand.**

## Current-name collision finding

**Film Room should not remain the public master brand.**

This is not merely a generic-term concern:

- [GameChanger launched Film Room in 2024](https://investors.dicks.com/news/news-details/2024/GameChanger-Introduces-Film-Room-for-Coaches-New-AI-Powered-Video-Analysis-Tool-for-Youth-Basketball--Volleyball/default.aspx)
  as AI-powered video analysis for youth basketball and volleyball. It removes
  downtime, identifies impactful plays, and lets coaches mark and share
  footage. That is an exact name in the exact sports/video neighborhood.
- [Team Film Room](https://teamfilmroom.com/) is an active sports-video viewer,
  editor, analysis, and highlight-reel product.
- [Film Room AI](https://www.filmroomai.app/how-it-works) is an active
  AI-assisted hockey film-review product.
- [FilmRoom on Apple's App Store](https://apps.apple.com/us/app/filmroom/id1645686976)
  is an unrelated movie-streaming application, adding distribution-search
  confusion.

The name also naturally cues **coaching/scouting film study**, while this
product deliberately serves the media producer. Qualification copy cannot cure
the exact GameChanger collision or the default category inference.

## Current market naming patterns

The adjacent assistant-editor market uses four recurring patterns:

| Pattern | Current examples | Implication |
|---|---|---|
| Distinctive coined or suggestive mark | [Wideframe](https://try.wideframe.com/), [Rawry](https://www.rawry.ai/), Wedit | Can be ownable, but category understanding comes from a strong descriptor and repeated use. |
| Established editing craft term | [Stringout](https://stringout.com/), [First Pass](https://firstpass.video/), [Selects](https://cutback.video/selects) | Immediate editor recognition, but the most natural terms are already occupied. |
| Cut/clip compound | [CutBench](https://cutbench.com/), [Cutline](https://www.cutline.pro/), [Novacut](https://novacut.ai/terms), [Swiftcut](https://www.swiftcut.no/) | High category signal, low distinctiveness, and a crowded collision surface. |
| Broad evocative brand plus descriptor | [Lagoon Studio](https://lagoon.video/), [Focus](https://use-focus.com/first-pass-selects-for-video-editors) | Memorability can be strong, but the descriptor must do the category work. |

This screen kills the obvious standalone vocabulary. **Stringout and CutBench are
confirmed active products** — re-fetched at source on 2026-07-26. Stringout is a
pre-timeline media-asset manager in private alpha (auto-organize rushes, offline
cross-drive search); CutBench is a shipping Steam application that ranks clips
worth posting, runs entirely locally with no cloud, and publishes to TikTok and
YouTube. First Pass, Selects, and Cutline are recorded from earlier search only —
`firstpass.video` and `cutline.pro` refused connection on re-check and are
**unverified**, not confirmed-occupied.

The confirmed pair is enough to carry the conclusion: a slightly altered compound
would not create a durable brand; it would make the product sound like another
entrant in the same undifferentiated cluster.

Separately, and outside this document's scope: **CutBench is a product-shape
competitor, not merely a naming collision.** Local-only, no cloud, ranks segments
worth posting, one-time licence. That is film-room's architecture aimed at gaming
footage instead of event footage, and it belongs in the competitive research
track rather than in a naming table cell.

**Routed 2026-08-10.** CutBench and the rest of the product-shape cluster these
naming rounds surfaced are now analyzed in
`research/competitive/2026-08-10-local-pre-edit-lane.md`, verified against live
vendor pages. That file also corrects three claims recorded here from search-era
notes: CutBench is Windows/CUDA and not yet on Steam, Framewell is a stills
product rather than a video one, and ClipMap publishes only a coming-soon
placeholder. The naming dispositions above are unaffected — those names remain
occupied either way.

## Existing Flickday brand evidence

Film Room is not starting from zero:

- [Flickday Media](https://www.flickdaymedia.com/) is an existing public
  grassroots-sports-media brand with the domain `flickdaymedia.com`, the
  tagline “Every Day's a Flickday,” and the positioning “raw, fast, and
  player-first.”
- Its audience—sports players, organizers, parents, and grassroots media
  clients—overlaps the application's initial market.
- The application uses Flickday brand assets for rendered output, but the
  primary one is a **co-brand, not a solo mark**: the vertical reel watermark
  (`letspepper/scripts/story-assets/highlights/watermark-reel.png`) is a
  pre-composed LP+flickday lockup, and only the horizontal corner bug
  (`flickdaymedia/flickday-assets/wordmarks/wordmark-play-white.png`) is
  Flickday alone (`research/current-state/album-ingestion-and-brand-assets.md`
  lines 13–17). Let's Pepper is a second existing brand in the same render
  pipeline that a branded-house proposal would have to account for.
- **The codebase already assigns these marks the roles that rule Flickday out.**
  `pipeline/club.py` names the two by role: the vertical watermark is the
  *club's* co-brand, the horizontal bug is the *operator's* own wordmark
  (`docs/content/north-star-feature-plan.md` line 126). Flickday's function in
  the render chain is the media company signing its own work — a vendor
  signature. That is precisely the role a software mark must not occupy, because
  the buyer is the club and the second-tier buyer is a rival vendor. The
  software's mark is a **third slot** the render pipeline does not yet have, and
  neither existing mark can be promoted into it.
- The services brand promises quick-turn reels, edits, and event coverage.
  The software exists because that work needs a faster preparation system.

Domain position, checked against Verisign RDAP on 2026-07-26: the operator holds
`flickdaymedia.com`, **not `flickday.com`**. `flickday.com` is registered to a
third party (created 2026-05-10, last changed 2026-07-24, registrar NameSector
LLC, `client transfer prohibited`) — an active recent registration, not a dormant
park. The earlier draft of this screen checked four derivative domains and did
not report the primary one.

Current search also finds unrelated Flickday movie-discovery/streaming
properties and a retired Android video application called **FlickDay — Relax and
Recharge**. No indexed exact `FLICKDAY` federal trademark result appeared in the
preliminary search, but absence from a web index is not legal clearance.

### Why Flickday is rejected as the software mark

Operator adjudication, 2026-07-26. The disqualifier is channel conflict, and it
is not curable by descriptor, domain, or human testing:

- **Club sale.** `research/commercial/2026-07-21-north-star/memo.md` §2 fixes the
  club as the customer ("the club stays a customer, never a user"). Clubs hire
  media vendors. Software sold to a club under its media vendor's name makes the
  transaction ambiguous — software licence or services retainer — which corrupts
  the willingness-to-pay signal the Club One demo is supposed to produce.
- **Self-serve tier.** The memo's $59–79/mo tier sells to media operators who
  compete with Flickday Media for the same club work. A rival operator does not
  license a tool carrying a competitor's mark.
- **Strategic consistency.** The same memo rejected candidate C because making
  the service the whole identity "caps revenue at one calendar" and demotes the
  distributable artifact. Naming the software after the services company is a
  weaker form of the identity that memo already declined.

**The provenance remains an asset; it belongs in copy, not in the mark.**
Flickday Media is the product's first customer — a working media company that
built the tool for its own event work, then made it available to the operators it
competes with. Stated plainly, that converts "built by a rival" into "proven in
production by someone who does your job." Concealing it would be both weaker and
dishonest; the founding-operator relationship should be disclosed in positioning
and in the commercial entity behind the licence.

## Architecture comparison

| Architecture | Cognitive advantage | Strategic cost | Disposition |
|---|---|---|---|
| Standalone new master brand | Clean software identity, independent of a services company. Sells to clubs and to competing media operators without ambiguity. | Requires a genuinely distinctive new mark, new reputation, new visual identity, and separate audience-building. The obvious editor vocabulary is already crowded. | **Selected architecture.** Mark not yet chosen. |
| `[Product] by Flickday` | Preserves an independent software name while borrowing existing trust. | Carries the channel conflict into the endorsement line — the competitor-facing objection survives verbatim. Adds verbal length without proving better comprehension. | Reject. Provenance goes in body copy, not the lockup. |
| Flickday branded house | Reuses a real audience, domain, visual system, production history, and natural spoken noun: “Open Flickday.” | Channel conflict on both buyer segments (see §Why Flickday is rejected). Also does not hold `flickday.com`, and the in-pipeline asset is an LP co-brand. | Reject, 2026-07-26. |

## Mechanical spoken-language screen

This is a linguistic screen by the product team, not human evidence.

| Candidate | Read-aloud behavior | Natural-language use | Main concern | Action |
|---|---|---|---|---|
| Film Room | Unambiguous pronunciation and spelling. | “Open Film Room.” | Exact direct-category collisions and a coaching/scouting inference. | Reject as public master brand; retain only as temporary codename. |
| Momentset | Pronounceable after explanation, but the word boundary and meaning are not obvious. | “Run it through Momentset” sounds generated rather than established. | The product owner independently rejected it on first hearing; it also fails the no-explanation rule. | Reject. |
| Flickday | Familiar component words; likely read as “flick day.” | “Open Flickday.” “I ran the camera card through Flickday.” | Channel conflict on both buyer segments; does not hold `flickday.com`; unrelated exact-name web/app uses. | Reject as software mark. Retain as the services brand and the first-customer provenance. |
| Flickday Select | Clear words and stronger selection cue. | “Open Flickday Select.” | Inherits the Flickday channel conflict unchanged, and narrows the product to culling. | Reject. |
| Flickday Studio | Clear and credible. | “Open Flickday Studio.” | Implies a broader creative suite or finishing editor than the product is. | Do not advance. |
| Flickday Assistant | Clear role signal. | “Ask Flickday Assistant” sounds chat-first. | Encourages an autonomous/chatbot expectation that the product does not currently satisfy. | Do not advance. |
| Flickday Desk | Easy to say. | “Open Flickday Desk.” | Weak category inference and generic workstation language, plus the Flickday channel conflict. | Reject. |

Every Flickday-prefixed row above is now rejected on the shared channel-conflict
finding, not on the individual concern recorded in its own row. The row-level
concerns are retained because they are the failure modes a standalone mark must
also avoid — narrow-tier inference, suite overreach, chatbot expectation, generic
workstation language.

The `.com` availability checks recorded here — Verisign RDAP `404` for
`flickdayselect.com`, `flickdaystudio.com`, `getflickday.com`, and
`useflickday.com` on 2026-07-26 — are accurate but moot, and they illustrate a
selection error worth remembering: four derivative domains were checked while
`flickday.com`, the one that would have complicated the hypothesis, was not.
Check the disconfirming case first.

## Where this leaves the decision

Both named hypotheses are eliminated, for different and non-overlapping reasons:

- **Film Room** — exact-name collision in the exact category (GameChanger, verified
  at source 2026-07-26). A market kill, independent of preference.
- **Flickday** — channel conflict on both buyer segments. A strategy kill,
  independent of cognition.

Neither kill required a human participant, and neither could have been reversed by
one. That is the useful result of this screen: the two decisions that were
actually available have both been made, and the remaining question is a mark that
does not yet exist.

**A standalone mark is now required.** The earlier instruction not to run another
name search was written when a branded house was still live; it no longer holds.
What survives from it is the reason: broad generation produced the weakest prior
candidate (Momentset, rejected on first hearing), and the obvious craft nouns and
cut/clip compounds are occupied. The next search must be constrained, not broad.

### Constraint set for the standalone search

A candidate must clear all of these before it is worth saying out loud:

1. No operator, agency, or founder name in the mark. Provenance lives in copy.
2. Sells without friction to a media operator competing with Flickday Media —
   the self-serve tier's buyer.
3. Does not cue coaching, scouting, or athlete instruction. That is the Film Room
   failure and the product deliberately serves the media producer.
4. Does not cue a finishing editor, timeline, or creative suite. That is the
   Flickday Studio failure and it oversells against `north-star/memo.md` §3.
5. Not an occupied craft noun or cut/clip compound. Screened above.
6. Survives being said once and typed correctly from audio.

### Adjacent namespaces, screened 2026-07-26

The earlier screen looked only at assistant-editor products. Two adjacent
categories were missed, and both change where the whitespace is:

**DIT / offload tools** — Pomfort Offload Manager, Hedge OffShoot, Imagine
Products ShotPut Pro, Silverstack. These own the step immediately before this
product: get footage off the card with verified checksums. "Offload" is their
category word and is not available as a mark.

**Photo culling tools** — Photo Mechanic, Aftershoot, Narrative Select,
FilterPixel, Imagen, Excire. This is the closest functional analog to what this
product does, for stills instead of motion. Two findings from it:

- **Aftershoot owns "after the shoot"** — this repo's own positioning shorthand
  ("the day-after-the-shoot console") is another product's brand in the nearest
  adjacent market. The shorthand stays useful internally; it cannot become the
  mark.
- **Narrative Select is the brand-plus-descriptor architecture running
  successfully** in that market (alongside Narrative Edit). The architecture
  this document rejected for Flickday was not wrong as an architecture — the
  disqualifier was the brand attached to it. A standalone brand plus a
  descriptor remains available.

**The intended whitespace, stated precisely:** offload tools own *get it off the
card safely*; editors own *cut it*; photo culling owns *which stills are good*.
This product's most specific job is **which of this footage matters, and what
should happen to it next**.

That job is not unoccupied. A same-day follow-up found a fast-moving direct
cluster that the first screen missed:

- [RushDeck](https://www.rushdeck.app/) says “from card to archive,” runs
  analysis locally in a native Mac app, tags footage, creates selects, and
  exports to Premiere, Resolve, or Final Cut. It also uses the same provenance
  story proposed here: a production company built the tool it needed and is now
  sharing it.
- [ClipRadar](https://getclipradar.com/) and
  [Splayed](https://www.splayed.ai/) index footage locally and send found
  moments into an editor.
- [EditAssist](https://editassist.app/) positions itself as a local editing
  agent that understands footage as it lands and drives existing NLEs.
- [Framewell](https://framewell.net/) is a native Mac browser for rating,
  filtering, and organizing visual files; [Photo Review
  Desk](https://apps.apple.com/us/app/photo-review-desk/id6771309120) is an
  on-device keep/delete review product; and
  [ClipMap](https://clipmapapp.com/) is an announced media-workflow mark with a
  Pro Tools beta.

These products do not all perform Film Room's exact sports-event job. They do
occupy its naming language: footage, clip, frame, review, local, desk, map,
radar, and the pre/post-edit workflow. The gap is a product-positioning
opportunity, not an empty naming namespace.

### Candidate slate, screened and eliminated 2026-07-26

The first constrained search produced three names. A second current-market pass
eliminated all three. The earlier domain observations are retained because they
were true when checked; they never constituted naming evidence.

| Candidate | Craft basis | Mechanical read-aloud result | Current-market result | Disposition |
|---|---|---|---|---|
| **Rushpile** | "rushes" = the day's raw footage; "pile" = the problem | Pronounceable and typeable, but only an editor knows "rushes"; "pile" makes the product sound messy. | [RushDeck](https://www.rushdeck.app/) is an active exact-neighbor Mac product with the same card-to-editor/archive and production-company-origin story. | **Reject.** Too close in sound, vocabulary, product, platform, and provenance. |
| **Dayrush** | the day's rushes, plus turnaround urgency | Pronounceable, but “rush” means hasty work to a non-editor and makes the quality promise worse. | Same RushDeck collision; the common rush/rushes namespace is also already used by media products. | **Reject.** A weaker promise inside an occupied stem. |
| **Winnow** | to separate the valuable from the worthless | A real verb with accurate semantics, but a cold hearer may type “window”; it needs explanation outside a literate/editor audience. | Exact-name funded software company; primary `.com` taken. | **Reject.** Strongest meaning, unacceptable ownership risk. |

There is therefore **no current shortlist and no naming recommendation**.
Rushpile and Dayrush must not be shown to beta users as candidates. Winnow may
remain a semantic reference for the job, not a mark.

Other names eliminated in this round, with cause: Throughline (NPR podcast + Throughline
Group media training), Daybook (active journaling app, v6.38.0), Baton (two B2B
SaaS companies), Offload (established DIT category term), Greenlight (Circular
Software GreenLight; also means project approval, not clip selection), Sift
(`.com`/`.app` both held; funded fraud-detection company), Keepframe (domains
held), Cardsort (established UX-research method with same-name tools), Pickframe
(picture-framing service), Cardpile (board-game retailer), Keepers (Picture
Keeper; also "keeper" is a goalkeeper, reopening the sports-coaching inference).

A further attempt deliberately favored established professional words over
generated portmanteaus. It also produced no survivor:

- **Workprint** is accurate film craft language, but it is generic and an active
  Los Angeles post-production studio serving sports and advertising.
- **Leadroom** and **Eyeline** are real visual-composition terms. Leadroom is an
  active AI company; Eyeline is Netflix's current VFX/virtual-production brand
  and the subject of a 2026 software/post-production trademark application.
- **Framewell** is already a directly adjacent native Mac media browser and
  rating product.
- **Trestle** is easy to say and conveys support, but several current software
  products and a live software/API trademark use it.
- **Frameyard** is an animation and post-production company; **ClipMap** is an
  announced media-workflow application.
- **Footage Desk** is the clearest descriptive phrase tested, but it is a weak
  master mark, difficult to own or search, and sits directly beside the current
  Photo Review Desk product. This disposition was based on ownability outranking
  comprehension. The operator reversed that priority on 2026-08-10, so the
  structure is reconsidered in `03-category-bearing-direction.md`.

This failed round is useful evidence against broad name generation. Adding
another transparent `frame`, `clip`, `rush`, `review`, `desk`, `map`, `yard`, or
`room` compound is unlikely to produce a defensible name, even when the phrase
sounds clear in isolation.

### Round 2 — morphology screen, 2026-07-26

The operator rejected the round-1 shortlist and named **Photo Mechanic** and
**Aftershoot** as the reference marks to iterate from. Both sit in the same
register: plain trade English, concrete, no invented spellings, a name a working
shooter says without irony. Round 1 failed because Rushpile named the *material*
(the mess) rather than the worker or the workflow moment.

The two reference marks use different morphologies, and only one has room:

- **`Aftershoot` = [when] + [what].** This prefix is a **crowded cluster**, not
  open space: Aftershoot (culling), Corel AfterShot Pro (raw processing),
  AfterWrap Studios (a post-production house), plus AfterShip and AfterSell
  outside media. Any new `After-` mark reads as a me-too. Afterroll, Aftercard,
  and Afterwrap all screened dead or derivative. **Close this morphology.**
- **`Photo Mechanic` = [medium anchor] + [tradesperson].** Open. Two-word marks
  collide far less than single nouns, and the medium word does the category work
  that lets the trade word stay metaphorical. This is the live direction.

**A fourth adjacent namespace, screened this round: dailies-review platforms** —
Autodesk Flow Capture (formerly Moxion/PIX), Colorfront On-Set Dailies, Sohonet
ClearView Rush, Evercast, Webgate, ASSIMILATE SCRATCH, FotoKem nextSPOT. This
kills "Dailies" as a mark: it is an occupied enterprise-post category, and a
local single-operator Mac tool wearing that name reads as a discount Autodesk.
It also means the competitive map now has four rings — assistant-editor,
DIT/offload, photo culling, and dailies review — with this product sitting in
the hole at the middle of all four.

Round-2 eliminations with cause: Screener (EditShare Screeners.com, an online
film-screening platform — direct media adjacency), Dailies (above), Afterwrap
(AfterWrap Studios, post-production), Afterroll and Aftercard (domains held),
Postshoot (existing app, and derivative), Offcard (domains held), Loader and
Sifter and Firsthand (domains held), Machinist (CNC/manufacturing apps; and
without a medium anchor the metaphor needs explanation, which is exactly what
"Photo" does for Photo Mechanic), Wrangler (Jeep and VF Corp — not screened
further).

**Added constraint from this round: the mark must be sport-neutral.** Film Room
failed partly because sports jargon cues coaching, and this document's own scope
requires expansion beyond one volleyball operator. Any sports metaphor reopens
the failure the collision finding just closed.

### Provenance line to carry into positioning

> Built by a working media company as its own first customer, then made available
> to the operators it competes with.

This is the asset the Flickday rejection preserves rather than discards. It
belongs in the launch copy and the BRD positioning section, not in the name.

No application, package identifier, domain, distribution page, or tracked
receipt should be renamed before a mark is selected and legally cleared.

Until then:

- **Film Room** remains an internal codename, not the public recommendation.
- Public beta copy should lead with the descriptor **“a local assistant editor
  for sports footage”** and the concrete camera-card-to-handoff job.
- Flickday Media appears only in the disclosed customer-zero provenance story.
- The final constrained pass is recorded in
  `02-standalone-candidate-screen.md`. The product owner rejected
  **Sourcehand** as sounding stupid; no candidate advances. Two further rounds
  followed and also produced no survivor, and generative rounds are now closed
  by
  [Decision 0066](../../../decisions/0066-naming-hold-and-buyer-evidence-route.md).
  Read `03-category-bearing-direction.md` before reopening any search from this
  document.
- Domain registration remains deferred. Availability should screen a credible
  mark, never create one.
- Synthetic screens may eliminate candidates but cannot certify human
  cognition. The product owner's immediate spoken reaction remains the only
  current human evidence, and it already eliminated Momentset.

## Research limits

- Searches are current as of 2026-07-26 and are preliminary, not exhaustive.
- Domain checks do not establish trademark rights or freedom to operate.
- Search-engine and app-store checks can miss unindexed or common-law uses.
- The spoken-language table predicts likely behavior; only the companion human
  protocol can provide cognition evidence.
- A trademark attorney should review the winning architecture before a paid or
  broadly distributed commercial launch.
