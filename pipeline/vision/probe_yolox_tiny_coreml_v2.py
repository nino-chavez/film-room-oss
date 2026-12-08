#!/usr/bin/env python3
"""Prove an exact random-init YOLOX-Tiny raw graph on Core ML.

This is a synthetic conversion mechanism probe. It does not load a checkpoint,
train, access footage, decode boxes, run NMS, select a model, emit a retained
runtime artifact, or change Film Room's product.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.metadata
import io
import json
import os
import pickle
import platform
import posixpath
import re
import shutil
import socket
import stat
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import warnings
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parents[2]
SOURCE_REVISION = "6ddff4824372906469a7fae2dc3206c7aa4bbaee"
SOURCE_GIT_TREE_SHA1 = "af8a2d5d05d6989497f1eae2b4d4290eccbcc1db"
SOURCE_ARCHIVE_SHA256 = (
    "103b59b2d679f2ab829e7f7bf348242c400efa925a4adb262cbf3dd375c4ec0c"
)
SOURCE_TOP_LEVEL = f"YOLOX-{SOURCE_REVISION}"
SOURCE_FILE_COUNT = 161
SOURCE_SYMLINK_COUNT = 9
MATERIALIZED_REGULAR_FILE_COUNT = 70
SOURCE_FILE_CONTENT_MAP_SHA256 = (
    "3692b6e72bcd24d1f2751369919d1a7b8e140d57157c0d25085c29c8f27c1931"
)
SOURCE_PROVENANCE = (
    ROOT / "research" / "vision-models" / "yolox-source-provenance-v2.json"
)
SOURCE_PROVENANCE_SHA256 = (
    "c238274add6dd1b0f9fd0853935af68f9da699be878cffcd650ad3855787941d"
)
TRAINER_MANIFEST = (
    ROOT / "research" / "vision-models" / "trainer-preflight-v2.json"
)
TRAINER_MANIFEST_SHA256 = (
    "7316f5174cdc2c30fc6f1e9545d0556d01770c65a695db5c25475ef50f92ab86"
)
ENVIRONMENT_INPUT = (
    ROOT
    / "research"
    / "vision-models"
    / "environments"
    / "yolox-coreml-probe.in"
)
ENVIRONMENT_INPUT_SHA256 = (
    "d9c2eab3baec58934314518c25d748fbe3282294f7c6fbe7342605447bbabcd4"
)
ENVIRONMENT_LOCK = (
    ROOT
    / "research"
    / "vision-models"
    / "environments"
    / "yolox-coreml-probe.lock"
)
ENVIRONMENT_LOCK_SHA256 = (
    "9820b4d1371247e578779e45e0fa56ff00b1a7877bca2a209d1d420e4e2e0e87"
)
EXPECTED_PYTHON = "3.12.11"
EXPECTED_SYSTEM = "Darwin"
EXPECTED_MACHINE = "arm64"
EXPECTED_TORCH = "2.7.0"
EXPECTED_TORCHVISION = "0.22.0"
EXPECTED_COREMLTOOLS = "9.0"
PRODUCT_REVISION = "c264a83ca6c3516d55c1711e5ef0cd175f9c4919"
MODEL_SEED = 1103
TRACE_INPUT_SEED = 7101
CHECK_INPUT_SEED = 7102
INPUT_SIZE = 416
NUM_CLASSES = 2
RAW_PREDICTION_COUNT = 3549
RAW_ATTRIBUTE_COUNT = 5 + NUM_CLASSES
PARITY_ATOL = 1e-5
PARITY_RTOL = 1e-5
REPEATED_PREDICTION_COUNT = 3
MAX_ARCHIVE_MEMBERS = 2_000
MAX_ARCHIVE_BYTES = 50 * 1024 * 1024
EXECUTION_SOURCE_PREFIXES = ("exps/", "yolox/")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_regular_file(path: Path, label: str) -> bytes:
    if path.is_symlink():
        raise ValueError(f"{label} may not be a symlink")
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode):
            raise ValueError(f"{label} must be a regular file")
        chunks = []
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            chunks.append(chunk)
        after = os.fstat(descriptor)
        before_identity = (
            before.st_dev,
            before.st_ino,
            before.st_size,
            before.st_mtime_ns,
            before.st_ctime_ns,
        )
        after_identity = (
            after.st_dev,
            after.st_ino,
            after.st_size,
            after.st_mtime_ns,
            after.st_ctime_ns,
        )
        data = b"".join(chunks)
        if before_identity != after_identity or len(data) != before.st_size:
            raise ValueError(f"{label} changed while it was read")
        return data
    finally:
        os.close(descriptor)


def require_target_platform(
    system: str | None = None,
    machine: str | None = None,
) -> None:
    system = platform.system() if system is None else system
    machine = platform.machine() if machine is None else machine
    if system != EXPECTED_SYSTEM:
        raise ValueError(
            f"YOLOX Core ML probe requires {EXPECTED_SYSTEM}, not {system}"
        )
    if machine != EXPECTED_MACHINE:
        raise ValueError(
            f"YOLOX Core ML probe requires {EXPECTED_MACHINE}, not {machine}"
        )


def require_exact_locked_environment() -> dict[str, str]:
    if sys.prefix == sys.base_prefix:
        raise ValueError(
            "YOLOX Core ML probe requires an isolated environment"
        )
    for path, expected, label in (
        (
            ENVIRONMENT_INPUT,
            ENVIRONMENT_INPUT_SHA256,
            "YOLOX Core ML environment input",
        ),
        (
            ENVIRONMENT_LOCK,
            ENVIRONMENT_LOCK_SHA256,
            "YOLOX Core ML environment lock",
        ),
    ):
        if sha256_bytes(read_regular_file(path, label)) != expected:
            raise ValueError(f"{label} does not match its embedded digest")

    lock = read_regular_file(
        ENVIRONMENT_LOCK,
        "YOLOX Core ML environment lock",
    ).decode("utf-8")
    locked = {}
    for name, version in re.findall(
        r"^([A-Za-z0-9][A-Za-z0-9_.-]*)==([^ \\\\\n]+)",
        lock,
        flags=re.MULTILINE,
    ):
        normalized = re.sub(r"[-_.]+", "-", name).lower()
        if normalized in locked:
            raise ValueError(
                "YOLOX Core ML lock has a duplicate distribution"
            )
        locked[normalized] = version
    if not locked:
        raise ValueError("YOLOX Core ML lock has no distributions")

    installed = {}
    for distribution in importlib.metadata.distributions():
        name = distribution.metadata.get("Name")
        if not name:
            raise ValueError(
                "YOLOX Core ML environment has an unnamed distribution"
            )
        normalized = re.sub(r"[-_.]+", "-", name).lower()
        if normalized in installed:
            raise ValueError(
                "YOLOX Core ML environment has a duplicate distribution"
            )
        installed[normalized] = distribution.version
    if installed != locked:
        missing = sorted(set(locked) - set(installed))
        extra = sorted(set(installed) - set(locked))
        mismatched = sorted(
            name
            for name in set(locked) & set(installed)
            if locked[name] != installed[name]
        )
        raise ValueError(
            "YOLOX Core ML environment does not exactly match the lock: "
            f"missing={missing}, extra={extra}, mismatched={mismatched}"
        )
    return locked


def require_clean_harness_revision() -> str:
    revision = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("YOLOX Core ML harness revision is invalid")
    status = subprocess.run(
        [
            "git",
            "-C",
            str(ROOT),
            "status",
            "--porcelain=v1",
            "--untracked-files=all",
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    if status:
        raise ValueError(
            "YOLOX Core ML probe requires a clean exact revision"
        )
    return revision


def require_tracked_boundaries() -> dict:
    captured = {}
    for path, expected, label in (
        (
            TRAINER_MANIFEST,
            TRAINER_MANIFEST_SHA256,
            "trainer preflight manifest",
        ),
        (
            SOURCE_PROVENANCE,
            SOURCE_PROVENANCE_SHA256,
            "YOLOX source provenance",
        ),
    ):
        data = read_regular_file(path, label)
        if sha256_bytes(data) != expected:
            raise ValueError(f"{label} does not match its embedded digest")
        captured[path] = data

    preflight = json.loads(captured[TRAINER_MANIFEST].decode("utf-8"))
    candidates = {
        candidate["id"]: candidate for candidate in preflight["candidates"]
    }
    candidate = candidates.get("yolox-tiny")
    if (
        candidate is None
        or candidate.get("source_revision") != SOURCE_REVISION
        or candidate.get("checkpoint_accepted") is not False
        or candidate.get("trainer_configuration_emitted") is not False
        or candidate.get("eligible") is not False
        or candidate.get("required_future_configuration", {}).get(
            "execution_backend_status"
        )
        != "blocked-pinned-upstream-trainer-is-cuda-only"
    ):
        raise ValueError("YOLOX trainer preflight boundary is incompatible")

    provenance = json.loads(captured[SOURCE_PROVENANCE].decode("utf-8"))
    verification = provenance.get("verification", {})
    if (
        provenance.get("source_revision") != SOURCE_REVISION
        or provenance.get("source_git_tree_sha1") != SOURCE_GIT_TREE_SHA1
        or provenance.get("revision_archive_sha256")
        != SOURCE_ARCHIVE_SHA256
        or verification.get("git_archive_file_count") != SOURCE_FILE_COUNT
        or verification.get("github_archive_file_count")
        != SOURCE_FILE_COUNT
        or verification.get("git_archive_file_content_map_sha256")
        != SOURCE_FILE_CONTENT_MAP_SHA256
        or verification.get("github_archive_file_content_map_sha256")
        != SOURCE_FILE_CONTENT_MAP_SHA256
        or verification.get("result")
        != "all-paths-and-file-bytes-identical"
    ):
        raise ValueError("YOLOX source provenance boundary is incompatible")
    return candidate


def validate_member_name(name: str) -> tuple[str, ...]:
    path = PurePosixPath(name)
    if (
        not name
        or path.is_absolute()
        or ".." in path.parts
        or any(part in ("", ".") for part in path.parts)
        or not path.parts
        or path.parts[0] != SOURCE_TOP_LEVEL
    ):
        raise ValueError(f"unsafe YOLOX archive member: {name!r}")
    return path.parts


def validate_symlink(member: tarfile.TarInfo, member_names: set[str]) -> None:
    if not member.issym():
        raise ValueError("YOLOX source archive contains a special file")
    if not member.linkname or PurePosixPath(member.linkname).is_absolute():
        raise ValueError("YOLOX source archive has an unsafe symlink")
    target = posixpath.normpath(
        posixpath.join(posixpath.dirname(member.name), member.linkname)
    )
    if not target.startswith(f"{SOURCE_TOP_LEVEL}/"):
        raise ValueError("YOLOX source archive symlink escapes its root")
    if target not in member_names:
        raise ValueError("YOLOX source archive symlink target is missing")


def extract_exact_source(
    archive_path: Path,
    destination: Path,
) -> tuple[Path, int, int]:
    archive_data = read_regular_file(archive_path, "YOLOX source archive")
    if sha256_bytes(archive_data) != SOURCE_ARCHIVE_SHA256:
        raise ValueError("YOLOX source archive digest mismatch")

    seen = set()
    total_bytes = 0
    with tarfile.open(fileobj=io.BytesIO(archive_data), mode="r:gz") as archive:
        members = archive.getmembers()
        if not members or len(members) > MAX_ARCHIVE_MEMBERS:
            raise ValueError("YOLOX source archive member count is unsafe")
        member_names = {member.name for member in members}
        symlinks = []
        regular_file_records = []
        materialized_regular_file_count = 0
        for member in members:
            parts = validate_member_name(member.name)
            normalized = "/".join(parts)
            if normalized in seen:
                raise ValueError("YOLOX source archive has duplicate paths")
            seen.add(normalized)
            if member.issym():
                validate_symlink(member, member_names)
                symlinks.append(member)
                continue
            if not (member.isdir() or member.isfile()):
                raise ValueError(
                    "YOLOX source archive contains a special file"
                )
            if member.size < 0:
                raise ValueError(
                    "YOLOX source archive has a negative member size"
                )
            total_bytes += member.size
            if total_bytes > MAX_ARCHIVE_BYTES:
                raise ValueError(
                    "YOLOX source archive expands beyond the safety cap"
                )
            if member.isfile():
                source = archive.extractfile(member)
                if source is None:
                    raise ValueError("YOLOX archive file could not be read")
                data = source.read()
                if len(data) != member.size:
                    raise ValueError(
                        "YOLOX source archive member changed while read"
                    )
                relative_path = PurePosixPath(member.name).relative_to(
                    SOURCE_TOP_LEVEL
                ).as_posix()
                regular_file_records.append(
                    (relative_path, sha256_bytes(data))
                )
        if len(symlinks) != SOURCE_SYMLINK_COUNT:
            raise ValueError("YOLOX source archive symlink count changed")
        regular_file_records.sort(
            key=lambda item: item[0].encode("utf-8")
        )
        content_map = b"".join(
            f"{digest}  ./{relative_path}\n".encode("utf-8")
            for relative_path, digest in regular_file_records
        )
        if (
            len(regular_file_records) != SOURCE_FILE_COUNT
            or sha256_bytes(content_map)
            != SOURCE_FILE_CONTENT_MAP_SHA256
        ):
            raise ValueError(
                "YOLOX full archive regular-file content map changed"
            )

        for member in members:
            if member.issym():
                continue
            parts = validate_member_name(member.name)
            relative_path = PurePosixPath(member.name).relative_to(
                SOURCE_TOP_LEVEL
            ).as_posix()
            if member.isfile() and not (
                relative_path.startswith(EXECUTION_SOURCE_PREFIXES)
                or relative_path
                in {
                    "docs/train_custom_data.md",
                    "requirements.txt",
                    "setup.py",
                    "tools/train.py",
                }
            ):
                continue
            target = destination.joinpath(*parts)
            if member.isdir():
                target.mkdir(mode=0o700, parents=True, exist_ok=True)
                continue
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            source = archive.extractfile(member)
            if source is None:
                raise ValueError("YOLOX archive file could not be read")
            with target.open("xb") as output:
                shutil.copyfileobj(source, output, length=1024 * 1024)
            target.chmod(0o600)
            materialized_regular_file_count += 1

    source_root = destination / SOURCE_TOP_LEVEL
    if not source_root.is_dir():
        raise ValueError("YOLOX source archive has no expected root")
    if materialized_regular_file_count != MATERIALIZED_REGULAR_FILE_COUNT:
        raise ValueError("YOLOX materialized source scope changed")
    return source_root, len(symlinks), materialized_regular_file_count


def verify_audited_source(source_root: Path, candidate: dict) -> None:
    audited_files = candidate.get("audited_files")
    if not isinstance(audited_files, dict) or not audited_files:
        raise ValueError("YOLOX audited source list is missing")
    for relative_path, expected_sha256 in audited_files.items():
        parts = PurePosixPath(relative_path).parts
        if (
            not parts
            or PurePosixPath(relative_path).is_absolute()
            or ".." in parts
        ):
            raise ValueError("YOLOX audited source path is unsafe")
        data = read_regular_file(
            source_root.joinpath(*parts),
            f"YOLOX audited source {relative_path}",
        )
        if sha256_bytes(data) != expected_sha256:
            raise ValueError(
                f"YOLOX audited source mismatch: {relative_path}"
            )


class RuntimeGuards:
    def __init__(self, torch_module) -> None:
        self.torch = torch_module
        self.network_attempts = []
        self.checkpoint_load_attempts = []

    def block_network(self, *args, **kwargs):
        self.network_attempts.append("blocked")
        raise RuntimeError("network access is forbidden in YOLOX Core ML probe")

    def block_checkpoint(self, *args, **kwargs):
        self.checkpoint_load_attempts.append("blocked")
        raise RuntimeError(
            "checkpoint loading is forbidden in YOLOX Core ML probe"
        )

    def audit(self, event: str, args) -> None:
        if event == "socket.connect":
            self.block_network()

    def install(self) -> None:
        sys.addaudithook(self.audit)
        socket.socket.connect = self.block_network
        socket.socket.connect_ex = self.block_network
        socket.create_connection = self.block_network
        urllib.request.urlopen = self.block_network
        self.torch.hub.load = self.block_network
        self.torch.hub.download_url_to_file = self.block_network
        self.torch.hub.load_state_dict_from_url = self.block_network
        self.torch.load = self.block_checkpoint
        self.torch.serialization.load = self.block_checkpoint
        self.torch.jit.load = self.block_checkpoint
        pickle.load = self.block_checkpoint
        pickle.loads = self.block_checkpoint


def state_dict_digest(model) -> str:
    digest = hashlib.sha256()
    for name, tensor in sorted(model.state_dict().items()):
        tensor = tensor.detach().cpu().contiguous()
        metadata = json.dumps(
            {
                "name": name,
                "dtype": str(tensor.dtype),
                "shape": list(tensor.shape),
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        payload = tensor.numpy().tobytes()
        for section in (metadata, payload):
            digest.update(len(section).to_bytes(8, "big"))
            digest.update(section)
    return digest.hexdigest()


def tensor_digest(tensor) -> str:
    return sha256_bytes(
        tensor.detach().cpu().contiguous().numpy().tobytes()
    )


def warning_summary(caught) -> dict:
    return {
        "count": len(caught),
        "categories": sorted(
            {item.category.__name__ for item in caught}
        ),
        "unique_messages": sorted(
            {
                re.sub(r"\s+", " ", str(item.message)).strip()
                for item in caught
            }
        ),
    }


def normalized_manifest_semantics(manifest: dict) -> dict:
    entries = manifest.get("itemInfoEntries")
    root_identifier = manifest.get("rootModelIdentifier")
    if not isinstance(entries, dict) or root_identifier not in entries:
        raise ValueError("Core ML package manifest structure changed")
    normalized_entries = []
    for identifier, item in entries.items():
        if not isinstance(item, dict):
            raise ValueError("Core ML package manifest item changed")
        normalized_entries.append(
            {
                "author": item.get("author"),
                "description": item.get("description"),
                "name": item.get("name"),
                "path": item.get("path"),
                "root_model": identifier == root_identifier,
            }
        )
    normalized_entries.sort(
        key=lambda item: (
            item["name"],
            item["path"],
            item["root_model"],
        )
    )
    return {
        "file_format_version": manifest.get("fileFormatVersion"),
        "items": normalized_entries,
        "generated_uuid_keys_excluded_from_reproducibility_hash": True,
    }


def package_payload_receipt(package: Path, coremltools_module) -> dict:
    expected_files = [
        "Data/com.apple.CoreML/model.mlmodel",
        "Data/com.apple.CoreML/weights/weight.bin",
        "Manifest.json",
    ]
    actual_files = sorted(
        path.relative_to(package).as_posix()
        for path in package.rglob("*")
        if path.is_file()
    )
    if actual_files != expected_files:
        raise ValueError("Core ML package file layout changed")

    manifest = json.loads(
        read_regular_file(
            package / "Manifest.json",
            "Core ML package manifest",
        ).decode("utf-8")
    )
    model_path = package / expected_files[0]
    model_file_bytes = read_regular_file(
        model_path,
        "Core ML package model specification",
    )
    model_specification = coremltools_module.utils.load_spec(
        str(model_path)
    )
    deterministic_model_specification = (
        model_specification.SerializeToString(deterministic=True)
    )
    weight_path = package / expected_files[1]
    weight_bytes = read_regular_file(
        weight_path,
        "Core ML package weight payload",
    )
    stable_payload_records = [
        {
            "path": expected_files[0],
            "representation": (
                "parsed-protobuf-deterministic-serialization"
            ),
            "source_file_bytes": len(model_file_bytes),
            "normalized_bytes": len(deterministic_model_specification),
            "sha256": sha256_bytes(deterministic_model_specification),
        },
        {
            "path": expected_files[1],
            "representation": "raw-bytes",
            "bytes": len(weight_bytes),
            "sha256": sha256_bytes(weight_bytes),
        },
    ]
    digest = hashlib.sha256()
    for record in stable_payload_records:
        line = f"{record['sha256']}  ./{record['path']}\n".encode("utf-8")
        digest.update(line)
    return {
        "file_layout": actual_files,
        "stable_payload_files": stable_payload_records,
        "stable_payload_content_map_sha256": digest.hexdigest(),
        "raw_model_spec_file_hash_excluded_from_reproducibility_claim": True,
        "raw_model_spec_reason": (
            "equivalent protobuf map fields serialize in non-stable order; "
            "parsed protobufs compare equal and deterministic serialization "
            "is the stable representation"
        ),
        "manifest_semantics": normalized_manifest_semantics(manifest),
    }


def run_probe(source_archive: Path) -> dict:
    require_target_platform()
    if platform.python_version() != EXPECTED_PYTHON:
        raise ValueError(
            f"YOLOX Core ML probe requires Python {EXPECTED_PYTHON}, "
            f"not {platform.python_version()}"
        )
    locked_environment = require_exact_locked_environment()
    harness_revision = require_clean_harness_revision()
    candidate = require_tracked_boundaries()

    os.environ["HF_DATASETS_OFFLINE"] = "1"
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        import coremltools as ct
    import numpy as np
    import torch
    import torchvision

    if torch.__version__ != EXPECTED_TORCH:
        raise ValueError("YOLOX Core ML torch version changed")
    if torchvision.__version__ != EXPECTED_TORCHVISION:
        raise ValueError("YOLOX Core ML torchvision version changed")
    if ct.__version__ != EXPECTED_COREMLTOOLS:
        raise ValueError("YOLOX Core ML coremltools version changed")

    guards = RuntimeGuards(torch)
    guards.install()
    package_name = "yolox_tiny_random_init.mlpackage"
    with tempfile.TemporaryDirectory(
        prefix="film-room-yolox-coreml-"
    ) as temporary:
        temporary_root = Path(temporary)
        (
            source_root,
            ignored_symlink_count,
            materialized_regular_file_count,
        ) = extract_exact_source(source_archive, temporary_root)
        verify_audited_source(source_root, candidate)
        sys.path.insert(0, str(source_root))
        try:
            with contextlib.redirect_stdout(sys.stderr):
                from yolox.exp import get_exp

                torch.set_num_threads(1)
                torch.use_deterministic_algorithms(True)
                torch.manual_seed(MODEL_SEED)
                experiment = get_exp(
                    str(source_root / "exps" / "default" / "yolox_tiny.py"),
                    None,
                )
                experiment.num_classes = NUM_CLASSES
                model = experiment.get_model().to("cpu").eval()
                model.head.decode_in_inference = False
                trace_input = torch.rand(
                    (1, 3, INPUT_SIZE, INPUT_SIZE),
                    generator=torch.Generator(device="cpu").manual_seed(
                        TRACE_INPUT_SEED
                    ),
                    dtype=torch.float32,
                    device="cpu",
                )
                check_input = torch.rand(
                    (1, 3, INPUT_SIZE, INPUT_SIZE),
                    generator=torch.Generator(device="cpu").manual_seed(
                        CHECK_INPUT_SEED
                    ),
                    dtype=torch.float32,
                    device="cpu",
                )
                with warnings.catch_warnings(record=True) as trace_warnings:
                    warnings.simplefilter("always")
                    traced = torch.jit.trace(
                        model,
                        (trace_input,),
                        strict=True,
                        check_trace=True,
                        check_inputs=[(check_input,)],
                        check_tolerance=PARITY_ATOL,
                    )
                with torch.inference_mode():
                    eager_output = model(check_input)
                    trace_output = traced(check_input)

                converted = ct.convert(
                    traced,
                    source="pytorch",
                    convert_to="mlprogram",
                    minimum_deployment_target=ct.target.macOS12,
                    inputs=[
                        ct.TensorType(
                            name="pixels",
                            shape=(1, 3, INPUT_SIZE, INPUT_SIZE),
                            dtype=np.float32,
                        )
                    ],
                    outputs=[
                        ct.TensorType(
                            name="raw_predictions",
                            dtype=np.float32,
                        )
                    ],
                    compute_precision=ct.precision.FLOAT32,
                    compute_units=ct.ComputeUnit.CPU_ONLY,
                )
                package_path = temporary_root / package_name
                converted.save(str(package_path))
                package_receipt = package_payload_receipt(package_path, ct)
                reloaded = ct.models.MLModel(
                    str(package_path),
                    compute_units=ct.ComputeUnit.CPU_ONLY,
                )
                numpy_input = (
                    check_input.detach().cpu().contiguous().numpy()
                )
                predictions = [
                    reloaded.predict({"pixels": numpy_input})[
                        "raw_predictions"
                    ]
                    for _ in range(REPEATED_PREDICTION_COUNT)
                ]
        finally:
            sys.path.remove(str(source_root))
        artifact_existed_during_probe = package_path.is_dir()

    artifact_disposed_after_probe = not (
        Path(temporary) / package_name
    ).exists()
    expected_shape = [
        1,
        RAW_PREDICTION_COUNT,
        RAW_ATTRIBUTE_COUNT,
    ]
    for name, output in (
        ("eager", eager_output),
        ("TorchScript", trace_output),
    ):
        if list(output.shape) != expected_shape:
            raise ValueError(f"YOLOX {name} raw output shape changed")
        if output.dtype != torch.float32 or not torch.isfinite(output).all():
            raise ValueError(f"YOLOX {name} raw output type changed")
    if not torch.equal(eager_output, trace_output):
        raise ValueError("YOLOX TorchScript changed raw output bytes")
    if warning_summary(trace_warnings)["count"] != 0:
        raise ValueError("YOLOX TorchScript emitted a new warning")

    if len(predictions) != REPEATED_PREDICTION_COUNT:
        raise ValueError("YOLOX Core ML prediction count changed")
    first_prediction = predictions[0]
    if (
        list(first_prediction.shape) != expected_shape
        or first_prediction.dtype != np.float32
        or not np.isfinite(first_prediction).all()
    ):
        raise ValueError("YOLOX Core ML raw output contract changed")
    prediction_hashes = [
        sha256_bytes(np.ascontiguousarray(output).tobytes())
        for output in predictions
    ]
    if len(set(prediction_hashes)) != 1:
        raise ValueError("YOLOX repeated Core ML predictions changed bytes")
    eager_numpy = eager_output.detach().cpu().contiguous().numpy()
    absolute_error = np.abs(eager_numpy - first_prediction)
    max_abs = float(absolute_error.max())
    mean_abs = float(absolute_error.mean())
    if (
        not np.allclose(
            eager_numpy,
            first_prediction,
            atol=PARITY_ATOL,
            rtol=PARITY_RTOL,
        )
        or max_abs > PARITY_ATOL
    ):
        raise ValueError("YOLOX Core ML parity tolerance failed")
    if guards.network_attempts or guards.checkpoint_load_attempts:
        raise ValueError(
            "YOLOX Core ML probe attempted a forbidden external operation"
        )
    if not artifact_existed_during_probe or not artifact_disposed_after_probe:
        raise ValueError("YOLOX disposable Core ML artifact boundary failed")

    return {
        "schema_version": 1,
        "evidence_kind": (
            "synthetic-random-init-yolox-tiny-raw-graph-coreml-"
            "feasibility-not-model-quality"
        ),
        "recorded_at": "2026-07-25",
        "product_revision": PRODUCT_REVISION,
        "harness_revision": harness_revision,
        "candidate": "yolox-tiny",
        "source_revision": SOURCE_REVISION,
        "source_git_tree_sha1": SOURCE_GIT_TREE_SHA1,
        "source_archive_sha256": SOURCE_ARCHIVE_SHA256,
        "source_file_count": SOURCE_FILE_COUNT,
        "source_symlink_count_validated_and_not_materialized": (
            ignored_symlink_count
        ),
        "source_file_content_map_sha256": (
            SOURCE_FILE_CONTENT_MAP_SHA256
        ),
        "source_provenance_sha256": SOURCE_PROVENANCE_SHA256,
        "environment_input_sha256": ENVIRONMENT_INPUT_SHA256,
        "environment_lock_sha256": ENVIRONMENT_LOCK_SHA256,
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "target_system_enforced": EXPECTED_SYSTEM,
            "target_machine_enforced": EXPECTED_MACHINE,
            "torch": torch.__version__,
            "torchvision": torchvision.__version__,
            "coremltools": ct.__version__,
            "locked_distribution_count": len(locked_environment),
            "all_locked_distribution_versions_matched": True,
            "device_used": "cpu",
        },
        "configuration": {
            "model_seed": MODEL_SEED,
            "trace_input_seed": TRACE_INPUT_SEED,
            "check_input_seed": CHECK_INPUT_SEED,
            "synthetic_input_distribution": (
                "torch.rand-uniform-[0,1)-not-production-preprocessing"
            ),
            "input_shape": [1, 3, INPUT_SIZE, INPUT_SIZE],
            "input_dtype": "float32",
            "num_classes": NUM_CLASSES,
            "class_order": ["person", "volleyball"],
            "depth": 0.33,
            "width": 0.375,
            "test_size": [INPUT_SIZE, INPUT_SIZE],
            "enable_mixup": False,
            "random_initialization": True,
            "checkpoint": None,
            "trainer_invoked": False,
            "training_performed": False,
            "upstream_source_edited": False,
            "upstream_torchscript_export_setting_applied": (
                "model.head.decode_in_inference=False"
            ),
            "raw_decoding_performed": False,
            "postprocessing_performed": False,
            "nms_performed": False,
            "output_boundary_adapter_used": False,
            "film_room_custom_model_graph_rewrite_performed": False,
        },
        "model": {
            "parameter_count": sum(
                parameter.numel() for parameter in model.parameters()
            ),
            "state_dict_sha256": state_dict_digest(model),
        },
        "inputs": {
            "trace_input_sha256": tensor_digest(trace_input),
            "check_input_sha256": tensor_digest(check_input),
            "trace_and_check_inputs_are_distinct": (
                tensor_digest(trace_input) != tensor_digest(check_input)
            ),
        },
        "torchscript": {
            "capture_path": "torch.jit.trace",
            "stable_path_per_apple": True,
            "strict": True,
            "check_trace": True,
            "independent_check_input_count": 1,
            "capture_succeeded": True,
            "warning_summary": warning_summary(trace_warnings),
            "raw_output_name": "raw_predictions",
            "raw_output_shape": list(trace_output.shape),
            "raw_output_dtype": str(trace_output.dtype),
            "eager_to_trace_exact_equal": True,
            "eager_to_trace_max_abs": float(
                (eager_output - trace_output).abs().max()
            ),
            "eager_output_sha256": tensor_digest(eager_output),
            "trace_output_sha256": tensor_digest(trace_output),
        },
        "coreml_conversion": {
            "attempted": True,
            "succeeded": True,
            "source": "pytorch",
            "captured_model_kind": "TorchScript",
            "convert_to": "mlprogram",
            "minimum_deployment_target": "macOS12",
            "input_name": "pixels",
            "input_shape": [1, 3, INPUT_SIZE, INPUT_SIZE],
            "input_dtype": "float32",
            "output_name": "raw_predictions",
            "output_shape": expected_shape,
            "output_dtype": "float32",
            "compute_precision": "FLOAT32",
            "compute_units": "CPU_ONLY",
            "package_saved": True,
            "package_reload_performed": True,
            "coreml_prediction_performed": True,
            "repeated_prediction_count": REPEATED_PREDICTION_COUNT,
            "repeated_predictions_byte_identical": True,
            "prediction_sha256": prediction_hashes[0],
            "parity": {
                "atol": PARITY_ATOL,
                "rtol": PARITY_RTOL,
                "allclose": True,
                "max_abs": max_abs,
                "mean_abs": mean_abs,
            },
            "disposable_artifact_existed_during_probe": True,
            "disposable_artifact_removed_after_probe": True,
            "retained_artifact_path": None,
            **package_receipt,
        },
        "result": {
            "tested_graph_boundary": (
                "exact-upstream-raw-undecoded-yolox-tiny-"
                "torchscript-export-graph"
            ),
            "coreml_feasibility": (
                "supported-for-tested-random-init-raw-graph-boundary"
            ),
            "torchscript_capture_succeeded": True,
            "torchscript_coreml_conversion_succeeded": True,
            "saved_package_reload_succeeded": True,
            "coreml_cpu_prediction_succeeded": True,
            "numerical_parity_passed": True,
            "retained_coreml_artifact_emitted": False,
        },
        "guards": {
            "network_attempt_count": len(guards.network_attempts),
            "checkpoint_load_attempt_count": len(
                guards.checkpoint_load_attempts
            ),
            "guarded_checkpoint_loaders": [
                "pickle.load",
                "pickle.loads",
                "torch.jit.load",
                "torch.load",
                "torch.serialization.load",
            ],
            "offline_environment_flags_set": True,
            "source_archive_safe_extraction_passed": True,
            "source_documentation_symlinks_validated_not_materialized": True,
            "full_archive_regular_file_content_map_passed": True,
            "materialized_scope": (
                "complete-yolox-and-exps-trees-plus-audited-external-files"
            ),
            "materialized_regular_file_count": (
                materialized_regular_file_count
            ),
            "audited_source_hashes_passed": True,
        },
        "real_footage_accessed": False,
        "dataset_created": False,
        "checkpoint_loaded": False,
        "model_quality_measured": False,
        "decoded_detection_parity_measured": False,
        "production_preprocessing_parity_measured": False,
        "production_preprocessing_dimensions_open": [
            "color-order",
            "letterbox-scaling",
            "padding-value",
            "value-range",
            "dtype",
            "tensor-layout",
        ],
        "performance_budget_measured": False,
        "vision_request_performed": False,
        "film_room_application_packaging_performed": False,
        "coreml_artifact_available": False,
        "candidate_selected": False,
        "production_cutover_eligible": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-archive", type=Path, required=True)
    args = parser.parse_args()
    receipt = run_probe(args.source_archive)
    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
