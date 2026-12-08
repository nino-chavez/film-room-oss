const $ = selector => document.querySelector(selector);
const $$ = selector => [...document.querySelectorAll(selector)];

const initialReviewers = [
  { id: 'a', label: 'Reviewer A', name: 'You', state: 'in progress', progress: 18, invite: 'Opened 2h ago' },
  { id: 'b', label: 'Reviewer B', name: 'Jordan', state: 'in progress', progress: 8, invite: 'Opened yesterday' },
  { id: 'c', label: 'Reviewer C', name: 'Waiting for reviewer', state: 'invited', progress: 0, invite: 'Sent today' },
];

const state = {
  reviewers: structuredClone(initialReviewers),
  activeReviewer: 'a',
  feedback: 0,
  revealed: false,
};

function activeReviewer() {
  return state.reviewers.find(reviewer => reviewer.id === state.activeReviewer);
}

function initials(reviewer) {
  if (reviewer.name === 'Waiting for reviewer') return reviewer.label.at(-1);
  return reviewer.name.split(/\s+/).map(part => part[0]).join('').slice(0, 2).toUpperCase();
}

function progressPercent(reviewer) {
  return Math.round((reviewer.progress / 30) * 100);
}

function allComplete() {
  return state.reviewers.length >= 2 && state.reviewers.every(reviewer => reviewer.progress === 30);
}

function toast(message) {
  const element = $('#toast');
  element.textContent = message;
  element.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => {
    element.hidden = true;
  }, 2200);
}

function route(name) {
  $$('[data-screen]').forEach(screen => {
    screen.hidden = screen.dataset.screen !== name;
  });
  window.location.hash = name;
  window.scrollTo(0, 0);
}

function renderOwner() {
  const total = state.reviewers.length * 30;
  const completed = state.reviewers.reduce((sum, reviewer) => sum + reviewer.progress, 0);
  const percent = total ? Math.round((completed / total) * 100) : 0;
  $('#panelProgress').textContent = `${percent}%`;
  $('#panelProgressBar').value = percent;
  $('#panelProgressBar').textContent = `${percent}%`;
  $('#panelProgressCopy').textContent = `${completed} of ${total} independent reviews sealed`;
  $('#seatCount').textContent = state.reviewers.length;
  $('#feedbackCount').textContent = state.feedback;

  const table = $('#reviewerTable');
  table.replaceChildren();
  state.reviewers.forEach(reviewer => {
    const row = document.createElement('article');
    row.className = 'reviewer-row';
    row.innerHTML = `
      <span class="avatar">${initials(reviewer)}</span>
      <span class="reviewer-identity">
        <strong>${reviewer.name}</strong>
        <small>${reviewer.label} · isolated seat</small>
      </span>
      <span class="seat-status">
        <b>${reviewer.state}</b>
        ${reviewer.invite}
      </span>
      <span class="seat-progress">
        <span>${reviewer.progress} of 30 sealed</span>
        <progress max="100" value="${progressPercent(reviewer)}">${progressPercent(reviewer)}%</progress>
      </span>
      <span class="row-actions">
        <button data-preview="${reviewer.id}">Preview</button>
        <button data-copy="${reviewer.id}">${reviewer.progress ? 'Copy link' : 'Copy invite'}</button>
        <button data-revoke="${reviewer.id}">Revoke</button>
      </span>
    `;
    table.append(row);
  });

  $$('[data-preview]').forEach(button => {
    button.addEventListener('click', () => openReviewer(button.dataset.preview));
  });
  $$('[data-copy]').forEach(button => {
    button.addEventListener('click', () => toast(`${state.reviewers.find(item => item.id === button.dataset.copy).label} prototype invite copied`));
  });
  $$('[data-revoke]').forEach(button => {
    button.addEventListener('click', () => {
      const reviewer = state.reviewers.find(item => item.id === button.dataset.revoke);
      if (reviewer.progress) {
        toast('Authored work must be preserved; remove this seat through a recorded owner decision.');
        return;
      }
      reviewer.state = 'revoked';
      reviewer.invite = 'Invite disabled';
      renderOwner();
      toast(`${reviewer.label} invite revoked`);
    });
  });

  const ready = allComplete();
  $('#revealResults').disabled = !ready || state.revealed;
  $('#gateSummary').textContent = state.revealed ? 'Closed' : ready ? 'Ready' : 'Locked';
  $('#gateSummary').classList.toggle('locked', !ready && !state.revealed);
  $('#gateCopy').textContent = state.revealed
    ? 'Results released after panel completion'
    : ready
      ? 'All active seats complete · owner action required'
      : 'Labels hidden until all active seats finish';
  $('#gateTitle').textContent = state.revealed
    ? 'Comparison released'
    : ready
      ? 'Every active reviewer is complete'
      : 'Waiting for every active reviewer';
  $('#gateDescription').textContent = state.revealed
    ? 'Pairwise agreement and the disagreement queue are now available.'
    : ready
      ? 'Close the panel to freeze submissions and compute agreement. This action is recorded.'
      : `When all ${state.reviewers.length} seats reach 30 of 30, you can close the panel and compute agreement. No one sees another person's work before then.`;
}

function renderReviewer() {
  const reviewer = activeReviewer();
  $('#reviewerSeat').textContent = reviewer.label;
  const personalName = reviewer.name && !['Waiting for reviewer', 'You'].includes(reviewer.name)
    ? `, ${reviewer.name}`
    : '';
  $('#reviewerGreeting').textContent = reviewer.progress
    ? `Welcome back${personalName}`
    : 'Your private workspace';
  $('#reviewerStatusLabel').textContent = reviewer.progress === 30 ? 'Review complete' : reviewer.progress ? 'Private review in progress' : 'Ready to begin';
  $('#reviewerProgressCopy').textContent = `${reviewer.progress} of 30 sealed`;
  $('#reviewerProgressBar').value = progressPercent(reviewer);
  $('#reviewerProgressBar').textContent = `${progressPercent(reviewer)}%`;
  $('#reviewerName').value = reviewer.name === 'Waiting for reviewer' || reviewer.name === 'You' ? '' : reviewer.name;
  $('#enterWorkspace').textContent = reviewer.progress ? reviewer.progress === 30 ? 'View completion' : `Resume at frame ${reviewer.progress + 1}` : 'Start review';
}

function openReviewer(id) {
  state.activeReviewer = id;
  renderReviewer();
  route('reviewer');
}

function renderWorkspace() {
  const reviewer = activeReviewer();
  $('#workspaceSeat').textContent = `${reviewer.label} · private workspace`;
  $('#labProgressCopy').textContent = `${reviewer.progress} of 30 sealed`;
  $('#labProgressBar').value = progressPercent(reviewer);
  $('#labProgressBar').textContent = `${progressPercent(reviewer)}%`;
  const frames = $('#mockFrames');
  frames.replaceChildren();
  for (let index = 0; index < 9; index += 1) {
    const number = Math.min(30, reviewer.progress + index + 1);
    const item = document.createElement('div');
    item.className = 'mock-frame';
    item.innerHTML = `
      <span class="mock-thumb"></span>
      <span><strong>C${2472 + number}</strong><small>frame ${number} · ${number <= reviewer.progress ? 'sealed' : number === reviewer.progress + 1 ? 'current' : 'waiting'}</small></span>
    `;
    frames.append(item);
  }
}

function enterWorkspace() {
  const reviewer = activeReviewer();
  const enteredName = $('#reviewerName').value.trim();
  if (enteredName) reviewer.name = enteredName;
  if (reviewer.progress === 30) {
    route('feedback');
    return;
  }
  reviewer.state = reviewer.progress ? 'in progress' : 'opened';
  reviewer.invite = 'Private progress saved';
  renderWorkspace();
  route('workspace');
}

function sealPrototypeFrame() {
  const reviewer = activeReviewer();
  reviewer.progress = Math.min(30, reviewer.progress + 1);
  reviewer.state = reviewer.progress === 30 ? 'complete' : 'in progress';
  reviewer.invite = reviewer.progress === 30 ? 'Finished just now' : 'Private progress saved';
  if (reviewer.progress === 30) {
    renderOwner();
    route('feedback');
    return;
  }
  renderWorkspace();
  toast(`Prototype frame sealed · ${reviewer.progress} of 30`);
}

function addReviewer() {
  if (state.reviewers.length >= 5) {
    toast('Campaigns support up to five active reviewer seats.');
    return;
  }
  const id = String.fromCharCode(97 + state.reviewers.length);
  state.reviewers.push({
    id,
    label: `Reviewer ${id.toUpperCase()}`,
    name: 'Waiting for reviewer',
    state: 'invited',
    progress: 0,
    invite: 'Created just now',
  });
  renderOwner();
  toast(`Reviewer ${id.toUpperCase()} invite created`);
}

function simulateComplete() {
  state.reviewers.forEach(reviewer => {
    reviewer.progress = 30;
    reviewer.state = 'complete';
    reviewer.invite = 'Finished';
  });
  state.feedback = Math.min(state.reviewers.length, 2);
  state.revealed = false;
  renderOwner();
  toast('Prototype panel complete · blind gate ready');
}

function resetPrototype() {
  state.reviewers = structuredClone(initialReviewers);
  state.activeReviewer = 'a';
  state.feedback = 0;
  state.revealed = false;
  renderOwner();
  route('owner');
  toast('Prototype reset');
}

$$('[data-route]').forEach(button => button.addEventListener('click', event => {
  event.preventDefault();
  renderOwner();
  route(button.dataset.route);
}));
$('#addReviewer').addEventListener('click', addReviewer);
$('#copyCampaignBrief').addEventListener('click', () => toast('Reviewer brief copied'));
$('#simulateComplete').addEventListener('click', simulateComplete);
$('#resetPrototype').addEventListener('click', resetPrototype);
$('#enterWorkspace').addEventListener('click', enterWorkspace);
$('#saveAndLeave').addEventListener('click', () => {
  renderReviewer();
  route('reviewer');
  toast('Prototype draft saved to this private seat');
});
$('#sealPrototypeFrame').addEventListener('click', sealPrototypeFrame);
$('#skipFeedback').addEventListener('click', () => {
  renderOwner();
  route('owner');
});
$('#sendFeedback').addEventListener('click', () => {
  if ($('#reviewerFeedback').value.trim()) state.feedback += 1;
  renderOwner();
  route('owner');
  toast('Prototype feedback saved separately');
});
$('#revealResults').addEventListener('click', () => {
  state.revealed = true;
  renderOwner();
  route('results');
});

renderOwner();
const initialRoute = ['owner', 'reviewer', 'workspace', 'feedback', 'results'].includes(location.hash.slice(1))
  ? location.hash.slice(1)
  : 'owner';
if (initialRoute === 'reviewer') renderReviewer();
if (initialRoute === 'workspace') renderWorkspace();
route(initialRoute);
