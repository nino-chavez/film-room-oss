#!/usr/bin/env node

import { readFile } from 'node:fs/promises';
import process from 'node:process';
import { chromium } from 'playwright';

const [invitesPath, originText] = process.argv.slice(2);
if (!invitesPath || !originText) {
  console.error('usage: probe-browser.mjs <private-invites.json> <http-origin>');
  process.exit(2);
}
const origin = new URL(originText).origin;
const invitations = JSON.parse(await readFile(invitesPath, 'utf8'));
const ownerToken = new URL(invitations.owner_url).hash.slice('#token='.length);
const browser = await chromium.launch({ headless: true });

try {
  const ownerContext = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const owner = await ownerContext.newPage();
  await owner.goto(`${origin}/owner#token=${ownerToken}`);
  await owner.getByRole('heading', { name: /court-vision calibration panel/i }).waitFor();
  await owner.getByLabel('Optional display name').fill('Synthetic browser reviewer');
  await owner.getByRole('button', { name: 'Create isolated invite' }).click();
  const inviteCode = owner.locator('#newInvite code');
  await inviteCode.waitFor();
  const reviewerUrl = await inviteCode.textContent();
  if (!reviewerUrl?.includes('/review#token=')) throw new Error('owner UI did not return a private reviewer fragment');
  await owner.reload();
  await owner.getByText('Synthetic browser reviewer').first().waitFor();
  if ((await owner.locator('body').innerText()).match(/scene_state|active-play|ball_state/)) {
    throw new Error('owner UI leaked label content before the blind gate');
  }

  const reviewerContext = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const reviewer = await reviewerContext.newPage();
  await reviewer.goto(reviewerUrl.replace('https://local.test', origin));
  await reviewer.getByRole('heading', { name: 'Review what the pixels show.' }).waitFor();
  await reviewer.getByText(/never see another reviewer/i).waitFor();
  await reviewer.getByRole('button', { name: 'Start private review' }).click();
  await reviewer.waitForURL(`${origin}/lab`);
  await reviewer.locator('#frameImage').waitFor({ state: 'visible' });
  await reviewer.waitForFunction(() => {
    const image = document.querySelector('#frameImage');
    return image?.complete && image.naturalWidth > 0;
  });
  await reviewer.getByRole('button', { name: 'Start with step 1' }).click();
  await reviewer.getByLabel('Active play').check();
  await reviewer.getByLabel('Absent').check();
  await reviewer.getByRole('button', { name: 'I completed all five checks' }).click();
  await reviewer.getByText('Private draft saved to this reviewer seat.').waitFor();
  if (!(await reviewer.locator('#submitAttempt').isEnabled())) {
    throw new Error('valid synthetic draft did not enable the seal control');
  }
  const inspector = await reviewer.locator('#inspectorScroll').evaluate(element => ({
    clientHeight: element.clientHeight,
    scrollHeight: element.scrollHeight,
    overflowY: getComputedStyle(element).overflowY,
  }));
  if (inspector.scrollHeight <= inspector.clientHeight || !/auto|scroll/.test(inspector.overflowY)) {
    throw new Error('cold-entry inspector is not independently scrollable');
  }
  await reviewer.reload();
  await reviewer.waitForFunction(() =>
    document.querySelector('input[name="sceneState"][value="active-play"]')?.checked &&
    document.querySelector('input[name="ballState"][value="absent"]')?.checked
  );

  const mobile = await browser.newPage({ viewport: { width: 390, height: 844 } });
  await mobile.goto(reviewerUrl.replace('https://local.test', origin));
  await mobile.getByRole('heading', { name: 'Review what the pixels show.' }).waitFor();
  const mobileOverflow = await mobile.evaluate(
    () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
  );
  if (mobileOverflow) throw new Error('reviewer landing page overflows horizontally at 390px');

  console.log(JSON.stringify({
    boundary: 'synthetic-local-browser-only',
    owner_created_private_invite: true,
    pre_reveal_owner_label_leak: false,
    cold_reviewer_explanation_visible: true,
    real_private_frame_loaded: true,
    inspector_independently_scrollable: true,
    server_draft_resumed_after_reload: true,
    mobile_landing_390px_no_horizontal_overflow: true,
  }, null, 2));
} finally {
  await browser.close();
}
