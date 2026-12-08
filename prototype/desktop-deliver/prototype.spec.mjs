import { expect, test } from "@playwright/test";

const prototypePath = "/prototype/desktop-deliver/";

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
  await expect(page.getByRole("heading", { name: "Prepare a local output" })).toBeVisible();
}

test("orients the operator around one local output within the initial encounter", async ({
  page,
}) => {
  await openPrototype(page);

  await expect(page.getByLabel("Current event", { exact: true })).toHaveValue("jpo");
  await expect(page.locator("#task-eyebrow")).toContainText("Jalapeño Open 2026");
  await expect(page.getByText("138 of 138 reviewed")).toBeVisible();
  await expect(page.locator(".output-choice")).toHaveCount(5);
  await expect(page.locator('[data-output="reviewed"]')).toHaveAttribute(
    "aria-current",
    "true",
  );
  await expect(
    page.getByRole("heading", { name: "Reviewed clips", exact: true }),
  ).toBeVisible();
  await expect(page.getByText(/Membership: Keep \+ Highlight/)).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Generate 116 local files" }),
  ).toBeVisible();

  const trustLine = page.locator(".trust-line");
  await expect(trustLine).toContainText("Uses saved Review decisions");
  await expect(trustLine).toContainText("Source files unchanged");
  await expect(trustLine).toContainText("Nothing sent automatically");
  await expect(trustLine).toContainText("Editor outputs stay in Handoff");
});

test("changes output without turning Deliver into a second editorial pass", async ({
  page,
}) => {
  await openPrototype(page);
  await page.locator('[data-output="highlights"]').click();

  await expect(page).toHaveURL(/output=highlights/);
  await expect(page.locator('[data-output="highlights"]')).toHaveAttribute(
    "aria-current",
    "true",
  );
  await expect(
    page.getByRole("heading", { name: "Highlight reel", exact: true }),
  ).toBeVisible();
  await expect(page.locator("#manifest-toolbar")).toContainText(
    "clips you marked Highlight",
  );
  await expect(page.locator(".manifest-card")).toHaveCount(12);
  await expect(
    page.getByRole("heading", { name: "Highlight reel settings" }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Generate highlight reel" }),
  ).toBeVisible();
});

test("supports output and manifest keyboard navigation plus playback", async ({
  page,
}) => {
  await openPrototype(page);

  const reviewed = page.locator('[data-output="reviewed"]');
  await reviewed.focus();
  await page.keyboard.press("ArrowDown");
  await expect(page.locator('[data-output="highlights"]')).toHaveAttribute(
    "aria-current",
    "true",
  );
  await expect(page.locator('[data-output="highlights"]')).toBeFocused();

  const firstClip = page.locator(
    '.manifest-card[data-label="C2260"] .manifest-card-media',
  );
  await firstClip.focus();
  await page.keyboard.press("ArrowRight");
  await expect(page.locator('.manifest-card[data-label="C2269"]')).toHaveAttribute(
    "data-selected",
    "true",
  );
  await page.keyboard.press("Space");
  await expect(page.locator('.manifest-card[data-label="C2269"]')).toHaveAttribute(
    "data-playing",
    "true",
  );
  await expect(
    page.locator('.manifest-card[data-label="C2269"] video'),
  ).toHaveCount(1);
});

test("allows a per-output exception without changing the Review decision", async ({
  page,
}) => {
  await openPrototype(page);

  const include = page.locator(
    '.manifest-card[data-label="C2354"] [data-action="toggle-include"]',
  );
  await include.uncheck();

  await expect(page.locator(".manifest-summary")).toContainText("115 clips");
  await expect(
    page.getByRole("button", { name: "Generate 115 local files" }),
  ).toBeVisible();
  await expect(page.locator("#status-message")).toContainText(
    "Its Review decision is unchanged",
  );
  await expect(page.locator('.manifest-card[data-label="C2354"]')).toHaveAttribute(
    "data-included",
    "false",
  );
});

test("makes incomplete Review explicit while permitting intentional partial output", async ({
  page,
}) => {
  await openPrototype(page, "?state=incomplete");

  await expect(page.getByText("3 clips remain undecided").first()).toBeVisible();
  await expect(page.locator("#state-banner")).toContainText("They are excluded");
  await expect(page.locator("#state-banner")).toContainText(
    "Generate the reviewed manifest now or return to Review",
  );
  await expect(
    page.getByRole("button", { name: "Generate 116 local files" }),
  ).toBeEnabled();
});

test("exposes durable running, recoverable failure, and completion states", async ({
  page,
}) => {
  await openPrototype(page, "?state=running");
  await expect(page.locator(".utility-panel")).toContainText(
    "Completed work and job history are preserved",
  );
  await expect(page.getByRole("button", { name: /Generating 42 of 116/ })).toBeDisabled();

  await page.getByLabel("Choose prototype state").selectOption("failed");
  await expect(page.locator("#generation-state")).toContainText(
    "C2364.MP4 could not be rendered",
  );
  await expect(page.locator("#generation-state")).toContainText(
    "completed files are preserved",
  );
  await expect(page.getByRole("button", { name: "Retry from C2364" })).toBeEnabled();

  await page.getByLabel("Choose prototype state").selectOption("complete");
  await expect(page.locator("#generation-state")).toContainText("Output complete");
  await expect(
    page.getByRole("button", { name: "Reveal 116 files in Finder" }),
  ).toBeEnabled();
});

test("previews a recipient-safe private report", async ({ page }) => {
  await openPrototype(page);
  await page.locator('[data-output="report"]').click();

  await expect(
    page.getByRole("heading", { name: "Event report", exact: true }),
  ).toBeVisible();
  await expect(page.locator(".report-preview")).toContainText("Private event report");
  await expect(page.locator(".report-preview")).toContainText(
    "No upload or publication is inferred",
  );
  await expect(page.locator(".report-preview")).toContainText(
    "This report contains player frames",
  );
  await expect(page.locator(".report-preview")).toContainText(
    /Editor handoff\s*Not included here/,
  );
  await expect(
    page.getByRole("button", { name: "Generate private report" }),
  ).toBeVisible();
});

test("keeps caption work bounded to one selected draft", async ({ page }) => {
  await openPrototype(page);
  await page.locator('[data-output="captions"]').click();

  await expect(page.locator(".caption-row")).toHaveCount(12);
  await expect(page.locator("textarea")).toHaveCount(1);
  await expect(page.locator(".utility-panel")).toContainText(
    "Nothing is posted or sent automatically",
  );
  await page.locator('.caption-row[data-label="C2269"]').click();
  await expect(page.getByRole("heading", { name: "C2269 caption" })).toBeVisible();
  await page.getByRole("button", { name: "Approve draft" }).click();
  await expect(page.locator("#status-message")).toContainText(
    "approved locally. Nothing was posted",
  );
  await expect(page.getByRole("button", { name: "Caption approved" })).toBeDisabled();
});

test("shows recorded local artifacts without implying recipient delivery", async ({
  page,
}) => {
  await openPrototype(page);
  await page.locator('[data-output="files"]').click();

  await expect(page.locator(".artifact-row")).toHaveCount(3);
  await expect(page.locator(".utility-panel")).toContainText(
    "does not infer upload, publication, or recipient receipt",
  );
  await expect(page.getByRole("button", { name: "Reveal output folder" })).toBeVisible();
});

test("does not retain old control-room peers in the Deliver composition", async ({
  page,
}) => {
  await openPrototype(page);
  const pageText = await page.locator("body").innerText();

  for (const forbidden of [
    "Drive archive",
    "Gallery upload",
    "Workbench",
    "Disk release",
    "publish album",
  ]) {
    expect(pageText).not.toContain(forbidden);
  }
});

test("supports the primary keyboard action and complete keyboard reference", async ({
  page,
}) => {
  await openPrototype(page);
  await page.getByRole("heading", { name: "Prepare a local output" }).focus();
  await page.keyboard.press("Control+Enter");
  await expect(page.locator("#state-banner")).toContainText(
    "Generating reviewed clips",
  );

  await page.keyboard.press("Shift+Slash");
  await expect(page.getByRole("dialog", { name: "Deliver controls" })).toBeVisible();
  await expect(page.getByRole("dialog")).toContainText(
    "Activate the current primary action",
  );
  await expect(page.getByRole("dialog")).toContainText(
    "Keep, Highlight, Reject, rationale, trim, and correction remain Review actions",
  );
});

for (const viewport of [
  { width: 1440, height: 900 },
  { width: 800, height: 600 },
  { width: 720, height: 450 },
]) {
  test(`keeps the current output and primary action reachable at ${viewport.width}×${viewport.height}`, async ({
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
      page.getByRole("heading", { name: "Reviewed clips", exact: true }),
    ).toBeVisible();
    const primary = page.getByRole("button", { name: "Generate 116 local files" });
    await primary.scrollIntoViewIfNeeded();
    await expect(primary).toBeVisible();
    const box = await primary.boundingBox();
    expect(box).not.toBeNull();
    expect(box.x).toBeGreaterThanOrEqual(0);
    expect(box.x + box.width).toBeLessThanOrEqual(viewport.width);
  });
}
