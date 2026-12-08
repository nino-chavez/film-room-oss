#!/usr/bin/env python3
"""Verify the exact FFmpeg source bundle, build receipt, and sidecars.

This is a technical evidence gate, not a legal opinion. It intentionally fails
when run from a fresh checkout before build-ffmpeg.sh has produced the ignored
source bundle and unsigned binaries.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path, PurePosixPath

import yaml


SHELL = Path(__file__).resolve().parent.parent
EXPECTED_BUNDLE_FILES = {
    "BUILD-RECEIPT.json",
    "BUILD-RECIPE.sh",
    "SOURCE-MANIFEST.sha256",
    "SOURCE-README.md",
    "licenses/FFmpeg-COPYING.GPLv2",
    "licenses/vid.stab-LICENSE",
    "licenses/x264-COPYING",
    "sources/ffmpeg-8.0.1.tar.xz",
    "sources/pkgconf-2.5.1.tar.xz",
    "sources/vid.stab-v1.1.1.tar.gz",
    "sources/x264-b35605ace3ddf7c1a5d67a2eb553f034aef41d55.tar.bz2",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fail(message: str) -> None:
    raise SystemExit("ffmpeg source evidence: BLOCKED — " + message)


def codesign_details(path: Path) -> tuple[dict[str, str], list[str]]:
    result = subprocess.run(
        ["codesign", "-dv", "--verbose=4", str(path)],
        check=True,
        capture_output=True,
        text=True,
    )
    raw = result.stdout + result.stderr
    details: dict[str, str] = {}
    authorities: list[str] = []
    for line in raw.splitlines():
        key, separator, value = line.partition("=")
        if not separator:
            continue
        if key == "Authority":
            authorities.append(value)
        else:
            details[key] = value
    details["_raw"] = raw
    return details, authorities


def verify_developer_signature(root: Path, path: Path, name: str) -> str:
    app = root.parent.parent
    if app.suffix != ".app" or root != app / "Contents/Resources":
        fail(
            f"{name} differs from the unsigned receipt outside a built .app; "
            "Developer-ID mode is unavailable"
        )
    subprocess.run(
        ["codesign", "--verify", "--deep", "--strict", str(app)],
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        ["codesign", "--verify", "--strict", str(path)],
        check=True,
        capture_output=True,
        text=True,
    )
    app_details, app_authorities = codesign_details(app)
    binary_details, binary_authorities = codesign_details(path)
    app_team = app_details.get("TeamIdentifier", "")
    if not app_team or app_team == "not set":
        fail("outer app has no Developer ID TeamIdentifier")
    if not app_authorities or not app_authorities[0].startswith(
        "Developer ID Application:"
    ):
        fail("outer app is not signed by a Developer ID Application identity")
    if binary_details.get("TeamIdentifier") != app_team:
        fail(f"{name} TeamIdentifier differs from the outer app")
    if binary_authorities != app_authorities:
        fail(f"{name} signing authority differs from the outer app")
    if "(runtime)" not in binary_details.get("_raw", ""):
        fail(f"{name} signature does not enable hardened runtime")
    return app_team


def manifest_entries(bundle: Path, manifest: Path) -> dict[str, str]:
    entries: dict[str, str] = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        try:
            expected, raw_path = line.split(maxsplit=1)
        except ValueError:
            fail(f"malformed source-manifest line: {line!r}")
        relative = raw_path.lstrip("* ")
        pure = PurePosixPath(relative)
        if pure.is_absolute() or ".." in pure.parts or relative in entries:
            fail(f"unsafe or duplicate source-manifest path: {relative}")
        path = bundle / relative
        if not path.is_file() or sha256(path) != expected:
            fail(f"source-manifest mismatch: {relative}")
        entries[relative] = expected
    return entries


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=SHELL,
        help="apps/shell or a built app's Resources directory",
    )
    parser.add_argument(
        "--allow-developer-id-signature",
        action="store_true",
        help=(
            "when bundled sidecar bytes differ only after the release signing "
            "step, require strict Developer ID signatures matching the outer app"
        ),
    )
    args = parser.parse_args()
    root = args.root.resolve()
    status_path = root / "legal/SOURCE-STATUS.yml"
    if not status_path.is_file():
        fail(f"missing {status_path}")
    doc = yaml.safe_load(status_path.read_text(encoding="utf-8"))
    if doc.get("status") != "ready":
        fail(str(doc.get("reason", "status is not ready")))
    if doc.get("scope") != "technical-corresponding-source-evidence":
        fail("status scope is missing or overclaims the evidence")

    required = doc.get("required") or {}
    for key in (
        "source_bundle", "source_manifest", "build_receipt", "build_recipe",
        "source_readme", "binary_paths", "license_texts", "source_archives",
        "configure_flags",
    ):
        if not required.get(key):
            fail(f"SOURCE-STATUS is missing required.{key}")

    bundle = root / required["source_bundle"]
    if not bundle.is_dir():
        fail(f"run build-ffmpeg.sh; missing source bundle {bundle}")
    actual_bundle_files = {
        path.relative_to(bundle).as_posix()
        for path in bundle.rglob("*") if path.is_file()
    }
    if actual_bundle_files != EXPECTED_BUNDLE_FILES:
        fail(
            "source-bundle inventory differs; missing="
            f"{sorted(EXPECTED_BUNDLE_FILES - actual_bundle_files)}, extra="
            f"{sorted(actual_bundle_files - EXPECTED_BUNDLE_FILES)}"
        )

    manifest = root / required["source_manifest"]
    receipt_path = root / required["build_receipt"]
    recipe = root / required["build_recipe"]
    readme = root / required["source_readme"]
    for path in (manifest, receipt_path, recipe, readme):
        if not path.is_file():
            fail(f"missing {path}")
    entries = manifest_entries(bundle, manifest)
    if set(entries) != EXPECTED_BUNDLE_FILES - {
        "BUILD-RECEIPT.json", "SOURCE-MANIFEST.sha256"
    }:
        fail("source-manifest inventory is incomplete or contains extra files")

    readme_text = readme.read_text(encoding="utf-8")
    for source in required["source_archives"]:
        archive = root / source["path"]
        if not archive.is_file() or sha256(archive) != source["sha256"]:
            fail(f"source archive mismatch: {source['name']}")
        if source["upstream"] not in readme_text:
            fail(f"source README omits upstream URL for {source['name']}")
    for raw_path in required["license_texts"]:
        license_path = root / raw_path
        if not license_path.is_file() or license_path.stat().st_size < 500:
            fail(f"missing or incomplete license text: {license_path}")

    try:
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        fail(f"invalid build receipt: {error}")
    if receipt.get("schema") != 1 or receipt.get("target") != doc.get("target"):
        fail("build receipt schema or target differs")
    if receipt.get("ffmpeg_version") != str(doc.get("ffmpeg_version")):
        fail("build receipt FFmpeg version differs")
    if receipt.get("source_manifest_sha256") != sha256(manifest):
        fail("build receipt source-manifest hash differs")
    if receipt.get("recipe_sha256") != sha256(recipe):
        fail("build receipt recipe hash differs")
    configure = receipt.get("configure", "")
    for flag in required["configure_flags"]:
        if flag not in configure:
            fail(f"build receipt configure line omits {flag}")

    binaries = required["binary_paths"]
    unsigned = receipt.get("unsigned_binaries") or {}
    ffmpeg = root / binaries["ffmpeg"]
    ffprobe = root / binaries["ffprobe"]
    developer_signed: dict[str, str] = {}
    for name, path in (("ffmpeg", ffmpeg), ("ffprobe", ffprobe)):
        if not path.is_file():
            fail(f"missing sidecar {path}")
        if sha256(path) != unsigned.get(f"{name}_sha256"):
            if not args.allow_developer_id_signature:
                fail(f"unsigned sidecar hash differs: {name}")
            developer_signed[name] = verify_developer_signature(
                root, path, name
            )
        file_output = subprocess.run(
            ["file", "-b", str(path)], check=True, capture_output=True, text=True
        ).stdout
        if "Mach-O 64-bit executable arm64" not in file_output:
            fail(f"sidecar is not macOS arm64: {name}")
        linked = subprocess.run(
            ["otool", "-L", str(path)], check=True, capture_output=True, text=True
        ).stdout.splitlines()[1:]
        unexpected = [
            line.strip().split()[0] for line in linked
            if not line.strip().startswith(("/usr/lib/", "/System/Library/"))
        ]
        if unexpected:
            fail(f"{name} links non-system libraries: {unexpected}")

    version_output = subprocess.run(
        [str(ffmpeg), "-hide_banner", "-version"],
        check=True, capture_output=True, text=True,
    ).stdout
    if not version_output.startswith(f"ffmpeg version {doc['ffmpeg_version']} "):
        fail("sidecar FFmpeg version differs")
    filters = subprocess.run(
        [str(ffmpeg), "-hide_banner", "-filters"],
        check=True, capture_output=True, text=True,
    ).stdout
    for name in ("vidstabdetect", "vidstabtransform", "colortemperature"):
        if name not in filters:
            fail(f"sidecar is missing filter {name}")
    encoders = subprocess.run(
        [str(ffmpeg), "-hide_banner", "-encoders"],
        check=True, capture_output=True, text=True,
    ).stdout
    if "libx264" not in encoders:
        fail("sidecar is missing encoder libx264")
    signed_note = ""
    if developer_signed:
        teams = set(developer_signed.values())
        if len(developer_signed) != 2 or len(teams) != 1:
            fail("signed-sidecar identity set is incomplete or inconsistent")
        signed_note = f", Developer ID Team {teams.pop()}"
    print(
        "ffmpeg corresponding-source evidence: PASS — "
        f"{len(required['source_archives'])} pinned inputs, macOS arm64"
        f"{signed_note}"
    )


if __name__ == "__main__":
    main()
