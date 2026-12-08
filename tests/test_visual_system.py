#!/usr/bin/env python3
"""Mechanical contracts for the in-progress Film Room visual-system audit.

These checks deliberately do not claim the visual-system gate is complete. They
protect the repaired source states and baseline integrity while the staged state
matrix and operator receipt remain fail-closed in scripts/release-check.sh.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
import struct
import tempfile
from pathlib import Path

from seed_visual_state import seed
from seed_visual_stress import INJECTION, seed as seed_stress
from stage_visual_shell import stage_visual_shell


ROOT = Path(__file__).resolve().parents[1]
# Product display name, read from the source that names the bundle. These gates
# assert against strings the app renders, so pinning a literal makes them fail
# at the next rename (Decision 0067). test_runtime_paths pins this equal to
# filmroom.APP_NAME and the shell's APP_NAME.
_PRODUCT_NAME = json.loads(
    (ROOT / "apps/shell/src-tauri/tauri.conf.json").read_text(encoding="utf-8")
)["productName"]

import sys
sys.path.insert(0, str(ROOT / "pipeline"))
import serve  # noqa: E402

# The revision the evidence bundle claims to describe. Every receipt that names a
# product revision must name this one; a receipt pointing somewhere else is
# describing a different build than the bundle it sits in. Spelled once so a
# re-capture moves the bundle forward in a single edit instead of five.
CANDIDATE_REVISION = "55678e9eaf4fc7b7bd43bc84f67052e53d03b330"



def read(path: str) -> str:
    """Served text, not the raw file: pipeline/*.html carry {{APP_NAME}} tokens."""
    if path.startswith("pipeline/") and path.endswith(".html"):
        return serve.page_text(path.split("/", 1)[1])
    return (ROOT / path).read_text(encoding="utf-8")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def jpeg_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    assert data[:2] == b"\xff\xd8", f"not a JPEG: {path}"
    offset = 2
    while offset + 9 < len(data):
        assert data[offset] == 0xFF, f"invalid JPEG marker: {path}"
        while data[offset] == 0xFF:
            offset += 1
        marker = data[offset]
        offset += 1
        if marker in (0xD8, 0xD9):
            continue
        length = struct.unpack(">H", data[offset : offset + 2])[0]
        if marker in {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                      0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}:
            height, width = struct.unpack(">HH", data[offset + 3 : offset + 7])
            return width, height
        offset += length
    raise AssertionError(f"JPEG has no size frame: {path}")


def require(haystack: str, needle: str, source: str) -> None:
    assert needle in haystack, f"{source} is missing contract: {needle}"


def without_pilot_blocks(source: str) -> str:
    lines: list[str] = []
    inside = False
    for line in source.splitlines(keepends=True):
        if "FILMROOM_PILOT_START" in line:
            inside = True
            continue
        if "FILMROOM_PILOT_END" in line:
            inside = False
            continue
        if not inside:
            lines.append(line)
    assert not inside, "unclosed pilot-only block"
    return "".join(lines)


def rgb(hex_color: str) -> tuple[int, int, int]:
    value = hex_color.removeprefix("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def luminance(hex_color: str) -> float:
    channels = []
    for channel in rgb(hex_color):
        value = channel / 255
        channels.append(value / 12.92 if value <= 0.04045
                        else ((value + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def contrast(first: str, second: str) -> float:
    high, low = sorted((luminance(first), luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def oklch_luminance(value: str) -> float:
    lightness, chroma, hue = (float(part) for part in value.split())
    radians = math.radians(hue)
    a = chroma * math.cos(radians)
    b = chroma * math.sin(radians)
    l_root = lightness + 0.3963377774 * a + 0.2158037573 * b
    m_root = lightness - 0.1055613458 * a - 0.0638541728 * b
    s_root = lightness - 0.0894841775 * a - 1.2914855480 * b
    l, m, s = l_root ** 3, m_root ** 3, s_root ** 3
    red = 4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    green = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    blue = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    red, green, blue = (min(1.0, max(0.0, channel))
                        for channel in (red, green, blue))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def oklch_contrast(first: str, second: str) -> float:
    high, low = sorted(
        (oklch_luminance(first), oklch_luminance(second)), reverse=True
    )
    return (high + 0.05) / (low + 0.05)


def main() -> None:
    required_docs = [
        "docs/launch/visual-system-audit-plan.md",
        "docs/launch/visual-system-findings.md",
        "docs/design-system/film-room.md",
        "docs/design-system/look-and-feel-closure.md",
        "docs/design-system/component-state-catalog.md",
        "docs/design-system/interaction-contract.md",
        "docs/launch/native-editor-workspace-audit.md",
        "decisions/0018-look-and-feel-closure.md",
        "decisions/0028-native-editor-workspace-and-light-edits.md",
        "decisions/0035-native-workstation-visual-direction.md",
        "decisions/0036-studio-graphite-production-adoption.md",
        "decisions/0037-review-grid-webkit-cell-sizing.md",
        "docs/launch/receipts/visual-system/2026-07-24-review-grid-webkit-repair.md",
    ]
    for rel in required_docs:
        path = ROOT / rel
        assert path.is_file() and path.stat().st_size > 500, f"missing/incomplete {rel}"

    app = read("pipeline/app.html")
    public_app = without_pilot_blocks(app)
    setup = read("pipeline/setup.html")
    help_doc = read("pipeline/help.html")
    release_info = read("pipeline/release-info.html")
    shell = read("apps/shell/src-tauri/src/main.rs")
    shell_build = read("apps/shell/src-tauri/build.rs")
    startup_error = read("apps/shell/ui/startup-error.html")
    console_capability = json.loads(
        read("apps/shell/src-tauri/capabilities/console-remote.json")
    )
    generated_capabilities = json.loads(
        read("apps/shell/src-tauri/gen/schemas/capabilities.json")
    )
    server = read("pipeline/serve.py")
    lifecycle = read("pipeline/lifecycle.py")
    release_profile = read("apps/shell/release-profile.yml")
    deliver_v2 = read("pipeline/deliver-v2.js")
    deliver_v2_css = read("pipeline/deliver-v2.css")
    handoff_v2 = read("pipeline/handoff-v2.js")
    desktop_tokens = read("packages/design-tokens/css/desktop.css")
    token_source = read("packages/design-tokens/tokens.json")
    ui_css = read("pipeline/ui.css")
    require(token_source, "Decision 0047", "desktop token source")
    require(app, "Decision 0047 — current shell and visual-system composition",
            "production app")

    for rel, source in [
        ("pipeline/app.html", app),
        ("pipeline/setup.html", setup),
        ("pipeline/help.html", help_doc),
        ("pipeline/release-info.html", release_info),
    ]:
        compact = "".join(source.split())
        require(compact, '<linkrel="stylesheet"href="/ui.css">', rel)
        require(compact, "color-scheme:dark", rel)
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", source), (
            f"{rel} contains a raw color outside generated desktop tokens"
        )
        assert not re.search(r"font-size:\s*(?:\d|\.)", source), (
            f"{rel} contains a numeric font-size outside the named type scales"
        )
    require(ui_css, ":focus-visible", "shared UI focus system")
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", ui_css), (
        "pipeline/ui.css contains a raw color outside generated desktop tokens"
    )
    assert not re.search(r"font-size:\s*(?:\d|\.)", ui_css), (
        "pipeline/ui.css contains a numeric font-size outside named type scales"
    )
    for token in (
        "--film-desktop-bg-lch:      0.1820 0.0044 264.5",
        "--film-desktop-surface-lch: 0.2346 0.0083 264.4",
        "--film-desktop-raised-lch:  0.3006 0.0116 264.4",
        "--film-desktop-line-lch:    0.3628 0.0132 261.7",
        "--film-desktop-text-lch:    0.9610 0.0083 91.5",
        "--film-desktop-dim-lch:     0.8085 0.0132 86.8",
        "--film-desktop-accent-lch:  0.7648 0.1385 77.5",
        "--film-desktop-pick-lch:    0.7648 0.1385 77.5",
        "--film-desktop-keep-lch:    0.7648 0.1222 157.6",
        "--film-desktop-reject-lch:  0.7403 0.1260 26.5",
        "--film-desktop-story-lch:   0.7648 0.1385 77.5",
        "--film-desktop-media-bg-lch: 0 0 0",
        "--film-desktop-code-bg-lch: 0.2048 0.0061 271.1",
        "--film-desktop-on-accent-lch: 0.1895 0.0133 77.8",
        "--film-desktop-on-positive-lch: 0.1820 0.0044 264.5",
        "--film-desktop-on-negative-lch: 0.1895 0.0133 77.8",
        "--font-ui: -apple-system, 'SF Pro Text', Helvetica, sans-serif",
        "--font-mono: ui-monospace, 'SF Mono', Menlo, monospace",
        "--fs-doc-body: 0.9375rem",
        "--fs-doc-section: 1.25rem",
        "--fs-doc-title: 1.875rem",
        "--layout-work-max: 100rem",
        "--layout-setup-max: 70rem",
        "--layout-document-max: 48.75rem",
        "--control-min-h: 1.75rem",
        "--bg:      oklch(var(--film-desktop-bg-lch))",
        "--surface: oklch(var(--film-desktop-surface-lch))",
    ):
        require(desktop_tokens, token, "desktop design tokens")
    require(release_profile, "packages/design-tokens/css/desktop.css: tokens/desktop.css",
            "release profile design tokens")
    for deliver_asset in ("- deliver-v2.css", "- deliver-v2.js"):
        require(release_profile, deliver_asset, "release profile Desktop Deliver assets")
    for contract in (
        ".doc-page {",
        "width: min(var(--layout-document-max), calc(100% - 32px));",
        "font: var(--fs-doc-body)/1.6 var(--font-ui);",
        ".doc-page .doc-lead, .doc-page .doc-card",
    ):
        require(ui_css, contract, "shared document layout")
    for source in (help_doc, release_info):
        require(source, '<main class="doc-page">', "document layout consumer")
        require(source, 'class="doc-lead"', "document lead")

    # Empty-state, validation, and local-feedback repairs.
    require(app, "[hidden] { display: none !important; }", "pipeline/app.html")
    require(setup, 'id="activation-msg" role="status" aria-live="polite"', "setup")
    require(setup, '$("activation-msg").textContent', "setup")
    require(app, 'id="empty-msg" role="status" aria-live="polite"', "review")
    empty_review = app[app.index("function loadReview()") : app.index("corpusSizes = {}")]
    assert "alert(" not in empty_review, "Review empty-state recovery must remain inline"
    require(app, 'id="i-dir" class="path" required', "Ingest")
    require(app, 'id="i-event" required', "Ingest")
    require(app, 'id="i-prob" role="status" aria-live="polite"', "Ingest")
    require(app, "Choose a footage folder before starting preparation.", "Ingest")
    require(app, '<section id="ingest" class="on" aria-labelledby="ingest-title">',
            "default Ingest route")
    require(app, "let view = 'ingest';", "default Ingest route")
    require(app, "The practice sample may", "sample-independent Ingest route")
    require(app, ".replace(/(^|\\/)proxies\\//, '$1thumbs/')",
            "packaged and staged thumbnail paths")
    require(app, f"{_PRODUCT_NAME} couldn’t open the folder picker.", "Ingest picker recovery")
    require(setup, f"{_PRODUCT_NAME} couldn’t open the picker.", "Setup picker recovery")
    require(app, 'id="i-setup-required" hidden', "Ingest setup recovery")
    require(app, 'id="i-finish-setup" href="/setup?return=ingest"',
            "Ingest setup recovery")
    require(app, "source, transfer choice, and event",
            "Ingest setup recovery")
    require(app, "saveIngestDraft();", "Ingest setup recovery")
    require(app, "restoreIngestDraft();", "Ingest setup recovery")
    require(setup, "const ready = doc.operator_ready === true;",
            "real-footage readiness")
    require(setup, 'id="setup-back" class="return-link"', "Settings return")
    require(setup, 'id="save-success" role="status" aria-live="polite"',
            "Settings success")
    require(setup, "Return to your preserved source and resume preparation.",
            "Settings recovery copy")
    require(setup, '$("open").focus({ preventScroll: true });',
            "Settings recovery focus")
    for task_heading in (
        "Add footage",
        "Find any prepared clip",
        "Review clips",
        "Prepare a local output",
        "Prepare work for an editor",
    ):
        require(app, task_heading, "task hierarchy")
    require(app, 'class="workflow-nav" aria-label="Event workflow"',
            "workflow navigation")
    require(app, 'class="utility-nav" aria-label="Keyboard, settings, and help"',
            "utility navigation")
    require(app, '<a class="skip-link" href="#workspace">Skip to current job</a>',
            "app skip link")
    require(setup, '<a class="skip-link" href="#workspace">Skip to setup choices</a>',
            "setup skip link")
    for rel, source in [("app", app), ("setup", setup)]:
        require(source, '<main id="workspace" tabindex="-1">', f"{rel} workspace")
    for destination, title, accessible_name in (
        ("ingest", "ingest-title", "Ingest"),
        ("review", "review-title", "Review"),
        ("publish", "publish-title", "Deliver"),
        ("handoff", "handoff-title", "Handoff"),
        ("library", "library-title", "Library"),
    ):
        require(app, f'aria-label="{accessible_name}"',
                "workflow accessible names")
        require(app, f'aria-controls="{destination}"',
                "workflow controlled regions")
        require(
            app,
            f'<section id="{destination}"' if destination != "ingest"
            else '<section id="ingest" class="on"',
            "workflow regions",
        )
        require(app, f'aria-labelledby="{title}"', "workflow region labels")
        require(app, f'id="{title}" tabindex="-1"', "workflow focus targets")
    for picker_label in (
        "Choose footage folder",
        "Choose archive folder",
        "Choose finished-work folder",
        "Choose vertical club mark PNG",
        "Choose horizontal wordmark PNG",
    ):
        require(app if picker_label == "Choose footage folder" else setup,
                f'aria-label="{picker_label}"', "native picker names")
    for context in (
        "Local only",
        "Reference view",
        "You decide",
        "Local output",
        "Durable history",
    ):
        require(app, f'<span class="context-pill">{context}</span>',
                "task context")
    require(app, 'id="handoff-mode-pill">Same-Mac references</span>',
            "Handoff task context")
    require(setup, '<span class="context-pill">Local settings</span>',
            "setup task context")
    require(app, "Prepare footage", "Ingest primary action")
    for heading in (
        "Your library starts after Ingest",
        "Handoff begins after you review an event",
    ):
        require(app, heading, "empty states")
    require(deliver_v2, "Deliver begins with a reviewed event",
            "Desktop Deliver empty state")

    # Native semantics and public vocabulary.
    require(app, 'class="statusstrip" id="strip" type="button" aria-controls="raildrawer"', "Activity")
    require(app, "$('#strip').setAttribute('aria-expanded', String(open));", "Activity")
    require(app, "function tileEl(c)", "Library tile")
    require(app, "d.type = 'button';", "Library tile semantics")
    require(app, "d.setAttribute('role', 'option');", "Library tile semantics")
    require(app, "document.querySelectorAll('#gm .gmtog button')", "grade toggles")
    require(app, '<button class="head" type="button" aria-expanded="false">', "job disclosure")
    require(app, "const decisionLabel = d => d === 'pick' ? 'highlight' : d;", "decision vocabulary")
    for leaked in (
        "pick — social", "pick → shortlist", " picked ·", " picks ·",
        "picks reel", "operator picks", "no picks", "latest decision = pick",
        "all picks",
    ):
        assert leaked not in public_app, (
            f"operator-facing internal vocabulary leaked: {leaked}"
        )
    assert "alert(" not in public_app, "recoverable UI failures must not use native alerts"
    for status_id in ("d-prob", "h-prob", "job-prob", "rail-prob"):
        require(app, f'id="{status_id}" role="status" aria-live="polite"', "error recovery")
    for recovery in (
        "Your existing work is unchanged",
        "Your files and decisions are unchanged",
        "The render settings are preserved",
        "The previous job record and outputs are unchanged",
    ):
        require(app, recovery, "preservation copy")

    # Populated-state interaction and recovery contracts discovered in the
    # practitioner-tool comparison pass.
    for label in (
        'aria-label="Filter by event"',
        'aria-label="Filter by shot date"',
        'aria-label="Filter by decision"',
        'aria-label="Filter by tag"',
        'aria-label="Search library"',
    ):
        require(app, label, "Library filters")
    require(app, 'aria-label="Apply a saved selection"', "Library saved searches")
    require(app, "Save search", "Library saved searches")
    require(app, "Your filters are unchanged.", "Library selection recovery")
    require(app, "Clear filters", "Library no-results recovery")
    require(app, "$('#f-q').focus();", "Library filter focus restoration")
    require(app, "review media unavailable — ${label}", "Review broken media")
    require(app, "params.get('tour') === 'sample'", "sample activation route")
    require(app, "window.scrollTo({top: 0, left: 0})", "sample activation keeps Review job visible")
    require(app, ".card.landscape video, .card.landscape .vslot", "landscape review media")
    require(app, "grid.classList.toggle('single', shown.length === 1);", "single clip layout")
    require(app, "asset missing — ${c.label}", "Library broken media")
    # Handoff and Deliver are handoff-v2.js and deliver-v2.js. app.html still
    # carries a `#h-groups` Handoff body with this same placeholder, but
    # drawHandoff() returns into window.filmRoomHandoff.render() and no
    # `id="h-groups"` element exists in the page, so requiring the string there
    # pinned a path that never runs. These pin the surfaces the operator sees.
    for source, name in ((handoff_v2, "Handoff"), (deliver_v2, "Deliver")):
        require(source, "data-clip-label=", f"{name} thumbnail label binding")
        require(
            source,
            'asset missing — ${this.dataset.clipLabel || "clip"}',
            f"{name} broken media",
        )
        require(source, "brokenph", f"{name} broken media styling")
    # The caption row's 46px slot is the one container a source-string check
    # cannot see: without the compact branch the full sentence goes back into a
    # 46px box, and the gate would still pass. These pin both halves of it.
    require(deliver_v2, "data-thumb-compact", "Deliver caption-row compact marker")
    require(deliver_v2, '"thumbCompact" in this.dataset', "Deliver compact branch")
    require(
        deliver_v2_css, ".deliver2-caption-row .brokenph",
        "Deliver caption-row placeholder fits its 46px slot",
    )
    require(app, "direct-review-card-actions", "Desktop Review direct decisions")
    require(app, "Undo last decision", "standard Review undo")
    require(app, "Direct review clips in capture order", "Desktop Review board")
    require(app, 'data-selected="${selected}"', "Review selected state")
    require(app, "focusCurrent()", "Review focus")
    require(app, "const queued = jobsList.filter(j => j.status === 'queued');", "queued Activity")
    require(app, "['failed', 'partial', 'orphaned'].includes(last.status)", "Activity attention")
    require(app, "if (e.key === 'Escape') { setRail(false); $('#strip').focus(); }", "Activity focus restoration")
    require(app, "@media (prefers-reduced-motion: reduce)", "reduced motion")

    for required_id in ("mount", "globs", "dest"):
        require(setup, f'id="{required_id}" required', "Setup required fields")
    for contract in (
        'class="first-run-progress"',
        'aria-label="First-launch setup progress"',
        'data-wizard-step="0"',
        'data-wizard-step="3"',
        'const firstRunWizard = !settingsWindow;',
        'document.body.classList.add("first-run-wizard");',
        'body.first-run-wizard #setup-identity',
        'body.first-run-wizard #setup-originals-label',
        '"Save and continue"',
        '"Continue to Ingest"',
    ):
        require(setup, contract, "bounded first-launch wizard")
    require(setup, '"settings and machine check"', "return-visit setup")
    require(setup, "const missing = required.find", "Setup validation")
    for contract in (
        '<button class="choice" id="real" type="button" data-ready="false">',
        '<b id="real-label">Set up for my footage</b>',
        '"Use my footage"',
        '"Set up for my footage"',
        '"Return to my event"',
        "Choose your local storage locations below. You’ll choose a camera card or any local footage folder later in Ingest.",
        '$("setup-locations").scrollIntoView({behavior: "smooth", block: "start"});',
        '$("mount").focus({preventScroll: true});',
        '$("mount").classList.add("guided-focus");',
        '"Next: choose your Archive folder."',
        'location.assign(contextualReturn ? returnHref : "/?start=ingest");',
    ):
        require(setup, contract, "first-run real-footage entry")
    assert 'id="real" href="#"' not in setup, (
        "pre-setup real-footage entry must not remain a disabled link"
    )

    for copy in (
        "Data &amp; recovery",
        "Type RESTORE to continue",
        serve.CONFIRM_WIPE,
        "Remove a completed event from Library",
        'id="remove-event-confirm"',
        "recovery backup",
        "Source footage and finished work remain untouched",
        f"{serve.APP_NAME} Exports",
    ):
        require(setup, copy, "Settings data and recovery")
    for copy in (
        "Settings → Data &amp; recovery",
        "Restore and removal",
        "Open Data &amp; recovery",
    ):
        require(help_doc, copy, "Help data and recovery guidance")
    for copy in (
        "Apple-silicon Mac running macOS 12 or later",
        "There is no account, hosted footage library, analytics SDK, crash upload",
        "One local user and one preparation job at a time",
        "inspect them before sharing",
        "Third-party software",
        "FFmpeg 8.0.1",
        "including x264 and vid.stab",
        "Resources/legal/dist/ffmpeg-source",
    ):
        require(release_info, copy, "release information")
    for route in ('path == "/api/lifecycle"', 'path == "/api/backup"',
                  '== "/api/restore"', '== "/api/lifecycle/remove-event"',
                  '== "/api/exit"'):
        require(server, route, "lifecycle API")
    # CONFIRM_WIPE derives the phrase from filmroom.APP_NAME so the prompt and
    # this equality check cannot drift apart when the product is renamed; the
    # rendered phrase itself is bound through the setup template token above.
    require(server, 'payload.get("confirmation") != CONFIRM_WIPE',
            "exit confirmation")
    # This was a pinned literal ("DELETE LOCAL FILM ROOM DATA") whose job was to
    # stop the phrase changing without someone re-checking the rendered copy.
    # Decision 0067 changed it, so the pin had to go — but deriving it here would
    # assert f"DELETE LOCAL {APP_NAME.upper()} DATA" against a constant defined
    # as exactly that, which reads like a check and verifies nothing.
    # The real risk the pin guarded is drift between the phrase the app compares
    # and the phrase the copy tells the operator to type, so check that instead:
    # every wipe phrase rendered anywhere must be the current one. Operators type
    # what they read, and a stale variant is a dead end with no error message.
    for page in ("setup.html", "help.html"):
        for rendered in re.findall(r"DELETE LOCAL [A-Z ]+ DATA", serve.page_text(page)):
            assert rendered == serve.CONFIRM_WIPE, (
                f"{page} tells the operator to type {rendered!r}, but the app "
                f"accepts only {serve.CONFIRM_WIPE!r}")
    require(lifecycle, "assert_release_scope(app_root, db_path, config_dir, data_dir)",
            "destructive scope guard")
    require(lifecycle, "source_media_included", "backup media boundary")
    require(lifecycle, "PRAGMA integrity_check", "restore integrity")
    require(lifecycle, "if data_dir.exists():", "scoped local deletion")
    require(release_profile, "- lifecycle.py", "release profile lifecycle")

    # Normal UI text and state colors must meet the WCAG AA 4.5:1 ratio on
    # every background where this system permits them to appear.
    for foreground, background in (
        ("0.9250 0.0118 264.5", "0.1520 0.0071 258.4"),
        ("0.9250 0.0118 264.5", "0.2050 0.0105 268.2"),
        ("0.7000 0.0230 261.7", "0.1520 0.0071 258.4"),
        ("0.7000 0.0230 261.7", "0.2050 0.0105 268.2"),
        ("0.7099 0.1188 243.9", "0.1520 0.0071 258.4"),
        ("0.6814 0.1199 158.7", "0.1520 0.0071 258.4"),
        ("0.7308 0.1012 80.5", "0.1520 0.0071 258.4"),
        ("0.6338 0.1208 21.0", "0.1520 0.0071 258.4"),
        ("0.6338 0.1208 21.0", "0.2050 0.0105 268.2"),
        ("0.1890 0.0281 255.9", "0.7099 0.1188 243.9"),
        ("0.1736 0.0206 159.7", "0.6814 0.1199 158.7"),
        ("0.1736 0.0206 159.7", "0.5889 0.0982 162.1"),
        ("0.1654 0.0194 19.3", "0.6338 0.1208 21.0"),
    ):
        assert oklch_contrast(foreground, background) >= 4.5, (
            f"contrast regression: {foreground} on {background} = "
            f"{oklch_contrast(foreground, background):.2f}:1"
        )

    require(shell, ".inner_size(1440.0, 900.0)", "Tauri window")
    require(shell, "const MIN_WIDTH: f64 = 800.0;", "Tauri window")
    require(shell, "const MIN_HEIGHT: f64 = 600.0;", "Tauri window")
    require(shell, ".min_inner_size(MIN_WIDTH, MIN_HEIGHT)", "Tauri window")
    require(shell, 'join("native-window-dimensions.json")', "native dimension receipt")
    require(shell, "declared_minimum_logical", "native dimension receipt")
    require(shell, "observed_logical", "native dimension receipt")
    require(shell, "WindowEvent::Resized", "native dimension receipt")
    require(shell, 'with_id("zoom-in", "Zoom In")', "native zoom command")
    require(shell, 'with_id("zoom-out", "Zoom Out")', "native zoom command")
    require(shell, 'with_id("actual-size", "Actual Size")', "native zoom command")
    require(shell, "window.set_zoom(zoom)?", "native zoom command")
    require(shell, 'join("native-window-zoom.json")', "native zoom receipt")
    require(shell, 'with_id("settings", "Settings…")', "native Settings command")
    require(shell, '.accelerator("CmdOrCtrl+,")', "native Settings shortcut")
    require(shell, 'present_utility_window(app, "settings"', "native Settings window")
    require(shell, 'WebviewWindowBuilder::new(app, label, WebviewUrl::External(url))',
            "native utility window")
    require(shell, "open_utility_window", "native utility command")
    require(shell, "close_utility_window", "native utility close")
    require(shell_build, 'commands(&["open_utility_window", "close_utility_window"])',
            "native utility command manifest")
    require(app, "window.filmRoomSettingsReturn()", "native Settings context")
    require(shell, 'with_id("nav-ingest-new", "Add Footage…")',
            "native import command")
    require(shell, '.accelerator("CmdOrCtrl+O")', "native import shortcut")
    require(shell, 'with_id("refresh-ui", format!("Refresh {APP_NAME}"))',
            "bounded native refresh")
    assert 'with_id("reload", "Reload")' not in shell
    assert 'accelerator("CmdOrCtrl+R")' not in shell
    require(shell, "let close_window = PredefinedMenuItem::close_window",
            "native File close command")
    require(app, "document.addEventListener('contextmenu'", "native context menu boundary")
    require(app, "target?.closest('input, textarea, [contenteditable=\"true\"]')",
            "editable context menu preservation")
    require(app, '<input id="i-date" type="date">', "native date control")
    require(app, "resize: none;", "fixed desktop text areas")
    require(app, "window.matchMedia('(max-width: 800px)')", "compact key reference")
    require(app, 'class="kreopen" title="show the key reference"', "compact key button")
    require(shell, "let start_result = (|| -> Result<(), Box<dyn std::error::Error>>", "shell recovery")
    require(shell, 'TcpListener::bind(("127.0.0.1", 0))', "dynamic loopback port")
    assert console_capability["remote"]["urls"] == ["http://127.0.0.1:*"]
    assert "dialog:default" in console_capability["permissions"]
    assert "allow-open-utility-window" in console_capability["permissions"]
    assert "allow-close-utility-window" in console_capability["permissions"]
    assert "webview" not in console_capability
    assert generated_capabilities["console-remote"]["remote"] == (
        console_capability["remote"]
    )
    assert generated_capabilities["console-remote"]["permissions"] == (
        console_capability["permissions"]
    )
    require(shell, "wait_service_ready(", "child-specific readiness check")
    require(shell, 'env("FILMROOM_READY_FILE", &ready_file)', "readiness marker path")
    require(shell, 'env("FILMROOM_READY_TOKEN", &token)', "readiness marker token")
    assert "const PORT" not in shell
    require(shell, 'data_dir.join("startup-error.txt")', "shell diagnostic")
    require(shell, "diagnostic_data_dir(app)", "scoped startup diagnostic")
    require(shell, "fn required_resource(", "component-specific shell diagnostic")
    require(
        shell,
        'let fallback = contents.join("Resources");',
        "package-structure resource fallback",
    )
    for component in (
        "Python runtime executable",
        "pipeline",
        "FFmpeg executable",
        "FFprobe executable",
        "operator terminology",
    ):
        require(shell, component, "component-specific shell diagnostic")
    require(
        shell,
        "is missing at {}",
        "component-specific expected resource path",
    )
    require(shell, 'WebviewUrl::App("startup-error.html".into())', "shell fallback window")
    assert shell.index("app.manage(ServerChild") < shell.index("let start_result")
    assert 'href="/help" target="_blank"' not in app
    assert 'href="/help" target="_blank"' not in setup
    require(app, "function drawHandoff(allowAutoBuild = view === 'handoff')", "handoff intent gate")
    require(app, "drawHandoff(false);  // prepare the hidden surface", "side-effect-free boot")
    show_view = app[app.index("function showView("):app.index("/* ── video virtualization")]
    require(
        show_view,
        "window.scrollTo({top: 0, left: 0});",
        "destination entry scroll reset",
    )
    assert show_view.index("window.scrollTo(") < show_view.index(
        "heading?.focus({ preventScroll: true });"
    )
    for copy in (
        f"{_PRODUCT_NAME} couldn’t start its local service",
        "Your footage, settings, and editorial decisions were not changed.",
        f"Quit {_PRODUCT_NAME} and open it once more.",
        "reinstall from the original disk image",
        "startup-error.txt",
    ):
        require(startup_error, copy, "startup failure page")

    # Decision 0069 retired the hash-bound visual evidence bundle. Everything above
    # this line is a copy or property contract and still runs. Everything that used
    # to follow read tests/visual/manifest.yml and compared sha256 digests against
    # committed baselines and receipts; those artifacts are gone and the comparison
    # with them. Screenshots are still produced by tests/run_*_visual.py — they are
    # review material now, looked at by a person, not hashed.
    print("visual-system copy and property contracts: PASS")


if __name__ == "__main__":
    main()
