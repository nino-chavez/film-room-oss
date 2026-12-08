#!/usr/bin/env node
"use strict";

/** Capture the exact staged first-run sample path in a real browser. */

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

const root = path.resolve(__dirname, "..");

// The sample event name derives from productName (Decision 0067 phase 3), and
// this path is URL-encoded — the encoded form is why a plain "Film Room Sample"
// search missed it during the phase 2 sweep.
const productName = JSON.parse(fs.readFileSync(
  path.join(root, "apps/shell/src-tauri/tauri.conf.json"), "utf8")).productName;
const sampleEvent = `${productName} Sample`;
const baseURL = process.env.FILMROOM_AUDIT_URL;
assert(baseURL, "FILMROOM_AUDIT_URL is required");
const chrome = process.env.FILMROOM_AUDIT_CHROME ||
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const baselineDir = path.join(root, "tests/visual/baselines");
const receiptPath = path.join(root, "tests/visual/receipts/first-run-sample.json");
const captures = {
  ready: path.join(baselineDir, "setup-sample-ready-1440x900.jpg"),
  installing: path.join(baselineDir, "setup-sample-installing-1440x900.jpg"),
  decision: path.join(baselineDir, "review-sample-first-decision-1440x900.jpg"),
  saved: path.join(baselineDir, "review-sample-decision-saved-1440x900.jpg"),
};

async function screenshot(page, target) {
  await page.screenshot({ path: target, type: "jpeg", quality: 90 });
}

async function freezeVideo(video, time = 0.6) {
  await video.evaluate(async (element, target) => {
    element.pause();
    if (Math.abs(element.currentTime - target) > 0.01) {
      await new Promise(resolve => {
        element.addEventListener("seeked", resolve, { once: true });
        element.currentTime = target;
      });
    }
    element.pause();
  }, time);
}

async function main() {
  fs.mkdirSync(baselineDir, { recursive: true });
  fs.mkdirSync(path.dirname(receiptPath), { recursive: true });
  const browser = await chromium.launch({ headless: true, executablePath: chrome });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  const consoleProblems = [];
  const network = [];
  page.on("console", message => {
    if (["error", "warning"].includes(message.type()) &&
        !message.text().includes("status of 404 (Not Found)")) {
      consoleProblems.push(`${message.type()}: ${message.text()}`);
    }
  });
  page.on("pageerror", error => consoleProblems.push(`pageerror: ${error.message}`));
  page.on("request", request => {
    if (request.url().includes("/api/"))
      network.push({ request: new URL(request.url()).pathname + new URL(request.url()).search });
  });
  page.on("response", response => {
    if (response.url().includes("/api/"))
      network.push({ url: new URL(response.url()).pathname + new URL(response.url()).search,
        status: response.status() });
  });
  page.on("requestfailed", request => {
    network.push({ url: request.url(), failed: request.failure()?.errorText || "unknown" });
  });

  try {
    const response = await page.goto(`${baseURL}/`, { waitUntil: "domcontentloaded" });
    assert(response && response.status() === 200, "first-run setup did not load");
    const csp = response.headers()["content-security-policy"] || "";
    assert.match(csp, /script-src 'self' 'sha256-/);
    assert.doesNotMatch(csp, /script-src[^;]*'unsafe-inline'/);
    await page.locator("#sample").waitFor({ state: "visible" });
    assert.equal(await page.locator("#setup-mode").innerText(), "first-run setup");
    assert.match(await page.locator("#sample").innerText(), /Learn with one sample clip/);
    await page.waitForFunction(() => {
      const analysis = [...document.querySelectorAll("#checks .check")]
        .find(row => row.innerText.includes("Analysis engine"));
      return analysis && !analysis.innerText.includes("checking…");
    }, null, { timeout: 60000 });
    await screenshot(page, captures.ready);

    let releaseInstall;
    const installBlocked = new Promise(resolve => { releaseInstall = resolve; });
    await page.route("**/api/sample/install", async route => {
      await installBlocked;
      await route.continue();
    });
    const installStarted = Date.now();
    await page.locator("#sample").click();
    await page.locator("#activation-msg").waitFor({ state: "visible" });
    assert.equal(await page.locator("#activation-msg").innerText(),
      "Installing the practice clip…");
    assert.equal(await page.locator("#sample").isDisabled(), true);
    await screenshot(page, captures.installing);
    releaseInstall();

    await page.waitForURL("**/?tour=sample", { waitUntil: "domcontentloaded" });
    await page.unroute("**/api/sample/install");
    try {
      await page.locator(".direct-review-card").waitFor({
        state: "visible",
        timeout: 15000,
      });
    } catch (error) {
      const probes = {};
      for (const apiPath of ["/api/queue/reel", "/api/queue/rally"]) {
        try {
          const response = await context.request.get(`${baseURL}${apiPath}`, {
            timeout: 3000,
          });
          probes[apiPath] = {
            status: response.status(),
            body: (await response.text()).slice(0, 500),
          };
        } catch (probeError) {
          probes[apiPath] = { error: String(probeError) };
        }
      }
      const diagnostic = await page.evaluate(() => ({
        url: location.href,
        title: document.title,
        activeSurface: document.querySelector("section.on")?.id || null,
        cardCount: document.querySelectorAll(".direct-review-card").length,
        bodyText: document.body.innerText.slice(0, 1200),
      }));
      process.stderr.write(`first-run diagnostic: ${JSON.stringify({
        ...diagnostic,
        consoleProblems,
        network,
        probes,
      }, null, 2)}\n`);
      throw error;
    }
    const installToReviewMs = Date.now() - installStarted;
    assert.match(await page.locator(".first-value").innerText(),
      /Practice loop: play → decide → follow the decision/);
    assert.equal(
      await page.locator(".direct-review-card-identity strong").innerText(),
      "SAMPLE-001",
    );
    const video = page.locator(
      '.direct-review-card[data-selected="true"] video',
    );
    await video.waitFor({ state: "visible" });
    await page.waitForFunction(() => {
      const element = document.querySelector(
        '.direct-review-card[data-selected="true"] video',
      );
      return element && Number.isFinite(element.duration) && element.duration > 0;
    });
    const media = await video.evaluate(element => ({
      duration: element.duration,
      muted: element.muted,
      currentSrc: new URL(element.currentSrc).pathname,
    }));
    assert.equal(media.duration, 6);
    assert.equal(media.currentSrc,
      `/media/data/proxies/${encodeURIComponent(sampleEvent)}/SAMPLE-001.mp4`);
    const firstDecisionGeometry = await page.locator(
      '.direct-review-card[data-selected="true"] .direct-review-card-actions',
    ).evaluate(element => {
      const box = element.getBoundingClientRect();
      return {
        top: box.top,
        bottom: box.bottom,
        viewportHeight: window.innerHeight,
      };
    });
    assert(
      firstDecisionGeometry.top >= 0
        && firstDecisionGeometry.bottom <= firstDecisionGeometry.viewportHeight,
      `the one-clip practice decision controls must be visible without scrolling: ${
        JSON.stringify(firstDecisionGeometry)}`,
    );
    await freezeVideo(video);
    await screenshot(page, captures.decision);

    await page.locator(".direct-review-media-select").click();
    await page.keyboard.press("p");
    await page.waitForFunction(() =>
      document.querySelector(
        '.direct-review-card[data-selected="true"] .direct-review-card-result',
      )?.textContent.trim() === "Keep");
    assert.equal(
      await page.locator(
        '.direct-review-card[data-selected="true"] .direct-review-card-result',
      ).innerText(),
      "Keep",
    );
    assert.match(await page.locator("#counts").innerText(), /1 of 1 reviewed/);
    await freezeVideo(video);
    await screenshot(page, captures.saved);

    // Preparing hidden Publish/Handoff surfaces during boot must not start a
    // job the operator never requested. This caught a native first-run failure
    // where reopening after Keep launched an unconfigured editor handoff.
    await page.reload({ waitUntil: "domcontentloaded" });
    await page.locator(".direct-review-card").waitFor({ state: "visible" });
    await page.waitForTimeout(1000);
    const jobsResponse = await context.request.get(`${baseURL}/api/jobs`);
    assert.equal(jobsResponse.status(), 200);
    assert.deepEqual(await jobsResponse.json(), [],
      "reopening the sample silently launched hidden-surface work");

    assert.deepEqual(consoleProblems, [], `browser problems: ${consoleProblems.join("\n")}`);
    const receipt = {
      schema: 1,
      status: "pass",
      profile: "exact staged release profile with approved bundled sample; browser evidence, not native package evidence",
      viewport: [1440, 900],
      checks: {
        exact_hash_csp: true,
        first_run_setup: true,
        sample_choice_visible: true,
        installing_state_visible_and_disabled: true,
        sample_installed_and_opened_in_review: true,
        install_to_review_ms: installToReviewMs,
        media_duration_seconds: media.duration,
        sample_label: "SAMPLE-001",
        practice_job_copy_visible: true,
        first_decision_controls_visible_without_scroll: true,
        keyboard_decision: "p → keep",
        decision_saved: true,
        hidden_handoff_job_not_launched: true,
      },
      captures: Object.values(captures).map(target => ({
        path: path.relative(root, target),
        viewport: [1440, 900],
      })),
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
