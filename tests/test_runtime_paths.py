#!/usr/bin/env python3
"""Runtime path contract for source checkouts and signed app bundles."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
import sys
sys.path.insert(0, str(ROOT / "pipeline"))
import serve  # noqa: E402

PIPELINE = ROOT / "pipeline"


def probe(extra_env: dict[str, str] | None = None) -> list[str]:
    env = dict(os.environ)
    for key in ("FILMROOM_APP_DATA_ROOT", "FILMROOM_CONFIG_DIR", "FILMROOM_DB"):
        env.pop(key, None)
    env.update(extra_env or {})
    code = """
from pathlib import Path
from filmroom import (APP_ROOT, CONFIG_DIR, DATA_DIR, DB_DEFAULT, RESOURCE_ROOT,
                      resolve_stored_path, stored_path)
import captions, deliver_album, export_clipmap, jobs, report, workbench
owned = APP_ROOT / 'data' / 'proxies' / 'event' / 'C1.mp4'
print(RESOURCE_ROOT)
print(APP_ROOT)
print(DATA_DIR)
print(CONFIG_DIR)
print(DB_DEFAULT)
print(stored_path(owned))
print(resolve_stored_path('data/proxies/event/C1.mp4'))
print(jobs.LOG_DIR)
print(deliver_album.DATA_DIR / 'deliver')
print(report.OUT_DIR)
print(report.CLUB_PROFILE)
print(export_clipmap.DATA_DIR / 'exports')
print(workbench.DATA_DIR / 'analysis')
print(captions.CLUB_PROFILE)
"""
    result = subprocess.run(
        [sys.executable, "-B", "-c", code],
        cwd=PIPELINE,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.splitlines()


def assert_under(path: str, root: Path) -> None:
    assert Path(path).resolve().is_relative_to(root.resolve()), (path, root)


def test_repo_compatibility() -> None:
    lines = probe()
    resource, app, data, config, db, stored, resolved, *owned = lines
    assert Path(resource) == ROOT
    assert Path(app) == ROOT
    assert Path(data) == ROOT / "data"
    assert Path(config) == ROOT / "config"
    assert Path(db) == ROOT / "data" / "filmroom.db"
    assert stored == "data/proxies/event/C1.mp4"
    assert Path(resolved) == ROOT / stored
    for path in owned:
        assert_under(path, ROOT)


def test_packaged_app_data_root() -> None:
    with tempfile.TemporaryDirectory(prefix="filmroom-paths-") as td:
        app_root = Path(td) / "Application Support" / "com.filmroom.shell"
        lines = probe({"FILMROOM_APP_DATA_ROOT": str(app_root)})
        resource, app, data, config, db, stored, resolved, *owned = lines
        assert Path(resource) == ROOT
        app_root = app_root.resolve()
        assert Path(app) == app_root
        assert Path(data) == app_root / "data"
        assert Path(config) == app_root / "config"
        assert Path(db) == app_root / "data" / "filmroom.db"
        assert stored == "data/proxies/event/C1.mp4"
        assert Path(resolved) == app_root / stored
        for path in owned:
            assert_under(path, app_root)
            assert not Path(path).resolve().is_relative_to(ROOT.resolve())


def test_no_duplicate_mutable_roots() -> None:
    runtime = [
        path
        for path in PIPELINE.glob("*")
        if path.suffix in {".py", ".sh"} and path.name != "operator_index.py"
    ]
    forbidden = (
        r"(?<!APP_)ROOT\s*/\s*['\"]data['\"]",
        r"(?<!APP_)ROOT\s*/\s*['\"]config['\"]",
        r"\$ROOT/data",
    )
    findings = [
        f"{path.name}: {token}"
        for path in runtime
        for token in forbidden
        if re.search(token, path.read_text(errors="ignore"))
    ]
    assert not findings, findings


def test_native_package_disposable_root_is_scoped() -> None:
    shell = (ROOT / "apps/shell/src-tauri/src/main.rs").read_text()
    assert 'const NATIVE_TEST_ROOT_ENV: &str = "FILMROOM_NATIVE_TEST_ROOT";' in shell
    assert "fn window_state_persistence_enabled(" in shell
    assert "let native_test_root = std::env::var_os(NATIVE_TEST_ROOT_ENV);" in shell
    assert "if window_state_persistence_enabled(native_test_root.as_deref())" in shell
    assert "builder = builder.plugin(tauri_plugin_window_state" in shell
    assert 'name.starts_with("film-room-native-test-")' in shell
    assert "requested.starts_with(&temp)" in shell
    assert "let data_dir = release_data_dir(app)?;" in shell
    assert "diagnostic_data_dir(app)" in shell
    assert 'env("FILMROOM_READY_FILE", &ready_file)' in shell
    assert 'env("FILMROOM_READY_TOKEN", &token)' in shell
    assert 'join("native-window-dimensions.json")' in shell
    assert "declared_minimum_logical" in shell
    assert "observed_physical" in shell
    assert "observed_logical" in shell
    assert "WindowEvent::Resized" in shell
    assert "WindowEvent::ScaleFactorChanged" in shell


def test_native_content_zoom_contract() -> None:
    shell = (ROOT / "apps/shell/src-tauri/src/main.rs").read_text()
    app = serve.page_text("app.html")
    assert "const DEFAULT_ZOOM: f64 = 1.0;" in shell
    assert "2.0, 2.5, 3.0" in shell
    assert 'with_id("zoom-in", "Zoom In")' in shell
    assert 'accelerator("CmdOrCtrl+=")' in shell
    assert 'with_id("zoom-out", "Zoom Out")' in shell
    assert 'accelerator("CmdOrCtrl+-")' in shell
    assert 'with_id("actual-size", "Actual Size")' in shell
    assert 'accelerator("CmdOrCtrl+0")' in shell
    assert "window.set_zoom(zoom)?" in shell
    assert 'join("native-window-zoom.json")' in shell
    assert '\\"zoom_percent\\": {}' in shell
    assert "test-root-only native content-zoom command result" in shell
    assert "window.matchMedia('(max-width: 800px)')" in app
    assert "if (event.matches && keysOpen)" in app
    assert "keysOpen = false;" in app
    assert '<button class="kreopen" title="show the key reference">' in app
    assert "if (reopen) reopen.onclick" in app


def test_native_menu_polish_contract() -> None:
    shell = (ROOT / "apps/shell/src-tauri/src/main.rs").read_text()
    app = serve.page_text("app.html")
    assert 'with_id("settings", "Settings…")' in shell
    assert 'accelerator("CmdOrCtrl+,")' in shell
    assert 'with_id("nav-ingest-new", "Add Footage…")' in shell
    assert 'accelerator("CmdOrCtrl+O")' in shell
    assert 'with_id("refresh-ui", format!("Refresh {APP_NAME}"))' in shell
    assert 'with_id("reload", "Reload")' not in shell
    assert 'accelerator("CmdOrCtrl+R")' not in shell
    assert "let close_window = PredefinedMenuItem::close_window" in shell
    assert "document.addEventListener('contextmenu'" in app
    assert "target?.closest('input, textarea, [contenteditable=\"true\"]')" in app
    assert '<input id="i-date" type="date">' in app


def test_display_name_has_exactly_one_source_per_layer() -> None:
    """The product name is declared three times, and the three must agree.

    Pipeline (filmroom.APP_NAME), native shell (main.rs APP_NAME), and the
    bundle identity Tauri builds from (tauri.conf.json productName) each need
    the literal in a different language, so a single constant is impossible.
    This is the substitute guarantee: renaming is editing three declarations,
    and this test fails the moment they drift.
    """
    import json

    conf = json.loads((ROOT / "apps/shell/src-tauri/tauri.conf.json").read_text())
    shell = (ROOT / "apps/shell/src-tauri/src/main.rs").read_text()
    rust = re.search(r'const APP_NAME: &str = "([^"]+)";', shell)
    assert rust, "main.rs lost its APP_NAME declaration"

    assert serve.APP_NAME == rust.group(1) == conf["productName"], (
        "display name drifted across layers: "
        f"pipeline={serve.APP_NAME!r} shell={rust.group(1)!r} "
        f"bundle={conf['productName']!r}"
    )


def test_rename_residue_is_enumerated_not_discovered() -> None:
    """Pin every place the name is still spelled by hand.

    These are deliberate: static shell HTML has no template step, build scripts
    name the built artifact, and the legal notices name the distributed product.
    A rename must visit them, so the list is a checklist rather than a scavenger
    hunt. Adding a NEW hardcoded site fails here — extract it or add it here on
    purpose.
    """
    expected = {
        "apps/shell/ui/startup-error.html",
        "apps/shell/ui/index.html",
        "apps/shell/src-tauri/tauri.conf.json",
        "apps/shell/src-tauri/tauri.audit.conf.json",
        "apps/shell/src-tauri/Cargo.toml",
        # Build-time panic text, seen by a developer rather than an operator, so
        # 0067 phase 2 (live surfaces only) deliberately left it. Enumerated here
        # so the next rename visits it instead of rediscovering it.
        "apps/shell/src-tauri/build.rs",
        "apps/shell/src-tauri/src/main.rs",
        "apps/shell/legal/FFMPEG-NOTICE.md",
        "apps/shell/legal/FFMPEG-NOTICE-WINDOWS.md",
        "apps/shell/legal/SOURCE-STATUS.yml",
        # FFmpeg source-redistribution artifacts name the product they ship in;
        # a rename means re-stamping these, not just the application.
        "apps/shell/legal/dist/ffmpeg-source/BUILD-RECIPE.sh",
        "apps/shell/legal/dist/ffmpeg-source/SOURCE-README.md",
        "apps/shell/legal/dist/ffmpeg-source-windows/BUILD-RECIPE.sh",
        "apps/shell/legal/dist/ffmpeg-source-windows/SOURCE-README.md",
        "pipeline/filmroom.py",
        "pipeline/serve.py",
        "pipeline/ui.css",
        "pipeline/lifecycle.py",
        "pipeline/analyze.sh",
        # The owned Vision subsystem uses the product name in schema,
        # evidence, UI, and clean-migration boundaries. These are
        # intentionally enumerated rather than hidden from a future rename.
        "pipeline/vision/annotation_server.py",
        "pipeline/vision/annotation_server_v2.py",
        "pipeline/vision/evaluate_detector.py",
        "pipeline/vision/evaluate_detector_v2.py",
        "pipeline/vision/export_training_dataset.py",
        "apps/shell/legal/NOTICE.md",
        "pipeline/vision/export_training_dataset_v2.py",
        "pipeline/vision/film_room_vision.m",
        "pipeline/vision/freeze_yolox_training_run_v2.py",
        "pipeline/vision/prepare_annotation_pilot.py",
        "pipeline/vision/prepare_detector_arm_v2.py",
        "pipeline/vision/probe_dfine_n_coreml_v2.py",
        "pipeline/vision/probe_yolox_tiny_coreml_v2.py",
        "pipeline/vision/probe_yolox_tiny_evaluator_conformance_v2.py",
        "pipeline/vision/probe_yolox_tiny_lifecycle_transitions_v2.py",
        "pipeline/vision/probe_yolox_tiny_local_backward_v2.py",
        "pipeline/vision/probe_yolox_tiny_synthetic_coco_trainer_v2.py",
        "pipeline/vision/shadow_probe.py",
        "pipeline/vision/smoke_dfine_n_v2.py",
        "pipeline/vision/summarize_iaa_v2.py",
        "pipeline/vision/verify_annotation_dataset.py",
    }
    scanned = {"apps/shell/ui", "apps/shell/legal", "apps/shell/src-tauri/src", "pipeline"}
    found = set()
    for rel in scanned:
        base = ROOT / rel
        for path in sorted(base.rglob("*")):
            if not path.is_file() or "target" in path.parts or "__pycache__" in path.parts:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            if "Film Room" in text or "FILM ROOM" in text:
                found.add(str(path.relative_to(ROOT)))
    # build.rs sits beside these, outside the scanned src/ tree, so the rglob
    # above cannot see it. Found by the 0067 phase-1 sweep, when its panic
    # message printed the old product name from a file no guard was watching.
    for name in ("tauri.conf.json", "tauri.audit.conf.json", "Cargo.toml", "build.rs"):
        path = ROOT / "apps/shell/src-tauri" / name
        if path.is_file() and "Film Room" in path.read_text(encoding="utf-8"):
            found.add(f"apps/shell/src-tauri/{name}")

    unexpected = found - expected
    assert not unexpected, (
        "new hardcoded product name — extract it to APP_NAME, or add it to the "
        f"rename checklist deliberately: {sorted(unexpected)}"
    )


def test_rename_does_not_break_inline_script_csp() -> None:
    """A different-length product name must not invalidate the script hashes.

    The CSP binds each inline script by SHA-256 of its exact served bytes, and
    39 of the display-name sites sit inside <script> blocks. Hashing the raw
    template instead of the served text would block every inline script the
    moment the name changed length — a failure that surfaces only at rename
    time, in the shipped app, with no local symptom beforehand. This reproduces
    the 2026-07-26 dry run so the guarantee is checked rather than asserted.
    """
    import base64
    import hashlib

    original = dict(serve._PAGE_TOKENS)
    try:
        serve._PAGE_TOKENS.update({
            "{{APP_NAME}}": "Rushpile",              # 8 chars vs "Film Room" 9
            "{{APP_NAME_UPPER}}": "RUSHPILE",
            "{{CONFIRM_WIPE}}": "DELETE LOCAL RUSHPILE DATA",
        })
        csp = serve._inline_script_csp()
        pattern = re.compile(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", re.I | re.S)
        checked = 0
        for name in sorted(set(serve.PAGES.values())):
            text = serve.page_text(name)
            assert "{{" not in text, f"unresolved template token survived in {name}"
            assert "Film Room" not in text.replace(serve.SAMPLE_EVENT, ""), (
                f"{name} still shows the old product name after a rename")
            for script in pattern.findall(text):
                checked += 1
                digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
                assert f"'sha256-{digest}'" in csp, (
                    f"a rename would CSP-block an inline script in {name}")
        assert checked, "no inline scripts found — the check would pass vacuously"
    finally:
        serve._PAGE_TOKENS.clear()
        serve._PAGE_TOKENS.update(original)


if __name__ == "__main__":
    test_repo_compatibility()
    test_packaged_app_data_root()
    test_no_duplicate_mutable_roots()
    test_native_package_disposable_root_is_scoped()
    test_native_content_zoom_contract()
    test_native_menu_polish_contract()
    test_display_name_has_exactly_one_source_per_layer()
    test_rename_residue_is_enumerated_not_discovered()
    test_rename_does_not_break_inline_script_csp()
    print("runtime path contract: PASS")
