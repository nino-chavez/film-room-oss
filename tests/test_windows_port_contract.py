#!/usr/bin/env python3
"""Bounded source contract for the merged Windows packaging line.

This does not claim a Windows-machine install or workflow. It prevents the
cross-platform merge from silently deleting current macOS paths or dropping
the configured-camera-pattern and process-tree repairs.
"""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def main() -> None:
    profile = read("apps/shell/release-profile.yml")
    shell = read("apps/shell/src-tauri/src/main.rs")
    jobs = read("pipeline/jobs.py")
    analyze = read("pipeline/analyze.py")
    filmroom = read("pipeline/filmroom.py")
    workbench = read("pipeline/workbench.py")
    windows_config = read("apps/shell/src-tauri/tauri.windows.conf.json")
    windows_build = read("apps/shell/scripts/build-release-windows.sh")

    assert "  - analyze.sh" in profile
    assert "  - analyze.py" in profile
    # Decision 0070: the extraction stage no longer ships on either platform.
    assert "extract:" not in profile

    for contract in (
        '#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]',
        'if cfg!(windows) { "python" } else { "python3" }',
        '"vendor/python-runtime/python.exe"',
        '"vendor/ffmpeg-bin/ffmpeg.exe"',
        '"vendor/ffmpeg-bin/ffprobe.exe"',
        "std::env::join_paths(",
    ):
        assert contract in shell, contract

    for contract in (
        '_WINDOWS = sys.platform == "win32"',
        "subprocess.CREATE_NEW_PROCESS_GROUP",
        "subprocess.CREATE_NO_WINDOW",
        'subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"]',
        'str(ROOT / "pipeline" / "analyze.py")',
        'a.get("venue", ""), *globs',
        "_kill_tree(proc)",
    ):
        assert contract in jobs, contract

    for contract in (
        "matching_raws(samples, raw_globs)",
        "raw_globs = sys.argv[5:] or list(DEFAULT_RAW_GLOBS)",
        'for item in ("--raw-glob", pattern)',
        'tmp = out / f".{source.stem}.transcoding.mp4"',
    ):
        assert contract in analyze, contract

    assert 'if sys.platform == "win32":' in filmroom
    assert 'subprocess.run(["explorer", f"/select,{target}"]' in filmroom
    assert 'cmd = ["xdg-open"' in filmroom
    assert "os.link(src, dst)" in workbench
    assert "shutil.copy2(src, dst)" in workbench

    for contract in (
        '"targets": ["nsis"]',
        '"installMode": "currentUser"',
        '"../vendor-windows/python-runtime": "vendor/python-runtime"',
        '"../vendor-windows/ffmpeg-bin": "vendor/ffmpeg-bin"',
        '"../vendor-windows/BUILD-MANIFEST.sha256": "vendor/BUILD-MANIFEST.sha256"',
        '"../build/WINDOWS-TOOLCHAIN.json": "WINDOWS-TOOLCHAIN.json"',
        '"../legal": null',
        (
            '"../legal/FFMPEG-NOTICE-WINDOWS.md": '
            '"legal/FFMPEG-NOTICE.md"'
        ),
        '"../legal/dist/ffmpeg-source-windows": "legal/dist/ffmpeg-source-windows"',
    ):
        assert contract in windows_config, contract
    for contract in (
        'TARGET="x86_64-pc-windows-msvc"',
        "cargo-xwin",
        "makensis",
        "fetch-vendor-windows.sh",
        "verify-windows-sidecars.py",
        "write_windows_release_manifest.py",
        "windows_build_lock.py",
        "--no-sign",
        "-- --locked",
        'XWIN_CRT_VERSION="14.44.17.14"',
        "unsigned Windows installer ready:",
    ):
        assert contract in windows_build, contract

    for relative in (
        "apps/shell/src-tauri/icons/icon.ico",
        "apps/shell/src-tauri/icons/Square310x310Logo.png",
        "apps/shell/src-tauri/gen/schemas/windows-schema.json",
        "apps/shell/scripts/fetch-vendor-windows.sh",
        "apps/shell/scripts/build-ffmpeg-windows.sh",
        "apps/shell/scripts/verify-windows-sidecars.py",
        "apps/shell/scripts/write_windows_release_manifest.py",
        "apps/shell/scripts/print_windows_w2_receipt.py",
        "apps/shell/scripts/windows_build_lock.py",
        "apps/shell/legal/FFMPEG-NOTICE-WINDOWS.md",
    ):
        assert (ROOT / relative).is_file(), relative

    print("Windows port merge contract: PASS — native Windows encounter remains open")


if __name__ == "__main__":
    main()
