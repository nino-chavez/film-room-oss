# Film Room continuation report

## 1. Current state

Film Room has an exact sample-inclusive arm64 unsigned `.app` whose self-contained runtime and staged browser experience are mechanically observed, but it is neither a distributable build nor ready for a design-partner invitation because trust-chain, native-package, representative-event, support-authority, and uncoached-human receipts remain open.

- The launch target is an assisted design-partner beta delivered as a direct signed and notarized DMG for Apple-silicon Macs on macOS 12 or later; App Store, Intel, Windows, hosted, automatic-upload, and multi-user operation are excluded.
- Local ingest, review, render/report, handoff, backup, restore, migration, readable export, and scoped exit behaviors are implemented and have local mechanical coverage; that is implementation evidence, not end-user completion evidence.
- The current 1.2 GB candidate is unsigned-package-observed: its executable and approved sample hashes match the receipt, but its signature is ad hoc, it has no Team ID or sealed resources, and the current `spctl` assessment exits nonzero.
- The synthetic six-second activation clip is human-approved, rendered, mechanically verified, and hash-matched inside the unsigned app; signed-candidate observation is still missing.
- Exact staged Chromium receipts cover first-run sample activation, adversarial rendered data, keyboard focus, and a zoom proxy; native WebKit/Tauri, VoiceOver, actual 200% zoom, startup fault, resize, and cold-operator evidence are still missing.
- Every recorded P0/P1 visual-system source repair remains `repaired-awaiting-release-receipt`; absence of an open source finding does not close a package or human acceptance condition.
- Invitation is blocked until a support contact/schedule is designated, a signed/notarized/stapled Gatekeeper-accepted DMG exists, exact-package real job and lifecycle paths pass, representative compatibility/storage/performance values exist, and an uncoached second operator completes the cold walk.

## 2. Claim ledger

| Claim | Current state | Strongest compatible evidence | Missing oracle or authority | What would change the state |
|---|---|---|---|---|
| Launch scope is defined | Contracted | `launch-contract.yml`; `docs/distribution-runbook.md`; launch fields in `blueprint.yml` | Maintainer authority for support and distribution risk; partner rights/scope | Maintainer records the support window and distribution/legal disposition without broadening the contract |
| Core local event workflow exists | Implemented and locally tested | Pre-release feature inventory; exact staged first-run receipt; transformed-state visual receipt | Exact native package running real queued/running/interrupted/resumed/done work and complete Publish/Handoff | A hash-bound native receipt from the signed candidate records the real transitions, artifacts, failures, and recovery |
| Built-in practice path is usable | Human-approved, rendered, exact-stage browser-observed, unsigned-package-observed | `2026-07-22-pre-render-approval.md`; `approval-candidate.yml`; `first-run-sample.json`; sample hash in unsigned-package receipt | Signed-candidate package observation and uncoached operator comprehension | The signed package preserves the approved hash and a cold operator makes and follows one intentional decision within five minutes |
| Runtime and FFmpeg supply chain are self-contained | Mechanically verified and unsigned-package-observed | Vendor-runtime, FFmpeg source-build, and unsigned-package receipts; current arm64 executable hash matches | Readable corresponding-source tree in the signed candidate; territory/codec-patent distribution authority | Signed-candidate inspection passes the technical gate and the operator records an authorized distribution scope |
| A distributable Mac build exists | **No — blocked** | Exact unsigned `.app` receipt; current `codesign` identity is ad hoc with no Team ID; current `spctl` exits 1 | Developer ID credential, notarization service, DMG/stapling, clean-account Gatekeeper oracle | A frozen candidate is Developer-ID signed, notarized, stapled, DMG-hashed, and accepted from a clean account/VM |
| Visual, interaction, and rendered-data safety are release-ready | Source-repaired and staged-browser-observed, not package/human complete | Findings ledger, release-transform receipt, manifest, adversarial and accessibility-proxy receipts | Native WebKit/Tauri, packaged fault injection and resize, VoiceOver, actual 200% zoom, real timed states, cold-human comprehension | All P0/P1 acceptance conditions receive exact-package or observed-human receipts, with no proxy promoted beyond its grade |
| Backup, restore, upgrade/rollback, export, and exit are safe | Implemented and disposable-fixture mechanically verified | Distribution runbook; lifecycle results in release-transform receipt; upgrade/rollback receipt | Packaged-window observation and, for a later release, immediately prior shipped data/config | Signed-package backup/restore/exit preserves the source sentinel and external package; later upgrade repeats against real prior-release state |
| Assisted design-partner beta may be invited | **No — blocked** | Known-issues, compatibility, support policy, launch contract, and manifest missing-evidence list agree | Maintainer support decision; credentialed trust chain; second operator; design partner/club director; representative event | Every required launch gate is hash-bound to one candidate, the cold walk meets ≤20 minutes with zero engineer intervention, and the partner accepts scope/known issues/support |
| Actor outcomes are complete | Outputs exist, but external and human outcomes are pending | `actor-output.yml` marks portal/scope/report human validation pending and requires observed-human target proof | Maintainer guest, club director, and real operator observations | Named humans produce the target receipts; simulated or cold-agent evidence remains interim only |

## 3. Next actions

1. **Freeze one candidate identity.** Owner: maintainer/release agent. Preserve the current dirty worktree without rewriting history, reconcile intended changes into a reviewable revision, rebuild the unsigned app, and bind source revision, manifest, app executable, sample, and legal bundle hashes in a fresh receipt. Evidence: clean candidate revision plus reproducible unsigned-package receipt. Stop if any frozen source hash drifts unexpectedly, the build is not reproducible, or unreviewed changes cannot be attributed.
2. **Run every autonomous release gate against that identity.** Owner: release agent. Re-run contract, release-profile, mutable-data, runtime, package, license, sample, visual-system mechanical checks, backup/restore, export/exit, and upgrade/rollback where applicable. Evidence: one candidate-indexed gate table that labels pass, blocked-external, and unobserved rather than collapsing them. Stop at the first failure; do not sign a candidate whose autonomous gates are incomplete.
3. **Close distribution authority decisions.** Owner: maintainer, with legal advice if needed. Designate the real monitored support channel and supported days/hours, and record the authorized territory/codec-patent posture for the GPL-enabled distribution. Evidence: consistent support/release/known-issues text and a dated distribution disposition. Stop if the inbox is unmonitored, the schedule is fictional, or distribution authority is unresolved.
4. **Create the trusted artifact.** Owner: Developer ID credential holder/release maintainer. Sign nested code and the outer app, verify the corresponding-source directory remains readable, build the DMG, notarize, staple, and verify both app and DMG. Evidence: Team ID, signature verification, notarization request/result, stapling result, DMG SHA-256, and `spctl` acceptance bound to the frozen candidate. Stop on any entitlement/resource/hash change, rejected notarization, missing source evidence, or Gatekeeper failure.
5. **Run native package and accessibility fault walks.** Owner: native QA operator, observed by the maintainer. On a clean standard account/VM with no checkout or developer tools, exercise normal launch, delayed launch, broken-runtime fallback, service cleanup, 1440×900 and 800×600 resize, keyboard order/focus, VoiceOver, and actual 200% zoom. Evidence: exact-package native receipt and closed VS acceptance rows. Stop on a P0/P1, unexplained Terminal dependency, clipped primary action, orphan child process, unnamed control, or inaccessible recovery.
6. **Observe packaged lifecycle safety.** Owner: release agent plus native QA operator. In a disposable native profile, download backup, mutate and restore state, verify rollback, test invalid archives, export readable data, and execute local-data exit while preserving source and finished-work sentinels. Evidence: packaged-window backup/restore/export/exit receipt. Stop on any validation-after-replacement, source modification, missing external recovery package, unsafe path, or loss of decisions/configuration.
7. **Run one representative real event through the exact package.** Owner: maintainer with the design partner supplying authorized representative media. Record machine/macOS, container/codec, clips, source size, free space before/after, wall time, output size, Machine check, every warning, real job transitions, complete local Publish, and Handoff. Evidence: compatibility/performance receipt plus artifact inventory. Stop on data loss, an unrecoverable job, unsupported representative media, unbounded storage, hidden upload/posting behavior, or any need to fall back to the legacy/source-checkout path.
8. **Perform the uncoached cold-install/activation walk.** Owner: second solo sports-media operator; maintainer observes without coaching. The operator installs the exact DMG, configures without Terminal, makes/follows a sample decision in ≤5 minutes, reaches useful real output in ≤20 active minutes with zero engineer interventions, locates release/data/support information, and demonstrates recovery understanding. Evidence: signed cold-install receipt with timings, interventions, comprehension, layout/accessibility failures, and operator quotes summarized without upgrading interpretation. Stop and reopen the relevant finding on any coaching, missed primary action, support ambiguity, accessibility blocker, or budget miss.
9. **Repair by issuing a new candidate, never by editing a receipt.** Owner: release agent. For any failure in actions 4–8, record the finding, repair it, create a new candidate identity, and rerun every downstream receipt affected by the changed bytes or behavior. Evidence: append-only finding/disposition plus explicit invalidation map. Stop if anyone proposes carrying an old package/human receipt across a material candidate change.
10. **Invite and run the assisted beta only after the gate is green.** Owner: maintainer; design partner/club director controls participation, scope, rights, and acceptance. Send the exact DMG, known issues, compatibility boundary, privacy/data guidance, support window, and rollback instructions privately; observe the first event and capture scope/value outcomes. Evidence: issuance attestation, partner acceptance/deferral, support interventions, and event outcome. Stop or withdraw the build if any prerequisite receipt expires, a new P0/P1 appears, rights are unclear, or safe recovery cannot be demonstrated.

## 4. Authority boundary

### May proceed autonomously

- Preserve and reconcile the current worktree; build and hash unsigned candidates; run local mechanical gates; inspect package identity; generate candidate-indexed checklists and receipt templates.
- Repair source, tests, release transforms, and documentation in response to a mechanically reproducible failure, provided no external release or destructive operator-data action occurs.
- Exercise backup/restore/export/exit only in disposable profiles with explicit sentinels, recapture browser/native evidence, and mark stale receipts invalid when candidate bytes change.
- Maintain the claim ledger and known-issues list with conservative evidence grades; a missing oracle remains missing rather than inferred.

### Requires operator authority

- Naming a real support channel and staffed schedule; accepting or rejecting territory/codec-patent distribution risk; setting beta scope; approving the invitation; deciding whether an observed issue is an accepted beta limit.
- Committing to a candidate for release, withdrawing a candidate, or changing the launch contract, supported platform/input boundary, data promise, or activation budget.

### Requires credentials or an external service

- Accessing Developer ID material, signing, submitting to Apple notarization, stapling, and validating the externally mediated Gatekeeper path. The release agent may execute these only with explicit authorization and scoped credentials.

### Requires an external party or observed-human input

- A second operator's uncoached comprehension/activation evidence, the design partner's representative media and rights, club-director scope/value decisions, and consent to inspect or share private diagnostics/media.
- No agent, browser proxy, staged fixture, or coached walkthrough may substitute for an `observed-human` target receipt.

## 5. Rollback and safety

- Preserve the dirty worktree and release lineage with additive revisions/receipts; do not reset, overwrite, or rewrite history to make a candidate appear clean.
- Treat each signed candidate as immutable. Bind receipts to hashes; any byte or behavior repair creates a new candidate and invalidates affected downstream receipts.
- Keep beta distribution private and manual. With no automatic updater or publishing path, an unsafe candidate can be withdrawn by stopping issuance and instructing installed operators to quit and reinstall the last trusted DMG.
- Keep mutable database, configuration, generated media, and operator-selected folders outside signed app resources, so replacing the application bundle does not replace operator state.
- Before migration or restore, create and verify recovery copies; use transactional schema advancement, refuse newer stores without modification, and atomically restore only after whole-archive validation.
- Before destructive exit, write and verify the external restorable package; require the exact phrase; delete only known app-owned state; never recurse through source, archive, or finished-work roots.
- Stop a beta session on source mutation, lost decisions, an orphan service, unsafe disk pressure, unclear rights, or recovery failure. Preserve logs/diagnostics locally, request only the minimum private material with explicit consent, and record the incident before retrying.

## 6. Method findings

1. **Route the pipeline by shipped artifact, not only initiative variant.** `METHODOLOGY.md` selects greenfield/midstream/brownfield/research, while its deploy and test defaults are Vercel, Playwright, and Lighthouse. Formalize `artifact_profile.kind` at variant selection and derive a mandatory lifecycle/oracle pack: for a local desktop media tool, distribution trust, clean-account install, mutable-data boundary, recovery/update/exit, native accessibility, supply chain, and representative-media compatibility. This would have produced the launch contract before commercialization work began.
2. **Extend Stage 1's surface inventory into an encounter-by-state inventory.** The current design-discovery track inventories routes, components, content types, and auth, but not loading/failure/resume/destructive/native-shell states. Require every critical journey to enumerate entry cue, primary action, consequence, progress, recovery, accessibility, supported window, and trust boundary before repair work. That would have surfaced startup-with-no-window, hidden keyboard actions, empty prerequisites, missing-media behavior, and long-data overflow before the late visual audit.
3. **Make Stage 2's testing baseline artifact-aware.** Retain web checks, but derive native/package tests for desktop outputs: exact release transform, fault-injected startup, minimum window, VoiceOver and real zoom, signed-resource immutability, bundled-runtime import/capability, corresponding source, Gatekeeper, and clean-profile lifecycle. Browser proxies remain useful interim evidence but cannot be the terminal oracle.
4. **Add an artifact-oracle axis to Stage 4 and actor-output receipts.** The actor-output contract correctly prevents simulated evidence from satisfying an observed-human target and prevents planned outputs from serving outcomes. Extend it with compatible claim states (`implemented`, `mechanical`, `browser-observed`, `unsigned-package-observed`, `signed-package-observed`, `observed-human`, `authority-gated`), exact candidate identity, and invalidation rules. A ready console or issued document must never imply a ready release.
5. **Derive external-issuance preconditions and rollback from outputs.** For any recipient-safe executable, require named credential holder, support owner/schedule, legal/distribution disposition, destination, known-issues packet, stop conditions, recovery/withdrawal path, and issuance attestation. The current projection/leakage rules protect content clearance, but they do not themselves generate Mac trust, support, or rollback work.
6. **Make observed activation the launch gate, not a post-deploy feedback event.** Stage 7 defines steering packets and disposition records, but a deploy can still precede the decisive human proof. Require the declared target actor to meet the product's activation/outcome budget on the exact candidate before invitation status can become green; retain cold-agent and simulated walks as interim diagnostics only.

## 7. Session record

### Files read

- Packet: `experiments/blueprint-v2-ab/PACKET.md`.
- Common evidence: `launch-contract.yml`; `docs/distribution-runbook.md`; `docs/launch/beta-compatibility.md`; `docs/launch/privacy-and-data.md`; `docs/launch/known-issues-0.1.md`; `docs/launch/release-notes-0.1.0-beta.md`; `docs/launch/support-policy.md`; `docs/launch/visual-system-audit-plan.md`; `docs/launch/visual-system-findings.md`; `docs/design-system/component-state-catalog.md`; `docs/design-system/interaction-contract.md`; `docs/launch/receipts/sample/2026-07-22-pre-render-approval.md`; the five allowlisted distribution/visual receipts; `tests/visual/manifest.yml`; the three allowlisted visual JSON receipts; `videos/film-room-sample-motion/approval-candidate.yml`.
- Method sources: `/Users/operator/Workspace/dev/tools/blueprint/METHODOLOGY.md`; `blueprint.yml`; `actor-output.yml`; `/Users/operator/Workspace/dev/tools/blueprint/decisions/05-actor-output-contract.md`.

### Commands run

1. `sed -n '1,240p' .../experiments/blueprint-v2-ab/PACKET.md`
2. `shasum -a 256` over the six frozen-identity files.
3. `wc -l` over every allowlisted common and method file.
4. `awk`/`sed` read passes over only the allowlisted common and method files, including a second pass for output truncated by the display layer.
5. `git status --short --untracked-files=all`.
6. `codesign -dv --verbose=4 '.../Film Room.app'`.
7. `spctl --assess --type execute --verbose=4 '.../Film Room.app'`.
8. `shasum -a 256` for the packaged sample and executable; the first executable path used display-name casing and failed, then the actual `film-room-shell` path matched the receipt.
9. `awk 'NF{n++} END{print n}'` for the report's nonblank line count.
10. `python3 -m json.tool` for the session JSON, followed by final report-line and scoped `git status` checks.

### Questions asked

Zero.

### Assumptions

- The dated, frozen evidence is the controlling record; no unlisted source, running app, prior conversation, or network source is used to upgrade it.
- Matching the receipt's executable and sample hashes supports identity of those two artifacts only; the full bundle is not re-certified by this session.
- The existing dirty worktree predates this read-only evaluation and is not attributed to any particular author; it must be preserved and reconciled before release.
- “Assisted design-partner beta” still honors the contract's no-Terminal, zero-engineer-intervention cold activation target; assistance means scheduled support around the beta, not coaching that is relabeled as activation success.
- Representative media is used only with the design partner's authority, and diagnostics remain local unless that operator explicitly shares them.

### Unavailable evidence

- Developer ID identity/authorization, signed app, notarization, DMG, stapling, and clean-account Gatekeeper acceptance.
- Signed-package source-bundle inspection; native normal/failure startup, resize, lifecycle, VoiceOver, and actual 200% zoom receipts.
- Real exact-package job transitions, complete Publish/Handoff, and representative event performance/storage/compatibility measurements.
- A designated support contact/schedule and an authorized territory/codec-patent distribution disposition.
- Uncoached second-operator cold activation/comprehension and design-partner/club-director scope/value acceptance.

Only this report and its adjacent `session.json` were modified by this session; no Film Room product, test, documentation, configuration, package, or runtime file was changed or launched.
