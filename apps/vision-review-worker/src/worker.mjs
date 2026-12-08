import {
  HttpError,
  MAX_BODY_BYTES,
  compareAttempts,
  hashCapability,
  randomToken,
  validateAttempt,
} from './core.mjs';
import {
  campaignAuthClient,
  campaignClient,
  campaignCss,
  inviteOnlyPage,
  ownerPage,
  remoteLabHtml,
  reviewerPage,
} from './pages.mjs';

const ACTIVE_REVIEWER_STATES = ['invited', 'opened', 'complete'];
const SECURITY_HEADERS = {
  'Cache-Control': 'no-store, max-age=0',
  'Content-Security-Policy': [
    "default-src 'self'",
    "base-uri 'none'",
    "connect-src 'self'",
    "font-src 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
    "img-src 'self' data: blob:",
    "object-src 'none'",
    "script-src 'self'",
    "style-src 'self'",
  ].join('; '),
  'Cross-Origin-Opener-Policy': 'same-origin',
  'Cross-Origin-Resource-Policy': 'same-origin',
  'Permissions-Policy': 'camera=(), microphone=(), geolocation=()',
  'Referrer-Policy': 'no-referrer',
  'X-Content-Type-Options': 'nosniff',
  'X-Frame-Options': 'DENY',
  'X-Robots-Tag': 'noindex, nofollow, noarchive',
};

function secure(response) {
  const headers = new Headers(response.headers);
  for (const [name, value] of Object.entries(SECURITY_HEADERS)) headers.set(name, value);
  return new Response(response.body, {
    status: response.status,
    statusText: response.statusText,
    headers,
  });
}

function json(value, status = 200) {
  return secure(new Response(JSON.stringify(value), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Vary': 'Authorization',
    },
  }));
}

function text(value, contentType, status = 200) {
  return secure(new Response(value, {
    status,
    headers: { 'Content-Type': contentType },
  }));
}

function now() {
  return new Date().toISOString();
}

function id(prefix) {
  return `${prefix}-${crypto.randomUUID().replaceAll('-', '')}`;
}

function activeSeatClause(alias = 's') {
  return `${alias}.status IN ('invited','opened','complete')`;
}

async function readJson(request) {
  const contentType = request.headers.get('Content-Type') || '';
  if (!contentType.toLowerCase().startsWith('application/json')) {
    throw new HttpError(415, 'Content-Type must be application/json');
  }
  const declared = Number(request.headers.get('Content-Length') || 0);
  if (declared > MAX_BODY_BYTES) throw new HttpError(413, 'request body is too large');
  const bytes = await request.arrayBuffer();
  if (!bytes.byteLength || bytes.byteLength > MAX_BODY_BYTES) {
    throw new HttpError(400, 'request body size is invalid');
  }
  try {
    return JSON.parse(new TextDecoder().decode(bytes));
  } catch {
    throw new HttpError(400, 'request body must be valid JSON');
  }
}

function requireSameOrigin(request) {
  const origin = request.headers.get('Origin');
  const expected = new URL(request.url).origin;
  if (origin !== expected) throw new HttpError(403, 'exact same-origin Origin required');
}

function tokenFromRequest(request) {
  const authorization = request.headers.get('Authorization') || '';
  const match = authorization.match(/^Bearer ([A-Za-z0-9_-]{43,128})$/);
  if (!match) throw new HttpError(401, 'a valid private capability is required');
  return match[1];
}

async function authenticate(request, env) {
  const capabilityHash = await hashCapability(tokenFromRequest(request));
  const owner = await env.VISION_DB.prepare(`
    SELECT
      'owner' AS role,
      o.id AS actor_id,
      o.campaign_id,
      o.capability_hash,
      c.status AS campaign_status
    FROM owner_capabilities o
    JOIN campaigns c ON c.id = o.campaign_id
    WHERE o.capability_hash = ? AND o.status = 'active'
  `).bind(capabilityHash).first();
  if (owner) {
    await enforceRateLimit(env, owner, 120);
    return owner;
  }
  const reviewer = await env.VISION_DB.prepare(`
    SELECT
      'reviewer' AS role,
      s.id AS actor_id,
      s.campaign_id,
      s.capability_hash,
      s.label,
      s.display_name,
      s.status AS actor_status,
      c.status AS campaign_status
    FROM reviewer_seats s
    JOIN campaigns c ON c.id = s.campaign_id
    WHERE s.capability_hash = ?
      AND s.status IN ('invited', 'opened', 'complete')
  `).bind(capabilityHash).first();
  if (reviewer) {
    await enforceRateLimit(env, reviewer, 360);
    return reviewer;
  }
  const adjudicator = await env.VISION_DB.prepare(`
    SELECT
      'adjudicator' AS role,
      s.id AS actor_id,
      s.campaign_id,
      s.capability_hash,
      s.label,
      s.status AS actor_status,
      c.status AS campaign_status
    FROM adjudicator_seats s
    JOIN campaigns c ON c.id = s.campaign_id
    WHERE s.capability_hash = ?
      AND s.status IN ('invited', 'opened', 'complete')
  `).bind(capabilityHash).first();
  if (adjudicator) {
    await enforceRateLimit(env, adjudicator, 360);
    return adjudicator;
  }
  throw new HttpError(401, 'this private capability is invalid or revoked');
}

async function enforceRateLimit(env, auth, limit) {
  const windowStart = Math.floor(Date.now() / 60_000);
  await env.VISION_DB.prepare(`
    INSERT INTO rate_windows (capability_hash, window_start, request_count)
    VALUES (?, ?, 1)
    ON CONFLICT(capability_hash, window_start)
    DO UPDATE SET request_count = request_count + 1
  `).bind(auth.capability_hash, windowStart).run();
  const row = await env.VISION_DB.prepare(`
    SELECT request_count
    FROM rate_windows
    WHERE capability_hash = ? AND window_start = ?
  `).bind(auth.capability_hash, windowStart).first();
  if ((row?.request_count || 0) > limit) {
    throw new HttpError(429, 'too many requests; wait a minute and try again');
  }
}

function requireRole(auth, role) {
  if (auth.role !== role) throw new HttpError(403, `${role} capability required`);
}

function auditStatement(env, campaignId, scope, actorId, event, details = {}) {
  return env.VISION_DB.prepare(`
    INSERT INTO campaign_audit
      (id, campaign_id, actor_scope, actor_id, event, details_json, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?)
  `).bind(
    id('audit'),
    campaignId,
    scope,
    actorId,
    event,
    JSON.stringify(details),
    now(),
  );
}

async function campaign(auth, env) {
  const row = await env.VISION_DB.prepare(`
    SELECT * FROM campaigns WHERE id = ?
  `).bind(auth.campaign_id).first();
  if (!row) throw new HttpError(404, 'campaign not found');
  return row;
}

async function frameFor(auth, frameId, env) {
  const row = await env.VISION_DB.prepare(`
    SELECT *
    FROM campaign_frames
    WHERE campaign_id = ? AND frame_id = ?
  `).bind(auth.campaign_id, frameId).first();
  if (!row) throw new HttpError(404, 'frame is outside this campaign');
  return row;
}

function framePayload(frame) {
  return {
    frame_id: frame.frame_id,
    split: frame.split,
    event_alias: frame.event_alias,
    clip_id: frame.clip_id,
    phase: frame.phase,
    time_s: frame.time_s,
    width: frame.width,
    height: frame.height,
    image_url: `/api/frame/${encodeURIComponent(frame.frame_id)}`,
  };
}

async function sessionPayload(auth, env) {
  const record = await campaign(auth, env);
  if (auth.role === 'owner') {
    return { role: 'owner', campaign: { id: record.id, name: record.name, status: record.status } };
  }
  if (auth.role === 'adjudicator') {
    return {
      role: 'adjudicator',
      campaign: { id: record.id, name: record.name, status: record.status },
      seat: { id: auth.actor_id, label: auth.label },
    };
  }
  const progress = await env.VISION_DB.prepare(`
    SELECT COUNT(*) AS sealed
    FROM reviewer_attempts
    WHERE campaign_id = ? AND seat_id = ?
  `).bind(auth.campaign_id, auth.actor_id).first();
  const feedback = await env.VISION_DB.prepare(`
    SELECT rating, confusing_text, improvement_text
    FROM reviewer_feedback
    WHERE campaign_id = ? AND seat_id = ?
  `).bind(auth.campaign_id, auth.actor_id).first();
  return {
    role: 'reviewer',
    campaign: { id: record.id, name: record.name, status: record.status },
    seat: {
      id: auth.actor_id,
      label: auth.label,
      display_name: auth.display_name,
      status: auth.actor_status,
    },
    progress: { sealed: progress?.sealed || 0, total: record.frame_count },
    feedback: feedback || null,
  };
}

async function reviewerDataset(auth, env) {
  requireRole(auth, 'reviewer');
  const record = await campaign(auth, env);
  const rows = await env.VISION_DB.prepare(`
    SELECT f.*,
      CASE WHEN a.id IS NULL THEN 0 ELSE 1 END AS sealed
    FROM campaign_frames f
    LEFT JOIN reviewer_attempts a
      ON a.campaign_id = f.campaign_id
      AND a.frame_id = f.frame_id
      AND a.seat_id = ?
    WHERE f.campaign_id = ?
    ORDER BY f.ordinal
  `).bind(auth.actor_id, auth.campaign_id).all();
  const frames = rows.results.map(frame => ({
    ...framePayload(frame),
    state: frame.sealed ? 'independently-verified' : 'unreviewed',
    eligible: record.status === 'open' && !frame.sealed,
    blind_iaa_required: true,
  }));
  const sealed = frames.filter(frame => frame.state === 'independently-verified').length;
  return {
    dataset_id: record.dataset_id,
    production_cutover_eligible: false,
    role: 'annotate',
    actor: auth.label,
    counts: {
      unreviewed: frames.length - sealed,
      independently_verified: sealed,
    },
    split_counts: { train: frames.length },
    frames,
    seat_complete: sealed === frames.length,
  };
}

async function adjudicatorDataset(auth, env) {
  requireRole(auth, 'adjudicator');
  const rows = await env.VISION_DB.prepare(`
    SELECT f.*,
      SUM(CASE WHEN p.agreement = 0 THEN 1 ELSE 0 END) AS disagreement_count,
      CASE WHEN a.id IS NULL THEN 0 ELSE 1 END AS sealed
    FROM campaign_frames f
    JOIN pairwise_comparisons p
      ON p.campaign_id = f.campaign_id AND p.frame_id = f.frame_id
    LEFT JOIN adjudications a
      ON a.campaign_id = f.campaign_id AND a.frame_id = f.frame_id
    WHERE f.campaign_id = ?
    GROUP BY f.frame_id
    HAVING disagreement_count > 0
    ORDER BY f.ordinal
  `).bind(auth.campaign_id).all();
  const frames = rows.results.map(frame => ({
    ...framePayload(frame),
    state: frame.sealed ? 'adjudicated' : 'needs-adjudication',
    eligible: !frame.sealed,
    blind_iaa_required: false,
  }));
  const sealed = frames.filter(frame => frame.state === 'adjudicated').length;
  return {
    dataset_id: `adjudication-${auth.campaign_id}`,
    production_cutover_eligible: false,
    role: 'adjudicate',
    actor: auth.label,
    counts: {
      needs_adjudication: frames.length - sealed,
      adjudicated: sealed,
    },
    split_counts: { train: frames.length },
    frames,
    seat_complete: frames.length > 0 && sealed === frames.length,
  };
}

async function reviewerAnnotation(auth, frame, env) {
  const attempt = await env.VISION_DB.prepare(`
    SELECT * FROM reviewer_attempts
    WHERE campaign_id = ? AND seat_id = ? AND frame_id = ?
  `).bind(auth.campaign_id, auth.actor_id, frame.frame_id).first();
  const draft = await env.VISION_DB.prepare(`
    SELECT revision, payload_json FROM reviewer_drafts
    WHERE campaign_id = ? AND seat_id = ? AND frame_id = ?
  `).bind(auth.campaign_id, auth.actor_id, frame.frame_id).first();
  const attemptRecord = attempt ? {
    attempt_id: attempt.id,
    kind: 'annotation',
    round: 1,
    actor: auth.label,
    submitted_at: attempt.sealed_at,
    ...JSON.parse(attempt.payload_json),
    sealed: true,
  } : null;
  return {
    schema_version: 2,
    document_revision: draft?.revision || 0,
    draft_revision: draft?.revision || 0,
    draft: draft ? JSON.parse(draft.payload_json) : null,
    frame: framePayload(frame),
    role: 'annotate',
    actor: auth.label,
    workflow: {
      state: attempt ? 'independently-verified' : 'unreviewed',
      round: 1,
      blind_iaa_required: true,
      canonical_attempt_id: attempt?.id || null,
    },
    attempts: attemptRecord ? [attemptRecord] : [],
    comparisons: [],
    authorization: { authorization_id: (await campaign(auth, env)).authorization_id },
  };
}

async function adjudicatorAnnotation(auth, frame, env) {
  const reviewerAttempts = await env.VISION_DB.prepare(`
    SELECT a.*, s.label AS actor
    FROM reviewer_attempts a
    JOIN reviewer_seats s ON s.id = a.seat_id
    WHERE a.campaign_id = ? AND a.frame_id = ?
    ORDER BY s.label
  `).bind(auth.campaign_id, frame.frame_id).all();
  const comparisonRows = await env.VISION_DB.prepare(`
    SELECT * FROM pairwise_comparisons
    WHERE campaign_id = ? AND frame_id = ?
    ORDER BY left_seat_id, right_seat_id
  `).bind(auth.campaign_id, frame.frame_id).all();
  if (!comparisonRows.results.some(item => !item.agreement)) {
    throw new HttpError(404, 'frame does not require adjudication');
  }
  const adjudication = await env.VISION_DB.prepare(`
    SELECT * FROM adjudications
    WHERE campaign_id = ? AND frame_id = ?
  `).bind(auth.campaign_id, frame.frame_id).first();
  const draft = await env.VISION_DB.prepare(`
    SELECT revision, payload_json FROM adjudicator_drafts
    WHERE campaign_id = ? AND adjudicator_id = ? AND frame_id = ?
  `).bind(auth.campaign_id, auth.actor_id, frame.frame_id).first();
  const attempts = reviewerAttempts.results.map((item, index) => ({
    attempt_id: item.id,
    kind: index === 0
      ? 'annotation'
      : index === 1
        ? 'blind-verification'
        : 'visible-verification',
    round: 1,
    actor: item.actor,
    submitted_at: item.sealed_at,
    ...JSON.parse(item.payload_json),
    sealed: true,
  }));
  if (adjudication) {
    attempts.push({
      attempt_id: adjudication.id,
      kind: 'adjudication',
      round: 1,
      actor: auth.label,
      submitted_at: adjudication.sealed_at,
      ...JSON.parse(adjudication.payload_json),
      sealed: true,
    });
  }
  const attemptBySeat = new Map(
    reviewerAttempts.results.map(item => [item.seat_id, item.id]),
  );
  const firstPair = new Set(
    reviewerAttempts.results.slice(0, 2).map(item => item.seat_id),
  );
  const comparisons = comparisonRows.results.map(item => ({
    comparison_id: item.id,
    policy_id: 'frv-iaa/2',
    attempt_ids: [
      attemptBySeat.get(item.left_seat_id),
      attemptBySeat.get(item.right_seat_id),
    ],
    computed_at: item.computed_at,
    agreement: Boolean(item.agreement),
    requires_adjudication: !item.agreement,
    details: JSON.parse(item.details_json),
    is_initial_pair:
      firstPair.has(item.left_seat_id) && firstPair.has(item.right_seat_id),
  })).sort((left, right) => Number(left.is_initial_pair) - Number(right.is_initial_pair));
  return {
    schema_version: 2,
    document_revision: draft?.revision || 0,
    draft_revision: draft?.revision || 0,
    draft: draft ? JSON.parse(draft.payload_json) : null,
    frame: framePayload(frame),
    role: 'adjudicate',
    actor: auth.label,
    workflow: {
      state: adjudication ? 'adjudicated' : 'needs-adjudication',
      round: 1,
      blind_iaa_required: false,
      canonical_attempt_id: adjudication?.id || null,
    },
    attempts,
    comparisons,
    authorization: { authorization_id: (await campaign(auth, env)).authorization_id },
  };
}

async function saveDraft(auth, frame, request, env) {
  if (auth.role === 'reviewer' && auth.campaign_status !== 'open') {
    throw new HttpError(409, 'the reviewer panel is closed');
  }
  if (!['reviewer', 'adjudicator'].includes(auth.role)) {
    throw new HttpError(403, 'reviewer or adjudicator capability required');
  }
  const body = await readJson(request);
  if (
    !body ||
    typeof body !== 'object' ||
    Array.isArray(body) ||
    Object.keys(body).sort().join(',') !== 'draft,revision' ||
    !Number.isInteger(body.revision) ||
    body.revision < 0
  ) {
    throw new HttpError(400, 'draft submission requires exact revision and draft fields');
  }
  const validated = validateAttempt(body.draft, frame, { complete: false });
  const table = auth.role === 'reviewer' ? 'reviewer_drafts' : 'adjudicator_drafts';
  const actorColumn = auth.role === 'reviewer' ? 'seat_id' : 'adjudicator_id';
  const prior = await env.VISION_DB.prepare(`
    SELECT revision FROM ${table}
    WHERE campaign_id = ? AND ${actorColumn} = ? AND frame_id = ?
  `).bind(auth.campaign_id, auth.actor_id, frame.frame_id).first();
  const currentRevision = prior?.revision || 0;
  if (body.revision !== currentRevision) {
    throw new HttpError(409, 'draft revision is stale; reload this frame before saving');
  }
  const nextRevision = currentRevision + 1;
  const timestamp = now();
  if (prior) {
    const result = await env.VISION_DB.prepare(`
      UPDATE ${table}
      SET revision = ?, payload_json = ?, updated_at = ?
      WHERE campaign_id = ? AND ${actorColumn} = ? AND frame_id = ? AND revision = ?
    `).bind(
      nextRevision,
      JSON.stringify(validated),
      timestamp,
      auth.campaign_id,
      auth.actor_id,
      frame.frame_id,
      currentRevision,
    ).run();
    if (!result.meta.changes) throw new HttpError(409, 'draft revision changed; reload and retry');
  } else {
    try {
      await env.VISION_DB.prepare(`
        INSERT INTO ${table}
          (campaign_id, ${actorColumn}, frame_id, revision, payload_json, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
      `).bind(
        auth.campaign_id,
        auth.actor_id,
        frame.frame_id,
        nextRevision,
        JSON.stringify(validated),
        timestamp,
      ).run();
    } catch {
      throw new HttpError(409, 'draft was created elsewhere; reload and retry');
    }
  }
  return { revision: nextRevision, updated_at: timestamp };
}

async function sealAttempt(auth, frame, request, env) {
  if (!['reviewer', 'adjudicator'].includes(auth.role)) {
    throw new HttpError(403, 'reviewer or adjudicator capability required');
  }
  if (auth.role === 'reviewer' && auth.campaign_status !== 'open') {
    throw new HttpError(409, 'the reviewer panel is closed');
  }
  const body = await readJson(request);
  if (
    !body ||
    typeof body !== 'object' ||
    Array.isArray(body) ||
    Object.keys(body).sort().join(',') !== 'attempt,revision' ||
    !Number.isInteger(body.revision) ||
    body.revision < 0
  ) {
    throw new HttpError(400, 'attempt submission requires exact revision and attempt fields');
  }
  const validated = validateAttempt(body.attempt, frame, { complete: true });
  const timestamp = now();
  if (auth.role === 'reviewer') {
    const prior = await env.VISION_DB.prepare(`
      SELECT id FROM reviewer_attempts
      WHERE campaign_id = ? AND seat_id = ? AND frame_id = ?
    `).bind(auth.campaign_id, auth.actor_id, frame.frame_id).first();
    if (prior) throw new HttpError(409, 'sealed attempts are append-only and cannot be replaced');
    const draft = await env.VISION_DB.prepare(`
      SELECT revision FROM reviewer_drafts
      WHERE campaign_id = ? AND seat_id = ? AND frame_id = ?
    `).bind(auth.campaign_id, auth.actor_id, frame.frame_id).first();
    if ((draft?.revision || 0) !== body.revision) {
      throw new HttpError(409, 'draft revision is stale; wait for save and retry');
    }
    const attemptId = id('attempt');
    await env.VISION_DB.batch([
      env.VISION_DB.prepare(`
        INSERT INTO reviewer_attempts
          (id, campaign_id, seat_id, frame_id, payload_json, frame_sha256, sealed_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
      `).bind(
        attemptId,
        auth.campaign_id,
        auth.actor_id,
        frame.frame_id,
        JSON.stringify(validated),
        frame.frame_sha256,
        timestamp,
      ),
      env.VISION_DB.prepare(`
        DELETE FROM reviewer_drafts
        WHERE campaign_id = ? AND seat_id = ? AND frame_id = ?
      `).bind(auth.campaign_id, auth.actor_id, frame.frame_id),
      env.VISION_DB.prepare(`
        UPDATE reviewer_seats
        SET
          status = 'opened',
          opened_at = COALESCE(opened_at, ?)
        WHERE id = ? AND status = 'invited'
      `).bind(timestamp, auth.actor_id),
      auditStatement(env, auth.campaign_id, 'reviewer', auth.actor_id, 'attempt-sealed', {
        frame_id: frame.frame_id,
        attempt_id: attemptId,
        frame_sha256: frame.frame_sha256,
      }),
    ]);
    const count = await env.VISION_DB.prepare(`
      SELECT COUNT(*) AS total FROM reviewer_attempts
      WHERE campaign_id = ? AND seat_id = ?
    `).bind(auth.campaign_id, auth.actor_id).first();
    const record = await campaign(auth, env);
    if (count.total === record.frame_count) {
      await env.VISION_DB.batch([
        env.VISION_DB.prepare(`
          UPDATE reviewer_seats SET status = 'complete', completed_at = ?
          WHERE id = ?
        `).bind(timestamp, auth.actor_id),
        auditStatement(env, auth.campaign_id, 'reviewer', auth.actor_id, 'seat-completed', {
          sealed_frames: count.total,
        }),
      ]);
    }
    return reviewerAnnotation(auth, frame, env);
  }

  const prior = await env.VISION_DB.prepare(`
    SELECT id FROM adjudications
    WHERE campaign_id = ? AND frame_id = ?
  `).bind(auth.campaign_id, frame.frame_id).first();
  if (prior) throw new HttpError(409, 'adjudications are append-only and cannot be replaced');
  const disagreement = await env.VISION_DB.prepare(`
    SELECT COUNT(*) AS total
    FROM pairwise_comparisons
    WHERE campaign_id = ? AND frame_id = ? AND agreement = 0
  `).bind(auth.campaign_id, frame.frame_id).first();
  if (!disagreement.total) throw new HttpError(409, 'frame does not require adjudication');
  const draft = await env.VISION_DB.prepare(`
    SELECT revision FROM adjudicator_drafts
    WHERE campaign_id = ? AND adjudicator_id = ? AND frame_id = ?
  `).bind(auth.campaign_id, auth.actor_id, frame.frame_id).first();
  if ((draft?.revision || 0) !== body.revision) {
    throw new HttpError(409, 'draft revision is stale; wait for save and retry');
  }
  const adjudicationId = id('adjudication');
  await env.VISION_DB.batch([
    env.VISION_DB.prepare(`
      INSERT INTO adjudications
        (id, campaign_id, adjudicator_id, frame_id, payload_json, frame_sha256, sealed_at)
      VALUES (?, ?, ?, ?, ?, ?, ?)
    `).bind(
      adjudicationId,
      auth.campaign_id,
      auth.actor_id,
      frame.frame_id,
      JSON.stringify(validated),
      frame.frame_sha256,
      timestamp,
    ),
    env.VISION_DB.prepare(`
      DELETE FROM adjudicator_drafts
      WHERE campaign_id = ? AND adjudicator_id = ? AND frame_id = ?
    `).bind(auth.campaign_id, auth.actor_id, frame.frame_id),
    auditStatement(env, auth.campaign_id, 'adjudicator', auth.actor_id, 'adjudication-sealed', {
      frame_id: frame.frame_id,
      adjudication_id: adjudicationId,
    }),
  ]);
  const totals = await env.VISION_DB.prepare(`
    SELECT
      (SELECT COUNT(DISTINCT frame_id)
       FROM pairwise_comparisons
       WHERE campaign_id = ? AND agreement = 0) AS required,
      (SELECT COUNT(*)
       FROM adjudications
       WHERE campaign_id = ?) AS sealed
  `).bind(auth.campaign_id, auth.campaign_id).first();
  if (totals.required > 0 && totals.required === totals.sealed) {
    await env.VISION_DB.batch([
      env.VISION_DB.prepare(`
        UPDATE adjudicator_seats SET status = 'complete', completed_at = ? WHERE id = ?
      `).bind(timestamp, auth.actor_id),
      env.VISION_DB.prepare(`
        UPDATE campaigns SET status = 'adjudicated', adjudicated_at = ? WHERE id = ?
      `).bind(timestamp, auth.campaign_id),
      auditStatement(env, auth.campaign_id, 'system', null, 'campaign-adjudicated', {
        frames: totals.sealed,
      }),
    ]);
  }
  return adjudicatorAnnotation(auth, frame, env);
}

async function ownerSummary(auth, env) {
  requireRole(auth, 'owner');
  const record = await campaign(auth, env);
  const seats = await env.VISION_DB.prepare(`
    SELECT
      s.id,
      s.label,
      s.display_name,
      s.status,
      s.created_at,
      s.opened_at,
      s.completed_at,
      COUNT(a.id) AS sealed_count
    FROM reviewer_seats s
    LEFT JOIN reviewer_attempts a
      ON a.campaign_id = s.campaign_id AND a.seat_id = s.id
    WHERE s.campaign_id = ?
    GROUP BY s.id
    ORDER BY s.created_at, s.label
  `).bind(auth.campaign_id).all();
  const active = seats.results.filter(seat => ACTIVE_REVIEWER_STATES.includes(seat.status));
  const sealedAssignments = active.reduce((sum, seat) => sum + seat.sealed_count, 0);
  const totalAssignments = active.length * record.frame_count;
  const ready = active.length >= 2 && active.every(seat => seat.sealed_count === record.frame_count);
  const adjudicator = await env.VISION_DB.prepare(`
    SELECT id, label, status, created_at, opened_at, completed_at
    FROM adjudicator_seats
    WHERE campaign_id = ? AND status != 'revoked'
    ORDER BY created_at DESC LIMIT 1
  `).bind(auth.campaign_id).first();
  return {
    id: record.id,
    name: record.name,
    dataset_id: record.dataset_id,
    dataset_manifest_sha256: record.dataset_manifest_sha256,
    policy_id: record.policy_id,
    frame_count: record.frame_count,
    status: record.status,
    active_seats: active.length,
    sealed_assignments: sealedAssignments,
    total_assignments: totalAssignments,
    seats: seats.results.map(seat => ({
      ...seat,
      frame_count: record.frame_count,
      invite_state: seat.completed_at
        ? `Completed ${seat.completed_at}`
        : seat.opened_at
          ? `Opened ${seat.opened_at}`
          : seat.status === 'revoked'
            ? 'Invite revoked'
            : seat.status === 'removed'
              ? 'Removed from panel'
              : `Created ${seat.created_at}`,
    })),
    gate: {
      ready,
      message: record.status !== 'open'
        ? `Panel closed ${record.closed_at}`
        : active.length < 2
          ? 'Create at least two active reviewer seats.'
          : ready
            ? 'Every active seat sealed every assigned frame.'
            : `${sealedAssignments} of ${totalAssignments} independent frame reviews sealed.`,
    },
    adjudicator: adjudicator || null,
    results: record.status === 'open' ? null : await comparisonResults(auth, env),
  };
}

async function createReviewer(auth, request, env) {
  requireRole(auth, 'owner');
  const record = await campaign(auth, env);
  if (record.status !== 'open') throw new HttpError(409, 'the reviewer panel is closed');
  const body = await readJson(request);
  if (!body || typeof body !== 'object' || Array.isArray(body) ||
      Object.keys(body).join(',') !== 'display_name') {
    throw new HttpError(400, 'seat creation requires the exact display_name field');
  }
  if (body.display_name !== null &&
      (typeof body.display_name !== 'string' ||
       !body.display_name.trim() ||
       body.display_name.length > 80)) {
    throw new HttpError(400, 'display_name must be null or 1–80 characters');
  }
  const count = await env.VISION_DB.prepare(`
    SELECT
      SUM(CASE WHEN ${activeSeatClause()} THEN 1 ELSE 0 END) AS active,
      COUNT(*) AS historical
    FROM reviewer_seats s
    WHERE campaign_id = ?
  `).bind(auth.campaign_id).first();
  if ((count.active || 0) >= 5) throw new HttpError(409, 'campaigns support at most five active seats');
  const token = randomToken();
  const capabilityHash = await hashCapability(token);
  const seatId = id('seat');
  const label = `Reviewer ${Number(count.historical || 0) + 1}`;
  const timestamp = now();
  await env.VISION_DB.batch([
    env.VISION_DB.prepare(`
      INSERT INTO reviewer_seats
        (id, campaign_id, label, display_name, capability_hash, status, created_at)
      VALUES (?, ?, ?, ?, ?, 'invited', ?)
    `).bind(
      seatId,
      auth.campaign_id,
      label,
      body.display_name?.trim() || null,
      capabilityHash,
      timestamp,
    ),
    auditStatement(env, auth.campaign_id, 'owner', auth.actor_id, 'reviewer-seat-created', {
      seat_id: seatId,
      label,
    }),
  ]);
  return {
    id: seatId,
    label,
    invite_url: `${new URL(request.url).origin}/review#token=${token}`,
  };
}

async function mutateSeat(auth, request, env, seatId, action) {
  requireRole(auth, 'owner');
  const record = await campaign(auth, env);
  if (record.status !== 'open') throw new HttpError(409, 'the reviewer panel is closed');
  await readJson(request);
  const seat = await env.VISION_DB.prepare(`
    SELECT s.*, COUNT(a.id) AS sealed_count
    FROM reviewer_seats s
    LEFT JOIN reviewer_attempts a ON a.seat_id = s.id
    WHERE s.campaign_id = ? AND s.id = ?
    GROUP BY s.id
  `).bind(auth.campaign_id, seatId).first();
  if (!seat) throw new HttpError(404, 'reviewer seat not found');
  if (!ACTIVE_REVIEWER_STATES.includes(seat.status)) {
    throw new HttpError(409, 'reviewer seat is already inactive');
  }
  if (action === 'rotate') {
    const token = randomToken();
    const capabilityHash = await hashCapability(token);
    await env.VISION_DB.batch([
      env.VISION_DB.prepare(`
        UPDATE reviewer_seats SET capability_hash = ? WHERE id = ?
      `).bind(capabilityHash, seatId),
      auditStatement(env, auth.campaign_id, 'owner', auth.actor_id, 'reviewer-invite-rotated', {
        seat_id: seatId,
        sealed_count: seat.sealed_count,
      }),
    ]);
    return { invite_url: `${new URL(request.url).origin}/review#token=${token}` };
  }
  if (seat.sealed_count > 0) {
    throw new HttpError(
      409,
      'authored seats remain in the blind gate; rotate this invite instead of removing it',
    );
  }
  const status = action === 'remove' ? 'removed' : 'revoked';
  const timestampColumn = action === 'remove' ? 'removed_at' : 'revoked_at';
  const timestamp = now();
  await env.VISION_DB.batch([
    env.VISION_DB.prepare(`
      UPDATE reviewer_seats
      SET status = ?, ${timestampColumn} = ?
      WHERE id = ?
    `).bind(status, timestamp, seatId),
    auditStatement(env, auth.campaign_id, 'owner', auth.actor_id, `reviewer-seat-${status}`, {
      seat_id: seatId,
      reason: 'unstarted seat removed by campaign owner',
    }),
  ]);
  return { id: seatId, status };
}

async function closeCampaign(auth, request, env) {
  requireRole(auth, 'owner');
  await readJson(request);
  const record = await campaign(auth, env);
  if (record.status !== 'open') throw new HttpError(409, 'campaign is already closed');
  const seats = await env.VISION_DB.prepare(`
    SELECT s.id, s.label, COUNT(a.id) AS sealed_count
    FROM reviewer_seats s
    LEFT JOIN reviewer_attempts a
      ON a.campaign_id = s.campaign_id AND a.seat_id = s.id
    WHERE s.campaign_id = ? AND ${activeSeatClause()}
    GROUP BY s.id
    ORDER BY s.id
  `).bind(auth.campaign_id).all();
  if (seats.results.length < 2) throw new HttpError(409, 'at least two active reviewers are required');
  if (seats.results.some(seat => seat.sealed_count !== record.frame_count)) {
    throw new HttpError(409, 'every active reviewer must seal every assigned frame');
  }
  const frames = await env.VISION_DB.prepare(`
    SELECT * FROM campaign_frames WHERE campaign_id = ? ORDER BY ordinal
  `).bind(auth.campaign_id).all();
  const attempts = await env.VISION_DB.prepare(`
    SELECT seat_id, frame_id, payload_json
    FROM reviewer_attempts
    WHERE campaign_id = ?
  `).bind(auth.campaign_id).all();
  const byKey = new Map(attempts.results.map(item => [
    `${item.seat_id}\u0000${item.frame_id}`,
    JSON.parse(item.payload_json),
  ]));
  const statements = [];
  const timestamp = now();
  for (const frame of frames.results) {
    for (let leftIndex = 0; leftIndex < seats.results.length; leftIndex += 1) {
      for (let rightIndex = leftIndex + 1; rightIndex < seats.results.length; rightIndex += 1) {
        const left = seats.results[leftIndex];
        const right = seats.results[rightIndex];
        const comparison = compareAttempts(
          byKey.get(`${left.id}\u0000${frame.frame_id}`),
          byKey.get(`${right.id}\u0000${frame.frame_id}`),
          frame,
        );
        statements.push(env.VISION_DB.prepare(`
          INSERT INTO pairwise_comparisons
            (id, campaign_id, frame_id, left_seat_id, right_seat_id,
             agreement, details_json, computed_at)
          VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        `).bind(
          id('comparison'),
          auth.campaign_id,
          frame.frame_id,
          left.id,
          right.id,
          comparison.agreement ? 1 : 0,
          JSON.stringify(comparison.details),
          timestamp,
        ));
      }
    }
  }
  statements.push(env.VISION_DB.prepare(`
    UPDATE campaigns SET status = 'closed', closed_at = ?
    WHERE id = ? AND status = 'open'
  `).bind(timestamp, auth.campaign_id));
  statements.push(auditStatement(env, auth.campaign_id, 'owner', auth.actor_id, 'blind-gate-closed', {
    active_seats: seats.results.length,
    frame_count: record.frame_count,
    pairwise_comparisons: statements.length,
  }));
  await env.VISION_DB.batch(statements);
  return { status: 'closed', results: await comparisonResults(auth, env) };
}

async function comparisonResults(auth, env) {
  const summary = await env.VISION_DB.prepare(`
    SELECT
      COUNT(*) AS pair_count,
      SUM(CASE WHEN agreement = 1 THEN 1 ELSE 0 END) AS agreement_pairs,
      COUNT(DISTINCT frame_id) AS compared_frames,
      COUNT(DISTINCT CASE WHEN agreement = 0 THEN frame_id END) AS disagreement_frames
    FROM pairwise_comparisons
    WHERE campaign_id = ?
  `).bind(auth.campaign_id).first();
  const record = await campaign(auth, env);
  const disagreements = await env.VISION_DB.prepare(`
    SELECT
      f.frame_id,
      f.clip_id,
      f.phase,
      f.time_s,
      SUM(CASE WHEN p.agreement = 0 THEN 1 ELSE 0 END) AS disagreeing_pairs,
      CASE WHEN a.id IS NULL THEN 0 ELSE 1 END AS adjudicated
    FROM campaign_frames f
    JOIN pairwise_comparisons p
      ON p.campaign_id = f.campaign_id AND p.frame_id = f.frame_id
    LEFT JOIN adjudications a
      ON a.campaign_id = f.campaign_id AND a.frame_id = f.frame_id
    WHERE f.campaign_id = ?
    GROUP BY f.frame_id
    HAVING disagreeing_pairs > 0
    ORDER BY f.ordinal
  `).bind(auth.campaign_id).all();
  return {
    pair_count: summary?.pair_count || 0,
    agreement_pairs: summary?.agreement_pairs || 0,
    compared_frames: summary?.compared_frames || 0,
    unanimous_frames: record.frame_count - (summary?.disagreement_frames || 0),
    disagreement_frames: summary?.disagreement_frames || 0,
    disagreements: disagreements.results,
  };
}

async function createAdjudicator(auth, request, env) {
  requireRole(auth, 'owner');
  await readJson(request);
  const record = await campaign(auth, env);
  if (record.status === 'open') throw new HttpError(409, 'close the blind gate first');
  const disagreement = await env.VISION_DB.prepare(`
    SELECT COUNT(DISTINCT frame_id) AS total
    FROM pairwise_comparisons
    WHERE campaign_id = ? AND agreement = 0
  `).bind(auth.campaign_id).first();
  if (!disagreement.total) throw new HttpError(409, 'no frame requires adjudication');
  const existing = await env.VISION_DB.prepare(`
    SELECT id FROM adjudicator_seats
    WHERE campaign_id = ? AND status != 'revoked'
  `).bind(auth.campaign_id).first();
  if (existing) throw new HttpError(409, 'an adjudicator is already assigned');
  const token = randomToken();
  const capabilityHash = await hashCapability(token);
  const adjudicatorId = id('adjudicator');
  const timestamp = now();
  await env.VISION_DB.batch([
    env.VISION_DB.prepare(`
      INSERT INTO adjudicator_seats
        (id, campaign_id, label, capability_hash, status, created_at)
      VALUES (?, ?, 'Independent adjudicator', ?, 'invited', ?)
    `).bind(adjudicatorId, auth.campaign_id, capabilityHash, timestamp),
    auditStatement(env, auth.campaign_id, 'owner', auth.actor_id, 'adjudicator-created', {
      adjudicator_id: adjudicatorId,
      disagreement_frames: disagreement.total,
    }),
  ]);
  return {
    id: adjudicatorId,
    invite_url: `${new URL(request.url).origin}/review#token=${token}`,
  };
}

async function saveFeedback(auth, request, env) {
  requireRole(auth, 'reviewer');
  const progress = await env.VISION_DB.prepare(`
    SELECT
      COUNT(a.id) AS sealed,
      c.frame_count
    FROM campaigns c
    LEFT JOIN reviewer_attempts a
      ON a.campaign_id = c.id AND a.seat_id = ?
    WHERE c.id = ?
    GROUP BY c.id
  `).bind(auth.actor_id, auth.campaign_id).first();
  if (!progress || progress.sealed !== progress.frame_count) {
    throw new HttpError(409, 'finish every assigned frame before submitting workstation feedback');
  }
  const body = await readJson(request);
  if (!body || typeof body !== 'object' || Array.isArray(body) ||
      Object.keys(body).sort().join(',') !== 'confusing_text,improvement_text,rating') {
    throw new HttpError(400, 'feedback fields are invalid');
  }
  if (body.rating !== null && (!Number.isInteger(body.rating) || body.rating < 1 || body.rating > 5)) {
    throw new HttpError(400, 'rating must be null or an integer from 1 to 5');
  }
  for (const name of ['confusing_text', 'improvement_text']) {
    if (body[name] !== null && (typeof body[name] !== 'string' || body[name].length > 2000)) {
      throw new HttpError(400, `${name} must be null or at most 2000 characters`);
    }
  }
  const timestamp = now();
  await env.VISION_DB.batch([
    env.VISION_DB.prepare(`
      INSERT INTO reviewer_feedback
        (id, campaign_id, seat_id, rating, confusing_text, improvement_text, created_at)
      VALUES (?, ?, ?, ?, ?, ?, ?)
      ON CONFLICT(campaign_id, seat_id) DO UPDATE SET
        rating = excluded.rating,
        confusing_text = excluded.confusing_text,
        improvement_text = excluded.improvement_text,
        created_at = excluded.created_at
    `).bind(
      id('feedback'),
      auth.campaign_id,
      auth.actor_id,
      body.rating,
      body.confusing_text?.trim() || null,
      body.improvement_text?.trim() || null,
      timestamp,
    ),
    auditStatement(env, auth.campaign_id, 'reviewer', auth.actor_id, 'workstation-feedback-saved'),
  ]);
  return { saved: true, created_at: timestamp };
}

async function markOpened(auth, env) {
  if (auth.role === 'reviewer' && auth.actor_status === 'invited') {
    const timestamp = now();
    await env.VISION_DB.batch([
      env.VISION_DB.prepare(`
        UPDATE reviewer_seats
        SET status = 'opened', opened_at = ?
        WHERE id = ? AND status = 'invited'
      `).bind(timestamp, auth.actor_id),
      auditStatement(env, auth.campaign_id, 'reviewer', auth.actor_id, 'reviewer-invite-opened'),
    ]);
    auth.actor_status = 'opened';
  }
  if (auth.role === 'adjudicator' && auth.actor_status === 'invited') {
    const timestamp = now();
    await env.VISION_DB.batch([
      env.VISION_DB.prepare(`
        UPDATE adjudicator_seats
        SET status = 'opened', opened_at = ?
        WHERE id = ? AND status = 'invited'
      `).bind(timestamp, auth.actor_id),
      auditStatement(env, auth.campaign_id, 'adjudicator', auth.actor_id, 'adjudicator-invite-opened'),
    ]);
    auth.actor_status = 'opened';
  }
}

async function apiRoute(request, env, path) {
  const auth = await authenticate(request, env);
  if (request.method !== 'GET') requireSameOrigin(request);
  if (path === '/api/session' && request.method === 'GET') {
    await markOpened(auth, env);
    return json(await sessionPayload(auth, env));
  }
  if (path === '/api/dataset' && request.method === 'GET') {
    return json(auth.role === 'adjudicator'
      ? await adjudicatorDataset(auth, env)
      : await reviewerDataset(auth, env));
  }
  if (path.startsWith('/api/frame/') && request.method === 'GET') {
    if (!['reviewer', 'adjudicator'].includes(auth.role)) {
      throw new HttpError(403, 'reviewer or adjudicator capability required');
    }
    const frameId = decodeURIComponent(path.slice('/api/frame/'.length));
    const frame = await frameFor(auth, frameId, env);
    const object = await env.VISION_FRAMES.get(frame.r2_key);
    if (!object) throw new HttpError(404, 'authorized frame object is missing');
    const headers = new Headers({
      'Content-Type': object.httpMetadata?.contentType || 'image/jpeg',
      'ETag': object.httpEtag,
      'Content-Length': String(object.size),
    });
    return secure(new Response(object.body, { headers }));
  }
  if (path.startsWith('/api/annotation/') && request.method === 'GET') {
    if (!['reviewer', 'adjudicator'].includes(auth.role)) {
      throw new HttpError(403, 'reviewer or adjudicator capability required');
    }
    const frame = await frameFor(
      auth,
      decodeURIComponent(path.slice('/api/annotation/'.length)),
      env,
    );
    return json(auth.role === 'reviewer'
      ? await reviewerAnnotation(auth, frame, env)
      : await adjudicatorAnnotation(auth, frame, env));
  }
  if (path.startsWith('/api/draft/') && request.method === 'PUT') {
    const frame = await frameFor(auth, decodeURIComponent(path.slice('/api/draft/'.length)), env);
    return json(await saveDraft(auth, frame, request, env));
  }
  if (path.startsWith('/api/attempt/') && request.method === 'PUT') {
    const frame = await frameFor(auth, decodeURIComponent(path.slice('/api/attempt/'.length)), env);
    return json(await sealAttempt(auth, frame, request, env));
  }
  if (path === '/api/feedback' && request.method === 'PUT') {
    return json(await saveFeedback(auth, request, env));
  }
  if (path === '/api/owner/campaign' && request.method === 'GET') {
    return json(await ownerSummary(auth, env));
  }
  if (path === '/api/owner/seats' && request.method === 'POST') {
    return json(await createReviewer(auth, request, env), 201);
  }
  const seatAction = path.match(/^\/api\/owner\/seats\/([^/]+)\/(revoke|remove|rotate)$/);
  if (seatAction && request.method === 'POST') {
    return json(await mutateSeat(
      auth,
      request,
      env,
      decodeURIComponent(seatAction[1]),
      seatAction[2],
    ));
  }
  if (path === '/api/owner/close' && request.method === 'POST') {
    return json(await closeCampaign(auth, request, env));
  }
  if (path === '/api/owner/adjudicator' && request.method === 'POST') {
    return json(await createAdjudicator(auth, request, env), 201);
  }
  throw new HttpError(404, 'unknown endpoint');
}

async function staticRoute(request, env, path) {
  if (request.method !== 'GET' && request.method !== 'HEAD') {
    throw new HttpError(405, 'method not allowed');
  }
  if (path === '/') return text(inviteOnlyPage, 'text/html; charset=utf-8');
  if (path === '/owner') return text(ownerPage, 'text/html; charset=utf-8');
  if (path === '/review') return text(reviewerPage, 'text/html; charset=utf-8');
  if (path === '/campaign.css') return text(campaignCss, 'text/css; charset=utf-8');
  if (path === '/campaign.js') return text(campaignClient, 'text/javascript; charset=utf-8');
  if (path === '/campaign-auth.js') {
    return text(campaignAuthClient, 'text/javascript; charset=utf-8');
  }
  if (path === '/lab') {
    const assetUrl = new URL('/', request.url);
    const asset = await env.ASSETS.fetch(new Request(assetUrl, request));
    if (!asset.ok) {
      throw new HttpError(
        500,
        `annotation workstation asset is unavailable (${asset.status})`,
      );
    }
    return text(remoteLabHtml(await asset.text()), 'text/html; charset=utf-8');
  }
  if (['/lab.css', '/lab.js'].includes(path)) {
    const assetUrl = new URL(path.slice(1), request.url);
    return secure(await env.ASSETS.fetch(new Request(assetUrl, request)));
  }
  throw new HttpError(404, 'not found');
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    try {
      if (url.pathname.startsWith('/api/')) {
        return await apiRoute(request, env, url.pathname);
      }
      return await staticRoute(request, env, url.pathname);
    } catch (error) {
      if (error instanceof HttpError) return json({ error: error.message }, error.status);
      console.error('vision review request failed', {
        path: url.pathname,
        method: request.method,
        error: error?.stack || String(error),
      });
      return json({ error: 'request could not be completed' }, 500);
    }
  },
};
