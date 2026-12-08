from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT / "pipeline"))
import serve  # noqa: E402

APP = serve.page_text("app.html")
SETUP = serve.page_text("setup.html")
SHELL = (ROOT / "apps/shell/src-tauri/src/main.rs").read_text()
HELP = serve.page_text("help.html")
DELIVER = (ROOT / "pipeline" / "deliver-v2.js").read_text()


def test_one_working_event_is_the_shared_authority() -> None:
    for phrase in (
        'id="active-event"',
        "const ACTIVE_EVENT_KEY = 'film-room.active-event.v1'",
        "function setActiveEvent(eventName, redraw = true, announce = true)",
        "eventFilter = eventName",
        "$('#d-event').value = activeEvent",
        "$('#h-event').value = activeEvent",
        f"{serve.APP_NAME} — ${{activeEvent}}",
        "Review, Deliver, and Handoff now use this event.",
    ):
        assert phrase in APP
    assert '<option value="">all events</option>${eventOptions}' not in APP


def test_exceptional_scopes_and_library_entry_are_explicit() -> None:
    for phrase in (
        "New event · draft",
        "Reference view · All events",
        "library ? 'All events'",
        "setActiveEvent(clip.event_name, false)",
    ):
        assert phrase in APP


def test_direct_review_board_and_library_remain_distinct_workspaces() -> None:
    for phrase in (
        "direct-review-shell",
        "direct-review-card-grid",
        "Direct review clips in capture order",
        "direct-review-inspect",
        "direct-review-timeline",
        "direct-review-trim-marker",
        "selectedReviewLabel",
        "Undo last decision",
        "Library sources and saved selections",
        'id="library-sources"',
        "function drawLibrarySources()",
        "Saved searches",
    ):
        assert phrase in APP
    active_review = APP[
        APP.index("function loadReview()"):
        APP.index("document.addEventListener('keydown', event => {",
                  APP.index("function loadReview()"))
    ]
    assert "data-review-view" not in active_review
    assert "setReviewLayout" not in active_review
    assert '<dialog class="direct-review-inspect"' not in active_review
    assert '<div class="direct-review-inspect" role="region"' in active_review
    assert "shell.dataset.workspace = 'inspect'" in active_review
    assert "reviewApi?.contract !== 'desktop-review-v2'" in APP
    assert "setActiveEvent(clip.event_name, false)" in APP


def test_deliver_and_handoff_have_distinct_artifact_ownership() -> None:
    deliver = APP[APP.index('<section id="publish"'):APP.index('<section id="handoff"')]
    handoff = APP[APP.index('<section id="handoff"'):APP.index('<section id="jobs"')]
    groups = APP[APP.index("function drawHandoffGroups(ev)"):APP.index("// --- R6 caption drafts")]
    for phrase in (
        "Prepare a local output",
        'id="deliver-manifest"',
        'id="deliver-utility"',
        'href="/deliver-v2.css"',
        'src="/deliver-v2.js"',
    ):
        assert phrase in deliver or phrase in APP
    for output in (
        "Reviewed clips",
        "Highlight reel",
        "Event report",
        "Caption drafts",
        "Generated files",
    ):
        assert output in DELIVER
    assert 'id="deliver-caption-editor"' in DELIVER
    assert 'class="deliver2-caption-row"' in DELIVER
    assert 'id="h-captions"' not in deliver
    assert "Clip map" in groups
    assert "Editor folder package" in groups
    assert "Source references" in groups
    assert "caption" not in handoff.lower()


def test_contextual_readiness_and_destination_return_are_visible() -> None:
    for phrase in (
        'id="analysis-readiness"',
        "Fix preparation setup",
    ):
        assert phrase in APP
    for phrase in (
        "Delivery identity needs attention",
        "Set delivery identity",
        "/setup?mode=window&from=deliver",
        "Your event and current output will be preserved.",
    ):
        assert phrase in DELIVER
    for phrase in (
        'const RETURN_TARGETS = new Set(["ingest", "review", "deliver", "publish", "handoff", "library"])',
        "const returnHref = contextualReturn",
        "Your working event and ${returnLabel} destination are preserved.",
        "Settings saved. Return to ${returnLabel}; your working event is preserved.",
    ):
        assert phrase in SETUP


def test_repeat_use_density_and_completed_run_action() -> None:
    for phrase in (
        "workflow-task-band handoff2-task-header",
        'id="h-stale">Opening this screen starts no work',
        'class="handoff2-layout"',
        'id="handoff-primary-action"',
    ):
        assert phrase in APP
    for phrase in (
        "workflow-task-band deliver2-task-header",
        'data-deliver-action="open-review"',
        "window.filmRoomOpenDeliverKeys = openKeys",
        "View Activity",
        "The recorded output completed locally.",
    ):
        assert phrase in DELIVER or phrase in APP or phrase in (
            ROOT / "pipeline" / "deliver-v2.css"
        ).read_text()


def test_practice_guide_is_scoped_to_the_sample_event() -> None:
    assert f"const sampleGuide = eventFilter === '{serve.SAMPLE_EVENT}'" in APP
    assert f"clips.some(c => c.event_name === '{serve.SAMPLE_EVENT}')" not in APP


def test_native_and_help_language_follow_the_approved_ia() -> None:
    assert 'with_id("nav-publish", "Deliver")' in SHELL
    assert "present_utility_window(app, \"settings\"" in SHELL
    assert "open_utility_window" in SHELL
    assert "close_utility_window" in SHELL
    assert "<strong>Deliver:</strong>" in HELP
    assert "Deliver is for the recipient" in HELP
    assert "Handoff is for the next editor" in HELP
    assert 'id="glossary"' in HELP
