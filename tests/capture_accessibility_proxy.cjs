#!/usr/bin/env node
"use strict";

/** Automated accessibility-tree and effective-zoom proxy receipt.
 *
 * This narrows, but does not replace, the packaged VoiceOver and real 200%
 * zoom receipt required from the exact release candidate.
 */

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

const root = path.resolve(__dirname, "..");
const baseURL = process.env.FILMROOM_AUDIT_URL || "http://127.0.0.1:8877";
const chrome = process.env.FILMROOM_AUDIT_CHROME ||
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const receiptPath = path.join(
  root, "tests/visual/receipts/accessibility-and-zoom-proxy.json",
);

async function layoutState(page) {
  return page.evaluate(() => ({
    active: document.querySelector("section.on")?.id || null,
    horizontalOverflow:
      document.documentElement.scrollWidth - document.documentElement.clientWidth,
    injectionExecuted: Boolean(window.__FILMROOM_INJECTION__),
    injectedNodes: document.querySelectorAll("[data-film-room-injection]").length,
    viewport: [window.innerWidth, window.innerHeight],
  }));
}

async function main() {
  fs.mkdirSync(path.dirname(receiptPath), { recursive: true });
  const browser = await chromium.launch({ headless: true, executablePath: chrome });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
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
    await page.goto(`${baseURL}/?start=library`, { waitUntil: "networkidle" });
    await page.locator("#libgrid .tile").first().waitFor({ state: "visible" });

    const session = await context.newCDPSession(page);
    await session.send("Accessibility.enable");
    const tree = await session.send("Accessibility.getFullAXTree");
    const controls = tree.nodes
      .filter(node => ["button", "combobox", "textbox", "searchbox", "link"]
        .includes(node.role?.value))
      .map(node => ({ role: node.role.value, name: node.name?.value || "" }));
    const requiredNames = [
      "Skip to current job",
      "Ingest", "Review", "Deliver", "Handoff", "Library", "Settings", "Help",
      "Filter by shot date", "Filter by decision", "Filter by tag",
      "Search library",
    ];
    for (const name of requiredNames) {
      assert(controls.some(control => control.name === name), `AX tree missing ${name}`);
    }
    const unnamedControls = controls.filter(control => !control.name);
    assert.deepEqual(unnamedControls, [], "visible AX controls must have names");

    await page.keyboard.press("Tab");
    const skipFocus = await page.evaluate(() => ({
      text: document.activeElement?.textContent?.trim() || "",
      visible: Boolean(document.activeElement &&
        document.activeElement.matches(":focus-visible")),
    }));
    assert.deepEqual(skipFocus, { text: "Skip to current job", visible: true },
      "first keyboard target must expose the current-job skip link");
    await page.keyboard.press("Enter");
    assert.equal(
      await page.evaluate(() => document.activeElement?.id),
      "workspace",
      "skip link must move focus to the current workspace",
    );

    await page.locator("body").click({ position: { x: 1, y: 1 } });
    const focusSequence = [];
    for (let index = 0; index < 14; index += 1) {
      await page.keyboard.press("Tab");
      focusSequence.push(await page.evaluate(() => ({
        tag: document.activeElement?.tagName || "",
        text: (
          document.activeElement?.getAttribute("aria-label") ||
          document.activeElement?.innerText ||
          document.activeElement?.getAttribute("placeholder") || ""
        ).trim().replace(/\s+/g, " ").slice(0, 120),
        focusVisible: document.activeElement?.matches(":focus-visible") || false,
      })));
    }
    assert(focusSequence.every(item => item.focusVisible), "tab target lost visible focus");
    for (const name of ["Ingest", "Review", "Deliver", "Handoff", "Library"])
      assert(focusSequence.some(item => item.text === name), `tab order skipped ${name}`);

    await page.emulateMedia({ reducedMotion: "reduce" });
    const reducedMotion = await page.evaluate(() => {
      const probe = document.querySelector(".stage .bar i");
      return probe ? getComputedStyle(probe).animationDuration : "0s";
    });
    assert(reducedMotion.endsWith("s") && Number.parseFloat(reducedMotion) <= 0.00001,
      `reduced-motion duration remained ${reducedMotion}`);

    // At 200% browser zoom, a 1440px content area has roughly 720 effective
    // CSS pixels. Testing that effective width catches reflow/overflow defects;
    // it does not claim to exercise macOS/Tauri's actual zoom command.
    await page.setViewportSize({ width: 720, height: 450 });
    await page.goto(`${baseURL}/?start=library`, { waitUntil: "networkidle" });
    await page.locator("#libgrid .tile").first().waitFor({ state: "visible" });
    const surfaces = {};
    surfaces.library = await layoutState(page);
    for (const surface of ["review", "publish", "handoff"]) {
      await page.locator(`nav button[data-v="${surface}"]`).click();
      surfaces[surface] = await layoutState(page);
    }
    const handoffKeys = page.locator("#handoff-keys");
    assert.equal(await handoffKeys.evaluate(node => node.open), false);
    const keysButton = page.locator("#shell-keys-button");
    assert.equal(await keysButton.isVisible(), true);
    await keysButton.click();
    assert.equal(await handoffKeys.evaluate(node => node.open), true);
    await page.keyboard.press("Escape");
    const compactKeyReference = {
      open: await handoffKeys.evaluate(node => node.open),
      reopenName: (await keysButton.innerText()).trim().replace(/\s+/g, " "),
      reopenTag: await keysButton.evaluate(node => node.tagName),
    };
    assert.deepEqual(compactKeyReference, {
      open: false,
      reopenName: "Keys",
      reopenTag: "BUTTON",
    }, "compact Handoff must preserve an operable key-reference toggle");
    await page.locator("#strip").click();
    surfaces.activity = await layoutState(page);
    for (const [surface, state] of Object.entries(surfaces)) {
      assert.equal(state.horizontalOverflow, 0, `${surface}: zoom-proxy overflow`);
      assert.equal(state.injectionExecuted, false, `${surface}: data executed`);
      assert.equal(state.injectedNodes, 0, `${surface}: injected node exists`);
    }
    assert.deepEqual(consoleProblems, [], `browser problems: ${consoleProblems.join("\n")}`);

    const receipt = {
      schema: 1,
      status: "pass",
      evidence_boundary:
        "exact staged release profile in Chromium: AX tree and 720x450 effective-width proxy; not packaged VoiceOver or actual Tauri 200% zoom evidence",
      ax_tree: {
        named_control_count: controls.length,
        unnamed_control_count: unnamedControls.length,
        required_names: requiredNames,
      },
      keyboard: { tab_sequence: focusSequence },
      skip_link: skipFocus,
      reduced_motion_animation_duration: reducedMotion,
      compact_key_reference: compactKeyReference,
      effective_zoom_proxy: {
        source_window: [1440, 900],
        proxy_viewport: [720, 450],
        horizontal_overflow_by_surface: Object.fromEntries(
          Object.entries(surfaces).map(([surface, state]) => [surface, state.horizontalOverflow]),
        ),
      },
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
