#!/usr/bin/env python3
"""Static contract for Film Room's self-contained vendor-runtime gate."""

from __future__ import annotations

from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    fetch = (ROOT / "apps/shell/scripts/fetch-vendor.sh").read_text(encoding="utf-8")
    profile = (ROOT / "apps/shell/release-profile.yml").read_text(encoding="utf-8")
    build_release = (ROOT / "apps/shell/scripts/build-release.sh").read_text(encoding="utf-8")
    release_check = (ROOT / "scripts/release-check.sh").read_text(encoding="utf-8")
    contract = yaml.safe_load((ROOT / "launch-contract.yml").read_text())

    for pin in (
        "cpython-3.12.13%2B20260718-aarch64-apple-darwin-install_only.tar.gz",
        "62aeee6161d57303a71a138b75fd5cc6fb8c89c4b1d9c7f0a052d89fa0b6652b",
        "uv export --project",
        "--locked --no-dev --no-emit-project",
        "--require-hashes",
    ):
        assert pin in fetch, f"vendor build contract missing {pin}"
    for module in ("PIL", "yaml"):
        assert module in fetch, f"vendor import/version gate missing {module}"
    for module in ("torch", "torchvision", "ultralytics", "cv2", "numpy"):
        assert f'__import__(module)' in fetch
        assert module in fetch, f"vendor retirement gate missing {module}"
    for artifact in (
        "dl/cpython.tar.gz", "dl/requirements.lock.txt",
        "python-runtime/bin/python3", "ffmpeg-bin/ffmpeg", "ffmpeg-bin/ffprobe",
    ):
        assert artifact in fetch, f"vendor build manifest missing {artifact}"

    assert 'runtime) runtime ;;' in release_check
    assert 'bash "$ROOT/apps/shell/scripts/fetch-vendor.sh" verify' in release_check
    assert 'models: ["*.pt"]' not in profile
    assert "pipeline/models/yolo11n" not in build_release
    assert "self-contained-vendor-runtime" in contract["release"]["required_gates"]
    print("self-contained vendor runtime contract: PASS")


if __name__ == "__main__":
    main()
