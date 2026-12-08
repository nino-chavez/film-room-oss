import { expect, test } from "@playwright/test";

const prototypePath = "/prototype/desktop-vision-feedback/";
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
  await expect(page.getByRole("heading", { name: "Inspect SAMPLE-014" })).toBeVisible();
}

test("keeps the generated frame and Review decision primary", async ({ page }) => {
  await openPrototype(page);

  await expect(page.getByText("Generated example", { exact: true })).toBeVisible();
  await expect(page.getByText("Generated still · no private footage")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Your decision" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Analysis feedback" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Order wasn’t useful" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Correct what Film Room saw" })).toBeVisible();
  await expect(page.getByText("No file is written.")).toBeVisible();
});

test("order feedback stays separate from decisions and Vision corrections", async ({ page }) => {
  await openPrototype(page);

  await page.getByRole("button", { name: "Keep", exact: true }).click();
  await expect(page.locator("#decision-state")).toHaveText("Keep");
  await page.getByRole("button", { name: "Order wasn’t useful" }).click();

  const dialog = page.getByRole("dialog", { name: "What was wrong with the suggested order?" });
  await expect(dialog).toContainText("This is order feedback");
  await expect(dialog).toContainText("Nothing is uploaded");
  await page.getByLabel("This clip appeared too early").check();
  await page.getByRole("button", { name: "Save order feedback" }).click();

  await expect(dialog.getByRole("heading", { name: "Order feedback saved locally" })).toBeVisible();
  await expect(dialog).toContainText("cannot become a training label");
  await dialog.getByRole("button", { name: "Done" }).click();
  await expect(page.locator("#decision-state")).toHaveText("Keep");
  await expect(page.locator("#queue-count")).toHaveText("1");
});

test("exact-frame correction creates a local candidate without training claims", async ({ page }) => {
  await openPrototype(page);
  await page.getByRole("button", { name: "Correct what Film Room saw" }).click();

  const dialog = page.getByRole("dialog", { name: "Correct what Film Room saw" });
  await expect(dialog).toContainText("SAMPLE-014 · 00:08.40");
  await expect(dialog).toContainText("sha256:6e0a…4bc1");
  await expect(dialog).toContainText("generated-observer-0.3");
  await expect(dialog).toContainText("A separate local review must check this record");

  await dialog.getByRole("button", { name: "Add missed person" }).click();
  await dialog.getByRole("button", { name: "Move volleyball marker" }).click();
  await dialog.getByRole("button", { name: "Mark pose not usable" }).click();
  await expect(page.locator("#correction-stage")).toHaveAttribute("data-person", "true");
  await expect(page.locator("#correction-stage")).toHaveAttribute("data-volleyball", "true");
  await expect(page.locator("#correction-stage")).toHaveAttribute("data-pose", "true");

  await dialog.getByRole("button", { name: "Save correction locally" }).click();
  await expect(dialog.getByRole("heading", { name: "Correction saved locally" })).toBeVisible();
  await expect(dialog).toContainText("It was not uploaded and is not training-ready");
  await dialog.getByRole("button", { name: "Done" }).click();
  await expect(page.locator("#queue-count")).toHaveText("2");
});

test("failed local save preserves the draft and recovers in place", async ({ page }) => {
  await openPrototype(page, "?state=save-failure");
  await page.getByRole("button", { name: "Correct what Film Room saw" }).click();

  const dialog = page.getByRole("dialog", { name: "Correct what Film Room saw" });
  await dialog.getByRole("button", { name: "Add missed person" }).click();
  await dialog.getByRole("button", { name: "Save correction locally" }).click();

  await expect(dialog.getByRole("alert")).toContainText("Nothing changed");
  await expect(dialog.getByRole("button", { name: "Remove added person" })).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator("#queue-count")).toHaveText("1");

  await dialog.getByRole("button", { name: "Try again" }).click();
  await expect(dialog.getByRole("heading", { name: "Correction saved locally" })).toBeVisible();
  await dialog.getByRole("button", { name: "Done" }).click();
  await expect(page.locator("#queue-count")).toHaveText("2");
});

test("package review names exact inclusions, exclusions, and no-transfer consequence", async ({ page }) => {
  await openPrototype(page);
  await page.getByRole("button", { name: "Review local package" }).click();

  const dialog = page.getByRole("dialog", { name: "Review what the package would contain" });
  await expect(dialog).toContainText("Creating this package does not share it");
  await expect(dialog).toContainText("1 selected generated still");
  await expect(dialog).toContainText("1 correction record");
  await expect(dialog).toContainText("Full video clips");
  await expect(dialog).toContainText("Review decisions or rationale");
  await expect(dialog).toContainText("Order feedback");
  await expect(dialog).toContainText("Validation or locked-test material");
  await expect(dialog).toContainText("candidate-0001");

  await dialog.getByRole("button", { name: "Create package in Finished work" }).click();
  await expect(dialog.getByRole("heading", { name: "Package prepared in Finished work" })).toBeVisible();
  await expect(dialog).toContainText("Prototype only: no folder was created");
  await dialog.getByRole("button", { name: "Done" }).click();
  await expect(page.locator("#queue-count")).toHaveText("0");
  await expect(page.locator("#queue-note")).toContainText("saved record remains unchanged");
});

test("empty correction queue cannot create a package", async ({ page }) => {
  await openPrototype(page, "?state=empty-queue");

  await expect(page.locator("#queue-count")).toHaveText("0");
  await expect(page.locator("#queue-note")).toContainText("No saved corrections");
  await expect(page.getByRole("button", { name: "Review local package" })).toBeDisabled();
});

for (const viewport of [
  { name: "wide", width: 1440, height: 900 },
  { name: "compact", width: 800, height: 600 },
  { name: "two-hundred-percent", width: 720, height: 450 },
]) {
  test(`${viewport.name} viewport keeps the full loop reachable without horizontal overflow`, async ({ page }) => {
    await page.setViewportSize({ width: viewport.width, height: viewport.height });
    await openPrototype(page);

    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    expect(overflow).toBeLessThanOrEqual(1);
    await expect(page.getByRole("button", { name: "Correct what Film Room saw" })).toBeVisible();
    await page.getByRole("button", { name: "Correct what Film Room saw" }).click();
    const dialog = page.getByRole("dialog", { name: "Correct what Film Room saw" });
    await expect(dialog).toBeVisible();
    await expect(dialog.getByRole("heading", { name: "Correct what Film Room saw" })).toBeInViewport();
    await expect(dialog.getByRole("button", { name: "Add missed person" })).toBeInViewport();
    await expect(page.getByRole("button", { name: "Save correction locally" })).toBeVisible();
  });
}
