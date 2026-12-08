#!/usr/bin/env node

import { readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import process from 'node:process';

function usage(message) {
  if (message) console.error(message);
  console.error(
    'usage: create-reviewer-seats.mjs --invites <private-invites.json> --count <2-5>',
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
  if (!values.invites) usage('--invites is required');
  const count = Number(values.count);
  if (!Number.isInteger(count) || count < 2 || count > 5) {
    usage('--count must be an integer from 2 through 5');
  }
  return { invites: path.resolve(values.invites), count };
}

function capability(urlText, expectedPath) {
  const url = new URL(urlText);
  if (url.protocol !== 'https:' || url.pathname !== expectedPath) {
    throw new Error(`capability URL must use HTTPS and ${expectedPath}`);
  }
  const fragment = new URLSearchParams(url.hash.slice(1));
  const token = fragment.get('token');
  if (!token || token.length < 40) throw new Error('capability URL is missing its token');
  return { origin: url.origin, token };
}

async function requestJson(url, token, options = {}) {
  const response = await fetch(url, {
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
    throw new Error(`${options.method || 'GET'} ${new URL(url).pathname}: ${response.status} ${payload?.error || 'request failed'}`);
  }
  return payload;
}

async function main() {
  const args = argumentsFrom(process.argv.slice(2));
  const document = JSON.parse(await readFile(args.invites, 'utf8'));
  if (!Array.isArray(document.reviewer_urls)) {
    throw new Error('invites document is missing reviewer_urls');
  }
  if (document.reviewer_urls.length > args.count) {
    throw new Error('invites document already contains more seats than the requested target');
  }
  const owner = capability(document.owner_url, '/owner');
  for (const reviewerUrl of document.reviewer_urls) {
    const reviewer = capability(reviewerUrl, '/review');
    if (reviewer.origin !== owner.origin) {
      throw new Error('stored reviewer capability does not share the owner origin');
    }
  }

  const summary = await requestJson(
    `${owner.origin}/api/owner/campaign`,
    owner.token,
  );
  if (summary.id !== document.campaign_id) {
    throw new Error('owner capability does not belong to the prepared campaign');
  }
  if (summary.status !== 'open') throw new Error('campaign is not open');
  if (summary.seats.length !== document.reviewer_urls.length) {
    throw new Error(
      'remote seat count differs from the private invitation file; stop before losing a capability',
    );
  }

  while (document.reviewer_urls.length < args.count) {
    const seat = await requestJson(
      `${owner.origin}/api/owner/seats`,
      owner.token,
      {
        method: 'POST',
        body: JSON.stringify({ display_name: null }),
      },
    );
    capability(seat.invite_url, '/review');
    document.reviewer_urls.push(seat.invite_url);
    await writeFile(args.invites, `${JSON.stringify(document, null, 2)}\n`, {
      mode: 0o600,
    });
  }

  const kitDirectory = path.dirname(args.invites);
  await writeFile(
    path.join(kitDirectory, 'owner-dashboard.txt'),
    [
      'Film Room Vision Review — private campaign owner',
      '',
      'Use this link only to monitor invitation state, progress, the blind gate, and revealed results.',
      'Do not send it to a reviewer.',
      '',
      document.owner_url,
      '',
    ].join('\n'),
    { mode: 0o600 },
  );
  await Promise.all(document.reviewer_urls.map((reviewerUrl, index) => writeFile(
    path.join(kitDirectory, `reviewer-${index + 1}.txt`),
    [
      'Film Room Vision Review — private reviewer seat',
      '',
      'Please independently label 30 still frames using only what the pixels show.',
      'Your progress saves to this private seat. Do not forward the link or compare answers with another reviewer before the panel closes.',
      '',
      reviewerUrl,
      '',
    ].join('\n'),
    { mode: 0o600 },
  )));

  console.log(JSON.stringify({
    campaign_id: document.campaign_id,
    reviewer_seats: document.reviewer_urls.length,
    invitation_file: args.invites,
    private_share_files: document.reviewer_urls.length,
    raw_capabilities_printed: false,
  }, null, 2));
}

main().catch(error => {
  console.error(error.message);
  process.exit(1);
});
