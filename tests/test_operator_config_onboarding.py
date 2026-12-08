#!/usr/bin/env python3
"""Focused contracts for in-app operator configuration and Analyze gating."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PIPELINE = ROOT / "pipeline"


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="filmroom-operator-config-") as td:
        root = Path(td)
        app_root = root / "app-data"
        config_dir = app_root / "config"
        event_dir = root / "camera-card" / "synthetic-event"
        archive = root / "archive"
        finished = root / "finished"
        for path in (config_dir, event_dir, archive, finished):
            path.mkdir(parents=True)
        (event_dir / "C0001.MP4").write_bytes(b"synthetic contract fixture")

        os.environ.update({
            "FILMROOM_APP_DATA_ROOT": str(app_root),
            "FILMROOM_CONFIG_DIR": str(config_dir),
            "FILMROOM_DATA_DIR": str(app_root / "data"),
            "FILMROOM_DB": str(app_root / "filmroom.db"),
            "PYTHONDONTWRITEBYTECODE": "1",
        })
        sys.path.insert(0, str(PIPELINE))
        import filmroom  # noqa: PLC0415
        import jobs  # noqa: PLC0415
        import serve  # noqa: PLC0415

        db = app_root / "filmroom.db"
        jobs.ensure(db)
        args = {"event_dir": str(event_dir), "event": "synthetic-event"}

        missing = jobs._analyze_pre(args, db)
        assert any(f"Open Settings in {filmroom.APP_NAME}" in item for item in missing)
        assert all("operator.example.json" not in item for item in missing)
        assert all(str(config_dir) not in item for item in missing)
        state = serve._operator_setup_state()
        assert state == {
            "ready": False,
            "copy_ready": False,
            "config": {},
            "missing": list(filmroom.OPERATOR_KEYS),
        }

        operator = config_dir / "operator.json"
        operator.write_text(json.dumps({"raw_globs": ["C*.MP4"]}) + "\n")
        filmroom.reset_operator_cache()
        partial = serve._operator_setup_state()
        assert partial["ready"] is False
        assert partial["copy_ready"] is False
        assert partial["config"] == {"raw_globs": ["C*.MP4"]}
        assert partial["missing"] == ["archive_mount_base", "workbench_dest"]

        operator.write_text("{broken")
        filmroom.reset_operator_cache()
        malformed = serve._operator_setup_state()
        assert malformed["ready"] is False
        assert malformed["config"] == {}

        operator.write_text(json.dumps({
            "archive_mount_base": str(archive),
            "workbench_dest": str(finished),
            "raw_globs": ["../*.MP4"],
        }) + "\n")
        filmroom.reset_operator_cache()
        unsafe = serve._operator_setup_state()
        assert unsafe["ready"] is False
        assert unsafe["missing"] == ["raw_globs"]

        valid_bytes = (json.dumps({
            "archive_mount_base": str(archive),
            "workbench_dest": str(finished),
            "raw_globs": ["C*.MP4"],
        }, indent=2) + "\n").encode()
        operator.write_bytes(valid_bytes)
        filmroom.reset_operator_cache()
        ready = serve._operator_setup_state()
        assert ready["ready"] is True
        assert ready["copy_ready"] is False
        assert ready["missing"] == []
        assert operator.read_bytes() == valid_bytes, (
            "reading an existing valid operator file must not migrate or rewrite it"
        )
        assert jobs._analyze_pre(args, db) == []

    app = (PIPELINE / "app.html").read_text(encoding="utf-8")
    setup = (PIPELINE / "setup.html").read_text(encoding="utf-8")
    server = (PIPELINE / "serve.py").read_text(encoding="utf-8")
    filmroom_source = (PIPELINE / "filmroom.py").read_text(encoding="utf-8")

    for contract in (
        'id="i-setup-required" hidden',
        'id="i-finish-setup" href="/setup?return=ingest"',
        "saveIngestDraft();",
        "restoreIngestDraft();",
        "source, transfer choice, and event",
        "doc.setup_required",
    ):
        assert contract in app, f"missing Ingest recovery contract: {contract}"
    assert "const ready = doc.operator_ready === true;" in setup
    for contract in (
        'id="setup-back" class="return-link"',
        'id="save-success" role="status" aria-live="polite"',
        "Return to your preserved source and resume preparation.",
        '$("open").focus({ preventScroll: true });',
        'setupReturn === "ingest"',
    ):
        assert contract in setup, f"missing Settings return contract: {contract}"
    assert '"operator_ready": setup["ready"]' in server
    assert '"copy_ready": setup["copy_ready"]' in server
    assert '"copy_setup_required": True' in server
    assert '"setup_required": True' in server
    assert "os.replace(pending, OPERATOR_CONFIG)" in server
    assert "camera file patterns must match filenames" in server
    assert "copy operator.example.json" not in filmroom_source
    print("operator config onboarding contracts: PASS")


if __name__ == "__main__":
    main()
