#!/usr/bin/env python3
"""Verify the built app contains the staged profile and pinned sidecars."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

from macho_loader_check import loader_rejections


SHELL = Path(__file__).resolve().parent.parent
PROFILE = yaml.safe_load((SHELL / "release-profile.yml").read_text())
PRODUCT_NAME = json.loads((SHELL / "src-tauri/tauri.conf.json").read_text())["productName"]
DEFAULT_APP = SHELL / f"src-tauri/target/release/bundle/macos/{PRODUCT_NAME}.app"
TEXT_SUFFIXES = {".py", ".sh", ".html", ".sql", ".json", ".yml", ".yaml", ".txt", ".md"}


def main() -> None:
    app = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_APP
    resources = app / "Contents" / "Resources"
    pipeline = resources / "pipeline"
    if not pipeline.is_dir():
        raise SystemExit(f"bundle verify: missing {pipeline}")

    expected = {
        str(path.relative_to(SHELL / "build/pipeline-release"))
        for path in (SHELL / "build/pipeline-release").rglob("*") if path.is_file()
    }
    actual = {str(path.relative_to(pipeline)) for path in pipeline.rglob("*") if path.is_file()}
    if actual != expected:
        raise SystemExit(
            f"bundle verify: pipeline manifest mismatch; missing={sorted(expected-actual)}, "
            f"extra={sorted(actual-expected)}"
        )

    all_paths = {str(path.relative_to(resources)).casefold() for path in resources.rglob("*")}
    forbidden_paths = {name.casefold() for name in PROFILE["forbidden_paths"]}
    leaked_paths = sorted(path for path in all_paths if Path(path).name in forbidden_paths)
    if leaked_paths:
        raise SystemExit("bundle verify: forbidden paths: " + ", ".join(leaked_paths))

    leaks: list[str] = []
    for path in pipeline.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        folded = path.read_text(errors="ignore").casefold()
        for token in PROFILE["forbidden_text"]:
            if token.casefold() in folded:
                leaks.append(f"{path.relative_to(pipeline)}: {token}")
    if leaks:
        raise SystemExit("bundle verify: forbidden text: " + "; ".join(leaks))

    python = resources / "vendor/python-runtime/bin/python3"
    ffmpeg = resources / "vendor/ffmpeg-bin/ffmpeg"
    ffprobe = resources / "vendor/ffmpeg-bin/ffprobe"
    for executable in (python, ffmpeg, ffprobe):
        if not executable.is_file():
            raise SystemExit(f"bundle verify: missing sidecar {executable}")
    subprocess.run([str(python), "-B", "-c", "import PIL, yaml"], check=True)
    for module in ("torch", "torchvision", "ultralytics", "cv2", "numpy"):
        retired = subprocess.run(
            [str(python), "-B", "-c", f"import {module}"],
            capture_output=True,
        )
        if retired.returncode == 0:
            raise SystemExit(f"bundle verify: retired runtime module imports: {module}")
    weights = sorted(
        str(path.relative_to(resources)) for path in resources.rglob("*.pt")
    )
    if weights:
        raise SystemExit("bundle verify: YOLO weights ship: " + ", ".join(weights))
    filters = subprocess.run([str(ffmpeg), "-hide_banner", "-filters"],
                             capture_output=True, text=True, check=True).stdout
    for name in ("vidstabdetect", "vidstabtransform", "colortemperature"):
        if name not in filters:
            raise SystemExit(f"bundle verify: ffmpeg missing {name}")
    if not (resources / "RELEASE-BUILD-MANIFEST.sha256").is_file():
        raise SystemExit("bundle verify: build manifest is missing")
    if not (resources / "legal/FFMPEG-NOTICE.md").is_file():
        raise SystemExit("bundle verify: FFmpeg notice is missing")

    # Every in-bundle path a legal notice names must be the app we actually built,
    # and must resolve. Presence checks above prove the notices ship; they cannot
    # tell whether a notice sends a recipient somewhere that exists.
    #
    # This is the 2026-08-12 notice-repair gap, closed. 585bcfd8 shipped a
    # NOTICE.md pointing at `Film Room.app/Contents/Resources/legal/dist/
    # ffmpeg-source` after the product became Cutting Board. GPL and AGPL both
    # turn on a recipient being able to find corresponding source, and spctl,
    # stapler validate, and verify-dmg-layout.sh all passed it. Written as a
    # property against PRODUCT_NAME rather than a pinned literal, so the next
    # rename cannot strand it the way it stranded the notice itself.
    notice_refs: list[str] = []
    for path in sorted((resources / "legal").rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {".md", ".yml", ".yaml"}:
            continue
        for ref in re.findall(r"`([^`\n]*\.app/Contents/[^`\n]+)`",
                              path.read_text(errors="ignore")):
            named_app, _, inside = ref.partition(".app/")
            where = path.relative_to(resources)
            if named_app != PRODUCT_NAME:
                notice_refs.append(
                    f"{where}: names {named_app!r}.app but this bundle is {PRODUCT_NAME!r}.app"
                )
            elif not (app / inside).exists():
                notice_refs.append(f"{where}: names {ref!r}, which is not in the bundle")
    if notice_refs:
        raise SystemExit("bundle verify: legal notices misdirect: " + "; ".join(notice_refs))
    subprocess.run(
        [sys.executable, str(SHELL / "scripts/verify-ffmpeg-compliance.py"),
         "--root", str(resources), "--allow-developer-id-signature"],
        check=True,
    )
    # Decision 0072: an app dyld refuses to load passes signing, notarization,
    # and Gatekeeper, so this is the only gate that would catch it.
    checked, rejected = loader_rejections(app)
    if rejected:
        raise SystemExit("bundle verify: dyld rejects: " + "; ".join(rejected))
    print(f"bundle verify: PASS — {len(actual)} pipeline files, "
          f"{checked} Mach-O files accepted by dyld")


if __name__ == "__main__":
    main()
