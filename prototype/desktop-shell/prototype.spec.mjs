import { expect, test } from "@playwright/test";

const prototypePath = "/prototype/desktop-shell/";
const workflowDestinations = ["ingest", "review", "deliver", "handoff"];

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

async function openPrototype(page) {
  await page.goto(prototypePath);
  await expect(page.locator("header#app-toolbar")).toBeVisible();
  await expect(page.locator("#task-title")).toBeVisible();
}

function destinationButton(page, destination) {
  return page.locator(
    `#workflow-nav [data-destination="${destination}"]`,
  );
}

async function chooseDestination(page, destination) {
  const button = destination === "library"
    ? page.locator("#library-button")
    : destinationButton(page, destination);
  await button.click();
  await expect(page.locator("#prototype-destination")).toHaveValue(destination);
  await expect(button).toHaveAttribute("aria-current", "page");
}

async function expectReachable(page, locator) {
  await locator.scrollIntoViewIfNeeded();
  await expect(locator).toBeVisible();
  const box = await locator.boundingBox();
  const viewport = page.viewportSize();
  expect(box, "reachable control has a bounding box").not.toBeNull();
  expect(box.x).toBeGreaterThanOrEqual(-1);
  expect(box.x + box.width).toBeLessThanOrEqual(viewport.width + 1);
  expect(box.y).toBeGreaterThanOrEqual(-1);
  expect(box.y + box.height).toBeLessThanOrEqual(viewport.height + 1);
}

function rgbFromHex(hex) {
  const value = hex.trim().replace("#", "");
  const expanded = value.length === 3
    ? value.split("").map((part) => `${part}${part}`).join("")
    : value;
  return [
    Number.parseInt(expanded.slice(0, 2), 16),
    Number.parseInt(expanded.slice(2, 4), 16),
    Number.parseInt(expanded.slice(4, 6), 16),
  ];
}

function relativeLuminance(hex) {
  const channels = rgbFromHex(hex).map((channel) => {
    const normalized = channel / 255;
    return normalized <= 0.04045
      ? normalized / 12.92
      : ((normalized + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * channels[0] + 0.7152 * channels[1] +
    0.0722 * channels[2];
}

function contrastRatio(a, b) {
  const light = Math.max(relativeLuminance(a), relativeLuminance(b));
  const dark = Math.min(relativeLuminance(a), relativeLuminance(b));
  return (light + 0.05) / (dark + 0.05);
}

test("orients the operator with a skippable toolbar, scope, and current job", async ({
  page,
}) => {
  await openPrototype(page);

  const skip = page.locator("#skip-link");
  await page.keyboard.press("Tab");
  await expect(skip).toBeFocused();
  await expect(skip).toBeVisible();
  await page.keyboard.press("Enter");
  await expect(page.locator("#workspace-fixture")).toBeFocused();

  await expect(page.locator("#scope-control")).toBeVisible();
  await expect(page.locator("#task-title")).not.toHaveText("");
  await expect(page.locator("#settings-button")).toBeVisible();
  await expect(page.locator("#help-button")).toBeVisible();
  await expect(page.locator("#activity-toggle")).toBeVisible();
});

test("keeps the exact four-step workflow and separates Library", async ({
  page,
}) => {
  await openPrototype(page);

  const workflow = page.locator("#workflow-nav");
  await expect(workflow.locator("button")).toHaveCount(4);
  await expect(workflow.locator("button")).toHaveText([
    "Ingest",
    "Review",
    "Deliver",
    "Handoff",
  ]);
  await expect(workflow.locator("#library-button")).toHaveCount(0);
  await expect(page.locator("#library-button")).toHaveText("Library");

  for (const destination of workflowDestinations) {
    await chooseDestination(page, destination);
  }
  await chooseDestination(page, "library");
});

test("shares one event across Review, Deliver, and Handoff", async ({
  page,
}) => {
  await openPrototype(page);
  await chooseDestination(page, "review");

  const eventSelect = page.locator("#event-select");
  await expect(eventSelect).toBeVisible();
  const options = await eventSelect.locator("option").evaluateAll((items) =>
    items.map((item) => item.value).filter(Boolean)
  );
  expect(options.length).toBeGreaterThan(1);
  const chosenEvent = options.at(-1);
  await eventSelect.selectOption(chosenEvent);

  for (const destination of ["deliver", "handoff", "review"]) {
    await chooseDestination(page, destination);
    await expect(eventSelect).toHaveValue(chosenEvent);
  }
});

test("uses fixed draft and all-events scopes outside the shared event", async ({
  page,
}) => {
  await openPrototype(page);

  await chooseDestination(page, "ingest");
  await expect(page.locator("#scope-control")).toContainText(
    "New event · draft",
  );
  await expect(page.locator("#event-select")).toBeHidden();

  await chooseDestination(page, "library");
  await expect(page.locator("#scope-control")).toContainText("All events");
  await expect(page.locator("#event-select")).toBeHidden();
});

test("Settings and Help preserve a named contextual return", async ({ page }) => {
  await openPrototype(page);
  await chooseDestination(page, "review");

  const eventSelect = page.locator("#event-select");
  const chosenEvent = await eventSelect.locator("option").last().getAttribute(
    "value",
  );
  await eventSelect.selectOption(chosenEvent);

  await page.locator("#settings-button").click();
  await expect(page.locator("#prototype-destination")).toHaveValue("settings");
  await expect(page.locator("#return-context")).toBeVisible();
  await expect(page.locator("#return-context")).toContainText(
    "Return to Review",
  );
  await expect(page.locator("#return-context")).toContainText(
    await eventSelect.locator(`option[value="${chosenEvent}"]`).textContent(),
  );

  await page.locator("#prototype-destination").selectOption("review");
  await page.locator("#help-button").click();
  await expect(page.locator("#prototype-destination")).toHaveValue("help");
  await expect(page.locator("#return-context")).toBeVisible();
  await expect(page.locator("#return-context")).toContainText(
    "Return to Review",
  );
  await expect(page.locator("#return-context")).toContainText(
    await eventSelect.locator(`option[value="${chosenEvent}"]`).textContent(),
  );
});

test("destination changes put the current task in keyboard context", async ({
  page,
}) => {
  await openPrototype(page);

  for (const destination of [...workflowDestinations, "library"]) {
    await chooseDestination(page, destination);
    await expect(page.locator("#task-title")).toBeFocused();
  }
});

test("global shortcuts navigate without stealing native control keystrokes", async ({
  page,
}) => {
  await openPrototype(page);

  for (const [index, destination] of [
    [1, "ingest"],
    [2, "review"],
    [3, "deliver"],
    [4, "handoff"],
    [5, "library"],
  ]) {
    await page.locator("#task-title").focus();
    await page.keyboard.press(`ControlOrMeta+${index}`);
    await expect(page.locator("#prototype-destination")).toHaveValue(
      destination,
    );
    await expect(page.locator("#task-title")).toBeFocused();
  }

  await chooseDestination(page, "review");
  const eventSelect = page.locator("#event-select");
  await eventSelect.focus();
  await page.keyboard.press("ControlOrMeta+1");
  await expect(page.locator("#prototype-destination")).toHaveValue("review");
  await expect(eventSelect).toBeFocused();
  await page.keyboard.press("ControlOrMeta+,");
  await expect(page.locator("#prototype-destination")).toHaveValue("review");
  await expect(eventSelect).toBeFocused();
  await page.keyboard.press("ControlOrMeta+Shift+Slash");
  await expect(page.locator("#prototype-destination")).toHaveValue("review");
  await expect(eventSelect).toBeFocused();

  await page.locator("#task-title").focus();
  await page.keyboard.press("ControlOrMeta+,");
  await expect(page.locator("#prototype-destination")).toHaveValue("settings");
  await page.locator("#prototype-destination").selectOption("review");
  await page.locator("#task-title").focus();
  await page.keyboard.press("ControlOrMeta+Shift+Slash");
  await expect(page.locator("#prototype-destination")).toHaveValue("help");
});

test("Activity expands, closes with Escape, restores focus, and names attention", async ({
  page,
}) => {
  await openPrototype(page);

  const toggle = page.locator("#activity-toggle");
  const panel = page.locator("#activity-panel");
  await expect(toggle).toHaveAttribute("aria-expanded", "false");
  await expect(panel).toBeHidden();

  await toggle.click();
  await expect(toggle).toHaveAttribute("aria-expanded", "true");
  await expect(panel).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(toggle).toHaveAttribute("aria-expanded", "false");
  await expect(panel).toBeHidden();
  await expect(toggle).toBeFocused();
  await expect(page.locator("#prototype-activity")).toHaveValue("running");

  await page.locator("#prototype-activity").selectOption("attention");
  await expect(toggle).toContainText("Needs attention");
  await expect(toggle).toHaveAttribute("data-state", "attention");
});

test("active, scope, focus, and attention roles remain textual and programmatic", async ({
  page,
}) => {
  await openPrototype(page);
  await chooseDestination(page, "deliver");

  await expect(destinationButton(page, "deliver")).toContainText("Deliver");
  await expect(destinationButton(page, "deliver")).toHaveAttribute(
    "aria-current",
    "page",
  );
  await expect(page.locator("#scope-control")).not.toHaveText("");

  await page.locator("#prototype-activity").selectOption("attention");
  await expect(page.locator("#activity-toggle")).toContainText(
    "Needs attention",
  );
  await page.locator("#settings-button").focus();
  await expect(page.locator("#settings-button")).toBeFocused();
});

test("candidate color roles meet their declared text and boundary contrast floors", async ({
  page,
}) => {
  await openPrototype(page);
  const roles = await page.evaluate(() => {
    const style = getComputedStyle(document.documentElement);
    const value = (name) => style.getPropertyValue(name).trim();
    return {
      canvas: value("--canvas"),
      toolbar: value("--toolbar"),
      pane: value("--pane"),
      surface: value("--surface"),
      raised: value("--raised"),
      text: value("--text"),
      secondary: value("--text-secondary"),
      quiet: value("--text-quiet"),
      accent: value("--accent"),
      onAccent: value("--on-accent"),
      positive: value("--status-positive"),
      attention: value("--status-attention"),
      danger: value("--status-danger"),
    };
  });

  for (const background of [
    roles.canvas,
    roles.toolbar,
    roles.pane,
    roles.surface,
    roles.raised,
  ]) {
    expect(contrastRatio(roles.text, background)).toBeGreaterThanOrEqual(4.5);
  }
  for (const foreground of [roles.secondary, roles.quiet]) {
    for (const background of [roles.pane, roles.surface, roles.raised]) {
      expect(contrastRatio(foreground, background)).toBeGreaterThanOrEqual(4.5);
    }
  }
  expect(contrastRatio(roles.onAccent, roles.accent)).toBeGreaterThanOrEqual(
    4.5,
  );
  for (const state of [roles.positive, roles.attention, roles.danger]) {
    expect(contrastRatio(state, roles.pane)).toBeGreaterThanOrEqual(4.5);
  }
  for (const background of [
    roles.canvas,
    roles.toolbar,
    roles.pane,
    roles.surface,
    roles.raised,
  ]) {
    expect(contrastRatio(roles.accent, background)).toBeGreaterThanOrEqual(3);
  }
});

for (const viewport of [
  { width: 1440, height: 900 },
  { width: 800, height: 600 },
  { width: 720, height: 450 },
]) {
  test(`keeps shell controls reachable without page overflow at ${viewport.width}×${viewport.height}`, async ({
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

    for (const destination of workflowDestinations) {
      await expectReachable(page, destinationButton(page, destination));
    }
    for (const selector of [
      "#library-button",
      "#settings-button",
      "#help-button",
      "#activity-toggle",
    ]) {
      await expectReachable(page, page.locator(selector));
    }

    await chooseDestination(page, "review");
    await expectReachable(page, page.locator("#scope-control"));
    await expectReachable(page, page.locator("#event-select"));
    await expectReachable(page, page.locator("#task-title"));

    await page.locator("#activity-toggle").click();
    await expect(page.locator("#activity-panel")).toBeVisible();
  });
}
