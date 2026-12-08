#!/usr/bin/env node
"use strict";

/** Capture and verify the staged large-library/adversarial-data state.
 *
 * Run against tests/seed_visual_stress.py data and the exact staged release
 * profile. This creates browser evidence, not native package evidence.
 */

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

const root = path.resolve(__dirname, "..");
const baseURL = process.env.FILMROOM_AUDIT_URL || "http://127.0.0.1:8877";
const chrome = process.env.FILMROOM_AUDIT_CHROME ||
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const baselineDir = path.join(root, "tests/visual/baselines");
const receiptDir = path.join(root, "tests/visual/receipts");
const primaryPath = path.join(baselineDir, "library-large-adversarial-1440x900.jpg");
const minimumPath = path.join(baselineDir, "library-large-adversarial-800x600.jpg");
const receiptPath = path.join(receiptDir, "library-large-adversarial.json");

function assertSafe(state, surface) {
  assert.equal(state.executed, false, `${surface}: markup-shaped data executed`);
  assert.equal(state.injectedNodes, 0, `${surface}: markup-shaped data became DOM`);
  assert.equal(state.horizontalOverflow, 0, `${surface}: horizontal overflow`);
}

async function state(page) {
  return page.evaluate(() => ({
    executed: Boolean(window.__FILMROOM_INJECTION__),
    injectedNodes: document.querySelectorAll("[data-film-room-injection]").length,
    literalVisible: document.body.innerText.includes("<img data-film-room-injection"),
    horizontalOverflow:
      document.documentElement.scrollWidth - document.documentElement.clientWidth,
    activeSurface: document.querySelector("section.on")?.id || null,
    viewport: [window.innerWidth, window.innerHeight],
  }));
}

async function main() {
  fs.mkdirSync(baselineDir, { recursive: true });
  fs.mkdirSync(receiptDir, { recursive: true });
  const browser = await chromium.launch({ headless: true, executablePath: chrome });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  const consoleProblems = [];
  let expectedMissingMediaErrors = 0;
  page.on("console", message => {
    if (["error", "warning"].includes(message.type())) {
      if (message.text().includes("status of 404 (Not Found)")) {
        expectedMissingMediaErrors += 1;
      } else {
        consoleProblems.push(`${message.type()}: ${message.text()}`);
      }
    }
  });
  page.on("pageerror", error =>
    consoleProblems.push(`pageerror: ${error.stack || error.message}`));

  try {
    const response = await page.goto(`${baseURL}/?start=library`, {
      waitUntil: "networkidle",
    });
    assert(response, "staged app did not return a main response");
    assert.equal(response.status(), 200);
    const csp = response.headers()["content-security-policy"] || "";
    assert.match(csp, /script-src 'self' 'sha256-/);
    assert.doesNotMatch(csp, /script-src[^;]*'unsafe-inline'/);

    await page.locator("#libgrid .tile").first().waitFor({ state: "visible" });
    assert.equal(await page.locator("#libgrid .tile").count(), 120);
    assert.match(await page.locator("#f-n").innerText(), /128 of 128 clips · showing 120/);
    const tagValues = await page.locator("#f-tag option").evaluateAll(
      options => options.map(option => option.value),
    );
    assert.deepEqual(tagValues, ["", "operator-confirmed-play"]);
    assert.equal(tagValues.includes("rally"), false);
    assert.equal(tagValues.some(value => value.includes("<img")), false);
    await page.locator("#f-tag").selectOption("operator-confirmed-play");
    assert.match(await page.locator("#f-n").innerText(), /25 of 128 clips/);
    await page.locator("#f-tag").selectOption("");
    const libraryPrimary = await state(page);
    assert.equal(libraryPrimary.activeSurface, "library");
    assert.equal(libraryPrimary.literalVisible, true);
    assertSafe(libraryPrimary, "Library primary");
    await page.screenshot({ path: primaryPath, type: "jpeg", quality: 90 });

    const more = page.locator("#f-more");
    assert.equal(await more.count(), 1);
    await more.click();
    assert.equal(await page.locator("#libgrid .tile").count(), 128);
    assert.equal(await more.isVisible(), false);

    await page.locator('nav button[data-v="publish"]').click();
    const publish = await state(page);
    assert.equal(publish.activeSurface, "publish");
    assertSafe(publish, "Publish");
    assert.equal(await page.locator(
      "#deliver-output-list .deliver2-output-choice").count(), 5);

    await page.locator('nav button[data-v="handoff"]').click();
    assert.equal(await page.locator(
      "#handoff-package-list .handoff2-package-item").count(), 7);
    assert.equal(await page.locator("#handoff-membership").isVisible(), true);
    assert.equal(await page.locator("#handoff #h-captions").count(), 0);
    const handoff = await state(page);
    assert.equal(handoff.activeSurface, "handoff");
    assertSafe(handoff, "Handoff");

    await page.locator("#strip").click();
    assert.equal(await page.locator("#raildrawer.open").count(), 1);
    const activityRows = await page.locator("#raildrawer .railrow").count();
    assert(activityRows >= 1, "Activity drawer must retain at least one job row");
    const activity = await state(page);
    assertSafe(activity, "Activity");

    await page.locator('nav button[data-v="library"]').click();
    const longTile = page.locator("#libgrid .tile").filter({
      hasText: "CHAMPIONSHIP-MATCH-POINT-CELEBRATION-WITH-TEAM-AND-SCOREBOARD-CONTEXT-0002",
    });
    assert.equal(await longTile.count(), 1);
    await longTile.click();
    assert.equal(
      await longTile.getAttribute("aria-selected"),
      "true",
    );
    assert.equal((await state(page)).activeSurface, "library");
    await page.locator("#library-open-review").click();
    assert.equal(
      await page.locator(
        '.direct-review-card[data-selected="true"]').getAttribute("data-review-label"),
      "CHAMPIONSHIP-MATCH-POINT-CELEBRATION-WITH-TEAM-AND-SCOREBOARD-CONTEXT-0002",
    );
    const review = await state(page);
    assert.equal(review.activeSurface, "review");
    assertSafe(review, "Review");

    await page.setViewportSize({ width: 800, height: 600 });
    await page.goto(`${baseURL}/?start=library`, { waitUntil: "networkidle" });
    await page.locator("#libgrid .tile").first().waitFor({ state: "visible" });
    const libraryMinimum = await state(page);
    assert.deepEqual(libraryMinimum.viewport, [800, 600]);
    assertSafe(libraryMinimum, "Library minimum");
    await page.screenshot({ path: minimumPath, type: "jpeg", quality: 90 });

    assert.deepEqual(consoleProblems, [], `browser problems: ${consoleProblems.join("\n")}`);
    const receipt = {
      schema: 1,
      status: "pass",
      profile: "exact staged release profile; browser evidence, not native package evidence",
      data: "128 synthetic clips with long and markup-shaped local values",
      checks: {
        exact_hash_csp: true,
        inline_script_unsafe_policy_absent: true,
        markup_executed: false,
        injected_dom_nodes: 0,
        literal_text_remains_visible: true,
        initial_library_tiles: 120,
        load_more_tiles: 128,
        handoff_package_items: 7,
        deliver_output_choices: 5,
        library_preview_then_open_review: true,
        library_operator_confirmed_tags_only: true,
        handoff_caption_rows: 0,
        activity_rows: activityRows,
        library_to_review_focus: true,
        horizontal_overflow_by_surface: {
          library_primary: libraryPrimary.horizontalOverflow,
          publish: publish.horizontalOverflow,
          handoff: handoff.horizontalOverflow,
          activity: activity.horizontalOverflow,
          review: review.horizontalOverflow,
          library_minimum: libraryMinimum.horizontalOverflow,
        },
      },
      captures: [
        { path: path.relative(root, primaryPath), viewport: [1440, 900] },
        { path: path.relative(root, minimumPath), viewport: [800, 600] },
      ],
      console_problems: consoleProblems,
      expected_missing_media_console_events: expectedMissingMediaErrors,
    };
    fs.writeFileSync(receiptPath, `${JSON.stringify(receipt, null, 2)}\n`);
    process.stdout.write(`${JSON.stringify(receipt, null, 2)}\n`);
  } finally {
    await browser.close();
  }
}

main().catch(error => {
  process.stderr.write(`${error.stack || error}\n`);
  process.exitCode = 1;
});
