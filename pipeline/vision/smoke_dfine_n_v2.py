#!/usr/bin/env python3
"""Run one exact, random-init D-FINE-N CPU forward pass on synthetic pixels.

This is a mechanism and compatibility probe. It does not load a checkpoint,
read Film Room footage, build a dataset, train, evaluate quality, or emit a
runtime model.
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
import re
import shutil
import socket
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parents[2]
SOURCE_REVISION = "7fe2f8889f0b7b817f20c315b40fc15a4fb64ae6"
SOURCE_ARCHIVE_SHA256 = (
    "4b34b579e0318fa92e36195af57058f823017d08695862db758365b965697d61"
)
SOURCE_TOP_LEVEL = f"D-FINE-{SOURCE_REVISION}"
TRAINER_MANIFEST = (
    ROOT / "research" / "vision-models" / "trainer-preflight-v2.json"
)
TRAINER_MANIFEST_SHA256 = (
    "7316f5174cdc2c30fc6f1e9545d0556d01770c65a695db5c25475ef50f92ab86"
)
SOURCE_PROVENANCE = (
    ROOT / "research" / "vision-models" / "dfine-source-provenance-v2.json"
)
SOURCE_PROVENANCE_SHA256 = (
    "8277403654c47b5feae042846ac2e33613b4c7f0fc70f9ec0d5de10fa2489fa2"
)
SOURCE_GIT_TREE_SHA1 = "bbe955d3b73f7d8e4e0875571c0040788bd0a869"
SOURCE_FILE_COUNT = 150
SOURCE_FILE_CONTENT_MAP_SHA256 = (
    "9a5bd279fb6afedddbb1f5935f0b8835cac67a538bed3ea650182c93efaf93eb"
)
ENVIRONMENT_INPUT = (
    ROOT
    / "research"
    / "vision-models"
    / "environments"
    / "dfine-synthetic-smoke.in"
)
ENVIRONMENT_INPUT_SHA256 = (
    "e082d0e9b8b1409496c870807814a7e7f943c24ca9809deff973b74de4d875bf"
)
ENVIRONMENT_LOCK = (
    ROOT
    / "research"
    / "vision-models"
    / "environments"
    / "dfine-synthetic-smoke.lock"
)
ENVIRONMENT_LOCK_SHA256 = (
    "162a7fa711090e749c5ed303da8c58024b1fb902afa191e4f3ac4402a0e0c1db"
)
EXPECTED_PYTHON = "3.12.11"
EXPECTED_SYSTEM = "Darwin"
EXPECTED_MACHINE = "arm64"
EXPECTED_TORCH = "2.7.1"
EXPECTED_TORCHVISION = "0.22.1"
SEED = 1103
INPUT_SIZE = 64
QUERY_COUNT = 10
MAX_ARCHIVE_MEMBERS = 2_000
MAX_ARCHIVE_BYTES = 25 * 1024 * 1024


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
        identity_before = (
            before.st_dev,
            before.st_ino,
            before.st_size,
            before.st_mtime_ns,
            before.st_ctime_ns,
        )
        identity_after = (
            after.st_dev,
            after.st_ino,
            after.st_size,
            after.st_mtime_ns,
            after.st_ctime_ns,
        )
        if identity_before != identity_after:
            raise ValueError(f"{label} changed while it was read")
        data = b"".join(chunks)
        if len(data) != before.st_size:
            raise ValueError(f"{label} changed while it was read")
        return data
    finally:
        os.close(descriptor)


def require_tracked_boundaries() -> dict:
    expected_files = (
        (
            ENVIRONMENT_INPUT,
            ENVIRONMENT_INPUT_SHA256,
            "D-FINE smoke environment input",
        ),
        (
            ENVIRONMENT_LOCK,
            ENVIRONMENT_LOCK_SHA256,
            "D-FINE smoke environment lock",
        ),
        (
            TRAINER_MANIFEST,
            TRAINER_MANIFEST_SHA256,
            "trainer preflight manifest",
        ),
        (
            SOURCE_PROVENANCE,
            SOURCE_PROVENANCE_SHA256,
            "D-FINE source provenance",
        ),
    )
    captured = {}
    for path, expected_sha256, label in expected_files:
        data = read_regular_file(path, label)
        if sha256_bytes(data) != expected_sha256:
            raise ValueError(f"{label} does not match its embedded digest")
        captured[path] = data
    manifest = json.loads(captured[TRAINER_MANIFEST].decode("utf-8"))
    candidates = {
        candidate["id"]: candidate for candidate in manifest["candidates"]
    }
    candidate = candidates.get("d-fine-n")
    if (
        candidate is None
        or candidate.get("source_revision") != SOURCE_REVISION
        or candidate.get("checkpoint_accepted") is not False
        or candidate.get("trainer_configuration_emitted") is not False
        or candidate.get("eligible") is not False
    ):
        raise ValueError("D-FINE preflight boundary is incompatible")
    provenance = json.loads(captured[SOURCE_PROVENANCE].decode("utf-8"))
    verification = provenance.get("verification", {})
    if (
        provenance.get("source_revision") != SOURCE_REVISION
        or provenance.get("source_git_tree_sha1") != SOURCE_GIT_TREE_SHA1
        or provenance.get("revision_archive_sha256") != SOURCE_ARCHIVE_SHA256
        or verification.get("git_archive_file_count") != SOURCE_FILE_COUNT
        or verification.get("github_archive_file_count") != SOURCE_FILE_COUNT
        or verification.get("git_archive_file_content_map_sha256")
        != SOURCE_FILE_CONTENT_MAP_SHA256
        or verification.get("github_archive_file_content_map_sha256")
        != SOURCE_FILE_CONTENT_MAP_SHA256
        or verification.get("result") != "all-paths-and-file-bytes-identical"
    ):
        raise ValueError("D-FINE source provenance boundary is incompatible")
    return candidate


def require_exact_locked_environment() -> dict[str, str]:
    if sys.prefix == sys.base_prefix:
        raise ValueError("D-FINE smoke requires an isolated virtual environment")
    lock = read_regular_file(
        ENVIRONMENT_LOCK,
        "D-FINE smoke environment lock",
    ).decode("utf-8")
    locked = {}
    for name, version in re.findall(
        r"^([A-Za-z0-9][A-Za-z0-9_.-]*)==([^ \\\\\n]+)",
        lock,
        flags=re.MULTILINE,
    ):
        normalized = re.sub(r"[-_.]+", "-", name).lower()
        if normalized in locked:
            raise ValueError("D-FINE smoke lock has a duplicate distribution")
        locked[normalized] = version
    if not locked:
        raise ValueError("D-FINE smoke lock has no distributions")

    installed = {}
    for distribution in importlib.metadata.distributions():
        name = distribution.metadata.get("Name")
        if not name:
            raise ValueError("D-FINE smoke environment has an unnamed distribution")
        normalized = re.sub(r"[-_.]+", "-", name).lower()
        if normalized in installed:
            raise ValueError(
                "D-FINE smoke environment has a duplicate distribution"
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
            "D-FINE smoke environment does not exactly match the lock: "
            f"missing={missing}, extra={extra}, mismatched={mismatched}"
        )
    return locked


def require_target_platform(
    system: str | None = None,
    machine: str | None = None,
) -> None:
    system = platform.system() if system is None else system
    machine = platform.machine() if machine is None else machine
    if system != EXPECTED_SYSTEM:
        raise ValueError(
            f"D-FINE smoke requires {EXPECTED_SYSTEM}, not {system}"
        )
    if machine != EXPECTED_MACHINE:
        raise ValueError(
            f"D-FINE smoke requires {EXPECTED_MACHINE}, not {machine}"
        )


def require_clean_harness_revision() -> str:
    revision = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if (
        len(revision) != 40
        or any(character not in "0123456789abcdef" for character in revision)
    ):
        raise ValueError("D-FINE smoke harness revision is invalid")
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
        raise ValueError("D-FINE smoke requires a clean exact harness revision")
    return revision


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
        raise ValueError(f"unsafe D-FINE archive member: {name!r}")
    return path.parts


def extract_exact_source(
    archive_path: Path,
    destination: Path,
    expected_sha256: str = SOURCE_ARCHIVE_SHA256,
) -> Path:
    archive_data = read_regular_file(archive_path, "D-FINE source archive")
    if sha256_bytes(archive_data) != expected_sha256:
        raise ValueError("D-FINE source archive digest mismatch")

    seen = set()
    total_bytes = 0
    with tarfile.open(fileobj=io.BytesIO(archive_data), mode="r:gz") as archive:
        members = archive.getmembers()
        if not members or len(members) > MAX_ARCHIVE_MEMBERS:
            raise ValueError("D-FINE source archive member count is unsafe")
        for member in members:
            parts = validate_member_name(member.name)
            normalized = "/".join(parts)
            if normalized in seen:
                raise ValueError("D-FINE source archive has duplicate paths")
            seen.add(normalized)
            if not (member.isdir() or member.isfile()):
                raise ValueError("D-FINE source archive contains a link or special file")
            if member.size < 0:
                raise ValueError("D-FINE source archive has a negative member size")
            total_bytes += member.size
            if total_bytes > MAX_ARCHIVE_BYTES:
                raise ValueError("D-FINE source archive expands beyond the safety cap")

        for member in members:
            parts = validate_member_name(member.name)
            target = destination.joinpath(*parts)
            if member.isdir():
                target.mkdir(mode=0o700, parents=True, exist_ok=True)
                continue
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            source = archive.extractfile(member)
            if source is None:
                raise ValueError("D-FINE archive file could not be read")
            with target.open("xb") as output:
                shutil.copyfileobj(source, output, length=1024 * 1024)
            target.chmod(0o600)

    source_root = destination / SOURCE_TOP_LEVEL
    if not source_root.is_dir():
        raise ValueError("D-FINE source archive has no expected root")
    return source_root


def verify_audited_source(source_root: Path, candidate: dict) -> None:
    audited_files = candidate.get("audited_files")
    if not isinstance(audited_files, dict) or not audited_files:
        raise ValueError("D-FINE audited source list is missing")
    for relative_path, expected_sha256 in audited_files.items():
        parts = PurePosixPath(relative_path).parts
        if (
            not parts
            or PurePosixPath(relative_path).is_absolute()
            or ".." in parts
        ):
            raise ValueError("D-FINE audited source path is unsafe")
        data = read_regular_file(
            source_root.joinpath(*parts),
            f"D-FINE audited source {relative_path}",
        )
        if sha256_bytes(data) != expected_sha256:
            raise ValueError(f"D-FINE audited source mismatch: {relative_path}")


def source_file_content_map(source_root: Path) -> tuple[int, str]:
    files = []
    for path in source_root.rglob("*"):
        if path.is_symlink():
            raise ValueError("D-FINE extracted source may not contain symlinks")
        if path.is_dir():
            continue
        if not path.is_file():
            raise ValueError("D-FINE extracted source contains a special file")
        relative_path = path.relative_to(source_root).as_posix()
        files.append((relative_path, path))
    files.sort(key=lambda item: item[0].encode("utf-8"))
    content_map = b"".join(
        (
            f"{sha256_bytes(read_regular_file(path, f'D-FINE source {relative_path}'))}"
            f"  ./{relative_path}\n"
        ).encode("utf-8")
        for relative_path, path in files
    )
    return len(files), sha256_bytes(content_map)


def verify_full_source_tree(source_root: Path) -> None:
    file_count, content_map_sha256 = source_file_content_map(source_root)
    if file_count != SOURCE_FILE_COUNT:
        raise ValueError("D-FINE source file count does not match exact git tree")
    if content_map_sha256 != SOURCE_FILE_CONTENT_MAP_SHA256:
        raise ValueError("D-FINE source content map does not match exact git tree")


class RuntimeGuards:
    def __init__(
        self,
        torch_module,
        *,
        pickle_module=pickle,
        safetensors_module=None,
        safetensors_torch_module=None,
    ) -> None:
        self.torch = torch_module
        self.pickle = pickle_module
        self.safetensors = safetensors_module
        self.safetensors_torch = safetensors_torch_module
        self.network_attempts = []
        self.checkpoint_load_attempts = []

    def block_network(self, *args, **kwargs):
        self.network_attempts.append("blocked")
        raise RuntimeError("network access is forbidden in D-FINE synthetic smoke")

    def block_checkpoint(self, *args, **kwargs):
        self.checkpoint_load_attempts.append("blocked")
        raise RuntimeError("checkpoint loading is forbidden in D-FINE synthetic smoke")

    def audit(self, event: str, args) -> None:
        if event == "socket.connect":
            self.block_network()

    def install_network_guards(self) -> None:
        sys.addaudithook(self.audit)
        socket.socket.connect = self.block_network
        socket.socket.connect_ex = self.block_network
        socket.create_connection = self.block_network
        urllib.request.urlopen = self.block_network
        self.torch.hub.load = self.block_network
        self.torch.hub.download_url_to_file = self.block_network
        self.torch.hub.load_state_dict_from_url = self.block_network

    def install_checkpoint_guards(self) -> None:
        self.torch.load = self.block_checkpoint
        self.torch.serialization.load = self.block_checkpoint
        self.torch.jit.load = self.block_checkpoint
        self.pickle.load = self.block_checkpoint
        self.pickle.loads = self.block_checkpoint
        if self.safetensors is not None:
            self.safetensors.safe_open = self.block_checkpoint
        if self.safetensors_torch is not None:
            self.safetensors_torch.load = self.block_checkpoint
            self.safetensors_torch.load_file = self.block_checkpoint

    def install(self) -> None:
        self.install_network_guards()
        self.install_checkpoint_guards()


def tensor_digest(tensor) -> str:
    return sha256_bytes(tensor.detach().cpu().contiguous().numpy().tobytes())


def run_smoke(source_archive: Path) -> dict:
    require_target_platform()
    if platform.python_version() != EXPECTED_PYTHON:
        raise ValueError(
            f"D-FINE smoke requires Python {EXPECTED_PYTHON}, "
            f"not {platform.python_version()}"
        )
    candidate = require_tracked_boundaries()
    locked_environment = require_exact_locked_environment()
    harness_revision = require_clean_harness_revision()

    os.environ["HF_DATASETS_OFFLINE"] = "1"
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"

    import torch
    import torchvision
    import safetensors
    import safetensors.torch as safetensors_torch

    if torch.__version__ != EXPECTED_TORCH:
        raise ValueError("D-FINE smoke torch version does not match the lock")
    if torchvision.__version__ != EXPECTED_TORCHVISION:
        raise ValueError("D-FINE smoke torchvision version does not match the lock")

    guards = RuntimeGuards(
        torch,
        safetensors_module=safetensors,
        safetensors_torch_module=safetensors_torch,
    )
    guards.install()
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="film-room-dfine-source-") as temporary:
        source_root = extract_exact_source(source_archive, Path(temporary))
        verify_full_source_tree(source_root)
        verify_audited_source(source_root, candidate)

        sys.path.insert(0, str(source_root))
        try:
            with contextlib.redirect_stdout(sys.stderr):
                import src  # noqa: F401
                from src.core import YAMLConfig

                torch.set_num_threads(1)
                torch.manual_seed(SEED)
                config = YAMLConfig(
                    str(
                        source_root
                        / "configs"
                        / "dfine"
                        / "custom"
                        / "dfine_hgnetv2_n_custom.yml"
                    ),
                    num_classes=2,
                    eval_spatial_size=[INPUT_SIZE, INPUT_SIZE],
                    device="cpu",
                    use_amp=False,
                    use_ema=False,
                    HGNetv2={"pretrained": False},
                    DFINETransformer={
                        "num_queries": QUERY_COUNT,
                        "num_denoising": 0,
                    },
                    DFINEPostProcessor={"num_top_queries": QUERY_COUNT},
                )
                model = config.model.to("cpu").eval()
                postprocessor = config.postprocessor.to("cpu").eval()
                pixels = torch.rand(
                    (1, 3, INPUT_SIZE, INPUT_SIZE),
                    dtype=torch.float32,
                    device="cpu",
                )
                with torch.inference_mode():
                    output = model(pixels)
                    detections = postprocessor(
                        output,
                        torch.tensor(
                            [[INPUT_SIZE, INPUT_SIZE]],
                            dtype=torch.float32,
                            device="cpu",
                        ),
                    )
        finally:
            sys.path.remove(str(source_root))

    logits = output["pred_logits"]
    boxes = output["pred_boxes"]
    if list(logits.shape) != [1, QUERY_COUNT, 2]:
        raise ValueError("D-FINE synthetic logits have an unexpected shape")
    if list(boxes.shape) != [1, QUERY_COUNT, 4]:
        raise ValueError("D-FINE synthetic boxes have an unexpected shape")
    if not torch.isfinite(logits).all() or not torch.isfinite(boxes).all():
        raise ValueError("D-FINE synthetic output contains a non-finite value")
    if len(detections) != 1:
        raise ValueError("D-FINE postprocessor returned an unexpected batch")
    detection = detections[0]
    if (
        list(detection["labels"].shape) != [QUERY_COUNT]
        or list(detection["scores"].shape) != [QUERY_COUNT]
        or list(detection["boxes"].shape) != [QUERY_COUNT, 4]
    ):
        raise ValueError("D-FINE postprocessor returned unexpected shapes")
    if guards.network_attempts or guards.checkpoint_load_attempts:
        raise ValueError("D-FINE smoke attempted a forbidden external operation")

    return {
        "schema_version": 1,
        "evidence_kind": (
            "synthetic-random-init-d-fine-n-cpu-forward-compatibility-"
            "not-model-quality"
        ),
        "recorded_at": "2026-07-25",
        "product_revision": (
            "c264a83ca6c3516d55c1711e5ef0cd175f9c4919"
        ),
        "harness_revision": harness_revision,
        "candidate": "d-fine-n",
        "source_revision": SOURCE_REVISION,
        "source_git_tree_sha1": SOURCE_GIT_TREE_SHA1,
        "source_archive_sha256": SOURCE_ARCHIVE_SHA256,
        "source_file_count": SOURCE_FILE_COUNT,
        "source_file_content_map_sha256": SOURCE_FILE_CONTENT_MAP_SHA256,
        "source_provenance_sha256": SOURCE_PROVENANCE_SHA256,
        "trainer_manifest_sha256": TRAINER_MANIFEST_SHA256,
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
            "locked_distribution_count": len(locked_environment),
            "all_locked_distribution_versions_matched": True,
            "mps_reported_available_but_not_used": bool(
                torch.backends.mps.is_available()
            ),
            "device_used": "cpu",
        },
        "configuration": {
            "seed": SEED,
            "input_shape": [1, 3, INPUT_SIZE, INPUT_SIZE],
            "num_classes": 2,
            "class_order": ["person", "volleyball"],
            "random_initialization": True,
            "backbone_pretrained": False,
            "checkpoint": None,
            "query_count_reduced_for_mechanism_smoke": QUERY_COUNT,
            "trainer_invoked": False,
            "training_performed": False,
        },
        "result": {
            "model_parameter_count": sum(
                parameter.numel() for parameter in model.parameters()
            ),
            "pred_logits_shape": list(logits.shape),
            "pred_boxes_shape": list(boxes.shape),
            "postprocessed_labels_shape": list(detection["labels"].shape),
            "postprocessed_scores_shape": list(detection["scores"].shape),
            "postprocessed_boxes_shape": list(detection["boxes"].shape),
            "finite_output": True,
            "pred_logits_sha256": tensor_digest(logits),
            "pred_boxes_sha256": tensor_digest(boxes),
            "elapsed_seconds_observed": round(time.monotonic() - started, 6),
        },
        "guards": {
            "network_attempt_count": len(guards.network_attempts),
            "checkpoint_load_attempt_count": len(
                guards.checkpoint_load_attempts
            ),
            "offline_environment_flags_set": True,
            "source_archive_safe_extraction_passed": True,
            "full_source_tree_hash_passed": True,
            "audited_source_hashes_passed": True,
            "guarded_checkpoint_loaders": [
                "pickle.load",
                "pickle.loads",
                "safetensors.safe_open",
                "safetensors.torch.load",
                "safetensors.torch.load_file",
                "torch.jit.load",
                "torch.load",
                "torch.serialization.load",
            ],
        },
        "real_footage_accessed": False,
        "dataset_created": False,
        "checkpoint_loaded": False,
        "model_quality_measured": False,
        "coreml_conversion_performed": False,
        "candidate_selected": False,
        "production_cutover_eligible": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-archive", type=Path, required=True)
    args = parser.parse_args()
    receipt = run_smoke(args.source_archive)
    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
