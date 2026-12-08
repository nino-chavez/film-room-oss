(() => {
  "use strict";

  const EVENTS = {
    jpo: {
      name: "Jalapeño Open 2026",
      count: 138,
      date: "2026-07-18",
      folder: "jpo",
      orientation: "portrait",
    },
    event03: {
      name: "Event Three 2025",
      count: 234,
      date: "2025-07-12",
      folder: "bell-pepper-2026",
      orientation: "landscape",
    },
    mens: {
      name: "Men's Grass Tournament",
      count: 113,
      date: "2026-06-07",
      folder: "bell-pepper-2026",
      orientation: "portrait",
    },
    sample: {
      name: "Cutting Board Sample",
      count: 1,
      date: "undated",
      folder: "jpo",
      orientation: "portrait",
    },
  };

  const JPO_ASSETS = [
    "C2351", "C2354", "C2340", "C2426", "C2397", "C2383",
    "C2382", "C2369", "C2341", "C2427", "C2355", "C2425",
    "C2343", "C2262", "C2274", "C2316", "C2399",
  ];

  const GRASS_ASSETS = [
    "C1891", "C1846", "C1852", "C1932", "C1926", "C1927",
    "C1853", "C1884", "C1892", "C1845", "C1879", "C1925",
    "C1918", "C1924", "C1878", "C1850", "C1893", "C1854",
    "C1840", "C1920",
  ];

  const TAG_SETS = [
    ["rally"],
    ["ace serve", "celebration"],
    ["bounce kill", "rally"],
    ["camera issue"],
    ["rally", "celebration"],
    [],
  ];

  const RATIONALES = [
    "Strong finish with the full play visible.",
    "Clean contact and a readable reaction.",
    "Long rally with a useful ending.",
    "Keep for event coverage and transition context.",
    "",
    "Camera movement settles before the point.",
  ];

  function jpoDecisions() {
    const seed = [
      "keep", "keep", "keep", "highlight", "keep", "reject",
      "keep", "highlight", "keep", "keep", "highlight", "keep",
      "reject", "keep", "highlight", "highlight", "highlight",
    ];
    const counts = seed.reduce((all, decision) => {
      all[decision] += 1;
      return all;
    }, { keep: 0, highlight: 0, reject: 0 });
    return [
      ...seed,
      ...Array(104 - counts.keep).fill("keep"),
      ...Array(12 - counts.highlight).fill("highlight"),
      ...Array(22 - counts.reject).fill("reject"),
    ];
  }

  function buildEventClips(eventId) {
    const event = EVENTS[eventId];
    const assets = eventId === "jpo" || eventId === "sample"
      ? JPO_ASSETS
      : GRASS_ASSETS;
    const decisions = eventId === "jpo"
      ? jpoDecisions()
      : eventId === "event03"
        ? Array(event.count).fill("undecided")
        : eventId === "mens"
          ? [
              ...Array(46).fill("highlight"),
              ...Array(67).fill("reject"),
            ]
          : ["keep"];

    return Array.from({ length: event.count }, (_, index) => {
      const asset = assets[index % assets.length];
      const cycle = Math.floor(index / assets.length);
      const label = cycle === 0
        ? asset
        : `${asset}-${String(cycle + 1).padStart(2, "0")}`;
      const missing = eventId !== "jpo" && eventId !== "sample" &&
        (index === 0 || index % 29 === 0);
      const tags = TAG_SETS[(index + (eventId === "mens" ? 2 : 0)) % TAG_SETS.length];
      return {
        id: `${eventId}-${String(index + 1).padStart(3, "0")}`,
        eventId,
        eventName: event.name,
        label,
        asset,
        decision: decisions[index],
        duration: `00:${String(6 + (index * 7) % 17).padStart(2, "0")}`,
        date: event.date,
        tags,
        rationale: RATIONALES[index % RATIONALES.length],
        block: index % 2 === 0 ? "morning" : "afternoon",
        lens: index % 3 === 0 ? "24 mm" : "28 mm",
        orientation: index % 7 === 0
          ? (event.orientation === "portrait" ? "landscape" : "portrait")
          : event.orientation,
        missing,
        thumb: missing
          ? ""
          : `../../data/thumbs/${event.folder}/${asset}.jpg`,
        proxy: missing
          ? ""
          : `../../data/proxies/${event.folder}/${asset}.mp4`,
      };
    });
  }

  const CATALOG = [
    ...buildEventClips("jpo"),
    ...buildEventClips("event03"),
    ...buildEventClips("mens"),
    ...buildEventClips("sample"),
  ];

  const DEFAULT_SAVED_SEARCHES = [
    {
      id: "jpo-highlights",
      name: "Jalapeño highlights",
      event: "jpo",
      query: "",
      filters: {
        decision: "highlight",
        tag: "",
        date: "",
        media: "",
        block: "",
        lens: "",
      },
    },
    {
      id: "kept-rallies",
      name: "Rallies I kept",
      event: "",
      query: "",
      filters: {
        decision: "keep",
        tag: "rally",
        date: "",
        media: "",
        block: "",
        lens: "",
      },
    },
  ];

  const dom = {
    catalogCount: document.querySelector("#catalog-count"),
    search: document.querySelector("#library-search"),
    clearSearch: document.querySelector("#clear-search"),
    sourceGroups: document.querySelector("#source-groups"),
    resultsEyebrow: document.querySelector("#results-eyebrow"),
    resultsTitle: document.querySelector("#results-title"),
    resultsCount: document.querySelector("#results-count"),
    filterBar: document.querySelector("#filter-bar"),
    activeFilters: document.querySelector("#active-filters"),
    clipGrid: document.querySelector("#clip-grid"),
    resultsEmpty: document.querySelector("#results-empty"),
    decision: document.querySelector("#decision-filter"),
    tag: document.querySelector("#tag-filter"),
    date: document.querySelector("#date-filter"),
    media: document.querySelector("#media-filter"),
    block: document.querySelector("#block-filter"),
    lens: document.querySelector("#lens-filter"),
    moreFilters: document.querySelector("#more-filters"),
    saveSearch: document.querySelector("#save-search"),
    inspectPanel: document.querySelector("#inspect-panel"),
    inspectTitle: document.querySelector("#inspect-title"),
    availability: document.querySelector("#availability"),
    previewFrame: document.querySelector("#preview-frame"),
    previewVideo: document.querySelector("#preview-video"),
    missingPreview: document.querySelector("#missing-preview"),
    previewToggle: document.querySelector("#preview-toggle"),
    clipFacts: document.querySelector("#clip-facts"),
    clipRationale: document.querySelector("#clip-rationale"),
    openReview: document.querySelector("#open-review"),
    openConsequence: document.querySelector("#open-consequence"),
    status: document.querySelector("#status-message"),
    scenario: document.querySelector("#scenario-select"),
    keysDialog: document.querySelector("#keys-dialog"),
    openKeys: document.querySelector("#open-keys"),
    closeKeys: document.querySelector("#close-keys"),
    saveDialog: document.querySelector("#save-dialog"),
    saveForm: document.querySelector("#save-form"),
    closeSave: document.querySelector("#close-save"),
    cancelSave: document.querySelector("#cancel-save"),
    saveName: document.querySelector("#save-name"),
    savedQueryPreview: document.querySelector("#saved-query-preview"),
  };

  const params = new URLSearchParams(window.location.search);
  const requestedScenario = params.get("state");
  const model = {
    scenario: ["ready", "missing", "no-results", "empty"].includes(requestedScenario)
      ? requestedScenario
      : "ready",
    scopeType: "all",
    scopeValue: "",
    event: "",
    query: "",
    filters: {
      decision: "",
      tag: "",
      date: "",
      media: "",
      block: "",
      lens: "",
    },
    savedSearches: structuredClone(DEFAULT_SAVED_SEARCHES),
    selectedId: "jpo-001",
    loaded: 48,
    keyInvoker: null,
    saveInvoker: null,
  };

  function escapeHtml(value) {
    return String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }

  function titleCase(value) {
    if (!value) return "Undecided";
    return value.charAt(0).toUpperCase() + value.slice(1);
  }

  function selectedClip() {
    return CATALOG.find((clip) => clip.id === model.selectedId) || null;
  }

  function currentSavedSearch() {
    return model.scopeType === "saved"
      ? model.savedSearches.find((search) => search.id === model.scopeValue)
      : null;
  }

  function hasQuery() {
    return Boolean(
      model.event ||
      model.query ||
      Object.values(model.filters).some(Boolean),
    );
  }

  function syncControlsFromModel() {
    dom.search.value = model.query;
    dom.decision.value = model.filters.decision;
    dom.tag.value = model.filters.tag;
    dom.date.value = model.filters.date;
    dom.media.value = model.filters.media;
    dom.block.value = model.filters.block;
    dom.lens.value = model.filters.lens;
    dom.clearSearch.hidden = !model.query;
    dom.saveSearch.disabled = !hasQuery();
  }

  function clearFilters({ clearScope = false, focusSearch = false } = {}) {
    model.query = "";
    Object.keys(model.filters).forEach((key) => {
      model.filters[key] = "";
    });
    if (clearScope) {
      model.scopeType = "all";
      model.scopeValue = "";
      model.event = "";
    } else if (model.scopeType === "saved") {
      model.scopeType = model.event ? "event" : "all";
      model.scopeValue = model.event;
    }
    if (model.scenario === "no-results") {
      model.scenario = "ready";
      dom.scenario.value = "ready";
      updateUrl();
    }
    model.loaded = 48;
    render();
    if (focusSearch) dom.search.focus();
  }

  function chooseScope(type, value = "") {
    if (type === "all") {
      clearFilters({ clearScope: true });
      setStatus("Showing all events. Search or choose a facet to narrow the Library.");
      return;
    }
    if (type === "event") {
      model.scopeType = "event";
      model.scopeValue = value;
      model.event = value;
      model.loaded = 48;
      render();
      setStatus(`${EVENTS[value].name} selected as a read-only Library scope.`);
      return;
    }
    const saved = model.savedSearches.find((search) => search.id === value);
    if (!saved) return;
    model.scopeType = "saved";
    model.scopeValue = saved.id;
    model.event = saved.event;
    model.query = saved.query;
    model.filters = { ...saved.filters };
    model.loaded = 48;
    render();
    setStatus(`Saved search “${saved.name}” applied. No clips or decisions changed.`);
  }

  function filteredClips() {
    if (model.scenario === "empty") return [];
    const query = model.query.trim().toLowerCase();
    return CATALOG.filter((clip) => {
      const searchable = [
        clip.label,
        clip.eventName,
        clip.rationale,
        ...clip.tags,
      ].join(" ").toLowerCase();
      return (!model.event || clip.eventId === model.event) &&
        (!query || searchable.includes(query)) &&
        (!model.filters.decision || clip.decision === model.filters.decision) &&
        (!model.filters.tag || clip.tags.includes(model.filters.tag)) &&
        (!model.filters.date || clip.date === model.filters.date) &&
        (!model.filters.media ||
          (model.filters.media === "missing" ? clip.missing : !clip.missing)) &&
        (!model.filters.block || clip.block === model.filters.block) &&
        (!model.filters.lens || clip.lens === model.filters.lens);
    });
  }

  function sourceButton({ type, value = "", name, count, selected, saved = false }) {
    return `
      <button class="source-button" type="button"
        data-source-type="${escapeHtml(type)}"
        data-source-value="${escapeHtml(value)}"
        aria-current="${selected ? "true" : "false"}">
        ${saved ? '<span class="saved-icon" aria-hidden="true">◇</span>' : ""}
        <span class="source-name">${escapeHtml(name)}</span>
        <span class="source-count">${escapeHtml(count)}</span>
      </button>`;
  }

  function renderSources() {
    const allSelected = model.scopeType === "all";
    const events = Object.entries(EVENTS).map(([id, event]) => sourceButton({
      type: "event",
      value: id,
      name: event.name,
      count: event.count,
      selected: model.scopeType === "event" && model.scopeValue === id,
    })).join("");
    const saved = model.savedSearches.map((search) => sourceButton({
      type: "saved",
      value: search.id,
      name: search.name,
      count: "saved",
      selected: model.scopeType === "saved" && model.scopeValue === search.id,
      saved: true,
    })).join("");
    dom.sourceGroups.innerHTML = `
      <section class="source-group">
        <h3>Library</h3>
        ${sourceButton({
          type: "all",
          name: "All clips",
          count: model.scenario === "empty" ? 0 : CATALOG.length,
          selected: allSelected,
        })}
      </section>
      <section class="source-group">
        <h3>Events</h3>
        ${model.scenario === "empty" ? "" : events}
      </section>
      <section class="source-group">
        <h3>Saved searches</h3>
        ${saved || '<span class="source-empty">No saved searches yet</span>'}
      </section>`;

    dom.sourceGroups.querySelectorAll("[data-source-type]").forEach((button) => {
      button.addEventListener("click", () => {
        chooseScope(button.dataset.sourceType, button.dataset.sourceValue);
      });
    });
  }

  const FILTER_LABELS = {
    query: "Search",
    decision: "Decision",
    tag: "Tag",
    date: "Date",
    media: "Media",
    block: "Capture",
    lens: "Lens",
  };

  function activeFilterValues() {
    const values = [];
    if (model.query) values.push(["query", model.query]);
    Object.entries(model.filters).forEach(([key, value]) => {
      if (value) values.push([key, value]);
    });
    return values;
  }

  function renderActiveFilters() {
    const filters = activeFilterValues();
    dom.activeFilters.classList.toggle("has-filters", filters.length > 0);
    dom.activeFilters.innerHTML = filters.length
      ? filters.map(([key, value]) => `
          <span class="filter-chip">
            ${escapeHtml(FILTER_LABELS[key])}: ${escapeHtml(titleCase(value))}
            <button type="button" data-clear-filter="${escapeHtml(key)}"
              aria-label="Remove ${escapeHtml(FILTER_LABELS[key])} filter">×</button>
          </span>`).join("") +
        '<button class="clear-all" id="clear-all" type="button">Clear filters</button>'
      : "";

    dom.activeFilters.querySelectorAll("[data-clear-filter]").forEach((button) => {
      button.addEventListener("click", () => {
        const key = button.dataset.clearFilter;
        if (key === "query") model.query = "";
        else model.filters[key] = "";
        model.scopeType = model.event ? "event" : "all";
        model.scopeValue = model.event;
        model.loaded = 48;
        render();
      });
    });
    document.querySelector("#clear-all")?.addEventListener("click", () => {
      clearFilters({ focusSearch: true });
    });
  }

  function cardMarkup(clip) {
    const tags = clip.tags.length ? clip.tags.join(" · ") : "No confirmed tags";
    const decision = titleCase(clip.decision);
    return `
      <button class="clip-card" type="button" role="option"
        data-clip-id="${escapeHtml(clip.id)}"
        aria-selected="${clip.id === model.selectedId ? "true" : "false"}"
        aria-label="${escapeHtml(`${clip.label}, ${clip.eventName}, ${decision}`)}">
        <span class="clip-poster">
          ${clip.missing
            ? `<span class="missing-card">Media unavailable<br>${escapeHtml(clip.label)}</span>`
            : `<img src="${escapeHtml(clip.thumb)}" alt="" loading="lazy">`}
          <span class="decision-mark ${escapeHtml(clip.decision)}"
            title="${escapeHtml(decision)}"></span>
          <span class="orientation-mark">${clip.orientation === "portrait" ? "9:16" : "16:9"}</span>
          <span class="duration">${escapeHtml(clip.duration)}</span>
        </span>
        <span class="clip-card-meta">
          <span class="clip-card-title">${escapeHtml(clip.label)}</span>
          <span class="clip-card-event">${escapeHtml(clip.eventName)}
            · <span class="clip-card-state">${escapeHtml(decision)}</span></span>
          <span class="clip-card-tags">${escapeHtml(tags)}</span>
        </span>
      </button>`;
  }

  function ensureSelection(matches) {
    if (!matches.length) {
      model.selectedId = "";
      return null;
    }
    const selected = matches.find((clip) => clip.id === model.selectedId);
    if (selected) return selected;
    model.selectedId = matches[0].id;
    return matches[0];
  }

  function scopeLabel() {
    if (model.scopeType === "saved") return currentSavedSearch()?.name || "Saved search";
    if (model.event) return EVENTS[model.event].name;
    return "All clips";
  }

  function renderResults() {
    const matches = filteredClips();
    const selected = ensureSelection(matches);
    const shown = matches.slice(0, model.loaded);
    dom.resultsEyebrow.textContent = model.scopeType === "saved"
      ? "Saved search"
      : model.event
        ? "Event"
        : "All events";
    dom.resultsTitle.textContent = scopeLabel();
    dom.resultsCount.textContent = model.scenario === "empty"
      ? "0 clips"
      : matches.length > shown.length
        ? `${matches.length} matches · showing ${shown.length}`
        : `${matches.length} ${matches.length === 1 ? "match" : "matches"}`;

    const emptyLibrary = model.scenario === "empty";
    const noResults = !emptyLibrary && matches.length === 0;
    dom.filterBar.hidden = emptyLibrary;
    dom.clipGrid.hidden = emptyLibrary || noResults;
    dom.resultsEmpty.hidden = !(emptyLibrary || noResults);
    dom.inspectPanel.hidden = emptyLibrary || noResults;

    if (emptyLibrary) {
      dom.resultsEmpty.innerHTML = `
        <div class="empty-state">
          <p class="eyebrow">No analyzed footage yet</p>
          <h3>Your Library starts after Add footage</h3>
          <p>Choose a local footage folder and prepare an event. Film Room keeps
            the source where you chose it and adds local references here.</p>
          <a class="primary-button" href="../desktop-ingest/">Open Ingest</a>
        </div>`;
      dom.clipGrid.innerHTML = "";
      return;
    }

    if (noResults) {
      dom.resultsEmpty.innerHTML = `
        <div class="empty-state">
          <p class="eyebrow">Filtered view</p>
          <h3>No clips match this search</h3>
          <p>Your Library, media references, and saved Review decisions are
            unchanged. Clear the current filters to see this scope again.</p>
          <button class="secondary-button" id="empty-clear" type="button">
            Clear filters
          </button>
        </div>`;
      dom.clipGrid.innerHTML = "";
      document.querySelector("#empty-clear").addEventListener("click", () => {
        clearFilters({ focusSearch: true });
      });
      return;
    }

    dom.resultsEmpty.innerHTML = "";
    dom.clipGrid.innerHTML = shown.map(cardMarkup).join("") +
      (matches.length > shown.length
        ? `<button class="load-more-card" id="load-more" type="button">
            <strong>Show next ${Math.min(48, matches.length - shown.length)}</strong>
            <span>${matches.length - shown.length} more matches remain</span>
          </button>`
        : "");
    dom.clipGrid.querySelectorAll("[data-clip-id]").forEach((card) => {
      card.addEventListener("click", () => {
        selectClip(card.dataset.clipId, { focus: false, announce: true });
      });
    });
    document.querySelector("#load-more")?.addEventListener("click", () => {
      model.loaded += 48;
      renderResults();
      document.querySelector("#load-more")?.focus();
    });
    if (selected) renderInspect(selected);
  }

  function renderInspect(clip) {
    dom.inspectTitle.textContent = clip.label;
    dom.availability.textContent = clip.missing
      ? "Media unavailable"
      : "Available on this Mac";
    dom.availability.classList.toggle("is-missing", clip.missing);
    dom.previewVideo.pause();
    dom.previewToggle.innerHTML = '<span aria-hidden="true">▶</span>';
    dom.previewToggle.setAttribute("aria-label", "Play selected clip");

    if (clip.missing) {
      dom.previewVideo.hidden = true;
      dom.previewVideo.removeAttribute("src");
      dom.previewVideo.removeAttribute("poster");
      dom.previewVideo.load();
      dom.previewToggle.hidden = true;
      dom.missingPreview.hidden = false;
      dom.missingPreview.innerHTML = `
        <div>
          <strong>Media unavailable on this Mac</strong><br>
          <span>${escapeHtml(clip.label)} keeps its event, decision, tags, and
            rationale. The source reference has not been deleted.</span>
        </div>`;
    } else {
      dom.missingPreview.hidden = true;
      dom.previewVideo.hidden = false;
      dom.previewToggle.hidden = false;
      dom.previewVideo.src = clip.proxy;
      dom.previewVideo.poster = clip.thumb;
    }

    dom.clipFacts.innerHTML = `
      <dl class="fact-grid">
        <dt>Event</dt><dd>${escapeHtml(clip.eventName)}</dd>
        <dt>Decision</dt><dd>${escapeHtml(titleCase(clip.decision))}</dd>
        <dt>Duration</dt><dd>${escapeHtml(clip.duration)}</dd>
        <dt>Shot date</dt><dd>${clip.date === "undated" ? "Undated" : escapeHtml(clip.date)}</dd>
        <dt>Confirmed tags</dt>
        <dd>${clip.tags.length ? escapeHtml(clip.tags.join(", ")) : "None"}</dd>
      </dl>`;
    dom.clipRationale.innerHTML = `
      <h3>Your rationale</h3>
      <p class="${clip.rationale ? "" : "no-rationale"}">
        ${clip.rationale
          ? escapeHtml(clip.rationale)
          : "No operator rationale recorded."}
      </p>`;
    dom.openReview.href =
      `../desktop-review-direct-grid/?event=${encodeURIComponent(clip.eventId)}&clip=${encodeURIComponent(clip.label)}`;
    dom.openConsequence.textContent =
      `${clip.eventName} becomes the working event. Selecting this clip here changed nothing.`;
  }

  function selectClip(id, { focus = true, announce = false } = {}) {
    const clip = CATALOG.find((item) => item.id === id);
    if (!clip) return;
    model.selectedId = id;
    dom.clipGrid.querySelectorAll("[data-clip-id]").forEach((card) => {
      card.setAttribute("aria-selected", card.dataset.clipId === id ? "true" : "false");
    });
    renderInspect(clip);
    const card = dom.clipGrid.querySelector(`[data-clip-id="${CSS.escape(id)}"]`);
    if (focus && card) {
      card.focus();
      card.scrollIntoView({ block: "nearest", inline: "nearest" });
    }
    if (announce) {
      setStatus(
        `${clip.label} selected for preview. ${clip.eventName} is not the working event until you open Review.`,
      );
    }
  }

  async function togglePreview() {
    const clip = selectedClip();
    if (!clip || clip.missing) {
      setStatus("Media is unavailable. The clip's editorial record remains intact.");
      return;
    }
    if (dom.previewVideo.paused) {
      try {
        await dom.previewVideo.play();
        dom.previewToggle.innerHTML = '<span aria-hidden="true">Ⅱ</span>';
        dom.previewToggle.setAttribute("aria-label", "Pause selected clip");
        setStatus(`Playing ${clip.label}. Space pauses the preview.`);
      } catch {
        setStatus(`Preview for ${clip.label} could not start. Its Library record is unchanged.`);
      }
    } else {
      dom.previewVideo.pause();
      dom.previewToggle.innerHTML = '<span aria-hidden="true">▶</span>';
      dom.previewToggle.setAttribute("aria-label", "Play selected clip");
      setStatus(`${clip.label} paused.`);
    }
  }

  function render() {
    syncControlsFromModel();
    renderSources();
    renderActiveFilters();
    renderResults();
    dom.catalogCount.textContent = model.scenario === "empty"
      ? "No clips indexed"
      : `${CATALOG.length} clips indexed locally`;
  }

  function setStatus(message) {
    dom.status.textContent = message;
  }

  function updateUrl() {
    const url = new URL(window.location.href);
    if (model.scenario === "ready") url.searchParams.delete("state");
    else url.searchParams.set("state", model.scenario);
    window.history.replaceState({}, "", url);
  }

  function applyScenario(value) {
    model.scenario = value;
    model.loaded = 48;
    if (value === "no-results") {
      model.query = "no-such-audit-clip";
      model.scopeType = "all";
      model.scopeValue = "";
      model.event = "";
      Object.keys(model.filters).forEach((key) => {
        model.filters[key] = "";
      });
    } else if (value === "missing") {
      model.query = "";
      model.scopeType = "all";
      model.scopeValue = "";
      model.event = "";
      Object.keys(model.filters).forEach((key) => {
        model.filters[key] = "";
      });
      model.selectedId = CATALOG.find((clip) => clip.missing)?.id || "jpo-001";
    } else if (value === "ready") {
      model.query = "";
      model.scopeType = "all";
      model.scopeValue = "";
      model.event = "";
      Object.keys(model.filters).forEach((key) => {
        model.filters[key] = "";
      });
      model.selectedId = "jpo-001";
    }
    updateUrl();
    render();
    setStatus(
      value === "empty"
        ? "No analyzed footage. Open Ingest to create the first Library event."
        : value === "no-results"
          ? "No clips match. Clear filters to return to the Library."
          : value === "missing"
            ? "Missing media state selected. Editorial records remain intact."
            : "Populated Library ready.",
    );
  }

  function querySummary() {
    const parts = [];
    if (model.event) parts.push(EVENTS[model.event].name);
    if (model.query) parts.push(`search “${model.query}”`);
    Object.entries(model.filters).forEach(([key, value]) => {
      if (value) parts.push(`${FILTER_LABELS[key]}: ${titleCase(value)}`);
    });
    return parts.length ? parts.join(" · ") : "All clips";
  }

  function openSaveDialog() {
    if (!hasQuery()) return;
    model.saveInvoker = document.activeElement;
    dom.saveName.value = "";
    dom.savedQueryPreview.textContent = querySummary();
    dom.saveDialog.showModal();
    dom.saveName.focus();
  }

  function closeSaveDialog() {
    dom.saveDialog.close();
    model.saveInvoker?.focus();
  }

  function saveCurrentSearch() {
    const name = dom.saveName.value.trim();
    if (!name) {
      dom.saveName.focus();
      return;
    }
    const id = `saved-${Date.now()}`;
    model.savedSearches.unshift({
      id,
      name,
      event: model.event,
      query: model.query,
      filters: { ...model.filters },
    });
    model.scopeType = "saved";
    model.scopeValue = id;
    dom.saveDialog.close();
    render();
    setStatus(
      `Saved search “${name}” added. It stores only this query and its filters.`,
    );
    dom.sourceGroups
      .querySelector(`[data-source-value="${CSS.escape(id)}"]`)
      ?.focus();
  }

  function openKeys() {
    model.keyInvoker = document.activeElement;
    dom.keysDialog.showModal();
    dom.closeKeys.focus();
  }

  function closeKeys() {
    dom.keysDialog.close();
    model.keyInvoker?.focus();
  }

  function selectedCardIndex(cards) {
    return cards.findIndex((card) => card.dataset.clipId === model.selectedId);
  }

  function moveSelection(key) {
    const cards = [...dom.clipGrid.querySelectorAll("[data-clip-id]")];
    if (!cards.length) return;
    const current = Math.max(0, selectedCardIndex(cards));
    const cardWidth = cards[0].getBoundingClientRect().width;
    const columns = Math.max(1, Math.floor(dom.clipGrid.clientWidth / (cardWidth + 8)));
    const deltas = {
      ArrowLeft: -1,
      ArrowRight: 1,
      ArrowUp: -columns,
      ArrowDown: columns,
    };
    const next = Math.max(0, Math.min(cards.length - 1, current + deltas[key]));
    selectClip(cards[next].dataset.clipId, { focus: true, announce: true });
  }

  [
    ["decision", dom.decision],
    ["tag", dom.tag],
    ["date", dom.date],
    ["media", dom.media],
    ["block", dom.block],
    ["lens", dom.lens],
  ].forEach(([key, control]) => {
    control.addEventListener("change", () => {
      model.filters[key] = control.value;
      model.scopeType = model.event ? "event" : "all";
      model.scopeValue = model.event;
      model.loaded = 48;
      render();
    });
  });

  dom.search.addEventListener("input", () => {
    model.query = dom.search.value;
    model.scopeType = model.event ? "event" : "all";
    model.scopeValue = model.event;
    model.loaded = 48;
    render();
  });
  dom.clearSearch.addEventListener("click", () => {
    model.query = "";
    render();
    dom.search.focus();
  });
  dom.previewToggle.addEventListener("click", togglePreview);
  dom.previewVideo.addEventListener("click", togglePreview);
  dom.openReview.addEventListener("click", () => {
    const clip = selectedClip();
    if (clip) {
      setStatus(
        `Opening ${clip.label} in Review. ${clip.eventName} becomes the working event.`,
      );
    }
  });
  dom.moreFilters.addEventListener("toggle", () => {
    if (dom.moreFilters.open) setStatus("Additional Library filters opened.");
  });
  dom.saveSearch.addEventListener("click", openSaveDialog);
  dom.saveForm.addEventListener("submit", (event) => {
    event.preventDefault();
    saveCurrentSearch();
  });
  dom.closeSave.addEventListener("click", closeSaveDialog);
  dom.cancelSave.addEventListener("click", closeSaveDialog);
  dom.openKeys.addEventListener("click", openKeys);
  dom.closeKeys.addEventListener("click", closeKeys);
  dom.scenario.addEventListener("change", () => applyScenario(dom.scenario.value));

  document.addEventListener("keydown", (event) => {
    const target = event.target;
    const typing = target instanceof HTMLInputElement ||
      target instanceof HTMLTextAreaElement ||
      target instanceof HTMLSelectElement;

    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "f") {
      event.preventDefault();
      dom.search.focus();
      dom.search.select();
      setStatus("Library search focused.");
      return;
    }

    if (event.key === "Escape") {
      if (dom.keysDialog.open) {
        event.preventDefault();
        closeKeys();
        return;
      }
      if (dom.saveDialog.open) {
        event.preventDefault();
        closeSaveDialog();
        return;
      }
      if (dom.moreFilters.open) {
        event.preventDefault();
        dom.moreFilters.open = false;
        dom.moreFilters.querySelector("summary").focus();
        return;
      }
      if (typing && target === dom.search && model.query) {
        event.preventDefault();
        model.query = "";
        render();
        dom.search.focus();
      }
      return;
    }

    if (typing || event.metaKey || event.ctrlKey || event.altKey) return;

    if (event.key === "?") {
      event.preventDefault();
      openKeys();
      return;
    }
    if (["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(event.key)) {
      event.preventDefault();
      moveSelection(event.key);
      return;
    }
    if (event.key === " ") {
      event.preventDefault();
      togglePreview();
      return;
    }
    if (event.key === "Enter") {
      const clip = selectedClip();
      if (!clip) return;
      event.preventDefault();
      window.location.href = dom.openReview.href;
    }
  });

  dom.scenario.value = model.scenario;
  if (model.scenario === "no-results") {
    model.query = "no-such-audit-clip";
  } else if (model.scenario === "missing") {
    model.selectedId = CATALOG.find((clip) => clip.missing)?.id || "jpo-001";
  }
  render();
})();
