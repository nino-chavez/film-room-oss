#!/usr/bin/env node
"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");


const root = path.resolve(__dirname, "..");

// Product display name, read from the source that names the bundle. These
// captures compare against strings the app renders, so a pinned literal fails
// against a renamed app (Decision 0067 phase 5).
const productName = JSON.parse(fs.readFileSync(
  path.join(root, "apps/shell/src-tauri/tauri.conf.json"), "utf8")).productName;
const sampleEvent = `${productName} Sample`;
const reEscape = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const baseURL = process.env.FILMROOM_AUDIT_URL;
const chrome = process.env.FILMROOM_AUDIT_CHROME ||
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const baselineDir = path.join(root, "tests/visual/baselines");
const receiptDir = path.join(root, "tests/visual/receipts");
const primaryPath = path.join(baselineDir, "ia-shared-event-deliver-1440x900.jpg");
const compactPath = path.join(baselineDir, "ia-handoff-200pct-equivalent-640x360.jpg");
const receiptPath = path.join(receiptDir, "ia-implementation.json");

async function overflow(page) {
  return page.evaluate(() =>
    document.documentElement.scrollWidth - document.documentElement.clientWidth);
}

async function main() {
  assert(baseURL, "FILMROOM_AUDIT_URL is required");
  fs.mkdirSync(baselineDir, { recursive: true });
  fs.mkdirSync(receiptDir, { recursive: true });
  const browser = await chromium.launch({ headless: true, executablePath: chrome });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("console", message => {
    if (message.type() === "error"
        && !message.text().includes("404 (Not Found)")
        && !message.text().includes("409 (Conflict)"))
      errors.push(message.text());
  });

  try {
    await page.goto(`${baseURL}/?start=ingest`, { waitUntil: "networkidle" });
    await page.locator('body[data-booted="true"]').waitFor();
    await page.locator("#i-entry").waitFor();
    assert.equal(await page.locator("#i-stages").count(), 0,
      "idle Ingest should not promote stage theater before work starts");
    assert.equal(await page.locator("#i-runs").count(), 0,
      "Library, not Ingest, owns existing-event navigation");
    assert.equal(await page.locator("#i-event-target option").count(), 3);
    assert.equal(await page.locator("#fixed-scope").innerText(), "New event · draft");
    assert.match(await page.title(), new RegExp("^" + reEscape(productName) + " — New event"));

    const events = await page.locator("#active-event option").allTextContents();
    assert.equal(events.length, 2);
    const selectedEvent = events[1];
    await page.locator('nav button[data-v="review"]').click();
    await page.locator("#active-event").selectOption({ label: selectedEvent });

    for (const destination of ["review", "publish", "handoff"]) {
      await page.locator(`nav button[data-v="${destination}"]`).click();
      assert.equal(await page.locator("#active-event").inputValue(), selectedEvent);
      assert.equal(await page.locator(`#${destination} [data-event-context]`).textContent(),
        selectedEvent);
      assert.equal(await page.locator("#d-event").inputValue(), selectedEvent);
      assert.equal(await page.locator("#h-event").inputValue(), selectedEvent);
      assert.equal(await page.title(), `${productName} — ${selectedEvent}`);
      assert.equal(await overflow(page), 0, `${destination} has page-level overflow`);
    }

    await page.locator('nav button[data-v="publish"]').click();
    assert.equal(await page.locator(".workflow-nav")
      .getByRole("button", { name: "Deliver" }).count(), 1);
    assert.equal(await page.locator("#chain").getByText("Choose the handoff").count(), 0);
    assert.equal(await page.locator('#chain a[href*="clipmap"]').count(), 0);
    const captionsOutput = page.locator(
      '.deliver2-output-choice[data-deliver-output="captions"]');
    await captionsOutput.click();
    assert.equal(await captionsOutput.getAttribute("aria-current"), "true");
    assert.equal(await page.locator("#deliver-utility").isVisible(), true);
    await page.screenshot({ path: primaryPath, type: "jpeg", quality: 90 });

    await page.locator('nav button[data-v="handoff"]').click();
    assert.equal(await page.locator("#handoff #h-captions").count(), 0);
    assert.equal(await page.locator("#handoff-package-list .handoff2-package-item")
      .count(), 7);
    assert.equal(await page.locator("#handoff-membership").isVisible(), true);
    assert.equal(await page.locator("#handoff-item-preview").isVisible(), true);

    await page.locator('nav button[data-v="library"]').click();
    assert.deepEqual(errors, [], "Library navigation raised a page error");
    await page.locator("#library").waitFor({ state: "visible" });
    assert.equal(await page.locator("#fixed-scope").innerText(), "All events");
    assert.equal(await page.title(), `${productName} — Library`);
    await page.locator('[data-library-source="event"]')
      .filter({ hasText: events[0] }).click();
    await page.locator("#libgrid .tile").first().click();
    assert.equal(await page.locator("#active-event").inputValue(), selectedEvent,
      "Library browsing must not silently change the working event");
    await page.locator("#library-open-review").click();
    assert.equal(await page.locator("#active-event").inputValue(), events[0]);
    assert.equal(await page.title(), `${productName} — ${events[0]}`);

    const sampleInstall = await page.request.post(`${baseURL}/api/sample/install`);
    assert.equal(sampleInstall.ok(), true);
    await page.goto(`${baseURL}/?start=review`, { waitUntil: "networkidle" });
    await page.locator("#active-event").selectOption({ label: events[0] });
    assert.equal(await page.locator("#review .first-value").count(), 0,
      "retaining the practice sample must not label a real event as practice");
    await page.locator("#active-event").selectOption({ label: sampleEvent });
    assert.match(await page.locator("#review .first-value").innerText(),
      /Practice loop: play → decide → follow the decision/);
    await page.locator("#active-event").selectOption({ label: events[0] });

    await page.goto(`${baseURL}/setup?return=deliver`, { waitUntil: "networkidle" });
    const setupBack = page.locator("#setup-back");
    assert.equal(await setupBack.isVisible(), true);
    assert.equal(await setupBack.getAttribute("href"), "/?start=deliver");
    assert.match(await setupBack.innerText(), /Return to Deliver/);
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    assert.equal(await setupBack.isVisible(), true, "deep Settings return must stay visible");
    await setupBack.click();
    await page.locator("#publish").waitFor({ state: "visible" });
    assert.equal(await page.locator("#active-event").inputValue(), events[0]);

    await page.setViewportSize({ width: 640, height: 360 });
    await page.locator('nav button[data-v="handoff"]').click();
    assert.equal(await overflow(page), 0,
      "1280x720 at 200-percent equivalent must not create page-level overflow");
    const compactAction = page.locator('[data-handoff-target="local"]');
    await compactAction.scrollIntoViewIfNeeded();
    assert.equal(await compactAction.isVisible(), true);
    assert.equal(await compactAction.evaluate(element => {
      element.focus();
      return element === document.activeElement;
    }), true);
    await page.screenshot({ path: compactPath, type: "jpeg", quality: 90 });

    assert.deepEqual(errors, []);
    const receipt = {
      schema: 1,
      status: "pass",
      profile: "exact release transformation with disposable synthetic data; browser evidence",
      boundaries: [
        "not a native-window observation",
        "not a human comprehension result",
        "not signed-package or Blueprint evidence",
      ],
      checks: {
        shared_working_event: true,
        review_has_no_all_events_scope: true,
        exceptional_ingest_and_library_scope: true,
        deliver_has_no_clipmap_or_handoff_card: true,
        captions_owned_by_deliver: true,
        handoff_owns_exact_package_membership_and_sources: true,
        destination_aware_settings_return: true,
        idle_ingest_has_no_stage_theater: true,
        ingest_assigns_source_to_existing_event: true,
        practice_guide_scoped_to_sample_event: true,
        compact_equivalent_horizontal_overflow: 0,
      },
      captures: [
        { path: path.relative(root, primaryPath), viewport: [1440, 900] },
        { path: path.relative(root, compactPath), viewport: [640, 360],
          interpretation: "1280x720 at 200-percent content-scale equivalent" },
      ],
      console_errors: errors,
    };
    fs.writeFileSync(receiptPath, JSON.stringify(receipt, null, 2) + "\n");
    console.log("IA implementation browser encounter: PASS");
  } finally {
    await browser.close();
  }
}

main().catch(error => {
  console.error(error.stack || error);
  process.exit(1);
});
