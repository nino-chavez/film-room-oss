#!/usr/bin/env node

import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import process from 'node:process';

const [invitesPath, originText] = process.argv.slice(2);
if (!invitesPath || !originText) {
  console.error('usage: probe-local-campaign.mjs <private-invites.json> <http-origin>');
  process.exit(2);
}
const origin = new URL(originText).origin;
const invitations = JSON.parse(await readFile(invitesPath, 'utf8'));
const ownerToken = new URL(invitations.owner_url).hash.slice('#token='.length);

function authorization(token) {
  return { Authorization: `Bearer ${token}` };
}

async function api(token, path, { method = 'GET', body } = {}, expected = 200) {
  const headers = authorization(token);
  if (body !== undefined) {
    headers['Content-Type'] = 'application/json';
    headers.Origin = origin;
  }
  const response = await fetch(`${origin}${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const payload = await response.json().catch(() => ({}));
  if (response.status !== expected) {
    throw new Error(
      `${method} ${path}: expected ${expected}, got ${response.status}: ${payload.error}`,
    );
  }
  return payload;
}

function tokenFromInvite(url) {
  return new URL(url).hash.slice('#token='.length);
}

const ownerStart = await api(ownerToken, '/api/owner/campaign');
if (ownerStart.frame_count !== 30 || ownerStart.active_seats !== 0 || ownerStart.gate.ready) {
  throw new Error('owner campaign did not start at the expected empty 30-frame boundary');
}
await api(ownerToken, '/api/dataset', {}, 403);

const createdA = await api(ownerToken, '/api/owner/seats', {
  method: 'POST',
  body: { display_name: 'Synthetic local probe A' },
}, 201);
const createdB = await api(ownerToken, '/api/owner/seats', {
  method: 'POST',
  body: { display_name: 'Synthetic local probe B' },
}, 201);
const createdC = await api(ownerToken, '/api/owner/seats', {
  method: 'POST',
  body: { display_name: 'Synthetic local probe C' },
}, 201);
const reviewerA = tokenFromInvite(createdA.invite_url);
const reviewerB = tokenFromInvite(createdB.invite_url);
const reviewerC = tokenFromInvite(createdC.invite_url);
if (
  !reviewerA ||
  !reviewerB ||
  !reviewerC ||
  new Set([reviewerA, reviewerB, reviewerC]).size !== 3
) {
  throw new Error('reviewer capabilities are not distinct');
}
const sessionA = await api(reviewerA, '/api/session');
const sessionB = await api(reviewerB, '/api/session');
const sessionC = await api(reviewerC, '/api/session');
if (
  new Set([sessionA.seat.id, sessionB.seat.id, sessionC.seat.id]).size !== 3 ||
  sessionA.role !== 'reviewer'
) {
  throw new Error('reviewer sessions are not isolated');
}
await api(reviewerA, '/api/owner/campaign', {}, 403);

const datasetA = await api(reviewerA, '/api/dataset');
const datasetB = await api(reviewerB, '/api/dataset');
const datasetC = await api(reviewerC, '/api/dataset');
if (
  datasetA.frames.length !== 30 ||
  datasetB.frames.length !== 30 ||
  datasetC.frames.length !== 30 ||
  JSON.stringify(datasetA).includes(sessionB.seat.id)
) {
  throw new Error('reviewer dataset leaked another seat or lost frames');
}
const firstFrame = datasetA.frames[0];
const frameResponse = await fetch(`${origin}${firstFrame.image_url}`, {
  headers: authorization(reviewerA),
});
if (!frameResponse.ok || frameResponse.headers.get('Content-Type') !== 'image/jpeg') {
  throw new Error('reviewer could not read the private authorized frame');
}
const frameBytes = new Uint8Array(await frameResponse.arrayBuffer());
const frameHash = createHash('sha256').update(frameBytes).digest('hex');
if (frameHash !== '5dd246815aa7765eb7f5b7b09ee5f3ca9abb014e39e8d5cb52b98c845ae92fcb') {
  throw new Error(`private frame hash mismatch: ${frameHash}`);
}
await api(ownerToken, firstFrame.image_url, {}, 403);

const incompleteDraft = {
  objects: [],
  scene_state: null,
  ball_state: null,
  pose_labels: [],
  non_targets: [],
  ignore_regions: [],
  attestation: {
    policy_version: 'frv-ontology/2',
    checked_all_people: false,
    checked_small_background_people: false,
    checked_ball_and_lookalikes: false,
    checked_pose_targets: false,
    checked_ignore_regions: false,
  },
};
const savedDraft = await api(reviewerA, `/api/draft/${firstFrame.frame_id}`, {
  method: 'PUT',
  body: { revision: 0, draft: incompleteDraft },
});
if (savedDraft.revision !== 1) throw new Error('draft revision did not advance');
const resumedA = await api(reviewerA, `/api/annotation/${firstFrame.frame_id}`);
const untouchedB = await api(reviewerB, `/api/annotation/${firstFrame.frame_id}`);
if (!resumedA.draft || untouchedB.draft !== null) {
  throw new Error('draft did not resume only within the originating seat');
}
await api(reviewerA, `/api/draft/${firstFrame.frame_id}`, {
  method: 'PUT',
  body: { revision: 0, draft: incompleteDraft },
}, 409);

const sealedAttempt = {
  ...incompleteDraft,
  scene_state: 'active-play',
  ball_state: 'absent',
  attestation: {
    policy_version: 'frv-ontology/2',
    checked_all_people: true,
    checked_small_background_people: true,
    checked_ball_and_lookalikes: true,
    checked_pose_targets: true,
    checked_ignore_regions: true,
  },
};
const dissentingAttempt = {
  ...sealedAttempt,
  scene_state: 'uncertain',
};

async function sealEveryFrame(token, dataset, firstRevision = 0, attemptAt = () => sealedAttempt) {
  for (let index = 0; index < dataset.frames.length; index += 1) {
    const frame = dataset.frames[index];
    const revision = index === 0 ? firstRevision : 0;
    const attempt = attemptAt(index);
    const saved = await api(token, `/api/draft/${frame.frame_id}`, {
      method: 'PUT',
      body: { revision, draft: attempt },
    });
    await api(token, `/api/attempt/${frame.frame_id}`, {
      method: 'PUT',
      body: { revision: saved.revision, attempt },
    });
  }
}

await sealEveryFrame(reviewerA, datasetA, 1);
const ownerMid = await api(ownerToken, '/api/owner/campaign');
if (
  ownerMid.gate.ready ||
  ownerMid.sealed_assignments !== 30 ||
  JSON.stringify(ownerMid).match(/scene_state|ball_state|objects|pose_labels/)
) {
  throw new Error('pre-reveal owner response leaked labels or opened the gate early');
}
await sealEveryFrame(reviewerB, datasetB);
await sealEveryFrame(
  reviewerC,
  datasetC,
  0,
  index => index === 0 ? dissentingAttempt : sealedAttempt,
);
await api(reviewerA, '/api/feedback', {
  method: 'PUT',
  body: {
    rating: 4,
    confusing_text: 'Synthetic local integration probe only',
    improvement_text: 'No human UX conclusion',
  },
});
const ownerReady = await api(ownerToken, '/api/owner/campaign');
if (!ownerReady.gate.ready || ownerReady.sealed_assignments !== 90) {
  throw new Error('blind gate did not become ready after every active seat completed');
}
const closed = await api(ownerToken, '/api/owner/close', {
  method: 'POST',
  body: {},
});
if (
  closed.status !== 'closed' ||
  closed.results.pair_count !== 90 ||
  closed.results.agreement_pairs !== 88 ||
  closed.results.disagreement_frames !== 1 ||
  closed.results.unanimous_frames !== 29
) {
  throw new Error('closed comparison results do not match the synthetic control');
}
const adjudicatorInvite = await api(ownerToken, '/api/owner/adjudicator', {
  method: 'POST',
  body: {},
}, 201);
const adjudicator = tokenFromInvite(adjudicatorInvite.invite_url);
const adjudicatorSession = await api(adjudicator, '/api/session');
const adjudicatorDataset = await api(adjudicator, '/api/dataset');
const disagreementFrame = adjudicatorDataset.frames[0];
const adjudicatorAnnotation = await api(
  adjudicator,
  `/api/annotation/${disagreementFrame.frame_id}`,
);
if (
  adjudicatorSession.role !== 'adjudicator' ||
  adjudicatorDataset.frames.length !== 1 ||
  adjudicatorAnnotation.attempts.length !== 3 ||
  adjudicatorAnnotation.comparisons.length !== 3 ||
  adjudicatorAnnotation.comparisons.some(item => item.attempt_ids.length !== 2)
) {
  throw new Error('multi-review disagreement was not exposed to the separate adjudicator');
}
await api(reviewerA, `/api/attempt/${firstFrame.frame_id}`, {
  method: 'PUT',
  body: { revision: 0, attempt: sealedAttempt },
}, 409);

console.log(JSON.stringify({
  campaign_id: invitations.campaign_id,
  boundary: 'synthetic-local-only',
  distinct_reviewer_seats: 3,
  resumable_isolated_draft: true,
  private_frame_sha256: frameHash,
  sealed_attempts: 90,
  pre_reveal_label_leak: false,
  pairwise_comparisons: closed.results.pair_count,
  unanimous_frames: closed.results.unanimous_frames,
  disagreement_frames: closed.results.disagreement_frames,
  adjudicator_attempts_visible: adjudicatorAnnotation.attempts.length,
  adjudicator_pairwise_comparisons_visible: adjudicatorAnnotation.comparisons.length,
}, null, 2));
