#!/usr/bin/env node
"use strict";

/** Browser encounter for sample-independent setup and preserved Ingest work. */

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
const captureDir = path.join(root, "tests/visual/baselines");
fs.mkdirSync(captureDir, { recursive: true });
const baseURL = process.env.FILMROOM_AUDIT_URL;
const archivePath = process.env.FILMROOM_AUDIT_ARCHIVE;
const finishedPath = process.env.FILMROOM_AUDIT_FINISHED;
const selectedPath = process.env.FILMROOM_AUDIT_SELECTED_PATH;
for (const [name, value] of Object.entries({
  FILMROOM_AUDIT_URL: baseURL,
  FILMROOM_AUDIT_ARCHIVE: archivePath,
  FILMROOM_AUDIT_FINISHED: finishedPath,
  FILMROOM_AUDIT_SELECTED_PATH: selectedPath,
})) assert(value, `${name} is required`);

const chrome = process.env.FILMROOM_AUDIT_CHROME ||
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";

async function main() {
  const browser = await chromium.launch({
    headless: true,
    executablePath: chrome,
  });
  const context = await browser.newContext({ viewport: { width: 800, height: 720 } });
  try {
    const page = await context.newPage();
    let response = await page.request.post(`${baseURL}/api/sample/install`);
    assert.equal(response.ok(), true, await response.text());

    await page.goto(`${baseURL}/`, { waitUntil: "domcontentloaded" });
    await page.locator('body[data-booted="true"]').waitFor();
    await page.locator("#i-entry").waitFor();
    assert.equal(await page.evaluate(
      () => document.querySelector("section.on")?.id), "ingest");

    await page.locator("#i-dir").fill(selectedPath);
    await page.locator("#i-event").fill("synthetic-founder-event");
    await page.locator(".ingest2-details summary").click();
    await page.locator("#i-date").fill("2026-07-23");
    await page.locator("#i-venue").fill("Synthetic Court");
    await page.locator("#i-go").click();

    const setupPanel = page.locator("#i-setup-required");
    await setupPanel.waitFor({ state: "visible" });
    assert.equal(await page.locator("#i-prob").innerText(), "");
    assert.equal(await page.evaluate(
      () => document.activeElement?.id), "i-finish-setup");
    const stored = await page.evaluate(
      () => JSON.parse(sessionStorage.getItem("film-room.ingest-draft.v1")));
    assert.deepEqual(stored, {
      event_dir: selectedPath,
      event: "synthetic-founder-event",
      shot_date: "2026-07-23",
      venue: "Synthetic Court",
      event_target: "new",
      transfer_mode: "inplace",
    });
    await page.screenshot({
      path: path.join(captureDir, "ux-ingest-setup-required-800x720.jpg"),
      type: "jpeg", quality: 90,
    });

    await page.keyboard.press("Enter");
    await page.waitForURL("**/setup?return=ingest", {
      waitUntil: "domcontentloaded",
    });
    await page.waitForFunction(
      () => document.querySelector("#real")?.dataset.ready === "false");
    await page.locator("#setup-back").waitFor({ state: "visible" });
    assert.equal(await page.locator("#setup-back").getAttribute("href"),
      "/?start=ingest");
    assert.equal(await page.locator("#setup-back").innerText(),
      "← Return to Ingest");
    assert.equal(await page.locator("#real-label").innerText(),
      "Complete setup below");
    assert.equal(await page.locator("#setup-mode").innerText(),
      "first-run setup");

    await page.locator("#mount").fill(archivePath);
    await page.locator("#dest").fill(finishedPath);
    await page.locator("#save").click();
    await page.waitForFunction(
      () => document.querySelector("#real")?.dataset.ready === "true");
    const success = page.locator("#save-success");
    await success.waitFor({ state: "visible" });
    assert.equal(await page.locator("#save-success-copy").innerText(),
      "Setup saved. Return to your preserved source and resume preparation.");
    assert.equal(await page.locator("#open").innerText(), "Return to event");
    assert.equal(await page.locator("#open").getAttribute("href"),
      "/?start=ingest");
    assert.equal(await page.evaluate(
      () => document.activeElement?.id), "open");
    const returnFocus = await page.locator("#open").evaluate(element => ({
      outlineStyle: getComputedStyle(element).outlineStyle,
      outlineWidth: getComputedStyle(element).outlineWidth,
    }));
    assert.notEqual(returnFocus.outlineStyle, "none");
    assert.notEqual(returnFocus.outlineWidth, "0px");
    const returnBox = await page.locator("#open").boundingBox();
    assert(returnBox, "return action has no rendered box");
    assert(returnBox.y >= 0 && returnBox.y + returnBox.height <= 720,
      `return action outside the current viewport: ${JSON.stringify(returnBox)}`);
    assert.equal(await page.locator("#real-label").innerText(),
      "Return to my event");
    await page.screenshot({
      path: path.join(captureDir, "ux-settings-return-ready-800x720.jpg"),
      type: "jpeg", quality: 90,
    });

    await page.keyboard.press("Enter");
    await page.waitForURL("**/?start=ingest", {
      waitUntil: "domcontentloaded",
    });
    await page.locator("#ingest").waitFor({ state: "visible" });
    assert.equal(await page.locator("#i-dir").inputValue(), selectedPath);
    assert.equal(await page.locator("#i-event").inputValue(),
      "synthetic-founder-event");
    assert.equal(await page.locator("#i-date").inputValue(), "2026-07-23");
    assert.equal(await page.locator("#i-venue").inputValue(), "Synthetic Court");
    await page.screenshot({
      path: path.join(captureDir, "ux-ingest-restored-800x720.jpg"),
      type: "jpeg", quality: 90,
    });

    let analyzeRequest = null;
    await page.route("**/api/jobs", async route => {
      const request = route.request();
      if (request.method() === "POST") {
        analyzeRequest = request.postDataJSON();
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({ id: 77 }),
        });
      } else {
        await route.continue();
      }
    });
    await page.locator("#i-go").click();
    await page.waitForFunction(
      () => sessionStorage.getItem("film-room.ingest-draft.v1") === null);
    assert.deepEqual(analyzeRequest, {
      type: "analyze",
      args: {
        event_dir: selectedPath,
        event: "synthetic-founder-event",
        shot_date: "2026-07-23",
        venue: "Synthetic Court",
      },
    });

    await page.goto(`${baseURL}/setup`, { waitUntil: "domcontentloaded" });
    await page.waitForFunction(
      () => document.querySelector("#real")?.dataset.ready === "true");
    await page.locator("#setup-back").waitFor({ state: "visible" });
    assert.equal(await page.locator("#setup-back").getAttribute("href"), "/");
    assert.equal(await page.locator("#setup-back").innerText(),
      `← Back to ${productName}`);
    assert.equal(await page.locator("#setup-eyebrow").innerText(),
      "FILM ROOM SETTINGS");

    await page.locator("#globs").fill("../*.MP4");
    await page.locator("#save").click();
    await page.waitForFunction(
      () => document.querySelector("#msg")?.textContent.includes("another folder"));
    assert.equal(await page.locator("#save-success").isVisible(), false);
    assert.equal(await page.locator("#globs").inputValue(), "../*.MP4");

    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto(`${baseURL}/?start=ingest`, { waitUntil: "networkidle" });
    await page.locator("#ingest .task-title").waitFor({ state: "visible" });
    assert.equal(await page.locator("#ingest .task-title").innerText(),
      "Add footage");
    assert.equal(await page.locator(".workflow-nav").isVisible(), true);
    assert.equal(await page.locator(".utility-nav").isVisible(), true);
    assert.equal(await page.evaluate(
      () => document.documentElement.scrollWidth -
        document.documentElement.clientWidth), 0);
    await page.screenshot({
      path: path.join(captureDir, "ux-ingest-workspace-1440x900.jpg"),
      type: "jpeg", quality: 90,
    });
  } finally {
    await browser.close();
  }
  process.stdout.write("operator config browser encounter: PASS\n");
}

main().catch(error => {
  process.stderr.write(`${error.stack || error}\n`);
  process.exitCode = 1;
});
