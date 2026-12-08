(() => {
  "use strict";

  const SECTION_COPY = {
    storage: {
      title: "Storage & media",
      copy: "Choose the local folders Film Room reads and writes, plus the filename patterns used when a source batch is prepared.",
    },
    identity: {
      title: "Delivery identity",
      copy: "Optional transparent PNG marks for outputs that explicitly include branding. Review and unbranded local work remain available without them.",
    },
    machine: {
      title: "Machine check",
      copy: "Live capability and folder checks for this Mac. A warning identifies the setting or local condition the operator can fix.",
    },
  };

  const SCENARIOS = {
    configured: {
      section: "storage",
      returnTarget: "film-room",
      archive: "/Volumes/Event Archive",
      finished: "/Users/operator/Movies/Film Room/Finished Work",
      originals: "/Users/operator/Movies/Film Room/Verified Originals",
      patterns: "*.MP4, *.mp4",
      vertical: "",
      horizontal: "",
      machineIssue: false,
    },
    "first-run": {
      section: "storage",
      returnTarget: "first-run",
      archive: "",
      finished: "",
      originals: "",
      patterns: "*.MP4, *.mp4",
      vertical: "",
      horizontal: "",
      machineIssue: false,
    },
    ingest: {
      section: "storage",
      returnTarget: "ingest",
      archive: "/Volumes/Event Archive",
      finished: "/Users/operator/Movies/Film Room/Finished Work",
      originals: "",
      patterns: "*.MP4, *.mp4",
      vertical: "",
      horizontal: "",
      machineIssue: false,
    },
    deliver: {
      section: "identity",
      returnTarget: "deliver",
      archive: "/Volumes/Event Archive",
      finished: "/Users/operator/Movies/Film Room/Finished Work",
      originals: "/Users/operator/Movies/Film Room/Verified Originals",
      patterns: "*.MP4, *.mp4",
      vertical: "",
      horizontal: "",
      machineIssue: false,
    },
    "machine-issue": {
      section: "machine",
      returnTarget: "film-room",
      archive: "/Volumes/Event Archive",
      finished: "/Users/operator/Movies/Film Room/Finished Work",
      originals: "/Users/operator/Movies/Film Room/Verified Originals",
      patterns: "*.MP4, *.mp4",
      vertical: "/Users/operator/Brand/club-mark.png",
      horizontal: "/Users/operator/Brand/operator-wordmark.png",
      machineIssue: true,
    },
    "save-failure": {
      section: "storage",
      returnTarget: "film-room",
      archive: "/Volumes/Event Archive",
      finished: "/Users/operator/Movies/Film Room/Finished Work",
      originals: "/Users/operator/Movies/Film Room/Verified Originals",
      patterns: "*.MP4, *.mp4",
      vertical: "",
      horizontal: "",
      machineIssue: false,
      failSave: true,
    },
    "picker-failure": {
      section: "storage",
      returnTarget: "film-room",
      archive: "/Volumes/Event Archive",
      finished: "/Users/operator/Movies/Film Room/Finished Work",
      originals: "/Users/operator/Movies/Film Room/Verified Originals",
      patterns: "*.MP4, *.mp4",
      vertical: "",
      horizontal: "",
      machineIssue: false,
      failPicker: true,
    },
  };

  const dom = {
    headerReturn: document.querySelector("#header-return"),
    headerReturnLabel: document.querySelector("#header-return-label"),
    taskEyebrow: document.querySelector("#task-eyebrow"),
    taskTitle: document.querySelector("#settings-job"),
    taskConsequence: document.querySelector("#task-consequence"),
    overallState: document.querySelector("#overall-state"),
    storageNavState: document.querySelector("#storage-nav-state"),
    identityNavState: document.querySelector("#identity-nav-state"),
    machineNavState: document.querySelector("#machine-nav-state"),
    contextReturn: document.querySelector("#context-return"),
    preservedContextTitle: document.querySelector("#preserved-context-title"),
    preservedContextCopy: document.querySelector("#preserved-context-copy"),
    content: document.querySelector("#section-content"),
    settingsContent: document.querySelector("#settings-content"),
    status: document.querySelector("#status-message"),
    scenario: document.querySelector("#scenario-select"),
    keysDialog: document.querySelector("#keys-dialog"),
    openKeys: document.querySelector("#open-keys"),
    closeKeys: document.querySelector("#close-keys"),
  };

  const params = new URLSearchParams(window.location.search);
  const requestedScenario = params.get("state");
  const requestedReturn = params.get("return");
  const initialScenario = requestedReturn === "ingest" ? "ingest"
    : requestedReturn === "deliver" ? "deliver"
    : Object.hasOwn(SCENARIOS, requestedScenario) ? requestedScenario
    : "configured";

  const model = {
    scenario: initialScenario,
    section: "storage",
    returnTarget: "film-room",
    values: {},
    savedValues: {},
    errors: {},
    dirty: false,
    saving: false,
    saved: false,
    problem: "",
    machineChecking: false,
    keyInvoker: null,
  };

  function escapeHtml(value) {
    return String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }

  function returnConfig() {
    return {
      "film-room": {
        label: "Return to Film Room",
        href: "../desktop-ingest/",
        title: "Film Room",
        copy: "Your current workspace remains available.",
        success: "Done",
      },
      "first-run": {
        label: "First-run setup",
        href: "../desktop-ingest/",
        title: "First run",
        copy: "Save the required choices, then continue to Add footage.",
        success: "Continue to Add footage",
      },
      ingest: {
        label: "Return to Add footage",
        href: "../desktop-ingest/?state=setup&source=card",
        title: "Sunday Grass Tournament",
        copy: "Selected source, copy choice, and event are preserved in Add footage.",
        success: "Return to Add footage",
      },
      deliver: {
        label: "Return to Deliver",
        href: "../desktop-deliver/?event=jpo&output=reviewed",
        title: "Jalapeño Open 2026 · Reviewed clips",
        copy: "Working event, selected output, and manifest remain preserved in Deliver.",
        success: "Return to Deliver",
      },
    }[model.returnTarget];
  }

  function identityConfigured() {
    return Boolean(model.values.vertical && model.values.horizontal);
  }

  function storageReady() {
    return Boolean(model.values.archive && model.values.finished && model.values.patterns);
  }

  function currentScenario() {
    return SCENARIOS[model.scenario];
  }

  function announce(message) {
    dom.status.textContent = message;
  }

  function sectionState(section) {
    if (section === "storage") return storageReady() ? "Ready" : "Required";
    if (section === "identity") return identityConfigured() ? "Set" : "Optional";
    if (model.machineChecking) return "Checking";
    return currentScenario().machineIssue ? "1 action" : "7 ready";
  }

  function renderFrame() {
    const ret = returnConfig();
    const firstRun = model.returnTarget === "first-run";
    dom.headerReturn.hidden = firstRun;
    dom.headerReturn.href = ret.href;
    dom.headerReturnLabel.textContent = ret.label;
    dom.taskEyebrow.textContent = firstRun
      ? "First run · This Mac"
      : model.returnTarget === "ingest"
        ? "Settings for Add footage"
        : model.returnTarget === "deliver"
          ? "Settings for Deliver"
          : "Settings · This Mac";
    dom.taskTitle.textContent = firstRun
      ? "Set up local folders before adding footage"
      : model.returnTarget === "ingest"
        ? "Finish the setting Add footage needs"
        : model.returnTarget === "deliver"
          ? "Set optional delivery identity"
          : "Configure local folders and output identity";
    dom.taskConsequence.textContent = firstRun
      ? "Choose the required local folders and camera filename pattern. Footage selection happens next in Add footage."
      : model.returnTarget === "ingest"
        ? "Your selected source, transfer choice, and event are preserved. Saving here does not start preparation."
        : model.returnTarget === "deliver"
          ? "Your working event, Reviewed clips output, and manifest are preserved. Saving marks does not generate an output."
          : "These choices affect future local preparation and outputs. Existing source footage, Review decisions, and generated files stay unchanged.";

    dom.overallState.textContent = storageReady()
      ? currentScenario().machineIssue ? "Needs attention" : "Ready"
      : "Setup required";
    dom.storageNavState.textContent = sectionState("storage");
    dom.storageNavState.classList.toggle("attention", !storageReady());
    dom.identityNavState.textContent = sectionState("identity");
    dom.machineNavState.textContent = sectionState("machine");
    dom.machineNavState.classList.toggle(
      "attention",
      currentScenario().machineIssue && !model.machineChecking,
    );
    dom.preservedContextTitle.textContent = ret.title;
    dom.preservedContextCopy.textContent = ret.copy;

    document.querySelectorAll(".nav-item").forEach((button) => {
      const active = button.dataset.section === model.section;
      button.classList.toggle("active", active);
      button.setAttribute("aria-current", active ? "page" : "false");
    });
  }

  function storageContextNote() {
    if (model.returnTarget === "ingest") {
      return `
        <div class="context-note">
          <strong>Verified originals is needed for this copy choice</strong>
          <p>Sunday Grass Tournament and the selected removable source are waiting in Add footage. Choose a verified-originals folder, save, then return.</p>
        </div>`;
    }
    if (model.returnTarget === "first-run") {
      return `
        <div class="context-note">
          <strong>Footage is chosen next</strong>
          <p>Settings records where Film Room can work. Add footage remains the place to choose a camera card or any local footage folder.</p>
        </div>`;
    }
    return "";
  }

  function fieldError(id) {
    return model.errors[id]
      ? `<span class="field-error" id="${id}-error">${escapeHtml(model.errors[id])}</span>`
      : "";
  }

  function storageMarkup() {
    return `
      <header class="section-header">
        <div>
          <p class="eyebrow">Required for preparation</p>
          <h2>${SECTION_COPY.storage.title}</h2>
          <p class="section-copy">${SECTION_COPY.storage.copy}</p>
        </div>
        <span class="section-state">${sectionState("storage")}</span>
      </header>
      <form class="section-body" id="settings-form" novalidate>
        ${storageContextNote()}
        <section class="setting-group">
          <h3>Local folders</h3>
          <p class="group-copy">Saving these paths records locations only. Film Room does not move, copy, or delete media when Settings is saved.</p>

          <div class="field">
            <label class="field-label" for="archive"><span>Footage archive</span><small>Required</small></label>
            <span class="field-row">
              <input id="archive" name="archive" type="text"
                value="${escapeHtml(model.values.archive)}"
                aria-invalid="${Boolean(model.errors.archive)}"
                ${model.errors.archive ? 'aria-describedby="archive-error"' : ""}
                placeholder="/Volumes/Event Archive" autocomplete="off">
              <button class="choose-button" type="button" data-picker="archive"
                aria-label="Choose footage archive folder">Choose…</button>
            </span>
            <span class="field-hint">The existing folder where owned footage is archived. Ordinary local source folders can still be analyzed in place.</span>
            ${fieldError("archive")}
          </div>

          <div class="field">
            <label class="field-label" for="finished"><span>Finished-work folder</span><small>Required</small></label>
            <span class="field-row">
              <input id="finished" name="finished" type="text"
                value="${escapeHtml(model.values.finished)}"
                aria-invalid="${Boolean(model.errors.finished)}"
                ${model.errors.finished ? 'aria-describedby="finished-error"' : ""}
                placeholder="/Users/operator/Movies/Film Room/Finished Work"
                autocomplete="off">
              <button class="choose-button" type="button" data-picker="finished"
                aria-label="Choose finished-work folder">Choose…</button>
            </span>
            <span class="field-hint">Local outputs and editor packages are written here. Existing finished files are never changed by saving Settings.</span>
            ${fieldError("finished")}
          </div>

          <div class="field">
            <label class="field-label" for="originals">
              <span>Verified-originals folder</span>
              <small class="${model.returnTarget === "ingest" ? "" : "optional-label"}">${model.returnTarget === "ingest" ? "Needed for selected copy" : "Optional"}</small>
            </label>
            <span class="field-row">
              <input id="originals" name="originals" type="text"
                value="${escapeHtml(model.values.originals)}"
                aria-invalid="${Boolean(model.errors.originals)}"
                ${model.errors.originals ? 'aria-describedby="originals-error"' : ""}
                placeholder="/Users/operator/Movies/Film Room/Verified Originals"
                autocomplete="off">
              <button class="choose-button" type="button" data-picker="originals"
                aria-label="Choose verified-originals folder">Choose…</button>
            </span>
            <span class="field-hint">Used only when you explicitly choose Copy, verify, and analyze for removable media.</span>
            ${fieldError("originals")}
          </div>
        </section>

        <section class="setting-group">
          <h3>Camera filenames</h3>
          <p class="group-copy">Patterns match filenames in the selected source folder. They do not search nested folders or rename files.</p>
          <label class="field">
            <span class="field-label"><span>Accepted filename patterns</span><small>Required</small></span>
            <input id="patterns" name="patterns" type="text"
              value="${escapeHtml(model.values.patterns)}"
              aria-invalid="${Boolean(model.errors.patterns)}"
              ${model.errors.patterns ? 'aria-describedby="patterns-error"' : ""}
              placeholder="*.MP4, *.mp4" autocomplete="off">
            <span class="field-hint">Comma-separated filename patterns, such as C*.MP4, PXL_*.mp4, or *.MP4.</span>
            ${fieldError("patterns")}
          </label>
        </section>

        <div class="boundary-note">
          <strong>What saving does</strong>
          <p>Updates this Mac's folder and filename settings. It does not inspect footage, start preparation, copy a card, generate output, or change Review decisions.</p>
        </div>
        ${problemMarkup()}
        ${successMarkup()}
        ${actionBarMarkup()}
      </form>`;
  }

  function identityContextNote() {
    if (model.returnTarget !== "deliver") return "";
    return `
      <div class="context-note">
        <strong>Reviewed clips is waiting in Deliver</strong>
        <p>Jalapeño Open 2026 and its current 116-clip manifest are preserved. Set both marks or leave both empty, then return.</p>
      </div>`;
  }

  function identityMarkup() {
    const verticalName = model.values.vertical
      ? model.values.vertical.split("/").pop()
      : "No mark selected";
    const horizontalName = model.values.horizontal
      ? model.values.horizontal.split("/").pop()
      : "No wordmark selected";
    return `
      <header class="section-header">
        <div>
          <p class="eyebrow">Optional for branded output</p>
          <h2>${SECTION_COPY.identity.title}</h2>
          <p class="section-copy">${SECTION_COPY.identity.copy}</p>
        </div>
        <span class="section-state">${sectionState("identity")}</span>
      </header>
      <form class="section-body" id="settings-form" novalidate>
        ${identityContextNote()}
        <section class="setting-group">
          <h3>Output marks</h3>
          <p class="group-copy">Choose both transparent PNGs or leave both empty. Film Room stores local copies for future output provenance.</p>
          <div class="identity-slots">
            <div class="identity-slot">
              <div class="identity-preview"><span>Vertical club mark</span></div>
              <div class="field">
                <label class="field-label" for="vertical"><span>Vertical club mark</span><small>PNG</small></label>
                <span class="field-row">
                  <input id="vertical" name="vertical" type="text"
                    value="${escapeHtml(model.values.vertical)}"
                    aria-invalid="${Boolean(model.errors.vertical)}"
                    ${model.errors.vertical ? 'aria-describedby="vertical-error"' : ""}
                    placeholder="/Users/operator/Brand/club-mark.png"
                    autocomplete="off">
                  <button class="choose-button" type="button" data-picker="vertical"
                    aria-label="Choose vertical club mark PNG">Choose…</button>
                </span>
                <span class="field-hint">${escapeHtml(verticalName)}</span>
                ${fieldError("vertical")}
              </div>
            </div>
            <div class="identity-slot">
              <div class="identity-preview"><span class="wordmark">Horizontal operator wordmark</span></div>
              <div class="field">
                <label class="field-label" for="horizontal"><span>Horizontal wordmark</span><small>PNG</small></label>
                <span class="field-row">
                  <input id="horizontal" name="horizontal" type="text"
                    value="${escapeHtml(model.values.horizontal)}"
                    aria-invalid="${Boolean(model.errors.horizontal)}"
                    ${model.errors.horizontal ? 'aria-describedby="horizontal-error"' : ""}
                    placeholder="/Users/operator/Brand/operator-wordmark.png"
                    autocomplete="off">
                  <button class="choose-button" type="button" data-picker="horizontal"
                    aria-label="Choose horizontal wordmark PNG">Choose…</button>
                </span>
                <span class="field-hint">${escapeHtml(horizontalName)}</span>
                ${fieldError("horizontal")}
              </div>
            </div>
          </div>
        </section>

        <div class="boundary-note">
          <strong>Optional means optional</strong>
          <p>Missing identity never blocks Add footage, Review, decisions, Handoff, or outputs that do not request these marks. Existing generated files never change when identity is saved or replaced.</p>
        </div>
        ${problemMarkup()}
        ${successMarkup()}
        ${actionBarMarkup()}
      </form>`;
  }

  function machineChecks() {
    if (model.machineChecking) {
      return [
        ["Video engine", "Checking local encoding and correction support…", "Checking", "checking"],
        ["Video inspector", "Checking local media inspection support…", "Checking", "checking"],
        ["Analysis engine", "Checking this Mac's analysis helper…", "Checking", "checking"],
        ["Footage archive", "Checking the configured folder…", "Checking", "checking"],
        ["Finished-work folder", "Checking write access…", "Checking", "checking"],
        ["Verified originals", "Checking the optional copy destination…", "Checking", "checking"],
        ["Library", "Checking local database access…", "Checking", "checking"],
      ];
    }
    if (currentScenario().machineIssue) {
      return [
        ["Video engine", "Encoding, stabilization, and correction support confirmed.", "Ready", ""],
        ["Video inspector", "Local media inspection support confirmed.", "Ready", ""],
        ["Analysis engine", "Apple-silicon helper responded.", "Ready", ""],
        ["Footage archive", "/Volumes/Event Archive is not reachable. Mount the drive or choose another archive folder.", "Action needed", "attention"],
        ["Finished-work folder", "Writable at the configured path.", "Ready", ""],
        ["Verified originals", "Writable at the configured path.", "Ready", ""],
        ["Library", "Local database opened successfully.", "Ready", ""],
      ];
    }
    return [
      ["Video engine", "Encoding, stabilization, and correction support confirmed.", "Ready", ""],
      ["Video inspector", "Local media inspection support confirmed.", "Ready", ""],
      ["Analysis engine", "Apple-silicon helper responded.", "Ready", ""],
      ["Footage archive", model.values.archive || "Not configured.", storageReady() ? "Ready" : "Action needed", storageReady() ? "" : "attention"],
      ["Finished-work folder", model.values.finished || "Not configured.", storageReady() ? "Ready" : "Action needed", storageReady() ? "" : "attention"],
      ["Verified originals", model.values.originals || "Optional; card-copy mode will request it when needed.", model.values.originals ? "Ready" : "Optional", ""],
      ["Library", "Local database opened successfully.", "Ready", ""],
    ];
  }

  function machineMarkup() {
    const checks = machineChecks();
    const attention = checks.filter((item) => item[3] === "attention").length;
    const ready = checks.filter((item) => item[2] === "Ready").length;
    return `
      <header class="section-header">
        <div>
          <p class="eyebrow">Current local capability</p>
          <h2>${SECTION_COPY.machine.title}</h2>
          <p class="section-copy">${SECTION_COPY.machine.copy}</p>
        </div>
        <span class="section-state">${sectionState("machine")}</span>
      </header>
      <div class="section-body">
        <div class="machine-summary">
          <div class="summary-cell"><strong>${model.machineChecking ? "—" : ready}</strong><span>Ready</span></div>
          <div class="summary-cell"><strong>${model.machineChecking ? "—" : attention}</strong><span>Actions needed</span></div>
          <div class="summary-cell"><strong>${model.machineChecking ? "Checking" : "Local"}</strong><span>No network test required</span></div>
        </div>
        <div class="check-list">
          ${checks.map(([name, detail, state, className]) => `
            <div class="check-row">
              <strong>${escapeHtml(name)}</strong>
              <span class="check-detail">${escapeHtml(detail)}</span>
              <span class="check-state ${className}">${escapeHtml(state)}</span>
            </div>`).join("")}
        </div>
        ${currentScenario().machineIssue && !model.machineChecking ? `
          <div class="problem-panel">
            <strong>Footage archive is unavailable</strong>
            <p>Existing source references and settings remain recorded. Mount the drive or choose a reachable archive folder; Film Room will not silently substitute another location.</p>
            <button class="secondary-button" id="fix-storage" type="button">Open Storage &amp; media</button>
          </div>` : ""}
        <div class="boundary-note">
          <strong>Machine check does not change configuration</strong>
          <p>It verifies current local capability and reachability. It does not download tools, move files, repair paths, or start a background job.</p>
        </div>
        <div class="action-bar">
          <span class="action-state">${model.machineChecking ? "Checking local capability…" : "Last checked just now"}</span>
          <div class="action-buttons">
            <button class="primary-button" id="run-check" type="button" ${model.machineChecking ? "disabled" : ""}>
              ${model.machineChecking ? "Checking…" : "Run machine check"}
            </button>
          </div>
        </div>
      </div>`;
  }

  function problemMarkup() {
    if (!model.problem) return "";
    return `
      <div class="problem-panel" id="settings-problem" role="alert">
        <strong>Settings were not saved</strong>
        <p>${escapeHtml(model.problem)}</p>
      </div>`;
  }

  function successMarkup() {
    if (!model.saved) return "";
    const ret = returnConfig();
    return `
      <div class="success-panel" id="settings-success" role="status">
        <strong>Settings saved on this Mac</strong>
        <p>${model.returnTarget === "first-run"
          ? "Local preparation settings are ready. Choose footage next; no source has been selected or inspected."
          : `Your previous workspace remains preserved. Return when you are ready; saving did not start ${model.returnTarget === "deliver" ? "output generation" : "preparation"}.`}</p>
        <a class="primary-button" id="success-return" href="${ret.href}">${ret.success}</a>
      </div>`;
  }

  function actionBarMarkup() {
    const ret = returnConfig();
    const saveLabel = model.saving
      ? "Saving…"
      : model.returnTarget === "first-run"
        ? "Save and continue"
        : model.returnTarget === "ingest"
          ? "Save for Add footage"
          : model.returnTarget === "deliver"
            ? "Save for Deliver"
            : "Save settings";
    return `
      <div class="action-bar">
        <span class="action-state">${model.dirty ? "Unsaved changes" : "No unsaved changes"}</span>
        <div class="action-buttons">
          ${model.returnTarget !== "first-run" ? `<a class="secondary-button" href="${ret.href}">${ret.label}</a>` : ""}
          <button class="primary-button" id="save-settings" type="submit" ${model.saving ? "disabled" : ""}>${saveLabel}</button>
        </div>
      </div>`;
  }

  function renderContent({ focusHeading = false } = {}) {
    if (model.section === "storage") dom.content.innerHTML = storageMarkup();
    else if (model.section === "identity") dom.content.innerHTML = identityMarkup();
    else dom.content.innerHTML = machineMarkup();

    wireContent();
    if (focusHeading) {
      dom.settingsContent.focus({ preventScroll: true });
      dom.settingsContent.scrollTop = 0;
    }
  }

  function render(options = {}) {
    renderFrame();
    renderContent(options);
  }

  function syncValuesFromFields() {
    for (const key of ["archive", "finished", "originals", "patterns", "vertical", "horizontal"]) {
      const input = document.querySelector(`#${key}`);
      if (input) model.values[key] = input.value;
    }
  }

  function validate() {
    syncValuesFromFields();
    model.errors = {};
    if (model.section === "storage") {
      if (!model.values.archive.trim()) {
        model.errors.archive = "Choose a footage archive folder before saving.";
      } else if (!model.values.archive.startsWith("/")) {
        model.errors.archive = "Choose an absolute local path on this Mac.";
      }
      if (!model.values.finished.trim()) {
        model.errors.finished = "Choose a finished-work folder before saving.";
      } else if (!model.values.finished.startsWith("/")) {
        model.errors.finished = "Choose an absolute local path on this Mac.";
      }
      if (model.returnTarget === "ingest" && !model.values.originals.trim()) {
        model.errors.originals = "Choose a verified-originals folder for the selected copy mode.";
      } else if (model.values.originals && !model.values.originals.startsWith("/")) {
        model.errors.originals = "Choose an absolute local path on this Mac.";
      }
      if (!model.values.patterns.trim()) {
        model.errors.patterns = "Enter at least one camera filename pattern.";
      } else if (/[/\\]|\.\.|\*\*/.test(model.values.patterns)) {
        model.errors.patterns = "Patterns must match filenames in the selected folder, not another folder.";
      }
    } else if (model.section === "identity") {
      const vertical = model.values.vertical.trim();
      const horizontal = model.values.horizontal.trim();
      if (vertical && !horizontal) {
        model.errors.horizontal = "Choose the horizontal wordmark too, or clear both marks.";
      } else if (!vertical && horizontal) {
        model.errors.vertical = "Choose the vertical club mark too, or clear both marks.";
      }
      for (const key of ["vertical", "horizontal"]) {
        if (model.values[key] && !model.values[key].toLowerCase().endsWith(".png")) {
          model.errors[key] = "Choose a transparent PNG file.";
        }
      }
    }
    return Object.keys(model.errors).length === 0;
  }

  function firstErrorField() {
    return Object.keys(model.errors)[0] || null;
  }

  function saveSettings() {
    model.saved = false;
    model.problem = "";
    if (!validate()) {
      const errorId = firstErrorField();
      render();
      document.querySelector(`#${errorId}`)?.focus();
      announce(model.errors[errorId]);
      return;
    }

    if (currentScenario().failSave) {
      model.problem = "Film Room could not write the local settings file. Your previous settings remain unchanged; the values you entered are still here to retry.";
      render();
      document.querySelector("#settings-problem")?.scrollIntoView({ block: "nearest" });
      announce("Settings were not saved. Previous settings and entered values are preserved.");
      return;
    }

    model.savedValues = { ...model.values };
    model.dirty = false;
    model.saved = true;
    model.problem = "";
    render();
    document.querySelector("#success-return")?.focus({ preventScroll: true });
    announce(`Settings saved. ${returnConfig().success} is ready and your previous context is preserved.`);
  }

  function chooseValue(target) {
    const input = document.querySelector(`#${target}`);
    if (!input) return;
    if (currentScenario().failPicker) {
      model.problem = `Film Room could not open the ${target === "vertical" || target === "horizontal" ? "PNG" : "folder"} picker. Paste a local path into the focused field, then try again. No setting changed.`;
      render();
      document.querySelector(`#${target}`)?.focus();
      announce("The picker did not open. Paste the path into the focused field.");
      return;
    }
    const values = {
      archive: "/Volumes/Event Archive",
      finished: "/Users/operator/Movies/Film Room/Finished Work",
      originals: "/Users/operator/Movies/Film Room/Verified Originals",
      vertical: "/Users/operator/Brand/club-mark.png",
      horizontal: "/Users/operator/Brand/operator-wordmark.png",
    };
    model.values[target] = values[target];
    model.dirty = true;
    model.errors[target] = "";
    model.problem = "";
    model.saved = false;
    render();
    document.querySelector(`#${target}`)?.focus();
    announce(`${target === "vertical" || target === "horizontal" ? "PNG" : "Folder"} selected in the prototype. Save Settings to record it.`);
  }

  function runMachineCheck() {
    if (model.machineChecking) return;
    model.machineChecking = true;
    render();
    announce("Checking local tools and configured folders.");
    window.setTimeout(() => {
      model.machineChecking = false;
      render();
      document.querySelector("#run-check")?.focus();
      announce(currentScenario().machineIssue
        ? "Machine check complete. One action needs attention: Footage archive."
        : "Machine check complete. Local preparation tools and required folders are ready.");
    }, 700);
  }

  function wireContent() {
    document.querySelectorAll("input").forEach((input) => {
      input.addEventListener("input", () => {
        model.values[input.id] = input.value;
        model.dirty = true;
        model.saved = false;
        model.problem = "";
        delete model.errors[input.id];
        renderFrame();
        const actionState = document.querySelector(".action-state");
        if (actionState) actionState.textContent = "Unsaved changes";
      });
    });

    document.querySelectorAll("[data-picker]").forEach((button) => {
      button.addEventListener("click", () => chooseValue(button.dataset.picker));
    });

    document.querySelector("#settings-form")?.addEventListener("submit", (event) => {
      event.preventDefault();
      saveSettings();
    });

    document.querySelector("#run-check")?.addEventListener("click", runMachineCheck);
    document.querySelector("#fix-storage")?.addEventListener("click", () => {
      model.section = "storage";
      render({ focusHeading: true });
      document.querySelector("#archive")?.focus();
      announce("Storage & media opened. Choose a reachable footage archive.");
    });
  }

  function switchSection(section, focusHeading = true) {
    syncValuesFromFields();
    model.section = section;
    model.errors = {};
    model.problem = "";
    model.saved = false;
    render({ focusHeading });
    announce(`${SECTION_COPY[section].title}. ${SECTION_COPY[section].copy}`);
  }

  function loadScenario(scenario) {
    const config = SCENARIOS[scenario];
    model.scenario = scenario;
    model.section = config.section;
    model.returnTarget = config.returnTarget;
    model.values = {
      archive: config.archive,
      finished: config.finished,
      originals: config.originals,
      patterns: config.patterns,
      vertical: config.vertical,
      horizontal: config.horizontal,
    };
    model.savedValues = { ...model.values };
    model.errors = {};
    model.dirty = false;
    model.saving = false;
    model.saved = false;
    model.problem = "";
    model.machineChecking = false;
    dom.scenario.value = scenario;
    render();
    announce(`Showing the ${dom.scenario.options[dom.scenario.selectedIndex].text} prototype state.`);
  }

  document.querySelectorAll(".nav-item").forEach((button) => {
    button.addEventListener("click", () => switchSection(button.dataset.section));
  });

  dom.scenario.addEventListener("change", () => loadScenario(dom.scenario.value));
  dom.openKeys.addEventListener("click", () => {
    model.keyInvoker = dom.openKeys;
    dom.keysDialog.showModal();
  });
  dom.closeKeys.addEventListener("click", () => dom.keysDialog.close());
  dom.keysDialog.addEventListener("close", () => model.keyInvoker?.focus?.());

  document.addEventListener("keydown", (event) => {
    const editing = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName);
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "s") {
      event.preventDefault();
      if (model.section !== "machine") saveSettings();
    } else if ((event.metaKey || event.ctrlKey) && event.key === ",") {
      event.preventDefault();
      announce("Settings is already open. No context was changed.");
    } else if (event.key === "?" && !editing && !dom.keysDialog.open) {
      event.preventDefault();
      model.keyInvoker = document.activeElement;
      dom.keysDialog.showModal();
    }
  });

  loadScenario(initialScenario);
})();
