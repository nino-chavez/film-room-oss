import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import test from 'node:test';

import {
  HttpError,
  compareAttempts,
  validateAttempt,
} from '../src/core.mjs';

const source = { width: 720, height: 1280 };
const checks = {
  policy_version: 'frv-ontology/2',
  checked_all_people: true,
  checked_small_background_people: true,
  checked_ball_and_lookalikes: true,
  checked_pose_targets: true,
  checked_ignore_regions: true,
};

function attempt(overrides = {}) {
  return {
    objects: [],
    scene_state: 'active-play',
    ball_state: 'absent',
    pose_labels: [],
    non_targets: [],
    ignore_regions: [],
    attestation: structuredClone(checks),
    ...overrides,
  };
}

function person(id, bbox, extra = {}) {
  return {
    id,
    label: 'person',
    bbox,
    box_basis: 'visible-extent',
    visibility: 'clear',
    truncated: false,
    person_context: 'participant-or-official',
    ...extra,
  };
}

function ball(id, bbox, extra = {}) {
  return {
    id,
    label: 'volleyball',
    bbox,
    box_basis: 'visible-extent',
    visibility: 'clear',
    truncated: false,
    ball_motion: 'airborne',
    ...extra,
  };
}

test('complete and draft validation preserve the frozen v2 boundary', () => {
  assert.deepEqual(validateAttempt(attempt(), source), attempt());
  const draft = attempt({
    scene_state: null,
    ball_state: null,
    attestation: Object.fromEntries(
      Object.entries(checks).map(([key, value]) => [
        key,
        key === 'policy_version' ? value : false,
      ]),
    ),
  });
  assert.deepEqual(validateAttempt(draft, source, { complete: false }), draft);
  assert.throws(
    () => validateAttempt(draft, source),
    error => error instanceof HttpError && error.message === 'scene_state is required',
  );
});

test('complete validation rejects inconsistent ball state and undersized marks', () => {
  assert.throws(
    () => validateAttempt(attempt({ ball_state: 'present' }), source),
    /requires a volleyball box/,
  );
  assert.throws(
    () => validateAttempt(attempt({
      objects: [ball('ball-small', { x: .2, y: .2, width: .002, height: .002 })],
      ball_state: 'present',
    }), source),
    /below the provisional 6 pixel minimum/,
  );
});

test('comparison accepts tolerant geometry but rejects semantic metadata drift', () => {
  const left = attempt({
    objects: [person('left-person', { x: .1, y: .1, width: .2, height: .5 })],
  });
  const right = attempt({
    objects: [person('right-person', { x: .11, y: .11, width: .2, height: .5 })],
  });
  const agrees = compareAttempts(left, right, source);
  assert.equal(agrees.agreement, true);
  assert.equal(agrees.details.object_pairs.length, 1);
  const differs = compareAttempts(
    left,
    attempt({
      objects: [person(
        'right-person',
        { x: .11, y: .11, width: .2, height: .5 },
        { person_context: 'other-person' },
      )],
    }),
    source,
  );
  assert.equal(differs.agreement, false);
  assert.equal(differs.details.metadata_equal, false);
});

test('uncertain ball state never self-certifies agreement', () => {
  const uncertain = attempt({
    ball_state: 'uncertain',
    non_targets: [{
      id: 'lookalike-1',
      kind: 'volleyball-lookalike',
      subtype: 'round-background-object',
      bbox: { x: .2, y: .2, width: .05, height: .05 },
    }],
  });
  assert.equal(compareAttempts(uncertain, structuredClone(uncertain), source).agreement, false);
});

test('JavaScript pair comparison matches the canonical Python v2 comparator', () => {
  const left = attempt({
    objects: [
      person('left-person', { x: .1, y: .1, width: .2, height: .5 }),
      ball('left-ball', { x: .65, y: .2, width: .02, height: .02 }),
    ],
    ball_state: 'present',
  });
  const right = attempt({
    objects: [
      person('right-person', { x: .11, y: .11, width: .2, height: .5 }),
      ball('right-ball', { x: .656, y: .2, width: .02, height: .02 }),
    ],
    ball_state: 'present',
  });
  const workerResult = compareAttempts(left, right, source);
  const appRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
  const repositoryRoot = path.resolve(appRoot, '..', '..');
  const python = spawnSync('python3', ['-c', `
import json, pathlib, sys
root = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(root / "pipeline" / "vision"))
from annotation_server_v2 import compare_attempts
payload = json.load(sys.stdin)
payload["left"]["attempt_id"] = "left-attempt"
payload["right"]["attempt_id"] = "right-attempt"
result = compare_attempts(payload["left"], payload["right"], payload["source"])
result.pop("comparison_id")
result.pop("computed_at")
result.pop("attempt_ids")
print(json.dumps(result, sort_keys=True))
`, repositoryRoot], {
    input: JSON.stringify({ left, right, source }),
    encoding: 'utf8',
  });
  assert.equal(python.status, 0, python.stderr);
  const canonical = JSON.parse(python.stdout);
  assert.deepEqual({
    policy_id: workerResult.policy_id,
    agreement: workerResult.agreement,
    requires_adjudication: workerResult.requires_adjudication,
    details: workerResult.details,
  }, canonical);
});
