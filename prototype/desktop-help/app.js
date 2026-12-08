(() => {
  "use strict";

  const TOPICS = [
    {
      id: "start",
      title: "Start & move through Film Room",
      description: "Events, the four-step job, and what happens next",
      keywords: "add footage ingest event workflow start first run next",
    },
    {
      id: "review",
      title: "Review & Inspect controls",
      description: "Decisions, playback, trim, rationale, and keyboard",
      keywords: "keep highlight reject undecided review inspect trim color keys playback shuttle rationale",
    },
    {
      id: "deliver",
      title: "Deliver or editor handoff",
      description: "Local recipient outputs versus continued editing",
      keywords: "deliver output reel report captions handoff editor package premiere resolve final cut",
    },
    {
      id: "library",
      title: "Find clips across events",
      description: "Library search, saved searches, and opening Review",
      keywords: "library search filter saved search missing media clip event",
    },
    {
      id: "recovery",
      title: "Fix interrupted work",
      description: "Activity, machine warnings, missing files, and retry",
      keywords: "activity job failed partial interrupted missing files log retry cancel settings machine check",
    },
    {
      id: "privacy",
      title: "Files, privacy & sharing",
      description: "What stays local and what exports can contain",
      keywords: "privacy local upload sharing paths logs source footage analytics cloud telemetry",
    },
    {
      id: "compatibility",
      title: "Compatibility & beta limits",
      description: "Supported Mac, media, beta status, and support boundary",
      keywords: "compatibility beta mac apple silicon mp4 support issue version contact",
    },
    {
      id: "data",
      title: "Data & recovery",
      description: "Readable export, backup, restore, and leave safely",
      keywords: "data export backup restore delete remove exit recovery rollback",
      consequence: true,
    },
  ];

  const SCENARIOS = {
    home: { topic: "home", returnTarget: "film-room" },
    review: { topic: "review", returnTarget: "review" },
    "no-results": {
      topic: "home",
      returnTarget: "film-room",
      search: "upload athletes automatically",
    },
    "backup-failure": {
      topic: "data",
      returnTarget: "film-room",
      lifecycle: "overview",
      backupFailure: true,
    },
    "restore-invalid": {
      topic: "data",
      returnTarget: "film-room",
      lifecycle: "restore",
      restoreFile: "older-film-room-export.zip",
      restorePhrase: "RESTORE",
      restoreInvalid: true,
    },
    "active-jobs": {
      topic: "data",
      returnTarget: "film-room",
      lifecycle: "restore",
      activeJobs: 2,
    },
    "restore-success": {
      topic: "data",
      returnTarget: "film-room",
      lifecycle: "restore",
      restoreResult: "success",
    },
    "exit-failure": {
      topic: "data",
      returnTarget: "film-room",
      lifecycle: "exit",
      exitPhrase: "DELETE LOCAL FILM ROOM DATA",
      exitFailure: true,
    },
    "exit-success": {
      topic: "data",
      returnTarget: "film-room",
      lifecycle: "exit",
      exitResult: "success",
    },
  };

  const RETURN_TARGETS = {
    "film-room": {
      label: "Return to Film Room",
      href: "../desktop-ingest/",
      title: "Film Room",
      copy: "Your current workspace remains available.",
    },
    review: {
      label: "Return to Review",
      href: "../desktop-review-direct-grid/",
      title: "Event One 2026 · C2351",
      copy: "Working event, selected clip, decision, and Review position remain preserved.",
    },
    ingest: {
      label: "Return to Add footage",
      href: "../desktop-ingest/",
      title: "Add footage",
      copy: "Source, transfer choice, and event draft remain preserved.",
    },
    deliver: {
      label: "Return to Deliver",
      href: "../desktop-deliver/",
      title: "Deliver",
      copy: "Working event, output, settings, and manifest remain preserved.",
    },
    activity: {
      label: "Return to Activity",
      href: "../desktop-activity/",
      title: "Recent activity",
      copy: "Selected work record and its readable recovery state remain preserved.",
    },
    settings: {
      label: "Return to Settings",
      href: "../desktop-settings/",
      title: "Settings · This Mac",
      copy: "Current section and unsaved values remain preserved.",
    },
  };

  const dom = {
    headerReturn: document.querySelector("#header-return"),
    headerReturnLabel: document.querySelector("#header-return-label"),
    taskEyebrow: document.querySelector("#task-eyebrow"),
    taskTitle: document.querySelector("#help-job"),
    taskConsequence: document.querySelector("#task-consequence"),
    search: document.querySelector("#help-search"),
    topicItems: document.querySelector("#topic-items"),
    topicCount: document.querySelector("#topic-count"),
    returnTitle: document.querySelector("#return-context-title"),
    returnCopy: document.querySelector("#return-context-copy"),
    content: document.querySelector("#help-content"),
    article: document.querySelector("#article-content"),
    status: document.querySelector("#status-message"),
    scenario: document.querySelector("#scenario-select"),
    focusSearch: document.querySelector("#focus-search"),
    dialog: document.querySelector("#confirmation-dialog"),
    dialogEyebrow: document.querySelector("#confirmation-eyebrow"),
    dialogTitle: document.querySelector("#confirmation-title"),
    dialogCopy: document.querySelector("#confirmation-copy"),
    closeDialog: document.querySelector("#close-confirmation"),
    cancelDialog: document.querySelector("#cancel-confirmation"),
    commitDialog: document.querySelector("#commit-confirmation"),
  };

  const params = new URLSearchParams(window.location.search);
  const requestedState = params.get("state");
  const requestedFrom = params.get("from");
  const initialScenario = requestedFrom === "review"
    ? "review"
    : Object.hasOwn(SCENARIOS, requestedState)
      ? requestedState
      : "home";

  const model = {
    scenario: initialScenario,
    topic: "home",
    returnTarget: "film-room",
    search: "",
    lifecycle: "overview",
    backupFailure: false,
    backupResult: "",
    restoreFile: "",
    restorePhrase: "",
    restoreInvalid: false,
    restoreResult: "",
    exitPhrase: "",
    exitFailure: false,
    exitResult: "",
    activeJobs: 0,
    busy: false,
    dialogAction: "",
    dialogInvoker: null,
  };

  function escapeHtml(value) {
    return String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }

  function announce(message) {
    dom.status.textContent = message;
  }

  function currentReturn() {
    return RETURN_TARGETS[model.returnTarget] || RETURN_TARGETS["film-room"];
  }

  function filteredTopics() {
    const query = model.search.trim().toLowerCase();
    if (!query) return TOPICS;
    const terms = query.split(/\s+/).filter(Boolean);
    return TOPICS.filter((topic) => {
      const haystack = `${topic.title} ${topic.description} ${topic.keywords}`.toLowerCase();
      return terms.every((term) => haystack.includes(term));
    });
  }

  function renderFrame() {
    const ret = currentReturn();
    const contextual = model.returnTarget !== "film-room";
    dom.headerReturn.href = ret.href;
    dom.headerReturnLabel.textContent = ret.label;
    dom.returnTitle.textContent = ret.title;
    dom.returnCopy.textContent = ret.copy;
    dom.taskEyebrow.textContent = contextual
      ? `Help for ${model.returnTarget === "review" ? "Review" : ret.title}`
      : model.topic === "data"
        ? "Help · Data & recovery"
        : "Help · Local guide";
    dom.taskTitle.textContent = model.topic === "data"
      ? model.lifecycle === "restore"
        ? "Restore Film Room state"
        : model.lifecycle === "exit"
          ? "Remove Film Room data from this Mac"
          : "Protect or move your Film Room state"
      : contextual
        ? "Get help without losing your place"
        : "Find an answer or recover safely";
    dom.taskConsequence.textContent = model.topic === "data"
      ? "Export and backup preserve state. Restore replaces the current library and Settings. Exit writes a verified package before removing only Film Room-owned local state."
      : contextual
        ? `${ret.copy} Reading Help changes nothing.`
        : "Help explains the next action and its consequence. Reading Help never changes footage, decisions, settings, or local files.";
  }

  function renderTopics() {
    const topics = filteredTopics();
    dom.topicCount.textContent = String(topics.length);
    dom.topicItems.innerHTML = topics.length
      ? topics.map((topic) => `
          <button class="topic-item ${model.topic === topic.id ? "active" : ""}"
            type="button" data-topic="${topic.id}"
            aria-current="${model.topic === topic.id ? "page" : "false"}">
            <span>
              <strong>${escapeHtml(topic.title)}</strong>
              <small>${escapeHtml(topic.description)}</small>
            </span>
            ${topic.consequence ? '<span class="consequence-label">Protected</span>' : ""}
          </button>`).join("")
      : `
        <div class="nav-empty">
          <strong>No matching topics</strong>
          <button class="text-button" id="clear-nav-search" type="button">Clear search</button>
        </div>`;

    dom.topicItems.querySelectorAll("[data-topic]").forEach((button) => {
      button.addEventListener("click", () => openTopic(button.dataset.topic));
    });
    dom.topicItems.querySelector("#clear-nav-search")?.addEventListener("click", clearSearch);
  }

  function topicHeader(eyebrow, title, copy) {
    return `
      <header class="article-header">
        <p class="eyebrow">${escapeHtml(eyebrow)}</p>
        <h2>${escapeHtml(title)}</h2>
        <p class="article-lead">${escapeHtml(copy)}</p>
      </header>`;
  }

  function homeMarkup() {
    const results = filteredTopics();
    if (model.search.trim()) {
      if (!results.length) {
        return `
          ${topicHeader("Search Help", "No Help topics match", `No local topic matches “${model.search}”.`)}
          <div class="empty-state">
            <strong>Try the job or consequence</strong>
            <p>Search for a Film Room task such as “trim”, “missing files”, “output”, “backup”, or “restore”.</p>
            <button class="primary-button" id="clear-search" type="button">Clear search</button>
          </div>`;
      }
      return `
        ${topicHeader("Search Help", `${results.length} ${results.length === 1 ? "topic" : "topics"} found`, `Results for “${model.search}”.`)}
        <div class="result-list">
          ${results.map((topic, index) => `
            <button class="result-row" type="button" data-result="${topic.id}">
              <span class="result-index">${index + 1}</span>
              <span>
                <strong>${escapeHtml(topic.title)}</strong>
                <small>${escapeHtml(topic.description)}</small>
              </span>
              <span aria-hidden="true">›</span>
            </button>`).join("")}
        </div>
        <p class="keyboard-note"><kbd>Enter</kbd> opens the first result. <kbd>Esc</kbd> clears search.</p>`;
    }
    return `
      ${topicHeader("Operator guide", "What do you need to do?", "Choose a task or search using the words you see in Film Room.")}
      <div class="answer-list">
        <button class="answer-row" type="button" data-result="review">
          <span><strong>Make or change a clip decision</strong><small>Review, Inspect, playback, trim, rationale, and keys</small></span>
          <span aria-hidden="true">›</span>
        </button>
        <button class="answer-row" type="button" data-result="recovery">
          <span><strong>Understand failed or interrupted work</strong><small>See what stopped, what remains, and the safe retry</small></span>
          <span aria-hidden="true">›</span>
        </button>
        <button class="answer-row" type="button" data-result="deliver">
          <span><strong>Create files or continue in another editor</strong><small>Choose Deliver for recipients or Handoff for editing</small></span>
          <span aria-hidden="true">›</span>
        </button>
        <button class="answer-row protected-row" type="button" data-result="data">
          <span><strong>Export, back up, restore, or leave safely</strong><small>Review exact inclusions and consequences before acting</small></span>
          <span class="consequence-label">Protected</span>
        </button>
      </div>
      <div class="boundary-note">
        <strong>Help is local and read-only</strong>
        <p>Film Room does not search the web, contact support, send diagnostics, inspect footage, or change your current work when Help opens.</p>
      </div>`;
  }

  function startMarkup() {
    return `
      ${topicHeader("Start here", "One event, four operator jobs", "Choose footage and an event, decide every clip, create local outputs, then package work for another editor when needed.")}
      <ol class="step-list">
        <li><strong>Add footage</strong><span>Choose a camera card or any local footage folder, assign it to an event, choose transfer behavior, and explicitly start local preparation.</span></li>
        <li><strong>Review</strong><span>Work directly through the aspect-aware board. Open Inspect only when a clip needs larger playback, frame steps, trim, correction, or more context.</span></li>
        <li><strong>Deliver</strong><span>Choose one recipient output, inspect its exact derived manifest, adjust by exception, generate locally, and reveal the files.</span></li>
        <li><strong>Handoff</strong><span>Create a same-Mac reference package or a verified portable package for work that continues in a full editor.</span></li>
      </ol>
      <div class="boundary-note">
        <strong>You remain the editor</strong>
        <p>Analysis can order attention and explain placement. It does not decide what is good, identify athletes, write your rationale, coach players, or publish anything.</p>
      </div>`;
  }

  function reviewMarkup() {
    return `
      ${topicHeader("Review & Inspect", "Decide clips quickly; inspect only when needed", "Review is the complete repetitive workspace. Inspect is an optional precision view over the same selection and event.")}
      <section class="article-section">
        <h3>Decisions</h3>
        <div class="key-list">
          <div><kbd>P</kbd><span><strong>Keep</strong><small>Usable footage worth retaining</small></span></div>
          <div><kbd>H</kbd><span><strong>Highlight</strong><small>A keep that should advance to the shortlist</small></span></div>
          <div><kbd>X</kbd><span><strong>Reject</strong><small>Not useful for this event; source footage is not deleted</small></span></div>
          <div><kbd>U</kbd><span><strong>Undecided</strong><small>Return the current clip to undecided</small></span></div>
          <div><kbd>N</kbd><span><strong>Next undecided</strong><small>Continue the unfinished review loop</small></span></div>
          <div><kbd>⌘Z</kbd><span><strong>Undo</strong><small>Undo the latest saved decision</small></span></div>
        </div>
      </section>
      <section class="article-section">
        <h3>Playback and precision</h3>
        <div class="key-list compact-keys">
          <div><kbd>Space</kbd><span>Play or pause</span></div>
          <div><kbd>J K L</kbd><span>Reverse, stop, or forward shuttle</span></div>
          <div><kbd>← →</kbd><span>Frame-step in Inspect</span></div>
          <div><kbd>I O</kbd><span>Set trim points on the playback timeline</span></div>
          <div><kbd>M</kbd><span>Mute or restore audio</span></div>
          <div><kbd>Enter</kbd><span>Open Inspect from Review</span></div>
          <div><kbd>↑ ↓</kbd><span>Change clips in Inspect</span></div>
          <div><kbd>Esc</kbd><span>Return to the same Review card</span></div>
        </div>
      </section>
      <div class="boundary-note">
        <strong>Rationale and analysis are different</strong>
        <p>Your optional one-line rationale is editable and stays with the clip. “Why this clip is here” is read-only attention guidance, never your editorial reasoning.</p>
      </div>`;
  }

  function deliverMarkup() {
    return `
      ${topicHeader("Deliver or Handoff?", "Choose by who works next", "Both use saved Review work. Neither automatically uploads, sends, posts, or proves recipient delivery.")}
      <div class="comparison">
        <section>
          <p class="eyebrow">For a recipient</p>
          <h3>Deliver</h3>
          <p>Create reviewed clips, a highlight reel, an event report, caption drafts, or inspect generated files.</p>
          <p>Review the exact manifest first. Excluding one clip from one output does not change its Review decision.</p>
          <a class="secondary-button" href="../desktop-deliver/">Open Deliver</a>
        </section>
        <section>
          <p class="eyebrow">For continued editing</p>
          <h3>Handoff</h3>
          <p>Create a same-Mac reference package or copy and verify included media for another editor.</p>
          <p>The package keeps the complete decision map without adding Reject media to the usable media set.</p>
          <a class="secondary-button" href="../desktop-handoff/">Open Handoff</a>
        </section>
      </div>`;
  }

  function libraryMarkup() {
    return `
      ${topicHeader("Library", "Find a known clip across events", "Library is a read-only reference workspace until you explicitly open a result in Review.")}
      <ul class="plain-list">
        <li><strong>Search or choose scope.</strong> All events, one event, or an operator-saved search sets the durable scope.</li>
        <li><strong>Narrow with facts you control.</strong> Decision, confirmed tags, shot date, availability, capture block, and lens are query facets.</li>
        <li><strong>Select and preview.</strong> Playback and selection do not change the working event or the clip’s decision.</li>
        <li><strong>Open in Review.</strong> This explicit action changes the working event and restores the clip as the current Review selection.</li>
      </ul>
      <div class="boundary-note">
        <strong>Missing media keeps its record</strong>
        <p>A missing file does not erase the clip identity, event, decision, rationale, confirmed tags, or route back to Review.</p>
      </div>`;
  }

  function recoveryMarkup() {
    return `
      ${topicHeader("Recovery", "Start with the place that owns the problem", "A readable cause, preserved work, operator-owned fix, and retry should precede raw logs.")}
      <div class="route-list">
        <section>
          <div><p class="eyebrow">Work stopped or is still running</p><h3>Open Activity</h3></div>
          <p>Inspect the durable record, current stage or file, completed work, readable failure, safe retry, and local log.</p>
          <a class="secondary-button" href="../desktop-activity/">Open recent Activity</a>
        </section>
        <section>
          <div><p class="eyebrow">Folder or local tool warning</p><h3>Open Machine check</h3></div>
          <p>Confirm local tools and configured-folder reachability. Settings never silently substitutes another folder.</p>
          <a class="secondary-button" href="../desktop-settings/?state=machine-issue">Open Settings</a>
        </section>
      </div>
      <section class="article-section">
        <h3>Before asking for help</h3>
        <ol class="plain-list">
          <li>Record the Activity number, state, stage, and operator-readable error.</li>
          <li>Note the Machine-check warning, Film Room version, macOS version, Mac model, event, and exact action.</li>
          <li>Inspect a job log or startup diagnostic before sharing it; either can contain private local paths and event details.</li>
          <li>Do not send source footage by default.</li>
        </ol>
      </section>
      <div class="attention-note">
        <strong>No dedicated support channel</strong>
        <p>The current closed beta has no monitored support address or response commitment. An invitation channel may be used best effort, but nobody is on call.</p>
      </div>`;
  }

  function privacyMarkup() {
    return `
      ${topicHeader("Local data", "Film Room does not send your work", "Core analysis, Review, and generation run on this Mac through a loopback-only local service.")}
      <div class="ownership-list">
        <section><strong>Film Room app data</strong><p>Library, source paths and hashes, analysis, decisions, rationales, captions, settings, proxies, thumbnails, renders, logs, recovery copies, and startup diagnostics.</p></section>
        <section><strong>Your chosen folders</strong><p>Source or archive footage, referenced brand PNGs, finished work, portable editor packages, and exit packages.</p></section>
        <section><strong>Nothing automatic</strong><p>No account, hosted footage library, analytics SDK, crash upload, automatic updater, automatic publishing, or background support upload.</p></section>
      </div>
      <div class="attention-note">
        <strong>Inspect before sharing</strong>
        <p>Readable exports, backups, reports, job logs, and diagnostics can contain paths, rationales, captions, and event details. Film Room never sends them itself. A cloud-synced destination follows that provider’s behavior, not Film Room’s.</p>
      </div>`;
  }

  function compatibilityMarkup() {
    return `
      ${topicHeader("0.1 closed beta", "Supported environment and honest limits", "Compatibility evidence is exact to the tested beta candidate; it is not a universal media promise.")}
      <dl class="fact-list">
        <div><dt>Mac</dt><dd>Apple silicon, macOS 12 or later</dd></div>
        <div><dt>Operator</dt><dd>One local macOS account and one Film Room process at a time</dd></div>
        <div><dt>Media</dt><dd>Top-level MP4 files matching configured filename patterns; other containers and codecs are unproven</dd></div>
        <div><dt>Work</dt><dd>One local analysis job at a time; queued and running work appears in Activity</dd></div>
        <div><dt>Network</dt><dd>No account, hosted library, collaboration, automatic upload, or automatic post</dd></div>
        <div><dt>Support</dt><dd>No dedicated channel or response commitment in the current closed beta</dd></div>
      </dl>
      <div class="boundary-note">
        <strong>Known release gaps remain visible</strong>
        <p>Cold-machine, representative-event, VoiceOver, support ownership, and measured performance/storage receipts remain separate from code and package checks.</p>
      </div>`;
  }

  function overviewDataMarkup() {
    const backupProblem = model.backupResult === "failure"
      ? `<div class="problem-panel" id="backup-problem" role="alert" tabindex="-1">
          <strong>Backup was not created</strong>
          <p>Film Room could not create a consistent database snapshot. No backup was downloaded and the current library and Settings are unchanged.</p>
          <button class="secondary-button" id="retry-backup" type="button">Try backup again</button>
        </div>`
      : "";
    const backupSuccess = model.backupResult === "success"
      ? `<div class="success-panel" id="backup-success" role="status" tabindex="-1">
          <strong>Restorable backup is ready</strong>
          <p>film-room-backup-20260727T201400Z.filmroom-backup.zip · 18.4 MB · source footage not included</p>
        </div>`
      : "";
    return `
      ${topicHeader("Data & recovery", "Choose the consequence first", "Export and backup preserve state. Restore replaces current state. Exit removes Film Room-owned local state only after preserving a verified package.")}
      <div class="data-action-list">
        <section>
          <div>
            <p class="eyebrow">Readable, not restorable</p>
            <h3>Export a readable copy of your data</h3>
            <p>Includes library tables and non-secret configuration for inspection or migration planning. Source video is not copied.</p>
          </div>
          <button class="secondary-button" id="download-export" type="button">Download readable JSON</button>
        </section>
        <section>
          <div>
            <p class="eyebrow">Restorable state</p>
            <h3>Back up Film Room</h3>
            <p>Includes the checksummed database, decisions, captions, job history, Settings, optional brand paths, and readable JSON.</p>
            <p class="minor-copy">Excludes source footage, brand PNG files, proxies, thumbnails, renders, handoff links, and logs.</p>
          </div>
          <button class="primary-button" id="download-backup" type="button">Download restorable backup</button>
        </section>
        <section class="consequence-row">
          <div>
            <p class="eyebrow">Replaces current state</p>
            <h3>Restore a Film Room backup</h3>
            <p>Validates the complete archive, keeps a rollback backup, replaces the library and Settings, then requires restart.</p>
          </div>
          <button class="secondary-button" id="open-restore" type="button">Review restore</button>
        </section>
        <section class="danger-row">
          <div>
            <p class="eyebrow">Removes app-owned state</p>
            <h3>Remove Film Room data from this Mac</h3>
            <p>Writes and verifies a restorable exit package before removing known Film Room-owned data. Sources and finished work remain.</p>
          </div>
          <button class="danger-outline-button" id="open-exit" type="button">Review local-data exit</button>
        </section>
      </div>
      ${backupProblem}
      ${backupSuccess}
      <div class="attention-note">
        <strong>Private operator data</strong>
        <p>Exports and backups can contain local paths, rationales, captions, event details, and job history. Inspect them before sharing.</p>
      </div>`;
  }

  function activeWorkMarkup(action) {
    return `
      <div class="problem-panel" id="active-work-problem" role="alert">
        <strong>${model.activeJobs} queued or running jobs block ${action}</strong>
        <p>Finish or cancel active work first. Film Room will not replace or remove state while local work is changing.</p>
        <a class="secondary-button" href="../desktop-activity/">Open Activity</a>
      </div>`;
  }

  function restoreMarkup() {
    if (model.restoreResult === "success") {
      return `
        ${topicHeader("Restore complete", "Quit and reopen Film Room", "The selected backup replaced the local library and Settings after complete validation.")}
        <div class="success-panel prominent-result" id="restore-success" role="status" tabindex="-1">
          <strong>Film Room state was restored</strong>
          <p>A rollback backup of the previous state remains at:</p>
          <code>…/Film Room/recovery/pre-restore-20260727T201822Z-a41c8e7d.filmroom-backup.zip</code>
          <p>Source footage and finished-work files were not changed. Do not continue editing until Film Room reopens.</p>
          <button class="primary-button" id="quit-after-restore" type="button">Quit Film Room</button>
        </div>`;
    }
    const selected = Boolean(model.restoreFile);
    const invalidProblem = model.restoreResult === "invalid"
      ? `<div class="problem-panel" id="restore-problem" role="alert" tabindex="-1">
          <strong>Nothing was restored</strong>
          <p>The selected file is not a supported Film Room backup: its manifest or required inventory is invalid. The current library and Settings are confirmed unchanged.</p>
          <button class="secondary-button" id="choose-another-backup" type="button">Choose another backup</button>
        </div>`
      : "";
    return `
      ${topicHeader("Data & recovery", "Restore a Film Room backup", "Restore replaces the current library and Settings. It never replaces source footage or finished-work files.")}
      <button class="back-button" id="back-to-data" type="button">‹ Data & recovery</button>
      ${model.activeJobs ? activeWorkMarkup("restore") : `
        <div class="consequence-summary">
          <section><strong>Replaces</strong><p>Library database, decisions, rationales, captions, job history, Settings, and configured brand paths.</p></section>
          <section><strong>Keeps</strong><p>Source footage, finished-work files, and a pre-restore rollback backup of current state.</p></section>
          <section><strong>Then</strong><p>Quit and reopen Film Room before editing.</p></section>
        </div>
        <form id="restore-form" class="protected-form" novalidate>
          <div class="field">
            <span class="field-label"><span>Film Room backup</span><small>Required</small></span>
            <div class="picker-row">
              <button class="secondary-button" id="choose-backup" type="button">Choose backup…</button>
              <span id="restore-filename">${selected ? escapeHtml(model.restoreFile) : "No backup selected"}</span>
            </div>
            <p class="field-hint">Accepted: .filmroom-backup.zip · maximum 512 MB</p>
          </div>
          <label class="field" for="restore-confirm">
            <span class="field-label"><span>Type RESTORE to continue</span><small>Exact phrase</small></span>
            <input id="restore-confirm" type="text" value="${escapeHtml(model.restorePhrase)}" autocomplete="off">
          </label>
          <div class="validation-list">
            <strong>Validated before replacement</strong>
            <span>Safe paths and known inventory</span>
            <span>Recorded size and SHA-256 for every file</span>
            <span>JSON, SQLite integrity, and required tables</span>
          </div>
          ${invalidProblem}
          <div class="protected-actions">
            <span>${selected ? "Backup selected; exact phrase still required." : "Choose a backup and type the exact phrase."}</span>
            <button class="danger-button" id="start-restore" type="submit"
              ${selected && model.restorePhrase === "RESTORE" && !model.busy ? "" : "disabled"}>
              ${model.busy ? "Validating…" : "Validate and restore"}
            </button>
          </div>
        </form>`}`;
  }

  function exitMarkup() {
    if (model.exitResult === "success") {
      return `
        ${topicHeader("Local-data exit complete", "Exit package verified; quit Film Room", "Known Film Room-owned local state was removed only after the preservation package was verified.")}
        <div class="success-panel prominent-result" id="exit-success" role="status" tabindex="-1">
          <strong>Film Room data was removed from this Mac</strong>
          <p>Restorable exit package:</p>
          <code>/Users/operator/Movies/Film Room/Finished Work/Film Room Exports/film-room-exit-20260727T202200Z-b728f021.filmroom-backup.zip</code>
          <p>Source footage, archive contents, brand PNGs, finished-work files, and the exit package remain unchanged.</p>
          <button class="primary-button" id="quit-after-exit" type="button">Quit Film Room</button>
        </div>`;
    }
    const failure = model.exitResult === "failure"
      ? `<div class="problem-panel" id="exit-problem" role="alert" tabindex="-1">
          <strong>Film Room could not confirm the exit</strong>
          <p>The exit package could not be verified, so deletion was not started. Do not retry immediately. Inspect Film Room Exports, then quit and reopen Film Room before deciding what to do.</p>
        </div>`
      : "";
    return `
      ${topicHeader("Data & recovery", "Remove Film Room data from this Mac", "This is not source cleanup. It removes only known Film Room-owned state after writing and verifying a restorable package.")}
      <button class="back-button" id="back-to-data" type="button">‹ Data & recovery</button>
      ${model.activeJobs ? activeWorkMarkup("local-data exit") : `
        <div class="exit-destination">
          <p class="eyebrow">Exit package first</p>
          <strong>/Users/operator/Movies/Film Room/Finished Work/Film Room Exports</strong>
          <p>The destination is outside Film Room app data. The package survives deletion.</p>
        </div>
        <div class="scope-columns">
          <section>
            <h3>Film Room removes</h3>
            <ul>
              <li>Library database and configuration</li>
              <li>Proxies, thumbnails, and analysis files</li>
              <li>App-owned renders and handoff links</li>
              <li>Logs, recovery copies, and startup diagnostic</li>
            </ul>
          </section>
          <section>
            <h3>Film Room never targets</h3>
            <ul>
              <li>Source footage or archive contents</li>
              <li>Referenced brand PNG files</li>
              <li>Finished-work files</li>
              <li>The verified exit package</li>
            </ul>
          </section>
        </div>
        <form id="exit-form" class="protected-form danger-form" novalidate>
          <label class="field" for="exit-confirm">
            <span class="field-label"><span>Type DELETE LOCAL FILM ROOM DATA</span><small>Exact phrase</small></span>
            <input id="exit-confirm" type="text" value="${escapeHtml(model.exitPhrase)}" autocomplete="off">
          </label>
          ${failure}
          <div class="protected-actions">
            <span>The verified exit package is written before any deletion begins.</span>
            <button class="danger-button" id="start-exit" type="submit"
              ${model.exitPhrase === "DELETE LOCAL FILM ROOM DATA" && !model.busy ? "" : "disabled"}>
              ${model.busy ? "Writing exit package…" : "Write package and remove local data"}
            </button>
          </div>
        </form>`}`;
  }

  function dataMarkup() {
    if (model.lifecycle === "restore") return restoreMarkup();
    if (model.lifecycle === "exit") return exitMarkup();
    return overviewDataMarkup();
  }

  function articleMarkup() {
    if (model.topic === "home") return homeMarkup();
    if (model.topic === "start") return startMarkup();
    if (model.topic === "review") return reviewMarkup();
    if (model.topic === "deliver") return deliverMarkup();
    if (model.topic === "library") return libraryMarkup();
    if (model.topic === "recovery") return recoveryMarkup();
    if (model.topic === "privacy") return privacyMarkup();
    if (model.topic === "compatibility") return compatibilityMarkup();
    return dataMarkup();
  }

  function renderContent({ focus = false } = {}) {
    dom.article.innerHTML = articleMarkup();
    wireContent();
    if (focus) {
      dom.content.focus({ preventScroll: true });
      dom.content.scrollTop = 0;
    }
  }

  function render(options = {}) {
    renderFrame();
    renderTopics();
    renderContent(options);
  }

  function clearSearch() {
    model.search = "";
    dom.search.value = "";
    model.topic = "home";
    render({ focus: true });
    dom.search.focus();
    announce("Search cleared. All Help topics are available.");
  }

  function openTopic(topic, focus = true) {
    model.topic = topic;
    model.search = "";
    dom.search.value = "";
    if (topic !== "data") model.lifecycle = "overview";
    render({ focus });
    const record = TOPICS.find((item) => item.id === topic);
    announce(`${record?.title || "Help home"} opened. Reading Help changes nothing.`);
  }

  function openLifecycle(view) {
    model.topic = "data";
    model.lifecycle = view;
    model.restoreResult = "";
    model.exitResult = "";
    render({ focus: true });
    announce(`${view === "restore" ? "Restore" : "Local-data exit"} review opened. No state has changed.`);
  }

  function downloadExport() {
    const button = document.querySelector("#download-export");
    button.disabled = true;
    button.textContent = "Preparing…";
    window.setTimeout(() => {
      button.disabled = false;
      button.textContent = "Download readable JSON";
      announce("Readable JSON is ready in the prototype. No source footage is included and nothing was sent.");
      button.focus();
    }, 400);
  }

  function downloadBackup() {
    model.backupResult = "";
    renderContent();
    const button = document.querySelector("#download-backup");
    button.disabled = true;
    button.textContent = "Creating snapshot…";
    window.setTimeout(() => {
      model.backupResult = model.backupFailure ? "failure" : "success";
      renderContent();
      const target = document.querySelector(
        model.backupFailure ? "#backup-problem" : "#backup-success",
      );
      target?.focus();
      announce(model.backupFailure
        ? "Backup was not created. Current library and Settings are unchanged."
        : "Restorable backup is ready. Source footage is not included.");
    }, 550);
  }

  function chooseBackup() {
    model.restoreFile = model.restoreInvalid
      ? "older-film-room-export.zip"
      : "film-room-backup-20260727T201400Z.filmroom-backup.zip";
    model.restoreResult = "";
    renderContent();
    document.querySelector("#restore-confirm")?.focus();
    announce("Backup selected in the prototype. Type RESTORE to enable validation.");
  }

  function openConfirmation(action, invoker) {
    model.dialogAction = action;
    model.dialogInvoker = invoker;
    if (action === "restore") {
      dom.dialogEyebrow.textContent = "Replaces current state";
      dom.dialogTitle.textContent = "Validate and restore this backup?";
      dom.dialogCopy.innerHTML = `
        <p>Film Room will validate the complete archive, save a rollback of current state, replace the library and Settings, then require restart.</p>
        <p><strong>Source footage and finished-work files are not changed.</strong></p>`;
      dom.commitDialog.textContent = "Restore library and Settings";
      dom.commitDialog.className = "danger-button";
    } else {
      dom.dialogEyebrow.textContent = "Removes app-owned state";
      dom.dialogTitle.textContent = "Write the exit package and remove local data?";
      dom.dialogCopy.innerHTML = `
        <p>Film Room must write and verify the restorable package before it removes database, configuration, proxies, thumbnails, renders, logs, and recovery copies.</p>
        <p><strong>Source footage, brand PNGs, finished work, and the exit package are not targets.</strong></p>`;
      dom.commitDialog.textContent = "Write package and remove local data";
      dom.commitDialog.className = "danger-button";
    }
    dom.dialog.showModal();
    dom.cancelDialog.focus();
  }

  function closeConfirmation() {
    dom.dialog.close();
  }

  function completeProtectedAction() {
    const action = model.dialogAction;
    dom.dialog.close();
    model.busy = true;
    renderContent();
    announce(action === "restore"
      ? "Validating the complete backup before replacement."
      : "Writing and verifying the exit package before deletion.");
    window.setTimeout(() => {
      model.busy = false;
      if (action === "restore") {
        model.restoreResult = model.restoreInvalid ? "invalid" : "success";
      } else {
        model.exitResult = model.exitFailure ? "failure" : "success";
      }
      renderContent();
      const target = document.querySelector(
        action === "restore"
          ? model.restoreResult === "success" ? "#restore-success" : "#restore-problem"
          : model.exitResult === "success" ? "#exit-success" : "#exit-problem",
      );
      target?.focus();
      announce(action === "restore"
        ? model.restoreResult === "success"
          ? "Restore complete. Quit and reopen Film Room before editing."
          : "Nothing was restored. Current library and Settings are confirmed unchanged."
        : model.exitResult === "success"
          ? "Exit package verified and Film Room-owned data removed. Source and finished work remain."
          : "Exit could not be confirmed. Do not retry immediately; inspect the export folder, then quit and reopen.");
    }, 650);
  }

  function wireContent() {
    dom.article.querySelectorAll("[data-result]").forEach((button) => {
      button.addEventListener("click", () => openTopic(button.dataset.result));
    });
    dom.article.querySelector("#clear-search")?.addEventListener("click", clearSearch);
    dom.article.querySelector("#download-export")?.addEventListener("click", downloadExport);
    dom.article.querySelector("#download-backup")?.addEventListener("click", downloadBackup);
    dom.article.querySelector("#retry-backup")?.addEventListener("click", downloadBackup);
    dom.article.querySelector("#open-restore")?.addEventListener("click", () => openLifecycle("restore"));
    dom.article.querySelector("#open-exit")?.addEventListener("click", () => openLifecycle("exit"));
    dom.article.querySelector("#back-to-data")?.addEventListener("click", () => {
      model.lifecycle = "overview";
      model.restoreResult = "";
      model.exitResult = "";
      render({ focus: true });
      announce("Data & recovery overview opened. No state has changed.");
    });
    dom.article.querySelector("#choose-backup")?.addEventListener("click", chooseBackup);
    dom.article.querySelector("#choose-another-backup")?.addEventListener("click", () => {
      model.restoreFile = "";
      model.restorePhrase = "";
      model.restoreResult = "";
      renderContent();
      document.querySelector("#choose-backup")?.focus();
      announce("Choose another Film Room backup. Current state is unchanged.");
    });

    const restoreInput = dom.article.querySelector("#restore-confirm");
    restoreInput?.addEventListener("input", () => {
      model.restorePhrase = restoreInput.value;
      const button = document.querySelector("#start-restore");
      if (button) button.disabled = !(model.restoreFile && model.restorePhrase === "RESTORE");
    });
    dom.article.querySelector("#restore-form")?.addEventListener("submit", (event) => {
      event.preventDefault();
      if (!model.restoreFile || model.restorePhrase !== "RESTORE") return;
      openConfirmation("restore", document.querySelector("#start-restore"));
    });

    const exitInput = dom.article.querySelector("#exit-confirm");
    exitInput?.addEventListener("input", () => {
      model.exitPhrase = exitInput.value;
      const button = document.querySelector("#start-exit");
      if (button) {
        button.disabled = model.exitPhrase !== "DELETE LOCAL FILM ROOM DATA";
      }
    });
    dom.article.querySelector("#exit-form")?.addEventListener("submit", (event) => {
      event.preventDefault();
      if (model.exitPhrase !== "DELETE LOCAL FILM ROOM DATA") return;
      openConfirmation("exit", document.querySelector("#start-exit"));
    });
    dom.article.querySelector("#quit-after-restore")?.addEventListener("click", () => {
      announce("Quit requested in the prototype. Reopen Film Room to continue.");
    });
    dom.article.querySelector("#quit-after-exit")?.addEventListener("click", () => {
      announce("Quit requested in the prototype. The verified exit package remains in Finished Work.");
    });
  }

  function resetScenario(name) {
    const scenario = SCENARIOS[name] || SCENARIOS.home;
    Object.assign(model, {
      scenario: name,
      topic: scenario.topic,
      returnTarget: scenario.returnTarget,
      search: scenario.search || "",
      lifecycle: scenario.lifecycle || "overview",
      backupFailure: Boolean(scenario.backupFailure),
      backupResult: scenario.backupFailure ? "" : "",
      restoreFile: scenario.restoreFile || "",
      restorePhrase: scenario.restorePhrase || "",
      restoreInvalid: Boolean(scenario.restoreInvalid),
      restoreResult: scenario.restoreResult || "",
      exitPhrase: scenario.exitPhrase || "",
      exitFailure: Boolean(scenario.exitFailure),
      exitResult: scenario.exitResult || "",
      activeJobs: scenario.activeJobs || 0,
      busy: false,
      dialogAction: "",
      dialogInvoker: null,
    });
    dom.search.value = model.search;
    render();
    announce(`Showing the ${dom.scenario.options[dom.scenario.selectedIndex]?.text || name} prototype state.`);
  }

  dom.search.addEventListener("input", () => {
    model.search = dom.search.value;
    model.topic = "home";
    renderFrame();
    renderTopics();
    renderContent();
    announce(`${filteredTopics().length} Help topics match.`);
  });
  dom.search.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      const first = filteredTopics()[0];
      if (first) {
        event.preventDefault();
        openTopic(first.id);
      }
    } else if (event.key === "Escape" && model.search) {
      event.preventDefault();
      clearSearch();
    }
  });
  dom.focusSearch.addEventListener("click", () => dom.search.focus());
  dom.scenario.addEventListener("change", () => resetScenario(dom.scenario.value));

  dom.closeDialog.addEventListener("click", closeConfirmation);
  dom.cancelDialog.addEventListener("click", closeConfirmation);
  dom.commitDialog.addEventListener("click", completeProtectedAction);
  dom.dialog.addEventListener("close", () => {
    const invoker = model.dialogInvoker;
    model.dialogInvoker = null;
    if (dom.dialog.returnValue !== "committed") invoker?.focus?.();
  });
  dom.dialog.addEventListener("click", (event) => {
    if (event.target === dom.dialog) closeConfirmation();
  });

  document.addEventListener("keydown", (event) => {
    const editing = event.target instanceof HTMLInputElement
      || event.target instanceof HTMLTextAreaElement
      || event.target instanceof HTMLSelectElement;
    if ((event.metaKey || event.ctrlKey) && event.key === "?") {
      event.preventDefault();
      openTopic("home");
      announce("Help home opened. Search or choose a topic.");
    } else if (event.key === "/" && !editing && !event.metaKey && !event.ctrlKey) {
      event.preventDefault();
      dom.search.focus();
    } else if (event.key === "Escape" && !dom.dialog.open && !editing) {
      if (model.lifecycle !== "overview") {
        model.lifecycle = "overview";
        model.topic = "data";
        render({ focus: true });
        announce("Returned to Data & recovery overview. No state changed.");
      } else if (model.topic !== "home") {
        openTopic("home");
      }
    }
  });

  dom.scenario.value = initialScenario;
  resetScenario(initialScenario);
})();
