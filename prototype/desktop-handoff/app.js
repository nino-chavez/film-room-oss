(() => {
  "use strict";

  const CLIPS = [
    ["C2260", "Highlight", "00:04"],
    ["C2262", "Keep", "00:12"],
    ["C2274", "Highlight", "00:07"],
    ["C2316", "Highlight", "00:10"],
    ["C2351", "Keep", "00:14"],
    ["C2355", "Highlight", "00:16"],
    ["C2399", "Highlight", "00:20"],
    ["C2437", "Highlight", "00:12"],
  ].map(([label, decision, duration]) => ({
    label,
    decision,
    duration,
    thumb: `../../data/thumbs/jpo/${label}.jpg`,
    proxy: `../../data/proxies/jpo/${label}.mp4`,
  }));

  const EVENTS = {
    jpo: {
      name: "Jalapeño Open 2026",
      slug: "jpo",
      total: 138,
      reviewed: 138,
      keeps: 104,
      highlights: 12,
      rejects: 22,
      usable: 116,
      matches: 8,
      betweenMatches: 46,
      tagGroups: 3,
      tagMemberships: 63,
      portableSize: "16.5 GB",
    },
    sunday: {
      name: "Sunday Grass Tournament",
      slug: "sunday-grass",
      total: 74,
      reviewed: 71,
      keeps: 51,
      highlights: 7,
      rejects: 13,
      usable: 58,
      matches: 5,
      betweenMatches: 14,
      tagGroups: 2,
      tagMemberships: 26,
      portableSize: "size check pending",
    },
  };

  const TARGETS = {
    local: {
      title: "Continue on this Mac",
      short: "Source references",
      description: "Lightweight package. Media stays in its recorded source folders.",
      packageTitle: "Local editor package",
      packageDescription:
        "Source references, saved organization, and versioned decision maps for editing on this Mac.",
    },
    portable: {
      title: "Another editor",
      short: "Portable media copy",
      description: "Copy included media once to a chosen folder or attached drive.",
      packageTitle: "Portable editor package",
      packageDescription:
        "Verified media copies with the same decision maps and organization for another machine.",
    },
  };

  const ITEM_DEFINITIONS = [
    {
      id: "media",
      icon: "M",
      title: "Media",
      description: "Keep + Highlight source media",
      kind: "media",
    },
    {
      id: "highlights",
      icon: "H",
      title: "Selections / Highlights",
      description: "Operator-marked Highlights",
      kind: "group",
      option: "highlights",
    },
    {
      id: "matches",
      icon: "G",
      title: "Selections / By match",
      description: "Saved match marks plus between-match media",
      kind: "matches",
      option: "matches",
    },
    {
      id: "tags",
      icon: "T",
      title: "Selections / Confirmed tags",
      description: "Operator-confirmed tags only",
      kind: "tags",
      option: "tags",
    },
    {
      id: "csv",
      icon: "C",
      title: "clip-map-v1.2.csv",
      description: "Portable 25-column decision map",
      kind: "csv",
    },
    {
      id: "json",
      icon: "J",
      title: "edit-plan-v1.2.json",
      description: "Structured trims, windows, rationale, and facts",
      kind: "json",
    },
    {
      id: "readme",
      icon: "R",
      title: "README.txt",
      description: "Package mode, paths, and import consequences",
      kind: "readme",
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
    targetList: document.querySelector("#target-list"),
    targetNote: document.querySelector("#target-note"),
    packageTitle: document.querySelector("#package-title"),
    packageDescription: document.querySelector("#package-description"),
    packageSummary: document.querySelector("#package-summary"),
    stateBanner: document.querySelector("#state-banner"),
    membershipBar: document.querySelector("#membership-bar"),
    packageList: document.querySelector("#package-list"),
    itemPreview: document.querySelector("#item-preview"),
    utilityContent: document.querySelector("#utility-content"),
    status: document.querySelector("#status-message"),
    scenario: document.querySelector("#scenario-select"),
    keysDialog: document.querySelector("#keys-dialog"),
    previewDialog: document.querySelector("#preview-dialog"),
    previewTitle: document.querySelector("#preview-title"),
    previewVideo: document.querySelector("#preview-video"),
    previewFacts: document.querySelector("#preview-facts"),
    openKeys: document.querySelector("#open-keys"),
    closeKeys: document.querySelector("#close-keys"),
    closePreview: document.querySelector("#close-preview"),
  };

  const params = new URLSearchParams(window.location.search);
  const initialTarget = params.get("target");
  const initialScenario = params.get("state");
  const initialEvent = params.get("event");

  const model = {
    event: EVENTS[initialEvent] ? initialEvent : "jpo",
    target: TARGETS[initialTarget] ? initialTarget : "local",
    scenario: [
      "ready",
      "incomplete",
      "stale",
      "building",
      "failed",
      "complete",
      "empty",
    ].includes(initialScenario)
      ? initialScenario
      : "ready",
    selectedItem: "media",
    selectedClip: CLIPS[0].label,
    packageName: "Jalapeño Open 2026 — editor handoff",
    portableDestination: false,
    options: {
      highlights: true,
      matches: true,
      tags: true,
    },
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

  function reviewedCount() {
    const event = currentEvent();
    return model.scenario === "incomplete" || model.event === "sunday"
      ? event.total - 3
      : event.reviewed;
  }

  function usableCount() {
    const event = currentEvent();
    return model.scenario === "incomplete" && model.event === "jpo"
      ? event.usable - 2
      : event.usable;
  }

  function rejectedCount() {
    return currentEvent().rejects;
  }

  function itemCount(item) {
    const event = currentEvent();
    if (item.id === "media") return usableCount();
    if (item.id === "highlights") return event.highlights;
    if (item.id === "matches") return `${event.matches + 1} groups`;
    if (item.id === "tags") return `${event.tagGroups} groups`;
    if (item.id === "csv" || item.id === "json") return `${reviewedCount()} rows`;
    return "1 file";
  }

  function itemIsIncluded(item) {
    return !item.option || model.options[item.option];
  }

  function setStatus(message) {
    dom.status.textContent = message;
  }

  function updateUrl() {
    const url = new URL(window.location.href);
    if (model.target === "local") url.searchParams.delete("target");
    else url.searchParams.set("target", model.target);
    if (model.scenario === "ready") url.searchParams.delete("state");
    else url.searchParams.set("state", model.scenario);
    if (model.event === "jpo") url.searchParams.delete("event");
    else url.searchParams.set("event", model.event);
    window.history.replaceState({}, "", url);
  }

  function renderOrientation() {
    if (model.scenario === "empty") {
      dom.eventSelect.disabled = true;
      dom.reviewProgress.max = 1;
      dom.reviewProgress.value = 0;
      dom.reviewProgressLabel.textContent = "No current event";
      dom.taskEyebrow.textContent = "Handoff · No event";
      dom.taskTitle.textContent = "Choose a reviewed event";
      dom.taskConsequence.textContent =
        "Handoff packages saved Review work for continued editing.";
      dom.taskProgress.textContent = "No package yet";
      document.title = "Film Room — Handoff";
      return;
    }

    const event = currentEvent();
    const reviewed = reviewedCount();
    const remaining = event.total - reviewed;
    dom.eventSelect.disabled = false;
    dom.eventSelect.value = model.event;
    dom.reviewProgress.max = event.total;
    dom.reviewProgress.value = reviewed;
    dom.reviewProgressLabel.textContent = `${reviewed} of ${event.total} reviewed`;
    dom.taskEyebrow.textContent = `Handoff · ${event.name}`;
    dom.taskTitle.textContent = "Prepare work for an editor";
    dom.taskConsequence.textContent =
      "Choose where editing continues, inspect the exact package, then build it locally.";
    dom.taskProgress.textContent = remaining
      ? `${remaining} clips remain undecided`
      : "Review complete";
    document.title = `Film Room — Handoff · ${event.name}`;
  }

  function renderTargets() {
    dom.targetList.innerHTML = Object.entries(TARGETS)
      .map(
        ([key, target]) => `
          <button
            class="target-choice"
            type="button"
            data-target="${key}"
            aria-current="${model.target === key}"
            ${model.scenario === "empty" ? "disabled" : ""}
          >
            <strong>${escapeHtml(target.title)}</strong>
            <span>${escapeHtml(target.description)}</span>
          </button>
        `,
      )
      .join("");

    dom.targetNote.innerHTML =
      model.target === "local"
        ? `<strong>Reference package</strong>
           Fast and lightweight. It works only while the recorded source folders
           remain mounted on this Mac.`
        : `<strong>Portable package</strong>
           Copies each included media file once, verifies it, and keeps maps and
           organization beside the media. Nothing is sent.`;
  }

  function renderPackageHeader() {
    const target = TARGETS[model.target];
    const event = currentEvent();
    dom.packageTitle.textContent = target.packageTitle;
    dom.packageDescription.textContent = target.packageDescription;
    dom.packageSummary.innerHTML =
      model.target === "local"
        ? `<strong>${usableCount()} references</strong>
           <span>negligible new media storage</span>`
        : `<strong>${usableCount()} media files</strong>
           <span>${escapeHtml(event.portableSize)} · verified copy</span>`;
  }

  function renderStateBanner() {
    dom.stateBanner.hidden = false;
    const event = currentEvent();

    if (model.scenario === "empty") {
      dom.stateBanner.hidden = true;
      dom.stateBanner.innerHTML = "";
      return;
    }

    if (model.scenario === "incomplete" || model.event === "sunday") {
      const undecided = event.total - reviewedCount();
      dom.stateBanner.dataset.state = "incomplete";
      dom.stateBanner.innerHTML = `
        <strong>${undecided} clips remain undecided</strong>
        <span>They are excluded from media and decision maps. Build the reviewed package now or return to Review.</span>
        <a href="../desktop-review-direct-grid/">Open undecided in Review</a>
      `;
      return;
    }

    if (model.scenario === "stale") {
      dom.stateBanner.dataset.state = "stale";
      dom.stateBanner.innerHTML = `
        <strong>Existing package is out of date</strong>
        <span>Two Review decisions are newer. The package built at 5:18 PM remains usable until you build its replacement.</span>
        <button type="button" data-action="show-changes">Inspect 2 changes</button>
      `;
      return;
    }

    if (model.scenario === "building") {
      const local = model.target === "local";
      dom.stateBanner.dataset.state = "building";
      dom.stateBanner.innerHTML = `
        <strong>${local ? "Building references" : "Copying and verifying media"}</strong>
        <span>${local ? "84" : "41"} of ${usableCount()} complete · current file C2364.MP4. Durable progress remains in Activity.</span>
        <button type="button" data-action="show-activity">View Activity</button>
      `;
      return;
    }

    if (model.scenario === "failed") {
      dom.stateBanner.dataset.state = "failed";
      dom.stateBanner.innerHTML = `
        <strong>Package needs attention</strong>
        <span>C2364.MP4 is not available locally. ${model.target === "portable" ? "41 verified copies" : "The previous usable package"} and all Review work are preserved.</span>
        <button type="button" data-action="show-error">View source problem</button>
      `;
      return;
    }

    if (model.scenario === "complete") {
      dom.stateBanner.dataset.state = "complete";
      dom.stateBanner.innerHTML = `
        <strong>Editor package complete</strong>
        <span>${model.target === "local" ? `${usableCount()} source references` : `${usableCount()} verified media copies`} and ${reviewedCount()} decision records were written locally at 6:24 PM.</span>
        <button type="button" data-action="reveal">Reveal package</button>
      `;
      return;
    }

    dom.stateBanner.dataset.state = "ready";
    dom.stateBanner.innerHTML = `
      <strong>Ready to inspect</strong>
      <span>Opening Handoff performed no build, copy, export, or repair. Work begins only after your explicit package action.</span>
    `;
  }

  function renderMembership() {
    const event = currentEvent();
    dom.membershipBar.innerHTML = `
      <div class="membership-fact">
        <strong>${usableCount()} media ${model.target === "local" ? "references" : "copies"}</strong>
        <span>${event.keeps} Keep + ${event.highlights} Highlight; no rejected media</span>
      </div>
      <div class="membership-fact">
        <strong>${reviewedCount()} decision records</strong>
        <span>Every reviewed row, trim, rationale, correction, and confirmed fact</span>
      </div>
      <div class="membership-fact">
        <strong>${rejectedCount()} Reject rows</strong>
        <span>Records only, so another tool does not repeat Review</span>
      </div>
    `;
  }

  function renderPackageList() {
    dom.packageList.innerHTML = ITEM_DEFINITIONS.map((item) => {
      const included = itemIsIncluded(item);
      return `
        <button
          class="package-item"
          type="button"
          role="option"
          data-item="${item.id}"
          aria-selected="${model.selectedItem === item.id}"
          data-included="${included}"
        >
          <span class="item-icon" aria-hidden="true">${item.icon}</span>
          <span>
            <strong>${escapeHtml(item.title)}</strong>
            <small>${escapeHtml(included ? item.description : "Omitted from this package")}</small>
          </span>
          <span class="item-count">${escapeHtml(included ? itemCount(item) : "Omitted")}</span>
        </button>
      `;
    }).join("");
  }

  function previewClips(title, description, clips = CLIPS) {
    return `
      <h3>${escapeHtml(title)}</h3>
      <p>${escapeHtml(description)} Space opens the selected source preview; no Review decision changes here.</p>
      <div class="preview-grid">
        ${clips
          .map(
            (clip) => `
              <article class="preview-clip">
                <img src="${escapeHtml(clip.thumb)}" alt="">
                <button type="button" data-preview-clip="${clip.label}"
                  aria-label="Preview ${clip.label}">
                  <span>${clip.label} · ${clip.decision}</span>
                </button>
              </article>
            `,
          )
          .join("")}
      </div>
    `;
  }

  function renderItemPreview() {
    const item =
      ITEM_DEFINITIONS.find((candidate) => candidate.id === model.selectedItem) ??
      ITEM_DEFINITIONS[0];
    const event = currentEvent();

    if (!itemIsIncluded(item)) {
      dom.itemPreview.innerHTML = `
        <h3>${escapeHtml(item.title)}</h3>
        <p>This organizational view is omitted. Its clips remain in Media and its saved decisions remain in both maps.</p>
        <div class="consequence-card">
          <strong>No editorial change</strong>
          Omitting organization never changes Keep, Highlight, Reject, rationale, trim, correction, or source files.
        </div>
      `;
      return;
    }

    if (item.id === "media") {
      dom.itemPreview.innerHTML = previewClips(
        "Media",
        `${usableCount()} ${model.target === "local" ? "references point to" : "copies preserve"} original source orientation. Showing 8 representative clips.`,
      );
    } else if (item.id === "highlights") {
      dom.itemPreview.innerHTML = previewClips(
        "Highlights",
        `${event.highlights} clips the operator marked Highlight. This is organization, not a rendered reel or assembled timeline.`,
        CLIPS.filter((clip) => clip.decision === "Highlight"),
      );
    } else if (item.id === "matches") {
      dom.itemPreview.innerHTML = `
        <h3>By match</h3>
        <p>Saved operator match marks organize the included media. Between-match footage remains explicit rather than disappearing.</p>
        <div class="tree-preview">
          <div class="tree-row"><strong>Match 01–08</strong><span>${event.matches} saved match groups</span></div>
          <div class="tree-row"><strong>Between matches</strong><span>${event.betweenMatches} included clips outside a marked match</span></div>
          <div class="tree-row"><strong>Source of truth</strong><span>Operator match marks; no inferred opponent or athlete identity</span></div>
        </div>
      `;
    } else if (item.id === "tags") {
      dom.itemPreview.innerHTML = `
        <h3>Confirmed tags</h3>
        <p>${event.tagGroups} operator-confirmed tag groups with ${event.tagMemberships} memberships. One media file may appear in several selection maps without another media copy.</p>
        <div class="tree-preview">
          <div class="tree-row"><strong>rally</strong><span>58 included clips with a saved operator tag</span></div>
          <div class="tree-row"><strong>camera issues</strong><span>4 included clips retained as confirmed context</span></div>
          <div class="tree-row"><strong>service error</strong><span>1 included clip retained as confirmed context</span></div>
          <div class="tree-row"><strong>Analysis hints</strong><span>Excluded; detector-only names are not editor truth</span></div>
        </div>
      `;
    } else if (item.id === "csv") {
      dom.itemPreview.innerHTML = `
        <h3>${escapeHtml(event.slug)}-clip-map-v1.2.csv</h3>
        <p>${reviewedCount()} reviewed rows in the existing 25-column interchange contract. Rejects are records only; rejected media is not added.</p>
        <dl class="schema-list">
          <div><dt>identity</dt><dd>clip ID, file, event, date; athlete names remain blank unless operator-authored</dd></div>
          <div><dt>edit points</dt><dd>clip in, measured moment, clip out</dd></div>
          <div><dt>editor facts</dt><dd>confirmed teams, play type, rights, approved copy, editorial role</dd></div>
          <div><dt>notes</dt><dd>saved decision, operator rationale, and confirmed tags</dd></div>
        </dl>
      `;
    } else if (item.id === "json") {
      dom.itemPreview.innerHTML = `
        <h3>${escapeHtml(event.slug)}-edit-plan-v1.2.json</h3>
        <p>The same ${reviewedCount()} reviewed decisions in a structured, deterministic edit-plan document.</p>
        <dl class="schema-list">
          <div><dt>decision</dt><dd>Keep, Highlight, or Reject plus operator rationale</dd></div>
          <div><dt>timing</dt><dd>saved trim, measured window, anchor, play end, and candidate moments</dd></div>
          <div><dt>treatment</dt><dd>saved correction, role, confirmed tags and teams</dd></div>
          <div><dt>provenance</dt><dd>source file, camera facts, rights, credit, and copy state where recorded</dd></div>
        </dl>
      `;
    } else {
      dom.itemPreview.innerHTML = `
        <h3>README.txt</h3>
        <p>The handoff explains what the package can and cannot do before another person imports it.</p>
        <div class="tree-preview">
          <div class="tree-row"><strong>Mode</strong><span>${model.target === "local" ? "Same-Mac source references" : "Portable verified media copy"}</span></div>
          <div class="tree-row"><strong>Import</strong><span>Editor-agnostic media and maps; no timeline or project file is claimed</span></div>
          <div class="tree-row"><strong>Sources</strong><span>Originals unchanged; ${model.target === "local" ? "source folders must remain mounted" : "copied media is self-contained"}</span></div>
          <div class="tree-row"><strong>Delivery</strong><span>Local package only; nothing uploaded, sent, opened, or received automatically</span></div>
        </div>
      `;
    }

    bindPreviewButtons();
  }

  function destinationMarkup() {
    const event = currentEvent();
    if (model.target === "local") {
      return `
        <div class="destination-box">
          <span class="destination-path">Finished work / ${escapeHtml(event.name)} / Editor handoff</span>
          <small>Reference files and maps stay in the configured finished-work folder.</small>
          <button class="destination-button" type="button" data-action="choose-destination">Change folder</button>
        </div>
      `;
    }

    return `
      <div class="destination-box">
        <span class="destination-path">${model.portableDestination
          ? `EDITOR-SSD / ${escapeHtml(event.name)} / Editor handoff`
          : "No portable destination selected"}</span>
        <small>${model.portableDestination
          ? `${escapeHtml(event.portableSize)} required; free space and every source are checked before copy.`
          : "Choose a local folder or attached drive before any media copy can start."}</small>
        <button class="destination-button" type="button" data-action="choose-destination">
          ${model.portableDestination ? "Change folder" : "Choose folder"}
        </button>
      </div>
    `;
  }

  function primaryAction() {
    if (model.scenario === "empty") {
      return { label: "Open Review", disabled: true };
    }
    if (model.scenario === "building") {
      return {
        label: `${model.target === "local" ? "Building" : "Copying"} ${model.target === "local" ? "84" : "41"} of ${usableCount()}`,
        disabled: true,
      };
    }
    if (model.scenario === "failed") {
      return { label: "Retry from C2364", disabled: false };
    }
    if (model.scenario === "complete") {
      return { label: "Reveal package in Finder", disabled: false };
    }
    if (model.target === "portable" && !model.portableDestination) {
      return { label: "Choose portable destination", disabled: false };
    }
    if (model.scenario === "stale") {
      return {
        label:
          model.target === "local"
            ? "Build updated reference package"
            : `Copy updated ${usableCount()}-file package`,
        disabled: false,
      };
    }
    return {
      label:
        model.target === "local"
          ? `Build ${usableCount()}-reference package`
          : `Copy ${usableCount()} media files + handoff data`,
      disabled: false,
    };
  }

  function renderUtility() {
    const target = TARGETS[model.target];
    const primary = primaryAction();
    const event = currentEvent();
    const consequence =
      model.target === "local"
        ? `Creates lightweight references plus CSV, JSON, and README. Source media is not copied. The package requires the recorded source folders.`
        : `Copies ${usableCount()} original media files once, verifies them, then writes CSV, JSON, organization, and README beside the media.`;

    dom.utilityContent.innerHTML = `
      <div class="utility">
        <div class="utility-header">
          <h2 id="utility-title">Package settings</h2>
          <span>${escapeHtml(target.short)}</span>
        </div>

        <div class="field">
          <label for="package-name">Package name</label>
          <input id="package-name" value="${escapeHtml(model.packageName)}">
        </div>

        <div class="field">
          <span class="section-label">Destination</span>
          ${destinationMarkup()}
        </div>

        <div class="field">
          <span class="section-label">Organization</span>
          <div class="option-list">
            ${[
              ["highlights", "Highlights", `${event.highlights} operator-marked clips`],
              ["matches", "By match", `${event.matches} matches + between-match group`],
              ["tags", "Confirmed tags", `${event.tagGroups} operator-confirmed groups; analysis hints excluded`],
            ]
              .map(
                ([key, label, note]) => `
                  <label class="package-option">
                    <input type="checkbox" data-option="${key}" ${model.options[key] ? "checked" : ""}>
                    <span><strong>${label}</strong><small>${note}</small></span>
                  </label>
                `,
              )
              .join("")}
          </div>
        </div>

        <div class="consequence-card">
          <strong>What this action does</strong>
          ${escapeHtml(consequence)}
        </div>

        <div class="generation-state" id="generation-state">
          <strong>${model.scenario === "complete"
            ? "Recorded local package"
            : model.scenario === "failed"
              ? "Safe to retry"
              : model.scenario === "building"
                ? "Durable work in progress"
                : "No work has started"}</strong>
          ${model.scenario === "failed"
            ? "The previous package, verified files, decisions, and sources remain unchanged."
            : model.scenario === "building"
              ? "Closing the window does not erase the job or completed verified work."
              : model.scenario === "complete"
                ? "The package exists locally. This does not mean another editor received or opened it."
                : "Inspecting or changing settings does not build, copy, download, upload, send, or launch an editor."}
        </div>

        <div class="button-stack">
          <button class="primary-button" type="button" data-action="primary"
            ${primary.disabled ? "disabled" : ""}>${escapeHtml(primary.label)}</button>
          ${model.scenario === "building"
            ? '<button class="secondary-button" type="button" data-action="cancel">Cancel remaining work</button>'
            : model.scenario === "complete"
              ? '<button class="secondary-button" type="button" data-action="new-package">Prepare another package</button>'
              : ""}
        </div>

        <p class="action-note">
          Reject rows stay in the decision maps but never add rejected media.
          No FCPXML, EDL, editor project, upload, or recipient receipt is implied.
        </p>
      </div>
    `;

    bindUtility();
  }

  function renderEmpty() {
    dom.packageTitle.textContent = "No package yet";
    dom.packageDescription.textContent =
      "Review an event before preparing work for an editor.";
    dom.packageSummary.innerHTML = "<strong>No current event</strong><span>Nothing to package</span>";
    dom.membershipBar.innerHTML = "";
    dom.packageList.innerHTML = "";
    dom.itemPreview.innerHTML = `
      <h3>Handoff begins with saved Review work</h3>
      <p>Choose an event with reviewed clips. Handoff will derive media membership, decisions, and organization without starting work automatically.</p>
      <div class="consequence-card"><strong>Next</strong>Open Review or choose a reviewed event in the application toolbar.</div>
    `;
  }

  function render() {
    updateUrl();
    dom.scenario.value = model.scenario;
    renderOrientation();
    renderTargets();
    if (model.scenario === "empty") {
      renderEmpty();
      renderStateBanner();
      renderUtility();
      bindTargets();
      return;
    }
    renderPackageHeader();
    renderStateBanner();
    renderMembership();
    renderPackageList();
    renderItemPreview();
    renderUtility();
    bindTargets();
    bindPackageItems();
    bindStateActions();
  }

  function selectTarget(target, focus = false) {
    if (!TARGETS[target] || target === model.target) return;
    model.target = target;
    model.selectedItem = "media";
    setStatus(
      target === "local"
        ? "Same-Mac package selected. Media will be referenced, not copied."
        : "Portable package selected. No media will copy until you choose a destination and act.",
    );
    render();
    if (focus) {
      document.querySelector(`[data-target="${target}"]`)?.focus();
    }
  }

  function bindTargets() {
    const choices = [...document.querySelectorAll("[data-target]")];
    choices.forEach((button, index) => {
      button.addEventListener("click", () => selectTarget(button.dataset.target));
      button.addEventListener("keydown", (event) => {
        if (!["ArrowUp", "ArrowDown"].includes(event.key)) return;
        event.preventDefault();
        const delta = event.key === "ArrowDown" ? 1 : -1;
        const next = (index + delta + choices.length) % choices.length;
        selectTarget(choices[next].dataset.target, true);
      });
    });
  }

  function bindPackageItems() {
    const items = [...document.querySelectorAll("[data-item]")];
    items.forEach((button, index) => {
      button.addEventListener("click", () => {
        model.selectedItem = button.dataset.item;
        renderPackageList();
        renderItemPreview();
        bindPackageItems();
        document.querySelector(`[data-item="${model.selectedItem}"]`)?.focus();
      });
      button.addEventListener("keydown", (event) => {
        if (event.key === " ") {
          event.preventDefault();
          openSelectedPreview(button);
          return;
        }
        const columns = 1;
        const deltas = {
          ArrowUp: -columns,
          ArrowDown: columns,
          ArrowLeft: -1,
          ArrowRight: 1,
        };
        if (!(event.key in deltas)) return;
        event.preventDefault();
        const next = Math.max(0, Math.min(items.length - 1, index + deltas[event.key]));
        model.selectedItem = items[next].dataset.item;
        renderPackageList();
        renderItemPreview();
        bindPackageItems();
        document.querySelector(`[data-item="${model.selectedItem}"]`)?.focus();
      });
    });
  }

  function bindPreviewButtons() {
    document.querySelectorAll("[data-preview-clip]").forEach((button) => {
      button.addEventListener("click", () => {
        model.selectedClip = button.dataset.previewClip;
        openPreview(button);
      });
    });
  }

  function openSelectedPreview(invoker) {
    if (!["media", "highlights"].includes(model.selectedItem)) {
      setStatus(`${ITEM_DEFINITIONS.find((item) => item.id === model.selectedItem)?.title} has no media preview.`);
      return;
    }
    const clips =
      model.selectedItem === "highlights"
        ? CLIPS.filter((clip) => clip.decision === "Highlight")
        : CLIPS;
    model.selectedClip = clips[0].label;
    openPreview(invoker);
  }

  function openPreview(invoker) {
    const clip = CLIPS.find((candidate) => candidate.label === model.selectedClip);
    if (!clip) return;
    model.previewInvoker = invoker;
    dom.previewTitle.textContent = `${clip.label} source preview`;
    dom.previewVideo.src = clip.proxy;
    dom.previewFacts.textContent =
      `${clip.decision} · ${clip.duration} · saved source orientation. ` +
      `${model.target === "local" ? "The package will reference this source." : "The portable package will copy and verify this source once."}`;
    dom.previewDialog.showModal();
    dom.closePreview.focus();
  }

  function closePreview() {
    dom.previewVideo.pause();
    dom.previewVideo.removeAttribute("src");
    dom.previewVideo.load();
    dom.previewDialog.close();
    model.previewInvoker?.focus();
  }

  function bindUtility() {
    document.querySelector("#package-name")?.addEventListener("input", (event) => {
      model.packageName = event.target.value;
    });

    document.querySelectorAll("[data-option]").forEach((checkbox) => {
      checkbox.addEventListener("change", () => {
        const key = checkbox.dataset.option;
        model.options[key] = checkbox.checked;
        setStatus(
          `${checkbox.checked ? "Included" : "Omitted"} ${key} organization. Media and Review decisions are unchanged.`,
        );
        renderPackageList();
        renderItemPreview();
        bindPackageItems();
      });
    });

    document.querySelector('[data-action="choose-destination"]')?.addEventListener("click", () => {
      if (model.target === "portable") {
        model.portableDestination = true;
        setStatus("Prototype destination selected. No files were copied.");
      } else {
        setStatus("Prototype folder chooser opened. No package was built.");
      }
      renderUtility();
    });

    document.querySelector('[data-action="primary"]')?.addEventListener("click", activatePrimary);
    document.querySelector('[data-action="cancel"]')?.addEventListener("click", () => {
      model.scenario = "ready";
      setStatus("Remaining prototype work cancelled. Completed work is preserved.");
      render();
    });
    document.querySelector('[data-action="new-package"]')?.addEventListener("click", () => {
      model.scenario = "ready";
      setStatus("Preparing another package. The completed package remains recorded.");
      render();
    });
  }

  function activatePrimary() {
    if (model.scenario === "complete") {
      setStatus("Prototype package revealed. No editor was launched and nothing was sent.");
      return;
    }
    if (model.target === "portable" && !model.portableDestination) {
      model.portableDestination = true;
      setStatus("Prototype destination selected. Inspect the copy consequence before starting.");
      renderUtility();
      return;
    }
    model.scenario = "building";
    setStatus(
      model.target === "local"
        ? "Prototype reference build started. Source media remains unchanged."
        : "Prototype verified copy started. Nothing uploads or sends automatically.",
    );
    render();
    dom.stateBanner.focus?.();
  }

  function bindStateActions() {
    document.querySelector('[data-action="show-changes"]')?.addEventListener("click", () => {
      setStatus("Two newer Review decisions: C2354 Keep → Highlight; C2411 Reject → Keep.");
    });
    document.querySelector('[data-action="show-activity"]')?.addEventListener("click", () => {
      setStatus("Activity would show the durable package job, progress, cancel, and preserved work.");
    });
    document.querySelector('[data-action="show-error"]')?.addEventListener("click", () => {
      setStatus("C2364.MP4 is not hydrated at its recorded source path. Mount or download it, then retry.");
    });
    document.querySelector('[data-action="reveal"]')?.addEventListener("click", () => {
      setStatus("Prototype package revealed. No editor was launched and nothing was sent.");
    });
  }

  function openKeys(invoker) {
    model.keysInvoker = invoker;
    dom.keysDialog.showModal();
    dom.closeKeys.focus();
  }

  function closeKeys() {
    dom.keysDialog.close();
    model.keysInvoker?.focus();
  }

  dom.eventSelect.addEventListener("change", () => {
    model.event = dom.eventSelect.value;
    model.packageName = `${currentEvent().name} — editor handoff`;
    model.portableDestination = false;
    model.scenario = model.event === "sunday" ? "incomplete" : "ready";
    model.selectedItem = "media";
    setStatus(`${currentEvent().name} selected. No package work started.`);
    render();
  });

  dom.scenario.addEventListener("change", () => {
    model.scenario = dom.scenario.value;
    setStatus(`Prototype state changed to ${dom.scenario.options[dom.scenario.selectedIndex].text}.`);
    render();
  });

  dom.openKeys.addEventListener("click", () => openKeys(dom.openKeys));
  dom.closeKeys.addEventListener("click", closeKeys);
  dom.closePreview.addEventListener("click", closePreview);

  dom.keysDialog.addEventListener("click", (event) => {
    if (event.target === dom.keysDialog) closeKeys();
  });
  dom.previewDialog.addEventListener("click", (event) => {
    if (event.target === dom.previewDialog) closePreview();
  });

  document.addEventListener("keydown", (event) => {
    const editable = event.target.closest?.("input, textarea, select, [contenteditable='true']");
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
    if (editable) return;
    if (event.key === "?") {
      event.preventDefault();
      openKeys(document.activeElement);
      return;
    }
    if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
      const primary = document.querySelector('[data-action="primary"]');
      if (primary && !primary.disabled) {
        event.preventDefault();
        primary.click();
      }
    }
  });

  render();
})();
