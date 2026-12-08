import { expect, test } from "@playwright/test";

const prototypeUrl = "/prototype/archive/desktop-review-grid-detail-2026-07-27/";

async function expectContained(page) {
  const dimensions = await page.evaluate(() => ({
    viewport: document.documentElement.clientWidth,
    document: document.documentElement.scrollWidth,
    body: document.body.scrollWidth,
  }));
  expect(dimensions.document).toBeLessThanOrEqual(dimensions.viewport);
  expect(dimensions.body).toBeLessThanOrEqual(dimensions.viewport);
}

for (const viewport of [
  { name: "desktop", width: 1440, height: 900 },
  { name: "minimum", width: 800, height: 600 },
  { name: "200-percent-effective", width: 720, height: 450 },
]) {
  test(`${viewport.name} Grid and Detail remain contained`, async ({ page }) => {
    await page.setViewportSize({ width: viewport.width, height: viewport.height });
    await page.goto(prototypeUrl);
    await expect(page.getByRole("grid", { name: "Clips in suggested review order" })).toBeVisible();
    await expect(page.getByText(/Choose Keep, Highlight, or Reject/)).toBeVisible();
    await expectContained(page);

    await page.keyboard.press("d");
    await expect(page.getByRole("region", { name: "Selected clip detail" })).toBeVisible();
    await expect(page.getByRole("group", { name: "Clip decision" })).toBeVisible();
    await expectContained(page);
  });
}

test("keyboard decisions advance, clear, skip, and use standard undo", async ({ page }) => {
  await page.goto(prototypeUrl);
  await expect(page.locator("#selected-clip")).toHaveText("C2261");
  await expect(page.locator("#progress-label")).toHaveText("53 of 138 reviewed");

  await page.keyboard.press("ControlOrMeta+x");
  await expect(page.locator("#selected-clip")).toHaveText("C2261");
  await expect(page.locator("#progress-label")).toHaveText("53 of 138 reviewed");

  await page.keyboard.press("d");
  await page.keyboard.press("p");
  await expect(page.locator("#selected-clip")).toHaveText("C2262");
  await expect(page.locator("#progress-label")).toHaveText("54 of 138 reviewed");
  await expect(page.locator("#status-message")).toContainText("marked Keep");

  await page.keyboard.press("z");
  await expect(page.locator("#selected-clip")).toHaveText("C2262");
  await expect(page.locator("#progress-label")).toHaveText("54 of 138 reviewed");

  await page.keyboard.press("ControlOrMeta+z");
  await expect(page.locator("#selected-clip")).toHaveText("C2261");
  await expect(page.locator("#progress-label")).toHaveText("53 of 138 reviewed");
  await expect(page.locator("#decision-instruction")).toContainText("Undecided");

  await page.keyboard.press("ArrowUp");
  await page.keyboard.press("u");
  await expect(page.locator("#selected-clip")).toHaveText("C2260");
  await expect(page.locator("#progress-label")).toHaveText("52 of 138 reviewed");
  await expect(page.locator("#status-message")).toHaveText("C2260 returned to Undecided.");

  await page.keyboard.press("ControlOrMeta+z");
  await expect(page.locator("#selected-clip")).toHaveText("C2260");
  await expect(page.locator("#progress-label")).toHaveText("53 of 138 reviewed");
  await expect(page.locator("#decision-instruction")).toContainText("Keep");

  await page.keyboard.press("n");
  await expect(page.locator("#selected-clip")).toHaveText("C2261");
});

test("Grid selection, Detail playback controls, and disclosures are reachable", async ({ page }) => {
  await page.goto(prototypeUrl);
  await page.keyboard.press("ArrowRight");
  await expect(page.locator("#selected-clip")).toHaveText("C2262");
  await page.keyboard.press("Enter");
  await expect(page.locator("#monitor-clip")).toHaveText("C2262");

  await page.keyboard.press("l");
  await expect(page.locator("#status-message")).toContainText("Forward shuttle 1×");
  await page.keyboard.press("l");
  await expect(page.locator("#status-message")).toContainText("Forward shuttle 2×");
  await page.keyboard.press("k");
  await expect(page.locator("#status-message")).toHaveText("Playback stopped.");

  await page.keyboard.press("i");
  await expect(page.locator("#status-message")).toContainText("in set");
  await page.getByRole("button", { name: /Trim & Color/ }).click();
  await expect(page.getByRole("complementary", { name: "Trim and color" })).toBeVisible();
  await expect(page.getByText(/Source footage stays untouched/)).toBeVisible();

  await page.keyboard.press("?");
  await expect(page.getByRole("dialog", { name: "Keyboard reference" })).toBeVisible();
  await expect(page.getByText("Keep and advance")).toBeVisible();
});

test("compact Trim and Color keeps a preview above reachable controls", async ({ page }) => {
  await page.setViewportSize({ width: 720, height: 450 });
  await page.goto(prototypeUrl);
  await page.keyboard.press("d");
  await page.getByRole("button", { name: /Trim & Color/ }).click();

  const layout = await page.evaluate(() => {
    const monitor = document.querySelector(".monitor-shell").getBoundingClientRect();
    const panel = document.querySelector("#adjust-panel").getBoundingClientRect();
    return {
      monitorHeight: monitor.height,
      panelHeight: panel.height,
      panelBelowMonitor: panel.top >= monitor.bottom - 1,
      contextDisplay: getComputedStyle(document.querySelector(".context-bar")).display,
      dockDisplay: getComputedStyle(document.querySelector(".decision-dock")).display,
    };
  });

  expect(layout.monitorHeight).toBeGreaterThan(140);
  expect(layout.panelHeight).toBeGreaterThan(150);
  expect(layout.panelBelowMonitor).toBe(true);
  expect(layout.contextDisplay).toBe("none");
  expect(layout.dockDisplay).toBe("none");
  await expect(page.getByText(/Source footage stays untouched/)).toBeVisible();
  await expectContained(page);
});

test("event change exposes a new current event and progress", async ({ page }) => {
  await page.goto(prototypeUrl);
  await page.locator("#event-select").selectOption("bellPepper");
  await expect(page.locator("#selected-clip")).toHaveText("C1788");
  await expect(page.locator("#progress-label")).toHaveText("41 of 113 reviewed");
  await expect(page.locator("#status-message")).toContainText("Bell Pepper selected");
});
