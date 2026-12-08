# Methodology Amendments — film-room

This file captures methodology-level learnings specific to this initiative. Append at the top; supersede via new entry; never rewrite history. Full conventions:

- File shape + 3-scope axis: `$BLUEPRINT_HOME/template/docs/methodology/methodology-amendments-convention.md`
- 4-bucket taxonomy (where fixes land): `$BLUEPRINT_HOME/docs/patterns/amendment-classification-pattern.md`

Per methodology rule, no entry here is automatically promoted upstream. Methodology promotion is a separate operator session after evidence accumulates across ≥2 consumers. This file is the audit trail.

---

## 2026-07-22 — A method A/B must exercise the method's discriminating mechanism

**Trigger**: A pre-registered, context-cold Film Room A/B compared current
Blueprint with the refounded semantic core using the same evidence and a blinded
judge. The refounded arm won 99–96 and used 18.28% fewer lines, but both arms
scored near the ceiling and the treatment failed the declared ≥10-point or ≥25%
brevity threshold. The rich evidence packet plus prescribed prose report tested
high-quality synthesis more than it tested executable claim/evidence semantics.

**Scope**: Candidate for methodology promotion after another controlled method
evaluation confirms the distinction between synthesis tests and mechanism tests.

**Bucket**: `reviewer` + `orchestrator`

**Status**: Active

### What the amendment is

A methodology experiment pre-registers its hypothesis, conditions, frozen common
evidence, model/tool parity, contamination controls, blind scoring, critical
failures, material-success threshold, and rollback before dispatch. It does not
lower or replace the threshold after seeing a directional result.

The task must activate the mechanism that allegedly differs. A claim/evidence
protocol is tested by updating authoritative state under supporting,
contradictory, unavailable, stale-version, and unauthorized evidence—not only by
asking two capable agents to write continuation plans from explicit facts. The
score includes actual validator behavior, false-green transitions, diagnostics,
files/lines changed, intervention count, invalidation, correction authority, and
rollback. Plan quality may be a secondary measure, not the sole causal test.

### Upstream Blueprint-template gap this exposes

Blueprint needs a reusable blinded-evaluation harness with sealed packets,
source hashes, condition isolation, de-identified judging, and machine-checked
thresholds. It also needs mutation fixtures for its own semantic claims:
`supports`, `contradicts`, `could-not-observe`, source-version drift,
unauthorized correction, and candidate invalidation. A live consumer pilot and
a blind A/B remain separate receipts; neither proves the other.

**References**:
- `experiments/blueprint-v2-ab/README.md`
- `experiments/blueprint-v2-ab/preregistration.json`
- `experiments/blueprint-v2-ab/runs/judge/score.json`
- `experiments/blueprint-v2-ab/RESULTS.md`

## 2026-07-22 — Activation evidence must cross the real encounter, not stop at the API

**Trigger**: Film Room's clean-profile activation test proved that the sample
could be installed, ranged, decided, and backed up through the API. The actual
browser journey still ignored the returned `?tour=sample` route and could strand
the operator outside Review. When manually opened, the landscape teaching clip
was forced into a portrait card, reducing the playable moment and scrolling its
instructions out of view. Every substrate assertion passed while the promised
first encounter failed.

**Scope**: Candidate for artifact-profile promotion for products whose first
value crosses setup, asynchronous state, navigation, media/content rendering,
and a persisted action.

**Bucket**: `stamper` + `reviewer` + `orchestrator`

**Status**: Active

### What the amendment is

Activation has two separate gates: a substrate contract and an encounter
receipt. The encounter starts from a genuinely empty profile in the release
stage, uses the visible initiating control, observes pending/disabled feedback,
follows the product-selected destination, verifies that the teaching content is
usable in its real layout, performs the irreducible operator action through its
advertised input, observes persisted feedback, and can name the next move.

The receipt records captures and semantic assertions at each boundary. Route
handling, aspect ratio, focus/scroll position, action vocabulary, saved state,
and next-destination guidance are part of activation correctness, not visual
polish. The same encounter is repeated in the native package and finally with an
uncoached cold operator; a browser receipt does not claim either result.

### Upstream Blueprint-template gap this exposes

Blueprint needs an `activation_encounter` block with start state, visible
trigger, pending state, promised destination, teaching-content usability,
irreducible action, persisted feedback, next move, and evidence boundary. Its
reviewer must reject API-only or source-only evidence for UI activation, and the
orchestrator must schedule exact-stage, native-package, and cold-operator passes
as distinct tasks.

**References**:
- `tests/run_first_run_visual.py`
- `tests/capture_first_run.cjs`
- `tests/visual/receipts/first-run-sample.json`
- `docs/launch/visual-system-findings.md`

## 2026-07-22 — A first-value teaching asset needs a source, approval, output, and encounter contract

**Trigger**: Film Room's distributable first run depended on a synthetic sample,
but “make a sample MP4” collapsed four different questions: what job it teaches,
whether its source is deterministic and rights-safe, whether a human approves its
meaning and visual voice, and whether the rendered file satisfies the package
contract. A render could have made staging green without answering the other
three.

**Scope**: Candidate for artifact-profile promotion whenever onboarding,
evaluation, demos, templates, seed data, or tutorials depend on a bundled asset.

**Bucket**: `stamper` + `reviewer` + `orchestrator`

**Status**: Active

### What the amendment is

The artifact profile declares the activation asset's reader, job rehearsal,
privacy/rights boundary, exact source and proof-frame hashes, approval owner,
installed path, and technical output properties. Source validation and human
approval are separate gates. The render is prohibited until approval is recorded,
and any source drift invalidates that approval. The output gate records and checks
the final hash, streams, codec, dimensions, rate, duration, and audio policy before
release staging. The cold walk then proves that the asset actually teaches the job;
technical conformance is not activation evidence by itself.

### Upstream Blueprint-template gap this exposes

Blueprint needs an `activation_asset` block for first-value paths; separate
source, human-approval, rendered-output, staging, and cold-encounter tasks; a
pre-render approval packet with exact proof frames; and an invariant that
rendering, packaging, or visual polish cannot silently stand in for approval of
meaning, rights, or teaching effectiveness.

**References**:
- `videos/film-room-sample-motion/approval-candidate.yml`
- `docs/launch/receipts/sample/2026-07-22-pre-render-approval.md`
- `tests/test_sample_contract.py`
- `scripts/release-check.sh`

## 2026-07-22 — A local-state product needs a versioned migration and reverse path before its second build

**Trigger**: Film Room had backup/restore semantics but its startup schema repair
mutated the only operator database without a schema version, a pre-migration
snapshot, a single rollback transaction, future-version refusal, or a tested way
to return to the prior schema. General backup did not answer the narrower update
failure mode.

**Scope**: Candidate for artifact-profile promotion for products with mutable
local stores or configuration across distributed versions.

**Bucket**: `stamper` + `reviewer` + `orchestrator`

**Status**: Active

### What the amendment is

The artifact profile declares store/config versions and the release at which
upgrade compatibility becomes mandatory. Before any schema write, the product
creates and verifies a pre-migration recovery copy outside the active file. All
schema/data changes, version advance, drift checks, and integrity checks share one
transaction. Newer-than-supported stores fail closed. Reverse restore validates
the older state, preserves the migrated current state, and swaps atomically.

The gate uses a checked-in prior-version fixture, asserts semantic preservation,
injects a failure after writes, verifies the original remained unchanged, refuses
a future version, and restores the pre-migration database. Before each release
after the first, the deterministic fixture is supplemented with a sanitized copy
of the immediately prior shipped store/config and a packaged reopen receipt.

### Upstream Blueprint-template gap this exposes

Blueprint needs `migration_promise`, `current_store_version`, and
`compatibility_required_before` fields on mutable-state artifacts; prior-version
fixture, failure-injection, future-version-refusal, and reverse-restore tasks; and
a release-number-aware gate that is deferred for 0.1 but mandatory before 0.2.

**References**:
- `pipeline/filmroom.py`
- `pipeline/schema.sql`
- `tests/fixtures/schema-v0.sql`
- `tests/test_upgrade_rollback.py`
- `docs/launch/receipts/distribution/2026-07-22-upgrade-rollback.md`

## 2026-07-22 — Local-first data is untrusted at the rendered boundary

**Trigger**: Film Room's release UI treated database and filesystem values as
trusted because the service is loopback-only and the data is local. Event names,
filenames, labels, paths, rationales, captions, provenance, and job details still
cross import, restore, removable-media, and file-naming boundaries. Several were
inserted through `innerHTML`, while a permissive inline-script policy left a
crafted local value able to become active markup.

**Scope**: Candidate for artifact-profile promotion for local-first interactive
products, especially tools that import filenames, archives, databases, or media
metadata.

**Bucket**: `stamper` + `reviewer` + `orchestrator`

**Status**: Active

### What the amendment is

Local storage and loopback transport do not establish content trust. An
interactive artifact declares a rendered-data boundary for every value derived
from files, restored state, imports, operator text, subprocess output, or local
APIs. Each sink uses context-appropriate text/attribute/URL/class handling;
dynamic URLs are constrained to the product's allowed origin and route shape;
inline event handlers are absent; and the script policy admits only named files
or exact shipped hashes.

The experience audit includes an adversarial deterministic seed containing
markup-shaped values plus realistic long labels. A real browser must prove that
the strings remain visible as text, create no injected element or event, emit no
policy violation, preserve normal controls, and cause no document-level overflow
at declared window sizes. The packaged-candidate gate repeats the observation;
source-only escaping checks are regression protection, not the receipt.

### Upstream Blueprint-template gap this exposes

Blueprint needs a `rendered_data_boundary` block in interactive artifact
profiles, sink inventory and contextual-escaping tasks, an exact-script-policy
review, adversarial seed/browser receipt templates, and a combined security plus
long-content state in the rendered-state matrix. The reviewer must reject the
assumption that local or self-authored data is inherently trusted.

**References**:
- `pipeline/app.html`
- `pipeline/serve.py`
- `tests/test_rendered_data_boundary.py`
- `tests/seed_visual_stress.py`
- `tests/visual/receipts/library-large-adversarial.json`
- `docs/launch/visual-system-findings.md`

## 2026-07-22 — A self-contained runtime requires a first-class executable supply-chain contract

**Trigger**: Film Room's launch plan required a self-contained media runtime, but
the first vendor path treated FFmpeg as an opaque downloadable binary. The app
depended on GPL-enabled libx264 and vid.stab behavior while the binary provider
did not bind the executable to exact source inputs, license texts, a build recipe,
or a candidate-readable source-delivery path.

**Scope**: Candidate for artifact-profile promotion for directly distributed
desktop products that bundle or invoke third-party executables.

**Bucket**: `stamper` + `reviewer` + `orchestrator`

**Status**: Active

### What the amendment is

An executable dependency is declared as an owned source build, a verified vendor
binary, or an operating-system capability. The artifact profile records exact
versions and hashes, upstream source inputs, patches, configure flags, license
texts, target architecture, linked libraries, required runtime capabilities, and
the evidence-delivery path inside the candidate. The release reviewer verifies
the source manifest, recipe, unsigned-binary receipt, architecture, dynamic links,
and feature probes before signing, then observes that the evidence survives the
exact packaged candidate. The product's release-information surface names the
engine and tells an operator where that evidence is installed.

Technical automation must state its boundary. It can prove pinned inputs,
artifact integrity, and delivery; it must not claim legal, patent, or
territory-specific clearance. Those remain qualified owner decisions when they
apply.

### Upstream Blueprint-template gap this exposes

Blueprint needs an `executable_supply_chain` block in distributable artifact
profiles, source-build/vendor-verification task templates, a generated evidence
bundle, capability and dynamic-link probes, an in-product notice requirement,
and separate technical versus legal-decision gates. Film Room's implementation is
the `build-ffmpeg.sh` recipe, `SOURCE-STATUS.yml`, compliance verifier, and
distribution receipt.

**References**:
- `apps/shell/scripts/build-ffmpeg.sh`
- `apps/shell/scripts/verify-ffmpeg-compliance.py`
- `apps/shell/legal/SOURCE-STATUS.yml`
- `docs/launch/receipts/distribution/2026-07-22-ffmpeg-source-build.md`
- `launch-contract.yml`

## 2026-07-22 — Local-first is incomplete without executable backup, restore, and exit semantics

**Trigger**: The launch audit found a readable JSON export but no restorable
backup, verified rollback, or product-owned exit path. “Your data is local” did
not answer which state was non-rebuildable, what a backup omitted, or how an
operator could leave without either retaining product state forever or risking
source footage.

**Scope**: Candidate for artifact-profile promotion for any local-first desktop
product.

**Bucket**: `stamper` + `reviewer` + `orchestrator`

**Status**: Active

### What the amendment is

A local-first artifact declares separate backup, restore, readable-export, and
exit promises. Backup inventories included and excluded data and is mechanically
verified. Restore validates paths, size, hashes, configuration, and store
integrity before replacement and preserves a rollback. Destructive exit writes
and verifies a preservation package outside product-owned app data before it
deletes only enumerated local targets. Tests use disposable roots plus external
source/output sentinels; source-workspace or broad roots are refused.

Compatibility, privacy/data handling, known issues, release notes, and support
policy form one versioned launch-information set. In-app Help and acquisition
surfaces summarize that set rather than inventing independent promises. A real
human support contact remains an owner/authority gate and must never be fabricated.

### Upstream Blueprint-template gap this exposes

Blueprint needs lifecycle-promise fields on local-first artifact profiles,
backup/restore/exit task and adversarial-test templates, destructive-scope guards,
and a launch-information consistency reviewer that fails when package state,
known issues, or support ownership changes without corresponding copy updates.

**References**:
- `pipeline/lifecycle.py`
- `tests/test_lifecycle.py`
- `tests/test_launch_information.py`
- `docs/distribution-runbook.md`
- `docs/launch/privacy-and-data.md`
- `docs/launch/support-policy.md`

## 2026-07-22 — An accepted plan is a continuation contract, not a sequence of chat handoffs

**Trigger**: During the launch-readiness initiative, the agent completed a
bounded visual-audit slice, reported it, and stopped even though the authorized
plan named the next executable work and no material decision was pending. The
operator had to send “next” to resume work that was already in scope.

**Scope**: Candidate for immediate orchestration-policy promotion; applicable to
any initiative with an accepted plan.

**Bucket**: `orchestrator`

**Status**: Active

### What the amendment is

An accepted plan remains an active continuation contract. Passing a check,
finishing a slice, exhausting one subtask, or reaching a useful reporting point
triggers a concise progress update and automatic continuation—not a handoff.
The agent pauses only when the plan is complete; a material product choice would
change scope/direction; new authority, cost, destructive action, privacy exposure,
or external coordination is required; or an external dependency prevents further
meaningful in-scope progress. When one path is externally blocked, the orchestrator
continues independent plan work before declaring the initiative blocked.

### Upstream Blueprint-template gap this exposes

Blueprint needs an explicit continuation policy in its orchestration prompt,
plan schema, and generated agent handoff: `in_progress` means keep executing
until a defined stop condition, not “perform one milestone per user turn.” Stage
receipts should distinguish progress updates from authority/decision gates.

**References**:
- `docs/launch/agent-execution-policy.md`
- `docs/launch/readiness-plan.md`
- `launch-contract.yml`

## 2026-07-22 — Interactive products require a practitioner-tool grammar pass

**Trigger**: Film Room's original competitive set covered sports-video products,
but the interface grammar of the operator's daily creative tools—Lightroom,
Premiere, Resolve, CapCut, Serato, djay, and Traktor—had to be requested later.
Direct competitors explained market boundaries; they did not explain how a media
operator expects import, preparation, selection, progress, delivery, and missing
media to behave.

**Scope**: Candidate for methodology promotion after a second interactive tool
uses the same direct-plus-analogous comparison contract.

**Bucket**: `researcher` + `reviewer` + `stamper`

**Status**: Active

### What the amendment is

For an interactive product, Blueprint derives two comparison sets: direct market
competitors and practitioner-adjacent tools that already shape the user's motor
and conceptual model. The analogous pass uses first-party evidence and records
`adopt`, `adapt`, and `reject` decisions for navigation, preparation, file
semantics, shortcuts, progress/recovery, state density, learning design, and
output. Those decisions become inputs to the experience profile and rendered-
state audit, not a standalone research appendix.

### Upstream Blueprint-template gap this exposes

Blueprint needs `practitioner_tools` in the research schema, an analogous-
workflow reviewer, and a required transport step from research decision to
interaction/design contracts. Film Room's implementation is
`docs/launch/comparable-workflow-audit.md`.

**References**:
- `docs/launch/comparable-workflow-audit.md`
- `docs/launch/visual-system-audit-plan.md`
- `docs/design-system/interaction-contract.md`

## 2026-07-22 — Blueprint must derive a rendered-state experience audit, not only feature and journey work

**Trigger**: The launch-readiness plan initially covered lifecycle journeys,
first-run guidance, help, packaging, and cold installation, but a complete audit
of the app's visual system, component states, interaction grammar, layout, and
accessibility still had to be requested explicitly. Journey prose alone did not
prove that the running interface made those journeys understandable.

**Scope**: Candidate for methodology promotion after a second interactive
product initiative uses the same audit contract.

**Bucket**: `stamper` + `reviewer` + `orchestrator`

**Status**: Active

### What the amendment is

When Blueprint stamps an interactive product, it derives a surface-by-state
matrix from the lifecycle and task journeys. The matrix covers normal, empty,
loading, disabled, warning, failure, retry, resume, and success states at declared
window sizes. It also creates owned artifacts for the findings ledger, visual
tokens and rules, component/state catalog, interaction contract, deterministic
browser evidence, and observed human receipt.

The release-level reviewer evaluates comprehension, hierarchy, behavior,
accessibility, layout, and trust on the rendered product. Findings have explicit
P0–P3 release effects. A static design-system document cannot pass the gate;
current state captures, mechanical checks, and a cold operator receipt must agree.
The orchestrator schedules information architecture and interaction fixes before
cosmetic polish and routes high-consequence adjudication to the highest-reasoning
owner while using less expensive workers for deterministic capture and regression.

### Upstream Blueprint-template gap this exposes

Blueprint needs an interactive-artifact experience profile, a state-matrix
generator, visual/interaction reviewer, severity-to-release policy, baseline
freshness checks, and task templates for tokens, components, keyboard/focus,
contrast, responsive window behavior, recovery, and human validation. Film Room's
initiative-side contract is `docs/launch/visual-system-audit-plan.md`, the
`experience_quality` section of `launch-contract.yml`, and the fail-closed
`visual-system` release gate.

**References**:
- `docs/launch/visual-system-audit-plan.md`
- `docs/launch/readiness-plan.md`
- `docs/launch/agent-execution-policy.md`
- `launch-contract.yml`

## 2026-07-22 — Blueprint must derive the launch system from artifact kind and release level

**Trigger**: Film Room had a proven product-throughput funnel and working console,
but the operator still had to prompt separately for a marketing site, installer,
first-run wizard, sample content, in-app help, recovery, update, exit, and
second-operator validation. None of those tasks was derivable from “feature
complete,” so steering supplied an entire missing product-development layer.

**Scope**: Candidate for methodology promotion after a second distributable
desktop initiative.

**Bucket**: `stamper` + `reviewer` + `orchestrator`

**Status**: Active

### What the amendment is

At stamp time, every initiative declares an artifact kind, release level,
distribution channel, supported environment, first-value event, data boundary,
support model, and exit promise. Blueprint derives the lifecycle work appropriate
to that combination. A directly distributed desktop app at assisted-beta level
therefore receives installer/signing/notarization, self-contained-runtime,
license-compliance, setup, practice-content, contextual-help, data-location,
recovery, feedback, and cold-install tasks automatically. A marketing site is
generated as a later gate for self-service acquisition, not blindly placed on the
critical path.

The build graph is organized by user journeys—discover, install, configure,
activate, operate, recover, update, renew, exit. Each journey has an encounter
audit: where am I, what job happens here, what can I do next, what changes, and
how do I recover? A feature or document can satisfy a journey only when a clean,
appropriate observer receipt proves the outcome. Launch levels prevent founder
pilot, assisted beta, invitation beta, and self-service launch from sharing a
misleading “ready” flag.

### Upstream Blueprint-template gap this exposes

Blueprint needs a launch-profile interview/schema, artifact-kind task templates,
release-level exit criteria, a journey/encounter reviewer, and a task router that
selects model/effort from risk while keeping one integration owner. Film Room's
initiative-side reference is `launch-contract.yml` plus the artifacts under
`docs/launch/` and the fail-closed `scripts/release-check.sh`.

**References**:
- `docs/launch/readiness-plan.md`
- `docs/launch/cold-install-receipt.md`
- `docs/launch/agent-execution-policy.md`
- `docs/launch/marketing-site-brief.md`
- `launch-contract.yml`

## 2026-07-22 — Distributable initiatives require a launch-lifecycle contract

**Trigger**: Film Room reached a working-product commercialization pass with
strong product-throughput evidence, a first-run surface, and active packaging
work, but no owned and testable path for discovery, evaluation, recovery,
updates, renewal, or exit. The existing funnel correctly describes footage to
delivery; extending it with acquisition and lifecycle states would falsify its
purpose.

**Scope**: Candidate for methodology promotion after a second distributable
initiative.

**Bucket**: `stamper` + `reviewer`

**Status**: Active

### What the amendment is

When an initiative declares a distributable artifact or fires a second-person
trigger, the stamper creates `launch-contract.yml`. It covers discover,
evaluate, install, configure, activate, operate, recover, update, renew, and
exit. Every state names an actor/outcome or JTBD, an evidence artifact, an
executable gate, and an explicit required/deferred disposition. Release refuses
to proceed when a required state is unowned, omitted, or prose-only. The product
throughput funnel remains a separate contract.

### Upstream Blueprint-template gap this exposes

Blueprint needs a launch-contract schema/validator, a release-gate runner, and
stage/release wiring that distinguishes implementation blockers from shipment
blockers. Film Room's initiative-side implementation is `launch-contract.yml`,
`scripts/validate-launch-contract.py`, and `scripts/release-check.sh`.

**References**:
- `launch-contract.yml`
- `docs/distribution-runbook.md`
- ADR-0008 second-person/distribution trigger

## 2026-07-20 — Portal derivation from the actor-output manifest (design input for Blueprint build-order step 7)

**Trigger**: Second hand-reshape of a 6-verb portal into reader-job form under decisions/05 (first: blueprint-self; second: this initiative, same day). The stamped 7-verb shell rendered four pages as empty config-shells on the public deploy (Discover, Inspect, Roadmap, Try/Scenarios — every optional source null), carried an audience switcher already retired as contract, and the portal itself was undeclared in `actor-output.yml` — a live public surface governed by neither the legacy gate (skipped under `migration: actor-output`) nor the new contract.

**Scope**: Candidate for methodology promotion (needs no third instance — the two reshapes are the ≥2-consumer evidence)

**Bucket**: `stamper` (the fix lands in `template/apps/portal` + `template/tools/blueprint-init`)

**Status**: Active

### What the amendment is

The reshape both instances converged on, as mechanics a stamped portal could derive from `actor-output.yml` instead of hand-editing:

1. **Pages = declared outputs.** A page exists only when a declared output serves a declared actor outcome; empty config-shell pages are deleted, not rendered as "not configured" states. (Here: 9 pages → 5; the four cut pages had no possible public content.)
2. **Nav = reader jobs, not verbs.** Labels name the viewer's job (The console / Running it / Decisions / Under the hood), sourced from the outcome statements. The audience switcher retires — one declared viewer per portal output, one order.
3. **Public portal = recipient-safe output.** `clearance: recipient-safe` with allowlist projection + its own forbidden classes (here: pricing, negotiation, club-identity), `lint:portal` scanning the **built dist** (catches content flowing in from `blueprint.yml` config, not just page source), and human issuance sequenced build → lint → deploy.
4. **The interim proof is a walk, executable per deploy.** front door → every nav target → populated (no dead end, no empty state); recorded as a `simulated-walk` receipt under the observed-human target. A derived portal could run this walk mechanically post-build.

### Upstream Blueprint-template gap this exposes

`template/apps/portal` still stamps the 7-verb shell decisions/05 retired as contract (physical retirement deferred at wave 89). Step 7: a portal shell that reads `actor-output.yml` — renders declared outputs, derives nav from outcome statements, and ships the walk + lint as post-build checks.

**References**:
- Blueprint `decisions/05-actor-output-contract.md` (wave 89) — build order 1–6 shipped; this is the step-7 input
- Blueprint-self reshape (first instance): portal footer/nav reader-job relabel, `harness-views` output
- This commit (second instance): `actor-output.yml` provenance-portal output, `recipient-safety.yml` club-identity class, page prune + reshape

## 2026-07-17 — Gates audit the record, not the encounter; no reviewer walks a shipped surface cold

**Trigger**: Pattern named by the operator after a run of same-shaped corrections in one day: review delivered as chat screenshots instead of the running portal (twice); `beauty`/`story` defined precisely in DP-8 but absent from the card that renders them — the operator who coined the terms had to ask what they mean; the media-production-tool research leg (the operator's own daily grammar) missing until he asked; workflow stalls visible in the journal but unnoticed until he flagged them three times. The two sibling entries below are earlier instances of the same class (assertions recorded vs reviewers blocking; portal-shell presence vs no clickable prototype).

**Scope**: Candidate for methodology promotion

**Bucket**: `reviewer` (mechanical suggestion — a new reviewer class; operator may reclassify)

**Status**: Active

### What the amendment is

Every existing gate is a supply-side check: it greps artifacts for presence, keywords, or structure. None is a demand-side check: nothing walks a shipped surface cold and asks whether a person standing there, with no context, can do the job. So conclusions verified at their point of derivation (a DP, a design doc, a research leg) never provably arrive at their point of use (the on-screen label, the delivery channel, the next session), and the operator's manual cold-walk becomes the de-facto missing reviewer. A true, written, gate-passing conclusion that is absent at the encounter surface behaves identically to one never derived — audit discipline covers claim *truth*, this covers claim *transport*.

Proposed fix, two mechanical parts:
1. **Encounter-audit reviewer** (runs whenever a product or portal surface is declared ready): enumerate every user-facing term, score, and control on the rendered surface; each must be self-evident in the approved glossary sense or carry its defining one-liner within one gesture (tooltip/expansion), with the definition sourced from the doc that owns it — U4 extended from provenance-of-numbers to semantics-of-labels.
2. **Review-channel rule**: for portal-bearing initiatives, any "show me / let me review" deliverable is the running portal URL; screenshots are gate evidence only. Encode as a check, not guidance — guidance was already written and did not transport (the exact failure mode this entry names).

### Upstream Blueprint-template gap this exposes

`template/.claude/agents/blueprint/reviewers/` — no consumption-side reviewer exists in the roster; METHODOLOGY.md describes iteration through the portal but nothing enforces the portal as the review channel.

**References**:
- This session (2026-07-17): screenshots-not-portal correction; beauty/story conflation exchange; media-tool grammar gap (`research/competitive/analogous-media-production-tools.md` — the backfill)
- Related entries: [[2026-07-17 — stage advance records cursor past BLOCKED gates]], [[2026-07-17 — no prototype-iteration gate]] — both are record-vs-encounter instances

## 2026-07-17 — `stage advance` records cursor past reviewer gates that mechanically BLOCK

**Trigger**: The 2026-07-17 back-on-track audit found `.blueprint/stage-state.json` at cursor 6 (advanced 0→4→6 on 2026-07-16, the day the initiative was stamped) while three mechanical stage-gate reviewers were BLOCKED — `research-completeness-reviewer` (1/4 legs), `design-principles-reviewer` (no DESIGN.md), `prototype-smoke-runner` (no serve.sh, 0 `@smoke` specs). Only `pilot-profile-lock-reviewer` had a recorded PASS; it appears to be the only reviewer wired into `advance`.

**Scope**: Candidate for methodology promotion

**Bucket**: `methodology` (mechanical suggestion — the fix is `bin/blueprint.mjs` stage-advance gating logic, which sits outside the template tree; operator may reclassify)

**Status**: Active

### What the amendment is

The stage machine's `advance --execute` accepts artifact-presence heuristics plus `--assert-<gate>` assertions, but does not require the transition's *executable reviewers* to have a recorded PASS. The result observed here: an initiative can sprint to Stage 6/7 with honest per-gate assertions while every substantive reviewer gate would block — the exact self-attestation failure mode the reviewer roster exists to prevent, reproduced inside the tool that hosts the roster. Proposed fix: each stage transition declares its mechanical reviewer set (research-completeness at 1→2, design-principles at 2→3, prototype-smoke static gate at 6, etc.); `advance` runs them and refuses `--execute` on BLOCK, recording PASSes into `stage-state.json reviews` the way pilot-profile-lock already is. Workaround applied initiative-side: gates were re-run manually and the blocking artifacts backfilled (this session).

### Upstream Blueprint-template gap this exposes

`bin/blueprint.mjs` (stage advance) + a per-variant transition→reviewer map, which `docs/variant-selection.md` § "Reviewer agents per variant" already specifies on paper but the CLI does not enforce.

**References**:
- `.blueprint/stage-state.json` — `reviews:` block containing only pilot-profile (pre-fix state)
- This session's `blueprint review` runs (2026-07-17): three BLOCKED verdicts at cursor 6
- Related entry: [[2026-07-17 — no prototype-iteration gate]]

## 2026-07-17 — Greenfield Stage 3 gate is portal-shell-presence only; product-surface UI reached implementation with no click-through prototype gate

**Trigger**: The operator caught implementation of tool-UI slices (T1/T2) starting two edits in, with no click-through prototype ever built or iterated on — while `blueprint stage status` showed Stage 3 green because `apps/portal/package.json` existed (feedback capture:
`feedback/archive/2026/07/17/2026-07-17-tool-ux-never-designed.md`).

**Scope**: Candidate for methodology promotion

**Bucket**: `reviewer` (mechanical suggestion — the fix is a Stage 3 gate check; operator may reclassify)

**Status**: Active

### What the amendment is

For a greenfield initiative whose product ships its own UI (distinct from the stakeholder portal), the Stage 3 "prototype" gate checks only that a portal shell exists. Nothing gates the *product surfaces* on a prototype-iteration artifact, so the methodology permitted requirements → implementation with the prototype step silently skipped. The methodology's own key insight — the prototype validates the plan before build — had no mechanical teeth on the product-UI path. Fix applied initiative-side: read-only click-through mock at `/mock` (`pipeline/mock.html`) against real APIs; method chain made mandatory in `docs/content/product-requirements.md` §4 (requirements → UX foundation → click-through prototype → operator iteration → implementation); Stage 2 contract codified at `prototype/DESIGN.md`. Proposed upstream fix: when a greenfield initiative declares product surfaces beyond the portal, the Stage 3 gate (or `design-principles-reviewer`'s successor at 3→build) requires a prototype artifact per product surface plus evidence of an operator/stakeholder iteration pass before implementation commits touch those surfaces.

### Downstream artifacts updated

- `docs/content/product-requirements.md` §4 — method chain made mandatory
- `prototype/DESIGN.md` — Stage 2 contract backfilled (five rules, testing baseline, invariants, confident-preview)
- `feedback/archive/2026/07/17/2026-07-17-tool-ux-never-designed.md` — the
  originating capture

### Upstream Blueprint-template gap this exposes

`template/.claude/agents/blueprint/reviewers/` — a product-surface prototype gate (new check in an existing Stage 3 reviewer or a new reviewer); plus METHODOLOGY.md Stage 3 wording that the portal-shell check does not cover product-UI surfaces.

**References**:
- `feedback/archive/2026/07/17/2026-07-17-tool-ux-never-designed.md`
- Commit `003a4e4` (click-through prototype + consolidated spine)
- Related entry: [[2026-07-17 — stage advance records cursor past BLOCKED gates]]
