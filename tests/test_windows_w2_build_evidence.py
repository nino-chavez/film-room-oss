from __future__ import annotations

import json
import os
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "apps/shell/scripts"
sys.path.insert(0, str(SCRIPTS))

import windows_w2_evidence as w2  # noqa: E402
from print_windows_w2_receipt import (  # noqa: E402
    assert_portal_candidate_absent,
    publish_no_overwrite,
)
from windows_w2_evidence import (  # noqa: E402
    EvidenceError,
    PYTHON_BINARY_PACKAGES,
    PYTHON_PACKAGE_VERSIONS,
    pe_metadata,
    sha256_file,
    verify_ffmpeg_evidence,
    verify_python_runtime,
)


def write_pe(
    path: Path,
    *,
    machine: int,
    optional_magic: int,
    signed: bool,
) -> None:
    data = bytearray(512)
    data[:2] = b"MZ"
    pe_offset = 0x80
    struct.pack_into("<I", data, 0x3C, pe_offset)
    data[pe_offset : pe_offset + 4] = b"PE\0\0"
    optional_size = 240 if optional_magic == 0x20B else 224
    struct.pack_into(
        "<HHIIIHH",
        data,
        pe_offset + 4,
        machine,
        1,
        0,
        0,
        0,
        optional_size,
        0,
    )
    optional_offset = pe_offset + 24
    struct.pack_into("<H", data, optional_offset, optional_magic)
    count_offset = 108 if optional_magic == 0x20B else 92
    directories_offset = 112 if optional_magic == 0x20B else 96
    struct.pack_into("<I", data, optional_offset + count_offset, 16)
    if signed:
        struct.pack_into(
            "<II",
            data,
            optional_offset + directories_offset + (4 * 8),
            480,
            32,
        )
    path.write_bytes(data)


def test_pe_metadata_distinguishes_target_and_authenticode(tmp_path: Path) -> None:
    app = tmp_path / "app.exe"
    installer = tmp_path / "installer.exe"
    write_pe(app, machine=0x8664, optional_magic=0x20B, signed=False)
    write_pe(installer, machine=0x14C, optional_magic=0x10B, signed=True)

    assert pe_metadata(app) == {
        "machine": 0x8664,
        "optional_magic": 0x20B,
        "certificate_offset": 0,
        "certificate_size": 0,
        "authenticode_present": False,
    }
    assert pe_metadata(installer)["authenticode_present"] is True


def test_python_vendor_manifest_binds_full_inventory_and_bytes(
    tmp_path: Path,
) -> None:
    vendor = tmp_path / "vendor"
    runtime = vendor / "python-runtime"
    downloads = vendor / "dl"
    runtime.mkdir(parents=True)
    downloads.mkdir()
    write_pe(
        runtime / "python.exe",
        machine=0x8664,
        optional_magic=0x20B,
        signed=False,
    )
    write_pe(
        runtime / "python312.dll",
        machine=0x8664,
        optional_magic=0x20B,
        signed=False,
    )
    package = runtime / "Lib/site-packages/example"
    package.mkdir(parents=True)
    write_pe(
        package / "module.pyd",
        machine=0x8664,
        optional_magic=0x20B,
        signed=False,
    )
    site = runtime / "Lib/site-packages"
    launchers = site / "pip/_vendor/distlib"
    launchers.mkdir(parents=True)
    write_pe(
        launchers / "t32.exe",
        machine=0x14C,
        optional_magic=0x10B,
        signed=False,
    )
    write_pe(
        launchers / "t64-arm.exe",
        machine=0xAA64,
        optional_magic=0x20B,
        signed=False,
    )
    for name, version in PYTHON_PACKAGE_VERSIONS.items():
        info = site / f"{name}-{version}.dist-info"
        info.mkdir()
        if name in PYTHON_BINARY_PACKAGES:
            (info / "WHEEL").write_text(
                "Wheel-Version: 1.0\nTag: cp312-cp312-win_amd64\n",
                encoding="utf-8",
            )
    (downloads / "cpython-windows.tar.gz").write_bytes(b"archive")
    (downloads / "requirements.lock.txt").write_bytes(b"runtime requirements")
    manifest = vendor / "BUILD-MANIFEST.sha256"

    def rewrite_manifest() -> None:
        paths = sorted(
            path
            for path in vendor.rglob("*")
            if path.is_file() and path != manifest
        )
        manifest.write_text(
            "".join(
                f"{sha256_file(path)}  "
                f"{path.relative_to(vendor).as_posix()}\n"
                for path in paths
            ),
            encoding="utf-8",
        )

    rewrite_manifest()

    result = verify_python_runtime(
        manifest, runtime, downloads=downloads
    )
    assert result["native_pe_file_count"] == 3
    assert result["non_windows_binary_magic_files"] == 0
    assert result["package_versions"] == PYTHON_PACKAGE_VERSIONS

    retired = site / "torch-2.13.0.dist-info"
    retired.mkdir()
    rewrite_manifest()
    with pytest.raises(EvidenceError, match="retired Python packages still ship"):
        verify_python_runtime(manifest, runtime, downloads=downloads)
    retired.rmdir()

    weight = runtime / "model.pt"
    weight.write_bytes(b"retired model")
    rewrite_manifest()
    with pytest.raises(EvidenceError, match="YOLO weights still ship"):
        verify_python_runtime(manifest, runtime, downloads=downloads)
    weight.unlink()
    rewrite_manifest()

    (package / "module.pyd").write_bytes(b"mutated")
    with pytest.raises(EvidenceError, match="SHA-256 mismatch"):
        verify_python_runtime(manifest, runtime, downloads=downloads)

    write_pe(
        package / "module.pyd",
        machine=0x14C,
        optional_magic=0x10B,
        signed=False,
    )
    rewrite_manifest()
    with pytest.raises(EvidenceError, match=r"not PE32\+ x86-64"):
        verify_python_runtime(manifest, runtime, downloads=downloads)

    write_pe(
        package / "module.pyd",
        machine=0x8664,
        optional_magic=0x20B,
        signed=False,
    )
    (runtime / "Lib/leaked-binary.dat").write_bytes(b"\x7fELFpayload")
    rewrite_manifest()
    with pytest.raises(EvidenceError, match="non-Windows binary magic"):
        verify_python_runtime(manifest, runtime, downloads=downloads)


def test_toolchain_manifest_round_trip_is_deterministic_and_mutation_bound(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cache = tmp_path / "xwin"
    sdk = cache / "sdk"
    crt = cache / "crt"
    (sdk / "include").mkdir(parents=True)
    (sdk / "lib").mkdir()
    crt.mkdir()
    (sdk / "include/header.h").write_bytes(b"sdk-header")
    (sdk / "lib/library.lib").write_bytes(b"sdk-library")
    (crt / "runtime.lib").write_bytes(b"crt")
    (sdk / "include/10.0.26100").symlink_to(".")
    (sdk / "lib/10.0.26100").symlink_to(".")
    (cache / "DONE").write_text(
        "Win11SDK_10.0.26100_headers.msi\n"
        "Microsoft.VC.14.44.17.14.CRT.Headers.base.vsix\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(w2, "XWIN_CACHE", cache)
    monkeypatch.setattr(w2.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(w2.platform, "machine", lambda: "arm64")
    monkeypatch.setattr(
        w2.platform,
        "mac_ver",
        lambda: ("15.6", ("", "", ""), ""),
    )

    def fake_command(*args: str, **_: object) -> str:
        if args[:2] == ("cargo-xwin", "--version"):
            return w2.CARGO_XWIN_VERSION
        return " ".join(args)

    monkeypatch.setattr(w2, "command_output", fake_command)
    monkeypatch.delenv("XWIN_CACHE_DIR", raising=False)
    revision = "1" * 40
    source_tree = "2" * 40
    document = w2.windows_toolchain_document(
        ROOT, ROOT / "apps/shell", revision, source_tree
    )
    assert "captured_at_utc" not in document
    manifest = tmp_path / "WINDOWS-TOOLCHAIN.json"
    manifest.write_text(
        json.dumps(document, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    assert (
        w2.verify_windows_toolchain_manifest(
            manifest,
            ROOT,
            ROOT / "apps/shell",
            revision,
            source_tree,
        )
        == document
    )

    (sdk / "include/header.h").write_bytes(b"mutated")
    with pytest.raises(EvidenceError, match="pre-build Windows toolchain"):
        w2.verify_windows_toolchain_manifest(
            manifest,
            ROOT,
            ROOT / "apps/shell",
            revision,
            source_tree,
        )


def test_ffmpeg_receipt_binds_schema_targets_inventory_and_bytes(
    tmp_path: Path,
) -> None:
    binary_dir = tmp_path / "ffmpeg-bin"
    source = tmp_path / "ffmpeg-source-windows"
    binary_dir.mkdir()
    (source / "licenses").mkdir(parents=True)
    (source / "sources").mkdir()
    for name in ("ffmpeg.exe", "ffprobe.exe"):
        write_pe(
            binary_dir / name,
            machine=0x8664,
            optional_magic=0x20B,
            signed=False,
        )
    (source / "BUILD-RECIPE.sh").write_text("recipe\n", encoding="utf-8")
    (source / "SOURCE-README.md").write_text("readme\n", encoding="utf-8")
    (source / "licenses/license.txt").write_text("license\n", encoding="utf-8")
    (source / "sources/source.tar.xz").write_bytes(b"source")
    source_files = sorted(
        path for path in source.rglob("*") if path.is_file()
    )
    (source / "SOURCE-MANIFEST.sha256").write_text(
        "".join(
            f"{sha256_file(path)}  {path.relative_to(source).as_posix()}\n"
            for path in source_files
        ),
        encoding="utf-8",
    )
    receipt = {
        "schema": w2.FFMPEG_RECEIPT_SCHEMA,
        "artifact": "film-room windows x64 ffmpeg sidecars",
        "package_target": w2.TARGET,
        "sidecar_target": w2.FFMPEG_SIDECAR_TARGET,
        "unsigned": True,
        "versions": {
            "ffmpeg": "8.0.1",
            "x264": "b35605ace3ddf7c1a5d67a2eb553f034aef41d55",
            "vidstab": "1.1.1",
            "pkgconf": "2.5.1",
            "zlib": "1.3.1",
        },
        "build_host": {"os": "Darwin", "architecture": "arm64"},
        "build_tools": {
            "mingw_gcc": "x86_64-w64-mingw32-gcc 16.1.0",
            "cmake": "cmake version 4.1.0",
            "make": "GNU Make 3.81",
            "nasm": "NASM version 2.16.03",
            "host_python": "Python 3.14.6",
        },
        "binaries": {
            name: {"sha256": sha256_file(binary_dir / name)}
            for name in ("ffmpeg.exe", "ffprobe.exe")
        },
        "source_manifest_sha256": sha256_file(
            source / "SOURCE-MANIFEST.sha256"
        ),
        "build_recipe_sha256": sha256_file(source / "BUILD-RECIPE.sh"),
        "verification": {
            "structural": "passed",
            "wine_execution": "not_available",
            "native_windows_execution": "not_attempted",
            "detail": "structural-only",
        },
    }
    receipt_path = binary_dir / "BUILD-RECEIPT.json"

    def write_receipt() -> None:
        receipt_path.write_text(
            json.dumps(receipt, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    write_receipt()
    result = verify_ffmpeg_evidence(
        receipt_path,
        binary_dir,
        source,
        expected_recipe=source / "BUILD-RECIPE.sh",
    )
    assert result["source_file_count"] == 4

    (binary_dir / "unexpected.dll").write_bytes(b"extra")
    with pytest.raises(EvidenceError, match="binary inventory differs"):
        verify_ffmpeg_evidence(receipt_path, binary_dir, source)
    (binary_dir / "unexpected.dll").unlink()

    receipt["sidecar_target"] = w2.TARGET
    write_receipt()
    with pytest.raises(EvidenceError, match="sidecar target differs"):
        verify_ffmpeg_evidence(receipt_path, binary_dir, source)


def test_receipt_publication_is_atomic_and_no_overwrite(
    tmp_path: Path,
) -> None:
    output = tmp_path / "receipt.json"
    publish_no_overwrite(output, '{"schema":"test"}\n')
    assert output.read_text(encoding="utf-8") == '{"schema":"test"}\n'
    with pytest.raises(SystemExit, match="refusing to overwrite"):
        publish_no_overwrite(output, '{"schema":"replacement"}\n')
    assert output.read_text(encoding="utf-8") == '{"schema":"test"}\n'


def test_receipt_publication_race_has_one_complete_winner(
    tmp_path: Path,
) -> None:
    output = tmp_path / "receipt.json"
    ready = tmp_path / "ready"
    start = tmp_path / "start"
    child_code = (
        "import sys, time; from pathlib import Path; "
        f"sys.path.insert(0, {str(SCRIPTS)!r}); "
        "from print_windows_w2_receipt import publish_no_overwrite; "
        "ready=Path(sys.argv[2]); ready.mkdir(exist_ok=True); "
        "(ready/sys.argv[3]).write_text('ready'); "
        "start=Path(sys.argv[4]); "
        "\nwhile not start.exists(): time.sleep(0.001)\n"
        "publish_no_overwrite(Path(sys.argv[1]), sys.argv[3] + '\\n')"
    )
    children = [
        subprocess.Popen(
            [
                sys.executable,
                "-c",
                child_code,
                str(output),
                str(ready),
                payload,
                str(start),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for payload in ("first", "second")
    ]
    for _ in range(5_000):
        if ready.is_dir() and len(list(ready.iterdir())) == 2:
            break
        time.sleep(0.001)
    else:
        pytest.fail("receipt writers did not reach the race barrier")
    start.write_text("go", encoding="utf-8")
    results = [child.communicate(timeout=5) for child in children]
    assert sorted(child.returncode for child in children) == [0, 1], results
    assert output.read_text(encoding="utf-8") in {"first\n", "second\n"}
    assert not list(tmp_path.glob(".receipt.json.tmp.*"))


def test_receipt_portal_check_is_candidate_specific_and_state_independent(
    tmp_path: Path,
) -> None:
    portal_source = tmp_path / "apps/portal/src/lib/beta-release.ts"
    portal_source.parent.mkdir(parents=True)
    portal_source.write_text(
        """
export const betaRelease = {
  state: 'ready',
  artifact: {
    filename: 'Film-Room-current-macos.dmg',
    sha256: 'mac-candidate-sha256',
  },
};
""".lstrip(),
        encoding="utf-8",
    )
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(
        ["git", "add", "apps/portal/src/lib/beta-release.ts"],
        cwd=tmp_path,
        check=True,
    )

    installer_name = "Film Room_0.1.0_x64-setup.exe"
    installer_sha256 = "1" * 64
    untracked = tmp_path / "apps/portal/public/untracked-release.txt"
    untracked.parent.mkdir(parents=True)
    untracked.write_text(
        f"{installer_name}\n{installer_sha256}\n",
        encoding="utf-8",
    )

    assert_portal_candidate_absent(
        installer_name,
        installer_sha256,
        root=tmp_path,
    )


@pytest.mark.parametrize("candidate_reference", ["filename", "sha256"])
def test_receipt_portal_check_rejects_exact_candidate_reference(
    tmp_path: Path,
    candidate_reference: str,
) -> None:
    installer_name = "Film Room_0.1.0_x64-setup.exe"
    installer_sha256 = "2" * 64
    portal_source = tmp_path / "apps/portal/src/release.ts"
    portal_source.parent.mkdir(parents=True)
    portal_source.write_text("tracked portal source\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(
        ["git", "add", "apps/portal/src/release.ts"],
        cwd=tmp_path,
        check=True,
    )
    exact_value = (
        installer_name
        if candidate_reference == "filename"
        else installer_sha256
    )
    portal_source.write_text(exact_value + "\n", encoding="utf-8")

    with pytest.raises(
        SystemExit,
        match="repository portal source references the W2 artifact",
    ):
        assert_portal_candidate_absent(
            installer_name,
            installer_sha256,
            root=tmp_path,
        )


def test_bundled_ffmpeg_recipe_has_no_repository_helper_dependency(
    tmp_path: Path,
) -> None:
    bundle = tmp_path / "ffmpeg-source-windows"
    bundle.mkdir()
    recipe = bundle / "BUILD-RECIPE.sh"
    shutil.copy2(SCRIPTS / "build-ffmpeg-windows.sh", recipe)
    result = subprocess.run(
        ["bash", str(recipe), "--print-build-contract"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "repo_mode=false" in result.stdout
    assert f"downloads={bundle / 'sources'}" in result.stdout
    assert f"binary_output={bundle / 'rebuild-output/vendor-windows/ffmpeg-bin'}" in (
        result.stdout
    )
    assert not (bundle / "rebuild-output").exists()


def test_windows_build_lock_rejects_contention_and_recovers_after_kill(
    tmp_path: Path,
) -> None:
    lock_root = tmp_path / "locks"
    environment = os.environ.copy()
    environment.pop("FILM_ROOM_WINDOWS_LOCK_MODE", None)
    environment.pop("FILM_ROOM_WINDOWS_LOCK_FDS", None)
    holder_code = (
        "import sys; from pathlib import Path; "
        f"sys.path.insert(0, {str(SCRIPTS)!r}); "
        "import windows_build_lock as lock; "
        "lock.LOCK_ROOT = Path(sys.argv[1]); "
        "lock.acquire_or_reuse(sys.argv[2]); "
        "print('locked', flush=True); sys.stdin.buffer.read()"
    )
    holder = subprocess.Popen(
        [
            sys.executable,
            "-c",
            holder_code,
            str(lock_root),
            "python-build",
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=environment,
    )
    assert holder.stdout is not None
    assert holder.stdout.readline().strip() == "locked"
    contender_code = (
        "import sys; from pathlib import Path; "
        f"sys.path.insert(0, {str(SCRIPTS)!r}); "
        "import windows_build_lock as lock; "
        "lock.LOCK_ROOT = Path(sys.argv[1]); "
        "lock.acquire_or_reuse(sys.argv[2])"
    )
    duplicate = subprocess.run(
        [
            sys.executable,
            "-c",
            contender_code,
            str(lock_root),
            "python-build",
        ],
        capture_output=True,
        text=True,
        env=environment,
    )
    assert duplicate.returncode != 0
    assert "another Windows artifact operation owns python.lock" in duplicate.stderr

    parallel_ffmpeg = subprocess.run(
        [
            sys.executable,
            "-c",
            contender_code,
            str(lock_root),
            "ffmpeg-build",
        ],
        capture_output=True,
        text=True,
        env=environment,
    )
    assert parallel_ffmpeg.returncode == 0, parallel_ffmpeg.stderr

    blocked_release = subprocess.run(
        [
            sys.executable,
            "-c",
            contender_code,
            str(lock_root),
            "release",
        ],
        capture_output=True,
        text=True,
        env=environment,
    )
    assert blocked_release.returncode != 0
    assert "another Windows artifact operation owns global.lock" in (
        blocked_release.stderr
    )

    holder.kill()
    holder.wait(timeout=5)
    recovered = subprocess.run(
        [
            sys.executable,
            "-c",
            contender_code,
            str(lock_root),
            "release",
        ],
        capture_output=True,
        text=True,
        env=environment,
    )
    assert recovered.returncode == 0, recovered.stderr

    nested_code = (
        "import os, subprocess, sys; from pathlib import Path; "
        f"sys.path.insert(0, {str(SCRIPTS)!r}); "
        "import windows_build_lock as lock; "
        "lock.LOCK_ROOT=Path(sys.argv[1]); "
        "fds=lock.acquire_or_reuse('receipt'); "
        "child=("
        f"\"import sys; from pathlib import Path; "
        f"sys.path.insert(0, {str(SCRIPTS)!r}); "
        "import windows_build_lock as lock; "
        "lock.LOCK_ROOT=Path(sys.argv[1]); "
        "print(lock.acquire_or_reuse('release'))\""
        "); "
        "result=subprocess.run([sys.executable, '-c', child, sys.argv[1]], "
        "pass_fds=tuple(fds), env=os.environ, capture_output=True, text=True); "
        "print(result.stdout, end=''); print(result.stderr, end='', file=sys.stderr); "
        "raise SystemExit(result.returncode)"
    )
    nested = subprocess.run(
        [sys.executable, "-c", nested_code, str(lock_root)],
        capture_output=True,
        text=True,
        env=environment,
    )
    assert nested.returncode == 0, nested.stderr
    assert nested.stdout.strip().startswith("[")


def test_windows_w2_build_source_is_clean_hash_bound_and_explicitly_unsigned() -> None:
    build = (SCRIPTS / "build-release-windows.sh").read_text(encoding="utf-8")
    fetch = (SCRIPTS / "fetch-vendor-windows.sh").read_text(encoding="utf-8")
    ffmpeg = (SCRIPTS / "build-ffmpeg-windows.sh").read_text(encoding="utf-8")
    verifier = (SCRIPTS / "verify-installer-windows.py").read_text(
        encoding="utf-8"
    )
    manifest = (SCRIPTS / "write_windows_release_manifest.py").read_text(
        encoding="utf-8"
    )
    receipt = (SCRIPTS / "print_windows_w2_receipt.py").read_text(
        encoding="utf-8"
    )
    config = (ROOT / "apps/shell/src-tauri/tauri.windows.conf.json").read_text(
        encoding="utf-8"
    )

    for token in (
        "verify-windows-sidecars.py",
        "write_windows_release_manifest.py",
        "windows_build_lock.py",
        "npx --no-install tauri",
        "--no-sign",
        "-- --locked",
        'XWIN_VERSION="17"',
        'XWIN_SDK_VERSION="10.0.26100"',
        'XWIN_CRT_VERSION="14.44.17.14"',
        'XWIN_CROSS_COMPILER="clang-cl"',
        "cargo-xwin cache xwin",
        'rm -f "$INSTALLER"',
    ):
        assert token in build
    assert '"$BUNDLE_DIR"/*.exe' not in build
    assert "--untracked-files=normal" in manifest
    assert "atomic_write(output, payload)" in manifest
    assert "os.replace(temporary, path)" in manifest
    assert '"../vendor-windows/BUILD-MANIFEST.sha256": "vendor/BUILD-MANIFEST.sha256"' in config
    assert '"../build/WINDOWS-TOOLCHAIN.json": "WINDOWS-TOOLCHAIN.json"' in config
    assert '"../legal": null' in config
    assert (
        '"../legal/FFMPEG-NOTICE-WINDOWS.md": "legal/FFMPEG-NOTICE.md"'
        in config
    )
    assert (
        '"../legal/FFMPEG-NOTICE.md": "legal/FFMPEG-NOTICE.md"'
        not in config
    )
    assert (
        '"../legal/dist/ffmpeg-source-windows": '
        '"legal/dist/ffmpeg-source-windows"'
    ) in config

    for token in (
        '"schema": "film-room-windows-ffmpeg-sidecars-v1"',
        '"package_target": "x86_64-pc-windows-msvc"',
        '"sidecar_target": "x86_64-w64-mingw32"',
        '"unsigned": True',
        '"native_windows_execution": "not_attempted"',
        '"build_tools"',
        "verify-windows-sidecars.py",
    ):
        assert token in ffmpeg
    assert 'for path in (vendor / "python-runtime").rglob("*")' in fetch
    assert "os.replace(temporary, target)" in fetch

    for token in (
        "pipeline bytes differ",
        "verify_python_runtime",
        "verify_ffmpeg_evidence",
        "expected_recipe",
        "authenticode_present",
        'APP_BINARY = "film-room-shell.exe"',
        'UNINSTALLER = "uninstall.exe"',
        "is not PE32+ x86-64",
        "is not the expected PE32 i386 NSIS binary",
        "NSIS_ARCHIVE_SUPPORT",
        "complete payload inventory differs",
        "legal payload inventory differs",
        "packaged release manifest bytes differ from build output",
        "packaged generated evidence differs",
        "packaged resource differs from release manifest",
        "release manifest is not bound to current clean HEAD",
        "verify_windows_toolchain_manifest",
        "verify_system_dll_imports",
        "build checkout is dirty",
    ):
        assert token in verifier
    for token in (
        '"schema": "film-room-windows-unsigned-w2-receipt-v1"',
        '"distribution_action_performed": False',
        '"external_distribution_state": "not_verified"',
        (
            '"repository_portal_exact_filename_or_sha256_reference_absent": '
            "True"
        ),
        '"native_windows_execution": False',
        '"windows_supported": False',
        '"beta_ready": False',
        '"release_ready": False',
        "--receipt-output",
        "publish_no_overwrite",
        "assert_portal_candidate_absent",
        "verify_windows_toolchain_manifest",
    ):
        assert token in receipt
    assert "state: 'preparing'" not in receipt
    assert "artifact: null" not in receipt
    assert "beta source is not in the non-distributed state" not in receipt
    assert "windows_toolchain_document" in manifest
