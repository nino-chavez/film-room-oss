(() => {
  "use strict";

  const TARGETS = {
    local: {
      title: "Local editor package",
      mode: "Source references",
      description:
        "Lightweight source references, saved organization, and versioned decision maps.",
      note:
        "The recorded source folders remain mounted on this Mac. Media is not copied.",
    },
    portable: {
      title: "Portable editor package",
      mode: "Portable media copy",
      description:
        "Verified original media copies with the same maps and organization for another machine.",
      note:
        "Choose a local folder or attached drive. The app will copy and verify each included original once.",
    },
  };

  // Must equal export_clipmap.CONTRACT_VERSION (pinned by a contract test).
  const INTERCHANGE_VERSION = "1.3";
  const ITEMS = [
    ["media", "M", "Media", "Keep + Highlight original media"],
    ["highlights", "H", "Selections / Highlights", "Operator-marked Highlights"],
    ["matches", "G", "Selections / By match", "Saved match organization"],
    ["tags", "T", "Selections / Confirmed tags", "Operator-confirmed tags only"],
    ["csv", "C", `clip-map-v${INTERCHANGE_VERSION}.csv`, "Versioned 25-column decision map"],
    ["json", "J", `edit-plan-v${INTERCHANGE_VERSION}.json`, "Structured edit facts"],
    ["readme", "R", "README.txt", "Mode, paths, and consequences"],
  ];
  const DRAFT_KEY = "filmroom.handoff.draft.v1";

  const model = {
    target: "local",
    selectedItem: "media",
    selectedClip: "",
    portableDestination: "",
    localDestination: "",
    packageName: "",
    options: { highlights: true, matches: true, tags: true },
    event: "",
    state: null,
    plan: null,
    planSequence: 0,
    planTimer: null,
    sequence: 0,
    keysInvoker: null,
    previewInvoker: null,
    returnFocus: "",
    pendingFocus: "",
    renderedStatus: "",
    restoreFocusOnRender: false,
  };

  const q = (selector, root = document) => root.querySelector(selector);
  const qa = (selector, root = document) => [...root.querySelectorAll(selector)];
  const escapeHtml = value => String(value ?? "").replace(/[&<>"']/g, char => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[char]);
  const formatBytes = bytes => {
    const value = Number(bytes || 0);
    if (value >= 1024 ** 3) return `${(value / 1024 ** 3).toFixed(1)} GB`;
    if (value >= 1024 ** 2) return `${Math.round(value / 1024 ** 2)} MB`;
    return `${Math.round(value / 1024)} KB`;
  };
  const plural = (count, one, many = `${one}s`) =>
    `${count} ${count === 1 ? one : many}`;
  const itemIncluded = id => !["highlights", "matches", "tags"].includes(id)
    || model.options[id];
  const mediaCount = () => model.state?.media_count || 0;
  const decisionCount = () => model.state?.decision_rows || 0;
  const jobManifest = () => model.state?.job?.args_doc?.manifest || null;
  const activeJobMode = () => {
    if (model.state?.state !== "building") return "";
    const mode = jobManifest()?.mode || model.state?.job?.args_doc?.mode;
    return mode === "local" || mode === "portable" ? mode : "";
  };
  const authoritativeCounts = () => {
    if (activeJobMode() && jobManifest()?.counts) return jobManifest().counts;
    if (model.plan?.counts) return model.plan.counts;
    if (model.state?.manifest?.counts) return model.state.manifest.counts;
    return null;
  };
  const mediaEntryCount = () =>
    Number(authoritativeCounts()?.media_entries ?? mediaCount());
  const uniqueSourceCount = () => {
    const value = authoritativeCounts()?.unique_sources;
    return Number.isFinite(Number(value)) ? Number(value) : null;
  };
  const uniqueSourceText = (noun = "unique source file") => {
    const count = uniqueSourceCount();
    return count === null ? `checking ${noun}s` : plural(count, noun);
  };
  const completedAt = () => {
    const raw = model.state?.job?.finished_at
      || model.state?.completed_job?.finished_at
      || "";
    if (!raw) return "Completed locally";
    const parsed = new Date(`${String(raw).replace(" ", "T")}Z`);
    if (Number.isNaN(parsed.getTime())) return "Completed locally";
    return `Completed ${new Intl.DateTimeFormat(undefined, {
      dateStyle: "medium",
      timeStyle: "short",
    }).format(parsed)}`;
  };

  function currentEvent() {
    return typeof activeEvent === "string" ? activeEvent : q("#h-event")?.value || "";
  }

  function currentDestination() {
    return model.target === "portable" ? model.portableDestination : model.localDestination;
  }

  function readDraft() {
    try {
      const draft = JSON.parse(sessionStorage.getItem(DRAFT_KEY) || "null");
      return draft && typeof draft === "object" ? draft : null;
    } catch {
      return null;
    }
  }

  function persistDraft() {
    if (!model.event) return;
    try {
      sessionStorage.setItem(DRAFT_KEY, JSON.stringify({
        event: model.event,
        target: model.target,
        selectedItem: model.selectedItem,
        portableDestination: model.portableDestination,
        localDestination: model.localDestination,
        packageName: model.packageName,
        options: model.options,
        returnFocus: model.returnFocus,
      }));
    } catch {
      // Handoff remains usable if session-scoped draft storage is unavailable.
    }
  }

  function restoreDraft(event) {
    const draft = readDraft();
    if (!draft || draft.event !== event) return false;
    if (draft.target === "local" || draft.target === "portable") {
      model.target = draft.target;
    }
    if (ITEMS.some(([id]) => id === draft.selectedItem)) {
      model.selectedItem = draft.selectedItem;
    }
    model.portableDestination = String(draft.portableDestination || "");
    model.localDestination = String(draft.localDestination || "");
    model.packageName = String(draft.packageName || "");
    if (draft.options && typeof draft.options === "object") {
      for (const option of ["highlights", "matches", "tags"]) {
        if (typeof draft.options[option] === "boolean") {
          model.options[option] = draft.options[option];
        }
      }
    }
    model.returnFocus = String(draft.returnFocus || "");
    return true;
  }

  function focusToken(element) {
    if (!element || !q("#handoff")?.contains(element)) return "";
    if (element.dataset?.handoffTarget) {
      return `target:${element.dataset.handoffTarget}`;
    }
    if (element.dataset?.handoffItem) {
      return `item:${element.dataset.handoffItem}`;
    }
    if (element.dataset?.handoffOption) {
      return `option:${element.dataset.handoffOption}`;
    }
    if (element.dataset?.handoffAction) {
      return `action:${element.dataset.handoffAction}`;
    }
    return element.id ? `id:${element.id}` : "";
  }

  function elementForFocusToken(token) {
    const [kind, value] = String(token || "").split(":", 2);
    if (!value) return null;
    if (kind === "target") {
      return q(`.handoff2-target-choice[data-handoff-target="${CSS.escape(value)}"]`);
    }
    if (kind === "item") {
      return q(`.handoff2-package-item[data-handoff-item="${CSS.escape(value)}"]`);
    }
    if (kind === "option") {
      return q(`[data-handoff-option="${CSS.escape(value)}"]`);
    }
    if (kind === "action") {
      return q(`[data-handoff-action="${CSS.escape(value)}"]`);
    }
    return kind === "id" ? document.getElementById(value) : null;
  }

  function restoreUsefulFocus() {
    const target = elementForFocusToken(model.returnFocus)
      || q("#handoff-title");
    target?.focus({ preventScroll: true });
  }

  function prerequisiteKind() {
    if (!model.event) return "no-event";
    if (!model.state) return "loading";
    if (!decisionCount()) return "no-decisions";
    if (!mediaCount()) return "no-media";
    return "";
  }

  function planSignature() {
    return JSON.stringify({
      event: model.event,
      snapshot: model.state?.snapshot_hash || "",
      target: model.target,
      destination: currentDestination(),
      packageName: model.packageName.trim(),
      options: model.options,
    });
  }

  function invalidatePlan() {
    model.plan = null;
    model.planSequence += 1;
    if (model.planTimer) {
      clearTimeout(model.planTimer);
      model.planTimer = null;
    }
  }

  async function preparePlan() {
    const destination = currentDestination();
    if (!model.state || !mediaCount() || !destination) return null;
    if (["building", "complete"].includes(effectiveState())) return null;
    const signature = planSignature();
    if (model.plan?._signature === signature) return model.plan;
    const sequence = ++model.planSequence;
    try {
      const response = await fetch("/api/handoff/prepare", {
        method: "POST",
        body: JSON.stringify({
          event: model.event,
          mode: model.target,
          destination,
          package_name: model.packageName.trim() || `${model.event} — editor handoff`,
          include_highlights: model.options.highlights,
          include_matches: model.options.matches,
          include_tags: model.options.tags,
        }),
      });
      const result = await response.json();
      if (!response.ok) {
        throw new Error(
          (result.preconditions || [result.error || "package preparation failed"]).join("; "),
        );
      }
      if (sequence !== model.planSequence || signature !== planSignature()) return null;
      model.plan = { ...result, _signature: signature };
      setProblem("");
      renderPreparedCountSurfaces();
      return model.plan;
    } catch (error) {
      if (sequence !== model.planSequence) return null;
      model.plan = null;
      setProblem(`Could not prepare the exact package. ${error.message}. No job was created.`);
      renderPreparedCountSurfaces();
      return null;
    }
  }

  function schedulePlan(delay = 0) {
    invalidatePlan();
    renderUtility();
    model.planTimer = setTimeout(() => {
      model.planTimer = null;
      void preparePlan();
    }, delay);
  }

  function renderPreparedCountSurfaces() {
    renderMembership();
    renderPackageHeader();
    const mediaItemCount = q(
      '.handoff2-package-item[data-handoff-item="media"] .handoff2-item-count',
    );
    if (mediaItemCount) mediaItemCount.textContent = itemCount("media");
    if (model.selectedItem === "media") renderItemPreview();
    renderUtility();
  }

  function packageMatchesCurrentSettings() {
    const manifest = model.state?.manifest;
    if (!manifest || manifest.mode !== model.target) return false;
    const destination = currentDestination();
    const organization = manifest.organization || {};
    const completedPortableDestinationWasConsumed =
      model.target === "portable"
      && !destination
      && ["complete", "stale"].includes(model.state?.state);
    return (completedPortableDestinationWasConsumed
      || (Boolean(destination)
        && String(manifest.destination_parent || "") === String(destination)))
      && String(manifest.package_name || "") === model.packageName.trim()
      && Boolean(organization.highlights) === model.options.highlights
      && Boolean(organization.matches) === model.options.matches
      && Boolean(organization.confirmed_tags) === model.options.tags;
  }

  function effectiveState() {
    const state = model.state;
    const prerequisite = prerequisiteKind();
    if (prerequisite) return prerequisite;
    if (state.state === "building") return "building";
    if (
      state.state === "failed"
      && state.job?.args_doc?.mode
      && state.job.args_doc.mode !== model.target
    ) {
      return state.counts.undecided ? "incomplete" : "ready";
    }
    if (
      ["complete", "stale"].includes(state.state)
      && !packageMatchesCurrentSettings()
    ) {
      return state.counts.undecided ? "incomplete" : "ready";
    }
    return state.state;
  }

  function thumbUrl(path) {
    const source = String(path || "")
      .replace(/(^|\/)proxies\//, "$1thumbs/")
      .replace(/\.mp4$/i, ".jpg");
    return "/media/" + encodeURI(source);
  }

  function proxyUrl(path) {
    return "/media/" + encodeURI(String(path || ""));
  }

  function setProblem(message = "") {
    const problem = q("#h-prob");
    if (!problem) return;
    problem.textContent = message;
    problem.classList.toggle("show", Boolean(message));
  }

  function renderMembership() {
    const state = model.state;
    if (!state) return;
    q("#handoff-membership").innerHTML = `
      <div><strong>${plural(mediaEntryCount(), "media clip entry", "media clip entries")}</strong>
        <span>${state.counts.keep} Keep + ${state.counts.highlight} Highlight; no rejected media</span></div>
      <div><strong>${uniqueSourceText()}</strong>
        <span>${model.target === "local"
          ? "Referenced once per recorded original"
          : "Copied and verified once per recorded original"}</span></div>
      <div><strong>${decisionCount()} decision records</strong>
        <span>Every reviewed Keep, Highlight, and Reject row; Undecided is excluded</span></div>
      <div><strong>${plural(state.counts.reject, "Reject row")}</strong>
        <span>Records only; Reject decisions never add rejected media</span></div>`;
  }

  function openReview() {
    model.returnFocus = focusToken(document.activeElement)
      || `item:${model.selectedItem}`;
    persistDraft();
    showView("review", true);
  }

  function renderPrerequisite(kind) {
    const workspace = q("#handoff-workspace");
    const panel = q("#handoff-prerequisite");
    const title = q("#handoff-prerequisite-title");
    const copy = q("#handoff-prerequisite-copy");
    const counts = q("#handoff-prerequisite-counts");
    workspace.dataset.prerequisite = kind;
    panel.hidden = false;
    q("#handoff-state").hidden = true;
    q("#handoff-membership").hidden = kind !== "no-media";
    if (kind === "no-event") {
      title.textContent = "Choose an event with saved Review work";
      copy.textContent =
        "Handoff begins with an event and the operator's saved Review decisions. " +
        "Choose an event in Review before preparing editor work.";
      counts.textContent = "";
    } else if (kind === "no-decisions") {
      title.textContent = "Review this event before preparing a package";
      copy.textContent =
        "No latest Keep, Highlight, or Reject decisions are saved for this event. " +
        "Make the editorial decisions in Review; Handoff will package them without creating a second review pass.";
      counts.innerHTML = `<strong>0 reviewed decisions</strong>
        <span>No package settings or build action are available yet.</span>`;
    } else if (kind === "no-media") {
      renderMembership();
      title.textContent = "No usable media is selected for an editor";
      copy.textContent =
        "The reviewed rows contain no Keep or Highlight clips. Reject decisions remain in Review, " +
        "but rejected media never becomes an editor package.";
      counts.innerHTML = `<strong>${decisionCount()} reviewed decision ${decisionCount() === 1 ? "row" : "rows"}</strong>
        <span>${model.state.counts.reject} Reject · ${model.state.counts.undecided} Undecided · 0 Keep or Highlight media</span>`;
    } else {
      title.textContent = "Checking saved Review work";
      copy.textContent = "The app is reading the current event without starting package work.";
      counts.textContent = "";
    }
    q('[data-handoff-action="open-review"]', panel).onclick = openReview;
    q("#handoff-task-instruction").textContent = kind === "no-event"
      ? "Choose an event in Review before preparing editor work."
      : "Save Review decisions before preparing editor work.";
    q("#handoff-mode-pill").textContent = "Review required";
    q("#h-stale").textContent = kind === "no-event"
      ? "No current event"
      : "No usable reviewed package";
  }

  function clearPrerequisite() {
    q("#handoff-workspace").removeAttribute("data-prerequisite");
    q("#handoff-prerequisite").hidden = true;
    q("#handoff-state").hidden = false;
    q("#handoff-membership").hidden = false;
  }

  function focusAfterStateTransition(status, previous) {
    let target = null;
    if (model.pendingFocus === "status") {
      if (status === "building") target = q("#handoff-state-heading");
      else if (status === "failed") target = q("#handoff-state-heading");
      else if (status === "complete") target = q("#handoff-primary-action");
    } else if (previous === "building" && status === "failed") {
      target = q("#handoff-state-heading");
    } else if (previous === "building" && status === "complete") {
      target = q("#handoff-primary-action");
    }
    if (!target) return;
    model.pendingFocus = "";
    requestAnimationFrame(() => target.focus({ preventScroll: true }));
  }

  function renderState() {
    const state = model.state;
    const banner = q("#handoff-state");
    if (!state || !banner) return;
    const status = effectiveState();
    banner.dataset.state = status;
    const job = state.job || {};
    const detail = escapeHtml(job.detail || "");
    const incomplete = state.counts.undecided
      ? `${plural(state.counts.undecided, "clip")} remain undecided and are excluded.`
      : "Review is complete.";
    const ready = `
      <strong id="handoff-state-heading" tabindex="-1">Ready to inspect</strong>
      <span>Opening Handoff performed no build, copy, export, or repair. ${incomplete}</span>`;
    if (status === "building") {
      banner.innerHTML = `<strong id="handoff-state-heading" tabindex="-1">${model.target === "portable"
        ? "Copying and verifying media" : "Building source references"}</strong>
        <span>${detail || "Package work is active."}</span>
        <button type="button" data-handoff-action="activity">View Activity</button>`;
    } else if (status === "failed") {
      banner.innerHTML = `<strong id="handoff-state-heading" tabindex="-1">Package needs attention</strong>
        <span>${detail || "A required source is not available locally."}
        The previous usable package and all Review work remain preserved.</span>
        <button type="button" data-handoff-action="activity">View Activity</button>`;
    } else if (status === "stale") {
      banner.innerHTML = `<strong id="handoff-state-heading" tabindex="-1">Existing package is out of date</strong>
        <span>Saved Review work changed after the last build. The existing package remains usable until its replacement is complete.</span>`;
    } else if (status === "complete") {
      banner.innerHTML = `<strong id="handoff-state-heading" tabindex="-1">Editor package complete</strong>
        <span>${state.manifest?.mode === "portable"
          ? `${uniqueSourceText("verified original copy")} for ${plural(mediaEntryCount(), "media clip entry", "media clip entries")}`
          : `${plural(mediaEntryCount(), "source-reference clip entry", "source-reference clip entries")} over ${uniqueSourceText("unique original")}`}
          and ${decisionCount()} decision records are available locally.</span>`;
    } else if (status === "incomplete") {
      banner.innerHTML = ready.replace("Ready to inspect", "Reviewed package available")
        + `<button type="button" data-handoff-action="open-review">Open Review</button>`;
    } else {
      banner.innerHTML = ready;
    }
    bindStateActions();
  }

  function itemCount(id) {
    const state = model.state;
    if (!state) return "—";
    if (!itemIncluded(id)) return "Omitted";
    if (id === "media") {
      return `${mediaEntryCount()} entries · ${uniqueSourceCount() ?? "—"} sources`;
    }
    if (id === "highlights") return state.counts.highlight;
    if (id === "matches") return plural(state.match_groups.length, "group");
    if (id === "tags") return plural(Object.keys(state.confirmed_tags).length, "group");
    if (id === "csv" || id === "json") return `${decisionCount()} rows`;
    return "1 file";
  }

  function renderPackageList() {
    const list = q("#handoff-package-list");
    list.innerHTML = ITEMS.map(([id, icon, title, description]) => `
      <button class="handoff2-package-item" type="button" role="option"
        data-handoff-item="${id}" aria-selected="${model.selectedItem === id}"
        data-included="${itemIncluded(id)}">
        <span class="handoff2-item-icon" aria-hidden="true">${icon}</span>
        <span><strong>${title}</strong><small>${itemIncluded(id)
          ? description : "Omitted from this package"}</small></span>
        <span class="handoff2-item-count">${escapeHtml(itemCount(id))}</span>
      </button>`).join("");
    qa(".handoff2-package-item", list).forEach(button => {
      button.addEventListener("click", () => {
        model.selectedItem = button.dataset.handoffItem;
        persistDraft();
        renderPackageList();
        renderItemPreview();
        q(`.handoff2-package-item[data-handoff-item="${model.selectedItem}"]`)?.focus();
      });
    });
  }

  function mediaPreview(title, description, clips) {
    return `<h4>${escapeHtml(title)}</h4><p>${escapeHtml(description)}</p>
      <div class="handoff2-preview-grid">${clips.map(clip => `
        <article class="handoff2-preview-clip">
          <img src="${escapeHtml(thumbUrl(clip.proxy))}"
            data-clip-label="${escapeHtml(clip.label)}" alt="">
          <button type="button" data-handoff-preview="${escapeHtml(clip.label)}">
            ${escapeHtml(clip.label)} · ${escapeHtml(clip.decision)}
          </button>
        </article>`).join("")}</div>`;
  }

  function renderItemPreview() {
    const preview = q("#handoff-item-preview");
    const state = model.state;
    if (!preview || !state) return;
    const id = model.selectedItem;
    if (!itemIncluded(id)) {
      preview.innerHTML = `<h4>Organization omitted</h4>
        <p>This view is omitted. Its clips remain in Media and every saved decision remains in both maps.</p>
        <div class="handoff2-consequence"><strong>No editorial change</strong>
        Omitting organization never changes Keep, Highlight, Reject, rationale, trim, correction, or sources.</div>`;
      return;
    }
    if (id === "media") {
      preview.innerHTML = mediaPreview(
        "Media",
        `${plural(mediaEntryCount(), "clip entry", "clip entries")} ${model.target === "local"
          ? "points to" : "is served by"} ${uniqueSourceText("unique original")}. ` +
          "Space previews the selected representative clip.",
        state.preview,
      );
    } else if (id === "highlights") {
      preview.innerHTML = mediaPreview(
        "Highlights",
        `${state.counts.highlight} operator-marked Highlights. This is organization, not a rendered reel or timeline.`,
        state.preview.filter(clip => clip.decision === "Highlight"),
      );
    } else if (id === "matches") {
      const groups = state.match_groups.map(match => match === 0 ? "Between matches" : `Match ${String(match).padStart(2, "0")}`);
      preview.innerHTML = `<h4>By match</h4>
        <p>Saved operator match boundaries organize included media. Between-match footage remains explicit.</p>
        <div class="handoff2-tree">
          <div><strong>Groups</strong><span>${escapeHtml(groups.join(", ") || "No saved match groups")}</span></div>
          <div><strong>Source of truth</strong><span>Operator match marks in capture order</span></div>
        </div>`;
    } else if (id === "tags") {
      const tags = Object.entries(state.confirmed_tags);
      preview.innerHTML = `<h4>Confirmed tags</h4>
        <p>${plural(tags.length, "operator-confirmed group")}. Detector-only hints are excluded and are not editor truth.</p>
        <div class="handoff2-tree">${tags.length ? tags.map(([tag, count]) =>
          `<div><strong>${escapeHtml(tag)}</strong><span>${plural(count, "media reference")}</span></div>`
        ).join("") : `<div><strong>No confirmed tags</strong>
          <span>Media and decision maps remain complete; detector-only tags stay excluded.</span></div>`}</div>`;
    } else if (id === "csv") {
      preview.innerHTML = `<h4>${escapeHtml(model.event)}-clip-map-v${INTERCHANGE_VERSION}.csv</h4>
        <p>${decisionCount()} reviewed rows in the existing 25-column interchange contract.</p>
        <dl class="handoff2-schema">
          <div><dt>identity</dt><dd>clip, file, event, date; athlete names stay blank unless operator-authored</dd></div>
          <div><dt>edit points</dt><dd>clip in, measured moment, clip out</dd></div>
          <div><dt>notes</dt><dd>decision, rationale, and operator-confirmed tags</dd></div>
        </dl>`;
    } else if (id === "json") {
      preview.innerHTML = `<h4>${escapeHtml(model.event)}-edit-plan-v${INTERCHANGE_VERSION}.json</h4>
        <p>The same ${decisionCount()} decisions as structured trim, correction, provenance, and editorial facts.</p>
        <dl class="handoff2-schema">
          <div><dt>decision</dt><dd>Keep, Highlight, or Reject plus operator rationale</dd></div>
          <div><dt>timing</dt><dd>saved trim, measured window, anchor, and play end</dd></div>
          <div><dt>treatment</dt><dd>correction, role, confirmed tags, and teams</dd></div>
        </dl>`;
    } else {
      preview.innerHTML = `<h4>README.txt</h4>
        <p>The package explains what it can and cannot do before another person imports it.</p>
        <div class="handoff2-tree">
          <div><strong>Mode</strong><span>${model.target === "local"
            ? "Same-Mac source references" : "Portable verified original-media copy"}</span></div>
          <div><strong>Import</strong><span>Editor-agnostic folders and maps; no timeline or editor project</span></div>
          <div><strong>Sources</strong><span>Originals remain unchanged</span></div>
          <div><strong>Delivery</strong><span>Local only; nothing is uploaded, sent, opened, or received automatically</span></div>
        </div>`;
    }
    // Library and Review replace an unresolvable thumbnail with a styled
    // `asset missing — LABEL` placeholder (pipeline/app.html:7106, :2454). That
    // treatment did not survive the v1 -> handoff-v2 extraction, so a thumbnail
    // the operator cleared, moved, or never finished writing painted the
    // browser's own broken-image glyph here instead. Assigned after the
    // innerHTML rather than as an `onerror=` attribute: serve.py's CSP blocks
    // inline event handlers by design (_inline_script_csp). Re-wired on every
    // render because each one replaces the whole subtree.
    qa("img[data-clip-label]", preview).forEach(img => {
      img.onerror = function () {
        const text = `asset missing — ${this.dataset.clipLabel || "clip"}`;
        this.replaceWith(Object.assign(document.createElement("div"),
          { className: "brokenph", textContent: text, title: text }));
      };
    });
    qa("[data-handoff-preview]", preview).forEach(button => {
      button.addEventListener("click", () => openPreview(button.dataset.handoffPreview, button));
    });
  }

  function renderTargets() {
    const locked = Boolean(activeJobMode());
    qa(".handoff2-target-choice").forEach(choice => {
      choice.setAttribute("aria-current", String(choice.dataset.handoffTarget === model.target));
      choice.disabled = locked;
      choice.setAttribute("aria-disabled", String(locked));
      choice.title = locked
        ? "The active package keeps its recorded target until the job finishes."
        : "";
      choice.onclick = () => {
        if (locked) return;
        model.target = choice.dataset.handoffTarget;
        persistDraft();
        invalidatePlan();
        renderAll();
        void preparePlan();
        q(`.handoff2-target-choice[data-handoff-target="${model.target}"]`)?.focus();
      };
    });
    q("#handoff-target-note").textContent = TARGETS[model.target].note;
  }

  function actionLabel() {
    const state = model.state;
    if (!state) return "Checking package";
    const status = effectiveState();
    if (status === "building") {
      const done = state.job?.done_n || 0;
      const total = model.target === "portable"
        ? uniqueSourceCount() ?? state.job?.total_n ?? 0
        : mediaEntryCount();
      return `${model.target === "portable" ? "Copying" : "Building"} ${done} of ${total}`;
    }
    if (status === "failed") {
      const label = String(state.job?.detail || "").match(/[A-Za-z0-9_-]+\.MP4/i)?.[0];
      return `Retry from ${label ? label.replace(/\.MP4$/i, "") : "failed file"}`;
    }
    if (status === "complete") return "Reveal package in Finder";
    if (model.target === "portable" && !model.portableDestination) {
      return "Choose portable destination";
    }
    if (!model.plan) return "Checking exact package";
    if (status === "stale") {
      return model.target === "local"
        ? "Build updated reference package"
        : `Copy updated ${uniqueSourceCount() ?? "checked"}-file package`;
    }
    return model.target === "local"
      ? `Build ${mediaEntryCount()}-reference package`
      : `Copy ${uniqueSourceCount() ?? "checked"} unique media ${uniqueSourceCount() === 1 ? "file" : "files"} + handoff data`;
  }

  function renderUtility() {
    const state = model.state;
    if (!state) return;
    const status = effectiveState();
    const target = TARGETS[model.target];
    q("#handoff-mode-label").textContent = target.mode;
    q("#handoff-utility-title").textContent = status === "complete"
      ? "Completed package"
      : "Package settings";
    const packageInput = q("#handoff-package-name");
    if (document.activeElement !== packageInput) packageInput.value = model.packageName;
    const immutableDestination = ["building", "failed", "complete"].includes(status)
      ? jobManifest()?.destination_parent
        || state.manifest?.destination_parent
        || ""
      : "";
    const destinationLabel = immutableDestination || currentDestination()
      || (model.target === "portable" ? "No portable destination selected" : "No finished-work folder configured");
    const destinationElement = q("#handoff-destination");
    destinationElement.textContent = destinationLabel;
    destinationElement.title = destinationLabel;
    const recordedFinalPath = status === "complete"
      ? state.package_root || state.manifest?.final_path || ""
      : "";
    const destinationNote = q("#handoff-destination-note");
    destinationNote.textContent = recordedFinalPath
      ? `Final package: ${recordedFinalPath}`
      : model.target === "portable"
      ? model.plan
        ? `${formatBytes(model.plan.required_copy_bytes)} required · ${formatBytes(model.plan.available_bytes)} available · Final: ${model.plan.final_path}`
        : `${formatBytes(state.source_bytes)} required; every included source is checked and verified.`
      : model.plan
        ? `Final package: ${model.plan.final_path}`
        : "References and maps stay in the selected finished-work folder.";
    destinationNote.title = recordedFinalPath || model.plan?.final_path || "";
    const choose = q('[data-handoff-action="choose-destination"]');
    choose.textContent = model.target === "portable" && !model.portableDestination
      ? "Choose folder" : "Change folder";

    const consequence = model.target === "local"
      ? "Creates lightweight references plus CSV, JSON, organization, and README. The recorded source folders remain mounted. Media is not copied."
      : `Copies ${uniqueSourceText("unique original")} once for ${plural(mediaEntryCount(), "media clip entry", "media clip entries")} ` +
        "to a local folder or attached drive, verifies each file, then writes the maps and organization beside Media.";
    q("#handoff-consequence").innerHTML =
      `<strong>What this action does</strong>${escapeHtml(consequence)}
       <br>Nothing uploads or sends automatically.`;

    const generation = q("#handoff-generation-state");
    if (status === "building") {
      generation.innerHTML = `<strong>Durable work in progress</strong>
        Closing the window does not erase the job or completed verified work.`;
    } else if (status === "failed") {
      generation.innerHTML = `<strong>Safe to retry</strong>
        Completed work and the previous usable package are preserved.`;
    } else if (status === "complete") {
      generation.innerHTML = `<strong>Recorded local package</strong>
        The package exists locally. This does not mean another editor received or opened it.`;
    } else if (status === "stale") {
      generation.innerHTML = `<strong>Existing package preserved</strong>
        The existing package remains usable until an updated build completes.`;
    } else {
      generation.innerHTML = `<strong>No work has started</strong>
        Inspecting or changing settings does not build, copy, export, repair, upload, send, or launch an editor.`;
    }
    generation.classList.add("handoff2-generation-state");

    qa("[data-handoff-option]").forEach(input => {
      input.checked = model.options[input.dataset.handoffOption];
      input.onchange = () => {
        model.options[input.dataset.handoffOption] = input.checked;
        persistDraft();
        renderAll();
        schedulePlan();
      };
    });
    packageInput.oninput = () => {
      model.packageName = packageInput.value;
      persistDraft();
      schedulePlan(250);
    };
    choose.onclick = chooseDestination;
    const primary = q("#handoff-primary-action");
    primary.textContent = actionLabel();
    primary.disabled = status === "building" || !mediaCount()
      || (Boolean(currentDestination()) && status !== "complete" && !model.plan);
    primary.onclick = primaryAction;
  }

  function renderPackageHeader() {
    const target = TARGETS[model.target];
    const state = model.state;
    q("#handoff-package-title").textContent = target.title;
    q("#handoff-package-description").textContent = target.description;
    q("#handoff-package-summary").innerHTML = model.target === "local"
      ? `<strong>${plural(mediaEntryCount(), "clip reference")}</strong>
         <span>${uniqueSourceText("unique original")} · negligible new media storage</span>`
      : `<strong>${uniqueSourceText()}</strong>
         <span>${plural(mediaEntryCount(), "clip entry", "clip entries")} · ${formatBytes(state.source_bytes)} · verified copy</span>`;
  }

  function renderAll() {
    const prerequisite = prerequisiteKind();
    if (prerequisite) {
      renderPrerequisite(prerequisite);
      return;
    }
    clearPrerequisite();
    const previousStatus = model.renderedStatus;
    renderTargets();
    renderState();
    renderMembership();
    renderPackageHeader();
    renderPackageList();
    renderItemPreview();
    renderUtility();
    const stale = q("#h-stale");
    const instruction = q("#handoff-task-instruction");
    const modePill = q("#handoff-mode-pill");
    const status = effectiveState();
    if (instruction) instruction.textContent = status === "complete"
      ? "Package ready. Reveal it in Finder or inspect the recorded contents below."
      : "Choose where editing continues, inspect the exact package, then build it locally.";
    if (modePill) modePill.textContent = model.target === "local"
      ? "Same-Mac references"
      : "Portable media copy";
    if (stale) stale.textContent = status === "complete"
      ? completedAt()
      : status === "building"
        ? "Package work in Activity"
        : "Opening this screen starts no work";
    model.renderedStatus = status;
    focusAfterStateTransition(status, previousStatus);
    if (model.restoreFocusOnRender) {
      model.restoreFocusOnRender = false;
      requestAnimationFrame(restoreUsefulFocus);
    }
  }

  async function render() {
    const event = currentEvent();
    if (!event) {
      model.event = "";
      model.state = null;
      model.renderedStatus = "";
      invalidatePlan();
      setProblem("");
      renderAll();
      return;
    }
    const sequence = ++model.sequence;
    try {
      const response = await fetch(`/api/handoff/state?event=${encodeURIComponent(event)}`);
      const state = await response.json();
      if (!response.ok) throw new Error(state.error || "Handoff state is unavailable");
      if (sequence !== model.sequence || event !== currentEvent()) return;
      const changedEvent = model.event !== event;
      model.event = event;
      model.state = state;
      model.localDestination = model.localDestination || state.configured_destination || "";
      if (changedEvent) {
        const restored = restoreDraft(event);
        if (!restored) {
          model.target = "local";
          model.packageName = `${event} — editor handoff`;
          model.selectedItem = "media";
          model.portableDestination = "";
          model.options = { highlights: true, matches: true, tags: true };
        }
        model.localDestination = model.localDestination
          || state.configured_destination || "";
        model.renderedStatus = "";
        invalidatePlan();
      } else if (!model.packageName) {
        model.packageName = `${event} — editor handoff`;
      }
      const immutableMode = activeJobMode();
      if (immutableMode) {
        model.target = immutableMode;
      }
      if (
        state.state === "complete"
        && state.manifest?.mode === "portable"
        && model.portableDestination
      ) {
        // A portable destination is a one-package choice. Keep the completed
        // manifest available for Reveal, but never seed the next package with
        // the prior folder or attached drive.
        model.portableDestination = "";
      }
      persistDraft();
      setProblem("");
      renderAll();
      await preparePlan();
    } catch (error) {
      setProblem(`Could not inspect the Handoff package. ${error.message}. No work was started.`);
    }
  }

  async function chooseDestination() {
    const invoker = document.activeElement;
    setProblem("");
    try {
      const dialog = window.__TAURI__?.dialog;
      if (!dialog?.open) {
        throw new Error("the native folder picker is unavailable in this browser");
      }
      const path = await dialog.open({ multiple: false, directory: true });
      if (typeof path !== "string" || !path) {
        invoker?.focus({ preventScroll: true });
        return;
      }
      if (model.target === "portable") model.portableDestination = path;
      else model.localDestination = path;
      persistDraft();
      invalidatePlan();
      renderUtility();
      await preparePlan();
    } catch (error) {
      setProblem(`${error.message}. Open the packaged desktop app to choose a local folder.`);
    } finally {
      invoker?.focus({ preventScroll: true });
    }
  }

  async function revealPackage() {
    try {
      const manifest = model.state?.manifest || {};
      const response = await fetch("/api/reveal", {
        method: "POST",
        body: JSON.stringify({
          event: model.event,
          handoff_package: true,
          package_id: manifest.package_id,
          mode: manifest.mode,
          manifest_digest: manifest.manifest_digest,
        }),
      });
      const result = await response.json();
      if (!response.ok || result.ok === false) {
        throw new Error(result.error || "the recorded package is unavailable");
      }
      setProblem("");
    } catch (error) {
      setProblem(`Could not reveal the package. ${error.message}. Existing work is unchanged.`);
    }
  }

  async function primaryAction() {
    const state = model.state;
    if (!state) return;
    if (effectiveState() === "complete") {
      await revealPackage();
      return;
    }
    if (effectiveState() === "failed" && state.job?.id) {
      try {
        const response = await fetch(`/api/jobs/${state.job.id}/retry`, {
          method: "POST",
        });
        const result = await response.json();
        if (!response.ok || result.preconditions) {
          throw new Error(
            (result.preconditions || [result.error || "retry was refused"]).join("; "),
          );
        }
        setProblem("");
        invalidatePlan();
        model.pendingFocus = "status";
        await render();
      } catch (error) {
        setProblem(
          `Could not resume the package. ${error.message}. ` +
          "Verified staging, the prior job record, and any completed package remain unchanged.",
        );
      }
      return;
    }
    if (model.target === "portable" && !model.portableDestination) {
      await chooseDestination();
      return;
    }
    if (!model.plan) {
      await preparePlan();
      return;
    }
    const destination = currentDestination();
    if (!destination) {
      await chooseDestination();
      return;
    }
    const args = {
      event: model.event,
      mode: model.target,
      destination,
      package_name: model.packageName.trim() || `${model.event} — editor handoff`,
      include_highlights: model.options.highlights,
      include_matches: model.options.matches,
      include_tags: model.options.tags,
      package_id: model.plan.package_id,
      expected_manifest_digest: model.plan.manifest_digest,
    };
    const result = await launchJob("handoff_package", args, "handoff");
    if (result) {
      invalidatePlan();
      model.pendingFocus = "status";
      await render();
    }
  }

  function bindStateActions() {
    q('[data-handoff-action="activity"]')?.addEventListener("click", () => setRail(true));
    q('[data-handoff-action="reveal"]')?.addEventListener("click", revealPackage);
    q('[data-handoff-action="open-review"]', q("#handoff-state"))
      ?.addEventListener("click", openReview);
  }

  function openPreview(label = "", invoker = null) {
    if (!["media", "highlights"].includes(model.selectedItem)
        || !itemIncluded(model.selectedItem)) return;
    const candidates = model.selectedItem === "highlights"
      ? model.state?.preview.filter(item => item.decision === "Highlight") || []
      : model.state?.preview || [];
    const clip = candidates.find(item => item.label === label) || candidates[0];
    if (!clip) return;
    model.selectedClip = clip.label;
    model.previewInvoker = invoker || document.activeElement;
    q("#handoff-preview-title").textContent = `${clip.label} · ${clip.decision}`;
    q("#handoff-preview-video").src = proxyUrl(clip.proxy);
    q("#handoff-preview-facts").textContent =
      "Source preview only. Keep, Highlight, Reject, rationale, trim, and correction remain Review actions.";
    q("#handoff-preview").showModal();
    q('[data-handoff-action="close-preview"]').focus();
  }

  function closePreview() {
    const dialog = q("#handoff-preview");
    if (!dialog.open) return;
    q("#handoff-preview-video").pause();
    dialog.close();
    model.previewInvoker?.focus();
  }

  function openKeys() {
    const dialog = q("#handoff-keys");
    if (dialog.open) return;
    model.keysInvoker = document.activeElement;
    dialog.showModal();
    q('[data-handoff-action="close-keys"]').focus();
  }

  function closeKeys() {
    const dialog = q("#handoff-keys");
    if (!dialog.open) return;
    dialog.close();
    model.keysInvoker?.focus();
  }

  function editable(target) {
    return Boolean(target?.closest?.("input, textarea, select, [contenteditable='true']"));
  }

  function moveTarget(delta) {
    if (activeJobMode()) return;
    const choices = qa(".handoff2-target-choice");
    const current = Math.max(0, choices.findIndex(choice =>
      choice.dataset.handoffTarget === model.target));
    const next = choices[(current + delta + choices.length) % choices.length];
    next.click();
  }

  function moveItem(delta) {
    const items = qa(".handoff2-package-item");
    const focused = document.activeElement?.dataset?.handoffItem;
    const current = Math.max(0, items.findIndex(item =>
      item.dataset.handoffItem === (focused || model.selectedItem)));
    const next = items[(current + delta + items.length) % items.length];
    next.click();
  }

  document.addEventListener("keydown", event => {
    if (!q("#handoff")?.classList.contains("on")) return;
    const keys = q("#handoff-keys");
    const preview = q("#handoff-preview");
    if (event.key === "Escape") {
      if (preview.open) closePreview();
      else if (keys.open) closeKeys();
      else return;
      event.preventDefault();
      return;
    }
    if (editable(event.target)) return;
    if (event.key === "?") {
      event.preventDefault();
      openKeys();
      return;
    }
    if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
      event.preventDefault();
      q("#handoff-primary-action")?.click();
      return;
    }
    const targetChoice = event.target.closest?.(".handoff2-target-choice");
    if (targetChoice && ["ArrowUp", "ArrowDown"].includes(event.key)) {
      event.preventDefault();
      moveTarget(event.key === "ArrowDown" ? 1 : -1);
      return;
    }
    const packageItem = event.target.closest?.(".handoff2-package-item");
    if (packageItem && ["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"].includes(event.key)) {
      event.preventDefault();
      moveItem(["ArrowDown", "ArrowRight"].includes(event.key) ? 1 : -1);
      return;
    }
    if (packageItem && event.key === " "
        && ["media", "highlights"].includes(model.selectedItem)) {
      event.preventDefault();
      openPreview("", packageItem);
    }
  });

  document.addEventListener("click", event => {
    const destination = event.target.closest?.("nav.shell-nav button[data-v]");
    if (!destination) return;
    const handoffIsCurrent = q("#handoff")?.classList.contains("on");
    if (handoffIsCurrent && destination.dataset.v !== "handoff") {
      model.returnFocus = focusToken(document.activeElement)
        || `item:${model.selectedItem}`;
      persistDraft();
      return;
    }
    if (!handoffIsCurrent && destination.dataset.v === "handoff") {
      model.restoreFocusOnRender = true;
      requestAnimationFrame(() => requestAnimationFrame(restoreUsefulFocus));
    }
  }, true);

  document.addEventListener("DOMContentLoaded", () => {
    q('[data-handoff-action="close-keys"]')?.addEventListener("click", closeKeys);
    q('[data-handoff-action="close-preview"]')?.addEventListener("click", closePreview);
  });

  window.filmRoomHandoff = { render, openKeys };
})();
