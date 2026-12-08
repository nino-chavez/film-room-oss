#!/usr/bin/env python3
"""Fault exact package resources and require supportable startup diagnostics."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
# Product display name, read from the source that names the bundle. These gates
# assert against strings the app renders, so pinning a literal makes them fail
# at the next rename (Decision 0067). test_runtime_paths pins this equal to
# filmroom.APP_NAME and the shell's APP_NAME.
_PRODUCT_NAME = json.loads(
    (ROOT / "apps/shell/src-tauri/tauri.conf.json").read_text(encoding="utf-8")
)["productName"]

APP = ROOT / f"apps/shell/src-tauri/target/release/bundle/macos/{_PRODUCT_NAME}.app"
RECEIPT = ROOT / "tests/visual/receipts/package-startup-resource-diagnostics.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def wait_for_diagnostic(path: Path, process: subprocess.Popen) -> str:
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        if path.is_file():
            return path.read_text(encoding="utf-8")
        if process.poll() is not None:
            stderr = process.stderr.read() if process.stderr else ""
            raise AssertionError(
                f"faulted package exited before writing a diagnostic: {stderr}"
            )
        time.sleep(0.05)
    raise AssertionError(f"faulted package did not write {path}")


def child_processes(pid: int) -> list[str]:
    result = subprocess.run(
        ["pgrep", "-P", str(pid)],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode == 1:
        return []
    assert result.returncode == 0, result.stderr
    return [line for line in result.stdout.splitlines() if line]


def main() -> None:
    executable = APP / "Contents/MacOS/film-room-shell"
    assert executable.is_file(), "build the exact unsigned app before startup audit"

    cases = (
        (
            "python-runtime",
            "vendor/python-runtime/bin/python3",
            "Python runtime executable",
        ),
        ("pipeline", "pipeline", "pipeline"),
        ("ffmpeg", "vendor/ffmpeg-bin/ffmpeg", "FFmpeg executable"),
        ("ffprobe", "vendor/ffmpeg-bin/ffprobe", "FFprobe executable"),
    )
    observations: list[dict] = []
    with tempfile.TemporaryDirectory(
        prefix="film-room-package-resource-audit-"
    ) as td:
        audit_app = Path(td) / f"{_PRODUCT_NAME}.app"
        subprocess.run(["cp", "-cR", str(APP), str(audit_app)], check=True)
        audit_executable = audit_app / "Contents/MacOS/film-room-shell"
        resources = audit_app / "Contents/Resources"
        assert audit_executable.is_file()

        for name, relative, component in cases:
            target = resources / relative
            disabled = target.with_name(f"{target.name}.startup-audit-disabled")
            assert target.exists() and not disabled.exists()
            target.rename(disabled)
            try:
                # The build is linker-signed and its resources are intentionally
                # unsealed. Re-sign each faulted copy so current macOS launches
                # the audit bundle and reaches Film Room's own diagnostic path.
                # This never mutates or signs the candidate artifact.
                subprocess.run(
                    [
                        "codesign",
                        "--force",
                        "--deep",
                        "--sign",
                        "-",
                        str(audit_app),
                    ],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                with tempfile.TemporaryDirectory(
                    prefix=f"film-room-native-test-{name}-"
                ) as profile_name:
                    profile = Path(profile_name)
                    env = dict(os.environ)
                    env.update(
                        {
                            "FILMROOM_NATIVE_TEST_ROOT": str(profile),
                            "RUST_BACKTRACE": "0",
                        }
                    )
                    process = subprocess.Popen(
                        [str(audit_executable)],
                        env=env,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.PIPE,
                        text=True,
                    )
                    try:
                        diagnostic_path = profile / "startup-error.txt"
                        diagnostic = wait_for_diagnostic(diagnostic_path, process)
                        expected_paths = {
                            str(target),
                            str(target.resolve(strict=False)),
                        }
                        assert f"{_PRODUCT_NAME} startup failed" in diagnostic
                        assert component in diagnostic
                        assert any(
                            expected in diagnostic for expected in expected_paths
                        ), (
                            f"{name} diagnostic did not name one of "
                            f"{sorted(expected_paths)}:\n{diagnostic}"
                        )
                        assert "unknown path" not in diagnostic
                        assert child_processes(process.pid) == []
                        observations.append(
                            {
                                "fault": name,
                                "component": component,
                                "expected_path_suffix": (
                                    f"Contents/Resources/{relative}"
                                ),
                                "diagnostic_named_component": True,
                                "diagnostic_named_expected_path": True,
                                "diagnostic_sha256": hashlib.sha256(
                                    diagnostic.encode()
                                ).hexdigest(),
                                "child_processes": [],
                            }
                        )
                    finally:
                        process.terminate()
                        try:
                            process.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            process.kill()
                            process.wait(timeout=5)
            finally:
                disabled.rename(target)

    receipt = {
        "schema": 1,
        "status": "pass",
        "profile": "copy-on-write exact unsigned app resource-fault audit",
        "evidence_boundary": (
            "packaged startup isolation and diagnostic-content evidence only; "
            "the audit copy is ad hoc signed and is not a distribution, "
            "Gatekeeper, founder, or cold-operator receipt"
        ),
        "product_revision": subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip(),
        "artifact_hashes": {
            "executable": sha256(executable),
            "main.rs": sha256(ROOT / "apps/shell/src-tauri/src/main.rs"),
        },
        "checks": {
            "recovery_window_process_remained_alive_until_terminated": True,
            "no_fault_case_started_a_child_service": True,
            "diagnostics_excluded_unknown_path": True,
        },
        "observations": observations,
    }
    RECEIPT.parent.mkdir(parents=True, exist_ok=True)
    RECEIPT.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(
        "exact package startup diagnostics: PASS — "
        "Python, pipeline, FFmpeg, and FFprobe paths named"
    )


if __name__ == "__main__":
    main()
