#!/usr/bin/env node

import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import process from 'node:process';

function usage(message) {
  if (message) console.error(message);
  console.error(
    'usage: verify-remote-campaign.mjs --invites <private-invites.json> --uploads <upload-plan.json>',
  );
  process.exit(2);
}

function argumentsFrom(argv) {
  const values = {};
  for (let index = 0; index < argv.length; index += 2) {
    const name = argv[index];
    const value = argv[index + 1];
    if (!name?.startsWith('--') || value === undefined) usage('arguments must be name/value pairs');
    values[name.slice(2)] = value;
  }
  if (!values.invites || !values.uploads) usage('--invites and --uploads are required');
  return {
    invites: path.resolve(values.invites),
    uploads: path.resolve(values.uploads),
  };
}

function capability(urlText, expectedPath) {
  const url = new URL(urlText);
  if (url.protocol !== 'https:' || url.pathname !== expectedPath) {
    throw new Error(`capability URL must use HTTPS and ${expectedPath}`);
  }
  const token = new URLSearchParams(url.hash.slice(1)).get('token');
  if (!token) throw new Error('capability URL is missing its token');
  return { origin: url.origin, token };
}

async function request(url, token, options = {}) {
  const headers = new Headers(options.headers);
  if (token) headers.set('Authorization', `Bearer ${token}`);
  return fetch(url, {
    ...options,
    headers,
  });
}

async function json(url, token) {
  const response = await request(url, token);
  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(`GET ${new URL(url).pathname}: ${response.status} ${payload?.error || 'request failed'}`);
  }
  return payload;
}

function sha256(bytes) {
  return createHash('sha256').update(bytes).digest('hex');
}

async function main() {
  const args = argumentsFrom(process.argv.slice(2));
  const invites = JSON.parse(await readFile(args.invites, 'utf8'));
  const uploads = JSON.parse(await readFile(args.uploads, 'utf8'));
  if (invites.campaign_id !== uploads.campaign_id) {
    throw new Error('invitation and upload plans identify different campaigns');
  }
  if (!Array.isArray(invites.reviewer_urls) || invites.reviewer_urls.length < 2) {
    throw new Error('at least two reviewer capabilities are required');
  }
  if (!Array.isArray(uploads.uploads) || uploads.uploads.length !== 30) {
    throw new Error('upload plan must contain exactly 30 frames');
  }

  const owner = capability(invites.owner_url, '/owner');
  const unauthenticated = await request(`${owner.origin}/api/dataset`, null);
  if (unauthenticated.status !== 401) {
    throw new Error(`unauthenticated dataset returned ${unauthenticated.status}, expected 401`);
  }
  const ownerDataset = await request(`${owner.origin}/api/dataset`, owner.token);
  if (ownerDataset.status !== 403) {
    throw new Error(`owner dataset returned ${ownerDataset.status}, expected 403`);
  }

  const ownerSummary = await json(`${owner.origin}/api/owner/campaign`, owner.token);
  if (
    ownerSummary.id !== invites.campaign_id ||
    ownerSummary.status !== 'open' ||
    ownerSummary.frame_count !== 30 ||
    ownerSummary.seats.length !== invites.reviewer_urls.length ||
    ownerSummary.seats.some(seat => seat.status !== 'invited' || seat.sealed_count !== 0)
  ) {
    throw new Error('owner pre-reveal summary does not match the pristine invitation boundary');
  }
  const ownerPayload = JSON.stringify(ownerSummary);
  for (const forbidden of ['scene_state', 'ball_state', 'pose_targets', 'objects']) {
    if (ownerPayload.includes(forbidden)) {
      throw new Error(`owner pre-reveal summary leaks ${forbidden}`);
    }
  }

  const firstUpload = uploads.uploads[0];
  const seatIds = new Set();
  for (const reviewerUrl of invites.reviewer_urls) {
    const reviewer = capability(reviewerUrl, '/review');
    if (reviewer.origin !== owner.origin) throw new Error('reviewer origin differs from owner origin');
    const dataset = await json(`${reviewer.origin}/api/dataset`, reviewer.token);
    if (
      dataset.frames?.length !== 30 ||
      dataset.frames[0]?.frame_id !== firstUpload.frame_id ||
      dataset.frames.some(frame => frame.state !== 'unreviewed')
    ) {
      throw new Error('reviewer dataset is not the pristine 30-frame assignment');
    }
    const annotation = await json(
      `${reviewer.origin}/api/annotation/${encodeURIComponent(firstUpload.frame_id)}`,
      reviewer.token,
    );
    if (
      annotation.frame?.frame_id !== firstUpload.frame_id ||
      annotation.workflow?.state !== 'unreviewed' ||
      annotation.attempts?.length !== 0
    ) {
      throw new Error('reviewer annotation is not pristine');
    }
    const frameResponse = await request(
      `${reviewer.origin}/api/frame/${encodeURIComponent(firstUpload.frame_id)}`,
      reviewer.token,
    );
    if (!frameResponse.ok) throw new Error(`private frame returned ${frameResponse.status}`);
    if (sha256(Buffer.from(await frameResponse.arrayBuffer())) !== firstUpload.frame_sha256) {
      throw new Error('private frame bytes differ from the authorized source');
    }
    const seatIdentity = `${dataset.dataset_id}:${dataset.frames.length}:${reviewer.token}`;
    seatIds.add(sha256(seatIdentity).slice(0, 16));
  }
  if (seatIds.size !== invites.reviewer_urls.length) {
    throw new Error('reviewer capabilities are not distinct');
  }

  console.log(JSON.stringify({
    campaign_id: invites.campaign_id,
    reviewer_seats: invites.reviewer_urls.length,
    frames_per_seat: 30,
    first_frame_sha256: firstUpload.frame_sha256,
    invitation_state: 'invited',
    authored_attempts: 0,
    raw_capabilities_printed: false,
  }, null, 2));
}

main().catch(error => {
  console.error(error.message);
  process.exit(1);
});
