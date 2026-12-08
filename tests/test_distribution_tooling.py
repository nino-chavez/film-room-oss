#!/usr/bin/env python3
"""Keep the assisted-beta DMG and Apple trust workflow explicit and fail-closed."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "apps/shell/scripts"


def main() -> None:
    build = (SCRIPTS / "build-dmg.sh").read_text(encoding="utf-8")
    verify = (SCRIPTS / "verify-dmg-layout.sh").read_text(encoding="utf-8")
    trust = (SCRIPTS / "sign-notarize.sh").read_text(encoding="utf-8")
    signed = (SCRIPTS / "verify-signed-release.sh").read_text(encoding="utf-8")
    release = (ROOT / "scripts/release-check.sh").read_text(encoding="utf-8")

    for contract in (
        'ditto "$APP" "$STAGE/volume/$VOLNAME.app"',
        "ln -s /Applications",
        "-format UDZO",
        '[[ "$DMG" == *.dmg ]]',
    ):
        assert contract in build, f"DMG builder lost contract: {contract}"

    for contract in (
        "-readonly",
        "-nobrowse",
        '[[ -L "$MOUNT/Applications" ]]',
        'readlink "$MOUNT/Applications"',
        '[[ -f "$APP/Contents/Info.plist" ]]',
    ):
        assert contract in verify, f"DMG verifier lost contract: {contract}"

    identity_check = trust.index("Developer ID Application identity:")
    notary_check = trust.index("notary profile:")
    final_status = trust.index("signing preflight: BLOCKED")
    assert identity_check < final_status and notary_check < final_status, (
        "preflight must report both credential halves before its verdict"
    )
    assert 'notarytool history' in trust
    assert '"$HERE/build-dmg.sh" "$APP" "$DMG"' in trust
    assert '"$HERE/verify-dmg-layout.sh" "$DMG"' in trust
    assert trust.index("codesign --force --timestamp --sign") > trust.index(
        '"$HERE/verify-dmg-layout.sh" "$DMG"'
    )

    for contract in (
        'codesign --verify --deep --strict "$APP"',
        'xcrun stapler validate "$APP"',
        'spctl --assess --type execute -v "$APP"',
        'codesign --verify --strict "$DMG"',
        'xcrun stapler validate "$DMG"',
        'spctl --assess --type open --context context:primary-signature -v "$DMG"',
        '"$HERE/verify-dmg-layout.sh" "$DMG"',
        'python3 "$HERE/verify-bundle.py" "$APP"',
    ):
        assert contract in signed, f"signed release verifier lost contract: {contract}"

    assert "dmg-layout) dmg_layout ;;" in release
    assert "signed-artifact) signed_artifact ;;" in release
    assert "build-dmg.sh" in release and "verify-dmg-layout.sh" in release

    # Decision 0072: Rust before 1.98.0 strips Mach-O images into a layout that
    # macOS 27's dyld refuses, and no signing or notarization step notices. The
    # pin is a hashed build input; the loader check is the gate that sees it.
    toolchain = tomllib.loads(
        (ROOT / "rust-toolchain.toml").read_text(encoding="utf-8")
    )["toolchain"]
    channel = toolchain["channel"]
    assert re.fullmatch(r"\d+\.\d+\.\d+", channel), (
        f"rust-toolchain.toml must pin an exact release, not {channel!r}"
    )
    assert tuple(int(part) for part in channel.split(".")) >= (1, 98, 0), (
        f"Rust {channel} strips Mach-O images macOS 27 cannot load; pin 1.98.0 or later"
    )
    assert {"aarch64-apple-darwin", "x86_64-pc-windows-msvc"} <= set(toolchain["targets"])
    package = (SCRIPTS / "build-release.sh").read_text(encoding="utf-8")
    assert "rust-toolchain.toml" in package, "release manifest must hash the toolchain pin"
    bundle_verify = (SCRIPTS / "verify-bundle.py").read_text(encoding="utf-8")
    assert "loader_rejections(app)" in bundle_verify, (
        "bundle verifier lost the dyld loader check"
    )
    print("distribution tooling contract: PASS")


if __name__ == "__main__":
    main()
