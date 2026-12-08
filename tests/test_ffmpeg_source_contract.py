#!/usr/bin/env python3
"""Static contract for Film Room's owned FFmpeg source-build path."""

from __future__ import annotations

from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
SHELL = ROOT / "apps/shell"


def main() -> None:
    build = (SHELL / "scripts/build-ffmpeg.sh").read_text(encoding="utf-8")
    fetch = (SHELL / "scripts/fetch-vendor.sh").read_text(encoding="utf-8")
    verifier = (SHELL / "scripts/verify-ffmpeg-compliance.py").read_text(
        encoding="utf-8"
    )
    bundle_verifier = (SHELL / "scripts/verify-bundle.py").read_text(
        encoding="utf-8"
    )
    tauri = (SHELL / "src-tauri/tauri.conf.json").read_text(encoding="utf-8")
    status = yaml.safe_load((SHELL / "legal/SOURCE-STATUS.yml").read_text())

    assert "osxexperts" not in fetch.casefold()
    assert 'bash "$SHELL_DIR/scripts/build-ffmpeg.sh"' in fetch
    assert "verify-ffmpeg-compliance.py" in fetch
    assert '"../legal": "legal"' in tauri
    assert '"--root", str(resources), "--allow-developer-id-signature"' in (
        bundle_verifier
    )

    assert status["status"] == "ready"
    assert status["scope"] == "technical-corresponding-source-evidence"
    assert status["binary_provider"] == "film-room-owned-source-build"
    required = status["required"]
    assert len(required["source_archives"]) == 4
    assert len(required["license_texts"]) == 3
    for source in required["source_archives"]:
        assert source["sha256"] in build
        assert source["upstream"].split("/")[2] in build
    for flag in required["configure_flags"]:
        assert flag in build

    for capability in (
        "libx264", "vidstabdetect", "vidstabtransform", "colortemperature",
    ):
        assert capability in build and capability in verifier
    for safety in (
        "source-manifest mismatch", "unsigned sidecar hash differs",
        "links non-system libraries", "technical-corresponding-source-evidence",
        "outer app is not signed by a Developer ID Application identity",
        "TeamIdentifier differs from the outer app",
        "signature does not enable hardened runtime",
    ):
        assert safety in verifier
    assert "--allow-developer-id-signature" in verifier
    assert "if not args.allow_developer_id_signature" in verifier
    assert "not legal advice" in status["disclaimer"].casefold()
    print("ffmpeg owned-source build contract: PASS")


if __name__ == "__main__":
    main()
