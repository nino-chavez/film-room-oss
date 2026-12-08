const page = (title, eyebrow) => `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex,nofollow,noarchive">
  <title>${title}</title>
  <link rel="stylesheet" href="/campaign.css">
</head>
<body>
  <header class="appbar">
    <a class="brand" href="/" aria-label="Film Room Vision Review">
      <span class="mark">CB</span>
      <span><strong>Vision Review</strong><small>${eyebrow}</small></span>
    </a>
    <span class="boundary">Invite-only calibration · no model suggestions</span>
  </header>
  <main id="app" class="page" aria-live="polite">
    <section class="loading"><span class="spinner"></span><p>Opening the private campaign…</p></section>
  </main>
  <div id="toast" class="toast" role="status" hidden></div>
  <script src="/campaign.js"></script>
</body>
</html>`;

export const ownerPage = page('Vision Review — campaign owner', 'campaign owner');
export const reviewerPage = page('Vision Review — private reviewer seat', 'private reviewer seat');
export const inviteOnlyPage = `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex,nofollow,noarchive">
  <title>Film Room Vision Review</title>
  <link rel="stylesheet" href="/campaign.css">
</head>
<body>
  <main class="invite-only">
    <span class="mark">CB</span>
    <p class="eyebrow">Film Room Vision Review</p>
    <h1>This calibration workspace is invite-only.</h1>
    <p>Open the private capability link you received from the campaign owner. The link identifies an isolated review seat; it does not prove anyone’s legal identity.</p>
    <p class="fine">No public index · no model suggestions · source images remain private to campaign seats</p>
  </main>
</body>
</html>`;

export const campaignCss = `
:root {
  color-scheme: dark;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", sans-serif;
  --bg: #080a0d;
  --panel: #11141a;
  --raised: #191d24;
  --line: #303641;
  --text: #f4f6f8;
  --muted: #969eaa;
  --blue: #0a84ff;
  --green: #43d19e;
  --amber: #ffbe45;
  --red: #ff685f;
}
* { box-sizing: border-box; }
[hidden] { display: none !important; }
body { margin: 0; min-height: 100vh; background: var(--bg); color: var(--text); }
a { color: inherit; }
button, input, textarea { font: inherit; }
button, input, textarea {
  color: inherit; background: var(--raised); border: 1px solid var(--line); border-radius: 8px;
}
button { padding: 9px 12px; cursor: pointer; }
button:hover:not(:disabled) { background: #20252e; border-color: #576273; }
button:disabled { opacity: .42; cursor: not-allowed; }
button:focus-visible, input:focus-visible, textarea:focus-visible, a:focus-visible {
  outline: 2px solid var(--blue); outline-offset: 2px;
}
button.primary { background: var(--blue); border-color: var(--blue); color: white; font-weight: 650; }
button.danger { color: #ffaaa5; }
input, textarea { width: 100%; padding: 10px; }
textarea { min-height: 95px; resize: vertical; }
.appbar {
  min-height: 58px; padding: 9px clamp(14px, 3vw, 34px); display: flex; align-items: center;
  justify-content: space-between; gap: 18px; border-bottom: 1px solid var(--line); background: #0d1014;
}
.brand { display: flex; align-items: center; gap: 10px; text-decoration: none; }
.brand > span:last-child { display: grid; gap: 2px; }
.brand small, .boundary { color: var(--muted); font-size: 11px; }
.mark {
  width: 32px; height: 32px; display: grid; place-items: center; border-radius: 8px;
  background: var(--blue); color: white; font-size: 12px; font-weight: 800;
}
.page { width: min(1120px, calc(100% - 28px)); margin: 0 auto; padding: 46px 0 80px; }
.loading, .invite-only { display: grid; justify-items: center; text-align: center; color: var(--muted); }
.spinner { width: 24px; height: 24px; border: 3px solid #2e3540; border-top-color: var(--blue); border-radius: 50%; animation: spin .8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
.invite-only { width: min(580px, calc(100% - 32px)); margin: 16vh auto 0; }
.invite-only h1 { margin: 10px 0; font-size: clamp(26px, 5vw, 42px); }
.invite-only p { line-height: 1.6; }
.eyebrow { color: #65b2ff; font-size: 11px; font-weight: 750; letter-spacing: .12em; text-transform: uppercase; }
.fine { color: var(--muted); font-size: 12px; }
.hero { display: grid; grid-template-columns: minmax(0, 1.5fr) minmax(260px, .75fr); gap: 28px; align-items: end; margin-bottom: 28px; }
.hero h1 { margin: 6px 0 10px; font-size: clamp(30px, 5vw, 52px); line-height: 1.02; letter-spacing: -.035em; }
.hero p { max-width: 720px; margin: 0; color: #bcc3cc; line-height: 1.55; }
.status-card, .card {
  padding: 20px; border: 1px solid var(--line); border-radius: 13px; background: var(--panel);
}
.status-card strong { display: block; margin: 6px 0; font-size: 34px; }
.status-card small { color: var(--muted); }
progress { width: 100%; height: 7px; margin-top: 10px; accent-color: var(--blue); }
.grid { display: grid; grid-template-columns: 1.5fr .8fr; gap: 18px; align-items: start; }
.card + .card { margin-top: 18px; }
.card h2, .card h3 { margin: 0; }
.card-heading { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; margin-bottom: 16px; }
.card-heading p { margin: 5px 0 0; color: var(--muted); font-size: 13px; line-height: 1.45; }
.seat-list { display: grid; gap: 9px; }
.seat {
  display: grid; grid-template-columns: 38px minmax(120px, 1fr) minmax(150px, .8fr) auto;
  gap: 10px; align-items: center; padding: 10px; border: 1px solid #2a303a; border-radius: 10px; background: #0e1116;
}
.avatar { width: 34px; height: 34px; display: grid; place-items: center; border-radius: 50%; background: #1d3d5c; color: #b7dcff; font-weight: 750; }
.identity, .progress-copy { display: grid; gap: 3px; }
.identity small, .progress-copy small { color: var(--muted); }
.seat-actions { display: flex; gap: 5px; }
.seat-actions button { padding: 7px 9px; font-size: 11px; }
.badge { display: inline-flex; align-items: center; gap: 6px; width: max-content; padding: 4px 8px; border: 1px solid #365a4d; border-radius: 99px; color: #91e1c4; font-size: 10px; text-transform: uppercase; letter-spacing: .08em; }
.badge.locked { border-color: #69552b; color: #f2c876; }
.badge::before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: currentColor; }
.form { display: grid; gap: 9px; }
.form label { color: #c9ced5; font-size: 12px; }
.callout { padding: 14px; border: 1px solid #31506c; border-radius: 10px; background: #0e1c29; color: #c8d8e7; font-size: 13px; line-height: 1.5; }
.callout.warn { border-color: #654d1e; background: #261d0c; color: #f0d193; }
.actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 16px; }
.review-shell { width: min(760px, 100%); margin: 0 auto; }
.review-shell .hero { grid-template-columns: 1fr; }
.review-steps { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin: 18px 0; }
.review-step { padding: 14px; border: 1px solid var(--line); border-radius: 10px; background: #0e1116; }
.review-step strong { display: block; margin: 5px 0; }
.review-step small { color: var(--muted); line-height: 1.45; }
.token-result { margin-top: 12px; padding: 12px; border: 1px solid #365f88; border-radius: 9px; background: #102238; }
.token-result code { display: block; overflow-wrap: anywhere; margin: 8px 0; color: #b7dcff; font: 11px "SF Mono", monospace; }
.metrics { display: grid; grid-template-columns: repeat(3, 1fr); gap: 9px; }
.metric { padding: 13px; border: 1px solid var(--line); border-radius: 9px; }
.metric strong { display: block; margin-top: 5px; font-size: 25px; }
.disagreements { margin: 12px 0 0; padding-left: 20px; color: #d8dde4; }
.error { width: min(620px, 100%); margin: 40px auto; padding: 20px; border: 1px solid #7b3733; border-radius: 12px; background: #261312; }
.error h1 { margin-top: 0; }
.toast { position: fixed; right: 18px; bottom: 18px; max-width: 420px; padding: 12px 15px; border: 1px solid #48617a; border-radius: 9px; background: #162330; box-shadow: 0 15px 40px #0009; z-index: 5; }
@media (max-width: 800px) {
  .boundary { display: none; }
  .hero, .grid { grid-template-columns: 1fr; }
  .seat { grid-template-columns: 38px 1fr; }
  .progress-copy, .seat-actions { grid-column: 2; }
  .review-steps, .metrics { grid-template-columns: 1fr; }
}
`;

export const campaignClient = `
const app = document.querySelector('#app');
const toast = document.querySelector('#toast');
const storeKey = location.pathname === '/owner'
  ? 'film-room-vision-owner-capability'
  : 'film-room-vision-review-capability';
const hash = new URLSearchParams(location.hash.slice(1));
const fromHash = hash.get('token');
if (fromHash) sessionStorage.setItem(storeKey, fromHash);
const token = fromHash || sessionStorage.getItem(storeKey);
if (fromHash) history.replaceState(null, '', location.pathname);

const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, character => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
})[character]);

function showToast(message) {
  toast.textContent = message;
  toast.hidden = false;
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => { toast.hidden = true; }, 2600);
}

async function api(path, options = {}) {
  if (!token) throw new Error('This link is missing its private capability.');
  const headers = new Headers(options.headers || {});
  headers.set('Authorization', 'Bearer ' + token);
  if (options.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
  const response = await fetch(path, { ...options, headers });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.error || response.status + ' ' + response.statusText);
  return payload;
}

function failure(error) {
  app.innerHTML = '<section class="error"><p class="eyebrow">Could not open this seat</p><h1>' +
    escapeHtml(error.message) +
    '</h1><p>The invite may be incomplete, revoked, or expired. Ask the campaign owner for a fresh link.</p></section>';
}

function seatRow(seat) {
  const initials = seat.label.replace('Reviewer ', '').slice(0, 2);
  return '<article class="seat">' +
    '<span class="avatar">' + escapeHtml(initials) + '</span>' +
    '<span class="identity"><strong>' + escapeHtml(seat.display_name || seat.label) + '</strong>' +
    '<small>' + escapeHtml(seat.label) + ' · ' + escapeHtml(seat.status) + '</small></span>' +
    '<span class="progress-copy"><span>' + seat.sealed_count + ' of ' + seat.frame_count + ' sealed</span>' +
    '<progress max="' + seat.frame_count + '" value="' + seat.sealed_count + '"></progress>' +
    '<small>' + escapeHtml(seat.invite_state) + '</small></span>' +
    '<span class="seat-actions">' +
    (['revoked', 'removed'].includes(seat.status) ? '' :
      (seat.sealed_count
        ? '<button data-rotate="' + escapeHtml(seat.id) + '">Rotate link</button>'
        : '<button data-revoke="' + escapeHtml(seat.id) + '">Revoke</button>') +
      (seat.sealed_count === 0 ? '<button class="danger" data-remove="' + escapeHtml(seat.id) + '">Remove</button>' : '')) +
    '</span></article>';
}

async function renderOwner() {
  const data = await api('/api/owner/campaign');
  const percent = data.total_assignments
    ? Math.round(data.sealed_assignments / data.total_assignments * 100)
    : 0;
  app.innerHTML =
    '<section class="hero"><div><p class="eyebrow">Private calibration campaign</p>' +
    '<h1>' + escapeHtml(data.name) + '</h1>' +
    '<p>Each invite is a separate blind seat. Before the panel closes, this view exposes progress only—not labels, frame decisions, notes, or another reviewer’s work.</p></div>' +
    '<aside class="status-card"><span class="badge ' + (data.status === 'open' ? 'locked' : '') + '">' +
    escapeHtml(data.status === 'open' ? 'blind gate locked' : data.status) +
    '</span><strong>' + percent + '%</strong><small>' + data.sealed_assignments + ' of ' +
    data.total_assignments + ' independent frame reviews sealed</small><progress max="100" value="' +
    percent + '"></progress></aside></section>' +
    '<section class="grid"><div>' +
    '<article class="card"><div class="card-heading"><div><h2>Reviewer seats</h2>' +
    '<p>' + data.active_seats + ' active · ' + data.frame_count + ' frames each · capabilities are revocable</p></div></div>' +
    '<div class="seat-list">' + data.seats.map(seatRow).join('') + '</div></article>' +
    (data.results ? resultsMarkup(data.results) : '') +
    '</div><aside>' +
    '<article class="card"><div class="card-heading"><div><h2>Add a reviewer</h2>' +
    '<p>The private link is returned once. Production stores only its SHA-256 hash.</p></div></div>' +
    '<form id="addSeat" class="form"><label>Optional display name<input name="name" maxlength="80" placeholder="Jordan"></label>' +
    '<button class="primary" type="submit" ' + (data.status !== 'open' || data.active_seats >= 5 ? 'disabled' : '') + '>Create isolated invite</button></form>' +
    '<div id="newInvite"></div></article>' +
    '<article class="card"><div class="card-heading"><div><h2>Blind gate</h2><p>' +
    escapeHtml(data.gate.message) + '</p></div></div>' +
    '<div class="callout ' + (data.gate.ready ? '' : 'warn') + '">' +
    (data.gate.ready
      ? 'Every active reviewer is complete. Closing freezes the panel and computes pairwise agreement.'
      : 'Labels remain hidden. The gate becomes available only after every active seat seals every frame.') +
    '</div><div class="actions"><button id="closeCampaign" class="primary" ' +
    (!data.gate.ready || data.status !== 'open' ? 'disabled' : '') + '>Close panel and compute agreement</button></div></article>' +
    (data.status !== 'open' && data.results?.disagreement_frames > 0
      ? '<article class="card"><div class="card-heading"><div><h2>Separate adjudication</h2><p>Disagreements cannot be resolved by the owner or a reviewer seat.</p></div></div>' +
        '<button id="createAdjudicator" class="primary" ' + (data.adjudicator ? 'disabled' : '') + '>' +
        (data.adjudicator ? 'Adjudicator already assigned' : 'Create adjudicator invite') + '</button><div id="newAdjudicator"></div></article>'
      : '') +
    '</aside></section>';
  bindOwner(data);
}

function resultsMarkup(results) {
  const rate = results.pair_count ? Math.round(results.agreement_pairs / results.pair_count * 100) : 0;
  return '<article class="card"><div class="card-heading"><div><h2>Revealed comparison</h2>' +
    '<p>The panel was frozen before these results became available.</p></div></div>' +
    '<div class="metrics"><div class="metric"><span>Pair agreement</span><strong>' + rate + '%</strong></div>' +
    '<div class="metric"><span>Unanimous frames</span><strong>' + results.unanimous_frames + '</strong></div>' +
    '<div class="metric"><span>Needs adjudication</span><strong>' + results.disagreement_frames + '</strong></div></div>' +
    (results.disagreements.length
      ? '<ol class="disagreements">' + results.disagreements.map(item =>
          '<li>' + escapeHtml(item.clip_id) + ' · ' + escapeHtml(item.phase) + ' · ' +
          item.disagreeing_pairs + ' disagreeing pair' + (item.disagreeing_pairs === 1 ? '' : 's') + '</li>'
        ).join('') + '</ol>'
      : '<p class="callout">Every frame met the frozen pairwise agreement policy.</p>') +
    '</article>';
}

function bindOwner(data) {
  document.querySelector('#addSeat')?.addEventListener('submit', async event => {
    event.preventDefault();
    const name = new FormData(event.currentTarget).get('name')?.trim() || null;
    try {
      const created = await api('/api/owner/seats', {
        method: 'POST',
        body: JSON.stringify({ display_name: name }),
      });
      await renderOwner();
      const target = document.querySelector('#newInvite');
      target.innerHTML = '<div class="token-result"><strong>' + escapeHtml(created.label) +
        ' link—copy it now</strong><code>' + escapeHtml(created.invite_url) +
        '</code><button id="copyInvite">Copy private invite</button></div>';
      document.querySelector('#copyInvite').addEventListener('click', async () => {
        await navigator.clipboard.writeText(created.invite_url);
        showToast('Private reviewer invite copied');
      });
    } catch (error) { showToast(error.message); }
  });
  document.querySelectorAll('[data-revoke]').forEach(button => {
    button.addEventListener('click', async () => {
      if (!confirm('Revoke this invite? Existing authored records are preserved.')) return;
      try {
        await api('/api/owner/seats/' + encodeURIComponent(button.dataset.revoke) + '/revoke', {
          method: 'POST', body: '{}',
        });
        await renderOwner();
      } catch (error) { showToast(error.message); }
    });
  });
  document.querySelectorAll('[data-remove]').forEach(button => {
    button.addEventListener('click', async () => {
      if (!confirm('Remove this unstarted seat from the blind gate?')) return;
      try {
        await api('/api/owner/seats/' + encodeURIComponent(button.dataset.remove) + '/remove', {
          method: 'POST', body: '{}',
        });
        await renderOwner();
      } catch (error) { showToast(error.message); }
    });
  });
  document.querySelectorAll('[data-rotate]').forEach(button => {
    button.addEventListener('click', async () => {
      if (!confirm('Disable the old link and create a replacement for this same authored seat?')) return;
      try {
        const rotated = await api('/api/owner/seats/' + encodeURIComponent(button.dataset.rotate) + '/rotate', {
          method: 'POST', body: '{}',
        });
        await renderOwner();
        const target = document.querySelector('#newInvite');
        target.innerHTML = '<div class="token-result"><strong>Replacement link—copy it now</strong><code>' +
          escapeHtml(rotated.invite_url) + '</code><button id="copyInvite">Copy replacement invite</button></div>';
        document.querySelector('#copyInvite').addEventListener('click', async () => {
          await navigator.clipboard.writeText(rotated.invite_url);
          showToast('Replacement reviewer invite copied');
        });
      } catch (error) { showToast(error.message); }
    });
  });
  document.querySelector('#closeCampaign')?.addEventListener('click', async () => {
    if (!confirm('Freeze all reviewer submissions and reveal pairwise comparison?')) return;
    try {
      await api('/api/owner/close', { method: 'POST', body: '{}' });
      await renderOwner();
    } catch (error) { showToast(error.message); }
  });
  document.querySelector('#createAdjudicator')?.addEventListener('click', async () => {
    try {
      const created = await api('/api/owner/adjudicator', { method: 'POST', body: '{}' });
      const target = document.querySelector('#newAdjudicator');
      target.innerHTML = '<div class="token-result"><strong>Adjudicator link—copy it now</strong><code>' +
        escapeHtml(created.invite_url) + '</code><button id="copyAdjudicator">Copy adjudicator invite</button></div>';
      document.querySelector('#copyAdjudicator').addEventListener('click', async () => {
        await navigator.clipboard.writeText(created.invite_url);
        showToast('Private adjudicator invite copied');
      });
    } catch (error) { showToast(error.message); }
  });
}

async function renderReviewer() {
  const data = await api('/api/session');
  if (data.role === 'owner') {
    location.replace('/owner#token=' + encodeURIComponent(token));
    return;
  }
  if (data.role === 'adjudicator') {
    location.replace('/lab#token=' + encodeURIComponent(token));
    return;
  }
  const done = data.progress.sealed === data.progress.total;
  app.className = 'page review-shell';
  app.innerHTML =
    '<section class="hero"><div><p class="eyebrow">' + escapeHtml(data.seat.label) + ' · isolated seat</p>' +
    '<h1>' + (done ? 'Your independent review is sealed.' : data.progress.sealed ? 'Welcome back.' : 'Review what the pixels show.') + '</h1>' +
    '<p>This is a blind calibration task: label each still frame from the frozen policy. You will never see another reviewer’s labels, counts, notes, or frame progress here.</p></div></section>' +
    '<article class="card"><div class="card-heading"><div><h2>' + data.progress.sealed + ' of ' +
    data.progress.total + ' frames sealed</h2><p>Your drafts and sealed attempts persist to this private seat. Reopen this same invite on another browser to resume.</p></div>' +
    '<span class="badge ' + (done ? '' : 'locked') + '">' + (done ? 'complete' : 'private') + '</span></div>' +
    '<progress max="' + data.progress.total + '" value="' + data.progress.sealed + '"></progress>' +
    '<div class="review-steps"><div class="review-step"><span class="eyebrow">1 · Read</span><strong>Judge this frame</strong><small>Use pixels, not the sampled phase name.</small></div>' +
    '<div class="review-step"><span class="eyebrow">2 · Mark</span><strong>Label visible evidence</strong><small>People, target-rally ball, lookalikes, and ignores.</small></div>' +
    '<div class="review-step"><span class="eyebrow">3 · Seal</span><strong>Complete five checks</strong><small>Sealed attempts cannot be edited or replaced.</small></div></div>' +
    '<div class="callout">The link identifies one review seat, not a verified legal identity. Do not forward it or work together with another reviewer before the campaign closes.</div>' +
    '<div class="actions">' +
    (!done ? '<button id="enterLab" class="primary">' + (data.progress.sealed ? 'Resume at next frame' : 'Start private review') + '</button>' : '') +
    '</div></article>' +
    (done ? feedbackMarkup(data.feedback) : '');
  document.querySelector('#enterLab')?.addEventListener('click', () => {
    location.href = '/lab#token=' + encodeURIComponent(token);
  });
  document.querySelector('#feedbackForm')?.addEventListener('submit', async event => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    try {
      await api('/api/feedback', {
        method: 'PUT',
        body: JSON.stringify({
          rating: form.get('rating') ? Number(form.get('rating')) : null,
          confusing_text: form.get('confusing')?.trim() || null,
          improvement_text: form.get('improvement')?.trim() || null,
        }),
      });
      showToast('Workstation feedback saved separately from your labels');
      await renderReviewer();
    } catch (error) { showToast(error.message); }
  });
}

function feedbackMarkup(feedback) {
  return '<article class="card"><div class="card-heading"><div><h2>How did the workstation feel?</h2>' +
    '<p>This qualitative feedback is stored separately from frame labels.</p></div></div>' +
    '<form id="feedbackForm" class="form"><label>Ease of use (1 hard – 5 easy)<input name="rating" type="number" min="1" max="5" value="' +
    escapeHtml(feedback?.rating || '') + '"></label>' +
    '<label>What was confusing?<textarea name="confusing" maxlength="2000">' +
    escapeHtml(feedback?.confusing_text || '') + '</textarea></label>' +
    '<label>What would make repeated labeling faster?<textarea name="improvement" maxlength="2000">' +
    escapeHtml(feedback?.improvement_text || '') + '</textarea></label>' +
    '<button class="primary" type="submit">Save feedback</button></form></article>';
}

(location.pathname === '/owner' ? renderOwner() : renderReviewer()).catch(failure);
`;

export const campaignAuthClient = `
(() => {
  const key = 'film-room-vision-review-capability';
  const params = new URLSearchParams(location.hash.slice(1));
  const fromHash = params.get('token');
  if (fromHash) sessionStorage.setItem(key, fromHash);
  const token = fromHash || sessionStorage.getItem(key);
  if (!token) {
    location.replace('/review');
    return;
  }
  if (fromHash) history.replaceState(null, '', location.pathname);
  const nativeFetch = window.fetch.bind(window);
  window.fetch = (input, init = {}) => {
    const url = typeof input === 'string' ? input : input.url;
    if (!new URL(url, location.href).pathname.startsWith('/api/')) {
      return nativeFetch(input, init);
    }
    const headers = new Headers(init.headers || (typeof input === 'object' ? input.headers : undefined));
    headers.set('Authorization', 'Bearer ' + token);
    return nativeFetch(input, { ...init, headers });
  };
  window.FILM_ROOM_CAMPAIGN = {
    remote: true,
    token,
    async saveDraft(frameId, revision, draft) {
      const response = await window.fetch('/api/draft/' + encodeURIComponent(frameId), {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ revision, draft }),
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(payload.error || 'Draft could not be saved');
      return payload;
    },
    complete() {
      location.replace('/review#token=' + encodeURIComponent(token));
    },
  };
})();
`;

export function remoteLabHtml(source) {
  return source
    .replace('<title>Film Room Vision Lab v2</title>', '<title>Film Room Vision Review</title>')
    .replace(
      '<link rel="stylesheet" href="lab.css">',
      '<meta name="robots" content="noindex,nofollow,noarchive">\n  <link rel="stylesheet" href="/lab.css">',
    )
    .replace(
      '<span class="version">v2 evidence workflow</span>',
      '<span class="version">private campaign seat</span>',
    )
    .replace(
      'Local attempts only. Actor names are assertions, not proof of different humans. No training or product cutover occurs here.',
      'Private seat only. Your drafts and sealed attempts persist server-side. No reviewer sees another seat before the panel closes.',
    )
    .replace(
      '<p class="status" id="status" role="status">Loading local dataset…</p>',
      '<p class="status" id="status" role="status">Loading your private campaign seat…</p>',
    )
    .replace(
      '<script src="lab.js"></script>',
      '<script src="/campaign-auth.js"></script>\n  <script src="/lab.js"></script>',
    );
}
