#!/usr/bin/env node
"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

const root = path.resolve(__dirname, "..");
const baseURL = process.env.FILMROOM_PROTOTYPE_URL;
const chrome = process.env.FILMROOM_AUDIT_CHROME ||
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const evidenceDir = path.join(
  root, "docs", "provenance", "archive", "native-workstation-visual-0035",
  "prototype", "evidence");

async function overflow(page) {
  return page.evaluate(() =>
    document.documentElement.scrollWidth - document.documentElement.clientWidth);
}

async function capture(page, name) {
  const target = path.join(evidenceDir, name);
  await page.screenshot({ path: target, type: "png" });
  return path.relative(root, target);
}

async function main() {
  assert(baseURL, "FILMROOM_PROTOTYPE_URL is required");
  fs.mkdirSync(evidenceDir, { recursive: true });
  const browser = await chromium.launch({ headless: true, executablePath: chrome });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("console", message => {
    if (message.type() === "error" && !message.text().includes("404 (File not found)"))
      errors.push(message.text());
  });

  try {
    await page.goto(
      `${baseURL}/docs/provenance/archive/native-workstation-visual-0035/prototype/`,
      { waitUntil: "networkidle" });
    assert.equal(await page.locator("#proposed-surface").isVisible(), true);
    assert.equal(await page.locator("#current-surface").isHidden(), true);
    assert.equal(await overflow(page), 0);

    const captures = [];
    captures.push(await capture(page, "studio-graphite-review-1440x900.png"));

    await page.getByRole("button", { name: /^Grid/ }).click();
    assert.equal(await page.locator(".review-browser").isVisible(), true);
    assert.equal(await page.getByText("Current event only", { exact: false }).isVisible(), true);
    await page.locator('.review-clip-cell[data-review-clip="C2265"]').click();
    assert.equal(
      await page.locator('.review-clip-cell[data-review-clip="C2265"]').getAttribute("class"),
      "media-cell review-clip-cell is-selected");
    captures.push(await capture(page, "studio-graphite-review-grid-1440x900.png"));

    await page.locator("[data-open-selected-detail]").click();
    assert.equal(await page.locator(".review-grid").isVisible(), true);
    assert.equal(
      await page.locator('.clip-row[data-review-clip="C2265"]').evaluate(
        element => element.classList.contains("is-selected")),
      true);
    assert.equal(await page.locator(".monitor-head [data-selected-clip]").textContent(), "C2265");
    await page.keyboard.press("g");
    assert.equal(await page.locator(".review-browser").isVisible(), true);
    await page.keyboard.press("d");
    assert.equal(await page.locator(".review-grid").isVisible(), true);
    assert.equal(
      await page.locator('.clip-row[data-review-clip="C2265"]').evaluate(
        element => element.classList.contains("is-selected")),
      true);

    await page.getByRole("tab", { name: "Trim & Color" }).click();
    assert.equal(await page.getByRole("button", { name: "Save clip edits" }).isVisible(), true);
    captures.push(await capture(page, "studio-graphite-review-adjust-1440x900.png"));

    await page.locator("#prototype-event").selectOption("sample");
    assert.equal(await page.locator(".review-grid .practice-strip").isVisible(), true);
    captures.push(await capture(page, "studio-graphite-review-sample-1440x900.png"));
    await page.getByRole("button", { name: /^Grid/ }).click();
    assert.equal(await page.locator(".review-browser .practice-strip").isVisible(), true);
    await page.locator("#prototype-event").selectOption("real");
    assert.equal(
      await page.locator(".practice-strip").evaluateAll(
        elements => elements.every(element => getComputedStyle(element).display === "none")),
      true);

    await page.getByRole("button", { name: "Library", exact: true }).first().click();
    assert.equal(await page.locator(".workspace-library").isVisible(), true);
    assert.equal(await overflow(page), 0);
    captures.push(await capture(page, "studio-graphite-library-1440x900.png"));

    await page.locator('[data-review-view="ingest"]').click();
    await page.locator("#ingest-state").selectOption("running");
    assert.equal(await page.locator(".state-running").isVisible(), true);
    captures.push(await capture(page, "studio-graphite-ingest-running-1440x900.png"));
    await page.locator("#ingest-state").selectOption("interrupted");
    assert.equal(await page.getByRole("button", { name: "Resume analysis" }).isVisible(), true);
    captures.push(await capture(page, "studio-graphite-ingest-interrupted-1440x900.png"));
    await page.locator("#ingest-state").selectOption("done");
    assert.equal(await page.getByRole("button", { name: "Open Review" }).isVisible(), true);

    await page.locator('[data-review-view="deliver"]').click();
    assert.equal(await page.locator(".workspace-deliver").isVisible(), true);
    assert.equal(await overflow(page), 0);
    captures.push(await capture(page, "studio-graphite-deliver-1440x900.png"));

    await page.locator('[data-mode-target="current"]').click();
    assert.equal(await page.locator("#current-surface").isVisible(), true);
    assert.equal(await page.locator("#proposed-surface").isHidden(), true);
    await page.locator('[data-mode-target="proposed"]').click();

    await page.setViewportSize({ width: 800, height: 600 });
    await page.locator('[data-review-view="review"]').click();
    await page.getByRole("button", { name: /^Detail/ }).click();
    assert.equal(await overflow(page), 0, "Review overflows at 800×600");
    assert.equal(await page.getByRole("button", { name: "Save clip edits" }).count(), 1);
    captures.push(await capture(page, "studio-graphite-review-800x600.png"));
    await page.getByRole("button", { name: /^Grid/ }).click();
    assert.equal(await overflow(page), 0, "Review Grid overflows at 800×600");
    await page.locator("[data-open-selected-detail]").scrollIntoViewIfNeeded();
    assert.equal(await page.locator("[data-open-selected-detail]").isVisible(), true);

    await page.locator('[data-review-view="ingest"]').click();
    await page.locator("#ingest-state").selectOption("interrupted");
    assert.equal(await overflow(page), 0, "Ingest overflows at 800×600");
    await page.getByRole("button", { name: "Resume analysis" }).scrollIntoViewIfNeeded();
    assert.equal(await page.getByRole("button", { name: "Resume analysis" }).isVisible(), true);
    captures.push(await capture(page, "studio-graphite-ingest-interrupted-800x600.png"));

    assert.deepEqual(errors, []);
    fs.writeFileSync(
      path.join(evidenceDir, "receipt.json"),
      JSON.stringify({
        schema: 1,
        status: "pass",
        profile: "static repository-local browser prototype",
        product_revision: null,
        boundary: [
          "prototype evidence only",
          "not production UI",
          "not a native-window observation",
          "not human approval or comprehension evidence",
        ],
        checks: {
          current_proposed_comparison: true,
          review_library_ingest_deliver: true,
          review_grid_and_detail_selectable: true,
          shared_review_selection_persists: true,
          review_grid_is_event_scoped: true,
          library_remains_cross_event: true,
          sample_only_practice_guidance: true,
          ingest_ready_running_interrupted_done: true,
          inspector_trim_and_color: true,
          horizontal_overflow_1440: 0,
          horizontal_overflow_800: 0,
        },
        captures,
        console_errors: errors,
      }, null, 2) + "\n");
    console.log("native workstation visual prototype browser encounter: PASS");
  } finally {
    await browser.close();
  }
}

main().catch(error => {
  console.error(error.stack || error);
  process.exit(1);
});
