#!/usr/bin/env node
/* Executable rendered encounter for the isolated Vision v2 annotation lab. */

const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const { chromium } = require('@playwright/test');

const root = path.resolve(__dirname, '..');
const uiRoot = path.join(root, 'research', 'vision-annotation-v2');
const frameId = 'frv-00000000000000000001';
const resolvedFrameId = 'frv-00000000000000000002';
const image = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAGQAAADICAIAAACRXtOWAAABs0lEQVR4nO3SoREAIRAEQfgoECjyD/JTuPHdetXU7nPfYuYb7hCrECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArECsQKxArDX3A7CLAeZPoLjeAAAAAElFTkSuQmCC',
  'base64',
);
assert.equal(image.readUInt32BE(16), 100);
assert.equal(image.readUInt32BE(20), 200);

function box(id, x, context = 'participant-or-official') {
  return {
    id,
    label: 'person',
    bbox: { x, y: 0.2, width: 0.25, height: 0.5 },
    box_basis: 'visible-extent',
    visibility: 'clear',
    truncated: false,
    person_context: context,
  };
}

function pose(personId, pointCount = 4) {
  const names = ['left_shoulder', 'right_shoulder', 'left_wrist', 'right_wrist'];
  const document = {
    person_object_id: personId,
    pose_evaluable: pointCount === 4,
    reason: pointCount === 4 ? null : 'pose points incomplete',
  };
  names.forEach((name, index) => {
    document[name] = index < pointCount
      ? { x: 0.35 + index * 0.03, y: 0.35 + index * 0.05, visibility: 'visible' }
      : { x: null, y: null, visibility: 'not-assessable' };
  });
  return document;
}

function attempt(kind, actor, id, person, pointCount = 4) {
  return {
    attempt_id: id,
    kind,
    round: 1,
    actor,
    submitted_at: '2026-07-25T12:00:00Z',
    sealed: true,
    objects: [person],
    scene_state: 'post-play',
    ball_state: 'absent',
    pose_labels: [pose(person.id, pointCount)],
    non_targets: [],
    ignore_regions: [],
    attestation: {
      policy_version: 'frv-ontology/2',
      checked_all_people: true,
      checked_small_background_people: true,
      checked_ball_and_lookalikes: true,
      checked_pose_targets: true,
      checked_ignore_regions: true,
    },
  };
}

const primary = attempt(
  'annotation',
  'synthetic-a',
  'attempt-primary-00000001',
  box('person-primary', 0.15),
  1,
);
const verifier = attempt(
  'blind-verification',
  'synthetic-b',
  'attempt-verifier-00000002',
  box('person-verifier', 0.2, 'other-person'),
);
const adjudication = attempt(
  'adjudication',
  'synthetic-c',
  'attempt-adjudication-00000003',
  box('person-adjudicated', 0.3),
  2,
);
const comparison = {
  comparison_id: 'comparison-synthetic-ui-0001',
  policy_id: 'frv-iaa/2',
  attempt_ids: [primary.attempt_id, verifier.attempt_id],
  computed_at: '2026-07-25T12:01:00Z',
  agreement: false,
  requires_adjudication: true,
  details: {
    scene_state_equal: true,
    ball_state_equal: true,
    object_pairs: [{
      left_id: 'person-primary',
      right_id: 'person-verifier',
      label: 'person',
      iou: 0.666667,
      center_distance_px: 5,
      metadata_equal: false,
    }],
    unmatched_left: [],
    unmatched_right: [],
    metadata_equal: false,
    lookalike_pairs: [],
    lookalikes_equal: true,
    ignore_region_pairs: [],
    ignore_regions_equal: true,
    raised_wrist_signature_equal: false,
    raised_wrist_pairs: [{
      left_id: 'person-primary',
      right_id: 'person-verifier',
      left_state: 'not-assessable',
      right_state: '0',
    }],
  },
};

function frame(id, state, eligible) {
  return {
    frame_id: id,
    split: 'validation',
    event_alias: 'synthetic-event',
    clip_id: id === frameId ? 'CLIP-A' : 'CLIP-B',
    phase: 'post',
    time_s: id === frameId ? 1 : 2,
    width: 100,
    height: 200,
    state,
    eligible,
    blind_iaa_required: false,
    image_url: `/api/frame/${id}`,
  };
}

const frames = [
  frame(frameId, 'needs-adjudication', true),
  frame(resolvedFrameId, 'adjudicated', false),
];

function view(id) {
  const resolved = id === resolvedFrameId;
  const source = frames.find(item => item.frame_id === id);
  return {
    schema_version: 2,
    role: 'adjudicate',
    actor: 'synthetic-c',
    document_revision: resolved ? 3 : 2,
    frame: {
      frame_id: source.frame_id,
      split: source.split,
      event_alias: source.event_alias,
      clip_id: source.clip_id,
      phase: source.phase,
      time_s: source.time_s,
      width: source.width,
      height: source.height,
      image_url: source.image_url,
    },
    workflow: {
      state: resolved ? 'adjudicated' : 'needs-adjudication',
      round: 1,
      blind_iaa_required: false,
      canonical_attempt_id: resolved ? adjudication.attempt_id : null,
    },
    attempts: resolved ? [primary, verifier, adjudication] : [primary, verifier],
    comparisons: [comparison],
    authorization: {
      authorization_id: 'auth-synthetic-ui-authorization',
      scopes: {
        local_analysis: 'allowed',
        human_annotation: 'allowed',
        model_training: 'denied',
        validation_test_evaluation: 'denied',
        third_party_transfer: 'denied',
        derived_weight_distribution: 'denied',
      },
    },
  };
}

const securityHeaders = {
  'Cache-Control': 'no-store',
  'Content-Security-Policy': "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'",
  'Cross-Origin-Resource-Policy': 'same-origin',
  'Referrer-Policy': 'no-referrer',
  'X-Content-Type-Options': 'nosniff',
  'X-Frame-Options': 'DENY',
};

function sendJson(response, document, status = 200) {
  response.writeHead(status, {
    'Content-Type': 'application/json',
    ...securityHeaders,
  });
  response.end(JSON.stringify(document));
}

function staticFile(response, file, type) {
  response.writeHead(200, { 'Content-Type': type, ...securityHeaders });
  response.end(fs.readFileSync(path.join(uiRoot, file)));
}

const server = http.createServer((request, response) => {
  const url = new URL(request.url, 'http://127.0.0.1');
  if (url.pathname === '/') return staticFile(response, 'index.html', 'text/html');
  if (url.pathname === '/lab.js') return staticFile(response, 'lab.js', 'text/javascript');
  if (url.pathname === '/lab.css') return staticFile(response, 'lab.css', 'text/css');
  if (url.pathname === '/api/dataset') {
    return sendJson(response, {
      dataset_id: 'synthetic-rendered-encounter',
      production_cutover_eligible: false,
      role: 'adjudicate',
      actor: 'synthetic-c',
      counts: { 'needs-adjudication': 1, adjudicated: 1 },
      split_counts: { validation: 2 },
      frames,
    });
  }
  if (url.pathname.startsWith('/api/annotation/')) {
    return sendJson(response, view(url.pathname.split('/').at(-1)));
  }
  if (url.pathname.startsWith('/api/frame/')) {
    response.writeHead(200, { 'Content-Type': 'image/png', ...securityHeaders });
    return response.end(image);
  }
  return sendJson(response, { error: 'not found' }, 404);
});

async function main() {
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const address = server.address();
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const errors = [];
  page.on('console', message => {
    if (message.type() === 'error') errors.push(message.text());
  });
  page.on('pageerror', error => errors.push(error.message));

  try {
    await page.goto(`http://127.0.0.1:${address.port}/`, {
      waitUntil: 'networkidle',
    });
    await page.locator('#frameIdentity').filter({ hasText: 'CLIP-A' }).waitFor();
    assert.match(await page.locator('#overlapGuide').innerText(), /Boxes can overlap/);
    assert.match(await page.locator('#activeToolHint').innerText(), /boxes may overlap/);
    await page.setViewportSize({ width: 1440, height: 720 });
    const desktopScroll = await page.locator('#inspectorScroll').evaluate(element => ({
      clientHeight: element.clientHeight,
      scrollHeight: element.scrollHeight,
      scrollTop: element.scrollTop,
    }));
    assert.ok(
      desktopScroll.scrollHeight > desktopScroll.clientHeight,
      'the desktop inspector must expose its own scrollable work area',
    );
    const dockBeforeScroll = await page.locator('#completionDock').boundingBox();
    const desktopLayout = await page.evaluate(() => ({
      innerHeight: window.innerHeight,
      bodyScrollHeight: document.body.scrollHeight,
      workspace: document.querySelector('.workspace').getBoundingClientRect().toJSON(),
      inspector: document.querySelector('.inspector').getBoundingClientRect().toJSON(),
      inspectorDisplay: getComputedStyle(document.querySelector('.inspector')).display,
    }));
    assert.ok(dockBeforeScroll);
    assert.ok(
      dockBeforeScroll.y + dockBeforeScroll.height <= 721,
      `the completion dock must remain in the constrained viewport: ${JSON.stringify({ dockBeforeScroll, desktopLayout })}`,
    );
    await page.locator('#inspectorScroll').evaluate(element => {
      element.scrollTop = element.scrollHeight;
    });
    assert.ok(
      await page.locator('#inspectorScroll').evaluate(element => element.scrollTop > 0),
      'the inspector must be directly scrollable',
    );
    assert.deepEqual(
      await page.locator('#completionDock').boundingBox(),
      dockBeforeScroll,
      'scrolling the inspector must not move navigation or sealing actions',
    );
    await page.locator('#inspectorScroll').evaluate(element => {
      element.scrollTop = 0;
    });
    await page.locator('#beginWorkflow').click();
    assert.equal(await page.locator('#quickStart').isVisible(), false);
    assert.equal(
      await page.evaluate(() => document.activeElement?.name),
      'sceneState',
    );
    assert.equal(
      await page.locator('#stepObserve').evaluate(element => {
        const inspector = document.querySelector('#inspectorScroll').getBoundingClientRect();
        const step = element.getBoundingClientRect();
        return step.top >= inspector.top && step.top < inspector.bottom;
      }),
      true,
    );
    await page.locator('#completeAllChecks').click();
    assert.equal(await page.locator('[data-attest]:checked').count(), 5);
    await page.keyboard.press('Meta+z');
    assert.equal(await page.locator('[data-attest]:checked').count(), 0);
    await page.setViewportSize({ width: 1440, height: 1000 });
    assert.equal(
      await page.locator('input[name="sceneState"][value="post-play"]').isChecked(),
      true,
    );
    assert.match(await page.locator('#sourceMeta').innerText(), /post sample anchor/);
    await page.locator('#zoomNative').click();
    assert.deepEqual(
      await page.locator('#frameSurface').evaluate(element => ({
        width: element.getBoundingClientRect().width,
        height: element.getBoundingClientRect().height,
      })),
      { width: 100, height: 200 },
    );
    assert.match(await page.locator('#zoomLabel').innerText(), /1\.00/);
    await page.locator('#zoomFit').click();
    assert.match(
      await page.locator('#comparisonOutput').innerText(),
      /A context participant-or-official.*B context other-person/,
    );
    assert.match(
      await page.locator('#comparisonOutput').innerText(),
      /Observed scene agrees/,
    );
    assert.equal(await page.locator('.reference-box').count(), 1);
    assert.equal(await page.locator('.reference-pose-point').count(), 4);
    await page.locator('[data-tool="person"]').click();
    await page.locator('#addCenteredMark').click();
    assert.equal(await page.locator('#labels li').count(), 2);
    assert.match(await page.locator('#labels li').nth(0).innerText(), /^Person 1 ·/);
    assert.match(await page.locator('#labels li').nth(1).innerText(), /^Person 2 ·/);
    await page.locator('#labels li').nth(0).click();
    assert.equal(await page.locator('#selectionTitle').innerText(), 'Person 1 selected');
    assert.match(await page.locator('#personSelectionHint').innerText(), /Person 1 is selected/);
    assert.match(await page.locator('#poseGuidance').innerText(), /Person 1/);
    assert.equal(
      await page.locator('.mark-box.person.selected').getAttribute('aria-label'),
      'Select Person 1 mark',
    );
    await page.locator('#labels li').nth(1).click();
    assert.equal(await page.locator('#selectionTitle').innerText(), 'Person 2 selected');
    assert.equal(await page.locator('.mark-box.person.selected').count(), 1);
    await page.locator('#labels li').nth(0).click();
    page.once('dialog', dialog => dialog.accept());
    await page.locator('#splitFilter').selectOption('train');
    assert.equal(await page.locator('#personSelectionHint').isHidden(), true);
    assert.equal(await page.locator('#posePanel').isHidden(), true);
    assert.equal(await page.locator('#poseTargetName').innerText(), 'this selected person');
    await page.locator('#splitFilter').selectOption('validation');
    await page.locator('#frameIdentity').filter({ hasText: 'CLIP-A' }).waitFor();
    await page.locator('#labels li').nth(0).click();
    assert.equal(await page.locator('.pose-point:not(.reference-pose-point)').count(), 1);
    await page.locator('#pointTools [data-point="left_wrist"]').click();
    assert.equal(
      await page.locator('#pointTools [data-point="left_wrist"]').getAttribute('aria-pressed'),
      'true',
    );
    await page.locator('.pose-point:not(.reference-pose-point)').click();
    assert.equal(
      await page.locator('#pointTools [data-point="left_wrist"]').getAttribute('aria-pressed'),
      'false',
    );
    await page.locator('#personContext').selectOption('other-person');
    assert.equal(await page.locator('#posePanel').isHidden(), true);
    assert.equal(await page.locator('.pose-point:not(.reference-pose-point)').count(), 0);
    await page.keyboard.press('Meta+z');
    await page.locator('#labels li').first().click();
    assert.equal(await page.locator('#posePanel').isHidden(), false);
    assert.match(await page.locator('#poseGuidance').innerText(), /anatomical sides/);
    assert.match(await page.locator('#poseGuidance').innerText(), /Occluded or Not assessable/);

    await page.locator('#seedVerifier').click();
    assert.match(await page.locator('#status').innerText(), /attempt B/);
    assert.equal(
      await page.locator('#attemptTitle').innerText(),
      'Resolution C · seeded from attempt B',
    );
    assert.equal(await page.locator('.mark-box').count(), 1);
    assert.equal(await page.locator('#undo').isDisabled(), true);
    page.once('dialog', dialog => dialog.accept());
    await page.locator('#reloadDraft').click();
    assert.equal(
      await page.locator('#attemptTitle').innerText(),
      'Resolution C · seeded from attempt A',
    );
    assert.equal(await page.locator('.reference-box').count(), 1);
    assert.match(await page.locator('#toggleVerifierOverlay').innerText(), /Hide B/);

    await page.keyboard.press('b');
    await page.locator('#addCenteredMark').focus();
    await page.keyboard.press('Enter');
    const selected = page.locator('.mark-box.volleyball.selected');
    const leftBefore = await selected.evaluate(element => element.style.left);
    await page.keyboard.press('ArrowRight');
    assert.notEqual(await selected.evaluate(element => element.style.left), leftBefore);
    const widthBefore = await selected.evaluate(element => element.style.width);
    await page.keyboard.press('Shift+ArrowRight');
    assert.notEqual(await selected.evaluate(element => element.style.width), widthBefore);
    await selected.focus();
    await page.keyboard.press('ArrowRight');
    assert.equal(
      await page.evaluate(() => document.activeElement?.classList.contains('mark-box')),
      true,
    );
    const leftBeforeCancelledSeed = await selected.evaluate(element => element.style.left);
    page.once('dialog', dialog => dialog.dismiss());
    await page.locator('#seedVerifier').click();
    assert.equal(
      await selected.evaluate(element => element.style.left),
      leftBeforeCancelledSeed,
    );
    assert.equal(
      await page.locator('#attemptTitle').innerText(),
      'Resolution C · seeded from attempt A',
    );
    await selected.focus();
    await page.keyboard.press('Delete');
    assert.equal(
      await page.evaluate(() => document.activeElement?.classList.contains('mark-box')),
      true,
    );
    let deletionGuard = 20;
    while (await page.locator('.mark-box').count()) {
      await page.locator('#deleteSelected').click();
      deletionGuard -= 1;
      assert.ok(deletionGuard > 0, 'fixture should have fewer than 20 marks');
    }
    assert.equal(
      await page.evaluate(() => document.activeElement?.id),
      'addCenteredMark',
    );
    await page.locator('#markFrameUnreviewable').click();
    assert.equal(await page.locator('.mark-box.ignore').count(), 1);
    assert.equal(
      await page.locator('input[name="sceneState"][value="uncertain"]').isChecked(),
      true,
    );
    assert.equal(
      await page.locator('input[name="ballState"][value="uncertain"]').isChecked(),
      true,
    );
    assert.match(await page.locator('#labels').innerText(), /frame-unreviewable/);

    page.once('dialog', dialog => dialog.accept());
    await page.locator('#reloadDraft').click();
    await page.setViewportSize({ width: 580, height: 900 });
    await Promise.all([
      page.waitForResponse(response =>
        response.url().endsWith(`/api/annotation/${frameId}`)
      ),
      page.locator('#stateFilter').selectOption('all'),
    ]);
    await page.locator('#frameQueue [data-index="1"]').focus();
    await page.keyboard.press('Enter');
    await page.locator('#frameIdentity').filter({ hasText: 'CLIP-B' }).waitFor();
    assert.equal(await page.locator('#previousFrameInspector').isDisabled(), false);
    assert.equal(await page.locator('#nextFrameInspector').isDisabled(), true);
    assert.equal(
      await page.locator('#frameQueue [data-index="1"]').getAttribute('aria-current'),
      'true',
    );
    assert.equal(
      await page.evaluate(
        () => document.activeElement?.dataset?.index === '1',
      ),
      true,
    );
    assert.equal(
      await page.locator('#attemptTitle').innerText(),
      'Resolved canonical result',
    );
    assert.equal(await page.locator('.mark-box').count(), 1);
    assert.equal(await page.locator('[data-attest]:checked').count(), 5);
    assert.equal(await page.locator('#comparisonActions').isHidden(), true);
    assert.equal(await page.locator('#seedPrimary').isDisabled(), true);
    assert.equal(await page.locator('#reopenFrame').isDisabled(), true);
    assert.equal(await page.locator('#reopenFrame').getAttribute('aria-disabled'), 'true');
    assert.match(await page.locator('#status').innerText(), /Browse\/triage only/);
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
    await new Promise(resolve => server.close(resolve));
  }
  console.log('Film Room Vision annotation UI v2: PASS');
}

main().catch(error => {
  console.error(error);
  server.close();
  process.exitCode = 1;
});
