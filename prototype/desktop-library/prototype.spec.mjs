import { expect, test } from "@playwright/test";

const prototypePath = "/prototype/desktop-library/";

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
    page.getByLabel("Search labels, confirmed tags, or your rationale"),
  ).toBeVisible();
}

test("orients the operator around one cross-event finding job", async ({ page }) => {
  await openPrototype(page);

  await expect(
    page.getByLabel("Film Room application toolbar").getByText("All events", {
      exact: true,
    }),
  ).toBeVisible();
  await expect(page.getByLabel("Library status")).toContainText(
    "486 clips indexed locally",
  );
  await expect(page.getByLabel("Library clip results")).toBeVisible();
  await expect(page.locator(".clip-card")).toHaveCount(48);
  await expect(page.locator("#results-count")).toHaveText(
    "486 matches · showing 48",
  );
  await expect(page.locator('[data-clip-id="jpo-001"]')).toHaveAttribute(
    "aria-selected",
    "true",
  );
  await expect(
    page.getByRole("heading", { name: "C2351" }),
  ).toBeVisible();
  await expect(page.locator("#open-consequence")).toContainText(
    "Selecting this clip here changed nothing",
  );

  const trust = page.locator(".trust-line");
  await expect(trust).toContainText("Selecting is read-only");
  await expect(trust).toContainText("Missing media keeps editorial records");
  await expect(trust).toContainText("Only Open in Review changes event context");
});

test("selection previews without changing context and Review entry is explicit", async ({
  page,
}) => {
  await openPrototype(page);

  await page.locator('[data-clip-id="jpo-004"]').click();
  await expect(page.locator('[data-clip-id="jpo-004"]')).toHaveAttribute(
    "aria-selected",
    "true",
  );
  await expect(page.getByRole("heading", { name: "C2426" })).toBeVisible();
  await expect(page.locator("#clip-facts")).toContainText("Highlight");
  await expect(page.locator("#status-message")).toContainText(
    "is not the working event until you open Review",
  );

  const openReview = page.getByRole("link", { name: "Open in Review ↵" });
  await expect(openReview).toHaveAttribute(
    "href",
    "../desktop-review-direct-grid/?event=jpo&clip=C2426",
  );
  await expect(page.locator("#open-consequence")).toHaveText(
    "Jalapeño Open 2026 becomes the working event. Selecting this clip here changed nothing.",
  );
});

test("search covers labels, confirmed tags, and operator rationale", async ({
  page,
}) => {
  await openPrototype(page);
  const search = page.getByLabel("Search labels, confirmed tags, or your rationale");

  await search.fill("Strong finish");
  await expect(page.locator("#results-count")).not.toContainText("486 matches");
  await expect(page.locator(".clip-card").first()).toBeVisible();
  await expect(page.locator("#active-filters")).toContainText(
    "Search: Strong finish",
  );

  await search.fill("ace serve");
  await expect(page.locator(".clip-card").first()).toContainText("ace serve");

  await search.fill("C2355-08");
  await expect(page.locator("#results-count")).toHaveText("1 match");
  await expect(page.locator(".clip-card")).toHaveCount(1);
});

test("event scope stays separate from query facets", async ({ page }) => {
  await openPrototype(page);

  await page.locator('[data-source-type="event"][data-source-value="jpo"]').click();
  await expect(page.getByRole("heading", { name: "Jalapeño Open 2026" })).toBeVisible();
  await expect(page.locator("#results-count")).toHaveText(
    "138 matches · showing 48",
  );
  await expect(
    page.locator('[data-source-type="event"][data-source-value="jpo"]'),
  ).toHaveAttribute("aria-current", "true");

  await page.getByLabel("Decision").selectOption("highlight");
  await expect(page.locator("#results-count")).toHaveText("12 matches");
  await expect(page.getByRole("heading", { name: "Jalapeño Open 2026" })).toBeVisible();
  await expect(page.locator("#active-filters")).toContainText(
    "Decision: Highlight",
  );
});

test("higher-use facets stay visible and lower-use facets disclose on request", async ({
  page,
}) => {
  await openPrototype(page);

  await page.getByLabel("Decision").selectOption("highlight");
  await expect(page.locator("#results-count")).toHaveText("58 matches · showing 48");
  await page.locator("#tag-filter").selectOption("rally");
  await expect(page.locator("#active-filters")).toContainText("Tag: Rally");

  await page.getByText("More filters", { exact: true }).click();
  await expect(page.getByLabel("Media")).toBeVisible();
  await page.getByLabel("Media").selectOption("missing");
  await expect(page.locator("#active-filters")).toContainText(
    "Media: Missing",
  );
  await expect(page.getByLabel("Team")).toBeDisabled();

  await page.keyboard.press("Escape");
  await page.locator("#clear-all").click();
  await expect(page.locator("#results-count")).toHaveText(
    "486 matches · showing 48",
  );
  await expect(page.locator("#active-filters")).not.toHaveClass(/has-filters/);
});

test("saved searches are named queries rather than editorial collections", async ({
  page,
}) => {
  await openPrototype(page);

  await page
    .locator('[data-source-type="saved"][data-source-value="jpo-highlights"]')
    .click();
  await expect(page.getByRole("heading", { name: "Jalapeño highlights" })).toBeVisible();
  await expect(page.locator("#results-count")).toHaveText("12 matches");
  await expect(page.locator("#status-message")).toContainText(
    "No clips or decisions changed",
  );

  await page.locator("#tag-filter").selectOption("rally");
  await page.getByRole("button", { name: "Save search…" }).click();
  const dialog = page.getByRole("dialog", { name: "Save this search" });
  await expect(dialog).toBeVisible();
  await expect(dialog).toContainText(
    "It does not select clips, change decisions, or create an output",
  );
  await page.getByLabel("Name").fill("Jalapeño rally highlights");
  await page.getByRole("button", { name: "Save search", exact: true }).click();

  await expect(
    page.locator('[data-source-type="saved"]').filter({
      hasText: "Jalapeño rally highlights",
    }),
  ).toHaveCount(1);
  await expect(page.locator("#status-message")).toContainText(
    "stores only this query and its filters",
  );
});

test("missing media preserves the clip record and Review route", async ({ page }) => {
  await openPrototype(page, "?state=missing");

  await expect(page.locator("#availability")).toHaveText("Media unavailable");
  await expect(page.locator("#missing-preview")).toContainText(
    "keeps its event, decision, tags, and rationale",
  );
  await expect(page.locator("#missing-preview")).toContainText(
    "source reference has not been deleted",
  );
  await expect(page.locator("#clip-facts")).toContainText("Event Three 2025");
  await expect(page.getByRole("link", { name: "Open in Review ↵" })).toHaveAttribute(
    "href",
    /event=event03/,
  );
});

test("no-results and empty states name preservation and recovery", async ({
  page,
}) => {
  await openPrototype(page, "?state=no-results");
  await expect(
    page.getByRole("heading", { name: "No clips match this search" }),
  ).toBeVisible();
  await expect(page.locator("#results-empty")).toContainText(
    "media references, and saved Review decisions are unchanged",
  );
  await page.locator("#empty-clear").click();
  await expect(page.locator(".clip-card")).toHaveCount(48);
  await expect(page.getByLabel("Search labels, confirmed tags, or your rationale"))
    .toBeFocused();

  await page.getByLabel("Choose prototype state").selectOption("empty");
  await expect(
    page.getByRole("heading", { name: "Your Library starts after Add footage" }),
  ).toBeVisible();
  await expect(page.getByRole("link", { name: "Open Ingest" })).toBeVisible();
  await expect(page.locator("#filter-bar")).toBeHidden();
  await expect(page.locator("#inspect-panel")).toBeHidden();
});

test("keyboard behavior follows native finding and preview conventions", async ({
  page,
}) => {
  await openPrototype(page);

  await page.keyboard.press("Meta+f");
  await expect(page.getByLabel("Search labels, confirmed tags, or your rationale"))
    .toBeFocused();
  await page.keyboard.press("Escape");

  await page.locator('[data-clip-id="jpo-001"]').focus();
  await page.keyboard.press("ArrowRight");
  await expect(page.locator('[data-clip-id="jpo-002"]')).toBeFocused();
  await expect(page.getByRole("heading", { name: "C2354" })).toBeVisible();
  await page.keyboard.press("Space");
  await expect(page.locator("#status-message")).toContainText(/C2354/);

  await page.keyboard.press("Shift+Slash");
  const keys = page.getByRole("dialog", { name: "Library controls" });
  await expect(keys).toBeVisible();
  await expect(keys).toContainText("Focus Library search");
  await expect(keys).toContainText("Open the selected clip in Review");
  await expect(keys).toContainText(
    "Library selection never performs an editorial action",
  );
  await page.keyboard.press("Escape");
  await expect(page.locator('[data-clip-id="jpo-002"]')).toBeFocused();
});

for (const viewport of [
  { width: 1440, height: 900 },
  { width: 800, height: 600 },
  { width: 720, height: 450 },
]) {
  test(`keeps search, readable results, and explicit Review entry reachable at ${viewport.width}×${viewport.height}`, async ({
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
      page.getByLabel("Search labels, confirmed tags, or your rationale"),
    ).toBeVisible();
    const card = page.locator('[data-clip-id="jpo-001"]');
    await card.scrollIntoViewIfNeeded();
    await expect(card).toBeVisible();
    const cardBox = await card.boundingBox();
    expect(cardBox).not.toBeNull();
    expect(cardBox.width).toBeGreaterThanOrEqual(145);
    const posterBox = await card.locator(".clip-poster").boundingBox();
    expect(posterBox).not.toBeNull();
    expect(posterBox.height).toBeGreaterThanOrEqual(100);

    const openReview = page.getByRole("link", { name: "Open in Review ↵" });
    await openReview.scrollIntoViewIfNeeded();
    await expect(openReview).toBeVisible();
    const actionBox = await openReview.boundingBox();
    expect(actionBox).not.toBeNull();
    expect(actionBox.x).toBeGreaterThanOrEqual(0);
    expect(actionBox.x + actionBox.width).toBeLessThanOrEqual(viewport.width);
  });
}
