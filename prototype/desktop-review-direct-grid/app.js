const eventDefinitions = {
  jpo: {
    label: "jpo",
    total: 138,
    reviewedBase: 53,
    directory: "jpo",
    clips: [
      ["C2351", 14, null],
      ["C2381", 10, "keep"],
      ["C2277", 10, "highlight"],
      ["C2354", 17, "keep"],
      ["C2343", 9, "keep"],
      ["C2353", 9, "keep"],
      ["C2261", 6, "reject"],
      ["C2292", 5, "reject"],
      ["C2285", 15, "keep"],
      ["C2324", 16, "keep"],
      ["C2439", 16, "keep"],
      ["C2352", 13, "keep"],
      ["C2386", 16, null],
      ["C2311", 13, "keep"],
      ["C2262", 12, null],
      ["C2416", 12, "keep"],
      ["C2304", 9, "reject"],
      ["C2307", 18, null],
      ["C2341", 7, "keep"],
      ["C2402", 14, null],
    ],
  },
  event03: {
    label: "Event Three 2025",
    total: 232,
    reviewedBase: 74,
    directory: "event-03",
    clips: [
      ["C6628", 13, null],
      ["C6638", 8, "keep"],
      ["C6639", 12, null],
      ["C6640", 9, "highlight"],
      ["C6643", 17, null],
      ["C6648", 11, "keep"],
      ["C6650", 15, null],
      ["C6651", 7, "reject"],
      ["C6652", 10, null],
      ["C6654", 14, "keep"],
      ["C6655", 9, null],
      ["C6657", 12, null],
      ["C6660", 16, "highlight"],
      ["C6662", 8, null],
      ["C6665", 13, "keep"],
      ["C6670", 11, null],
      ["C6672", 18, null],
      ["C6673", 10, "reject"],
      ["C6675", 9, null],
      ["C6677", 14, null],
    ],
  },
};

const initialRationales = {
  C2381: "Clean sequence with stable framing",
  C2277: "Strong finish and clear reaction",
  C2261: "Action is obscured at the key moment",
  C2292: "Subject exits frame before the play resolves",
  C6640: "Complete action and useful reaction",
  C6651: "Camera movement prevents a clean edit",
};

const suggestedOrderExplanations = [
  "Placed early because analysis found a complete motion window with relatively stable framing.",
  "Placed here because the proxy has a clear visual change and enough usable footage on both sides of it.",
  "Placed here because motion and exposure signals make the clip faster to inspect than nearby footage.",
  "Placed here because analysis found a distinct action window without detecting a technical failure.",
];

for (const [eventKey, event] of Object.entries(eventDefinitions)) {
  event.clips = event.clips.map(([id, duration, initialDecision], index) => ({
    id,
    duration,
    initialDecision,
    eventPosition: index + 1,
    orientation: "portrait",
    thumb: `../../data/thumbs/${event.directory}/${id}.jpg`,
    video: `../../data/proxies/${event.directory}/${id}.mp4`,
    key: `${eventKey}:${id}`,
    initialRationale: initialRationales[id] || "",
    orderExplanation:
      suggestedOrderExplanations[index % suggestedOrderExplanations.length],
  }));

  const captureOrder = [...event.clips].sort((a, b) => {
    const aNumber = Number(a.id.replace(/\D/g, ""));
    const bNumber = Number(b.id.replace(/\D/g, ""));
    return aNumber - bNumber;
  });
  captureOrder.forEach((clip, index) => {
    clip.capturePosition = index + 1;
    clip.captureBlock = Math.floor(index / 5) + 1;
  });
}

const decisions = new Map();
const rationales = new Map();
const adjustments = new Map();
const playheads = new Map();
const matchBoundaries = new Map(
  Object.entries(eventDefinitions).map(([eventKey, event]) => [
    eventKey,
    new Set([1, 7, 14].filter((position) => position <= event.clips.length)),
  ]),
);
const undoStack = [];
const shuttleSpeeds = [1, 2, 4, 8];

const state = {
  eventKey: "jpo",
  selectedIndex: 0,
  orderMode: "suggested",
  groupMode: "none",
  inspectOpen: false,
  adjustOpen: false,
  boardScrollTop: 0,
  shuttleDirection: null,
  shuttleSpeedIndex: 0,
  reverseTimer: null,
};

const body = document.body;
const eventSelect = document.querySelector("#event-select");
const orderSelect = document.querySelector("#order-select");
const groupSelect = document.querySelector("#group-select");
const orderControlLabel = document.querySelector("#order-control-label");
const boardOrderDescription = document.querySelector("#board-order-description");
const reviewProgress = document.querySelector("#review-progress");
const progressLabel = document.querySelector("#progress-label");
const remainingLabel = document.querySelector("#remaining-label");
const selectedPosition = document.querySelector("#selected-position");
const selectedClipLabel = document.querySelector("#selected-clip");
const selectedDecision = document.querySelector("#selected-decision");
const reviewBoard = document.querySelector("#review-board");
const clipGrid = document.querySelector("#clip-grid");
const statusMessage = document.querySelector("#status-message");
const inspectDialog = document.querySelector("#inspect-dialog");
const inspectTitle = document.querySelector("#inspect-title");
const inspectPosition = document.querySelector("#inspect-position");
const inspectEvent = document.querySelector("#inspect-event");
const inspectClipName = document.querySelector("#inspect-clip-name");
const inspectDuration = document.querySelector("#inspect-duration");
const inspectDecisionState = document.querySelector("#inspect-decision-state");
const inspectGroupContext = document.querySelector("#inspect-group-context");
const inspectRationale = document.querySelector("#inspect-rationale");
const orderingExplanation = document.querySelector("#ordering-explanation");
const groupContextSummary = document.querySelector("#group-context-summary");
const capturePosition = document.querySelector("#capture-position");
const captureBlock = document.querySelector("#capture-block");
const matchBoundarySelect = document.querySelector("#match-boundary");
const inspectPreviousButton = document.querySelector("#inspect-previous");
const inspectNextButton = document.querySelector("#inspect-next");
const nearbyList = document.querySelector("#nearby-list");
const inspectVideo = document.querySelector("#inspect-video");
const inspectVideoFrame = document.querySelector("#inspect-video-frame");
const inspectPlay = document.querySelector("#inspect-play");
const inspectPlayIcon = document.querySelector("#inspect-play-icon");
const inspectScrubber = document.querySelector("#inspect-scrubber");
const inspectTime = document.querySelector("#inspect-time");
const toggleAdjustButton = document.querySelector("#toggle-adjust");
const adjustPanel = document.querySelector("#adjust-panel");
const adjustSummary = document.querySelector("#adjust-summary");
const trimSummary = document.querySelector("#trim-summary");
const inspectTimeline = document.querySelector("#inspect-timeline");
const timelineTrimRange = document.querySelector(".timeline-trim-range");
const trimMarkerIn = document.querySelector(".trim-marker-in");
const trimMarkerOut = document.querySelector(".trim-marker-out");
const keysDialog = document.querySelector("#keys-dialog");

const colorInputs = {
  preset: document.querySelector("#color-preset"),
  exposure: document.querySelector("#exposure"),
  temperature: document.querySelector("#temperature"),
  saturation: document.querySelector("#saturation"),
};

const colorOutputs = {
  exposure: document.querySelector("#exposure-value"),
  temperature: document.querySelector("#temperature-value"),
  saturation: document.querySelector("#saturation-value"),
};

function currentEvent() {
  return eventDefinitions[state.eventKey];
}

function currentClip() {
  return currentEvent().clips[state.selectedIndex];
}

function reviewOrderIndices() {
  const clips = currentEvent().clips;
  return clips
    .map((_, index) => index)
    .sort((a, b) => {
      const aPosition =
        state.orderMode === "capture"
          ? clips[a].capturePosition
          : clips[a].eventPosition;
      const bPosition =
        state.orderMode === "capture"
          ? clips[b].capturePosition
          : clips[b].eventPosition;
      return aPosition - bPosition;
    });
}

function matchNumberForClip(clip, eventKey = state.eventKey) {
  const boundaries = [...matchBoundaries.get(eventKey)].sort((a, b) => a - b);
  return boundaries.filter((position) => position <= clip.capturePosition).length;
}

function groupNumberForClip(clip) {
  if (state.groupMode === "capture") return clip.captureBlock;
  if (state.groupMode === "match") return matchNumberForClip(clip);
  return 1;
}

function groupLabelForClip(clip) {
  if (state.groupMode === "capture") return `Capture block ${clip.captureBlock}`;
  if (state.groupMode === "match") return `Match ${matchNumberForClip(clip)}`;
  return "No grouping";
}

function buildReviewGroups() {
  const orderedIndices = reviewOrderIndices();
  if (state.groupMode === "none") {
    return [{ key: "all", label: "", number: 1, indices: orderedIndices }];
  }

  const groups = new Map();
  for (const index of orderedIndices) {
    const clip = currentEvent().clips[index];
    const number = groupNumberForClip(clip);
    if (!groups.has(number)) groups.set(number, []);
    groups.get(number).push(index);
  }

  return [...groups.entries()]
    .sort(([a], [b]) => a - b)
    .map(([number, indices]) => ({
      key: `${state.groupMode}-${number}`,
      label:
        state.groupMode === "capture"
          ? `Capture block ${number}`
          : `Match ${number}`,
      number,
      indices,
    }));
}

function visibleOrderIndices() {
  return buildReviewGroups().flatMap((group) => group.indices);
}

function reviewPositionForIndex(index = state.selectedIndex) {
  const position = visibleOrderIndices().indexOf(index);
  return position < 0 ? 1 : position + 1;
}

function orderLabel() {
  return state.orderMode === "capture" ? "Capture" : "Suggested";
}

function orderPositionForClip(clip = currentClip()) {
  return state.orderMode === "capture"
    ? clip.capturePosition
    : clip.eventPosition;
}

function positionContextForClip(clip = currentClip()) {
  const position = orderPositionForClip(clip);
  if (state.groupMode === "none") {
    return `${orderLabel()} ${position} of ${currentEvent().total}`;
  }
  return `${orderLabel()} ${position} · ${groupLabelForClip(clip)}`;
}

function getDecision(clip = currentClip()) {
  return decisions.has(clip.key) ? decisions.get(clip.key) : clip.initialDecision;
}

function getRationale(clip = currentClip()) {
  return rationales.has(clip.key) ? rationales.get(clip.key) : clip.initialRationale;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function titleCase(value) {
  return value ? `${value[0].toUpperCase()}${value.slice(1)}` : "Undecided";
}

function formatTime(seconds, hundredths = false) {
  const safe = Number.isFinite(seconds) ? Math.max(0, seconds) : 0;
  const minutes = Math.floor(safe / 60);
  const remaining = safe - minutes * 60;
  const value = hundredths ? remaining.toFixed(2) : String(Math.floor(remaining));
  return `${String(minutes).padStart(2, "0")}:${remaining < 10 ? "0" : ""}${value}`;
}

function reviewedCount() {
  const event = currentEvent();
  const sampleDelta = event.clips.reduce((sum, clip) => {
    const before = Boolean(clip.initialDecision);
    const after = Boolean(getDecision(clip));
    return sum + Number(after) - Number(before);
  }, 0);
  return Math.max(0, Math.min(event.total, event.reviewedBase + sampleDelta));
}

function setStatus(message) {
  statusMessage.textContent = message;
}

function getAdjustment(clip = currentClip()) {
  if (!adjustments.has(clip.key)) {
    adjustments.set(clip.key, {
      in: null,
      out: null,
      preset: "neutral",
      exposure: 0,
      temperature: 0,
      saturation: 0,
    });
  }
  return adjustments.get(clip.key);
}

function hasAdjustment(clip = currentClip()) {
  const value = getAdjustment(clip);
  return (
    value.in !== null ||
    value.out !== null ||
    value.preset !== "neutral" ||
    value.exposure !== 0 ||
    value.temperature !== 0 ||
    value.saturation !== 0
  );
}

function adjustmentLabel(clip = currentClip()) {
  const value = getAdjustment(clip);
  const labels = [];
  if (value.in !== null || value.out !== null) labels.push("Trimmed");
  if (value.preset !== "neutral") {
    const presetLabels = {
      field: "Warm field",
      shadows: "Lift shadows",
      gym: "Cool gym",
    };
    labels.push(presetLabels[value.preset] || "Preset");
  } else if (
    value.exposure !== 0 ||
    value.temperature !== 0 ||
    value.saturation !== 0
  ) {
    labels.push("Corrected");
  }
  return labels.join(" · ");
}

function renderEventOptions() {
  eventSelect.replaceChildren(
    ...Object.entries(eventDefinitions).map(([key, event]) => {
      const option = document.createElement("option");
      option.value = key;
      option.textContent = `${event.label} — ${event.total} clips`;
      return option;
    }),
  );
  eventSelect.value = state.eventKey;
}

function renderProgress() {
  const reviewed = reviewedCount();
  const total = currentEvent().total;
  reviewProgress.max = total;
  reviewProgress.value = reviewed;
  progressLabel.textContent = `${reviewed} of ${total} reviewed`;
  remainingLabel.textContent = `${Math.max(0, total - reviewed)} left`;
}

function renderCurrentContext() {
  const clip = currentClip();
  const decision = getDecision(clip);
  selectedPosition.textContent = positionContextForClip(clip);
  selectedClipLabel.textContent = clip.id;
  selectedDecision.textContent = titleCase(decision);
}

function cardMarkup(clip, index) {
  const decision = getDecision(clip);
  const rationale = getRationale(clip);
  const adjustment = adjustmentLabel(clip);
  const selected = index === state.selectedIndex;
  const orderPrefix = state.orderMode === "capture" ? "C" : "S";
  const orderPosition =
    state.orderMode === "capture" ? clip.capturePosition : clip.eventPosition;
  const media = selected
    ? `<video
         id="grid-video"
         src="${clip.video}"
         poster="${clip.thumb}"
         muted
         playsinline
         preload="metadata"
         aria-label="${clip.id} selected clip"
       ></video>`
    : `<img src="${clip.thumb}" alt="" loading="eager">`;

  return `
    <article
      class="clip-card"
      data-index="${index}"
      data-selected="${selected}"
      data-orientation="${clip.orientation}"
      role="gridcell"
      aria-selected="${selected}"
      aria-label="${clip.id}, ${formatTime(clip.duration)}, ${titleCase(decision)}${rationale ? `, rationale: ${escapeHtml(rationale)}` : ""}"
    >
      <div class="clip-media">
        ${media}
        <button
          class="media-select"
          type="button"
          data-select-index="${index}"
          aria-label="Select ${clip.id}"
          tabindex="${selected ? 0 : -1}"
        ></button>
        ${
          selected
            ? `<button
                 class="inspect-card-button"
                 type="button"
                 data-inspect-index="${index}"
                 aria-label="Inspect ${clip.id} details"
               >Inspect <kbd>↵</kbd></button>`
            : ""
        }
        <span class="clip-duration">${formatTime(clip.duration)}</span>
        <div class="grid-transport" role="group" aria-label="${clip.id} playback">
          <button type="button" data-grid-transport="reverse" aria-label="Reverse shuttle"><kbd>J</kbd><span aria-hidden="true">◀</span></button>
          <button type="button" data-grid-transport="stop" aria-label="Stop"><kbd>K</kbd><span aria-hidden="true">■</span></button>
          <button class="grid-play" type="button" data-grid-transport="play" aria-label="Play or pause"><kbd>Space</kbd><span class="grid-play-icon" aria-hidden="true">▶</span></button>
          <button type="button" data-grid-transport="forward" aria-label="Forward shuttle"><span aria-hidden="true">▶</span><kbd>L</kbd></button>
        </div>
      </div>
      <div class="clip-details">
        <span class="clip-identity">
          <strong>${clip.id}</strong>
          <span
            class="clip-order"
            title="${orderLabel()} position ${orderPosition}"
          >${orderPrefix}${String(orderPosition).padStart(2, "0")}</span>
        </span>
        <span class="clip-state-cluster">
          <span class="clip-result" data-decision="${decision || "undecided"}">${titleCase(decision)}</span>
          ${adjustment ? `<span class="clip-adjustment-state" title="${escapeHtml(adjustment)}">${escapeHtml(adjustment)}</span>` : ""}
        </span>
      </div>
      <div class="clip-rationale-row">
        ${
          selected
            ? `<input
                 class="grid-rationale-input"
                 type="text"
                 maxlength="180"
                 value="${escapeHtml(rationale)}"
                 data-rationale-index="${index}"
                 aria-label="Operator rationale for ${clip.id}"
                 placeholder="Optional rationale — press T to type"
                 autocomplete="off"
               >`
            : `<span
                 class="clip-rationale-summary"
                 data-empty="${!rationale}"
                 title="${rationale ? escapeHtml(rationale) : "No operator rationale"}"
               >${rationale ? escapeHtml(rationale) : "Optional rationale not added"}</span>`
        }
      </div>
      <div class="clip-actions" role="group" aria-label="${clip.id} decision">
        ${decisionButtonMarkup(index, "keep", "✓", "Keep", decision)}
        ${decisionButtonMarkup(index, "highlight", "★", "Highlight", decision)}
        ${decisionButtonMarkup(index, "reject", "×", "Reject", decision)}
      </div>
    </article>
  `;
}

function groupMarkup(group) {
  const grouped = state.groupMode !== "none";
  const current = group.indices.includes(state.selectedIndex);
  const reviewed = group.indices.filter((index) =>
    Boolean(getDecision(currentEvent().clips[index])),
  ).length;
  const left = group.indices.length - reviewed;
  const headerId = `group-${group.key}`;
  const label = grouped ? ` aria-labelledby="${headerId}"` : "";

  return `
    <section
      class="clip-group"
      data-current="${current}"
      data-grouped="${grouped}"
      role="rowgroup"
      ${label}
    >
      ${
        grouped
          ? `<header class="clip-group-header" id="${headerId}">
               <span><strong>${group.label}</strong><em>${group.indices.length} clips</em></span>
               <span>${reviewed} reviewed · ${left} left</span>
             </header>`
          : ""
      }
      <div class="clip-group-grid" role="row">
        ${group.indices
          .map((index) => cardMarkup(currentEvent().clips[index], index))
          .join("")}
      </div>
    </section>
  `;
}

function renderOrganizationControls() {
  orderSelect.value = state.orderMode;
  groupSelect.value = state.groupMode;
  const grouped = state.groupMode !== "none";
  const groupingLabel =
    state.groupMode === "capture" ? "Capture blocks" : "Match marks";
  orderControlLabel.textContent = grouped ? "Within groups" : "Order";
  boardOrderDescription.textContent = grouped
    ? `${groupingLabel} · ${orderLabel()} within each · decisions remain yours`
    : `${orderLabel()} order · no grouping · decisions remain yours`;
  clipGrid.setAttribute(
    "aria-label",
    grouped
      ? `Direct review clips grouped by ${groupingLabel.toLowerCase()}, ${orderLabel().toLowerCase()} within each`
      : `Direct review clips in ${orderLabel().toLowerCase()} order, no grouping`,
  );
}

function decisionButtonMarkup(index, value, mark, label, current) {
  const key = value === "keep" ? "P" : value === "highlight" ? "H" : "X";
  return `
    <button
      type="button"
      data-card-index="${index}"
      data-card-decision="${value}"
      aria-pressed="${current === value}"
    >
      <span class="action-mark" aria-hidden="true">${mark}</span>
      <span>${label}</span>
      <kbd>${key}</kbd>
    </button>
  `;
}

function renderGrid() {
  clipGrid.innerHTML = buildReviewGroups().map(groupMarkup).join("");

  clipGrid.querySelectorAll("[data-select-index]").forEach((button) => {
    button.addEventListener("click", () => {
      selectClip(Number(button.dataset.selectIndex), { focus: true });
    });
    button.addEventListener("dblclick", () => {
      selectClip(Number(button.dataset.selectIndex), { focus: false });
      openInspect();
    });
  });

  clipGrid.querySelectorAll("[data-card-decision]").forEach((button) => {
    button.addEventListener("click", () => {
      const index = Number(button.dataset.cardIndex);
      if (index !== state.selectedIndex) {
        selectClip(index, { focus: false, scroll: false });
      }
      applyDecision(button.dataset.cardDecision);
    });
  });

  clipGrid.querySelectorAll("[data-inspect-index]").forEach((button) => {
    button.addEventListener("click", () => {
      const index = Number(button.dataset.inspectIndex);
      if (index !== state.selectedIndex) {
        selectClip(index, { focus: false, scroll: false });
      }
      openInspect();
    });
  });

  clipGrid.querySelectorAll("[data-rationale-index]").forEach((input) => {
    input.addEventListener("input", () => updateRationaleFromInput(input));
    input.addEventListener("blur", () => announceRationaleSaved(input));
    input.addEventListener("keydown", (event) => {
      handleRationaleInputKeydown(event, input);
    });
  });

  clipGrid.querySelectorAll("[data-grid-transport]").forEach((button) => {
    button.addEventListener("click", () => controlPlayback(button.dataset.gridTransport));
  });

  connectGridVideo();
}

function renderAll() {
  renderProgress();
  renderCurrentContext();
  renderOrganizationControls();
  renderGrid();
}

function setRationale(clip, value) {
  rationales.set(clip.key, value);
}

function updateRationaleFromInput(input) {
  const index = Number(input.dataset.rationaleIndex);
  const clip = currentEvent().clips[index];
  if (!clip) return;
  setRationale(clip, input.value);
}

function announceRationaleSaved(input) {
  const index = Number(input.dataset.rationaleIndex);
  const clip = currentEvent().clips[index];
  if (!clip) return;
  const rationale = input.value.trim();
  setRationale(clip, rationale);
  setStatus(
    rationale
      ? `${clip.id} rationale saved. The decision is still yours.`
      : `${clip.id} has no operator rationale.`,
  );
}

function handleRationaleInputKeydown(event, input) {
  if (event.key !== "Enter" && event.key !== "Escape") return;
  event.preventDefault();
  event.stopPropagation();
  updateRationaleFromInput(input);
  input.blur();
  announceRationaleSaved(input);
  focusSelectedCard();
}

function focusRationale() {
  const input = state.inspectOpen
    ? inspectRationale
    : clipGrid.querySelector(`[data-rationale-index="${state.selectedIndex}"]`);
  if (!input) return;
  input.focus();
  input.scrollIntoView({ block: "nearest", inline: "nearest" });
  const end = input.value.length;
  input.setSelectionRange(end, end);
  setStatus(`Editing ${currentClip().id} operator rationale. Enter returns to review controls.`);
}

function saveCurrentPlayhead() {
  const video = activeVideo();
  if (video && Number.isFinite(video.currentTime)) {
    playheads.set(currentClip().key, video.currentTime);
  }
}

function connectGridVideo() {
  const video = document.querySelector("#grid-video");
  if (!video) return;

  video.addEventListener("loadedmetadata", () => {
    const saved = playheads.get(currentClip().key);
    if (Number.isFinite(saved)) {
      video.currentTime = Math.min(saved, video.duration || saved);
    }
    const card = video.closest(".clip-card");
    if (video.videoWidth && video.videoHeight) {
      card.dataset.orientation = video.videoWidth > video.videoHeight ? "landscape" : "portrait";
    }
  });
  video.addEventListener("timeupdate", () => {
    playheads.set(currentClip().key, video.currentTime);
  });
  video.addEventListener("play", updatePlayState);
  video.addEventListener("pause", updatePlayState);
}

function selectClip(index, { focus = false, scroll = true } = {}) {
  const clips = currentEvent().clips;
  const next = Math.max(0, Math.min(clips.length - 1, index));
  if (next === state.selectedIndex && !state.inspectOpen) {
    if (focus) {
      clipGrid.querySelector(`[data-select-index="${next}"]`)?.focus();
    }
    return;
  }

  saveCurrentPlayhead();
  stopReverse();
  activeVideo()?.pause();
  state.selectedIndex = next;
  state.shuttleDirection = null;
  state.shuttleSpeedIndex = 0;
  renderAll();

  if (state.inspectOpen) {
    renderInspect();
    return;
  }

  const selectedCard = clipGrid.querySelector(`[data-index="${next}"]`);
  if (scroll) selectedCard?.scrollIntoView({ block: "nearest", inline: "nearest" });
  if (focus) {
    selectedCard?.querySelector(".media-select")?.focus({ preventScroll: true });
  }
}

function nextUndecidedIndex(fromIndex = state.selectedIndex, includeCurrent = false) {
  const clips = currentEvent().clips;
  const order = visibleOrderIndices();
  if (!order.length) return 0;
  const currentPosition = order.indexOf(fromIndex);
  const startPosition =
    currentPosition < 0 ? 0 : currentPosition + (includeCurrent ? 0 : 1);

  for (let offset = 0; offset < order.length; offset += 1) {
    const index = order[(startPosition + offset) % order.length];
    if (!getDecision(clips[index])) return index;
  }

  if (currentPosition < 0) return order[0];
  return order[Math.min(currentPosition + 1, order.length - 1)];
}

function moveInReviewOrder(delta, { focus = false } = {}) {
  const order = visibleOrderIndices();
  const currentPosition = order.indexOf(state.selectedIndex);
  if (currentPosition < 0) return;
  const nextPosition = Math.max(
    0,
    Math.min(order.length - 1, currentPosition + delta),
  );
  if (nextPosition === currentPosition) {
    setStatus(delta < 0 ? "This is the first clip in this view." : "This is the last clip in this view.");
    return;
  }
  selectClip(order[nextPosition], {
    focus,
    scroll: !state.inspectOpen,
  });
}

function snapshotDecision() {
  const clip = currentClip();
  return {
    eventKey: state.eventKey,
    index: state.selectedIndex,
    key: clip.key,
    hadOverride: decisions.has(clip.key),
    override: decisions.get(clip.key),
  };
}

function applyDecision(value) {
  const clip = currentClip();
  const previous = getDecision(clip);
  const rationale = getRationale(clip).trim();
  undoStack.push(snapshotDecision());
  decisions.set(clip.key, value);
  const rationaleNote =
    !rationale && (value === "highlight" || value === "reject")
      ? " No rationale added; it can be added when revisiting the clip."
      : "";
  setStatus(
    `${clip.id} marked ${titleCase(value)}.${rationaleNote} Moving to the next undecided clip.`,
  );
  const nextIndex = nextUndecidedIndex(state.selectedIndex);
  if (nextIndex === state.selectedIndex) {
    renderAll();
    if (state.inspectOpen) renderInspect();
    return;
  }

  if (previous === value) {
    setStatus(
      `${clip.id} remains ${titleCase(value)}.${rationaleNote} Moving to the next undecided clip.`,
    );
  }
  selectClip(nextIndex, { focus: !state.inspectOpen });
}

function clearDecision() {
  const clip = currentClip();
  if (!getDecision(clip)) {
    setStatus(`${clip.id} is already Undecided.`);
    return;
  }
  undoStack.push(snapshotDecision());
  decisions.set(clip.key, null);
  setStatus(`${clip.id} returned to Undecided.`);
  renderAll();
  if (state.inspectOpen) renderInspect();
}

function undoDecision() {
  const entry = undoStack.pop();
  if (!entry) {
    setStatus("Nothing to undo.");
    return;
  }
  state.eventKey = entry.eventKey;
  eventSelect.value = entry.eventKey;
  state.selectedIndex = entry.index;
  if (entry.hadOverride) {
    decisions.set(entry.key, entry.override);
  } else {
    decisions.delete(entry.key);
  }
  setStatus(`Last decision undone. ${currentClip().id} restored to ${titleCase(getDecision())}.`);
  renderAll();
  if (state.inspectOpen) renderInspect();
  else focusSelectedCard();
}

function activeVideo() {
  return state.inspectOpen ? inspectVideo : document.querySelector("#grid-video");
}

function updatePlayState() {
  const video = activeVideo();
  const playing = Boolean(video && !video.paused);
  const gridIcon = document.querySelector(".grid-play-icon");
  if (gridIcon) gridIcon.textContent = playing ? "❚❚" : "▶";
  inspectPlayIcon.textContent = playing ? "❚❚" : "▶";
  inspectVideoFrame.dataset.playing = String(playing);
}

function stopReverse() {
  if (state.reverseTimer) {
    window.clearInterval(state.reverseTimer);
    state.reverseTimer = null;
  }
}

async function togglePlayback() {
  const video = activeVideo();
  if (!video) return;
  stopReverse();
  video.playbackRate = 1;
  state.shuttleDirection = null;
  state.shuttleSpeedIndex = 0;
  if (video.paused) {
    try {
      await video.play();
      setStatus(`${currentClip().id} playing at 1×.`);
    } catch {
      setStatus("Playback is waiting for a direct play action.");
    }
  } else {
    video.pause();
    setStatus(`${currentClip().id} paused.`);
  }
  updatePlayState();
}

async function forwardShuttle() {
  const video = activeVideo();
  if (!video) return;
  stopReverse();
  if (state.shuttleDirection === "forward") {
    state.shuttleSpeedIndex = Math.min(
      shuttleSpeeds.length - 1,
      state.shuttleSpeedIndex + 1,
    );
  } else {
    state.shuttleDirection = "forward";
    state.shuttleSpeedIndex = 0;
  }
  const speed = shuttleSpeeds[state.shuttleSpeedIndex];
  video.playbackRate = speed;
  try {
    await video.play();
  } catch {
    // A pointer or keyboard gesture will normally satisfy local autoplay policy.
  }
  setStatus(`Forward shuttle ${speed}×.`);
  updatePlayState();
}

function reverseShuttle() {
  const video = activeVideo();
  if (!video) return;
  video.pause();
  if (state.shuttleDirection === "reverse") {
    state.shuttleSpeedIndex = Math.min(
      shuttleSpeeds.length - 1,
      state.shuttleSpeedIndex + 1,
    );
  } else {
    state.shuttleDirection = "reverse";
    state.shuttleSpeedIndex = 0;
  }
  const speed = shuttleSpeeds[state.shuttleSpeedIndex];
  stopReverse();
  state.reverseTimer = window.setInterval(() => {
    video.currentTime = Math.max(0, video.currentTime - 0.05 * speed);
    if (video.currentTime <= 0) stopReverse();
  }, 50);
  setStatus(`Reverse shuttle ${speed}×.`);
  updatePlayState();
}

function stopPlayback() {
  const video = activeVideo();
  stopReverse();
  if (video) {
    video.pause();
    video.playbackRate = 1;
  }
  state.shuttleDirection = null;
  state.shuttleSpeedIndex = 0;
  setStatus("Playback stopped.");
  updatePlayState();
}

function controlPlayback(action) {
  if (action === "play") togglePlayback();
  if (action === "forward") forwardShuttle();
  if (action === "reverse") reverseShuttle();
  if (action === "stop") stopPlayback();
}

function stepFrame(direction) {
  const video = inspectVideo;
  if (!state.inspectOpen || !Number.isFinite(video.currentTime)) return;
  stopPlayback();
  video.currentTime = Math.max(
    0,
    Math.min(video.duration || Infinity, video.currentTime + direction / 30),
  );
  setStatus(direction > 0 ? "Stepped forward one frame." : "Stepped back one frame.");
}

function renderNearby() {
  const clips = currentEvent().clips;
  const order = visibleOrderIndices();
  const windowSize = 7;
  const currentPosition = Math.max(0, order.indexOf(state.selectedIndex));
  let start = Math.max(0, currentPosition - 3);
  const end = Math.min(order.length, start + windowSize);
  start = Math.max(0, end - windowSize);
  nearbyList.replaceChildren(
    ...order.slice(start, end).map((index) => {
      const clip = clips[index];
      const decision = getDecision(clip);
      const context =
        state.groupMode === "none"
          ? `${orderLabel()} ${reviewPositionForIndex(index)}`
          : groupLabelForClip(clip);
      const button = document.createElement("button");
      button.type = "button";
      button.className = "nearby-item";
      button.dataset.index = String(index);
      button.setAttribute("aria-current", String(index === state.selectedIndex));
      button.setAttribute(
        "aria-label",
        `${clip.id}, ${titleCase(decision)}${index === state.selectedIndex ? ", current clip" : ""}`,
      );
      button.innerHTML = `
        <img src="${clip.thumb}" alt="">
        <span>
          <strong>${clip.id}</strong>
          <em>${titleCase(decision)} · ${context}</em>
        </span>
      `;
      button.addEventListener("click", () => selectClip(index, { focus: false, scroll: false }));
      return button;
    }),
  );
  nearbyList.querySelector('[aria-current="true"]')?.scrollIntoView({ block: "nearest" });
}

function applyPreviewFilter() {
  const value = getAdjustment();
  const brightness = 1 + value.exposure / 160;
  const saturation = 1 + value.saturation / 100;
  const warmth = value.temperature / 8;
  inspectVideo.style.filter =
    `brightness(${brightness}) saturate(${saturation}) sepia(${Math.max(0, warmth) / 20})`;
}

function renderTrim() {
  const clip = currentClip();
  const value = getAdjustment(clip);
  const duration = inspectVideo.duration || clip.duration || 1;
  const inPercent = value.in === null ? 0 : Math.min(100, (value.in / duration) * 100);
  const outTailPercent =
    value.out === null ? 0 : Math.min(100, ((duration - value.out) / duration) * 100);
  const outPosition = 100 - outTailPercent;
  const trimmed = value.in !== null || value.out !== null;

  inspectTimeline.dataset.trimmed = String(trimmed);
  timelineTrimRange.style.left = `${inPercent}%`;
  timelineTrimRange.style.right = `${outTailPercent}%`;
  trimMarkerIn.style.left = `${inPercent}%`;
  trimMarkerOut.style.left = `${outPosition}%`;
  trimMarkerIn.style.display = value.in === null ? "none" : "block";
  trimMarkerOut.style.display = value.out === null ? "none" : "block";

  if (value.in === null && value.out === null) {
    trimSummary.textContent = "Full clip";
  } else {
    trimSummary.textContent =
      `${formatTime(value.in || 0, true)}–${formatTime(value.out ?? duration, true)}`;
  }
}

function renderAdjustments() {
  const value = getAdjustment();
  adjustPanel.hidden = !state.adjustOpen;
  toggleAdjustButton.setAttribute("aria-expanded", String(state.adjustOpen));
  adjustSummary.textContent = adjustmentLabel() || "No adjustments";
  colorInputs.preset.value = value.preset;
  for (const key of ["exposure", "temperature", "saturation"]) {
    colorInputs[key].value = String(value[key]);
    colorOutputs[key].textContent = String(value[key]);
  }
  renderTrim();
  applyPreviewFilter();
}

function renderMatchBoundaryControl() {
  const clip = currentClip();
  const boundaries = matchBoundaries.get(state.eventKey);
  const startsMatch = boundaries.has(clip.capturePosition);
  const matchNumber = matchNumberForClip(clip);
  const currentOption = document.createElement("option");
  currentOption.value = "current";
  currentOption.textContent =
    clip.capturePosition === 1
      ? "Event begins with Match 1"
      : startsMatch
        ? `Match ${matchNumber} starts here`
        : `Within Match ${matchNumber} — no mark here`;
  matchBoundarySelect.replaceChildren(currentOption);

  if (clip.capturePosition === 1) {
    matchBoundarySelect.disabled = true;
    return;
  }

  matchBoundarySelect.disabled = false;
  const actionOption = document.createElement("option");
  actionOption.value = startsMatch ? "remove" : "add";
  actionOption.textContent = startsMatch
    ? `Remove mark — continue Match ${Math.max(1, matchNumber - 1)}`
    : `Start Match ${matchNumber + 1} here`;
  matchBoundarySelect.append(actionOption);
  matchBoundarySelect.value = "current";
}

function renderInspect() {
  const clip = currentClip();
  const decision = getDecision(clip);
  const reviewPosition = reviewPositionForIndex();
  const reviewOrder = visibleOrderIndices();
  const matchNumber = matchNumberForClip(clip);
  inspectTitle.textContent = clip.id;
  inspectPosition.textContent = positionContextForClip(clip);
  inspectEvent.textContent = currentEvent().label;
  inspectClipName.textContent = clip.id;
  inspectDuration.textContent = formatTime(clip.duration);
  inspectDecisionState.textContent = titleCase(decision);
  inspectGroupContext.textContent =
    state.groupMode === "none"
      ? `${orderLabel()} order · No grouping`
      : `${groupLabelForClip(clip)} · ${orderLabel()} within group`;
  inspectRationale.value = getRationale(clip);
  orderingExplanation.textContent = clip.orderExplanation;
  groupContextSummary.textContent =
    `Capture block ${clip.captureBlock} · Match ${matchNumber}`;
  capturePosition.textContent =
    `${clip.capturePosition} of ${currentEvent().clips.length} shown`;
  captureBlock.textContent = `Block ${clip.captureBlock}`;
  inspectPreviousButton.disabled = reviewPosition <= 1;
  inspectNextButton.disabled = reviewPosition >= reviewOrder.length;
  renderMatchBoundaryControl();

  document.querySelectorAll("[data-inspect-decision]").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.inspectDecision === decision));
  });

  renderNearby();
  renderAdjustments();

  inspectVideo.pause();
  inspectVideo.src = clip.video;
  inspectVideo.poster = clip.thumb;
  inspectVideo.load();
  inspectVideoFrame.dataset.orientation = clip.orientation;
  inspectVideoFrame.dataset.playing = "false";
  inspectPlayIcon.textContent = "▶";
}

function openInspect() {
  if (state.inspectOpen) return;
  saveCurrentPlayhead();
  stopPlayback();
  state.boardScrollTop = reviewBoard.scrollTop;
  state.inspectOpen = true;
  body.dataset.inspectOpen = "true";
  renderInspect();
  inspectDialog.showModal();
  document.querySelector("#close-inspect").focus();
}

function closeInspect() {
  if (!state.inspectOpen) return;
  saveCurrentPlayhead();
  stopReverse();
  inspectVideo.pause();
  state.inspectOpen = false;
  state.adjustOpen = false;
  body.dataset.inspectOpen = "false";
  inspectDialog.close();
  renderAll();
  requestAnimationFrame(() => {
    reviewBoard.scrollTop = state.boardScrollTop;
    const selectedCard = clipGrid.querySelector(
      `[data-index="${state.selectedIndex}"]`,
    );
    const boardRect = reviewBoard.getBoundingClientRect();
    const cardRect = selectedCard?.getBoundingClientRect();
    if (
      cardRect &&
      (cardRect.top < boardRect.top || cardRect.bottom > boardRect.bottom)
    ) {
      selectedCard.scrollIntoView({ block: "nearest", inline: "nearest" });
    }
    focusSelectedCard();
  });
  setStatus(`Returned to Review at ${currentClip().id}.`);
}

function focusSelectedCard() {
  clipGrid
    .querySelector(`[data-select-index="${state.selectedIndex}"]`)
    ?.focus({ preventScroll: true });
}

function setTrimBoundary(boundary) {
  if (!state.inspectOpen) return;
  const value = getAdjustment();
  const duration = inspectVideo.duration || currentClip().duration;
  const time = Math.max(0, Math.min(duration, inspectVideo.currentTime || 0));
  if (boundary === "in") {
    value.in = Math.min(time, value.out ?? duration);
  } else {
    value.out = Math.max(time, value.in ?? 0);
  }
  renderAdjustments();
  setStatus(`${currentClip().id} delivery ${boundary} set at ${formatTime(time, true)}.`);
}

function clearTrim() {
  const value = getAdjustment();
  value.in = null;
  value.out = null;
  renderAdjustments();
  setStatus(`${currentClip().id} trim cleared.`);
}

function resetColor() {
  const value = getAdjustment();
  value.preset = "neutral";
  value.exposure = 0;
  value.temperature = 0;
  value.saturation = 0;
  renderAdjustments();
  setStatus(`${currentClip().id} color reset.`);
}

function moveSpatial(key) {
  const cards = [...clipGrid.querySelectorAll(".clip-card")];
  const currentPosition = cards.findIndex(
    (card) => Number(card.dataset.index) === state.selectedIndex,
  );
  const current = cards[currentPosition];
  if (!current) return;
  if (key === "ArrowLeft") {
    const previous = cards[Math.max(0, currentPosition - 1)];
    if (previous && previous !== current) {
      selectClip(Number(previous.dataset.index), { focus: true });
    }
    return;
  }
  if (key === "ArrowRight") {
    const next = cards[Math.min(cards.length - 1, currentPosition + 1)];
    if (next && next !== current) {
      selectClip(Number(next.dataset.index), { focus: true });
    }
    return;
  }

  const currentRect = current.getBoundingClientRect();
  const currentX = currentRect.left + currentRect.width / 2;
  const currentY = currentRect.top + currentRect.height / 2;
  const direction = key === "ArrowUp" ? -1 : 1;
  const candidates = cards
    .map((card) => ({
      index: Number(card.dataset.index),
      rect: card.getBoundingClientRect(),
    }))
    .filter(({ rect }) => {
      const candidateY = rect.top + rect.height / 2;
      return direction < 0 ? candidateY < currentY - 8 : candidateY > currentY + 8;
    })
    .map(({ index, rect }) => {
      const candidateX = rect.left + rect.width / 2;
      const candidateY = rect.top + rect.height / 2;
      return {
        index,
        rowDistance: Math.abs(candidateY - currentY),
        columnDistance: Math.abs(candidateX - currentX),
      };
    })
    .sort((a, b) => {
      if (Math.abs(a.rowDistance - b.rowDistance) > 8) {
        return a.rowDistance - b.rowDistance;
      }
      return a.columnDistance - b.columnDistance;
    });

  if (candidates[0]) selectClip(candidates[0].index, { focus: true });
}

function isEditingTarget(target) {
  return (
    target instanceof HTMLInputElement ||
    target instanceof HTMLSelectElement ||
    target instanceof HTMLTextAreaElement ||
    target?.isContentEditable
  );
}

eventSelect.addEventListener("change", () => {
  saveCurrentPlayhead();
  stopReverse();
  state.eventKey = eventSelect.value;
  state.selectedIndex = nextUndecidedIndex(-1);
  state.adjustOpen = false;
  renderAll();
  reviewBoard.scrollTop = 0;
  setStatus(`${currentEvent().label} selected. ${remainingLabel.textContent} to review.`);
});

function applyOrganizationChange() {
  saveCurrentPlayhead();
  stopReverse();
  activeVideo()?.pause();
  renderAll();
  requestAnimationFrame(() => {
    clipGrid
      .querySelector(`[data-index="${state.selectedIndex}"]`)
      ?.scrollIntoView({ block: "nearest", inline: "nearest" });
  });
}

orderSelect.addEventListener("change", () => {
  state.orderMode = orderSelect.value;
  applyOrganizationChange();
  setStatus(`${orderLabel()} review order shown. ${currentClip().id} remains selected.`);
});

groupSelect.addEventListener("change", () => {
  state.groupMode = groupSelect.value;
  applyOrganizationChange();
  setStatus(
    state.groupMode === "none"
      ? `Grouping hidden. ${currentClip().id} remains selected.`
      : `${groupLabelForClip(currentClip())} is current. ${currentClip().id} remains selected.`,
  );
});

document.querySelector("#open-keys").addEventListener("click", () => keysDialog.showModal());
document.querySelector("#close-keys").addEventListener("click", () => keysDialog.close());
document.querySelector("#close-inspect").addEventListener("click", closeInspect);
inspectPreviousButton.addEventListener("click", () => moveInReviewOrder(-1));
inspectNextButton.addEventListener("click", () => moveInReviewOrder(1));
inspectPlay.addEventListener("click", togglePlayback);

matchBoundarySelect.addEventListener("change", () => {
  const action = matchBoundarySelect.value;
  if (action === "current") return;
  const clip = currentClip();
  const boundaries = matchBoundaries.get(state.eventKey);
  if (action === "add") boundaries.add(clip.capturePosition);
  if (action === "remove" && clip.capturePosition !== 1) {
    boundaries.delete(clip.capturePosition);
  }
  renderAll();
  renderInspect();
  setStatus(
    action === "add"
      ? `Match mark added at ${clip.id}. It applies forward in capture order.`
      : `Match mark removed at ${clip.id}. The prior match now continues.`,
  );
});

inspectRationale.addEventListener("input", () => {
  setRationale(currentClip(), inspectRationale.value);
});

inspectRationale.addEventListener("blur", () => {
  const rationale = inspectRationale.value.trim();
  setRationale(currentClip(), rationale);
  inspectRationale.value = rationale;
  setStatus(
    rationale
      ? `${currentClip().id} rationale saved.`
      : `${currentClip().id} has no operator rationale.`,
  );
});

inspectRationale.addEventListener("keydown", (event) => {
  if (event.key !== "Enter" && event.key !== "Escape") return;
  event.preventDefault();
  event.stopPropagation();
  inspectRationale.blur();
  document.querySelector('[data-inspect-decision="keep"]')?.focus();
});

document.querySelectorAll("[data-inspect-decision]").forEach((button) => {
  button.addEventListener("click", () => applyDecision(button.dataset.inspectDecision));
});

document.querySelectorAll("[data-transport]").forEach((button) => {
  button.addEventListener("click", () => controlPlayback(button.dataset.transport));
});

toggleAdjustButton.addEventListener("click", () => {
  state.adjustOpen = !state.adjustOpen;
  renderAdjustments();
  if (state.adjustOpen) {
    setStatus(`Trim and Color opened for ${currentClip().id}.`);
  }
});

document.querySelector("#set-in").addEventListener("click", () => setTrimBoundary("in"));
document.querySelector("#set-out").addEventListener("click", () => setTrimBoundary("out"));
document.querySelector("#clear-trim").addEventListener("click", clearTrim);
document.querySelector("#reset-color").addEventListener("click", resetColor);

colorInputs.preset.addEventListener("change", () => {
  getAdjustment().preset = colorInputs.preset.value;
  if (colorInputs.preset.value === "field") {
    getAdjustment().temperature = 12;
    getAdjustment().saturation = 6;
  } else if (colorInputs.preset.value === "shadows") {
    getAdjustment().exposure = 9;
  } else if (colorInputs.preset.value === "gym") {
    getAdjustment().temperature = -10;
    getAdjustment().saturation = 4;
  }
  renderAdjustments();
  setStatus(`${currentClip().id} preset changed to ${colorInputs.preset.selectedOptions[0].text}.`);
});

for (const key of ["exposure", "temperature", "saturation"]) {
  colorInputs[key].addEventListener("input", () => {
    getAdjustment()[key] = Number(colorInputs[key].value);
    colorOutputs[key].textContent = colorInputs[key].value;
    adjustSummary.textContent = adjustmentLabel() || "Adjusted";
    applyPreviewFilter();
  });
}

inspectScrubber.addEventListener("input", () => {
  const duration = inspectVideo.duration || currentClip().duration;
  inspectVideo.currentTime = (Number(inspectScrubber.value) / 100) * duration;
});

inspectVideo.addEventListener("loadedmetadata", () => {
  const saved = playheads.get(currentClip().key);
  if (Number.isFinite(saved)) inspectVideo.currentTime = Math.min(saved, inspectVideo.duration);
  inspectVideoFrame.dataset.orientation =
    inspectVideo.videoWidth > inspectVideo.videoHeight ? "landscape" : "portrait";
  renderTrim();
});

inspectVideo.addEventListener("timeupdate", () => {
  const duration = inspectVideo.duration || currentClip().duration;
  playheads.set(currentClip().key, inspectVideo.currentTime);
  inspectScrubber.value = String(duration ? (inspectVideo.currentTime / duration) * 100 : 0);
  inspectTime.textContent =
    `${formatTime(inspectVideo.currentTime, true)} / ${formatTime(duration, true)}`;
});

inspectVideo.addEventListener("play", updatePlayState);
inspectVideo.addEventListener("pause", updatePlayState);

inspectDialog.addEventListener("cancel", (event) => {
  event.preventDefault();
  closeInspect();
});

keysDialog.addEventListener("cancel", (event) => {
  event.preventDefault();
  keysDialog.close();
});

document.addEventListener("keydown", (event) => {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "z") {
    event.preventDefault();
    undoDecision();
    return;
  }

  if (event.metaKey || event.ctrlKey || event.altKey) return;

  if (keysDialog.open) {
    if (event.key === "Escape") {
      event.preventDefault();
      keysDialog.close();
    }
    return;
  }

  if (isEditingTarget(event.target)) return;

  const key = event.key;
  const lower = key.toLowerCase();

  if (key === "?") {
    event.preventDefault();
    keysDialog.showModal();
    return;
  }
  if (key === "Escape" && state.inspectOpen) {
    event.preventDefault();
    closeInspect();
    return;
  }
  if (key === "Enter" && !state.inspectOpen) {
    event.preventDefault();
    openInspect();
    return;
  }
  if (key === " ") {
    event.preventDefault();
    togglePlayback();
    return;
  }
  if (lower === "p" || lower === "h" || lower === "x") {
    event.preventDefault();
    applyDecision(lower === "p" ? "keep" : lower === "h" ? "highlight" : "reject");
    return;
  }
  if (lower === "u") {
    event.preventDefault();
    clearDecision();
    return;
  }
  if (lower === "n") {
    event.preventDefault();
    selectClip(nextUndecidedIndex(state.selectedIndex), { focus: !state.inspectOpen });
    setStatus(`${currentClip().id} is the next undecided clip.`);
    return;
  }
  if (lower === "t") {
    event.preventDefault();
    focusRationale();
    return;
  }
  if (lower === "j") {
    event.preventDefault();
    reverseShuttle();
    return;
  }
  if (lower === "k") {
    event.preventDefault();
    stopPlayback();
    return;
  }
  if (lower === "l") {
    event.preventDefault();
    forwardShuttle();
    return;
  }
  if (lower === "m") {
    event.preventDefault();
    const video = activeVideo();
    if (video) {
      video.muted = !video.muted;
      setStatus(video.muted ? "Audio muted." : "Audio unmuted.");
    }
    return;
  }
  if (state.inspectOpen && lower === "i") {
    event.preventDefault();
    setTrimBoundary("in");
    return;
  }
  if (state.inspectOpen && lower === "o") {
    event.preventDefault();
    setTrimBoundary("out");
    return;
  }
  if (state.inspectOpen && (key === "ArrowLeft" || key === "ArrowRight")) {
    event.preventDefault();
    stepFrame(key === "ArrowLeft" ? -1 : 1);
    return;
  }
  if (state.inspectOpen && (key === "ArrowUp" || key === "ArrowDown")) {
    event.preventDefault();
    moveInReviewOrder(key === "ArrowUp" ? -1 : 1);
    return;
  }
  if (!state.inspectOpen && key.startsWith("Arrow")) {
    event.preventDefault();
    moveSpatial(key);
  }
});

renderEventOptions();
renderAll();
