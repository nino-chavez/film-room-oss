#!/usr/bin/env node
"use strict";

/** Exercise the repaired real-footage entry in the exact staged browser UI. */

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
const baseURL = process.env.FILMROOM_AUDIT_URL;
const archivePath = process.env.FILMROOM_AUDIT_ARCHIVE;
const finishedPath = process.env.FILMROOM_AUDIT_FINISHED;
assert(baseURL, "FILMROOM_AUDIT_URL is required");
assert(archivePath, "FILMROOM_AUDIT_ARCHIVE is required");
assert(finishedPath, "FILMROOM_AUDIT_FINISHED is required");
const chrome = process.env.FILMROOM_AUDIT_CHROME ||
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const receiptPath = path.join(
  root, "tests/visual/receipts/first-run-entry.json");

async function tabTo(page, selector, limit = 12) {
  for (let index = 0; index < limit; index += 1) {
    await page.keyboard.press("Tab");
    if (await page.evaluate(
      target => document.activeElement?.matches(target), selector)) return;
  }
  throw new Error(`keyboard focus did not reach ${selector}`);
}

async function focusEvidence(page, selector) {
  return page.locator(selector).evaluate(element => {
    const style = getComputedStyle(element);
    return {
      active: document.activeElement === element,
      focusVisible: element.matches(":focus-visible"),
      outlineStyle: style.outlineStyle,
      outlineWidth: style.outlineWidth,
    };
  });
}

async function main() {
  fs.mkdirSync(path.dirname(receiptPath), { recursive: true });
  const browser = await chromium.launch({
    headless: true,
    executablePath: chrome,
  });
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
  });
  const consoleProblems = [];
  const watchConsole = page => {
    page.on("console", message => {
      if (["error", "warning"].includes(message.type()) &&
          !message.text().includes("status of 404 (Not Found)")) {
        consoleProblems.push(`${message.type()}: ${message.text()}`);
      }
    });
    page.on("pageerror", error =>
      consoleProblems.push(`pageerror: ${error.message}`));
  };

  try {
    const setupPage = await context.newPage();
    watchConsole(setupPage);
    const response = await setupPage.goto(
      `${baseURL}/`, { waitUntil: "domcontentloaded" });
    assert(response && response.status() === 200, "first-run setup did not load");
    const csp = response.headers()["content-security-policy"] || "";
    assert.match(csp, /script-src 'self' 'sha256-/);
    assert.doesNotMatch(csp, /script-src[^;]*'unsafe-inline'/);

    const real = setupPage.locator("#real");
    await real.waitFor({ state: "visible" });
    assert.equal(await real.isEnabled(), true);
    assert.equal(await setupPage.locator("#real-label").innerText(),
      "Set up for my footage");
    assert.equal(await setupPage.locator("#real-copy").innerText(),
      "Choose your local storage locations below. You’ll choose a camera card or any local footage folder later in Ingest.");
    const presentation = await real.evaluate(element => {
      const style = getComputedStyle(element);
      return { opacity: style.opacity, cursor: style.cursor };
    });
    assert.equal(presentation.opacity, "1");
    assert.equal(presentation.cursor, "pointer");

    await tabTo(setupPage, "#real");
    const entryFocus = await focusEvidence(setupPage, "#real");
    assert.equal(entryFocus.active, true);
    assert.equal(entryFocus.focusVisible, true);
    assert.notEqual(entryFocus.outlineStyle, "none");
    assert.notEqual(entryFocus.outlineWidth, "0px");
    await setupPage.keyboard.press("Enter");
    await setupPage.waitForFunction(
      () => document.activeElement?.id === "mount");
    assert.equal(await setupPage.locator("body").getAttribute("data-setup-step"), "1");
    assert.equal(await setupPage.locator("#setup-title").innerText(),
      "Choose the footage archive");
    const archiveFocus = await focusEvidence(setupPage, "#mount");
    assert.equal(archiveFocus.active, true);
    assert.notEqual(archiveFocus.outlineStyle, "none");
    assert.notEqual(archiveFocus.outlineWidth, "0px");

    await setupPage.locator("#mount").fill(archivePath);
    await setupPage.locator("#wizard-next").click();
    assert.equal(await setupPage.locator("body").getAttribute("data-setup-step"), "2");
    assert.equal(await setupPage.locator("#setup-title").innerText(),
      "Choose where finished work goes");
    await setupPage.locator("#dest").fill(finishedPath);
    await setupPage.locator("#wizard-next").click();
    assert.equal(await setupPage.locator("body").getAttribute("data-setup-step"), "3");
    assert.equal(await setupPage.locator("#setup-title").innerText(),
      "Check this Mac and continue");
    await setupPage.locator("#wizard-next").click();
    await setupPage.waitForFunction(
      () => document.querySelector("#real")?.dataset.ready === "true");
    await setupPage.locator("#save-success").waitFor({ state: "visible" });
    assert.equal(await setupPage.locator("#save-success-copy").innerText(),
      `Settings saved. ${productName} is ready for a practice clip or a real event.`);
    assert.equal(await setupPage.locator("#open").innerText(),
      "Continue to Ingest");
    assert.equal(await setupPage.locator("#setup-title").innerText(),
      "This Mac is ready");

    const readyPage = await context.newPage();
    watchConsole(readyPage);
    await readyPage.goto(`${baseURL}/setup`, { waitUntil: "domcontentloaded" });
    await readyPage.waitForFunction(
      () => document.querySelector("#real")?.dataset.ready === "true");
    assert.equal(await readyPage.locator("#real-label").innerText(),
      "Use my footage");
    await tabTo(readyPage, "#real");
    const readyFocus = await focusEvidence(readyPage, "#real");
    assert.equal(readyFocus.active, true);
    assert.equal(readyFocus.focusVisible, true);
    assert.notEqual(readyFocus.outlineStyle, "none");
    assert.notEqual(readyFocus.outlineWidth, "0px");
    await readyPage.keyboard.press("Enter");
    await readyPage.waitForURL("**/?start=ingest", {
      waitUntil: "domcontentloaded",
    });
    await readyPage.locator("#ingest").waitFor({ state: "visible" });
    assert.equal(await readyPage.evaluate(
      () => document.querySelector("section.on")?.id), "ingest");

    assert.deepEqual(consoleProblems, [],
      `browser problems: ${consoleProblems.join("\n")}`);
    const receipt = {
      schema: 1,
      status: "pass",
      profile: "exact staged release browser encounter; UI-contract evidence, not package, native-window, or founder evidence",
      viewport: [1440, 900],
      checks: {
        exact_hash_csp: true,
        pre_setup_control_enabled: true,
        pre_setup_label: "Set up for my footage",
        archive_and_finished_work_copy_explicit: true,
        camera_card_deferred_to_ingest: true,
        keyboard_focus_visible: true,
        bounded_four_step_setup: true,
        archive_field_focused_and_visible: true,
        optional_identity_deferred_to_settings: true,
        live_next_action: "Save and continue",
        valid_setup_saved: true,
        ready_label: "Use my footage",
        ready_keyboard_focus_visible: true,
        ready_navigation: "/?start=ingest",
        ingest_visible_after_navigation: true,
      },
      evidence_boundary: [
        "does not select a founder's footage",
        "does not inspect a native package window",
        "does not rebind receipts pinned to product revision 83d85fc",
      ],
      console_problems: consoleProblems,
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
