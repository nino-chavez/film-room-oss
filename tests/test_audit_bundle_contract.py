#!/usr/bin/env python3
"""Static fail-closed contract for the packaged-shell audit bundle."""

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

from filmroom import APP_NAME  # noqa: E402


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def main() -> None:
    build = read("apps/shell/scripts/build-audit-app.sh")
    verify = read("apps/shell/scripts/verify-audit-bundle.py")
    config = json.loads(read("apps/shell/src-tauri/tauri.audit.conf.json"))
    for token in (
        "AUDIT-BUILD-MANIFEST.sha256",
        "stage_visual_shell.py",
        "--omit-sample",
        "--no-sign",
        "verify-audit-bundle.py",
        "rust-toolchain.toml",
    ):
        assert token in build, f"audit build contract missing {token}"

    # The bundle name is derived from the audit config, not typed into the build
    # script — Decision 0067 phase 6 removed the second copy. Assert the
    # derivation and the property, so the next rename cannot strand this file.
    assert '["productName"]' in build and "tauri.audit.conf.json" in build, (
        "audit build no longer reads productName from tauri.audit.conf.json"
    )
    assert "$AUDIT_NAME.app" in build, (
        "audit build no longer names the bundle from the derived AUDIT_NAME"
    )
    assert f"{APP_NAME} Audit" not in build, (
        "audit build re-types the product name; it must derive the single copy "
        "from tauri.audit.conf.json (Decision 0067 phase 6)"
    )
    assert config["productName"] == f"{APP_NAME} Audit", (
        f"audit productName {config['productName']!r} does not follow "
        f"APP_NAME {APP_NAME!r}"
    )

    # Deliberately not derived: Decision 0067 keeps the bundle identifier fixed
    # because it is persisted identity, and changing it orphans existing installs.
    assert config["identifier"] == "com.filmroom.shell.audit"
    assert config["bundle"]["resources"] == []
    for token in (
        "AUDIT-ONLY-NOT-A-RELEASE-ARTIFACT",
        "sample/film-room-sample.mp4",
        "RELEASE-BUILD-MANIFEST.sha256",
        "expected only the linker ad hoc signature",
        "staged pipeline bytes do not match",
        "loader_rejections(app)",
    ):
        assert token in verify, f"audit verifier missing {token}"
    assert "RELEASE-BUILD-MANIFEST.sha256" not in build
    print("packaged-shell audit contract: PASS")


if __name__ == "__main__":
    main()
