(() => {
  "use strict";

  const REVIEWED_CLIPS = [
    ["C2354", "Keep", "00:17", true],
    ["C2340", "Keep", "00:09", false],
    ["C2426", "Highlight", "00:18", true],
    ["C2397", "Keep", "00:14", false],
    ["C2383", "Keep", "00:12", false],
    ["C2382", "Keep", "00:08", true],
    ["C2369", "Highlight", "00:15", false],
    ["C2341", "Keep", "00:11", false],
    ["C2427", "Keep", "00:10", false],
    ["C2355", "Highlight", "00:16", true],
    ["C2425", "Keep", "00:13", false],
    ["C2343", "Keep", "00:09", false],
  ].map(([label, decision, duration, adjusted]) => ({
    label,
    decision,
    duration,
    adjusted,
    thumb: `../../data/thumbs/jpo/${label}.jpg`,
    proxy: `../../data/proxies/jpo/${label}.mp4`,
  }));

  const HIGHLIGHT_NOTES = {
    C2260: "Athletic defensive attempt",
    C2269: "Angle winner",
    C2274: "Ace serve",
    C2277: "Clean pass, set, kill",
    C2310: "Long rally finish",
    C2316: "Touch off the block",
    C2317: "Recovery point",
    C2355: "Net exchange",
    C2356: "Serve pressure",
    C2399: "One-handed save",
    C2436: "Late match point",
    C2437: "Closing reaction",
  };

  const HIGHLIGHT_CLIPS = Object.keys(HIGHLIGHT_NOTES).map((label, index) => ({
    label,
    decision: "Highlight",
    duration: ["00:12", "00:09", "00:07", "00:11"][index % 4],
    adjusted: index % 3 === 0,
    rationale: HIGHLIGHT_NOTES[label],
    thumb: `../../data/thumbs/jpo/${label}.jpg`,
    proxy: `../../data/proxies/jpo/${label}.mp4`,
  }));

  const EVENTS = {
    jpo: {
      name: "Jalapeño Open 2026",
      total: 138,
      reviewed: 138,
      reviewedFiles: 116,
      highlights: 12,
      duration: "about 28 min",
      size: "about 1.2 GB",
    },
    sunday: {
      name: "Sunday Grass Tournament",
      total: 74,
      reviewed: 71,
      reviewedFiles: 58,
      highlights: 7,
      duration: "about 14 min",
      size: "about 620 MB",
    },
  };

  const OUTPUTS = {
    reviewed: {
      title: "Reviewed clips",
      railDescription: "Local MP4 set",
      description:
        "Local MP4 files using saved Review decisions, trims, and corrections.",
      eyebrow: "Recipient output",
      kind: "media",
    },
    highlights: {
      title: "Highlight reel",
      railDescription: "One vertical reel",
      description:
        "A 9:16 reel built from clips you marked Highlight, in an explicit order.",
      eyebrow: "Recipient output",
      kind: "media",
    },
    report: {
      title: "Event report",
      railDescription: "Private HTML report",
      description:
        "A recipient-safe record of coverage, decisions, turnaround, and generated artifacts.",
      eyebrow: "Recipient output",
      kind: "report",
    },
    captions: {
      title: "Caption drafts",
      railDescription: "One selected draft at a time",
      description:
        "Editable drafts from confirmed event facts. Nothing posts automatically.",
      eyebrow: "Recipient copy",
      kind: "captions",
    },
    files: {
      title: "Generated files",
      railDescription: "Recorded local artifacts",
      description:
        "Completed recipient outputs recorded for the current event.",
      eyebrow: "Local output history",
      kind: "files",
    },
  };

  const ARTIFACTS = [
    {
      kind: "MP4",
      name: "jpo-reviewed-clips",
      detail: "116 MP4 files · 1.18 GB · generated 5:42 PM",
      action: "Reveal",
    },
    {
      kind: "MP4",
      name: "jpo-highlight-reel.mp4",
      detail: "12 clips · 00:52 · generated 5:48 PM",
      action: "Open",
    },
    {
      kind: "HTML",
      name: "jpo-event-report.html",
      detail: "Private event report · generated 5:51 PM",
      action: "Open",
    },
  ];

  const dom = {
    eventSelect: document.querySelector("#event-select"),
    reviewProgress: document.querySelector("#review-progress"),
    reviewProgressLabel: document.querySelector("#review-progress-label"),
    taskEyebrow: document.querySelector("#task-eyebrow"),
    taskTitle: document.querySelector("#task-title"),
    taskConsequence: document.querySelector("#task-consequence"),
    taskProgress: document.querySelector("#task-progress"),
    openReview: document.querySelector("#open-review"),
    outputList: document.querySelector("#output-list"),
    manifestEyebrow: document.querySelector("#manifest-eyebrow"),
    manifestTitle: document.querySelector("#manifest-title"),
    manifestDescription: document.querySelector("#manifest-description"),
    manifestSummary: document.querySelector("#manifest-summary"),
    stateBanner: document.querySelector("#state-banner"),
    manifestToolbar: document.querySelector("#manifest-toolbar"),
    manifestContent: document.querySelector("#manifest-content"),
    utilityContent: document.querySelector("#utility-content"),
    status: document.querySelector("#status-message"),
    scenario: document.querySelector("#scenario-select"),
    keysDialog: document.querySelector("#keys-dialog"),
    previewDialog: document.querySelector("#preview-dialog"),
    previewTitle: document.querySelector("#preview-title"),
    previewVideo: document.querySelector("#preview-video"),
    previewFacts: document.querySelector("#preview-facts"),
  };

  const params = new URLSearchParams(window.location.search);
  const initialOutput = params.get("output");
  const initialScenario = params.get("state");
  const initialEvent = params.get("event");

  const model = {
    event: EVENTS[initialEvent] ? initialEvent : "jpo",
    output: OUTPUTS[initialOutput] ? initialOutput : "reviewed",
    scenario: [
      "ready",
      "incomplete",
      "running",
      "failed",
      "complete",
      "empty",
    ].includes(initialScenario)
      ? initialScenario
      : "ready",
    selectedClip: REVIEWED_CLIPS[0].label,
    excluded: new Set(),
    look: "auto",
    reviewedName: "Jalapeño Open 2026",
    reelName: "Jalapeño Open highlights",
    reportTitle: "Jalapeño Open 2026",
    reelOrder: "review",
    captionPlatform: "instagram",
    captions: Object.fromEntries(
      HIGHLIGHT_CLIPS.map((clip) => [
        clip.label,
        `Jalapeño Open · ${clip.rationale}. @630volleyball #630volleyball #clubvolleyball`,
      ]),
    ),
    approvedCaptions: new Set(),
    playing: false,
    progress: 42,
    generationTimer: null,
    keysInvoker: null,
    previewInvoker: null,
  };

  function escapeHtml(value) {
    return String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }

  function currentEvent() {
    return EVENTS[model.event];
  }

  function visibleClips() {
    return model.output === "highlights" || model.output === "captions"
      ? HIGHLIGHT_CLIPS
      : REVIEWED_CLIPS;
  }

  function fullCount(output = model.output) {
    const event = currentEvent();
    if (output === "reviewed") return event.reviewedFiles;
    if (output === "highlights" || output === "captions") return event.highlights;
    if (output === "report") return 1;
    if (output === "files") return ARTIFACTS.length;
    return 0;
  }

  function includedCount() {
    return Math.max(0, fullCount() - model.excluded.size);
  }

  function setStatus(message) {
    dom.status.textContent = message;
  }

  function clearGenerationTimer() {
    if (!model.generationTimer) return;
    window.clearInterval(model.generationTimer);
    model.generationTimer = null;
  }

  function updateUrl() {
    const url = new URL(window.location.href);
    if (model.output === "reviewed") url.searchParams.delete("output");
    else url.searchParams.set("output", model.output);
    if (model.scenario === "ready") url.searchParams.delete("state");
    else url.searchParams.set("state", model.scenario);
    if (model.event === "jpo") url.searchParams.delete("event");
    else url.searchParams.set("event", model.event);
    window.history.replaceState({}, "", url);
  }

  function outputCountText(key) {
    const count = fullCount(key);
    if (key === "report") return "1";
    if (key === "files") return `${count}`;
    return `${count}`;
  }

  function outputStateText(key) {
    if (key === model.output && model.scenario === "running") return "Generating";
    if (key === model.output && model.scenario === "failed") return "Needs attention";
    if (key === model.output && model.scenario === "complete") return "Complete";
    if (key === "captions") {
      return `${model.approvedCaptions.size} approved`;
    }
    return OUTPUTS[key].railDescription;
  }

  function renderOutputRail() {
    dom.outputList.innerHTML = Object.entries(OUTPUTS)
      .map(
        ([key, output]) => `
          <button
            class="output-choice"
            type="button"
            data-output="${key}"
            data-kind="${key === "files" ? "files" : "output"}"
            aria-current="${model.output === key}"
            ${model.scenario === "empty" ? "disabled" : ""}
          >
            <strong>${escapeHtml(output.title)}</strong>
            <span class="output-count">${escapeHtml(outputCountText(key))}</span>
            <small>${escapeHtml(outputStateText(key))}</small>
          </button>
        `,
      )
      .join("");
  }

  function renderOrientation() {
    if (model.scenario === "empty") {
      dom.eventSelect.disabled = true;
      dom.reviewProgress.value = 0;
      dom.reviewProgress.max = 1;
      dom.reviewProgressLabel.textContent = "No current event";
      dom.taskEyebrow.textContent = "Deliver · No event";
      dom.taskTitle.textContent = "Choose a reviewed event";
      dom.taskConsequence.textContent =
        "Deliver derives local outputs from saved Review decisions.";
      dom.taskProgress.textContent = "No manifest yet";
      document.title = "Film Room — Deliver";
      return;
    }

    const event = currentEvent();
    const incomplete =
      model.scenario === "incomplete" || model.event === "sunday";
    const reviewed = incomplete ? event.total - 3 : event.reviewed;
    dom.eventSelect.disabled = false;
    dom.eventSelect.value = model.event;
    dom.reviewProgress.max = event.total;
    dom.reviewProgress.value = reviewed;
    dom.reviewProgressLabel.textContent = `${reviewed} of ${event.total} reviewed`;
    dom.taskEyebrow.textContent = `Deliver · ${event.name}`;
    dom.taskTitle.textContent = "Prepare a local output";
    dom.taskConsequence.textContent =
      "Choose one recipient output, inspect its exact membership, then generate it locally.";
    dom.taskProgress.textContent = incomplete
      ? "3 clips remain undecided"
      : "Review complete";
    document.title = `Film Room — Deliver · ${event.name}`;
  }

  function renderHeader() {
    const output = OUTPUTS[model.output];
    const event = currentEvent();
    dom.manifestEyebrow.textContent = output.eyebrow;
    dom.manifestTitle.textContent = output.title;
    dom.manifestDescription.textContent = output.description;

    if (model.output === "reviewed") {
      dom.manifestSummary.innerHTML = `
        <strong>${includedCount()} clips</strong>
        <span>${escapeHtml(event.duration)} · ${escapeHtml(event.size)}</span>
      `;
    } else if (model.output === "highlights") {
      dom.manifestSummary.innerHTML = `
        <strong>${includedCount()} clips</strong>
        <span>about 52 sec · 9:16</span>
      `;
    } else if (model.output === "captions") {
      dom.manifestSummary.innerHTML = `
        <strong>${model.approvedCaptions.size} of ${fullCount()} approved</strong>
        <span>${escapeHtml(model.captionPlatform)} drafts</span>
      `;
    } else if (model.output === "report") {
      dom.manifestSummary.innerHTML =
        "<strong>Private report</strong><span>HTML · local file</span>";
    } else {
      dom.manifestSummary.innerHTML = `
        <strong>${ARTIFACTS.length} artifacts</strong>
        <span>Recorded local outputs</span>
      `;
    }
  }

  function renderStateBanner() {
    const incomplete =
      model.scenario === "incomplete" || model.event === "sunday";
    dom.stateBanner.hidden = false;

    if (model.scenario === "empty") {
      dom.stateBanner.hidden = true;
      return;
    }
    if (model.scenario === "running") {
      dom.stateBanner.dataset.state = "running";
      dom.stateBanner.innerHTML = `
        <strong>Generating ${escapeHtml(OUTPUTS[model.output].title.toLowerCase())}</strong>
        <span>${model.progress} of ${includedCount()} complete · current file C2364.MP4</span>
        <button type="button" data-action="show-activity">View Activity</button>
      `;
      return;
    }
    if (model.scenario === "failed") {
      dom.stateBanner.dataset.state = "failed";
      dom.stateBanner.innerHTML = `
        <strong>Generation needs attention</strong>
        <span>C2364.MP4 could not be rendered. ${Math.max(0, model.progress - 1)} completed files are preserved.</span>
        <button type="button" data-action="show-log">View error</button>
      `;
      return;
    }
    if (model.scenario === "complete") {
      dom.stateBanner.dataset.state = "complete";
      dom.stateBanner.innerHTML = `
        <strong>${escapeHtml(OUTPUTS[model.output].title)} complete</strong>
        <span>The output is recorded locally. Source footage and Review decisions are unchanged.</span>
        <button type="button" data-action="show-files">Generated files</button>
      `;
      return;
    }
    if (incomplete) {
      dom.stateBanner.dataset.state = "incomplete";
      dom.stateBanner.innerHTML = `
        <strong>3 clips remain undecided</strong>
        <span>They are excluded. Generate the reviewed manifest now or return to Review.</span>
        <a href="../desktop-review-direct-grid/">Open 3 undecided in Review</a>
      `;
      return;
    }
    dom.stateBanner.hidden = true;
    dom.stateBanner.innerHTML = "";
  }

  function renderToolbar() {
    dom.manifestToolbar.hidden = false;
    if (model.output === "reviewed") {
      dom.manifestToolbar.innerHTML = `
        <span>
          <strong>Membership:</strong> Keep + Highlight · Reject and Undecided excluded
        </span>
        <span class="toolbar-actions">
          Showing 12 of ${fullCount()}
          <select aria-label="Manifest order">
            <option>Capture order</option>
            <option>Review order</option>
          </select>
        </span>
      `;
    } else if (model.output === "highlights") {
      dom.manifestToolbar.innerHTML = `
        <span>
          <strong>Membership:</strong> clips you marked Highlight
        </span>
        <span class="toolbar-actions">
          Drag or use Review order · ${includedCount()} included
          <button type="button" data-action="reset-order">Reset order</button>
        </span>
      `;
    } else if (model.output === "captions") {
      dom.manifestToolbar.innerHTML = `
        <span><strong>${fullCount()} highlights</strong> · select one draft to edit</span>
        <span class="toolbar-actions">
          <label>
            <span class="sr-only">Caption platform</span>
            <select id="caption-platform" aria-label="Caption platform">
              ${["instagram", "tiktok", "youtube short", "x"]
                .map(
                  (platform) =>
                    `<option value="${platform}" ${
                      model.captionPlatform === platform ? "selected" : ""
                    }>${platform}</option>`,
                )
                .join("")}
            </select>
          </label>
        </span>
      `;
    } else if (model.output === "report") {
      dom.manifestToolbar.innerHTML =
        "<span><strong>Preview:</strong> recorded event facts and generated artifacts only</span><span>Private · contains player frames</span>";
    } else {
      dom.manifestToolbar.innerHTML =
        "<span><strong>Recorded history:</strong> completed jobs only</span><span>Open or reveal local files</span>";
    }
  }

  function clipCardMarkup(clip, index) {
    const included = !model.excluded.has(clip.label);
    const selected = model.selectedClip === clip.label;
    const showOrder = model.output === "highlights";
    return `
      <article
        class="manifest-card"
        data-label="${escapeHtml(clip.label)}"
        data-selected="${selected}"
        data-included="${included}"
        data-playing="${selected && model.playing}"
      >
        ${showOrder ? `<span class="card-order">${index + 1}</span>` : ""}
        <button
          class="manifest-card-media"
          type="button"
          data-action="select-clip"
          data-label="${escapeHtml(clip.label)}"
          data-duration="${escapeHtml(clip.duration)}"
          aria-label="Select ${escapeHtml(clip.label)} in manifest"
        >
          ${
            selected && model.playing
              ? `<video muted playsinline preload="metadata" src="${escapeHtml(
                  clip.proxy,
                )}" aria-label="${escapeHtml(clip.label)} output preview"></video>`
              : `<img src="${escapeHtml(clip.thumb)}" alt="">`
          }
        </button>
        <div class="manifest-card-body">
          <div>
            <strong>${escapeHtml(clip.label)}</strong>
            <span class="decision-text">${escapeHtml(clip.decision)}</span>
          </div>
          <div>
            <span class="adjustment-text">${
              clip.adjusted ? "saved trim + correction" : "full saved clip"
            }</span>
            <button
              class="text-button"
              type="button"
              data-action="preview"
              data-label="${escapeHtml(clip.label)}"
            >Preview</button>
          </div>
        </div>
        <label class="manifest-card-toggle">
          <input
            type="checkbox"
            data-action="toggle-include"
            data-label="${escapeHtml(clip.label)}"
            ${included ? "checked" : ""}
          >
          <span>Include in this output</span>
        </label>
      </article>
    `;
  }

  function renderMediaManifest() {
    const clips = visibleClips();
    if (!clips.some((clip) => clip.label === model.selectedClip)) {
      model.selectedClip = clips[0].label;
    }
    dom.manifestContent.innerHTML = `
      <div
        class="manifest-grid"
        role="grid"
        aria-label="${escapeHtml(OUTPUTS[model.output].title)} manifest"
      >
        ${clips.map(clipCardMarkup).join("")}
      </div>
    `;
  }

  function renderReportPreview() {
    const event = currentEvent();
    dom.manifestContent.innerHTML = `
      <article class="report-preview" aria-label="Private event report preview">
        <header>
          <span>Private event report</span>
          <h3>${escapeHtml(model.reportTitle || event.name)}</h3>
          <span>Generated locally for recipient review</span>
        </header>
        <div class="report-metrics">
          <div><strong>${event.total}</strong><span>plays captured</span></div>
          <div><strong>${event.reviewed}</strong><span>reviewed by the operator</span></div>
          <div><strong>${event.highlights}</strong><span>highlights selected</span></div>
        </div>
        <h4>Delivered</h4>
        <div class="report-artifacts">
          <div><span>Reviewed local clips</span><strong>${event.reviewedFiles}</strong></div>
          <div><span>Highlight reel</span><strong>00:52</strong></div>
          <div><span>Editor handoff</span><strong>Not included here</strong></div>
        </div>
        <h4>Turnaround</h4>
        <p>
          Same-day delivery, measured from event capture to the first recorded
          recipient output. No upload or publication is inferred.
        </p>
        <p class="report-private">
          This report contains player frames. Send it privately; do not post it publicly.
        </p>
      </article>
    `;
  }

  function renderCaptionList() {
    if (!HIGHLIGHT_CLIPS.some((clip) => clip.label === model.selectedClip)) {
      model.selectedClip = HIGHLIGHT_CLIPS[0].label;
    }
    dom.manifestContent.innerHTML = `
      <div class="caption-list" role="list" aria-label="Caption drafts">
        ${HIGHLIGHT_CLIPS.map(
          (clip) => `
            <button
              class="caption-row"
              type="button"
              data-action="select-caption"
              data-label="${escapeHtml(clip.label)}"
              aria-current="${model.selectedClip === clip.label}"
            >
              <img src="${escapeHtml(clip.thumb)}" alt="">
              <span>
                <strong>${escapeHtml(clip.label)}</strong>
                <small>${escapeHtml(clip.rationale)}</small>
              </span>
              <span class="caption-state">${
                model.approvedCaptions.has(clip.label) ? "Approved" : "Draft"
              }</span>
            </button>
          `,
        ).join("")}
      </div>
    `;
  }

  function renderArtifacts() {
    dom.manifestContent.innerHTML = `
      <div class="artifact-list" role="list" aria-label="Generated local files">
        ${ARTIFACTS.map(
          (artifact) => `
            <article class="artifact-row" role="listitem">
              <span class="artifact-icon">${escapeHtml(artifact.kind)}</span>
              <span>
                <strong>${escapeHtml(artifact.name)}</strong>
                <small>${escapeHtml(artifact.detail)} · sidecar recorded</small>
              </span>
              <button
                type="button"
                data-action="artifact"
                data-name="${escapeHtml(artifact.name)}"
              >${escapeHtml(artifact.action)}</button>
            </article>
          `,
        ).join("")}
      </div>
    `;
  }

  function renderEmpty() {
    dom.manifestEyebrow.textContent = "Recipient outputs";
    dom.manifestTitle.textContent = "No event selected";
    dom.manifestDescription.textContent =
      "Deliver needs saved Review decisions before it can derive a manifest.";
    dom.manifestSummary.innerHTML = "";
    dom.manifestToolbar.hidden = true;
    dom.manifestContent.innerHTML = `
      <div class="empty-state">
        <h2>Deliver begins with a reviewed event</h2>
        <p>
          Add footage and make Keep, Highlight, or Reject decisions first.
          Film Room will then show the exact local outputs available to generate.
        </p>
        <a href="../desktop-review-direct-grid/">Open Review</a>
      </div>
    `;
    dom.utilityContent.innerHTML = `
      <div class="utility-stack">
        <div class="utility-heading"><h2 id="utility-title">Nothing to configure</h2></div>
        <section class="utility-section">
          <p>No output settings exist until an event has reviewed clips.</p>
        </section>
      </div>
    `;
  }

  function scenarioStatusMarkup() {
    if (model.scenario === "running") {
      return `
        <div class="progress-block" tabindex="-1" id="generation-state">
          <strong>Generating locally</strong>
          <progress max="${includedCount()}" value="${model.progress}"></progress>
          <span>${model.progress} of ${includedCount()} complete</span>
          <small>Current file: C2364.MP4 · completed files remain usable.</small>
        </div>
      `;
    }
    if (model.scenario === "failed") {
      return `
        <div class="error-block" tabindex="-1" id="generation-state">
          <strong>C2364.MP4 could not be rendered</strong>
          <code>Video engine stopped while writing the local output.</code>
          <span>${Math.max(0, model.progress - 1)} completed files are preserved.</span>
        </div>
      `;
    }
    if (model.scenario === "complete") {
      return `
        <div class="progress-block" tabindex="-1" id="generation-state">
          <strong>Output complete</strong>
          <span>${includedCount()} items recorded locally at 5:42 PM.</span>
          <small>Source footage and Review decisions are unchanged.</small>
        </div>
      `;
    }
    return "";
  }

  function actionSpec() {
    const count = includedCount();
    if (model.output === "files") {
      return {
        label: "Reveal output folder",
        consequence: "Opens the local folder. No files are changed.",
      };
    }
    if (model.output === "captions") {
      const approved = model.approvedCaptions.has(model.selectedClip);
      return {
        label: approved ? "Caption approved" : "Approve draft",
        consequence: "Saves your approval locally. Nothing is posted.",
        disabled: approved,
      };
    }
    if (model.scenario === "running") {
      return {
        label: `Generating ${model.progress} of ${count}…`,
        consequence:
          "You may leave this view. Completed work and job history are preserved.",
        disabled: true,
      };
    }
    if (model.scenario === "failed") {
      return {
        label: "Retry from C2364",
        consequence:
          "Starts a new recorded attempt. Completed files remain in place.",
      };
    }
    if (model.scenario === "complete") {
      return {
        label:
          model.output === "report"
            ? "Open private report"
            : `Reveal ${count} ${count === 1 ? "file" : "files"} in Finder`,
        consequence: "Opens the recorded local result.",
      };
    }
    if (model.output === "reviewed") {
      return {
        label: `Generate ${count} local files`,
        consequence:
          "Writes reviewed MP4 files locally. Nothing uploads or posts.",
      };
    }
    if (model.output === "highlights") {
      return {
        label: "Generate highlight reel",
        consequence:
          `Renders ${count} ordered highlights to one local 9:16 MP4.`,
      };
    }
    return {
      label: "Generate private report",
      consequence:
        "Writes one local HTML report containing player frames. Nothing is sent.",
    };
  }

  function actionsMarkup(secondary = "") {
    const action = actionSpec();
    return `
      <div class="utility-actions">
        <button
          class="primary-button"
          id="primary-action"
          type="button"
          ${action.disabled ? "disabled" : ""}
        >${escapeHtml(action.label)}</button>
        ${secondary}
        <p class="action-consequence">${escapeHtml(action.consequence)}</p>
      </div>
    `;
  }

  function reviewedUtility() {
    const event = currentEvent();
    const secondary =
      model.scenario === "running"
        ? '<button class="secondary-button" type="button" data-action="cancel">Cancel after current file</button>'
        : model.scenario === "failed"
          ? '<button class="secondary-button" type="button" data-action="show-log">View error log</button>'
          : model.scenario === "complete"
            ? '<button class="secondary-button" type="button" data-action="another-output">Create another output</button>'
            : "";
    return `
      <div class="utility-stack">
        <div class="utility-heading">
          <h2 id="utility-title">Reviewed clips settings</h2>
          <span>${includedCount()} files</span>
        </div>
        ${scenarioStatusMarkup()}
        <section class="utility-section">
          <h3>Event look</h3>
          <div class="segmented-control" role="group" aria-label="Event look">
            ${[
              ["none", "None"],
              ["auto", "Auto"],
              ["reference", "Reference"],
            ]
              .map(
                ([value, label]) => `
                  <button
                    type="button"
                    data-action="look"
                    data-value="${value}"
                    aria-pressed="${model.look === value}"
                  >${label}</button>
                `,
              )
              .join("")}
          </div>
          <p>Applied after each clip's saved correction. Source footage is unchanged.</p>
        </section>
        <section class="utility-section">
          <label>
            <span>Delivery name</span>
            <input id="reviewed-name" value="${escapeHtml(model.reviewedName)}">
          </label>
          <dl class="output-facts">
            <div><dt>Membership</dt><dd>${includedCount()} reviewed clips</dd></div>
            <div><dt>Format</dt><dd>MP4 · saved portrait orientation</dd></div>
            <div><dt>Destination</dt><dd>Finished/${escapeHtml(model.event)}/reviewed-clips</dd></div>
            <div><dt>Estimate</dt><dd>${escapeHtml(event.duration)} · ${escapeHtml(event.size)}</dd></div>
          </dl>
        </section>
        ${actionsMarkup(secondary)}
      </div>
    `;
  }

  function highlightsUtility() {
    const secondary =
      model.scenario === "running"
        ? '<button class="secondary-button" type="button" data-action="cancel">Cancel after current clip</button>'
        : model.scenario === "failed"
          ? '<button class="secondary-button" type="button" data-action="show-log">View error log</button>'
          : model.scenario === "complete"
            ? '<button class="secondary-button" type="button" data-action="another-output">Create another output</button>'
            : "";
    return `
      <div class="utility-stack">
        <div class="utility-heading">
          <h2 id="utility-title">Highlight reel settings</h2>
          <span>${includedCount()} clips</span>
        </div>
        ${scenarioStatusMarkup()}
        <section class="utility-section">
          <label>
            <span>Reel name</span>
            <input id="reel-name" value="${escapeHtml(model.reelName)}">
          </label>
          <label>
            <span>Order</span>
            <select id="reel-order">
              <option value="review" ${
                model.reelOrder === "review" ? "selected" : ""
              }>Review order</option>
              <option value="capture" ${
                model.reelOrder === "capture" ? "selected" : ""
              }>Capture order</option>
            </select>
          </label>
          <dl class="output-facts">
            <div><dt>Membership</dt><dd>${includedCount()} operator highlights</dd></div>
            <div><dt>Frame</dt><dd>9:16 portrait</dd></div>
            <div><dt>Window</dt><dd>Saved trim or measured moment window</dd></div>
            <div><dt>Playback</dt><dd>4× slow motion · straight cuts</dd></div>
          </dl>
        </section>
        ${actionsMarkup(secondary)}
      </div>
    `;
  }

  function reportUtility() {
    const secondary =
      model.scenario === "complete"
        ? '<button class="secondary-button" type="button" data-action="another-output">Create another output</button>'
        : "";
    return `
      <div class="utility-stack">
        <div class="utility-heading">
          <h2 id="utility-title">Event report settings</h2>
          <span>Private</span>
        </div>
        ${scenarioStatusMarkup()}
        <section class="utility-section">
          <label>
            <span>Event title for the recipient</span>
            <input id="report-title-input" value="${escapeHtml(model.reportTitle)}">
          </label>
          <dl class="output-facts">
            <div><dt>Includes</dt><dd>Coverage, decisions, turnaround, artifacts</dd></div>
            <div><dt>Excludes</dt><dd>Analysis scores, editor package, inferred delivery</dd></div>
            <div><dt>Privacy</dt><dd>Contains player frames · send privately</dd></div>
            <div><dt>Format</dt><dd>Local HTML file</dd></div>
          </dl>
        </section>
        ${actionsMarkup(secondary)}
      </div>
    `;
  }

  function captionsUtility() {
    const clip =
      HIGHLIGHT_CLIPS.find((item) => item.label === model.selectedClip) ||
      HIGHLIGHT_CLIPS[0];
    return `
      <div class="utility-stack">
        <div class="utility-heading">
          <h2 id="utility-title">${escapeHtml(clip.label)} caption</h2>
          <span>${model.approvedCaptions.has(clip.label) ? "Approved" : "Draft"}</span>
        </div>
        <section class="utility-section">
          <p>
            Based on confirmed event facts and your rationale. Unconfirmed detector
            hints are not written into the draft.
          </p>
          <label>
            <span>${escapeHtml(model.captionPlatform)} draft</span>
            <textarea id="caption-editor">${escapeHtml(
              model.captions[clip.label],
            )}</textarea>
          </label>
        </section>
        <div class="utility-actions">
          <button
            class="primary-button"
            id="primary-action"
            type="button"
            ${model.approvedCaptions.has(clip.label) ? "disabled" : ""}
          >${model.approvedCaptions.has(clip.label) ? "Caption approved" : "Approve draft"}</button>
          <button class="secondary-button" type="button" data-action="copy-caption">Copy caption</button>
          <p class="action-consequence">
            Approval is saved locally. Nothing is posted or sent automatically.
          </p>
        </div>
      </div>
    `;
  }

  function filesUtility() {
    return `
      <div class="utility-stack">
        <div class="utility-heading">
          <h2 id="utility-title">Generated files</h2>
          <span>${ARTIFACTS.length} artifacts</span>
        </div>
        <section class="utility-section">
          <p>
            This list reflects recorded completed work. It does not infer upload,
            publication, or recipient receipt.
          </p>
          <dl class="output-facts">
            <div><dt>Folder</dt><dd>Finished/${escapeHtml(model.event)}</dd></div>
            <div><dt>Sidecars</dt><dd>Membership, windows, settings, source revision</dd></div>
            <div><dt>Source</dt><dd>Unchanged</dd></div>
          </dl>
        </section>
        ${actionsMarkup()}
      </div>
    `;
  }

  function renderUtility() {
    if (model.output === "reviewed") {
      dom.utilityContent.innerHTML = reviewedUtility();
    } else if (model.output === "highlights") {
      dom.utilityContent.innerHTML = highlightsUtility();
    } else if (model.output === "report") {
      dom.utilityContent.innerHTML = reportUtility();
    } else if (model.output === "captions") {
      dom.utilityContent.innerHTML = captionsUtility();
    } else {
      dom.utilityContent.innerHTML = filesUtility();
    }
  }

  function render() {
    dom.scenario.value = model.scenario;
    renderOrientation();
    renderOutputRail();
    updateUrl();

    if (model.scenario === "empty") {
      renderEmpty();
      renderStateBanner();
      return;
    }

    renderHeader();
    renderStateBanner();
    renderToolbar();

    if (OUTPUTS[model.output].kind === "media") renderMediaManifest();
    else if (model.output === "report") renderReportPreview();
    else if (model.output === "captions") renderCaptionList();
    else renderArtifacts();

    renderUtility();
  }

  function selectOutput(output, { focus = true } = {}) {
    if (!OUTPUTS[output]) return;
    clearGenerationTimer();
    model.output = output;
    model.scenario =
      model.event === "sunday" && output !== "files" ? "incomplete" : "ready";
    model.excluded.clear();
    model.playing = false;
    model.selectedClip = visibleClips()[0]?.label || "";
    render();
    if (focus) {
      document.querySelector(`[data-output="${output}"]`)?.focus();
    }
    setStatus(`${OUTPUTS[output].title} selected. Inspect its exact manifest.`);
  }

  function selectClip(label, { focus = true } = {}) {
    const clips = visibleClips();
    if (!clips.some((clip) => clip.label === label)) return;
    model.selectedClip = label;
    model.playing = false;
    if (model.output === "captions") {
      renderCaptionList();
      renderUtility();
    } else {
      renderMediaManifest();
    }
    if (focus) {
      document
        .querySelector(
          `.manifest-card[data-label="${CSS.escape(label)}"] .manifest-card-media`,
        )
        ?.focus();
    }
    setStatus(`${label} selected in the ${OUTPUTS[model.output].title} manifest.`);
  }

  function togglePlayback() {
    if (!["reviewed", "highlights"].includes(model.output)) return;
    model.playing = !model.playing;
    renderMediaManifest();
    const video = document.querySelector(
      `.manifest-card[data-label="${CSS.escape(model.selectedClip)}"] video`,
    );
    if (model.playing && video) {
      video.play().catch(() => {
        setStatus("Playback is ready. Press Space again if the browser blocked autoplay.");
      });
    }
    window.requestAnimationFrame(() => {
      document
        .querySelector(
          `.manifest-card[data-label="${CSS.escape(model.selectedClip)}"] .manifest-card-media`,
        )
        ?.focus();
    });
    setStatus(`${model.selectedClip} ${model.playing ? "playing" : "paused"}.`);
  }

  function previewClip(label, invoker) {
    const clip = [...REVIEWED_CLIPS, ...HIGHLIGHT_CLIPS].find(
      (item) => item.label === label,
    );
    if (!clip) return;
    model.previewInvoker = invoker || document.activeElement;
    dom.previewTitle.textContent = `${clip.label} preview`;
    dom.previewVideo.src = clip.proxy;
    dom.previewFacts.innerHTML = `
      <span>${escapeHtml(clip.decision)}</span>
      <span>${escapeHtml(clip.duration)}</span>
      <span>${clip.adjusted ? "Saved trim + correction" : "Full saved clip"}</span>
      <span>${model.excluded.has(clip.label) ? "Excluded from this output" : "Included in this output"}</span>
    `;
    dom.previewDialog.showModal();
    dom.previewVideo.focus();
  }

  function closePreview() {
    if (!dom.previewDialog.open) return;
    dom.previewVideo.pause();
    dom.previewVideo.removeAttribute("src");
    dom.previewVideo.load();
    dom.previewDialog.close();
    model.previewInvoker?.focus();
  }

  function openKeys() {
    model.keysInvoker = document.activeElement;
    dom.keysDialog.showModal();
    document.querySelector("#close-keys").focus();
  }

  function closeKeys() {
    if (!dom.keysDialog.open) return;
    dom.keysDialog.close();
    model.keysInvoker?.focus();
  }

  function startGeneration() {
    clearGenerationTimer();
    model.scenario = "running";
    model.progress = Math.min(42, Math.max(1, includedCount() - 1));
    render();
    setStatus(
      `${OUTPUTS[model.output].title} generation started. Completed work will be preserved.`,
    );
    window.requestAnimationFrame(() => {
      document.querySelector("#generation-state")?.focus();
    });
    model.generationTimer = window.setInterval(() => {
      model.progress = Math.min(includedCount(), model.progress + 12);
      if (model.progress >= includedCount()) {
        clearGenerationTimer();
        model.scenario = "complete";
        render();
        setStatus(`${OUTPUTS[model.output].title} completed locally.`);
        window.requestAnimationFrame(() => {
          document.querySelector("#primary-action")?.focus();
        });
      } else {
        renderStateBanner();
        renderUtility();
      }
    }, 900);
  }

  function primaryAction() {
    if (model.output === "captions") {
      model.approvedCaptions.add(model.selectedClip);
      render();
      setStatus(`${model.selectedClip} caption approved locally. Nothing was posted.`);
      return;
    }
    if (model.output === "files") {
      setStatus("Finder reveal simulated. No files were changed.");
      return;
    }
    if (model.scenario === "complete") {
      setStatus(
        `${OUTPUTS[model.output].title} opened from its recorded local location.`,
      );
      return;
    }
    startGeneration();
  }

  function nearestManifestCard(direction) {
    const cards = [...document.querySelectorAll(".manifest-card")];
    const current = cards.find((card) => card.dataset.label === model.selectedClip);
    if (!current || cards.length < 2) return null;
    const source = current.getBoundingClientRect();
    const sx = source.left + source.width / 2;
    const sy = source.top + source.height / 2;
    const candidates = cards
      .filter((card) => card !== current)
      .map((card) => {
        const box = card.getBoundingClientRect();
        const x = box.left + box.width / 2;
        const y = box.top + box.height / 2;
        return { card, x, y, dx: x - sx, dy: y - sy };
      })
      .filter((item) => {
        if (direction === "ArrowLeft") return item.dx < -4;
        if (direction === "ArrowRight") return item.dx > 4;
        if (direction === "ArrowUp") return item.dy < -4;
        return item.dy > 4;
      })
      .map((item) => {
        const primary =
          direction === "ArrowLeft" || direction === "ArrowRight"
            ? Math.abs(item.dx)
            : Math.abs(item.dy);
        const cross =
          direction === "ArrowLeft" || direction === "ArrowRight"
            ? Math.abs(item.dy)
            : Math.abs(item.dx);
        return { ...item, score: primary + cross * 2.2 };
      })
      .sort((a, b) => a.score - b.score);
    return candidates[0]?.card || null;
  }

  document.addEventListener("click", (event) => {
    const output = event.target.closest("[data-output]");
    if (output) {
      selectOutput(output.dataset.output);
      return;
    }

    const action = event.target.closest("[data-action]");
    if (!action) return;
    const type = action.dataset.action;

    if (type === "select-clip") {
      selectClip(action.dataset.label);
    } else if (type === "preview") {
      previewClip(action.dataset.label, action);
    } else if (type === "select-caption") {
      selectClip(action.dataset.label);
    } else if (type === "look") {
      model.look = action.dataset.value;
      renderUtility();
      setStatus(`${action.textContent.trim()} event look selected.`);
    } else if (type === "reset-order") {
      setStatus("Highlight order returned to saved Review order.");
    } else if (type === "show-files") {
      selectOutput("files");
    } else if (type === "show-activity") {
      setStatus("Activity would open the durable job record. The job keeps running.");
    } else if (type === "show-log") {
      setStatus("Error: the video engine stopped while writing C2364.MP4.");
    } else if (type === "cancel") {
      clearGenerationTimer();
      model.scenario = "failed";
      render();
      setStatus("Cancellation requested after the current file. Completed files remain.");
    } else if (type === "another-output") {
      selectOutput("reviewed");
    } else if (type === "copy-caption") {
      setStatus(`${model.selectedClip} caption copied in the prototype.`);
    } else if (type === "artifact") {
      setStatus(`${action.dataset.name} ${action.textContent.trim().toLowerCase()} simulated.`);
    }
  });

  document.addEventListener("change", (event) => {
    const target = event.target;
    if (target.matches('[data-action="toggle-include"]')) {
      if (target.checked) model.excluded.delete(target.dataset.label);
      else model.excluded.add(target.dataset.label);
      const label = target.dataset.label;
      render();
      window.requestAnimationFrame(() => {
        document
          .querySelector(
            `.manifest-card[data-label="${CSS.escape(label)}"] [data-action="toggle-include"]`,
          )
          ?.focus();
      });
      setStatus(
        `${label} ${
          target.checked ? "included in" : "excluded from"
        } this output. Its Review decision is unchanged.`,
      );
    } else if (target.id === "scenario-select") {
      clearGenerationTimer();
      model.scenario = target.value;
      model.progress = 42;
      render();
      setStatus(`Prototype state changed to ${target.selectedOptions[0].text}.`);
    } else if (target.id === "event-select") {
      clearGenerationTimer();
      model.event = target.value;
      model.scenario = model.event === "sunday" ? "incomplete" : "ready";
      model.output = "reviewed";
      model.excluded.clear();
      model.reviewedName = currentEvent().name;
      model.reportTitle = currentEvent().name;
      render();
      setStatus(`${currentEvent().name} selected for Deliver.`);
    } else if (target.id === "caption-platform") {
      model.captionPlatform = target.value;
      render();
      setStatus(`${target.selectedOptions[0].text} caption drafts selected.`);
    } else if (target.id === "reel-order") {
      model.reelOrder = target.value;
      setStatus(`${target.selectedOptions[0].text} selected for the highlight reel.`);
    }
  });

  document.addEventListener("input", (event) => {
    const target = event.target;
    if (target.id === "reviewed-name") model.reviewedName = target.value;
    else if (target.id === "reel-name") model.reelName = target.value;
    else if (target.id === "report-title-input") {
      model.reportTitle = target.value;
      renderReportPreview();
    } else if (target.id === "caption-editor") {
      model.captions[model.selectedClip] = target.value;
      model.approvedCaptions.delete(model.selectedClip);
    }
  });

  document.querySelector("#open-keys").addEventListener("click", openKeys);
  document.querySelector("#close-keys").addEventListener("click", closeKeys);
  document.querySelector("#close-preview").addEventListener("click", closePreview);
  dom.utilityContent.addEventListener("click", (event) => {
    if (event.target.id === "primary-action") primaryAction();
  });

  document.addEventListener("keydown", (event) => {
    const editable = event.target.matches(
      "input, textarea, select, [contenteditable='true']",
    );

    if (event.key === "Escape") {
      if (dom.previewDialog.open) {
        event.preventDefault();
        closePreview();
      } else if (dom.keysDialog.open) {
        event.preventDefault();
        closeKeys();
      }
      return;
    }

    if (event.key === "?" && !editable) {
      event.preventDefault();
      openKeys();
      return;
    }

    if (
      event.key === "Enter" &&
      (event.metaKey || event.ctrlKey) &&
      !editable
    ) {
      const primary = document.querySelector("#primary-action");
      if (primary && !primary.disabled) {
        event.preventDefault();
        primary.click();
      }
      return;
    }

    const outputButton = event.target.closest(".output-choice");
    if (outputButton && ["ArrowUp", "ArrowDown"].includes(event.key)) {
      event.preventDefault();
      const buttons = [
        ...document.querySelectorAll(".output-choice:not(:disabled)"),
      ];
      const index = buttons.indexOf(outputButton);
      const delta = event.key === "ArrowDown" ? 1 : -1;
      const next = buttons[(index + delta + buttons.length) % buttons.length];
      selectOutput(next.dataset.output);
      return;
    }

    const manifestCard = event.target.closest(".manifest-card");
    if (
      manifestCard &&
      ["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(event.key)
    ) {
      event.preventDefault();
      const next = nearestManifestCard(event.key);
      if (next) selectClip(next.dataset.label);
      return;
    }

    if (
      event.code === "Space" &&
      !editable &&
      manifestCard &&
      ["reviewed", "highlights"].includes(model.output)
    ) {
      event.preventDefault();
      model.selectedClip = manifestCard.dataset.label;
      togglePlayback();
    }
  });

  dom.keysDialog.addEventListener("click", (event) => {
    if (event.target === dom.keysDialog) closeKeys();
  });
  dom.previewDialog.addEventListener("click", (event) => {
    if (event.target === dom.previewDialog) closePreview();
  });

  window.addEventListener("beforeunload", clearGenerationTimer);

  dom.scenario.value = model.scenario;
  dom.eventSelect.value = model.event;
  render();
})();
