#!/usr/bin/env node

import { createHash, randomBytes, randomUUID } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import process from 'node:process';

const EXPECTED_MANIFEST_SHA256 =
  '7783bfa0c857e0fa7ec73f602c939bc986388127258bb5ee82ad98980c99b255';
const EXPECTED_AUTHORIZATION_SHA256 =
  'e3b5fddaac6611317c365c57f7eafc184360be2ff67bef1075411fea40575096';
const EXPECTED_FRAME_COUNT = 30;

function usage(message) {
  if (message) console.error(message);
  console.error(
    'usage: prepare-campaign.mjs --workspace <authorized-root> --output <private-output> --base-url <https-origin>',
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
  for (const required of ['workspace', 'output', 'base-url']) {
    if (!values[required]) usage(`--${required} is required`);
  }
  return values;
}

function sha256(bytes) {
  return createHash('sha256').update(bytes).digest('hex');
}

function sql(value) {
  if (value === null || value === undefined) return 'NULL';
  if (typeof value === 'number') {
    if (!Number.isFinite(value)) throw new Error('SQL number is not finite');
    return String(value);
  }
  return `'${String(value).replaceAll("'", "''")}'`;
}

function token() {
  return randomBytes(32).toString('base64url');
}

function pristineAnnotation(document, frameId) {
  return (
    document.frame_id === frameId &&
    document.revision === 0 &&
    document.workflow?.state === 'unreviewed' &&
    document.workflow?.round === 1 &&
    document.workflow?.canonical_attempt_id === null &&
    Array.isArray(document.attempts) &&
    document.attempts.length === 0 &&
    Array.isArray(document.comparisons) &&
    document.comparisons.length === 0 &&
    Array.isArray(document.resolutions) &&
    document.resolutions.length === 0 &&
    Array.isArray(document.audit) &&
    document.audit.length === 0
  );
}

async function main() {
  const args = argumentsFrom(process.argv.slice(2));
  const workspace = path.resolve(args.workspace);
  const output = path.resolve(args.output);
  const baseUrl = new URL(args['base-url']);
  if (baseUrl.protocol !== 'https:' || baseUrl.pathname !== '/') {
    throw new Error('--base-url must be one exact HTTPS origin');
  }

  const manifestBytes = await readFile(path.join(workspace, 'manifest.json'));
  const manifestSha256 = sha256(manifestBytes);
  if (manifestSha256 !== EXPECTED_MANIFEST_SHA256) {
    throw new Error(`manifest boundary mismatch: ${manifestSha256}`);
  }
  const manifest = JSON.parse(manifestBytes);
  if (
    manifest.schema_version !== 2 ||
    manifest.frames?.length !== EXPECTED_FRAME_COUNT ||
    manifest.production_cutover_eligible !== false ||
    manifest.calibration_exercise !== true
  ) {
    throw new Error('manifest is not the authorized 30-frame calibration exercise');
  }

  const authorizationBytes = await readFile(path.join(workspace, manifest.authorization_path));
  const authorizationSha256 = sha256(authorizationBytes);
  if (
    authorizationSha256 !== EXPECTED_AUTHORIZATION_SHA256 ||
    authorizationSha256 !== manifest.authorization_sha256
  ) {
    throw new Error(`authorization boundary mismatch: ${authorizationSha256}`);
  }
  const authorization = JSON.parse(authorizationBytes);
  if (
    authorization.dataset_id !== manifest.dataset_id ||
    authorization.scopes?.human_annotation !== 'allowed' ||
    authorization.scopes?.third_party_transfer !== 'allowed'
  ) {
    throw new Error('authorization does not allow remote human annotation');
  }

  for (const [fileField, hashField] of [
    ['ontology_path', 'ontology_sha256'],
    ['iaa_policy_path', 'iaa_policy_sha256'],
  ]) {
    const bytes = await readFile(path.join(workspace, manifest[fileField]));
    if (sha256(bytes) !== manifest[hashField]) {
      throw new Error(`${fileField} does not match ${hashField}`);
    }
  }

  const uploads = [];
  for (const frame of manifest.frames) {
    if (
      frame.split !== 'train' ||
      frame.blind_iaa_required !== true ||
      frame.comparator_labels_imported !== false
    ) {
      throw new Error(`frame ${frame.frame_id} is outside the calibration boundary`);
    }
    const imagePath = path.resolve(workspace, frame.image_path);
    const annotationPath = path.resolve(workspace, frame.annotation_path);
    if (
      !imagePath.startsWith(`${workspace}${path.sep}`) ||
      !annotationPath.startsWith(`${workspace}${path.sep}`)
    ) {
      throw new Error(`frame ${frame.frame_id} escapes the authorized workspace`);
    }
    const imageBytes = await readFile(imagePath);
    if (sha256(imageBytes) !== frame.frame_sha256) {
      throw new Error(`frame ${frame.frame_id} image hash mismatch`);
    }
    const annotation = JSON.parse(await readFile(annotationPath, 'utf8'));
    if (!pristineAnnotation(annotation, frame.frame_id)) {
      throw new Error(`frame ${frame.frame_id} contains prior authored review state`);
    }
    uploads.push({
      frame_id: frame.frame_id,
      frame_sha256: frame.frame_sha256,
      source_path: imagePath,
    });
  }

  const campaignId = `campaign-${randomUUID().replaceAll('-', '')}`;
  const campaignSlug = `court-calibration-${campaignId.slice(-8)}`;
  const ownerToken = token();
  const ownerHash = sha256(ownerToken);
  const createdAt = new Date().toISOString();
  const campaignName = 'Film Room court-vision calibration panel 01';
  const statements = [
    'PRAGMA foreign_keys = ON;',
    `INSERT INTO campaigns (
      id, slug, name, dataset_id, dataset_manifest_sha256,
      authorization_id, authorization_sha256, ontology_sha256,
      iaa_policy_sha256, policy_id, frame_count, status, created_at
    ) VALUES (
      ${sql(campaignId)}, ${sql(campaignSlug)}, ${sql(campaignName)},
      ${sql(manifest.dataset_id)}, ${sql(manifestSha256)},
      ${sql(authorization.authorization_id)}, ${sql(authorizationSha256)},
      ${sql(manifest.ontology_sha256)}, ${sql(manifest.iaa_policy_sha256)},
      'frv-iaa/2', ${manifest.frames.length}, 'open', ${sql(createdAt)}
    );`,
    `INSERT INTO owner_capabilities (
      id, campaign_id, capability_hash, status, created_at
    ) VALUES (
      ${sql(`owner-${randomUUID().replaceAll('-', '')}`)}, ${sql(campaignId)},
      ${sql(ownerHash)}, 'active', ${sql(createdAt)}
    );`,
  ];
  manifest.frames.forEach((frame, ordinal) => {
    const r2Key = `campaigns/${campaignId}/frames/${frame.frame_id}.jpg`;
    uploads[ordinal].r2_key = r2Key;
    statements.push(`INSERT INTO campaign_frames (
      campaign_id, ordinal, frame_id, split, event_alias, clip_id, phase,
      time_s, width, height, frame_sha256, r2_key, blind_iaa_required
    ) VALUES (
      ${sql(campaignId)}, ${ordinal}, ${sql(frame.frame_id)}, ${sql(frame.split)},
      ${sql(frame.event_alias)}, ${sql(frame.clip_id)}, ${sql(frame.phase)},
      ${sql(frame.time_s)}, ${frame.width}, ${frame.height},
      ${sql(frame.frame_sha256)}, ${sql(r2Key)}, 1
    );`);
  });
  statements.push(`INSERT INTO campaign_audit (
    id, campaign_id, actor_scope, actor_id, event, details_json, created_at
  ) VALUES (
    ${sql(`audit-${randomUUID().replaceAll('-', '')}`)}, ${sql(campaignId)},
    'system', NULL, 'campaign-seeded',
    ${sql(JSON.stringify({
      manifest_sha256: manifestSha256,
      authorization_sha256: authorizationSha256,
      frame_count: manifest.frames.length,
      source_annotation_state: 'pristine-unreviewed',
    }))},
    ${sql(createdAt)}
  );`);
  await mkdir(output, { recursive: true, mode: 0o700 });
  const ownerUrl = `${baseUrl.origin}/owner#token=${ownerToken}`;
  await writeFile(path.join(output, 'seed.sql'), `${statements.join('\n')}\n`, {
    mode: 0o600,
  });
  await writeFile(
    path.join(output, 'upload-plan.json'),
    `${JSON.stringify({ campaign_id: campaignId, uploads }, null, 2)}\n`,
    { mode: 0o600 },
  );
  await writeFile(
    path.join(output, 'invites.json'),
    `${JSON.stringify({
      campaign_id: campaignId,
      owner_url: ownerUrl,
      reviewer_urls: [],
      warning: 'Raw capabilities are returned once and are not stored in Cloudflare D1.',
    }, null, 2)}\n`,
    { mode: 0o600 },
  );
  await writeFile(
    path.join(output, 'boundary.json'),
    `${JSON.stringify({
      campaign_id: campaignId,
      dataset_id: manifest.dataset_id,
      manifest_sha256: manifestSha256,
      authorization_id: authorization.authorization_id,
      authorization_sha256: authorizationSha256,
      ontology_sha256: manifest.ontology_sha256,
      iaa_policy_sha256: manifest.iaa_policy_sha256,
      frame_count: manifest.frames.length,
      pristine_annotations: manifest.frames.length,
      prior_attempts_imported: 0,
      generated_at: createdAt,
    }, null, 2)}\n`,
    { mode: 0o600 },
  );
  console.log(JSON.stringify({
    campaign_id: campaignId,
    frame_count: manifest.frames.length,
    manifest_sha256: manifestSha256,
    authorization_sha256: authorizationSha256,
    output,
  }, null, 2));
}

main().catch(error => {
  console.error(error.message);
  process.exit(1);
});
