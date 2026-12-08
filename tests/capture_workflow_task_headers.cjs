#!/usr/bin/env node
"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

const baseURL = process.env.FILMROOM_AUDIT_URL;
const captureDir = process.env.FILMROOM_CAPTURE_DIR || "";
const chrome = process.env.FILMROOM_AUDIT_CHROME ||
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";

async function headerFacts(page, destination) {
  const section = page.locator(`#${destination}`);
  const band = section.locator(".workflow-task-band:visible").first();
  const inner = band.locator(".workflow-task-band-inner");
  await band.waitFor();
  return {
    destination,
    band: await band.boundingBox(),
    inner: await inner.boundingBox(),
    identity: await inner.locator(".workflow-task-identity").count(),
    instruction: await inner.locator(".workflow-task-instruction").count(),
    consequence: await inner.locator(".workflow-task-consequence").count(),
    eyebrow: (await inner.locator(".task-eyebrow, .review-eyebrow").first()
      .innerText()).trim(),
    title: (await inner.locator(
      ".task-title, .direct-review-selected").first().innerText()).trim(),
    instructionText: (await inner.locator(".workflow-task-instruction")
      .innerText()).trim(),
    consequenceText: (await inner.locator(".workflow-task-consequence")
      .innerText()).trim(),
    overflow: await page.evaluate(() =>
      document.documentElement.scrollWidth -
      document.documentElement.clientWidth),
  };
}

async function main() {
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
    await page.goto(`${baseURL}/?start=ingest`, { waitUntil: "networkidle" });
    await page.locator("#ingest").waitFor({ state: "visible" });
    const destinations = ["ingest", "review", "publish", "handoff"];
    const expectedSteps = ["01 · INGEST", "02 · REVIEW", "03 · DELIVER", "04 · HANDOFF"];
    const desktop = [];

    for (let index = 0; index < destinations.length; index += 1) {
      const destination = destinations[index];
      await page.locator(`nav button[data-v="${destination}"]`).click();
      const facts = await headerFacts(page, destination);
      assert(facts.band, `${destination} task band has geometry`);
      assert(facts.inner, `${destination} task band inner has geometry`);
      assert.ok(Math.abs(facts.band.x) <= 1,
        `${destination} task band reaches the left edge`);
      assert.ok(Math.abs(facts.band.width - 1440) <= 1,
        `${destination} task band reaches the right edge`);
      assert.ok(facts.band.height <= 61,
        `${destination} uses the shared compact desktop task-band height`);
      assert.equal(facts.identity, 1, `${destination} has one current-job region`);
      assert.equal(facts.instruction, 1, `${destination} has one instruction region`);
      assert.equal(facts.consequence, 1, `${destination} has one consequence region`);
      assert.equal(facts.eyebrow, expectedSteps[index],
        `${destination} names the same ordered workflow step`);
      assert.ok(facts.title, `${destination} names the current job or clip`);
      assert.ok(facts.instructionText, `${destination} explains what to do`);
      assert.ok(facts.consequenceText, `${destination} explains state or consequence`);
      assert.equal(facts.overflow, 0, `${destination} has no desktop page overflow`);
      if (captureDir) {
        fs.mkdirSync(captureDir, { recursive: true });
        await page.screenshot({
          path: path.join(captureDir, `${index + 1}-${destination}-1440x900.png`),
        });
      }
      desktop.push(facts);
    }

    assert.equal(await page.locator("#deliver-open-review").count(), 0,
      "Deliver task band does not duplicate Review navigation");
    assert.equal(await page.locator("#deliver-open-keys").count(), 0,
      "Deliver task band does not duplicate the contextual global Keys control");
    await page.locator('nav button[data-v="publish"]').click();
    await page.locator("#shell-keys-button").click();
    assert.equal(await page.locator("#deliver-keys").evaluate(dialog => dialog.open), true,
      "global Keys opens the contextual Deliver keyboard reference");
    await page.keyboard.press("Escape");
    assert.equal(await page.locator("#deliver-keys").evaluate(dialog => dialog.open), false,
      "Escape closes the contextual Deliver keyboard reference");
    assert.equal(await page.locator(
      '[data-deliver-action="open-review"]:visible').count(), 1,
    "incomplete-Review recovery remains beside its actual Deliver consequence");

    for (const viewport of [
      { width: 800, height: 600, label: "800x600" },
      { width: 720, height: 450, label: "1440x900 at 200-percent equivalent" },
    ]) {
      await page.setViewportSize(viewport);
      for (const destination of destinations) {
        await page.locator(`nav button[data-v="${destination}"]`).click();
        const facts = await headerFacts(page, destination);
        assert.ok(Math.abs(facts.band.width - viewport.width) <= 1,
          `${destination} task band spans ${viewport.label}`);
        assert.equal(facts.overflow, 0,
          `${destination} has no page overflow at ${viewport.label}`);
        if (captureDir) {
          await page.screenshot({
            path: path.join(captureDir,
              `${destination}-${viewport.width}x${viewport.height}.png`),
          });
        }
      }
    }

    assert.deepEqual(errors, []);
    console.log(JSON.stringify({
      status: "pass",
      profile: "browser click-through against the supplied local candidate",
      boundaries: [
        "synthetic browser interaction, not operator approval",
        "does not replace the packaged native encounter",
      ],
      desktop: desktop.map(facts => ({
        destination: facts.destination,
        eyebrow: facts.eyebrow,
        title: facts.title,
        band: facts.band,
        inner: facts.inner,
      })),
      responsive: ["800x600", "1440x900 at 200-percent equivalent"],
    }, null, 2));
  } finally {
    await browser.close();
  }
}

main().catch(error => {
  console.error(error.stack || error);
  process.exit(1);
});
