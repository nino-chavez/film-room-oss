#!/usr/bin/env node

import { createHash, randomBytes, randomUUID } from 'node:crypto';
import {
  chmod,
  link,
  mkdir,
  open,
  readFile,
  stat,
  unlink,
} from 'node:fs/promises';
import path from 'node:path';
import process from 'node:process';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

export const CAMPAIGN_ID = 'campaign-a803e2d628b24863a17fddb5cd477647';
export const CAMPAIGN_ORIGIN = 'https://film-room-vision-campaign.biq.workers.dev';
export const DATABASE_NAME = 'film-room-vision-review';
export const DATABASE_ID = '5d76d8e8-b7f6-4f16-80a0-dfa68a111f52';
export const MANIFEST_SHA256 =
  '7783bfa0c857e0fa7ec73f602c939bc986388127258bb5ee82ad98980c99b255';
export const AUTHORIZATION_SHA256 =
  'e3b5fddaac6611317c365c57f7eafc184360be2ff67bef1075411fea40575096';
export const REVIEWER_COUNT = 3;
export const FRAME_COUNT = 30;

const WORKER_NAME = 'film-room-vision-campaign';
const WRANGLER_VERSION = '4.114.0';
const RECOVERY_BOUNDARY = 'pristine-unopened-three-seat-campaign';
const PLAN_SCHEMA_VERSION = 2;
const HASH_PATTERN = /^[a-f0-9]{64}$/;

function usage(message) {
  if (message) console.error(message);
  console.error(
    'usage: recover-campaign-invites.mjs --output <private-data/vision-review/court-calibration-panel-01> [--resume <true|false>] [--wrangler <executable>]',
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
  const extras = Object.keys(values).filter(
    name => !['output', 'resume', 'wrangler'].includes(name),
  );
  if (extras.length) throw new Error(`unsupported arguments: ${extras.join(', ')}`);
  if (!values.output) throw new Error('--output is required');
  if (values.resume && !['true', 'false'].includes(values.resume)) {
    throw new Error('--resume must be true or false');
  }
  const output = path.resolve(values.output);
  const parent = path.dirname(output);
  if (
    path.basename(output) !== 'court-calibration-panel-01' ||
    path.basename(parent) !== 'vision-review' ||
    path.basename(path.dirname(parent)) !== 'data'
  ) {
    throw new Error(
      '--output must be an exact data/vision-review/court-calibration-panel-01 path',
    );
  }
  const scriptDirectory = path.dirname(fileURLToPath(import.meta.url));
  return {
    output,
    config: path.resolve(path.join(scriptDirectory, '..', 'wrangler.jsonc')),
    resume: values.resume === 'true',
    wrangler: values.wrangler || 'wrangler',
  };
}

export async function validateConfig(configPath) {
  const config = JSON.parse(await readFile(configPath, 'utf8'));
  const bindings = config.d1_databases || [];
  const exact = bindings.filter(
    item =>
      item.binding === 'VISION_DB' &&
      item.database_name === DATABASE_NAME &&
      item.database_id === DATABASE_ID,
  );
  if (
    config.name !== WORKER_NAME ||
    exact.length !== 1 ||
    bindings.length !== 1
  ) {
    throw new Error('Wrangler config does not identify the exact deployed D1 target');
  }
  return config;
}

export function validateWranglerVersion(executable) {
  const result = spawnSync(executable, ['--version'], {
    encoding: 'utf8',
    env: {
      ...process.env,
      NO_COLOR: '1',
      WRANGLER_SEND_METRICS: 'false',
    },
  });
  if (result.error) throw result.error;
  const actual = result.stdout.trim();
  if (result.status !== 0 || actual !== WRANGLER_VERSION) {
    throw new Error(
      `recovery requires Wrangler ${WRANGLER_VERSION}; resolved ${actual || 'no version'}`,
    );
  }
  return actual;
}

function sha256(value) {
  return createHash('sha256').update(value).digest('hex');
}

export function capabilityHash(tokenValue) {
  if (typeof tokenValue !== 'string' || tokenValue.length < 40) {
    throw new Error('capability token is invalid');
  }
  return sha256(tokenValue);
}

function newToken() {
  return randomBytes(32).toString('base64url');
}

function sql(value) {
  return `'${String(value).replaceAll("'", "''")}'`;
}

function capability(urlText, expectedPath) {
  const url = new URL(urlText);
  if (
    url.origin !== CAMPAIGN_ORIGIN ||
    url.pathname !== expectedPath ||
    url.search !== ''
  ) {
    throw new Error(`capability URL must use ${CAMPAIGN_ORIGIN}${expectedPath}`);
  }
  const parameters = new URLSearchParams(url.hash.slice(1));
  const value = parameters.get('token');
  if (
    !value ||
    value.length < 40 ||
    parameters.size !== 1
  ) {
    throw new Error('capability URL is missing its sole token');
  }
  return value;
}

export function validateSnapshot(result) {
  if (!Array.isArray(result) || result.length < 2) {
    throw new Error('D1 snapshot must contain campaign and reviewer result sets');
  }
  const campaign = result[0]?.results?.[0];
  const seats = result[1]?.results;
  if (
    !campaign ||
    campaign.id !== CAMPAIGN_ID ||
    campaign.status !== 'open' ||
    campaign.dataset_manifest_sha256 !== MANIFEST_SHA256 ||
    campaign.authorization_sha256 !== AUTHORIZATION_SHA256 ||
    Number(campaign.frame_count) !== FRAME_COUNT ||
    Number(campaign.frame_rows) !== FRAME_COUNT ||
    Number(campaign.active_owners) !== 1 ||
    Number(campaign.drafts) !== 0 ||
    Number(campaign.attempts) !== 0 ||
    Number(campaign.feedback) !== 0 ||
    Number(campaign.comparisons) !== 0 ||
    Number(campaign.adjudications) !== 0
  ) {
    throw new Error('remote campaign is outside the pristine recovery boundary');
  }
  if (
    !Array.isArray(seats) ||
    seats.length !== REVIEWER_COUNT ||
    seats.some(
      (seat, index) =>
        seat.label !== `Reviewer ${index + 1}` ||
        seat.status !== 'invited' ||
        seat.opened_at !== null ||
        seat.completed_at !== null ||
        !HASH_PATTERN.test(seat.capability_hash) ||
        typeof seat.id !== 'string' ||
        seat.id.length === 0,
    )
  ) {
    throw new Error('remote reviewer seats are outside the unopened recovery boundary');
  }
  if (
    typeof campaign.owner_id !== 'string' ||
    campaign.owner_id.length === 0 ||
    !HASH_PATTERN.test(campaign.owner_capability_hash)
  ) {
    throw new Error('active owner capability is outside the recovery boundary');
  }
  return { campaign, seats };
}

function snapshotSql(audit = null) {
  const statements = [`
    SELECT
      c.id,
      c.status,
      c.dataset_manifest_sha256,
      c.authorization_sha256,
      c.frame_count,
      o.id AS owner_id,
      o.capability_hash AS owner_capability_hash,
      (SELECT COUNT(*) FROM campaign_frames frame
        WHERE frame.campaign_id = c.id) AS frame_rows,
      (SELECT COUNT(*) FROM owner_capabilities active_owner
        WHERE active_owner.campaign_id = c.id
          AND active_owner.status = 'active') AS active_owners,
      (SELECT COUNT(*) FROM reviewer_drafts d
        WHERE d.campaign_id = c.id) AS drafts,
      (SELECT COUNT(*) FROM reviewer_attempts a
        WHERE a.campaign_id = c.id) AS attempts,
      (SELECT COUNT(*) FROM reviewer_feedback f
        WHERE f.campaign_id = c.id) AS feedback,
      (SELECT COUNT(*) FROM pairwise_comparisons p
        WHERE p.campaign_id = c.id) AS comparisons,
      (SELECT COUNT(*) FROM adjudications j
        WHERE j.campaign_id = c.id) AS adjudications
    FROM campaigns c
    JOIN owner_capabilities o
      ON o.campaign_id = c.id AND o.status = 'active'
    WHERE c.id = ${sql(CAMPAIGN_ID)};`,
  `SELECT
      id,
      label,
      status,
      opened_at,
      completed_at,
      capability_hash
    FROM reviewer_seats
    WHERE campaign_id = ${sql(CAMPAIGN_ID)}
    ORDER BY label;`];
  if (audit) {
    const identifiers = [audit.owner.id, ...audit.reviewers.map(item => item.id)];
    statements.push(`SELECT
        id,
        campaign_id,
        actor_scope,
        actor_id,
        event,
        details_json,
        created_at
      FROM campaign_audit
      WHERE id IN (${identifiers.map(sql).join(', ')})
      ORDER BY id;`);
  }
  return `${statements.join('\n')}\n`;
}

function runWrangler(args, extra) {
  const result = spawnSync(
    args.wrangler,
    [
      'd1',
      'execute',
      DATABASE_NAME,
      '--remote',
      '--config',
      args.config,
      ...extra,
      '--json',
    ],
    {
      encoding: 'utf8',
      env: {
        ...process.env,
        NO_COLOR: '1',
        WRANGLER_SEND_METRICS: 'false',
      },
      maxBuffer: 4 * 1024 * 1024,
    },
  );
  if (result.error) throw result.error;
  if (result.status !== 0) {
    const detail = (result.stderr || result.stdout || 'no diagnostic').trim();
    throw new Error(`Wrangler D1 execution failed (${result.status}): ${detail}`);
  }
  return result.stdout;
}

export function wranglerSql(args, command) {
  const output = runWrangler(args, ['--command', command]);
  try {
    return JSON.parse(output);
  } catch {
    throw new Error('Wrangler did not return valid JSON for the D1 snapshot');
  }
}

function wranglerFile(args, file) {
  runWrangler(args, ['--file', file, '--yes']);
}

async function syncDirectory(directory) {
  const handle = await open(directory, 'r');
  try {
    await handle.sync();
  } finally {
    await handle.close();
  }
}

export async function writePrivateAtomicExclusive(file, contents) {
  const directory = path.dirname(file);
  const temporary = `${file}.tmp-${randomUUID()}`;
  let handle;
  let temporaryExists = false;
  try {
    handle = await open(temporary, 'wx', 0o600);
    temporaryExists = true;
    await handle.writeFile(contents, 'utf8');
    await handle.sync();
    await handle.close();
    handle = null;
    await link(temporary, file);
    await syncDirectory(directory);
  } finally {
    if (handle) await handle.close().catch(() => {});
    if (temporaryExists) {
      let removed = false;
      await unlink(temporary)
        .then(() => {
          removed = true;
        })
        .catch(error => {
          if (error.code !== 'ENOENT') throw error;
        });
      if (removed) await syncDirectory(directory);
    }
  }
}

function ownerFile(ownerUrl) {
  return [
    'Film Room Vision Review — private campaign owner',
    '',
    'Use this link only to monitor invitation state, progress, the blind gate, and revealed results.',
    'Do not send it to a reviewer.',
    '',
    ownerUrl,
    '',
  ].join('\n');
}

function reviewerFile(reviewerUrl) {
  return [
    'Film Room Vision Review — private reviewer seat',
    '',
    'Please independently label 30 still frames using only what the pixels show.',
    'Your progress saves to this private seat. Do not forward the link or compare answers with another reviewer before the panel closes.',
    '',
    reviewerUrl,
    '',
  ].join('\n');
}

function assertRecoveryInputs(before, next, plan) {
  if (
    before?.campaign?.id !== CAMPAIGN_ID ||
    before.seats?.length !== REVIEWER_COUNT ||
    !HASH_PATTERN.test(before.campaign.owner_capability_hash) ||
    next?.reviewers?.length !== REVIEWER_COUNT ||
    !HASH_PATTERN.test(next.owner?.hash) ||
    plan?.audit?.reviewers?.length !== REVIEWER_COUNT
  ) {
    throw new Error('recovery SQL inputs are incomplete');
  }
  const oldHashes = [
    before.campaign.owner_capability_hash,
    ...before.seats.map(seat => seat.capability_hash),
  ];
  const newHashes = [
    next.owner.hash,
    ...next.reviewers.map(reviewer => reviewer.hash),
  ];
  const auditRows = [plan.audit.owner, ...plan.audit.reviewers];
  if (
    oldHashes.some(hash => !HASH_PATTERN.test(hash)) ||
    newHashes.some(hash => !HASH_PATTERN.test(hash)) ||
    new Set(oldHashes).size !== REVIEWER_COUNT + 1 ||
    new Set(newHashes).size !== REVIEWER_COUNT + 1 ||
    newHashes.some(hash => oldHashes.includes(hash)) ||
    auditRows.some(
      row =>
        typeof row?.id !== 'string' ||
        row.id.length === 0 ||
        typeof row.created_at !== 'string' ||
        !Number.isFinite(Date.parse(row.created_at)),
    ) ||
    new Set(auditRows.map(row => row.id)).size !== REVIEWER_COUNT + 1
  ) {
    throw new Error('recovery SQL inputs are not unique and hash-bound');
  }
}

function recoveryAuditRows(before, plan) {
  return [
    {
      id: plan.audit.owner.id,
      campaign_id: CAMPAIGN_ID,
      actor_scope: 'system',
      actor_id: null,
      event: 'owner-capability-recovered',
      details_json: JSON.stringify({
        boundary: RECOVERY_BOUNDARY,
        raw_capability_stored_remotely: false,
      }),
      created_at: plan.audit.owner.created_at,
    },
    ...before.seats.map((seat, index) => ({
      id: plan.audit.reviewers[index].id,
      campaign_id: CAMPAIGN_ID,
      actor_scope: 'system',
      actor_id: null,
      event: 'reviewer-capability-recovered',
      details_json: JSON.stringify({
        boundary: RECOVERY_BOUNDARY,
        seat_id: seat.id,
        label: seat.label,
        raw_capability_stored_remotely: false,
      }),
      created_at: plan.audit.reviewers[index].created_at,
    })),
  ];
}

function hashStatePredicate(before, next, state) {
  const ownerHash =
    state === 'old'
      ? before.campaign.owner_capability_hash
      : next.owner.hash;
  const reviewerHashes =
    state === 'old'
      ? before.seats.map(seat => seat.capability_hash)
      : next.reviewers.map(reviewer => reviewer.hash);
  const clauses = [
    `(SELECT capability_hash
        FROM owner_capabilities
        WHERE id = ${sql(before.campaign.owner_id)}
          AND campaign_id = ${sql(CAMPAIGN_ID)}
          AND status = 'active') = ${sql(ownerHash)}`,
  ];
  before.seats.forEach((seat, index) => {
    clauses.push(`(SELECT capability_hash
        FROM reviewer_seats
        WHERE id = ${sql(seat.id)}
          AND campaign_id = ${sql(CAMPAIGN_ID)}) = ${sql(reviewerHashes[index])}`);
  });
  return `(${clauses.join('\n      AND ')})`;
}

function pristinePredicate(before) {
  const exactSeats = before.seats.map(
    seat => `(SELECT COUNT(*)
        FROM reviewer_seats
        WHERE id = ${sql(seat.id)}
          AND campaign_id = ${sql(CAMPAIGN_ID)}
          AND label = ${sql(seat.label)}
          AND status = 'invited'
          AND opened_at IS NULL
          AND completed_at IS NULL) = 1`,
  );
  return `(
      (SELECT COUNT(*)
        FROM campaigns
        WHERE id = ${sql(CAMPAIGN_ID)}
          AND status = 'open'
          AND dataset_manifest_sha256 = ${sql(MANIFEST_SHA256)}
          AND authorization_sha256 = ${sql(AUTHORIZATION_SHA256)}
          AND frame_count = ${FRAME_COUNT}) = 1
      AND (SELECT COUNT(*) FROM campaign_frames
        WHERE campaign_id = ${sql(CAMPAIGN_ID)}) = ${FRAME_COUNT}
      AND (SELECT COUNT(*) FROM owner_capabilities
        WHERE campaign_id = ${sql(CAMPAIGN_ID)}
          AND status = 'active') = 1
      AND (SELECT COUNT(*) FROM owner_capabilities
        WHERE id = ${sql(before.campaign.owner_id)}
          AND campaign_id = ${sql(CAMPAIGN_ID)}
          AND status = 'active') = 1
      AND (SELECT COUNT(*) FROM reviewer_seats
        WHERE campaign_id = ${sql(CAMPAIGN_ID)}) = ${REVIEWER_COUNT}
      AND ${exactSeats.join('\n      AND ')}
      AND (SELECT COUNT(*) FROM reviewer_drafts
        WHERE campaign_id = ${sql(CAMPAIGN_ID)}) = 0
      AND (SELECT COUNT(*) FROM reviewer_attempts
        WHERE campaign_id = ${sql(CAMPAIGN_ID)}) = 0
      AND (SELECT COUNT(*) FROM reviewer_feedback
        WHERE campaign_id = ${sql(CAMPAIGN_ID)}) = 0
      AND (SELECT COUNT(*) FROM pairwise_comparisons
        WHERE campaign_id = ${sql(CAMPAIGN_ID)}) = 0
      AND (SELECT COUNT(*) FROM adjudications
        WHERE campaign_id = ${sql(CAMPAIGN_ID)}) = 0
    )`;
}

function exactAuditPredicate(row) {
  return `(SELECT COUNT(*)
      FROM campaign_audit
      WHERE id = ${sql(row.id)}
        AND campaign_id = ${sql(row.campaign_id)}
        AND actor_scope = ${sql(row.actor_scope)}
        AND actor_id IS NULL
        AND event = ${sql(row.event)}
        AND details_json = ${sql(row.details_json)}
        AND created_at = ${sql(row.created_at)}) = 1`;
}

function compatibleAuditPredicate(row) {
  return `(
      (SELECT COUNT(*) FROM campaign_audit WHERE id = ${sql(row.id)}) = 0
      OR ${exactAuditPredicate(row)}
    )`;
}

export function recoveryApplySql(before, next, plan) {
  assertRecoveryInputs(before, next, plan);
  const auditRows = recoveryAuditRows(before, plan);
  const guardName = `film_room_recovery_guard_${sha256(
    auditRows.map(row => row.id).join('\n'),
  ).slice(0, 24)}`;
  const pristine = pristinePredicate(before);
  const oldState = hashStatePredicate(before, next, 'old');
  const newState = hashStatePredicate(before, next, 'new');
  const compatibleAudits = auditRows.map(compatibleAuditPredicate).join('\n      AND ');
  const exactAudits = auditRows.map(exactAuditPredicate).join('\n      AND ');

  const reviewerCases = before.seats
    .map(
      (seat, index) =>
        `WHEN ${sql(seat.id)} THEN ${sql(next.reviewers[index].hash)}`,
    )
    .join('\n        ');
  const reviewerOldCases = before.seats
    .map(
      seat => `WHEN ${sql(seat.id)} THEN ${sql(seat.capability_hash)}`,
    )
    .join('\n        ');

  const auditInserts = auditRows.map(row => `INSERT OR IGNORE INTO campaign_audit
    (id, campaign_id, actor_scope, actor_id, event, details_json, created_at)
  VALUES (
    ${sql(row.id)},
    ${sql(row.campaign_id)},
    ${sql(row.actor_scope)},
    NULL,
    ${sql(row.event)},
    ${sql(row.details_json)},
    ${sql(row.created_at)}
  );`).join('\n');

  return `CREATE TABLE ${guardName} (
  ok INTEGER NOT NULL CHECK (ok = 1)
);

INSERT INTO ${guardName} (ok)
SELECT CASE WHEN
  ${pristine}
  AND (${oldState} OR ${newState})
  AND ${compatibleAudits}
THEN 1 ELSE 0 END;

UPDATE owner_capabilities
SET capability_hash = ${sql(next.owner.hash)}
WHERE id = ${sql(before.campaign.owner_id)}
  AND campaign_id = ${sql(CAMPAIGN_ID)}
  AND status = 'active'
  AND capability_hash = ${sql(before.campaign.owner_capability_hash)};

UPDATE reviewer_seats
SET capability_hash = CASE id
        ${reviewerCases}
      END
WHERE campaign_id = ${sql(CAMPAIGN_ID)}
  AND status = 'invited'
  AND opened_at IS NULL
  AND completed_at IS NULL
  AND id IN (${before.seats.map(seat => sql(seat.id)).join(', ')})
  AND capability_hash = CASE id
        ${reviewerOldCases}
      END;

DELETE FROM ${guardName};
INSERT INTO ${guardName} (ok)
SELECT CASE WHEN
  ${pristine}
  AND ${newState}
  AND ${compatibleAudits}
THEN 1 ELSE 0 END;

${auditInserts}

DELETE FROM ${guardName};
INSERT INTO ${guardName} (ok)
SELECT CASE WHEN
  ${pristine}
  AND ${newState}
  AND ${exactAudits}
THEN 1 ELSE 0 END;

DROP TABLE ${guardName};
`;
}

function snapshotForPlan(before) {
  return {
    campaign: {
      id: before.campaign.id,
      status: before.campaign.status,
      dataset_manifest_sha256: before.campaign.dataset_manifest_sha256,
      authorization_sha256: before.campaign.authorization_sha256,
      frame_count: Number(before.campaign.frame_count),
      frame_rows: Number(before.campaign.frame_rows),
      owner_id: before.campaign.owner_id,
      owner_capability_hash: before.campaign.owner_capability_hash,
      active_owners: Number(before.campaign.active_owners),
      drafts: Number(before.campaign.drafts),
      attempts: Number(before.campaign.attempts),
      feedback: Number(before.campaign.feedback),
      comparisons: Number(before.campaign.comparisons),
      adjudications: Number(before.campaign.adjudications),
    },
    seats: before.seats.map(seat => ({
      id: seat.id,
      label: seat.label,
      status: seat.status,
      opened_at: seat.opened_at,
      completed_at: seat.completed_at,
      capability_hash: seat.capability_hash,
    })),
  };
}

function nextFromPlan(plan) {
  return {
    owner: { hash: plan.next.owner.hash },
    reviewers: plan.next.reviewers.map(reviewer => ({ hash: reviewer.hash })),
  };
}

function createPlan(before, next, createdAt) {
  return {
    schema_version: PLAN_SCHEMA_VERSION,
    campaign_id: CAMPAIGN_ID,
    campaign_origin: CAMPAIGN_ORIGIN,
    worker_name: WORKER_NAME,
    database_name: DATABASE_NAME,
    database_id: DATABASE_ID,
    manifest_sha256: MANIFEST_SHA256,
    authorization_sha256: AUTHORIZATION_SHA256,
    frame_count: FRAME_COUNT,
    recovery_boundary: RECOVERY_BOUNDARY,
    apply_transport: 'wrangler-d1-file-import',
    before: snapshotForPlan(before),
    next: {
      owner: { hash: next.owner.hash },
      reviewers: before.seats.map((seat, index) => ({
        seat_id: seat.id,
        label: seat.label,
        hash: next.reviewers[index].hash,
      })),
    },
    audit: {
      owner: {
        id: `audit-${randomUUID().replaceAll('-', '')}`,
        created_at: createdAt,
      },
      reviewers: before.seats.map(() => ({
        id: `audit-${randomUUID().replaceAll('-', '')}`,
        created_at: createdAt,
      })),
    },
    apply_sql_sha256: null,
    all_replacement_links_saved_before_remote_rotation: true,
    raw_capabilities_printed: false,
  };
}

function beforeFromPlan(plan) {
  return validateSnapshot([
    { results: [plan.before?.campaign] },
    { results: plan.before?.seats },
  ]);
}

function validatePlan(plan) {
  if (
    plan?.schema_version !== PLAN_SCHEMA_VERSION ||
    plan.campaign_id !== CAMPAIGN_ID ||
    plan.campaign_origin !== CAMPAIGN_ORIGIN ||
    plan.worker_name !== WORKER_NAME ||
    plan.database_name !== DATABASE_NAME ||
    plan.database_id !== DATABASE_ID ||
    plan.manifest_sha256 !== MANIFEST_SHA256 ||
    plan.authorization_sha256 !== AUTHORIZATION_SHA256 ||
    Number(plan.frame_count) !== FRAME_COUNT ||
    plan.recovery_boundary !== RECOVERY_BOUNDARY ||
    plan.apply_transport !== 'wrangler-d1-file-import' ||
    plan.all_replacement_links_saved_before_remote_rotation !== true ||
    plan.raw_capabilities_printed !== false ||
    !HASH_PATTERN.test(plan.apply_sql_sha256)
  ) {
    throw new Error('saved recovery plan is not bound to the exact deployed campaign');
  }
  const before = beforeFromPlan(plan);
  if (
    plan.next?.reviewers?.length !== REVIEWER_COUNT ||
    plan.next.reviewers.some(
      (reviewer, index) =>
        reviewer.seat_id !== before.seats[index].id ||
        reviewer.label !== before.seats[index].label,
    )
  ) {
    throw new Error('saved recovery plan reviewer mapping is invalid');
  }
  const next = nextFromPlan(plan);
  assertRecoveryInputs(before, next, plan);
  return { before, next };
}

function createCapabilities(before) {
  const oldHashes = new Set([
    before.campaign.owner_capability_hash,
    ...before.seats.map(seat => seat.capability_hash),
  ]);
  const used = new Set(oldHashes);
  function uniqueCapability(endpoint) {
    let tokenValue;
    let hash;
    do {
      tokenValue = newToken();
      hash = capabilityHash(tokenValue);
    } while (used.has(hash));
    used.add(hash);
    return {
      token: tokenValue,
      url: `${CAMPAIGN_ORIGIN}${endpoint}#token=${tokenValue}`,
      hash,
    };
  }
  return {
    owner: uniqueCapability('/owner'),
    reviewers: before.seats.map(() => uniqueCapability('/review')),
  };
}

async function fileExists(file) {
  try {
    await stat(file);
    return true;
  } catch (error) {
    if (error.code === 'ENOENT') return false;
    throw error;
  }
}

async function verifyPrivateMode(file, expectedMode) {
  const metadata = await stat(file);
  if ((metadata.mode & 0o777) !== expectedMode) {
    throw new Error(`${path.basename(file)} is not mode-${expectedMode.toString(8)}`);
  }
}

async function createBundle(args, before) {
  const createdAt = new Date().toISOString();
  const capabilities = createCapabilities(before);
  const plan = createPlan(before, capabilities, createdAt);
  const applySql = recoveryApplySql(before, capabilities, plan);
  plan.apply_sql_sha256 = sha256(applySql);

  const outputParent = path.dirname(args.output);
  const outputGrandparent = path.dirname(outputParent);
  const parentExisted = await fileExists(outputParent);
  await mkdir(outputParent, { recursive: true, mode: 0o700 });
  if (!parentExisted) {
    await chmod(outputParent, 0o700);
    await syncDirectory(outputGrandparent);
  }
  await mkdir(args.output, { mode: 0o700 });
  await chmod(args.output, 0o700);
  await syncDirectory(outputParent);
  await syncDirectory(args.output);

  await writePrivateAtomicExclusive(
    path.join(args.output, 'owner-dashboard.txt'),
    ownerFile(capabilities.owner.url),
  );
  for (const [index, reviewer] of capabilities.reviewers.entries()) {
    await writePrivateAtomicExclusive(
      path.join(args.output, `reviewer-${index + 1}.txt`),
      reviewerFile(reviewer.url),
    );
  }
  await writePrivateAtomicExclusive(
    path.join(args.output, 'invites.json'),
    `${JSON.stringify({
      schema_version: PLAN_SCHEMA_VERSION,
      campaign_id: CAMPAIGN_ID,
      owner_url: capabilities.owner.url,
      reviewer_urls: capabilities.reviewers.map(reviewer => reviewer.url),
      recovered_at: createdAt,
      warning: 'Raw capabilities are returned once and are not stored in Cloudflare D1.',
    }, null, 2)}\n`,
  );
  await writePrivateAtomicExclusive(
    path.join(args.output, 'recovery-apply.sql'),
    applySql,
  );

  // This hash-only marker is deliberately last. Its durable presence proves that
  // all raw links and the exact retryable SQL import were linked and fsynced first.
  await writePrivateAtomicExclusive(
    path.join(args.output, 'recovery-preflight.json'),
    `${JSON.stringify(plan, null, 2)}\n`,
  );

  return {
    plan,
    before,
    next: capabilities,
    applyPath: path.join(args.output, 'recovery-apply.sql'),
    ...capabilities,
  };
}

async function loadBundle(args) {
  const outputMode = await stat(args.output);
  if (!outputMode.isDirectory()) throw new Error('recovery output is not a directory');
  await verifyPrivateMode(args.output, 0o700);

  const preflightPath = path.join(args.output, 'recovery-preflight.json');
  const invitesPath = path.join(args.output, 'invites.json');
  const applyPath = path.join(args.output, 'recovery-apply.sql');
  const plan = JSON.parse(await readFile(preflightPath, 'utf8'));
  const invites = JSON.parse(await readFile(invitesPath, 'utf8'));
  const applySql = await readFile(applyPath, 'utf8');
  const { before, next } = validatePlan(plan);

  if (
    invites.schema_version !== PLAN_SCHEMA_VERSION ||
    invites.campaign_id !== CAMPAIGN_ID ||
    !Array.isArray(invites.reviewer_urls) ||
    invites.reviewer_urls.length !== REVIEWER_COUNT
  ) {
    throw new Error('saved invite bundle is invalid');
  }
  const ownerToken = capability(invites.owner_url, '/owner');
  const reviewerTokens = invites.reviewer_urls.map(url => capability(url, '/review'));
  if (
    capabilityHash(ownerToken) !== next.owner.hash ||
    reviewerTokens.some(
      (tokenValue, index) =>
        capabilityHash(tokenValue) !== next.reviewers[index].hash,
    )
  ) {
    throw new Error('saved raw links do not match the hash-bound recovery plan');
  }

  const ownerTextPath = path.join(args.output, 'owner-dashboard.txt');
  if (await readFile(ownerTextPath, 'utf8') !== ownerFile(invites.owner_url)) {
    throw new Error('saved owner handoff does not match invites.json');
  }
  for (const [index, reviewerUrl] of invites.reviewer_urls.entries()) {
    const reviewerPath = path.join(args.output, `reviewer-${index + 1}.txt`);
    if (await readFile(reviewerPath, 'utf8') !== reviewerFile(reviewerUrl)) {
      throw new Error(`saved Reviewer ${index + 1} handoff does not match invites.json`);
    }
  }

  const expectedApplySql = recoveryApplySql(before, next, plan);
  if (
    applySql !== expectedApplySql ||
    sha256(applySql) !== plan.apply_sql_sha256 ||
    applySql.includes(ownerToken) ||
    reviewerTokens.some(tokenValue => applySql.includes(tokenValue))
  ) {
    throw new Error('saved D1 import does not match the hash-bound recovery plan');
  }

  const privateFiles = [
    preflightPath,
    invitesPath,
    applyPath,
    ownerTextPath,
    ...Array.from(
      { length: REVIEWER_COUNT },
      (_, index) => path.join(args.output, `reviewer-${index + 1}.txt`),
    ),
  ];
  await Promise.all(privateFiles.map(file => verifyPrivateMode(file, 0o600)));

  return {
    plan,
    before,
    next,
    applyPath,
    owner: { token: ownerToken, url: invites.owner_url, hash: next.owner.hash },
    reviewers: invites.reviewer_urls.map((url, index) => ({
      token: reviewerTokens[index],
      url,
      hash: next.reviewers[index].hash,
    })),
  };
}

function classifyCapabilityState(current, bundle) {
  if (
    current.campaign.owner_id !== bundle.before.campaign.owner_id ||
    current.seats.some(
      (seat, index) =>
        seat.id !== bundle.before.seats[index].id ||
        seat.label !== bundle.before.seats[index].label,
    )
  ) {
    throw new Error('remote campaign identity drifted from the saved recovery plan');
  }
  const old =
    current.campaign.owner_capability_hash ===
      bundle.before.campaign.owner_capability_hash &&
    current.seats.every(
      (seat, index) =>
        seat.capability_hash === bundle.before.seats[index].capability_hash,
    );
  const next =
    current.campaign.owner_capability_hash === bundle.next.owner.hash &&
    current.seats.every(
      (seat, index) =>
        seat.capability_hash === bundle.next.reviewers[index].hash,
    );
  if (old === next) {
    throw new Error('remote capability hashes are mixed or outside the recovery plan');
  }
  return old ? 'old' : 'new';
}

function verifyAuditSnapshot(result, before, plan) {
  const actual = result[2]?.results;
  const expected = recoveryAuditRows(before, plan).sort((left, right) =>
    left.id.localeCompare(right.id),
  );
  if (
    !Array.isArray(actual) ||
    actual.length !== expected.length ||
    actual.some((row, index) =>
      Object.entries(expected[index]).some(([key, value]) => row[key] !== value),
    )
  ) {
    throw new Error('remote recovery audit does not match the saved recovery plan');
  }
}

async function requestJson(url, authToken, options = {}) {
  const response = await fetch(url, {
    ...options,
    headers: {
      Authorization: `Bearer ${authToken}`,
      Origin: CAMPAIGN_ORIGIN,
      'Content-Type': 'application/json',
      ...options.headers,
    },
  });
  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(
      `${options.method || 'GET'} ${new URL(url).pathname}: ${response.status} ${payload?.error || 'request failed'}`,
    );
  }
  return payload;
}

function verifyOwnerSummary(summary, seats) {
  const expectedById = new Map(seats.map(seat => [seat.id, seat]));
  if (
    summary.id !== CAMPAIGN_ID ||
    summary.status !== 'open' ||
    Number(summary.frame_count) !== FRAME_COUNT ||
    summary.dataset_manifest_sha256 !== MANIFEST_SHA256 ||
    summary.seats?.length !== REVIEWER_COUNT ||
    summary.seats.some(seat => {
      const expected = expectedById.get(seat.id);
      return (
        !expected ||
        seat.label !== expected.label ||
        seat.status !== 'invited' ||
        seat.opened_at !== null ||
        seat.completed_at !== null ||
        Number(seat.sealed_count) !== 0
      );
    })
  ) {
    throw new Error('new owner capability did not resolve the pristine campaign');
  }
}

async function verifyReviewer(reviewer, expectedSeat) {
  const dataset = await requestJson(
    `${CAMPAIGN_ORIGIN}/api/dataset`,
    reviewer.token,
  );
  if (
    dataset.role !== 'annotate' ||
    dataset.actor !== expectedSeat.label ||
    dataset.frames?.length !== FRAME_COUNT ||
    dataset.frames.some(frame => frame.state !== 'unreviewed') ||
    Number(dataset.counts?.unreviewed) !== FRAME_COUNT ||
    Number(dataset.counts?.independently_verified) !== 0 ||
    dataset.production_cutover_eligible !== false
  ) {
    throw new Error(`${expectedSeat.label} dataset is outside the pristine boundary`);
  }
}

async function verifyLiveCapabilities(bundle) {
  const ownerSummary = await requestJson(
    `${CAMPAIGN_ORIGIN}/api/owner/campaign`,
    bundle.owner.token,
  );
  verifyOwnerSummary(ownerSummary, bundle.before.seats);
  for (const [index, reviewer] of bundle.reviewers.entries()) {
    await verifyReviewer(reviewer, bundle.before.seats[index]);
  }
  const anonymous = await fetch(`${CAMPAIGN_ORIGIN}/api/dataset`);
  if (anonymous.status !== 401) {
    throw new Error(`anonymous dataset returned ${anonymous.status}, expected 401`);
  }
  return anonymous.status;
}

async function writeCompletion(args, bundle, anonymousStatus, resumed) {
  const completePath = path.join(args.output, 'recovery-complete.json');
  if (await fileExists(completePath)) {
    await verifyPrivateMode(completePath, 0o600);
    const existing = JSON.parse(await readFile(completePath, 'utf8'));
    if (
      existing.schema_version !== PLAN_SCHEMA_VERSION ||
      existing.campaign_id !== CAMPAIGN_ID ||
      existing.apply_sql_sha256 !== bundle.plan.apply_sql_sha256 ||
      existing.pristine_campaign_verified !== true
    ) {
      throw new Error('existing recovery completion receipt is invalid');
    }
    return false;
  }
  await writePrivateAtomicExclusive(
    completePath,
    `${JSON.stringify({
      schema_version: PLAN_SCHEMA_VERSION,
      campaign_id: CAMPAIGN_ID,
      campaign_origin: CAMPAIGN_ORIGIN,
      database_name: DATABASE_NAME,
      database_id: DATABASE_ID,
      manifest_sha256: MANIFEST_SHA256,
      authorization_sha256: AUTHORIZATION_SHA256,
      apply_sql_sha256: bundle.plan.apply_sql_sha256,
      completed_at: new Date().toISOString(),
      resumed,
      pristine_campaign_verified: true,
      seats_remain_invited_and_unopened: true,
      owner_capability_rotated_in_place: true,
      reviewer_capabilities_rotated_in_place: REVIEWER_COUNT,
      old_capability_hashes_replaced: REVIEWER_COUNT + 1,
      new_capabilities_verified: REVIEWER_COUNT + 1,
      anonymous_dataset_status: anonymousStatus,
      private_output_directory: args.output,
      private_directory_mode: '0700',
      private_file_mode: '0600',
      operational_rate_limit_rows_may_increment_during_verification: true,
      raw_capabilities_printed: false,
      human_review_claimed: false,
    }, null, 2)}\n`,
  );
  return true;
}

async function main() {
  let args;
  try {
    args = argumentsFrom(process.argv.slice(2));
  } catch (error) {
    usage(error.message);
  }

  // The repository-pinned target is validated before local output or remote access.
  await validateConfig(args.config);
  validateWranglerVersion(args.wrangler);

  let bundle;
  let state;
  if (args.resume) {
    bundle = await loadBundle(args);
    const currentResult = wranglerSql(args, snapshotSql(bundle.plan.audit));
    const current = validateSnapshot(currentResult);
    state = classifyCapabilityState(current, bundle);
    if (state === 'new') {
      verifyAuditSnapshot(currentResult, bundle.before, bundle.plan);
    }
  } else {
    const before = validateSnapshot(wranglerSql(args, snapshotSql()));
    if (await fileExists(args.output)) {
      throw new Error(
        'private recovery output already exists; use --resume true only for this saved plan',
      );
    }
    await createBundle(args, before);
    bundle = await loadBundle(args);
    state = 'old';
  }

  if (state === 'old') {
    wranglerFile(args, bundle.applyPath);
  }

  const afterApplyResult = wranglerSql(args, snapshotSql(bundle.plan.audit));
  const afterApply = validateSnapshot(afterApplyResult);
  if (classifyCapabilityState(afterApply, bundle) !== 'new') {
    throw new Error('remote recovery did not reach the complete new hash state');
  }
  verifyAuditSnapshot(afterApplyResult, bundle.before, bundle.plan);

  const anonymousStatus = await verifyLiveCapabilities(bundle);

  // The API checks above must not mark reviewer seats opened.
  const finalResult = wranglerSql(args, snapshotSql(bundle.plan.audit));
  const finalSnapshot = validateSnapshot(finalResult);
  if (classifyCapabilityState(finalSnapshot, bundle) !== 'new') {
    throw new Error('remote capability state changed during verification');
  }
  verifyAuditSnapshot(finalResult, bundle.before, bundle.plan);

  const receiptCreated = await writeCompletion(
    args,
    bundle,
    anonymousStatus,
    args.resume,
  );

  console.log(JSON.stringify({
    campaign_id: CAMPAIGN_ID,
    recovery_state_before_apply: state,
    owner_capabilities_rotated: 1,
    reviewer_capabilities_rotated: REVIEWER_COUNT,
    new_capabilities_verified: REVIEWER_COUNT + 1,
    seats_remain_invited_and_unopened: true,
    authored_state_mutated: false,
    recovery_receipt_created: receiptCreated,
    private_output_directory: args.output,
    raw_capabilities_printed: false,
  }, null, 2));
}

if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
  main().catch(error => {
    console.error(error.message);
    process.exit(1);
  });
}
