import assert from 'node:assert/strict';
import { chmod, mkdir, mkdtemp, readFile, stat, writeFile } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';

import {
  argumentsFrom,
  createNextReviewer,
  validateAfter,
  validateBefore,
} from '../scripts/create-next-reviewer-seat.mjs';
import {
  CAMPAIGN_ID,
  CAMPAIGN_ORIGIN,
  MANIFEST_SHA256,
} from '../scripts/recover-campaign-invites.mjs';

const OWNER_TOKEN = 'o'.repeat(43);
const REVIEWER_TOKEN = 'r'.repeat(43);

function summaryBefore() {
  return {
    id: CAMPAIGN_ID,
    dataset_manifest_sha256: MANIFEST_SHA256,
    frame_count: 30,
    status: 'open',
    active_seats: 1,
    sealed_assignments: 30,
    total_assignments: 30,
    seats: [
      { id: 'seat-1', label: 'Reviewer 1', status: 'removed', sealed_count: 0 },
      { id: 'seat-2', label: 'Reviewer 2', status: 'removed', sealed_count: 0 },
      { id: 'seat-3', label: 'Reviewer 3', status: 'removed', sealed_count: 0 },
      { id: 'seat-4', label: 'Reviewer 4', status: 'complete', sealed_count: 30 },
    ],
    gate: { ready: false },
  };
}

function createdSeat() {
  return {
    id: 'seat-5',
    label: 'Reviewer 5',
    invite_url: `${CAMPAIGN_ORIGIN}/review#token=${REVIEWER_TOKEN}`,
  };
}

function summaryAfter() {
  const before = summaryBefore();
  return {
    ...before,
    active_seats: 2,
    sealed_assignments: 30,
    total_assignments: 60,
    seats: [
      ...before.seats,
      { id: 'seat-5', label: 'Reviewer 5', status: 'invited', sealed_count: 0 },
    ],
  };
}

function json(payload, status = 200) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

async function privateFixture(t) {
  const root = await mkdtemp(path.join(os.tmpdir(), 'film-room-next-reviewer-'));
  t.after(async () => {
    const { rm } = await import('node:fs/promises');
    await rm(root, { recursive: true, force: true });
  });
  const directory = path.join(
    root,
    'data',
    'vision-review',
    'court-calibration-panel-01',
  );
  await mkdir(directory, { recursive: true, mode: 0o700 });
  await chmod(directory, 0o700);
  const invites = path.join(directory, 'invites.json');
  const output = path.join(directory, 'reviewer-next.txt');
  await writeFile(invites, `${JSON.stringify({
    campaign_id: CAMPAIGN_ID,
    owner_url: `${CAMPAIGN_ORIGIN}/owner#token=${OWNER_TOKEN}`,
    reviewer_urls: [],
  })}\n`, { mode: 0o600 });
  await chmod(invites, 0o600);
  return { invites, output };
}

function successfulFetch(calls) {
  const responses = [summaryBefore(), createdSeat(), summaryAfter()];
  return async (url, options = {}) => {
    calls.push({ url, options });
    return json(responses.shift());
  };
}

test('arguments pin the output beside the exact private campaign kit', () => {
  const base = '/tmp/example/data/vision-review/court-calibration-panel-01';
  assert.deepEqual(argumentsFrom([
    '--invites', `${base}/invites.json`,
    '--output', `${base}/reviewer-next.txt`,
  ]), {
    invites: `${base}/invites.json`,
    output: `${base}/reviewer-next.txt`,
  });
  assert.throws(
    () => argumentsFrom([
      '--invites', `${base}/invites.json`,
      '--output', `${base}/reviewer-5.txt`,
    ]),
    /reviewer-next\.txt/,
  );
});

test('one-complete-seat validators reject drift and accept the exact transition', () => {
  assert.equal(validateBefore(summaryBefore()).label, 'Reviewer 4');
  assert.equal(validateAfter(summaryAfter(), createdSeat()).label, 'Reviewer 5');

  const wrongHistory = summaryBefore();
  wrongHistory.seats[0] = { ...wrongHistory.seats[0], status: 'complete' };
  assert.throws(() => validateBefore(wrongHistory), /reviewer history/);

  const tooManyActive = summaryAfter();
  tooManyActive.active_seats = 3;
  assert.throws(
    () => validateAfter(tooManyActive, createdSeat()),
    /two-active-seat boundary/,
  );
});

test('next reviewer link is privately persisted before remote postcondition review', async t => {
  const args = await privateFixture(t);
  const calls = [];
  const result = await createNextReviewer(args, {
    fetchImpl: successfulFetch(calls),
  });

  assert.equal(calls.length, 3);
  assert.equal(calls[0].url, `${CAMPAIGN_ORIGIN}/api/owner/campaign`);
  assert.equal(calls[1].url, `${CAMPAIGN_ORIGIN}/api/owner/seats`);
  assert.equal(calls[1].options.method, 'POST');
  assert.equal(calls[1].options.body, JSON.stringify({ display_name: null }));
  assert.equal(calls[1].options.headers.Authorization, `Bearer ${OWNER_TOKEN}`);
  assert.equal(calls[2].url, `${CAMPAIGN_ORIGIN}/api/owner/campaign`);

  const output = await readFile(args.output, 'utf8');
  assert.match(output, /Seat: Reviewer 5/);
  assert.match(output, new RegExp(REVIEWER_TOKEN));
  assert.doesNotMatch(output, new RegExp(OWNER_TOKEN));
  assert.equal((await stat(args.output)).mode & 0o777, 0o600);
  assert.deepEqual(result, {
    campaign_id: CAMPAIGN_ID,
    retained_completed_seat: 'Reviewer 4',
    new_reviewer_seat: 'Reviewer 5',
    active_reviewer_seats: 2,
    private_share_file: args.output,
    invitation_file_rewritten: false,
    live_campaign_mutated: true,
    raw_capabilities_printed: false,
  });
});

test('precondition drift writes nothing and makes no mutation request', async t => {
  const args = await privateFixture(t);
  const calls = [];
  const drifted = summaryBefore();
  drifted.status = 'closed';
  await assert.rejects(
    createNextReviewer(args, {
      fetchImpl: async (url, options = {}) => {
        calls.push({ url, options });
        return json(drifted);
      },
    }),
    /outside the exact open calibration campaign/,
  );
  assert.equal(calls.length, 1);
  await assert.rejects(stat(args.output), error => error.code === 'ENOENT');
});

test('postcondition failure keeps the only returned invite for reconciliation', async t => {
  const args = await privateFixture(t);
  const responses = [summaryBefore(), createdSeat(), summaryBefore()];
  await assert.rejects(
    createNextReviewer(args, {
      fetchImpl: async () => json(responses.shift()),
    }),
    error =>
      error.message.includes(`reviewer invite is saved at ${args.output}`) &&
      error.message.includes('reconcile it in the owner dashboard'),
  );
  const output = await readFile(args.output, 'utf8');
  assert.match(output, new RegExp(REVIEWER_TOKEN));
});

test('existing output blocks before any remote request', async t => {
  const args = await privateFixture(t);
  await writeFile(args.output, 'keep me\n', { mode: 0o600 });
  let requests = 0;
  await assert.rejects(
    createNextReviewer(args, {
      fetchImpl: async () => {
        requests += 1;
        return json({});
      },
    }),
    /no overwrite is allowed/,
  );
  assert.equal(requests, 0);
  assert.equal(await readFile(args.output, 'utf8'), 'keep me\n');
});
