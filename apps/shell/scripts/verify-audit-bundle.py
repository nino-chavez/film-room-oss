#!/usr/bin/env python3
"""Verify the non-Developer-ID sample-omitting packaged-shell audit bundle."""

from __future__ import annotations

import hashlib
import json
import plistlib
import subprocess
import sys
from pathlib import Path

from macho_loader_check import loader_rejections


SHELL = Path(__file__).resolve().parent.parent
AUDIT_NAME = json.loads(
    (SHELL / "src-tauri/tauri.audit.conf.json").read_text()
)["productName"]
DEFAULT_APP = SHELL / f"src-tauri/target/release/bundle/macos/{AUDIT_NAME}.app"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    app = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_APP
    resources = app / "Contents/Resources"
    pipeline = resources / "pipeline"
    staged = SHELL / "build/pipeline-audit"
    if not pipeline.is_dir():
        raise SystemExit(f"audit bundle verify: missing {pipeline}")

    with (app / "Contents/Info.plist").open("rb") as handle:
        info = plistlib.load(handle)
    if info.get("CFBundleName") != AUDIT_NAME:
        raise SystemExit("audit bundle verify: product name is not audit-specific")
    if info.get("CFBundleIdentifier") != "com.filmroom.shell.audit":
        raise SystemExit("audit bundle verify: identifier is not audit-specific")

    expected = {
        str(path.relative_to(staged)): digest(path)
        for path in staged.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"
    }
    actual = {
        str(path.relative_to(pipeline)): digest(path)
        for path in pipeline.rglob("*")
        if path.is_file()
    }
    if actual != expected:
        raise SystemExit("audit bundle verify: staged pipeline bytes do not match")

    marker = json.loads(
        (pipeline / "VISUAL-AUDIT-NOT-RELEASE.json").read_text(encoding="utf-8")
    )
    if marker.get("status") != "AUDIT-ONLY-NOT-A-RELEASE-ARTIFACT":
        raise SystemExit("audit bundle verify: audit-only marker is invalid")
    if marker.get("omitted") != ["sample/film-room-sample.mp4"]:
        raise SystemExit("audit bundle verify: missing-asset scope drifted")
    if (pipeline / "sample/film-room-sample.mp4").exists():
        raise SystemExit("audit bundle verify: unapproved sample unexpectedly present")
    if (resources / "RELEASE-BUILD-MANIFEST.sha256").exists():
        raise SystemExit("audit bundle verify: release manifest must never be present")
    if not (resources / "AUDIT-BUILD-MANIFEST.sha256").is_file():
        raise SystemExit("audit bundle verify: audit manifest is missing")
    terminology = resources / "docs/terminology.md"
    if not terminology.is_file():
        raise SystemExit("audit bundle verify: operator terminology is missing")
    if digest(terminology) != digest(SHELL.parent.parent / "docs/terminology.md"):
        raise SystemExit("audit bundle verify: operator terminology bytes drifted")

    app_html = (pipeline / "app.html").read_text(encoding="utf-8")
    if "FILMROOM_RELEASE_PROFILE = true" not in app_html:
        raise SystemExit("audit bundle verify: release transform was not applied")
    if "drawPilotPublish" in app_html:
        raise SystemExit("audit bundle verify: pilot-only UI leaked")

    python = resources / "vendor/python-runtime/bin/python3"
    ffmpeg = resources / "vendor/ffmpeg-bin/ffmpeg"
    ffprobe = resources / "vendor/ffmpeg-bin/ffprobe"
    for executable in (python, ffmpeg, ffprobe):
        if not executable.is_file():
            raise SystemExit(f"audit bundle verify: missing sidecar {executable}")
    subprocess.run([str(python), "-B", "-c", "import PIL, yaml"], check=True)
    for module in ("torch", "torchvision", "ultralytics", "cv2", "numpy"):
        retired = subprocess.run(
            [str(python), "-B", "-c", f"import {module}"],
            capture_output=True,
        )
        if retired.returncode == 0:
            raise SystemExit(f"audit bundle verify: retired runtime module imports: {module}")
    weights = sorted(
        str(path.relative_to(resources)) for path in resources.rglob("*.pt")
    )
    if weights:
        raise SystemExit("audit bundle verify: YOLO weights ship: " + ", ".join(weights))
    subprocess.run(
        [
            sys.executable,
            str(SHELL / "scripts/verify-ffmpeg-compliance.py"),
            "--root",
            str(resources),
        ],
        check=True,
    )
    signature = subprocess.run(
        ["codesign", "--verify", "--deep", "--strict", str(app)],
        capture_output=True,
        text=True,
    )
    if signature.returncode == 0:
        raise SystemExit("audit bundle verify: post-copy bundle unexpectedly verifies")
    signature_detail = subprocess.run(
        ["codesign", "-dv", "--verbose=4", str(app)],
        capture_output=True,
        text=True,
        check=True,
    )
    detail = signature_detail.stderr + signature_detail.stdout
    if "Signature=adhoc" not in detail or "TeamIdentifier=not set" not in detail:
        raise SystemExit("audit bundle verify: expected only the linker ad hoc signature")
    if "Authority=Developer ID" in detail:
        raise SystemExit("audit bundle verify: Developer ID signing is forbidden")
    # Decision 0072: the linker ad hoc signature above says nothing about
    # whether dyld will load the executable.
    checked, rejected = loader_rejections(app)
    if rejected:
        raise SystemExit("audit bundle verify: dyld rejects: " + "; ".join(rejected))

    print(
        "audit bundle verify: PASS — no Developer ID signature, sample omitted, "
        f"{len(actual)} staged pipeline files, {checked} Mach-O files accepted by dyld"
    )


if __name__ == "__main__":
    main()
