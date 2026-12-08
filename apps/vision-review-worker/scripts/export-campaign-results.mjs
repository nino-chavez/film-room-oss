#!/usr/bin/env node

import { createHash } from 'node:crypto';
import { chmod, mkdir, rm } from 'node:fs/promises';
import path from 'node:path';
import process from 'node:process';
import { fileURLToPath } from 'node:url';

import { compareAttempts, validateAttempt } from '../src/core.mjs';
import {
  AUTHORIZATION_SHA256,
  CAMPAIGN_ID,
  DATABASE_ID,
  DATABASE_NAME,
  MANIFEST_SHA256,
  validateConfig,
  validateWranglerVersion,
  wranglerSql,
  writePrivateAtomicExclusive,
} from './recover-campaign-invites.mjs';

export const ONTOLOGY_SHA256 =
  '980f30046964b1fe1d41d0be0d6da17c577797172e44d1e2e6bd174ab7f28ed1';
export const IAA_POLICY_SHA256 =
  '2b6ef7f5f40245fd77cf4bae82a182e9287f91435e3b89e610e2537572daa783';
export const RESULTS_FILENAME = 'campaign-results-v1.json';
export const RECEIPT_FILENAME = 'export-receipt.json';
const FRAME_COUNT = 30;
const ACTIVE_REVIEWER_STATES = new Set(['invited', 'opened', 'complete']);
const HASH_PATTERN = /^[a-f0-9]{64}$/;

function usage(message) {
  if (message) console.error(message);
  console.error(
    'usage: export-campaign-results.mjs --output <private-data/vision-review/court-calibration-panel-01/results-export-v1> [--wrangler <executable>]',
  );
  process.exit(2);
}

export function argumentsFrom(argv) {
  const values = {};
  for (let index = 0; index < argv.length; index += 2) {
    const name = argv[index];
    const value = argv[index + 1];
    if (!name?.startsWith('--') || value === undefined) {
      throw new Error('arguments must be name/value pairs');
    }
    values[name.slice(2)] = value;
  }
  const extras = Object.keys(values).filter(name => !['output', 'wrangler'].includes(name));
  if (extras.length) throw new Error(`unsupported arguments: ${extras.join(', ')}`);
  if (!values.output) throw new Error('--output is required');
  const output = path.resolve(values.output);
  const panel = path.dirname(output);
  const review = path.dirname(panel);
  if (
    path.basename(output) !== 'results-export-v1' ||
    path.basename(panel) !== 'court-calibration-panel-01' ||
    path.basename(review) !== 'vision-review' ||
    path.basename(path.dirname(review)) !== 'data'
  ) {
    throw new Error(
      '--output must be an exact data/vision-review/court-calibration-panel-01/results-export-v1 path',
    );
  }
  const scriptDirectory = path.dirname(fileURLToPath(import.meta.url));
  return {
    output,
    config: path.resolve(path.join(scriptDirectory, '..', 'wrangler.jsonc')),
    wrangler: values.wrangler || 'wrangler',
  };
}

function sql(value) {
  return `'${String(value).replaceAll("'", "''")}'`;
}

export function resultsSql() {
  const campaign = sql(CAMPAIGN_ID);
  return `
SELECT id, slug, name, dataset_id, dataset_manifest_sha256,
       authorization_id, authorization_sha256, ontology_sha256,
       iaa_policy_sha256, policy_id, frame_count, status, created_at,
       closed_at, adjudicated_at
FROM campaigns WHERE id = ${campaign};
SELECT campaign_id, ordinal, frame_id, split, event_alias, clip_id, phase,
       time_s, width, height, frame_sha256, blind_iaa_required
FROM campaign_frames WHERE campaign_id = ${campaign} ORDER BY ordinal;
SELECT id, campaign_id, label, status, created_at, opened_at, completed_at,
       revoked_at, removed_at
FROM reviewer_seats WHERE campaign_id = ${campaign} ORDER BY created_at, label;
SELECT
  (SELECT COUNT(*) FROM reviewer_drafts WHERE campaign_id = ${campaign})
    AS reviewer_drafts,
  (SELECT COUNT(*) FROM adjudicator_drafts WHERE campaign_id = ${campaign})
    AS adjudicator_drafts;
SELECT id, campaign_id, seat_id, frame_id, payload_json, frame_sha256, sealed_at
FROM reviewer_attempts WHERE campaign_id = ${campaign} ORDER BY frame_id, seat_id;
SELECT id, campaign_id, seat_id, rating, confusing_text, improvement_text, created_at
FROM reviewer_feedback WHERE campaign_id = ${campaign} ORDER BY seat_id;
SELECT id, campaign_id, frame_id, left_seat_id, right_seat_id, agreement,
       details_json, computed_at
FROM pairwise_comparisons WHERE campaign_id = ${campaign} ORDER BY frame_id, id;
SELECT id, campaign_id, label, status, created_at, opened_at, completed_at, revoked_at
FROM adjudicator_seats WHERE campaign_id = ${campaign} ORDER BY created_at, id;
SELECT id, campaign_id, adjudicator_id, frame_id, payload_json, frame_sha256, sealed_at
FROM adjudications WHERE campaign_id = ${campaign} ORDER BY frame_id;
SELECT id, campaign_id, actor_scope, actor_id, event, details_json, created_at
FROM campaign_audit WHERE campaign_id = ${campaign} ORDER BY created_at, id;
`;
}

function exactObject(value, fields, name) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) {
    throw new Error(`${name} must be an object`);
  }
  const actual = Object.keys(value).sort();
  const expected = [...fields].sort();
  if (JSON.stringify(actual) !== JSON.stringify(expected)) {
    throw new Error(`${name} fields differ from the export allowlist`);
  }
  return value;
}

function rows(result, index, name) {
  const value = result[index]?.results;
  if (!Array.isArray(value)) throw new Error(`${name} result set is missing`);
  return value;
}

function parseJson(value, name) {
  if (typeof value !== 'string') throw new Error(`${name} must be JSON text`);
  try {
    return JSON.parse(value);
  } catch {
    throw new Error(`${name} is not valid JSON`);
  }
}

function requireString(value, name) {
  if (typeof value !== 'string' || !value.trim()) {
    throw new Error(`${name} must be a non-empty string`);
  }
  return value;
}

function requireTimestamp(value, name, { nullable = false } = {}) {
  if (nullable && value === null) return value;
  requireString(value, name);
  if (!Number.isFinite(Date.parse(value))) throw new Error(`${name} is not a timestamp`);
  return value;
}

function rejectRawCapabilities(value, name = 'export') {
  if (typeof value === 'string') {
    if (value.includes('#token=') || /\bBearer\s+[A-Za-z0-9_-]{20,}/.test(value)) {
      throw new Error(`${name} contains a raw capability`);
    }
    return;
  }
  if (Array.isArray(value)) {
    value.forEach((item, index) => rejectRawCapabilities(item, `${name}[${index}]`));
    return;
  }
  if (!value || typeof value !== 'object') return;
  for (const [key, item] of Object.entries(value)) {
    if (
      ['token', 'invite_url', 'owner_url', 'reviewer_url', 'reviewer_urls'].includes(key) &&
      item !== null && item !== false
    ) {
      throw new Error(`${name}.${key} may not contain capability material`);
    }
    rejectRawCapabilities(item, `${name}.${key}`);
  }
}

function sortBy(items, fields) {
  return [...items].sort((left, right) => {
    for (const field of fields) {
      const result = String(left[field] ?? '').localeCompare(String(right[field] ?? ''));
      if (result) return result;
    }
    return 0;
  });
}

function normalizeRow(row, fields, name) {
  exactObject(row, new Set(fields), name);
  return Object.fromEntries(fields.map(field => [field, row[field]]));
}

export function canonicalJson(value) {
  const sort = item => {
    if (Array.isArray(item)) return item.map(sort);
    if (!item || typeof item !== 'object') return item;
    return Object.fromEntries(
      Object.keys(item).sort().map(key => [key, sort(item[key])]),
    );
  };
  return JSON.stringify(sort(value));
}

function sha256(value) {
  return createHash('sha256').update(value).digest('hex');
}

export function normalizeSnapshot(result) {
  if (!Array.isArray(result) || result.length !== 10) {
    throw new Error('D1 export must return exactly ten allowlisted result sets');
  }
  const campaignRows = rows(result, 0, 'campaign');
  if (campaignRows.length !== 1) throw new Error('campaign result must contain one row');
  const campaignFields = [
    'id', 'slug', 'name', 'dataset_id', 'dataset_manifest_sha256',
    'authorization_id', 'authorization_sha256', 'ontology_sha256',
    'iaa_policy_sha256', 'policy_id', 'frame_count', 'status', 'created_at',
    'closed_at', 'adjudicated_at',
  ];
  const frameFields = [
    'campaign_id', 'ordinal', 'frame_id', 'split', 'event_alias', 'clip_id',
    'phase', 'time_s', 'width', 'height', 'frame_sha256', 'blind_iaa_required',
  ];
  const seatFields = [
    'id', 'campaign_id', 'label', 'status', 'created_at', 'opened_at',
    'completed_at', 'revoked_at', 'removed_at',
  ];
  const attemptFields = [
    'id', 'campaign_id', 'seat_id', 'frame_id', 'payload_json',
    'frame_sha256', 'sealed_at',
  ];
  const feedbackFields = [
    'id', 'campaign_id', 'seat_id', 'rating', 'confusing_text',
    'improvement_text', 'created_at',
  ];
  const comparisonFields = [
    'id', 'campaign_id', 'frame_id', 'left_seat_id', 'right_seat_id',
    'agreement', 'details_json', 'computed_at',
  ];
  const adjudicatorFields = [
    'id', 'campaign_id', 'label', 'status', 'created_at', 'opened_at',
    'completed_at', 'revoked_at',
  ];
  const adjudicationFields = [
    'id', 'campaign_id', 'adjudicator_id', 'frame_id', 'payload_json',
    'frame_sha256', 'sealed_at',
  ];
  const auditFields = [
    'id', 'campaign_id', 'actor_scope', 'actor_id', 'event', 'details_json',
    'created_at',
  ];

  const campaign = normalizeRow(campaignRows[0], campaignFields, 'campaign');
  const frames = rows(result, 1, 'frames').map((row, index) => {
    const item = normalizeRow(row, frameFields, `frame ${index}`);
    return {
      ...item,
      ordinal: Number(item.ordinal),
      time_s: Number(item.time_s),
      width: Number(item.width),
      height: Number(item.height),
      blind_iaa_required: Boolean(Number(item.blind_iaa_required)),
    };
  });
  const reviewerSeats = rows(result, 2, 'reviewer seats').map((row, index) =>
    normalizeRow(row, seatFields, `reviewer seat ${index}`));
  const draftRows = rows(result, 3, 'draft counts');
  if (draftRows.length !== 1) throw new Error('draft counts must contain one row');
  exactObject(draftRows[0], new Set(['reviewer_drafts', 'adjudicator_drafts']), 'draft counts');
  const draftCounts = {
    reviewer: Number(draftRows[0].reviewer_drafts),
    adjudicator: Number(draftRows[0].adjudicator_drafts),
  };
  const reviewerAttempts = rows(result, 4, 'reviewer attempts').map((row, index) => {
    const item = normalizeRow(row, attemptFields, `reviewer attempt ${index}`);
    const { payload_json: payloadJson, ...kept } = item;
    return { ...kept, payload: parseJson(payloadJson, `reviewer attempt ${index}`) };
  });
  const feedback = rows(result, 5, 'reviewer feedback').map((row, index) =>
    normalizeRow(row, feedbackFields, `reviewer feedback ${index}`));
  const comparisons = rows(result, 6, 'comparisons').map((row, index) => {
    const item = normalizeRow(row, comparisonFields, `comparison ${index}`);
    const { details_json: detailsJson, agreement, ...kept } = item;
    return {
      ...kept,
      agreement: Boolean(Number(agreement)),
      details: parseJson(detailsJson, `comparison ${index}`),
    };
  });
  const adjudicatorSeats = rows(result, 7, 'adjudicator seats').map((row, index) =>
    normalizeRow(row, adjudicatorFields, `adjudicator seat ${index}`));
  const adjudications = rows(result, 8, 'adjudications').map((row, index) => {
    const item = normalizeRow(row, adjudicationFields, `adjudication ${index}`);
    const { payload_json: payloadJson, ...kept } = item;
    return { ...kept, payload: parseJson(payloadJson, `adjudication ${index}`) };
  });
  const audit = rows(result, 9, 'campaign audit').map((row, index) => {
    const item = normalizeRow(row, auditFields, `campaign audit ${index}`);
    const { details_json: detailsJson, ...kept } = item;
    return { ...kept, details: parseJson(detailsJson, `campaign audit ${index}`) };
  });
  const snapshot = {
    schema_version: 1,
    evidence_kind: 'terminal-hosted-calibration-campaign-results',
    campaign: {
      ...campaign,
      frame_count: Number(campaign.frame_count),
    },
    frames: [...frames].sort(
      (left, right) => left.ordinal - right.ordinal || left.frame_id.localeCompare(right.frame_id),
    ),
    reviewer_seats: sortBy(reviewerSeats, ['created_at', 'label', 'id']),
    draft_counts: draftCounts,
    reviewer_attempts: sortBy(reviewerAttempts, ['frame_id', 'seat_id', 'id']),
    reviewer_feedback: sortBy(feedback, ['seat_id', 'id']),
    pairwise_comparisons: sortBy(comparisons, ['frame_id', 'id']),
    adjudicator_seats: sortBy(adjudicatorSeats, ['created_at', 'id']),
    adjudications: sortBy(adjudications, ['frame_id', 'id']),
    campaign_audit: sortBy(audit, ['created_at', 'id']),
  };
  validateResultsSnapshot(snapshot);
  rejectRawCapabilities(snapshot);
  return snapshot;
}

export function validateResultsSnapshot(snapshot) {
  if (snapshot?.schema_version !== 1 ||
      snapshot.evidence_kind !== 'terminal-hosted-calibration-campaign-results') {
    throw new Error('results snapshot identity is invalid');
  }
  const campaign = snapshot.campaign;
  if (
    campaign?.id !== CAMPAIGN_ID ||
    campaign.dataset_manifest_sha256 !== MANIFEST_SHA256 ||
    campaign.authorization_sha256 !== AUTHORIZATION_SHA256 ||
    campaign.ontology_sha256 !== ONTOLOGY_SHA256 ||
    campaign.iaa_policy_sha256 !== IAA_POLICY_SHA256 ||
    campaign.policy_id !== 'frv-ontology/2' ||
    campaign.frame_count !== FRAME_COUNT ||
    !['closed', 'adjudicated'].includes(campaign.status)
  ) {
    throw new Error('campaign is outside the pinned terminal export boundary');
  }
  for (const name of ['slug', 'name', 'dataset_id', 'authorization_id', 'created_at']) {
    requireString(campaign[name], `campaign.${name}`);
  }
  requireTimestamp(campaign.created_at, 'campaign.created_at');
  requireTimestamp(campaign.closed_at, 'campaign.closed_at');
  requireTimestamp(campaign.adjudicated_at, 'campaign.adjudicated_at', { nullable: true });
  if (!Array.isArray(snapshot.frames) || snapshot.frames.length !== FRAME_COUNT) {
    throw new Error('export requires exactly 30 campaign frames');
  }
  const frameIds = new Set();
  const frames = new Map();
  snapshot.frames.forEach((frame, index) => {
    if (
      frame.campaign_id !== CAMPAIGN_ID ||
      frame.ordinal !== index + 1 ||
      !Number.isFinite(frame.time_s) || frame.time_s < 0 ||
      !Number.isInteger(frame.width) || frame.width < 1 ||
      !Number.isInteger(frame.height) || frame.height < 1 ||
      frame.blind_iaa_required !== true ||
      !HASH_PATTERN.test(frame.frame_sha256) ||
      frameIds.has(frame.frame_id)
    ) {
      throw new Error(`campaign frame ${index + 1} is outside the frozen assignment`);
    }
    for (const name of ['frame_id', 'split', 'event_alias', 'clip_id', 'phase']) {
      requireString(frame[name], `frame.${name}`);
    }
    frameIds.add(frame.frame_id);
    frames.set(frame.frame_id, frame);
  });
  if (snapshot.draft_counts?.reviewer !== 0 || snapshot.draft_counts?.adjudicator !== 0) {
    throw new Error('terminal export refuses residual reviewer or adjudicator drafts');
  }
  if (!Array.isArray(snapshot.reviewer_seats)) throw new Error('reviewer seats are missing');
  const seats = new Map(snapshot.reviewer_seats.map(seat => [seat.id, seat]));
  if (seats.size !== snapshot.reviewer_seats.length) throw new Error('reviewer seat ids repeat');
  const activeSeats = snapshot.reviewer_seats.filter(seat => ACTIVE_REVIEWER_STATES.has(seat.status));
  if (activeSeats.length !== 2 || activeSeats.some(seat => seat.status !== 'complete')) {
    throw new Error('promotion v1 requires exactly two completed active reviewer seats');
  }
  for (const seat of snapshot.reviewer_seats) {
    if (seat.campaign_id !== CAMPAIGN_ID || !['invited', 'opened', 'complete', 'revoked', 'removed'].includes(seat.status)) {
      throw new Error('reviewer seat is outside the campaign boundary');
    }
    requireString(seat.id, 'reviewer seat id');
    requireString(seat.label, 'reviewer seat label');
    requireTimestamp(seat.created_at, 'reviewer seat created_at');
    for (const field of ['opened_at', 'completed_at', 'revoked_at', 'removed_at']) {
      requireTimestamp(seat[field], `reviewer seat ${field}`, { nullable: true });
    }
  }
  const activeIds = new Set(activeSeats.map(seat => seat.id));
  if (!Array.isArray(snapshot.reviewer_attempts) ||
      snapshot.reviewer_attempts.length !== FRAME_COUNT * 2) {
    throw new Error('terminal export requires 60 reviewer attempts');
  }
  const attempts = new Map();
  const assignmentKeys = new Set();
  for (const attempt of snapshot.reviewer_attempts) {
    const frame = frames.get(attempt.frame_id);
    if (
      attempt.campaign_id !== CAMPAIGN_ID ||
      !activeIds.has(attempt.seat_id) ||
      !frame ||
      attempt.frame_sha256 !== frame.frame_sha256 ||
      attempts.has(attempt.id)
    ) {
      throw new Error('reviewer attempt is outside the completed active assignment');
    }
    requireString(attempt.id, 'reviewer attempt id');
    requireTimestamp(attempt.sealed_at, 'reviewer attempt sealed_at');
    validateAttempt(attempt.payload, frame, { complete: true });
    const key = `${attempt.seat_id}\u0000${attempt.frame_id}`;
    if (assignmentKeys.has(key)) throw new Error('reviewer assignment repeats');
    assignmentKeys.add(key);
    attempts.set(attempt.id, attempt);
  }
  for (const frameId of frameIds) {
    for (const seatId of activeIds) {
      if (!assignmentKeys.has(`${seatId}\u0000${frameId}`)) {
        throw new Error('completed reviewer assignment is missing an attempt');
      }
    }
  }
  for (const feedback of snapshot.reviewer_feedback) {
    if (feedback.campaign_id !== CAMPAIGN_ID || !seats.has(feedback.seat_id)) {
      throw new Error('reviewer feedback references an unknown seat');
    }
    if (feedback.rating !== null &&
        (!Number.isInteger(Number(feedback.rating)) || Number(feedback.rating) < 1 || Number(feedback.rating) > 5)) {
      throw new Error('reviewer feedback rating is invalid');
    }
    requireTimestamp(feedback.created_at, 'reviewer feedback created_at');
  }
  if (!Array.isArray(snapshot.pairwise_comparisons) ||
      snapshot.pairwise_comparisons.length !== FRAME_COUNT) {
    throw new Error('terminal export requires one comparison per frame');
  }
  const comparisons = new Map();
  const disagreementFrames = new Set();
  for (const comparison of snapshot.pairwise_comparisons) {
    const frame = frames.get(comparison.frame_id);
    if (
      comparison.campaign_id !== CAMPAIGN_ID || !frame ||
      !activeIds.has(comparison.left_seat_id) ||
      !activeIds.has(comparison.right_seat_id) ||
      comparison.left_seat_id === comparison.right_seat_id ||
      new Set([comparison.left_seat_id, comparison.right_seat_id]).size !== 2 ||
      comparisons.has(comparison.frame_id)
    ) {
      throw new Error('pairwise comparison is outside the exact two-seat frame pair');
    }
    const left = snapshot.reviewer_attempts.find(item =>
      item.frame_id === frame.frame_id && item.seat_id === comparison.left_seat_id);
    const right = snapshot.reviewer_attempts.find(item =>
      item.frame_id === frame.frame_id && item.seat_id === comparison.right_seat_id);
    const recomputed = compareAttempts(left.payload, right.payload, frame);
    if (
      comparison.agreement !== recomputed.agreement ||
      canonicalJson(comparison.details) !== canonicalJson(recomputed.details)
    ) {
      throw new Error('stored comparison does not match the sealed reviewer attempts');
    }
    requireString(comparison.id, 'comparison id');
    requireTimestamp(comparison.computed_at, 'comparison computed_at');
    if (!comparison.agreement) disagreementFrames.add(frame.frame_id);
    comparisons.set(frame.frame_id, comparison);
  }
  const activeAdjudicators = snapshot.adjudicator_seats.filter(seat => seat.status !== 'revoked');
  const adjudicatorIds = new Set(snapshot.adjudicator_seats.map(seat => seat.id));
  if (adjudicatorIds.size !== snapshot.adjudicator_seats.length) {
    throw new Error('adjudicator seat ids repeat');
  }
  for (const seat of snapshot.adjudicator_seats) {
    if (seat.campaign_id !== CAMPAIGN_ID || !['invited', 'opened', 'complete', 'revoked'].includes(seat.status)) {
      throw new Error('adjudicator seat is outside the campaign boundary');
    }
    requireTimestamp(seat.created_at, 'adjudicator seat created_at');
  }
  if (!disagreementFrames.size) {
    if (campaign.status !== 'closed' || campaign.adjudicated_at !== null ||
        snapshot.adjudications.length || activeAdjudicators.length) {
      throw new Error('agreement-only export must be closed without adjudication state');
    }
  } else if (
    campaign.status !== 'adjudicated' ||
    !campaign.adjudicated_at ||
    activeAdjudicators.length !== 1 ||
    activeAdjudicators[0].status !== 'complete' ||
    snapshot.adjudications.length !== disagreementFrames.size
  ) {
    throw new Error('every disagreement must be complete under one active adjudicator');
  }
  const adjudicatedFrames = new Set();
  for (const adjudication of snapshot.adjudications) {
    const frame = frames.get(adjudication.frame_id);
    if (
      adjudication.campaign_id !== CAMPAIGN_ID || !frame ||
      !disagreementFrames.has(adjudication.frame_id) ||
      !activeAdjudicators.some(seat => seat.id === adjudication.adjudicator_id) ||
      adjudication.frame_sha256 !== frame.frame_sha256 ||
      adjudicatedFrames.has(adjudication.frame_id)
    ) {
      throw new Error('adjudication is outside the unresolved frame set');
    }
    requireString(adjudication.id, 'adjudication id');
    requireTimestamp(adjudication.sealed_at, 'adjudication sealed_at');
    validateAttempt(adjudication.payload, frame, { complete: true });
    adjudicatedFrames.add(adjudication.frame_id);
  }
  if ([...disagreementFrames].some(frameId => !adjudicatedFrames.has(frameId))) {
    throw new Error('a disagreement lacks its sealed adjudication');
  }
  for (const event of snapshot.campaign_audit) {
    if (event.campaign_id !== CAMPAIGN_ID ||
        !['system', 'owner', 'reviewer', 'adjudicator'].includes(event.actor_scope)) {
      throw new Error('campaign audit row is outside the campaign boundary');
    }
    requireString(event.id, 'campaign audit id');
    requireString(event.event, 'campaign audit event');
    requireTimestamp(event.created_at, 'campaign audit created_at');
  }
  rejectRawCapabilities(snapshot);
  return snapshot;
}

export async function writeResultsBundle(output, snapshots, exportedAt = new Date().toISOString()) {
  if (!Array.isArray(snapshots) || snapshots.length !== 2) {
    throw new Error('results export requires exactly two normalized D1 reads');
  }
  const [snapshot, comparisonSnapshot] = snapshots;
  validateResultsSnapshot(snapshot);
  validateResultsSnapshot(comparisonSnapshot);
  if (canonicalJson(snapshot) !== canonicalJson(comparisonSnapshot)) {
    throw new Error('two consecutive D1 result reads differ; no export was written');
  }
  requireTimestamp(exportedAt, 'exported_at');
  let created = false;
  try {
    await mkdir(output, { mode: 0o700 });
    created = true;
    await chmod(output, 0o700);
    const snapshotSha256 = sha256(canonicalJson(snapshot));
    const results = {
      schema_version: 1,
      evidence_kind: 'private-hosted-calibration-results-export',
      exported_at: exportedAt,
      source: {
        mechanism: 'wrangler-d1-select-only',
        database_name: DATABASE_NAME,
        database_id: DATABASE_ID,
        campaign_id: CAMPAIGN_ID,
        identical_read_count: 2,
      },
      snapshot_sha256: snapshotSha256,
      snapshot,
    };
    const resultsText = `${JSON.stringify(results, null, 2)}\n`;
    const resultsPath = path.join(output, RESULTS_FILENAME);
    await writePrivateAtomicExclusive(resultsPath, resultsText);
    const receipt = {
      schema_version: 1,
      evidence_kind: 'hosted-calibration-results-export-receipt',
      exported_at: exportedAt,
      campaign_id: CAMPAIGN_ID,
      database_name: DATABASE_NAME,
      database_id: DATABASE_ID,
      dataset_manifest_sha256: MANIFEST_SHA256,
      authorization_sha256: AUTHORIZATION_SHA256,
      ontology_sha256: ONTOLOGY_SHA256,
      iaa_policy_sha256: IAA_POLICY_SHA256,
      results_file: RESULTS_FILENAME,
      results_file_sha256: sha256(resultsText),
      snapshot_sha256: snapshotSha256,
      select_only: true,
      two_identical_reads: true,
      raw_capabilities_included: false,
      human_identity_verified: false,
      human_calibration_approved: false,
      production_cutover_eligible: false,
    };
    await writePrivateAtomicExclusive(
      path.join(output, RECEIPT_FILENAME),
      `${JSON.stringify(receipt, null, 2)}\n`,
    );
    return receipt;
  } catch (error) {
    if (created) await rm(output, { recursive: true, force: true });
    throw error;
  }
}

async function main() {
  let args;
  try {
    args = argumentsFrom(process.argv.slice(2));
  } catch (error) {
    usage(error.message);
  }
  await validateConfig(args.config);
  validateWranglerVersion(args.wrangler);
  const query = resultsSql();
  const first = normalizeSnapshot(wranglerSql(args, query));
  const second = normalizeSnapshot(wranglerSql(args, query));
  const receipt = await writeResultsBundle(args.output, [first, second]);
  console.log(JSON.stringify({
    campaign_id: receipt.campaign_id,
    campaign_status: first.campaign.status,
    reviewer_seats_promotable: 2,
    frames: first.frames.length,
    disagreements: first.pairwise_comparisons.filter(item => !item.agreement).length,
    private_output_directory: args.output,
    raw_capabilities_printed: false,
    human_approval_claimed: false,
    production_cutover_claimed: false,
  }, null, 2));
}

if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
  main().catch(error => {
    console.error(error.message);
    process.exit(1);
  });
}
