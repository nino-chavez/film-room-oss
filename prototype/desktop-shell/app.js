const destinations = {
  ingest: {
    eyebrow: "Ingest · New event",
    title: "Add footage",
    consequence:
      "Choose a local source, name its event, and intentionally prepare it for Review.",
    fixture: "Ingest interior placeholder",
    rail: "Source",
    primary: "Choose footage",
    utility: "Prepare locally",
    scope: "New event · draft",
  },
  review: {
    eyebrow: "Review · Current event",
    title: "Review clips",
    consequence:
      "Footage remains primary. Play, decide, and open Inspect only when precision is needed.",
    fixture: "Approved Review interior boundary",
    rail: "Current order",
    primary: "Footage and decisions",
    utility: "Clip work",
    scope: "event",
  },
  deliver: {
    eyebrow: "Deliver · Current event",
    title: "Prepare a local output",
    consequence:
      "Choose one recipient output, inspect its exact membership, then generate it locally.",
    fixture: "Approved Deliver interior boundary",
    rail: "Outputs",
    primary: "Exact manifest",
    utility: "Output settings",
    scope: "event",
  },
  handoff: {
    eyebrow: "Handoff · Current event",
    title: "Prepare work for an editor",
    consequence:
      "Choose where editing continues, inspect one exact package, then build it locally.",
    fixture: "Approved Handoff design boundary",
    rail: "Editing continues",
    primary: "Exact package",
    utility: "Package settings",
    scope: "event",
  },
  library: {
    eyebrow: "Library · All events",
    title: "Find clips across events",
    consequence:
      "Browse and preview without changing the working event until Open in Review is explicit.",
    fixture: "Unapproved Library interior placeholder",
    rail: "Browse",
    primary: "Results",
    utility: "Selected clip",
    scope: "All events",
  },
  settings: {
    eyebrow: "Settings · This Mac",
    title: "Configure local folders and output identity",
    consequence:
      "Context is preserved. Saving settings is outside this shell-only candidate.",
    fixture: "Unapproved Settings interior placeholder",
    rail: "This Mac",
    primary: "Configuration",
    utility: "Save consequence",
    scope: "context",
  },
  help: {
    eyebrow: "Help · Local guide",
    title: "Find an answer or recover safely",
    consequence:
      "Context is preserved. Reading Help changes no footage, decisions, settings, or files.",
    fixture: "Unapproved Help interior placeholder",
    rail: "Topics",
    primary: "Current answer",
    utility: "Return context",
    scope: "context",
  },
};

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];

const workflowButtons = $$("#workflow-nav [data-destination]");
const libraryButton = $("#library-button");
const destinationSelect = $("#prototype-destination");
const activitySelect = $("#prototype-activity");
const eventSelect = $("#event-select");
const eventField = $("#event-field");
const fixedScope = $("#fixed-scope");
const taskTitle = $("#task-title");
const workspaceFixture = $("#workspace-fixture");
const returnContext = $("#return-context");
const activityToggle = $("#activity-toggle");
const activityPanel = $("#activity-panel");
const keysDialog = $("#keys-dialog");

let currentDestination = "ingest";
let contextOrigin = "ingest";
let activityOrigin = "ingest";
let lastUtilityInvoker = null;

function labelFor(destination) {
  return destination.charAt(0).toUpperCase() + destination.slice(1);
}

function currentEventName() {
  return eventSelect.selectedOptions[0]?.textContent || "Event One 2026";
}

function scopeText(destination = currentDestination) {
  const scope = destinations[destination].scope;
  if (scope === "event") return currentEventName();
  if (scope === "context") {
    const originScope = destinations[contextOrigin].scope;
    return originScope === "event"
      ? `${labelFor(contextOrigin)} · ${currentEventName()}`
      : `${labelFor(contextOrigin)} · ${destinations[contextOrigin].scope}`;
  }
  return scope;
}

function updateActiveDestination(destination) {
  workflowButtons.forEach((button) => {
    if (button.dataset.destination === destination) {
      button.setAttribute("aria-current", "page");
    } else {
      button.removeAttribute("aria-current");
    }
  });

  if (destination === "library") {
    libraryButton.setAttribute("aria-current", "page");
  } else {
    libraryButton.removeAttribute("aria-current");
  }
}

function updateScope(destination) {
  const scope = destinations[destination].scope;
  const eventScoped = scope === "event";
  eventField.hidden = !eventScoped;
  fixedScope.hidden = eventScoped;
  $("#scope-kicker").textContent = eventScoped ? "Event" : "Scope";

  if (!eventScoped) fixedScope.textContent = scopeText(destination);
  $("#fixture-scope").textContent = scopeText(destination);
}

function updateReturn(destination) {
  const contextual = destination === "settings" || destination === "help";
  returnContext.hidden = !contextual;
  if (!contextual) return;

  const originLabel = labelFor(contextOrigin);
  const originScope = destinations[contextOrigin].scope === "event"
    ? currentEventName()
    : destinations[contextOrigin].scope;
  returnContext.textContent = `Return to ${originLabel} · ${originScope}`;
}

function updateFixture(destination) {
  const state = destinations[destination];
  $("#task-eyebrow").textContent = state.eyebrow;
  taskTitle.textContent = state.title;
  $("#task-consequence").textContent = state.consequence;
  $("#fixture-title").textContent = state.fixture;
  $("#fixture-rail-title").textContent = state.rail;
  $("#fixture-primary-title").textContent = state.primary;
  $("#fixture-utility-title").textContent = state.utility;
  workspaceFixture.dataset.destination = destination;
  destinationSelect.value = destination;
  updateScope(destination);
  updateReturn(destination);
  document.title = `Film Room — ${labelFor(destination)} shell fixture`;
}

function setDestination(destination, options = {}) {
  if (!destinations[destination]) return;

  const previous = currentDestination;
  if (
    (destination === "settings" || destination === "help") &&
    previous !== "settings" &&
    previous !== "help"
  ) {
    contextOrigin = previous;
  }

  currentDestination = destination;
  updateActiveDestination(destination);
  updateFixture(destination);

  if (options.focus !== false) taskTitle.focus({ preventScroll: true });
  $("#live-status").textContent =
    `${labelFor(destination)} open. Scope: ${scopeText(destination)}.`;
}

function openContextUtility(destination, invoker) {
  lastUtilityInvoker = invoker;
  setDestination(destination);
}

function returnToContext() {
  const destination = contextOrigin;
  setDestination(destination);
  lastUtilityInvoker?.focus();
  lastUtilityInvoker = null;
}

function setActivityOpen(open, options = {}) {
  activityPanel.hidden = !open;
  activityToggle.setAttribute("aria-expanded", String(open));
  activityToggle.lastElementChild.textContent = open ? "▾" : "▴";

  if (open) {
    activityOrigin = currentDestination;
    $("#activity-title").focus({ preventScroll: true });
    if (activitySelect.value !== "attention") activitySelect.value = "expanded";
  } else if (options.restoreFocus !== false) {
    activitySelect.value = activityToggle.dataset.state === "attention"
      ? "attention"
      : activityToggle.dataset.state === "idle" ? "idle" : "running";
    activityToggle.focus({ preventScroll: true });
  } else if (activitySelect.value === "expanded") {
    activitySelect.value = activityToggle.dataset.state === "idle"
      ? "idle"
      : "running";
  }
}

function setActivityState(state) {
  if (state === "attention") {
    activityToggle.dataset.state = "attention";
    $("#activity-summary").textContent =
      "Needs attention · Editor package stopped · preserved work available";
    setActivityOpen(false, { restoreFocus: false });
  } else if (state === "idle") {
    activityToggle.dataset.state = "idle";
    $("#activity-summary").textContent = "No active work · recent history available";
    setActivityOpen(false, { restoreFocus: false });
  } else if (state === "expanded") {
    activityToggle.dataset.state = "running";
    $("#activity-summary").textContent = `Prepare footage · Running · 63 / 138 · from ${labelFor(activityOrigin)}`;
    setActivityOpen(true, { restoreFocus: false });
  } else {
    activityToggle.dataset.state = "running";
    $("#activity-summary").textContent = "Prepare footage · Running · 63 / 138";
    setActivityOpen(false, { restoreFocus: false });
  }
}

function isEditable(target) {
  return Boolean(
    target.closest("input, textarea, select, [contenteditable='true']"),
  );
}

function openKeys() {
  if (!keysDialog.open) keysDialog.showModal();
}

workflowButtons.forEach((button) => {
  button.addEventListener("click", () => {
    setDestination(button.dataset.destination);
  });
});

libraryButton.addEventListener("click", () => setDestination("library"));

$("#settings-button").addEventListener("click", (event) => {
  openContextUtility("settings", event.currentTarget);
});

$("#help-button").addEventListener("click", (event) => {
  openContextUtility("help", event.currentTarget);
});

returnContext.addEventListener("click", returnToContext);

eventSelect.addEventListener("change", () => {
  updateFixture(currentDestination);
  $("#live-status").textContent =
    `${currentEventName()} is now the shared working event for Review, Deliver, and Handoff.`;
});

destinationSelect.addEventListener("change", () => {
  setDestination(destinationSelect.value);
});

activitySelect.addEventListener("change", () => {
  setActivityState(activitySelect.value);
});

activityToggle.addEventListener("click", () => {
  setActivityOpen(activityToggle.getAttribute("aria-expanded") !== "true");
});

$("#activity-close").addEventListener("click", () => setActivityOpen(false));
$("#keys-button").addEventListener("click", openKeys);

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    if (keysDialog.open) {
      keysDialog.close();
      $("#keys-button").focus();
      return;
    }
    if (!activityPanel.hidden) {
      event.preventDefault();
      setActivityOpen(false);
    }
    return;
  }

  if (isEditable(event.target)) return;

  const modified = event.metaKey || event.ctrlKey;
  if (modified && !event.altKey) {
    const shortcuts = {
      "1": "ingest",
      "2": "review",
      "3": "deliver",
      "4": "handoff",
      "5": "library",
    };

    if (shortcuts[event.key]) {
      event.preventDefault();
      setDestination(shortcuts[event.key]);
      return;
    }

    if (event.key === ",") {
      event.preventDefault();
      openContextUtility("settings", $("#settings-button"));
      return;
    }

    if (
      event.key === "?" ||
      (event.code === "Slash" && event.shiftKey)
    ) {
      event.preventDefault();
      openContextUtility("help", $("#help-button"));
      return;
    }
  }

  if (!modified && event.key === "?") {
    event.preventDefault();
    openKeys();
  }
});

const query = new URLSearchParams(window.location.search);
const fixture = query.get("fixture");
const fixtureDestinations = {
  "ingest-draft": "ingest",
  "shared-event": "review",
  "library-all-events": "library",
  "contextual-return": "settings",
  "activity-attention": "review",
};

setDestination(fixtureDestinations[fixture] || "ingest", { focus: false });
if (fixture === "activity-attention") {
  activitySelect.value = "attention";
  setActivityState("attention");
}
