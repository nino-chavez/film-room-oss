import assert from 'node:assert/strict';
import {
  mkdtemp,
  readFile,
  readdir,
  rm,
  stat,
  writeFile,
} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import test from 'node:test';

import {
  AUTHORIZATION_SHA256,
  CAMPAIGN_ID,
  DATABASE_ID,
  DATABASE_NAME,
  MANIFEST_SHA256,
  capabilityHash,
  recoveryApplySql,
  validateConfig,
  validateSnapshot,
  writePrivateAtomicExclusive,
} from '../scripts/recover-campaign-invites.mjs';

const CREATED_AT = '2026-07-29T12:00:00.000Z';
const OLD_OWNER_HASH = 'a'.repeat(64);
const OLD_REVIEWER_HASHES = ['1', '2', '3'].map(value => value.repeat(64));
const NEW_OWNER_HASH = 'b'.repeat(64);
const NEW_REVIEWER_HASHES = ['4', '5', '6'].map(value => value.repeat(64));
const AUDIT_IDS = [
  'audit-recovery-owner-fixed',
  'audit-recovery-reviewer-1-fixed',
  'audit-recovery-reviewer-2-fixed',
  'audit-recovery-reviewer-3-fixed',
];
const migration = await readFile(
  new URL('../migrations/0001_multi_review.sql', import.meta.url),
  'utf8',
);

function snapshot() {
  return [
    {
      results: [
        {
          id: CAMPAIGN_ID,
          status: 'open',
          frame_count: 30,
          dataset_manifest_sha256: MANIFEST_SHA256,
          authorization_sha256: AUTHORIZATION_SHA256,
          frame_rows: 30,
          owner_id: 'owner-1',
          owner_capability_hash: OLD_OWNER_HASH,
          active_owners: 1,
          drafts: 0,
          attempts: 0,
          feedback: 0,
          comparisons: 0,
          adjudications: 0,
        },
      ],
    },
    {
      results: Array.from({ length: 3 }, (_, index) => ({
        id: `seat-${index + 1}`,
        label: `Reviewer ${index + 1}`,
        status: 'invited',
        opened_at: null,
        completed_at: null,
        capability_hash: OLD_REVIEWER_HASHES[index],
      })),
    },
  ];
}

function recoveryInputs() {
  const before = validateSnapshot(snapshot());
  const next = {
    owner: { hash: NEW_OWNER_HASH },
    reviewers: NEW_REVIEWER_HASHES.map(hash => ({ hash })),
  };
  const plan = {
    audit: {
      owner: { id: AUDIT_IDS[0], created_at: CREATED_AT },
      reviewers: AUDIT_IDS.slice(1).map(id => ({ id, created_at: CREATED_AT })),
    },
  };
  return { before, next, plan };
}

function fixtureDatabase() {
  const database = new DatabaseSync(':memory:');
  database.exec(migration);
  database.prepare(`
    INSERT INTO campaigns (
      id,
      slug,
      name,
      dataset_id,
      dataset_manifest_sha256,
      authorization_id,
      authorization_sha256,
      ontology_sha256,
      iaa_policy_sha256,
      policy_id,
      frame_count,
      status,
      created_at
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
  `).run(
    CAMPAIGN_ID,
    'court-calibration-panel-01',
    'Court calibration panel 01',
    'dataset-synthetic-01',
    MANIFEST_SHA256,
    'authorization-synthetic-01',
    AUTHORIZATION_SHA256,
    'c'.repeat(64),
    'd'.repeat(64),
    'policy-synthetic-01',
    30,
    'open',
    CREATED_AT,
  );
  database.prepare(`
    INSERT INTO owner_capabilities (
      id, campaign_id, capability_hash, status, created_at
    ) VALUES (?, ?, ?, 'active', ?)
  `).run('owner-1', CAMPAIGN_ID, OLD_OWNER_HASH, CREATED_AT);
  const insertSeat = database.prepare(`
    INSERT INTO reviewer_seats (
      id, campaign_id, label, capability_hash, status, created_at
    ) VALUES (?, ?, ?, ?, 'invited', ?)
  `);
  OLD_REVIEWER_HASHES.forEach((hash, index) => {
    insertSeat.run(
      `seat-${index + 1}`,
      CAMPAIGN_ID,
      `Reviewer ${index + 1}`,
      hash,
      CREATED_AT,
    );
  });
  const insertFrame = database.prepare(`
    INSERT INTO campaign_frames (
      campaign_id,
      ordinal,
      frame_id,
      split,
      event_alias,
      clip_id,
      phase,
      time_s,
      width,
      height,
      frame_sha256,
      r2_key,
      blind_iaa_required
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
  `);
  for (let ordinal = 1; ordinal <= 30; ordinal += 1) {
    insertFrame.run(
      CAMPAIGN_ID,
      ordinal,
      `frame-${String(ordinal).padStart(2, '0')}`,
      'calibration',
      'synthetic-event',
      `clip-${String(ordinal).padStart(2, '0')}`,
      'synthetic',
      ordinal,
      1280,
      720,
      ordinal.toString(16).padStart(64, '0'),
      `campaign/frame-${String(ordinal).padStart(2, '0')}.jpg`,
      1,
    );
  }
  return database;
}

function applyAsD1Import(database, statement) {
  database.exec('BEGIN IMMEDIATE');
  try {
    database.exec(statement);
    database.exec('COMMIT');
  } catch (error) {
    database.exec('ROLLBACK');
    throw error;
  }
}

function capabilityState(database) {
  return {
    owner: database.prepare(`
        SELECT id, capability_hash
        FROM owner_capabilities
        WHERE campaign_id = ?
        ORDER BY id
      `).all(CAMPAIGN_ID).map(row => ({ ...row })),
    reviewers: database.prepare(`
        SELECT id, capability_hash, status, opened_at, completed_at
        FROM reviewer_seats
        WHERE campaign_id = ?
        ORDER BY label
      `).all(CAMPAIGN_ID).map(row => ({ ...row })),
  };
}

function auditRows(database) {
  return database.prepare(`
    SELECT id, actor_scope, actor_id, event, details_json, created_at
    FROM campaign_audit
    WHERE campaign_id = ?
    ORDER BY id
  `).all(CAMPAIGN_ID).map(row => ({ ...row }));
}

test('recovery accepts only the exact pristine unopened campaign boundary', () => {
  const valid = validateSnapshot(snapshot());
  assert.equal(valid.campaign.id, CAMPAIGN_ID);
  assert.equal(valid.campaign.dataset_manifest_sha256, MANIFEST_SHA256);
  assert.equal(valid.campaign.authorization_sha256, AUTHORIZATION_SHA256);
  assert.equal(valid.campaign.frame_rows, 30);
  assert.equal(valid.seats.length, 3);

  const wrongManifest = snapshot();
  wrongManifest[0].results[0].dataset_manifest_sha256 = 'f'.repeat(64);
  assert.throws(
    () => validateSnapshot(wrongManifest),
    /outside the pristine recovery boundary/,
  );

  const authored = snapshot();
  authored[0].results[0].attempts = 1;
  assert.throws(
    () => validateSnapshot(authored),
    /outside the pristine recovery boundary/,
  );

  const opened = snapshot();
  opened[1].results[0].status = 'opened';
  opened[1].results[0].opened_at = CREATED_AT;
  assert.throws(
    () => validateSnapshot(opened),
    /outside the unopened recovery boundary/,
  );
});

test('recovery SQL atomically rotates all four hashes and writes stable audit rows', () => {
  const database = fixtureDatabase();
  try {
    const { before, next, plan } = recoveryInputs();
    applyAsD1Import(database, recoveryApplySql(before, next, plan));

    const state = capabilityState(database);
    assert.deepEqual(state.owner, [
      { id: 'owner-1', capability_hash: NEW_OWNER_HASH },
    ]);
    assert.deepEqual(
      state.reviewers,
      NEW_REVIEWER_HASHES.map((capability_hash, index) => ({
        id: `seat-${index + 1}`,
        capability_hash,
        status: 'invited',
        opened_at: null,
        completed_at: null,
      })),
    );

    const audits = auditRows(database);
    assert.deepEqual(
      audits.map(row => row.id),
      [...AUDIT_IDS].sort(),
    );
    assert.equal(
      audits.filter(row => row.event === 'owner-capability-recovered').length,
      1,
    );
    assert.equal(
      audits.filter(row => row.event === 'reviewer-capability-recovered').length,
      3,
    );
    assert.ok(audits.every(row => row.actor_scope === 'system'));
    assert.ok(audits.every(row => row.actor_id === null));
    assert.ok(audits.every(row => row.created_at === CREATED_AT));
    assert.ok(
      audits.every(
        row => JSON.parse(row.details_json).raw_capability_stored_remotely === false,
      ),
    );
  } finally {
    database.close();
  }
});

test('authored-state drift fails at apply time and rolls back every recovery write', () => {
  const database = fixtureDatabase();
  try {
    const { before, next, plan } = recoveryInputs();
    const initial = capabilityState(database);
    database.prepare(`
      INSERT INTO reviewer_attempts (
        id,
        campaign_id,
        seat_id,
        frame_id,
        payload_json,
        frame_sha256,
        sealed_at
      ) VALUES (?, ?, ?, ?, ?, ?, ?)
    `).run(
      'attempt-after-snapshot',
      CAMPAIGN_ID,
      'seat-1',
      'frame-01',
      '{}',
      '1'.padStart(64, '0'),
      CREATED_AT,
    );

    assert.throws(() => {
      applyAsD1Import(database, recoveryApplySql(before, next, plan));
    });
    assert.deepEqual(capabilityState(database), initial);
    assert.deepEqual(auditRows(database), []);
  } finally {
    database.close();
  }
});

test('a mixed old/new capability state fails and leaves the mixed state unchanged', () => {
  const database = fixtureDatabase();
  try {
    const { before, next, plan } = recoveryInputs();
    database.prepare(`
      UPDATE reviewer_seats
      SET capability_hash = ?
      WHERE id = 'seat-1'
    `).run(NEW_REVIEWER_HASHES[0]);
    const mixed = capabilityState(database);

    assert.throws(() => {
      applyAsD1Import(database, recoveryApplySql(before, next, plan));
    });
    assert.deepEqual(capabilityState(database), mixed);
    assert.deepEqual(auditRows(database), []);
  } finally {
    database.close();
  }
});

test('replaying the same all-new recovery plan is idempotent', () => {
  const database = fixtureDatabase();
  try {
    const { before, next, plan } = recoveryInputs();
    const statement = recoveryApplySql(before, next, plan);
    applyAsD1Import(database, statement);
    const stateAfterFirstApply = capabilityState(database);
    const auditsAfterFirstApply = auditRows(database);

    applyAsD1Import(database, statement);
    assert.deepEqual(capabilityState(database), stateAfterFirstApply);
    assert.deepEqual(auditRows(database), auditsAfterFirstApply);
    assert.equal(auditsAfterFirstApply.length, 4);
    assert.deepEqual(
      auditsAfterFirstApply.map(row => row.id),
      [...AUDIT_IDS].sort(),
    );
  } finally {
    database.close();
  }
});

test('private recovery writes are mode-0600, atomic, and no-overwrite', async () => {
  const directory = await mkdtemp(path.join(os.tmpdir(), 'film-room-recovery-'));
  try {
    const target = path.join(directory, 'owner-dashboard.txt');
    await writePrivateAtomicExclusive(target, 'first\n');
    assert.equal((await stat(target)).mode & 0o777, 0o600);
    assert.equal(await readFile(target, 'utf8'), 'first\n');

    await assert.rejects(
      writePrivateAtomicExclusive(target, 'second\n'),
      error => error.code === 'EEXIST',
    );
    assert.equal(await readFile(target, 'utf8'), 'first\n');
    assert.deepEqual(await readdir(directory), ['owner-dashboard.txt']);
  } finally {
    await rm(directory, { recursive: true, force: true });
  }
});

test('Wrangler config must bind exactly the recorded worker and D1 database', async () => {
  const directory = await mkdtemp(path.join(os.tmpdir(), 'film-room-config-'));
  try {
    const validPath = path.join(directory, 'valid.json');
    const wrongDatabasePath = path.join(directory, 'wrong-database.json');
    const extraBindingPath = path.join(directory, 'extra-binding.json');
    const valid = {
      name: 'film-room-vision-campaign',
      d1_databases: [
        {
          binding: 'VISION_DB',
          database_name: DATABASE_NAME,
          database_id: DATABASE_ID,
        },
      ],
    };
    await writeFile(validPath, JSON.stringify(valid), { mode: 0o600 });
    await writeFile(
      wrongDatabasePath,
      JSON.stringify({
        ...valid,
        d1_databases: [
          {
            ...valid.d1_databases[0],
            database_id: '00000000-0000-0000-0000-000000000000',
          },
        ],
      }),
      { mode: 0o600 },
    );
    await writeFile(
      extraBindingPath,
      JSON.stringify({
        ...valid,
        d1_databases: [
          ...valid.d1_databases,
          {
            binding: 'OTHER_DB',
            database_name: 'other',
            database_id: '11111111-1111-1111-1111-111111111111',
          },
        ],
      }),
      { mode: 0o600 },
    );

    assert.deepEqual(await validateConfig(validPath), valid);
    await assert.rejects(
      validateConfig(wrongDatabasePath),
      /exact deployed D1 target/,
    );
    await assert.rejects(
      validateConfig(extraBindingPath),
      /exact deployed D1 target/,
    );
  } finally {
    await rm(directory, { recursive: true, force: true });
  }
});

test('capability hashing is deterministic without exposing the raw token', () => {
  const raw = 'A'.repeat(43);
  assert.equal(capabilityHash(raw), capabilityHash(raw));
  assert.match(capabilityHash(raw), /^[a-f0-9]{64}$/);
  assert.notEqual(capabilityHash(raw), raw);
});

test('recovery source records replacements without persisting raw capabilities', async () => {
  const source = await readFile(
    new URL('../scripts/recover-campaign-invites.mjs', import.meta.url),
    'utf8',
  );
  assert.match(source, /owner-capability-recovered/);
  assert.match(source, /reviewer-capability-recovered/);
  assert.match(source, /raw_capability_stored_remotely/);
  assert.doesNotMatch(source, /INSERT INTO owner_capabilities/);
});
