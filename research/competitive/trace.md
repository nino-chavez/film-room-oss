# Trace (traceup.com) — Competitive Analysis

**Verification date:** July 2026. Tags: `[verified Jul-2026]`, `[third-party]`, `[not publicly verifiable]`.

## Corporate status (lead flagged "verify — may have pivoted or been acquired")

**Operating normally as Trace / traceup.com; no acquisition or pivot found.** The site is live and actively selling soccer subscriptions July 2026. `[verified traceup.com/pricing Jul-2026]`
- Caution on data sources: **Crunchbase "Trace" (trace-3 / trace-4364) is a *different* company** — a workforce-planning / spend-management SaaS (founded 2018, Series C 2022, $71.1M). That is a **name collision**, not the sports company. Do not cite it for the sports Trace. `[verified — mismatched profile Jul-2026]`
- PitchBook lists the sports Trace ("Electronic Equipment and Instruments," profile 61806-43) but the page is **paywalled (403)** — funding/financials **not publicly verifiable.** `[not publicly verifiable Jul-2026]`

## Positioning

A **soccer-first, hardware-tied auto-recording + player-following product**, parent/athlete-priced. Trace's hook is **PlayerFocus AI**: it finds and follows every player and returns personalized, per-player highlights. Like Veo, the AI is **bound to its own camera (TraceCam)** — so for the pilot it is capture-tied. For **volleyball specifically it is worse than Veo**: the AI runs off-label (soccer-optimized, mislabels actions, misses plays).

## 1. Capability inventory

- **PlayerFocus AI (automated)** — "PlayerFocus AI technology finds and follows every player on the field"; auto-generates per-player highlight playlists on both teams; auto game recaps. `[verified traceup.com Jul-2026]`
- **Multi-angle (automated + manual)** — PlayerCam (player-focused, 4x zoom), TraceCam (full-field tactical), MultiCam (supplemental smartphone angles). MultiCam **requires a TraceCam** in the game. `[verified support.traceup.com/multicam-faq Jul-2026]`
- **Analytics (Pro tier)** — PlayerFocus Analytics, AI Reels, create/edit highlights. `[verified traceup.com/pricing Jul-2026]`
- **Livestreaming (beta)** `[verified support.traceup.com Jul-2026]`

## 2. Volleyball: afterthought, and degraded

**Off-label, not a real volleyball product.** Trace's own docs: *"The Trace AI is optimized for regulation soccer and basketball, but it can also be used to record other sports like hockey, volleyball, and more."* For volleyball, PlayerFocus will run but: highlights are **labeled with soccer categories like 'Goals'** (semantically wrong for volleyball), and *"since the AI is optimized for soccer, you may miss some plays."* The alternative is "Training session" = a **full-width fixed recording with no AI player analysis.** So volleyball = either misapplied soccer AI or a dumb fixed camera. `[verified support.traceup.com/how-to-record-more-sports Jul-2026]`

## 3. Pricing + packaging

**Buyer = parent / athlete family** (voice is explicitly parent-facing). Camera bundled with subscription `[verified traceup.com/pricing Jul-2026]`:

- **Hardware:** AI Camera + 16ft tripod, list **$795**, **$0 with annual plan** (or **$99 one-time lease** on monthly). 180° coverage, carrying case.

| Plan | Annual | Monthly | Seats | Key features |
|---|---|---|---|---|
| PlayerFocus Basic | **$180/yr** ($15/mo) | $25/mo | 2 family emails | last 5 games, personalized highlights, PlayerCam 4x, full-game/tactical, auto spotlight |
| PlayerFocus Pro | **$300/yr** ($25/mo) | $35/mo | 4 family emails | all games, 4x-longer PlayerCam, PlayerFocus Analytics, AI Reels, create/edit highlights, **download unlimited playlists** |

Cheapest entry of the AI-analysis set (free camera + $180/yr) — because it's a consumer/parent product, not a program tool.

## 4. Lock-in surface — LOAD-BEARING

- **Ingest model: TraceCam-tied capture. Disqualifier for owned footage.** The pipeline is TraceCam → auto-upload → PlayerFocus. The upload flow documented is **TraceCam footage to Trace servers**, not import of arbitrary MP4; MultiCam explicitly requires a TraceCam in the game. No documented path to run PlayerFocus on the pilot's existing owned footage from non-Trace gear. `[verified support.traceup.com uploading + multicam FAQs Jul-2026; absence-of-arbitrary-upload = not publicly documented]`
- **Export:** **Pro** tier allows "download highlights" / "download unlimited playlists" (Basic does not). So derived clips are exportable on the paid tier; **raw full-game and structured data export not documented** as owned/portable. `[verified traceup.com/pricing Jul-2026]`
- **Ownership:** footage auto-uploads to Trace cloud; player public profiles for recruiting.

**Net:** hardware-tied ingest kills the owned-footage premise; even setting that aside, volleyball analysis is off-label.

## 5. What Trace does NOT serve

- **Cannot analyze the pilot's owned volleyball footage** (TraceCam-tied) — and has no real volleyball AI even if it could.
- **No content-producer workflow** — AI Reels/highlights are for the athlete/parent, not brand-templated client deliverables; no copy generation, no roster/multi-client media pipeline.
- **No local / self-hosted.**
- **Volleyball-native breakdown: absent.**

## 6. R-dimensions (see visual-voice-motion-research.md)

- R-2 voice: warm, parent-emotional, first-person ("Set and forget," "so that you can be present in the moment," "I can't imagine watching my kid play any other way"); CTAs "Get Basic + Camera" / "Get Pro + Camera," secondary SMS "Message us here!". `[verified traceup.com Jul-2026]`
- R-1/R-4/R-5 in-app: **behind login**; homepage + pricing observable, app internals not frame-analyzed.

## Sources
- https://traceup.com/
- https://traceup.com/pricing
- https://traceup.com/product-features
- https://traceup.com/soccer-camera
- https://support.traceup.com/content/how-to-record-more-sports
- https://support.traceup.com/content/multicam-faq
- https://support.traceup.com/content/uploading-playerfocus
- https://support.traceup.com/content/uploading-faqs-OycK4
- https://traceup.com/academy/trace-vs-veo-for-recording-soccer-games
- https://pitchbook.com/profiles/company/61806-43 (paywalled — status not verifiable)
