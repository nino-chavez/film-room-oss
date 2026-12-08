# film-room — recovery brief

Derived 2026-12-08T22:29:12.835Z at commit `87ac8d35` — rerun `npm run derive` to refresh; never hand-edit.

## Where things stand — manifest verdict: BLOCKED

Blocked:
- [R7-paths] output scope-decision-aid (status issued) artifact does not resolve: data/reports/decision-aid.html
- [R7-paths] output event-delivery-report (status issued) artifact does not resolve: data/reports
- [R7-paths] account.state does not resolve: data/filmroom.db
Open (PENDING is not green):
- [R4-receipts] output provenance-portal human_validation is pending — outcome success unproven
- [R4-receipts] output scope-decision-aid human_validation is pending — outcome success unproven
- [R4-receipts] output event-delivery-report human_validation is pending — outcome success unproven
- [R4-receipts] outcome maintainer.recover-context has no observed-human pass receipt on a ready/issued serving output — outcome success unproven
- [R4-receipts] outcome maintainer.run-next-event has no observed-human pass receipt on a ready/issued serving output — outcome success unproven
- [R4-receipts] outcome maintainer.explain-initiative has no observed-human pass receipt on a ready/issued serving output — outcome success unproven
- [R4-receipts] outcome next-agent.bootstrap has no cold-agent pass receipt on a ready/issued serving output — outcome success unproven
- [R4-receipts] outcome club-director.verify-event-value has no observed-human pass receipt on a ready/issued serving output — outcome success unproven
- [R4-receipts] outcome club-director.decide-scope has no observed-human pass receipt on a ready/issued serving output — outcome success unproven

## Recent movement (git)

- Merge pull request #28 from nino-chavez/chore/blueprint-0.8.4
- chore(blueprint): upgrade methodology pin to 0.8.4
- Merge pull request #27 from nino-chavez/chore/untrack-exp3-derived-crops
- chore: take the exp3 derived crops out of the tree
- Merge pull request #26 from nino-chavez/maintenance/dependencies-20261119

## Outputs

- console (live-surface, ready) → maintainer.run-next-event
- event-runbook (runbook, ready) → maintainer.run-next-event
- distribution-runbook (runbook, ready) → maintainer.run-next-event, maintainer.recover-context
- product-baseline (orientation-brief, ready) → maintainer.recover-context, next-agent.bootstrap
- recovery-brief (recovery-brief, draft) → maintainer.recover-context
- boot-packet (agent-boot-packet, draft) → next-agent.bootstrap
- operator-index (operator-dashboard, draft) → maintainer.recover-context
- provenance-portal (harness-views, issued) → maintainer.recover-context, maintainer.explain-initiative
- scope-decision-aid (steering-packet, issued) → club-director.decide-scope
- event-delivery-report (issued-package, issued) → club-director.verify-event-value

## The account (canonical truth)

- decisions: `decisions/` (72 entries)
- research: `research/` (12 entries)
- state: `data/filmroom.db` — MISSING
- demand: `research/current-state/630-director-interest.md`

## Decisions

- `decisions/0001-solo-first-local-first.md` — ADR-0001 — Solo-first, local-first; multi-user SaaS out of scope for the pilot
- `decisions/0002-photography-repo-reference.md` — ADR-0002 — Photography repo as internal reference: four adoptions, one deliberate divergence
- `decisions/0003-output-layer-shape.md` — ADR-0003 — Output layer ships in the local web app; native and hosted are trigger-gated
- `decisions/0004-console-ia-pipeline-page-bar.md` — ADR-0004 — The page bar IS the pipeline; jobs demote to an ambient rail
- `decisions/0005-publishing-scope-and-consent.md` — ADR-0005 — Publishing stays review-gated; the consent model is a named gap
- `decisions/0006-portal-authority-exception-or-retire.md` — ADR-0006 — Disposition of the provenance portal: keep it, and re-actor it to the operator
- `decisions/0007-midstream-redeclaration.md` — ADR-0007 — Variant re-declaration: greenfield → midstream for the commercialization effort
- `decisions/0008-north-star-decided-substrate-hub.md` — ADR-0008 — North star: the Decided-Substrate Hub (candidate B, four grafts)
- `decisions/0009-interchange-contract.md` — ADR-0009 — Substrate exports are a versioned public contract
- `decisions/0010-desktop-design-pass.md` — ADR-0010 — The desktop design pass runs now: its trigger fired
- `decisions/0010-windows-port-scope.md` — ADR-0010 — Windows port scoped: the second design partner runs Windows
- `decisions/0011-native-blueprint-pilot.md` — Decision 0011 — run the Film Room native Blueprint pilot
- `decisions/0012-first-run-real-footage-entry.md` — Decision 0012 — repair first-run real-footage entry
- `decisions/0013-native-ingest-entry-and-picker.md` — Decision 0013 — make native Ingest entry operational
- `decisions/0014-operator-config-onboarding.md` — Decision 0014 — keep operator configuration inside Film Room
- `decisions/0015-operator-visible-continuity-and-task-hierarchy.md` — Decision 0015 — make the current job and return path visible
- `decisions/0016-semantic-task-context.md` — Decision 0016 — make task context native, concise, and skippable
- `decisions/0017-packaged-sample-thumbnail-path.md` — Decision 0017 — resolve sample thumbnails in packaged and staged profiles
- `decisions/0018-look-and-feel-closure.md` — Decision 0018 — close the look-and-feel foundation without hiding evidence gaps
- `decisions/0019-dynamic-work-state-closure.md` — Decision 0019 — make durable work state legible at its point of action
- `decisions/0020-native-content-zoom.md` — Decision 0020 — make desktop content zoom an operable native command
- `decisions/0021-exact-package-readiness-closure.md` — Decision 0021 — Exact-package readiness closure
- `decisions/0022-destination-entry-continuity.md` — Decision 0022 — Destination entry continuity
- `decisions/0023-assisted-beta-launch-kit.md` — Decision 0023 — Assisted-beta launch kit and installer boundary
- `decisions/0024-recipient-report-delivery-honesty.md` — Decision 0024 — Recipient report delivery honesty
- `decisions/0025-signed-sidecar-source-verification.md` — Decision 0025 — Signed-sidecar corresponding-source verification
- `decisions/0026-unlisted-assisted-beta-distribution-kit.md` — Decision 0026 — Unlisted assisted-beta distribution kit
- `decisions/0027-analysis-guidance-and-editorial-affordance.md` — Decision 0027 — make analysis legible as preparation, not judgment
- `decisions/0028-native-editor-workspace-and-light-edits.md` — Decision 0028 — make Review a desktop editing workspace
- `decisions/0029-editor-discoverability-and-native-settings.md` — Decision 0029 — reveal bounded editing and honor native Settings
- `decisions/0030-native-macos-polish.md` — Decision 0030 — close corroborated native-macOS leaks
- `decisions/0031-configured-camera-filenames-through-analysis.md` — Decision 0031 — carry configured camera filenames through analysis
- `decisions/0032-official-codex-plugin-collaboration.md` — Decision 0032 — use the official Codex plugin for Claude collaboration
- `decisions/0033-shared-event-scope-and-output-ownership.md` — Decision 0033 — shared event scope and output ownership
- `decisions/0034-core-main-consolidation.md` — Decision 0034 — consolidate active product work on one main baseline
- `decisions/0035-native-workstation-visual-direction.md` — Decision 0035 — make Film Room read as a native media workstation
- `decisions/0036-studio-graphite-production-adoption.md` — Decision 0036 — adopt Studio Graphite and selectable Review views
- `decisions/0037-review-grid-webkit-cell-sizing.md` — Decision 0037 — contain Review Grid cells in the native WebKit window
- `decisions/0038-editor-playback-keyboard-contract.md` — Decision 0038 — make editor playback keys own a real shuttle contract
- `decisions/0039-bounded-temperature-preview.md` — Decision 0039 — bound the selected-clip temperature preview
- `decisions/0040-desktop-review-approved-direction.md` — Decision 0040 — record the first approved Desktop Review direction
- `decisions/0041-append-only-undecided-review-state.md` — Decision 0041 — record Undecided without deleting review history
- `decisions/0042-product-and-desktop-review-rebaseline.md` — Decision 0042 — rebaseline product authority and Desktop Review
- `decisions/0043-desktop-review-direct-board-implementation.md` — Decision 0043 — approve the direct Review board for implementation
- `decisions/0044-desktop-ingest-source-preparation.md` — Decision 0044 — approve source-general Desktop Ingest for implementation
- `decisions/0045-desktop-deliver-manifest-workspace.md` — Decision 0045 — approve manifest-first Desktop Deliver for implementation
- `decisions/0046-desktop-handoff-approved-direction.md` — Decision 0046 — approve target-aware Desktop Handoff direction
- `decisions/0047-desktop-shell-library-native-review-candidate.md` — Decision 0047 — approve Desktop shell and Library for a native review candidate
- `decisions/0048-desktop-handoff-production-implementation.md` — Decision 0048 — authorize bounded Desktop Handoff production implementation
- `decisions/0049-desktop-settings-help-native-utilities.md` — Decision 0049 — make Settings and Help native secondary utilities
- `decisions/0050-film-room-vision-and-windows-rebaseline.md` — Decision 0050 — rebaseline Film Room Vision and the Windows continuation
- `decisions/0051-yolox-tiny-safe-checkpoint-recovery.md` — Decision 0051 — prove safe epoch-boundary YOLOX recovery
- `decisions/0052-yolox-tiny-lifecycle-transitions.md` — Decision 0052 — prove exact YOLOX lifecycle transitions
- `decisions/0053-yolox-tiny-ema-recovery.md` — Decision 0053 — prove exact YOLOX EMA recovery
- `decisions/0054-yolox-tiny-evaluator-conformance.md` — Decision 0054 — prove generated YOLOX evaluator conformance
- `decisions/0055-unsigned-cross-platform-beta-test-distribution.md` — Decision 0055 — distribute exact unsigned cross-platform beta-test candidates
- `decisions/0056-yolox-tiny-pretraining-freeze.md` — Decision 0056 — define a fail-closed YOLOX pre-training freeze
- `decisions/0057-incremental-local-vision-feedback.md` — Decision 0057 — separate incremental local feedback from Vision ground truth
- `decisions/0058-local-analysis-feedback-production-contract.md` — Decision 0058 — ship bounded local analysis feedback without creating ground truth
- `decisions/0059-exact-signing-and-publication-boundary.md` — Decision 0059 — authorize exact macOS signing while withholding replacement publication
- `decisions/0060-yolox-training-environment-execution.md` — Decision 0060 — execute the frozen YOLOX training environment on generated data
- `decisions/0061-hosted-human-calibration-integration.md` — Decision 0061 — integrate hosted human calibration without restoring the divergent product line
- `decisions/0062-event-scoped-library-cleanup.md` — Decision 0062 — make completed-event Library cleanup explicit and recoverable
- `decisions/0063-current-beta-surface-and-signed-candidate-hold.md` — Decision 0063 — refresh the beta surface while preserving the signed-candidate hold
- `decisions/0064-internal-alpha-distribution.md` — Decision 0064 — publish the current internal alpha
- `decisions/0065-no-buyer-posture-and-agpl-publication-path.md` — Decision 0065 — no-buyer utility posture, and AGPL publication gated on redaction
- `decisions/0066-naming-hold-and-buyer-evidence-route.md` — Decision 0066 — hold the Film Room codename and move naming to the buyer conversation
- `decisions/0067-adopt-cutting-board.md` — Decision 0067 — adopt Cutting Board as the product name
- `decisions/0068-public-alpha-distribution.md` — Decision 0068 — drop the invite gate; distribute the alpha publicly
- `decisions/0069-retire-the-hash-bound-visual-evidence-bundle.md` — Decision 0069 — retire the hash-bound visual evidence bundle
- `decisions/0070-retire-local-vision-analysis.md` — Decision 0070 — retire local vision analysis and the Vision program
- `decisions/0072-pin-rust-for-macos-27-builds.md` — Decision 0072 — pin Rust 1.98.1 so macOS 27 builds produce apps that load
