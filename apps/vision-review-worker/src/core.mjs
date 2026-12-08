export const MAX_BODY_BYTES = 2 * 1024 * 1024;
export const POLICY_ID = 'frv-ontology/2';
export const IAA_POLICY_ID = 'frv-iaa/2';
export const ATTEMPT_KEYS = new Set([
  'objects',
  'scene_state',
  'ball_state',
  'pose_labels',
  'non_targets',
  'ignore_regions',
  'attestation',
]);
export const ATTESTATION_KEYS = new Set([
  'policy_version',
  'checked_all_people',
  'checked_small_background_people',
  'checked_ball_and_lookalikes',
  'checked_pose_targets',
  'checked_ignore_regions',
]);

export class HttpError extends Error {
  constructor(status, message) {
    super(message);
    this.name = 'HttpError';
    this.status = status;
  }
}

export function exactObject(value, expected, name) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) {
    throw new HttpError(400, `${name} must be an object`);
  }
  const keys = Object.keys(value);
  const missing = [...expected].filter(key => !keys.includes(key)).sort();
  const extra = keys.filter(key => !expected.has(key)).sort();
  if (missing.length || extra.length) {
    throw new HttpError(
      400,
      `${name} fields are invalid; missing=${JSON.stringify(missing)}, extra=${JSON.stringify(extra)}`,
    );
  }
  return value;
}

function nonEmptyString(value, name, maxLength = 200) {
  if (typeof value !== 'string' || !value.trim() || value.length > maxLength) {
    throw new HttpError(400, `${name} must be a non-empty string of at most ${maxLength} characters`);
  }
  return value;
}

function finiteNumber(value, name) {
  if (typeof value !== 'number' || !Number.isFinite(value)) {
    throw new HttpError(400, `${name} must be a finite number`);
  }
  return value;
}

function normalizedBBox(value, name = 'bbox') {
  exactObject(value, new Set(['x', 'y', 'width', 'height']), name);
  for (const key of ['x', 'y', 'width', 'height']) {
    finiteNumber(value[key], `${name}.${key}`);
  }
  if (
    value.x < 0 ||
    value.y < 0 ||
    value.width <= 0 ||
    value.height <= 0 ||
    value.x + value.width > 1.000001 ||
    value.y + value.height > 1.000001
  ) {
    throw new HttpError(400, `${name} must be a positive normalized rectangle inside the frame`);
  }
  return value;
}

function validateObject(item, source) {
  if (!item || typeof item !== 'object' || Array.isArray(item)) {
    throw new HttpError(400, 'each object must be an object');
  }
  const common = ['id', 'label', 'bbox', 'box_basis', 'visibility', 'truncated'];
  const expected = new Set([
    ...common,
    item.label === 'person' ? 'person_context' : 'ball_motion',
  ]);
  exactObject(item, expected, 'object');
  nonEmptyString(item.id, 'object.id', 100);
  if (!['person', 'volleyball'].includes(item.label)) {
    throw new HttpError(400, 'object.label must be person or volleyball');
  }
  if (item.box_basis !== 'visible-extent') {
    throw new HttpError(400, 'object.box_basis must be visible-extent');
  }
  if (!['clear', 'occluded', 'ambiguous'].includes(item.visibility)) {
    throw new HttpError(400, 'object.visibility is invalid');
  }
  if (typeof item.truncated !== 'boolean') {
    throw new HttpError(400, 'object.truncated must be boolean');
  }
  normalizedBBox(item.bbox, 'object.bbox');
  const widthPx = item.bbox.width * source.width;
  const heightPx = item.bbox.height * source.height;
  if (item.label === 'person') {
    if (!['participant-or-official', 'other-person', 'uncertain'].includes(item.person_context)) {
      throw new HttpError(400, 'person_context is invalid');
    }
    if (widthPx < 8 || heightPx < 32) {
      throw new HttpError(
        400,
        'person box is below the provisional 8x32 pixel minimum; use an ignore region',
      );
    }
  } else {
    if (!['airborne', 'ground-or-held', 'uncertain'].includes(item.ball_motion)) {
      throw new HttpError(400, 'ball_motion is invalid');
    }
    if (Math.min(widthPx, heightPx) < 6) {
      throw new HttpError(
        400,
        'volleyball box is below the provisional 6 pixel minimum; use an ignore region',
      );
    }
  }
}

function validatePoint(point, name) {
  exactObject(point, new Set(['x', 'y', 'visibility']), name);
  const valid = ['visible', 'occluded', 'outside-frame', 'not-assessable'];
  if (!valid.includes(point.visibility)) {
    throw new HttpError(400, `${name}.visibility is invalid`);
  }
  for (const axis of ['x', 'y']) {
    if (point.visibility === 'visible') {
      finiteNumber(point[axis], `${name}.${axis}`);
      if (point[axis] < 0 || point[axis] > 1) {
        throw new HttpError(400, `${name}.${axis} must be normalized when visible`);
      }
    } else if (point[axis] !== null) {
      throw new HttpError(400, `${name}.${axis} must be null when not visible`);
    }
  }
}

function validatePose(item, posePersonIds, sceneState) {
  const expected = new Set([
    'person_object_id',
    'pose_evaluable',
    'left_shoulder',
    'right_shoulder',
    'left_wrist',
    'right_wrist',
    'reason',
  ]);
  exactObject(item, expected, 'pose label');
  if (sceneState !== 'post-play') {
    throw new HttpError(400, 'pose labels are allowed only for observed post-play');
  }
  if (!posePersonIds.has(item.person_object_id)) {
    throw new HttpError(400, 'pose label must reference a participant-or-official person');
  }
  if (typeof item.pose_evaluable !== 'boolean') {
    throw new HttpError(400, 'pose_evaluable must be boolean');
  }
  const names = ['left_shoulder', 'right_shoulder', 'left_wrist', 'right_wrist'];
  for (const name of names) validatePoint(item[name], `pose.${name}`);
  if (item.pose_evaluable && names.some(name => item[name].visibility !== 'visible')) {
    throw new HttpError(400, 'evaluable pose requires four visible points');
  }
  if (item.pose_evaluable && item.reason !== null) {
    throw new HttpError(400, 'evaluable pose must not carry a failure reason');
  }
  if (!item.pose_evaluable) nonEmptyString(item.reason, 'pose.reason', 500);
}

function validateNonTarget(item) {
  exactObject(item, new Set(['id', 'kind', 'subtype', 'bbox']), 'non-target');
  nonEmptyString(item.id, 'non_target.id', 100);
  if (item.kind !== 'volleyball-lookalike') {
    throw new HttpError(400, 'non_target.kind must be volleyball-lookalike');
  }
  if (![
    'overhead-light',
    'non-game-volleyball',
    'printed-ball-or-graphic',
    'clothing',
    'sign-or-logo',
    'bottle-or-equipment',
    'round-background-object',
    'other',
  ].includes(item.subtype)) {
    throw new HttpError(400, 'non_target.subtype is invalid');
  }
  normalizedBBox(item.bbox, 'non_target.bbox');
}

function validateIgnore(item) {
  exactObject(item, new Set(['id', 'applies_to', 'reason', 'bbox']), 'ignore region');
  nonEmptyString(item.id, 'ignore_region.id', 100);
  if (
    !Array.isArray(item.applies_to) ||
    !item.applies_to.length ||
    new Set(item.applies_to).size !== item.applies_to.length ||
    item.applies_to.some(value => !['person', 'volleyball'].includes(value))
  ) {
    throw new HttpError(400, 'ignore_region.applies_to is invalid');
  }
  if (![
    'below-minimum',
    'ambiguous-identity',
    'individuation-impossible',
    'boundary-uncertain',
    'crowd',
    'frame-unreviewable',
  ].includes(item.reason)) {
    throw new HttpError(400, 'ignore_region.reason is invalid');
  }
  normalizedBBox(item.bbox, 'ignore_region.bbox');
}

function overlapFraction(inner, outer) {
  const width = Math.max(
    0,
    Math.min(inner.x + inner.width, outer.x + outer.width) - Math.max(inner.x, outer.x),
  );
  const height = Math.max(
    0,
    Math.min(inner.y + inner.height, outer.y + outer.height) - Math.max(inner.y, outer.y),
  );
  const area = inner.width * inner.height;
  return area > 0 ? (width * height) / area : 0;
}

export function validateAttempt(payload, source, { complete = true } = {}) {
  exactObject(payload, ATTEMPT_KEYS, 'attempt');
  if (!source || !Number.isInteger(source.width) || !Number.isInteger(source.height)) {
    throw new HttpError(500, 'frame source dimensions are invalid');
  }
  for (const name of ['objects', 'pose_labels', 'non_targets', 'ignore_regions']) {
    if (!Array.isArray(payload[name])) {
      throw new HttpError(400, `attempt.${name} must be an array`);
    }
  }
  const objectIds = new Set();
  const posePersonIds = new Set();
  let ballCount = 0;
  for (const item of payload.objects) {
    validateObject(item, source);
    if (objectIds.has(item.id)) throw new HttpError(400, `duplicate object id: ${item.id}`);
    objectIds.add(item.id);
    if (item.label === 'person' && item.person_context === 'participant-or-official') {
      posePersonIds.add(item.id);
    }
    if (item.label === 'volleyball') ballCount += 1;
  }
  const sceneStates = ['active-play', 'post-play', 'uncertain'];
  const ballStates = ['present', 'absent', 'uncertain'];
  if (payload.scene_state !== null && !sceneStates.includes(payload.scene_state)) {
    throw new HttpError(400, 'scene_state must be active-play, post-play, or uncertain');
  }
  if (payload.ball_state !== null && !ballStates.includes(payload.ball_state)) {
    throw new HttpError(400, 'ball_state must be present, absent, or uncertain');
  }
  if (complete && payload.scene_state === null) {
    throw new HttpError(400, 'scene_state is required');
  }
  if (complete && payload.ball_state === null) {
    throw new HttpError(400, 'ball_state is required');
  }
  for (const item of payload.non_targets) validateNonTarget(item);
  for (const item of payload.ignore_regions) validateIgnore(item);
  if (payload.scene_state === 'post-play') {
    const poseIds = new Set();
    for (const item of payload.pose_labels) {
      validatePose(item, posePersonIds, payload.scene_state);
      if (poseIds.has(item.person_object_id)) {
        throw new HttpError(400, `duplicate pose label for ${item.person_object_id}`);
      }
      poseIds.add(item.person_object_id);
    }
    if (complete && (poseIds.size !== posePersonIds.size ||
        [...posePersonIds].some(id => !poseIds.has(id)))) {
      throw new HttpError(
        400,
        'observed post-play requires one pose label per participant-or-official',
      );
    }
  } else if (payload.pose_labels.length) {
    throw new HttpError(400, 'only observed post-play can contain pose labels');
  }
  exactObject(payload.attestation, ATTESTATION_KEYS, 'attestation');
  if (payload.attestation.policy_version !== POLICY_ID) {
    throw new HttpError(400, 'attestation policy_version is invalid');
  }
  for (const key of [...ATTESTATION_KEYS].filter(key => key !== 'policy_version')) {
    if (typeof payload.attestation[key] !== 'boolean') {
      throw new HttpError(400, `attestation ${key} must be boolean`);
    }
    if (complete && payload.attestation[key] !== true) {
      throw new HttpError(400, `fresh attestation ${key} is required`);
    }
  }
  if (!complete) return structuredClone(payload);

  if (payload.ball_state === 'present' && ballCount === 0) {
    throw new HttpError(400, 'ball_state present requires a volleyball box');
  }
  if (['absent', 'uncertain'].includes(payload.ball_state) && ballCount) {
    throw new HttpError(400, `ball_state ${payload.ball_state} cannot contain a volleyball box`);
  }
  if (
    payload.ball_state === 'uncertain' &&
    !payload.non_targets.length &&
    !payload.ignore_regions.some(item => item.applies_to.includes('volleyball'))
  ) {
    throw new HttpError(
      400,
      'uncertain ball_state requires a localized lookalike or volleyball ignore region',
    );
  }
  const unreviewable = payload.ignore_regions.filter(item => item.reason === 'frame-unreviewable');
  if (unreviewable.length) {
    const item = unreviewable[0];
    if (
      unreviewable.length !== 1 ||
      payload.ignore_regions.length !== 1 ||
      new Set(item.applies_to).size !== 2 ||
      !item.applies_to.includes('person') ||
      !item.applies_to.includes('volleyball') ||
      item.bbox.x > 0.01 ||
      item.bbox.y > 0.01 ||
      item.bbox.width < 0.98 ||
      item.bbox.height < 0.98 ||
      payload.objects.length ||
      payload.non_targets.length ||
      payload.scene_state !== 'uncertain' ||
      payload.ball_state !== 'uncertain'
    ) {
      throw new HttpError(
        400,
        'frame-unreviewable requires one approximately full-frame both-class ignore, uncertain scene/ball, and no object or lookalike marks',
      );
    }
  }
  for (const object of payload.objects) {
    if (payload.ignore_regions.some(
      region =>
        region.applies_to.includes(object.label) &&
        overlapFraction(object.bbox, region.bbox) >= 0.5,
    )) {
      throw new HttpError(400, 'an object cannot be mostly inside a same-class ignore region');
    }
  }
  return structuredClone(payload);
}

export function intersectionOverUnion(left, right) {
  const width = Math.max(
    0,
    Math.min(left.x + left.width, right.x + right.width) - Math.max(left.x, right.x),
  );
  const height = Math.max(
    0,
    Math.min(left.y + left.height, right.y + right.height) - Math.max(left.y, right.y),
  );
  const intersection = width * height;
  const union = left.width * left.height + right.width * right.height - intersection;
  return union > 0 ? intersection / union : 0;
}

function centerDistance(left, right, source) {
  const lx = (left.x + left.width / 2) * source.width;
  const ly = (left.y + left.height / 2) * source.height;
  const rx = (right.x + right.width / 2) * source.width;
  const ry = (right.y + right.height / 2) * source.height;
  return Math.hypot(lx - rx, ly - ry);
}

function tupleLess(left, right) {
  for (let index = 0; index < left.length; index += 1) {
    if (left[index] < right[index]) return true;
    if (left[index] > right[index]) return false;
  }
  return false;
}

function tupleAdd(left, right) {
  return left.map((value, index) => value + right[index]);
}

function maximumMatching(leftIds, rightIds, edgeScores) {
  const source = 'source:';
  const sink = 'sink:';
  const graph = new Map([[source, []], [sink, []]]);
  const leftSorted = [...leftIds].sort();
  const rightSorted = [...rightIds].sort();
  for (const id of leftSorted) graph.set(`left:${id}`, []);
  for (const id of rightSorted) graph.set(`right:${id}`, []);
  const addEdge = (start, end, cost) => {
    const forward = {
      to: end,
      reverse: graph.get(end).length,
      capacity: 1,
      cost,
    };
    const reverse = {
      to: start,
      reverse: graph.get(start).length,
      capacity: 0,
      cost: cost.map(value => -value),
    };
    graph.get(start).push(forward);
    graph.get(end).push(reverse);
    return forward;
  };
  const zero = [0, 0, 0];
  for (const id of leftSorted) addEdge(source, `left:${id}`, zero);
  for (const id of rightSorted) addEdge(`right:${id}`, sink, zero);
  const assignmentEdges = new Map();
  const rightRank = new Map(rightSorted.map((id, index) => [id, index]));
  leftSorted.forEach((leftId, leftIndex) => {
    for (const rightId of rightSorted) {
      const score = edgeScores.get(`${leftId}\u0000${rightId}`);
      if (!score) continue;
      const [iou, distance] = score;
      const cost = [
        -Math.round(iou * 1_000_000),
        Math.round(distance * 1_000),
        leftIndex * Math.max(1, rightSorted.length) + rightRank.get(rightId),
      ];
      assignmentEdges.set(
        `${leftId}\u0000${rightId}`,
        addEdge(`left:${leftId}`, `right:${rightId}`, cost),
      );
    }
  });
  const nodes = [...graph.keys()];
  while (true) {
    const distance = new Map(nodes.map(node => [node, null]));
    const previous = new Map();
    distance.set(source, zero);
    for (let pass = 0; pass < nodes.length - 1; pass += 1) {
      let changed = false;
      for (const node of nodes) {
        const current = distance.get(node);
        if (!current) continue;
        graph.get(node).forEach((edge, index) => {
          if (edge.capacity <= 0) return;
          const candidate = tupleAdd(current, edge.cost);
          const prior = distance.get(edge.to);
          if (!prior || tupleLess(candidate, prior)) {
            distance.set(edge.to, candidate);
            previous.set(edge.to, [node, index]);
            changed = true;
          }
        });
      }
      if (!changed) break;
    }
    if (!distance.get(sink)) break;
    let node = sink;
    while (node !== source) {
      const [prior, index] = previous.get(node);
      const edge = graph.get(prior)[index];
      edge.capacity -= 1;
      graph.get(node)[edge.reverse].capacity += 1;
      node = prior;
    }
  }
  const result = new Map();
  for (const [key, edge] of assignmentEdges) {
    if (edge.capacity !== 0) continue;
    const [leftId, rightId] = key.split('\u0000');
    result.set(rightId, leftId);
  }
  return result;
}

function matchObjects(left, right, source) {
  const leftById = new Map(left.map(item => [item.id, item]));
  const rightById = new Map(right.map(item => [item.id, item]));
  const edgeScores = new Map();
  for (const leftItem of left) {
    for (const rightItem of right) {
      if (leftItem.label !== rightItem.label) continue;
      const iou = intersectionOverUnion(leftItem.bbox, rightItem.bbox);
      const distance = centerDistance(leftItem.bbox, rightItem.bbox, source);
      const leftArea = leftItem.bbox.width * leftItem.bbox.height;
      const rightArea = rightItem.bbox.width * rightItem.bbox.height;
      const areaRatio = Math.min(leftArea, rightArea) / Math.max(leftArea, rightArea);
      if (iou >= 0.5 || (
        leftItem.label === 'volleyball' &&
        distance <= 8 &&
        areaRatio >= 0.5
      )) {
        edgeScores.set(`${leftItem.id}\u0000${rightItem.id}`, [iou, distance]);
      }
    }
  }
  const matches = maximumMatching([...leftById.keys()], [...rightById.keys()], edgeScores);
  const pairs = [...matches.entries()]
    .sort(([, leftA], [, leftB]) => leftA.localeCompare(leftB))
    .map(([rightId, leftId]) => {
      const leftItem = leftById.get(leftId);
      const rightItem = rightById.get(rightId);
      const [iou, distance] = edgeScores.get(`${leftId}\u0000${rightId}`);
      return {
        left_id: leftId,
        right_id: rightId,
        label: leftItem.label,
        iou: Number(iou.toFixed(6)),
        center_distance_px: Number(distance.toFixed(3)),
        metadata_equal:
          (leftItem.person_context ?? null) === (rightItem.person_context ?? null) &&
          (leftItem.ball_motion ?? null) === (rightItem.ball_motion ?? null) &&
          leftItem.visibility === rightItem.visibility &&
          leftItem.truncated === rightItem.truncated,
      };
    });
  const matchedLeft = new Set(pairs.map(item => item.left_id));
  const matchedRight = new Set(pairs.map(item => item.right_id));
  return {
    pairs,
    unmatchedLeft: left.filter(item => !matchedLeft.has(item.id)).map(item => item.id),
    unmatchedRight: right.filter(item => !matchedRight.has(item.id)).map(item => item.id),
  };
}

function regionSemantics(item, kind) {
  return kind === 'non-target'
    ? `${item.kind}\u0000${item.subtype}`
    : `${[...item.applies_to].sort().join(',')}\u0000${item.reason}`;
}

function matchRegions(left, right, kind) {
  const edges = new Map();
  for (const leftItem of left) {
    for (const rightItem of right) {
      if (regionSemantics(leftItem, kind) !== regionSemantics(rightItem, kind)) continue;
      const iou = intersectionOverUnion(leftItem.bbox, rightItem.bbox);
      if (iou >= 0.5) edges.set(`${leftItem.id}\u0000${rightItem.id}`, [iou, 0]);
    }
  }
  const matches = maximumMatching(
    left.map(item => item.id),
    right.map(item => item.id),
    edges,
  );
  return [...matches.entries()]
    .sort(([, leftA], [, leftB]) => leftA.localeCompare(leftB))
    .map(([rightId, leftId]) => ({
      left_id: leftId,
      right_id: rightId,
      iou: Number(edges.get(`${leftId}\u0000${rightId}`)[0].toFixed(6)),
    }));
}

function raisedWristState(pose) {
  if (!pose || !pose.pose_evaluable) return 'not-assessable';
  const reference = Math.min(pose.left_shoulder.y, pose.right_shoulder.y);
  return String(
    Number(pose.left_wrist.y < reference) + Number(pose.right_wrist.y < reference),
  );
}

export function compareAttempts(left, right, source) {
  const matched = matchObjects(left.objects, right.objects, source);
  const lookalikePairs = matchRegions(left.non_targets, right.non_targets, 'non-target');
  const ignorePairs = matchRegions(left.ignore_regions, right.ignore_regions, 'ignore');
  const leftPose = new Map(left.pose_labels.map(item => [item.person_object_id, item]));
  const rightPose = new Map(right.pose_labels.map(item => [item.person_object_id, item]));
  const raisedWristPairs = matched.pairs
    .filter(pair => pair.label === 'person')
    .map(pair => ({
      left_id: pair.left_id,
      right_id: pair.right_id,
      left_state: raisedWristState(leftPose.get(pair.left_id)),
      right_state: raisedWristState(rightPose.get(pair.right_id)),
    }));
  const details = {
    scene_state_equal: left.scene_state === right.scene_state,
    ball_state_equal: left.ball_state === right.ball_state,
    object_pairs: matched.pairs,
    unmatched_left: matched.unmatchedLeft,
    unmatched_right: matched.unmatchedRight,
    lookalike_pairs: lookalikePairs,
    lookalikes_equal:
      lookalikePairs.length === left.non_targets.length &&
      lookalikePairs.length === right.non_targets.length,
    ignore_region_pairs: ignorePairs,
    ignore_regions_equal:
      ignorePairs.length === left.ignore_regions.length &&
      ignorePairs.length === right.ignore_regions.length,
    metadata_equal: matched.pairs.every(item => item.metadata_equal),
    raised_wrist_pairs: raisedWristPairs,
    raised_wrist_signature_equal: raisedWristPairs.every(
      item => item.left_state === item.right_state,
    ),
  };
  const agreement =
    details.scene_state_equal &&
    details.ball_state_equal &&
    left.ball_state !== 'uncertain' &&
    !details.unmatched_left.length &&
    !details.unmatched_right.length &&
    details.metadata_equal &&
    details.lookalikes_equal &&
    details.ignore_regions_equal &&
    details.raised_wrist_signature_equal;
  return {
    policy_id: IAA_POLICY_ID,
    agreement,
    requires_adjudication: !agreement,
    details,
  };
}

export async function hashCapability(token) {
  const digest = await crypto.subtle.digest(
    'SHA-256',
    new TextEncoder().encode(nonEmptyString(token, 'capability', 512)),
  );
  return [...new Uint8Array(digest)]
    .map(value => value.toString(16).padStart(2, '0'))
    .join('');
}

export function randomToken(byteLength = 32) {
  const bytes = new Uint8Array(byteLength);
  crypto.getRandomValues(bytes);
  let binary = '';
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary).replaceAll('+', '-').replaceAll('/', '_').replaceAll('=', '');
}

export function jsonClone(value) {
  return JSON.parse(JSON.stringify(value));
}
