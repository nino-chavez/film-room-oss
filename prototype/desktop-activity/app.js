(() => {
  "use strict";

  const EVENTS = {
    jpo: "Jalapeño Open 2026",
    mens: "Men's Grass Tournament",
    audit: "Audit Event",
    blocked: "Blocked Event",
  };

  const JOB_LABELS = {
    analyze: "Prepare footage",
    deliver_album: "Reviewed clips",
    render_reel: "Highlight reel",
    delivery_report: "Event report",
    workbench: "Editor package",
  };

  const ORIGIN = {
    analyze: { label: "Open Ingest", href: "../desktop-ingest/" },
    deliver_album: { label: "Open Deliver", href: "../desktop-deliver/" },
    render_reel: { label: "Open Deliver", href: "../desktop-deliver/" },
    delivery_report: { label: "Open Deliver", href: "../desktop-deliver/" },
    workbench: { label: "Open Handoff", href: "../desktop-handoff/" },
  };

  const ACTIVE = new Set(["queued", "running"]);
  const ATTENTION = new Set(["failed", "partial", "orphaned"]);
  const HISTORY = new Set(["done", "cancelled"]);

  const FACTORY_JOBS = [
    {
      id: 1012,
      type: "analyze",
      eventId: "jpo",
      status: "running",
      stage: "Create review copies",
      detail: "C2382.MP4",
      done: 63,
      total: 138,
      created: "Today, 3:14 PM",
      started: "3:14 PM",
      consequence: "Review copies are being created locally. Source footage and saved decisions are unchanged.",
      log: "[15:14:02] Started preparation for Jalapeño Open 2026\n[15:14:04] Verified 138 source files\n[15:18:31] Creating review copy 63 of 138: C2382.MP4",
    },
    {
      id: 1011,
      type: "deliver_album",
      eventId: "jpo",
      status: "queued",
      stage: "Waiting to start",
      detail: "116 reviewed clips",
      done: 0,
      total: 116,
      created: "Today, 3:18 PM",
      consequence: "No child process has started. Cancelling removes this request from the queue without discarding work.",
      log: "[15:18:10] Request recorded\n[15:18:10] Waiting for the active footage preparation job",
    },
    {
      id: 1008,
      type: "workbench",
      eventId: "mens",
      status: "orphaned",
      stage: "Link source references",
      detail: "Package stopped after 74 of 113 references",
      done: 74,
      total: 113,
      created: "Today, 1:42 PM",
      finished: "1:47 PM",
      cause: "Film Room closed while the package was being assembled.",
      preserved: "74 recorded references, the saved Review decisions, and the source files.",
      fix: "Confirm the source folder is mounted, then retry. A new Activity record will be created.",
      consequence: "The interrupted record and completed references remain available.",
      log: "[13:42:18] Started same-Mac editor package\n[13:47:03] Last recorded item: C1918.MP4\n[13:47:03] Worker connection ended before completion",
    },
    {
      id: 1006,
      type: "deliver_album",
      eventId: "audit",
      status: "partial",
      stage: "Generate local files",
      detail: "3 of 4 completed; one source unavailable",
      done: 3,
      total: 4,
      created: "Yesterday, 4:08 PM",
      finished: "Yesterday, 4:09 PM",
      cause: "AUDIT-004.MP4 was unavailable at its recorded source path.",
      preserved: "Three generated files, their sidecars, Review decisions, and source media.",
      fix: "Reconnect the source folder, then retry. Safe completed files will be reused.",
      consequence: "Some work completed. Existing files remain recorded and are not replaced by viewing this failure.",
      log: "[16:08:20] Rendering 1/4 AUDIT-001.MP4\n[16:09:02] Completed 3/4\n[16:09:02] Source unavailable: AUDIT-004.MP4",
    },
    {
      id: 1004,
      type: "analyze",
      eventId: "blocked",
      status: "failed",
      stage: "Check source",
      detail: "Footage folder unavailable",
      created: "Yesterday, 2:20 PM",
      finished: "Yesterday, 2:20 PM",
      cause: "The selected footage folder is no longer available.",
      preserved: "The event name, selected path, and every existing Library record.",
      fix: "Reconnect or choose the footage folder in Ingest, then retry from there.",
      consequence: "No source file or editorial record was changed.",
      log: "[14:20:01] Preflight started\n[14:20:01] Folder not found: /Volumes/CARD-02/DCIM\n[14:20:01] Preparation stopped before media work began",
    },
    {
      id: 1002,
      type: "render_reel",
      eventId: "audit",
      status: "cancelled",
      stage: "Generate reel",
      detail: "Stopped by operator after 7 of 12 clips",
      done: 7,
      total: 12,
      created: "Jul 26, 11:03 AM",
      finished: "Jul 26, 11:05 AM",
      consequence: "The operator stopped this run. Completed temporary work is preserved; retry creates a new record.",
      log: "[11:03:44] Reel generation started\n[11:05:09] Cancel requested by operator\n[11:05:10] Process stopped; completed work preserved",
    },
    {
      id: 999,
      type: "delivery_report",
      eventId: "audit",
      status: "done",
      stage: "Report complete",
      detail: "Event report recorded locally",
      done: 1,
      total: 1,
      created: "Jul 25, 9:12 AM",
      finished: "Jul 25, 9:12 AM",
      consequence: "The report completed locally. Source footage and saved Review decisions are unchanged.",
      log: "[09:12:06] Report input recorded\n[09:12:07] Report written locally\n[09:12:07] Job complete",
    },
  ];

  const dom = {
    shell: document.querySelector(".app-shell"),
    workspace: document.querySelector("#activity-workspace"),
    originSurface: document.querySelector("#origin-surface"),
    titlebarStatus: document.querySelector("#titlebar-status"),
    jobCount: document.querySelector("#job-count"),
    scopeGroups: document.querySelector("#scope-groups"),
    recordsEyebrow: document.querySelector("#records-eyebrow"),
    recordsTitle: document.querySelector("#records-title"),
    search: document.querySelector("#activity-search"),
    jobList: document.querySelector("#job-list"),
    emptyState: document.querySelector("#empty-state"),
    detailPanel: document.querySelector("#detail-panel"),
    detailTitle: document.querySelector("#detail-title"),
    detailTime: document.querySelector("#detail-time"),
    jobDetail: document.querySelector("#job-detail"),
    strip: document.querySelector("#activity-strip"),
    status: document.querySelector("#status-message"),
    scenario: document.querySelector("#scenario-select"),
    closeActivity: document.querySelector("#close-activity"),
    keysDialog: document.querySelector("#keys-dialog"),
    openKeys: document.querySelector("#open-keys"),
    closeKeys: document.querySelector("#close-keys"),
  };

  const params = new URLSearchParams(window.location.search);
  const requestedScenario = params.get("state");
  const model = {
    scenario: ["mixed", "running", "queued", "attention", "idle", "empty"].includes(requestedScenario)
      ? requestedScenario
      : "mixed",
    jobs: [],
    filter: "all",
    eventId: "",
    query: "",
    selectedId: null,
    logOpen: false,
    cancelOpen: false,
    keyInvoker: null,
    expanded: true,
    nextId: 1100,
  };

  function escapeHtml(value) {
    return String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }

  function cloneJobs() {
    return FACTORY_JOBS.map((job) => ({ ...job }));
  }

  function scenarioJobs(scenario) {
    const jobs = cloneJobs();
    if (scenario === "mixed") return jobs;
    if (scenario === "running") return jobs.filter((job) =>
      job.status === "running" || job.status === "done");
    if (scenario === "queued") return jobs.filter((job) =>
      job.status === "queued" || job.status === "done");
    if (scenario === "attention") return jobs.filter((job) =>
      ATTENTION.has(job.status) || job.status === "cancelled");
    if (scenario === "idle") return jobs.filter((job) => HISTORY.has(job.status));
    return [];
  }

  function selectedJob() {
    return model.jobs.find((job) => job.id === model.selectedId) || null;
  }

  function groupFor(job) {
    if (ACTIVE.has(job.status)) return "active";
    if (ATTENTION.has(job.status)) return "attention";
    return "history";
  }

  function stateLabel(status) {
    return {
      running: "Running",
      queued: "Queued",
      failed: "Failed",
      partial: "Partial",
      orphaned: "Interrupted",
      cancelled: "Cancelled",
      done: "Done",
    }[status] || status;
  }

  function progressPercent(job) {
    if (!job.total) return 0;
    return Math.max(0, Math.min(100, Math.round((job.done / job.total) * 100)));
  }

  function matchesFilters(job) {
    if (model.filter !== "all" && groupFor(job) !== model.filter) return false;
    if (model.eventId && job.eventId !== model.eventId) return false;
    if (!model.query) return true;
    const text = [
      JOB_LABELS[job.type],
      EVENTS[job.eventId],
      job.stage,
      job.detail,
      job.status,
      job.cause,
      job.preserved,
      job.fix,
    ].join(" ").toLowerCase();
    return text.includes(model.query.toLowerCase());
  }

  function filteredJobs() {
    return model.jobs.filter(matchesFilters);
  }

  function renderCounts() {
    const all = model.jobs.length;
    const counts = {
      all,
      active: model.jobs.filter((job) => groupFor(job) === "active").length,
      attention: model.jobs.filter((job) => groupFor(job) === "attention").length,
      history: model.jobs.filter((job) => groupFor(job) === "history").length,
    };

    document.querySelectorAll("[data-count-for]").forEach((node) => {
      node.textContent = counts[node.dataset.countFor] || "0";
    });
    dom.jobCount.textContent = `${all} ${all === 1 ? "record" : "records"}`;
    dom.titlebarStatus.textContent = counts.active
      ? `${counts.active} active · ${counts.attention} need attention`
      : counts.attention
        ? `${counts.attention} need attention`
        : all
          ? "No active work"
          : "No job history";
  }

  function renderScopes() {
    document.querySelectorAll("[data-filter]").forEach((button) => {
      const active = button.dataset.filter === model.filter;
      button.classList.toggle("active", active);
      button.setAttribute("aria-pressed", String(active));
    });
    document.querySelectorAll("[data-event]").forEach((button) => {
      const active = button.dataset.event === model.eventId;
      button.classList.toggle("active", active);
      button.setAttribute("aria-pressed", String(active));
    });
  }

  function renderRecordHeader() {
    const filterLabel = {
      all: "Recent activity",
      active: "Active",
      attention: "Needs attention",
      history: "Recent history",
    }[model.filter];
    dom.recordsEyebrow.textContent = model.eventId ? EVENTS[model.eventId] : "All events";
    dom.recordsTitle.textContent = filterLabel;
  }

  function renderRow(job) {
    const percent = progressPercent(job);
    const progress = job.total
      ? `<div class="row-progress-track" aria-hidden="true"><span style="width:${percent}%"></span></div>`
      : "";
    return `
      <button
        class="job-row"
        type="button"
        role="option"
        data-job-id="${job.id}"
        aria-selected="${job.id === model.selectedId}"
      >
        <span class="row-identity">
          <span class="row-title">${escapeHtml(JOB_LABELS[job.type])}</span>
          <span class="row-meta">${escapeHtml(EVENTS[job.eventId])} · #${job.id}${job.attemptOf ? ` · retry of #${job.attemptOf}` : ""}</span>
        </span>
        <span class="row-progress">
          <span class="row-stage">${escapeHtml(job.stage)}${job.detail ? ` · ${escapeHtml(job.detail)}` : ""}</span>
          ${progress}
        </span>
        <span class="row-state state-${job.status}">${escapeHtml(stateLabel(job.status))}${job.total ? `<br>${job.done}/${job.total}` : ""}</span>
      </button>`;
  }

  function renderList() {
    const jobs = filteredJobs();
    dom.emptyState.hidden = jobs.length > 0;
    dom.jobList.hidden = jobs.length === 0;

    if (!jobs.length) {
      const hasHistory = model.jobs.length > 0;
      dom.emptyState.innerHTML = hasHistory
        ? `<h3>No Activity records match</h3>
           <p>Clear the search and filters. Existing records, completed work, and source files are unchanged.</p>
           <button class="secondary-button" id="clear-query" type="button">Clear search and filters</button>`
        : `<h3>No background work yet</h3>
           <p>Start preparation in Ingest, generation in Deliver, or package work in Handoff. Activity will record durable progress and recovery here.</p>`;
      dom.jobList.replaceChildren();
      dom.emptyState.querySelector("#clear-query")?.addEventListener("click", () => {
        model.filter = "all";
        model.eventId = "";
        model.query = "";
        dom.search.value = "";
        render();
        dom.search.focus();
        announce("Search and filters cleared. Recent Activity records are restored.");
      });
      if (model.selectedId) {
        model.selectedId = null;
        renderDetail();
      }
      return;
    }

    if (!jobs.some((job) => job.id === model.selectedId)) {
      model.selectedId = jobs[0].id;
      model.logOpen = false;
      model.cancelOpen = false;
    }

    const definitions = [
      { key: "attention", title: "Needs attention", note: "Failure or interruption" },
      { key: "active", title: "Active", note: "Queued and running" },
      { key: "history", title: "Recent history", note: "Done or cancelled" },
    ];

    dom.jobList.innerHTML = definitions.map((definition) => {
      const members = jobs.filter((job) => groupFor(job) === definition.key);
      if (!members.length) return "";
      return `
        <section class="job-group" data-group="${definition.key}" aria-labelledby="group-${definition.key}">
          <header class="job-group-header">
            <h3 id="group-${definition.key}">${definition.title}</h3>
            <span>${members.length} · ${definition.note}</span>
          </header>
          ${members.map(renderRow).join("")}
        </section>`;
    }).join("");

    dom.jobList.querySelectorAll(".job-row").forEach((row) => {
      row.addEventListener("click", () => selectJob(Number(row.dataset.jobId), true));
      row.addEventListener("keydown", onRowKeydown);
    });
  }

  function recoveryHtml(job) {
    if (!ATTENTION.has(job.status)) return "";
    return `
      <div class="recovery-box" aria-label="Recovery details">
        <strong>What needs attention</strong>
        <div class="recovery-row">
          <span>Cause</span>
          <p>${escapeHtml(job.cause)}</p>
        </div>
        <div class="recovery-row">
          <span>Preserved</span>
          <p>${escapeHtml(job.preserved)}</p>
        </div>
        <div class="recovery-row">
          <span>Operator fix</span>
          <p>${escapeHtml(job.fix)}</p>
        </div>
      </div>`;
  }

  function cancelHtml(job) {
    if (!model.cancelOpen || !ACTIVE.has(job.status)) return "";
    const consequence = job.status === "queued"
      ? "This request leaves the queue. No child process has started, so no running process or completed file is removed."
      : "The supervised process will stop. Completed recorded work remains; source footage and saved decisions are unchanged.";
    return `
      <div class="cancel-confirm" id="cancel-confirm" role="alert">
        <strong>${job.status === "queued" ? "Cancel queued work?" : "Stop running work?"}</strong>
        <p>${consequence}</p>
        <div class="detail-actions">
          <button class="danger-button" id="confirm-cancel" type="button">
            ${job.status === "queued" ? "Cancel queued work" : "Stop running work"}
          </button>
          <button class="secondary-button" id="keep-working" type="button">Keep working</button>
        </div>
      </div>`;
  }

  function renderDetail() {
    const job = selectedJob();
    if (!job) {
      dom.detailTitle.textContent = "Choose background work";
      dom.detailTime.textContent = "";
      dom.jobDetail.innerHTML = `<div class="detail-empty">Choose a record to inspect progress, consequences, recovery, and its local log.</div>`;
      return;
    }

    const origin = ORIGIN[job.type];
    const percent = progressPercent(job);
    const canCancel = ACTIVE.has(job.status);
    const canRetry = ATTENTION.has(job.status) || job.status === "cancelled";
    dom.detailTitle.textContent = JOB_LABELS[job.type];
    dom.detailTime.textContent = job.finished || job.started || job.created;

    dom.jobDetail.innerHTML = `
      <div class="detail-status">
        <strong>${escapeHtml(JOB_LABELS[job.type])}</strong>
        <span class="state-${job.status}">${escapeHtml(stateLabel(job.status))}</span>
      </div>
      <p class="detail-event">${escapeHtml(EVENTS[job.eventId])} · record #${job.id}${job.attemptOf ? ` · retry of #${job.attemptOf}` : ""}</p>

      ${job.total ? `
        <div class="detail-progress" aria-label="${job.done} of ${job.total} complete">
          <div class="progress-copy">
            <span>${escapeHtml(job.stage)} · ${escapeHtml(job.detail || "")}</span>
            <span>${job.done}/${job.total}</span>
          </div>
          <div class="detail-progress-track" aria-hidden="true"><span style="width:${percent}%"></span></div>
        </div>` : `
        <section class="detail-section">
          <h3>Recorded step</h3>
          <p>${escapeHtml(job.stage)}${job.detail ? ` · ${escapeHtml(job.detail)}` : ""}</p>
        </section>`}

      <div class="consequence-box">
        <strong>What this state means</strong>
        <p>${escapeHtml(job.consequence)}</p>
      </div>

      ${recoveryHtml(job)}
      ${job.attemptOf ? `<div class="attempt-note">This is a new Activity record. The earlier #${job.attemptOf} record remains in history unchanged.</div>` : ""}

      <div class="detail-actions">
        <a class="primary-button origin-link" href="${origin.href}">${origin.label} <kbd>↵</kbd></a>
        ${canCancel ? `<button class="secondary-button" id="cancel-job" type="button">${job.status === "queued" ? "Cancel queued work" : "Stop work"}</button>` : ""}
        ${canRetry ? `<button class="secondary-button" id="retry-job" type="button">Retry as new record</button>` : ""}
      </div>

      ${cancelHtml(job)}

      <details class="log-disclosure" id="log-disclosure" ${model.logOpen ? "open" : ""}>
        <summary>Local job log</summary>
        <pre class="job-log">${escapeHtml(job.log)}</pre>
      </details>`;

    dom.jobDetail.querySelector("#cancel-job")?.addEventListener("click", () => {
      model.cancelOpen = true;
      renderDetail();
      dom.jobDetail.querySelector("#confirm-cancel")?.focus();
      announce(job.status === "queued"
        ? "Confirm cancelling queued work. No process has started."
        : "Confirm stopping the running process. Completed work will be preserved.");
    });
    dom.jobDetail.querySelector("#keep-working")?.addEventListener("click", () => {
      model.cancelOpen = false;
      renderDetail();
      dom.jobDetail.querySelector("#cancel-job")?.focus();
      announce("Cancellation dismissed. The recorded state is unchanged.");
    });
    dom.jobDetail.querySelector("#confirm-cancel")?.addEventListener("click", () => cancelJob(job));
    dom.jobDetail.querySelector("#retry-job")?.addEventListener("click", () => retryJob(job));
    dom.jobDetail.querySelector("#log-disclosure")?.addEventListener("toggle", (event) => {
      model.logOpen = event.currentTarget.open;
      announce(`${model.logOpen ? "Opened" : "Closed"} local log for record #${job.id}.`);
    });
  }

  function cancelJob(job) {
    const before = job.status;
    job.status = "cancelled";
    job.stage = before === "queued" ? "Cancelled before start" : "Stopped by operator";
    job.detail = before === "queued"
      ? "No child process started"
      : `${job.done || 0} completed items preserved`;
    job.finished = "Just now";
    job.consequence = before === "queued"
      ? "Cancelled before start. The request remains in Activity history; no child process or output began."
      : "Stopped by the operator. Completed recorded work remains; source footage and saved decisions are unchanged.";
    job.log += before === "queued"
      ? "\n[just now] Cancelled before process start"
      : "\n[just now] Stop requested by operator\n[just now] Process stopped; completed work preserved";
    model.cancelOpen = false;
    model.logOpen = false;
    render();
    selectJob(job.id, false);
    announce(before === "queued"
      ? `Record #${job.id} cancelled before start. The record remains in history.`
      : `Record #${job.id} stopped. Completed work and the record remain preserved.`);
  }

  function retryJob(job) {
    const newJob = {
      ...job,
      id: model.nextId++,
      status: "queued",
      stage: "Waiting to start",
      detail: `Retry of record #${job.id}`,
      done: 0,
      created: "Just now",
      started: "",
      finished: "",
      attemptOf: job.id,
      cause: "",
      preserved: "",
      fix: "",
      consequence: "A new request is queued. No child process has started; the previous record and completed work remain unchanged.",
      log: `[just now] Retry requested from record #${job.id}\n[just now] New Activity record created\n[just now] Waiting to start`,
    };
    model.jobs.unshift(newJob);
    model.filter = "all";
    model.query = "";
    dom.search.value = "";
    model.selectedId = newJob.id;
    model.logOpen = false;
    model.cancelOpen = false;
    render();
    document.querySelector(`[data-job-id="${newJob.id}"]`)?.focus();
    announce(`Created queued record #${newJob.id}. Record #${job.id} remains in history unchanged.`);
  }

  function selectJob(id, focusRow) {
    model.selectedId = id;
    model.logOpen = false;
    model.cancelOpen = false;
    renderList();
    renderDetail();
    if (focusRow) document.querySelector(`[data-job-id="${id}"]`)?.focus();
    const job = selectedJob();
    if (job) announce(`${JOB_LABELS[job.type]}, ${EVENTS[job.eventId]}, ${stateLabel(job.status)}.`);
  }

  function onRowKeydown(event) {
    const rows = [...dom.jobList.querySelectorAll(".job-row")];
    const index = rows.indexOf(event.currentTarget);
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      const delta = event.key === "ArrowDown" ? 1 : -1;
      const target = rows[Math.max(0, Math.min(rows.length - 1, index + delta))];
      if (target) selectJob(Number(target.dataset.jobId), true);
    } else if (event.key === " ") {
      event.preventDefault();
      model.logOpen = !model.logOpen;
      renderDetail();
      announce(`${model.logOpen ? "Opened" : "Closed"} the selected job log.`);
    } else if (event.key === "Enter") {
      event.preventDefault();
      renderDetail();
      dom.jobDetail.querySelector(".origin-link")?.focus();
      announce("Originating screen action focused. Press Return again to open it.");
    }
  }

  function renderStrip() {
    const active = model.jobs.filter((job) => ACTIVE.has(job.status));
    const attention = model.jobs.filter((job) => ATTENTION.has(job.status));
    dom.strip.classList.toggle("attention", !active.length && attention.length > 0);
    const cue = model.expanded ? "▼" : "▲";
    if (active.length) {
      const job = active.find((item) => item.status === "running") || active[0];
      const progress = job.total ? ` · ${job.done}/${job.total}` : "";
      dom.strip.innerHTML = `<span>Activity — <strong>${escapeHtml(JOB_LABELS[job.type])} · ${escapeHtml(EVENTS[job.eventId])}</strong> · ${escapeHtml(stateLabel(job.status))}${progress}${active.length > 1 ? ` · +${active.length - 1} more` : ""}</span><span class="strip-cue">${cue}</span>`;
    } else if (attention.length) {
      dom.strip.innerHTML = `<span>Activity — <strong>Needs attention</strong> · ${attention.length} ${attention.length === 1 ? "record" : "records"}</span><span class="strip-cue">${cue}</span>`;
    } else if (model.jobs.length) {
      const last = model.jobs[0];
      dom.strip.innerHTML = `<span>Activity — <strong>Idle</strong> · last: ${escapeHtml(JOB_LABELS[last.type])} → ${escapeHtml(stateLabel(last.status))}</span><span class="strip-cue">${cue}</span>`;
    } else {
      dom.strip.innerHTML = `<span>Activity — <strong>Idle</strong> · no job history</span><span class="strip-cue">${cue}</span>`;
    }
    dom.strip.setAttribute("aria-expanded", String(model.expanded));
  }

  function setExpanded(expanded, restoreFocus = false) {
    model.expanded = expanded;
    document.body.classList.toggle("activity-collapsed", !expanded);
    dom.workspace.hidden = !expanded;
    dom.originSurface.hidden = expanded;
    renderStrip();
    announce(expanded
      ? "Activity expanded. Background work and history are available."
      : "Activity collapsed. Current work remains visible in the originating screen and Activity strip.");
    if (restoreFocus) dom.strip.focus();
  }

  function announce(message) {
    dom.status.textContent = message;
  }

  function render() {
    renderCounts();
    renderScopes();
    renderRecordHeader();
    renderList();
    renderDetail();
    renderStrip();
  }

  function resetScenario(scenario) {
    model.scenario = scenario;
    model.jobs = scenarioJobs(scenario);
    model.filter = "all";
    model.eventId = "";
    model.query = "";
    model.selectedId = model.jobs[0]?.id || null;
    model.logOpen = false;
    model.cancelOpen = false;
    dom.search.value = "";
    render();
    announce(scenario === "empty"
      ? "No Activity history. Work begins from its originating screen."
      : `Showing the ${dom.scenario.options[dom.scenario.selectedIndex].text} prototype state.`);
  }

  document.querySelectorAll("[data-filter]").forEach((button) => {
    button.addEventListener("click", () => {
      model.filter = button.dataset.filter;
      model.selectedId = null;
      render();
      announce(`Showing ${button.querySelector("span").textContent}.`);
    });
  });

  document.querySelectorAll("[data-event]").forEach((button) => {
    button.addEventListener("click", () => {
      model.eventId = button.dataset.event;
      model.selectedId = null;
      render();
      announce(`Showing ${model.eventId ? EVENTS[model.eventId] : "all events"}.`);
    });
  });

  dom.search.addEventListener("input", () => {
    model.query = dom.search.value.trim();
    model.selectedId = null;
    renderList();
    renderDetail();
    announce(`${filteredJobs().length} Activity ${filteredJobs().length === 1 ? "record" : "records"} match.`);
  });

  dom.scenario.addEventListener("change", () => resetScenario(dom.scenario.value));
  dom.strip.addEventListener("click", () => setExpanded(!model.expanded, true));
  dom.closeActivity.addEventListener("click", () => setExpanded(false, true));

  dom.openKeys.addEventListener("click", () => {
    model.keyInvoker = dom.openKeys;
    dom.keysDialog.showModal();
  });
  dom.closeKeys.addEventListener("click", () => dom.keysDialog.close());
  dom.keysDialog.addEventListener("close", () => model.keyInvoker?.focus());

  document.addEventListener("keydown", (event) => {
    const editing = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName);
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "f") {
      event.preventDefault();
      if (!model.expanded) setExpanded(true);
      dom.search.focus();
      dom.search.select();
    } else if (event.key === "?" && !editing && !dom.keysDialog.open) {
      event.preventDefault();
      model.keyInvoker = document.activeElement;
      dom.keysDialog.showModal();
    } else if (event.key === "Escape" && !dom.keysDialog.open) {
      if (model.cancelOpen) {
        model.cancelOpen = false;
        renderDetail();
        dom.jobDetail.querySelector("#cancel-job")?.focus();
      } else if (model.logOpen) {
        model.logOpen = false;
        renderDetail();
      } else if (model.expanded && !editing) {
        setExpanded(false, true);
      }
    }
  });

  dom.scenario.value = model.scenario;
  resetScenario(model.scenario);
})();
