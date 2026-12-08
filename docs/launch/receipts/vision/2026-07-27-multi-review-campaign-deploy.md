# Multi-review calibration campaign deployment — 2026-07-27

## Evidence boundary

This receipt proves an unlisted multi-review service was deployed, the exact
authorized 30-frame source was loaded, three isolated reviewer seats were
created, and the pristine campaign boundary was verified. It is deployment and
synthetic system evidence only.

It does not prove that three different people used the seats, that any person
understood the task, that any annotation is correct, that reviewers agree, or
that a model or Film Room product cutover is ready.

## Exact source

- Branch: `codex/film-room-multi-review-campaign`
- Candidate revision:
  `8b77b3a4c99f0e2571992150c1c8c61dfb927b79`
- Worker: `apps/vision-review-worker`
- Historical decision:
  `docs/provenance/archive/vision-program-2026-07-25/decisions/0066-multi-review-calibration-campaign.md`
- Current integration authority:
  `decisions/0061-hosted-human-calibration-integration.md`
- Desktop product, Blueprint semantics, naming, and `main`: unchanged

## Cloudflare boundary

- Account: the maintainer's established Cloudflare account
- Authentication: existing Wrangler OAuth session; no credential value was
  read, printed, persisted, or committed
- Worker: `film-room-vision-campaign`
- URL: `https://film-room-vision-campaign.biq.workers.dev`
- Active version:
  `6ad52f79-574e-4add-86ef-318b86bac325` at 100 percent
- D1 database: `film-room-vision-review`
- D1 database ID: `5d76d8e8-b7f6-4f16-80a0-dfa68a111f52`
- Private R2 bucket: `film-room-vision-review`
- Custom domain: none while the product name remains open

The root shell and response declare `noindex`, `nofollow`, `noarchive`,
`no-store`, exact same-origin CSP, frame denial, no referrer, no MIME sniffing,
and disabled camera/microphone/geolocation. The capability itself is a
32-random-byte URL fragment. Browsers move it to a Bearer header; D1 stores
only its SHA-256 hash.

## Exact campaign

- Campaign ID: `campaign-a803e2d628b24863a17fddb5cd477647`
- Dataset manifest SHA-256:
  `7783bfa0c857e0fa7ec73f602c939bc986388127258bb5ee82ad98980c99b255`
- Authorization SHA-256:
  `e3b5fddaac6611317c365c57f7eafc184360be2ff67bef1075411fea40575096`
- Authorization ID: `auth-film-room-remote-calibration-20260726`
- Frames: 30 train-only calibration stills
- Source annotation state: 30 pristine `unreviewed` documents
- Reviewer seats: three distinct unlabeled capabilities
- Private invitation kit:
  `data/vision-review/court-calibration-panel-01/invites.json`
- Private share files: `reviewer-1.txt`, `reviewer-2.txt`, `reviewer-3.txt`,
  and separately labeled `owner-dashboard.txt` in the same gitignored
  directory

The invitation kit is mode `0600` under gitignored `data/`. No raw owner or
reviewer capability appears in this receipt, source history, terminal report,
or Cloudflare D1.

## Verification

Local source and compatibility:

- Worker contract/unit tests: 11 passed;
- canonical annotation server, UI, and source-boundary checks: passed;
- full `npm run vision:v2:check`: passed;
- generated campaign/browser clients: standalone syntax passed;
- Wrangler production bundle dry-run: passed with exact D1, R2, and asset
  bindings; and
- `git diff --check` and tracked secret-pattern scan: clean.

The disposable local control used three synthetic seats and deliberately made
one seat disagree on one frame. It produced:

```text
90 sealed synthetic attempts
90 pairwise comparisons
29 unanimous frames
1 disagreement frame
3 reviewer attempts visible to the separate adjudicator
3 pairwise comparisons visible to the separate adjudicator
```

That probe establishes mechanism behavior only. It is not human agreement or
annotation evidence.

Production verification:

- all 30 uploaded R2 objects were downloaded and matched their pinned source
  SHA-256 values;
- every reviewer capability resolved a distinct 30-frame assignment;
- the first private frame matched
  `5dd246815aa7765eb7f5b7b09ee5f3ca9abb014e39e8d5cb52b98c845ae92fcb`;
- anonymous dataset access returned `401`;
- an owner capability could not access a reviewer dataset;
- owner pre-reveal state exposed no label fields; and
- verification used only read routes that do not mark a reviewer invite
  opened.

The final D1 count was:

```text
campaigns=1
frames=30
reviewer_seats=3
reviewer_drafts=0
reviewer_attempts=0
reviewer_feedback=0
pairwise_comparisons=0
adjudications=0
```

## Honest implementation findings

The first Worker root request briefly returned Cloudflare `1042` during
deployment propagation. Repeated probes after propagation returned `200` for
every shell and asset route, and a live tail showed no Worker exception.

The first D1 campaign import was rejected before any write because remote D1
imports do not accept explicit SQL transaction statements. Counts confirmed
zero rows. The seed generator was corrected to omit those wrappers, a
regression test was added, the exact same private campaign identity was
re-imported successfully, and no replacement capability was manufactured.

The repository-wide npm audit still reports high-severity findings in older
Astro/Storybook development dependencies. The deployed Worker path uses pinned
Wrangler `4.114.0` and its fixed `esbuild 0.28.1`; the unrelated breaking
dependency upgrades remain separate maintenance rather than being silently
folded into this campaign branch.

The global post-commit hook also started a read-only Claude review of the large
implementation commit but exited without producing a result and left a stale
lock. It is not counted as review evidence. The local API/browser controls
above are the synthetic verification boundary.

## Open human gate

The next valid evidence begins only when the operator privately distributes
one link per intended person. Then:

1. each person opens only their assigned seat and works independently;
2. every active seat seals all 30 frames and may submit separate workstation
   feedback;
3. the owner closes the blind gate only after every active seat is complete;
4. the system reveals pairwise agreement after the freeze; and
5. any disagreement is assigned to a separate adjudicator.

Visits, opened invites, saved drafts, synthetic probes, and deployment checks
must not be relabeled as human review completion.

## Rollback

Before human work, revoke/remove the three unstarted seats, delete the campaign
rows and exact `campaigns/<campaign-id>/` R2 prefix, and disable the Worker.
After any human work exists, export the D1 audit/state before removal and
preserve the reviewer-authored records according to the campaign decision.
The prototype Pages project is independent and is not changed by this
deployment.
