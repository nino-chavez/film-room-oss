#!/usr/bin/env node
"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const { chromium } = require("playwright");

const baseURL = process.env.FILMROOM_AUDIT_URL;
const chrome = process.env.FILMROOM_AUDIT_CHROME ||
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const undoKey = process.platform === "darwin" ? "Meta+z" : "Control+z";

async function noHorizontalOverflow(page, label) {
  const dimensions = await page.evaluate(() => ({
    viewport: document.documentElement.clientWidth,
    document: document.documentElement.scrollWidth,
    body: document.body.scrollWidth,
  }));
  assert(dimensions.document <= dimensions.viewport,
    `${label}: document overflow ${JSON.stringify(dimensions)}`);
  assert(dimensions.body <= dimensions.viewport,
    `${label}: body overflow ${JSON.stringify(dimensions)}`);
}

async function selectedLabel(page) {
  return page.locator(".direct-review-selected").innerText();
}

async function inspectSelectedLabel(page) {
  return page.locator(".direct-review-inspect-label").innerText();
}

async function boardLayout(page) {
  return page.evaluate(() => {
    const rect = element => {
      const bounds = element.getBoundingClientRect();
      return {
        top: bounds.top,
        left: bounds.left,
        width: bounds.width,
        height: bounds.height,
      };
    };
    const board = document.querySelector(".direct-review-board");
    return {
      documentTop: document.scrollingElement.scrollTop,
      documentLeft: document.scrollingElement.scrollLeft,
      boardTop: board.scrollTop,
      boardLeft: board.scrollLeft,
      shell: rect(document.querySelector(".direct-review-shell")),
      task: rect(document.querySelector(".direct-review-task")),
      heading: rect(document.querySelector(".direct-review-heading")),
      groups: rect(document.querySelector(".direct-review-groups")),
      cards: [...document.querySelectorAll(".direct-review-card")]
        .slice(0, 12)
        .map(card => ({
          label: card.dataset.reviewLabel,
          ...rect(card),
        })),
    };
  });
}

function assertStableBoard(before, after) {
  for (const property of [
    "documentTop", "documentLeft", "boardTop", "boardLeft",
  ])
    assert(Math.abs(after[property] - before[property]) < .5,
      `selection changed ${property}: ${JSON.stringify({before, after})}`);
  for (const region of ["shell", "task", "heading", "groups"])
    for (const property of ["top", "left", "width", "height"])
      assert(Math.abs(after[region][property] - before[region][property]) < .5,
        `selection changed ${region}.${property}: ${JSON.stringify({before, after})}`);
  assert.deepEqual(after.cards.map(card => card.label),
    before.cards.map(card => card.label));
  for (let index = 0; index < before.cards.length; index += 1)
    for (const property of ["top", "left", "width", "height"])
      assert(Math.abs(after.cards[index][property] -
        before.cards[index][property]) < .5,
      `selection moved ${before.cards[index].label}.${property}: ` +
        JSON.stringify({before, after}));
}

async function inspectLayout(page) {
  return page.evaluate(() => {
    const rect = selector => {
      const bounds = document.querySelector(selector).getBoundingClientRect();
      return {
        top: bounds.top,
        left: bounds.left,
        width: bounds.width,
        height: bounds.height,
        bottom: bounds.bottom,
      };
    };
    const workspace = document.querySelector(".direct-review-inspect-workspace");
    const clipWork = document.querySelector(".direct-review-clip-work");
    return {
      documentTop: document.scrollingElement.scrollTop,
      workspaceScrollTop: workspace.scrollTop,
      clipWorkScrollTop: clipWork.scrollTop,
      shell: rect(".direct-review-shell"),
      appHeader: rect("header.app-header"),
      inspectHeader: rect(".direct-review-inspect-header"),
      workspace: rect(".direct-review-inspect-workspace"),
      nearby: rect(".direct-review-nearby"),
      media: rect(".direct-review-media-column"),
      frame: rect(".direct-review-inspect-frame"),
      timeline: rect(".direct-review-timeline"),
      time: rect(".direct-review-time"),
      transport: rect(".direct-review-inspect-transport"),
      clipWork: rect(".direct-review-clip-work"),
    };
  });
}

function assertStableInspect(before, after) {
  for (const property of [
    "documentTop", "workspaceScrollTop", "clipWorkScrollTop",
  ])
    assert(Math.abs(after[property] - before[property]) < .5,
      `Inspect movement changed ${property}: ${JSON.stringify({before, after})}`);
  for (const region of [
    "shell", "appHeader", "inspectHeader", "workspace", "nearby", "media",
    "frame", "timeline", "time", "transport", "clipWork",
  ])
    for (const property of ["top", "left", "width", "height"])
      assert(Math.abs(after[region][property] - before[region][property]) < .5,
        `Inspect movement changed ${region}.${property}: ` +
          JSON.stringify({before, after}));
}

async function queueClip(page, label) {
  return page.evaluate(async clipLabel => {
    const rows = await (await fetch("/api/queue/reel")).json();
    return rows.find(row => row.label === clipLabel);
  }, label);
}

async function editorialSnapshot(page, label) {
  return page.evaluate(async clipLabel => {
    const rows = await (await fetch("/api/queue/reel")).json();
    const clip = rows.find(row => row.label === clipLabel);
    const video = document.querySelector(".direct-review-inspect-frame video");
    return {
      review: clip.review,
      reviewRationale: clip.review_rationale,
      adjustment: clip.adjustment,
      selected: document.querySelector(".direct-review-selected")?.textContent,
      inspected: document.querySelector(".direct-review-inspect-label")?.textContent,
      currentTime: video?.currentTime,
      order: document.querySelector(".direct-review-order")?.value,
      grouping: document.querySelector(".direct-review-grouping")?.value,
    };
  }, label);
}

async function assertDialogContained(page, dialog, viewport, label) {
  await page.setViewportSize(viewport);
  await noHorizontalOverflow(page, `${label} page`);
  const geometry = await dialog.evaluate(node => {
    const bounds = node.getBoundingClientRect();
    const shell = node.querySelector(
      ".direct-review-feedback-dialog-shell").getBoundingClientRect();
    const footer = node.querySelector("footer").getBoundingClientRect();
    return {
      left: bounds.left, right: bounds.right,
      top: bounds.top, bottom: bounds.bottom,
      shellScrollWidth: node.querySelector(
        ".direct-review-feedback-dialog-shell").scrollWidth,
      shellWidth: shell.width,
      footerTop: footer.top, footerBottom: footer.bottom,
    };
  });
  assert(geometry.left >= 0 && geometry.right <= viewport.width,
    `${label} must remain horizontally contained: ${JSON.stringify(geometry)}`);
  assert(geometry.top >= 0 && geometry.bottom <= viewport.height,
    `${label} must remain vertically contained: ${JSON.stringify(geometry)}`);
  assert(geometry.shellScrollWidth <= geometry.shellWidth + .5,
    `${label} must not overflow horizontally: ${JSON.stringify(geometry)}`);
  assert(geometry.footerTop < geometry.footerBottom &&
    geometry.footerBottom <= viewport.height,
  `${label} essential actions must remain visible: ${JSON.stringify(geometry)}`);
}

async function waitForStatus(page, pattern) {
  await page.locator(".direct-review-status p").filter({ hasText: pattern }).waitFor();
}

async function expectNamedMissingMedia(page, label) {
  await page.locator(
    `.direct-review-card[data-review-label="${label}"] .brokenph`
  ).filter({ hasText: `review media unavailable — ${label}` }).waitFor();
}

async function openInspect(page) {
  await page.keyboard.press("Enter");
  const inspect = page.locator(".direct-review-inspect");
  try {
    await inspect.waitFor({ state: "visible", timeout: 5000 });
  } catch {
    const state = await page.evaluate(() => ({
      active: document.activeElement?.outerHTML?.slice(0, 240),
      inspectHidden: document.querySelector(".direct-review-inspect")?.hidden,
      workspace: document.querySelector(".direct-review-shell")?.dataset.workspace,
      status: document.querySelector(".direct-review-status p")?.textContent,
    }));
    throw new Error(`Enter did not open Inspect: ${JSON.stringify(state)}`);
  }
  await page.locator('.direct-review-shell[data-workspace="inspect"]')
    .waitFor({ state: "visible" });
}

(async () => {
  assert(baseURL, "FILMROOM_AUDIT_URL is required");
  const browser = await chromium.launch({ headless: true, executablePath: chrome });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  const errors = [];
  let expectedReviewFailure = false;
  let expectedFeedbackFailure = false;
  page.on("pageerror", error => errors.push(error.message));
  page.on("console", message => {
    const expected = (expectedReviewFailure || expectedFeedbackFailure) &&
      message.text().includes("500 (Internal Server Error)");
    if (message.type() === "error" && !message.text().includes("404 (Not Found)") &&
        !expected)
      errors.push(message.text());
  });

  try {
    await page.goto(`${baseURL}/?start=review`, { waitUntil: "networkidle" });
    await page.locator(".direct-review-shell").waitFor({ state: "visible" });

    assert.equal(await page.locator("#booterr").count(), 0);
    assert.equal(await page.locator("#active-event").inputValue(),
      "Native Editor Audit");
    assert.equal(await page.locator(".brand-mark").count(), 1,
      "the global shell owns the only Film Room mark");
    assert.equal(await page.locator(".direct-review-mark").count(), 0,
      "Review must not repeat the Film Room mark");
    assert.equal(await page.locator(".direct-review-toolbar").count(), 0,
      "Review must not repeat global destination and event navigation");
    assert.equal(await page.locator(".direct-review-progress-label").innerText(),
      "2 of 99 reviewed");
    assert.equal(await page.locator(".direct-review-remaining").innerText(), "97 left");
    assert.equal(await page.locator(".direct-review-card").count(), 99);
    assert.equal(await page.locator(".direct-review-poster").count(), 99,
      "every card keeps its representative poster mounted");
    assert.equal(await selectedLabel(page), "EDITOR-002");
    assert.match(await page.locator(".direct-review-task").innerText(),
      /Play and decide here.*optional rationale.*Inspect/i);
    assert.equal(await page.locator("[data-review-view]").count(), 0);
    assert.equal(await page.getByRole("button", { name: /^Grid|^Detail/ }).count(), 0);
    assert.equal(await page.locator(".direct-review-card video").count(), 1,
      "only the selected direct-review card mounts video");
    assert.equal(await page.locator(".direct-review-card-transport").count(), 1,
      "only the selected card exposes playback controls");
    assert.equal(await page.locator(
      '.direct-review-card[data-selected="true"] .direct-review-card-actions button'
    ).count(), 3);
    assert.equal(await page.locator(".direct-review-grouping").isEnabled(), true,
      "stored match boundaries make grouping available");
    await noHorizontalOverflow(page, "1440x900 Review");

    const cardGeometry = await page.locator(".direct-review-card").evaluateAll(elements => {
      const boxes = elements.slice(0, 12).map(element => {
        const box = element.getBoundingClientRect();
        const media = element.querySelector(".direct-review-media").getBoundingClientRect();
        return {
          top: box.top,
          width: box.width,
          height: box.height,
          mediaWidth: media.width,
          mediaHeight: media.height,
        };
      });
      const firstTop = boxes[0].top;
      return {
        boxes,
        columns: boxes.filter(box => Math.abs(box.top - firstTop) < .5).length,
      };
    });
    assert(cardGeometry.columns >= 4, "1440 Review must remain a scanning board");
    assert(cardGeometry.boxes[0].mediaHeight > cardGeometry.boxes[0].mediaWidth * 1.7,
      "portrait footage keeps its native viewing advantage");

    const selectionTarget = page.locator(
      '.direct-review-card[data-review-label="EDITOR-003"]');
    const targetPoster = await selectionTarget.locator(
      ".direct-review-poster").elementHandle();
    const unaffectedPoster = await page.locator(
      '.direct-review-card[data-review-label="EDITOR-001"] .direct-review-poster'
    ).elementHandle();
    const layoutBeforeSelection = await boardLayout(page);
    const targetBeforeSelection = await selectionTarget.evaluate(card => {
      const bounds = selector => {
        const element = selector === ":scope" ? card : card.querySelector(selector);
        const box = element.getBoundingClientRect();
        return {
          top: box.top,
          left: box.left,
          width: box.width,
          height: box.height,
        };
      };
      const poster = card.querySelector(".direct-review-poster");
      const style = getComputedStyle(card);
      return {
        card: bounds(":scope"),
        media: bounds(".direct-review-media"),
        details: bounds(".direct-review-card-details"),
        rationale: bounds(".direct-review-rationale-row"),
        actions: bounds(".direct-review-card-actions"),
        poster: poster.src,
        borderWidth: style.borderWidth,
        clientHeight: card.clientHeight,
        scrollHeight: card.scrollHeight,
      };
    });
    await page.keyboard.press("ArrowRight");
    assert.equal(await selectedLabel(page), "EDITOR-003");
    await page.waitForTimeout(250);
    const layoutAfterSelection = await boardLayout(page);
    assertStableBoard(layoutBeforeSelection, layoutAfterSelection);
    assert.equal(await unaffectedPoster.evaluate(node =>
      node.isConnected &&
      node === document.querySelector(
        '.direct-review-card[data-review-label="EDITOR-001"] .direct-review-poster'
      )), true,
    "moving selection must not rebuild unaffected cards");
    assert.equal(await targetPoster.evaluate(node =>
      node.isConnected &&
      node === document.querySelector(
        '.direct-review-card[data-review-label="EDITOR-003"] .direct-review-poster'
      )), true,
    "moving selection must keep the arriving card and its poster mounted");
    const targetAfterSelection = await selectionTarget.evaluate(card => {
      const bounds = selector => {
        const element = selector === ":scope" ? card : card.querySelector(selector);
        const box = element.getBoundingClientRect();
        return {
          top: box.top,
          left: box.left,
          width: box.width,
          height: box.height,
        };
      };
      const poster = card.querySelector(".direct-review-poster");
      const video = card.querySelector("video");
      const style = getComputedStyle(card);
      return {
        card: bounds(":scope"),
        media: bounds(".direct-review-media"),
        details: bounds(".direct-review-card-details"),
        rationale: bounds(".direct-review-rationale-row"),
        actions: bounds(".direct-review-card-actions"),
        poster: poster.src,
        posterOpacity: getComputedStyle(poster).opacity,
        videoPoster: video.poster,
        mediaEngaged: card.querySelector(".direct-review-media")
          .dataset.mediaEngaged,
        borderWidth: style.borderWidth,
        boxShadow: style.boxShadow,
        clientHeight: card.clientHeight,
        scrollHeight: card.scrollHeight,
      };
    });
    const geometryDeltas = Object.fromEntries(
      ["card", "media", "details", "rationale", "actions"].map(region => [
        region,
        {
          top: targetAfterSelection[region].top -
            targetBeforeSelection[region].top,
          left: targetAfterSelection[region].left -
            targetBeforeSelection[region].left,
          width: targetAfterSelection[region].width -
            targetBeforeSelection[region].width,
          height: targetAfterSelection[region].height -
            targetBeforeSelection[region].height,
        },
      ]));
    assert(Object.values(geometryDeltas).every(delta =>
      Math.abs(delta.top) < .5 && Math.abs(delta.left) < .5 &&
      Math.abs(delta.width) < .5 && Math.abs(delta.height) < .5),
    "selection must not change card geometry: " + JSON.stringify({
      geometryDeltas,
      before: targetBeforeSelection,
      after: targetAfterSelection,
    }));
    assert.equal(targetAfterSelection.poster, targetBeforeSelection.poster,
      "selection must preserve the representative poster");
    assert.equal(targetAfterSelection.videoPoster, targetBeforeSelection.poster,
      "the board video must begin from the same representative poster");
    assert.equal(targetAfterSelection.posterOpacity, "1");
    assert.equal(targetAfterSelection.mediaEngaged, "false");
    assert.equal(targetAfterSelection.borderWidth, targetBeforeSelection.borderWidth,
      "selection emphasis must not participate in card geometry");
    assert.match(targetAfterSelection.boxShadow, /inset/,
      "selection emphasis must remain an inset paint effect");
    await page.keyboard.press("Space");
    await page.waitForFunction(() => {
      const card = document.querySelector(
        '.direct-review-card[data-review-label="EDITOR-003"]');
      return card?.querySelector(".direct-review-media")?.dataset.mediaEngaged === "true"
        && !card.querySelector("video")?.paused;
    });
    assert.equal(await selectionTarget.locator(".direct-review-poster").evaluate(
      poster => getComputedStyle(poster).opacity), "0",
    "the representative poster yields only after an explicit playback action");
    await page.keyboard.press("k");
    await page.keyboard.press("ArrowLeft");
    assert.equal(await selectedLabel(page), "EDITOR-002");

    await page.keyboard.press("t");
    const boardRationale = page.locator(
      '.direct-review-card[data-selected="true"] .direct-review-rationale-input');
    await boardRationale.fill("Operator chose the clean finish");
    await page.keyboard.press("Enter");
    await waitForStatus(page, /rationale (is )?saved/);
    await page.keyboard.press(process.platform === "darwin" ? "Meta+x" : "Control+x");
    assert.equal(await selectedLabel(page), "EDITOR-002",
      "modified system shortcuts must not trigger editorial decisions");
    assert.equal((await queueClip(page, "EDITOR-002")).review, null);
    await page.keyboard.press("p");
    await waitForStatus(page, "marked Keep");
    assert.equal(await selectedLabel(page), "GRID-001");
    assert.equal(await page.locator(".direct-review-progress-label").innerText(),
      "3 of 99 reviewed");
    const kept = await queueClip(page, "EDITOR-002");
    assert.equal(kept.review.decision, "keep");
    assert.equal(kept.review_rationale, "Operator chose the clean finish");

    await page.keyboard.press("z");
    assert.equal(await selectedLabel(page), "GRID-001", "bare Z must remain inert");
    await page.keyboard.press(undoKey);
    await waitForStatus(page, "decision undone");
    assert.equal(await selectedLabel(page), "EDITOR-002");
    assert.equal(await page.locator(".direct-review-progress-label").innerText(),
      "2 of 99 reviewed");
    assert.equal((await queueClip(page, "EDITOR-002")).review, null);

    await page.keyboard.press("h");
    await waitForStatus(page, "marked Highlight");
    assert.equal(await selectedLabel(page), "GRID-001");
    assert.equal((await queueClip(page, "EDITOR-002")).review.decision, "pick");

    const selectedBeforeOrganization = await selectedLabel(page);
    await page.locator(".direct-review-grouping").selectOption("match");
    assert((await page.locator(".direct-review-group-header").count()) >= 2,
      "saved match grouping must remain available and read-only");
    assert.equal(await selectedLabel(page), selectedBeforeOrganization);
    await page.locator(".direct-review-order").selectOption("capture");
    assert.equal(await selectedLabel(page), selectedBeforeOrganization,
      "changing organization must preserve the current clip");
    await page.locator(".direct-review-grouping").selectOption("none");
    await page.locator(".direct-review-order").selectOption("suggested");

    await page.keyboard.press("?");
    const keys = page.getByRole("dialog", { name: "Keyboard reference" });
    await keys.waitFor({ state: "visible" });
    assert.equal(await keys.getByText("Keep and advance", { exact: true }).count(), 1);
    assert.equal(await keys.getByText("Inspect selected clip", { exact: true }).count(), 1);
    assert.equal(await keys.getByText("Undo last decision", { exact: true }).count(), 1);
    assert.equal(await keys.getByText("Set delivery in", { exact: true }).count(), 1);
    assert.equal(await keys.getByText(/match boundary/i).count(), 0);
    await page.keyboard.press("Escape");
    assert.equal(await keys.isHidden(), true);

    const reviewReturnCard = await page.locator(
      '.direct-review-card[data-review-label="GRID-001"]'
    ).elementHandle();
    const reviewReturnPoster = await page.locator(
      '.direct-review-card[data-review-label="GRID-001"] .direct-review-poster'
    ).elementHandle();
    await openInspect(page);
    assert.equal(await page.locator(".direct-review-inspect").evaluate(
      element => element.tagName), "DIV");
    assert.equal(await page.locator(".direct-review-inspect").getAttribute(
      "role"), "region");
    assert.equal(await page.locator(".direct-review-shell").getAttribute(
      "data-workspace"), "inspect");
    assert.equal(await page.locator("header.app-header").isVisible(), true,
      "Inspect must remain inside the persistent application shell");
    assert.equal(await page.locator("#active-event").isVisible(), true,
      "global event scope must remain visible in Inspect");
    assert.equal(await page.locator("#shell-keys-button").isVisible(), true,
      "global contextual Keys must remain visible in Inspect");
    assert.equal(await page.locator(".direct-review-task").isHidden(), true,
      "Inspect replaces the Review task workspace without replacing the app shell");
    assert.equal(await page.locator(".direct-review-board").isHidden(), true);
    assert.equal(await page.locator(".direct-review-nearby-item").count(), 7);
    assert.equal(await page.locator(".direct-review-inspect-frame video")
      .evaluate(video => video.paused), true, "opening Inspect must not autoplay");
    assert.equal(await page.locator(
      ".direct-review-inspect-frame .direct-review-trim-marker").count(), 0,
    "trim affordances belong to the timeline, never over the footage");
    assert.equal(await page.locator(
      ".direct-review-timeline .direct-review-trim-marker").count(), 2);
    const inspectGeometry = await page.evaluate(() => {
      const frame = document.querySelector(".direct-review-inspect-frame")
        .getBoundingClientRect();
      const work = document.querySelector(".direct-review-clip-work")
        .getBoundingClientRect();
      const workspace = document.querySelector(".direct-review-inspect-workspace")
        .getBoundingClientRect();
      const appHeader = document.querySelector("header.app-header").getBoundingClientRect();
      const inspect = document.querySelector(".direct-review-inspect").getBoundingClientRect();
      return {
        frame: { width: frame.width, height: frame.height },
        work: { width: work.width, height: work.height },
        workspace: { width: workspace.width, height: workspace.height },
        appHeaderBottom: appHeader.bottom,
        inspectTop: inspect.top,
      };
    });
    assert(inspectGeometry.frame.width > inspectGeometry.work.width,
      "portrait footage must be the primary Inspect column");
    assert(inspectGeometry.frame.height > 620,
      "1440x900 Inspect should use the height remaining below the app shell");
    assert(inspectGeometry.inspectTop >= inspectGeometry.appHeaderBottom - 1,
      "Inspect must begin below, not cover, the application shell");
    await noHorizontalOverflow(page, "1440x900 Inspect");
    await page.waitForFunction(() =>
      document.querySelector(".direct-review-time")?.textContent
        ?.includes("/ 0:06.00"));
    const timecodeFit = await page.locator(".direct-review-time").evaluate(element => ({
      clientWidth: element.clientWidth,
      scrollWidth: element.scrollWidth,
      text: element.textContent,
    }));
    assert(timecodeFit.scrollWidth <= timecodeFit.clientWidth + .5,
      `Inspect timecode must remain fully visible: ${JSON.stringify(timecodeFit)}`);

    const populated = await page.evaluate(async () => {
      const send = async (path, body) => {
        const response = await fetch(path, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        });
        if (!response.ok) throw new Error(await response.text());
        return response.json();
      };
      await send("/api/review", {
        label: "GRID-001", queue: "reel", decision: "keep",
        rationale: "Generated populated feedback-separation rationale",
        adjusted_start_s: .4, adjusted_end_s: 5.7,
      });
      await send("/api/adjustment", {
        label: "GRID-001", trim_start_s: .4, trim_end_s: 5.7,
        exposure: .35, temperature: 7100, saturation: 1.08, contrast: 1.04,
      });
      return true;
    });
    assert.equal(populated, true);
    const feedbackVideo = page.locator(".direct-review-inspect-frame video");
    await feedbackVideo.evaluate(video => { video.currentTime = 1.75; });
    await page.waitForFunction(video => Math.abs(video.currentTime - 1.75) < .08,
      await feedbackVideo.elementHandle());
    const feedbackEditorialBefore = await editorialSnapshot(page, "GRID-001");
    assert.equal(feedbackEditorialBefore.review.decision, "keep");
    assert.equal(feedbackEditorialBefore.reviewRationale,
      "Generated populated feedback-separation rationale");
    assert.equal(feedbackEditorialBefore.adjustment.exposure, .35);
    assert(feedbackEditorialBefore.currentTime > 1.6);
    await page.locator(".direct-review-order-feedback").click();
    const orderDialog = page.getByRole("dialog", {
      name: "What was wrong with the suggested order?",
    });
    await orderDialog.waitFor({ state: "visible" });
    assert.match(await orderDialog.innerText(), /describes the order only/i);
    await orderDialog.getByLabel("This clip appeared too early").check();
    await orderDialog.locator("textarea").fill("Generated order-feedback case");
    for (const viewport of [
      { width: 800, height: 600 }, { width: 720, height: 450 },
    ])
      await assertDialogContained(page, orderDialog, viewport,
        `${viewport.width}x${viewport.height} order-feedback dialog`);
    await page.setViewportSize({ width: 1440, height: 900 });
    const orderAttempts = [];
    expectedFeedbackFailure = true;
    await page.route("**/api/analysis-feedback/order", async route => {
      orderAttempts.push(route.request().postDataJSON().attempt_id);
      if (orderAttempts.length === 1) return route.fulfill({
        status: 500,
        contentType: "application/json",
        body: JSON.stringify({ error: "generated local order-save failure" }),
      });
      return route.continue();
    });
    await orderDialog.getByRole("button", { name: "Save order feedback" }).click();
    await orderDialog.getByText("Couldn’t save this order feedback.", { exact: true })
      .waitFor();
    assert.equal(await orderDialog.getByLabel(
      "This clip appeared too early").isChecked(), true,
    "failed order save must retain the selected reason");
    assert.equal(await orderDialog.locator("textarea").inputValue(),
      "Generated order-feedback case",
    "failed order save must retain the note");
    let feedbackState = await page.evaluate(async () =>
      (await fetch("/api/analysis-feedback?event=Native%20Editor%20Audit")).json());
    assert.equal(feedbackState.order_feedback_count, 0,
      "failed order save must not add a record");
    expectedFeedbackFailure = false;
    await orderDialog.getByRole("button", { name: "Save order feedback" }).click();
    await orderDialog.getByText("Order feedback saved locally", { exact: true })
      .waitFor();
    assert.equal(orderAttempts.length, 2);
    assert.equal(orderAttempts[0], orderAttempts[1],
      "order-save retry must retain one attempt UUID");
    assert.equal(await orderDialog.getByText(
      "Order feedback saved locally", { exact: true }).evaluate(
        element => document.activeElement === element), true,
    "successful order save must announce and focus its completion");
    await page.unroute("**/api/analysis-feedback/order");
    await orderDialog.getByRole("button", { name: "Done" }).click();
    assert.deepEqual(await editorialSnapshot(page, "GRID-001"),
      feedbackEditorialBefore,
    "order feedback must preserve populated editorial state and playhead");
    feedbackState = await page.evaluate(async () =>
      (await fetch("/api/analysis-feedback?event=Native%20Editor%20Audit")).json());
    assert.equal(feedbackState.order_feedback_count, 1);
    assert.equal(feedbackState.ready_count, 0,
      "order feedback must not enter the correction queue");

    await page.locator(".direct-review-open-correction").click();
    const correctionDialog = page.getByRole("dialog", {
      name: "Report a problem on this exact frame",
    });
    await correctionDialog.waitFor({ state: "visible" });
    await correctionDialog.locator(
      '.direct-review-correction-frame-stage[data-state="ready"]'
    ).waitFor({ timeout: 15000 });
    assert.equal(await correctionDialog.locator(
      ".direct-review-correction-frame-stage").getAttribute("aria-busy"), "false");
    for (const viewport of [
      { width: 800, height: 600 }, { width: 720, height: 450 },
    ])
      await assertDialogContained(page, correctionDialog, viewport,
        `${viewport.width}x${viewport.height} frame-report dialog`);
    await page.setViewportSize({ width: 1440, height: 900 });
    assert.match(await correctionDialog.locator(
      ".direct-review-frame-hash").innerText(), /^sha256:[0-9a-f]{8}…[0-9a-f]{4}$/);
    assert.match(await correctionDialog.locator(
      ".direct-review-analysis-hash").innerText(), /^sha256:[0-9a-f]{8}…[0-9a-f]{4}$/);
    assert.equal(await correctionDialog.locator(
      ".direct-review-correction-format").innerText(),
    "film-room-observation-correction-candidate-v1");
    const personProblem = correctionDialog.getByRole("button", {
      name: "Person was missed",
    });
    await personProblem.click();
    await correctionDialog.locator("textarea").fill("Generated frame-report case");
    const correctionAttempts = [];
    expectedFeedbackFailure = true;
    await page.route("**/api/analysis-feedback/correction", async route => {
      correctionAttempts.push(route.request().postDataJSON().attempt_id);
      if (correctionAttempts.length === 1) return route.fulfill({
        status: 500,
        contentType: "application/json",
        body: JSON.stringify({ error: "generated local save failure" }),
      });
      return route.continue();
    });
    await correctionDialog.getByRole("button", {
      name: "Save on this computer",
    }).click();
    await correctionDialog.getByText("Couldn’t save this frame report.", { exact: true })
      .waitFor();
    assert.equal(await personProblem.getAttribute("aria-pressed"), "true",
      "failed save must retain the selected problem");
    assert.equal(await correctionDialog.locator("textarea").inputValue(),
      "Generated frame-report case",
    "failed save must retain the note");
    feedbackState = await page.evaluate(async () =>
      (await fetch("/api/analysis-feedback?event=Native%20Editor%20Audit")).json());
    assert.equal(feedbackState.ready_count, 0,
      "failed save must not add a correction record");
    expectedFeedbackFailure = false;
    await correctionDialog.getByRole("button", { name: "Try again" }).click();
    await correctionDialog.getByText("Frame report saved locally", { exact: true })
      .waitFor({ timeout: 15000 });
    assert.equal(correctionAttempts.length, 2);
    assert.equal(correctionAttempts[0], correctionAttempts[1],
      "frame-report retry must retain one attempt UUID");
    assert.equal(await correctionDialog.getByText(
      "Frame report saved locally", { exact: true }).evaluate(
        element => document.activeElement === element), true,
    "successful frame report must announce and focus its completion");
    await page.unroute("**/api/analysis-feedback/correction");
    await correctionDialog.getByRole("button", { name: "Done" }).click();
    feedbackState = await page.evaluate(async () =>
      (await fetch("/api/analysis-feedback?event=Native%20Editor%20Audit")).json());
    assert.equal(feedbackState.ready_count, 1);
    assert.equal(feedbackState.total_corrections, 1);
    assert.equal(feedbackState.automatic_transfer, false);
    assert.equal((await queueClip(page, "GRID-001")).review.decision, "keep",
      "analysis feedback must not change the Review decision");
    assert.deepEqual(await editorialSnapshot(page, "GRID-001"),
      feedbackEditorialBefore,
    "frame reports must preserve populated editorial state and playhead");

    await page.locator(".direct-review-open-package").click();
    const packageDialog = page.getByRole("dialog", {
      name: "Review what the package will contain",
    });
    await packageDialog.waitFor({ state: "visible" });
    assert.match(await packageDialog.innerText(), /Creating this package does not share it/i);
    assert.match(await packageDialog.innerText(), /Full video clips/);
    assert.match(await packageDialog.innerText(), /Review decisions or rationale/);
    assert.match(await packageDialog.innerText(), /Validation or locked-test material/);
    const readyCorrection = feedbackState.ready_corrections[0];
    assert.match(await packageDialog.innerText(),
      new RegExp(readyCorrection.frame.sha256));
    assert.match(await packageDialog.innerText(),
      new RegExp(readyCorrection.analysis_identity_sha256));
    assert.match(await packageDialog.innerText(),
      new RegExp(readyCorrection.analysis_identity.engine.version));
    for (const viewport of [
      { width: 800, height: 600 }, { width: 720, height: 450 },
    ])
      await assertDialogContained(page, packageDialog, viewport,
        `${viewport.width}x${viewport.height} package dialog`);
    await page.setViewportSize({ width: 1440, height: 900 });
    const packageRequests = [];
    expectedFeedbackFailure = true;
    await page.route("**/api/analysis-feedback/package", async route => {
      packageRequests.push(route.request().postDataJSON().request_id);
      if (packageRequests.length === 1) return route.fulfill({
        status: 500,
        contentType: "application/json",
        body: JSON.stringify({ error: "generated local package failure" }),
      });
      return route.continue();
    });
    await packageDialog.getByRole("button", { name: "Create local package" }).click();
    await packageDialog.getByText("Couldn’t create the local package.", { exact: true })
      .waitFor();
    feedbackState = await page.evaluate(async () =>
      (await fetch("/api/analysis-feedback?event=Native%20Editor%20Audit")).json());
    assert.equal(feedbackState.ready_count, 1,
      "failed package creation must leave the correction ready");
    assert.equal(feedbackState.total_corrections, 1,
      "failed package creation must leave saved history unchanged");
    expectedFeedbackFailure = false;
    await packageDialog.getByRole("button", { name: "Create local package" }).click();
    await packageDialog.getByText("Package created in Finished work", { exact: true })
      .waitFor();
    assert.equal(packageRequests.length, 2);
    assert.equal(packageRequests[0], packageRequests[1],
      "package retry must retain one request UUID");
    assert.equal(await packageDialog.getByText(
      "Package created in Finished work", { exact: true }).evaluate(
        element => document.activeElement === element), true,
    "successful package creation must announce and focus its completion");
    await page.unroute("**/api/analysis-feedback/package");
    const packagePath = await packageDialog.locator(
      ".direct-review-package-path").innerText();
    assert.equal(fs.existsSync(packagePath), true,
      "explicit package action must create the named local ZIP");
    await packageDialog.getByRole("button", { name: "Done" }).click();
    feedbackState = await page.evaluate(async () =>
      (await fetch("/api/analysis-feedback?event=Native%20Editor%20Audit")).json());
    assert.equal(feedbackState.ready_count, 0);
    assert.equal(feedbackState.total_corrections, 1,
      "packaging must retain saved correction history");
    assert.equal(feedbackState.order_feedback_count, 1);
    assert.deepEqual(await editorialSnapshot(page, "GRID-001"),
      feedbackEditorialBefore,
    "order feedback, frame reports, and packaging must preserve Review, rationale, " +
      "trim, color, selection, position, and playhead");

    const nearbyCurrent = await page.locator(
      '.direct-review-nearby-item[data-nearby-label="GRID-001"]'
    ).elementHandle();
    const inspectBeforeMove = await inspectLayout(page);
    await page.keyboard.press("ArrowDown");
    await page.waitForTimeout(250);
    assert.notEqual(await inspectSelectedLabel(page), "GRID-001");
    const inspectAfterMove = await inspectLayout(page);
    assertStableInspect(inspectBeforeMove, inspectAfterMove);
    assert.equal(await nearbyCurrent.evaluate(node =>
      node.isConnected &&
      node === document.querySelector(
        '.direct-review-nearby-item[data-nearby-label="GRID-001"]'
      )), true,
    "moving in Inspect must preserve overlapping Nearby nodes");
    await page.keyboard.press("ArrowUp");
    assert.equal(await inspectSelectedLabel(page), "GRID-001");
    assertStableInspect(inspectBeforeMove, await inspectLayout(page));

    await page.locator("#shell-keys-button").click();
    await keys.waitFor({ state: "visible" });
    assert.equal(await keys.getByText("Toggle the full screen viewer",
      { exact: true }).count(), 1);
    await page.keyboard.press("Escape");
    assert.equal(await page.locator(".direct-review-inspect-frame").evaluate(
      element => document.activeElement === element), true,
    "closing global Keys while Inspect is open must return focus to the viewer");

    const fullscreenSupported = await page.evaluate(() =>
      document.fullscreenEnabled &&
      Boolean(document.querySelector(".direct-review-media-column")?.requestFullscreen));
    if (fullscreenSupported) {
      await page.locator(".direct-review-viewer-fullscreen").click();
      await page.waitForFunction(() =>
        document.fullscreenElement?.classList.contains("direct-review-media-column"));
      await page.waitForFunction(() =>
        document.querySelector(".direct-review-viewer-fullscreen")
          ?.getAttribute("aria-pressed") === "true");
      assert.equal(await page.locator(".direct-review-viewer-fullscreen")
        .getAttribute("aria-pressed"), "true");
      await page.keyboard.press("f");
      await page.waitForFunction(() => !document.fullscreenElement);
      assert.equal(await page.locator(".direct-review-shell").getAttribute(
        "data-workspace"), "inspect",
      "leaving full screen must return to Inspect, not Review");
    }

    const inspectVideo = page.locator(".direct-review-inspect-frame video");
    const videoHandle = await inspectVideo.elementHandle();
    await inspectVideo.evaluate(video => {
      video.pause();
      video.currentTime = video.duration;
    });
    await page.keyboard.press("Space");
    await page.waitForFunction(video =>
      !video.paused && video.currentTime < 1 && video.playbackRate === 1,
    videoHandle);
    await page.keyboard.press("k");
    assert.deepEqual(await inspectVideo.evaluate(video => ({
      paused: video.paused, rate: video.playbackRate,
    })), { paused: true, rate: 1 });

    await inspectVideo.evaluate(video => {
      video.pause();
      video.currentTime = Math.min(4, video.duration - .5);
    });
    const reverseStart = await inspectVideo.evaluate(video => video.currentTime);
    await page.keyboard.press("j");
    await page.waitForFunction(video => video.currentTime < 3.9, videoHandle);
    const reverseOne = await inspectVideo.evaluate(video => video.currentTime);
    assert(reverseOne < reverseStart - .05, "J must continuously shuttle backward");
    await page.keyboard.press("j");
    await page.waitForTimeout(350);
    const reverseTwo = await inspectVideo.evaluate(video => video.currentTime);
    assert(reverseTwo < reverseOne - .08, "repeated J must accelerate reverse shuttle");
    await page.keyboard.press("k");
    const stoppedAt = await inspectVideo.evaluate(video => video.currentTime);
    await page.waitForTimeout(150);
    assert(Math.abs(
      (await inspectVideo.evaluate(video => video.currentTime)) - stoppedAt
    ) < .05, "K must stop reverse shuttle");
    await page.keyboard.press("l");
    await page.waitForFunction(video =>
      !video.paused && video.playbackRate === 1, videoHandle);
    await page.keyboard.press("l");
    await page.waitForFunction(video => video.playbackRate === 2, videoHandle);
    await page.keyboard.press("k");

    await inspectVideo.evaluate(video => { video.currentTime = .5; });
    await page.keyboard.press("i");
    await inspectVideo.evaluate(video => { video.currentTime = 5.5; });
    await page.keyboard.press("o");
    assert.equal(await page.locator(".direct-review-timeline")
      .getAttribute("data-trimmed"), "true");
    for (const marker of [".direct-review-trim-in", ".direct-review-trim-out"])
      assert.equal(await page.locator(marker).evaluate(element =>
        getComputedStyle(element).display), "block");

    const layoutBeforeAdjustOpen = await inspectLayout(page);
    await page.locator(".direct-review-adjust-toggle").click();
    assert.equal(await page.locator(".direct-review-adjust-panel").isVisible(), true);
    const layoutAfterAdjustOpen = await inspectLayout(page);
    assert.equal(layoutAfterAdjustOpen.clipWorkScrollTop,
      layoutBeforeAdjustOpen.clipWorkScrollTop,
    "opening Trim & Color must preserve the operator's Clip Work context");
    for (const region of ["shell", "workspace", "media", "frame"])
      for (const property of ["top", "left", "width", "height"])
        assert(Math.abs(layoutAfterAdjustOpen[region][property] -
          layoutBeforeAdjustOpen[region][property]) < .5,
        `opening Trim & Color changed ${region}.${property}`);
    assert.match(await page.locator(".direct-review-boundary-note").innerText(),
      /Source footage is unchanged/);
    await page.locator('[data-adjust="exposure"]').fill("0.4");
    await page.locator('[data-adjust="temperature"]').fill("7200");
    const preview = await page.evaluate(() => {
      const video = document.querySelector(".direct-review-inspect-frame video");
      const tint = document.querySelector(".direct-review-preview-tint");
      return {
        filter: video.style.filter,
        tintBackground: tint.style.background,
        tintOpacity: +tint.style.opacity,
      };
    });
    assert.doesNotMatch(preview.filter, /sepia|hue-rotate/);
    assert.equal(preview.tintBackground, "var(--tint-warm)");
    assert(preview.tintOpacity > 0 && preview.tintOpacity <= .2);
    await page.locator(".direct-review-save-adjustment").click();
    await page.locator(".direct-review-adjust-status")
      .filter({ hasText: "Saved for" }).waitFor();
    const saved = (await queueClip(page, "GRID-001")).adjustment;
    assert(Math.abs(saved.trim_start_s - .5) < .08);
    assert(Math.abs(saved.trim_end_s - 5.5) < .08);
    assert.equal(saved.exposure, .4);
    assert.equal(saved.temperature, 7200);

    await page.keyboard.press("Escape");
    assert.equal(await page.locator(".direct-review-inspect").isHidden(), true);
    assert.equal(await page.locator(".direct-review-shell").getAttribute(
      "data-workspace"), "review");
    assert.equal(await page.locator("header.app-header").isVisible(), true);
    assert.equal(await selectedLabel(page), "GRID-001");
    assert.equal(await page.locator(
      '.direct-review-card[data-selected="true"] .direct-review-media-select'
    ).evaluate(element => document.activeElement === element), true,
    "Escape must return focus to the same Review card");
    assert.equal(await reviewReturnCard.evaluate(node =>
      node.isConnected &&
      node === document.querySelector(
        '.direct-review-card[data-review-label="GRID-001"]'
      )), true,
    "Escape from Inspect must preserve the mounted Review card");
    assert.equal(await reviewReturnPoster.evaluate(node =>
      node.isConnected &&
      node === document.querySelector(
        '.direct-review-card[data-review-label="GRID-001"] .direct-review-poster'
      )), true,
    "Escape from Inspect must preserve the Review poster and representative frame");

    await page.keyboard.press("u");
    await waitForStatus(page, "returned to Undecided");
    assert.equal((await queueClip(page, "GRID-001")).review, null);
    await page.keyboard.press(undoKey);
    await waitForStatus(page, "decision undone");
    assert.equal(await selectedLabel(page), "GRID-001");

    expectedReviewFailure = true;
    await page.route("**/api/review", route => route.fulfill({
      status: 500,
      contentType: "application/json",
      body: JSON.stringify({ error: "synthetic save failure" }),
    }));
    const failedLabel = await selectedLabel(page);
    await page.keyboard.press("x");
    await waitForStatus(page, "selection stayed here for retry");
    assert.equal(await selectedLabel(page), failedLabel);
    assert.notEqual((await queueClip(page, failedLabel)).review?.decision, "reject");
    assert.equal(await page.locator(
      `.direct-review-card[data-selected="true"] [data-review-decision="reject"]`
    ).getAttribute("data-retry"), "true");
    await page.unroute("**/api/review");
    expectedReviewFailure = false;

    for (const viewport of [
      { width: 800, height: 600, label: "800x600" },
      { width: 720, height: 450, label: "200-percent effective" },
    ]) {
      await page.setViewportSize(viewport);
      await noHorizontalOverflow(page, `${viewport.label} Review`);
      assert.equal(await page.locator(".direct-review-card[data-selected=true]")
        .isVisible(), true);
      await openInspect(page);
      assert.equal(await page.locator(".direct-review-inspect-frame").isVisible(), true);
      assert.equal(await page.locator("header.app-header").isVisible(), true,
        `${viewport.label} Inspect must retain the application shell`);
      assert.equal(await page.locator("#active-event").isVisible(), true);
      await noHorizontalOverflow(page, `${viewport.label} Inspect`);
      const workspaceOverflow = await page.locator(".direct-review-inspect-workspace")
        .evaluate(element => ({
          clientHeight: element.clientHeight,
          scrollHeight: element.scrollHeight,
          overflowY: getComputedStyle(element).overflowY,
        }));
      assert(workspaceOverflow.scrollHeight >= workspaceOverflow.clientHeight);
      const compactGeometry = await page.evaluate(() => {
        const rect = selector =>
          document.querySelector(selector).getBoundingClientRect();
        const workspace = rect(".direct-review-inspect-workspace");
        const frame = rect(".direct-review-inspect-frame");
        const timeline = rect(".direct-review-timeline");
        const time = rect(".direct-review-time");
        const transport = rect(".direct-review-inspect-transport");
        return {
          workspaceBottom: workspace.bottom,
          frameWidth: frame.width,
          timelineBottom: timeline.bottom,
          timeBottom: time.bottom,
          transportBottom: transport.bottom,
        };
      });
      assert(compactGeometry.frameWidth >= 120,
        `${viewport.label} Inspect must retain a usable media viewport`);
      for (const region of ["timelineBottom", "timeBottom", "transportBottom"])
        assert(compactGeometry[region] <= compactGeometry.workspaceBottom + .5,
          `${viewport.label} Inspect must keep ${region} visible without scrolling: ` +
            JSON.stringify(compactGeometry));
      if (viewport.width === 720) {
        await page.locator(".direct-review-open-correction").click();
        const compactDialog = page.getByRole("dialog", {
          name: "Report a problem on this exact frame",
        });
        await compactDialog.waitFor({ state: "visible" });
        await compactDialog.locator(
          '.direct-review-correction-frame-stage[data-state="ready"]'
        ).waitFor({ timeout: 15000 });
        const feedbackGeometry = await compactDialog.evaluate(dialog => {
          const bounds = dialog.getBoundingClientRect();
          const shell = dialog.querySelector(
            ".direct-review-feedback-dialog-shell").getBoundingClientRect();
          const footer = dialog.querySelector("footer").getBoundingClientRect();
          return {
            left: bounds.left, right: bounds.right,
            top: bounds.top, bottom: bounds.bottom,
            shellScrollWidth: dialog.querySelector(
              ".direct-review-feedback-dialog-shell").scrollWidth,
            shellWidth: shell.width,
            footerTop: footer.top, footerBottom: footer.bottom,
          };
        });
        assert(feedbackGeometry.left >= 0 && feedbackGeometry.right <= 720,
          "compact frame-report dialog must remain horizontally contained");
        assert(feedbackGeometry.top >= 0 && feedbackGeometry.bottom <= 450,
          "compact frame-report dialog must remain vertically contained");
        assert(feedbackGeometry.shellScrollWidth <= feedbackGeometry.shellWidth + .5,
          "compact frame-report dialog must not overflow horizontally");
        assert(feedbackGeometry.footerTop < feedbackGeometry.footerBottom &&
          feedbackGeometry.footerBottom <= 450,
        "compact frame-report save and cancel actions must remain visible");
        await compactDialog.getByRole("button", { name: "Close frame report" }).click();
      }
      await page.keyboard.press("Escape");
    }

    await page.setViewportSize({ width: 1440, height: 900 });
    await page.route("**/OTHER-001.mp4", route => route.fulfill({ status: 404 }));
    await page.route("**/OTHER-001.jpg", route => route.fulfill({ status: 404 }));
    await page.locator("#active-event").selectOption("Second Event");
    await page.locator(".direct-review-shell").waitFor({ state: "visible" });
    assert.equal(await page.locator("#active-event").inputValue(),
      "Second Event");
    assert.equal(await page.locator(".direct-review-card").count(), 1);
    assert.equal(await selectedLabel(page), "OTHER-001");
    assert.equal(await page.locator(".direct-review-progress-label").innerText(),
      "0 of 1 reviewed");
    assert.equal(await page.locator(
      '.direct-review-card[data-selected="true"] .direct-review-media-select'
    ).evaluate(element => document.activeElement === element), true,
    "choosing an event must hand keyboard focus to its first review clip");
    await expectNamedMissingMedia(page, "OTHER-001");
    assert.equal(await page.locator(
      '.direct-review-card[data-selected="true"] .direct-review-card-actions button'
    ).count(), 3, "missing media must not remove operator decisions");
    await page.keyboard.press("p");
    await waitForStatus(page, "all clips are decided");
    assert.equal(await page.locator(".direct-review-progress-label").innerText(),
      "1 of 1 reviewed");
    assert.equal((await queueClip(page, "OTHER-001")).review.decision, "keep");
    await noHorizontalOverflow(page, "event switch");

    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
  console.log("Desktop Review v2 browser contract: PASS");
})().catch(error => {
  console.error(error.stack || error);
  process.exit(1);
});
