import { expect, test } from "@playwright/test";

const prototypeUrl = "/prototype/desktop-ingest/";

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

async function expectReachable(page, locator) {
  await locator.scrollIntoViewIfNeeded();
  await expect(locator).toBeVisible();
  const box = await locator.boundingBox();
  const viewport = page.viewportSize();
  expect(box.x).toBeGreaterThanOrEqual(0);
  expect(box.x + box.width).toBeLessThanOrEqual(viewport.width + 1);
  expect(box.y).toBeGreaterThanOrEqual(0);
  expect(box.y + box.height).toBeLessThanOrEqual(viewport.height + 1);
}

for (const viewport of [
  { name: "desktop", width: 1440, height: 900 },
  { name: "minimum", width: 800, height: 600 },
  { name: "200-percent-effective", width: 720, height: 450 },
]) {
  test(`${viewport.name} keeps a local source, event, and primary action reachable`, async ({
    page,
  }) => {
    await page.setViewportSize({ width: viewport.width, height: viewport.height });
    await page.goto(`${prototypeUrl}?state=ready`);

    await expect(page.getByRole("heading", { name: "Add footage" })).toBeVisible();
    await expect(page.getByText("Local footage folder")).toBeVisible();
    await expect(page.getByText("/Users/operator/Media/Sunday Grass Tournament")).toBeVisible();
    await expect(page.getByLabel("Event name")).toHaveValue("Sunday Grass Tournament");
    await expect(page.getByText("Originals will be used in place")).toBeVisible();
    await expectReachable(
      page,
      page.getByRole("button", { name: "Analyze footage" }),
    );
    await expectHorizontallyContained(page);

    const layout = await page.evaluate(() => {
      const surface = document.querySelector(".work-surface").getBoundingClientRect();
      const source = document.querySelector(".source-panel").getBoundingClientRect();
      const event = document.querySelector(".event-panel").getBoundingClientRect();
      return {
        surfaceWidth: surface.width,
        viewportWidth: innerWidth,
        stacked: Math.abs(source.left - event.left) < 2,
      };
    });
    expect(layout.surfaceWidth).toBeLessThanOrEqual(layout.viewportWidth);
    expect(layout.stacked).toBe(viewport.width <= 900);
  });

  test(`${viewport.name} keeps removable-card transfer choices and action reachable`, async ({
    page,
  }) => {
    await page.setViewportSize({ width: viewport.width, height: viewport.height });
    await page.goto(`${prototypeUrl}?state=ready&source=card`);

    await expect(page.getByText("Removable camera card")).toBeVisible();
    await expect(page.getByRole("radio", { name: "Copy, verify, and analyze" })).toBeChecked();
    await expect(page.getByRole("radio", { name: "Analyze in place" })).toBeVisible();
    await expectReachable(
      page,
      page.getByRole("button", { name: "Copy, verify, and analyze" }),
    );
    await expectHorizontallyContained(page);
  });

  test(`${viewport.name} keeps recovery and completion handoff reachable`, async ({
    page,
  }) => {
    await page.setViewportSize({ width: viewport.width, height: viewport.height });
    await page.goto(`${prototypeUrl}?state=failed&source=card`);
    await expect(
      page.getByRole("heading", { name: "One original couldn’t be verified" }),
    ).toBeVisible();
    await expectReachable(
      page,
      page.getByRole("button", { name: "Retry C2364.MP4" }),
    );
    await expectHorizontallyContained(page);

    await page.getByLabel("Choose prototype state").selectOption("complete");
    await expectReachable(
      page,
      page.getByRole("button", { name: "Open Review" }),
    );
    await expectHorizontallyContained(page);
  });
}

test("a typical 1280 by 720 window shows the complete card choice and primary action", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.goto(`${prototypeUrl}?state=ready&source=card`);

  const primary = page.getByRole("button", { name: "Copy, verify, and analyze" });
  await expect(primary).toBeVisible();
  const primaryBox = await primary.boundingBox();
  expect(primaryBox.y + primaryBox.height).toBeLessThanOrEqual(720);
  await expect(page.getByText("Preparation setup · Ready")).toBeVisible();
  await expectHorizontallyContained(page);
});

test("idle names footage broadly and explains the source and authority boundary", async ({
  page,
}) => {
  await page.goto(prototypeUrl);

  await expect(page.getByRole("heading", { name: "Add footage" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Choose footage folder" })).toBeVisible();
  await expect(
    page.getByText("Camera card, copied card, or any local folder containing footage."),
  ).toBeVisible();
  const boundaries = page.getByRole("region", {
    name: "Source and editorial boundaries",
  });
  await expect(boundaries).toContainText("Local preparation");
  await expect(boundaries).toContainText("Originals unchanged");
  await expect(boundaries).toContainText("Nothing uploaded");
  await expect(boundaries).toContainText("You make every Review decision");
  await expect(page.getByRole("combobox", { name: "Add to event" })).toBeDisabled();
  await expect(page.getByRole("button", { name: "Analyze footage" })).toBeDisabled();
});

test("Command-O selects an ordinary local folder and infers an editable new event", async ({
  page,
}) => {
  await page.goto(prototypeUrl);
  await page.keyboard.press("ControlOrMeta+o");

  const eventTarget = page.getByRole("combobox", { name: "Add to event" });
  const eventName = page.getByRole("textbox", { name: "Event name" });
  await expect(eventTarget).toBeFocused();
  await expect(eventName).toHaveValue("Sunday Grass Tournament");
  await expect(page.getByText("/Users/operator/Media/Sunday Grass Tournament")).toBeVisible();
  await expect(page.getByRole("radio")).toHaveCount(0);

  await eventName.fill("Sunday Finals");
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.type("Sunday Finals — Court 2");
  await expect(eventName).toHaveValue("Sunday Finals — Court 2");
  await expect(page.locator("#event-context")).toHaveText("Sunday Finals — Court 2");
  await expect(page.getByRole("button", { name: "Analyze footage" })).toBeEnabled();
});

test("event assignment keeps one source batch distinct from its event", async ({ page }) => {
  await page.goto(`${prototypeUrl}?state=ready`);
  const eventTarget = page.getByRole("combobox", { name: "Add to event" });
  const eventName = page.getByRole("textbox", { name: "Event name" });

  await eventTarget.selectOption("existing");
  await expect(eventName).toHaveValue("Joliet Summer Tournament");
  await expect(eventName).toBeDisabled();
  await expect(page.getByText(/another source batch inside the existing event/)).toBeVisible();
  await expect(page.locator("#event-context")).toHaveText("Joliet Summer Tournament");

  await eventTarget.selectOption("new");
  await expect(eventName).toHaveValue("Sunday Grass Tournament");
  await expect(eventName).toBeEnabled();
  await expect(eventName).toBeFocused();
});

test("a removable card never copies implicitly and changing the choice updates the consequence", async ({
  page,
}) => {
  await page.goto(prototypeUrl);
  await page.getByLabel("Choose prototype source example").selectOption("card");
  await page.keyboard.press("ControlOrMeta+o");

  await expect(page.getByText("Removable camera card", { exact: true })).toBeVisible();
  await expect(page.getByText("/Volumes/UNTITLED/DCIM/100MSDCF")).toBeVisible();
  const copy = page.getByRole("radio", { name: "Copy, verify, and analyze" });
  const inPlace = page.getByRole("radio", { name: "Analyze in place" });
  await expect(copy).toBeChecked();
  await expect(page.locator(".transfer-option[data-selected='true'] small")).toContainText(
    "verifies every file",
  );
  await expect(page.getByRole("button", { name: "Copy, verify, and analyze" })).toBeVisible();

  await inPlace.check();
  await expect(inPlace).toBeChecked();
  await expect(page.getByRole("button", { name: "Analyze footage" })).toBeVisible();
  await expect(page.getByText(/Keep it connected for editor handoff/)).toBeVisible();
  await expect(page.locator("#status-message")).toContainText("analyze in place");
});

test("setup repair returns to the same card, transfer choice, and edited event", async ({
  page,
}) => {
  await page.goto(`${prototypeUrl}?state=ready&source=card`);
  const eventName = page.getByRole("textbox", { name: "Event name" });
  await eventName.fill("Sunday Finals — Court 2");

  await page.getByLabel("Choose prototype state").selectOption("setup");
  await expect(page.getByText("Preparation setup · Required")).toBeVisible();
  await page.getByRole("button", { name: "Fix preparation setup" }).click();

  const setup = page.getByRole("dialog", {
    name: "Choose where Film Room prepares local media",
  });
  await expect(setup).toBeVisible();
  await expect(setup.getByText("Sunday Finals — Court 2")).toBeVisible();
  await expect(page.getByLabel("Verified originals folder")).toBeFocused();
  await page.getByLabel("Verified originals folder").fill(
    "/Users/operator/Movies/Verified Originals",
  );
  await page.getByRole("button", { name: "Save setup and return" }).click();

  await expect(setup).toBeHidden();
  await expect(page.getByRole("textbox", { name: "Event name" })).toHaveValue(
    "Sunday Finals — Court 2",
  );
  await expect(page.getByText("/Volumes/UNTITLED/DCIM/100MSDCF")).toBeVisible();
  await expect(
    page.getByRole("radio", { name: "Copy, verify, and analyze" }),
  ).toBeChecked();
  await expect(page.getByText("Preparation setup · Ready")).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Copy, verify, and analyze" }),
  ).toBeFocused();
});

test("local-folder analysis exposes queued, running, and resumable states", async ({
  page,
}) => {
  await page.goto(`${prototypeUrl}?state=ready`);
  await page.getByRole("button", { name: "Analyze footage" }).click();

  const queuedHeading = page.getByRole("heading", {
    name: "Waiting to prepare Sunday Grass Tournament",
  });
  await expect(queuedHeading).toBeFocused();
  await expect(page.getByText(/source reference, transfer choice, and event are preserved/)).toBeVisible();

  const runningHeading = page.getByRole("heading", {
    name: "Preparing Sunday Grass Tournament",
  });
  await expect(runningHeading).toBeVisible({ timeout: 3_000 });
  await expect(runningHeading).toBeFocused();
  await expect(page.getByRole("progressbar", { name: "Preparation progress" })).toHaveAttribute(
    "value",
    "42",
  );
  await expect(page.locator(".stage-row[data-state='done']")).toHaveCount(1);

  await page.getByRole("button", { name: "Stop after current file" }).click();
  await expect(
    page.getByRole("heading", { name: "Preparation paused after Review copies" }),
  ).toBeFocused();
  await expect(page.getByText(/without reselecting the folder/)).toBeVisible();
  await page.getByRole("button", { name: "Resume analysis" }).click();
  await expect(runningHeading).toBeFocused();
});

test("verified camera-card transfer resumes without recopying completed files", async ({
  page,
}) => {
  await page.goto(`${prototypeUrl}?state=ready&source=card`);
  await page.getByRole("button", { name: "Copy, verify, and analyze" }).click();

  await expect(
    page.getByRole("heading", {
      name: "Waiting to copy and prepare Sunday Grass Tournament",
    }),
  ).toBeFocused();
  const runningHeading = page.getByRole("heading", {
    name: "Securing originals for Sunday Grass Tournament",
  });
  await expect(runningHeading).toBeVisible({ timeout: 3_000 });
  await expect(page.getByText("62 of 138 files verified · 24%")).toBeVisible();
  await expect(page.locator(".stage-row[data-state='current']")).toHaveCount(1);
  await expect(page.getByText("Copy & verify", { exact: true }).first()).toBeVisible();

  await page.getByRole("button", { name: "Pause after current file" }).click();
  await expect(
    page.getByRole("heading", { name: "Copy paused after 62 verified files" }),
  ).toBeFocused();
  await expect(page.getByText(/resume at file 63/)).toBeVisible();
  await page.getByRole("button", { name: "Reconnect and resume copy" }).click();
  await expect(runningHeading).toBeFocused();
  await expect(page.locator("#status-message")).toContainText("resumed at file 63");
});

test("verification failure preserves good copies and retries only the named file", async ({
  page,
}) => {
  await page.goto(`${prototypeUrl}?state=failed&source=card`);

  const heading = page.getByRole("heading", {
    name: "One original couldn’t be verified",
  });
  await expect(heading).toBeFocused();
  await expect(page.locator(".stage-row[data-state='failed']")).toHaveCount(1);
  await expect(page.getByText(/61 verified files remain preserved/)).toBeVisible();
  await expect(page.getByText(/removed only the incomplete copy/)).toBeVisible();

  await page.getByRole("button", { name: "Retry C2364.MP4" }).click();
  await expect(
    page.getByRole("heading", {
      name: "Securing originals for Sunday Grass Tournament",
    }),
  ).toBeFocused();
  await expect(page.locator("#status-message")).toContainText("other 61 verified files");
});

test("completion records source handling and can add another batch to the same event", async ({
  page,
}) => {
  await page.goto(`${prototypeUrl}?state=complete`);

  await expect(page.getByRole("button", { name: "Open Review" })).toBeFocused();
  await expect(page.getByText("1 source batch added")).toBeVisible();
  await expect(page.getByText("Local folder used in place")).toBeVisible();
  await expect(page.getByText(/selected folder is unchanged/i)).toBeVisible();
  await expect(page.getByText(/No editorial\s+decisions were made/)).toBeVisible();

  await page.getByRole("button", { name: "Add more footage" }).click();
  await expect(page.getByRole("heading", { name: "Add footage" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Choose footage folder" })).toBeFocused();
  await expect(page.locator("#event-context")).toHaveText("Sunday Grass Tournament");
  await expect(page.locator("#status-message")).toContainText(
    "another source batch to Sunday Grass Tournament",
  );
});

test("card-copy completion reports verified originals and unchanged source", async ({
  page,
}) => {
  await page.goto(`${prototypeUrl}?state=complete&source=card`);

  await expect(page.getByText("138 originals were copied and verified")).toBeVisible();
  await expect(page.getByText("Verified originals", { exact: true })).toBeVisible();
  await expect(page.getByText("Copied and verified", { exact: true })).toBeVisible();
  await expect(page.getByText(/camera card is unchanged/i)).toBeVisible();
});

test("the keyboard reference uses the general footage command and restores focus", async ({
  page,
}) => {
  await page.goto(prototypeUrl);
  await page.getByRole("button", { name: "Keys" }).focus();
  await page.keyboard.press("?");

  const dialog = page.getByRole("dialog", { name: "Ingest controls" });
  await expect(dialog).toBeVisible();
  await expect(dialog.getByText("Choose footage folder")).toBeVisible();
  await expect(dialog.getByText("Review playback, decision, trim, and grouping keys")).toBeVisible();
  await expect(dialog.getByText("Keep", { exact: true })).toHaveCount(0);
  await expect(dialog.getByText("Highlight", { exact: true })).toHaveCount(0);
  await expect(dialog.getByText("Reject", { exact: true })).toHaveCount(0);

  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
  await expect(page.getByRole("button", { name: "Keys" })).toBeFocused();
});
