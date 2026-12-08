const query = new URLSearchParams(window.location.search);
const initialMode = query.get("state") || "default";

const state = {
  decision: "undecided",
  orderFeedbackSaved: false,
  corrections: initialMode === "empty-queue"
    ? []
    : [{
        id: "candidate-0001",
        frame: "SAMPLE-009 · 00:05.20",
        summary: "Volleyball marker moved",
      }],
  correctionDraft: new Set(),
  failNextSave: initialMode === "save-failure",
  packaged: false,
};

const orderDialog = document.querySelector("#order-dialog");
const correctionDialog = document.querySelector("#correction-dialog");
const packageDialog = document.querySelector("#package-dialog");
const statusMessage = document.querySelector("#status-message");
const correctionStage = document.querySelector("#correction-stage");
const saveCorrectionButton = document.querySelector("#save-correction");
const correctionError = document.querySelector("#correction-error");
const correctionSelectionCount = document.querySelector("#correction-selection-count");

function setStatus(message) {
  statusMessage.textContent = message;
}

function openDialog(dialog) {
  if (!dialog.open) dialog.showModal();
}

function closeDialog(dialog) {
  if (dialog.open) dialog.close();
}

function pluralize(count, singular, plural = `${singular}s`) {
  return count === 1 ? singular : plural;
}

function renderDecision() {
  document.querySelector("#decision-state").textContent =
    state.decision === "undecided"
      ? "Undecided"
      : state.decision[0].toUpperCase() + state.decision.slice(1);
  document.querySelectorAll("[data-decision]").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.decision === state.decision));
  });
}

function renderQueue() {
  const count = state.packaged ? 0 : state.corrections.length;
  document.querySelector("#queue-count").textContent = String(count);
  document.querySelector("#queue-title").lastChild.textContent =
    ` ${pluralize(count, "correction")} ready`;
  const packageButton = document.querySelector("#open-package");
  packageButton.disabled = count === 0;
  document.querySelector("#queue-note").textContent = state.packaged
    ? state.corrections.length === 1
      ? "1 saved record remains unchanged in local history."
      : `${state.corrections.length} saved records remain unchanged in local history.`
    : count === 0
      ? "No saved corrections are waiting for package review."
      : "Saved corrections need a separate local review before training.";
}

function resetOrderDialog() {
  document.querySelector("#order-form-body").hidden = false;
  document.querySelector("#order-complete").hidden = true;
  document.querySelector("#save-order-feedback").hidden = false;
  document.querySelector("#done-order-feedback").hidden = true;
  document.querySelector("#save-order-feedback").disabled = true;
  document.querySelector("#order-form").reset();
}

function renderCorrectionDraft() {
  const choices = state.correctionDraft;
  correctionStage.dataset.person = String(choices.has("person"));
  correctionStage.dataset.volleyball = String(choices.has("volleyball"));
  correctionStage.dataset.pose = String(choices.has("pose"));
  document.querySelectorAll("[data-correction]").forEach((button) => {
    const selected = choices.has(button.dataset.correction);
    button.setAttribute("aria-pressed", String(selected));
    const labels = {
      person: selected ? "Remove added person" : "Add missed person",
      volleyball: selected ? "Restore volleyball marker" : "Move volleyball marker",
      pose: selected ? "Restore pose status" : "Mark pose not usable",
    };
    button.textContent = labels[button.dataset.correction];
  });
  saveCorrectionButton.disabled = choices.size === 0;
  correctionSelectionCount.textContent = choices.size === 0
    ? "Choose at least one correction"
    : `${choices.size} ${pluralize(choices.size, "change")} selected`;
}

function resetCorrectionDialog() {
  state.correctionDraft.clear();
  document.querySelector("#correction-note").value = "";
  document.querySelector("#correction-form-body").hidden = false;
  document.querySelector("#correction-complete").hidden = true;
  document.querySelector("#save-correction").hidden = false;
  document.querySelector("#done-correction").hidden = true;
  correctionSelectionCount.hidden = false;
  correctionError.hidden = true;
  renderCorrectionDraft();
}

function saveCorrection() {
  if (state.correctionDraft.size === 0) return;
  if (state.failNextSave) {
    state.failNextSave = false;
    correctionError.hidden = false;
    setStatus("Correction was not saved. Selections remain available for retry.");
    return;
  }

  const labels = {
    person: "Missed person added",
    volleyball: "Volleyball marker moved",
    pose: "Pose marked not usable",
  };
  const summary = [...state.correctionDraft].map((key) => labels[key]).join("; ");
  state.corrections.push({
    id: `candidate-${String(state.corrections.length + 1).padStart(4, "0")}`,
    frame: "SAMPLE-014 · 00:08.40",
    summary,
  });
  state.packaged = false;
  correctionError.hidden = true;
  document.querySelector("#correction-form-body").hidden = true;
  document.querySelector("#correction-complete").hidden = false;
  document.querySelector("#save-correction").hidden = true;
  document.querySelector("#done-correction").hidden = false;
  correctionSelectionCount.hidden = true;
  renderQueue();
  setStatus("Correction saved on this Mac. It was not uploaded.");
}

function renderPackage() {
  const count = state.corrections.length;
  const frames = new Set(state.corrections.map((record) => record.frame)).size;
  document.querySelector("#package-frame-count").textContent = String(frames);
  document.querySelector("#package-record-count").textContent = String(count);
  document.querySelector("#package-record-list").innerHTML = state.corrections
    .map((record) => `
      <li>
        <span><strong>${record.id}</strong><small>${record.frame}</small></span>
        <span>${record.summary}</span>
      </li>
    `)
    .join("");
  document.querySelector("#package-body").hidden = false;
  document.querySelector("#package-complete").hidden = true;
  document.querySelector("#create-package").hidden = false;
  document.querySelector("#done-package").hidden = true;
}

document.querySelectorAll("[data-decision]").forEach((button) => {
  button.addEventListener("click", () => {
    state.decision = button.dataset.decision;
    renderDecision();
    setStatus(`${button.textContent} saved as the Review decision. Analysis feedback is unchanged.`);
  });
});

document.querySelectorAll(".nearby-card").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".nearby-card").forEach((item) => {
      const selected = item === button;
      item.classList.toggle("is-selected", selected);
      if (selected) item.setAttribute("aria-current", "true");
      else item.removeAttribute("aria-current");
    });
    setStatus(`${button.dataset.clip} selected. Prototype content remains on the generated sample frame.`);
  });
});

document.querySelector("#open-order-feedback").addEventListener("click", () => {
  resetOrderDialog();
  openDialog(orderDialog);
});

document.querySelectorAll('input[name="order-reason"]').forEach((radio) => {
  radio.addEventListener("change", () => {
    document.querySelector("#save-order-feedback").disabled = false;
  });
});

document.querySelector("#order-form").addEventListener("submit", (event) => {
  event.preventDefault();
  state.orderFeedbackSaved = true;
  document.querySelector("#order-form-body").hidden = true;
  document.querySelector("#order-complete").hidden = false;
  document.querySelector("#save-order-feedback").hidden = true;
  document.querySelector("#done-order-feedback").hidden = false;
  setStatus("Order feedback saved locally. The correction queue did not change.");
});

document.querySelector("#open-correction").addEventListener("click", () => {
  resetCorrectionDialog();
  openDialog(correctionDialog);
});

document.querySelectorAll("[data-correction]").forEach((button) => {
  button.addEventListener("click", () => {
    const key = button.dataset.correction;
    if (state.correctionDraft.has(key)) state.correctionDraft.delete(key);
    else state.correctionDraft.add(key);
    correctionError.hidden = true;
    renderCorrectionDraft();
  });
});

saveCorrectionButton.addEventListener("click", saveCorrection);
document.querySelector("#retry-correction").addEventListener("click", saveCorrection);

document.querySelector("#open-package").addEventListener("click", () => {
  renderPackage();
  openDialog(packageDialog);
});

document.querySelector("#create-package").addEventListener("click", () => {
  state.packaged = true;
  document.querySelector("#package-body").hidden = true;
  document.querySelector("#package-complete").hidden = false;
  document.querySelector("#create-package").hidden = true;
  document.querySelector("#done-package").hidden = false;
  renderQueue();
  setStatus("Local package prepared in the prototype. Nothing was written or uploaded.");
});

document.querySelectorAll("[data-close-dialog]").forEach((button) => {
  button.addEventListener("click", () => closeDialog(button.closest("dialog")));
});

document.querySelector("#prototype-state").value = initialMode;
document.querySelector("#prototype-state").addEventListener("change", (event) => {
  const value = event.target.value;
  const suffix = value === "default" ? "" : `?state=${value}`;
  window.location.assign(`${window.location.pathname}${suffix}`);
});

renderDecision();
renderQueue();
