#!/usr/bin/env node
"use strict";

const assert = require("node:assert/strict");
const { chromium } = require("playwright");

const baseURL = process.env.FILMROOM_AUDIT_URL;
const chrome = process.env.FILMROOM_AUDIT_CHROME ||
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";

async function noHorizontalOverflow(page, label) {
  const dimensions = await page.evaluate(() => ({
    viewport: document.documentElement.clientWidth,
    document: document.documentElement.scrollWidth,
    body: document.body.scrollWidth,
  }));
  assert(dimensions.document <= dimensions.viewport,
    `${label}: document overflow ${JSON.stringify(dimensions)}`);
  assert(dimensions.body <= dimensions.viewport,
    `${label}: body overflow ${JSON.stringify(dimensions)}`);
}

async function workspaceGeometry(page) {
  return page.evaluate(() => {
    const rect = selector => {
      const bounds = document.querySelector(selector).getBoundingClientRect();
      return {
        top: bounds.top,
        left: bounds.left,
        width: bounds.width,
        height: bounds.height,
      };
    };
    return {
      task: rect("#publish .workflow-task-band"),
      workspace: rect("#publish #chain"),
      rail: rect(".deliver2-output-rail"),
      manifest: rect(".deliver2-manifest-panel"),
      utility: rect("#deliver-utility"),
    };
  });
}

function assertStableWorkspace(before, after, label) {
  for (const region of ["task", "workspace", "rail", "manifest"])
    for (const property of ["top", "left", "width", "height"])
      assert(Math.abs(after[region][property] - before[region][property]) < .5,
        `${label}: output selection changed ${region}.${property}: ` +
          JSON.stringify({ before, after }));
  for (const property of ["top", "left", "width"])
    assert(Math.abs(after.utility[property] - before.utility[property]) < .5,
      `${label}: output selection changed utility.${property}: ` +
        JSON.stringify({ before, after }));
}

async function chooseOutput(page, output) {
  const control = page.locator(
    `.deliver2-output-choice[data-deliver-output="${output}"]`,
  );
  await control.click();
  await page.waitForFunction(selected =>
    document.activeElement?.dataset.deliverOutput === selected, output);
  assert.equal(await control.getAttribute("aria-current"), "true");
}

(async () => {
  assert(baseURL, "FILMROOM_AUDIT_URL is required");
  const browser = await chromium.launch({ headless: true, executablePath: chrome });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("console", message => {
    if (message.type() === "error" && !message.text().includes("404 (Not Found)"))
      errors.push(message.text());
  });

  try {
    await page.goto(`${baseURL}/?start=deliver`, { waitUntil: "networkidle" });
    await page.locator("#publish").waitFor({ state: "visible" });
    await page.locator("#deliver-state[data-state='incomplete']")
      .waitFor({ state: "visible" });

    assert.equal(await page.locator(".brand-mark").count(), 1);
    assert.equal(await page.locator(".deliver2-output-choice").count(), 5);
    assert.equal(await page.locator("#deliver-review-progress").innerText(),
      "2 of 99 reviewed");
    assert.match(await page.locator("#deliver-state").innerText(),
      /this reviewed-clips manifest/i);
    assert.equal(await page.locator(".deliver2-warning a").count(), 0,
      "identity recovery must not be duplicated inside the warning");
    const setupAction = page.locator("#deliver-primary-action");
    assert.equal(await setupAction.innerText(), "Set delivery identity");
    assert.equal(await setupAction.isEnabled(), true);
    await noHorizontalOverflow(page, "1440x900 Reviewed clips");

    const reviewedGeometry = await workspaceGeometry(page);
    await chooseOutput(page, "highlights");
    assert.equal(await page.locator(".deliver2-utility-heading span").innerText(),
      "1 clip");
    assert.match(await page.locator("#deliver-state").innerText(),
      /this reel manifest/i);
    assertStableWorkspace(reviewedGeometry, await workspaceGeometry(page),
      "Highlight reel");

    await chooseOutput(page, "report");
    assert.match(await page.locator("#deliver-state").innerText(),
      /report's reviewed work/i);
    assertStableWorkspace(reviewedGeometry, await workspaceGeometry(page),
      "Event report");

    await chooseOutput(page, "captions");
    await page.locator(".deliver2-caption-row").first().waitFor({ state: "visible" });
    await page.waitForFunction(() =>
      document.activeElement?.dataset.deliverOutput === "captions");
    assert.match(await page.locator("#deliver-state").innerText(),
      /not eligible for caption drafts/i);
    assertStableWorkspace(reviewedGeometry, await workspaceGeometry(page),
      "Caption drafts");

    await chooseOutput(page, "files");
    assert.match(await page.locator("#deliver-state").innerText(),
      /generated-file history is unchanged/i);
    assert.equal(await page.locator("#deliver-primary-action").count(), 0,
      "empty Generated files must not advertise an unavailable primary action");
    assert.match(await page.locator(".deliver2-action-consequence").innerText(),
      /No recorded local output is available to reveal/i);
    assertStableWorkspace(reviewedGeometry, await workspaceGeometry(page),
      "Generated files");

    for (const viewport of [
      { width: 800, height: 600, label: "800x600" },
      { width: 720, height: 450, label: "200-percent effective" },
    ]) {
      await page.setViewportSize(viewport);
      await chooseOutput(page, "reviewed");
      await noHorizontalOverflow(page, `${viewport.label} Deliver`);
      assert.equal(await page.locator(
        '.deliver2-output-choice[data-deliver-output="reviewed"][aria-current="true"]'
      ).isVisible(), true);
      assert.equal(await page.locator(".deliver2-manifest-panel").isVisible(), true);
      await setupAction.scrollIntoViewIfNeeded();
      assert.equal(await setupAction.isVisible(), true,
        `${viewport.label}: recovery primary action must remain reachable`);
      await page.locator(
        '.deliver2-output-choice[data-deliver-output="reviewed"]'
      ).focus();
      await page.keyboard.press("ArrowDown");
      assert.equal(await page.locator(
        '.deliver2-output-choice[data-deliver-output="highlights"]'
      ).getAttribute("aria-current"), "true");
    }

    await page.keyboard.press("?");
    assert.equal(await page.locator("#deliver-keys").isVisible(), true);
    await page.keyboard.press("Escape");
    assert.equal(await page.locator("#deliver-keys").isHidden(), true);
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
  console.log("Desktop Deliver packaged browser contract: PASS");
})().catch(error => {
  console.error(error.stack || error);
  process.exit(1);
});
