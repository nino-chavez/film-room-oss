import { test, expect } from '@playwright/test';

// @smoke happy paths per top-level flow (DESIGN.md testing baseline).

async function openBootedApp(page) {
  await page.goto('/');
  // boot() fetches queue/reel + queue/rally before the grid renders; goto()
  // resolves on document load, not on that async data arriving. Without an
  // explicit wait this is a race — usually won by boot() locally, but not
  // guaranteed, and D2's extra stylesheet round-trip (/ui.css -> its own
  // @import of /tokens/desktop.css) shifted timing enough to expose it.
  await page.locator('#revview > *').first().waitFor({ state: 'attached' });
  await expect(page.locator('body')).toHaveAttribute('data-booted', 'true');
  // boot() renders every view's initial state up front (drawJobs() included,
  // for the rail drawer) — a throw anywhere in that chain still leaves the
  // page mostly working (whatever ran before the throw already painted) but
  // prepends the boot-failure banner, which is easy to miss if a test only
  // checks the specific elements it expects and never asserts the failure
  // banner's ABSENCE. It ate one real bug this session; not letting it hide.
  expect(await page.locator('#booterr').count()).toBe(0);
}

test('@smoke app shell boots: pipeline-order nav, Ingest focused with Review ready', async ({ page }) => {
  await openBootedApp(page);
  // P6: phase order Ingest → Review → Deliver → Handoff, Library set apart; no Jobs button
  expect(await page.locator('.workflow-nav button').allTextContents())
    .toEqual(['Ingest', 'Review', 'Deliver', 'Handoff']);
  await expect(page.locator('nav.shell-nav > .library-button')).toHaveText('Library');
  await expect(page.locator('.utility-nav #shell-keys-button')).toContainText('Keys');
  await expect(page.locator('.utility-nav #settings-link')).toHaveText('Settings');
  await expect(page.locator('.utility-nav a[href="/help"]')).toHaveText('Help');
  await expect(page.locator('#ingest')).toBeVisible();
  await expect(page.locator('#review')).toBeHidden();
  await expect(page.locator('.direct-review-shell')).toHaveCount(1);
  const selectedDecisions = page.locator(
    '.direct-review-card[data-selected="true"] .direct-review-card-actions');
  await expect(selectedDecisions.locator('button')).toHaveCount(3);
  await expect(selectedDecisions.locator('[data-review-decision="keep"]')).toContainText('Keep');
  await expect(selectedDecisions.locator('[data-review-decision="pick"]')).toContainText('Highlight');
  await expect(selectedDecisions.locator('[data-review-decision="reject"]')).toContainText('Reject');
  for (const dest of ['ingest', 'library', 'publish', 'handoff', 'review']) {
    await page.locator(`nav button[data-v="${dest}"]`).click();
    await expect(page.locator(`#${dest}`)).toBeVisible();
  }
});

test('@smoke semantic task context: skip, named regions, focus, and picker actions', async ({ page }) => {
  const install = await page.request.post('/api/sample/install');
  expect(install.ok()).toBeTruthy();
  await openBootedApp(page);

  await page.keyboard.press('Tab');
  const skip = page.getByRole('link', { name: 'Skip to current job' });
  await expect(skip).toBeFocused();
  await expect(skip).toBeVisible();
  await page.keyboard.press('Enter');
  await expect(page.locator('#workspace')).toBeFocused();

  for (const dest of ['ingest', 'review', 'publish', 'handoff', 'library']) {
    const button = page.locator(`nav button[data-v="${dest}"]`);
    await expect(button).toHaveAttribute('aria-controls', dest);
    await button.click();
    const section = page.locator(`#${dest}`);
    const titleId = await section.getAttribute('aria-labelledby');
    expect(titleId).toBeTruthy();
    if (dest === 'review')
      await expect(page.locator(
        '.direct-review-card[data-selected="true"] .direct-review-media-select')).toBeFocused();
    else if (dest === 'library')
      await expect(page.locator('#f-q')).toBeFocused();
    else
      await expect(page.locator(`#${titleId}`)).toBeFocused();
  }

  await expect(page.locator('#i-choose'))
    .toHaveAttribute('aria-label', 'Choose footage folder');
  await expect(page.locator('.task-header .context-pill')).toHaveCount(6);
  expect(await page.evaluate(() => [
    thumbOf('proxies/Cutting Board Sample/SAMPLE-001.mp4'),
    thumbOf('data/proxies/Cutting Board Sample/SAMPLE-001.mp4'),
  ])).toEqual([
    '/media/thumbs/Film%20Room%20Sample/SAMPLE-001.jpg',
    '/media/data/thumbs/Film%20Room%20Sample/SAMPLE-001.jpg',
  ]);

  await page.goto('/setup');
  await page.keyboard.press('Tab');
  const setupSkip = page.getByRole('link', { name: 'Skip to setup choices' });
  await expect(setupSkip).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.locator('#workspace')).toBeFocused();
  for (const label of [
    'Choose archive folder',
    'Choose finished-work folder',
    'Choose vertical club mark PNG',
    'Choose horizontal wordmark PNG',
  ]) {
    await expect(page.locator(`button[aria-label="${label}"]`)).toHaveCount(1);
  }
});

test('@smoke handoff page: exact package contents and membership render', async ({ page }) => {
  await openBootedApp(page);
  await page.locator('nav button[data-v="handoff"]').click();
  await expect(page.locator('#handoff-membership')).toBeVisible();
  await expect(page.locator('#handoff-package-list .handoff2-package-item'))
    .toHaveCount(7);
  await expect(page.locator('#handoff-primary-action')).toBeVisible();
});

test('@smoke ingest page: source, event, bounded preparation task', async ({ page }) => {
  await openBootedApp(page);
  await page.locator('nav button[data-v="ingest"]').click();
  await expect(page.locator('#i-dir')).toBeVisible();
  await expect(page.locator('#i-event-target')).toBeVisible();
  await expect(page.locator('.ingest2-trust span')).toHaveCount(4);
  await expect(page.locator('#i-go')).toHaveText(
    /^(Analyze footage|Fix setup and return)$/,
  );
});

test('@smoke deliver caption drafts: selected editor, platform switch, edit round-trips', async ({ page }) => {
  await openBootedApp(page);
  await page.locator('nav button[data-v="publish"]').click();
  await page.locator('#active-event').selectOption('mens-grass-tournament');
  await page.getByRole('button', { name: 'Caption drafts' }).click();
  await expect(page.locator('#deliver-manifest .deliver2-caption-row').first()).toBeVisible();
  expect(await page.locator('#deliver-manifest .deliver2-caption-row').count())
    .toBeGreaterThan(0);
  await expect(page.locator('#deliver-utility #deliver-caption-editor')).toHaveCount(1);
  await expect(page.locator('#deliver-caption-editor')).toHaveValue(/\S/);
  await page.locator('#deliver-caption-platform').selectOption('x');
  await expect(page.locator('#deliver-caption-editor')).toHaveCount(1);
  await page.locator('#deliver-caption-platform').selectOption('instagram');
  await expect(page.locator('#deliver-caption-editor')).toHaveCount(1);
  const box = page.locator('#deliver-caption-editor');
  await box.fill('smoke-test caption');
  await box.blur();
  await expect(page.locator('#deliver-caption-editor')).toHaveValue('smoke-test caption');
  const box2 = page.locator('#deliver-caption-editor');
  await box2.fill('');
  await box2.blur();
  await expect(box2).toHaveValue(/\S/);
});

test('@smoke one working event stays synchronized across Review, Deliver, Handoff, and title', async ({ page }) => {
  await openBootedApp(page);
  const options = await page.locator('#active-event option').allTextContents();
  expect(options.length).toBeGreaterThan(1);
  const chosen = options.at(-1);
  await page.locator('nav button[data-v="review"]').click();
  await page.locator('#active-event').selectOption({ label: chosen });
  for (const dest of ['review', 'publish', 'handoff']) {
    await page.locator(`nav button[data-v="${dest}"]`).click();
    await expect(page.locator('#active-event')).toHaveValue(chosen);
    await expect(page.locator(`#${dest} [data-event-context]`)).toHaveText(chosen);
    await expect(page).toHaveTitle(`Film Room — ${chosen}`);
    await expect(page.locator('#d-event')).toHaveValue(chosen);
    await expect(page.locator('#h-event')).toHaveValue(chosen);
  }
  // Changing scope while Review is hidden must rebuild its event-scoped
  // workspace when the operator returns, not reveal stale cards.
  const alternate = options.find(option => option !== chosen);
  await page.locator('nav button[data-v="publish"]').click();
  await page.locator('#active-event').selectOption({ label: alternate });
  await page.locator('nav button[data-v="review"]').click();
  await expect(page.locator('#active-event')).toHaveValue(alternate);
  await expect(page.locator('.direct-review-task')).toContainText(
    /Play and decide here/);
  await page.locator('nav button[data-v="library"]').click();
  await expect(page.locator('#fixed-scope')).toHaveText('All events');
  await expect(page).toHaveTitle('Film Room — Library');
  await page.locator('nav button[data-v="ingest"]').click();
  await expect(page.locator('#fixed-scope')).toHaveText('New event · draft');
  await expect(page).toHaveTitle(/Film Room — New event/);
});

test('@smoke library facets filter and tiles render', async ({ page }) => {
  await openBootedApp(page);
  await page.locator('nav button[data-v="library"]').click();
  await expect(page.locator('.libgrid .tile').first()).toBeVisible();
  const eventBefore = await page.locator('#active-event').inputValue();
  const selected = page.locator('.libgrid .tile').nth(1);
  await selected.click();
  await expect(selected).toHaveAttribute('aria-selected', 'true');
  await expect(page.locator('#library-inspect')).toBeVisible();
  await expect(page.locator('#active-event')).toHaveValue(eventBefore);
  await page.locator('#f-decision').selectOption('pick');
  await expect(page.locator('#f-n')).toContainText('of');
});

test('@smoke selections: save the current facets, apply a saved one (grammar delta 3)', async ({ page }) => {
  // selections are append-only by design (no delete API, matching reviews/
  // roles/rights) — a real POST here would leave a permanent row in the
  // shared dev DB on every single test run, forever. Intercepted instead:
  // proves the client sends the right request and applies the right
  // response, without accumulating junk in an operator's real selection list.
  let posted = null;
  await page.route('**/api/selections', route => {
    if (route.request().method() === 'POST') {
      posted = JSON.parse(route.request().postData());
      return route.fulfill({ status: 200, contentType: 'application/json',
        body: JSON.stringify({ ok: true, selection: { id: 999, ...posted,
          created_at: 'test' } }) });
    }
    route.continue();
  });
  await openBootedApp(page);
  await page.locator('nav button[data-v="library"]').click();
  await page.locator('.tile').first().waitFor();
  await page.locator('#f-decision').selectOption('reject');
  await page.locator('#f-save-open').click();
  await expect(page.locator('#f-save-pop')).toBeVisible();
  const name = 'smoke test search';
  await page.locator('#f-save-name').fill(name);
  await page.locator('#f-save-confirm').click();
  await expect(page.locator('#f-save-pop')).toBeHidden();
  expect(posted.name).toBe(name);
  expect(posted.facets['f-decision']).toBe('reject');
  await expect(page.locator('#f-selections')).toContainText(name);
  // reset, then applying the (locally cached) saved selection restores the
  // facet — proves the apply path reads back what save sent, not just that
  // its name appeared in the source rail
  await page.locator('#f-decision').selectOption('');
  await page.locator(
    `[data-library-source="selection"][title="${name}"]`,
  ).click();
  await expect(page.locator('#f-decision')).toHaveValue('reject');
});

test('@smoke CTA lint: no destination shows competing primary actions (DESIGN.md invariant 4)', async ({ page }) => {
  await openBootedApp(page);
  // Ingest and Library have one unambiguous single-action button each
  // (DESIGN.md rule 4's own examples: "analyze the card dump", the live
  // save-as-selection). Publish/Review/Handoff are multi-step or per-row
  // surfaces whose "primary action" doesn't reduce to one static button —
  // asserting one there would be a guess dressed as a mechanical check, so
  // this stays a no-competing-primaries ceiling everywhere, with an exact
  // count only where the mapping to DESIGN.md's own text is unambiguous.
  for (const dest of ['ingest', 'review', 'publish', 'handoff', 'library']) {
    await page.locator(`nav button[data-v="${dest}"]`).click();
    const n = await page.locator(`#${dest} [data-cta="primary"]`).count();
    expect(n, `#${dest} has ${n} elements marked data-cta="primary"`).toBeLessThanOrEqual(1);
  }
  await page.locator('nav button[data-v="ingest"]').click();
  await expect(page.locator('#ingest [data-cta="primary"]')).toHaveCount(1);
  await page.locator('nav button[data-v="library"]').click();
  await expect(page.locator('#library [data-cta="primary"]')).toHaveCount(1);
});

test('@smoke deliver manifest: five outputs, scoped manifest, bounded utility', async ({ page }) => {
  await openBootedApp(page);
  await page.locator('nav button[data-v="publish"]').click();
  await expect(page.locator('#publish-title')).toHaveText('Prepare a local output');
  await expect(page.locator('#deliver-output-list .deliver2-output-choice')).toHaveCount(5);
  await expect(page.locator('#deliver-manifest')).toBeVisible();
  await expect(page.locator('#deliver-utility')).toBeVisible();
  expect(await page.locator('#d-event option[value=""]').count()).toBe(0);
  for (const output of [
    'Reviewed clips', 'Highlight reel', 'Event report', 'Caption drafts', 'Generated files',
  ]) {
    await expect(page.getByRole('button', { name: output })).toBeVisible();
  }
});

test('@smoke demoted jobs page reachable via the rail drawer (history only)', async ({ page }) => {
  await openBootedApp(page);
  await page.locator('#strip').click();
  await page.locator('#rail-jobs-link').click();
  await expect(page.locator('#jobs')).toBeVisible();
  await expect(page.locator('#jobrows .jobrow').first()).toBeVisible();
  // Jobs remains history-only. "Open in Review" enters the bounded
  // segmentation-QA utility without reviving the superseded Grid/Detail UI.
  await expect(page.locator('#rallylist')).toHaveCount(0);
  await page.locator('.jobrow .goqa').click();
  await expect(page.locator('#review')).toBeVisible();
  await expect(page.locator('#revview .first-value')).toContainText('Segmentation QA');
  await expect(page.locator('[data-review-view], .toolbar .mode')).toHaveCount(0);
  await expect(page.locator('.qalist .rally').first()).toBeVisible();
});

test('@smoke activity rail: strip polls jobs, drawer opens with launcher', async ({ page }) => {
  await openBootedApp(page);
  await expect(page.locator('#strip')).toContainText('activity');
  await page.locator('#strip').click();
  await expect(page.locator('#raildrawer')).toBeVisible();
  await expect(page.locator('#launch-analyze')).toBeVisible();
  const jobs = await (await page.request.get('/api/jobs')).json();
  expect(Array.isArray(jobs)).toBe(true);
});

test('@smoke design tokens: /ui.css imports /tokens/desktop.css, G1-picked values resolve', async ({ page }) => {
  await openBootedApp(page);
  const res = await page.request.get('/ui.css');
  expect(res.ok()).toBe(true);
  expect(await res.text()).toContain('@import url("/tokens/desktop.css")');
  const tokRes = await page.request.get('/tokens/desktop.css');
  expect(tokRes.ok()).toBe(true);
  const tokCss = await tokRes.text();
  expect(tokCss).toContain('--film-desktop-bg-lch'); // G1 pick: A "Cutting Room"
  expect(tokCss).toContain('--accent:');
});
