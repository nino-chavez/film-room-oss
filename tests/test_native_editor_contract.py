#!/usr/bin/env python3
"""Focused substrate and output contracts for Decision 0028."""

from __future__ import annotations

import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

import deliver_album  # noqa: E402
import export_clipmap  # noqa: E402
import filmroom  # noqa: E402
import jobs  # noqa: E402
import serve  # noqa: E402


def seed(con: sqlite3.Connection, source: Path) -> int:
    source_id = con.execute(
        """INSERT INTO sources
           (path, content_hash, mode, duration_s, width, height, fps,
            shot_date, event_name)
           VALUES (?, 'native-editor-source', 'per-play', 10, 1920, 1080, 30,
                   '2026-07-23', 'Editor Audit')""",
        (str(source),),
    ).lastrowid
    clip_id = con.execute(
        """INSERT INTO clips
           (source_id, label, start_s, end_s, origin, proxy_path)
           VALUES (?, 'EDIT-001', 0, 10, 'operator-trigger', ?)""",
        (source_id, str(source)),
    ).lastrowid
    con.execute(
        """INSERT INTO reviews (clip_id, queue, decision, adjusted_start_s,
                                adjusted_end_s)
           VALUES (?, 'reel', 'keep', 1, 9)""",
        (clip_id,),
    )
    con.commit()
    return clip_id


def main() -> None:
    app = serve.page_text("app.html")
    review_css = (ROOT / "pipeline/review-v2.css").read_text(encoding="utf-8")
    server = (ROOT / "pipeline/serve.py").read_text(encoding="utf-8")
    tauri = (ROOT / "apps/shell/src-tauri/tauri.conf.json").read_text(encoding="utf-8")
    for required in (
        "direct-review-shell", "Direct review clips in capture order",
        "direct-review-card-grid", "direct-review-inspect",
        "direct-review-nearby", "direct-review-timeline",
        "direct-review-trim-marker", "direct-review-keys",
        "selectedReviewLabel", "reviewGroupMode",
        "reviewUndoStack", "performDecision('undecided')",
        "Decide", "Trim &amp; Color",
        "Your rationale", "Group context",
        "Mark the moment (makes the clip a Highlight)", "/api/moment",
        "direct-review-moment-marker",
        "Save clip edits", "edit-summary", "drawEditSummary",
        "Show original", "Render truth frame", "J/K/L shuttle",
        "/api/adjustment", "review_rationale",
        "contract: 'desktop-review-v2'",
    ):
        assert required in app, required
    for required in (
        "grid-template-columns: repeat(auto-fill",
        "aspect-ratio: 9 / 16",
        "--inspect-media-width: clamp(320px",
        '@media (max-height: 620px), (max-width: 680px)',
        '.direct-review-shell[data-workspace="inspect"]',
        ".direct-review-media-column:fullscreen",
        ".direct-review-inspect-missing",
        ".direct-review-poster",
        '.direct-review-media[data-media-engaged="true"] .direct-review-poster',
        "box-shadow: inset 0 0 0 2px var(--review-accent)",
        "overflow-anchor: none",
        "scrollbar-gutter: stable",
        "grid-template-rows: auto auto auto auto",
        "calc((100dvh - 235px) * .5625)",
        ".direct-review-time",
        ".direct-review-moment-marker",
    ):
        assert required in review_css, required
    assert "saved clip trim + correction → optional event look" in app
    assert "Quick correction only—finish a creative grade in your" in app
    assert 'id="f-team"' not in app
    assert "const libraryConfirmedTags = clip" in app
    assert "tag.source === 'operator'" in app
    assert "libraryConfirmedTags(c).some(tag => tag.tag === tg)" in app
    assert "libraryConfirmedTags(c).some(tag => norm(tag.tag).includes(q))" in app
    active_review = app[
        app.index("function loadReview()"):
        app.index("document.addEventListener('keydown', event => {",
                  app.index("function loadReview()"))
    ]
    assert "data-review-view" not in active_review
    assert "setReviewLayout" not in active_review
    assert "Grid <kbd>" not in active_review
    assert "Detail <kbd>" not in active_review
    assert '<dialog class="direct-review-inspect"' not in active_review
    assert '<div class="direct-review-inspect" role="region"' in active_review
    assert "inspectWorkspace.hidden = false" in active_review
    assert "inspectWorkspace.showModal()" not in active_review
    assert "toggleViewerFullscreen" in active_review
    v2_keys_start = app.index(
        "document.addEventListener('keydown', event => {",
        app.index("contract: 'desktop-review-v2'"),
    )
    v2_keys_end = app.index(
        "document.addEventListener('keydown', event => {",
        v2_keys_start + 1,
    )
    v2_keys = app[v2_keys_start:v2_keys_end]
    assert "reviewApi?.contract !== 'desktop-review-v2'" in v2_keys
    assert "key === 'g'" not in v2_keys and "key === 'd'" not in v2_keys
    assert "key === 'z' && (event.metaKey || event.ctrlKey)" in v2_keys
    assert "['p', 'h', 'x', 'r'].includes(key)" in v2_keys
    assert "event.key === 'ArrowLeft' || event.key === 'ArrowRight'" in v2_keys
    assert "shuttleSpeeds = [1, 2, 4, 8]" in active_review
    assert "reverseFrame = requestAnimationFrame(reverseTick)" in active_review
    assert "restartAtBoundary(video, 1)" in active_review
    assert 'data-media-engaged="false"' in active_review
    assert "media.dataset.mediaEngaged = 'true'" in active_review
    assert "function updateBoardSelection" in active_review
    assert "updateBoardCard(previousLabel, ordered)" in active_review
    assert "revealBoardCard(selectedCard)" in active_review
    assert "selectedCard?.scrollIntoView" not in active_review
    close_inspect = active_review[
        active_review.index("function closeInspect()"):
        active_review.index("function isViewerFullscreen()")
    ]
    assert "renderBoard(" not in close_inspect
    assert "inspectTouchedLabels.forEach" in close_inspect
    render_nearby = active_review[
        active_review.index("function renderNearby()"):
        active_review.index("function presetFor(")
    ]
    assert "nearby.innerHTML" not in render_nearby
    assert "nearby.append(button)" in render_nearby
    adjust_toggle = active_review[
        active_review.index("adjustToggle.onclick"):
        active_review.index("shell.querySelectorAll('[data-trim-boundary]')")
    ]
    assert "scrollIntoView" not in adjust_toggle
    assert "direct-review-preview-tint" in active_review
    assert "Math.abs(temperatureDelta) / 7000" in app
    assert "'var(--tint-cool)'" in app and "'var(--tint-warm)'" in app
    clip_preview = active_review[
        active_review.index("function applyPreview()"):
        active_review.index("function renderTimeline()")
    ]
    assert "hue-rotate" not in clip_preview
    assert "sepia" not in clip_preview
    inspect_media = active_review[
        active_review.index('<div class="direct-review-inspect-frame"'):
        active_review.index('<div class="direct-review-timeline"')
    ]
    assert "direct-review-trim-marker" not in inspect_media
    assert "direct-review-trim-marker direct-review-trim-in" in active_review
    assert "direct-review-trim-marker direct-review-trim-out" in active_review
    assert "direct-review-moment-marker" in active_review
    assert "img-src 'self' data: blob:" in server
    assert "record_moment(con, label, time_s)" in server
    assert "/api/analysis-feedback/" not in server
    assert "Saved with this event on this Mac" not in active_review
    assert "Save on this Mac" not in active_review
    assert "analysis-feedback" not in active_review
    assert "Report a problem on this exact frame" not in active_review
    assert "Create local package" not in active_review
    assert "img-src 'self' data: blob:" in tauri
    release_profile = (
        ROOT / "apps/shell/release-profile.yml"
    ).read_text(encoding="utf-8")
    assert "- review-v2.css" in release_profile
    assert "- analysis_feedback.py" in release_profile
    assert jobs._deliver_argv(
        {"event": "Editor Audit", "force": True}, Path("/tmp/editor.db")
    )[-1] == "--force"
    assert serve.truth_frame_time(6.0, 6.0, 30.0) == 6.0 - (2.0 / 30.0)
    assert serve.truth_frame_time(2.5, 6.0, 30.0) == 2.5
    assert serve.truth_frame_time(-2.0, 6.0, 30.0) == 0.0

    with tempfile.TemporaryDirectory(prefix="filmroom-native-editor-") as td:
        root = Path(td)
        db = root / "filmroom.db"
        source = root / "source.mp4"
        source.write_bytes(b"synthetic-placeholder")
        con = filmroom.open_database(db)
        try:
            assert filmroom.SCHEMA_VERSION == 7
            assert con.execute("PRAGMA user_version").fetchone()[0] == 7
            assert con.execute(
                "SELECT name FROM sqlite_master WHERE name='clip_adjustments'"
            ).fetchone()
            for table in (
                "analysis_identities", "analysis_order_feedback",
                "analysis_corrections", "analysis_feedback_packages",
                "analysis_feedback_package_intents",
                "analysis_feedback_package_items",
            ):
                assert con.execute(
                    "SELECT name FROM sqlite_master WHERE name=?", (table,)
                ).fetchone(), table
            clip_id = seed(con, source)
            assert filmroom.clip_bounds(con, clip_id) == (1.0, 9.0)
            con.execute(
                """INSERT INTO clip_adjustments
                   (clip_id, trim_start_s, trim_end_s, exposure, temperature,
                    saturation, contrast)
                   VALUES (?, 2.25, 7.75, .35, 7100, 1.08, 1.04)""",
                (clip_id,),
            )
            con.commit()
            assert filmroom.clip_bounds(con, clip_id) == (2.25, 7.75)
            rows = deliver_album.keeps(con, "Editor Audit", None)
            assert len(rows) == 1
            assert rows[0]["trim_start_s"] == 2.25
            assert rows[0]["trim_end_s"] == 7.75
            assert rows[0]["clip_adjustment"]["exposure"] == 0.35

            exported = export_clipmap.export_rows(con, "Editor Audit")
            csv_before = export_clipmap.to_csv(exported)
            assert csv_before.splitlines()[0].split(",") == export_clipmap.COLUMNS
            plan = export_clipmap.to_edit_plan(exported, "Editor Audit")
            assert plan["clips"][0]["clip_in_s"] == 2.25
            assert plan["clips"][0]["clip_out_s"] == 7.75
            assert plan["clips"][0]["clip_adjustment"]["temperature"] == 7100
        finally:
            con.close()

        commands: list[list[str]] = []

        def fake_run(argv, **_kwargs):
            commands.append([str(value) for value in argv])
            return subprocess.CompletedProcess(argv, 0, stdout="", stderr="")

        deliver_album.WATERMARK_V = root / "vertical.png"
        deliver_album.CORNER_BUG_H = root / "horizontal.png"
        clip_params = {
            "exposure": 0.35, "temperature": 7100,
            "saturation": 1.08, "contrast": 1.04,
        }
        event_params = {
            "exposure": -0.1, "temperature": 6700,
            "saturation": 1.02, "contrast": 1.01,
        }
        with (
            patch.object(deliver_album, "ffprobe",
                         return_value={"duration_s": 10.0}),
            patch.object(deliver_album, "frame_for", return_value="1920:1080"),
            patch.object(deliver_album.subprocess, "run", side_effect=fake_run),
        ):
            meta = deliver_album.render_one(
                source, root / "out.mp4", root / "stab.trf", False, root,
                event_params, 2.25, 7.75, clip_params,
            )
        assert len(commands) == 2
        for command in commands:
            assert command[command.index("-ss") + 1] == "2.250"
            assert command[command.index("-t") + 1] == "5.500"
        filter_complex = commands[1][commands[1].index("-filter_complex") + 1]
        assert "exposure=exposure=0.350" in filter_complex
        assert "exposure=exposure=-0.100" in filter_complex
        assert meta["duration_s"] == 5.5
        assert meta["source_in_s"] == 2.25 and meta["source_out_s"] == 7.75
        assert meta["clip_adjustment"] == clip_params
        assert meta["grade"]["mode"] == "reference"

    print("native editor substrate/output contract: PASS")


if __name__ == "__main__":
    main()
