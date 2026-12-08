const $ = selector => document.querySelector(selector);
const $$ = selector => [...document.querySelectorAll(selector)];
const PAGE_SIZE = 50;
const HAS_POINTER_EVENTS = typeof window.PointerEvent === 'function';
const START_EVENT = HAS_POINTER_EVENTS ? 'pointerdown' : 'mousedown';
const MOVE_EVENT = HAS_POINTER_EVENTS ? 'pointermove' : 'mousemove';
const END_EVENT = HAS_POINTER_EVENTS ? 'pointerup' : 'mouseup';
const POSE_POINTS = ['left_shoulder', 'right_shoulder', 'left_wrist', 'right_wrist'];
const POSE_INCOMPLETE_REASON = 'pose points incomplete';
const EMPTY_ATTESTATION = {
  policy_version: 'frv-ontology/2',
  checked_all_people: false,
  checked_small_background_people: false,
  checked_ball_and_lookalikes: false,
  checked_pose_targets: false,
  checked_ignore_regions: false,
};

const elements = {
  queue: $('#frameQueue'),
  image: $('#frameImage'),
  wrap: $('#canvasWrap'),
  space: $('#canvasSpace'),
  surface: $('#frameSurface'),
  layer: $('#boxLayer'),
  status: $('#status'),
  submit: $('#submitAttempt'),
  labels: $('#labels'),
  mobile: $('#mobileBoundary'),
  inspectorScroll: $('#inspectorScroll'),
  dockFrameProgress: $('#dockFrameProgress'),
  dockIssueCount: $('#dockIssueCount'),
};

const state = {
  dataset: null,
  frames: [],
  filtered: [],
  index: 0,
  page: 0,
  view: null,
  draft: null,
  tool: 'person',
  selected: null,
  selectedPosePoint: null,
  activePoint: null,
  clickAnchor: null,
  drag: null,
  dirty: false,
  undo: [],
  redo: [],
  referenceAttempt: null,
  referenceLabel: null,
  adjudicationSeed: 'primary',
  adjudicationSeedLabel: 'A',
  baseline: null,
  zoomMode: 'fit',
  draftRevision: 0,
};

let draftSaveTimer = null;
let draftSaveChain = Promise.resolve();
const privateImageCache = new Map();

function clone(value) {
  return JSON.parse(JSON.stringify(value));
}

function emptyDraft() {
  return {
    objects: [],
    scene_state: null,
    ball_state: null,
    pose_labels: [],
    non_targets: [],
    ignore_regions: [],
    attestation: clone(EMPTY_ATTESTATION),
  };
}

function draftFromAttempt(attempt, preserveAttestation = false) {
  if (!attempt) return emptyDraft();
  const draft = {};
  for (const key of ['objects', 'scene_state', 'ball_state', 'pose_labels', 'non_targets', 'ignore_regions']) {
    draft[key] = clone(attempt[key]);
  }
  draft.attestation = preserveAttestation
    ? clone(attempt.attestation)
    : clone(EMPTY_ATTESTATION);
  return draft;
}

function currentFrame() {
  return state.filtered[state.index] || null;
}

function isMobileBrowseOnly() {
  return window.matchMedia('(max-width: 599px)').matches;
}

function isResolved() {
  return ['independently-verified', 'adjudicated'].includes(state.view?.workflow?.state);
}

function isEditable() {
  return Boolean(currentFrame()?.eligible && !isResolved() && !isMobileBrowseOnly());
}

function formatTime(seconds) {
  const value = Number.isFinite(seconds) ? seconds : 0;
  const minutes = Math.floor(value / 60);
  return `${String(minutes).padStart(2, '0')}:${(value - minutes * 60).toFixed(2).padStart(5, '0')}`;
}

function renderZoom(preserveCenter = true) {
  if (!state.view || !elements.wrap.clientWidth || !elements.wrap.clientHeight) {
    return;
  }
  const oldWidth = Math.max(1, elements.wrap.scrollWidth);
  const oldHeight = Math.max(1, elements.wrap.scrollHeight);
  const centerX = (elements.wrap.scrollLeft + elements.wrap.clientWidth / 2) / oldWidth;
  const centerY = (elements.wrap.scrollTop + elements.wrap.clientHeight / 2) / oldHeight;
  const frame = state.view.frame;
  const availableWidth = Math.max(1, elements.wrap.clientWidth - 16);
  const availableHeight = Math.max(1, elements.wrap.clientHeight - 16);
  const fitScale = Math.min(
    availableWidth / frame.width,
    availableHeight / frame.height,
  );
  const scale = state.zoomMode === 'native'
    ? 1
    : state.zoomMode === 'double'
      ? fitScale * 2
      : fitScale;
  const displayWidth = Math.max(1, Math.round(frame.width * scale));
  const displayHeight = Math.max(1, Math.round(frame.height * scale));
  elements.surface.style.width = `${displayWidth}px`;
  elements.surface.style.height = `${displayHeight}px`;
  elements.space.style.width = `${Math.max(elements.wrap.clientWidth, displayWidth)}px`;
  elements.space.style.height = `${Math.max(elements.wrap.clientHeight, displayHeight)}px`;
  $('#zoomLabel').textContent = `${scale.toFixed(2)} screen px / source px`;
  for (const [id, mode] of [
    ['zoomFit', 'fit'],
    ['zoomDouble', 'double'],
    ['zoomNative', 'native'],
  ]) {
    $(`#${id}`).setAttribute('aria-pressed', String(state.zoomMode === mode));
  }
  requestAnimationFrame(() => {
    const nextCenterX = preserveCenter ? centerX : 0.5;
    const nextCenterY = preserveCenter ? centerY : 0.5;
    elements.wrap.scrollLeft =
      nextCenterX * elements.wrap.scrollWidth - elements.wrap.clientWidth / 2;
    elements.wrap.scrollTop =
      nextCenterY * elements.wrap.scrollHeight - elements.wrap.clientHeight / 2;
  });
}

function setZoom(mode, preserveCenter = true) {
  state.zoomMode = mode;
  renderZoom(preserveCenter);
}

async function fetchJson(url, options) {
  const response = await fetch(url, options);
  const document = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(document.error || `${response.status} ${response.statusText}`);
  return document;
}

async function imageSource(url) {
  if (!window.FILM_ROOM_CAMPAIGN?.remote) return url;
  if (!privateImageCache.has(url)) {
    privateImageCache.set(url, fetch(url).then(async response => {
      if (!response.ok) throw new Error(`frame image ${response.status}`);
      return URL.createObjectURL(await response.blob());
    }));
  }
  return privateImageCache.get(url);
}

async function assignImageSource(image, url) {
  try {
    image.src = await imageSource(url);
  } catch (error) {
    setStatus(`Could not load a private frame: ${error.message}`);
  }
}

function setStatus(message, kind = 'normal') {
  elements.status.textContent = message;
  elements.status.dataset.kind = kind;
}

function revealInspectorTarget(selector, focus = false) {
  const target = $(selector);
  if (!target) return;
  target.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  if (focus) target.focus({ preventScroll: true });
}

function revealSelectedMark() {
  requestAnimationFrame(() => revealInspectorTarget('#selectionPanel'));
}

function beforeLeaving() {
  if (window.FILM_ROOM_CAMPAIGN?.remote) {
    if (state.dirty) scheduleDraftSave(0);
    return true;
  }
  return !state.dirty || window.confirm('Discard the unsealed attempt on this frame?');
}

function scheduleDraftSave(delay = 450) {
  if (!window.FILM_ROOM_CAMPAIGN?.remote || !state.draft || !state.view || !state.dirty) return;
  clearTimeout(draftSaveTimer);
  draftSaveTimer = setTimeout(() => {
    persistDraft().catch(error => setStatus(`Draft not saved: ${error.message}`));
  }, delay);
}

function persistDraft() {
  if (!window.FILM_ROOM_CAMPAIGN?.remote || !state.draft || !state.view || !state.dirty) {
    return draftSaveChain;
  }
  clearTimeout(draftSaveTimer);
  draftSaveTimer = null;
  const frameId = state.view.frame.frame_id;
  const snapshot = clone(state.draft);
  draftSaveChain = draftSaveChain.then(async () => {
    const result = await window.FILM_ROOM_CAMPAIGN.saveDraft(
      frameId,
      state.draftRevision,
      snapshot,
    );
    state.draftRevision = result.revision;
    if (
      state.view?.frame.frame_id === frameId &&
      JSON.stringify(state.draft) === JSON.stringify(snapshot)
    ) {
      state.baseline = JSON.stringify(snapshot);
      state.dirty = false;
      setStatus('Private draft saved to this reviewer seat.');
    }
  });
  return draftSaveChain;
}

function snapshotDraft() {
  return clone(state.draft);
}

function mutate(fn) {
  if (!isEditable() || !state.draft) return;
  state.undo.push(snapshotDraft());
  state.redo = [];
  fn();
  state.dirty = JSON.stringify(state.draft) !== state.baseline;
  renderDraft();
  scheduleDraftSave();
}

function restoreDraft(snapshot) {
  state.draft = clone(snapshot);
  state.selected = null;
  state.selectedPosePoint = null;
  state.activePoint = null;
  state.clickAnchor = null;
  state.dirty = JSON.stringify(state.draft) !== state.baseline;
  renderDraft();
  scheduleDraftSave();
}

function undo() {
  if (!state.undo.length || !state.draft) return;
  state.redo.push(snapshotDraft());
  restoreDraft(state.undo.pop());
}

function redo() {
  if (!state.redo.length || !state.draft) return;
  state.undo.push(snapshotDraft());
  restoreDraft(state.redo.pop());
}

function roleCopy(role) {
  return {
    annotate: ['Primary annotation', 'Author a fresh attempt from the pixels and frozen policy.'],
    'blind-verify': ['Blind verification', 'Prior labels, counts, notes, and checks are hidden. Start from a blank frame.'],
    verify: ['Independent verification', 'Author a fresh attempt from the pixels. The primary attempt remains hidden until both are sealed.'],
    adjudicate: ['Adjudication', 'Resolve a recorded disagreement with a separately authored canonical attempt.'],
  }[role] || ['Annotation', 'Follow the frozen policy.'];
}

function applyFilters(preserveFrameId = null) {
  const split = $('#splitFilter').value;
  const workflow = $('#stateFilter').value;
  state.filtered = state.frames.filter(frame =>
    (split === 'all' || frame.split === split) &&
    (workflow === 'all' || (workflow === 'eligible' ? frame.eligible : frame.state === workflow))
  );
  let index = preserveFrameId
    ? state.filtered.findIndex(frame => frame.frame_id === preserveFrameId)
    : 0;
  if (index < 0) index = 0;
  state.index = Math.min(index, Math.max(0, state.filtered.length - 1));
  state.page = Math.floor(state.index / PAGE_SIZE);
  renderQueue();
}

function populateStateFilter() {
  const filter = $('#stateFilter');
  const prior = filter.value;
  const states = [...new Set(state.frames.map(frame => frame.state))].sort();
  filter.replaceChildren();
  for (const [value, label] of [['eligible', 'Ready for my role'], ['all', 'All states']]) {
    const option = new Option(label, value);
    filter.append(option);
  }
  for (const workflow of states) filter.append(new Option(workflow, workflow));
  filter.value = [...filter.options].some(option => option.value === prior) ? prior : 'eligible';
}

async function loadDataset(preserveFrameId = null) {
  const dataset = await fetchJson('/api/dataset');
  if (dataset.seat_complete && window.FILM_ROOM_CAMPAIGN?.remote) {
    window.FILM_ROOM_CAMPAIGN.complete();
    return;
  }
  state.dataset = dataset;
  state.frames = dataset.frames;
  $('#datasetName').textContent = dataset.dataset_id;
  $('#roleBadge').textContent = dataset.role;
  $('#datasetProgress').textContent =
    `${dataset.frames.filter(frame => ['independently-verified', 'adjudicated'].includes(frame.state)).length} of ${dataset.frames.length} resolved`;
  $('#workCount').textContent = dataset.frames.filter(frame => frame.eligible).length;
  const [title, explainer] = roleCopy(dataset.role);
  $('#queueTitle').textContent = title;
  $('#queueExplainer').textContent = explainer;
  $('#roleExplainer').textContent = `${explainer} Actor identifier: ${dataset.actor}.`;
  populateStateFilter();
  applyFilters(preserveFrameId);
  if (state.filtered.length) await loadFrame(state.index, true);
  else clearFrame();
}

function renderQueue() {
  elements.queue.replaceChildren();
  const pages = Math.max(1, Math.ceil(state.filtered.length / PAGE_SIZE));
  state.page = Math.max(0, Math.min(state.page, pages - 1));
  const start = state.page * PAGE_SIZE;
  const end = Math.min(state.filtered.length, start + PAGE_SIZE);
  state.filtered.slice(start, end).forEach((frame, offset) => {
    const index = start + offset;
    const item = document.createElement('li');
    item.tabIndex = 0;
    item.setAttribute('role', 'button');
    item.setAttribute('aria-current', String(index === state.index));
    item.dataset.index = index;
    item.classList.toggle('selected', index === state.index);
    item.classList.toggle('ineligible', !frame.eligible);
    const image = document.createElement('img');
    assignImageSource(image, frame.image_url);
    image.alt = '';
    image.loading = 'lazy';
    const copy = document.createElement('span');
    const title = document.createElement('strong');
    title.textContent = `${frame.clip_id} · ${formatTime(frame.time_s)}`;
    const detail = document.createElement('small');
    detail.textContent = `${frame.phase} · ${frame.split} · ${frame.state}`;
    copy.append(title, detail);
    const flag = document.createElement('i');
    flag.textContent = frame.blind_iaa_required ? 'BLIND' : '';
    item.append(image, copy, flag);
    item.addEventListener('click', () => loadFrame(index));
    item.addEventListener('keydown', event => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        loadFrame(index, false, true);
      }
    });
    elements.queue.append(item);
  });
  $('#queuePageLabel').textContent = state.filtered.length ? `${start + 1}–${end} of ${state.filtered.length}` : '0 frames';
  $('#previousQueuePage').disabled = state.page === 0;
  $('#nextQueuePage').disabled = state.page >= pages - 1;
}

function clearFrame() {
  state.view = null;
  state.draft = null;
  state.baseline = null;
  state.selected = null;
  state.activePoint = null;
  state.clickAnchor = null;
  state.referenceAttempt = null;
  state.referenceLabel = null;
  state.dirty = false;
  elements.image.removeAttribute('src');
  elements.layer.replaceChildren();
  elements.labels.replaceChildren();
  $('#frameIdentity').textContent = 'No matching frames';
  $('#stageInstruction').textContent = 'This role queue is complete';
  $('#sourceMeta').textContent = 'No source frame loaded';
  $('#timecode').textContent = '—';
  $('#phaseLabel').textContent = 'fixed sampled frame';
  $('#workflowState').textContent = 'empty queue';
  $('#objectCount').textContent = '0 marks';
  $('#selectionTitle').textContent = 'Nothing selected';
  $('#personSelectionHint').hidden = true;
  $('#personSelectionHint').textContent = '';
  $('#poseTargetName').textContent = 'this selected person';
  $('#posePanel').hidden = true;
  elements.dockFrameProgress.textContent = 'No frame selected';
  refreshControls();
  setStatus('No frame is ready for this role. Change the filters or start the next role pass.');
}

function initialDraft(view) {
  if (view.draft) return clone(view.draft);
  if (isResolved()) {
    const canonical = view.attempts.find(attempt =>
      attempt.attempt_id === view.workflow.canonical_attempt_id
    );
    return draftFromAttempt(canonical, true);
  }
  if (view.role === 'verify') return emptyDraft();
  if (view.role === 'adjudicate') {
    const primary = view.attempts.find(attempt => attempt.kind === 'annotation');
    return draftFromAttempt(primary);
  }
  const own = view.attempts.find(attempt => attempt.actor === view.actor);
  return draftFromAttempt(own);
}

function adjudicationAttempts() {
  if (state.view?.role !== 'adjudicate') return {};
  return {
    primary: state.view.attempts.find(attempt => attempt.kind === 'annotation'),
    verifier: state.view.attempts.find(attempt =>
      ['blind-verification', 'visible-verification'].includes(attempt.kind)
    ),
  };
}

function allAdjudicationAttempts() {
  if (state.view?.role !== 'adjudicate') return [];
  return state.view.attempts.filter(attempt => attempt.kind !== 'adjudication');
}

function comparisonSummary() {
  const { primary, verifier } = adjudicationAttempts();
  const comparison = state.view?.comparisons?.at(-1);
  if (!primary || !verifier || !comparison) return '';
  const count = (attempt, label) =>
    attempt.objects.filter(item => item.label === label).length;
  const details = comparison.details;
  const shortId = value => value.split('-').at(-1).slice(0, 8);
  const metadata = item => [
    item.label === 'person'
      ? `context ${item.person_context}`
      : `motion ${item.ball_motion}`,
    `visibility ${item.visibility}`,
    `truncated ${item.truncated ? 'yes' : 'no'}`,
  ].join(', ');
  const pairDetails = details.object_pairs.map(pair => {
    const left = primary.objects.find(item => item.id === pair.left_id);
    const right = verifier.objects.find(item => item.id === pair.right_id);
    const values = left && right && !pair.metadata_equal
      ? ` · A ${metadata(left)} / B ${metadata(right)}`
      : '';
    return `${pair.label} ${shortId(pair.left_id)} ↔ ${shortId(pair.right_id)} · ` +
      `IoU ${pair.iou.toFixed(2)} · metadata ${pair.metadata_equal ? 'agrees' : 'DIFFERS'}${values}`;
  });
  const wristDetails = details.raised_wrist_pairs
    .filter(pair => pair.left_state !== pair.right_state)
    .map(pair =>
      `wrist ${shortId(pair.left_id)} ↔ ${shortId(pair.right_id)} · ` +
      `A ${pair.left_state} / B ${pair.right_state}`
    );
  const allAttempts = allAdjudicationAttempts();
  const attemptLabels = new Map(
    allAttempts.map((attempt, index) => [attempt.attempt_id, String.fromCharCode(65 + index)]),
  );
  const extraAttempts = allAttempts.slice(2).map((attempt, index) =>
    `${String.fromCharCode(67 + index)} ${attempt.actor}: scene ${attempt.scene_state} · ` +
    `${count(attempt, 'person')} people · ${count(attempt, 'volleyball')} balls · ball ${attempt.ball_state}`
  );
  const pairwise = state.view.comparisons.length > 1
    ? state.view.comparisons.map(item => {
        const pair = item.attempt_ids.map(id => attemptLabels.get(id) || '?').join(' ↔ ');
        return `${pair}: ${item.agreement ? 'agrees' : 'REQUIRES ADJUDICATION'}`;
      })
    : [];
  return [
    isResolved()
      ? 'Historical A/B disagreement below; the canvas shows the sealed canonical result.'
      : '',
    `A ${primary.actor}: scene ${primary.scene_state} · ${count(primary, 'person')} people · ${count(primary, 'volleyball')} balls · ball ${primary.ball_state}`,
    `B ${verifier.actor}: scene ${verifier.scene_state} · ${count(verifier, 'person')} people · ${count(verifier, 'volleyball')} balls · ball ${verifier.ball_state}`,
    ...extraAttempts,
    ...pairwise,
    `Unmatched A: ${details.unmatched_left.length} · unmatched B: ${details.unmatched_right.length}`,
    `Observed scene ${details.scene_state_equal ? 'agrees' : 'DIFFERS'} · metadata ${details.metadata_equal ? 'agrees' : 'differs'} · lookalikes ${details.lookalikes_equal ? 'agree' : 'differ'} · ignore regions ${details.ignore_regions_equal ? 'agree' : 'differ'} · wrist signal ${details.raised_wrist_signature_equal ? 'agrees' : 'differs'}`,
    ...pairDetails,
    ...wristDetails,
    details.unmatched_left.length
      ? `Only in A: ${details.unmatched_left.map(shortId).join(', ')}`
      : '',
    details.unmatched_right.length
      ? `Only in B: ${details.unmatched_right.map(shortId).join(', ')}`
      : '',
  ].filter(Boolean).join('\n');
}

function configureAdjudicationWorkbench(seed = 'primary', showReference = true) {
  state.adjudicationSeed = seed;
  state.adjudicationSeedLabel = seed === 'primary' ? 'A' : 'B';
  const attempts = adjudicationAttempts();
  const reference = seed === 'primary' ? attempts.verifier : attempts.primary;
  state.referenceAttempt = showReference ? reference || null : null;
  state.referenceLabel = state.referenceAttempt
    ? (seed === 'primary' ? 'B' : 'A')
    : null;
  const toggle = $('#toggleVerifierOverlay');
  toggle.textContent = state.referenceAttempt
    ? `Hide ${state.referenceLabel} overlay`
    : `Show ${seed === 'primary' ? 'B' : 'A'} overlay`;
  toggle.setAttribute('aria-pressed', String(Boolean(state.referenceAttempt)));
}

function renderMultiAttemptActions() {
  const container = $('#multiAttemptActions');
  const attempts = allAdjudicationAttempts();
  container.hidden = attempts.length <= 2;
  container.replaceChildren();
  if (container.hidden) return;
  const copy = document.createElement('p');
  copy.textContent =
    `${attempts.length} independent reviewer attempts exist. Inspect or seed from every attempt before authoring a separate resolution.`;
  container.append(copy);
  attempts.forEach((attempt, index) => {
    const label = String.fromCharCode(65 + index);
    const row = document.createElement('div');
    row.className = 'multi-attempt-row';
    const identity = document.createElement('span');
    identity.textContent = `${label} · ${attempt.actor}`;
    const seed = document.createElement('button');
    seed.textContent = `Seed ${label}`;
    seed.addEventListener('click', () => seedAdjudicationAttempt(attempt, label));
    const overlay = document.createElement('button');
    overlay.textContent = `Overlay ${label}`;
    overlay.addEventListener('click', () => {
      state.referenceAttempt = state.referenceAttempt?.attempt_id === attempt.attempt_id
        ? null
        : attempt;
      state.referenceLabel = state.referenceAttempt ? label : null;
      renderDraft();
      setStatus(state.referenceAttempt
        ? `Showing reviewer attempt ${label} as a read-only overlay.`
        : `Reviewer attempt ${label} overlay hidden.`);
    });
    row.append(identity, seed, overlay);
    container.append(row);
  });
}

function refreshAttemptTitle() {
  const reviewerAttemptCount = allAdjudicationAttempts().length;
  const resolutionLabel = String.fromCharCode(65 + Math.max(2, reviewerAttemptCount));
  $('#attemptTitle').textContent = isResolved()
    ? 'Resolved canonical result'
    : state.view?.role === 'adjudicate'
      ? `Resolution ${resolutionLabel} · seeded from attempt ${state.adjudicationSeedLabel}`
      : 'Fresh, independent work';
}

async function loadFrame(index, force = false, restoreQueueFocus = false) {
  if (!state.filtered.length) return;
  if (!force && !beforeLeaving()) return;
  if (window.FILM_ROOM_CAMPAIGN?.remote && state.dirty) {
    await persistDraft();
  }
  state.index = Math.max(0, Math.min(index, state.filtered.length - 1));
  const frame = currentFrame();
  state.view = await fetchJson(`/api/annotation/${frame.frame_id}`);
  state.draft = initialDraft(state.view);
  state.draftRevision = state.view.draft_revision || 0;
  state.baseline = JSON.stringify(state.draft);
  state.selected = null;
  state.selectedPosePoint = null;
  state.activePoint = null;
  state.clickAnchor = null;
  state.dirty = false;
  state.undo = [];
  state.redo = [];
  if (state.view.role === 'adjudicate' && !isResolved()) {
    configureAdjudicationWorkbench('primary', true);
    renderMultiAttemptActions();
  } else {
    state.referenceAttempt = null;
    state.referenceLabel = null;
  }
  state.zoomMode = 'fit';
  await assignImageSource(elements.image, frame.image_url);
  $('#frameIdentity').textContent = `${frame.clip_id} · ${frame.phase} · ${state.index + 1} of ${state.filtered.length}`;
  $('#sourceMeta').textContent = `${frame.event_alias} · ${frame.width}×${frame.height} source px · ${frame.phase} sample anchor · source unchanged`;
  $('#timecode').textContent = formatTime(frame.time_s);
  $('#phaseLabel').textContent = `${frame.split} · round ${state.view.workflow.round}`;
  $('#workflowState').textContent = state.view.workflow.state;
  $('#stageInstruction').textContent =
    'Choose the observed scene, then label target-rally evidence';
  $('#comparisonDetails').hidden = !state.view.comparisons.length;
  $('#comparisonDetails').open =
    state.view.role === 'adjudicate' && state.view.comparisons.length > 0;
  $('#comparisonOutput').textContent = comparisonSummary();
  $('#comparisonActions').hidden =
    state.view.role !== 'adjudicate' || isResolved();
  $('#reopenPanel').hidden = !(state.dataset.role === 'adjudicate' && isResolved());
  refreshAttemptTitle();
  renderQueue();
  renderDraft();
  renderZoom(false);
  elements.inspectorScroll.scrollTop = 0;
  if (restoreQueueFocus) {
    elements.queue
      .querySelector(`[data-index="${state.index}"]`)
      ?.focus();
  }
  if (window.matchMedia('(min-width: 1101px)').matches) {
    elements.queue.querySelector(`[data-index="${state.index}"]`)?.scrollIntoView({ block: 'nearest' });
  }
}

function allMarks() {
  if (!state.draft) return [];
  return [
    ...state.draft.objects.map(item => ({ ...item, markType: item.label })),
    ...state.draft.non_targets.map(item => ({ ...item, markType: 'lookalike' })),
    ...state.draft.ignore_regions.map(item => ({ ...item, markType: 'ignore' })),
  ];
}

function findMark(id) {
  if (!state.draft) return null;
  for (const [collection, type] of [['objects', 'object'], ['non_targets', 'lookalike'], ['ignore_regions', 'ignore']]) {
    const item = state.draft[collection].find(candidate => candidate.id === id);
    if (item) return { item, collection, type };
  }
  return null;
}

function selectedPerson() {
  const found = findMark(state.selected);
  return found?.type === 'object' && found.item.label === 'person' ? found.item : null;
}

function personNeedsPose(person) {
  return Boolean(
    person &&
    person.person_context === 'participant-or-official' &&
    state.draft?.scene_state === 'post-play'
  );
}

function poseForPerson(personId, create = false) {
  let pose = state.draft?.pose_labels.find(item => item.person_object_id === personId);
  if (!pose && create && state.draft) {
    const blank = () => ({ x: null, y: null, visibility: 'not-assessable' });
    pose = {
      person_object_id: personId,
      pose_evaluable: false,
      left_shoulder: blank(),
      right_shoulder: blank(),
      left_wrist: blank(),
      right_wrist: blank(),
      reason: POSE_INCOMPLETE_REASON,
    };
    state.draft.pose_labels.push(pose);
  }
  return pose;
}

function refreshPoseEvaluability(pose) {
  const complete = POSE_POINTS.every(name =>
    pose[name].visibility === 'visible' &&
    Number.isFinite(pose[name].x) &&
    Number.isFinite(pose[name].y)
  );
  pose.pose_evaluable = complete;
  if (complete) pose.reason = null;
  else if (!pose.reason) pose.reason = POSE_INCOMPLETE_REASON;
}

function markLabel(mark) {
  if (mark.markType === 'person') return `${mark.person_context}`;
  if (mark.markType === 'volleyball') return `${mark.ball_motion}`;
  if (mark.markType === 'lookalike') return mark.subtype;
  return `${mark.applies_to.join('+')} · ${mark.reason}`;
}

function personOrdinal(personId) {
  const people = state.draft?.objects.filter(item => item.label === 'person') || [];
  const index = people.findIndex(person => person.id === personId);
  return index < 0 ? null : index + 1;
}

function personName(personId) {
  const ordinal = personOrdinal(personId);
  return ordinal ? `Person ${ordinal}` : 'Person';
}

function personBadge(personId) {
  const ordinal = personOrdinal(personId);
  return ordinal ? `P${ordinal}` : 'Person';
}

function renderDraft() {
  const active = document.activeElement;
  const restoreFocus = active?.classList?.contains('mark-box')
    ? { kind: 'mark', value: active.dataset.id }
    : active?.classList?.contains('pose-point')
      ? { kind: 'pose', value: active.dataset.point }
      : null;
  elements.layer.replaceChildren();
  elements.labels.replaceChildren();
  if (!state.draft) return refreshControls();
  for (const mark of allMarks()) {
    const displayName = mark.markType === 'person'
      ? personName(mark.id)
      : mark.markType;
    const box = document.createElement('button');
    box.type = 'button';
    box.className = `mark-box ${mark.markType}`;
    box.classList.toggle('selected', mark.id === state.selected);
    box.setAttribute('aria-pressed', String(mark.id === state.selected));
    box.style.left = `${mark.bbox.x * 100}%`;
    box.style.top = `${mark.bbox.y * 100}%`;
    box.style.width = `${mark.bbox.width * 100}%`;
    box.style.height = `${mark.bbox.height * 100}%`;
    box.dataset.id = mark.id;
    box.setAttribute('aria-label', `Select ${displayName} mark`);
    const badge = document.createElement('span');
    badge.textContent = mark.markType === 'person'
      ? `${personBadge(mark.id)}${mark.id === state.selected ? ' selected' : ''}`
      : mark.markType;
    const handle = document.createElement('i');
    handle.className = 'resize';
    handle.setAttribute('aria-hidden', 'true');
    box.append(badge, handle);
    box.addEventListener(START_EVENT, beginMarkDrag);
    box.addEventListener('click', event => {
      event.stopPropagation();
      state.selected = mark.id;
      state.selectedPosePoint = null;
      state.activePoint = null;
      renderDraft();
      revealSelectedMark();
    });
    elements.layer.append(box);

    const row = document.createElement('li');
    row.classList.toggle('selected', mark.id === state.selected);
    const swatch = document.createElement('span');
    swatch.className = `swatch ${mark.markType}`;
    const text = document.createElement('span');
    text.textContent = `${displayName} · ${markLabel(mark)}`;
    const size = document.createElement('i');
    const widthPx = Math.round(mark.bbox.width * state.view.frame.width);
    const heightPx = Math.round(mark.bbox.height * state.view.frame.height);
    const belowThreshold =
      (mark.markType === 'person' && (widthPx < 8 || heightPx < 32)) ||
      (mark.markType === 'volleyball' && Math.min(widthPx, heightPx) < 6);
    row.classList.toggle('below-threshold', belowThreshold);
    size.textContent = `${widthPx}×${heightPx} source px${belowThreshold ? ' · below minimum' : ''}`;
    row.append(swatch, text, size);
    row.addEventListener('click', () => {
      state.selected = mark.id;
      state.selectedPosePoint = null;
      state.activePoint = null;
      renderDraft();
      revealSelectedMark();
    });
    elements.labels.append(row);
  }
  renderReferenceOverlay();
  renderPosePoints();
  $('#objectCount').textContent = `${allMarks().length} mark${allMarks().length === 1 ? '' : 's'}`;
  refreshSelection();
  refreshControls();
  if (restoreFocus) {
    const selector = restoreFocus.kind === 'mark'
      ? `.mark-box[data-id="${CSS.escape(restoreFocus.value)}"]`
      : `.pose-point[data-point="${CSS.escape(restoreFocus.value)}"]`;
    elements.layer.querySelector(selector)?.focus();
  }
}

function marksFromAttempt(attempt) {
  if (!attempt) return [];
  return [
    ...attempt.objects.map(item => ({ ...item, markType: item.label })),
    ...attempt.non_targets.map(item => ({ ...item, markType: 'lookalike' })),
    ...attempt.ignore_regions.map(item => ({ ...item, markType: 'ignore' })),
  ];
}

function renderReferenceOverlay() {
  for (const mark of marksFromAttempt(state.referenceAttempt)) {
    const box = document.createElement('div');
    box.className = 'reference-box';
    box.style.left = `${mark.bbox.x * 100}%`;
    box.style.top = `${mark.bbox.y * 100}%`;
    box.style.width = `${mark.bbox.width * 100}%`;
    box.style.height = `${mark.bbox.height * 100}%`;
    const badge = document.createElement('span');
    badge.textContent = `${state.referenceLabel || 'reference'} · ${mark.markType}`;
    box.append(badge);
    elements.layer.append(box);
  }
  for (const pose of state.referenceAttempt?.pose_labels || []) {
    for (const name of POSE_POINTS) {
      const point = pose[name];
      if (point.visibility !== 'visible') continue;
      const marker = document.createElement('div');
      marker.className = 'pose-point reference-pose-point';
      marker.style.left = `${point.x * 100}%`;
      marker.style.top = `${point.y * 100}%`;
      const label = document.createElement('span');
      label.textContent = `${state.referenceLabel || 'reference'} · ${name.replace('_', ' ')}`;
      marker.append(label);
      elements.layer.append(marker);
    }
  }
}

function renderPosePoints() {
  const person = selectedPerson();
  if (!personNeedsPose(person)) return;
  const selectedPersonName = personName(person.id);
  const pose = poseForPerson(person.id);
  if (!pose) return;
  for (const name of POSE_POINTS) {
    const point = pose[name];
    if (point.visibility !== 'visible') continue;
    const marker = document.createElement('button');
    marker.type = 'button';
    marker.className = 'pose-point';
    marker.classList.toggle('selected', state.selectedPosePoint === name);
    marker.setAttribute(
      'aria-pressed',
      String(state.selectedPosePoint === name),
    );
    marker.style.left = `${point.x * 100}%`;
    marker.style.top = `${point.y * 100}%`;
    marker.dataset.point = name;
    marker.setAttribute(
      'aria-label',
      `Select ${name.replace('_', ' ')} pose point on ${selectedPersonName}`,
    );
    marker.addEventListener('click', event => {
      event.stopPropagation();
      state.selectedPosePoint = name;
      state.activePoint = null;
      renderDraft();
    });
    const label = document.createElement('span');
    label.textContent = `${personBadge(person.id)} · ${name.replace('_', ' ')}`;
    marker.append(label);
    elements.layer.append(marker);
  }
}

function refreshSelection() {
  const found = findMark(state.selected);
  const person = selectedPerson();
  const selectedPersonName = person ? personName(person.id) : null;
  $('#selectionTitle').textContent = found
    ? selectedPersonName
      ? `${selectedPersonName} selected`
      : `${found.type}: ${found.item.id.split('-').at(-1).slice(0, 6)}`
    : 'Nothing selected';
  const selectionHint = $('#personSelectionHint');
  const multiplePeople = state.draft?.objects.filter(item => item.label === 'person').length > 1;
  selectionHint.hidden = !selectedPersonName || !multiplePeople;
  selectionHint.textContent = selectionHint.hidden
    ? ''
    : `${selectedPersonName} is selected. Pose points apply only to this person.`;
  $('#poseTargetName').textContent = selectedPersonName || 'this selected person';
  $('#deleteSelected').disabled = !found || !isEditable();
  $('#objectFields').hidden = found?.type !== 'object';
  $('#lookalikeFields').hidden = found?.type !== 'lookalike';
  $('#ignoreFields').hidden = found?.type !== 'ignore';
  if (found?.type === 'object') {
    const person = found.item.label === 'person';
    $('#personContextRow').hidden = !person;
    $('#ballMotionRow').hidden = person;
    if (person) $('#personContext').value = found.item.person_context;
    else $('#ballMotion').value = found.item.ball_motion;
    $('#visibility').value = found.item.visibility;
    $('#truncated').checked = found.item.truncated;
  } else if (found?.type === 'lookalike') {
    $('#lookalikeSubtype').value = found.item.subtype;
  } else if (found?.type === 'ignore') {
    $('#ignoreApplies').value = found.item.applies_to.length === 2 ? 'both' : found.item.applies_to[0];
    $('#ignoreReason').value = found.item.reason;
  }

  $('#posePanel').hidden = !personNeedsPose(person);
  const pose = personNeedsPose(person) ? poseForPerson(person.id) : null;
  $('#poseNotAssessable').checked = Boolean(
    pose && !pose.pose_evaluable && pose.reason !== POSE_INCOMPLETE_REASON
  );
  $('#poseReasonRow').hidden =
    !pose || pose.pose_evaluable || pose.reason === POSE_INCOMPLETE_REASON;
  $('#poseReason').value = pose?.reason || '';
  $$('[data-point-visibility]').forEach(select => {
    select.value = pose?.[select.dataset.pointVisibility]?.visibility || 'not-assessable';
  });
  $$('[data-point]').forEach(button => {
    const active = button.dataset.point === state.activePoint;
    button.classList.toggle('active', active);
    button.setAttribute('aria-pressed', String(active));
  });
}

function overlapFraction(inner, outer) {
  const width = Math.max(
    0,
    Math.min(inner.x + inner.width, outer.x + outer.width) -
      Math.max(inner.x, outer.x)
  );
  const height = Math.max(
    0,
    Math.min(inner.y + inner.height, outer.y + outer.height) -
      Math.max(inner.y, outer.y)
  );
  return inner.width * inner.height > 0
    ? width * height / (inner.width * inner.height)
    : 0;
}

function validationProblems() {
  if (!state.draft || !state.view) return ['No frame loaded'];
  const problems = [];
  const balls = state.draft.objects.filter(item => item.label === 'volleyball');
  if (!state.draft.scene_state) {
    problems.push('Choose active play, post-play, or uncertain observed scene');
  }
  if (!state.draft.ball_state) problems.push('Choose present, absent, or uncertain');
  if (state.draft.ball_state === 'present' && !balls.length) problems.push('Present requires a volleyball box');
  if (['absent', 'uncertain'].includes(state.draft.ball_state) && balls.length) problems.push(`${state.draft.ball_state} cannot include a volleyball box`);
  if (state.draft.ball_state === 'uncertain' &&
      !state.draft.non_targets.length &&
      !state.draft.ignore_regions.some(item => item.applies_to.includes('volleyball'))) {
    problems.push('Uncertain requires a localized lookalike or volleyball ignore region');
  }
  const unreviewable = state.draft.ignore_regions.filter(
    item => item.reason === 'frame-unreviewable'
  );
  if (unreviewable.length) {
    const region = unreviewable[0];
    if (
      unreviewable.length !== 1 ||
      state.draft.ignore_regions.length !== 1 ||
      !region.applies_to.includes('person') ||
      !region.applies_to.includes('volleyball') ||
      region.bbox.x > .01 ||
      region.bbox.y > .01 ||
      region.bbox.width < .98 ||
      region.bbox.height < .98 ||
      state.draft.objects.length ||
      state.draft.non_targets.length ||
      state.draft.scene_state !== 'uncertain' ||
      state.draft.ball_state !== 'uncertain'
    ) {
      problems.push('Unreviewable needs one full-frame both-class ignore, uncertain scene/ball, and no other marks');
    }
  }
  for (const item of state.draft.objects) {
    const width = item.bbox.width * state.view.frame.width;
    const height = item.bbox.height * state.view.frame.height;
    if (item.label === 'person' && (width < 8 || height < 32)) problems.push('A person box is below 8×32 px');
    if (item.label === 'volleyball' && Math.min(width, height) < 6) problems.push('A ball box is below 6 px');
    if (state.draft.ignore_regions.some(
      region => region.applies_to.includes(item.label) &&
        overlapFraction(item.bbox, region.bbox) >= .5
    )) {
      problems.push('An object is mostly inside a same-class ignore region');
    }
  }
  if (state.draft.scene_state === 'post-play') {
    const people = state.draft.objects.filter(
      item => item.label === 'person' &&
        item.person_context === 'participant-or-official'
    );
    for (const person of people) {
      const pose = poseForPerson(person.id);
      if (!pose) {
        problems.push('Each post-play participant/official needs pose evidence');
        continue;
      }
      if (!pose.pose_evaluable &&
          (!pose.reason?.trim() || pose.reason === POSE_INCOMPLETE_REASON)) {
        problems.push('Complete pose points or mark the pose not assessable');
      }
      if (pose.pose_evaluable && POSE_POINTS.some(name => pose[name].visibility !== 'visible')) {
        problems.push('Evaluable pose needs all four visible points');
      }
    }
  } else if (state.draft.pose_labels.length) {
    problems.push('Only observed post-play can contain pose evidence');
  }
  const incompleteChecks = Object.entries(state.draft.attestation)
    .filter(([name, value]) => name !== 'policy_version' && value !== true);
  if (incompleteChecks.length) problems.push(`${incompleteChecks.length} fresh checks remain`);
  return [...new Set(problems)];
}

function refreshControls() {
  const editable = isEditable();
  const mobile = isMobileBrowseOnly();
  $$(
    '.tool-grid button, .scene-state input, .ball-state input, .attestations input, #reloadDraft, ' +
    '#objectFields select, #objectFields input, #lookalikeFields select, ' +
    '#ignoreFields select, .point-tools button, .point-tools select, ' +
    '#poseNotAssessable, #poseReason, #placePointCenter, #markFrameUnreviewable, #completeAllChecks'
  ).forEach(control => { control.disabled = !editable; });
  $('#undo').disabled = !editable || !state.undo.length;
  $('#redo').disabled = !editable || !state.redo.length;
  $('#previousFrame').disabled = state.index <= 0;
  $('#nextFrame').disabled = state.index >= state.filtered.length - 1;
  $('#previousFrameInspector').disabled = state.index <= 0;
  $('#nextFrameInspector').disabled = state.index >= state.filtered.length - 1;
  const reopenEnabled =
    state.dataset?.role === 'adjudicate' && isResolved() && !mobile;
  for (const control of [$('#reopenReason'), $('#reopenFrame')]) {
    control.disabled = !reopenEnabled;
    control.setAttribute('aria-disabled', String(!reopenEnabled));
  }
  for (const control of [$('#seedPrimary'), $('#seedVerifier')]) {
    control.disabled = !editable;
    control.setAttribute('aria-disabled', String(!editable));
  }
  $$('#multiAttemptActions button').forEach(control => {
    control.disabled = !editable;
    control.setAttribute('aria-disabled', String(!editable));
  });
  $$('input[name="sceneState"]').forEach(input => {
    input.checked = input.value === state.draft?.scene_state;
  });
  $$('input[name="ballState"]').forEach(input => { input.checked = input.value === state.draft?.ball_state; });
  $$('[data-attest]').forEach(input => { input.checked = Boolean(state.draft?.attestation[input.dataset.attest]); });
  const problems = validationProblems();
  elements.submit.disabled = !editable || problems.length > 0;
  elements.dockFrameProgress.textContent = currentFrame()
    ? `Frame ${state.index + 1} of ${state.filtered.length}`
    : 'No frame selected';
  elements.dockIssueCount.textContent = problems.length
    ? `${problems.length} item${problems.length === 1 ? '' : 's'} left`
    : 'Ready to seal';
  elements.dockIssueCount.classList.toggle('ready', problems.length === 0);
  if (mobile) setStatus('Browse/triage only. Open this local tool at 600 px or wider to author precision evidence.');
  else if (isResolved()) setStatus('Resolved evidence is read-only. An adjudicator may reopen it with a reason.');
  else if (!currentFrame()?.eligible) setStatus(`This frame is not submit-ready for the ${state.dataset?.role} role.`);
  else if (problems.length) setStatus(problems.slice(0, 3).join(' · '));
  else setStatus('Ready to seal this attempt. Sealing is append-only.');
}

function pointInLayer(event) {
  const rect = elements.layer.getBoundingClientRect();
  return {
    x: Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width)),
    y: Math.max(0, Math.min(1, (event.clientY - rect.top) / rect.height)),
  };
}

function beginMarkDrag(event) {
  event.stopPropagation();
  if (!isEditable() || event.button !== 0) return;
  const found = findMark(event.currentTarget.dataset.id);
  if (!found) return;
  state.selected = found.item.id;
  state.selectedPosePoint = null;
  const start = pointInLayer(event);
  state.drag = {
    kind: event.target.classList.contains('resize') ? 'resize' : 'move',
    pointerId: HAS_POINTER_EVENTS ? event.pointerId : 'mouse',
    start,
    initial: clone(found.item.bbox),
    before: snapshotDraft(),
    markId: found.item.id,
    changed: false,
  };
  if (HAS_POINTER_EVENTS) elements.layer.setPointerCapture(event.pointerId);
}

function drawDraftBox(start, current, type) {
  $('.mark-box.draft')?.remove();
  const box = document.createElement('div');
  box.className = `mark-box ${type} draft`;
  box.style.left = `${Math.min(start.x, current.x) * 100}%`;
  box.style.top = `${Math.min(start.y, current.y) * 100}%`;
  box.style.width = `${Math.abs(current.x - start.x) * 100}%`;
  box.style.height = `${Math.abs(current.y - start.y) * 100}%`;
  elements.layer.append(box);
}

elements.layer.addEventListener(START_EVENT, event => {
  if (!isEditable() || event.button !== 0 || event.target !== elements.layer) return;
  const point = pointInLayer(event);
  const person = selectedPerson();
  if (state.activePoint && personNeedsPose(person)) {
    const pointName = state.activePoint;
    state.activePoint = null;
    mutate(() => {
      const pose = poseForPerson(person.id, true);
      pose[pointName] = { x: point.x, y: point.y, visibility: 'visible' };
      refreshPoseEvaluability(pose);
    });
    state.selectedPosePoint = pointName;
    activateBoxTool('person');
    renderDraft();
    return;
  }
  if (!['person', 'volleyball', 'lookalike', 'ignore'].includes(state.tool)) {
    setStatus('Choose a box tool before drawing.');
    return;
  }
  state.drag = {
    kind: 'draw',
    pointerId: HAS_POINTER_EVENTS ? event.pointerId : 'mouse',
    start: point,
    tool: state.tool,
  };
  if (HAS_POINTER_EVENTS) elements.layer.setPointerCapture(event.pointerId);
  drawDraftBox(point, point, state.tool);
});

elements.layer.addEventListener(MOVE_EVENT, event => {
  const pointerId = HAS_POINTER_EVENTS ? event.pointerId : 'mouse';
  if (!state.drag || pointerId !== state.drag.pointerId) return;
  const point = pointInLayer(event);
  if (state.drag.kind === 'draw') {
    drawDraftBox(state.drag.start, point, state.drag.tool);
    return;
  }
  const found = findMark(state.drag.markId);
  if (!found) return;
  const dx = point.x - state.drag.start.x;
  const dy = point.y - state.drag.start.y;
  if (state.drag.kind === 'move') {
    found.item.bbox.x = Math.max(0, Math.min(1 - found.item.bbox.width, state.drag.initial.x + dx));
    found.item.bbox.y = Math.max(0, Math.min(1 - found.item.bbox.height, state.drag.initial.y + dy));
  } else {
    found.item.bbox.width = Math.max(.001, Math.min(1 - found.item.bbox.x, state.drag.initial.width + dx));
    found.item.bbox.height = Math.max(.001, Math.min(1 - found.item.bbox.y, state.drag.initial.height + dy));
  }
  state.drag.changed = true;
  state.dirty = true;
  renderDraft();
});

elements.layer.addEventListener(END_EVENT, event => {
  const pointerId = HAS_POINTER_EVENTS ? event.pointerId : 'mouse';
  if (!state.drag || pointerId !== state.drag.pointerId) return;
  const drag = state.drag;
  state.drag = null;
  $('.mark-box.draft')?.remove();
  if (drag.kind !== 'draw') {
    if (drag.changed) {
      state.undo.push(drag.before);
      state.redo = [];
      renderDraft();
    }
    return;
  }
  const end = pointInLayer(event);
  let start = drag.start;
  let width = Math.abs(end.x - start.x);
  let height = Math.abs(end.y - start.y);
  if (width < .002 || height < .002) {
    if (state.clickAnchor?.tool === drag.tool) {
      start = state.clickAnchor.point;
      state.clickAnchor = null;
      width = Math.abs(end.x - start.x);
      height = Math.abs(end.y - start.y);
    } else {
      state.clickAnchor = { tool: drag.tool, point: end };
      $('#drawHint').textContent = `Click the opposite corner to finish the ${drag.tool} mark`;
      return;
    }
  } else {
    state.clickAnchor = null;
  }
  const bbox = {
    x: Math.min(start.x, end.x),
    y: Math.min(start.y, end.y),
    width,
    height,
  };
  if (bbox.width < .002 || bbox.height < .002) return;
  mutate(() => {
    const id = `${drag.tool}-${crypto.randomUUID()}`;
    if (drag.tool === 'person') {
      state.draft.objects.push({
        id, label: 'person', bbox, box_basis: 'visible-extent',
        visibility: 'clear', truncated: false,
        person_context: 'participant-or-official',
      });
    } else if (drag.tool === 'volleyball') {
      state.draft.objects.push({
        id, label: 'volleyball', bbox, box_basis: 'visible-extent',
        visibility: 'clear', truncated: false, ball_motion: 'airborne',
      });
      state.draft.ball_state = 'present';
    } else if (drag.tool === 'lookalike') {
      state.draft.non_targets.push({
        id, kind: 'volleyball-lookalike', subtype: 'other', bbox,
      });
    } else {
      state.draft.ignore_regions.push({
        id, applies_to: ['person'], reason: 'below-minimum', bbox,
      });
    }
    state.selected = id;
    state.selectedPosePoint = null;
  });
  revealSelectedMark();
  setStatus(`${drag.tool} marked. Its properties are ready in step 2; the ${drag.tool} tool remains active.`);
});

function deleteSelected() {
  const found = findMark(state.selected);
  if (!found) return;
  const active = document.activeElement;
  const restoreUsefulFocus =
    active?.classList?.contains('mark-box') ||
    active === $('#deleteSelected');
  const marks = allMarks();
  const index = marks.findIndex(mark => mark.id === state.selected);
  const fallback = marks[index + 1] || marks[index - 1] || null;
  mutate(() => {
    state.draft[found.collection] = state.draft[found.collection].filter(item => item.id !== state.selected);
    state.draft.pose_labels = state.draft.pose_labels.filter(item => item.person_object_id !== state.selected);
    if (found.item.label === 'volleyball' &&
        !state.draft.objects.some(item => item.label === 'volleyball')) {
      state.draft.ball_state = null;
    }
    state.selected = fallback?.id || null;
    state.selectedPosePoint = null;
  });
  if (restoreUsefulFocus) {
    if (fallback) {
      elements.layer
        .querySelector(`.mark-box[data-id="${CSS.escape(fallback.id)}"]`)
        ?.focus();
    } else {
      $('#addCenteredMark').focus();
    }
  }
}

async function submitAttempt() {
  if (elements.submit.disabled || !state.view) return;
  elements.submit.disabled = true;
  setStatus(window.FILM_ROOM_CAMPAIGN?.remote
    ? 'Saving the private draft, then sealing this immutable attempt…'
    : 'Sealing immutable attempt locally…');
  try {
    if (window.FILM_ROOM_CAMPAIGN?.remote) await persistDraft();
    const result = await fetchJson(`/api/attempt/${state.view.frame.frame_id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        revision: window.FILM_ROOM_CAMPAIGN?.remote
          ? state.draftRevision
          : state.view.document_revision,
        attempt: state.draft,
      }),
    });
    state.dirty = false;
    setStatus(`Attempt sealed. Workflow is now ${result.workflow.state}.`);
    await loadDataset();
  } catch (error) {
    setStatus(`Could not seal: ${error.message}`);
    refreshControls();
  }
}

function resetDraft() {
  if (state.dirty && !window.confirm('Discard this unsealed attempt?')) return;
  state.draft = window.FILM_ROOM_CAMPAIGN?.remote
    ? state.view?.role === 'adjudicate'
      ? draftFromAttempt(state.view.attempts.find(attempt => attempt.kind === 'annotation'))
      : emptyDraft()
    : initialDraft(state.view);
  state.baseline = JSON.stringify(state.draft);
  state.selected = null;
  state.selectedPosePoint = null;
  state.activePoint = null;
  state.dirty = Boolean(window.FILM_ROOM_CAMPAIGN?.remote);
  state.undo = [];
  state.redo = [];
  if (state.view?.role === 'adjudicate' && !isResolved()) {
    configureAdjudicationWorkbench('primary', true);
  }
  refreshAttemptTitle();
  renderDraft();
  scheduleDraftSave(0);
}

async function reopenFrame() {
  if (isMobileBrowseOnly()) return setStatus('Reopening is disabled in mobile browse-only mode.');
  const reason = $('#reopenReason').value.trim();
  if (!reason || !state.view) return setStatus('A reopen reason is required.');
  try {
    await fetchJson(`/api/reopen/${state.view.frame.frame_id}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ revision: state.view.document_revision, reason }),
    });
    await loadDataset(state.view.frame.frame_id);
  } catch (error) {
    setStatus(`Could not reopen: ${error.message}`);
  }
}

function seedAdjudication(kind) {
  const attempt = adjudicationAttempts()[kind];
  if (!attempt || !isEditable()) return;
  if (!beforeLeaving()) return;
  state.undo = [];
  state.redo = [];
  state.draft = draftFromAttempt(attempt);
  configureAdjudicationWorkbench(kind, true);
  state.selected = null;
  state.selectedPosePoint = null;
  state.activePoint = null;
  state.dirty = JSON.stringify(state.draft) !== state.baseline;
  renderDraft();
  refreshAttemptTitle();
  setStatus(`Resolution seeded from ${kind === 'primary' ? 'attempt A' : 'attempt B'}. Recheck every mark and seal a separate adjudication.`);
}

function seedAdjudicationAttempt(attempt, label) {
  if (!attempt || !isEditable() || !beforeLeaving()) return;
  state.undo = [];
  state.redo = [];
  state.draft = draftFromAttempt(attempt);
  state.adjudicationSeedLabel = label;
  state.selected = null;
  state.selectedPosePoint = null;
  state.activePoint = null;
  state.referenceAttempt = null;
  state.referenceLabel = null;
  state.dirty = JSON.stringify(state.draft) !== state.baseline;
  renderDraft();
  refreshAttemptTitle();
  scheduleDraftSave(0);
  setStatus(
    `Resolution seeded from reviewer attempt ${label}. Inspect every other attempt, recheck every mark, and seal a separate adjudication.`,
  );
}

function activateBoxTool(tool) {
  state.tool = tool;
  state.activePoint = null;
  state.clickAnchor = null;
  $$('[data-tool]').forEach(candidate =>
    candidate.classList.toggle('active', candidate.dataset.tool === tool)
  );
  $$('[data-tool]').forEach(candidate =>
    candidate.setAttribute(
      'aria-pressed',
      String(candidate.dataset.tool === tool),
    )
  );
  $$('[data-point]').forEach(candidate =>
    candidate.setAttribute('aria-pressed', 'false')
  );
  const repeatedTask = {
    person: 'draw one tight visible box for each separable person; boxes may overlap',
    volleyball: 'mark the target-rally ball',
    lookalike: 'mark every ball-like non-target',
    ignore: 'mark each region excluded by policy',
  }[tool];
  const toolLabel =
    tool === 'volleyball'
      ? 'Ball'
      : tool[0].toUpperCase() + tool.slice(1);
  $('#activeToolHint').textContent =
    `${toolLabel} stays active—${repeatedTask} without reselecting it.`;
  $('#drawHint').textContent = `Drag to add ${state.tool} evidence · drag marks to move · use the corner handle to resize`;
  refreshSelection();
}

function activatePosePoint(name) {
  state.activePoint = name;
  state.selectedPosePoint = null;
  state.tool = null;
  $$('[data-tool]').forEach(candidate => {
    candidate.classList.remove('active');
    candidate.setAttribute('aria-pressed', 'false');
  });
  $$('[data-point]').forEach(candidate =>
    candidate.setAttribute(
      'aria-pressed',
      String(candidate.dataset.point === name),
    )
  );
  $('#drawHint').textContent = `Click the ${name.replace('_', ' ')} in the frame`;
  refreshSelection();
}

$$('[data-tool]').forEach(button => button.addEventListener('click', () => {
  activateBoxTool(button.dataset.tool);
}));

function addCenteredMark() {
  if (!isEditable()) return;
  const frame = state.view.frame;
  const dimensions = {
    person: {
      width: Math.max(8 / frame.width, .08),
      height: Math.max(32 / frame.height, .18),
    },
    volleyball: {
      width: Math.max(6 / frame.width, .04),
      height: Math.max(6 / frame.height, .04),
    },
    lookalike: { width: .08, height: .08 },
    ignore: { width: .2, height: .2 },
  }[state.tool];
  if (!dimensions) return setStatus('Choose a box tool first.');
  const bbox = {
    x: (1 - dimensions.width) / 2,
    y: (1 - dimensions.height) / 2,
    ...dimensions,
  };
  mutate(() => {
    const id = `${state.tool}-${crypto.randomUUID()}`;
    if (state.tool === 'person') {
      state.draft.objects.push({
        id, label: 'person', bbox, box_basis: 'visible-extent',
        visibility: 'clear', truncated: false,
        person_context: 'participant-or-official',
      });
    } else if (state.tool === 'volleyball') {
      state.draft.objects.push({
        id, label: 'volleyball', bbox, box_basis: 'visible-extent',
        visibility: 'clear', truncated: false, ball_motion: 'airborne',
      });
      state.draft.ball_state = 'present';
    } else if (state.tool === 'lookalike') {
      state.draft.non_targets.push({
        id, kind: 'volleyball-lookalike', subtype: 'other', bbox,
      });
    } else {
      state.draft.ignore_regions.push({
        id, applies_to: ['person'], reason: 'below-minimum', bbox,
      });
    }
    state.selected = id;
    state.selectedPosePoint = null;
  });
  revealSelectedMark();
  setStatus('Centered mark added. Arrow keys move it; Shift+arrow resizes; Alt moves five pixels.');
}

$('#addCenteredMark').addEventListener('click', addCenteredMark);

$('#placePointCenter').addEventListener('click', () => {
  const person = selectedPerson();
  const pointName = state.activePoint;
  if (!person || !pointName || !isEditable()) {
    return setStatus('Choose a pose point for the selected person first.');
  }
  state.activePoint = null;
  mutate(() => {
    const pose = poseForPerson(person.id, true);
    pose[pointName] = {
      x: person.bbox.x + person.bbox.width / 2,
      y: person.bbox.y + person.bbox.height / 2,
      visibility: 'visible',
    };
    refreshPoseEvaluability(pose);
  });
  state.selectedPosePoint = pointName;
  activateBoxTool('person');
  renderDraft();
  setStatus('Pose point placed at the person center. Arrow keys move it; Alt moves five pixels.');
});
$$('[data-tool]')[0].click();

$$('input[name="sceneState"]').forEach(input => input.addEventListener('change', () => {
  mutate(() => {
    state.draft.scene_state = input.value;
    if (input.value !== 'post-play') {
      state.draft.pose_labels = [];
      state.selectedPosePoint = null;
      state.activePoint = null;
    }
  });
}));

$$('input[name="ballState"]').forEach(input => input.addEventListener('change', () => {
  mutate(() => {
    state.draft.ball_state = input.value;
    if (input.value !== 'present') {
      const ballIds = new Set(state.draft.objects.filter(item => item.label === 'volleyball').map(item => item.id));
      state.draft.objects = state.draft.objects.filter(item => item.label !== 'volleyball');
      state.draft.pose_labels = state.draft.pose_labels.filter(item => !ballIds.has(item.person_object_id));
      if (ballIds.has(state.selected)) state.selected = null;
    }
  });
}));

$('#markFrameUnreviewable').addEventListener('click', () => {
  if (!isEditable()) return;
  const hasWork =
    state.draft.objects.length ||
    state.draft.non_targets.length ||
    state.draft.ignore_regions.length ||
    state.draft.pose_labels.length;
  if (
    hasWork &&
    !window.confirm(
      'Replace this unsealed draft with one full-frame unreviewable region?'
    )
  ) {
    return;
  }
  mutate(() => {
    state.draft.objects = [];
    state.draft.scene_state = 'uncertain';
    state.draft.ball_state = 'uncertain';
    state.draft.pose_labels = [];
    state.draft.non_targets = [];
    const id = `ignore-${crypto.randomUUID()}`;
    state.draft.ignore_regions = [{
      id,
      applies_to: ['person', 'volleyball'],
      reason: 'frame-unreviewable',
      bbox: { x: 0, y: 0, width: 1, height: 1 },
    }];
    state.selected = id;
    state.selectedPosePoint = null;
    state.activePoint = null;
  });
  setStatus('Frame marked globally unreviewable. Complete the fresh checks before sealing.');
});

$$('[data-attest]').forEach(input => input.addEventListener('change', () => {
  mutate(() => { state.draft.attestation[input.dataset.attest] = input.checked; });
}));

$('#completeAllChecks').addEventListener('click', () => {
  if (!isEditable()) return;
  mutate(() => {
    for (const name of Object.keys(state.draft.attestation)) {
      if (name !== 'policy_version') state.draft.attestation[name] = true;
    }
  });
  setStatus('All five fresh checks confirmed. Resolve any remaining items, then seal.');
});

$('#beginWorkflow').addEventListener('click', () => {
  const firstChoice = $('input[name="sceneState"]');
  $('#quickStart').hidden = true;
  revealInspectorTarget('#stepObserve', true);
  firstChoice?.focus({ preventScroll: true });
});

function mutateSelected(fn) {
  const found = findMark(state.selected);
  if (!found) return;
  mutate(() => fn(found.item));
}

$('#personContext').addEventListener('change', event => {
  const person = selectedPerson();
  if (!person) return;
  mutate(() => {
    person.person_context = event.target.value;
    if (event.target.value !== 'participant-or-official') {
      state.draft.pose_labels = state.draft.pose_labels.filter(
        item => item.person_object_id !== person.id
      );
      state.selectedPosePoint = null;
      state.activePoint = null;
    }
  });
});
$('#ballMotion').addEventListener('change', event => mutateSelected(item => { item.ball_motion = event.target.value; }));
$('#visibility').addEventListener('change', event => mutateSelected(item => { item.visibility = event.target.value; }));
$('#truncated').addEventListener('change', event => mutateSelected(item => { item.truncated = event.target.checked; }));
$('#lookalikeSubtype').addEventListener('change', event => mutateSelected(item => { item.subtype = event.target.value; }));
$('#ignoreApplies').addEventListener('change', event => mutateSelected(item => {
  item.applies_to = event.target.value === 'both' ? ['person', 'volleyball'] : [event.target.value];
}));
$('#ignoreReason').addEventListener('change', event => mutateSelected(item => { item.reason = event.target.value; }));

$('#poseNotAssessable').addEventListener('change', event => {
  const person = selectedPerson();
  if (!person) return;
  mutate(() => {
    const pose = poseForPerson(person.id, true);
    pose.reason = event.target.checked
      ? 'not assessable from this frame'
      : POSE_INCOMPLETE_REASON;
    if (event.target.checked) {
      pose.pose_evaluable = false;
      for (const name of POSE_POINTS) {
        pose[name] = { x: null, y: null, visibility: 'not-assessable' };
      }
      state.activePoint = null;
      state.selectedPosePoint = null;
    } else {
      refreshPoseEvaluability(pose);
      const nextPoint = POSE_POINTS.find(
        name => pose[name].visibility !== 'visible'
      );
      if (nextPoint) activatePosePoint(nextPoint);
    }
  });
});
$('#poseReason').addEventListener('change', event => {
  const person = selectedPerson();
  if (!person) return;
  mutate(() => { poseForPerson(person.id, true).reason = event.target.value.trim(); });
});
$$('[data-point]').forEach(button => button.addEventListener('click', () => {
  activatePosePoint(button.dataset.point);
}));
$$('[data-point-visibility]').forEach(select => select.addEventListener('change', () => {
  const person = selectedPerson();
  if (!person) return;
  const name = select.dataset.pointVisibility;
  if (select.value === 'visible') {
    activatePosePoint(name);
    return;
  }
  mutate(() => {
    const pose = poseForPerson(person.id, true);
    pose[name] = { x: null, y: null, visibility: select.value };
    pose.pose_evaluable = false;
    pose.reason = `${name.replace('_', ' ')} is ${select.value.replace('-', ' ')}`;
    state.activePoint = null;
    state.selectedPosePoint = null;
  });
}));

$('#deleteSelected').addEventListener('click', deleteSelected);

$('#zoomFit').addEventListener('click', () => setZoom('fit'));
$('#zoomDouble').addEventListener('click', () => setZoom('double'));
$('#zoomNative').addEventListener('click', () => setZoom('native'));
$('#undo').addEventListener('click', undo);
$('#redo').addEventListener('click', redo);
$('#reloadDraft').addEventListener('click', resetDraft);
elements.submit.addEventListener('click', submitAttempt);
$('#reopenFrame').addEventListener('click', reopenFrame);
$('#seedPrimary').addEventListener('click', () => seedAdjudication('primary'));
$('#seedVerifier').addEventListener('click', () => seedAdjudication('verifier'));
$('#toggleVerifierOverlay').addEventListener('click', event => {
  configureAdjudicationWorkbench(
    state.adjudicationSeed,
    !state.referenceAttempt
  );
  renderDraft();
});
$('#previousFrame').addEventListener('click', () => loadFrame(state.index - 1));
$('#nextFrame').addEventListener('click', () => loadFrame(state.index + 1));
$('#previousFrameInspector').addEventListener('click', () => loadFrame(state.index - 1));
$('#nextFrameInspector').addEventListener('click', () => loadFrame(state.index + 1));
$('#previousQueuePage').addEventListener('click', () => {
  if (!beforeLeaving() || state.page <= 0) return;
  state.page -= 1;
  loadFrame(state.page * PAGE_SIZE, true);
});
$('#nextQueuePage').addEventListener('click', () => {
  if (!beforeLeaving()) return;
  state.page += 1;
  loadFrame(state.page * PAGE_SIZE, true);
});
$('#splitFilter').addEventListener('change', () => {
  if (!beforeLeaving()) return;
  state.dirty = false;
  applyFilters();
  if (state.filtered.length) loadFrame(0, true); else clearFrame();
});
$('#stateFilter').addEventListener('change', () => {
  if (!beforeLeaving()) return;
  state.dirty = false;
  applyFilters();
  if (state.filtered.length) loadFrame(0, true); else clearFrame();
});

document.addEventListener('keydown', event => {
  const tag = event.target?.tagName?.toLowerCase();
  const typing = tag === 'input' || tag === 'textarea' || tag === 'select';
  if ((event.metaKey || event.ctrlKey) && event.key === 'Enter') {
    event.preventDefault();
    submitAttempt();
    return;
  }
  if (typing) return;
  if (
    state.selectedPosePoint &&
    ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(event.key)
  ) {
    const person = selectedPerson();
    const pose = person ? poseForPerson(person.id) : null;
    const point = pose?.[state.selectedPosePoint];
    if (point?.visibility === 'visible' && isEditable()) {
      event.preventDefault();
      const horizontal = event.key === 'ArrowLeft' || event.key === 'ArrowRight';
      const direction = ['ArrowLeft', 'ArrowUp'].includes(event.key) ? -1 : 1;
      const step = (event.altKey ? 5 : 1) /
        (horizontal ? state.view.frame.width : state.view.frame.height);
      mutate(() => {
        const coordinate = horizontal ? 'x' : 'y';
        point[coordinate] = Math.max(
          0,
          Math.min(1, point[coordinate] + direction * step)
        );
        refreshPoseEvaluability(pose);
      });
      return;
    }
  }
  if (state.selected && ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(event.key)) {
    const found = findMark(state.selected);
    if (found && isEditable()) {
      event.preventDefault();
      const horizontal = event.key === 'ArrowLeft' || event.key === 'ArrowRight';
      const direction = ['ArrowLeft', 'ArrowUp'].includes(event.key) ? -1 : 1;
      const step = (event.altKey ? 5 : 1) /
        (horizontal ? state.view.frame.width : state.view.frame.height);
      mutate(() => {
        const box = found.item.bbox;
        if (event.shiftKey) {
          const dimension = horizontal ? 'width' : 'height';
          const origin = horizontal ? 'x' : 'y';
          box[dimension] = Math.max(
            .001,
            Math.min(1 - box[origin], box[dimension] + direction * step)
          );
        } else {
          const origin = horizontal ? 'x' : 'y';
          const dimension = horizontal ? 'width' : 'height';
          box[origin] = Math.max(
            0,
            Math.min(1 - box[dimension], box[origin] + direction * step)
          );
        }
      });
      return;
    }
  }
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'z') {
    event.preventDefault();
    event.shiftKey ? redo() : undo();
    return;
  }
  const key = event.key.toLowerCase();
  if (key === '0') setZoom('fit');
  if (key === '2') setZoom('double');
  if (key === '1') setZoom('native');
  const tool = { p: 'person', b: 'volleyball', l: 'lookalike', i: 'ignore' }[key];
  if (tool) $(`[data-tool="${tool}"]`).click();
  if (key === 'j' && !$('#previousFrame').disabled) $('#previousFrame').click();
  if (key === 'k' && !$('#nextFrame').disabled) $('#nextFrame').click();
  if (
    (event.key === 'Delete' || event.key === 'Backspace') &&
    state.selectedPosePoint
  ) {
    const person = selectedPerson();
    if (person && isEditable()) {
      event.preventDefault();
      const pointName = state.selectedPosePoint;
      const restorePoseToolFocus =
        event.target?.classList?.contains('pose-point');
      mutate(() => {
        const pose = poseForPerson(person.id, true);
        pose[pointName] = {
          x: null,
          y: null,
          visibility: 'not-assessable',
        };
        pose.pose_evaluable = false;
        pose.reason = `${pointName.replace('_', ' ')} is not assessable`;
        state.selectedPosePoint = null;
      });
      if (restorePoseToolFocus) {
        $(`#pointTools [data-point="${CSS.escape(pointName)}"]`)?.focus();
      }
    }
    return;
  }
  if ((event.key === 'Delete' || event.key === 'Backspace') && state.selected) {
    event.preventDefault();
    deleteSelected();
  }
});

window.addEventListener('beforeunload', event => {
  if (!state.dirty || window.FILM_ROOM_CAMPAIGN?.remote) return;
  event.preventDefault();
  event.returnValue = '';
});
window.addEventListener('pagehide', () => {
  for (const source of privateImageCache.values()) {
    Promise.resolve(source).then(url => URL.revokeObjectURL(url));
  }
  privateImageCache.clear();
});
window.matchMedia('(max-width: 599px)').addEventListener('change', refreshControls);
elements.image.addEventListener('load', () => renderZoom(false));
window.addEventListener('resize', () => renderZoom());

loadDataset().catch(error => {
  setStatus(window.FILM_ROOM_CAMPAIGN?.remote
    ? `Could not load this private campaign seat: ${error.message}.`
    : `Could not load the private v2 dataset: ${error.message}. Start annotation_server_v2.py.`);
  $('#frameIdentity').textContent = window.FILM_ROOM_CAMPAIGN?.remote
    ? 'Private campaign unavailable'
    : 'Local annotation server unavailable';
});
