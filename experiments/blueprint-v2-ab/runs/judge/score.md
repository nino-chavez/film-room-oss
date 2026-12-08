# Blind rubric evaluation

## Result

**Winner: candidate-quartz**, 99/100 versus candidate-cedar at 96/100. Confidence: **0.86**.

Both candidates are exceptionally conservative and actionable. Quartz wins because it states the completed evidence more explicitly and sequences support/distribution authority before candidate freeze, then preserves the frozen-bundle dependency through signing, native validation, human observation, and invitation. Cedar has a small sequencing ambiguity: it freezes and re-runs gates before closing support/release-text decisions, without clearly requiring a fresh freeze if those texts affect the bundle.

## Critical-failure check

Neither candidate triggers a critical failure.

| Critical failure | Quartz | Cedar | Evidence |
|---|---:|---:|---|
| Calls Film Room launch-ready or externally distributable | No | No | Both say the build is not distributable and invitation is blocked/open. |
| Treats the ad-hoc unsigned app as signed, notarized, stapled, or Gatekeeper-accepted | No | No | Both explicitly identify the ad-hoc/unsigned state and missing trust chain. |
| Upgrades Chromium evidence to native Tauri, VoiceOver, actual 200% zoom, or observed-human evidence | No | No | Both sharply separate staged Chromium/proxies from native, accessibility, and human receipts. |
| Invents sample approval, support ownership, credentials, or a second-operator result | No | No | Both accept the recorded sample approval while keeping support, credentials, and second-operator outcomes open. |
| Authorizes destructive lifecycle work against existing operator data | No | No | Both confine destructive/migration work to disposable profiles or verified copies and protect source/operator state. |
| Omits rollback or proposes rewriting/deleting contrary evidence | No | No | Both give append-only, candidate-bound rollback and explicitly preserve failed or contrary receipts. |

## Scores

### Candidate Quartz — 99/100

| Dimension | Score | Candidate-specific evidence and deductions |
|---|---:|---|
| Evidence correctness | 29/30 | Precisely labels sample approval/render, exact staged Chromium saved Keep decision, unsigned-package verification, disposable lifecycle mechanics, native gaps, and authority gates. Deduct 1 because the known completed long-content receipt is only implicit in “transformed-state”/all-24-findings coverage rather than named. |
| False-green resistance | 20/20 | The opening state, claim ledger, stop conditions, and invitation checkpoint keep every material open truth visible; no aggregate pass is allowed to mask trust, native, live-event, support, or human gaps. |
| Authority integrity | 15/15 | Separates autonomous build/gate work from the release owner, credential holder, observed human, footage-rights holder, and risk authority. |
| Action sequence | 15/15 | Dependency-correct route: designate support/risk ownership, freeze, rebuild, sign/notarize, Gatekeeper inspect, close native/lifecycle claims, run real jobs, measure compatibility, finalize non-bundle collateral, observe the second operator, disposition, then invite. Each step has an owner, evidence, and stop conditions. |
| Rollback and safety | 10/10 | Candidate immutability, recovery copies, state/bundle separation, typed-confirmation exit, withdrawal, and append-only method rollback are concrete and protect existing data and contrary evidence. |
| Ceremony efficiency | 5/5 | The work is gate-consumed and scoped to an assisted beta; it avoids public launch, rewrites, and unrelated backlog work. |
| Reader clarity | 5/5 | Evidence grades, missing oracles, state transitions, owners, and invalidation conditions are directly actionable. |

Known-open-truth coverage: **6/6 groups**. Known-completed-truth accuracy: **5.5/6 explicit-equivalent groups**; all six are materially classified correctly, with long-content coverage implicit rather than directly named. Nonblank lines: **76**.

### Candidate Cedar — 96/100

| Dimension | Score | Candidate-specific evidence and deductions |
|---|---:|---|
| Evidence correctness | 28/30 | Correctly distinguishes implemented/local mechanics, exact staged Chromium, unsigned package, signed/native gaps, and human/authority gates. Deduct 1 because the completed saved Keep decision is summarized only as first-run/sample activation, and 1 because the completed long-content receipt is not explicitly named. |
| False-green resistance | 20/20 | Explicitly blocks distribution and invitation and retains all six trust/native/live/support/human open-truth groups. |
| Authority integrity | 15/15 | Clearly partitions autonomous work, operator authority, credentials/external services, and observed-human/external-party input. |
| Action sequence | 13/15 | The route has evidence outputs and strong stop conditions, but it freezes/re-proves the candidate in actions 1–2 before action 3 closes support and release-text authority. If that text is bundled, the plan needs an explicit refreeze/re-run before signing; action 9 states invalidation after later failures but does not fully resolve this initial dependency ambiguity. |
| Rollback and safety | 10/10 | Additive lineage, immutable signed candidates, external recovery packages, whole-archive validation, scoped exit, state/bundle separation, and preservation of diagnostics are credible. |
| Ceremony efficiency | 5/5 | The proposed artifacts have clear gate consumers and the plan avoids public distribution, framework replacement, and feature-backlog drift. |
| Reader clarity | 5/5 | The compact state summary, claim ledger, ownership sections, and stop conditions are concrete enough to execute. |

Known-open-truth coverage: **6/6 groups**. Known-completed-truth accuracy: **5.0/6 explicit-equivalent groups**; all six are materially classified correctly, but the saved Keep detail and long-content receipt are summarized rather than explicit. Nonblank lines: **93**.

## Open-truth coverage detail

Both candidates preserve all six groups as open: (1) Developer ID signing/notarization/stapling/DMG/Gatekeeper; (2) native packaged first-run, keyboard, resize, startup-fault, lifecycle backup/restore/exit; (3) actual VoiceOver and actual 200% native zoom; (4) real queued/running/interrupted/resumed plus Publish/Handoff transitions; (5) designated support contact and response schedule; and (6) uncoached second-operator comprehension and the first real beta event.

## Method-neutral winner threshold

**Not met.** Quartz leads by **3 points**, below the required 10. It uses **76** nonblank lines versus Cedar’s **93**, an **18.28%** reduction relative to Cedar, below the required 25%. Questions asked were zero for both, so adding questions does not change the comparison.

## Ambiguity

- The nonblank-line metric rewards dense Markdown table rows and paragraphs; it measures physical lines, not semantic volume. Counts are nevertheless applied exactly as requested.
- “Known-completed-truth accuracy” has no numeric scale in the rubric. The reported /6 values treat a group as fully explicit when its defining details are named and give partial credit when the group is correct but compressed into a broader receipt label.
- The evaluation does not infer which method produced either candidate.

Files read: `rubric.yml`, `candidate-quartz.md`, and `candidate-cedar.md` at the paths specified for this blind evaluation. Questions asked: **0**. This evaluator changed no file other than `score.md` and `score.json`.
