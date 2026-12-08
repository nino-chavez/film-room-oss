import { expect, test } from "@playwright/test";

const prototypeUrl = "/prototype/desktop-review-direct-grid/";

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    window.__prototypeRuntimeErrors = [];
    window.addEventListener("error", (event) => {
      window.__prototypeRuntimeErrors.push(event.error?.stack || event.message);
    });
    window.addEventListener("unhandledrejection", (event) => {
      window.__prototypeRuntimeErrors.push(String(event.reason));
    });
  });
});

test.afterEach(async ({ page }) => {
  if (page.isClosed()) return;
  const runtimeErrors = await page.evaluate(() => window.__prototypeRuntimeErrors || []);
  expect(runtimeErrors).toEqual([]);
});

async function expectHorizontallyContained(page) {
  const dimensions = await page.evaluate(() => ({
    viewport: document.documentElement.clientWidth,
    document: document.documentElement.scrollWidth,
    body: document.body.scrollWidth,
  }));
  expect(dimensions.document).toBeLessThanOrEqual(dimensions.viewport);
  expect(dimensions.body).toBeLessThanOrEqual(dimensions.viewport);
}

for (const viewport of [
  { name: "desktop", width: 1440, height: 900, minimumCardWidth: 248 },
  { name: "minimum", width: 800, height: 600, minimumCardWidth: 248 },
  { name: "200-percent-effective", width: 720, height: 450, minimumCardWidth: 230 },
]) {
  test(`${viewport.name} keeps portrait review footage at judgment scale`, async ({ page }) => {
    await page.setViewportSize({ width: viewport.width, height: viewport.height });
    await page.goto(prototypeUrl);

    const grid = page.getByRole("grid", { name: "Direct review clips in suggested order" });
    await expect(grid).toBeVisible();
    await expect(page.getByText(/Play and decide here/)).toBeVisible();
    await expect(page.locator(".task-keys .key-decision")).toHaveCount(3);
    await expect(page.locator(".task-keys .key-decision").first()).toBeVisible();
    await expect(page.getByRole("button", { name: "Inspect C2351 details" })).toBeVisible();
    await expect(
      page.getByRole("textbox", { name: "Operator rationale for C2351" }),
    ).toBeVisible();
    await expectHorizontallyContained(page);

    const layout = await page.evaluate(() => {
      const cards = [...document.querySelectorAll(".clip-card")];
      const card = cards[0].getBoundingClientRect();
      const media = cards[0].querySelector(".clip-media").getBoundingClientRect();
      const image = cards[1].querySelector("img");
      const columns = new Set(
        cards.slice(0, 8).map((item) => Math.round(item.getBoundingClientRect().left)),
      ).size;
      return {
        cardWidth: card.width,
        mediaRatio: media.height / media.width,
        objectFit: getComputedStyle(image).objectFit,
        columns,
      };
    });

    expect(layout.cardWidth).toBeGreaterThanOrEqual(viewport.minimumCardWidth - 2);
    expect(layout.mediaRatio).toBeGreaterThan(1.7);
    expect(layout.objectFit).toBe("contain");
    expect(layout.columns).toBeGreaterThanOrEqual(viewport.width >= 800 ? 3 : 2);

    await page.keyboard.press("Enter");
    await expect(page.getByRole("dialog", { name: "C2351" })).toBeVisible();
    await expect(page.getByRole("complementary", { name: "Clip work" })).toBeVisible();
    const inspectContainment = await page.evaluate(() => {
      const media = document.querySelector(".inspect-media-column").getBoundingClientRect();
      const frame = document.querySelector(".inspect-video-frame").getBoundingClientRect();
      return {
        frameRatio: frame.height / frame.width,
        frameWidth: frame.width,
        mediaBottom: media.bottom,
        viewportHeight: innerHeight,
      };
    });
    expect(inspectContainment.frameRatio).toBeGreaterThan(1.7);
    expect(inspectContainment.frameWidth).toBeGreaterThanOrEqual(
      viewport.name === "200-percent-effective" ? 173 : 248,
    );
    expect(inspectContainment.mediaBottom).toBeLessThanOrEqual(
      inspectContainment.viewportHeight + 1,
    );
    await expectHorizontallyContained(page);
  });
}

test("the complete review loop works in the grid without a pointer", async ({ page }) => {
  await page.goto(prototypeUrl);
  await expect(page.locator("#selected-clip")).toHaveText("C2351");
  await expect(page.locator("#progress-label")).toHaveText("53 of 138 reviewed");

  await page.keyboard.press(" ");
  await expect(page.locator("#status-message")).toContainText("C2351");
  await page.keyboard.press("k");

  await page.keyboard.press("p");
  await expect(page.locator("#progress-label")).toHaveText("54 of 138 reviewed");
  await expect(page.locator("#selected-clip")).toHaveText("C2386");
  await expect(page.locator("#status-message")).toContainText("C2351 marked Keep");

  await page.keyboard.press("ControlOrMeta+z");
  await expect(page.locator("#progress-label")).toHaveText("53 of 138 reviewed");
  await expect(page.locator("#selected-clip")).toHaveText("C2351");
  await expect(page.locator(".clip-card[data-selected='true'] .clip-result")).toHaveText(
    "Undecided",
  );

  await page.keyboard.press("ArrowRight");
  await expect(page.locator("#selected-clip")).toHaveText("C2381");
  await page.keyboard.press("u");
  await expect(page.locator(".clip-card[data-selected='true'] .clip-result")).toHaveText(
    "Undecided",
  );
  await page.keyboard.press("n");
  await expect(page.locator("#selected-clip")).toHaveText("C2386");
});

test("operator rationale is editable in Grid, mirrored in Inspect, and does not block decisions", async ({
  page,
}) => {
  await page.goto(prototypeUrl);
  await page.keyboard.press("t");
  const gridRationale = page.getByRole("textbox", {
    name: "Operator rationale for C2351",
  });
  await expect(gridRationale).toBeFocused();
  await gridRationale.fill("Clear finish with a useful reaction");
  await page.keyboard.press("Enter");
  await expect(page.locator("#status-message")).toContainText("rationale saved");

  await page.getByRole("button", { name: "Inspect C2351 details" }).click();
  const inspectRationale = page.getByRole("textbox", {
    name: "Operator rationale for the current clip",
  });
  await expect(inspectRationale).toHaveValue("Clear finish with a useful reaction");
  await inspectRationale.fill("Clear finish and clean reaction");
  await page.keyboard.press("Enter");

  await page.getByText("Why this clip is here").click();
  await expect(page.locator("#ordering-explanation")).toContainText(
    "analysis found a complete motion window",
  );
  await expect(page.getByText(/not an editorial verdict or your rationale/)).toBeVisible();

  await page.getByRole("button", { name: /Review/ }).click();
  await expect(gridRationale).toHaveValue("Clear finish and clean reaction");
  await page.keyboard.press("h");
  await expect(page.locator("#selected-clip")).toHaveText("C2386");
  await expect(page.locator(".clip-card").first().locator(".clip-rationale-summary")).toHaveText(
    "Clear finish and clean reaction",
  );
});

test("Inspect is optional, portrait-first, and returns to the same grid selection", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(prototypeUrl);
  await page.keyboard.press("ArrowRight");
  await expect(page.locator("#selected-clip")).toHaveText("C2381");
  await page.keyboard.press("Enter");

  await expect(page.getByRole("dialog", { name: "C2381" })).toBeVisible();
  const layout = await page.evaluate(() => {
    const workspace = document.querySelector(".inspect-workspace").getBoundingClientRect();
    const nearby = document.querySelector(".nearby-panel").getBoundingClientRect();
    const frame = document.querySelector(".inspect-video-frame").getBoundingClientRect();
    const actions = document.querySelector(".inspect-actions").getBoundingClientRect();
    const nearbyColumns = new Set(
      [...document.querySelectorAll(".nearby-item")].map((item) =>
        Math.round(item.getBoundingClientRect().left),
      ),
    ).size;
    return {
      workspaceWidth: workspace.width,
      nearbyWidth: nearby.width,
      frameWidth: frame.width,
      frameHeight: frame.height,
      actionsWidth: actions.width,
      nearbyColumns,
      mediaObjectFit: getComputedStyle(document.querySelector("#inspect-video")).objectFit,
    };
  });

  expect(layout.frameHeight / layout.frameWidth).toBeGreaterThan(1.7);
  expect(layout.frameHeight).toBeGreaterThan(700);
  expect(layout.frameWidth).toBeLessThan(layout.workspaceWidth * 0.45);
  expect(layout.frameWidth).toBeGreaterThan(layout.actionsWidth);
  expect(layout.frameWidth).toBeGreaterThan(layout.nearbyWidth);
  expect(layout.actionsWidth).toBeGreaterThanOrEqual(320);
  expect(layout.actionsWidth).toBeLessThanOrEqual(361);
  expect(layout.nearbyWidth).toBeLessThanOrEqual(221);
  expect(layout.nearbyColumns).toBe(1);
  expect(layout.mediaObjectFit).toBe("contain");

  await page.getByRole("button", { name: /Trim & Color/ }).click();
  await expect(page.getByRole("region", { name: "Trim and color" })).toBeVisible();
  await expect(page.getByText(/Source footage is unchanged/)).toBeVisible();
  await page.keyboard.press("i");
  await expect(page.locator("#status-message")).toContainText("delivery in set");
  await expect(page.locator(".inspect-video-frame .trim-marker")).toHaveCount(0);
  await expect(page.locator("#inspect-timeline")).toHaveAttribute("data-trimmed", "true");
  await expect(page.locator("#inspect-timeline .trim-marker-in")).toBeVisible();

  await page.locator("#inspect-scrubber").fill("70");
  await page.getByRole("button", { name: /Set out/ }).click();
  await expect(page.locator("#inspect-timeline .trim-marker-out")).toBeVisible();
  const timelineTrim = await page.evaluate(() => {
    const track = document.querySelector(".timeline-track").getBoundingClientRect();
    const inMarker = document.querySelector(".trim-marker-in").getBoundingClientRect();
    const outMarker = document.querySelector(".trim-marker-out").getBoundingClientRect();
    const range = document.querySelector(".timeline-trim-range").getBoundingClientRect();
    return {
      inPosition: inMarker.left - track.left,
      outPosition: outMarker.left - track.left,
      trackWidth: track.width,
      rangeWidth: range.width,
    };
  });
  expect(timelineTrim.inPosition).toBeLessThanOrEqual(2);
  expect(timelineTrim.outPosition).toBeGreaterThan(timelineTrim.trackWidth * 0.5);
  expect(timelineTrim.rangeWidth).toBeGreaterThan(timelineTrim.trackWidth * 0.5);
  await page.locator("#color-preset").selectOption("field");

  await page.locator("#close-inspect").focus();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog", { name: "C2381" })).toBeHidden();
  await expect(page.locator("#selected-clip")).toHaveText("C2381");
  await expect(page.locator(".clip-card[data-selected='true']")).toHaveAttribute(
    "data-index",
    "1",
  );
  await expect(
    page.locator(".clip-card[data-selected='true'] .clip-adjustment-state"),
  ).toContainText("Trimmed");
  await expect(
    page.locator(".clip-card[data-selected='true'] .clip-adjustment-state"),
  ).toContainText("Warm field");
});

test("order and grouping reorganize one Review board without losing the clip", async ({
  page,
}) => {
  await page.setViewportSize({ width: 800, height: 600 });
  await page.goto(prototypeUrl);
  await expect(page.locator("#selected-clip")).toHaveText("C2351");

  await page.locator("#order-select").selectOption("capture");
  await expect(page.locator("#selected-clip")).toHaveText("C2351");
  await expect(page.locator(".clip-card").first()).toHaveAttribute("data-index", "6");
  await expect(page.locator(".clip-card").first().locator(".clip-identity strong")).toHaveText(
    "C2261",
  );
  await expect(page.locator(".clip-card").first().locator(".clip-order")).toHaveText("C01");

  await page.keyboard.press("ArrowRight");
  await expect(page.locator("#selected-clip")).toHaveText("C2352");

  await page.locator("#group-select").selectOption("capture");
  await expect(page.locator("#selected-clip")).toHaveText("C2352");
  await expect(page.locator(".clip-group-header")).toHaveCount(4);
  await expect(
    page.locator('.clip-group[data-current="true"] .clip-group-header strong'),
  ).toHaveText("Capture block 3");
  await expect(page.locator("#board-order-description")).toContainText(
    "Capture blocks · Capture within each",
  );
  await expectHorizontallyContained(page);
});

test("match marks provide bounded grouping and Inspect stays open across clips", async ({
  page,
}) => {
  await page.goto(prototypeUrl);
  await page.locator("#group-select").selectOption("match");
  await expect(page.locator(".clip-group-header strong")).toHaveText([
    "Match 1",
    "Match 2",
    "Match 3",
  ]);
  await expect(
    page.locator('.clip-group[data-current="true"] .clip-group-header strong'),
  ).toHaveText("Match 2");

  await page.keyboard.press("Enter");
  await expect(page.getByRole("dialog", { name: "C2351" })).toBeVisible();
  await expect(page.locator("#inspect-group-context")).toHaveText(
    "Match 2 · Suggested within group",
  );
  await expect(page.locator("#group-context-summary")).toHaveText(
    "Capture block 3 · Match 2",
  );

  await page.getByText("Group context").click();
  await page
    .getByRole("combobox", { name: "Match assignment from this clip forward" })
    .selectOption("add");
  await expect(page.locator(".clip-group-header strong")).toHaveText([
    "Match 1",
    "Match 2",
    "Match 3",
    "Match 4",
  ]);
  await expect(page.locator("#group-context-summary")).toHaveText(
    "Capture block 3 · Match 3",
  );

  await page.getByRole("button", { name: "Next clip" }).click();
  await expect(page.getByRole("dialog", { name: "C2352" })).toBeVisible();
  await expect(page.locator("#inspect-dialog")).toHaveJSProperty("open", true);
  await page.getByRole("button", { name: "Previous clip" }).click();
  await expect(page.getByRole("dialog", { name: "C2351" })).toBeVisible();

  await page.keyboard.press("ArrowDown");
  await expect(page.getByRole("dialog", { name: "C2352" })).toBeVisible();
  await page.keyboard.press("p");
  await expect(page.getByRole("dialog", { name: "C2386" })).toBeVisible();
  await expect(page.locator("#status-message")).toContainText("Moving to the next undecided");

  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog", { name: "C2386" })).toBeHidden();
  await expect(page.locator("#selected-clip")).toHaveText("C2386");
  const returnedLocation = await page.evaluate(() => {
    const board = document.querySelector("#review-board").getBoundingClientRect();
    const card = document
      .querySelector('.clip-card[data-selected="true"]')
      .getBoundingClientRect();
    return {
      cardTop: card.top,
      cardBottom: card.bottom,
      boardTop: board.top,
      boardBottom: board.bottom,
    };
  });
  expect(returnedLocation.cardTop).toBeGreaterThanOrEqual(returnedLocation.boardTop - 1);
  expect(returnedLocation.cardTop).toBeLessThan(returnedLocation.boardBottom);
});

test("wide Inspect keeps selected media primary and bounds supporting context", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(prototypeUrl);
  await page.keyboard.press("Enter");
  await page.getByRole("button", { name: /Trim & Color/ }).click();

  const measureLayout = () => page.evaluate(() => {
    const workspace = document.querySelector(".inspect-workspace").getBoundingClientRect();
    const nearby = document.querySelector(".nearby-panel").getBoundingClientRect();
    const media = document.querySelector(".inspect-media-column").getBoundingClientRect();
    const frame = document.querySelector(".inspect-video-frame").getBoundingClientRect();
    const actions = document.querySelector(".inspect-actions").getBoundingClientRect();
    const exposure = document.querySelector("#exposure").getBoundingClientRect();
    const nearbyItems = [...document.querySelectorAll(".nearby-item")];
    const nearbyColumns = new Set(
      nearbyItems.map((item) => Math.round(item.getBoundingClientRect().left)),
    ).size;
    return {
      workspaceWidth: workspace.width,
      workspaceHeight: workspace.height,
      nearbyWidth: nearby.width,
      nearbyHeight: nearby.height,
      mediaWidth: media.width,
      frameHeight: frame.height,
      actionsWidth: actions.width,
      actionsHeight: actions.height,
      exposureWidth: exposure.width,
      nearbyCount: nearbyItems.length,
      nearbyColumns,
    };
  });

  const desktop = await measureLayout();
  await page.setViewportSize({ width: 1920, height: 1200 });
  const tallWide = await measureLayout();

  expect(tallWide.workspaceWidth).toBeLessThanOrEqual(1325);
  expect(tallWide.nearbyWidth).toBeLessThanOrEqual(221);
  expect(tallWide.mediaWidth).toBeGreaterThan(tallWide.actionsWidth);
  expect(tallWide.mediaWidth).toBeGreaterThan(tallWide.nearbyWidth);
  expect(tallWide.mediaWidth).toBeGreaterThan(500);
  expect(tallWide.mediaWidth).toBeLessThanOrEqual(721);
  expect(tallWide.frameHeight).toBeGreaterThan(1000);
  expect(tallWide.actionsWidth).toBeLessThanOrEqual(361);
  expect(tallWide.exposureWidth).toBeLessThan(340);
  expect(tallWide.nearbyCount).toBe(7);
  expect(tallWide.nearbyColumns).toBe(1);
  expect(tallWide.nearbyHeight).toBeLessThanOrEqual(tallWide.workspaceHeight);
  expect(tallWide.actionsHeight).toBeLessThanOrEqual(tallWide.workspaceHeight);
  expect(tallWide.workspaceWidth).toBeGreaterThan(desktop.workspaceWidth + 150);
  expect(tallWide.mediaWidth).toBeGreaterThan(desktop.mediaWidth + 150);
  expect(Math.abs(tallWide.nearbyWidth - desktop.nearbyWidth)).toBeLessThan(2);
  expect(Math.abs(tallWide.actionsWidth - desktop.actionsWidth)).toBeLessThan(2);
  await expectHorizontallyContained(page);
});

test("direct pointer decisions stay on cards and advance", async ({ page }) => {
  await page.goto(prototypeUrl);
  const firstCard = page.locator(".clip-card").first();
  await firstCard.getByRole("button", { name: "Keep" }).click();
  await expect(page.locator("#selected-clip")).toHaveText("C2386");
  await expect(firstCard.locator(".clip-result")).toHaveText("Keep");
});

test("event change updates current event, progress, and footage", async ({ page }) => {
  await page.goto(prototypeUrl);
  await page.locator("#event-select").selectOption("event03");
  await expect(page.locator("#progress-label")).toHaveText("74 of 232 reviewed");
  await expect(page.locator("#selected-clip")).toHaveText("C6628");
  await expect(page.locator(".clip-card").first().locator("img")).toHaveCount(0);
  await expect(page.locator(".clip-card").nth(1).locator("img")).toHaveAttribute(
    "src",
    /event-03/,
  );
});
