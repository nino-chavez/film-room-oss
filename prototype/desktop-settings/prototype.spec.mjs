import { expect, test } from "@playwright/test";

const prototypePath = "/prototype/desktop-settings/";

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
  await expect(page.getByLabel("Film Room Settings toolbar")).toBeVisible();
}

test("orients configured repeat use around three bounded This Mac sections", async ({
  page,
}) => {
  await openPrototype(page);

  await expect(page.getByRole("heading", {
    name: "Configure local folders and output identity",
  })).toBeVisible();
  await expect(page.locator(".nav-item")).toHaveCount(3);
  await expect(page.locator('[data-section="storage"]')).toContainText("Ready");
  await expect(page.locator('[data-section="identity"]')).toContainText("Optional");
  await expect(page.locator('[data-section="machine"]')).toContainText("7 ready");
  await expect(page.locator("#header-return-label")).toHaveText(
    "Return to Film Room",
  );
  await expect(page.locator(".trust-line")).toContainText(
    "Backup and data removal remain in Help",
  );
  await expect(page.getByText("Learn with one sample clip")).toHaveCount(0);
});

test("storage keeps exact current paths and filename contract without moving files", async ({
  page,
}) => {
  await openPrototype(page);

  await expect(page.locator("#archive")).toHaveValue(
    "/Volumes/Event Archive",
  );
  await expect(page.locator("#finished")).toHaveValue(
    "/Users/operator/Movies/Film Room/Finished Work",
  );
  await expect(page.locator("#originals")).toHaveValue(
    "/Users/operator/Movies/Film Room/Verified Originals",
  );
  await expect(page.locator("#patterns")).toHaveValue(
    "*.MP4, *.mp4",
  );
  await expect(page.getByText("What saving does").locator("..")).toContainText(
    "does not inspect footage, start preparation, copy a card, generate output, or change Review decisions",
  );
});

test("first run configures this Mac and continues to Add footage without choosing footage", async ({
  page,
}) => {
  await openPrototype(page, "?state=first-run");

  await expect(page.getByRole("heading", {
    name: "Set up local folders before adding footage",
  })).toBeVisible();
  await expect(page.locator("#header-return")).toBeHidden();
  await expect(page.locator(".context-note")).toContainText(
    "Footage is chosen next",
  );
  await expect(page.locator(".context-note")).toContainText(
    "camera card or any local footage folder",
  );

  await page.getByRole("button", {
    name: "Choose footage archive folder",
  }).click();
  await page.getByRole("button", {
    name: "Choose finished-work folder",
  }).click();
  await page.getByRole("button", { name: "Save and continue" }).click();

  const success = page.locator("#settings-success");
  await expect(success).toContainText(
    "no source has been selected or inspected",
  );
  await expect(page.getByRole("link", { name: "Continue to Add footage" }))
    .toBeFocused();
});

test("Add footage recovery preserves source, transfer choice, and event", async ({
  page,
}) => {
  await openPrototype(page, "?return=ingest");

  await expect(page.locator("#header-return-label")).toHaveText(
    "Return to Add footage",
  );
  await expect(page.locator("#preserved-context-title")).toHaveText(
    "Sunday Grass Tournament",
  );
  await expect(page.locator("#preserved-context-copy")).toContainText(
    "Selected source, copy choice, and event are preserved",
  );
  await expect(page.locator(".context-note")).toContainText(
    "Verified originals is needed for this copy choice",
  );

  await page.getByRole("button", {
    name: "Choose verified-originals folder",
  }).click();
  await page.getByRole("button", { name: "Save for Add footage" }).click();
  await expect(page.locator("#success-return"))
    .toBeFocused();
  await expect(page.locator("#status-message")).toContainText(
    "your previous context is preserved",
  );
});

test("Deliver recovery opens optional identity and preserves the manifest", async ({
  page,
}) => {
  await openPrototype(page, "?return=deliver");

  await expect(page.getByRole("heading", {
    name: "Set optional delivery identity",
  })).toBeVisible();
  await expect(page.locator('[data-section="identity"]')).toHaveAttribute(
    "aria-current",
    "page",
  );
  await expect(page.locator("#preserved-context-title")).toHaveText(
    "Event One 2026 · Reviewed clips",
  );
  await expect(page.locator(".context-note")).toContainText(
    "current 116-clip manifest",
  );
  await expect(page.locator(".boundary-note")).toContainText(
    "Missing identity never blocks Add footage, Review, decisions, Handoff",
  );

  await page.getByRole("button", {
    name: "Choose vertical club mark PNG",
  }).click();
  await page.getByRole("button", {
    name: "Choose horizontal wordmark PNG",
  }).click();
  await page.getByRole("button", { name: "Save for Deliver" }).click();
  await expect(page.locator("#success-return"))
    .toBeFocused();
});

test("validation focuses the first invalid field and preserves entered values", async ({
  page,
}) => {
  await openPrototype(page, "?state=first-run");

  await page.locator("#archive").fill("relative/archive");
  await page.locator("#finished").fill(
    "/Users/operator/Movies/Finished",
  );
  await page.getByRole("button", { name: "Save and continue" }).click();
  await expect(page.locator("#archive")).toBeFocused();
  await expect(page.locator("#archive")).toHaveAttribute(
    "aria-invalid",
    "true",
  );
  await expect(page.locator("#archive-error")).toHaveText(
    "Choose an absolute local path on this Mac.",
  );
  await expect(page.locator("#finished")).toHaveValue(
    "/Users/operator/Movies/Finished",
  );

  await page.locator("#archive").fill("/Volumes/Archive");
  await page.locator("#patterns").fill("../*.MP4");
  await page.getByRole("button", { name: "Save and continue" }).click();
  await expect(page.locator("#patterns")).toBeFocused();
  await expect(page.locator("#patterns-error")).toContainText(
    "not another folder",
  );
});

test("identity requires both PNG roles or neither", async ({ page }) => {
  await openPrototype(page);
  await page.locator('[data-section="identity"]').click();

  await page.locator("#vertical").fill(
    "/Users/operator/Brand/club.png",
  );
  await page.getByRole("button", { name: "Save settings" }).click();
  await expect(page.locator("#horizontal")).toBeFocused();
  await expect(page.locator("#horizontal-error")).toContainText(
    "Choose the horizontal wordmark too",
  );
  await expect(page.locator("#vertical")).toHaveValue(
    "/Users/operator/Brand/club.png",
  );

  await page.locator("#horizontal").fill(
    "/Users/operator/Brand/operator.jpg",
  );
  await page.getByRole("button", { name: "Save settings" }).click();
  await expect(page.locator("#horizontal-error")).toHaveText(
    "Choose a transparent PNG file.",
  );
});

test("save failure preserves previous settings and all entered values", async ({
  page,
}) => {
  await openPrototype(page, "?state=save-failure");

  await page.locator("#finished").fill(
    "/Users/operator/Movies/New Finished Work",
  );
  await page.getByRole("button", { name: "Save settings" }).click();
  await expect(page.locator("#settings-problem")).toContainText(
    "previous settings remain unchanged",
  );
  await expect(page.locator("#settings-problem")).toContainText(
    "values you entered are still here to retry",
  );
  await expect(page.locator("#finished")).toHaveValue(
    "/Users/operator/Movies/New Finished Work",
  );
  await expect(page.locator("#settings-success")).toHaveCount(0);
});

test("picker failure focuses the typed-path fallback without changing a value", async ({
  page,
}) => {
  await openPrototype(page, "?state=picker-failure");

  const archive = page.locator("#archive");
  await expect(archive).toHaveValue("/Volumes/Event Archive");
  await page.getByRole("button", {
    name: "Choose footage archive folder",
  }).click();
  await expect(archive).toBeFocused();
  await expect(archive).toHaveValue("/Volumes/Event Archive");
  await expect(page.locator("#settings-problem")).toContainText(
    "Paste a local path into the focused field",
  );
  await expect(page.locator("#settings-problem")).toContainText(
    "No setting changed",
  );
});

test("machine check remains diagnostic and routes a fix back to Storage", async ({
  page,
}) => {
  await openPrototype(page, "?state=machine-issue");

  await expect(page.locator(".check-row")).toHaveCount(7);
  await expect(page.locator(".problem-panel")).toContainText(
    "Existing source references and settings remain recorded",
  );
  await expect(page.locator(".boundary-note")).toContainText(
    "does not download tools, move files, repair paths, or start a background job",
  );

  await page.getByRole("button", { name: "Open Storage & media" }).click();
  await expect(page.locator("#archive")).toBeFocused();

  await page.locator('[data-section="machine"]').click();
  await page.getByRole("button", { name: "Run machine check" }).click();
  await expect(page.getByRole("button", { name: "Checking…" })).toBeDisabled();
  await expect(page.locator(".check-row").first()).toContainText("Checking");
  await expect(page.getByRole("button", { name: "Run machine check" }))
    .toBeFocused({ timeout: 2_000 });
  await expect(page.locator("#status-message")).toContainText(
    "One action needs attention",
  );
});

test("keyboard behavior uses standard form commands and current help", async ({
  page,
}) => {
  await openPrototype(page);

  await page.locator("#finished").fill(
    "/Users/operator/Movies/Keyboard Save",
  );
  await page.keyboard.press("Meta+s");
  await expect(page.locator("#settings-success")).toBeVisible();
  await expect(page.locator("#success-return")).toBeFocused();

  await page.keyboard.press("Meta+,");
  await expect(page.locator("#status-message")).toContainText(
    "Settings is already open",
  );

  await page.locator('[data-section="storage"]').focus();
  await page.keyboard.press("Shift+Slash");
  const dialog = page.getByRole("dialog", { name: "Settings controls" });
  await expect(dialog).toBeVisible();
  await expect(dialog).toContainText(
    "Saving Settings never starts preparation or output work",
  );
  await page.keyboard.press("Escape");
  await expect(page.locator('[data-section="storage"]')).toBeFocused();
});

for (const viewport of [
  { width: 1440, height: 900 },
  { width: 800, height: 600 },
  { width: 720, height: 450 },
]) {
  test(`keeps current section, save, return, and validation reachable at ${viewport.width}×${viewport.height}`, async ({
    page,
  }) => {
    await page.setViewportSize(viewport);
    await openPrototype(page, "?return=ingest");

    const metrics = await page.evaluate(() => ({
      body: document.body.scrollWidth,
      document: document.documentElement.scrollWidth,
      viewport: window.innerWidth,
    }));
    expect(metrics.body).toBeLessThanOrEqual(metrics.viewport);
    expect(metrics.document).toBeLessThanOrEqual(metrics.viewport);

    await expect(page.locator("#header-return")).toBeVisible();
    await page.locator("#originals").scrollIntoViewIfNeeded();
    await expect(page.locator("#originals")).toBeVisible();
    await page.getByRole("button", {
      name: "Choose verified-originals folder",
    }).click();
    await page.getByRole("button", { name: "Save for Add footage" })
      .scrollIntoViewIfNeeded();
    await expect(page.getByRole("button", { name: "Save for Add footage" }))
      .toBeVisible();
    await page.getByRole("button", { name: "Save for Add footage" }).click();
    await expect(page.locator("#success-return"))
      .toBeFocused();
  });
}
