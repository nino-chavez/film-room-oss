# ADR-0006 — Disposition of the provenance portal: keep it, and re-actor it to the operator

**Status:** accepted · **keep, re-actored — neither option as drafted** · ratified by Nino 2026-07-21 · drafted 2026-07-20
**Also serves as the disposition-record for the `build-evaluator` actor** (Blueprint decisions/06:27), withdrawn by this decision.
**Supersedes its own first draft:** this ADR was first written (same day) as "keep the portal as a deliberate *exception to ADR-0003 §4–5*, or retire." That framing is now wrong. Blueprint decisions/05 (wave 89, 2026-07-20) retired "the portal" as an archetype and replaced it with the **actor-output contract**, under which this surface is not an exception to anything — it is an ordinary *output serving an assumed actor*. The decision survives; the criterion changes. The two false ADR-0003 comments in `actor-output.yml` are already corrected (committed 3bd4473) and that fix stands regardless of the choice here.

## In plain words

**This record stays online at a private link — for me, and for whoever I walk through it**

The research, the plan, and the record of how this was built live at a web address that is not listed anywhere and is not indexed by search engines. You share the link when you choose to. The tool itself stays on your own computer: footage, the event timeline, and the review queue never leave it. We had been keeping this page partly for an anonymous reviewer who might turn up and judge the work on its own — but nobody was looking for that person, so we stopped calling them the audience. It is kept for two real jobs instead: picking the work back up after weeks away, and walking a guest through the whole initiative from one link. This replaces the earlier note that said the record goes to a public address.

## Ratification (2026-07-21) — the surface is kept, the actor is not

Asked to settle the A/B fork, Nino kept the surface. Asked who the near-term viewer is, he answered: **"me, and anyone I want to explain the initiative to."**

That answer keeps the hub and **falsifies `build-evaluator` at the same time.** The manifest defines that actor as a public viewer who "judges how the product is built from provenance alone — decisions, console record, playbooks — **without repo or product access**," proven when "a real viewer engages past the front door and cites the portal back," unprompted. Nino has full repo and product access; he is `maintainer`, evidence `intrinsic`. A guest he walks through is present, prompted, and led — the opposite of a provenance-only cold read. So the operator's reason for keeping is not the reader the ADR was gating on. Recording this as a clean "Option A" would have made the manifest assert an assumed public evaluator as the justification while the operator had just said the reader is himself — the record-versus-encounter failure this initiative exists to catch.

The disposition is therefore **neither option as drafted**: keep the surface, withdraw the actor.

**What was changed in `actor-output.yml`:**

- **`build-evaluator` and its `assess-build` outcome are removed.** Not "retired" — actors carry no lifecycle status in the contract, only an evidence status, so withdrawal is deletion. This ADR is the `disposition-record` (Blueprint decisions/06:27); the block is replaced by a comment pointing here.
- **`maintainer.explain-initiative` is added** — "walk a guest through the initiative from one link and have them leave understanding what it is and why it is built this way," target `observed-human`. This is not ceremony, it is what makes the keep defensible: `recover-context` is already served locally by `operator-index`, so a deployed hub serving only that job would be a redundant copy of a local file, and the honest conclusion would collapse back toward retire. Explaining to a guest is the one job that needs a shareable link.
- **`provenance-portal` now serves `[maintainer.recover-context, maintainer.explain-initiative]`.** Both are intrinsic-evidence jobs. The output no longer serves any assumed actor, which is why no disposition trigger is recorded: the trigger drafted in Option A gated on a viewer nobody is pursuing, so it is moot rather than pending.
- **`human_validation` stays `pending`, but is now honestly clearable.** Pinned to an anonymous evaluator it could never go green by construction. Pointed at the operator, the receipt is obtainable — Nino resuming from the hub, or one recorded walkthrough. No receipt is being fabricated to close it now.

**Unchanged and still correct:** `clearance: internal`, unlisted, noindex + robots-disallow (`57920b3`). "Somewhere I can send someone when I choose to" is exactly the unlisted model; nothing here argues for making it public, and the decisions/05:13 clearance-hazard objection stays answered by not broadcasting it beside the live Club One engagement.

**If chasing anonymous public reviewers ever becomes a real goal, re-add `build-evaluator` deliberately** — with a named evaluation, not as a standing bet.

**What is still the job:** the `observed-human` receipt, not the deploy. `human_validation` stays `pending` and the only receipt on file stays `simulated-walk` until a real viewer engages and cites the surface. Deploying it again does not move that field.

## What the portal is now

Under the actor-output contract, a portal is not a deliverable or an archetype — it is a *derived projection*, and a view exists only when a declared output serves a declared, evidenced actor's reader-job (Blueprint decisions/05, wave 89). In our manifest the portal is one output: `provenance-portal`, `type: harness-views`, serving exactly one actor — `build-evaluator` — whose `assess-build` outcome sits in the **audit** job family ("assess whether the work was rigorous"; Blueprint steering-loop-convention.md).

This is not a neutral reclassification. **Our own portal was the triggering symptom for the whole reframe:** Blueprint decisions/05:13 names "film-room's stale/hazardous portal" as the case that drove retiring the 6-verb IA, and calls the audience switcher "an active clearance hazard for counterparty-facing ones." We are counterparty-facing (Club One). The methodology now in force exists, in part, because this surface was stale and hazardous.

## The authority problem (unchanged, and now sharper)

Two `actor-output.yml` comments cited "(ADR-0003 …)" as the portal's authority — one quoting a string (`"this portal ships to a public URL; the product stays local"`) that appears **nowhere** in ADR-0003. It was fabricated. ADR-0003 §4–5 in fact argue *against* a hosted second-audience surface. The portal's only real authority is the **operator call of 2026-07-16** (`.blueprint/stage-state.json` cursor 6, `live-url` assertion; strategy page carrying the ratified deploy decision).

Under the new contract that authority is structurally weak in a way the old framing hid:

- `build-evaluator` carries `evidence: { status: assumed }` — declared as an operator bet, from no demand evidence.
- A human outcome MUST target `observed-human`; a simulated walk is only ever the *interim* receipt (Blueprint decisions/05:26). So this surface **can never go green** until a real, unprompted viewer engages and cites it. It is PENDING by construction — today's manifest already reports it so (`human_validation: pending`, only a `simulated-walk` receipt).
- The premise that keeping it deployed will *produce* that viewer is exactly the assumption Blueprint decisions/06:16 records as fleet-falsified: "The historical assumption was that deploying a portal causes useful feedback. The fleet evidence says it never did."

So the old "cost without a reader" worry is no longer an argument to be weighed — it is the gate, and this output is on the wrong side of it.

## Decision — operator chooses one

### Option A — Keep as an assumed-actor output, with a disposition trigger

Keep the surface as a declared `audit`-family output serving the assumed `build-evaluator`, and supply the disposition the contract leaves open for an actor that never validates:

- **Trigger:** if no unprompted viewer signal lands by the time the **second console event delivers**, close it out with a `disposition-record` (Blueprint decisions/06:27) — demote to a static, non-public decisions index and withdraw `build-evaluator`.
- **Only take this if** there is a concrete, near-term viewer in mind (a specific person Nino intends to send it to, a named evaluation). Absent that, Option A is betting on portal-produced feedback that the fleet has never once produced.

### Option B — Retire now

Set `provenance-portal` to `status: retired`, take down the public Pages deploy, and keep `decisions/` as the internal record it always was. Withdraw the `build-evaluator` actor's `assess-build` outcome (or mark it declared-but-unserved until a real audience appears). This is not a special act — under the contract it is plain compliance: an output serving only an unvalidated assumed actor, on a surface that was itself the reframe's "stale/hazardous" trigger and is a clearance hazard beside a live counterparty engagement, has no evidenced reader to keep it live for.

## Recommendation

**Option B, leaning**, reversing this ADR's first draft. The evidence that accumulated since — our portal being decisions/05's named trigger symptom, the fleet-falsified "deploy produces feedback" finding (06:16), the counterparty-facing clearance-hazard call (05:13), and an assumed actor with zero signal — points at retire, not keep. Keeping it is defensible only if the bet has a concrete face; a public build-provenance surface maintained *in case* an anonymous evaluator someday appears is precisely the vanity the `persona-fit-reviewer` exists to kill.

**Flip to Option A only if** Nino names a real near-term viewer. Then keep it, set a short trigger, and treat getting the `observed-human` receipt as the actual job — not the deploy.

Either way this is Nino's call: the disqualifier that could still justify keeping (a specific evaluator we want to reach) is operator knowledge I don't have.

## Consequences

- **Either way:** the two false ADR-0003 comments are already corrected to cite the operator call of 2026-07-16 (committed). No further comment work.
- **As settled (keep, re-actored):** `build-evaluator.assess-build` is withdrawn now rather than on a trigger, and `maintainer.explain-initiative` is declared. No `disposition_trigger` field is recorded — with no assumed actor left on this output there is nothing for one to watch. The `walk:portal` / `lint:portal` gates and the build → lint → deploy sequence stay in force; `npm run manifest:gate` reports the same three pendings as before the change and no new errors.
- **Neither drafted option was taken.** Option B would have removed the deploy entirely; Option A would have kept an assumed public evaluator on a two-event timer. Both were written before the operator named his reader.
- **The three missing `/strategy` entries are no longer written by hand.** That page transcribed a copy of the decision record into a TypeScript array, which is how it drifted: three filed decisions had no entry, and the entry it did carry for publishing still promised a public web address this ADR had already replaced with an unlisted link. The page now derives from `decisions/*.md` — an `## In plain words` block per ADR for the reader-facing title and summary, the `**Status:**` line for the pill and date. 0001–0006 have their blocks; **ADR-0007 needs one added when golden-master merges**, and until it does, its entry renders a visible "no plain-language summary yet" notice rather than silently going missing.
- **Outstanding follow-through, coupled to the golden-master merge:** add the `## In plain words` block to ADR-0007, `npm run derive` in the full checkout, then `deploy:portal` — one pass that also carries the stranded `9aecf18` copy fix.
- **`npm run derive` post-merge is load-bearing, not housekeeping.** `derived/boot-packet.json`, `derived/recovery-brief.md` and `derived/operator-index.html` still name `build-evaluator`; they are knowingly stale on this branch and were left that way deliberately. `account-derive` records whether each account path exists on disk, and a linked worktree has no gitignored `data/`, so regenerating there would write `data/filmroom.db: exists false` — a false statement about the machine, and a worse one than the staleness it fixes. Until derive runs in the full checkout, the boot-packet a cold agent reads contradicts the manifest one commit away, which is precisely the drift this initiative exists to catch.
- **Nothing here touches any Club One-facing artifact.** The delivery report and scope-decision-aid are unaffected; only the build-provenance hub was in question.
- **Methodology gap, flagged not fixed:** `actor-output.mjs` models neither a disposition trigger nor decisions/06's `disposition-record`, so a withdrawal like this one lives in prose (this ADR + a manifest comment) with no gate behind it. Worth a Blueprint amendment; not needed for this decision, since the withdrawal is executed rather than scheduled.
- **Housekeeping (out of scope here, flagged):** `consumers.yml` still pins film-room at `methodology_version: 0.6.0` (its init day), but our manifest is already the 0.7.0 actor-output contract — a first-wave adopter (decisions/05 ratification item 4). The pin in `blueprint.yml` is stale. Waves 91–93 (the steering-loop convention used today) are not yet in a numbered release.
