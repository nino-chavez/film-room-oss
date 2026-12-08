#!/usr/bin/env node
"use strict";

/** Exact staged browser contracts for the approved Desktop Ingest task. */

const assert = require("node:assert/strict");
const { chromium } = require("playwright");
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "..");

// Product display name, read from the source that names the bundle. These
// captures compare against strings the app renders, so a pinned literal fails
// against a renamed app (Decision 0067 phase 5).
const productName = JSON.parse(fs.readFileSync(
  path.join(root, "apps/shell/src-tauri/tauri.conf.json"), "utf8")).productName;
const sampleEvent = `${productName} Sample`;

const baseURL = process.env.FILMROOM_AUDIT_URL;
const localSource = process.env.FILMROOM_AUDIT_SELECTED_PATH;
const chrome = process.env.FILMROOM_AUDIT_CHROME ||
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
assert(baseURL && localSource, "Desktop Ingest audit environment is incomplete");

async function noHorizontalOverflow(
  page,
  viewport,
  action = "#i-go",
  label = `${viewport.width}x${viewport.height}`,
) {
  await page.setViewportSize(viewport);
  const result = await page.evaluate(() => {
    const viewportWidth = document.documentElement.clientWidth;
    const textSelectors = [
      "#ingest-title",
      "#ingest .task-copy",
      "#ingest .task-aside",
      ".ingest2-panel-label",
      ".ingest2-source-summary b",
      ".ingest2-source-summary span",
      ".ingest2-field > span:first-child",
      "#i-event-hint",
      ".ingest2-readiness",
      ".ingest2-consequence",
      ".ingest2-trust",
    ];
    const outOfViewportText = textSelectors.flatMap(selector =>
      [...document.querySelectorAll(selector)]
        .filter(element => element.getClientRects().length)
        .filter(element => {
          const rect = element.getBoundingClientRect();
          return rect.left < -1 || rect.right > viewportWidth + 1;
        })
        .map(element => selector + ": " + element.textContent.trim().slice(0, 80))
    );
    const taskBand =
      document.querySelector("#ingest .task-header")?.getBoundingClientRect();
    const taskInner =
      document.querySelector("#ingest .ingest2-task-header-inner")
        ?.getBoundingClientRect();
    const work =
      document.querySelector("#ingest .ingest2-surface")?.getBoundingClientRect();
    const title =
      document.querySelector("#ingest-title")?.getBoundingClientRect();
    const event =
      document.querySelector("#i-task-event")?.getBoundingClientRect();
    return {
      overflow: document.documentElement.scrollWidth -
        document.documentElement.clientWidth,
      surface: document.querySelector("section.on")?.id,
      heading: document.querySelector("#ingest-title")?.innerText,
      ingestWidth: document.querySelector("#ingest")?.getBoundingClientRect().width,
      viewportWidth,
      outOfViewportText,
      taskBandViewportEdgeDelta: taskBand ? {
        left: Math.abs(taskBand.left),
        right: Math.abs(taskBand.right - viewportWidth),
      } : null,
      taskInnerSurfaceEdgeDelta: taskInner && work ? {
        left: Math.abs(taskInner.left - work.left),
        right: Math.abs(taskInner.right - work.right),
      } : null,
      taskDisplay: getComputedStyle(
        document.querySelector("#ingest .task-header")).display,
      taskInnerDisplay: getComputedStyle(
        document.querySelector("#ingest .ingest2-task-header-inner")).display,
      taskHeight: taskInner?.height,
      taskComputed: (() => {
        const header =
          document.querySelector("#ingest .ingest2-task-header-inner");
        const style = getComputedStyle(header);
        return {
          minHeight: style.minHeight,
          paddingTop: style.paddingTop,
          paddingBottom: style.paddingBottom,
          rowGap: style.rowGap,
          rows: style.gridTemplateRows,
          mainHeight: header.querySelector(".task-header-main")
            .getBoundingClientRect().height,
          asideHeight: header.querySelector(".task-aside")
            .getBoundingClientRect().height,
        };
      })(),
      taskTitleEventBaselineDelta: title && event
        ? Math.abs(title.bottom - event.bottom) : null,
    };
  });
  assert.equal(result.overflow, 0);
  assert.equal(result.surface, "ingest");
  assert.equal(result.heading, "Add footage");
  assert.deepEqual(result.outOfViewportText, [], `${label}: text crossed viewport`);
  assert(result.taskBandViewportEdgeDelta);
  assert(result.taskBandViewportEdgeDelta.left <= 1,
    `${label}: task band does not reach the left viewport edge`);
  assert(result.taskBandViewportEdgeDelta.right <= 1,
    `${label}: task band does not reach the right viewport edge`);
  assert(result.taskInnerSurfaceEdgeDelta);
  assert(result.taskInnerSurfaceEdgeDelta.left <= 1,
    `${label}: header content and work surface left edges drifted`);
  assert(result.taskInnerSurfaceEdgeDelta.right <= 1,
    `${label}: header content and work surface right edges drifted`);
  assert.equal(result.taskDisplay, "block",
    `${label}: Ingest task band must own the full-width page row`);
  assert.equal(result.taskInnerDisplay, "grid",
    `${label}: Ingest task content must retain its compact operational grid`);
  assert(result.taskTitleEventBaselineDelta <= 3,
    `${label}: task and event context must share a baseline`);
  if (viewport.width >= 1200)
    assert(result.taskHeight <= 76, `${label}: task header reverted to a page hero`);
  if (viewport.width <= 720)
    assert(result.taskHeight <= 64,
      `${label}: compact task header is too tall (${result.taskHeight}px): ${
        JSON.stringify(result.taskComputed)}`);
  if (viewport.width >= 1200)
    assert(result.ingestWidth >= result.viewportWidth * .9);
  await page.locator(action).scrollIntoViewIfNeeded();
  assert.equal(await page.locator(action).isVisible(), true);
}

async function main() {
  const browser = await chromium.launch({ headless: true, executablePath: chrome });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  const consoleProblems = [];
  page.on("console", message => {
    if (["error", "warning"].includes(message.type()) &&
        !message.text().includes("status of 404")) {
      consoleProblems.push(`${message.type()}: ${message.text()}`);
    }
  });
  page.on("pageerror", error => consoleProblems.push(`pageerror: ${error.message}`));

  try {
    await page.goto(`${baseURL}/?start=ingest`, { waitUntil: "networkidle" });
    await page.locator('#analysis-readiness[data-state="ready"]').waitFor();
    await noHorizontalOverflow(
      page, { width: 1440, height: 900 }, "#i-go", "1440x900");
    await noHorizontalOverflow(
      page, { width: 800, height: 600 }, "#i-go", "800x600");
    await noHorizontalOverflow(
      page, { width: 720, height: 450 }, "#i-go", "200-percent effective");
    await page.setViewportSize({ width: 1440, height: 900 });

    await page.locator("#i-dir").fill(localSource);
    assert.equal(await page.locator("#i-source-kind").innerText(),
      "Local footage folder");
    assert.equal(await page.locator("#i-transfer").isHidden(), true);
    assert.equal(await page.locator("#i-event").inputValue(), "founder-event");
    assert.equal(await page.locator("#i-go").innerText(), "Analyze footage");
    assert.match(await page.locator("#i-action-consequence").innerText(),
      /Uses originals in place/);

    const eventOptions = await page.locator("#i-event-target option").allTextContents();
    assert(eventOptions.some(option => option.includes(sampleEvent)));
    await page.locator("#i-event-target").selectOption({
      label: `${sampleEvent} · existing event`,
    });
    assert.equal(await page.locator("#i-event").inputValue(), sampleEvent);
    assert.equal(await page.locator("#i-event").isDisabled(), true);
    assert.match(await page.locator("#i-event-hint").innerText(),
      /another source batch/);

    await page.locator("#i-event-target").selectOption("new");
    await page.locator("#i-dir").fill("/Volumes/SYNTHETIC_CARD/DCIM");
    await page.locator("#i-event").fill("Card Event");
    assert.equal(await page.locator("#i-source-kind").innerText(), "Removable source");
    assert.equal(await page.locator("#i-transfer").isVisible(), true);
    assert.equal(await page.locator("#i-go").innerText(),
      "Copy, verify, and analyze");
    assert.match(await page.locator("#i-copy-detail").innerText(),
      /verifies every file/);
    await page.locator("#i-transfer-inplace").check();
    assert.equal(await page.locator("#i-go").innerText(), "Analyze footage");
    assert.match(await page.locator("#i-action-consequence").innerText(),
      /Keep it connected/);
    await page.locator("#i-transfer-copy").check();

    await page.evaluate(() => {
      operatorCopyReady = false;
      drawIngest();
    });
    assert.equal(await page.locator("#analysis-readiness").getAttribute("data-state"),
      "required");
    assert.match(await page.locator("#analysis-readiness").innerText(),
      /verified-originals folder/);
    assert.equal(await page.locator("#i-go").innerText(), "Fix setup and return");
    await page.evaluate(() => {
      operatorCopyReady = true;
      drawIngest();
    });

    let syntheticJob = {
      id: 901,
      type: "copy_analyze",
      event: "Card Event",
      args: JSON.stringify({
        event_dir: "/Volumes/SYNTHETIC_CARD/DCIM",
        event: "Card Event",
        shot_date: "2026-07-27",
        venue: "",
        copy_destination: "/audit/Verified Originals/Card Event/DCIM",
        copy_total_files: 8,
        copy_required_bytes: 8 * 1024 * 1024 * 1024,
        copy_free_bytes_before: 40 * 1024 * 1024 * 1024,
      }),
      status: "running",
      stage: "copy & verify",
      detail: "[2/8] copied and verified C0002.MP4",
      done_n: 2,
      total_n: 8,
    };
    await page.route("**/api/jobs", async route => {
      if (route.request().method() === "GET") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify([syntheticJob]),
        });
      } else {
        await route.continue();
      }
    });
    await page.evaluate(() => pollJobs());
    await page.locator('#i-state[data-state="running"]').waitFor();
    assert.equal(await page.locator("#i-entry").isHidden(), true);
    assert.match(await page.locator("#i-state-title").innerText(),
      /Securing originals/);
    assert.equal(await page.locator("#i-stages .ingest2-stage").count(), 7);
    assert.match(await page.locator(".ingest2-transfer-facts").innerText(),
      /2 of 8/);
    assert.match(await page.locator(".ingest2-transfer-facts").innerText(),
      /Keep this card connected/);
    assert.match(await page.locator(".ingest2-preservation").innerText(),
      /leave this view/);
    await noHorizontalOverflow(page, { width: 800, height: 600 }, "#i-cancel-ingest");

    syntheticJob = {
      ...syntheticJob,
      status: "orphaned",
      stage: "copy & verify",
      detail: "server restarted while this ran",
    };
    await page.evaluate(() => pollJobs());
    await page.locator('#i-state[data-state="orphaned"]').waitFor();
    assert.equal(await page.locator("#i-retry-ingest").innerText(),
      "Resume preparation");
    assert.match(await page.locator(".ingest2-preservation").innerText(),
      /Verified files are preserved/);

    syntheticJob = {
      ...syntheticJob,
      status: "done",
      stage: "detector tags",
      detail: "complete",
      done_n: 8,
      total_n: 8,
    };
    await page.evaluate(() => pollJobs());
    await page.locator('#i-state[data-state="done"]').waitFor();
    assert.equal(await page.locator("#i-open-review").innerText(), "Open Review");
    assert.equal(await page.locator("#i-add-more").innerText(), "Add more footage");
    assert.match(await page.locator(".ingest2-preservation").innerText(),
      /Nothing was uploaded/);
    assert.match(await page.locator(".ingest2-transfer-facts").innerText(),
      /safe to remove this card/);
    await noHorizontalOverflow(page, { width: 720, height: 450 }, "#i-open-review");

    assert.deepEqual(consoleProblems, []);
  } finally {
    await browser.close();
  }
  process.stdout.write("Desktop Ingest staged responsive encounter: PASS\n");
}

main().catch(error => {
  process.stderr.write(`${error.stack || error}\n`);
  process.exitCode = 1;
});
