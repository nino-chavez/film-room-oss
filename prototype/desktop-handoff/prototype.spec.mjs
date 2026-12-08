import { expect, test } from "@playwright/test";

const prototypePath = "/prototype/desktop-handoff/";

let runtimeErrors;

test.beforeEach(async ({ page }) => {
  runtimeErrors = [];
  page.on("pageerror", (error) => runtimeErrors.push(error.message));
  page.on("console", (message) => {
    if (message.type() === "error") runtimeErrors.push(message.text());
  });
});

test.afterEach(async () => {
  expect(runtimeErrors, "prototype emitted runtime errors").toEqual([]);
});

async function openPrototype(page, query = "") {
  await page.goto(`${prototypePath}${query}`);
  await expect(
    page.getByRole("heading", { name: "Prepare work for an editor" }),
  ).toBeVisible();
}

test("orients the operator around one explicit editor package", async ({ page }) => {
  await openPrototype(page);

  await expect(page.getByLabel("Current event", { exact: true })).toHaveValue("jpo");
  await expect(page.getByText("138 of 138 reviewed")).toBeVisible();
  await expect(page.locator(".target-choice")).toHaveCount(2);
  await expect(page.locator('[data-target="local"]')).toHaveAttribute(
    "aria-current",
    "true",
  );
  await expect(
    page.getByRole("heading", { name: "Local editor package" }),
  ).toBeVisible();
  await expect(page.locator("#state-banner")).toContainText(
    "Opening Handoff performed no build, copy, export, or repair",
  );
  await expect(
    page.getByRole("button", { name: "Build 116-reference package" }),
  ).toBeVisible();

  const trust = page.locator(".trust-line");
  await expect(trust).toContainText("Uses saved Review decisions");
  await expect(trust).toContainText("Rejects remain records, not media");
  await expect(trust).toContainText("Sources remain unchanged");
  await expect(trust).toContainText("Nothing uploads or sends automatically");
});

test("makes same-Mac reference and portable copy consequences distinct", async ({
  page,
}) => {
  await openPrototype(page);

  await expect(page.locator(".target-rail")).toContainText(
    "works only while the recorded source folders remain mounted",
  );
  await page.locator('[data-target="portable"]').click();

  await expect(page).toHaveURL(/target=portable/);
  await expect(
    page.getByRole("heading", { name: "Portable editor package" }),
  ).toBeVisible();
  await expect(page.locator(".package-summary")).toContainText("16.5 GB");
  await expect(page.locator(".utility-panel")).toContainText(
    "No portable destination selected",
  );
  await expect(
    page.getByRole("button", { name: "Choose portable destination" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Choose portable destination" }).click();
  await expect(page.locator(".utility-panel")).toContainText("EDITOR-SSD");
  await expect(
    page.getByRole("button", { name: "Copy 116 media files + handoff data" }),
  ).toBeVisible();
});

test("distinguishes media membership from the full reviewed decision record", async ({
  page,
}) => {
  await openPrototype(page);

  const membership = page.locator("#membership-bar");
  await expect(membership).toContainText("116 media references");
  await expect(membership).toContainText("104 Keep + 12 Highlight");
  await expect(membership).toContainText("138 decision records");
  await expect(membership).toContainText("22 Reject rows");

  await page.locator('[data-item="csv"]').click();
  await expect(page.locator("#item-preview")).toContainText(
    "138 reviewed rows",
  );
  await expect(page.locator("#item-preview")).toContainText(
    "rejected media is not added",
  );
  await page.locator('[data-item="json"]').click();
  await expect(page.locator("#item-preview")).toContainText(
    "saved trim, measured window",
  );
});

test("omits package organization without changing media or Review decisions", async ({
  page,
}) => {
  await openPrototype(page);

  const tags = page.locator('[data-option="tags"]');
  await tags.uncheck();
  await expect(page.locator('[data-item="tags"]')).toHaveAttribute(
    "data-included",
    "false",
  );
  await expect(page.locator('[data-item="media"] .item-count')).toHaveText("116");
  await expect(page.locator("#membership-bar")).toContainText("138 decision records");
  await expect(page.locator("#status-message")).toContainText(
    "Media and Review decisions are unchanged",
  );

  await page.locator('[data-item="tags"]').click();
  await expect(page.locator("#item-preview")).toContainText(
    "Omitting organization never changes Keep, Highlight, Reject",
  );
});

test("keeps detector hints out of authoritative editor organization", async ({
  page,
}) => {
  await openPrototype(page);
  await page.locator('[data-item="tags"]').click();

  await expect(page.locator("#item-preview")).toContainText(
    "operator-confirmed tag groups",
  );
  await expect(page.locator("#item-preview")).toContainText(
    "Analysis hints",
  );
  await expect(page.locator("#item-preview")).toContainText(
    "Excluded; detector-only names are not editor truth",
  );
  await expect(page.locator(".utility-panel")).toContainText(
    "analysis hints excluded",
  );
});

test("supports target and package keyboard navigation plus source preview", async ({
  page,
}) => {
  await openPrototype(page);

  const localTarget = page.locator('[data-target="local"]');
  await localTarget.focus();
  await page.keyboard.press("ArrowDown");
  await expect(page.locator('[data-target="portable"]')).toHaveAttribute(
    "aria-current",
    "true",
  );
  await expect(page.locator('[data-target="portable"]')).toBeFocused();

  const media = page.locator('[data-item="media"]');
  await media.focus();
  await page.keyboard.press("ArrowDown");
  await expect(page.locator('[data-item="highlights"]')).toHaveAttribute(
    "aria-selected",
    "true",
  );
  await page.keyboard.press("Space");
  await expect(
    page.getByRole("dialog", { name: "C2260 source preview" }),
  ).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.locator('[data-item="highlights"]')).toBeFocused();
});

test("exposes incomplete, stale, active, failed, and complete states", async ({
  page,
}) => {
  await openPrototype(page, "?state=incomplete");
  await expect(page.locator("#state-banner")).toContainText(
    "3 clips remain undecided",
  );
  await expect(page.locator("#state-banner")).toContainText(
    "excluded from media and decision maps",
  );

  await page.getByLabel("Choose prototype state").selectOption("stale");
  await expect(page.locator("#state-banner")).toContainText(
    "package built at 5:18 PM remains usable",
  );
  await expect(
    page.getByRole("button", { name: "Build updated reference package" }),
  ).toBeEnabled();

  await page.getByLabel("Choose prototype state").selectOption("building");
  await expect(page.locator("#state-banner")).toContainText(
    "current file C2364.MP4",
  );
  await expect(page.locator("#generation-state")).toContainText(
    "Closing the window does not erase the job",
  );

  await page.getByLabel("Choose prototype state").selectOption("failed");
  await expect(page.locator("#state-banner")).toContainText(
    "C2364.MP4 is not available locally",
  );
  await expect(page.getByRole("button", { name: "Retry from C2364" })).toBeEnabled();

  await page.getByLabel("Choose prototype state").selectOption("complete");
  await expect(page.locator("#state-banner")).toContainText(
    "Editor package complete",
  );
  await expect(
    page.getByRole("button", { name: "Reveal package in Finder" }),
  ).toBeEnabled();
  await expect(page.locator("#generation-state")).toContainText(
    "does not mean another editor received or opened it",
  );
});

test("supports the primary keyboard action and complete keyboard reference", async ({
  page,
}) => {
  await openPrototype(page);
  await page.getByRole("heading", { name: "Prepare work for an editor" }).focus();
  await page.keyboard.press("Control+Enter");
  await expect(page.locator("#state-banner")).toContainText("Building references");

  await page.keyboard.press("Shift+Slash");
  await expect(
    page.getByRole("dialog", { name: "Handoff controls" }),
  ).toBeVisible();
  await expect(page.getByRole("dialog")).toContainText(
    "Activate the current package action",
  );
  await expect(page.getByRole("dialog")).toContainText(
    "Omitting a package organization never changes those decisions",
  );
});

test("does not claim an editor project, timeline, send, or automatic work", async ({
  page,
}) => {
  await openPrototype(page);
  await page.locator('[data-item="readme"]').click();

  await expect(page.locator("#item-preview")).toContainText(
    "no timeline or project file is claimed",
  );
  await expect(page.locator("#item-preview")).toContainText(
    "nothing uploaded, sent, opened, or received automatically",
  );
  await expect(page.locator("#generation-state")).toContainText(
    "No work has started",
  );
});

for (const viewport of [
  { width: 1440, height: 900 },
  { width: 800, height: 600 },
  { width: 720, height: 450 },
]) {
  test(`keeps the package consequence and primary action reachable at ${viewport.width}×${viewport.height}`, async ({
    page,
  }) => {
    await page.setViewportSize(viewport);
    await openPrototype(page);

    const metrics = await page.evaluate(() => ({
      body: document.body.scrollWidth,
      document: document.documentElement.scrollWidth,
      viewport: window.innerWidth,
    }));
    expect(metrics.body).toBeLessThanOrEqual(metrics.viewport);
    expect(metrics.document).toBeLessThanOrEqual(metrics.viewport);

    await expect(
      page.getByRole("heading", { name: "Local editor package" }),
    ).toBeVisible();
    const primary = page.getByRole("button", {
      name: "Build 116-reference package",
    });
    await primary.scrollIntoViewIfNeeded();
    await expect(primary).toBeVisible();
    const box = await primary.boundingBox();
    expect(box).not.toBeNull();
    expect(box.x).toBeGreaterThanOrEqual(0);
    expect(box.x + box.width).toBeLessThanOrEqual(viewport.width);
  });
}
