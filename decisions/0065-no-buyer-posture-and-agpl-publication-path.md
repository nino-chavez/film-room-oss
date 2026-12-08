# Decision 0065 — no-buyer utility posture, and AGPL publication gated on redaction

Date: 2026-08-10
Status: accepted. The operator stated on 2026-08-10 that Film Room has no buyer,
exists as pure utility for his own work, and will be given away to the creator
community — and selected source publication under AGPL-3.0, after a redaction
pass, as the distribution mechanism.
Supersedes the commercial premises named in §"What this invalidates".

## Context

Every commercial premise in this repository assumed a paying customer. The
willingness-to-pay memo fixed the club as the buyer and set a $59–79/mo
self-serve tier for competing media operators. Decision 0066 routed the naming
question to a 630 buyer conversation. Decision 0063 held the signed DMG because
choosing a license regime was "material and effectively irreversible" — an
objection whose force came entirely from foreclosing a commercial product.

None of that survives the operator's statement. There is no buyer, and the
software is a giveaway.

That removes the objection Decision 0063 rested on. The current bundle packages
Ultralytics 8.4.102 with the `yolo11n.pt` and `yolo11n-pose.pt` weights, and
Ultralytics' [licensing terms](https://www.ultralytics.com/license) require
either an Enterprise License or publication of the entire project under
AGPL-3.0. Distributing the binary to the community is itself the trigger: a
binary-only giveaway does not avoid AGPL, it invokes it. So the practical choice
was never "binary or source" — it was "publish the source, or complete the
Film Room-owned engine cutover first."

The operator chose publication under AGPL-3.0, conditioned on redaction.

## Decision

1. **Record the posture.** Film Room is operator utility, given away to the
   creator community. It is not a product with a buyer, a price, or a tier.
2. **Publish the source under AGPL-3.0**, which satisfies the Ultralytics terms
   and releases the hold in Decision 0063 without waiting for the engine
   cutover.
3. **Do not publish anything until the redaction pass completes and is
   verified.** Publication is one irreversible act; a public repository is
   archived, forked, and mirrored beyond recall.
4. **The engine cutover remains the accepted direction** under Decision 0050.
   AGPL publication makes it non-blocking; it does not make it unnecessary.

## Redaction scope, measured 2026-08-10

Measured against 16,913 tracked files. Two classes, and the second is the one
that matters.

**Text identifiers — 86 files.** Two groups, and only one of them was scrubbed.

*Removed:* the operator's email address, `/Users/<name>` home paths, Google
Drive mount paths, the client's name (now `Club One`), and the
four client event names (now `event-01` through `event-04`). Concentrated in
`research/`, `docs/`, `experiments/`, `pipeline/`, and `decisions/`. The
`pipeline/` and `tests/` hits needed care — some are functional default paths
rather than prose, and one rename landed inside Python and had to be repaired.

*Deliberately retained:* **`flickday`** and **`lets-pepper`**. Both are the
operator's own brands — Flickday Media is the customer-zero provenance `00`
treats as an asset, and Let's Pepper is the operator's own tournament event, not
a client. Neither is a privacy exposure, and `flickday` is load-bearing in the
render pipeline's brand roles.

The distinction that matters for any future pass: **anonymize the client, not
the author.** An early version of this scrub removed Let's Pepper as though it
were a client and had to be reverted positionally from git history.

**Imagery — the class path scrubbing cannot fix.** Findings from inspection,
not inference:

| Asset class | Count | Finding |
|---|---|---|
| `experiments/exp3-team-identity/derived/crops*/` | 15,680 | **Not a privacy risk.** Inspected: 17×32-pixel torso swatches for jersey-color clustering. Nobody is identifiable at that size. The directory name overstates it. |
| `tests/visual/baselines/` | 65 | **Clean.** Synthetic stress fixtures — injection strings and "asset missing" states, no real footage. |
| `apps/portal/public/beta/` | 6 | **Clean, and already public.** Inspected the deployed Review image: synthetic sample clip, abstract geometry. |
| `docs/content/assets/` | 2 | **Blocking.** `review-queue-rally.png` is a full app screenshot containing a real high-school volleyball match: identifiable young athletes with legible jersey numbers, spectators including children, and gym banners naming the school and its state-championship titles. |
| `feedback/archive/2026/07/{21,22}/`, `videos/…/snapshots`, `tests/visual/native` | 33 | **Audited 2026-08-10.** See the completed audit below. |

### Image audit result, 2026-08-10

All 35 candidate images inspected. **Ten require replacement; twenty-five are
clean.** Two distinct exposure classes, and neither is reachable by text
scrubbing.

**Class A — real people, 5 files.** Full app screenshots whose clip grids
contain genuine event footage rather than synthetic samples.

- `docs/content/assets/review-queue-rally.png` — the most serious. An indoor
  high-school match: identifiable young athletes with legible jersey numbers,
  spectators including children, and gym banners that name the school and its
  championship titles.
- `docs/content/assets/review-queue-reel.png` — real outdoor footage.
- `feedback/archive/2026/07/21/g1-candidates/{a,b,c}-review.png` — the same
  outdoor event across three palette variants.

**Class B — personal and client identifiers rendered as pixels, 4 files.**
First-run setup screens showing the Archive folder field populated with the
operator's real path, which contains **a full email address** and a client
folder name. On at least one, the same string is rendered twice — in the field
and again in the machine-check panel.

- `feedback/archive/2026/07/21/g1-candidates/{a,b,c}-setup.png`
- `feedback/archive/2026/07/22/g2-cold-walk/1-setup-landing.png`

**Class C — low severity, 1 file.** `g2-cold-walk/3-FINDING-ingest-orphan-heading-personal-path.png`
shows a home-directory path revealing the username only. No email, no client.
Replace for tidiness, not for privacy.

**Clean, 25 files.** All 14 of `tests/visual/native` (synthetic SAMPLE-001 clips
and abstract geometry), all 4 motion snapshots, the three `g1-candidates/*-system.png`
palette sheets, and four of the six `g2-cold-walk` frames.

The Class B finding is the general lesson: **any screenshot of a configured
first-run screen carries whatever real path was on the machine that day.** Every
future screenshot destined for a public surface must be captured against a
disposable profile, not the working one.

The `docs/content/assets` finding is the reason redaction cannot be a
search-and-replace over text. Publishing identifiable minors and their named
school is a materially different act from publishing a personal file path, and
no amount of path rewriting touches it.

## Gates before publication

In order. Each is a stop condition, not a checklist item.

1. **Audit complete.** Replace the ten identified images with synthetic
   equivalents — the repository already generates disposable synthetic clips
   and captures native screenshots against throwaway profiles for exactly this
   purpose. Recapture, do not crop or blur: a blurred jersey number is still a
   photograph of a child at a named school.
2. Scrub the 86 text-identifier files, separating prose mentions from
   functional paths and testing after the functional ones change.
3. Decide the git-history question explicitly. Redacting only the working tree
   leaves every identifier and image recoverable in history. Rewriting history
   is its own hazard and must be a stated choice, not a default.
4. Run a full secrets scan against the exact publication candidate.
5. Confirm the AGPL-3.0 obligation is met in full — license file, notices, and
   the complete corresponding source for the distributed binary.
6. **Publish from a new repository, not this one.** See below. This gate cannot
   be satisfied by any operation performed on the current origin.

## Correction: which events are the operator's own, 2026-08-10

The first anonymization pass treated every event name as a client identifier.
That was wrong, and the archive paths in the pre-cleanup backup settle it:

| Event | Original archive path | Whose |
|---|---|---|
| `jpo` (Jalapeño Open) | under `lets-pepper/` in the archive | **operator's** — a Let's Pepper tournament |
| `mens-grass-tournament` | under `lets-pepper/` in the archive | **operator's** — a Let's Pepper tournament |
| `event-03` | under the client's folder in the archive | **client's** |
| `Club One` import | client footage for the same client | **client's** |

Jalapeño and Bell Pepper are Let's Pepper event names. Two of the operator's own
tournaments had been anonymized as though they belonged to someone else.

**Restored:** `jpo` and `mens-grass-tournament`, along with the golden fixture,
golden baselines, and their directory and filename.
**Still anonymized:** the client (now `Club One`) and its events (`event-03`,
`event-04`). The mapping from real names to aliases is deliberately not recorded
here — writing it down would defeat the anonymization this document describes.

The operating rule, now stated once: **a client's identity is theirs, not the
operator's to publish; the operator's own brands and events are his to keep.**
Flickday Media, Let's Pepper, and Let's Pepper's tournaments stay. The client
and everything naming them goes.

**This dissolves the blocker recorded below.** `jpo` in the three yolox decision
documents was never a client identifier, so those documents did not need
editing, the sha256 chain never needed recomputing, and no re-attestation pass
is required. The section that follows is retained because its lesson stands on
its own.

## Amendment: the club is named, 2026-12-08

The operator said on 2026-12-08 that the club may be named, publicly as well as
here: he officially advises 630 Volleyball, and `Club One` is not the right
organization. The alias is retired. Both this repository and the public mirror
say `630` again, and the two `research/current-state/630-*` files keep their
names. The lines above that say "now `Club One`" describe the August pass and
stay as history.

This changes only the club's name. Unchanged:

- The client's event names stay aliased (`event-01` through `event-05`; the
  fifth was missed in August and aliased on 2026-12-08).
- Footage, and screenshots of footage that show real people, stay out of the
  public copy.
- `recipient-safety.yml` still keeps the club's name out of the provenance
  portal, which is a separate rule about a different audience.

The public copy is made by `scripts/oss-sync.sh`, a plain copy that leaves out
the paths in `scripts/oss-sync/private-only.txt` and fails on the terms in
`scripts/oss-sync/forbidden.txt`.

## The vision provenance chain resists anonymization, 2026-08-10

Gate 2 is complete except for one bounded region, and the exception is worth
stating precisely because the obvious fix is wrong.

`decisions/0052`, `0053`, and `0054` still contain the event abbreviation
`jpo`. Renaming it there is a two-character edit that cascades: those documents
are sha256-locked in
`research/vision-models/yolox-training-mechanism-index-v2.json`, whose own
digest is locked in `candidate-sources-v2.json`, `bakeoff-v2.json`,
`yolox-pretraining-freeze-v2.json`, `docs/provenance/README.md`, and two test
constants — and the pre-training freeze policy digest is additionally pinned as
a constant inside `freeze_yolox_training_run_v2.py` and
`probe_yolox_tiny_safe_checkpoint_recovery_v2.py`.

An automated pass over that chain was attempted and reverted. It converged
mechanically and was wrong in kind: those digests assert *"this is the exact
artifact that was verified."* Recomputing them so a rename fits silently
converts verified receipts into unverified ones, and it also overwrote canonical
digest constants inside product code, breaking two freeze gates. The whole tree
was restored to its pre-attempt state.

**The correct resolution is a deliberate re-attestation pass, not a rewrite.**
Whoever performs it must re-derive each receipt from its artifact and record
that the chain was re-attested as part of anonymization — so a later reader sees
that the digests changed for a stated reason rather than finding receipts that
quietly stopped matching their history.

Until then, `jpo` remains in three decision documents. It is an event
abbreviation, not a client name, a personal identifier, or a path — the lowest
severity class in this document. **It still blocks publication**, because a
public reader can resolve it against the event names it accompanies.

Related: **do not let a test run regenerate visual receipts into the publication
candidate.** Running the suite during this pass rewrote
`tests/visual/receipts/*` with the current commit SHA, asserting captures that
never ran against the real application. Those were reverted. The standing rule
against re-hashing the visual bundle applies here too.

## Why history rewriting cannot sanitize this repository

Recorded 2026-08-10, verified by fetch rather than inference.

The operator directed a squash and history rewrite. That does not achieve
sanitization here, and the reason is mechanical: **GitHub permanently retains
`refs/pull/<n>/head` for every pull request**, pinned to the original commit.
Rewriting `main` and force-pushing leaves those refs untouched and fetchable.

This origin carries eight of them (PRs 3 through 10). Verified directly:

```
git fetch origin refs/pull/3/head
git cat-file -e FETCH_HEAD:docs/content/assets/review-queue-rally.png   # exists
```

The real-match screenshot and the client Drive paths are both reachable through
that ref today. The moment this repository becomes public, so is everything in
those eight trees — to anyone, with two ordinary git commands and no special
access.

**Therefore:** the scrubbed tree must be seeded as a single initial commit in a
**new repository**, and this repository must be deleted or kept permanently
private. The squash the operator asked for is still correct — it is the commit
that seeds the new repository, rather than a rewrite of this one.

Three consequences of seeding a new repository, to be decided deliberately
rather than discovered afterward:

- **The two archive branches do not come along.** `codex/film-room-outdoor-action-recipe` and `codex/film-room-distinctive-art-direction` hold work that never landed in `main`. Carry them deliberately or accept losing them.
- **Tracked binaries are dropped for free, once.** A fresh initial commit is the only moment the 15,680 experiment crops and other large assets can leave history at no cost. Whatever is dropped must be stated, not silently omitted.
- **Nothing about the current repository is publishable in the meantime** — not the source, and not a download page that links into it.

Do not force-push a rewrite to the current origin. It removes nothing, and it
destroys the recovery path if the redaction pass has to be revised.

## What this invalidates

Named explicitly so no future session rediscovers a dead premise as live:

- **The $59–79/mo self-serve tier** in `research/commercial/2026-07-21-north-star/memo.md` §2. There is no tier.
- **Decision 0066's evidence route.** Its naming logic stands, but "attach the naming question to the 630 buyer conversation" is void — there is no buyer conversation. It is replaced by the operator's own use of the tool and community reaction on release.
- **The pricing finding** in `research/competitive/2026-08-10-local-pre-edit-lane.md` §4. The $159–199 one-time anchor no longer constrains anything. The lane analysis itself stands unchanged, and Splayed's "free forever" row becomes the relevant comparison rather than Kyno's price.
- **The commercial basis of the Flickday rejection.** Its stated reason was channel conflict across two buyer segments, and with no buyer that reason is void. **Flickday does not thereby return as a candidate.** `00` carries an independent argument that survives: the render pipeline already assigns Flickday the vendor-signature role, and the software mark needs a third slot neither existing mark can be promoted into.

## What this does not change

- Nothing is renamed. **Cutting Board** remains a candidate, not an adopted mark.
- The naming stakes do soften. The permanent-searchability risk recorded in
  `03` §"Round 6" drops from a blocking concern to a minor cost, because a
  giveaway spreads by word of mouth inside a community rather than by search.
  Professional clearance before broad distribution is a **lower bar, not an
  absent one** — free distribution still infringes if the mark collides.
- The second calibration reviewer still gates the Vision data lane. That gate is
  about human evidence quality and is untouched by licensing.

## Meaning of completion

This decision settles the distribution posture and license path. It does not
publish anything, does not scrub anything, and does not make the current DMG
downloadable. Publication remains blocked until the five gates close.

## Recovery

Every step before publication is reversible. Publication is not. If the
redaction pass proves larger than expected, the correct fallback is the engine
cutover under Decision 0050 — removing Ultralytics restores the option of a
binary giveaway with the source kept private, and re-closes this decision's
central premise.
