#!/usr/bin/env python3
"""Production contracts for the approved Desktop Ingest implementation."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PIPELINE = ROOT / "pipeline"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="filmroom-ingest-contract-") as td:
        root = Path(td)
        app_root = root / "app-data"
        config = app_root / "config"
        source = root / "camera-card"
        archive = root / "archive"
        finished = root / "finished"
        originals = root / "verified-originals"
        for path in (config, source, archive, finished, originals):
            path.mkdir(parents=True)
        first = source / "C0001.MP4"
        second = source / "C0002.MP4"
        first.write_bytes(b"first original" * 1024)
        second.write_bytes(b"second original" * 1024)
        before = {path.name: digest(path) for path in (first, second)}

        os.environ.update({
            "FILMROOM_APP_DATA_ROOT": str(app_root),
            "FILMROOM_CONFIG_DIR": str(config),
            "FILMROOM_DATA_DIR": str(app_root / "data"),
            "FILMROOM_DB": str(app_root / "filmroom.db"),
            "PYTHONDONTWRITEBYTECODE": "1",
        })
        sys.path.insert(0, str(PIPELINE))
        import copy_verify  # noqa: PLC0415
        import filmroom  # noqa: PLC0415
        import jobs  # noqa: PLC0415
        import serve  # noqa: PLC0415

        (config / "operator.json").write_text(json.dumps({
            "archive_mount_base": str(archive),
            "workbench_dest": str(finished),
            "originals_dest": str(originals),
            "raw_globs": ["C*.MP4"],
        }))
        filmroom.reset_operator_cache()
        setup = serve._operator_setup_state()
        assert setup["ready"] is True
        assert setup["copy_ready"] is True

        exact = originals / "Tournament" / "Card A"
        copied = copy_verify.copy_and_verify(
            source,
            originals,
            "Tournament",
            ["C*.MP4"],
            exact_destination=exact,
        )
        assert copied == exact.resolve()
        assert {path.name: digest(path) for path in exact.glob("*.MP4")} == before
        assert {path.name: digest(path) for path in (first, second)} == before

        # A cancelled transfer may leave a temp file. Rerun removes it, verifies
        # completed destinations, and never changes the selected originals.
        stale = exact / ".C0002.MP4.filmroom-copying"
        stale.write_bytes(b"partial")
        copy_verify.copy_and_verify(
            source,
            originals,
            "Tournament",
            ["C*.MP4"],
            exact_destination=exact,
        )
        assert not stale.exists()
        assert {path.name: digest(path) for path in (first, second)} == before

        db = app_root / "filmroom.db"
        jobs.ensure(db)
        args = {
            "event_dir": str(source),
            "event": "Tournament",
            "shot_date": "2026-07-27",
            "venue": "Local park",
        }
        assert jobs._copy_analyze_pre(args, db) == []
        argv = jobs._copy_analyze_argv(args, db)
        assert "--analyze" in argv
        assert "--dest" in argv
        assert Path(args["copy_destination"]).is_relative_to(originals.resolve())
        assert args["copy_total_files"] == 2
        assert args["copy_required_bytes"] == first.stat().st_size + second.stat().st_size
        assert args["copy_free_bytes_before"] > args["copy_required_bytes"]
        assert jobs._copy_analyze_argv(args, db)[
            jobs._copy_analyze_argv(args, db).index("--dest") + 1
        ] == args["copy_destination"]
        parse_state = {}
        jobs._copy_analyze_parse(
            "verification failed for C0002.MP4; verified files are preserved",
            parse_state,
        )
        assert parse_state["failure_detail"].startswith(
            "verification failed for C0002.MP4"
        )

    app = (PIPELINE / "app.html").read_text(encoding="utf-8")
    css = (PIPELINE / "ingest-v2.css").read_text(encoding="utf-8")
    server = (PIPELINE / "serve.py").read_text(encoding="utf-8")
    profile = (ROOT / "apps/shell/release-profile.yml").read_text(encoding="utf-8")
    for contract in (
        "task-header workflow-task-band ingest2-task-header",
        "workflow-task-band-inner ingest2-task-header-inner",
        "ingest2-page-body-inner",
        "<h2 class=\"task-title\" id=\"ingest-title\" tabindex=\"-1\">Add footage</h2>",
        "Camera card, copied card, or any local folder containing footage.",
        "A source batch and an",
        "Copy, verify, and prepare",
        "Prepare in place",
        "Verified files are preserved.",
        "safe to remove this card",
        "Add more footage",
        "You make every Review decision",
    ):
        assert contract in app, f"missing approved Ingest contract: {contract}"
    for contract in (
        "width: 100%",
        "max-width: none",
        "#ingest > .ingest2-task-header",
        ".ingest2-task-header-inner",
        ".ingest2-page-body-inner",
        "background: var(--surface)",
        "grid-template-columns: minmax(210px, auto) minmax(0, 1fr)",
        "grid-template-columns: minmax(0, 1.08fr) minmax(420px, .92fr)",
        ".ingest2-source-picker[data-selected=\"true\"] .ingest2-source-action",
        "@media (max-width: 860px)",
        "@media (max-width: 620px), (max-height: 500px)",
    ):
        assert contract in css, f"missing responsive Ingest contract: {contract}"
    assert 'elif path == "/ingest-v2.css":' in server
    assert "  - copy_verify.py" in profile
    assert "  - ingest-v2.css" in profile
    assert "  - copy_analyze" in profile
    print("Desktop Ingest production contracts: PASS")


if __name__ == "__main__":
    main()
