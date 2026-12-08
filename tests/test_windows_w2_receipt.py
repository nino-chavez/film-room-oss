from __future__ import annotations

import ast
import fnmatch
import hashlib
import json
import re
import subprocess
from pathlib import Path, PurePosixPath
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
RECEIPT_PATH = (
    ROOT
    / "docs/provenance/receipts/windows-unsigned-w2-2026-07-29.json"
)
EVIDENCE_SOURCE = "apps/shell/scripts/windows_w2_evidence.py"
SOURCE_REVISION = "ff79e4b7d9f9c6fefe516ad2a30fe79e8c6c1fca"
SOURCE_TREE = "ef6c370cde69530ce75324a7a615fff3567aeac8"
INSTALLER_SHA256 = (
    "82bf84f2015903b6abb8723086e0e6ea0a2d8bf903161aaf1eaf53f9c9999280"
)
RECEIPT_SHA256 = (
    "69bd5ea2e864e64f71255c14cf05f8e7b8385a6fac8e1d2d1835f1d8eecdfe6a"
)
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def git_bytes(*arguments: str) -> bytes:
    return subprocess.run(
        ["git", *arguments],
        cwd=ROOT,
        check=True,
        capture_output=True,
    ).stdout


def git_text(*arguments: str) -> str:
    return git_bytes(*arguments).decode("utf-8").strip()


def git_blob(revision: str, path: str) -> bytes:
    return git_bytes("cat-file", "blob", f"{revision}:{path}")


def read_json_without_duplicate_keys(payload: str) -> dict[str, Any]:
    def reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            assert key not in result, f"duplicate receipt key: {key}"
            result[key] = value
        return result

    def reject_nonfinite(value: str) -> None:
        raise AssertionError(f"non-finite receipt number: {value}")

    value = json.loads(
        payload,
        object_pairs_hook=reject_duplicates,
        parse_constant=reject_nonfinite,
    )
    assert isinstance(value, dict)
    return value


def historical_literal(name: str) -> Any:
    source = git_text("show", f"{SOURCE_REVISION}:{EVIDENCE_SOURCE}")
    module = ast.parse(source)
    for node in module.body:
        if not isinstance(node, ast.Assign):
            continue
        if any(
            isinstance(target, ast.Name) and target.id == name
            for target in node.targets
        ):
            return ast.literal_eval(node.value)
    raise AssertionError(f"{name} is absent from historical evidence source")


def historical_tuple(name: str) -> tuple[str, ...]:
    value = historical_literal(name)
    assert isinstance(value, tuple)
    assert all(isinstance(item, str) for item in value)
    return value


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def parse_historical_stage_profile() -> tuple[
    str,
    list[str],
    dict[str, str],
    dict[str, list[str]],
]:
    payload = git_blob(
        SOURCE_REVISION, "apps/shell/release-profile.yml"
    ).decode("utf-8")
    source: str | None = None
    section: str | None = None
    files: list[str] = []
    support_files: dict[str, str] = {}
    directories: dict[str, list[str]] = {}
    for raw in payload.splitlines():
        line = raw.rstrip()
        if not line or line.lstrip().startswith("#"):
            continue
        if not line.startswith(" "):
            section = None
            key, separator, value = line.partition(":")
            assert separator
            if key == "source":
                source = value.strip()
            elif key in {"files", "support_files", "directories"}:
                assert not value.strip()
                section = key
            continue
        item = line.strip()
        if section == "files" and item.startswith("- "):
            files.append(item[2:])
        elif section == "support_files":
            key, separator, value = item.partition(": ")
            assert separator and key not in support_files
            support_files[key] = value
        elif section == "directories":
            key, separator, value = item.partition(": ")
            assert separator and key not in directories
            patterns = json.loads(value)
            assert isinstance(patterns, list)
            assert all(
                isinstance(pattern, str)
                and "/" not in pattern
                and "**" not in pattern
                for pattern in patterns
            )
            directories[key] = patterns
    assert source == "pipeline"
    assert files and support_files and directories
    return source, files, support_files, directories


def replay_historical_pipeline() -> dict[str, str]:
    source, files, support_files, directories = (
        parse_historical_stage_profile()
    )
    source_paths = [
        item.decode("utf-8")
        for item in git_bytes(
            "ls-tree",
            "-r",
            "-z",
            "--name-only",
            SOURCE_REVISION,
            "--",
            source,
        ).split(b"\0")
        if item
    ]
    copies = [(f"{source}/{relative}", relative) for relative in files]
    for directory, patterns in directories.items():
        prefix = f"{source}/{directory}/"
        for pattern in patterns:
            matches = sorted(
                path
                for path in source_paths
                if path.startswith(prefix)
                and "/" not in path[len(prefix) :]
                and fnmatch.fnmatchcase(path[len(prefix) :], pattern)
            )
            assert matches, (directory, pattern)
            copies.extend(
                (
                    path,
                    f"{directory}/{PurePosixPath(path).name}",
                )
                for path in matches
            )
    copies.extend(support_files.items())
    assert len(copies) == len({destination for _, destination in copies})

    text_suffixes = {
        ".py",
        ".sh",
        ".html",
        ".sql",
        ".json",
        ".yml",
        ".yaml",
        ".txt",
    }

    def staged_bytes(source_path: str) -> bytes:
        payload = git_blob(SOURCE_REVISION, source_path)
        if PurePosixPath(source_path).suffix.lower() not in text_suffixes:
            return payload
        text = payload.decode("utf-8")
        output: list[str] = []
        inside = False
        starts = ends = 0
        for line in text.splitlines(keepends=True):
            if "FILMROOM_PILOT_START" in line:
                assert not inside
                inside = True
                starts += 1
                continue
            if "FILMROOM_PILOT_END" in line:
                assert inside
                inside = False
                ends += 1
                continue
            if not inside:
                output.append(line)
        assert not inside and starts == ends
        staged = "".join(output)
        if PurePosixPath(source_path).name == "app.html":
            profile_switch = "const FILMROOM_RELEASE_PROFILE = false;"
            dispatch = (
                "const result = FILMROOM_RELEASE_PROFILE ? "
                "drawReleasePublish() : drawPilotPublish();"
            )
            assert profile_switch in staged and dispatch in staged
            staged = staged.replace(
                profile_switch,
                "const FILMROOM_RELEASE_PROFILE = true;",
                1,
            )
            staged = staged.replace(
                dispatch,
                "const result = drawReleasePublish();",
                1,
            )
        return staged.encode("utf-8")

    return {
        destination: sha256(staged_bytes(source_path))
        for source_path, destination in copies
    }


def canonical_entries_sha256(entries: dict[str, str]) -> str:
    payload = "".join(
        f"{entries[path]}  {path}\n" for path in sorted(entries)
    ).encode("utf-8")
    return sha256(payload)


def test_windows_w2_receipt_is_canonical_and_pinned() -> None:
    raw = RECEIPT_PATH.read_bytes()
    receipt = read_json_without_duplicate_keys(raw.decode("utf-8"))

    assert sha256(raw) == RECEIPT_SHA256
    assert raw.decode("utf-8") == (
        json.dumps(receipt, indent=2, sort_keys=True) + "\n"
    )
    assert set(receipt) == {
        "artifact",
        "build_scope_attestation",
        "claims",
        "evidence_class",
        "generated_artifacts",
        "inputs",
        "open_gates",
        "receipt_created_at_utc",
        "schema",
        "source",
        "target",
        "toolchain",
        "verification",
    }
    assert receipt["schema"] == "film-room-windows-unsigned-w2-receipt-v1"
    assert receipt["artifact"] == "film-room-windows-unsigned-w2"
    assert (
        receipt["evidence_class"]
        == "implementation-and-structural-build-evidence"
    )
    assert receipt["receipt_created_at_utc"] == "2026-07-29T13:41:21Z"
    provenance = (ROOT / "docs/provenance/README.md").read_text(
        encoding="utf-8"
    )
    assert "receipts/windows-unsigned-w2-2026-07-29.json" in provenance
    assert RECEIPT_SHA256 in provenance

    source = receipt["source"]
    assert source == {
        "branch": "codex/film-room-vision-windows-rebaseline",
        "clean": True,
        "revision": SOURCE_REVISION,
        "tree": SOURCE_TREE,
    }
    assert git_text("rev-parse", f"{SOURCE_REVISION}^{{tree}}") == SOURCE_TREE
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", SOURCE_REVISION, "HEAD"],
        cwd=ROOT,
        check=True,
    )

    target = receipt["target"]
    assert target == {
        "architecture": "x86_64",
        "installer_format": "nsis",
        "os": "windows",
        "product_name": "Film Room",
        "product_version": "0.1.0",
        "triple": "x86_64-pc-windows-msvc",
        "unsigned": True,
    }
    tauri_config = json.loads(
        git_text(
            "show",
            f"{SOURCE_REVISION}:apps/shell/src-tauri/tauri.conf.json",
        )
    )
    assert target["product_name"] == tauri_config["productName"]
    assert target["product_version"] == tauri_config["version"]
    installer = receipt["generated_artifacts"]["installer"]
    assert installer == {
        "authenticode_certificate_table": False,
        "bytes": 243150747,
        "file_classification": (
            "PE32 executable (GUI) Intel 80386, for MS Windows, "
            "Nullsoft Installer self-extracting archive"
        ),
        "path": (
            "apps/shell/src-tauri/target/x86_64-pc-windows-msvc/"
            "release/bundle/nsis/Film Room_0.1.0_x64-setup.exe"
        ),
        "sha256": INSTALLER_SHA256,
    }


def test_windows_w2_receipt_tracked_blobs_match_historical_source() -> None:
    receipt = read_json_without_duplicate_keys(
        RECEIPT_PATH.read_text(encoding="utf-8")
    )
    tracked = receipt["inputs"]["tracked"]
    specs = historical_tuple("TRACKED_INPUT_SPECS")
    historical_paths = {
        item.decode("utf-8")
        for item in git_bytes(
            "ls-tree",
            "-r",
            "-z",
            "--name-only",
            SOURCE_REVISION,
            "--",
            *specs,
        ).split(b"\0")
        if item
    }
    assert set(tracked) == historical_paths
    assert len(tracked) == 56

    for path, expected_digest in tracked.items():
        assert SHA256_RE.fullmatch(expected_digest)
        assert sha256(git_bytes("show", f"{SOURCE_REVISION}:{path}")) == (
            expected_digest
        )

    generated = receipt["inputs"]["generated"]
    assert set(generated) == set(historical_tuple("GENERATED_RELEASE_INPUTS"))
    assert all(SHA256_RE.fullmatch(value) for value in generated.values())
    assert SHA256_RE.fullmatch(receipt["inputs"]["release_manifest_sha256"])
    assert (
        receipt["inputs"]["release_manifest_schema"]
        == "film-room-windows-release-manifest-v2"
    )

    artifacts = receipt["generated_artifacts"]
    assert generated["apps/shell/vendor-windows/BUILD-MANIFEST.sha256"] == (
        artifacts["vendor_manifest"]["sha256"]
    )
    assert generated[
        "apps/shell/vendor-windows/ffmpeg-bin/BUILD-RECEIPT.json"
    ] == artifacts["ffmpeg_receipt"]["sha256"]
    assert generated[
        (
            "apps/shell/legal/dist/ffmpeg-source-windows/"
            "SOURCE-MANIFEST.sha256"
        )
    ] == artifacts["ffmpeg_source_manifest"]["sha256"]
    assert artifacts["ffmpeg_source_manifest"]["tree_sha256"] == (
        artifacts["ffmpeg_source_manifest"]["sha256"]
    )
    assert artifacts["staged_pipeline"] == {
        "file_count": 44,
        "tree_sha256": (
            "ae2b8e0a8cb7e226681f3617be9f12cd209dce7103aaea49b64e9a98de677936"
        ),
    }
    python_runtime = artifacts["python_runtime"]
    assert python_runtime["package_versions"] == historical_literal(
        "PYTHON_PACKAGE_VERSIONS"
    )
    assert python_runtime["file_count"] == 21496
    assert python_runtime["native_pe_file_count"] == 118
    assert python_runtime["non_windows_binary_magic_files"] == 0
    assert SHA256_RE.fullmatch(python_runtime["tree_sha256"])


def test_windows_w2_release_manifest_replays_from_git_objects() -> None:
    receipt = read_json_without_duplicate_keys(
        RECEIPT_PATH.read_text(encoding="utf-8")
    )
    pipeline = replay_historical_pipeline()
    assert len(pipeline) == 44
    assert len(pipeline) == receipt["generated_artifacts"][
        "staged_pipeline"
    ]["file_count"]
    assert canonical_entries_sha256(pipeline) == receipt[
        "generated_artifacts"
    ]["staged_pipeline"]["tree_sha256"]

    pipeline_prefix = historical_literal("PIPELINE_PREFIX")
    assert isinstance(pipeline_prefix, str)
    entries = dict(receipt["inputs"]["tracked"])
    entries.update(receipt["inputs"]["generated"])
    entries.update(
        {
            f"{pipeline_prefix}/{path}": digest
            for path, digest in pipeline.items()
        }
    )
    assert len(entries) == 104
    manifest_lines = [
        f"# schema: {receipt['inputs']['release_manifest_schema']}",
        f"# source_revision: {receipt['source']['revision']}",
        f"# source_tree: {receipt['source']['tree']}",
        f"# target: {receipt['target']['triple']}",
        *(
            f"{entries[path]}  {path}"
            for path in sorted(entries)
        ),
    ]
    manifest = ("\n".join(manifest_lines) + "\n").encode("utf-8")
    assert sha256(manifest) == receipt["inputs"]["release_manifest_sha256"]


def test_windows_w2_receipt_toolchain_and_claim_boundaries_are_closed() -> None:
    raw = RECEIPT_PATH.read_text(encoding="utf-8")
    receipt = read_json_without_duplicate_keys(raw)
    toolchain = receipt["toolchain"]
    record = toolchain["record"]
    canonical_record = (
        json.dumps(record, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")

    assert toolchain["manifest_path"] == (
        "apps/shell/build/WINDOWS-TOOLCHAIN.json"
    )
    assert sha256(canonical_record) == toolchain["manifest_sha256"]
    assert toolchain["manifest_sha256"] == receipt["inputs"]["generated"][
        "apps/shell/build/WINDOWS-TOOLCHAIN.json"
    ]
    assert record["schema"] == "film-room-windows-toolchain-v1"
    assert record["source_revision"] == SOURCE_REVISION
    assert record["source_tree"] == SOURCE_TREE
    assert record["target"] == "x86_64-pc-windows-msvc"
    assert record["build_contract"] == {
        "cargo_lock": "required",
        "cargo_xwin_cache": "default macOS cache",
        "signing": "disabled",
        "tauri_cli_source": "local package-lock",
        "windows_sdk": "10.0.26100",
        "xwin_cross_compiler": "clang-cl",
        "xwin_crt": "14.44.17.14",
        "xwin_major": "17",
    }
    assert record["execution_evidence"] == {
        "native_windows": "not_attempted",
        "wine": "not_required_for_installer_build",
    }
    assert record["versions"]["cargo_xwin"] == "cargo-xwin 0.23.0"
    assert record["versions"]["tauri_cli"] == "tauri-cli 2.11.2"
    assert record["versions"]["nsis"] == "v3.12"
    for component in ("crt", "sdk"):
        evidence = record["cargo_xwin_sysroot"][component]
        assert evidence["file_count"] > 0
        assert evidence["byte_count"] > 0
        assert SHA256_RE.fullmatch(evidence["tree_sha256"])

    assert receipt["claims"] == {
        "beta_ready": False,
        "distribution_action_performed": False,
        "exact_installer_matches_macos_cross_build_contract": True,
        "external_distribution_state": "not_verified",
        "native_windows_execution": False,
        "release_ready": False,
        "repository_portal_exact_filename_or_sha256_reference_absent": True,
        "structural_verification_passed": True,
        "unsigned": True,
        "windows_supported": False,
    }
    assert receipt["build_scope_attestation"] == {
        "basis": (
            "bounded W2 commands and declared build-input contract; "
            "not a machine-wide access audit"
        ),
        "human_annotations_used_by_this_workflow": False,
        "inputs": "repository source plus generated pinned public inputs",
        "locked_test_opened_by_this_workflow": False,
        "private_footage_used_by_this_workflow": False,
        "production_analysis_mutated_by_this_workflow": False,
    }
    verification = receipt["verification"]
    assert verification["native_windows_execution"] == "not_attempted"
    assert verification["ffmpeg"]["native_windows_execution"] == "not_attempted"
    assert "imports not attempted" in verification["python_runtime"]

    open_gates = set(receipt["open_gates"])
    for required_gate in (
        "native Windows install and launch",
        "interruption, recovery, uninstall, and performance",
        "Authenticode signing and SmartScreen behavior",
        "upload, public readback, distribution, and beta compatibility",
    ):
        assert required_gate in open_gates

    folded = raw.casefold()
    for forbidden in (
        "/users/",
        "/home/",
        "\\users\\",
        "nino",
        "data/vision-",
    ):
        assert forbidden not in folded

    portal_paths = [
        item.decode("utf-8")
        for item in git_bytes(
            "ls-tree",
            "-r",
            "-z",
            "--name-only",
            SOURCE_REVISION,
            "--",
            "apps/portal/src",
            "apps/portal/public",
        ).split(b"\0")
        if item
    ]
    assert len(portal_paths) == 25
    portal_needles = (
        b"Film Room_0.1.0_x64-setup.exe",
        INSTALLER_SHA256.encode("ascii"),
    )
    for path in portal_paths:
        blob = git_bytes("show", f"{SOURCE_REVISION}:{path}")
        assert all(needle not in blob for needle in portal_needles)
