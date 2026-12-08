const events = {
  jpo: {
    label: "JPO",
    total: 138,
    reviewedBase: 53,
    clips: [
      ["C2260", 4.0, "keep"],
      ["C2261", 5.5, null],
      ["C2262", 12.0, null],
      ["C2263", 13.5, null],
      ["C2265", 8.0, "highlight"],
      ["C2266", 9.5, "keep"],
      ["C2268", 7.0, null],
      ["C2269", 5.5, null],
      ["C2270", 8.5, "reject"],
      ["C2271", 6.5, null],
      ["C2273", 9.0, null],
      ["C2274", 8.0, null],
      ["C2276", 6.0, "highlight"],
      ["C2277", 10.5, null],
      ["C2278", 7.5, null],
      ["C2279", 6.5, null],
      ["C2280", 15.0, null],
      ["C2282", 8.5, "keep"],
      ["C2283", 11.0, null],
      ["C2284", 11.0, null],
      ["C2285", 14.5, "reject"],
      ["C2287", 8.0, null],
      ["C2289", 15.0, "highlight"],
      ["C2290", 9.5, null],
    ],
  },
  bellPepper: {
    label: "Bell Pepper",
    total: 113,
    reviewedBase: 41,
    clips: [
      ["C1786", 9.0, "keep"],
      ["C1788", 8.5, null],
      ["C1792", 10.0, null],
      ["C1796", 8.0, "highlight"],
      ["C1798", 7.5, null],
      ["C1800", 9.5, null],
      ["C1801", 8.0, "reject"],
      ["C1803", 10.5, null],
      ["C1804", 9.0, "keep"],
      ["C1806", 7.0, null],
      ["C1807", 8.5, null],
      ["C1808", 11.0, null],
      ["C1809", 9.5, null],
      ["C1812", 8.0, "highlight"],
      ["C1814", 10.0, null],
      ["C1816", 7.5, null],
      ["C1817", 11.0, null],
      ["C1821", 22.03, "keep"],
      ["C1822", 5.5, null],
      ["C1823", 21.53, null],
      ["C1824", 4.0, "reject"],
      ["C1827", 22.53, null],
      ["C1830", 14.5, "highlight"],
      ["C1831", 19.03, null],
    ],
  },
};

for (const [eventKey, event] of Object.entries(events)) {
  event.clips = event.clips.map(([id, duration, initialDecision], index) => ({
    id,
    duration,
    initialDecision,
    thumb: `../../../data/thumbs/${eventKey === "jpo" ? "jpo" : "bell-pepper-2026"}/${id}.jpg`,
    video: `../../../data/proxies/${eventKey === "jpo" ? "jpo" : "bell-pepper-2026"}/${id}.mp4`,
    eventPosition: index + 1,
  }));
}

const decisions = new Map();
const adjustments = new Map();
const undoStack = [];
const speeds = [1, 2, 4, 8];

const state = {
  eventKey: "jpo",
  selectedIndex: 1,
  view: "grid",
  shuttleDirection: null,
  shuttleSpeedIndex: 0,
  playAttempt: 0,
  reverseFrame: 0,
  reverseLastTime: 0,
};

const body = document.body;
const eventSelect = document.querySelector("#event-select");
const progress = document.querySelector("#review-progress");
const progressLabel = document.querySelector("#progress-label");
const contextProgress = document.querySelector("#context-progress");
const clipGrid = document.querySelector("#clip-grid");
const gridView = document.querySelector("#grid-view");
const detailView = document.querySelector("#detail-view");
const filmstripList = document.querySelector("#filmstrip-list");
const filmstripPosition = document.querySelector("#filmstrip-position");
const video = document.querySelector("#review-video");
const videoStage = document.querySelector("#video-stage");
const stagePlay = document.querySelector("#stage-play");
const playIcon = document.querySelector("#play-icon");
const timeDisplay = document.querySelector("#time-display");
const monitorClip = document.querySelector("#monitor-clip");
const monitorEvent = document.querySelector("#monitor-event");
const monitorDecision = document.querySelector("#monitor-decision");
const monitorDuration = document.querySelector("#monitor-duration");
const selectedPosition = document.querySelector("#selected-position");
const selectedClip = document.querySelector("#selected-clip");
const decisionInstruction = document.querySelector("#decision-instruction");
const nextAction = document.querySelector("#next-action");
const statusMessage = document.querySelector("#status-message");
const adjustPanel = document.querySelector("#adjust-panel");
const adjustClip = document.querySelector("#adjust-clip");
const openAdjust = document.querySelector("#open-adjust");
const trimSummary = document.querySelector("#trim-summary");
const trimTrack = document.querySelector("#trim-track");
const keysDialog = document.querySelector("#keys-dialog");

const rangeInputs = {
  exposure: document.querySelector("#exposure"),
  temperature: document.querySelector("#temperature"),
  saturation: document.querySelector("#saturation"),
  contrast: document.querySelector("#contrast"),
};

const rangeOutputs = {
  exposure: document.querySelector("#exposure-value"),
  temperature: document.querySelector("#temperature-value"),
  saturation: document.querySelector("#saturation-value"),
  contrast: document.querySelector("#contrast-value"),
};

function currentEvent() {
  return events[state.eventKey];
}

function currentClip() {
  return currentEvent().clips[state.selectedIndex];
}

function clipKey(clip = currentClip()) {
  return `${state.eventKey}:${clip.id}`;
}

function getDecision(clip = currentClip()) {
  return decisions.has(clipKey(clip))
    ? decisions.get(clipKey(clip))
    : clip.initialDecision;
}

function titleCase(value) {
  return value ? `${value[0].toUpperCase()}${value.slice(1)}` : "Undecided";
}

function formatTime(seconds, withHundredths = true) {
  const safeSeconds = Number.isFinite(seconds) ? Math.max(0, seconds) : 0;
  const minutes = Math.floor(safeSeconds / 60);
  const remaining = safeSeconds - minutes * 60;
  const fixed = withHundredths ? remaining.toFixed(2) : Math.floor(remaining).toString();
  const padded = remaining < 10 ? `0${fixed}` : fixed;
  return `${String(minutes).padStart(2, "0")}:${padded}`;
}

function reviewedCount() {
  const event = currentEvent();
  const reviewDelta = event.clips.reduce((delta, clip) => {
    const wasReviewed = Boolean(clip.initialDecision);
    const isReviewed = Boolean(getDecision(clip));
    return delta + Number(isReviewed) - Number(wasReviewed);
  }, 0);
  return Math.max(0, Math.min(event.total, event.reviewedBase + reviewDelta));
}

function undecidedCount() {
  return Math.max(0, currentEvent().total - reviewedCount());
}

function setStatus(message) {
  statusMessage.textContent = message;
}

function renderEventOptions() {
  eventSelect.replaceChildren(
    ...Object.entries(events).map(([key, event]) => {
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
  progress.max = total;
  progress.value = reviewed;
  progressLabel.textContent = `${reviewed} of ${total} reviewed`;
  contextProgress.textContent = `${undecidedCount()} left`;
}

function renderGrid() {
  const event = currentEvent();
  clipGrid.replaceChildren(
    ...event.clips.map((clip, index) => {
      const decision = getDecision(clip);
      const button = document.createElement("button");
      button.type = "button";
      button.className = "clip-cell";
      button.dataset.index = String(index);
      button.dataset.decision = decision || "undecided";
      button.setAttribute("role", "gridcell");
      button.setAttribute("aria-selected", String(index === state.selectedIndex));
      button.setAttribute(
        "aria-label",
        `${clip.id}, ${formatTime(clip.duration, false)}, ${decision || "undecided"}`,
      );
      button.tabIndex = index === state.selectedIndex ? 0 : -1;
      button.innerHTML = `
        <span class="clip-image-wrap">
          <img class="clip-image" src="${clip.thumb}" alt="" loading="eager">
          <span class="clip-status">${decision ? titleCase(decision) : ""}</span>
          <span class="clip-duration">${formatTime(clip.duration, false)}</span>
        </span>
        <span class="clip-meta">
          <strong>${clip.id}</strong>
          <span class="clip-order">${String(index + 1).padStart(2, "0")}</span>
        </span>
      `;
      button.addEventListener("click", () => selectClip(index, { focusGrid: true }));
      button.addEventListener("dblclick", () => setView("detail"));
      return button;
    }),
  );
}

function renderFilmstrip() {
  const event = currentEvent();
  filmstripPosition.textContent = `${state.selectedIndex + 1} / ${event.total}`;
  filmstripList.replaceChildren(
    ...event.clips.map((clip, index) => {
      const decision = getDecision(clip);
      const button = document.createElement("button");
      button.type = "button";
      button.className = "filmstrip-cell";
      button.dataset.index = String(index);
      button.setAttribute("aria-current", String(index === state.selectedIndex));
      button.setAttribute(
        "aria-label",
        `${clip.id}, ${decision || "undecided"}${index === state.selectedIndex ? ", current clip" : ""}`,
      );
      button.innerHTML = `
        <img src="${clip.thumb}" alt="" loading="eager">
        <span><b>${clip.id}</b><em>${decision ? titleCase(decision) : "Undecided"}</em></span>
      `;
      button.addEventListener("click", () => selectClip(index));
      return button;
    }),
  );
  const selected = filmstripList.querySelector('[aria-current="true"]');
  selected?.scrollIntoView({ block: "nearest" });
}

function renderDecisionDock() {
  const clip = currentClip();
  const decision = getDecision(clip);
  selectedPosition.textContent = `Clip ${state.selectedIndex + 1} of ${currentEvent().total}`;
  selectedClip.textContent = clip.id;
  decisionInstruction.textContent = decision
    ? `${titleCase(decision)} · choose another or press U to clear`
    : "Undecided · a choice moves to the next clip";
  nextAction.textContent = decision ? "Next: change or move on" : "Next: first undecided";

  document.querySelectorAll(".decision-actions [data-decision]").forEach((button) => {
    const active = button.dataset.decision === decision;
    button.setAttribute("aria-pressed", String(active));
  });
}

function defaultAdjustment() {
  return {
    inPoint: 0,
    outPoint: null,
    exposure: 0,
    temperature: 0,
    saturation: 0,
    contrast: 0,
    preset: "neutral",
  };
}

function getAdjustment(clip = currentClip()) {
  const key = clipKey(clip);
  if (!adjustments.has(key)) adjustments.set(key, defaultAdjustment());
  return adjustments.get(key);
}

function renderAdjustment() {
  const clip = currentClip();
  const adjustment = getAdjustment(clip);
  const duration = Number.isFinite(video.duration) ? video.duration : clip.duration;
  const outPoint = adjustment.outPoint ?? duration;
  adjustClip.textContent = clip.id;

  const hasTrim = adjustment.inPoint > 0.001 || outPoint < duration - 0.001;
  trimSummary.textContent = hasTrim
    ? `${formatTime(adjustment.inPoint)} – ${formatTime(outPoint)}`
    : "Full clip";

  const inPercent = duration ? (adjustment.inPoint / duration) * 100 : 0;
  const outPercent = duration ? (outPoint / duration) * 100 : 100;
  trimTrack.style.setProperty("--trim-in", `${Math.max(0, Math.min(100, inPercent))}%`);
  trimTrack.style.setProperty("--trim-out", `${Math.max(0, Math.min(100, outPercent))}%`);

  for (const [name, input] of Object.entries(rangeInputs)) {
    input.value = String(adjustment[name]);
    rangeOutputs[name].textContent = adjustment[name] > 0 ? `+${adjustment[name]}` : adjustment[name];
  }
  document.querySelector("#color-preset").value = adjustment.preset;
  applyVideoLook(adjustment);
  renderTrimOverlay(adjustment, duration);
}

function renderTrimOverlay(adjustment = getAdjustment(), duration = video.duration) {
  const safeDuration = Number.isFinite(duration) && duration > 0 ? duration : currentClip().duration;
  const outPoint = adjustment.outPoint ?? safeDuration;
  const inPercent = (adjustment.inPoint / safeDuration) * 100;
  const outPercent = (outPoint / safeDuration) * 100;
  const inShade = document.querySelector(".trim-shade-in");
  const outShade = document.querySelector(".trim-shade-out");
  const inMark = document.querySelector(".trim-mark-in");
  const outMark = document.querySelector(".trim-mark-out");

  inShade.style.width = `${Math.max(0, Math.min(100, inPercent))}%`;
  outShade.style.width = `${Math.max(0, Math.min(100, 100 - outPercent))}%`;
  inMark.style.left = `${Math.max(0, Math.min(100, inPercent))}%`;
  outMark.style.left = `${Math.max(0, Math.min(100, outPercent))}%`;
  inMark.dataset.label = "I";
  outMark.dataset.label = "O";
  inMark.style.display = adjustment.inPoint > 0.001 ? "block" : "none";
  outMark.style.display = outPoint < safeDuration - 0.001 ? "block" : "none";
}

function applyVideoLook(adjustment) {
  const brightness = 1 + adjustment.exposure / 100;
  const saturation = 1 + adjustment.saturation / 100;
  const contrast = 1 + adjustment.contrast / 100;
  const hue = adjustment.temperature * -0.08;
  video.style.filter = `brightness(${brightness}) saturate(${saturation}) contrast(${contrast}) hue-rotate(${hue}deg)`;
}

function renderMonitor({ loadVideo = false } = {}) {
  const clip = currentClip();
  const decision = getDecision(clip);
  monitorClip.textContent = clip.id;
  monitorEvent.textContent = currentEvent().label;
  monitorDecision.textContent = titleCase(decision);
  monitorDecision.dataset.state = decision || "undecided";
  monitorDuration.textContent = formatTime(clip.duration);
  video.setAttribute("aria-label", `${clip.id} from ${currentEvent().label}`);
  video.poster = clip.thumb;

  if (loadVideo && !video.src.endsWith(clip.video.replace("../../../", "/"))) {
    stopShuttle();
    video.src = clip.video;
    video.load();
  }

  renderFilmstrip();
  renderAdjustment();
  updateTimeDisplay();
}

function renderAll({ loadVideo = false } = {}) {
  renderProgress();
  renderGrid();
  renderDecisionDock();
  if (state.view === "detail") renderMonitor({ loadVideo });
}

function selectClip(index, { focusGrid = false, announce = true } = {}) {
  const event = currentEvent();
  const bounded = Math.max(0, Math.min(event.clips.length - 1, index));
  const changed = bounded !== state.selectedIndex;
  state.selectedIndex = bounded;
  renderAll({ loadVideo: changed || state.view === "detail" });

  if (focusGrid && state.view === "grid") {
    clipGrid.querySelector(`[data-index="${bounded}"]`)?.focus({ preventScroll: true });
  }

  if (announce) {
    const clip = currentClip();
    setStatus(`${clip.id} selected · ${getDecision(clip) ? titleCase(getDecision(clip)) : "undecided"}.`);
  }
}

function setView(view) {
  if (!["grid", "detail"].includes(view)) return;
  state.view = view;
  body.dataset.view = view;
  gridView.hidden = view !== "grid";
  detailView.hidden = view !== "detail";

  document.querySelectorAll("[data-view-target]").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.viewTarget === view));
  });

  if (view === "detail") {
    renderMonitor({ loadVideo: true });
    setStatus(`${currentClip().id} open in Detail · press P, H, or X to decide.`);
  } else {
    closeAdjustment();
    stopShuttle();
    renderGrid();
    requestAnimationFrame(() => {
      clipGrid.querySelector(`[data-index="${state.selectedIndex}"]`)?.focus({ preventScroll: true });
    });
    setStatus(`Grid open · ${currentClip().id} selected.`);
  }
}

function nextUndecidedIndex(startAt = state.selectedIndex + 1) {
  const clips = currentEvent().clips;
  for (let offset = 0; offset < clips.length; offset += 1) {
    const index = (startAt + offset) % clips.length;
    if (!getDecision(clips[index])) return index;
  }
  return -1;
}

function applyDecision(decision) {
  const clip = currentClip();
  const key = clipKey(clip);
  const previous = getDecision(clip);
  if (previous === decision) {
    const next = nextUndecidedIndex();
    if (next >= 0 && next !== state.selectedIndex) selectClip(next, { announce: false });
    setStatus(`${clip.id} is already ${titleCase(decision)} · moved to the next undecided clip.`);
    return;
  }

  undoStack.push({
    eventKey: state.eventKey,
    index: state.selectedIndex,
    key,
    hadOverride: decisions.has(key),
    previousOverride: decisions.get(key),
    previousResolved: previous,
  });
  decisions.set(key, decision);

  const next = nextUndecidedIndex();
  renderAll({ loadVideo: false });
  if (next >= 0 && next !== state.selectedIndex) {
    selectClip(next, { announce: false });
    setStatus(`${clip.id} marked ${titleCase(decision)} · moved to ${currentClip().id}.`);
  } else {
    setStatus(`${clip.id} marked ${titleCase(decision)} · all loaded clips are decided.`);
  }
}

function clearDecision() {
  const clip = currentClip();
  const key = clipKey(clip);
  const previous = getDecision(clip);
  if (!previous) {
    setStatus(`${clip.id} is already undecided.`);
    return;
  }

  undoStack.push({
    eventKey: state.eventKey,
    index: state.selectedIndex,
    key,
    hadOverride: decisions.has(key),
    previousOverride: decisions.get(key),
    previousResolved: previous,
  });
  decisions.set(key, null);
  renderAll({ loadVideo: false });
  setStatus(`${clip.id} returned to Undecided.`);
}

function undoLastDecision() {
  const action = undoStack.pop();
  if (!action) {
    setStatus("Nothing to undo.");
    return;
  }

  state.eventKey = action.eventKey;
  eventSelect.value = action.eventKey;
  if (action.hadOverride) decisions.set(action.key, action.previousOverride);
  else decisions.delete(action.key);
  state.selectedIndex = action.index;
  renderAll({ loadVideo: state.view === "detail" });
  setStatus(
    `${currentClip().id} decision undone · ${action.previousResolved ? `restored ${titleCase(action.previousResolved)}` : "undecided again"}.`,
  );
}

function moveClip(delta) {
  const length = currentEvent().clips.length;
  selectClip((state.selectedIndex + delta + length) % length, { announce: false });
  setStatus(`${currentClip().id} selected · ${getDecision() ? titleCase(getDecision()) : "undecided"}.`);
}

function stopShuttle() {
  state.playAttempt += 1;
  if (state.reverseFrame) cancelAnimationFrame(state.reverseFrame);
  state.reverseFrame = 0;
  state.reverseLastTime = 0;
  state.shuttleDirection = null;
  state.shuttleSpeedIndex = 0;
  video.pause();
  video.playbackRate = 1;
  updatePlaybackState();
}

function startPlayback() {
  const attempt = ++state.playAttempt;
  video.play().catch(() => {
    if (attempt !== state.playAttempt) return;
    state.shuttleDirection = null;
    state.shuttleSpeedIndex = 0;
    updatePlaybackState();
    setStatus("Playback could not start.");
  });
}

function togglePlay() {
  if (state.reverseFrame) stopShuttle();
  if (video.paused) {
    if (video.ended || video.currentTime >= video.duration - 0.02) video.currentTime = 0;
    state.shuttleDirection = "forward";
    state.shuttleSpeedIndex = 0;
    video.playbackRate = 1;
    startPlayback();
  } else {
    stopShuttle();
  }
  updatePlaybackState();
}

function forwardShuttle() {
  if (state.reverseFrame) {
    cancelAnimationFrame(state.reverseFrame);
    state.reverseFrame = 0;
  }
  state.shuttleSpeedIndex =
    state.shuttleDirection === "forward"
      ? Math.min(speeds.length - 1, state.shuttleSpeedIndex + 1)
      : 0;
  state.shuttleDirection = "forward";
  video.playbackRate = speeds[state.shuttleSpeedIndex];
  if (video.ended || video.currentTime >= video.duration - 0.02) video.currentTime = 0;
  startPlayback();
  setStatus(`Forward shuttle ${speeds[state.shuttleSpeedIndex]}×.`);
  updatePlaybackState();
}

function reverseTick(timestamp) {
  if (state.shuttleDirection !== "reverse") return;
  if (!state.reverseLastTime) state.reverseLastTime = timestamp;
  const elapsed = Math.min(0.1, (timestamp - state.reverseLastTime) / 1000);
  state.reverseLastTime = timestamp;
  const nextTime = video.currentTime - elapsed * speeds[state.shuttleSpeedIndex];
  video.currentTime = nextTime <= 0 ? Math.max(0, video.duration - 0.04) : nextTime;
  state.reverseFrame = requestAnimationFrame(reverseTick);
}

function reverseShuttle() {
  video.pause();
  state.shuttleSpeedIndex =
    state.shuttleDirection === "reverse"
      ? Math.min(speeds.length - 1, state.shuttleSpeedIndex + 1)
      : 0;
  state.shuttleDirection = "reverse";
  state.reverseLastTime = 0;
  if (state.reverseFrame) cancelAnimationFrame(state.reverseFrame);
  state.reverseFrame = requestAnimationFrame(reverseTick);
  setStatus(`Reverse shuttle ${speeds[state.shuttleSpeedIndex]}×.`);
  updatePlaybackState();
}

function stepFrame(direction) {
  stopShuttle();
  const duration = Number.isFinite(video.duration) ? video.duration : currentClip().duration;
  video.currentTime = Math.max(0, Math.min(duration, video.currentTime + direction / 30));
  setStatus(`${direction < 0 ? "Previous" : "Next"} frame · ${formatTime(video.currentTime)}.`);
}

function updatePlaybackState() {
  const playing = !video.paused || state.shuttleDirection === "reverse";
  stagePlay.hidden = playing;
  stagePlay.setAttribute("aria-label", playing ? "Pause selected clip" : "Play selected clip");
  playIcon.textContent = playing ? "Ⅱ" : "▶";
}

function updateTimeDisplay() {
  const duration = Number.isFinite(video.duration) ? video.duration : currentClip().duration;
  timeDisplay.value = `${formatTime(video.currentTime)} / ${formatTime(duration)}`;
  timeDisplay.textContent = timeDisplay.value;
}

function setTrimPoint(which) {
  if (state.view !== "detail") return;
  const adjustment = getAdjustment();
  const duration = Number.isFinite(video.duration) ? video.duration : currentClip().duration;
  const current = Math.max(0, Math.min(duration, video.currentTime));

  if (which === "in") {
    const out = adjustment.outPoint ?? duration;
    adjustment.inPoint = Math.min(current, Math.max(0, out - 1 / 30));
    setStatus(`${currentClip().id} in set to ${formatTime(adjustment.inPoint)}.`);
  } else {
    adjustment.outPoint = Math.max(current, adjustment.inPoint + 1 / 30);
    setStatus(`${currentClip().id} out set to ${formatTime(adjustment.outPoint)}.`);
  }
  renderAdjustment();
}

function clearTrim() {
  const adjustment = getAdjustment();
  adjustment.inPoint = 0;
  adjustment.outPoint = null;
  renderAdjustment();
  setStatus(`${currentClip().id} trim cleared.`);
}

function openAdjustment() {
  if (state.view !== "detail") {
    setView("detail");
  }
  body.dataset.adjusting = "true";
  adjustPanel.hidden = false;
  openAdjust.setAttribute("aria-expanded", "true");
  renderAdjustment();
  setStatus(`Trim & Color open for ${currentClip().id} · source footage stays untouched.`);
}

function closeAdjustment() {
  body.dataset.adjusting = "false";
  adjustPanel.hidden = true;
  openAdjust.setAttribute("aria-expanded", "false");
}

function gridColumnCount() {
  const columns = getComputedStyle(clipGrid).gridTemplateColumns;
  return Math.max(1, columns.split(" ").filter(Boolean).length);
}

function moveGridSelection(key) {
  const columns = gridColumnCount();
  const deltas = {
    ArrowLeft: -1,
    ArrowRight: 1,
    ArrowUp: -columns,
    ArrowDown: columns,
  };
  const delta = deltas[key];
  if (!delta) return;
  selectClip(state.selectedIndex + delta, { focusGrid: true, announce: false });
  setStatus(`${currentClip().id} selected.`);
}

function isEditableTarget(target) {
  return (
    target instanceof HTMLInputElement ||
    target instanceof HTMLSelectElement ||
    target instanceof HTMLTextAreaElement ||
    target?.isContentEditable
  );
}

function handleKeydown(event) {
  if (keysDialog.open) {
    if (event.key === "Escape") keysDialog.close();
    return;
  }

  if (event.key === "?" && !isEditableTarget(event.target)) {
    event.preventDefault();
    keysDialog.showModal();
    return;
  }

  if (isEditableTarget(event.target)) return;

  const key = event.key.toLowerCase();
  const hasCommandModifier = event.metaKey || event.ctrlKey || event.altKey;
  if (
    key === "z" &&
    (event.metaKey || event.ctrlKey) &&
    !event.altKey &&
    !event.shiftKey
  ) {
    event.preventDefault();
    undoLastDecision();
    return;
  }
  if (hasCommandModifier) return;

  if (key === "g") {
    event.preventDefault();
    setView("grid");
    return;
  }
  if (key === "d") {
    event.preventDefault();
    setView("detail");
    return;
  }

  if (key === "p") {
    event.preventDefault();
    applyDecision("keep");
    return;
  }
  if (key === "h") {
    event.preventDefault();
    applyDecision("highlight");
    return;
  }
  if (key === "r" || key === "x") {
    event.preventDefault();
    applyDecision("reject");
    return;
  }
  if (key === "u") {
    event.preventDefault();
    clearDecision();
    return;
  }
  if (key === "n") {
    event.preventDefault();
    const next = nextUndecidedIndex();
    if (next >= 0) selectClip(next);
    else setStatus("All loaded clips are decided.");
    return;
  }

  if (state.view === "grid") {
    if (["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(event.key)) {
      event.preventDefault();
      moveGridSelection(event.key);
    } else if (event.key === "Enter") {
      event.preventDefault();
      setView("detail");
    }
    return;
  }

  if (event.key === "ArrowUp" || event.key === "ArrowDown") {
    event.preventDefault();
    moveClip(event.key === "ArrowUp" ? -1 : 1);
    return;
  }
  if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
    event.preventDefault();
    stepFrame(event.key === "ArrowLeft" ? -1 : 1);
    return;
  }
  if (event.code === "Space") {
    const target = event.target;
    if (target instanceof HTMLButtonElement && !target.dataset.transport && target !== stagePlay) return;
    event.preventDefault();
    togglePlay();
    return;
  }
  if (key === "j") {
    event.preventDefault();
    reverseShuttle();
  } else if (key === "k") {
    event.preventDefault();
    stopShuttle();
    setStatus("Playback stopped.");
  } else if (key === "l") {
    event.preventDefault();
    forwardShuttle();
  } else if (key === "i") {
    event.preventDefault();
    setTrimPoint("in");
  } else if (key === "o") {
    event.preventDefault();
    setTrimPoint("out");
  } else if (key === "m") {
    event.preventDefault();
    video.muted = !video.muted;
    setStatus(video.muted ? "Audio muted." : "Audio on.");
  } else if (event.key === "Escape" && body.dataset.adjusting === "true") {
    event.preventDefault();
    closeAdjustment();
    setStatus("Trim & Color closed.");
  }
}

eventSelect.addEventListener("change", () => {
  state.eventKey = eventSelect.value;
  const firstUndecided = currentEvent().clips.findIndex((clip) => !getDecision(clip));
  state.selectedIndex = firstUndecided >= 0 ? firstUndecided : 0;
  closeAdjustment();
  setView("grid");
  renderAll();
  setStatus(`${currentEvent().label} selected · ${undecidedCount()} clips left to review.`);
});

document.querySelectorAll("[data-view-target]").forEach((button) => {
  button.addEventListener("click", () => setView(button.dataset.viewTarget));
});

document.querySelectorAll(".decision-actions [data-decision]").forEach((button) => {
  button.addEventListener("click", () => applyDecision(button.dataset.decision));
});

document.querySelectorAll("[data-move]").forEach((button) => {
  button.addEventListener("click", () => moveClip(Number(button.dataset.move)));
});

document.querySelectorAll("[data-transport]").forEach((button) => {
  button.addEventListener("click", () => {
    const action = button.dataset.transport;
    if (action === "reverse") reverseShuttle();
    if (action === "stop") {
      stopShuttle();
      setStatus("Playback stopped.");
    }
    if (action === "play") togglePlay();
    if (action === "forward") forwardShuttle();
  });
});

video.addEventListener("loadedmetadata", () => {
  const adjustment = getAdjustment();
  if (adjustment.outPoint && adjustment.outPoint > video.duration) adjustment.outPoint = null;
  renderAdjustment();
  updateTimeDisplay();
});
video.addEventListener("timeupdate", updateTimeDisplay);
video.addEventListener("durationchange", updateTimeDisplay);
video.addEventListener("play", updatePlaybackState);
video.addEventListener("pause", updatePlaybackState);
video.addEventListener("ended", () => {
  video.currentTime = getAdjustment().inPoint || 0;
  stopShuttle();
  setStatus(`${currentClip().id} ended · press Space to replay.`);
});
video.addEventListener("click", togglePlay);
stagePlay.addEventListener("click", togglePlay);
videoStage.addEventListener("dblclick", () => {
  if (document.fullscreenElement) document.exitFullscreen();
  else videoStage.requestFullscreen?.();
});

openAdjust.addEventListener("click", () => {
  if (body.dataset.adjusting === "true") closeAdjustment();
  else openAdjustment();
});
document.querySelector("#close-adjust").addEventListener("click", closeAdjustment);
document.querySelector("#set-in").addEventListener("click", () => setTrimPoint("in"));
document.querySelector("#set-out").addEventListener("click", () => setTrimPoint("out"));
document.querySelector("#clear-trim").addEventListener("click", clearTrim);

for (const [name, input] of Object.entries(rangeInputs)) {
  input.addEventListener("input", () => {
    const adjustment = getAdjustment();
    adjustment[name] = Number(input.value);
    adjustment.preset = "neutral";
    rangeOutputs[name].textContent = adjustment[name] > 0 ? `+${adjustment[name]}` : adjustment[name];
    document.querySelector("#color-preset").value = "neutral";
    applyVideoLook(adjustment);
    setStatus(`${currentClip().id} ${name} ${rangeOutputs[name].textContent}.`);
  });
}

document.querySelector("#color-preset").addEventListener("change", (event) => {
  const presets = {
    neutral: { exposure: 0, temperature: 0, saturation: 0, contrast: 0 },
    field: { exposure: 4, temperature: 10, saturation: 6, contrast: 4 },
    shadows: { exposure: 8, temperature: 2, saturation: 0, contrast: -8 },
    gym: { exposure: 4, temperature: -8, saturation: -3, contrast: 6 },
  };
  const adjustment = getAdjustment();
  Object.assign(adjustment, presets[event.target.value], { preset: event.target.value });
  renderAdjustment();
  setStatus(`${currentClip().id} preset ${event.target.selectedOptions[0].textContent} applied.`);
});

document.querySelector("#reset-color").addEventListener("click", () => {
  const adjustment = getAdjustment();
  Object.assign(adjustment, {
    exposure: 0,
    temperature: 0,
    saturation: 0,
    contrast: 0,
    preset: "neutral",
  });
  renderAdjustment();
  setStatus(`${currentClip().id} color reset.`);
});

document.querySelector("#open-keys").addEventListener("click", () => keysDialog.showModal());
document.querySelector("#close-keys").addEventListener("click", () => keysDialog.close());
keysDialog.addEventListener("click", (event) => {
  if (event.target === keysDialog) keysDialog.close();
});
document.addEventListener("keydown", handleKeydown);

renderEventOptions();
renderAll();
setView("grid");
