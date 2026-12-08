const frameQueue = document.querySelector('#frameQueue');
const frameImage = document.querySelector('#frameImage');
const frameSurface = document.querySelector('#frameSurface');
const boxLayer = document.querySelector('#boxLayer');
const previousFrame = document.querySelector('#previousFrame');
const nextFrame = document.querySelector('#nextFrame');
const timecode = document.querySelector('#timecode');
const phaseLabel = document.querySelector('#phaseLabel');
const peopleChecked = document.querySelector('#peopleChecked');
const lookalikesChecked = document.querySelector('#lookalikesChecked');
const verify = document.querySelector('#verify');
const skip = document.querySelector('#skip');
const status = document.querySelector('#status');
const labelButtons = [...document.querySelectorAll('[data-label]')];
const noBall = document.querySelector('#noBall');
const labels = document.querySelector('#labels');
const frameIdentity = document.querySelector('#frameIdentity');
const annotationTitle = document.querySelector('#annotationTitle');
const reviewState = document.querySelector('#reviewState');
const roleBadge = document.querySelector('#roleBadge');
const roleExplainer = document.querySelector('#roleExplainer');
const previousQueuePage = document.querySelector('#previousQueuePage');
const nextQueuePage = document.querySelector('#nextQueuePage');
const queuePageLabel = document.querySelector('#queuePageLabel');
const QUEUE_PAGE_SIZE = 60;

const state = {
  dataset: null,
  frames: [],
  index: 0,
  annotation: null,
  activeLabel: 'person',
  selectedObjectId: null,
  drag: null,
  filter: 'work',
  queuePage: 0,
};

function formatTime(seconds) {
  const value = Number.isFinite(seconds) ? seconds : 0;
  const minutes = Math.floor(value / 60);
  const remainder = value - minutes * 60;
  return `${String(minutes).padStart(2, '0')}:${remainder.toFixed(2).padStart(5, '0')}`;
}

function apiErrorMessage(error) {
  return error instanceof Error ? error.message : String(error);
}

async function fetchJson(url, options) {
  const response = await fetch(url, options);
  const document = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(document.error || `${response.status} ${response.statusText}`);
  return document;
}

function workStatuses() {
  if (!state.dataset) return ['unreviewed', 'needs-adjudication'];
  return state.dataset.role === 'verify'
    ? ['annotated', 'needs-adjudication']
    : ['unreviewed', 'needs-adjudication'];
}

function isReadOnly() {
  return state.filter === 'verified' || state.annotation?.review.status === 'verified';
}

async function loadDataset(preserveFrameId = null) {
  const dataset = await fetchJson('/api/dataset');
  state.dataset = dataset;
  const desiredStatuses =
    state.filter === 'verified' ? ['verified'] : workStatuses();
  state.frames = dataset.frames.filter(frame => desiredStatuses.includes(frame.status));
  document.querySelector('#datasetName').textContent = dataset.dataset_id;
  const verifiedCount = dataset.counts.verified || 0;
  const total = Object.values(dataset.split_counts).reduce((sum, value) => sum + value, 0);
  document.querySelector('#datasetProgress').textContent =
    `${verifiedCount} of ${total} independently verified`;
  document.querySelector('#workCount').textContent =
    workStatuses().reduce((sum, value) => sum + (dataset.counts[value] || 0), 0);
  document.querySelector('#verifiedCount').textContent = verifiedCount;
  document.querySelector('#trainCount').textContent = dataset.split_counts.train || 0;
  document.querySelector('#validationCount').textContent = dataset.split_counts.validation || 0;
  document.querySelector('#testCount').textContent = dataset.split_counts.test || 0;
  roleBadge.textContent = dataset.role;
  roleBadge.className = `split ${dataset.role === 'verify' ? 'split-verify' : 'split-train'}`;
  verify.firstChild.textContent =
    dataset.role === 'verify' ? 'Verify frame ' : 'Save annotation ';
  roleExplainer.textContent = dataset.role === 'verify'
    ? `Independent verification as ${dataset.actor}. Inspect every box; the server refuses self-verification.`
    : `Human annotation as ${dataset.actor}. Every saved box is human-created; suggestions cannot be laundered into labels.`;

  let nextIndex = 0;
  if (preserveFrameId) {
    const found = state.frames.findIndex(frame => frame.frame_id === preserveFrameId);
    if (found >= 0) nextIndex = found;
  }
  state.index = Math.min(nextIndex, Math.max(0, state.frames.length - 1));
  state.queuePage = Math.floor(state.index / QUEUE_PAGE_SIZE);
  renderQueue();
  if (state.frames.length) await loadFrame(state.index);
  else clearFrame();
}

function renderQueue() {
  frameQueue.replaceChildren();
  const pageCount = Math.max(1, Math.ceil(state.frames.length / QUEUE_PAGE_SIZE));
  state.queuePage = Math.max(0, Math.min(state.queuePage, pageCount - 1));
  const start = state.queuePage * QUEUE_PAGE_SIZE;
  const end = Math.min(state.frames.length, start + QUEUE_PAGE_SIZE);
  state.frames.slice(start, end).forEach((frame, offset) => {
    const index = start + offset;
    const item = document.createElement('li');
    item.classList.toggle('selected', index === state.index);
    item.tabIndex = 0;
    item.dataset.index = String(index);

    const thumb = document.createElement('img');
    thumb.className = 'thumb';
    thumb.src = frame.image_url;
    thumb.alt = '';
    thumb.loading = 'lazy';

    const copy = document.createElement('span');
    const name = document.createElement('strong');
    name.textContent = `${frame.clip_id} · ${formatTime(frame.time_s)}`;
    const detail = document.createElement('small');
    detail.textContent = `${frame.phase} · ${frame.event_alias} · ${frame.split}`;
    copy.append(name, detail);

    const count = document.createElement('i');
    count.textContent = String(frame.object_count);
    item.append(thumb, copy, count);
    item.addEventListener('click', () => loadFrame(index));
    item.addEventListener('keydown', event => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        loadFrame(index);
      }
    });
    frameQueue.append(item);
  });
  queuePageLabel.textContent = state.frames.length
    ? `${start + 1}–${end} of ${state.frames.length}`
    : '0 frames';
  previousQueuePage.disabled = state.queuePage === 0;
  nextQueuePage.disabled = state.queuePage >= pageCount - 1;
}

function clearFrame() {
  state.annotation = null;
  frameImage.removeAttribute('src');
  boxLayer.replaceChildren();
  labels.replaceChildren();
  frameIdentity.textContent = 'Queue complete';
  reviewState.textContent = 'no matching frames';
  status.textContent = state.filter === 'verified'
    ? 'No independently verified frames yet.'
    : 'No review or adjudication frames remain in this queue.';
  verify.disabled = true;
  previousFrame.disabled = true;
  nextFrame.disabled = true;
}

async function loadFrame(index) {
  if (!state.frames.length) return;
  state.index = Math.max(0, Math.min(index, state.frames.length - 1));
  state.selectedObjectId = null;
  const frame = state.frames[state.index];
  state.annotation = await fetchJson(`/api/annotation/${frame.frame_id}`);
  frameImage.src = frame.image_url;
  frameIdentity.textContent =
    `${frame.clip_id} · ${frame.phase} · ${state.index + 1} of ${state.frames.length}`;
  timecode.textContent = formatTime(frame.time_s);
  phaseLabel.textContent = `${frame.split} · ${frame.width}×${frame.height}`;
  reviewState.textContent = state.annotation.review.status;
  peopleChecked.checked = state.annotation.review.small_background_people_checked;
  lookalikesChecked.checked = state.annotation.review.ball_lookalikes_checked;
  noBall.checked = state.annotation.no_volleyball_visible;
  previousFrame.disabled = state.index === 0;
  nextFrame.disabled = state.index === state.frames.length - 1;
  [...frameQueue.children].forEach((item, itemIndex) => {
    item.classList.toggle('selected', Number(item.dataset.index) === state.index);
  });
  const desiredQueuePage = Math.floor(state.index / QUEUE_PAGE_SIZE);
  if (desiredQueuePage !== state.queuePage) {
    state.queuePage = desiredQueuePage;
    renderQueue();
  }
  renderObjects();
  refreshChecks();
  if (window.matchMedia('(min-width: 1051px)').matches) {
    frameQueue.querySelector(`[data-index="${state.index}"]`)
      ?.scrollIntoView({ block: 'nearest' });
  }
}

function objectClass(label) {
  return label === 'volleyball' ? 'ball' : 'person';
}

function renderObjects() {
  boxLayer.replaceChildren();
  labels.replaceChildren();
  if (!state.annotation) return;

  state.annotation.objects.forEach(object => {
    const box = document.createElement('button');
    box.className = `box ${objectClass(object.label)}`;
    box.classList.toggle('selected', object.id === state.selectedObjectId);
    box.style.left = `${object.bbox.x * 100}%`;
    box.style.top = `${object.bbox.y * 100}%`;
    box.style.width = `${object.bbox.width * 100}%`;
    box.style.height = `${object.bbox.height * 100}%`;
    box.dataset.objectId = object.id;
    box.type = 'button';
    box.setAttribute('aria-label', `Select ${object.label} annotation`);
    const badge = document.createElement('span');
    badge.textContent = `${object.label} · human`;
    box.append(badge);
    box.addEventListener('pointerdown', event => event.stopPropagation());
    box.addEventListener('click', event => {
      event.stopPropagation();
      state.selectedObjectId = object.id;
      renderObjects();
    });
    boxLayer.append(box);

    const row = document.createElement('li');
    row.classList.toggle('selected', object.id === state.selectedObjectId);
    const swatch = document.createElement('span');
    swatch.className = `swatch ${objectClass(object.label)}`;
    const label = document.createElement('strong');
    label.textContent = object.label;
    const provenance = document.createElement('small');
    provenance.textContent = 'human';
    const remove = document.createElement('button');
    remove.type = 'button';
    remove.textContent = '×';
    remove.setAttribute('aria-label', `Remove ${object.label}`);
    remove.addEventListener('click', () => removeObject(object.id));
    row.addEventListener('click', () => {
      state.selectedObjectId = object.id;
      renderObjects();
    });
    row.append(swatch, label, provenance, remove);
    labels.append(row);
  });
  annotationTitle.textContent =
    `${state.annotation.objects.length} human label${state.annotation.objects.length === 1 ? '' : 's'}`;
}

function removeObject(objectId) {
  if (!state.annotation || isReadOnly()) return;
  state.annotation.objects = state.annotation.objects.filter(object => object.id !== objectId);
  if (state.selectedObjectId === objectId) state.selectedObjectId = null;
  renderObjects();
  refreshChecks();
}

function pointInLayer(event) {
  const rect = boxLayer.getBoundingClientRect();
  return {
    x: Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width)),
    y: Math.max(0, Math.min(1, (event.clientY - rect.top) / rect.height)),
  };
}

function drawDraft(current) {
  document.querySelector('.box.draft')?.remove();
  if (!state.drag) return;
  const x = Math.min(state.drag.start.x, current.x);
  const y = Math.min(state.drag.start.y, current.y);
  const width = Math.abs(current.x - state.drag.start.x);
  const height = Math.abs(current.y - state.drag.start.y);
  const box = document.createElement('div');
  box.className = `box ${objectClass(state.activeLabel)} draft`;
  box.style.left = `${x * 100}%`;
  box.style.top = `${y * 100}%`;
  box.style.width = `${width * 100}%`;
  box.style.height = `${height * 100}%`;
  boxLayer.append(box);
}

boxLayer.addEventListener('pointerdown', event => {
  if (!state.annotation || isReadOnly() || event.button !== 0) return;
  state.drag = { start: pointInLayer(event), pointerId: event.pointerId };
  boxLayer.setPointerCapture(event.pointerId);
  drawDraft(state.drag.start);
});

boxLayer.addEventListener('pointermove', event => {
  if (!state.drag || event.pointerId !== state.drag.pointerId) return;
  drawDraft(pointInLayer(event));
});

boxLayer.addEventListener('pointerup', event => {
  if (!state.drag || event.pointerId !== state.drag.pointerId || !state.annotation) return;
  const end = pointInLayer(event);
  const x = Math.min(state.drag.start.x, end.x);
  const y = Math.min(state.drag.start.y, end.y);
  const width = Math.abs(end.x - state.drag.start.x);
  const height = Math.abs(end.y - state.drag.start.y);
  state.drag = null;
  document.querySelector('.box.draft')?.remove();
  if (width < 0.005 || height < 0.005) return;
  const object = {
    id: `${state.activeLabel}-${crypto.randomUUID()}`,
    label: state.activeLabel,
    bbox: { x, y, width, height },
    provenance: 'human',
  };
  state.annotation.objects.push(object);
  state.selectedObjectId = object.id;
  if (object.label === 'volleyball') {
    noBall.checked = false;
    state.annotation.no_volleyball_visible = false;
  }
  renderObjects();
  refreshChecks();
});

function refreshChecks() {
  if (!state.annotation) {
    verify.disabled = true;
    return;
  }
  const readOnly = isReadOnly();
  peopleChecked.disabled = readOnly;
  lookalikesChecked.disabled = readOnly;
  noBall.disabled = readOnly;
  skip.disabled = readOnly;
  labelButtons.forEach(button => { button.disabled = readOnly; });
  boxLayer.classList.toggle('read-only', readOnly);
  const remaining = [peopleChecked, lookalikesChecked].filter(check => !check.checked).length;
  const ballConflict = noBall.checked &&
    state.annotation.objects.some(object => object.label === 'volleyball');
  verify.disabled = remaining > 0 || ballConflict || readOnly;
  if (ballConflict) {
    status.textContent = 'Remove volleyball boxes or clear “No volleyball visible.”';
  } else if (remaining) {
    status.textContent =
      `${remaining} review check${remaining === 1 ? '' : 's'} remain${remaining === 1 ? 's' : ''}.`;
  } else if (readOnly) {
    status.textContent = 'Verified labels are read-only.';
  } else if (state.dataset?.role === 'verify') {
    status.textContent = 'Ready for independent verification.';
  } else {
    status.textContent = 'Ready to save the human annotation.';
  }
}

[peopleChecked, lookalikesChecked].forEach(check => check.addEventListener('change', () => {
  if (!state.annotation) return;
  state.annotation.review.small_background_people_checked = peopleChecked.checked;
  state.annotation.review.ball_lookalikes_checked = lookalikesChecked.checked;
  refreshChecks();
}));

labelButtons.forEach(button => button.addEventListener('click', () => {
  state.activeLabel = button.dataset.label;
  labelButtons.forEach(candidate => candidate.classList.toggle('active', candidate === button));
  document.querySelector('#drawHint').textContent =
    `Drag to add a ${button.dataset.label} box · saved labels are human-created`;
}));

noBall.addEventListener('change', () => {
  if (!state.annotation) return;
  if (noBall.checked) {
    state.annotation.objects = state.annotation.objects.filter(
      object => object.label !== 'volleyball',
    );
    state.selectedObjectId = null;
  }
  state.annotation.no_volleyball_visible = noBall.checked;
  renderObjects();
  refreshChecks();
});

async function saveCurrent(nextStatus) {
  if (!state.annotation) return;
  state.annotation.review.status = nextStatus;
  state.annotation.review.small_background_people_checked = peopleChecked.checked;
  state.annotation.review.ball_lookalikes_checked = lookalikesChecked.checked;
  state.annotation.no_volleyball_visible = noBall.checked;
  verify.disabled = true;
  skip.disabled = true;
  status.textContent = 'Saving locally…';
  try {
    const frameId = state.annotation.frame_id;
    await fetchJson(`/api/annotation/${frameId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(state.annotation),
    });
    status.textContent =
      nextStatus === 'needs-adjudication' ? 'Queued for adjudication.' : 'Saved locally.';
    await loadDataset();
  } catch (error) {
    status.textContent = `Could not save: ${apiErrorMessage(error)}`;
    refreshChecks();
  } finally {
    skip.disabled = isReadOnly();
  }
}

verify.addEventListener('click', () => {
  if (!verify.disabled) saveCurrent(state.dataset?.role === 'verify' ? 'verified' : 'annotated');
});
skip.addEventListener('click', () => saveCurrent('needs-adjudication'));
previousFrame.addEventListener('click', () => loadFrame(state.index - 1));
nextFrame.addEventListener('click', () => loadFrame(state.index + 1));
previousQueuePage.addEventListener('click', () => {
  if (state.queuePage <= 0) return;
  state.queuePage -= 1;
  renderQueue();
  loadFrame(state.queuePage * QUEUE_PAGE_SIZE);
});
nextQueuePage.addEventListener('click', () => {
  const pageCount = Math.ceil(state.frames.length / QUEUE_PAGE_SIZE);
  if (state.queuePage >= pageCount - 1) return;
  state.queuePage += 1;
  renderQueue();
  loadFrame(state.queuePage * QUEUE_PAGE_SIZE);
});

document.querySelector('#workFilter').addEventListener('click', async () => {
  state.filter = 'work';
  document.querySelector('#workFilter').classList.add('active');
  document.querySelector('#verifiedFilter').classList.remove('active');
  await loadDataset();
});
document.querySelector('#verifiedFilter').addEventListener('click', async () => {
  state.filter = 'verified';
  document.querySelector('#verifiedFilter').classList.add('active');
  document.querySelector('#workFilter').classList.remove('active');
  await loadDataset();
});

document.addEventListener('keydown', event => {
  const tag = event.target?.tagName?.toLowerCase();
  if (tag === 'input' || tag === 'textarea') return;
  if (event.key.toLowerCase() === 'p') labelButtons[0].click();
  if (event.key.toLowerCase() === 'b') labelButtons[1].click();
  if (event.key.toLowerCase() === 'j' && !previousFrame.disabled) previousFrame.click();
  if (event.key.toLowerCase() === 'k' && !nextFrame.disabled) nextFrame.click();
  if ((event.key === 'Delete' || event.key === 'Backspace') && state.selectedObjectId) {
    event.preventDefault();
    removeObject(state.selectedObjectId);
  }
  if (event.key === 'Enter' && !verify.disabled) verify.click();
});

loadDataset().catch(error => {
  status.textContent =
    `Could not load the private dataset: ${apiErrorMessage(error)}. Start annotation_server.py, not a generic file server.`;
  frameIdentity.textContent = 'Local annotation server unavailable';
  verify.disabled = true;
});
