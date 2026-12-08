# Balltime — Competitive Analysis (NEAREST NEIGHBOR)

> **HISTORICAL as of 2026-07-16:** balltime.com now 301-redirects into hudl.com/products/assist/volleyball/ai (verified); individual subscriptions transition to Hudl "2026 or later." The independent-volleyball-AI void it left is refilling cloud-only — Tavo, VS Next, SportsVisio, VolleyAI.cloud. See `2026-07-16-gap-sweep.md` for the current landscape.

**Verification date:** July 2026. Tags: `[verified Jul-2026]`, `[third-party]`, `[not publicly verifiable]`.

## Positioning

**The closest thing that exists to what the pilot wants.** Balltime is a volleyball-native AI that ingests *arbitrary uploaded footage* (any phone, GoPro, camcorder), auto-breaks-down every rally, extracts per-player stats, and — uniquely in this set — produces **highlight videos and vertical social reels**. It is prosumer/individual-priced, not team-priced. It is also the pilot's **escape target, not his answer**, for three reasons that recur below: (1) **acquired by Hudl** (Feb 2025) → independence lost; (2) framed for **recruiting/skill stats**, not content production as a business; (3) **hosted only**, no local/self-hosted path.

## 1. Capability inventory — deepest in the set for volleyball

AI engine is branded **"VOLL-E."** Everything here is **automated computer vision**, not human-in-the-loop `[verified academy.balltime.com + app store Jul-2026]`:

- **Rally/point segmentation** — "Every single rally is broken down, all the dead space between points is removed." Downtime removal averages **~67% indoor, ~65% beach.** `[verified academy.balltime.com Jul-2026]`
- **Action recognition** — serve, pass, set, attack (spike), block, dig. Auto-generates per-action clips. `[verified Jul-2026]`
- **Player identification / touch tagging** — "Our AI automatically tags each touch and player." `[verified hudl.com/products/balltime Jul-2026]`
- **Ball + player spatial tracking** — ball trajectories, positioning; passing and setting trajectory analysis. `[verified Jul-2026]`
- **Biomechanics / performance** — vertical jump height, ball/hit speed capture ("Vertical Reels, Trajectories"). `[verified/third-party Jul-2026]`
- **Auto stats** — per-player statistics, rally lengths, auto score-keeping, scouting reports. `[third-party — sportsvisio, elevateyourself summaries; consistent w/ app copy]`
- **Auto-highlights + content** — "create highlight videos in seconds that you can share … on YouTube, and **vertical reels to build your social media following** or boost your recruiting game"; "smart clip suggestions"; "custom slides to tell your story." `[verified Jul-2026]`
- **Processing time** — "usually takes one hour once the footage has been uploaded." `[verified — Hudl support / Balltime academy Jul-2026]`

## 2. Volleyball: first-class (volleyball-ONLY)

**Most volleyball-native product in the set.** Single-sport: indoor, beach, and grass; practice or game ("One-Model-Fits-All"). This is the bar the pilot's tool must meet or beat on analysis quality. `[verified app store Jul-2026]`

## 3. Pricing + packaging

Freemium; **individual/athlete is the buyer** (also youth clubs, NCAA programs). Free download + 14-day trial, no card. In-app subscription tiers `[verified apps.apple.com/balltime-ai Jul-2026]`:

| Tier | Price |
|---|---|
| Grassroots | **$12** |
| Player | **$20** |
| Recruiting | **$299.99** |

(App Store lists these four IAP points incl. free; team subscriptions exist separately and were grandfathered at prior pricing post-Hudl.) "Prices remaining the same upon automatic renewal" for individuals post-acquisition. `[verified/third-party Jul-2026]`

## 4. Lock-in surface — LOAD-BEARING

- **Ingest model: arbitrary uploaded footage — THE differentiator.** "You upload the digital file to the platform, and the model will analyze that footage. You can use any recording device (iPhone, iPad, Samsung, GoPro, Camcorder, etc.)." Upload from camera roll in the Hudl app; multiple files merge into one Library video. **This is the only capture-agnostic AI in the set besides its Hudl-Assist sibling.** `[verified academy.balltime.com/upload-your-videos + Hudl support Jul-2026]`
- **Now Hudl-owned:** Balltime joined Hudl **Feb 2025**; product now lives inside Hudl's app and "Team Performance Products." Balltime footage therefore falls under **Hudl's Streaming Terms** — the same broad distribution-license grant and **delete-on-cancel** export posture documented in `hudl.md`. `[verified hudl.com/hudl-balltime + terms Jul-2026]`
- **Export:** you can build and share highlight/vertical reels out (YouTube, social) — so *derived content* is portable. But the **structured data** (touch events, per-player stat tables, timestamps) and source library are hosted; no documented raw-data/CSV export you own independent of subscription. `[not publicly verifiable — no export-your-data doc found Jul-2026]`

**Net:** capture-agnostic ingest (good), but hosted + Hudl-owned + no owned-data export (the exact dependency the pilot is trying to shed).

## 5. What Balltime does NOT serve — the gap map

Balltime is the only competitor that *touches* content production, so its gaps define the initiative's opening most precisely:

- **Reels are athlete-self-promo, not media-producer output.** Vertical reels exist to "build *your* social media following" / "boost *your* recruiting game" — the athlete as subject. There is **no brand-templated, multi-athlete/roster, client-deliverable pipeline** for a media operator producing assets *about* a club. `[verified — framing is first-person-athlete throughout Jul-2026]`
- **No brand kit / template system, no copy/caption generation.** Clip suggestions and "custom slides," yes; brand-consistent templates and auto-written social copy, no. `[not observed in any surface Jul-2026]`
- **No local / self-hosted / own-your-model path.** Cloud-only. `[verified]`
- **Not sold as a business tool for a subcontractor** who shoots for a club and owns footage — the account model is athlete/team, not media-vendor.

## 6. R-dimensions (see visual-voice-motion-research.md)

- R-2 voice: benefit-imperative, time-to-value framed ("saving you hours of tedious editing," "in seconds"). `[verified app store Jul-2026]`
- R-5 onboarding: upload → ~1 hr → broken-down rally list is the first-value moment. `[verified Jul-2026]`
- R-1 library IA / R-4 motion: in-app, **behind login**; full-length demos exist on Balltime Academy / YouTube (cited in R file) but not frame-analyzed here.

## Sources
- https://www.hudl.com/products/balltime
- https://www.hudl.com/hudl-balltime
- https://apps.apple.com/us/app/balltime-ai/id6450258692
- https://academy.balltime.com/getting-started/what-is-volleyball-ai
- https://academy.balltime.com/record-and-upload-your-videos/upload-your-videos
- https://academy.balltime.com/getting-started/full-length-demos
- https://academy.balltime.com/getting-started/faqs
- https://support.hudl.com/s/article/upload-video-camera-roll (Balltime/Hudl)
- https://www.youtube.com/watch?v=wUMU_gQt8xI (Balltime AI Volleyball: Your First Match Video)
- https://www.balltime.com/blog/lovb-partnership
