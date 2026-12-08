# Visual / Voice / Motion Research (R-1..R-5)

**Scope:** UX signals observable from *public* surfaces only — marketing sites, pricing pages, support docs, app-store listings, demo/YouTube. **In-app product UI is behind login for every analysis tool in the set; where a dimension is not publicly observable, it is marked NOT OBSERVABLE rather than invented.** Verification: July 2026.

**Anchors:** Hudl (Assist), Balltime (VOLL-E app), Veo, Trace, BallerTV.

**Headline pattern:** the analysis tools (Hudl, Balltime, Veo, Trace) speak in **performance/recruiting-outcome** voice; the consumer tools (Trace's parent-facing layer, BallerTV) speak in **emotional/belonging** voice. None speaks to a *media producer making assets as a business* — the whitespace shows up in voice, not just features.

---

## R-1 — IA / dynamic-surface mechanics (default view after upload, how filters/library scale)

- **Balltime** — Post-upload, first value is a **rally-segmented clip list**: "all the dead space between points is removed and clips based on rallies are automatically aggregated into an easy-to-visualize list," then Action clips (serves/spikes/digs) and Player clips layer on top. Filtering is by **AI filters** (action, player, trajectory). The organizing spine is *clip lists derived from the rally*, not a raw timeline. Deeper library/dashboard chrome is **NOT OBSERVABLE** (behind login); full-length demos exist on Balltime Academy + YouTube but were not frame-analyzed. `[verified academy.balltime.com Jul-2026 for the model behavior; UI chrome not observable]`
- **Veo** — Editor is **timeline-centric**: "a timeline that shows every event and clip." Menu bar **right side on desktop, bottom on mobile**; available tools vary by add-on/sport. Default post-capture object is the full-match follow-cam recording, with events on the timeline. `[verified support.veo.com Editor overview Jul-2026]`
- **Trace** — Organizing metaphor is **per-player highlight playlists** ("PlayerCam," playlists for detected players) plus full-game/tactical views; last-5-games (Basic) vs all-games (Pro) gates library depth. Actual app IA **NOT OBSERVABLE** (behind login). `[verified traceup.com for model; UI not observable]`
- **Hudl** — Default surface is **stat reports + interactive breakdowns** (box scores, tendencies, trends). In-app IA **NOT OBSERVABLE** (behind login). `[verified hudl.com for outputs; UI not observable]`
- **BallerTV** — Consumer **event-catalog / browse** IA (search events, follow teams/athletes, replay). Different genre (viewing, not analysis). `[partially observable ballertv.com Jul-2026]`

**Takeaway for film-room:** three different default objects compete — *rally-clip list* (Balltime), *timeline* (Veo), *player playlist* (Trace). For a media producer, the useful default is arguably a **shot/clip list ranked by content value**, closest to Balltime's model but re-purposed from "study" to "produce."

---

## R-2 — Voice + microcopy (imperative vs declarative, CTA labels, empty states)

Most observable dimension. Distinct voices:

- **Hudl** — **declarative, performance-authority.** "Power Your Team with AI Volleyball Stats for Performance." Product-benefit framing, program buyer. Feels enterprise. `[verified hudl.com Jul-2026]`
- **Balltime** — **benefit-imperative, time-to-value.** "saving you hours of tedious editing," highlight videos "in seconds," "create and share." Mixes declarative capability ("Balltime harnesses AI technology") with action verbs. Prosumer, fast-payoff. `[verified app store Jul-2026]`
- **Veo** — **hardware-confident, reliability.** "Record and livestream every game," "Never miss a moment," "Take it anywhere," "Engineered to perform," "Tap to start recording." CTAs: **"Buy now," "Book a sales call."** `[verified veo.com Jul-2026]`
- **Trace** — **warm, parent-emotional, first-person.** "Set and forget," "so that you can be present in the moment," "I can't imagine watching my kid play any other way." CTAs: **"Get Basic + Camera," "Get Pro + Camera,"** secondary SMS **"Message us here!"** `[verified traceup.com Jul-2026]`
- **BallerTV** — **consumer-aspirational, terse.** Headline **"Find Your Game."** CTAs: **"Get Access," "Browse All Events," "Join Now."** `[verified ballertv.com Jul-2026]`
- **Empty states:** NOT OBSERVABLE for any (behind login).

**Takeaway:** every voice is either *coach/performance* or *parent/belonging*. A media-producer voice — "make the asset, ship the post" — is **unoccupied**. CTA verbs in the set are Buy / Book / Join / Get; none is *Produce / Publish / Deliver*.

---

## R-3 — Visual language (palette, type, density)

- **Partially observable via marketing sites; in-app density behind login.**
- **Veo** — field-sport photography-led, dark/high-contrast hero, hardware product shots; "broadcast" cue. `[verified veo.com Jul-2026]`
- **Trace** — brighter, warmer, family/lifestyle imagery (kid-on-field), consumer-friendly, lower density. `[verified traceup.com Jul-2026]`
- **Hudl** — corporate sports-tech: bold, data-forward, dense stat tables in product screenshots. `[verified hudl.com Jul-2026]`
- **Balltime** — app-store visuals emphasize clips + stat overlays on video; mobile-first, vertical-friendly (it produces vertical reels). Exact palette/type **not frame-analyzed.** `[partially observable app store Jul-2026]`
- **BallerTV** — streaming-app visual grammar (thumbnails, event cards). `[partially observable Jul-2026]`
- **In-app information density** (the load-bearing R-3 question for an analysis tool) is **NOT OBSERVABLE** for Hudl/Balltime/Veo/Trace without a login session.

---

## R-4 — Motion / micro-interaction, loading patterns (skeleton vs spinner)

- **NOT OBSERVABLE for the analysis tools** from public surfaces. Loading/skeleton/spinner behavior lives inside authenticated apps; no public demo was frame-analyzed here.
- Only *inference available* (not a UI observation): processing is **asynchronous and slow enough to be a named wait** — Balltime "usually takes one hour" post-upload; Veo/Trace auto-upload then process; Hudl runs a **priority queue** (Standard vs Express). This implies the critical "loading" surface is a **job-status / "your breakdown is processing" state**, not an inline spinner — but the exact treatment is **NOT OBSERVABLE.** `[verified processing times Jul-2026; UI treatment not observable]`

**Takeaway:** for these products the meaningful "motion" moment is the **async processing wait**, and how a tool handles that dead time (progress, partial results, notify-when-ready) is an untested UX lever — worth prototyping deliberately in film-room.

---

## R-5 — Onboarding / first-60-seconds (upload → first value)

- **Balltime** — **upload arbitrary file → ~1 hour → rally-segmented, action/player-tagged clip list.** First value is not in 60 seconds; it's a *deferred* payoff after processing. Free download + 14-day trial (no card) lowers the entry gate. `[verified Jul-2026]`
- **Veo / Trace** — **capture-gated onboarding:** first value requires their camera + a recorded session (Veo: buy/mount cam; Trace: free cam ships, record a game). "Set it and forget it," then auto-upload/process. No owned-footage fast path. `[verified Jul-2026]`
- **Hudl** — sales-led / program onboarding (tiers, seats, opponent scouting); not a self-serve 60-second flow. `[verified Jul-2026]`
- **BallerTV** — consumer signup → browse/watch (instant, but it's viewing, not analysis). `[verified Jul-2026]`

**Takeaway:** nobody delivers analysis value in the first 60 seconds — the floor is either a **~1 hr processing wait** (Balltime) or a **capture round-trip** (Veo/Trace). A local/self-hosted tool that shows *partial results as they compute* (or runs while the operator is still shooting the next set) would be a genuinely new first-run experience.

---

## Cross-cutting note for the pilot

The R-dimensions reinforce the feature-level whitespace: the entire competitive set's **voice, default views, and onboarding are built for two buyers — the coach (study) and the parent (belonging).** The **media-producer** — someone whose *output is the product* — has no voice, no default view built for asset production, and no onboarding path that starts from "here's footage I already own, make me shippable content." That absence is consistent across R-1, R-2, and R-5, which is stronger evidence than any single missing feature.
