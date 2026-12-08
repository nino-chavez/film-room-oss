#!/usr/bin/env node
/* Rendered click-through verification for the synthetic multi-review prototype. */

const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const { chromium } = require('@playwright/test');

const root = path.resolve(__dirname, '..');
const prototypeRoot = path.join(root, 'research', 'vision-multi-review-prototype');
const deploymentHeaders = fs.readFileSync(path.join(prototypeRoot, '_headers'), 'utf8');
const files = {
  '/': ['index.html', 'text/html'],
  '/prototype.css': ['prototype.css', 'text/css'],
  '/prototype.js': ['prototype.js', 'text/javascript'],
};

const server = http.createServer((request, response) => {
  const url = new URL(request.url, 'http://127.0.0.1');
  const file = files[url.pathname];
  if (!file) {
    response.writeHead(404);
    response.end('not found');
    return;
  }
  response.writeHead(200, {
    'Content-Type': file[1],
    'Cache-Control': 'no-store',
    'Content-Security-Policy': "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'",
    'X-Frame-Options': 'DENY',
    'X-Content-Type-Options': 'nosniff',
  });
  response.end(fs.readFileSync(path.join(prototypeRoot, file[0])));
});

async function main() {
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const address = server.address();
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  page.on('console', message => {
    if (message.type() === 'error') errors.push(message.text());
  });
  page.on('pageerror', error => errors.push(error.message));

  try {
    assert.match(deploymentHeaders, /Cache-Control: no-store/);
    assert.match(deploymentHeaders, /X-Robots-Tag: noindex, nofollow, noarchive/);
    assert.match(deploymentHeaders, /frame-ancestors 'none'/);
    await page.goto(`http://127.0.0.1:${address.port}/`, { waitUntil: 'networkidle' });
    assert.equal(
      await page.locator('meta[name="robots"]').getAttribute('content'),
      'noindex, nofollow, noarchive',
    );
    await page.getByRole('heading', { name: 'Human review panel' }).waitFor();
    assert.match(await page.locator('#panelProgressCopy').textContent(), /26 of 90/);
    assert.equal(await page.locator('#revealResults').isDisabled(), true);
    assert.match(await page.locator('body').textContent(), /Labels, counts, and notes remain sealed/);

    await page.getByRole('button', { name: 'Preview' }).first().click();
    await page.getByRole('heading', { name: /Welcome back/ }).waitFor();
    assert.match(await page.locator('body').textContent(), /Your review stays private/);
    assert.match(await page.locator('body').textContent(), /18 of 30 sealed/);
    await page.reload({ waitUntil: 'networkidle' });
    assert.equal(await page.locator('#reviewerGreeting').textContent(), 'Welcome back');

    await page.locator('#reviewerName').fill('Synthetic Reviewer');
    await page.locator('#enterWorkspace').click();
    await page.locator('#sealPrototypeFrame').waitFor();
    assert.match(await page.locator('#workspaceSeat').textContent(), /Reviewer A · private workspace/);
    await page.locator('#sealPrototypeFrame').click();
    assert.match(await page.locator('#labProgressCopy').textContent(), /19 of 30/);
    await page.locator('#saveAndLeave').click();
    assert.match(await page.getByRole('heading', { name: /Welcome back/ }).textContent(), /Synthetic Reviewer/);

    await page.locator('.owner-return').click();
    await page.locator('#simulateComplete').click();
    assert.equal(await page.locator('#revealResults').isEnabled(), true);
    assert.match(await page.locator('#gateTitle').textContent(), /Every active reviewer is complete/);
    await page.locator('#revealResults').click();
    await page.getByRole('heading', { name: 'Agreement is ready to inspect.' }).waitFor();
    assert.match(await page.locator('body').textContent(), /Needs adjudication/);

    await page.setViewportSize({ width: 390, height: 844 });
    await page.getByRole('button', { name: 'Back to campaign' }).click();
    const bodyWidth = await page.locator('body').evaluate(element => ({
      scrollWidth: element.scrollWidth,
      clientWidth: element.clientWidth,
    }));
    assert.ok(bodyWidth.scrollWidth <= bodyWidth.clientWidth + 1, JSON.stringify(bodyWidth));
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
    await new Promise(resolve => server.close(resolve));
  }

  console.log('vision multi-review prototype rendered encounter: PASS');
}

main().catch(error => {
  console.error(error);
  server.close(() => process.exit(1));
});
