#!/usr/bin/env python3
"""Verify the exact disposable YOLOX training dependency environment."""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import os
import platform
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
INPUT = (
    ROOT
    / "research"
    / "vision-models"
    / "environments"
    / "yolox-training.in"
)
INPUT_SHA256 = (
    "5f89b7d8b78abd5916797ecd925aae831f75fecd525017ad2f499be6a30195a6"
)
LOCK = (
    ROOT
    / "research"
    / "vision-models"
    / "environments"
    / "yolox-training.lock"
)
LOCK_SHA256 = (
    "acdce200765681441bdab17ea87d8dcd0b76d990bea417588c6de0121ed6058c"
)
EXPECTED_PYTHON = "3.12.11"
EXPECTED_SYSTEM = "Darwin"
EXPECTED_MACHINE = "arm64"


def sha256(path: Path) -> str:
    import hashlib

    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize_distribution(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def locked_distributions() -> dict[str, str]:
    if sha256(INPUT) != INPUT_SHA256 or sha256(LOCK) != LOCK_SHA256:
        raise ValueError("YOLOX training environment boundary changed")
    locked: dict[str, str] = {}
    for name, version in re.findall(
        r"^([A-Za-z0-9][A-Za-z0-9_.-]*)==([^ \\\n]+)",
        LOCK.read_text(encoding="utf-8"),
        flags=re.MULTILINE,
    ):
        normalized = normalize_distribution(name)
        if normalized in locked:
            raise ValueError("YOLOX training lock has a duplicate distribution")
        locked[normalized] = version
    if not locked:
        raise ValueError("YOLOX training lock is empty")
    return locked


def installed_distributions() -> dict[str, str]:
    installed: dict[str, str] = {}
    for distribution in importlib.metadata.distributions():
        name = distribution.metadata.get("Name")
        if not name:
            raise ValueError("YOLOX training environment has unnamed metadata")
        normalized = normalize_distribution(name)
        if normalized in installed:
            raise ValueError(
                "YOLOX training environment has duplicate distributions"
            )
        installed[normalized] = distribution.version
    return installed


def module_origin(module, label: str) -> str:
    module_path = getattr(module, "__file__", None)
    if not isinstance(module_path, str):
        raise ValueError(f"{label} module origin is unavailable")
    try:
        return (
            Path(module_path)
            .resolve(strict=True)
            .relative_to(Path(sys.prefix).resolve(strict=True))
            .as_posix()
        )
    except (FileNotFoundError, ValueError) as error:
        raise ValueError(
            f"{label} did not load from the disposable environment"
        ) from error


def verify(expected_prefix: Path) -> dict:
    if sys.prefix == sys.base_prefix:
        raise ValueError("YOLOX training verification requires a virtualenv")
    if Path(sys.prefix).resolve(strict=True) != expected_prefix.resolve(
        strict=True
    ):
        raise ValueError("YOLOX training environment prefix changed")
    if (
        platform.python_version() != EXPECTED_PYTHON
        or platform.system() != EXPECTED_SYSTEM
        or platform.machine() != EXPECTED_MACHINE
    ):
        raise ValueError("YOLOX training runtime platform changed")
    if os.environ.get("PYTORCH_ENABLE_MPS_FALLBACK") != "0":
        raise ValueError("YOLOX training MPS CPU fallback is not disabled")
    if os.environ.get("PYTHONNOUSERSITE") != "1":
        raise ValueError("YOLOX training user site is not disabled")
    locked = locked_distributions()
    installed = installed_distributions()
    if installed != locked:
        missing = sorted(set(locked) - set(installed))
        extra = sorted(set(installed) - set(locked))
        mismatched = sorted(
            name
            for name in set(locked) & set(installed)
            if locked[name] != installed[name]
        )
        raise ValueError(
            "YOLOX training environment does not match lock: "
            f"missing={missing}, extra={extra}, mismatched={mismatched}"
        )

    import cv2
    import numpy as np
    import pycocotools
    import torch
    import torchvision

    if not torch.backends.mps.is_built() or not torch.backends.mps.is_available():
        raise ValueError("YOLOX training environment requires available MPS")
    return {
        "schema_version": 1,
        "evidence_kind": (
            "disposable-yolox-training-environment-verification-"
            "not-training-readiness"
        ),
        "profile": "training",
        "python": platform.python_version(),
        "system": platform.system(),
        "machine": platform.machine(),
        "environment_input_sha256": INPUT_SHA256,
        "environment_lock_sha256": LOCK_SHA256,
        "locked_distribution_count": len(locked),
        "installed_distributions": dict(sorted(installed.items())),
        "all_locked_distribution_versions_matched": True,
        "module_origins_under_environment": {
            "cv2": module_origin(cv2, "cv2"),
            "numpy": module_origin(np, "NumPy"),
            "pycocotools": module_origin(pycocotools, "pycocotools"),
            "torch": module_origin(torch, "Torch"),
            "torchvision": module_origin(torchvision, "Torchvision"),
        },
        "mps_built": True,
        "mps_available": True,
        "mps_cpu_fallback_disabled": True,
        "python_user_site_disabled": True,
        "private_data_accessed": False,
        "training_performed": False,
        "model_quality_measured": False,
        "production_cutover_eligible": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected-prefix", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.expected_prefix), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
