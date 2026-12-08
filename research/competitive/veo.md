# Veo — Competitive Analysis

**Verification date:** July 2026. Tags: `[verified Jul-2026]`, `[third-party]`, `[not publicly verifiable]`.

## Positioning

A **hardware-first auto-recording company**: buy a Veo camera, mount it, and its AI produces a follow-cam broadcast view + editor for breakdown. The AI is **bolted to Veo's own capture pipeline** — that single fact **categorically disqualifies Veo for this pilot**. It is not merely expensive; it is *structurally unusable on the pilot's owned footage*, because the platform will not ingest arbitrary external video for analysis.

## 1. Capability inventory

- **Auto-recording / Follow-cam (automated)** — dual synchronized panoramic streams capture the whole field; AI stitches and pans to follow play, 1080p broadcast-style, no operator. "Interactive Mode" allows manual pan/zoom across a 180° view. `[verified veo.com/product/veo-cam-3 Jul-2026]`
- **Veo Editor (automated + manual)** — timeline of events/clips; draw arrows/shapes, add notes, spotlights; "Speedrun" auto-skips out-of-play (throw-ins, corners, goal kicks — soccer-shaped). Desktop menu bar right side / mobile bottom. `[verified support.veo.com Editor overview Jul-2026]`
- **Veo Analytics (add-on, soccer only)** — player tracking. **Veo Player Spotlight (add-on, soccer only)** — individual highlight reels. Both explicitly soccer-scoped add-ons. `[verified veo.com/pricing Jul-2026]`
- **Veo Live (add-on)** — livestreaming.

Note the sport-specificity: the deep AI (player tracking, spotlight reels, speedrun) is **soccer-tuned**; other sports get the camera + generic editor.

## 2. Volleyball: afterthought

**Supported but afterthought.** Volleyball appears in Veo Cam 3's supported-sport list (soccer, rugby, lacrosse, basketball, ice/field hockey, American football, baseball, volleyball, "other"). But the differentiating AI add-ons (Analytics, Player Spotlight) are **soccer-only**; volleyball gets recording + follow-cam, not volleyball-native breakdown. Marketing is field-sport-led. `[verified veo.com Jul-2026]`

## 3. Pricing + packaging

**Buyer = team / club / school** (parents mentioned but the economics are program-scale). Hardware + required subscription:

- **Hardware:** Veo Cam 3 ≈ **$1,533** one-time; Cam 3 5G ≈ **$1,886**; Veo Go = iPhone-based option. `[third-party — search/Amazon Jul-2026; veo.com/pricing showed {price} placeholders, exact live figure not scraped]`
- **Subscription (required per camera to watch/analyze):** tiers **Starter** (10 rec hrs / 1 team / 15 users, 6-mo storage) → **Team** (20 hrs / 1 team / 30 users, 12-mo) → **Club** (unlimited hrs / 10 teams / 300 users, 12-mo, "most popular") → **Veo Go** (20 hrs / 1 team / 15 users, 6-mo). Monthly/6-mo/yearly/2-yr billing. `[verified veo.com/pricing Jul-2026]`
- **Rough all-in:** third-party comparison cites **~$2,957 first-year** (hardware + sub). Prior public figures: Essential ≈ $804/yr, Pro ≈ $1,308/yr. `[third-party — ballercam.com; alibaba pricing guide]`

## 4. Lock-in surface — LOAD-BEARING

- **Ingest model: CAPTURE-ONLY. The disqualifier.** Uploading non-Veo footage (GoPro/phone/existing MP4) for AI processing is an **open, unfulfilled feature request** on Veo's own ideas board — "the ability to upload videos from non-Veo cameras … is currently lacking." The Editor is built for Veo Cam / Veo Go recordings. Owned footage from the pilot's own gear **cannot enter the AI pipeline.** `[verified veo.nolt.io/235 + support.veo.com Jul-2026]`
  - *Watch item:* **Veo Go** (iPhone capture through Veo's app) is the nearest exception, but it is still capture *through Veo's app*, not import of arbitrary files. Not a general owned-footage path. `[verified support.veo.com Veo Go upload Jul-2026]`
- **Export (better than Hudl):** you CAN download full-game MP4 ("Download full game") and clips as ZIP ("Download all (ZIP)"). BUT only **saved** clips, and **full-match download requires an active Team/Club subscription** — restricted on lower/expired plans. `[verified support.veo.com Jul-2026]`
- **Ownership:** footage lives in the proprietary Veo Editor; auto-uploads to Veo cloud on capture.

**Net:** best raw-video export of the hosted set, but the ingest gate makes export moot for the pilot — he can't get his own footage *in* to begin with.

## 5. What Veo does NOT serve

- **Cannot analyze footage it didn't capture** — the whole owned-footage premise is off the table.
- **No content-producer workflow** — no brand templates, no social-vertical pipeline (Player Spotlight is soccer highlight reels for players, not media-vendor deliverables), no copy generation.
- **No local / self-hosted** — cloud + subscription-gated.
- **No volleyball-native breakdown** — recording, not analysis, for volleyball.

## 6. R-dimensions (see visual-voice-motion-research.md)

- R-2 voice: hardware-confident, "set it and forget it" ("Take it anywhere," "Never miss a moment," "Tap to start recording," CTAs "Buy now" / "Book a sales call"). `[verified veo.com Jul-2026]`
- R-1 Editor IA: right-side (desktop) / bottom (mobile) menu bar, timeline-centric, draw/notes/spotlight tools — partially observable via support docs; deep app UI behind login. `[verified support docs Jul-2026]`
- R-4 motion: not observable without a captured demo session.

## Sources
- https://www.veo.com/en-us/pricing
- https://www.veo.com/en-us/product/veo-cam-3
- https://support.veo.com/hc/en-us/articles/4454946199057-Veo-Editor-overview-features-and-available-tools
- https://veo.nolt.io/235 (upload-external-video feature request)
- https://support.veo.com/hc/en-us/articles/4451733961361-How-to-download-your-Veo-recordings
- https://support.veo.com/hc/en-us/articles/4520649230225-How-to-download-all-saved-clips
- https://support.veo.com/hc/en-us/articles/33190289619729-How-to-upload-and-access-a-Veo-Go-recording
- https://ballercam.com/pages/ballercam-vs-veo-camera (third-party cost comparison)
