import { expect, test } from "@playwright/test";

const prototypePath = "/prototype/desktop-activity/";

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
  await expect(page.getByRole("heading", {
    name: "See what is working and what needs you",
  })).toBeVisible();
}

test("orients around durable work without becoming a launch dashboard", async ({
  page,
}) => {
  await openPrototype(page);

  await expect(page.locator("#titlebar-status")).toHaveText(
    "2 active · 3 need attention",
  );
  await expect(page.locator('[data-group="active"]')).toContainText(
    "Queued and running",
  );
  await expect(page.locator('[data-group="attention"]')).toContainText(
    "Failure or interruption",
  );
  await expect(page.locator('[data-group="history"]')).toContainText(
    "Done or cancelled",
  );
  await expect(page.locator("#activity-strip")).toContainText(
    "Prepare footage · Event One 2026",
  );
  await expect(page.locator(".rail-boundary")).toContainText(
    "Start work from Ingest, Deliver, or Handoff",
  );
  await expect(page.getByRole("button", { name: /new analysis/i })).toHaveCount(0);
});

test("running and queued states explain different cancellation consequences", async ({
  page,
}) => {
  await openPrototype(page);

  await page.locator('[data-job-id="1012"]').click();
  await page.getByRole("button", { name: "Stop work" }).click();
  await expect(page.locator("#cancel-confirm")).toContainText(
    "The supervised process will stop",
  );
  await expect(page.locator("#cancel-confirm")).toContainText(
    "Completed recorded work remains",
  );
  await page.getByRole("button", { name: "Keep working" }).click();
  await expect(page.locator('[data-job-id="1012"]')).toContainText("Running");

  await page.locator('[data-job-id="1011"]').click();
  await page.getByRole("button", { name: "Cancel queued work" }).click();
  await expect(page.locator("#cancel-confirm")).toContainText(
    "No child process has started",
  );
  await expect(page.locator("#cancel-confirm")).toContainText(
    "no running process or completed file is removed",
  );
});

test("confirming queued cancellation preserves the record in history", async ({
  page,
}) => {
  await openPrototype(page, "?state=queued");

  await page.locator('[data-job-id="1011"]').click();
  await page.getByRole("button", { name: "Cancel queued work" }).click();
  await page.locator("#confirm-cancel").click();

  const record = page.locator('[data-job-id="1011"]');
  await expect(record).toBeVisible();
  await expect(record).toContainText("Cancelled");
  await expect(record).toContainText("No child process started");
  await expect(page.locator('[data-group="history"]')).toContainText(
    "Reviewed clips",
  );
  await expect(page.locator("#status-message")).toContainText(
    "cancelled before start",
  );
});

test("retry creates a new queued record and preserves the failed attempt", async ({
  page,
}) => {
  await openPrototype(page, "?state=attention");

  await page.locator('[data-job-id="1004"]').click();
  await page.getByRole("button", { name: "Retry as new record" }).click();

  const oldRecord = page.locator('[data-job-id="1004"]');
  const newRecord = page.locator('[data-job-id="1100"]');
  await expect(oldRecord).toBeVisible();
  await expect(oldRecord).toContainText("Failed");
  await expect(newRecord).toBeVisible();
  await expect(newRecord).toContainText("Queued");
  await expect(newRecord).toContainText("retry of #1004");
  await expect(page.locator(".attempt-note")).toContainText(
    "earlier #1004 record remains in history unchanged",
  );
  await expect(page.locator("#status-message")).toContainText(
    "Created queued record #1100",
  );
});

test("attention details name cause, preservation, and operator-owned fix", async ({
  page,
}) => {
  await openPrototype(page);

  await page.locator('[data-job-id="1006"]').click();
  const recovery = page.getByLabel("Recovery details");
  await expect(recovery).toContainText("AUDIT-004.MP4");
  await expect(recovery).toContainText(
    "Three generated files, their sidecars, Review decisions, and source media",
  );
  await expect(recovery).toContainText(
    "Reconnect the source folder, then retry",
  );
  await expect(page.getByRole("link", { name: "Open Deliver ↵" })).toHaveAttribute(
    "href",
    "../desktop-deliver/",
  );
});

test("local logs disclose without replacing the readable state", async ({ page }) => {
  await openPrototype(page);

  await page.locator('[data-job-id="1008"]').click();
  await expect(page.locator(".job-log")).not.toBeVisible();
  await page.getByText("Local job log", { exact: true }).click();
  await expect(page.locator(".job-log")).toBeVisible();
  await expect(page.locator(".job-log")).toContainText(
    "Last recorded item: C1918.MP4",
  );
  await expect(page.getByLabel("Recovery details")).toBeVisible();
});

test("state, event, and search scopes narrow history without deleting it", async ({
  page,
}) => {
  await openPrototype(page);

  await page.locator('[data-filter="attention"]').click();
  await expect(page.locator(".job-row")).toHaveCount(3);
  await expect(page.locator('[data-group="active"]')).toHaveCount(0);

  await page.locator('[data-event="audit"]').click();
  await expect(page.locator(".job-row")).toHaveCount(1);
  await expect(page.locator('[data-job-id="1006"]')).toBeVisible();

  await page.locator('[data-filter="all"]').click();
  await page.getByLabel("Search jobs, events, or files").fill("AUDIT-004");
  await expect(page.locator(".job-row")).toHaveCount(1);
  await expect(page.locator('[data-job-id="1006"]')).toBeVisible();
  await expect(page.locator("#job-count")).toHaveText("7 records");
});

test("no matches stays distinct from an empty ledger and recovers in place", async ({
  page,
}) => {
  await openPrototype(page);

  await page.getByLabel("Search jobs, events, or files").fill("not-a-real-job");
  await expect(page.getByRole("heading", { name: "No Activity records match" }))
    .toBeVisible();
  await expect(page.locator("#empty-state")).toContainText(
    "Existing records, completed work, and source files are unchanged",
  );
  await expect(page.locator("#job-count")).toHaveText("7 records");

  await page.getByRole("button", { name: "Clear search and filters" }).click();
  await expect(page.locator(".job-row")).toHaveCount(7);
  await expect(page.getByLabel("Search jobs, events, or files")).toBeFocused();
});

test("keyboard behavior moves, inspects, searches, and avoids destructive shortcuts", async ({
  page,
}) => {
  await openPrototype(page);

  const first = page.locator('[data-job-id="1012"]');
  await first.focus();
  await page.keyboard.press("ArrowDown");
  await expect(page.locator('[data-job-id="1011"]')).toBeFocused();
  await expect(page.getByRole("heading", { name: "Reviewed clips" })).toBeVisible();

  await page.keyboard.press("Space");
  await expect(page.locator(".job-log")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.locator(".job-log")).not.toBeVisible();

  await page.keyboard.press("Meta+f");
  await expect(page.getByLabel("Search jobs, events, or files")).toBeFocused();

  await page.keyboard.press("Escape");
  await page.locator('[data-job-id="1011"]').focus();
  await page.keyboard.press("Shift+Slash");
  const dialog = page.getByRole("dialog", { name: "Activity controls" });
  await expect(dialog).toBeVisible();
  await expect(dialog).toContainText(
    "Cancel and retry have no single-key shortcut",
  );
  await page.keyboard.press("Escape");
  await expect(page.locator('[data-job-id="1011"]')).toBeFocused();
});

test("the ambient strip collapses and restores Activity without losing state", async ({
  page,
}) => {
  await openPrototype(page);

  await page.locator('[data-job-id="1008"]').click();
  await page.getByRole("button", { name: "Close Activity Esc" }).click();
  await expect(page.locator("#activity-workspace")).toBeHidden();
  await expect(page.locator("#origin-surface")).toBeVisible();
  await expect(page.locator("#activity-strip")).toHaveAttribute(
    "aria-expanded",
    "false",
  );
  await expect(page.locator("#activity-strip")).toContainText(
    "Prepare footage",
  );

  await page.locator("#activity-strip").click();
  await expect(page.locator("#activity-workspace")).toBeVisible();
  await expect(page.locator('[data-job-id="1008"]')).toHaveAttribute(
    "aria-selected",
    "true",
  );
});

test("idle, attention, and empty strips state the condition in words", async ({
  page,
}) => {
  await openPrototype(page, "?state=attention");
  await expect(page.locator("#activity-strip")).toContainText("Needs attention");
  await expect(page.locator("#activity-strip")).toHaveClass(/attention/);

  await page.getByLabel("Choose prototype state").selectOption("idle");
  await expect(page.locator("#activity-strip")).toContainText("Idle");
  await expect(page.locator("#activity-strip")).toContainText("Cancelled");

  await page.getByLabel("Choose prototype state").selectOption("empty");
  await expect(page.getByRole("heading", { name: "No background work yet" }))
    .toBeVisible();
  await expect(page.locator("#activity-strip")).toContainText("no job history");
  await expect(page.locator(".detail-panel")).toContainText(
    "Choose a record",
  );
});

for (const viewport of [
  { width: 1440, height: 900 },
  { width: 800, height: 600 },
  { width: 720, height: 450 },
]) {
  test(`keeps active work, recovery, and strip reachable at ${viewport.width}×${viewport.height}`, async ({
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

    await expect(page.locator("#activity-strip")).toBeVisible();
    await page.locator('[data-job-id="1006"]').scrollIntoViewIfNeeded();
    await page.locator('[data-job-id="1006"]').click();
    await page.getByLabel("Recovery details").scrollIntoViewIfNeeded();
    await expect(page.getByLabel("Recovery details")).toBeVisible();
    await expect(page.getByRole("button", { name: "Retry as new record" }))
      .toBeVisible();
  });
}
