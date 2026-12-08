#!/usr/bin/env node
"use strict";

/** Capture the shared Help and Release Information reading grammar.
 *
 * Runs against the exact staged release profile. This proves rendered document
 * hierarchy and layout, not a native packaged-window or human comprehension
 * result.
 */

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

const root = path.resolve(__dirname, "..");
const baseURL = process.env.FILMROOM_AUDIT_URL;
assert(baseURL, "FILMROOM_AUDIT_URL is required");
const chrome = process.env.FILMROOM_AUDIT_CHROME ||
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const baselineDir = path.join(root, "tests/visual/baselines");
const receiptPath = path.join(
  root, "tests/visual/receipts/look-and-feel-documents.json",
);
const captures = {
  help: path.join(baselineDir, "help-data-lifecycle-1440x900.jpg"),
  release: path.join(baselineDir, "release-info-1440x900.jpg"),
  thirdParty: path.join(
    baselineDir, "release-info-third-party-1440x900.jpg"),
};

async function renderedState(page) {
  return page.evaluate(() => {
    const main = document.querySelector("main.doc-page");
    // Scoped to the document, not the window. A bare document.querySelector("h1")
    // finds the window-chrome title on a windowed surface like Help and reports
    // the chrome type scale as if it were the document's.
    const h1 = main?.querySelector("h1") || null;
    const h2 = main?.querySelector("h2") || null;
    const chromeTitle = document.querySelector(".help-window-title h1");
    const body = getComputedStyle(main);
    return {
      classPresent: Boolean(main),
      chromeTitleFontSize: chromeTitle
        ? getComputedStyle(chromeTitle).fontSize
        : "",
      width: main?.getBoundingClientRect().width || 0,
      horizontalOverflow:
        document.documentElement.scrollWidth - document.documentElement.clientWidth,
      bodyFontSize: body.fontSize,
      bodyFontFamily: body.fontFamily,
      titleFontSize: h1 ? getComputedStyle(h1).fontSize : "",
      sectionFontSize: h2 ? getComputedStyle(h2).fontSize : "",
      canvas: body.getPropertyValue("--bg").trim(),
      surface: body.getPropertyValue("--surface").trim(),
      text: body.getPropertyValue("--text").trim(),
    };
  });
}

async function main() {
  fs.mkdirSync(baselineDir, { recursive: true });
  fs.mkdirSync(path.dirname(receiptPath), { recursive: true });
  const browser = await chromium.launch({
    headless: true,
    executablePath: chrome,
  });
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
  });
  const page = await context.newPage();
  const consoleProblems = [];
  page.on("console", message => {
    if (["error", "warning"].includes(message.type()) &&
        !message.text().includes("status of 404 (Not Found)")) {
      consoleProblems.push(`${message.type()}: ${message.text()}`);
    }
  });
  page.on("pageerror", error =>
    consoleProblems.push(`pageerror: ${error.message}`));

  try {
    const helpResponse = await page.goto(`${baseURL}/help`, {
      waitUntil: "networkidle",
    });
    assert(helpResponse && helpResponse.status() === 200);
    const help = await renderedState(page);
    assert.equal(help.classPresent, true);
    assert.equal(help.horizontalOverflow, 0);
    assert(help.width <= 780 && help.width >= 760, `Help width was ${help.width}`);
    assert.equal(help.bodyFontSize, "15px");
    // Help is a windowed surface: chrome header, search field, Done button, topics
    // sidebar. It titles itself in the chrome, so its .doc-page carries no h1 and
    // a second one would put two on the page. Assert the chrome title renders at
    // the chrome scale, and that the document genuinely has no title of its own.
    assert.equal(help.titleFontSize, "");
    assert.equal(help.chromeTitleFontSize, "15px");
    assert.equal(help.sectionFontSize, "20px");
    assert.match(help.bodyFontFamily, /SF Pro Text|Helvetica/);
    assert.match(await page.locator(".doc-lead").innerText(),
      /Nothing uploads or posts automatically/);
    assert.equal(await page.locator("html").getAttribute("lang"), "en");
    const helpText = await page.locator("main").innerText();
    assert.match(helpText, /Continue on this Mac/);
    assert.match(helpText, /Another editor/);
    assert.match(helpText, /Enter open Inspect/);
    await page.screenshot({
      path: captures.help, type: "jpeg", quality: 90,
    });

    const responsiveHelp = [];
    for (const viewport of [[800, 600], [720, 450]]) {
      await page.setViewportSize({
        width: viewport[0],
        height: viewport[1],
      });
      await page.goto(`${baseURL}/help`, { waitUntil: "networkidle" });
      const state = await renderedState(page);
      assert.equal(state.horizontalOverflow, 0,
        `Help overflowed at ${viewport.join("x")}`);
      const recovery = page.locator("#data-recovery");
      await recovery.scrollIntoViewIfNeeded();
      assert(await recovery.isVisible(),
        `Help data and recovery guidance was unreachable at ${viewport.join("x")}`);
      responsiveHelp.push({
        viewport,
        horizontal_overflow: state.horizontalOverflow,
        data_recovery_guidance_reachable: true,
      });
    }
    await page.setViewportSize({ width: 1440, height: 900 });

    const releaseResponse = await page.goto(`${baseURL}/release-info`, {
      waitUntil: "domcontentloaded",
    });
    assert(releaseResponse && releaseResponse.status() === 200);
    const release = await renderedState(page);
    assert.equal(release.classPresent, true);
    assert.equal(release.horizontalOverflow, 0);
    assert.equal(release.bodyFontSize, help.bodyFontSize);
    assert.equal(release.sectionFontSize, help.sectionFontSize);
    // release-info is a plain document, so it does carry a doc title. This is the
    // only place the document title scale is asserted; comparing it to Help's
    // would compare against a title Help does not have.
    assert.equal(release.titleFontSize, "30px");
    assert.equal(release.canvas, help.canvas);
    assert.equal(release.surface, help.surface);
    assert.equal(release.text, help.text);
    await page.screenshot({
      path: captures.release, type: "jpeg", quality: 90,
    });

    const thirdParty = page.getByRole("heading", {
      name: "Third-party software",
    });
    await thirdParty.scrollIntoViewIfNeeded();
    assert(await thirdParty.isVisible());
    await page.screenshot({
      path: captures.thirdParty, type: "jpeg", quality: 90,
    });

    assert.deepEqual(consoleProblems, [],
      `browser problems: ${consoleProblems.join("\n")}`);
    const receipt = {
      schema: 1,
      status: "pass",
      profile:
        "exact staged release profile; document-layout browser evidence, not native package or human comprehension evidence",
      viewport: [1440, 900],
      checks: {
        shared_doc_page_class: true,
        shared_palette: true,
        shared_font_stack: true,
        shared_type_scale: {
          body: help.bodyFontSize,
          title: help.titleFontSize,
          section: help.sectionFontSize,
        },
        reading_width_px: help.width,
        horizontal_overflow: {
          help: help.horizontalOverflow,
          release_information: release.horizontalOverflow,
        },
        responsive_help: responsiveHelp,
        upload_and_post_boundary_visible: true,
        third_party_section_reachable: true,
      },
      captures: Object.values(captures).map(target => ({
        path: path.relative(root, target),
        viewport: [1440, 900],
      })),
      evidence_boundary: [
        "does not claim native packaged-window rendering",
        "does not claim cold-operator comprehension",
        "does not close signed-install, VoiceOver, or support-owner gates",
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
