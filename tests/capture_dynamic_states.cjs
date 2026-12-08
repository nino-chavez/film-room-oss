#!/usr/bin/env node
"use strict";

/** Capture real UI transitions driven by the synthetic supervised job runner.
 *
 * This is exact staged browser evidence. It is deliberately not native-window,
 * package, founder-footage, or human-comprehension evidence.
 */

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
const { chromium } = require("playwright");

const root = path.resolve(__dirname, "..");
const baseURL = process.env.FILMROOM_AUDIT_URL;
const db = process.env.FILMROOM_AUDIT_DB;
const cameraCard = process.env.FILMROOM_AUDIT_CAMERA_CARD;
const capturePrefix = process.env.FILMROOM_DYNAMIC_CAPTURE_PREFIX || "";
const auditProfile = process.env.FILMROOM_DYNAMIC_PROFILE ||
  "exact staged release transform with disposable synthetic supervised workers";
const evidenceBoundary = process.env.FILMROOM_DYNAMIC_EVIDENCE_BOUNDARY ||
  "browser and job-runner evidence only; not a native package window, real footage, founder outcome, assistive-technology, or human-comprehension receipt";
const resourceRoot = process.env.FILMROOM_DYNAMIC_RESOURCE_ROOT
  ? path.resolve(process.env.FILMROOM_DYNAMIC_RESOURCE_ROOT)
  : root;
const productRevision = process.env.FILMROOM_PRODUCT_REVISION || null;
const chrome = process.env.FILMROOM_AUDIT_CHROME ||
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const baselineDir = path.join(root, "tests/visual/baselines");
const receiptPath = process.env.FILMROOM_DYNAMIC_RECEIPT
  ? path.resolve(process.env.FILMROOM_DYNAMIC_RECEIPT)
  : path.join(root, "tests/visual/receipts/dynamic-work-state-matrix.json");

assert(baseURL && db && cameraCard, "dynamic audit environment is incomplete");

const captures = [];
function sha256(file) {
  return crypto.createHash("sha256").update(fs.readFileSync(file)).digest("hex");
}
function sql(code, ...args) {
  execFileSync("python3", ["-c", code, db, ...args], { stdio: "inherit" });
}
async function pageState(page) {
  return page.evaluate(() => ({
    surface: document.querySelector("section.on")?.id || null,
    overflow:
      document.documentElement.scrollWidth - document.documentElement.clientWidth,
    viewport: [window.innerWidth, window.innerHeight],
    banner: document.querySelector("section.on .state-banner")?.innerText || "",
    activity: document.querySelector("#strip")?.innerText || "",
  }));
}
async function capture(page, name, surface, state, observed) {
  const file = path.join(baselineDir, `${capturePrefix}${name}`);
  const current = await pageState(page);
  assert.equal(current.surface, surface);
  assert.equal(current.overflow, 0, `${name}: horizontal overflow`);
  // Stage progress bars carry `transition: width .4s` (pipeline/app.html). A
  // screenshot taken mid-transition lands the bar at a different sub-pixel
  // position every run, so the baseline's sha256 changes without the product
  // changing and the manifest binding can never hold. Settling the transition
  // produces the same image it converges to, so already-stable baselines are
  // unaffected — this only removes the jitter.
  //
  // Finite animations only, and bounded. `.stage.run .bar i` pulses on an
  // `infinite` iteration count whose `finished` promise never resolves; an
  // unfiltered await on getAnimations() hangs the capture outright. The running
  // pulse stays unsettled by design, which is why its own baselines still carry
  // sub-pixel jitter — that is a property of the surface, not of the wait.
  await page.evaluate(() => Promise.race([
    Promise.all(
      document.getAnimations()
        .filter((a) => (a.effect?.getComputedTiming?.().iterations ?? 1) !== Infinity)
        .map((a) => a.finished.catch(() => {}))
    ),
    new Promise((resolve) => setTimeout(resolve, 800)),
  ]));
  // Let thumbnails finish resolving. Every clip tile swaps an unresolvable
  // thumbnail for an `asset missing — LABEL` placeholder — Library and Review
  // in pipeline/app.html, Handoff in handoff-v2.js, Deliver in deliver-v2.js —
  // and a shot fired before that lands photographs a half-resolved surface.
  // Two consecutive captures of the same build once differed by exactly this:
  // one showed `asset missing — READY-02` and the next did not.
  //
  // That nondeterminism was a fixture defect, not a property of the product:
  // run_dynamic_state_visual.py seeded proxy_path rows and wrote no files, so
  // every tile errored. It now writes a real thumbnail for READY-02 and none
  // for READY-01, so one tile resolves and one deliberately does not. This
  // wait is still correct and still needed — `complete` is true after load or
  // error, and the errored images remove themselves, so it settles either way
  // rather than waiting on success.
  await page.waitForFunction(
    () => [...document.images].every((img) => img.complete),
    null, { timeout: 5_000 }).catch(() => {});
  await page.screenshot({ path: file, type: "jpeg", quality: 90 });
  captures.push({
    path: path.relative(root, file),
    sha256: sha256(file),
    viewport: current.viewport,
    image_dimensions: current.viewport,
    format: "jpeg",
    surface,
    state,
    observed,
  });
}
async function waitState(page, selector, state, timeout = 12_000) {
  try {
    await page.locator(`${selector}[data-state="${state}"]`).waitFor({
      state: "visible",
      timeout,
    });
  } catch (error) {
    const diagnostic = await page.evaluate(async selector => ({
      banner: document.querySelector(selector)?.outerHTML || null,
      problem: document.querySelector("section.on .problem.show, section.on .iprob")?.innerText || "",
      jobs: await (await fetch("/api/jobs")).json(),
    }), selector);
    throw new Error(`${error.message}\nstate diagnostic: ${JSON.stringify(diagnostic, null, 2)}`);
  }
}
async function assertTaskEntry(page, surface) {
  const entry = await page.evaluate(surface => {
    const shell = document.querySelector("header");
    const task = document.querySelector(`#${surface} .task-header`);
    const heading = document.querySelector(`#${surface} .task-title`);
    const eyebrow = document.querySelector(`#${surface} .task-eyebrow`);
    const shellBottom = shell?.getBoundingClientRect().bottom ?? 0;
    const taskRect = task?.getBoundingClientRect();
    const headingRect = heading?.getBoundingClientRect();
    const eyebrowRect = eyebrow?.getBoundingClientRect();
    return {
      scrollY: window.scrollY,
      shellBottom,
      taskTop: taskRect?.top ?? -1,
      headingTop: headingRect?.top ?? -1,
      eyebrowTop: eyebrowRect?.top ?? -1,
      active: document.activeElement?.id || null,
    };
  }, surface);
  assert.equal(entry.scrollY, 0, `${surface}: inherited the prior scroll offset`);
  assert(
    entry.taskTop >= entry.shellBottom,
    `${surface}: task header is behind the sticky shell: ${JSON.stringify(entry)}`,
  );
  assert(
    entry.eyebrowTop >= entry.shellBottom && entry.headingTop >= entry.shellBottom,
    `${surface}: task orientation copy is clipped: ${JSON.stringify(entry)}`,
  );
  assert.equal(entry.active, `${surface}-title`);
}

async function main() {
  fs.mkdirSync(baselineDir, { recursive: true });
  fs.mkdirSync(path.dirname(receiptPath), { recursive: true });
  const browser = await chromium.launch({ headless: true, executablePath: chrome });
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
    acceptDownloads: true,
  });
  const page = await context.newPage();
  const consoleProblems = [];
  page.on("console", message => {
    if (["error", "warning"].includes(message.type()) &&
        !message.text().includes("status of 404 (Not Found)") &&
        !message.text().includes("status of 409 (Conflict)")) {
      consoleProblems.push(`${message.type()}: ${message.text()}`);
    }
  });
  page.on("pageerror", error => consoleProblems.push(`pageerror: ${error.message}`));

  try {
    const response = await page.goto(`${baseURL}/?start=ingest`, {
      waitUntil: "networkidle",
    });
    assert(response);
    assert.equal(response.status(), 200);
    await waitState(page, "#i-state", "queued");
    assert.equal(await page.locator("#i-entry").isHidden(), true);
    assert.equal(await page.locator("#i-cancel-ingest").isVisible(), true);
    await capture(
      page,
      "dynamic-ingest-queued-1440x900.jpg",
      "ingest",
      "queued",
      ["queued state is named", "duplicate launch is disabled", "Activity route is explicit"],
    );

    await page.locator("#strip").click();
    const queuedRow = page.locator(".railrow").filter({ hasText: "Dynamic Event" }).first();
    await queuedRow.locator("button.cancel").click();
    await waitState(page, "#i-state", "cancelled");
    await page.locator("#strip").click();
    await page.locator("#i-change-source").click();

    await page.locator("#i-dir").fill(cameraCard);
    await page.locator("#i-event").fill("Dynamic Event");
    await page.locator(".ingest2-details summary").click();
    await page.locator("#i-date").fill("2026-07-23");
    await page.locator("#i-go").click();
    await waitState(page, "#i-state", "running");
    await page.setViewportSize({ width: 800, height: 600 });
    await capture(
      page,
      "dynamic-ingest-running-800x600.jpg",
      "ingest",
      "running",
      ["current stage is visible", "initiating control is disabled", "minimum layout has no horizontal overflow"],
    );
    await waitState(page, "#i-state", "done");
    await page.setViewportSize({ width: 1440, height: 900 });
    await capture(
      page,
      "dynamic-ingest-done-1440x900.jpg",
      "ingest",
      "done",
      ["all stages are complete", "Review next step is named", "source footage remains outside app ownership"],
    );

    sql(
      "import json,sqlite3,sys; c=sqlite3.connect(sys.argv[1]); " +
      "c.execute(\"INSERT INTO jobs (type,event,args,status,stage,detail,started_at,finished_at) VALUES ('analyze','Dynamic Event',?,'orphaned','scoring','synthetic restart interrupted this run; completed stages preserved',datetime('now'),datetime('now'))\",(json.dumps({'event_dir':sys.argv[2],'event':'Dynamic Event'}),)); c.commit(); c.close()",
      cameraCard,
    );
    await page.evaluate(() => pollJobs());
    await waitState(page, "#i-state", "orphaned");
    await page.setViewportSize({ width: 800, height: 600 });
    await capture(
      page,
      "dynamic-ingest-interrupted-800x600.jpg",
      "ingest",
      "interrupted",
      ["interruption is explicit", "completed stages are preserved", "Resume preparation is adjacent"],
    );
    assert.equal(await page.locator("#i-retry-ingest").innerText(), "Resume preparation");
    await page.locator("#i-retry-ingest").click();
    await waitState(page, "#i-state", "running");
    await page.setViewportSize({ width: 1440, height: 900 });
    await capture(
      page,
      "dynamic-ingest-resumed-1440x900.jpg",
      "ingest",
      "resumed-running",
      ["retry creates live progress", "preserved event fields remain visible", "Activity remains the global record"],
    );
    await waitState(page, "#i-state", "done");

    await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
    await page.locator('nav button[data-v="publish"]').click();
    await assertTaskEntry(page, "publish");
    await page.locator("#active-event").selectOption({ label: "Ready Event" });
    await page.evaluate(() => drawPublish());
    await page.locator(
      '.deliver2-output-choice[data-deliver-output="highlights"]',
    ).click();
    await page.locator("#deliver-primary-action:not(:disabled)").waitFor({
      state: "visible",
    });
    await capture(
      page,
      "dynamic-publish-ready-1440x900.jpg",
      "publish",
      "ready",
      ["highlight membership is counted", "local-only consequence is explicit", "delivery action is available"],
    );
    await page.locator("#deliver-primary-action").click();
    await waitState(page, "#deliver-state", "running");
    await page.setViewportSize({ width: 800, height: 600 });
    await capture(
      page,
      "dynamic-publish-running-800x600.jpg",
      "publish",
      "running",
      ["render stage is visible", "duplicate generation is disabled", "Activity route remains available"],
    );
    await waitState(page, "#deliver-state", "complete");
    await page.setViewportSize({ width: 1440, height: 900 });
    await capture(
      page,
      "dynamic-publish-done-1440x900.jpg",
      "publish",
      "complete",
      ["recorded completion is explicit", "generated-files utility remains available", "no recipient receipt is claimed"],
    );

    await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
    await page.locator('nav button[data-v="handoff"]').focus();
    await page.keyboard.press("Enter");
    await assertTaskEntry(page, "handoff");
    await page.locator("#active-event").selectOption({ label: "Ready Event" });
    await page.evaluate(() => window.filmRoomHandoff.render());
    await waitState(page, "#handoff-state", "ready");
    assert.equal(
      await page.locator("#handoff-package-list .handoff2-package-item").count(),
      7,
    );
    assert.equal(await page.locator("#handoff-membership").isVisible(), true);
    await page.waitForFunction(
      () => !document.querySelector("#handoff-primary-action")?.disabled,
    );
    assert.equal(await page.locator("#handoff-primary-action").isEnabled(), true);
    await capture(
      page,
      "dynamic-handoff-ready-1440x900.jpg",
      "handoff",
      "ready",
      ["opening starts no work", "exact seven-item package is inspectable", "membership and build consequence are explicit"],
    );

    assert.deepEqual(consoleProblems, []);
    const receipt = {
      schema: 1,
      status: "pass",
      profile: auditProfile,
      evidence_boundary: evidenceBoundary,
      product_revision: productRevision,
      // Every file the served page loads, not just app.html. The Deliver and
      // Handoff surfaces are `<script src>` and `<link rel=stylesheet>` off
      // app.html (:1953-1954, :10-14), so a change to one of them moves these
      // screenshots without touching a single hash this receipt used to bind.
      // Measured 2026-08-11: restoring the missing-asset placeholder in
      // handoff-v2.js and deliver-v2.js changed four of these baselines while
      // app.html's hash stayed identical.
      source_hashes: Object.fromEntries([
        ...[
          "pipeline/app.html",
          "pipeline/jobs.py",
          "pipeline/serve.py",
          "pipeline/ui.css",
          "pipeline/shell-v2.css",
          "pipeline/ingest-v2.css",
          "pipeline/review-v2.css",
          "pipeline/deliver-v2.css",
          "pipeline/deliver-v2.js",
          "pipeline/handoff-v2.css",
          "pipeline/handoff-v2.js",
        ].map((rel) => [rel, sha256(path.join(resourceRoot, rel))]),
        ["tests/run_dynamic_state_visual.py",
          sha256(path.join(root, "tests/run_dynamic_state_visual.py"))],
        ["tests/capture_dynamic_states.cjs", sha256(__filename)],
      ]),
      checks: {
        queued_cancelled_before_start: true,
        live_ingest_running_and_done: true,
        interrupted_ingest_resumed: true,
        deliver_ready_running_complete: true,
        handoff_current_ready_package_contract: true,
        deep_scroll_pointer_and_keyboard_destination_entry: true,
        horizontal_overflow: false,
      },
      captures,
      console_problems: consoleProblems,
    };
    fs.writeFileSync(receiptPath, `${JSON.stringify(receipt, null, 2)}\n`);
  } finally {
    await browser.close();
  }
  process.stdout.write("dynamic work-state browser matrix: PASS\n");
}

main().catch(error => {
  process.stderr.write(`${error.stack || error}\n`);
  process.exitCode = 1;
});
