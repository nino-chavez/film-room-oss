# Analogous industry: local-first video analytics (the architecture analog)

**Shared problem shape:** long footage in → cheap trigger filters candidates → expensive detector confirms → reviewed events on a timeline → runs on your own hardware.
**Research date:** 2026-07-16. Source-quality tags: `[primary]` = Frigate docs/GitHub; `[secondary]` = review sites.

This is the closest *architectural* blueprint film-room has — not a content tool but a self-hosted NVR that ingests 24/7 video, detects events locally, and puts reviewable moments on a timeline. **Frigate NVR** is the reference implementation; Viseron and Scrypted are the field. Where creator-clipping teaches the output layer and esports teaches the detection strategy, Frigate teaches the *runtime shape* of "long footage in, reviewed moments out, on hardware you own."

---

## Frigate NVR — what it is and why it's the model

100% free and open-source local NVR ("realtime local object detection for IP cameras"). Every frame, every inference, every storage decision happens on the operator's own hardware. Built on OpenCV (frame analysis), TensorFlow Lite (inference), and FFmpeg (decode/encode). [primary] https://github.com/blakeblackshear/frigate , https://docs.frigate.video/

### The two-stage cascade (the single most important pattern in this whole research leg)

Frigate does **not** run an expensive detector on every frame. It runs a cheap gate first:

> low-cost OpenCV **motion detection** filters frames, drastically reducing the number that need expensive AI processing; if motion is detected, a cropped Area-of-Interest goes into a detection queue and is passed to the AI detector. Frigate also supports multi-model pipelines: a fast detector screens every frame, a secondary model re-evaluates flagged events, slashing phantom alerts. [secondary, corroborated by primary object_detectors docs] https://explainx.ai/blog/frigate-nvr-ai-camera-system-2026 , https://github.com/blakeblackshear/frigate/blob/dev/docs/docs/configuration/object_detectors.md

This is what makes 24/7 local video tractable on a Mac Mini / a Coral stick / a mid GPU. Expensive inference only touches the tiny fraction of frames a cheap filter already flagged. **This exact cascade is what unifies all three research legs** — it's structurally identical to Medal's "cheap event trigger → clip" and it's the antidote to the "expensive ML over everything" cost structure that killed Athenascope and Powder.

### Detector plugins (portable across hardware)

Frigate abstracts the accelerator: Google Coral TPU ($60–80, low-power), OpenVINO (Intel), TensorRT (Nvidia, sub-10ms), ROCm (AMD), or CPU fallback. Same pipeline, swappable inference backend. [primary/secondary] https://github.com/blakeblackshear/frigate/blob/dev/docs/docs/configuration/object_detectors.md

For film-room's open hardware question (Apple Silicon vs. rented GPU vs. hybrid) this is the pattern to copy: **a detector interface with pluggable backends**, so the pipeline runs on whatever the operator has and can scale up later without a rewrite.

### Retention policy (records the substrate, keeps the moments)

Frigate retains recording segments that overlap alerts/detections for a configurable number of days; since 2021 it also does 24/7 continuous recording so the full timeline is reviewable, not just motion clips. Event-based and continuous retention are configured separately. [primary] https://docs.frigate.video/configuration/record/

Direct transfer: keep the full match footage (the substrate) at one retention, keep detected rally/highlight events at another. Mirrors blueprint.yml's "analysis is the durable asset."

### Review UI (functional, not flashy — and that's the point)

Live feeds, a **timeline scrubber** for recordings, and a grid of recent detections with bounding boxes. Described as "functional but basic, think VLC media player UI, not Nest or Ring polish"; the 0.14 release (2024) was a full UI overhaul centered on timeline scrubbing for event navigation. [secondary] https://cctvinfo.com/blog/frigate-nvr-review-2026 , https://github.com/blakeblackshear/frigate/discussions/11136

Lesson: the review surface is a **timeline + event grid the operator scrubs and confirms** — not an auto-publish flow. It respects the "auto-detection produces drafts a human curates" law that creator-clipping learned the hard way.

### How it stays usable for non-ML operators

Frigate ships sane defaults (pretrained models, motion gating on) so a non-ML user gets working detection without touching a model. Deep integration with **Home Assistant** — MQTT events, rich notifications, automations triggered by object class (person/car/dog) — means the operator interacts with *events and automations*, never with inference internals. [secondary] https://joinhomeshift.com/home-assistant-frigate

### How an OSS project of this shape sustains itself (**Frigate+**)

Directly relevant to film-room's "independent tool" viability. Core stays free/OSS; **Frigate+** is an optional $50/yr subscription giving ~12 model-training credits/year. Users submit labeled images from their *own* cameras; Frigate+ trains models fine-tuned to real-world footage — higher accuracy, fewer false positives than generic models. Models you train stay yours forever, even if you cancel. [secondary, corroborated] https://github.com/blakeblackshear/frigate/discussions/7932 , https://www.howtogeek.com/open-source-projects-ill-happily-open-my-wallet-for/

The mechanism is a **flywheel**: users contribute domain data → get better models → project gets funding. If film-room ever generalizes past one operator, this is the template — a volleyball-tuned model improved by operators' own labeled footage, funding the OSS core. (Not a Stage-1 concern, but the sustainability answer already exists in the analog.)

## Viseron and Scrypted (the field, briefly)

- **Viseron** — self-hosted OSS with similar local-detection goals; smaller ecosystem, less polished than Frigate. Confirms the pattern isn't a single-project fluke.
- **Scrypted** — local video platform strong on camera integration and Apple HomeKit Secure Video bridging; more a hub/router than a detection-first NVR.

Both reinforce that "local inference, event timeline, your hardware" is an established category with multiple implementations — de-risks film-room's core architecture as *proven*, not speculative.

---

## Adopt / reject / adapt

| Pattern | Call | Rationale |
|---|---|---|
| **Two-stage cascade: cheap gate → expensive detector** | **ADOPT (headline)** | The one insight that makes local, long-footage processing feasible on owned hardware. For volleyball the cheap gate is triggers (whistle/scoreboard/motion); the expensive stage (action classification, player tracking) runs only on candidates. Unifies all three research legs. |
| **Pluggable detector backends** (Coral/OpenVINO/TensorRT/CPU) | **ADOPT** | A detector interface with swappable backends answers the open hardware question without lock-in — run on Apple Silicon now, scale to a GPU later, no rewrite. |
| **Split retention: full substrate + detected events** | **ADOPT** | Keep whole matches at one policy, detected rallies/highlights at another. Matches "analysis is the durable asset." |
| **Timeline + event-grid review UI, operator confirms** | **ADOPT** | The correct review surface — a scrubber over events, human-in-the-loop. Deliberately un-flashy is *fine* for a solo-operator tool; don't gold-plate it. |
| **Sane defaults + event-level interaction for non-ML users** | **ADOPT** | The operator is a photographer, not an ML engineer. Ship working defaults; expose events, not inference internals. |
| **Domain-data flywheel funding the OSS core** (Frigate+) | **ADAPT (later)** | The proven sustainability model *if* film-room generalizes past one operator. Out of Stage-1 scope, but note it — the answer to "how does a tool of this shape survive?" already exists. |
| **Home Assistant-style deep coupling to one ecosystem** | **REJECT for now** | Frigate's HA dependency is its distribution moat; film-room has no such host and shouldn't invent one. Keep outputs as portable files + structured metadata, not events bound to a smart-home hub. |

**Sources:** [Frigate GitHub](https://github.com/blakeblackshear/frigate) · [Frigate docs](https://docs.frigate.video/) · [object detectors config](https://github.com/blakeblackshear/frigate/blob/dev/docs/docs/configuration/object_detectors.md) · [recording/retention docs](https://docs.frigate.video/configuration/record/) · [Frigate+ launch discussion](https://github.com/blakeblackshear/frigate/discussions/7932) · [UI rebuild discussion](https://github.com/blakeblackshear/frigate/discussions/11136) · [explainX architecture overview](https://explainx.ai/blog/frigate-nvr-ai-camera-system-2026) · [cctvinfo 2026 review](https://cctvinfo.com/blog/frigate-nvr-review-2026) · [HomeShift HA guide](https://joinhomeshift.com/home-assistant-frigate) · [HowToGeek on Frigate+](https://www.howtogeek.com/open-source-projects-ill-happily-open-my-wallet-for/)
