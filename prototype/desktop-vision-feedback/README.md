# Desktop incremental Vision feedback prototype

Status: synthetic working candidate under Decision 0057. Operator review is
required before any production contract or implementation.

## Question

Can an operator correct analysis during ordinary Inspect work without turning
annotation into a fifth workflow or confusing editorial judgment with Vision
ground truth?

## Reader contract

- Reader: a solo Film Room operator already inspecting a clip.
- Job: say whether the suggested order helped, correct what Film Room saw on an
  exact frame, and decide whether to prepare a local correction package.
- Assumed knowledge: Review, Inspect, person, volleyball, pose, and local files.
- Precision locks: Review decisions remain editorial; corrections remain local
  candidates; source footage is immutable; export is explicit; nothing uploads
  automatically.

## Compared structures

1. Always-inline correction was rejected because it crowds Clip Work and makes
   a casual product gesture resemble a canonical label.
2. A separate improvement inbox remains useful as the internal Vision Lab, but
   it would become a fifth everyday workflow and remove the frame from Review
   context.
3. The prototype selects one restrained Inspect entry that opens a focused
   sheet, then exposes a bounded local queue and package review.

## Run

From the repository root:

```sh
python3 -m http.server 8807 --bind 127.0.0.1
```

Open:

```text
http://127.0.0.1:8807/prototype/desktop-vision-feedback/
```

Synthetic state shortcuts:

- `?state=save-failure` — the next correction save fails and preserves the
  draft for retry.
- `?state=empty-queue` — no saved correction is available for package review.

The footer exposes the same states.

## Verify

```sh
node --check prototype/desktop-vision-feedback/app.js
npx playwright test --config prototype/desktop-vision-feedback/playwright.config.mjs
```

Every name, frame, observation, hash, and record in this prototype is
generated. Browser state resets on reload. The candidate does not read private
footage, write feedback, create a package, upload anything, satisfy human
calibration, alter the current exporter, or authorize production work.
