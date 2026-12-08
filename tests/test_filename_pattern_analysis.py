#!/usr/bin/env python3
"""Regression contract for configurable camera filenames and empty scoring."""

from __future__ import annotations

import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import os
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
# The bundle takes its name from tauri.conf.json productName, so a rename must
# not strand this path. test_runtime_paths pins that value equal to APP_NAME.
_PRODUCT_NAME = json.loads(
    (ROOT / "apps/shell/src-tauri/tauri.conf.json").read_text(encoding="utf-8")
)["productName"]
PACKAGE = ROOT / f"apps/shell/src-tauri/target/release/bundle/macos/{_PRODUCT_NAME}.app"
sys.path.insert(0, str(ROOT / "pipeline"))

import filmroom  # noqa: E402
import jobs  # noqa: E402


PIXEL = "PXL_20260724_120000000.mp4"
ATTACHMENT = "att.synthetic-fixture-01.mp4"
NUMERIC = "8360000000000000000.mp4"


def selection_contract() -> None:
    with tempfile.TemporaryDirectory(prefix="filmroom-pattern-selection-") as td:
        source = Path(td)
        for name in (
            PIXEL,
            ATTACHMENT,
            NUMERIC,
            "C0001.MP4",
            "notes.mov",
            "readme.txt",
        ):
            (source / name).write_bytes(b"fixture")
        patterns = ["PXL_*.mp4", "att.*.mp4", "PXL_*.mp4"]
        selected = filmroom.matching_raws(source, patterns)
        assert {path.name for path in selected} == {PIXEL, ATTACHMENT}
        assert len(selected) == 2, "overlapping patterns must not duplicate a clip"

        for unsafe in (["../*.mp4"], ["folder/*.mp4"], ["**/*.mp4"], []):
            try:
                filmroom.matching_raws(source, unsafe)
            except ValueError:
                pass
            else:
                raise AssertionError(f"unsafe/empty camera pattern accepted: {unsafe}")

        with mock.patch.object(
            jobs, "operator_value", return_value=["PXL_*.mp4", "att.*.mp4"]
        ):
            argv = jobs._analyze_argv(
                {
                    "event_dir": str(source),
                    "event": "Phone Event",
                    "shot_date": "2026-07-24",
                    "venue": "",
                },
                source / "unused.db",
            )
        assert argv[-2:] == ["PXL_*.mp4", "att.*.mp4"]


def empty_score_contract() -> None:
    score = ROOT / "pipeline" / "extract" / "score.py"
    with tempfile.TemporaryDirectory(prefix="filmroom-empty-score-") as td:
        root = Path(td)
        raw = root / "features-raw.json"
        out = root / "features.json"
        raw.write_text(
            json.dumps(
                [
                    {
                        "clip": PIXEL.removesuffix(".mp4"),
                        "features": {
                            "subject_size_at_apex": None,
                            "subject_isolation": None,
                            "ball_area_px": 0,
                            "bg_edge_density": None,
                            "celebration_energy": 0,
                            "group_convergence": 0,
                        },
                    }
                ]
            )
        )
        result = subprocess.run(
            [sys.executable, str(score), "--raw", str(raw), "--out", str(out)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        unscoreable = json.loads(out.read_text())
        assert len(unscoreable) == 1
        assert unscoreable[0]["clip"] == PIXEL.removesuffix(".mp4")
        assert unscoreable[0]["unscoreable"] is True
        assert "no scoreable clips" in result.stdout
        assert "will be ingested bare" in result.stdout


def bare_ingest_contract() -> None:
    with tempfile.TemporaryDirectory(prefix="filmroom-bare-ingest-") as td:
        root = Path(td)
        source = root / "camera card"
        proxy = root / "proxies"
        source.mkdir()
        proxy.mkdir()
        for name in (PIXEL, ATTACHMENT, "C0001.MP4"):
            (source / name).write_bytes(f"source:{name}".encode())
        features = root / "features.json"
        features.write_text("[]\n")
        db = root / "filmroom.db"
        connection = filmroom.connect(db)
        filmroom.init_db(connection)
        probe = {
            "width": 1920,
            "height": 1080,
            "fps": 30.0,
            "duration_s": 6.0,
        }
        try:
            with mock.patch.object(filmroom, "ffprobe", return_value=probe):
                filmroom.ingest_clips(
                    connection,
                    source,
                    features,
                    proxy,
                    None,
                    event_name="Phone Event",
                    raw_globs=["PXL_*.mp4", "att.*.mp4"],
                )
            rows = connection.execute(
                """SELECT c.label, s.event_name
                   FROM clips c JOIN sources s ON s.id = c.source_id
                   ORDER BY c.label"""
            ).fetchall()
        finally:
            connection.close()
        assert {(row["label"], row["event_name"]) for row in rows} == {
            (ATTACHMENT.removesuffix(".mp4"), "Phone Event"),
            (PIXEL.removesuffix(".mp4"), "Phone Event"),
        }


def proxy_contract() -> None:
    if not shutil.which("ffmpeg"):
        raise AssertionError("ffmpeg is required for the filename-pattern contract")
    with tempfile.TemporaryDirectory(prefix="filmroom-pattern-proxies-") as td:
        root = Path(td)
        source = root / "camera card"
        proxies = root / "proxies"
        source.mkdir()
        for name, color in (
            (PIXEL, "blue"),
            (ATTACHMENT, "red"),
            (NUMERIC, "yellow"),
            ("C0001.MP4", "green"),
        ):
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    f"color=c={color}:s=32x48:d=0.12:r=10",
                    "-an",
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    str(source / name),
                ],
                check=True,
            )
        subprocess.run(
            [
                "bash",
                str(ROOT / "pipeline" / "extract" / "proxies.sh"),
                str(source),
                str(proxies),
                "PXL_*.mp4",
                "att.*.mp4",
            ],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        assert {path.name for path in proxies.glob("*.mp4")} == {
            PIXEL,
            ATTACHMENT,
        }

        default_proxies = root / "default-proxies"
        subprocess.run(
            [
                "bash",
                str(ROOT / "pipeline" / "extract" / "proxies.sh"),
                str(source),
                str(default_proxies),
            ],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        assert {path.name for path in default_proxies.glob("*.mp4")} == {
            PIXEL,
            ATTACHMENT,
            NUMERIC,
            "C0001.mp4",
        }


def proxy_stdin_isolation_contract() -> None:
    """ffmpeg must not consume bytes from the NUL-separated source list."""
    with tempfile.TemporaryDirectory(prefix="filmroom-proxy-stdin-") as td:
        root = Path(td)
        source = root / "camera card"
        proxies = root / "proxies"
        fake_bin = root / "bin"
        source.mkdir()
        fake_bin.mkdir()
        for name in ("C0001.MP4", "C0002.MP4"):
            (source / name).write_bytes(f"source:{name}".encode())

        ffmpeg = fake_bin / "ffmpeg"
        ffmpeg.write_text(
            """#!/usr/bin/env python3
import os
from pathlib import Path
import sys

args = sys.argv[1:]
if "-nostdin" not in args:
    os.read(0, 4)
source = Path(args[args.index("-i") + 1])
if not source.is_file():
    raise SystemExit(f"missing source: {source}")
Path(args[-1]).write_bytes(source.read_bytes())
"""
        )
        ffmpeg.chmod(0o755)
        env = dict(os.environ)
        env["PATH"] = str(fake_bin) + os.pathsep + env.get("PATH", "")
        subprocess.run(
            [
                "bash",
                str(ROOT / "pipeline" / "extract" / "proxies.sh"),
                str(source),
                str(proxies),
                "C*.MP4",
            ],
            cwd=ROOT,
            env=env,
            check=True,
            capture_output=True,
            text=True,
        )
        assert {path.name for path in proxies.glob("*.mp4")} == {
            "C0001.mp4",
            "C0002.mp4",
        }


def downstream_source_contract() -> None:
    expected = {
        "pipeline/extract/features.py": 'PROXIES.glob("*.mp4")',
        "pipeline/extract/tracks.py": 'args.proxies.glob("*.mp4")',
        "pipeline/extract/detectors.py": 'Path(tracks_dir).glob("*.npz")',
        "pipeline/make_thumbs.py": 'args.proxies.glob("*.mp4")',
    }
    for relative, contract in expected.items():
        source = (ROOT / relative).read_text()
        assert contract in source, (relative, contract)
        assert 'glob("C*.' not in source, f"camera-prefix filter survived in {relative}"
    setup = (ROOT / "pipeline" / "setup.html").read_text()
    assert 'value="*.MP4, *.mp4"' in setup
    assert "PXL_*.mp4" in setup and "att.*.mp4" in setup
    analyze = (ROOT / "pipeline" / "analyze.sh").read_text()
    assert 'exec "$PYTHON" "$RESOURCE_ROOT/pipeline/analyze.py" "$@"' in analyze
    assert "features.py" not in analyze
    assert "score.py" not in analyze


def packaged_contract() -> None:
    resources = PACKAGE / "Contents" / "Resources"
    python = resources / "vendor/python-runtime/bin/python3"
    ffmpeg = resources / "vendor/ffmpeg-bin/ffmpeg"
    ffprobe = resources / "vendor/ffmpeg-bin/ffprobe"
    pipeline = resources / "pipeline"
    for path in (PACKAGE, python, ffmpeg, ffprobe, pipeline):
        assert path.exists(), f"build the exact unsigned app before package test: {path}"

    with tempfile.TemporaryDirectory(prefix="filmroom-package-patterns-") as td:
        root = Path(td)
        source = root / "camera card"
        proxies = root / "app-data" / "proxies" / "Package Pattern Event"
        analysis = root / "app-data" / "analysis" / "Package Pattern Event"
        source.mkdir(parents=True)
        analysis.mkdir(parents=True)
        for name, color in (
            (PIXEL, "blue"),
            (ATTACHMENT, "red"),
            (NUMERIC, "yellow"),
        ):
            subprocess.run(
                [
                    str(ffmpeg),
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    f"color=c={color}:s=32x48:d=0.12:r=10",
                    "-an",
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    str(source / name),
                ],
                check=True,
            )
        env = dict(os.environ)
        env.update(
            {
                "FILMROOM_APP_DATA_ROOT": str(root / "app-data"),
                "FILMROOM_DATA_DIR": str(root / "app-data"),
                "FILMROOM_CONFIG_DIR": str(root / "app-data" / "config"),
                "FILMROOM_PYTHON": str(python),
                "PATH": str(ffmpeg.parent) + os.pathsep + env.get("PATH", ""),
                "PYTHONDONTWRITEBYTECODE": "1",
            }
        )
        subprocess.run(
            [
                "bash",
                str(pipeline / "extract" / "proxies.sh"),
                str(source),
                str(proxies),
                "*.mp4",
            ],
            env=env,
            check=True,
            capture_output=True,
            text=True,
        )
        assert {path.name for path in proxies.glob("*.mp4")} == {
            PIXEL,
            ATTACHMENT,
            NUMERIC,
        }
        raw = analysis / "features-raw.json"
        scored = analysis / "features.json"
        raw.write_text("[]\n")
        result = subprocess.run(
            [
                str(python),
                "-B",
                str(pipeline / "extract" / "score.py"),
                "--raw",
                str(raw),
                "--out",
                str(scored),
            ],
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        assert json.loads(scored.read_text()) == []
        assert "no scoreable clips" in result.stdout

        db = root / "app-data" / "filmroom.db"
        subprocess.run(
            [
                str(python),
                "-B",
                str(pipeline / "filmroom.py"),
                "--db",
                str(db),
                "ingest-clips",
                "--samples",
                str(source),
                "--features",
                str(scored),
                "--proxies",
                str(proxies),
                "--event-name",
                "Package Pattern Event",
                "--raw-glob=*.mp4",
            ],
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        connection = sqlite3.connect(db)
        try:
            labels = {
                row[0]
                for row in connection.execute(
                    """SELECT c.label FROM clips c
                       JOIN sources s ON s.id=c.source_id
                       WHERE s.event_name='Package Pattern Event'"""
                )
            }
        finally:
            connection.close()
        assert labels == {
            PIXEL.removesuffix(".mp4"),
            ATTACHMENT.removesuffix(".mp4"),
            NUMERIC.removesuffix(".mp4"),
        }


def packaged_full_analysis_contract() -> None:
    """Exercise the exact command a recipient can run from an installed app.

    Deliberately omit every FILMROOM_* variable. The packaged script must find
    its bundled runtime, create a disposable Application Support profile under
    HOME, and finish proxy, ingest, and poster stages without analysis output.
    """
    resources = PACKAGE / "Contents" / "Resources"
    analyze = resources / "pipeline" / "analyze.sh"
    ffmpeg = resources / "vendor/ffmpeg-bin/ffmpeg"
    for path in (PACKAGE, analyze, ffmpeg):
        assert path.exists(), f"build the exact unsigned app before package test: {path}"

    with tempfile.TemporaryDirectory(prefix="filmroom-package-full-analysis-") as td:
        root = Path(td)
        home = root / "home"
        source = root / "camera card"
        home.mkdir()
        source.mkdir()
        for name, color in (
            (PIXEL, "blue"),
            (ATTACHMENT, "red"),
            (NUMERIC, "yellow"),
        ):
            subprocess.run(
                [
                    str(ffmpeg),
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    f"color=c={color}:s=320x568:d=1.2:r=10",
                    "-an",
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    str(source / name),
                ],
                check=True,
            )

        env = dict(os.environ)
        for key in tuple(env):
            if key.startswith("FILMROOM_") or key == "MPLCONFIGDIR":
                env.pop(key)
        env.update({"HOME": str(home), "PYTHONDONTWRITEBYTECODE": "1"})
        result = subprocess.run(
            [
                "bash",
                str(analyze),
                str(source),
                "Package Full Analysis",
                "2026-07-24",
                "",
                "*.mp4",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=240,
        )
        combined = result.stdout + result.stderr
        assert result.returncode == 0, combined
        assert "== 1/3 proxies" in combined
        assert "== 2/3 ingest" in combined
        assert "== 3/3 posters" in combined
        assert "detector" not in combined.lower()
        assert "Traceback" not in combined
        assert "unbound variable" not in combined

        app_data = (
            home / "Library" / "Application Support" / "com.filmroom.shell"
        )
        db = app_data / "filmroom.db"
        assert db.exists(), f"direct package run did not create {db}"
        connection = sqlite3.connect(db)
        try:
            labels = {
                row[0]
                for row in connection.execute(
                    """SELECT c.label FROM clips c
                       JOIN sources s ON s.id=c.source_id
                       WHERE s.event_name='Package Full Analysis'"""
                )
            }
        finally:
            connection.close()
        assert labels == {
            PIXEL.removesuffix(".mp4"),
            ATTACHMENT.removesuffix(".mp4"),
            NUMERIC.removesuffix(".mp4"),
        }
        assert len(list((app_data / "proxies/Package Full Analysis").glob("*.mp4"))) == 3
        assert len(list((app_data / "thumbs/Package Full Analysis").glob("*.jpg"))) == 3
        assert not (app_data / "analysis/Package Full Analysis/detector-fires.json").exists()
        assert not (app_data / "cache/matplotlib").exists()


def main() -> None:
    selection_contract()
    empty_score_contract()
    bare_ingest_contract()
    proxy_contract()
    proxy_stdin_isolation_contract()
    downstream_source_contract()
    if "--package" in sys.argv:
        packaged_contract()
        packaged_full_analysis_contract()
    print("filename-pattern analysis: PASS")


if __name__ == "__main__":
    main()
