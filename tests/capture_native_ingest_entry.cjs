#!/usr/bin/env node
"use strict";

/** Browser encounter for native Ingest routing and picker success/failure. */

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

const baseURL = process.env.FILMROOM_AUDIT_URL;
const archivePath = process.env.FILMROOM_AUDIT_ARCHIVE;
const finishedPath = process.env.FILMROOM_AUDIT_FINISHED;
const originalsPath = process.env.FILMROOM_AUDIT_ORIGINALS;
const selectedPath = process.env.FILMROOM_AUDIT_SELECTED_PATH;
const manualPath = process.env.FILMROOM_AUDIT_MANUAL_PATH;
for (const [name, value] of Object.entries({
  FILMROOM_AUDIT_URL: baseURL,
  FILMROOM_AUDIT_ARCHIVE: archivePath,
  FILMROOM_AUDIT_FINISHED: finishedPath,
  FILMROOM_AUDIT_ORIGINALS: originalsPath,
  FILMROOM_AUDIT_SELECTED_PATH: selectedPath,
  FILMROOM_AUDIT_MANUAL_PATH: manualPath,
})) assert(value, `${name} is required`);

const chrome = process.env.FILMROOM_AUDIT_CHROME ||
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";

async function nativeContext(browser, behavior) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  await context.addInitScript(({ behavior, selectedPath }) => {
    window.__filmroomPickerCalls = [];
    const open = async opts => {
      window.__filmroomPickerCalls.push(opts);
      window.__filmroomPickerOptions = opts;
      if (behavior === "reject")
        throw new Error("simulated native dialog rejection");
      return selectedPath;
    };
    Object.defineProperty(window, "__TAURI__", {
      configurable: true,
      value: {
        dialog: { open },
        webview: {
          getCurrentWebview: () => ({
            onDragDropEvent: async handler => {
              window.__filmroomDragDropHandler = handler;
              return () => {
                if (window.__filmroomDragDropHandler === handler)
                  delete window.__filmroomDragDropHandler;
              };
            },
          }),
        },
      },
    });
  }, { behavior, selectedPath });
  return context;
}

async function dispatchNativeDragDrop(page, type, paths = []) {
  await page.evaluate(({ type, paths }) => {
    if (typeof window.__filmroomDragDropHandler !== "function")
      throw new Error("native drag/drop handler was not registered");
    return window.__filmroomDragDropHandler({ payload: { type, paths } });
  }, { type, paths });
}

async function waitForBoot(page) {
  await page.locator("#i-entry").waitFor();
  await page.locator('#analysis-readiness[data-state="ready"]').waitFor();
  assert.equal(await page.locator("#booterr").count(), 0);
}

async function main() {
  const browser = await chromium.launch({
    headless: true,
    executablePath: chrome,
  });
  try {
    const successContext = await nativeContext(browser, "success");
    const seedPage = await successContext.newPage();
    let response = await seedPage.request.post(`${baseURL}/api/setup/operator`, {
      data: {
        archive_mount_base: archivePath,
        workbench_dest: finishedPath,
        originals_dest: originalsPath,
        raw_globs: ["C*.MP4"],
      },
    });
    assert.equal(response.ok(), true, await response.text());
    response = await seedPage.request.post(`${baseURL}/api/sample/install`);
    assert.equal(response.ok(), true, await response.text());

    await seedPage.goto(`${baseURL}/`, { waitUntil: "domcontentloaded" });
    await waitForBoot(seedPage);
    assert.equal(await seedPage.evaluate(
      () => document.querySelector("section.on")?.id), "ingest");
    assert.equal(await seedPage.locator('nav button[aria-current="page"]').innerText(),
      "Ingest");
    assert.equal(await seedPage.locator("#i-date").getAttribute("type"), "date");
    const contextMenuContract = await seedPage.evaluate(() => {
      const appEvent = new MouseEvent("contextmenu", {
        bubbles: true, cancelable: true,
      });
      document.querySelector(".ingest2-surface").dispatchEvent(appEvent);
      const fieldEvent = new MouseEvent("contextmenu", {
        bubbles: true, cancelable: true,
      });
      document.querySelector("#i-dir").dispatchEvent(fieldEvent);
      return {
        appChromePrevented: appEvent.defaultPrevented,
        editableFieldPrevented: fieldEvent.defaultPrevented,
      };
    });
    assert.deepEqual(contextMenuContract, {
      appChromePrevented: true,
      editableFieldPrevented: false,
    });

    await seedPage.locator("#i-choose").click();
    await seedPage.locator("#i-dir").waitFor();
    assert.equal(await seedPage.locator("#i-dir").inputValue(), selectedPath);
    assert.equal(await seedPage.locator("#i-event").inputValue(), "founder-event");
    assert.equal(await seedPage.locator("#i-source-kind").innerText(),
      "Local footage folder");
    assert.equal(await seedPage.locator("#i-transfer").isHidden(), true);
    assert.deepEqual(await seedPage.evaluate(() => window.__filmroomPickerOptions),
      { multiple: false, directory: true });
    assert.equal(await seedPage.locator("#i-choose").isEnabled(), true);
    assert.equal(await seedPage.locator("#i-choose").innerText(), "Choose…");
    assert.equal(await seedPage.locator("#i-source-action").isHidden(), true);
    assert.equal(await seedPage.evaluate(
      () => window.__filmroomPickerCalls.length), 1);

    // The authorized native shortcut has both macOS and cross-platform
    // variants. Each must enter the same chooser contract while Ingest owns
    // the current job.
    await seedPage.locator("#i-dir").fill("");
    await seedPage.keyboard.press("Meta+o");
    await seedPage.waitForFunction(
      path => document.querySelector("#i-dir").value === path, selectedPath);
    assert.equal(await seedPage.evaluate(
      () => window.__filmroomPickerCalls.length), 2);
    await seedPage.locator("#i-dir").fill("");
    await seedPage.keyboard.press("Control+o");
    await seedPage.waitForFunction(
      path => document.querySelector("#i-dir").value === path, selectedPath);
    assert.equal(await seedPage.evaluate(
      () => window.__filmroomPickerCalls.length), 3);

    await dispatchNativeDragDrop(seedPage, "over");
    assert.equal(await seedPage.locator("body").evaluate(
      body => body.classList.contains("drag-over")), true);
    await dispatchNativeDragDrop(seedPage, "drop", [manualPath]);
    assert.equal(await seedPage.locator("body").evaluate(
      body => body.classList.contains("drag-over")), false);
    assert.equal(await seedPage.locator("#i-dir").inputValue(), manualPath);
    assert.equal(await seedPage.locator("#i-event").inputValue(), "manual-event");

    // Native entry affordances are route-scoped. A shortcut or OS drop over
    // Review must not replace the saved Ingest source behind the operator.
    await seedPage.locator('nav button[data-v="review"]').click();
    await seedPage.locator("#review").waitFor();
    const pickerCallsBeforeReview = await seedPage.evaluate(
      () => window.__filmroomPickerCalls.length);
    await seedPage.keyboard.press("Meta+o");
    await seedPage.keyboard.press("Control+o");
    await dispatchNativeDragDrop(seedPage, "drop", [selectedPath]);
    assert.equal(await seedPage.evaluate(
      () => window.__filmroomPickerCalls.length), pickerCallsBeforeReview);
    assert.equal(await seedPage.locator("#i-dir").inputValue(), manualPath);
    assert.equal(await seedPage.evaluate(
      () => document.querySelector("section.on")?.id), "review");
    await seedPage.locator('nav button[data-v="ingest"]').click();
    await seedPage.locator("#ingest").waitFor();
    const shellGeometry = await seedPage.evaluate(() => {
      const workflow = document.querySelector('.workflow-nav button');
      const viewportWidth = document.documentElement.clientWidth;
      const taskBand =
        document.querySelector('#ingest .task-header').getBoundingClientRect();
      const taskInner =
        document.querySelector('#ingest .ingest2-task-header-inner')
          .getBoundingClientRect();
      const surface = document.querySelector('#ingest .ingest2-surface').getBoundingClientRect();
      const controls = [
        ...document.querySelectorAll(
          '.workflow-nav button, .library-button, .workflow-scope select, ' +
          '.utility-nav button, .utility-nav a')
      ].filter(element => element.getClientRects().length)
        .map(element => element.getBoundingClientRect().height);
      return {
        workflowDisplay: getComputedStyle(workflow).display,
        workflowAlign: getComputedStyle(workflow).alignItems,
        stepPosition: getComputedStyle(workflow, '::before').position,
        viewportWidth,
        taskBandLeft: taskBand.left,
        taskBandRight: taskBand.right,
        taskInnerLeft: taskInner.left,
        taskInnerRight: taskInner.right,
        surfaceLeft: surface.left,
        surfaceRight: surface.right,
        controlHeightSpread: Math.max(...controls) - Math.min(...controls),
      };
    });
    assert.equal(shellGeometry.workflowDisplay, "flex");
    assert.equal(shellGeometry.workflowAlign, "center");
    assert.equal(shellGeometry.stepPosition, "static");
    assert(Math.abs(shellGeometry.taskBandLeft) <= 1);
    assert(Math.abs(
      shellGeometry.taskBandRight - shellGeometry.viewportWidth) <= 1);
    assert(Math.abs(shellGeometry.taskInnerLeft - shellGeometry.surfaceLeft) <= 1);
    assert(Math.abs(shellGeometry.taskInnerRight - shellGeometry.surfaceRight) <= 1);
    assert(shellGeometry.controlHeightSpread <= 2);

    const tourPage = await successContext.newPage();
    await tourPage.goto(`${baseURL}/?tour=sample`, { waitUntil: "domcontentloaded" });
    await tourPage.locator(".direct-review-card").first().waitFor();
    assert.equal(await tourPage.evaluate(
      () => document.querySelector("section.on")?.id), "review");

    const reviewPage = await successContext.newPage();
    await reviewPage.goto(`${baseURL}/?start=review`, { waitUntil: "domcontentloaded" });
    await reviewPage.locator(".direct-review-card").first().waitFor();
    assert.equal(await reviewPage.evaluate(
      () => document.querySelector("section.on")?.id), "review");
    await successContext.close();

    const rejectedContext = await nativeContext(browser, "reject");
    const rejectedPage = await rejectedContext.newPage();
    await rejectedPage.goto(`${baseURL}/`, { waitUntil: "domcontentloaded" });
    await waitForBoot(rejectedPage);
    await rejectedPage.keyboard.press("Meta+o");
    const ingestError =
      `${productName} couldn’t open the folder picker. Drag the footage folder ` +
      "into this window or paste its path above, then try again.";
    assert.equal(await rejectedPage.locator("#i-prob").innerText(), ingestError);
    assert.equal(await rejectedPage.evaluate(
      () => document.activeElement?.id), "i-dir");
    assert.equal(await rejectedPage.locator("#i-choose").isEnabled(), true);
    assert.equal(await rejectedPage.locator("#i-choose").innerText(), "Choose…");
    await rejectedPage.locator("#i-dir").fill(manualPath);
    assert.equal(await rejectedPage.locator("#i-prob").innerText(), "");
    assert.equal(await rejectedPage.locator("#i-event").inputValue(), "manual-event");
    await rejectedPage.locator("#i-dir").fill("/Volumes/TEST_CARD/DCIM");
    assert.equal(await rejectedPage.locator("#i-source-kind").innerText(),
      "Removable source");
    assert.equal(await rejectedPage.locator("#i-transfer").isVisible(), true);
    assert.equal(await rejectedPage.locator("#i-go").innerText(),
      "Copy, verify, and analyze");

    await rejectedPage.goto(`${baseURL}/setup`, { waitUntil: "domcontentloaded" });
    await rejectedPage.locator('button.choose[data-target="mount"]').click();
    assert.equal(await rejectedPage.locator("#msg").innerText(),
      `${productName} couldn’t open the picker. Drag the folder onto this field ` +
      "or paste its path, then try again.");
    assert.equal(await rejectedPage.evaluate(
      () => document.activeElement?.id), "mount");
    assert.equal(await rejectedPage.locator(
      'button.choose[data-target="mount"]').isEnabled(), true);
    await rejectedContext.close();
  } finally {
    await browser.close();
  }
  process.stdout.write("native Ingest browser encounter: PASS\n");
}

main().catch(error => {
  process.stderr.write(`${error.stack || error}\n`);
  process.exitCode = 1;
});
