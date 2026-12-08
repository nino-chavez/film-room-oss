# Film Room launch-readiness plan

Status: historical launch framework refreshed for the current desktop program,
2026-07-28. The previously signed and notarized candidate remains historical
distribution evidence; it does not certify the current source or unsigned
desktop candidate.
Decision owner: maintainer
Current launch level: assisted design-partner beta

## Current-candidate interpretation

Use [`../product-baseline.md`](../product-baseline.md), Decisions 0042–0048,
and the current records in [`../provenance/README.md`](../provenance/README.md)
for product and implementation authority. The present machine-completion target
is one fingerprinted unsigned Tauri app and DMG with passing source, package,
lifecycle, and native mechanical checks.

Signing, notarization, stapling, distribution, operator production encounters,
VoiceOver/high-contrast review, a representative removable-card event, real
Deliver outputs, a receiving-editor/second-Mac package check, clean-account
installation, and second-operator comprehension remain separate evidence
gates. Older references below to Publish, Grid/Detail, or exact hashes describe
the retained 2026-07-23 candidate and do not override the current
Ingest → Review/Inspect → Deliver → Handoff architecture.

## Verdict

Film Room is a functioning founder-operated product with an exact trusted
distribution candidate, but it is not yet an approved assisted beta. The right
near-term target is **one assisted design-partner beta on a clean Apple-silicon
Mac**, not a public self-service launch.

The product can become beta-ready without a full marketing site, account system,
payments, or updater. It cannot become beta-ready without a trusted installer,
a self-contained runtime, a first-value path, operator help, recoverable failures,
an audited visual/interaction system, and a cold-install receipt from someone
other than the builder.

## The launch levels

| Level | Promise | Required evidence | Film Room now |
|---|---|---|---|
| Founder pilot | The builder can run a real event | Real-event throughput and output | Prior pilot proven; uninterrupted current-candidate repeat remains open |
| Assisted design-partner beta | A second operator can install and finish an event with scheduled support | Signed/notarized DMG, first-run path, in-app help, privacy/data explanation, support channel, cold-install receipt | Exact trusted DMG ready; human/support gates blocked |
| Invitation beta | Several invited operators can succeed without live installation help | Repeatable download, release notes, backup/restore, upgrade test, issue intake, documented compatibility | Later |
| Self-service launch | A qualified stranger can understand, buy/download, install, activate, recover, and decide whether to renew | Marketing site, pricing/terms/privacy, scalable support, update path, onboarding analytics or equivalent research receipts | Deferred |

This prevents a category error: a polished website cannot compensate for an
untrusted package, while a signed app alone does not create demand or understanding.

## The north-star receipt

A second solo sports-media operator, using a clean macOS account with no source
checkout or developer tools:

1. Understands within 60 seconds that Film Room turns event footage into a
   human-reviewed delivery and editor handoff.
2. Installs and launches without bypassing Gatekeeper.
3. Understands what stays local, what folders Film Room needs, and what it will
   never upload or delete automatically.
4. Completes the synthetic practice loop—play, decide, follow the result—in five
   minutes or less.
5. Reaches useful output from real footage in 20 minutes or less, excluding the
   machine time needed to analyze the clips.
6. Recovers from one deliberately introduced setup error without builder help.
7. Can locate settings, activity/logs, generated files, help, and the data export.
8. Completes one real event with zero engineer interventions.
9. Can identify the primary action and current status in every critical state,
   complete the path by keyboard, and use the app at its supported window sizes
   without clipped controls or unexplained visual conventions.

The release receipt records elapsed time, wrong turns, explanations requested,
errors recovered, and interventions. “The app opened” is not activation.

## What comparable creative tools teach us

The useful pattern is not their visual complexity; it is how they turn a blank
workspace into a recognizable job.

- Lightroom leads with adding media, shows previews before commitment, detects
  duplicates, and keeps Pick/Reject in the same viewing loop. Film Room should
  make the camera-card folder and its three decisions equally obvious.
  [Adobe: add photos](https://helpx.adobe.com/lightroom/desktop/add-import-and-capture-photos/add-photos.html)
  and [organize/flag photos](https://helpx.adobe.com/lightroom/desktop/organize-photos/organize-photos.html)
- Premiere begins with New/Open Project and can import media while defining the
  project. Film Room’s equivalent is not “new project”; it is “use sample” or
  “ingest an event.” [Adobe: create a Premiere project](https://helpx.adobe.com/premiere/desktop/organize-media/create-projects/create-new-project.html)
- DaVinci Resolve backs a dense professional surface with project files and
  workflow-specific learning paths, including a distinct delivery lesson. Film
  Room should keep contextual help small, but its guide must follow the actual
  Ingest → Review → Publish → Handoff model. [Blackmagic Design training](https://www.blackmagicdesign.com/products/davinciresolve/training/)
- CapCut teaches Import → Edit → Export and lets a beginner begin with a template.
  Film Room’s synthetic clip plays the same role without implying stock media or
  cloud upload. [CapCut beginner workflow](https://www.capcut.com/resource/how-to-use-capcut)
- Serato exposes Setup and Help from the working surface, documents the screen’s
  vocabulary, and Serato Studio provides demo projects plus a replayable first-use
  tour. Film Room needs persistent Settings/Help and a replayable practice event,
  not a wizard that disappears forever. [Serato getting started](https://support.serato.com/hc/en-us/articles/360000067035-Getting-Started)
  and [Serato Studio first-use tour](https://support.serato.com/hc/en-us/articles/360001282655-Intro-Getting-Started)
- djay treats installation, interface orientation, audio setup, vocabulary, and
  troubleshooting as one getting-started system. Film Room’s setup, operator
  guide, capability checks, and recovery instructions should be reviewed as one
  system too. [djay Pro getting started](https://help.algoriddim.com/user-manual/djay-pro-mac/getting-started)

## Journey affordance audit

For every journey, the interface must answer five questions at the encounter:

1. **Where am I?** Name the current stage in the operator’s language.
2. **What job happens here?** One sentence, before controls.
3. **What can I do next?** One visually dominant action or a clear fork.
4. **What will happen to my files or decisions?** State side effects before action.
5. **How do I recover?** Keep errors, Activity, Settings, and Help within one gesture.

| Journey | Operator job | Required encounter evidence | Status |
|---|---|---|---|
| Discover | Decide whether this is for my work | Who it is for, concrete input/output, local-first boundary, honest exclusions | Private assisted-beta proof package implemented; public page deferred |
| Install | Trust and open the app | Notarized DMG, supported Mac versions, checksum/version, first-launch instructions | Exact app, self-contained runtime, signed/notarized/stapled DMG, checksum, and Gatekeeper receipts pass; clean-account install pending |
| Configure | Connect storage, camera pattern, and optional brand | Plain-language wizard, capability checks, sample-before-setup escape, persistent Settings | Implemented; cold test pending |
| Activate | Learn the product’s irreducible loop | Bundled synthetic clip, one decision, visible next destination | Approved sample, exact staged encounter, and native ad hoc package through saved first decision and clean reopen pass; cold-operator receipt pending |
| Ingest | Turn a card into a review queue | Folder, event identity, stages, time/progress, collision and format recovery | Implemented; clean-machine walk pending |
| Review | Decide what is usable and what advances | Playable moment, Keep/Highlight/Reject definitions, save feedback, undo/revisit, sort caveat | Implemented; encounter audit pending |
| Publish | Make local deliverables from decisions | Event scope, membership, prerequisites, time/size expectation, no-auto-upload statement | Core release profile implemented; real-event beta test pending |
| Handoff | Continue craft work in an editor | Organized files, clip-map export, source reveal, distinction between hint and decision | Implemented; second-editor consumption pending |
| Recover | Understand and retry a stopped operation | Activity state, log, fix language, rerun behavior, backup/restore | Exact unsigned-package startup diagnostics, live synthetic job recovery, backup/restore rollback, and preserved external-data receipts pass |
| Update/exit | Keep or leave safely | Version/release notes, migration/rollback, readable export, explicit deletion scope | Atomic migration/rollback and native exact-final readable exit package pass; prior-shipped-candidate receipt pending |

## Visual and interaction system audit

Journey comprehension and visual coherence are one beta-gating workstream. Before
the second-operator cold install, Film Room must inventory and capture every
production surface across empty, loading, running, success, warning, failure,
disabled, retry, and resume states. It must then define and enforce the product’s
typography, color, spacing, density, components, layout, keyboard behavior,
feedback, motion, accessibility, and macOS interaction grammar.

The full audit contract, state matrix, artifacts, severity rules, and mechanical
acceptance criteria are in `visual-system-audit-plan.md`. P0 and P1 findings block
the assisted beta. P2 findings may be explicitly deferred to the invitation beta;
P3 cosmetic preferences do not block without evidence of user impact.

The work order is deliberate: journey and interaction failures first,
accessibility and safety second, layout and hierarchy third, shared tokens and
components fourth, and look-and-feel polish last. Do not start with a framework rewrite.

## Prioritized release backlog

### P0 — machine distribution gates (complete for exact `7cfcd7b`)

- The owned, pinned FFmpeg/x264/vid.stab source bundle, licenses, recipe, hashes,
  signed sidecars, and technical receipt pass inside the exact signed candidate.
- The Developer ID Application identity and Apple-accepted `filmroom-notary`
  profile signed and notarized the frozen candidate.
- The pinned runtime and approved sample remain present and verifiable after
  signing.
- Package integrity, app/DMG signing, app/DMG notarization, app/DMG stapling,
  mounted layout, Gatekeeper, and packaged-child teardown pass. See
  `receipts/distribution/2026-07-23-signed-notarized-dmg.md`.

### P1 — blocks the assisted design-partner beta

- Complete the remaining native sample-inclusive package matrix and close every
  P0/P1 finding with its packaged or human acceptance receipt. All known P0/P1
  product findings are closed through exact `7f099b7` unsigned-package evidence,
  including deep-scroll destination entry; human comprehension and
  assistive-technology conditions remain. Native startup isolation, first value,
  Help/trust, clean reopen, and exit pass; the screenshot catalog, findings
  ledger, design-system reference, component/state catalog, interaction
  contract, and 128-clip adversarial state exist.
- Complete VoiceOver navigation. Exact unsigned-package
  queued/running/interrupted/resumed/done Ingest, Publish, and Handoff timing now
  passes through the bundled runtime and resources. Native dimension
  instrumentation, actual 200% content zoom, and compact Review reflow also
  pass. Deterministic first-run, populated, error, long-content, keyboard/focus,
  contrast, and target-window checks are implemented.
- Execute the cold-install receipt on a clean account or Mac with no dev tools
  only after the visual-system gate passes.
- Test the full first-run fork, sample decision, real ingest, one recoverable error,
  output discovery, and in-app Help with a second operator.
- Retain the passing exact-candidate backup/restore receipt. It refuses an
  invalid archive without changing the database, creates a rollback containing
  the deliberate Reject mutation, restores Keep, preserves external source and
  existing finished work, and removes the listener at teardown.
- Retain the passing exact-final confirmed-exit receipt: the exit package,
  external source sentinel, existing finished-work sentinel, and real profile
  all survived with recorded hashes.
- Approve and package the drafted beta compatibility, known issues, release notes,
  and privacy/data handling documents; designate the real support contact and
  schedule (the remaining owner decision in `support-policy.md`).
- Record the first real beta event and intervention count.

### P2 — blocks an invitation beta or second release

- Resolve or explicitly adjudicate every P2 visual-system finding; recapture the
  screenshot matrix after material UI changes.
- Repeat the implemented schema upgrade/rollback gate with a copy of the
  immediately prior shipped database/config before the second release. The v0
  fixture, atomic migration, injected failure rollback, future-version refusal,
  and reverse restore now pass locally.
- Choose an update mechanism and prove failed updates preserve operator data.
- Add crash/diagnostic export that is inspectable before sharing; do not add hidden
  telemetry as a shortcut around operator consent.
- Turn repeated support questions into contextual help or automated diagnostics.
- Validate clip-map handoff with the second editor and remove unused affordances.

### P3 — blocks self-service acquisition

- Build the marketing/download site in `marketing-site-brief.md`.
- Validate positioning and pricing with real buyers; add terms, privacy, license,
  support expectations, refund policy if applicable, and purchase/download flow.
- Establish release cadence, changelog, update support window, and a scalable
  feedback/support queue.
- Add onboarding measurement only with an explicit privacy decision. Until then,
  use observed cold-walk receipts and structured interview notes.

## Go-to-market sequence

1. **Proof package:** the one-sentence positioning, 75-second walkthrough,
   synthetic recipient-safe event report, compatibility/known-issues sheet, and
   exact notarized DMG now exist. Keep the DMG private until support ownership
   and the controlled cold-install session are scheduled.
2. **Design-partner recruitment:** direct conversations with 2–3 solo sports-media
   operators who already own footage and deliver club content. Sell the completed
   event workflow, not “AI highlights.”
3. **Visual-system gate:** complete the release-profile state matrix and close all
   P0/P1 visual, interaction, layout, and accessibility findings.
4. **Observed activation:** watch installation and first event. Do not coach until
   the operator is truly blocked; log the missing affordance before intervening.
5. **Outcome review:** compare review time, usable clips, delivery time, and handoff
   friction to their current process. Capture willingness to repeat/pay separately
   from whether they liked the demo.
6. **Invitation beta:** only after two cold installs and one end-to-end real event
   complete without engineer intervention.

The marketing site is therefore real work, but it is not the next work. For the
assisted beta, a private briefing page or PDF plus a trusted DMG is enough. The
public site becomes a release gate when acquisition is expected to work without
the founder in the room.

## Decision rules

- Do not call a launch level ready while any required lifecycle gate is prose-only.
- Do not turn assistance into evidence: every intervention is a failed receipt step.
- Do not add more AI before a second operator can understand the existing queue.
- Do not ship founder integrations, paths, brands, or credentials in the release profile.
- Do not use a feature count as readiness. Readiness is a closed journey plus evidence.
- Do not call visual consistency complete from a style guide alone. The rendered
  state matrix and operator receipt are the evidence.
- A question from a cold operator is a product signal: answer it in the encounter,
  the operator guide, or the installer—not only in a runbook for the maintainer.
