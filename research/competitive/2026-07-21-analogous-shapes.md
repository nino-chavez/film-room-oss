# Analogous solved shapes: three industries, one operator, recurring content pipeline

**Research date:** 2026-07-21. This file synthesizes and extends three prior research legs in this
directory — `analogous-creator-clipping.md`, `analogous-esports-highlights.md`,
`analogous-local-video-analytics.md` (all dated 2026-07-16) — plus one new fetch on Riverside Magic
Clips. Read those files for full detail; this file answers the specific question: **what do these
three domains teach a local-first, solo-operator sports-video tool about automation boundaries,
willingness-to-pay, and distribution?**

Source-quality tags: `[primary]` = vendor doc/first-party; `[secondary]` = review/benchmark site;
`[SEO]` = affiliate/marketing blog; `[verified]` = fetched in this session or 2026-07-16 session.

---

## Domain 1: podcast/stream repurposing (Descript, Riverside Magic Clips, OpusClip)

**What shipped and won.** Long recording in → transcript → AI finds "the good parts" → vertical
clips with burned-in captions, auto-reframe, per-platform copy out. Category leaders per Reap's
own April-2026 published ranking of 9 paid tools — a vendor self-published ranking on Reap's own
domain (Reap ranks itself first in its own report), not an independent benchmark: Reap, OpusClip,
Vizard, Submagic, Klap, Descript, Veed.io, CapCut, Munch. [secondary]
https://reap.video/reports/state-of-top-ai-video-clipping-tools-2026
(full detail in `analogous-creator-clipping.md`)

**Riverside Magic Clips (new this session)** — launched July 2023, ships on every plan including
Free. Scans a recording and outputs 30–90s clips (~2 per 5 minutes) with captions in 100+ languages,
platform aspect ratios, and an AI "virality score." Free/Starter get automatic detection only; Pro
($24–29/mo) unlocks custom duration, a designated focus speaker, and keyword steering. [primary +
secondary] https://podwires.com/podtoolbox/resource/riverside-magic-clips/ ,
https://www.castmagic.io/software-reviews/riverside-fm — Reviewer verdict: selection is
"surprisingly good... consistently found segments with strong standalone narratives," but AI
"can be inconsistent, occasionally generating highlights with odd durations or missing key
moments." [secondary] Positioned as **closer to finished product than rough draft**, but still
needs per-clip touch-ups — not bulk-editable, not auto-publish.

**Where automation stops, judgment starts.** Universal finding across every tool in this domain:
auto-clips are drafts. Benchmark data: "~70% of generated clips need manual cleanup"; one vendor's
internal number is "approximately 1 in 5 generated clips reaches a predefined performance
threshold." [secondary] https://reap.video/reports/state-of-top-ai-video-clipping-tools-2026 — Opus
Clip's own positioning: the 0–99 score is explicitly a *ranker*, "not good at predicting absolute
view counts." [SEO] https://www.podposted.com/resources/opus-clip — Riverside's score gets the same
verdict at a smaller scale ("inconsistent," "odd durations"). Judgment (which clip actually ships)
never moved to the machine in this domain, across five years and nine competing vendors.

**What operators pay for vs. expect free.** Minutes-based metering on *source* length, not output
count — Opus Clip: 1 credit/source-minute; Free 60 min watermarked; Starter $15/mo (150 min); Pro
$29/mo (300 min). [secondary] https://www.eesel.ai/blog/opusclip-pricing — Riverside: Free tier
includes Magic Clips (1 clip set/recording); paying unlocks *steering* (duration, focus speaker,
keywords), not the base capability. [primary] The pattern: **base auto-detection is free/cheap
bait; the paid tier sells control over the automation, not more automation.**

**Distribution.** All direct-to-consumer SaaS, browser or lightweight desktop app, no app-store
gatekeeper, monthly subscription. Zero examples of a clipping tool sold through Mac App
Store/enterprise-license/open-core in this domain — the whole category is metered-cloud SaaS.

---

## Domain 2: esports auto-highlights (Medal.tv survived; Athenascope and Powder died)

**What shipped and won: trigger-based, not ML-inferred.** Medal.tv's "Automatic Event Detection"
hooks the game's own state (a kill, a goal, a win fires an event) and clips a fixed window around
it — no training data, near-zero latency, cheap to run, explainable ("this clip exists because you
got a kill"). Covers 100+ games, exposes a public auto-clipping API. [primary]
https://support.medal.tv/support/solutions/articles/48001167701-what-is-automatic-event-detection-auto-clipping- ,
https://medal.tv/auto-clipping (full detail in `analogous-esports-highlights.md`)

**What died: end-to-end ML highlight detection.** Athenascope (inferred highlights from raw
gameplay video/audio, shut down 2022) and Powder.gg (~40 games, ML over audio spikes/on-screen
change, shut down citing it "stretched our financial capacities as far as possible") both folded.
[verified — Powder's own farewell, quoted across sources]
https://streamladder.com/blog/powder-gg-is-shutting-down-the-best-alternative-for-streamers-in-2025
— Best-sourced postmortem on Athenascope is explicit the *model worked*: a competitor's teardown
calls the build "really clever" and locates the failure in (a) walled-garden clip hosting that
blocked cross-posting, and (b) optimizing for gameplay events when "the clips that go viral are
almost NEVER the clips where you get a bunch of kills." [SEO, directional]
https://clipbot.tv/blog/why-athenascope-is-not-as-good-as-it-seems

**The economics lesson, not a model-quality lesson.** Two funded companies (Athenascope raised
$2.5M) couldn't sustain the compute cost of running ML inference on every frame of every stream.
Medal's trigger model has near-zero marginal inference cost because it never touches raw pixels —
it subscribes to an event the game already fired. For a solo operator with no funding, this gap is
decisive: **cheap deterministic triggers first, ML only as a second-pass ranker over
trigger-produced candidates** — never the primary detector.

**Where automation stops, judgment starts.** Even the survivor, Medal, only automates *capture*
(which moments get saved), not *curation* — the user still picks which clips to publish, edit, or
discard. Automation boundary sits at "flag the candidate," never at "decide what's good."

**Distribution.** Both winner and losers were direct-download apps (Medal: free app + optional
paid tiers for storage/quality; Athenascope/Powder: free apps, ad/premium-supported). No app-store
gate; Windows OS-hook dependency was itself a distribution constraint (ties to game/OS, not
portable).

---

## Domain 3: local-first video infrastructure (Frigate NVR)

**What shipped and won: the two-stage cascade.** Frigate — 100% free/OSS self-hosted NVR — runs a
cheap OpenCV motion filter on every frame, and only passes the flagged crop to an expensive AI
detector. [primary, corroborated] https://explainx.ai/blog/frigate-nvr-ai-camera-system-2026 ,
https://github.com/blakeblackshear/frigate/blob/dev/docs/docs/configuration/object_detectors.md
(full detail in `analogous-local-video-analytics.md`) — This is the same shape as Medal's
event-trigger pattern from Domain 2, generalized: cheap gate, expensive confirm, applied to raw
video instead of a game's event stream. It's what makes 24/7 local inference tractable on
commodity hardware (a Mac Mini, a $60 Coral TPU, or CPU fallback) instead of a cloud GPU fleet.

**Where automation stops, judgment starts.** Frigate's review surface is a timeline scrubber + a
grid of flagged events with bounding boxes — described as "functional but basic, think VLC media
player UI, not Nest or Ring polish." [secondary] https://cctvinfo.com/blog/frigate-nvr-review-2026
— The system never auto-acts on a detection; it surfaces it for the operator (or an
operator-configured automation) to confirm. Detection and confirmation are architecturally
separate stages.

**What operators pay for vs. expect free.** Core detection/recording/review is free forever
(self-hosted, OSS). The paid add-on, **Frigate+** ($50/yr, ~12 model-training credits/year), sells
*better accuracy on the operator's own footage*: users submit labeled images from their own
cameras, Frigate+ trains fine-tuned models, and the trained models stay the operator's property
even after cancellation. [secondary, corroborated] https://github.com/blakeblackshear/frigate/discussions/7932
— Pattern: **free tier is the general-purpose detector; the paid tier is domain-personalization
of that detector, and the user keeps what they paid for.** This is a materially different
monetization shape than Domains 1–2 (which meter usage/minutes) — it monetizes *accuracy
improvement*, not volume.

**Distribution: open-core, direct download, no app store.** GitHub-distributed, Docker/self-hosted,
paid layer is a companion cloud service (model training), not a license gate on the core software.
Deep optional integration with Home Assistant (a separate ecosystem) rather than any
walled-platform dependency.

---

## Cross-domain synthesis for film-room

**(a) Where automation stops and judgment starts — converges hard, three-for-three.** Every
surviving product in all three domains puts a human decision between "the system flagged this" and
"this ships." Descript/OpusClip/Riverside: ranked draft clips, ~20–30% keeper rate, human curates.
Medal: auto-captured event candidates, human picks what to publish. Frigate: flagged detections on
a timeline, human/automation-rule confirms. **No winning product in any of these three domains
auto-publishes.** This directly corroborates ADR-0005 (nothing auto-posts) — it isn't a
film-room-specific caution, it's the load-bearing pattern every adjacent industry converged on
independently, including well-funded competitors who tried to skip it and died (Athenascope,
Powder) or got publicly called "unreliable" for trying (Opus Clip's score).

**(b) What operators pay for vs. expect free — two distinct monetizable layers, not one.**
Domain 1 monetizes *volume* (minutes processed) and *control* (steering the automation — duration,
keywords, focus). Domain 3 monetizes *accuracy personalization* (a model tuned to the operator's
own footage, and the operator owns the result). Domain 2's survivor barely monetizes detection at
all — Medal's business is storage/hosting tiers, not the event-trigger logic itself, which is
nearly free to run. For film-room (local compute, not metered minutes), the transferable
monetization shape is closer to **Frigate+'s**: the core pipeline (ingest → detect → review) is the
product; a plausible paid layer later is model personalization to a specific club's footage, gyms,
jersey colors, or camera angles — not a per-minute meter, since compute is already owned by the
operator, not rented from a vendor.

**(c) Distribution: direct or open-core, never app-store-gated, in all three domains.** Descript,
Riverside, OpusClip: browser/SaaS, direct subscription. Medal: free direct-download app. Frigate:
GitHub/Docker, self-hosted, open-core. **Zero precedent across three domains for App Store
distribution of this product shape** — film-room's Tauri-shell Mac app with Developer ID signing
(direct download, not Mac App Store sandboxing) matches the pattern every analog already converged
on, and diverges from none of them.

**The one architecture pattern that appears in all three domains, independently arrived at:**
cheap-gate-then-expensive-confirm. Medal's game-event hook, Frigate's motion-filter-before-AI, and
even OpusClip's transcript-semantics-before-clip-render are the same shape: **a deterministic or
low-cost first pass that cuts the volume of data the expensive stage has to touch.** For
volleyball, film-room's equivalent cheap gate is whistle audio / scoreboard OCR / motion boundaries
— already the framing in `analogous-esports-highlights.md` and `analogous-local-video-analytics.md`
— and this file's addition from Domain 1 confirms even speech-transcript tools use the same
economy-of-attention logic, just with a linguistic gate instead of an audio/motion one.

---

## Adopt / reject / adapt (net new from this synthesis)

| Pattern | Call | Rationale |
|---|---|---|
| Free base detection, paid steering/control (Domain 1: Riverside) | **ADOPT** | Matches film-room's local-cost model better than per-minute metering — sell control over the pipeline (thresholds, which triggers fire, ranking weights), not raw processing volume the operator already owns the compute for. |
| Monetize domain-personalization of the detector, operator keeps the trained artifact (Domain 3: Frigate+) | **ADOPT (later)** | Closest-fit monetization analog for a local-compute tool. Not a Stage-1 concern but the answer to "how does this sustain itself" already exists and isn't per-minute SaaS. |
| Cross-domain convergence on human-confirms-before-ship | **ADOPT (reinforces ADR-0005)** | Independent confirmation from three unrelated industries, including two company deaths from skipping it. Cite this when ADR-0005 gets pressure-tested. |
| App-store distribution for this product shape | **REJECT** | No precedent in any of the three domains; direct-download/open-core is the converged norm. Validates current Developer-ID-signing direct-distribution plan over App Store submission. |

**New sources this session:** [Riverside Magic Clips (Podwires)](https://podwires.com/podtoolbox/resource/riverside-magic-clips/) ·
[Riverside review (Castmagic)](https://www.castmagic.io/software-reviews/riverside-fm)

**Prior-session sources (2026-07-16), full citations in referenced files:**
`analogous-creator-clipping.md`, `analogous-esports-highlights.md`, `analogous-local-video-analytics.md`
in this same directory.
