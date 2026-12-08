(() => {
  "use strict";

  const OUTPUTS = {
    reviewed: {
      title: "Reviewed clips",
      description:
        "Local MP4 files using saved Review decisions, trims, and corrections.",
      rail: "Local MP4 set",
      eyebrow: "Recipient output",
      job: "deliver_album",
    },
    highlights: {
      title: "Highlight reel",
      description:
        "One 9:16 reel built from clips you marked Highlight, in an explicit order.",
      rail: "One vertical reel",
      eyebrow: "Recipient output",
      job: "render_reel",
    },
    report: {
      title: "Event report",
      description:
        "A private local record of coverage, decisions, turnaround evidence, and generated artifacts.",
      rail: "Private HTML report",
      eyebrow: "Recipient output",
      job: "delivery_report",
    },
    captions: {
      title: "Caption drafts",
      description:
        "One selected draft at a time. Approval and copy remain local.",
      rail: "One draft at a time",
      eyebrow: "Recipient copy",
      job: null,
    },
    files: {
      title: "Generated files",
      description:
        "Completed local outputs backed by recorded jobs and files that still exist.",
      rail: "Recorded local artifacts",
      eyebrow: "Local output history",
      job: null,
    },
  };
  const OUTPUT_KEYS = Object.keys(OUTPUTS);
  const SESSION_OUTPUT = "film-room.deliver-v2.output";
  const PREFS_PREFIX = "film-room.deliver-v2.event.";

  const model = {
    event: "",
    output: readSessionOutput(),
    selectedClip: "",
    playing: false,
    exclusions: { reviewed: new Set(), highlights: new Set() },
    artifacts: [],
    backendKey: "",
    backendLoaded: false,
    backendRequest: 0,
    prefs: {},
    captions: [],
    captionsKey: "",
    captionsLoading: false,
    captionPlatform: "instagram",
    keysInvoker: null,
    previewInvoker: null,
  };

  function readSessionOutput() {
    try {
      const value = sessionStorage.getItem(SESSION_OUTPUT);
      return OUTPUTS[value] ? value : "reviewed";
    } catch {
      return "reviewed";
    }
  }

  function esc(value) {
    return String(value ?? "").replace(/[&<>"']/g, (character) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    })[character]);
  }

  function currentEventClips() {
    return clips.filter((clip) => clip.event_name === model.event);
  }

  function decisionTime(clip) {
    return (
      clip.review?.decided_at
      || clip.review_history?.at(-1)?.decided_at
      || clip.captured_at
      || clip.label
    );
  }

  function captureTime(clip) {
    return clip.captured_at || clip.shot_date || clip.label;
  }

  function sortedCandidates(output = model.output) {
    const scoped = currentEventClips();
    let candidates = scoped.filter((clip) => {
      if (output === "highlights" || output === "captions")
        return clip.review?.decision === "pick";
      return ["keep", "pick"].includes(clip.review?.decision);
    });
    if (output === "highlights") {
      const mode = model.prefs.reelOrderMode || "review";
      const base = [...candidates].sort((a, b) => {
        const left = mode === "capture" ? captureTime(a) : decisionTime(a);
        const right = mode === "capture" ? captureTime(b) : decisionTime(b);
        return left.localeCompare(right) || a.label.localeCompare(b.label);
      });
      const known = new Map(base.map((clip) => [clip.label, clip]));
      const stored = (model.prefs.reelOrder || []).filter((label) => known.has(label));
      const labels = [...stored, ...base.map((clip) => clip.label)
        .filter((label) => !stored.includes(label))];
      candidates = labels.map((label) => known.get(label));
      model.prefs.reelOrder = labels;
    } else if (output === "reviewed") {
      const mode = model.prefs.reviewedOrder || "capture";
      candidates.sort((a, b) => {
        const left = mode === "review" ? decisionTime(a) : captureTime(a);
        const right = mode === "review" ? decisionTime(b) : captureTime(b);
        return left.localeCompare(right) || a.label.localeCompare(b.label);
      });
    } else {
      candidates.sort((a, b) => a.label.localeCompare(b.label));
    }
    return candidates;
  }

  function includedCandidates(output = model.output) {
    const exclusions = model.exclusions[output] || new Set();
    return sortedCandidates(output).filter((clip) => !exclusions.has(clip.label));
  }

  function reviewFacts() {
    const scoped = currentEventClips();
    const reviewed = scoped.filter((clip) => clip.review).length;
    const highlights = scoped.filter((clip) => clip.review?.decision === "pick").length;
    return {
      total: scoped.length,
      reviewed,
      undecided: scoped.length - reviewed,
      highlights,
      deliverable: scoped.filter((clip) =>
        ["keep", "pick"].includes(clip.review?.decision)).length,
    };
  }

  function clipDuration(clip) {
    const adjustment = clip.adjustment || {};
    const start = adjustment.trim_start_s
      ?? clip.review?.adjusted_start_s
      ?? clip.start_s
      ?? 0;
    const end = adjustment.trim_end_s
      ?? clip.review?.adjusted_end_s
      ?? clip.end_s
      ?? start;
    return Math.max(0, Number(end) - Number(start));
  }

  function durationText(seconds) {
    const rounded = Math.max(0, Math.round(seconds));
    const hours = Math.floor(rounded / 3600);
    const minutes = Math.floor((rounded % 3600) / 60);
    const remainder = rounded % 60;
    return hours
      ? `${hours}:${String(minutes).padStart(2, "0")}:${String(remainder).padStart(2, "0")}`
      : `${minutes}:${String(remainder).padStart(2, "0")}`;
  }

  function bytesText(bytes) {
    const value = Number(bytes || 0);
    if (!value) return "size not recorded";
    if (value >= 1024 ** 3) return `${(value / 1024 ** 3).toFixed(1)} GB`;
    if (value >= 1024 ** 2) return `${Math.round(value / 1024 ** 2)} MB`;
    return `${Math.round(value / 1024)} KB`;
  }

  function countLabel(count, singular, plural = `${singular}s`) {
    return `${count} ${count === 1 ? singular : plural}`;
  }

  function mediaUrl(clip) {
    return "/media/" + encodeURI(String(clip.proxy_path || ""));
  }

  function thumbUrl(clip) {
    return thumbOf(clip.proxy_path);
  }

  function clipAdjusted(clip) {
    const adjustment = clip.adjustment;
    if (!adjustment) {
      return Boolean(
        clip.review?.adjusted_start_s != null
        || clip.review?.adjusted_end_s != null
      );
    }
    return Boolean(
      adjustment.trim_start_s != null
      || adjustment.trim_end_s != null
      || Number(adjustment.exposure || 0) !== 0
      || Number(adjustment.temperature || 6500) !== 6500
      || Number(adjustment.saturation || 1) !== 1
      || Number(adjustment.contrast || 1) !== 1
    );
  }

  function loadPrefs(event) {
    const defaults = {
      reviewedName: event,
      reviewedOrder: "capture",
      look: "auto",
      reference: {
        exposure: 0,
        temperature: 6500,
        saturation: 1,
        contrast: 1,
      },
      reelName: `${event} highlights`,
      reelOrderMode: "review",
      reelOrder: [],
      reportTitle: event,
    };
    try {
      const saved = JSON.parse(localStorage.getItem(PREFS_PREFIX + event) || "{}");
      return {
        ...defaults,
        ...saved,
        reference: { ...defaults.reference, ...(saved.reference || {}) },
      };
    } catch {
      return defaults;
    }
  }

  function savePrefs() {
    if (!model.event) return;
    try {
      localStorage.setItem(PREFS_PREFIX + model.event, JSON.stringify(model.prefs));
    } catch {
      /* A saved preference is useful, never required to preserve source work. */
    }
  }

  function setEvent(event) {
    if (model.event === event) return;
    model.event = event || "";
    model.selectedClip = "";
    model.playing = false;
    model.exclusions = { reviewed: new Set(), highlights: new Set() };
    model.artifacts = [];
    model.backendKey = "";
    model.backendLoaded = false;
    model.captions = [];
    model.captionsKey = "";
    model.captionsLoading = false;
    model.prefs = loadPrefs(model.event);
  }

  function jobsSignature() {
    return jobsList
      .filter((job) => job.event === model.event
        && ["deliver_album", "render_reel", "delivery_report"].includes(job.type))
      .map((job) => `${job.id}:${job.status}:${job.finished_at || ""}`)
      .join("|");
  }

  function focusOutputChoice(output) {
    const choice = document.querySelector(
      `.deliver2-output-choice[data-deliver-output="${CSS.escape(output)}"]`,
    );
    if (!choice) return;
    choice.focus({ preventScroll: true });
    choice.scrollIntoView({ block: "nearest", inline: "nearest" });
  }

  function renderPreservingOutputFocus() {
    const focusedOutput = document.activeElement
      ?.closest?.("[data-deliver-output]")?.dataset.deliverOutput;
    render();
    if (focusedOutput) focusOutputChoice(focusedOutput);
  }

  async function refreshBackend(force = false) {
    if (!model.event) return;
    const key = `${model.event}|${jobsSignature()}`;
    if (!force && model.backendKey === key) return;
    model.backendKey = key;
    model.backendLoaded = false;
    const request = ++model.backendRequest;
    try {
      const response = await fetch(
        `/api/deliver/state?event=${encodeURIComponent(model.event)}`,
      );
      const body = await response.json();
      if (!response.ok) throw new Error(body.error || "Deliver state unavailable");
      if (request !== model.backendRequest || body.event !== model.event) return;
      model.exclusions = { reviewed: new Set(), highlights: new Set() };
      for (const exclusion of body.exclusions || []) {
        model.exclusions[exclusion.output_type]?.add(exclusion.label);
      }
      model.artifacts = body.artifacts || [];
      model.backendLoaded = true;
      if (view === "publish") renderPreservingOutputFocus();
    } catch (error) {
      if (request !== model.backendRequest) return;
      model.backendLoaded = false;
      showProblem(
        "publish",
        `Could not read saved output exceptions or generated files. ${error.message}\n`
          + "Review decisions and existing files are unchanged. Retry by reopening Deliver.",
      );
    }
  }

  async function ensureCaptions(force = false) {
    if (!model.event || model.output !== "captions") return;
    const key = `${model.event}|${model.captionPlatform}`;
    if ((!force && model.captionsKey === key) || model.captionsLoading) return;
    model.captionsLoading = true;
    try {
      const response = await fetch(
        `/api/captions?event=${encodeURIComponent(model.event)}`
          + `&platform=${encodeURIComponent(model.captionPlatform)}`,
      );
      const body = await response.json();
      if (!response.ok) throw new Error(body.error || "Caption drafts unavailable");
      if (`${model.event}|${model.captionPlatform}` !== key) return;
      model.captions = body;
      model.captionsKey = key;
      if (!body.some((draft) => draft.label === model.selectedClip))
        model.selectedClip = body[0]?.label || "";
      if (view === "publish") renderPreservingOutputFocus();
    } catch (error) {
      showProblem(
        "publish",
        `Could not read caption drafts. ${error.message}\n`
          + "Saved caption edits are unchanged. Try the platform again.",
      );
    } finally {
      model.captionsLoading = false;
    }
  }

  function outputCount(key) {
    if (key === "reviewed") return includedCandidates("reviewed").length;
    if (key === "highlights") return includedCandidates("highlights").length;
    if (key === "captions") return sortedCandidates("captions").length;
    if (key === "report") return currentEventClips().length ? 1 : 0;
    return model.artifacts.length;
  }

  function outputStatus(key) {
    const type = OUTPUTS[key].job;
    const job = type ? lastJob(type, model.event) : null;
    if (jobActive(job)) return job.status === "queued" ? "Queued" : "Generating";
    if (jobRecoverable(job)) return "Needs attention";
    if (key === "captions") {
      const approved = model.captions.filter((draft) => draft.status === "approved").length;
      return `${approved} approved`;
    }
    return OUTPUTS[key].rail;
  }

  function renderOutputRail() {
    const target = document.querySelector("#deliver-output-list");
    if (!target) return;
    target.innerHTML = OUTPUT_KEYS.map((key) => `
      <button class="deliver2-output-choice" type="button"
        data-deliver-output="${key}" data-output="${key}"
        aria-current="${model.output === key ? "true" : "false"}"
        ${model.event ? "" : "disabled"}>
        <strong>${esc(OUTPUTS[key].title)}</strong>
        <span class="deliver2-output-count">${outputCount(key)}</span>
        <small>${esc(outputStatus(key))}</small>
      </button>`).join("");
  }

  function currentJob() {
    const type = OUTPUTS[model.output].job;
    return type ? lastJob(type, model.event) : null;
  }

  function canonical(value) {
    if (Array.isArray(value)) return value.map(canonical);
    if (!value || typeof value !== "object") return value;
    return Object.fromEntries(
      Object.keys(value).sort().map((key) => [key, canonical(value[key])]),
    );
  }

  function revisionNumber(value) {
    return value == null ? null : Number(value);
  }

  function decisionRevisionIdentity(revision) {
    if (!revision) return null;
    return {
      id: revisionNumber(revision.id),
      decision: revision.decision || null,
      decided_at: revision.decided_at || null,
      rationale: revision.rationale ?? null,
    };
  }

  function adjustmentRevisionIdentity(revision) {
    if (!revision) return null;
    return {
      trim_start_s: revisionNumber(revision.trim_start_s),
      trim_end_s: revisionNumber(revision.trim_end_s),
      exposure: revisionNumber(revision.exposure),
      temperature: revisionNumber(revision.temperature),
      saturation: revisionNumber(revision.saturation),
      contrast: revisionNumber(revision.contrast),
      updated_at: revision.updated_at || null,
    };
  }

  function resolvedTrimIdentity(clip) {
    return {
      trim_start_s: revisionNumber(
        clip.adjustment?.trim_start_s
          ?? clip.review?.adjusted_start_s
          ?? clip.start_s,
      ),
      trim_end_s: revisionNumber(
        clip.adjustment?.trim_end_s
          ?? clip.review?.adjusted_end_s
          ?? clip.end_s,
      ),
    };
  }

  function clipSnapshotMatchesCurrentRevision(snapshot, clip) {
    if (!snapshot || !clip) return false;
    const trim = resolvedTrimIdentity(clip);
    return revisionNumber(snapshot.clip_id) === revisionNumber(clip.id)
      && snapshot.label === clip.label
      && snapshot.proxy_path === clip.proxy_path
      && JSON.stringify(canonical(
        decisionRevisionIdentity(snapshot.decision_revision),
      )) === JSON.stringify(canonical(decisionRevisionIdentity(clip.review)))
      && revisionNumber(snapshot.trim_start_s) === trim.trim_start_s
      && revisionNumber(snapshot.trim_end_s) === trim.trim_end_s
      && JSON.stringify(canonical(
        adjustmentRevisionIdentity(snapshot.adjustment_revision),
      )) === JSON.stringify(canonical(adjustmentRevisionIdentity(clip.adjustment)));
  }

  function manifestSettingsMatch(manifest) {
    const current = launchArgs();
    delete current.labels;
    delete current.manifest;
    delete current.clip_snapshot;
    return JSON.stringify(canonical(manifest.settings || {}))
      === JSON.stringify(canonical(current));
  }

  function jobMatchesCurrentManifest(job) {
    if (!job) return false;
    const args = jobArgs(job);
    if (model.output === "report")
      return (args.title || model.event) === (model.prefs.reportTitle || model.event);
    if (!["reviewed", "highlights"].includes(model.output)) return true;
    const manifest = args.manifest;
    if (!manifest
      || manifest.version !== 1
      || manifest.event !== model.event
      || manifest.output_type !== model.output
      || !manifestSettingsMatch(manifest)) return false;
    const candidates = includedCandidates();
    const order = manifest.order || [];
    if (JSON.stringify(order) !== JSON.stringify(
      candidates.map((clip) => clip.label),
    )) return false;
    if (!Array.isArray(manifest.clips)
      || manifest.clips.length !== candidates.length) return false;
    return candidates.every((clip, index) =>
      clipSnapshotMatchesCurrentRevision(manifest.clips[index], clip));
  }

  function renderStateBanner() {
    const target = document.querySelector("#deliver-state");
    const facts = reviewFacts();
    const job = currentJob();
    target.hidden = false;
    if (!model.backendLoaded) {
      target.dataset.state = "running";
      target.innerHTML = "<strong>Reading saved output state</strong>"
        + "<span>Checking durable exceptions and recorded local files…</span>";
      return;
    }
    if (jobActive(job)) {
      const progress = job.total_n
        ? `${job.done_n ?? 0} of ${job.total_n} complete`
        : job.stage || "work in progress";
      target.dataset.state = "running";
      target.innerHTML = `<strong>${job.status === "queued" ? "Output queued" : "Generating locally"}</strong>
        <span>${esc(progress)}${job.detail ? ` · ${esc(job.detail)}` : ""}
          The job uses its saved manifest; later changes apply next time.</span>
        <button type="button" data-deliver-action="activity">View Activity</button>`;
      return;
    }
    if (jobRecoverable(job)) {
      target.dataset.state = "failed";
      target.innerHTML = `<strong>Generation needs attention</strong>
        <span>${esc(jobConsequence(job))}${job.detail ? ` ${esc(job.detail)}` : ""}</span>
        <button type="button" data-deliver-action="activity">View Activity</button>`;
      return;
    }
    if (job?.status === "done" && jobMatchesCurrentManifest(job)) {
      target.dataset.state = "complete";
      target.innerHTML = `<strong>${esc(OUTPUTS[model.output].title)} complete</strong>
        <span>The recorded output completed locally. Source footage and Review decisions are unchanged.</span>
        <button type="button" data-deliver-action="select-files">Generated files</button>`;
      return;
    }
    if (facts.undecided) {
      const consequence = {
        reviewed:
          "Undecided clips are excluded from this reviewed-clips manifest. "
          + "Generate the reviewed set, or return to Review.",
        highlights:
          "Undecided clips are excluded from this reel manifest. "
          + "Generate the current Highlight reel, or return to Review.",
        report:
          "Undecided clips are excluded from the report's reviewed work. "
          + "Generate from recorded facts, or return to Review.",
        captions:
          "Undecided clips are not eligible for caption drafts. "
          + "Continue with Highlight drafts, or return to Review.",
        files:
          "Undecided clips are excluded from new output manifests. "
          + "Recorded generated-file history is unchanged.",
      }[model.output];
      target.dataset.state = "incomplete";
      target.innerHTML = `<strong>${facts.undecided} ${facts.undecided === 1 ? "clip remains" : "clips remain"} undecided</strong>
        <span>${esc(consequence)}</span>
        <button type="button" data-deliver-action="open-review">Open Review</button>`;
      return;
    }
    target.hidden = true;
    target.innerHTML = "";
  }

  function manifestHeader() {
    const output = OUTPUTS[model.output];
    const clipsForOutput = ["reviewed", "highlights"].includes(model.output)
      ? includedCandidates() : [];
    document.querySelector("#deliver-manifest-eyebrow").textContent = output.eyebrow;
    document.querySelector("#deliver-manifest-title").textContent = output.title;
    document.querySelector("#deliver-manifest-description").textContent = output.description;
    const summary = document.querySelector("#deliver-manifest-summary");
    if (["reviewed", "highlights"].includes(model.output)) {
      const seconds = clipsForOutput.reduce((sum, clip) => sum + clipDuration(clip), 0);
      summary.innerHTML = `<strong>${clipsForOutput.length} ${clipsForOutput.length === 1 ? "clip" : "clips"}</strong>
        <span>${durationText(seconds)} source duration${model.output === "highlights" ? " · 9:16" : ""}</span>`;
    } else if (model.output === "report") {
      summary.innerHTML = "<strong>Private report</strong><span>HTML · local file</span>";
    } else if (model.output === "captions") {
      const approved = model.captions.filter((draft) => draft.status === "approved").length;
      summary.innerHTML = `<strong>${approved} of ${model.captions.length} approved</strong>
        <span>${esc(model.captionPlatform)} drafts</span>`;
    } else {
      summary.innerHTML = `<strong>${countLabel(model.artifacts.length, "artifact")}</strong>
        <span>Recorded local outputs</span>`;
    }
  }

  function renderToolbar() {
    const target = document.querySelector("#deliver-toolbar");
    if (model.output === "reviewed") {
      target.innerHTML = `<span><strong>Membership:</strong> Keep + Highlight · Reject and Undecided excluded</span>
        <span class="deliver2-toolbar-actions">${includedCandidates().length} included
          <select id="deliver-reviewed-order" aria-label="Reviewed clips manifest order">
            <option value="capture"${model.prefs.reviewedOrder === "capture" ? " selected" : ""}>Capture order</option>
            <option value="review"${model.prefs.reviewedOrder === "review" ? " selected" : ""}>Review order</option>
          </select></span>`;
    } else if (model.output === "highlights") {
      target.innerHTML = `<span><strong>Membership:</strong> clips you marked Highlight</span>
        <span class="deliver2-toolbar-actions">Order is explicit · ${includedCandidates().length} included
          <button type="button" data-deliver-action="reset-order">Reset order</button></span>`;
    } else if (model.output === "captions") {
      target.innerHTML = `<span><strong>${sortedCandidates("captions").length} highlights</strong> · select one draft to edit</span>
        <span class="deliver2-toolbar-actions"><select id="deliver-caption-platform"
          aria-label="Caption platform">
          ${[
            ["instagram", "instagram"],
            ["tiktok", "tiktok"],
            ["youtube_short", "youtube short"],
            ["x", "x"],
          ].map(([value, label]) => `<option value="${value}"${
            model.captionPlatform === value ? " selected" : ""
          }>${label}</option>`).join("")}
        </select></span>`;
    } else if (model.output === "report") {
      target.innerHTML = "<span><strong>Preview:</strong> recorded event facts and generated artifacts only</span>"
        + "<span>Private · contains player frames</span>";
    } else {
      target.innerHTML = "<span><strong>Recorded history:</strong> completed jobs with files still present</span>"
        + "<span>No upload, publication, or receipt is inferred</span>";
    }
  }

  // Library and Review replace an unresolvable thumbnail with a styled
  // `asset missing — LABEL` placeholder (pipeline/app.html:7106, :2454). That
  // treatment did not survive the v1 -> deliver-v2 extraction, so a thumbnail
  // the operator cleared, moved, or never finished writing painted the
  // browser's own broken-image glyph here instead. Assigned after the innerHTML
  // rather than as an `onerror=` attribute: serve.py's CSP blocks inline event
  // handlers by design (_inline_script_csp). Called from every render path that
  // emits these tiles, because each one replaces the whole subtree.
  function wireMissingThumbs(root) {
    root.querySelectorAll("img[data-clip-label]").forEach((img) => {
      img.onerror = function () {
        const text = `asset missing — ${this.dataset.clipLabel || "clip"}`;
        const placeholder = document.createElement("div");
        placeholder.className = "brokenph";
        // The caption row's thumbnail slot is 46px wide and already prints the
        // label beside it, so the full sentence goes to the tooltip there.
        placeholder.textContent = "thumbCompact" in this.dataset ? "asset missing" : text;
        placeholder.title = text;
        this.replaceWith(placeholder);
      };
    });
  }

  function clipCard(clip, index) {
    const exclusions = model.exclusions[model.output];
    const included = !exclusions.has(clip.label);
    const selected = model.selectedClip === clip.label;
    const duration = durationText(clipDuration(clip));
    const order = model.output === "highlights"
      ? `<span class="deliver2-card-order">${index + 1}</span>` : "";
    const orderActions = model.output === "highlights"
      ? `<div class="deliver2-order-actions">
          <button type="button" data-deliver-action="move-clip" data-direction="-1"
            data-label="${esc(clip.label)}" aria-label="Move ${esc(clip.label)} earlier">↑</button>
          <button type="button" data-deliver-action="move-clip" data-direction="1"
            data-label="${esc(clip.label)}" aria-label="Move ${esc(clip.label)} later">↓</button>
        </div>` : "";
    const media = selected && model.playing
      ? `<video muted playsinline preload="metadata" src="${esc(mediaUrl(clip))}"
          aria-label="${esc(clip.label)} output preview"></video>`
      : `<img loading="lazy" src="${esc(thumbUrl(clip))}"
          data-clip-label="${esc(clip.label)}" alt="">`;
    return `<article class="deliver2-card" data-label="${esc(clip.label)}"
        data-selected="${selected}" data-included="${included}"
        data-playing="${selected && model.playing}">
      ${order}
      <button class="deliver2-card-media" type="button"
        data-deliver-action="select-clip" data-label="${esc(clip.label)}"
        data-duration="${esc(duration)}"
        aria-label="Select ${esc(clip.label)} in manifest">${media}</button>
      <div class="deliver2-card-body">
        <div><strong>${esc(clip.label)}</strong>
          <span>${clip.review?.decision === "pick" ? "Highlight" : "Keep"}</span></div>
        <div><span>${clipAdjusted(clip) ? "saved trim + correction" : "full saved clip"}</span>
          <button class="deliver2-text-button" type="button"
            data-deliver-action="preview" data-label="${esc(clip.label)}">Preview</button></div>
        ${orderActions}
      </div>
      <label class="deliver2-card-toggle">
        <input type="checkbox" data-deliver-action="toggle-include"
          data-label="${esc(clip.label)}" ${included ? "checked" : ""}
          ${model.backendLoaded ? "" : "disabled"}>
        <span>Include in this output</span>
      </label>
    </article>`;
  }

  function renderMediaManifest() {
    const candidates = sortedCandidates();
    if (!candidates.some((clip) => clip.label === model.selectedClip))
      model.selectedClip = candidates[0]?.label || "";
    const target = document.querySelector("#deliver-manifest");
    if (!candidates.length) {
      target.innerHTML = `<div class="deliver2-empty"><h3>No clips in this manifest</h3>
        <p>${model.output === "highlights"
          ? "Mark a clip Highlight in Review before generating a reel."
          : "Mark at least one clip Keep or Highlight in Review."}</p>
        <button class="btn" type="button" data-deliver-action="open-review">Open Review</button></div>`;
      return;
    }
    target.innerHTML = `<div class="deliver2-manifest-grid" role="grid"
      aria-label="${esc(OUTPUTS[model.output].title)} manifest">
      ${candidates.map(clipCard).join("")}</div>`;
    wireMissingThumbs(target);
  }

  function renderReport() {
    const facts = reviewFacts();
    const artifactRows = model.artifacts.length
      ? model.artifacts.map((artifact) =>
        `<div><span>${esc(artifact.name)}</span><strong>${esc(artifact.kind)}</strong></div>`,
      ).join("")
      : "<div><span>Generated recipient outputs</span><strong>None recorded yet</strong></div>";
    document.querySelector("#deliver-manifest").innerHTML = `
      <article class="deliver2-report" aria-label="Private event report preview">
        <header><span>Private event report</span>
          <h4>${esc(model.prefs.reportTitle || model.event)}</h4>
          <span>Generated locally for recipient review</span></header>
        <div class="deliver2-report-metrics">
          <div><strong>${facts.total}</strong><span>clips captured</span></div>
          <div><strong>${facts.reviewed}</strong><span>reviewed by the operator</span></div>
          <div><strong>${facts.highlights}</strong><span>highlights selected</span></div>
        </div>
        <h4>Recorded local outputs</h4>
        <div class="deliver2-facts">${artifactRows}</div>
        <h4>Turnaround evidence</h4>
        <p>Shown only when capture and completed-output timestamps are recorded.
          No upload, sending, recipient receipt, or publication is inferred.</p>
        <p class="deliver2-private">This report contains player frames. Handle it privately;
          do not post it publicly.</p>
      </article>`;
  }

  function renderCaptions() {
    const target = document.querySelector("#deliver-manifest");
    if (model.captionsLoading && !model.captions.length) {
      target.innerHTML = '<div class="deliver2-empty"><h3>Reading caption drafts…</h3></div>';
      return;
    }
    if (!model.captions.length) {
      target.innerHTML = `<div class="deliver2-empty"><h3>No caption drafts yet</h3>
        <p>Caption drafts are available for clips you marked Highlight.</p>
        <button class="btn" type="button" data-deliver-action="open-review">Open Review</button></div>`;
      return;
    }
    if (!model.captions.some((draft) => draft.label === model.selectedClip))
      model.selectedClip = model.captions[0].label;
    target.innerHTML = `<div class="deliver2-caption-list" role="list"
      aria-label="Caption drafts">${model.captions.map((draft) => `
      <button class="deliver2-caption-row" type="button" role="listitem"
        data-deliver-action="select-caption" data-label="${esc(draft.label)}"
        aria-current="${model.selectedClip === draft.label ? "true" : "false"}">
        <img loading="lazy" src="${esc(thumbUrl(
          currentEventClips().find((clip) => clip.label === draft.label) || {},
        ))}" data-clip-label="${esc(draft.label)}" data-thumb-compact alt="">
        <span><strong>${esc(draft.label)}</strong>
          <small>${esc(draft.rationale || "Operator highlight")}</small></span>
        <span class="deliver2-caption-state">${draft.status === "approved" ? "Approved" : "Draft"}</span>
      </button>`).join("")}</div>`;
    wireMissingThumbs(target);
  }

  function renderArtifacts() {
    const target = document.querySelector("#deliver-manifest");
    if (!model.backendLoaded) {
      target.innerHTML = '<div class="deliver2-empty"><h3>Reading generated files…</h3></div>';
      return;
    }
    if (!model.artifacts.length) {
      target.innerHTML = `<div class="deliver2-empty"><h3>No generated files yet</h3>
        <p>Choose Reviewed clips, Highlight reel, or Event report to create a local output.</p>
        <button class="btn" type="button" data-deliver-output="reviewed">Choose Reviewed clips</button></div>`;
      return;
    }
    target.innerHTML = `<div class="deliver2-artifact-list" role="list"
      aria-label="Generated local files">${model.artifacts.map((artifact) => {
        const details = [
          artifact.count ? `${artifact.count} ${artifact.count === 1 ? "item" : "items"}` : "",
          artifact.duration_s ? durationText(artifact.duration_s) : "",
          bytesText(artifact.size_bytes),
          artifact.completed_at ? `completed ${artifact.completed_at}` : "",
          artifact.sidecar ? "sidecar recorded" : "job record",
        ].filter(Boolean).join(" · ");
        return `<article class="deliver2-artifact-row" role="listitem">
          <span class="deliver2-artifact-kind">${esc(artifact.kind)}</span>
          <span><strong>${esc(artifact.name)}</strong><small>${esc(details)}</small></span>
          <button type="button" data-deliver-action="reveal-artifact"
            data-artifact="${esc(artifact.reveal)}">Reveal</button>
        </article>`;
      }).join("")}</div>`;
  }

  function jobStateMarkup(job) {
    if (!job) return "";
    if (jobActive(job)) {
      const count = job.total_n
        ? `${job.done_n ?? 0} of ${job.total_n} complete`
        : job.stage || job.status;
      return `<div class="deliver2-job-state" tabindex="-1" id="deliver-generation-state">
        <strong>${job.status === "queued" ? "Queued locally" : "Generating locally"}</strong>
        ${job.total_n ? `<progress max="${job.total_n}" value="${job.done_n ?? 0}"></progress>` : ""}
        <span>${esc(count)}</span>
        <small>${esc(job.detail || jobConsequence(job))}</small></div>`;
    }
    if (jobRecoverable(job)) {
      return `<div class="deliver2-job-state" tabindex="-1" id="deliver-generation-state">
        <strong>Recorded attempt: ${esc(job.status)}</strong>
        <span>${esc(job.detail || "The run stopped before completion.")}</span>
        <small>${esc(jobConsequence(job))}</small></div>`;
    }
    if (job.status === "done" && jobMatchesCurrentManifest(job)) {
      return `<div class="deliver2-job-state" tabindex="-1" id="deliver-generation-state">
        <strong>Output complete</strong>
        <span>Completed ${esc(job.finished_at || "locally")}.</span>
        <small>Source footage and Review decisions are unchanged.</small></div>`;
    }
    return "";
  }

  function primarySpec() {
    const job = currentJob();
    const count = includedCandidates().length;
    if (model.output === "captions") {
      const draft = model.captions.find((item) => item.label === model.selectedClip);
      return {
        label: draft?.status === "approved" ? "Caption approved" : "Approve draft",
        disabled: !draft || draft.status === "approved",
        consequence: "Saves approval locally. Nothing is posted or sent.",
      };
    }
    if (model.output === "files") {
      return {
        label: "Reveal recorded output",
        disabled: !model.artifacts.length,
        consequence: "Opens a recorded local location. No files are changed.",
      };
    }
    if (jobActive(job)) {
      return {
        label: job.status === "queued" ? "Output queued…" : "Generating locally…",
        disabled: true,
        consequence: "You may leave Deliver. The supervised job continues locally.",
      };
    }
    if (job?.status === "done" && jobMatchesCurrentManifest(job)) {
      return {
        label: model.output === "report" ? "Reveal private report" : "Reveal generated output",
        consequence: "Opens the recorded local result.",
      };
    }
    if (model.output === "reviewed") {
      const brandMissing = deliveryIdentityNeedsRecovery();
      return {
        label: brandMissing
          ? "Set delivery identity"
          : `Generate ${count} local ${count === 1 ? "file" : "files"}`,
        disabled: !count || !model.backendLoaded,
        consequence: brandMissing
          ? "Opens Settings. Your event, manifest, and entered output name are preserved."
          : "Writes reviewed MP4 files locally. Nothing uploads or posts.",
      };
    }
    if (model.output === "highlights") {
      return {
        label: `Generate reel from ${count} ${count === 1 ? "highlight" : "highlights"}`,
        disabled: !count || !model.backendLoaded,
        consequence: `Renders the exact ordered manifest to one local 9:16 MP4.`,
      };
    }
    return {
      label: "Generate private report",
      disabled: !currentEventClips().length,
      consequence: "Writes one local HTML report containing player frames. Nothing is sent.",
    };
  }

  function actionMarkup(extra = "") {
    const spec = primarySpec();
    return `<div class="deliver2-actions">
      <button class="deliver2-primary" id="deliver-primary-action"
        data-cta="primary" type="button" ${spec.disabled ? "disabled" : ""}>${esc(spec.label)}</button>
      ${extra}
      <p class="deliver2-action-consequence">${esc(spec.consequence)}</p>
    </div>`;
  }

  function deliveryIdentityNeedsRecovery() {
    const brand = typeof doctorState !== "undefined" ? doctorState?.checks?.brand : null;
    return Boolean(brand && brand.status !== "ok");
  }

  function brandRecovery() {
    if (!deliveryIdentityNeedsRecovery()) return "";
    return `<div class="deliver2-warning"><strong>Delivery identity needs attention</strong>
      <p>Set both saved brand marks before generating branded reviewed clips.
        Your event and current output will be preserved.</p></div>`;
  }

  function utilityHeading(title, meta) {
    return `<div class="deliver2-utility-heading">
      <h3 id="deliver-utility-title">${esc(title)}</h3><span>${esc(meta)}</span></div>`;
  }

  function reviewedUtility() {
    const candidates = includedCandidates();
    const job = currentJob();
    const look = model.prefs.look || "auto";
    const reference = model.prefs.reference;
    const refFields = look === "reference" ? `
      <label><span>Exposure</span><input type="number" step=".1" min="-2" max="2"
        data-deliver-pref="reference.exposure" value="${esc(reference.exposure)}"></label>
      <label><span>Temperature</span><input type="number" step="50" min="3000" max="10000"
        data-deliver-pref="reference.temperature" value="${esc(reference.temperature)}"></label>
      <label><span>Saturation</span><input type="number" step=".05" min=".5" max="1.5"
        data-deliver-pref="reference.saturation" value="${esc(reference.saturation)}"></label>
      <label><span>Contrast</span><input type="number" step=".05" min=".5" max="1.5"
        data-deliver-pref="reference.contrast" value="${esc(reference.contrast)}"></label>` : "";
    const cancel = jobActive(job)
      ? '<button class="deliver2-secondary" type="button" data-deliver-action="cancel-job">Cancel generation</button>'
      : job?.status === "done" && jobMatchesCurrentManifest(job)
        ? '<button class="deliver2-secondary" type="button" data-deliver-action="generate-again">Generate again</button>'
        : "";
    return `<div class="deliver2-utility-stack">
      ${utilityHeading("Reviewed clips settings", countLabel(candidates.length, "file"))}
      ${brandRecovery()}
      ${jobStateMarkup(job)}
      <section class="deliver2-utility-section"><h4>Event look</h4>
        <div class="deliver2-segmented" role="group" aria-label="Event look">
          ${[["none", "None"], ["auto", "Auto"], ["reference", "Reference"]]
            .map(([value, label]) => `<button type="button"
              data-deliver-action="look" data-value="${value}"
              aria-pressed="${look === value ? "true" : "false"}">${label}</button>`)
            .join("")}</div>
        <p>Applied after each clip's saved correction. Source footage is unchanged.</p>
        ${refFields}</section>
      <section class="deliver2-utility-section">
        <label><span>Delivery name</span><input id="deliver-reviewed-name"
          value="${esc(model.prefs.reviewedName)}"></label>
        <dl class="deliver2-facts">
          <div><dt>Membership</dt><dd>${countLabel(candidates.length, "reviewed clip")}</dd></div>
          <div><dt>Format</dt><dd>MP4 · source orientation preserved</dd></div>
          <div><dt>Destination</dt><dd>Local output / ${esc(model.event)} / album</dd></div>
          <div><dt>Manifest</dt><dd>Clip, source, decision, trim, correction, and settings snapshot</dd></div>
        </dl></section>
      ${actionMarkup(cancel)}</div>`;
  }

  function highlightsUtility() {
    const job = currentJob();
    const candidates = includedCandidates();
    const cancel = jobActive(job)
      ? '<button class="deliver2-secondary" type="button" data-deliver-action="cancel-job">Cancel generation</button>'
      : job?.status === "done" && jobMatchesCurrentManifest(job)
        ? '<button class="deliver2-secondary" type="button" data-deliver-action="generate-again">Generate again</button>'
        : "";
    return `<div class="deliver2-utility-stack">
      ${utilityHeading("Highlight reel settings", countLabel(candidates.length, "clip"))}
      ${jobStateMarkup(job)}
      <section class="deliver2-utility-section">
        <label><span>Reel name</span><input id="deliver-reel-name"
          value="${esc(model.prefs.reelName)}"></label>
        <label><span>Starting order</span><select id="deliver-reel-order">
          <option value="review"${model.prefs.reelOrderMode === "review" ? " selected" : ""}>Review order</option>
          <option value="capture"${model.prefs.reelOrderMode === "capture" ? " selected" : ""}>Capture order</option>
          ${model.prefs.reelOrderMode === "custom"
            ? '<option value="custom" selected disabled>Custom order</option>' : ""}
        </select></label>
        <dl class="deliver2-facts">
          <div><dt>Membership</dt><dd>${countLabel(candidates.length, "operator highlight")}</dd></div>
          <div><dt>Frame</dt><dd>9:16 portrait</dd></div>
          <div><dt>Window</dt><dd>Saved trim or measured moment window</dd></div>
          <div><dt>Playback</dt><dd>4× slow motion · straight cuts</dd></div>
        </dl></section>
      ${actionMarkup(cancel)}</div>`;
  }

  function reportUtility() {
    const job = currentJob();
    const cancel = jobActive(job)
      ? '<button class="deliver2-secondary" type="button" data-deliver-action="cancel-job">Cancel generation</button>'
      : "";
    return `<div class="deliver2-utility-stack">
      ${utilityHeading("Event report settings", "Private")}
      ${jobStateMarkup(job)}
      <section class="deliver2-utility-section">
        <label><span>Event title for the recipient</span><input id="deliver-report-title"
          value="${esc(model.prefs.reportTitle)}"></label>
        <dl class="deliver2-facts">
          <div><dt>Includes</dt><dd>Coverage, decisions, turnaround evidence, artifacts</dd></div>
          <div><dt>Excludes</dt><dd>Analysis scores, editor package, inferred delivery</dd></div>
          <div><dt>Privacy</dt><dd>Contains player frames · handle privately</dd></div>
          <div><dt>Format</dt><dd>Local HTML file</dd></div>
        </dl></section>
      ${actionMarkup(cancel)}</div>`;
  }

  function captionUtility() {
    const draft = model.captions.find((item) => item.label === model.selectedClip);
    if (!draft) {
      return `<div class="deliver2-utility-stack">
        ${utilityHeading("Caption draft", "None selected")}
        <section class="deliver2-utility-section"><p>Select an eligible highlight draft.</p></section>
      </div>`;
    }
    return `<div class="deliver2-utility-stack">
      ${utilityHeading(`${draft.label} caption`, draft.status === "approved" ? "Approved" : "Draft")}
      <section class="deliver2-utility-section"><p>Based on confirmed event facts,
        confirmed tags, and your rationale. Unconfirmed detector hints are not asserted.</p>
        <label><span>${esc(model.captionPlatform)} draft</span>
          <textarea id="deliver-caption-editor" data-label="${esc(draft.label)}">${esc(draft.text)}</textarea>
        </label>
        ${draft.flags?.length ? `<div class="deliver2-warning"><strong>Copy check</strong>
          <p>${esc(draft.flags.join(" · "))}</p></div>` : ""}
      </section>
      ${actionMarkup('<button class="deliver2-secondary" type="button" data-deliver-action="copy-caption">Copy caption</button>')}
    </div>`;
  }

  function filesUtility() {
    const action = model.artifacts.length
      ? actionMarkup()
      : `<div class="deliver2-actions deliver2-actions-empty">
          <p class="deliver2-action-consequence">No recorded local output is available to reveal.</p>
        </div>`;
    return `<div class="deliver2-utility-stack">
      ${utilityHeading("Generated files", countLabel(model.artifacts.length, "artifact"))}
      <section class="deliver2-utility-section"><p>Only completed jobs whose local
        files still exist appear here. Generation does not imply upload, publication,
        sending, or recipient receipt.</p>
        <dl class="deliver2-facts">
          <div><dt>Sidecars</dt><dd>Exact membership and renderer settings where supported</dd></div>
          <div><dt>History</dt><dd>Global attempts and logs remain in Activity</dd></div>
          <div><dt>Source</dt><dd>Unchanged</dd></div>
        </dl></section>
      ${action}</div>`;
  }

  function renderUtility() {
    const target = document.querySelector("#deliver-utility");
    if (model.output === "reviewed") target.innerHTML = reviewedUtility();
    else if (model.output === "highlights") target.innerHTML = highlightsUtility();
    else if (model.output === "report") target.innerHTML = reportUtility();
    else if (model.output === "captions") target.innerHTML = captionUtility();
    else target.innerHTML = filesUtility();
  }

  function renderEmpty() {
    document.querySelector("#deliver-manifest-eyebrow").textContent = "Recipient outputs";
    document.querySelector("#deliver-manifest-title").textContent = "No current event";
    document.querySelector("#deliver-manifest-description").textContent =
      "Deliver needs saved Review decisions before it can derive a manifest.";
    document.querySelector("#deliver-manifest-summary").innerHTML = "";
    document.querySelector("#deliver-toolbar").innerHTML = "";
    document.querySelector("#deliver-state").hidden = true;
    document.querySelector("#deliver-manifest").innerHTML = `
      <div class="deliver2-empty"><h3>Deliver begins with a reviewed event</h3>
        <p>Add footage and make Keep, Highlight, or Reject decisions first.
          Deliver will then show the exact local outputs available to generate.</p>
        <button class="btn" type="button" data-deliver-action="open-review">Open Review</button>
      </div>`;
    document.querySelector("#deliver-utility").innerHTML = `
      <div class="deliver2-utility-stack">${utilityHeading("Nothing to configure", "")}
        <section class="deliver2-utility-section"><p>No output settings exist until
          an event has reviewed clips.</p></section></div>`;
  }

  function announce(message) {
    const announcer = document.querySelector("#context-announcer");
    if (announcer) announcer.textContent = message;
  }

  function render() {
    const facts = reviewFacts();
    document.querySelector("#publish").classList.toggle("has-work", Boolean(model.event));
    document.querySelector("#deliver-review-progress").textContent = model.event
      ? `${facts.reviewed} of ${facts.total} reviewed`
      : "No current event";
    document.querySelector("#d-n").textContent = model.event
      ? facts.undecided
        ? `${facts.undecided} undecided`
        : "Review complete"
      : "";
    renderOutputRail();
    if (!model.event) {
      renderEmpty();
      return;
    }
    manifestHeader();
    renderStateBanner();
    renderToolbar();
    if (["reviewed", "highlights"].includes(model.output)) renderMediaManifest();
    else if (model.output === "report") renderReport();
    else if (model.output === "captions") renderCaptions();
    else renderArtifacts();
    renderUtility();
  }

  function selectOutput(output, focus = true) {
    if (!OUTPUTS[output] || !model.event) return;
    stopPlayback();
    model.output = output;
    model.selectedClip = "";
    try { sessionStorage.setItem(SESSION_OUTPUT, output); } catch { /* optional */ }
    if (output === "captions") ensureCaptions();
    render();
    if (focus) focusOutputChoice(output);
    announce(`${OUTPUTS[output].title} selected. Inspect its exact manifest.`);
  }

  function selectClip(label, focus = true) {
    const candidate = sortedCandidates().find((clip) => clip.label === label);
    if (!candidate) return;
    stopPlayback();
    model.selectedClip = label;
    renderMediaManifest();
    if (focus) requestAnimationFrame(() =>
      document.querySelector(`.deliver2-card[data-label="${CSS.escape(label)}"] .deliver2-card-media`)?.focus());
    announce(`${label} selected in the ${OUTPUTS[model.output].title} manifest.`);
  }

  function stopPlayback() {
    const video = document.querySelector(".deliver2-card video");
    video?.pause();
    model.playing = false;
  }

  function togglePlayback() {
    if (!["reviewed", "highlights"].includes(model.output) || !model.selectedClip) return;
    model.playing = !model.playing;
    renderMediaManifest();
    const selector = `.deliver2-card[data-label="${CSS.escape(model.selectedClip)}"]`;
    const video = document.querySelector(`${selector} video`);
    if (model.playing && video)
      video.play().catch(() => announce("Playback is ready. Press Space again."));
    requestAnimationFrame(() =>
      document.querySelector(`${selector} .deliver2-card-media`)?.focus());
    announce(`${model.selectedClip} ${model.playing ? "playing" : "paused"}.`);
  }

  async function setExcluded(input) {
    const label = input.dataset.label;
    const excluded = !input.checked;
    input.disabled = true;
    showProblem("publish", "");
    try {
      const response = await fetch("/api/deliver/exclusions", {
        method: "POST",
        body: JSON.stringify({
          event: model.event,
          output_type: model.output,
          label,
          excluded,
        }),
      });
      const body = await response.json();
      if (!response.ok) throw new Error(body.error || "Exception was not saved");
      if (excluded) model.exclusions[model.output].add(label);
      else model.exclusions[model.output].delete(label);
      render();
      requestAnimationFrame(() =>
        document.querySelector(
          `.deliver2-card[data-label="${CSS.escape(label)}"] [data-deliver-action="toggle-include"]`,
        )?.focus());
      announce(`${label} ${excluded ? "excluded from" : "restored to"} this output. Its Review decision is unchanged.`);
    } catch (error) {
      input.checked = !excluded;
      input.disabled = false;
      showProblem(
        "publish",
        `Could not ${excluded ? "exclude" : "restore"} ${label}. ${error.message}\n`
          + "Its Review decision and current output membership are unchanged.",
      );
    }
  }

  function moveClip(label, direction) {
    const order = [...(model.prefs.reelOrder || [])];
    const index = order.indexOf(label);
    const destination = index + Number(direction);
    if (index < 0 || destination < 0 || destination >= order.length) return;
    [order[index], order[destination]] = [order[destination], order[index]];
    model.prefs.reelOrder = order;
    model.prefs.reelOrderMode = "custom";
    savePrefs();
    render();
    requestAnimationFrame(() =>
      document.querySelector(
        `[data-deliver-action="move-clip"][data-label="${CSS.escape(label)}"][data-direction="${direction}"]`,
      )?.focus());
    announce(`${label} moved to position ${destination + 1}.`);
  }

  function resetOrder() {
    model.prefs.reelOrder = [];
    if (model.prefs.reelOrderMode === "custom") model.prefs.reelOrderMode = "review";
    sortedCandidates("highlights");
    savePrefs();
    render();
    announce("Highlight order reset to its selected starting order.");
  }

  function openPreview(label, invoker) {
    const clip = currentEventClips().find((item) => item.label === label);
    if (!clip) return;
    model.previewInvoker = invoker || document.activeElement;
    document.querySelector("#deliver-preview-title").textContent = `${label} preview`;
    const video = document.querySelector("#deliver-preview-video");
    video.src = mediaUrl(clip);
    document.querySelector("#deliver-preview-facts").innerHTML = `
      <span>${clip.review?.decision === "pick" ? "Highlight" : "Keep"}</span>
      <span>${durationText(clipDuration(clip))}</span>
      <span>${clipAdjusted(clip) ? "Saved trim + correction" : "Full saved clip"}</span>
      <span>${model.exclusions[model.output]?.has(label) ? "Excluded from this output" : "Included in this output"}</span>`;
    document.querySelector("#deliver-preview").showModal();
    video.focus();
  }

  function closePreview() {
    const dialog = document.querySelector("#deliver-preview");
    if (!dialog.open) return;
    const video = document.querySelector("#deliver-preview-video");
    video.pause();
    video.removeAttribute("src");
    video.load();
    dialog.close();
    model.previewInvoker?.focus();
  }

  function openKeys() {
    model.keysInvoker = document.activeElement;
    const dialog = document.querySelector("#deliver-keys");
    dialog.showModal();
    dialog.querySelector('[data-deliver-action="close-keys"]').focus();
  }

  function closeKeys() {
    const dialog = document.querySelector("#deliver-keys");
    if (!dialog.open) return;
    dialog.close();
    model.keysInvoker?.focus();
  }

  async function revealArtifact(artifact) {
    showProblem("publish", "");
    try {
      const response = await fetch("/api/reveal", {
        method: "POST",
        body: JSON.stringify({ event: model.event, artifact }),
      });
      const body = await response.json();
      if (!response.ok || body.ok === false)
        throw new Error(body.error || "The recorded file is unavailable");
      announce("The recorded local output was revealed. No files were changed.");
    } catch (error) {
      showProblem(
        "publish",
        `Could not reveal that output. ${error.message}\n`
          + "The recorded job, source footage, and Review decisions are unchanged.",
      );
    }
  }

  function outputArtifactKind() {
    if (model.output === "reviewed") return "reviewed";
    if (model.output === "highlights") return "highlights";
    if (model.output === "report") return "report";
    return "outputs";
  }

  function launchArgs() {
    if (model.output === "reviewed") {
      const args = {
        event: model.event,
        labels: includedCandidates().map((clip) => clip.label),
        output_type: "reviewed",
        delivery_name: model.prefs.reviewedName || model.event,
        jobs: 4,
        force: true,
      };
      if (model.prefs.look === "reference") {
        args.grade_params = Object.fromEntries(Object.entries(model.prefs.reference)
          .map(([key, value]) => [key, Number(value)]));
      } else {
        args.grade = model.prefs.look !== "none";
      }
      return args;
    }
    if (model.output === "highlights") {
      return {
        event: model.event,
        labels: includedCandidates().map((clip) => clip.label),
        output_type: "highlights",
        reel_name: model.prefs.reelName || `${model.event} highlights`,
        order: model.prefs.reelOrderMode || "review",
        speed: 4,
        window: "apex",
      };
    }
    if (model.output === "report") {
      const facts = reviewFacts();
      return {
        event: model.event,
        title: model.prefs.reportTitle || model.event,
        output_type: "report",
        facts_snapshot: {
          clips: facts.total,
          reviewed: facts.reviewed,
          undecided: facts.undecided,
          highlights: facts.highlights,
          artifact_ids: model.artifacts.map((artifact) => artifact.id),
        },
      };
    }
    return {};
  }

  async function generateOutput() {
    const type = OUTPUTS[model.output].job;
    if (!type) return;
    const result = await launchJob(type, launchArgs(), "publish");
    if (!result) return;
    await refreshBackend(true);
    render();
    requestAnimationFrame(() =>
      document.querySelector("#deliver-generation-state")?.focus());
  }

  async function cancelCurrentJob() {
    const job = currentJob();
    if (!jobActive(job)) return;
    showProblem("publish", "");
    try {
      const response = await fetch(`/api/jobs/${job.id}/cancel`, { method: "POST" });
      const body = await response.json();
      if (!response.ok) throw new Error(body.error || "Cancellation was refused");
      await pollJobs();
      render();
      announce("Cancellation requested. Completed files remain recorded.");
    } catch (error) {
      showProblem(
        "publish",
        `Could not cancel this job. ${error.message}\n`
          + "Open Activity to confirm whether it is still running.",
      );
    }
  }

  async function saveCaption(approve = false) {
    const editor = document.querySelector("#deliver-caption-editor");
    const draft = model.captions.find((item) => item.label === model.selectedClip);
    if (!editor || !draft) return false;
    const text = editor.value;
    const send = async (overrideRationale = "") => {
      const response = await fetch("/api/captions", {
        method: "POST",
        body: JSON.stringify({
          label: draft.label,
          platform: model.captionPlatform,
          text,
          approve,
          override_rationale: overrideRationale,
        }),
      });
      return { response, body: await response.json() };
    };
    try {
      let result = await send();
      if (result.response.status === 409 && approve) {
        const reason = window.prompt(
          "This draft contains flagged copy. Enter the reason for approving it unchanged, or Cancel.",
          "",
        );
        if (!reason?.trim()) return false;
        result = await send(reason.trim());
      }
      if (!result.response.ok)
        throw new Error(result.body.error || "Caption was not saved");
      draft.text = text || draft.draft;
      draft.edited = Boolean(text);
      draft.status = result.body.status;
      draft.flags = result.body.flags || [];
      if (!text) await ensureCaptions(true);
      else render();
      announce(`${draft.label} ${approve ? "approved" : "saved"} locally. Nothing was posted.`);
      return true;
    } catch (error) {
      showProblem(
        "publish",
        `Could not save ${draft.label}. ${error.message}\n`
          + "The prior saved caption is unchanged. Copy remains a local action.",
      );
      return false;
    }
  }

  async function copyCaption() {
    const editor = document.querySelector("#deliver-caption-editor");
    if (!editor) return;
    try {
      await navigator.clipboard.writeText(editor.value);
      announce(`${model.selectedClip} caption copied. Nothing was posted or sent.`);
    } catch {
      editor.focus();
      editor.select();
      showProblem(
        "publish",
        "The system clipboard did not accept the copy request. The draft is selected; use the standard copy command.",
      );
    }
  }

  async function primaryAction(forceGenerate = false) {
    if (model.output === "captions") {
      await saveCaption(true);
      return;
    }
    if (model.output === "files") {
      await revealArtifact("outputs");
      return;
    }
    if (model.output === "reviewed" && deliveryIdentityNeedsRecovery()) {
      if (window.filmRoomOpenSettings) {
        window.filmRoomOpenSettings("identity");
      } else {
        window.location.href = "/setup?mode=window&from=deliver&section=identity";
      }
      return;
    }
    const job = currentJob();
    if (!forceGenerate && job?.status === "done" && jobMatchesCurrentManifest(job)) {
      await revealArtifact(outputArtifactKind());
      return;
    }
    await generateOutput();
  }

  function nearestCard(direction) {
    const cards = [...document.querySelectorAll(".deliver2-card")];
    const current = cards.find((card) => card.dataset.label === model.selectedClip);
    if (!current) return null;
    const source = current.getBoundingClientRect();
    const sx = source.left + source.width / 2;
    const sy = source.top + source.height / 2;
    return cards.filter((card) => card !== current).map((card) => {
      const rect = card.getBoundingClientRect();
      const dx = rect.left + rect.width / 2 - sx;
      const dy = rect.top + rect.height / 2 - sy;
      return { card, dx, dy };
    }).filter(({ dx, dy }) => {
      if (direction === "ArrowLeft") return dx < -4;
      if (direction === "ArrowRight") return dx > 4;
      if (direction === "ArrowUp") return dy < -4;
      return dy > 4;
    }).map((item) => {
      const horizontal = ["ArrowLeft", "ArrowRight"].includes(direction);
      return {
        ...item,
        score: (horizontal ? Math.abs(item.dx) : Math.abs(item.dy))
          + (horizontal ? Math.abs(item.dy) : Math.abs(item.dx)) * 2.2,
      };
    }).sort((a, b) => a.score - b.score)[0]?.card || null;
  }

  document.addEventListener("click", (event) => {
    if (!event.target.closest("#publish")) return;
    const output = event.target.closest("[data-deliver-output]");
    if (output) {
      selectOutput(output.dataset.deliverOutput);
      return;
    }
    const action = event.target.closest("[data-deliver-action]");
    if (!action) return;
    const kind = action.dataset.deliverAction;
    if (kind === "open-review") showView("review", true);
    else if (kind === "select-files") selectOutput("files");
    else if (kind === "select-clip") selectClip(action.dataset.label);
    else if (kind === "preview") openPreview(action.dataset.label, action);
    else if (kind === "close-preview") closePreview();
    else if (kind === "close-keys") closeKeys();
    else if (kind === "look") {
      model.prefs.look = action.dataset.value;
      savePrefs();
      renderUtility();
    } else if (kind === "move-clip")
      moveClip(action.dataset.label, action.dataset.direction);
    else if (kind === "reset-order") resetOrder();
    else if (kind === "select-caption") {
      model.selectedClip = action.dataset.label;
      renderCaptions();
      renderUtility();
      requestAnimationFrame(() =>
        document.querySelector(
          `.deliver2-caption-row[data-label="${CSS.escape(model.selectedClip)}"]`,
        )?.focus());
    } else if (kind === "copy-caption") copyCaption();
    else if (kind === "cancel-job") cancelCurrentJob();
    else if (kind === "generate-again") primaryAction(true);
    else if (kind === "reveal-artifact") revealArtifact(action.dataset.artifact);
    else if (kind === "activity") {
      document.querySelector("#strip")?.click();
      announce("Activity opened. The current job remains recorded.");
    }
  });

  document.addEventListener("change", (event) => {
    if (!event.target.closest("#publish")) return;
    const target = event.target;
    if (target.matches('[data-deliver-action="toggle-include"]')) {
      setExcluded(target);
    } else if (target.id === "deliver-reviewed-order") {
      model.prefs.reviewedOrder = target.value;
      savePrefs();
      render();
    } else if (target.id === "deliver-reel-order") {
      model.prefs.reelOrderMode = target.value;
      model.prefs.reelOrder = [];
      sortedCandidates("highlights");
      savePrefs();
      render();
    } else if (target.id === "deliver-caption-platform") {
      model.captionPlatform = target.value;
      model.captions = [];
      model.captionsKey = "";
      model.selectedClip = "";
      ensureCaptions();
      render();
    } else if (target.id === "deliver-reviewed-name") {
      model.prefs.reviewedName = target.value.trim() || model.event;
      savePrefs();
    } else if (target.id === "deliver-reel-name") {
      model.prefs.reelName = target.value.trim() || `${model.event} highlights`;
      savePrefs();
    } else if (target.id === "deliver-report-title") {
      model.prefs.reportTitle = target.value.trim() || model.event;
      savePrefs();
      renderReport();
    } else if (target.matches("[data-deliver-pref]")) {
      const [, key] = target.dataset.deliverPref.split(".");
      model.prefs.reference[key] = Number(target.value);
      savePrefs();
    }
  });

  document.addEventListener("focusout", (event) => {
    if (event.target.id === "deliver-caption-editor") saveCaption(false);
  });

  document.addEventListener("keydown", (event) => {
    if (view !== "publish") return;
    const editable = event.target.matches(
      "input, textarea, select, [contenteditable='true']",
    );
    if (event.key === "?" && !editable) {
      event.preventDefault();
      openKeys();
      return;
    }
    if (event.key === "Escape") {
      if (document.querySelector("#deliver-preview").open) {
        event.preventDefault();
        closePreview();
      } else if (document.querySelector("#deliver-keys").open) {
        event.preventDefault();
        closeKeys();
      }
      return;
    }
    if ((event.metaKey || event.ctrlKey) && event.key === "Enter" && !editable) {
      event.preventDefault();
      document.querySelector("#deliver-primary-action:not(:disabled)")?.click();
      return;
    }
    const choice = event.target.closest(".deliver2-output-choice");
    if (choice && ["ArrowUp", "ArrowDown"].includes(event.key)) {
      event.preventDefault();
      const choices = [...document.querySelectorAll(".deliver2-output-choice:not(:disabled)")];
      const index = choices.indexOf(choice);
      const next = Math.max(0, Math.min(
        choices.length - 1,
        index + (event.key === "ArrowDown" ? 1 : -1),
      ));
      selectOutput(choices[next].dataset.deliverOutput);
      return;
    }
    const media = event.target.closest(".deliver2-card-media");
    if (media && event.key === " ") {
      event.preventDefault();
      if (model.selectedClip !== media.dataset.label)
        model.selectedClip = media.dataset.label;
      togglePlayback();
      return;
    }
    if (media && ["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(event.key)) {
      event.preventDefault();
      const card = nearestCard(event.key);
      if (card) selectClip(card.dataset.label);
    }
  });

  document.addEventListener("click", (event) => {
    if (event.target.id === "deliver-primary-action") primaryAction();
  });

  window.filmRoomOpenDeliverKeys = openKeys;
  if (window.__FILMROOM_TEST__) {
    window.__FILMROOM_TEST__.deliverManifestCurrency = Object.freeze({
      adjustmentRevisionIdentity,
      clipSnapshotMatchesCurrentRevision,
      decisionRevisionIdentity,
      resolvedTrimIdentity,
    });
  }
  window.drawDesktopDeliver = () => {
    setEvent(document.querySelector("#d-event")?.value || activeEvent || "");
    render();
    refreshBackend();
    if (model.output === "captions") ensureCaptions();
  };
})();
