(() => {
  "use strict";

  const SOURCE_EXAMPLES = {
    local: {
      kind: "local",
      label: "Sunday Grass Tournament",
      typeLabel: "Local footage folder",
      path: "/Users/operator/Media/Sunday Grass Tournament",
      size: "47.2 GB",
      clips: 138,
      inferredEvent: "Sunday Grass Tournament",
    },
    card: {
      kind: "card",
      label: "SONY A7S III",
      typeLabel: "Removable camera card",
      volume: "UNTITLED",
      path: "/Volumes/UNTITLED/DCIM/100MSDCF",
      size: "47.2 GB",
      clips: 138,
      inferredEvent: "Sunday Grass Tournament",
    },
  };

  const BASE_STAGES = [
    { name: "Review copies", description: "Playback-ready local media" },
    { name: "Visual scan", description: "Visible motion and quality signals" },
    { name: "Queue order", description: "A suggested starting order" },
    { name: "Library", description: "Event and source-batch records" },
    { name: "Thumbnails", description: "Frames for fast scanning" },
    { name: "Action hints", description: "Unconfirmed attention cues" },
  ];

  const dom = {
    surface: document.querySelector("#work-surface"),
    eventContext: document.querySelector("#event-context"),
    taskEyebrow: document.querySelector("#task-eyebrow"),
    taskTitle: document.querySelector("#task-title"),
    taskConsequence: document.querySelector("#task-consequence"),
    taskPosition: document.querySelector("#task-position"),
    status: document.querySelector("#status-message"),
    scenario: document.querySelector("#scenario-select"),
    sourceExample: document.querySelector("#source-example-select"),
    setupDialog: document.querySelector("#setup-dialog"),
    setupForm: document.querySelector("#setup-form"),
    setupEventName: document.querySelector("#setup-event-name"),
    originalsFolder: document.querySelector("#originals-folder"),
    reviewMediaFolder: document.querySelector("#review-media-folder"),
    libraryFolder: document.querySelector("#library-folder"),
    keysDialog: document.querySelector("#keys-dialog"),
  };

  const model = {
    scenario: "idle",
    sourceExample: "local",
    source: null,
    transferMode: "copy",
    eventTarget: "new",
    eventName: "",
    draftEventName: "",
    existingEventName: "Joliet Summer Tournament",
    eventDate: "2026-07-27",
    venue: "",
    setupReady: true,
    setupInvoker: null,
    keysInvoker: null,
    queuedTimer: null,
  };

  function escapeHtml(value) {
    return String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }

  function isVerifiedCopy() {
    return model.source?.kind === "card" && model.transferMode === "copy";
  }

  function usesCardInPlace() {
    return model.source?.kind === "card" && model.transferMode === "inplace";
  }

  function seedSource() {
    model.source = { ...SOURCE_EXAMPLES[model.sourceExample] };
    if (!model.draftEventName) {
      model.draftEventName = model.source.inferredEvent;
    }
    if (model.eventTarget === "new") {
      model.eventName = model.draftEventName;
    } else {
      model.eventName = model.existingEventName;
    }
    if (!model.venue) model.venue = "Joliet Memorial Park";
    if (model.source.kind === "card" && !["copy", "inplace"].includes(model.transferMode)) {
      model.transferMode = "copy";
    }
  }

  function clearQueuedTimer() {
    if (!model.queuedTimer) return;
    window.clearTimeout(model.queuedTimer);
    model.queuedTimer = null;
  }

  function setStatus(message) {
    dom.status.textContent = message;
  }

  function focusSoon(selector) {
    window.requestAnimationFrame(() => {
      document.querySelector(selector)?.focus({ preventScroll: true });
    });
  }

  function updateUrl() {
    const nextUrl = new URL(window.location.href);
    if (model.scenario === "idle") {
      nextUrl.searchParams.delete("state");
    } else {
      nextUrl.searchParams.set("state", model.scenario);
    }
    if (model.sourceExample === "card") {
      nextUrl.searchParams.set("source", "card");
      if (model.transferMode === "inplace") {
        nextUrl.searchParams.set("transfer", "inplace");
      } else {
        nextUrl.searchParams.delete("transfer");
      }
    } else {
      nextUrl.searchParams.delete("source");
      nextUrl.searchParams.delete("transfer");
    }
    window.history.replaceState({}, "", nextUrl);
  }

  function setTaskHeader({ eyebrow, title, consequence, position }) {
    dom.taskEyebrow.textContent = eyebrow;
    dom.taskTitle.textContent = title;
    dom.taskConsequence.textContent = consequence;
    dom.taskPosition.textContent = position;
    dom.eventContext.textContent = model.eventName || "New event";
    document.title = `Film Room — ${title}`;
  }

  function emptySourceMarkup() {
    return `
      <button
        class="source-picker"
        type="button"
        data-action="choose-source"
        aria-label="Choose footage folder"
      >
        <span>
          <span class="source-picker-icon" aria-hidden="true">＋</span>
          <strong>Choose footage folder</strong>
          <span>Camera card, copied card, or any local folder containing footage.</span>
          <small>⌘ O</small>
        </span>
      </button>
    `;
  }

  function selectedSourceMarkup() {
    const source = model.source;
    const sourceDetail =
      source.kind === "card"
        ? `Removable card mounted as ${escapeHtml(source.volume)}`
        : "Originals will be used in place";
    return `
      <div class="source-selected">
        <div class="source-selected-heading">
          <div>
            <span class="source-type">${escapeHtml(source.typeLabel)}</span>
            <strong>${escapeHtml(source.label)}</strong>
            <span>${sourceDetail}</span>
          </div>
          <button class="text-button" type="button" data-action="choose-source">
            Choose another
          </button>
        </div>
        <div>
          <span class="source-path" title="${escapeHtml(source.path)}">${escapeHtml(source.path)}</span>
          <div class="source-facts">
            <span>${escapeHtml(source.size)}</span>
            <span>${source.clips} video clips found</span>
          </div>
        </div>
      </div>
    `;
  }

  function transferChoiceMarkup() {
    if (model.source?.kind !== "card") return "";
    const destination = `${dom.originalsFolder.value}/${model.eventName || "New event"}`;
    return `
      <fieldset class="transfer-choice">
        <legend>Use this removable card</legend>
        <label class="transfer-option" data-selected="${model.transferMode === "copy"}">
          <input
            type="radio"
            name="transfer-mode"
            value="copy"
            ${model.transferMode === "copy" ? "checked" : ""}
          >
          <span>
            <strong>Copy, verify, and analyze</strong>
            <small>
              Recommended · copies 47.2 GB to ${escapeHtml(destination)}, verifies
              every file, then prepares Review.
            </small>
          </span>
        </label>
        <label class="transfer-option" data-selected="${model.transferMode === "inplace"}">
          <input
            type="radio"
            name="transfer-mode"
            value="inplace"
            ${model.transferMode === "inplace" ? "checked" : ""}
          >
          <span>
            <strong>Analyze in place</strong>
            <small>
              Starts sooner. Keep this card connected whenever Film Room needs
              originals for handoff or rebuilding.
            </small>
          </span>
        </label>
      </fieldset>
    `;
  }

  function primaryActionSpec(isSetupRequired) {
    if (isSetupRequired) {
      return {
        label: "Fix setup and return",
        action: "open-setup",
        consequence: "Your source, transfer choice, and event will be preserved.",
      };
    }
    if (isVerifiedCopy()) {
      return {
        label: "Copy, verify, and analyze",
        action: "analyze",
        consequence: "Creates verified originals, then prepares Review locally.",
      };
    }
    if (usesCardInPlace()) {
      return {
        label: "Analyze footage",
        action: "analyze",
        consequence: "Uses the card in place. Keep it connected for editor handoff.",
      };
    }
    return {
      label: "Analyze footage",
      action: "analyze",
      consequence: "Uses originals in place and starts local preparation.",
    };
  }

  function entryMarkup() {
    const hasSource = Boolean(model.source);
    const isSetupRequired = !model.setupReady;
    const primary = primaryActionSpec(isSetupRequired);
    const primaryDisabled = !hasSource || !model.eventName.trim();
    const setupCopy = isSetupRequired
      ? "Choose local originals, Review media, and Library folders."
      : isVerifiedCopy()
        ? "Verified originals, Review media, and Library folders are ready."
        : "Review media and Library folders are ready.";
    const existingOption = `${model.existingEventName} · 2 source batches`;
    const eventHint =
      model.eventTarget === "existing"
        ? "This folder becomes another source batch inside the existing event."
        : "Film Room suggests a name from the folder; you remain in control.";

    return `
      <div class="entry-layout">
        <section class="source-panel" aria-labelledby="source-label">
          <span class="panel-label" id="source-label">Footage source</span>
          ${hasSource ? selectedSourceMarkup() : emptySourceMarkup()}

          <details class="source-explanation"${hasSource ? " open" : ""}>
            <summary>What Film Room prepares</summary>
            <p>
              Local review media, thumbnails, and a suggested starting order.
              Analysis can direct your attention; it does not decide which clips
              are good or identify athletes.
            </p>
          </details>
        </section>

        <section class="event-panel" aria-label="Event and preparation">
          <div class="event-assignment">
            <label class="field">
              <span class="field-label">Add to event</span>
              <select id="event-target" ${hasSource ? "" : "disabled"}>
                <option value="new" ${model.eventTarget === "new" ? "selected" : ""}>
                  New event
                </option>
                <option value="existing" ${model.eventTarget === "existing" ? "selected" : ""}>
                  ${escapeHtml(existingOption)}
                </option>
              </select>
            </label>

            <label class="field">
              <span class="field-label">Event name</span>
              <input
                id="event-name"
                type="text"
                value="${escapeHtml(model.eventName)}"
                placeholder="Choose footage to infer an event name"
                autocomplete="off"
                ${hasSource && model.eventTarget === "new" ? "" : "disabled"}
                aria-describedby="event-name-hint"
              >
              <span class="field-hint" id="event-name-hint">${eventHint}</span>
            </label>
          </div>

          ${transferChoiceMarkup()}

          <details class="event-details">
            <summary>Event details</summary>
            <div class="event-detail-fields">
              <label class="field">
                <span class="field-label">Shot date</span>
                <input id="event-date" type="date" value="${escapeHtml(model.eventDate)}">
              </label>
              <label class="field">
                <span class="field-label">Venue</span>
                <input
                  id="event-venue"
                  type="text"
                  value="${escapeHtml(model.venue)}"
                  placeholder="Optional"
                  autocomplete="off"
                >
              </label>
            </div>
          </details>

          <div class="setup-readiness" data-state="${isSetupRequired ? "required" : "ready"}">
            <div>
              <strong>Preparation setup · ${isSetupRequired ? "Required" : "Ready"}</strong>
              <span>${setupCopy}</span>
            </div>
            <button class="secondary-button" type="button" data-action="open-setup">
              ${isSetupRequired ? "Fix preparation setup" : "View setup"}
            </button>
          </div>

          <div class="event-actions">
            <button
              class="primary-button"
              id="prepare-footage"
              type="button"
              data-action="${primary.action}"
              ${primaryDisabled && !isSetupRequired ? "disabled" : ""}
            >
              ${primary.label}
            </button>
            <span class="action-consequence">${primary.consequence}</span>
          </div>
        </section>
      </div>
    `;
  }

  function stageDefinitions() {
    if (!isVerifiedCopy()) return BASE_STAGES;
    return [
      {
        name: "Copy & verify",
        description: "Durable originals checked against the card",
      },
      ...BASE_STAGES,
    ];
  }

  function stageStates(scenario) {
    const count = stageDefinitions().length;
    if (isVerifiedCopy()) {
      if (scenario === "queued") return ["current", ...Array(count - 1).fill("pending")];
      if (scenario === "running") return ["current", ...Array(count - 1).fill("pending")];
      if (scenario === "interrupted") {
        return ["interrupted", ...Array(count - 1).fill("pending")];
      }
      if (scenario === "failed") return ["failed", ...Array(count - 1).fill("pending")];
      if (scenario === "complete") return Array(count).fill("done");
      return Array(count).fill("pending");
    }

    if (scenario === "queued") {
      return ["current", ...Array(count - 1).fill("pending")];
    }
    if (scenario === "running") {
      return ["done", "current", ...Array(count - 2).fill("pending")];
    }
    if (scenario === "interrupted") {
      return ["done", "interrupted", ...Array(count - 2).fill("pending")];
    }
    if (scenario === "failed") {
      return ["done", "done", "done", "done", "failed", "pending"];
    }
    if (scenario === "complete") return Array(count).fill("done");
    return Array(count).fill("pending");
  }

  function stageListMarkup(scenario) {
    const stages = stageDefinitions();
    const states = stageStates(scenario);
    return stages.map((stage, index) => {
      const state = states[index];
      const stateCopy =
        state === "current" && scenario === "queued" ? "queued" : state;
      const marker =
        state === "done"
          ? "✓"
          : state === "current"
            ? "•"
            : state === "failed"
              ? "!"
              : state === "interrupted"
                ? "Ⅱ"
                : index + 1;
      return `
        <li class="stage-row" data-state="${state}">
          <span class="stage-marker" aria-hidden="true">${marker}</span>
          <span>
            <span class="stage-name">${stage.name}</span>
            <span class="stage-description">${stage.description}</span>
          </span>
          <span class="stage-status">${stateCopy}</span>
        </li>
      `;
    }).join("");
  }

  function analysisSpec(scenario) {
    const copy = isVerifiedCopy();
    const cardInPlace = usesCardInPlace();
    const base = {
      queued: {
        word: "Queued locally",
        title: `Waiting to prepare ${model.eventName}`,
        detail: "The job is recorded and will start when the local worker is ready.",
        stage: "Review copies",
        progress: 2,
        progressText: "Queued",
        tone: "normal",
        preservation:
          "You can close this window. The queued job, source reference, transfer choice, and event are preserved.",
        primary: null,
        secondary: { label: "Stop queued work", action: "stop" },
      },
      running: {
        word: "Analysis running",
        title: `Preparing ${model.eventName}`,
        detail: cardInPlace
          ? "Creating a useful first pass while the removable card remains connected."
          : "Creating a useful first pass from originals in the selected local folder.",
        stage: "Visual scan",
        progress: 42,
        progressText: "1 of 6 stages complete",
        tone: "normal",
        preservation:
          "Review copies are preserved. If this window closes, analysis can resume from the current stage.",
        primary: null,
        secondary: { label: "Stop after current file", action: "stop" },
      },
      interrupted: {
        word: "Analysis interrupted",
        title: "Preparation paused after Review copies",
        detail: cardInPlace
          ? "The removable card disconnected during the visual scan."
          : "The local analysis worker stopped during the visual scan.",
        stage: "Visual scan",
        progress: 31,
        progressText: "1 stage preserved",
        tone: "failure",
        preservation: cardInPlace
          ? "Review copies and the event are preserved. Reconnect the same card, then resume from Visual scan."
          : "Review copies and the event are preserved. Resume from Visual scan without reselecting the folder.",
        primary: { label: "Resume analysis", action: "resume" },
        secondary: { label: "Choose a different source", action: "choose-different" },
      },
      failed: {
        word: "Stage needs attention",
        title: "Thumbnails couldn’t finish",
        detail: "The local video helper stopped responding. The first four stages completed successfully.",
        stage: "Thumbnails",
        progress: 78,
        progressText: "4 stages preserved",
        tone: "failure",
        preservation:
          "Review copies, visual scan, queue order, and Library records are preserved. Retry starts at Thumbnails.",
        primary: { label: "Retry Thumbnails", action: "retry" },
        secondary: { label: "Choose a different source", action: "choose-different" },
      },
    };

    if (!copy) return base[scenario];

    const copySpecs = {
      queued: {
        word: "Transfer queued",
        title: `Waiting to copy and prepare ${model.eventName}`,
        detail: "The verified transfer is recorded and will begin when the local worker is ready.",
        stage: "Copy & verify",
        progress: 1,
        progressText: "Queued",
        tone: "normal",
        preservation:
          "You can close this window. The source, destination, transfer choice, and event are preserved.",
        primary: null,
        secondary: { label: "Stop queued transfer", action: "stop" },
      },
      running: {
        word: "Copying and verifying",
        title: `Securing originals for ${model.eventName}`,
        detail: "Each copied file is verified against the card before Film Room marks it complete.",
        stage: "Copy & verify",
        progress: 24,
        progressText: "62 of 138 files verified",
        tone: "normal",
        preservation:
          "62 verified files are preserved. If the card disconnects or this window closes, transfer resumes with the next incomplete file.",
        primary: null,
        secondary: { label: "Pause after current file", action: "stop" },
      },
      interrupted: {
        word: "Transfer interrupted",
        title: "Copy paused after 62 verified files",
        detail: "The camera card disconnected. Verified originals do not need to be copied again.",
        stage: "Copy & verify",
        progress: 24,
        progressText: "62 of 138 files preserved",
        tone: "failure",
        preservation:
          "Reconnect the same card to resume at file 63. Film Room will verify the card identity before continuing.",
        primary: { label: "Reconnect and resume copy", action: "resume" },
        secondary: { label: "Choose a different source", action: "choose-different" },
      },
      failed: {
        word: "Verification needs attention",
        title: "One original couldn’t be verified",
        detail: "C2364.MP4 differs from its card source. 61 verified files remain preserved.",
        stage: "Copy & verify",
        progress: 23,
        progressText: "61 of 138 files verified",
        tone: "failure",
        preservation:
          "Film Room kept the card file unchanged and removed only the incomplete copy. Retry starts with C2364.MP4.",
        primary: { label: "Retry C2364.MP4", action: "retry" },
        secondary: { label: "Choose a different source", action: "choose-different" },
      },
    };
    return copySpecs[scenario];
  }

  function sourceHandlingLabel() {
    if (isVerifiedCopy()) return "Copied and verified";
    if (usesCardInPlace()) return "Removable card used in place";
    return "Local folder used in place";
  }

  function analysisMarkup(scenario) {
    const spec = analysisSpec(scenario);
    return `
      <div class="analysis-layout">
        <section class="analysis-primary" data-tone="${spec.tone}" aria-labelledby="active-state-title">
          <p class="state-word">${spec.word}</p>
          <h2 id="active-state-title" tabindex="-1">${spec.title}</h2>
          <p class="state-detail">${spec.detail}</p>

          <div class="progress-block">
            <div class="progress-labels">
              <strong>${spec.stage}</strong>
              <span>${spec.progressText} · ${spec.progress}%</span>
            </div>
            <progress value="${spec.progress}" max="100" aria-label="Preparation progress">
              ${spec.progress}%
            </progress>
          </div>

          <p class="preservation-note">
            <span aria-hidden="true">↻</span>
            <span>${spec.preservation}</span>
          </p>

          <dl class="analysis-meta">
            <div><dt>Event</dt><dd>${escapeHtml(model.eventName)}</dd></div>
            <div><dt>Source</dt><dd title="${escapeHtml(model.source.path)}">${escapeHtml(model.source.path)}</dd></div>
            <div><dt>Handling</dt><dd>${sourceHandlingLabel()}</dd></div>
            <div><dt>Scope</dt><dd>${model.source.clips} clips · ${escapeHtml(model.source.size)}</dd></div>
          </dl>

          <div class="analysis-actions">
            ${spec.primary
              ? `<button class="primary-button" type="button" data-action="${spec.primary.action}">${spec.primary.label}</button>`
              : ""}
            ${spec.secondary
              ? `<button class="secondary-button" type="button" data-action="${spec.secondary.action}">${spec.secondary.label}</button>`
              : ""}
          </div>
        </section>

        <section class="analysis-stages" aria-labelledby="stage-list-title">
          <h3 id="stage-list-title">Preparation stages</h3>
          <ol class="stage-list">
            ${stageListMarkup(scenario)}
          </ol>
          <details class="stage-disclosure">
            <summary>What analysis can and cannot do</summary>
            <p>
              It makes review media, measures visible signals, and suggests an
              order. It does not identify athletes, understand the result of a
              play, or make Keep, Highlight, or Reject decisions.
            </p>
          </details>
        </section>
      </div>
    `;
  }

  function completionPreservation() {
    if (isVerifiedCopy()) {
      return `The camera card is unchanged. ${model.source.clips} originals were copied and verified in Film Room Originals.`;
    }
    if (usesCardInPlace()) {
      return "The camera card is unchanged. Reconnect it whenever Film Room needs originals for editor handoff or rebuilding.";
    }
    return "The selected folder is unchanged. Film Room references its originals in place and preserves local review media.";
  }

  function completeMarkup() {
    const verifiedRow = isVerifiedCopy()
      ? `<li><strong>Verified originals</strong><span>${model.source.clips} ready</span></li>`
      : `<li><strong>Source handling</strong><span>Used in place</span></li>`;
    return `
      <div class="analysis-layout">
        <section class="analysis-primary" aria-labelledby="active-state-title">
          <p class="state-word">Preparation complete</p>
          <h2 id="active-state-title" tabindex="-1">${escapeHtml(model.eventName)} is ready for Review</h2>
          <p class="state-detail">
            Review media and a suggested starting order are ready. No editorial
            decisions were made.
          </p>

          <div class="completion-count">
            <strong>${model.source.clips}</strong>
            <span>clips ready</span>
          </div>

          <p class="preservation-note">
            <span aria-hidden="true">✓</span>
            <span>${completionPreservation()}</span>
          </p>

          <dl class="analysis-meta">
            <div><dt>Event</dt><dd>${escapeHtml(model.eventName)}</dd></div>
            <div><dt>Batch</dt><dd>1 source batch added</dd></div>
            <div><dt>Source</dt><dd title="${escapeHtml(model.source.path)}">${escapeHtml(model.source.path)}</dd></div>
            <div><dt>Handling</dt><dd>${sourceHandlingLabel()}</dd></div>
          </dl>

          <div class="analysis-actions">
            <button class="primary-button" id="open-review" type="button" data-action="open-review">
              Open Review
            </button>
            <button class="secondary-button" type="button" data-action="add-more">
              Add more footage
            </button>
          </div>
        </section>

        <section class="analysis-stages" aria-labelledby="prepared-title">
          <h3 id="prepared-title">Prepared locally</h3>
          <ul class="completion-summary">
            ${verifiedRow}
            <li><strong>Review copies</strong><span>${model.source.clips} ready</span></li>
            <li><strong>Suggested order</strong><span>Ready</span></li>
            <li><strong>Thumbnails</strong><span>${model.source.clips} ready</span></li>
            <li><strong>Action hints</strong><span>7 unconfirmed</span></li>
          </ul>
          <details class="stage-disclosure">
            <summary>About the suggested order</summary>
            <p>
              It is an attention aid based on visible signals. You can change
              the order and make every decision yourself in Review.
            </p>
          </details>
        </section>
      </div>
    `;
  }

  function render({ focusTarget = null } = {}) {
    const scenario = model.scenario;
    dom.scenario.value = scenario;
    dom.sourceExample.value = model.sourceExample;

    if (["idle", "ready", "setup"].includes(scenario)) {
      setTaskHeader({
        eyebrow: `Ingest · ${model.eventName || "New event"}`,
        title: "Add footage",
        consequence:
          "Choose a camera card or local folder, assign its event, and prepare it for Review.",
        position: "Next: prepare locally",
      });
      dom.surface.innerHTML = entryMarkup();
    } else if (scenario === "complete") {
      setTaskHeader({
        eyebrow: "Ingest · Complete",
        title: "Ready for Review",
        consequence: `${model.eventName} has local review media and a suggested starting order.`,
        position: `${model.source.clips} clips prepared`,
      });
      dom.surface.innerHTML = completeMarkup();
    } else {
      const spec = analysisSpec(scenario);
      setTaskHeader({
        eyebrow: `Ingest · ${spec.word}`,
        title:
          scenario === "failed" || scenario === "interrupted"
            ? "Recover preparation"
            : "Preparing footage",
        consequence: `${model.eventName} · ${spec.stage}`,
        position:
          scenario === "failed" || scenario === "interrupted"
            ? "Recovery available"
            : "Running locally",
      });
      dom.surface.innerHTML = analysisMarkup(scenario);
    }

    updateUrl();
    if (focusTarget) focusSoon(focusTarget);
  }

  function chooseSource() {
    clearQueuedTimer();
    seedSource();
    model.setupReady = true;
    model.scenario = "ready";
    render();
    setStatus(
      model.source.kind === "card"
        ? "Removable camera card detected. Choose copy and verify or analyze in place."
        : "Local footage folder selected. Originals will be used in place.",
    );
    focusSoon("#event-target");
  }

  function startPreparation() {
    if (!model.source || !model.eventName.trim() || !model.setupReady) return;
    clearQueuedTimer();
    model.scenario = "queued";
    render({ focusTarget: "#active-state-title" });
    setStatus(
      isVerifiedCopy()
        ? `${model.eventName} queued for verified copy and local preparation.`
        : `${model.eventName} queued for local preparation.`,
    );
    model.queuedTimer = window.setTimeout(() => {
      if (model.scenario !== "queued") return;
      model.scenario = "running";
      render({ focusTarget: "#active-state-title" });
      setStatus(
        isVerifiedCopy()
          ? "Copy and verification started. 62 of 138 files are preserved."
          : "Analysis started. Review copies completed; Visual scan is running.",
      );
      model.queuedTimer = null;
    }, 900);
  }

  function openSetup(invoker) {
    model.setupInvoker = invoker || document.activeElement;
    dom.setupEventName.textContent = model.eventName || "New event";
    dom.setupDialog.showModal();
    window.requestAnimationFrame(() => {
      (isVerifiedCopy() ? dom.originalsFolder : dom.reviewMediaFolder).focus();
    });
  }

  function closeSetup({ saved = false } = {}) {
    if (dom.setupDialog.open) dom.setupDialog.close();
    if (saved) {
      model.setupReady = true;
      if (["setup", "failed"].includes(model.scenario)) model.scenario = "ready";
      render();
      setStatus("Preparation setup saved. Source, transfer choice, and event preserved.");
      focusSoon("#prepare-footage");
      return;
    }
    model.setupInvoker?.focus?.();
  }

  function openKeys(invoker) {
    model.keysInvoker = invoker || document.activeElement;
    dom.keysDialog.showModal();
    window.requestAnimationFrame(() => document.querySelector("#close-keys")?.focus());
  }

  function closeKeys() {
    if (dom.keysDialog.open) dom.keysDialog.close();
    model.keysInvoker?.focus?.();
  }

  function clearSource({ preserveEvent = false } = {}) {
    model.source = null;
    model.scenario = "idle";
    model.setupReady = true;
    if (!preserveEvent) {
      model.eventTarget = "new";
      model.eventName = "";
      model.draftEventName = "";
      model.venue = "";
    }
  }

  function scenarioStatus(scenario) {
    const copy = isVerifiedCopy();
    return {
      idle: model.eventName
        ? `Ready to add another source batch to ${model.eventName}.`
        : "Ready for a footage folder.",
      ready:
        model.source?.kind === "card"
          ? "Removable card selected. Transfer choice and event are ready."
          : "Local folder selected. Ready to analyze in place.",
      setup: "Preparation setup required. Source, transfer choice, and event are preserved.",
      queued: copy
        ? "Verified transfer queued locally."
        : "Analysis queued locally. The source reference is preserved.",
      running: copy
        ? "Copy and verification are running. Completed files are preserved."
        : "Visual scan is running. Review copies are preserved.",
      interrupted: copy
        ? "Transfer interrupted. Reconnect the same card to resume."
        : "Analysis interrupted. Completed work is preserved.",
      failed: copy
        ? "One file needs verification. 61 verified files are preserved."
        : "Thumbnails need attention. Four completed stages are preserved.",
      complete: `${model.source?.clips ?? 0} clips are ready. Open Review or add more footage.`,
    }[scenario];
  }

  function setScenario(scenario) {
    clearQueuedTimer();
    model.scenario = scenario;

    if (scenario === "idle") {
      clearSource();
    } else {
      seedSource();
      model.setupReady = scenario !== "setup";
    }

    const focusTarget =
      scenario === "complete"
        ? "#open-review"
        : ["queued", "running", "interrupted", "failed"].includes(scenario)
          ? "#active-state-title"
          : null;
    render({ focusTarget });
    setStatus(scenarioStatus(scenario));
  }

  dom.surface.addEventListener("click", (event) => {
    const actionControl = event.target.closest("[data-action]");
    if (!actionControl) return;
    const action = actionControl.dataset.action;

    if (action === "choose-source") {
      chooseSource();
      return;
    }
    if (action === "analyze") {
      startPreparation();
      return;
    }
    if (action === "open-setup") {
      openSetup(actionControl);
      return;
    }
    if (action === "stop") {
      clearQueuedTimer();
      model.scenario = "interrupted";
      render({ focusTarget: "#active-state-title" });
      setStatus(
        isVerifiedCopy()
          ? "Transfer paused safely. Verified originals are preserved."
          : "Analysis stopped safely. Completed work is preserved.",
      );
      return;
    }
    if (action === "resume") {
      model.scenario = "running";
      render({ focusTarget: "#active-state-title" });
      setStatus(
        isVerifiedCopy()
          ? "Verified transfer resumed at file 63."
          : "Analysis resumed from Visual scan.",
      );
      return;
    }
    if (action === "retry") {
      model.scenario = "running";
      render({ focusTarget: "#active-state-title" });
      setStatus(
        isVerifiedCopy()
          ? "Retrying C2364.MP4. The other 61 verified files are unchanged."
          : "Retry started at Thumbnails. Earlier stages remain preserved.",
      );
      return;
    }
    if (action === "choose-different") {
      clearSource({ preserveEvent: true });
      model.eventTarget = "existing";
      model.existingEventName = model.eventName;
      render();
      setStatus(`Ready to choose another source for ${model.eventName}.`);
      focusSoon("[data-action='choose-source']");
      return;
    }
    if (action === "add-more") {
      const completedEvent = model.eventName;
      clearSource({ preserveEvent: true });
      model.eventTarget = "existing";
      model.existingEventName = completedEvent;
      model.eventName = completedEvent;
      render();
      setStatus(`Ready to add another source batch to ${completedEvent}.`);
      focusSoon("[data-action='choose-source']");
      return;
    }
    if (action === "open-review") {
      setStatus(`Opening Review for ${model.eventName}.`);
      window.location.href = "../desktop-review-direct-grid/";
    }
  });

  dom.surface.addEventListener("input", (event) => {
    if (event.target.id === "event-name") {
      model.eventName = event.target.value;
      model.draftEventName = event.target.value;
      dom.eventContext.textContent = model.eventName.trim() || "New event";
      const prepare = document.querySelector("#prepare-footage");
      if (prepare && model.setupReady) prepare.disabled = !model.eventName.trim();
    } else if (event.target.id === "event-date") {
      model.eventDate = event.target.value;
    } else if (event.target.id === "event-venue") {
      model.venue = event.target.value;
    }
  });

  dom.surface.addEventListener("change", (event) => {
    if (event.target.id === "event-name") {
      setStatus(`Event named ${model.eventName || "New event"}.`);
      return;
    }
    if (event.target.id === "event-target") {
      model.eventTarget = event.target.value;
      model.eventName =
        model.eventTarget === "existing"
          ? model.existingEventName
          : model.draftEventName || model.source?.inferredEvent || "";
      render({
        focusTarget: model.eventTarget === "new" ? "#event-name" : "#event-target",
      });
      setStatus(
        model.eventTarget === "existing"
          ? `Source batch will be added to ${model.eventName}.`
          : "Creating a new event from this source batch.",
      );
      return;
    }
    if (event.target.name === "transfer-mode") {
      model.transferMode = event.target.value;
      render({ focusTarget: `[name='transfer-mode'][value='${model.transferMode}']` });
      setStatus(
        model.transferMode === "copy"
          ? "Film Room will copy, verify, then analyze. The card stays unchanged."
          : "Film Room will analyze in place. Keep the card available for handoff.",
      );
    }
  });

  dom.scenario.addEventListener("change", (event) => {
    setScenario(event.target.value);
  });

  dom.sourceExample.addEventListener("change", (event) => {
    clearQueuedTimer();
    model.sourceExample = event.target.value;
    model.transferMode = model.sourceExample === "card" ? "copy" : "inplace";
    if (model.scenario !== "idle" || model.source) seedSource();
    render();
    setStatus(
      model.sourceExample === "card"
        ? "Prototype source changed to a removable camera card."
        : "Prototype source changed to an ordinary local folder.",
    );
  });

  document.querySelector("#open-settings").addEventListener("click", (event) => {
    openSetup(event.currentTarget);
  });

  document.querySelector("#open-keys").addEventListener("click", (event) => {
    openKeys(event.currentTarget);
  });

  document.querySelector("#close-setup").addEventListener("click", () => {
    closeSetup();
  });

  document.querySelector("#cancel-setup").addEventListener("click", () => {
    closeSetup();
  });

  dom.setupForm.addEventListener("submit", (event) => {
    event.preventDefault();
    const fields = [dom.originalsFolder, dom.reviewMediaFolder, dom.libraryFolder];
    const firstEmpty = fields.find((field) => !field.value.trim());
    if (firstEmpty) {
      firstEmpty.setCustomValidity("Choose a local folder.");
      firstEmpty.reportValidity();
      firstEmpty.focus();
      return;
    }
    fields.forEach((field) => field.setCustomValidity(""));
    closeSetup({ saved: true });
  });

  dom.setupDialog.addEventListener("cancel", (event) => {
    event.preventDefault();
    closeSetup();
  });

  document.querySelector("#close-keys").addEventListener("click", () => {
    closeKeys();
  });

  dom.keysDialog.addEventListener("cancel", (event) => {
    event.preventDefault();
    closeKeys();
  });

  document.addEventListener("keydown", (event) => {
    const key = event.key.toLowerCase();
    const isOpenCommand = (event.metaKey || event.ctrlKey) && key === "o";
    if (isOpenCommand) {
      event.preventDefault();
      if (!dom.setupDialog.open && !dom.keysDialog.open) chooseSource();
      return;
    }

    const target = event.target;
    const isTyping =
      target instanceof HTMLInputElement ||
      target instanceof HTMLTextAreaElement ||
      target instanceof HTMLSelectElement ||
      target.isContentEditable;
    if (isTyping) return;

    if (event.key === "?" && !dom.setupDialog.open && !dom.keysDialog.open) {
      event.preventDefault();
      openKeys(document.activeElement);
    }
  });

  const initialUrl = new URL(window.location.href);
  const initialScenario = initialUrl.searchParams.get("state");
  const validScenarios = new Set(
    [...dom.scenario.options].map((option) => option.value),
  );
  model.sourceExample =
    initialUrl.searchParams.get("source") === "card" ? "card" : "local";
  model.transferMode =
    initialUrl.searchParams.get("transfer") === "inplace" ? "inplace" : "copy";
  setScenario(validScenarios.has(initialScenario) ? initialScenario : "idle");
})();
