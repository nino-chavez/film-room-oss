import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtemp, readFile, rm, stat } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

import { compareAttempts } from '../src/core.mjs';
import {
  IAA_POLICY_SHA256,
  ONTOLOGY_SHA256,
  RECEIPT_FILENAME,
  RESULTS_FILENAME,
  canonicalJson,
  normalizeSnapshot,
  resultsSql,
  writeResultsBundle,
} from '../scripts/export-campaign-results.mjs';
import {
  AUTHORIZATION_SHA256,
  CAMPAIGN_ID,
  MANIFEST_SHA256,
} from '../scripts/recover-campaign-invites.mjs';

const AT = '2026-08-10T02:00:00.000Z';
const LEFT = 'seat-reviewer-a';
const RIGHT = 'seat-reviewer-b';
const REMOVED = 'seat-reviewer-removed';
const APP_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const REPOSITORY_ROOT = path.resolve(APP_ROOT, '..', '..');

test('D1 query is select-only and excludes capability and object-store fields', () => {
  const query = resultsSql();
  assert.doesNotMatch(query, /\b(INSERT|UPDATE|DELETE|REPLACE|DROP|ALTER)\b/i);
  assert.doesNotMatch(query, /capability_hash|owner_capabilities|rate_windows|r2_key/);
  assert.match(query, /COUNT\(\*\) FROM reviewer_drafts/);
  assert.match(query, /COUNT\(\*\) FROM adjudicator_drafts/);
});

function payload(sceneState = 'active-play') {
  return {
    objects: [],
    scene_state: sceneState,
    ball_state: 'absent',
    pose_labels: [],
    non_targets: [],
    ignore_regions: [],
    attestation: {
      policy_version: 'frv-ontology/2',
      checked_all_people: true,
      checked_small_background_people: true,
      checked_ball_and_lookalikes: true,
      checked_pose_targets: true,
      checked_ignore_regions: true,
    },
  };
}

function fixture({ disagreement = false, resolved = true } = {}) {
  const frames = Array.from({ length: 30 }, (_, index) => ({
    campaign_id: CAMPAIGN_ID,
    ordinal: index + 1,
    frame_id: `frv-${(index + 1).toString(16).padStart(20, '0')}`,
    split: 'train',
    event_alias: `event-train-${(index % 3) + 1}`.replace(/-(\d)$/, '-0$1'),
    clip_id: `clip-${index + 1}`,
    phase: index < 10 ? 'apex' : index < 20 ? 'play-end' : 'post',
    time_s: index + 0.5,
    width: 720,
    height: 1280,
    frame_sha256: (index + 1).toString(16).padStart(64, '0'),
    blind_iaa_required: 1,
  }));
  const seats = [
    {
      id: LEFT,
      campaign_id: CAMPAIGN_ID,
      label: 'Reviewer A',
      status: 'complete',
      created_at: AT,
      opened_at: AT,
      completed_at: AT,
      revoked_at: null,
      removed_at: null,
    },
    {
      id: RIGHT,
      campaign_id: CAMPAIGN_ID,
      label: 'Reviewer B',
      status: 'complete',
      created_at: AT,
      opened_at: AT,
      completed_at: AT,
      revoked_at: null,
      removed_at: null,
    },
    {
      id: REMOVED,
      campaign_id: CAMPAIGN_ID,
      label: 'Reviewer removed',
      status: 'removed',
      created_at: AT,
      opened_at: null,
      completed_at: null,
      revoked_at: null,
      removed_at: AT,
    },
  ];
  const attempts = [];
  const comparisons = [];
  for (const frame of frames) {
    const left = payload();
    const differs = disagreement && frame.ordinal === 1;
    const right = payload(differs ? 'post-play' : 'active-play');
    attempts.push(
      {
        id: `attempt-left-${frame.ordinal}`,
        campaign_id: CAMPAIGN_ID,
        seat_id: LEFT,
        frame_id: frame.frame_id,
        payload_json: JSON.stringify(left),
        frame_sha256: frame.frame_sha256,
        sealed_at: AT,
      },
      {
        id: `attempt-right-${frame.ordinal}`,
        campaign_id: CAMPAIGN_ID,
        seat_id: RIGHT,
        frame_id: frame.frame_id,
        payload_json: JSON.stringify(right),
        frame_sha256: frame.frame_sha256,
        sealed_at: AT,
      },
    );
    const comparison = compareAttempts(left, right, frame);
    comparisons.push({
      id: `comparison-${frame.ordinal}`,
      campaign_id: CAMPAIGN_ID,
      frame_id: frame.frame_id,
      left_seat_id: LEFT,
      right_seat_id: RIGHT,
      agreement: comparison.agreement ? 1 : 0,
      details_json: JSON.stringify(comparison.details),
      computed_at: AT,
    });
  }
  const hasAdjudication = disagreement && resolved;
  return [
    { results: [{
      id: CAMPAIGN_ID,
      slug: 'court-calibration-panel-01',
      name: 'Court calibration panel 01',
      dataset_id: 'film-room-owned-court-pilot-v2',
      dataset_manifest_sha256: MANIFEST_SHA256,
      authorization_id: 'auth-owned-court-calibration-v2',
      authorization_sha256: AUTHORIZATION_SHA256,
      ontology_sha256: ONTOLOGY_SHA256,
      iaa_policy_sha256: IAA_POLICY_SHA256,
      policy_id: 'frv-ontology/2',
      frame_count: 30,
      status: hasAdjudication ? 'adjudicated' : 'closed',
      created_at: AT,
      closed_at: AT,
      adjudicated_at: hasAdjudication ? AT : null,
    }] },
    { results: frames },
    { results: seats },
    { results: [{ reviewer_drafts: 0, adjudicator_drafts: 0 }] },
    { results: attempts },
    { results: [] },
    { results: comparisons },
    { results: hasAdjudication ? [{
      id: 'adjudicator-one',
      campaign_id: CAMPAIGN_ID,
      label: 'Independent adjudicator',
      status: 'complete',
      created_at: AT,
      opened_at: AT,
      completed_at: AT,
      revoked_at: null,
    }] : [] },
    { results: hasAdjudication ? [{
      id: 'adjudication-one',
      campaign_id: CAMPAIGN_ID,
      adjudicator_id: 'adjudicator-one',
      frame_id: frames[0].frame_id,
      payload_json: JSON.stringify(payload()),
      frame_sha256: frames[0].frame_sha256,
      sealed_at: AT,
    }] : [] },
    { results: [] },
  ];
}

test('terminal all-agreement and adjudicated snapshots normalize deterministically', () => {
  const agreed = normalizeSnapshot(fixture());
  assert.equal(agreed.campaign.status, 'closed');
  assert.equal(agreed.frames.length, 30);
  assert.equal(agreed.reviewer_attempts.length, 60);
  assert.equal(agreed.pairwise_comparisons.every(item => item.agreement), true);
  assert.equal(canonicalJson(agreed), canonicalJson(normalizeSnapshot(fixture())));

  const adjudicated = normalizeSnapshot(fixture({ disagreement: true }));
  assert.equal(adjudicated.campaign.status, 'adjudicated');
  assert.equal(adjudicated.adjudications.length, 1);
  assert.equal(adjudicated.pairwise_comparisons.filter(item => !item.agreement).length, 1);
});

test('export refuses unresolved, inconsistent, or over-wide reviewer state', () => {
  assert.throws(
    () => normalizeSnapshot(fixture({ disagreement: true, resolved: false })),
    /every disagreement must be complete/,
  );

  const tampered = fixture();
  tampered[6].results[0].details_json = JSON.stringify({ tampered: true });
  assert.throws(
    () => normalizeSnapshot(tampered),
    /stored comparison does not match/,
  );

  const residualDraft = fixture();
  residualDraft[3].results[0].reviewer_drafts = 1;
  assert.throws(() => normalizeSnapshot(residualDraft), /residual reviewer/);

  const thirdActive = fixture();
  thirdActive[2].results[2].status = 'complete';
  thirdActive[2].results[2].opened_at = AT;
  thirdActive[2].results[2].completed_at = AT;
  thirdActive[2].results[2].removed_at = null;
  assert.throws(() => normalizeSnapshot(thirdActive), /exactly two completed/);

  const inactiveAuthored = fixture();
  inactiveAuthored[4].results[0].seat_id = REMOVED;
  assert.throws(() => normalizeSnapshot(inactiveAuthored), /active assignment/);
});

test('private results bundle is exclusive, mode-restricted, and receipt-bound', async () => {
  const root = await mkdtemp(path.join(os.tmpdir(), 'film-room-results-export-'));
  const output = path.join(root, 'results-export-v1');
  try {
    const snapshot = normalizeSnapshot(fixture());
    const receipt = await writeResultsBundle(
      output,
      [snapshot, normalizeSnapshot(fixture())],
      AT,
    );
    assert.equal(receipt.raw_capabilities_included, false);
    assert.equal(receipt.human_calibration_approved, false);
    assert.equal(receipt.production_cutover_eligible, false);
    assert.equal((await stat(output)).mode & 0o777, 0o700);
    assert.equal((await stat(path.join(output, RESULTS_FILENAME))).mode & 0o777, 0o600);
    assert.equal((await stat(path.join(output, RECEIPT_FILENAME))).mode & 0o777, 0o600);
    const results = JSON.parse(await readFile(path.join(output, RESULTS_FILENAME), 'utf8'));
    assert.equal(results.snapshot_sha256, receipt.snapshot_sha256);
    const python = spawnSync('python3', ['-c', `
import pathlib, sys
root = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(root / "pipeline" / "vision"))
from promote_hosted_calibration_v2 import load_export
load_export(pathlib.Path(sys.argv[2]))
`, REPOSITORY_ROOT, output], { encoding: 'utf8' });
    assert.equal(python.status, 0, python.stderr);
    await assert.rejects(
      () => writeResultsBundle(output, [snapshot, normalizeSnapshot(fixture())], AT),
      /EEXIST/,
    );
    assert.equal(JSON.parse(
      await readFile(path.join(output, RECEIPT_FILENAME), 'utf8'),
    ).snapshot_sha256, receipt.snapshot_sha256);
  } finally {
    await rm(root, { recursive: true, force: true });
  }
});

test('bundle writer cannot self-attest two identical reads', async () => {
  const root = await mkdtemp(path.join(os.tmpdir(), 'film-room-results-mismatch-'));
  const output = path.join(root, 'results-export-v1');
  try {
    const first = normalizeSnapshot(fixture());
    const second = normalizeSnapshot(fixture());
    second.campaign.name = 'changed between reads';
    await assert.rejects(
      () => writeResultsBundle(output, [first, second], AT),
      /two consecutive D1 result reads differ/,
    );
    await assert.rejects(() => stat(output), /ENOENT/);
  } finally {
    await rm(root, { recursive: true, force: true });
  }
});
