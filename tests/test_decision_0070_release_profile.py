"""Decision 0070: the shipped job graph must run on the torch-free runtime.

The packaging change (no torch, ultralytics, OpenCV, NumPy, or .pt weights in
the bundled runtime) and the pipeline change (no extraction stage) were made
on separate branches. Reviewed alone, the packaging branch would have shipped
an analyze.sh that still imported the removed stack. This gate pins the two
halves together at source level so they cannot drift apart again.
"""
import json
import sqlite3
import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
PROFILE = yaml.safe_load((ROOT / "apps/shell/release-profile.yml").read_text(encoding="utf-8"))
REMOVED = ("torch", "ultralytics", "cv2", "numpy")
sys.path.insert(0, str(ROOT / "pipeline"))

import captions  # noqa: E402
import filmroom  # noqa: E402
import serve  # noqa: E402


def shipped_pipeline_files() -> list[Path]:
    return [ROOT / "pipeline" / name for name in PROFILE["files"]]


def test_release_profile_stages_no_extract_directory() -> None:
    assert "extract" not in PROFILE["directories"], PROFILE["directories"]
    assert "models" not in PROFILE["directories"], PROFILE["directories"]


def test_ingest_entry_points_reach_no_extraction_stage() -> None:
    for name in ("analyze.sh", "analyze.py", "jobs.py", "copy_verify.py"):
        text = (ROOT / "pipeline" / name).read_text(encoding="utf-8")
        # Code-shaped markers only: analyze.py's docstring legitimately says the
        # stage no longer runs, so a bare "extract/" would match prose.
        for marker in ("features.py", "exp2e_features", "--features",
                       "extract.features", "extract/features", "extract/tracks",
                       "extract/detectors", '"extract"'):
            assert marker not in text, f"{name} still reaches the extraction stage via {marker!r}"


def test_no_shipped_pipeline_module_imports_the_removed_stack() -> None:
    for path in shipped_pipeline_files():
        if path.suffix != ".py":
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not (stripped.startswith("import ") or stripped.startswith("from ")):
                continue
            for module in REMOVED:
                assert not (
                    stripped.startswith(f"import {module}")
                    or stripped.startswith(f"from {module} ")
                    or stripped.startswith(f"from {module}.")
                ), f"{path.name} imports {module}, which the bundled runtime no longer carries"


def test_vendor_scripts_do_not_install_the_removed_stack() -> None:
    for name in ("fetch-vendor.sh", "fetch-vendor-windows.sh"):
        text = (ROOT / "apps/shell/scripts" / name).read_text(encoding="utf-8")
        for pin in ('"torch":', '"torchvision":', '"ultralytics":'):
            assert pin not in text, f"{name} still pins {pin}"


# Phrases that promised the retired analysis to the operator. Matching phrases,
# not bare words, because code identifiers such as `copy_analyze` and the
# `window: "apex"` render mode are legitimate. Historical mentions that are true
# (release-info saying earlier builds included Ultralytics) do not contain them.
RETIRED_PHRASES = (
    "suggested order", "suggested starting order", "starting order are ready",
    "analysis order", "the ranker", "apex window", "analyze footage",
    "analyze in place", "copy, verify, and analyze", "analysis queue",
    "analysis engine", "measures visual and action signals",
    "measures visible signals", "orders clips", "analysis setup",
    "used to measure what appears", "pytorch supplies",
    "analysis gives you a starting order",
    "unconfirmed analysis hints", "action hints remain unconfirmed",
    "detector hints — confirm",
    "before analysis", "analysis still works", "prepares and orders",
    "orders the queue",
)
SHIPPED_UI = ("app.html", "help.html", "setup.html", "release-info.html",
              "deliver-v2.js", "handoff-v2.js")


def _staged_text(name: str) -> str:
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "stage_release", ROOT / "apps/shell/scripts/stage-release.py")
    stage_release = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(stage_release)
    source = ROOT / "pipeline" / name
    return stage_release.strip_pilot_blocks(source.read_text(encoding="utf-8"), source)


def test_shipped_pages_promise_no_retired_analysis() -> None:
    # Runs the release stager's own pilot-block stripper, so archived source
    # that never ships cannot hide or trigger a finding.
    found = []
    for name in SHIPPED_UI:
        text = _staged_text(name).lower()
        found += [f"{name}: {phrase}" for phrase in RETIRED_PHRASES if phrase in text]
    assert not found, "retired analysis copy ships: " + "; ".join(found)


# Service and job text reaches the operator too: setup checks, job
# preconditions, and job log lines shown in Activity.
SHIPPED_SERVICE = ("serve.py", "jobs.py", "analyze.py", "analyze.sh", "copy_verify.py")


def test_service_responses_promise_no_retired_analysis() -> None:
    found = []
    for name in SHIPPED_SERVICE:
        text = (ROOT / "pipeline" / name).read_text(encoding="utf-8").lower()
        found += [f"{name}: {phrase}" for phrase in RETIRED_PHRASES if phrase in text]
    assert not found, "retired analysis copy ships: " + "; ".join(found)


def test_service_no_longer_serves_detector_hints() -> None:
    assert "/api/detector-fires" not in (ROOT / "pipeline/serve.py").read_text(encoding="utf-8")


def test_historical_detector_tags_do_not_become_caption_or_clip_facts() -> None:
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    filmroom.init_db(con)
    try:
        source_id = con.execute(
            """INSERT INTO sources (path, mode, duration_s, event_name)
               VALUES ('/tmp/caption-tags.mp4', 'per-play', 10, 'Caption tags')"""
        ).lastrowid
        detector_clip_id = con.execute(
            """INSERT INTO clips (source_id, label, start_s, end_s, origin)
               VALUES (?, 'DETECTOR-ONLY', 0, 10, 'operator-trigger')""",
            (source_id,),
        ).lastrowid
        operator_clip_id = con.execute(
            """INSERT INTO clips (source_id, label, start_s, end_s, origin)
               VALUES (?, 'OPERATOR-TAG', 0, 10, 'operator-trigger')""",
            (source_id,),
        ).lastrowid
        con.executemany(
            """INSERT INTO events (source_id, clip_id, type, start_s, payload, provenance)
               VALUES (?, ?, 'action_tag', 0, ?, ?)""",
            [
                (source_id, detector_clip_id, json.dumps({"tag": "ace_serve"}),
                 "generated-detector@1"),
                (source_id, operator_clip_id, json.dumps({"tag": "rally"}),
                 "mine_rationales@1"),
            ],
        )
        con.commit()

        detector_facts = captions.clip_facts(con, detector_clip_id)
        operator_facts = captions.clip_facts(con, operator_clip_id)
        assert detector_facts["confirmed_tags"] == []
        assert "suggested_tags" not in detector_facts
        assert captions.draft(detector_facts, "instagram")["used_tags"] == []
        assert "suggested_tags" not in captions.draft(detector_facts, "instagram")
        assert serve.clip_tags(con, detector_clip_id) == []

        assert operator_facts["confirmed_tags"] == ["rally"]
        assert captions.draft(operator_facts, "instagram")["used_tags"] == ["rally"]
        assert serve.clip_tags(con, operator_clip_id) == [{
            "tag": "rally", "source": "operator", "provenance": "mine_rationales@1",
        }]
    finally:
        con.close()
