from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_handoff_uses_one_target_aware_package_workspace() -> None:
    html = (ROOT / "pipeline/app.html").read_text(encoding="utf-8")
    script = (ROOT / "pipeline/handoff-v2.js").read_text(encoding="utf-8")
    handoff = html[
        html.index('<section id="handoff"') : html.index('<section id="jobs"')
    ]

    assert 'href="/handoff-v2.css"' in html
    assert 'src="/handoff-v2.js"' in html
    for selector in (
        "handoff-state",
        "handoff-membership",
        "handoff-package-title",
        "handoff-item-preview",
        "handoff-utility",
        "handoff-primary-action",
        "handoff-keys",
    ):
        assert selector in html
    assert "handoff2-layout" in handoff
    assert "handoff2-package-panel" in handoff
    assert "handoff2-utility-panel" in handoff
    assert "Clip map</h3>" not in handoff
    assert "Editor folder package</h3>" not in handoff
    assert "Source references</h3>" not in handoff

    for contract_copy in (
        "Prepare work for an editor",
        "Continue on this Mac",
        "Another editor",
        "Local editor package",
        "Portable editor package",
        "Media",
        "Selections / Highlights",
        "Selections / By match",
        "Selections / Confirmed tags",
        "clip-map-v",
        "edit-plan-v",
        "README",
    ):
        assert contract_copy in html + script


def test_handoff_entry_has_no_automatic_work_and_no_detector_authority() -> None:
    html = (ROOT / "pipeline/app.html").read_text(encoding="utf-8")
    script = (ROOT / "pipeline/handoff-v2.js").read_text(encoding="utf-8")

    # Decision 0046 explicitly supersedes production's visit-triggered rebuild.
    for removed_behavior in (
        "allowAutoBuild",
        "hAutoFired",
        "detector-fires",
        "H_COMP_TAGS",
    ):
        assert removed_behavior not in script
    assert "Opening Handoff performed no build, copy, export, or repair" in script
    assert "operator-confirmed" in script
    assert "detector-only" in script
    assert "not editor truth" in script
    assert "detector-fires" not in html
    assert "unconfirmed analysis hints" not in html


def test_handoff_distinguishes_media_from_reviewed_decision_maps() -> None:
    script = (ROOT / "pipeline/handoff-v2.js").read_text(encoding="utf-8")

    for boundary in (
        "Keep + Highlight",
        "decision records",
        "Reject",
        "rejected media",
        "Undecided",
        "excluded",
    ):
        assert boundary in script
    assert "mediaCount" in script
    assert "decisionCount" in script
    assert "clip-map-v" in script
    assert "edit-plan-v" in script


def test_handoff_names_the_interchange_version_the_package_writes() -> None:
    # The page once hard-coded v1.2 while the package wrote whatever
    # export_clipmap.CONTRACT_VERSION said; a bump would have shown the
    # operator file names that do not exist in the package.
    import re
    import sys
    sys.path.insert(0, str(ROOT / "pipeline"))
    import export_clipmap

    script = (ROOT / "pipeline/handoff-v2.js").read_text(encoding="utf-8")
    declared = re.search(r'const INTERCHANGE_VERSION = "([0-9.]+)";', script)
    assert declared and declared.group(1) == export_clipmap.CONTRACT_VERSION
    assert "-v1." not in script.replace(declared.group(0), "")


def test_handoff_distinguishes_clip_entries_from_unique_source_work() -> None:
    script = (ROOT / "pipeline/handoff-v2.js").read_text(encoding="utf-8")

    for source_contract in (
        "mediaEntryCount",
        "uniqueSourceCount",
        "media clip entry",
        "unique source file",
        "unique original",
        "Copied and verified once per recorded original",
    ):
        assert source_contract in script
    portable_action = script[script.index("function actionLabel()") :]
    assert "uniqueSourceCount()" in portable_action
    assert "mediaCount()} media files" not in portable_action


def test_handoff_locks_active_target_and_consumes_portable_destination() -> None:
    script = (ROOT / "pipeline/handoff-v2.js").read_text(encoding="utf-8")

    for active_job_contract in (
        "activeJobMode",
        "choice.disabled = locked",
        "The active package keeps its recorded target until the job finishes.",
        "model.target = immutableMode",
    ):
        assert active_job_contract in script
    assert 'state.manifest?.mode === "portable"' in script
    assert 'model.portableDestination = ""' in script
    assert "completedPortableDestinationWasConsumed" in script


def test_handoff_names_target_consequences_and_honest_interchange() -> None:
    script = (ROOT / "pipeline/handoff-v2.js").read_text(encoding="utf-8")

    for consequence in (
        "recorded source folders remain mounted",
        "Media is not copied",
        "local folder or attached drive",
        "verify",
        "Nothing uploads or sends automatically",
        "no timeline or editor project",
        "nothing is uploaded, sent, opened, or received automatically",
    ):
        assert consequence in script
    for prohibited_claim in (
        "Create Premiere project",
        "Create Resolve project",
        "Create Final Cut project",
        "Generate editor timeline",
        "Upload package",
        "Send package",
        "Recipient received",
    ):
        assert prohibited_claim not in script


def test_handoff_recovery_keyboard_and_responsive_contracts_are_source_bound() -> None:
    script = (ROOT / "pipeline/handoff-v2.js").read_text(encoding="utf-8")
    css = (ROOT / "pipeline/handoff-v2.css").read_text(encoding="utf-8")
    server = (ROOT / "pipeline/serve.py").read_text(encoding="utf-8")

    for recovery in (
        "existing package",
        "remains usable",
        "Closing the window does not erase the job",
        "not available locally",
        "Retry from",
        "Editor package complete",
        "Reveal package in Finder",
        "does not mean another editor received or opened it",
    ):
        assert recovery in script
    for keyboard in (
        'event.key === "?"',
        'event.key === "Escape"',
        '"ArrowUp"',
        '"ArrowDown"',
        'event.key === " "',
        "event.metaKey || event.ctrlKey",
        'event.key === "Enter"',
    ):
        assert keyboard in script
    assert "editable" in script
    assert "@media (max-width: 900px)" in css
    assert "overflow-x: auto" in css
    assert "minmax(0, 1fr)" in css
    assert 'path == "/handoff-v2.css"' in server
    assert 'path == "/handoff-v2.js"' in server


def test_handoff_prerequisites_focus_and_reveal_identity_are_explicit() -> None:
    html = (ROOT / "pipeline/app.html").read_text(encoding="utf-8")
    script = (ROOT / "pipeline/handoff-v2.js").read_text(encoding="utf-8")

    for state_copy in (
        "Choose an event with saved Review work",
        "No latest Keep, Highlight, or Reject decisions",
        "No usable media is selected for an editor",
        "Open Review",
        "No package settings or build action are available yet",
    ):
        assert state_copy in html + script
    assert 'data-prerequisite' in script
    assert 'model.pendingFocus = "status"' in script
    assert "handoff-state-heading" in script
    assert "restoreUsefulFocus" in script
    for identity in ("package_id", "mode", "manifest_digest"):
        assert identity in script[script.index("async function revealPackage") :]
