#!/usr/bin/env node
"use strict";

/**
 * Packaged-browser acceptance encounter for Decision 0046.
 *
 * The fixture and every job mutation are isolated by
 * run_native_handoff_workspace.py. This checks the staged production surface;
 * it does not claim a real editor import, a native picker encounter, or human
 * comprehension.
 */

const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const { chromium } = require("playwright");

const baseURL = process.env.FILMROOM_AUDIT_URL;
const db = process.env.FILMROOM_AUDIT_DB;
const handoffDestination = process.env.FILMROOM_AUDIT_HANDOFF_DESTINATION;
const portableDestination = process.env.FILMROOM_AUDIT_PORTABLE_DESTINATION;
const chrome = process.env.FILMROOM_AUDIT_CHROME ||
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";

for (const [name, value] of Object.entries({
  FILMROOM_AUDIT_URL: baseURL,
  FILMROOM_AUDIT_DB: db,
  FILMROOM_AUDIT_HANDOFF_DESTINATION: handoffDestination,
  FILMROOM_AUDIT_PORTABLE_DESTINATION: portableDestination,
})) assert(value, `${name} is required`);

function mutateJobs(state) {
  const code = String.raw`
import argparse, json, pathlib, shutil, sqlite3, sys
db, state, destination, portable_destination = sys.argv[1:5]
con = sqlite3.connect(db)
con.execute("DELETE FROM jobs WHERE type IN ('workbench', 'handoff_package')")
con.commit()
con.close()
destination_path = pathlib.Path(destination)
portable_destination_path = pathlib.Path(portable_destination)
for parent in (destination_path, portable_destination_path):
    for prior in parent.glob("Native Editor Audit — editor handoff--*"):
        shutil.rmtree(prior, ignore_errors=True)
if state != "none":
    mode = "portable" if state == "portable-complete" else "local"
    selected_destination = (
        portable_destination if mode == "portable" else destination
    )
    package_id = "20990101T000000Z-0123456789"
    root = pathlib.Path(selected_destination) / (
        "Native Editor Audit — editor handoff--" + package_id
    )
    manifest = {
        "contract": "desktop-handoff-v1",
        "event": "Native Editor Audit",
        "mode": mode,
        "package_id": package_id,
        "package_name": "Native Editor Audit — editor handoff",
        "destination_parent": selected_destination,
        "final_path": str(root),
        "manifest_digest": "fixture-digest",
        "organization": {
            "highlights": True,
            "matches": True,
            "confirmed_tags": True,
        },
        "media": {
            "total": 2, "keep": 1, "highlight": 1, "verified": False
        },
        "counts": {
            "media_entries": 2,
            "unique_sources": 1,
            "decision_rows": 3,
            "keep": 1,
            "highlight": 1,
            "reject": 1,
            "undecided_excluded": 96,
        },
        "decision_rows": 3,
        "reject_rows": 1,
    }
    if state in {"stale", "complete", "portable-complete"}:
        sys.path.insert(0, str(pathlib.Path.cwd() / "pipeline"))
        import handoff_package, jobs
        prepared = {
            "event": "Native Editor Audit",
            "mode": mode,
            "destination": selected_destination,
            "package_name": "Native Editor Audit — editor handoff",
            "include_highlights": True,
            "include_matches": True,
            "include_tags": True,
            "package_id": package_id,
        }
        errors = jobs._handoff_package_pre(prepared, pathlib.Path(db))
        if errors:
            raise RuntimeError("; ".join(errors))
        manifest = prepared["manifest"]
        root = handoff_package.build(argparse.Namespace(
            db=pathlib.Path(db), job_id=None, job_manifest=manifest,
        ))
    values = {
        "stale": ("done", "verify", "2 references complete",
                  "2000-01-01 00:00:00", "2000-01-01 00:01:00"),
        "running": ("running", "reference", "EDITOR-003.MP4",
                    "2099-01-01 00:00:00", None),
        "failed": ("failed", "reference", "EDITOR-003.MP4 is not available locally",
                   "2099-01-01 00:00:00", "2099-01-01 00:01:00"),
        "complete": ("done", "verify", "2 references complete",
                     "2099-01-01 00:00:00", "2099-01-01 00:01:00"),
        "portable-complete": ("done", "verify", "1 original copied and verified",
                              "2099-01-01 00:00:00", "2099-01-01 00:01:00"),
    }
    status, stage, detail, started, finished = values[state]
    total_n = (
        manifest["counts"]["unique_sources"]
        if mode == "portable"
        else manifest["counts"]["media_entries"]
    )
    done_n = (
        total_n if state in {"stale", "complete", "portable-complete"}
        else (1 if state == "running" else 0)
    )
    con = sqlite3.connect(db)
    con.execute(
        """INSERT INTO jobs
           (type,event,args,status,stage,detail,total_n,done_n,
            created_at,started_at,finished_at)
           VALUES ('handoff_package','Native Editor Audit',?,?,?,?,?,?,
                   '2099-01-01 00:00:00',?,?)""",
        (
            json.dumps({
                "event": "Native Editor Audit",
                "mode": mode,
                "destination": selected_destination,
                "package_name": "Native Editor Audit — editor handoff",
                "manifest": manifest,
            }),
            status,
            stage,
            detail,
            total_n,
            done_n,
            started,
            finished,
        ),
    )
    if state == "stale":
        clip_id = con.execute(
            "SELECT id FROM clips WHERE label = 'EDITOR-001'"
        ).fetchone()[0]
        con.execute(
            """INSERT INTO reviews
               (clip_id, queue, decision, rationale, decided_at)
               VALUES (?, 'reel', 'keep', 'changed after package',
                       '2099-01-01 00:03:00')""",
            (clip_id,),
        )
    con.commit()
    con.close()
`;
  execFileSync(
    "python3",
    ["-c", code, db, state, handoffDestination, portableDestination],
    { stdio: "inherit" },
  );
}

function mutateReviews(state) {
  const code = String.raw`
import sqlite3, sys
db, state = sys.argv[1:3]
con = sqlite3.connect(db)
clip_ids = [row[0] for row in con.execute(
    """SELECT c.id FROM clips c JOIN sources s ON s.id = c.source_id
       WHERE s.event_name = 'Native Editor Audit'"""
)]
if clip_ids:
    marks = ",".join("?" for _ in clip_ids)
    con.execute(f"DELETE FROM reviews WHERE clip_id IN ({marks})", clip_ids)
def add(label, decision):
    clip_id = con.execute("SELECT id FROM clips WHERE label = ?", (label,)).fetchone()[0]
    con.execute(
        """INSERT INTO reviews (clip_id, queue, decision, rationale, decided_at)
           VALUES (?, 'reel', ?, 'synthetic handoff contract',
                   '2026-07-28 10:00:00')""",
        (clip_id, decision),
    )
if state == "default":
    add("EDITOR-001", "keep")
    add("EDITOR-003", "pick")
    add("GRID-001", "reject")
elif state == "reject-only":
    add("GRID-001", "reject")
con.execute("DELETE FROM jobs WHERE type IN ('workbench', 'handoff_package')")
con.commit()
con.close()
`;
  execFileSync("python3", ["-c", code, db, state], { stdio: "inherit" });
}

function clearEventSubstrate() {
  const code = String.raw`
import sqlite3, sys
con = sqlite3.connect(sys.argv[1])
for table in ("jobs", "events", "features", "reviews", "clips", "sources"):
    con.execute(f"DELETE FROM {table}")
con.commit()
con.close()
`;
  execFileSync("python3", ["-c", code, db], { stdio: "inherit" });
}

function insertLinkedRetryFixture(priorId) {
  const code = String.raw`
import sqlite3, sys
con = sqlite3.connect(sys.argv[1])
prior_id = int(sys.argv[2])
prior = con.execute("SELECT event,args FROM jobs WHERE id = ?", (prior_id,)).fetchone()
cur = con.execute(
    """INSERT INTO jobs (type,event,args,retry_of,status,created_at)
       VALUES ('handoff_package',?,?,?,'queued','2099-01-01 00:02:00')""",
    (prior[0], prior[1], prior_id),
)
con.commit()
print(cur.lastrowid)
con.close()
`;
  return Number(execFileSync(
    "python3",
    ["-c", code, db, String(priorId)],
    { encoding: "utf8" },
  ).trim());
}

function retryLink(jobId) {
  const code = String.raw`
import sqlite3, sys
con = sqlite3.connect(sys.argv[1])
row = con.execute("SELECT retry_of FROM jobs WHERE id = ?", (int(sys.argv[2]),)).fetchone()
print("" if row is None or row[0] is None else row[0])
con.close()
`;
  return Number(execFileSync(
    "python3",
    ["-c", code, db, String(jobId)],
    { encoding: "utf8" },
  ).trim());
}

async function noHorizontalOverflow(page, label) {
  const dimensions = await page.evaluate(() => ({
    viewport: document.documentElement.clientWidth,
    document: document.documentElement.scrollWidth,
    body: document.body.scrollWidth,
  }));
  assert(dimensions.document <= dimensions.viewport,
    `${label}: document overflow ${JSON.stringify(dimensions)}`);
  assert(dimensions.body <= dimensions.viewport,
    `${label}: body overflow ${JSON.stringify(dimensions)}`);
}

async function visibleBox(locator, label) {
  await locator.waitFor({ state: "visible" });
  const box = await locator.boundingBox();
  assert(box && box.width > 0 && box.height > 0,
    `${label}: expected non-zero visible geometry`);
  return box;
}

async function noInnerOverflow(locator, label) {
  const dimensions = await locator.evaluate(element => ({
    client: element.clientWidth,
    scroll: element.scrollWidth,
  }));
  assert(dimensions.scroll <= dimensions.client + 1,
    `${label}: inner overflow ${JSON.stringify(dimensions)}`);
}

async function openHandoff(page, runtimeErrors = []) {
  await page.goto(`${baseURL}/?start=handoff`, { waitUntil: "networkidle" });
  try {
    await page.locator("#handoff").waitFor({ state: "visible", timeout: 8_000 });
  } catch (error) {
    const diagnostic = await page.evaluate(() => ({
      active: document.querySelector("section.on")?.id || null,
      bootError: document.querySelector("#booterr")?.innerText || "",
      handoffProblem: document.querySelector("#h-prob")?.innerText || "",
      title: document.title,
    }));
    throw new Error(
      `${error.message}\nHandoff entry diagnostic: ` +
      JSON.stringify({ ...diagnostic, runtimeErrors }, null, 2),
    );
  }
  await page.waitForFunction(() => {
    const layout = document.querySelector(".handoff2-layout");
    const prerequisite = document.querySelector("#handoff-prerequisite");
    return Boolean(layout?.offsetParent || prerequisite?.offsetParent);
  });
  assert.equal(await page.locator("#booterr").count(), 0);
}

async function selectTarget(page, target) {
  const choice = page.locator(
    `.handoff2-target-choice[data-handoff-target="${target}"]`,
  );
  await choice.click();
  await page.waitForFunction(selected =>
    document.activeElement?.dataset.handoffTarget === selected, target);
  assert.equal(await choice.getAttribute("aria-current"), "true");
  await page.waitForFunction(() =>
    document.querySelector("#handoff-primary-action")?.textContent?.trim()
      !== "Checking exact package");
}

async function assertState(page, state, text) {
  const banner = page.locator(`#handoff-state[data-state="${state}"]`);
  await banner.waitFor({ state: "visible" });
  assert.match(await banner.innerText(), text);
  return banner;
}

(async () => {
  mutateJobs("none");
  const browser = await chromium.launch({
    headless: true,
    executablePath: chrome,
  });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  await context.addInitScript(selectedPath => {
    Object.defineProperty(window, "__TAURI__", {
      configurable: true,
      value: {
        dialog: {
          open: async options => {
            window.__filmroomHandoffPickerOptions = options;
            return selectedPath;
          },
        },
        webview: {
          getCurrentWebview: () => ({
            onDragDropEvent: async () => () => {},
          }),
        },
      },
    });
  }, portableDestination);
  const page = await context.newPage();
  const runtimeErrors = [];
  const entrySideEffects = [];
  const downloads = [];
  let entryOpen = true;
  page.on("pageerror", error => runtimeErrors.push(error.message));
  page.on("console", message => {
    if (message.type() === "error" && !message.text().includes("404 (Not Found)"))
      runtimeErrors.push(message.text());
  });
  page.on("download", download => downloads.push(download.suggestedFilename()));
  page.on("request", request => {
    if (!entryOpen) return;
    const path = new URL(request.url()).pathname;
    const workPath = [
      "/api/jobs",
      "/api/reveal",
      "/api/export/clipmap",
      "/api/handoff",
    ].some(prefix => path.startsWith(prefix));
    const readOnlyPreparation = path === "/api/handoff/prepare";
    if (workPath && !readOnlyPreparation && (request.method() !== "GET" ||
        path.startsWith("/api/export/clipmap"))) {
      entrySideEffects.push(`${request.method()} ${path}`);
    }
  });

  try {
    await openHandoff(page, runtimeErrors);
    await page.waitForTimeout(300);
    entryOpen = false;

    // Entry is inspectable and side-effect free.
    assert.deepEqual(entrySideEffects, [],
      "opening Handoff must not build, copy, export, repair, or reveal anything");
    assert.deepEqual(downloads, []);
    assert.equal(await page.getByRole("heading", {
      name: "Prepare work for an editor",
    }).count(), 1);
    assert.equal(await page.locator(".brand-mark").count(), 1);
    assert.equal(await page.locator(".handoff2-target-choice").count(), 2);
    assert.equal(await page.locator(
      '.handoff2-target-choice[data-handoff-target="local"]',
    ).getAttribute("aria-current"), "true");
    assert.match(await page.locator("#handoff").innerText(),
      /Opening (this screen starts no work|Handoff performed no build, copy, export, or repair)/i);
    assert.match(await page.locator("#handoff-state").innerText(),
      /96 clips remain undecided/i);
    const entryPreview = page.locator("#handoff-item-preview");
    assert.match(await entryPreview.innerText(), /^Media\b/i);
    assert.equal(await page.locator(".handoff2-preview-clip").count(), 2);
    await visibleBox(entryPreview, "entry package preview");
    await visibleBox(
      page.locator(".handoff2-preview-clip").first(),
      "entry representative clip",
    );
    const entrySpacing = await page.evaluate(() => {
      const shell = getComputedStyle(document.querySelector(".handoff2-shell"));
      const target = getComputedStyle(
        document.querySelector(".handoff2-target-choice"),
      );
      return {
        shellTop: Number.parseFloat(shell.paddingTop),
        targetTop: Number.parseFloat(target.paddingTop),
        targetGap: target.gap,
      };
    });
    assert(entrySpacing.shellTop > 0, "Handoff shell spacing token did not resolve");
    assert(entrySpacing.targetTop > 0, "target choice spacing token did not resolve");
    assert.notEqual(entrySpacing.targetGap, "normal",
      "target choice gap token did not resolve");

    // The target is the first material choice and consequences are explicit.
    assert.equal(await page.locator("#handoff-package-title").innerText(),
      "Local editor package");
    assert.match(await page.locator("#handoff-utility").innerText(),
      /recorded source folders remain mounted/i);
    assert.match(await page.locator("#handoff-utility").innerText(),
      /Media is not copied/i);
    assert.match(await page.locator("#handoff-destination-note").innerText(),
      /Final package: .*--\d{8}T\d{6}Z-[0-9a-f]{10}/i);

    await selectTarget(page, "portable");
    assert.equal(await page.locator("#handoff-package-title").innerText(),
      "Portable editor package");
    const portableText = await page.locator("#handoff-utility").innerText();
    assert.match(portableText, /copy/i);
    assert.match(portableText, /verif/i);
    assert.match(portableText, /local folder or attached drive/i);
    assert.match(portableText, /Nothing uploads or sends automatically/i);
    const chooser = page.getByRole("button", {
      name: "Choose portable destination",
    });
    await chooser.click();
    await page.waitForFunction(() =>
      document.querySelector("#handoff-primary-action")?.textContent?.trim()
        !== "Checking exact package");
    assert.match(await page.locator("#handoff-utility").innerText(),
      new RegExp(portableDestination.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")));
    const pickerOptions = await page.evaluate(
      () => window.__filmroomHandoffPickerOptions);
    assert.equal(pickerOptions.multiple, false);
    assert.equal(pickerOptions.directory, true);
    assert.match(await page.locator("#handoff-primary-action").innerText(),
      /Copy 1 unique media file \+ handoff data/i);

    // One unified package distinguishes copied/referenced media from maps.
    assert.equal(await page.locator(".handoff2-package-panel").count(), 1);
    assert.equal(await page.locator(".handoff2-package-item").count(), 7);
    const packageText = await page.locator(".handoff2-package-panel").innerText();
    for (const content of [
      "Media",
      "Selections / Highlights",
      "Selections / By match",
      "Selections / Confirmed tags",
      "clip-map-v",
      "edit-plan-v",
      "README",
    ]) assert(packageText.includes(content), `missing package content: ${content}`);
    const membership = await page.locator("#handoff-membership").innerText();
    assert.match(membership, /2 media clip entries/i);
    assert.match(membership, /1 unique source file/i);
    assert.match(membership, /1 Keep \+ 1 Highlight/i);
    assert.match(membership, /3 decision records/i);
    assert.match(membership, /1 Reject row/i);
    assert.match(membership, /Reject.*(not|never).*media/is);
    for (const option of ["highlights", "matches", "tags"]) {
      const checkbox = page.locator(`[data-handoff-option="${option}"]`);
      await checkbox.uncheck();
      assert.equal(await page.locator("#handoff-membership").innerText(), membership,
        `${option}: organization changed package membership`);
      assert.equal(await page.locator(
        `.handoff2-package-item[data-handoff-item="${option}"]`,
      ).getAttribute("data-included"), "false");
      await checkbox.check();
      assert.equal(await page.locator("#handoff-membership").innerText(), membership,
        `${option}: restoring organization changed package membership`);
    }

    await page.locator(
      '.handoff2-package-item[data-handoff-item="tags"]',
    ).click();
    const tagPreview = await page.locator("#handoff-item-preview").innerText();
    assert.match(tagPreview, /operator-confirmed/i);
    assert.match(tagPreview, /detector-only/i);
    assert.match(tagPreview, /(excluded|not editor truth)/i);

    await page.locator(
      '.handoff2-package-item[data-handoff-item="readme"]',
    ).click();
    const readme = await page.locator("#handoff-item-preview").innerText();
    assert.match(readme, /no timeline or editor project/i);
    assert.match(readme, /nothing (is )?uploaded, sent, opened, or received automatically/i);
    assert.doesNotMatch(readme,
      /(Create|Generated?) (a )?(Premiere|Resolve|Final Cut|editor) project/i);
    assert.doesNotMatch(readme, /(Upload|Send) (the )?package/i);

    // Keyboard ownership, focus return, and the bounded primary shortcut.
    await selectTarget(page, "local");
    const local = page.locator(
      '.handoff2-target-choice[data-handoff-target="local"]',
    );
    await local.focus();
    await page.keyboard.press("ArrowDown");
    const portable = page.locator(
      '.handoff2-target-choice[data-handoff-target="portable"]',
    );
    assert.equal(await portable.getAttribute("aria-current"), "true");
    assert.equal(await portable.evaluate(element => element === document.activeElement), true);

    const media = page.locator(
      '.handoff2-package-item[data-handoff-item="media"]',
    );
    await media.click();
    await page.keyboard.press("Space");
    const previewDialog = page.locator("#handoff-preview");
    assert.equal(await previewDialog.isVisible(), true);
    assert.match(await page.locator("#handoff-preview-title").innerText(),
      /EDITOR-(001|003)/);
    await page.keyboard.press("Escape");
    assert.equal(await previewDialog.isHidden(), true);
    assert.equal(await media.evaluate(element => element === document.activeElement), true);
    await page.keyboard.press("ArrowDown");
    const highlights = page.locator(
      '.handoff2-package-item[data-handoff-item="highlights"]',
    );
    assert.equal(await highlights.getAttribute("aria-selected"), "true");
    assert.equal(await highlights.evaluate(element => element === document.activeElement), true);

    await page.keyboard.press("?");
    const keys = page.locator("#handoff-keys");
    assert.equal(await keys.isVisible(), true);
    assert.match(await keys.innerText(),
      /(Run|Activate) the current (explicit )?package action/i);
    await page.keyboard.press("Escape");
    assert.equal(await keys.isHidden(), true);
    assert.equal(await highlights.evaluate(element => element === document.activeElement), true);

    await selectTarget(page, "local");
    const primary = page.locator("#handoff-primary-action");
    await primary.evaluate(button => {
      window.__handoffPrimaryClicks = 0;
      button.addEventListener("click", event => {
        window.__handoffPrimaryClicks += 1;
        event.preventDefault();
        event.stopImmediatePropagation();
      }, { capture: true });
    });
    await page.getByRole("heading", {
      name: "Prepare work for an editor",
    }).focus();
    await page.keyboard.press("Control+Enter");
    assert.equal(await page.evaluate(() => window.__handoffPrimaryClicks), 1);

    // Leaving and returning keeps the current Handoff draft and useful focus.
    await page.locator("#handoff-package-name").fill("Native Editor Return Draft");
    const readmeItem = page.locator(
      '.handoff2-package-item[data-handoff-item="readme"]',
    );
    await readmeItem.click();
    await page.locator('nav.shell-nav button[data-v="review"]').click();
    await page.locator('nav.shell-nav button[data-v="handoff"]').click();
    await page.waitForFunction(() =>
      document.querySelector("#handoff-package-name")?.value
        === "Native Editor Return Draft");
    assert.equal(await readmeItem.getAttribute("aria-selected"), "true");
    assert.equal(await readmeItem.evaluate(element => element === document.activeElement), true);

    // Prerequisite states are distinct, actionable, and never expose a package action.
    mutateReviews("none");
    await openHandoff(page, runtimeErrors);
    assert.match(await page.locator("#handoff-prerequisite").innerText(),
      /No latest Keep, Highlight, or Reject decisions/i);
    assert.equal(await page.locator("#handoff-primary-action").isVisible(), false);
    assert.equal(await page.getByRole("button", { name: "Open Review" }).count(), 1);
    mutateReviews("reject-only");
    await openHandoff(page, runtimeErrors);
    assert.match(await page.locator("#handoff-prerequisite").innerText(),
      /No usable media.*1 reviewed decision row.*1 Reject/is);
    assert.equal(await page.locator("#handoff-primary-action").isVisible(), false);
    mutateReviews("default");
    await openHandoff(page, runtimeErrors);
    await assertState(page, "incomplete", /96 clips remain undecided/i);
    assert.equal(await page.getByRole("button", { name: "Open Review" }).count(), 1);
    assert.equal(await page.locator("#handoff-primary-action").isVisible(), true);
    await page.locator("#handoff-package-name").fill(
      "Native Editor Audit — editor handoff",
    );
    await page.waitForFunction(() =>
      document.querySelector("#handoff-primary-action")?.textContent?.trim()
        !== "Checking exact package");

    // Existing package and durable job states retain exact recovery at the
    // point of consequence. Reloading each state must still perform no work.
    for (const state of ["stale", "running", "failed", "complete"]) {
      mutateJobs(state);
      entryOpen = true;
      entrySideEffects.length = 0;
      await openHandoff(page, runtimeErrors);
      await page.waitForTimeout(200);
      entryOpen = false;
      assert.deepEqual(entrySideEffects, [], `${state}: entry started work`);

      if (state === "stale") {
        await assertState(page, "stale", /existing package.*remains usable/is);
        assert.match(await page.locator("#handoff-primary-action").innerText(),
          /Build updated reference package/i);
      } else if (state === "running") {
        await assertState(page, "building", /EDITOR-003\.MP4/i);
        const localTarget = page.locator(
          '.handoff2-target-choice[data-handoff-target="local"]',
        );
        const portableTarget = page.locator(
          '.handoff2-target-choice[data-handoff-target="portable"]',
        );
        assert.equal(await localTarget.isDisabled(), true);
        assert.equal(await portableTarget.isDisabled(), true);
        await portableTarget.evaluate(button => button.click());
        assert.equal(await localTarget.getAttribute("aria-current"), "true");
        assert.equal(await page.locator("#handoff-package-title").innerText(),
          "Local editor package");
        assert.match(await page.locator("#handoff-state-heading").innerText(),
          /Building source references/i);
        assert.match(await page.locator(".handoff2-generation-state").innerText(),
          /Closing the window does not erase the job/i);
      } else if (state === "failed") {
        await assertState(page, "failed", /EDITOR-003\.MP4.*not available/is);
        assert.match(await page.locator("#handoff-primary-action").innerText(),
          /Retry from EDITOR-003/i);
        assert.match(await page.locator(".handoff2-generation-state").innerText(),
          /(completed|previous usable package).*preserved/is);
        let retriedRequest = "";
        let retriedJobId = 0;
        await page.route("**/api/jobs/*/retry", async route => {
          retriedRequest = new URL(route.request().url()).pathname;
          const priorId = Number(retriedRequest.match(/\/jobs\/(\d+)\/retry$/)?.[1]);
          retriedJobId = insertLinkedRetryFixture(priorId);
          await route.fulfill({
            status: 200,
            contentType: "application/json",
            body: JSON.stringify({ id: retriedJobId }),
          });
        });
        await page.locator("#handoff-primary-action").click();
        assert.match(retriedRequest, /\/api\/jobs\/\d+\/retry$/);
        assert(retriedJobId > 0);
        const priorId = Number(retriedRequest.match(/\/jobs\/(\d+)\/retry$/)[1]);
        assert.equal(retryLink(retriedJobId), priorId,
          "retry fixture did not preserve linked job history");
        await assertState(page, "building", /Building source references/i);
        await page.unroute("**/api/jobs/*/retry");
      } else {
        await assertState(page, "complete", /Editor package complete/i);
        assert.match(await page.locator("#handoff-primary-action").innerText(),
          /Reveal package in Finder/i);
        assert.equal(await page.getByRole("button", {
          name: /Reveal package/i,
        }).count(), 1, "completed state must expose one Reveal action");
        assert.match(await page.locator("#handoff-task-instruction").innerText(),
          /Package ready/i);
        assert.match(await page.locator("#handoff-destination-note").innerText(),
          /Final package: .*Native Editor Audit — editor handoff--20990101T000000Z-0123456789/i);
        assert.match(await page.locator("#h-stale").innerText(), /Completed/i);
        assert.match(await page.locator(".handoff2-generation-state").innerText(),
          /does not mean another editor received or opened it/i);
        let revealPayload = null;
        await page.route("**/api/reveal", async route => {
          revealPayload = JSON.parse(route.request().postData() || "{}");
          await route.fulfill({
            status: 200,
            contentType: "application/json",
            body: JSON.stringify({ ok: true }),
          });
        });
        await page.locator("#handoff-primary-action").click();
        assert.equal(revealPayload.event, "Native Editor Audit");
        assert.equal(revealPayload.handoff_package, true);
        assert.equal(revealPayload.package_id, "20990101T000000Z-0123456789");
        assert.equal(revealPayload.mode, "local");
        assert.match(revealPayload.manifest_digest, /^[0-9a-f]{64}$/);
        await page.unroute("**/api/reveal");
        await selectTarget(page, "portable");
        await assertState(page, "incomplete", /Reviewed package available/i);
        assert.match(await page.locator("#handoff-primary-action").innerText(),
          /Copy 1 unique media file \+ handoff data/i);
      }
    }

    // Durable state transitions move focus to the work consequence.
    await selectTarget(page, "local");
    mutateJobs("running");
    await page.evaluate(() => window.filmRoomHandoff.render());
    await assertState(page, "building", /Building source references/i);
    mutateJobs("failed");
    await page.evaluate(() => window.filmRoomHandoff.render());
    await page.waitForFunction(() =>
      document.activeElement?.id === "handoff-state-heading");
    mutateJobs("running");
    await page.evaluate(() => window.filmRoomHandoff.render());
    mutateJobs("complete");
    await page.evaluate(() => window.filmRoomHandoff.render());
    await page.waitForFunction(() =>
      document.activeElement?.id === "handoff-primary-action");

    // Responsive containment keeps target, package consequence, and current
    // action reachable at every required effective viewport.
    mutateJobs("none");
    for (const viewport of [
      { width: 1440, height: 900, label: "1440x900" },
      { width: 800, height: 600, label: "800x600" },
      { width: 720, height: 450, label: "200-percent effective" },
    ]) {
      await page.setViewportSize(viewport);
      await openHandoff(page, runtimeErrors);
      await noHorizontalOverflow(page, viewport.label);
      const target = page.locator(
        '.handoff2-target-choice[data-handoff-target="local"]',
      );
      assert.equal(await target.isVisible(), true);
      assert.equal(await page.locator("#handoff-package-title").isVisible(), true);
      const targetPanel = await visibleBox(
        page.locator(".handoff2-target-rail"),
        `${viewport.label} target panel`,
      );
      const packagePanel = await visibleBox(
        page.locator(".handoff2-package-panel"),
        `${viewport.label} package panel`,
      );
      const utilityPanel = await visibleBox(
        page.locator(".handoff2-utility-panel"),
        `${viewport.label} utility panel`,
      );
      await visibleBox(
        page.locator("#handoff-item-preview"),
        `${viewport.label} item preview`,
      );
      await noInnerOverflow(
        page.locator(".handoff2-package-panel"),
        `${viewport.label} package panel`,
      );
      await noInnerOverflow(
        page.locator(".handoff2-utility-panel"),
        `${viewport.label} utility panel`,
      );
      if (viewport.width > 900) {
        assert(targetPanel.x < packagePanel.x && packagePanel.x < utilityPanel.x,
          `${viewport.label}: wide panels are out of order`);
        assert(packagePanel.width > targetPanel.width,
          `${viewport.label}: package must remain the primary panel`);
      } else {
        assert(targetPanel.y < packagePanel.y && packagePanel.y < utilityPanel.y,
          `${viewport.label}: compact panels are out of order`);
      }
      const action = page.locator("#handoff-primary-action");
      await action.scrollIntoViewIfNeeded();
      assert.equal(await action.isVisible(), true,
        `${viewport.label}: package action is unreachable`);
      const box = await action.boundingBox();
      assert(box && box.x >= 0 && box.x + box.width <= viewport.width,
        `${viewport.label}: package action is clipped`);
    }

    for (const viewport of [
      { width: 800, height: 600, label: "800x600" },
      { width: 720, height: 450, label: "200-percent effective" },
    ]) {
      await page.setViewportSize(viewport);
      for (const state of ["failed", "complete"]) {
        mutateJobs(state);
        await openHandoff(page, runtimeErrors);
        await noHorizontalOverflow(page, `${viewport.label} ${state}`);
        await page.locator("#handoff-state").scrollIntoViewIfNeeded();
        assert.equal(await page.locator("#handoff-state").isVisible(), true,
          `${viewport.label} ${state}: consequence is unreachable`);
        const action = page.locator("#handoff-primary-action");
        await action.scrollIntoViewIfNeeded();
        assert.equal(await action.isVisible(), true,
          `${viewport.label} ${state}: recovery/completion action is unreachable`);
        await page.locator("#handoff-title").focus();
        await page.keyboard.press("?");
        const keysDialog = page.locator("#handoff-keys");
        await visibleBox(keysDialog, `${viewport.label} ${state} keys`);
        await noHorizontalOverflow(page, `${viewport.label} ${state} keys`);
        await page.keyboard.press("Escape");
        assert.equal(await keysDialog.isHidden(), true);
      }
    }

    // A portable destination belongs to exactly one new package. Completion
    // keeps the immutable package Reveal-able while clearing the draft path,
    // so the next portable package must make a fresh folder choice.
    await page.setViewportSize({ width: 1440, height: 900 });
    mutateJobs("none");
    await page.evaluate(() => {
      const key = "filmroom.handoff.draft.v1";
      const draft = JSON.parse(sessionStorage.getItem(key) || "{}");
      draft.portableDestination = "";
      sessionStorage.setItem(key, JSON.stringify(draft));
    });
    await openHandoff(page, runtimeErrors);
    await selectTarget(page, "portable");
    await page.getByRole("button", {
      name: "Choose portable destination",
    }).click();
    await page.waitForFunction(expected =>
      document.querySelector("#handoff-destination")?.textContent === expected,
    portableDestination);
    mutateJobs("portable-complete");
    await page.evaluate(() => window.filmRoomHandoff.render());
    await assertState(page, "complete", /1 verified original copy.*2 media clip entries/is);
    assert.match(await page.locator("#handoff-destination").innerText(),
      new RegExp(portableDestination.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")));
    assert.equal(await page.evaluate(() =>
      JSON.parse(sessionStorage.getItem("filmroom.handoff.draft.v1"))
        .portableDestination), "");
    await page.locator("#handoff-package-name").fill(
      "Native Editor Audit — second portable package",
    );
    await page.waitForFunction(() =>
      document.querySelector("#handoff-primary-action")?.textContent?.trim()
        === "Choose portable destination");

    // A genuinely empty substrate has a distinct no-event encounter.
    clearEventSubstrate();
    await page.setViewportSize({ width: 800, height: 600 });
    await openHandoff(page, runtimeErrors);
    assert.match(await page.locator("#handoff-prerequisite").innerText(),
      /Choose an event with saved Review work/i);
    assert.equal(await page.locator("#handoff-primary-action").isVisible(), false);
    assert.equal(await page.getByRole("button", { name: "Open Review" }).count(), 1);
    await noHorizontalOverflow(page, "no-event 800x600");

    assert.deepEqual(runtimeErrors, []);
  } finally {
    await browser.close();
  }
  process.stdout.write("Desktop Handoff packaged browser contract: PASS\n");
})().catch(error => {
  process.stderr.write(`${error.stack || error}\n`);
  process.exitCode = 1;
});
