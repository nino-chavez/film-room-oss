# Vision multi-review campaign operations

This runbook creates an unlisted, durable Film Room vision-calibration panel
for two to five independent reviewers. It is not the desktop application, a
public media gallery, a model-training job, or a human-evidence claim.

Current authority is
[Decision 0061](../../decisions/0061-hosted-human-calibration-integration.md).
The original campaign Decisions 0061–0066 are preserved under
`docs/provenance/archive/vision-program-2026-07-25/decisions/` as historical
evidence; their old numbering does not govern the current product line.

## Fixed first-campaign boundary

The preparation command accepts only the pristine, remote-transfer-authorized
30-frame workspace:

- manifest:
  `7783bfa0c857e0fa7ec73f602c939bc986388127258bb5ee82ad98980c99b255`;
- authorization:
  `e3b5fddaac6611317c365c57f7eafc184360be2ff67bef1075411fea40575096`;
- scope: train-only human calibration;
- prior attempts imported: zero; and
- excluded: raw videos, the 1,008-frame pool, validation/test frames, model
  weights, product data, and the separate local R2 experiment containing one
  authored attempt.

The operator asserted the event-sharing authority recorded in the exact
authorization document. This runbook preserves that assertion; it is not a
new legal conclusion.

## Resource boundary

The service uses three isolated Cloudflare resources:

- Worker `film-room-vision-campaign`;
- D1 database `film-room-vision-review`; and
- private R2 bucket `film-room-vision-review`.

No custom domain is required while product naming remains open. The
`workers.dev` origin is the exact campaign origin. Search indexing is disabled
at both header and document levels.

Capabilities are 32 random bytes in URL fragments. Fragments do not reach the
Worker or ordinary request logs. Browser code sends the capability in a
Bearer header; D1 stores only its SHA-256 hash. Raw owner/reviewer links belong
only in the gitignored `data/` campaign receipt and the intended private
message to each reviewer.

## Deploy

From the repository root:

```sh
npm test --workspace @film-room/vision-review-worker
npm run check --workspace @film-room/vision-review-worker
npx wrangler d1 migrations apply film-room-vision-review \
  --remote --config apps/vision-review-worker/wrangler.jsonc
npx wrangler deploy --config apps/vision-review-worker/wrangler.jsonc
```

Prepare a campaign only after the final HTTPS Worker origin is known:

```sh
node apps/vision-review-worker/scripts/prepare-campaign.mjs \
  --workspace /absolute/path/to/vision-calibration-v2-remote \
  --output /absolute/path/under/gitignored/data/vision-review/<campaign-id> \
  --base-url https://exact-worker-origin.example
```

The output directory is mode `0700`; its files are mode `0600`:

- `boundary.json`: non-secret exact source identity;
- `seed.sql`: hashes and campaign/frame rows, never raw capabilities;
- `upload-plan.json`: local source paths and private R2 keys; and
- `invites.json`: the raw owner capability, returned once.

Apply the seed and upload only the 30 listed files. Verify each source hash
before upload and each downloaded R2 object hash after upload. Do not batch a
parent directory or wildcard unrelated media.

## Create and share reviewer seats

Open the private owner link from `invites.json`, or create a target number of
unlabeled seats without printing their capabilities:

```sh
node apps/vision-review-worker/scripts/create-reviewer-seats.mjs \
  --invites /absolute/private/path/invites.json \
  --count 3
```

The script stops if the remote seat count and private invitation file disagree.
It writes each returned link to the mode-`0600` file before creating another.
It also writes one `reviewer-N.txt` per seat plus a separately labeled
`owner-dashboard.txt`, all mode `0600`, so the owner can send one complete
instruction/link file without accidentally sharing the owner capability.

1. Create two to five reviewer seats. A display name is optional and is an
   operator convenience, not identity proof.
2. Copy each returned link immediately; the raw capability cannot be recovered
   from D1.
3. Send one link to one intended reviewer. Ask them not to forward it or work
   with another reviewer before the panel closes.
4. If an unstarted link is exposed, revoke or remove it. If a reviewer already
   authored work, rotate the capability for that same seat; do not remove its
   records from the gate.

### Add the remaining reviewer to the current campaign

The current exact campaign has `Reviewer 4` complete and Reviewers 1–3 removed.
After the operator has chosen one genuinely different person, create exactly
one new active seat:

```sh
npm run create:next-reviewer --workspace @film-room/vision-review-worker -- \
  --invites /absolute/repository/data/vision-review/court-calibration-panel-01/invites.json \
  --output /absolute/repository/data/vision-review/court-calibration-panel-01/reviewer-next.txt
```

The command is pinned to the exact campaign, origin, manifest, four-seat
history, and one-complete-active-seat state. It refuses a closed or changed
campaign and refuses to replace `reviewer-next.txt`. After the Worker returns
the only raw capability, the command atomically writes and fsyncs the private
mode-`0600` file before checking the remote postcondition.

On success, the campaign has exactly two active seats: retained complete
`Reviewer 4` and invited `Reviewer 5`. The historical `invites.json` recovery
kit is not rewritten because it cannot reconstruct the lost completed-seat
capability. Send only `reviewer-next.txt` to the intended person.

If the postcondition check fails after creation, the command reports that the
invite is already saved. Do not rerun it. Reconcile the saved file and seat in
the owner dashboard so a concurrent or partial result cannot manufacture an
extra active reviewer.

Verify the deployed campaign without marking invitations opened or authoring
drafts/attempts:

```sh
node apps/vision-review-worker/scripts/verify-remote-campaign.mjs \
  --invites /absolute/private/path/invites.json \
  --uploads /absolute/private/path/upload-plan.json
```

Reviewers see only their own progress, drafts, attempts, and qualitative
feedback. The pre-reveal owner dashboard exposes progress counts and invite
state, never label payloads.

## Close and adjudicate

The owner can close the blind gate only after at least two active seats have
sealed all 30 frames. Closing:

- freezes reviewer submissions;
- computes every reviewer pair for every frame under `frv-iaa/2`;
- reveals aggregate pairwise agreement and the disagreement-frame queue; and
- leaves every disagreement unresolved.

If disagreements exist, create one separate adjudicator invite. The
adjudicator can inspect every independent attempt sequentially, author a new
canonical attempt, and cannot replace a sealed adjudication. Reviewer or owner
capabilities cannot call adjudication routes.

## Export and promote completed results

The first campaign can move into the local v2 calibration workspace only after
the blind gate is terminal:

- exactly two active reviewer seats are `complete`;
- the campaign is `closed` with no disagreements, or `adjudicated` with one
  sealed adjudication for every disagreement;
- all 30 pairwise comparisons still match the sealed attempts; and
- no reviewer or adjudicator draft remains.

The v1 promotion contract deliberately accepts two reviewers only. The hosted
service can compare up to five reviewers, but the local v2 document holds one
primary attempt and one verification attempt per round. Collapsing a larger
panel into that shape would discard evidence.

Export the terminal D1 rows into a new private directory:

```sh
npm run export:results --workspace @film-room/vision-review-worker -- \
  --output /absolute/repository/data/vision-review/court-calibration-panel-01/results-export-v1
```

The exporter is read-only. It runs the same allowlisted D1 query twice and
requires byte-equivalent normalized results. It excludes capability hashes,
raw invite links, R2 keys, rate windows, and unrelated database state. It then
writes two no-overwrite files:

- `campaign-results-v1.json`: the terminal campaign rows and parsed label
  payloads; and
- `export-receipt.json`: hashes binding that file to the exact campaign,
  D1 database, manifest, authorization, and policies.

Both files are mode `0600` inside a mode-`0700` directory. If the campaign is
still open, a reviewer is incomplete, a comparison changed, or adjudication is
unfinished, the command writes nothing.

Promote the verified export into a new gitignored workspace:

```sh
python3 pipeline/vision/promote_hosted_calibration_v2.py \
  --export-dir /absolute/repository/data/vision-review/court-calibration-panel-01/results-export-v1 \
  --source-workspace /absolute/repository/data/vision-calibration-v2-remote \
  --output-root /absolute/repository/data/vision-calibration-v2-promoted
```

Promotion revalidates the export, every source image, the pristine 30-frame
manifest, all attempt payloads, and every comparison with the canonical Python
validator. It copies the source into a new private tree and writes local v2
histories there. It never edits the pristine source. The output root must not
exist, and rerunning the command cannot replace it.

The output includes machine-computed calibration evidence and
`evidence/hosted-campaign-promotion-v1.json`. Both retain
`human_reviewed: false` and `production_cutover_eligible: false`. The records
show that human-label payloads exist. They do not prove reviewer identity,
operator approval, model readiness, or production cutover.

## Evidence interpretation

A successful deployment proves transport and bounded system behavior. A
synthetic probe proves only the mechanism it exercised. Human calibration
evidence requires:

- distinct people using distinct seats;
- all active seats sealing the assigned frames;
- the frozen gate closing after completion;
- computed agreement and separately authored adjudication where needed; and
- qualitative feedback explicitly labeled reviewer-authored.

Neither a URL visit, an opened invite, a saved draft, a synthetic attempt, nor
an agent browser run is a human outcome.

The export and promotion receipts preserve completed hosted records. They do
not replace the operator's judgment that the calibration is acceptable for the
next data or training decision.

## Recovery and rollback

- Lost unstarted reviewer link: revoke/remove the seat and create another.
- Lost authored reviewer link: rotate that seat's capability.
- Stale draft error: reload the frame; never overwrite a newer revision.
- Missing R2 object: stop the campaign, verify the source hash, re-upload only
  the pinned key, and record the repair.
- Lost pristine first-campaign invitation kit: run the exact-campaign recovery
  command below only for Worker `film-room-vision-campaign` at
  `https://film-room-vision-campaign.biq.workers.dev`, D1
  `film-room-vision-review`
  (`5d76d8e8-b7f6-4f16-80a0-dfa68a111f52`), and campaign
  `campaign-a803e2d628b24863a17fddb5cd477647`. The output directory must not
  exist on the first run:

  ```sh
  npm run recover:invites --workspace @film-room/vision-review-worker -- \
    --output /absolute/repository/data/vision-review/court-calibration-panel-01
  ```

  The command fails closed unless the campaign is still open, all three seats
  are invited and unopened, and no draft, attempt, feedback, comparison, or
  adjudication exists. Before remote mutation, it fsync-persists the owner link,
  all three reviewer links, and hash-only `recovery-apply.sql` in the private
  output directory; each file is mode `0600`. It never prints a raw URL.

  Recovery applies the hash-only SQL with Wrangler's remote D1 `--file` import.
  The import is all-or-original on failure and is safe to retry. If the process
  is interrupted, reconcile the same saved tokens and SQL instead of generating
  replacements:

  ```sh
  npm run recover:invites --workspace @film-room/vision-review-worker -- \
    --output /absolute/repository/data/vision-review/court-calibration-panel-01 \
    --resume true
  ```

  Completion requires non-authoring reviewer GET checks through `/api/dataset`;
  these checks leave every reviewer seat `invited` and unopened. Authentication
  may increment operational rate-limit rows, but it does not create a draft,
  attempt, feedback record, comparison, or adjudication. The old capabilities
  become invalid because their D1 hashes are replaced, while seat identities
  and authored tables are unchanged. This is not a general owner-reset surface.
- Compromised owner link after a campaign is opened or authored: stop and use a
  separately reviewed administrative procedure. The pristine recovery command
  deliberately rejects that state.
- Full rollback: export the D1 audit/state if it contains human work, disable
  the Worker, then delete R2/D1 only after preserving any required records.
