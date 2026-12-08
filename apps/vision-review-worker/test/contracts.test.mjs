import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import test from 'node:test';

import {
  campaignClient,
  campaignAuthClient,
  inviteOnlyPage,
  ownerPage,
  remoteLabHtml,
  reviewerPage,
} from '../src/pages.mjs';

const appRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

test('all public shells are unlisted and scripts remain external under CSP', async () => {
  for (const document of [inviteOnlyPage, ownerPage, reviewerPage]) {
    assert.match(document, /noindex,nofollow,noarchive/);
    assert.doesNotMatch(document, /<script(?! src=)/);
  }
  const localLab = await readFile(
    path.resolve(appRoot, '..', '..', 'research', 'vision-annotation-v2', 'index.html'),
    'utf8',
  );
  const remote = remoteLabHtml(localLab);
  assert.match(remote, /campaign-auth\.js/);
  assert.match(remote, /private campaign seat/);
  assert.match(remote, /persist server-side/);
  assert.match(remote, /Boxes can overlap/);
  assert.match(remote, /anatomical sides/);
  assert.doesNotMatch(remote, /Local attempts only/);
});

test('campaign auth keeps capabilities in fragments/session state and uses Bearer headers', () => {
  assert.match(campaignAuthClient, /location\.hash/);
  assert.match(campaignAuthClient, /sessionStorage/);
  assert.match(campaignAuthClient, /Authorization/);
  assert.match(campaignAuthClient, /Bearer/);
  assert.doesNotMatch(campaignAuthClient, /localStorage/);
  assert.doesNotMatch(campaignAuthClient, /document\\.cookie/);
});

test('generated browser clients are valid standalone JavaScript', () => {
  assert.doesNotThrow(() => new Function(campaignClient));
  assert.doesNotThrow(() => new Function(campaignAuthClient));
});

test('D1 schema stores hashes, isolates seats, and makes sealed records append-only', async () => {
  const schema = await readFile(path.join(appRoot, 'migrations', '0001_multi_review.sql'), 'utf8');
  assert.match(schema, /capability_hash TEXT NOT NULL UNIQUE/);
  assert.doesNotMatch(schema, /capability_token|raw_token|invite_token/);
  assert.match(schema, /UNIQUE \(campaign_id, seat_id, frame_id\)/);
  assert.match(schema, /CREATE TABLE adjudications/);
  assert.match(schema, /CREATE TABLE reviewer_feedback/);
  assert.match(schema, /CREATE TABLE campaign_audit/);
  assert.match(schema, /FOREIGN KEY \(campaign_id, frame_id\)/);
});

test('remote campaign seed omits transaction statements rejected by D1 import', async () => {
  const preparation = await readFile(
    path.join(appRoot, 'scripts', 'prepare-campaign.mjs'),
    'utf8',
  );
  assert.doesNotMatch(preparation, /BEGIN TRANSACTION|COMMIT;/);
});

test('worker enforces exact origin, private image access, rate limits, and role routes', async () => {
  const worker = await readFile(path.join(appRoot, 'src', 'worker.mjs'), 'utf8');
  assert.match(worker, /exact same-origin Origin required/);
  assert.match(worker, /rate_windows/);
  assert.match(worker, /reviewer or adjudicator capability required/);
  assert.match(worker, /requireRole\(auth, 'owner'\)/);
  assert.match(worker, /sealed attempts are append-only/);
  assert.match(worker, /every active reviewer must seal every assigned frame/);
  assert.doesNotMatch(worker, /Access-Control-Allow-Origin/);
});
