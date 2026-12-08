#!/usr/bin/env node

import { readFile, stat } from 'node:fs/promises';
import path from 'node:path';
import process from 'node:process';
import { fileURLToPath } from 'node:url';

import {
  CAMPAIGN_ID,
  CAMPAIGN_ORIGIN,
  FRAME_COUNT,
  MANIFEST_SHA256,
  writePrivateAtomicExclusive,
} from './recover-campaign-invites.mjs';

const EXPECTED_HISTORY = Object.freeze([
  ['Reviewer 1', 'removed', 0],
  ['Reviewer 2', 'removed', 0],
  ['Reviewer 3', 'removed', 0],
  ['Reviewer 4', 'complete', FRAME_COUNT],
]);

function usage(message) {
  if (message) console.error(message);
  console.error(
    'usage: create-next-reviewer-seat.mjs --invites <private-invites.json> --output <private-reviewer-next.txt>',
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
  const extras = Object.keys(values).filter(name => !['invites', 'output'].includes(name));
  if (extras.length) throw new Error(`unsupported arguments: ${extras.join(', ')}`);
  if (!values.invites || !values.output) {
    throw new Error('--invites and --output are required');
  }
  const invites = path.resolve(values.invites);
  const output = path.resolve(values.output);
  const directory = path.dirname(invites);
  if (
    path.basename(invites) !== 'invites.json' ||
    path.basename(directory) !== 'court-calibration-panel-01' ||
    path.basename(path.dirname(directory)) !== 'vision-review' ||
    path.basename(path.dirname(path.dirname(directory))) !== 'data'
  ) {
    throw new Error('--invites must identify data/vision-review/court-calibration-panel-01/invites.json');
  }
  if (path.dirname(output) !== directory || path.basename(output) !== 'reviewer-next.txt') {
    throw new Error('--output must be reviewer-next.txt beside the private invitation file');
  }
  return { invites, output };
}

function privateMode(mode) {
  return mode & 0o777;
}

async function assertPrivateInputs(invites, output) {
  const directory = path.dirname(invites);
  const directoryStat = await stat(directory);
  if (!directoryStat.isDirectory() || privateMode(directoryStat.mode) !== 0o700) {
    throw new Error('private campaign directory must exist with mode 0700');
  }
  const invitesStat = await stat(invites);
  if (!invitesStat.isFile() || privateMode(invitesStat.mode) !== 0o600) {
    throw new Error('private invitation file must exist with mode 0600');
  }
  try {
    await stat(output);
  } catch (error) {
    if (error.code === 'ENOENT') return;
    throw error;
  }
  throw new Error('private reviewer-next.txt already exists; no overwrite is allowed');
}

export function capability(urlText, expectedPath) {
  const url = new URL(urlText);
  if (
    url.origin !== CAMPAIGN_ORIGIN ||
    url.pathname !== expectedPath ||
    url.search !== ''
  ) {
    throw new Error(`capability URL must use ${CAMPAIGN_ORIGIN}${expectedPath}`);
  }
  const fragment = new URLSearchParams(url.hash.slice(1));
  const token = fragment.get('token');
  if (!token || token.length < 40 || fragment.size !== 1) {
    throw new Error('capability URL is missing its sole token');
  }
  return { origin: url.origin, token };
}

async function requestJson(fetchImpl, url, token, options = {}) {
  const response = await fetchImpl(url, {
    ...options,
    headers: {
      Authorization: `Bearer ${token}`,
      Origin: new URL(url).origin,
      'Content-Type': 'application/json',
      ...options.headers,
    },
  });
  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(
      `${options.method || 'GET'} ${new URL(url).pathname}: ` +
      `${response.status} ${payload?.error || 'request failed'}`,
    );
  }
  return payload;
}

function exactCampaign(summary) {
  return Boolean(
    summary &&
    summary.id === CAMPAIGN_ID &&
    summary.dataset_manifest_sha256 === MANIFEST_SHA256 &&
    Number(summary.frame_count) === FRAME_COUNT &&
    summary.status === 'open' &&
    Array.isArray(summary.seats),
  );
}

export function validateBefore(summary) {
  if (!exactCampaign(summary)) {
    throw new Error('owner summary is outside the exact open calibration campaign');
  }
  if (
    summary.active_seats !== 1 ||
    summary.sealed_assignments !== FRAME_COUNT ||
    summary.total_assignments !== FRAME_COUNT ||
    summary.gate?.ready !== false ||
    summary.seats.length !== EXPECTED_HISTORY.length
  ) {
    throw new Error('campaign is outside the one-complete-seat handoff boundary');
  }
  EXPECTED_HISTORY.forEach(([label, status, sealed], index) => {
    const seat = summary.seats[index];
    if (
      seat?.label !== label ||
      seat.status !== status ||
      Number(seat.sealed_count) !== sealed
    ) {
      throw new Error('reviewer history is outside the one-complete-seat handoff boundary');
    }
  });
  return summary.seats[3];
}

export function validateAfter(summary, created) {
  if (!exactCampaign(summary)) {
    throw new Error('post-create owner summary is outside the exact open campaign');
  }
  const seat = summary.seats.find(item => item.id === created.id);
  if (
    created.label !== 'Reviewer 5' ||
    !seat ||
    seat.label !== created.label ||
    seat.status !== 'invited' ||
    Number(seat.sealed_count) !== 0 ||
    summary.seats.length !== EXPECTED_HISTORY.length + 1 ||
    summary.active_seats !== 2 ||
    summary.sealed_assignments !== FRAME_COUNT ||
    summary.total_assignments !== FRAME_COUNT * 2 ||
    summary.gate?.ready !== false
  ) {
    throw new Error('new reviewer seat did not reach the exact two-active-seat boundary');
  }
  return seat;
}

function reviewerFile(created) {
  return [
    'Film Room Vision Review — private reviewer seat',
    '',
    `Seat: ${created.label}`,
    '',
    'Please independently label 30 still frames using only what the pixels show.',
    'Your progress saves to this private seat. Do not forward the link or compare answers with another reviewer before the panel closes.',
    '',
    created.invite_url,
    '',
  ].join('\n');
}

export async function createNextReviewer(args, options = {}) {
  const fetchImpl = options.fetchImpl || globalThis.fetch;
  const writePrivate = options.writePrivate || writePrivateAtomicExclusive;
  await assertPrivateInputs(args.invites, args.output);

  const document = JSON.parse(await readFile(args.invites, 'utf8'));
  if (document.campaign_id !== CAMPAIGN_ID) {
    throw new Error('private invitation file identifies a different campaign');
  }
  const owner = capability(document.owner_url, '/owner');
  const summaryUrl = `${owner.origin}/api/owner/campaign`;
  const before = await requestJson(fetchImpl, summaryUrl, owner.token);
  const completedSeat = validateBefore(before);

  const created = await requestJson(
    fetchImpl,
    `${owner.origin}/api/owner/seats`,
    owner.token,
    {
      method: 'POST',
      body: JSON.stringify({ display_name: null }),
    },
  );
  if (
    typeof created?.id !== 'string' ||
    !created.id ||
    typeof created.label !== 'string' ||
    typeof created.invite_url !== 'string'
  ) {
    throw new Error('seat creation response is incomplete');
  }
  capability(created.invite_url, '/review');

  // Persist the only returned raw capability before any postcondition request.
  await writePrivate(args.output, reviewerFile(created));

  try {
    const after = await requestJson(fetchImpl, summaryUrl, owner.token);
    validateAfter(after, created);
  } catch (error) {
    throw new Error(
      `reviewer invite is saved at ${args.output}; reconcile it in the owner dashboard: ${error.message}`,
    );
  }

  return {
    campaign_id: CAMPAIGN_ID,
    retained_completed_seat: completedSeat.label,
    new_reviewer_seat: created.label,
    active_reviewer_seats: 2,
    private_share_file: args.output,
    invitation_file_rewritten: false,
    live_campaign_mutated: true,
    raw_capabilities_printed: false,
  };
}

async function main() {
  let args;
  try {
    args = argumentsFrom(process.argv.slice(2));
  } catch (error) {
    usage(error.message);
  }
  console.log(JSON.stringify(await createNextReviewer(args), null, 2));
}

if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
  main().catch(error => {
    console.error(error.message);
    process.exit(1);
  });
}
