#!/usr/bin/env python3
"""Verify the onboarding sample source, approval state, and rendered asset."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import struct
import subprocess
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "videos" / "film-room-sample-motion"
CANDIDATE = PROJECT / "approval-candidate.yml"
ASSET = ROOT / "pipeline" / "sample" / "film-room-sample.mp4"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def png_size(path: Path) -> tuple[int, int]:
    with path.open("rb") as stream:
        header = stream.read(24)
    assert header[:8] == b"\x89PNG\r\n\x1a\n", f"not a PNG: {path}"
    return struct.unpack(">II", header[16:24])


def assert_hash(path: Path, expected: str) -> None:
    assert path.is_file(), f"missing candidate input: {path}"
    actual = sha256(path)
    assert actual == expected, f"candidate drift: {path}: {actual} != {expected}"


def verify_source() -> dict:
    manifest = yaml.safe_load(CANDIDATE.read_text())
    candidate = manifest["candidate"]
    assert candidate["composition_id"] == "film-room-sample-motion"
    assert candidate["duration_seconds"] == 6
    assert candidate["fps"] == 30
    assert candidate["canvas"] == "1920x1080"
    assert candidate["audio"] == "none"

    status = candidate["status"]
    assert status in {
        "awaiting-maintainer-approval",
        "approved-for-render",
        "rendered-and-verified",
    }
    render_allowed = candidate["render_allowed"]
    assert render_allowed == (status != "awaiting-maintainer-approval")
    if render_allowed:
        assert candidate.get("approved_by")
        assert candidate.get("approved_at")
    else:
        assert not candidate.get("approved_by")
        assert not candidate.get("approved_at")
        assert not ASSET.exists(), (
            "rendered sample exists while approval-candidate.yml forbids rendering"
        )
    if status == "rendered-and-verified":
        assert candidate.get("rendered_at")
        assert candidate.get("final_asset_sha256") == sha256(ASSET)

    for rel, expected in manifest["source_hashes"].items():
        assert_hash(ROOT / rel, expected)

    proof_times = []
    for frame in manifest["proof_frames"]:
        path = ROOT / frame["path"]
        assert_hash(path, frame["sha256"])
        assert png_size(path) == (frame["width"], frame["height"])
        proof_times.append(float(frame["at_seconds"]))
    assert proof_times == [0.5, 2.4, 3.6, 5.4]

    brief = (PROJECT / "BRIEF.md").read_text()
    shot = json.loads((PROJECT / "shot-plan.json").read_text())
    motion = json.loads((PROJECT / "index.motion.json").read_text())
    html = (PROJECT / "index.html").read_text()
    package = json.loads((PROJECT / "package.json").read_text())

    assert "explicit render approval" in brief
    assert shot["duration_s"] == 6 and shot["fps"] == 30
    assert shot["canvas"] == {"w": 1920, "h": 1080, "aspect": "16:9"}
    assert shot["asset_needs"] == [] and shot["builder_handoff"]["audio"] == "none"
    assert motion["duration"] == 6 and len(motion["assertions"]) >= 9
    assert 'data-composition-id="film-room-sample-motion"' in html
    assert 'data-duration="6"' in html and 'data-fps="30"' in html
    assert "window.__timelines[\"film-room-sample-motion\"] = tl" in html
    assert "font-family: Arial, sans-serif" in html
    assert package["scripts"]["check"] == "npx --yes hyperframes@0.7.68 check"
    assert package["scripts"]["render"] == "npx --yes hyperframes@0.7.68 render"

    lowered = html.casefold()
    for forbidden in (
        "date.now", "math.random", "setinterval(", "settimeout(",
        "fetch(", "xmlhttprequest", "http://", "https://", "<audio", "<video",
    ):
        assert forbidden not in lowered, f"non-deterministic/external input: {forbidden}"
    assert 'src="node_modules/gsap/dist/gsap.min.js"' in html
    return manifest


def find_ffprobe() -> str:
    owned = ROOT / "apps" / "shell" / "vendor" / "ffmpeg-bin" / "ffprobe"
    if owned.is_file():
        return str(owned)
    resolved = shutil.which("ffprobe")
    assert resolved, "ffprobe is required to validate the rendered sample"
    return resolved


def verify_asset(manifest: dict) -> None:
    candidate = manifest["candidate"]
    if not candidate["render_allowed"]:
        raise SystemExit(
            "onboarding sample asset: BLOCKED — explicit render approval is not recorded"
        )
    if not ASSET.is_file() or ASSET.stat().st_size == 0:
        raise SystemExit(f"onboarding sample asset: BLOCKED — missing {ASSET}")
    assert candidate["status"] == "rendered-and-verified"
    expected_hash = candidate.get("final_asset_sha256")
    assert expected_hash and expected_hash != "pending-render"
    assert_hash(ASSET, expected_hash)

    result = subprocess.run(
        [find_ffprobe(), "-v", "error", "-show_streams", "-show_format",
         "-of", "json", str(ASSET)],
        check=True,
        capture_output=True,
        text=True,
    )
    probe = json.loads(result.stdout)
    video = [stream for stream in probe["streams"] if stream["codec_type"] == "video"]
    audio = [stream for stream in probe["streams"] if stream["codec_type"] == "audio"]
    assert len(video) == 1 and not audio, "sample must contain one silent video stream"
    stream = video[0]
    assert stream["codec_name"] == "h264"
    assert (stream["width"], stream["height"]) == (1920, 1080)
    assert stream["avg_frame_rate"] == "30/1"
    duration = float(probe["format"]["duration"])
    assert 5.95 <= duration <= 6.05, f"sample duration drift: {duration}"
    assert probe["format"]["format_name"].startswith("mov,mp4")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asset", action="store_true",
                        help="also require and inspect the approved rendered MP4")
    args = parser.parse_args()
    manifest = verify_source()
    if args.asset:
        verify_asset(manifest)
    state = manifest["candidate"]["status"]
    scope = "source + rendered asset" if args.asset else "source + approval boundary"
    print(f"onboarding sample {scope}: PASS — {state}")


if __name__ == "__main__":
    main()
