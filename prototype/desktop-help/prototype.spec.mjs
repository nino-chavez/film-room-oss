import { expect, test } from "@playwright/test";

const prototypePath = "/prototype/desktop-help/";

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
  await expect(page.getByLabel("Film Room Help toolbar")).toBeVisible();
}

async function openData(page) {
  await page.locator('[data-topic="data"]').click();
  await expect(page.getByRole("heading", {
    name: "Choose the consequence first",
  })).toBeVisible();
}

test("orients Help around a question, local boundaries, and eight tasks", async ({
  page,
}) => {
  await openPrototype(page);

  await expect(page.getByRole("heading", {
    name: "Find an answer or recover safely",
  })).toBeVisible();
  await expect(page.getByRole("heading", {
    name: "What do you need to do?",
  })).toBeVisible();
  await expect(page.locator(".topic-item")).toHaveCount(8);
  await expect(page.locator("#topic-count")).toHaveText("8");
  await expect(page.locator(".boundary-note")).toContainText(
    "does not search the web, contact support, send diagnostics, inspect footage, or change your current work",
  );
  await expect(page.locator(".trust-line")).toContainText(
    "Restore and exit require explicit confirmation",
  );
});

test("contextual Review Help preserves the exact event, clip, and return", async ({
  page,
}) => {
  await openPrototype(page, "?from=review");

  await expect(page.locator("#header-return-label")).toHaveText(
    "Return to Review",
  );
  await expect(page.locator("#return-context-title")).toHaveText(
    "Event One 2026 · C2351",
  );
  await expect(page.locator("#return-context-copy")).toContainText(
    "decision, and Review position remain preserved",
  );
  await expect(page.getByRole("heading", {
    name: "Decide clips quickly; inspect only when needed",
  })).toBeVisible();
});

test("search filters tasks, Enter opens the first result, and no results recover", async ({
  page,
}) => {
  await openPrototype(page);

  const search = page.locator("#help-search");
  await search.fill("trim");
  await expect(page.locator(".topic-item")).toHaveCount(1);
  await expect(page.locator(".result-row")).toHaveCount(1);
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", {
    name: "Decide clips quickly; inspect only when needed",
  })).toBeVisible();

  await search.fill("upload athletes automatically");
  await expect(page.getByRole("heading", {
    name: "No Help topics match",
  })).toBeVisible();
  await page.locator("#clear-search").click();
  await expect(search).toBeFocused();
  await expect(page.locator(".topic-item")).toHaveCount(8);
});

test("Review and Inspect keys match the approved contract without retired peer modes", async ({
  page,
}) => {
  await openPrototype(page, "?from=review");

  const article = page.locator("#article-content");
  await expect(article).toContainText("P");
  await expect(article).toContainText("Keep");
  await expect(article).toContainText("H");
  await expect(article).toContainText("Highlight");
  await expect(article).toContainText("X");
  await expect(article).toContainText("Reject");
  await expect(article).toContainText("Next undecided");
  await expect(article).toContainText("Frame-step in Inspect");
  await expect(article).toContainText(
    "Set trim points on the playback timeline",
  );
  await expect(article).not.toContainText("Grid or Detail");
  await expect(article).not.toContainText("G / D");
});

test("recovery routes to owning surfaces and states the real support boundary", async ({
  page,
}) => {
  await openPrototype(page);
  await page.locator('[data-topic="recovery"]').click();

  await expect(page.getByRole("link", {
    name: "Open recent Activity",
  })).toHaveAttribute("href", "../desktop-activity/");
  await expect(page.getByRole("link", {
    name: "Open Settings",
  })).toHaveAttribute("href", "../desktop-settings/?state=machine-issue");
  await expect(page.locator(".attention-note")).toContainText(
    "No dedicated support channel",
  );
  await expect(page.locator(".attention-note")).toContainText(
    "nobody is on call",
  );
  await expect(page.locator("#article-content")).toContainText(
    "Do not send source footage by default",
  );
});

test("privacy and compatibility distinguish app data, chosen folders, and open gates", async ({
  page,
}) => {
  await openPrototype(page);
  await page.locator('[data-topic="privacy"]').click();

  await expect(page.locator(".ownership-list")).toContainText(
    "No account, hosted footage library, analytics SDK, crash upload",
  );
  await expect(page.locator(".attention-note")).toContainText(
    "Film Room never sends them itself",
  );

  await page.locator('[data-topic="compatibility"]').click();
  await expect(page.locator(".fact-list")).toContainText(
    "Apple silicon, macOS 12 or later",
  );
  await expect(page.locator(".fact-list")).toContainText(
    "No dedicated channel or response commitment",
  );
  await expect(page.locator(".boundary-note")).toContainText(
    "VoiceOver",
  );
});

test("Data and recovery separates export, backup, restore, and exit consequences", async ({
  page,
}) => {
  await openPrototype(page);
  await openData(page);

  await expect(page.locator(".data-action-list section")).toHaveCount(4);
  await expect(page.locator(".data-action-list")).toContainText(
    "Readable, not restorable",
  );
  await expect(page.locator(".data-action-list")).toContainText(
    "Replaces current state",
  );
  await expect(page.locator(".data-action-list")).toContainText(
    "Removes app-owned state",
  );
  await expect(page.getByRole("button", {
    name: "Download restorable backup",
  })).toBeVisible();
});

test("readable export and backup state their inclusions without changing current work", async ({
  page,
}) => {
  await openPrototype(page);
  await openData(page);

  await page.getByRole("button", {
    name: "Download readable JSON",
  }).click();
  await expect(page.locator("#status-message")).toContainText(
    "No source footage is included and nothing was sent",
  );

  await page.getByRole("button", {
    name: "Download restorable backup",
  }).click();
  await expect(page.locator("#backup-success")).toBeFocused();
  await expect(page.locator("#backup-success")).toContainText(
    "source footage not included",
  );
});

test("backup failure preserves the library and offers an adjacent retry", async ({
  page,
}) => {
  await openPrototype(page, "?state=backup-failure");

  await page.getByRole("button", {
    name: "Download restorable backup",
  }).click();
  const problem = page.locator("#backup-problem");
  await expect(problem).toBeFocused();
  await expect(problem).toContainText(
    "current library and Settings are unchanged",
  );
  await expect(page.getByRole("button", {
    name: "Try backup again",
  })).toBeVisible();
});

test("restore requires a backup and exact phrase, then cancellation restores focus", async ({
  page,
}) => {
  await openPrototype(page);
  await openData(page);
  await page.getByRole("button", { name: "Review restore" }).click();

  const restore = page.getByRole("button", {
    name: "Validate and restore",
  });
  await expect(restore).toBeDisabled();
  await page.getByRole("button", { name: "Choose backup…" }).click();
  await expect(page.locator("#restore-confirm")).toBeFocused();
  await page.locator("#restore-confirm").fill("restore");
  await expect(restore).toBeDisabled();
  await page.locator("#restore-confirm").fill("RESTORE");
  await expect(restore).toBeEnabled();
  await restore.click();

  const dialog = page.getByRole("dialog", {
    name: "Validate and restore this backup?",
  });
  await expect(dialog).toContainText(
    "save a rollback of current state",
  );
  await page.getByRole("button", { name: "Cancel" }).click();
  await expect(restore).toBeFocused();
  await expect(page.locator("#restore-success")).toHaveCount(0);
});

test("invalid restore confirms current state is unchanged", async ({ page }) => {
  await openPrototype(page, "?state=restore-invalid");

  await page.getByRole("button", {
    name: "Validate and restore",
  }).click();
  await page.getByRole("button", {
    name: "Restore library and Settings",
  }).click();
  const problem = page.locator("#restore-problem");
  await expect(problem).toBeFocused();
  await expect(problem).toContainText(
    "current library and Settings are confirmed unchanged",
  );
  await expect(page.getByRole("button", {
    name: "Choose another backup",
  })).toBeVisible();
});

test("active durable work blocks restore before any file or confirmation control", async ({
  page,
}) => {
  await openPrototype(page, "?state=active-jobs");

  await expect(page.locator("#active-work-problem")).toContainText(
    "2 queued or running jobs block restore",
  );
  await expect(page.getByRole("link", { name: "Open Activity" })).toBeVisible();
  await expect(page.locator("#restore-form")).toHaveCount(0);
  await expect(page.locator("#restore-confirm")).toHaveCount(0);
});

test("restore success names rollback, unchanged external files, and required restart", async ({
  page,
}) => {
  await openPrototype(page, "?state=restore-success");

  const success = page.locator("#restore-success");
  await expect(success).toContainText("rollback backup");
  await expect(success).toContainText(
    "Source footage and finished-work files were not changed",
  );
  await expect(page.getByRole("button", {
    name: "Quit Film Room",
  })).toBeVisible();
});

test("local-data exit names exact targets and cancellation restores focus", async ({
  page,
}) => {
  await openPrototype(page);
  await openData(page);
  await page.getByRole("button", {
    name: "Review local-data exit",
  }).click();

  await expect(page.locator(".scope-columns")).toContainText(
    "Film Room removes",
  );
  await expect(page.locator(".scope-columns")).toContainText(
    "Film Room never targets",
  );
  await expect(page.locator(".scope-columns")).toContainText(
    "Source footage or archive contents",
  );

  const exit = page.getByRole("button", {
    name: "Write package and remove local data",
  });
  await expect(exit).toBeDisabled();
  await page.locator("#exit-confirm").fill("DELETE LOCAL FILM ROOM DATA");
  await expect(exit).toBeEnabled();
  await exit.click();
  await expect(page.getByRole("dialog", {
    name: "Write the exit package and remove local data?",
  })).toContainText("Source footage, brand PNGs, finished work");
  await page.getByRole("button", { name: "Cancel" }).click();
  await expect(exit).toBeFocused();
});

test("exit failure prevents an immediate retry and exit success preserves external work", async ({
  page,
}) => {
  await openPrototype(page, "?state=exit-failure");

  await page.getByRole("button", {
    name: "Write package and remove local data",
  }).click();
  await page.getByRole("button", {
    name: "Write package and remove local data",
  }).last().click();
  const problem = page.locator("#exit-problem");
  await expect(problem).toBeFocused();
  await expect(problem).toContainText("deletion was not started");
  await expect(problem).toContainText("Do not retry immediately");

  await page.locator("#scenario-select").selectOption("exit-success");
  const success = page.locator("#exit-success");
  await expect(success).toContainText("Restorable exit package");
  await expect(success).toContainText(
    "Source footage, archive contents, brand PNGs, finished-work files, and the exit package remain unchanged",
  );
});

test("slash focuses search and Escape unwinds search and lifecycle without side effects", async ({
  page,
}) => {
  await openPrototype(page);

  await page.locator("#help-content").focus();
  await page.keyboard.press("/");
  await expect(page.locator("#help-search")).toBeFocused();
  await page.locator("#help-search").fill("backup");
  await page.keyboard.press("Escape");
  await expect(page.locator("#help-search")).toBeFocused();
  await expect(page.locator("#help-search")).toHaveValue("");

  await page.locator('[data-topic="data"]').click();
  await page.getByRole("button", { name: "Review restore" }).click();
  await page.locator("#help-content").focus();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("heading", {
    name: "Choose the consequence first",
  })).toBeVisible();
  await expect(page.locator("#status-message")).toContainText(
    "No state changed",
  );
});

for (const viewport of [
  { width: 1440, height: 900 },
  { width: 800, height: 600 },
  { width: 720, height: 450 },
]) {
  test(`keeps search, current topic, protected action, and return reachable at ${viewport.width}×${viewport.height}`, async ({
    page,
  }) => {
    await page.setViewportSize(viewport);
    await openPrototype(page, "?state=restore-invalid");

    const metrics = await page.evaluate(() => ({
      body: document.body.scrollWidth,
      document: document.documentElement.scrollWidth,
      viewport: window.innerWidth,
    }));
    expect(metrics.body).toBeLessThanOrEqual(metrics.viewport);
    expect(metrics.document).toBeLessThanOrEqual(metrics.viewport);

    await expect(page.locator("#header-return")).toBeVisible();
    await expect(page.locator("#help-search")).toBeVisible();
    await page.getByRole("button", {
      name: "Validate and restore",
    }).scrollIntoViewIfNeeded();
    await expect(page.getByRole("button", {
      name: "Validate and restore",
    })).toBeVisible();
    await page.getByRole("button", {
      name: "Validate and restore",
    }).click();
    await expect(page.getByRole("dialog", {
      name: "Validate and restore this backup?",
    })).toBeVisible();
    await page.getByRole("button", { name: "Cancel" }).click();
    await expect(page.getByRole("button", {
      name: "Validate and restore",
    })).toBeFocused();
  });
}
