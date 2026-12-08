#!/usr/bin/env python3
"""Synthetic-only mechanism tests for exact trainer source preflight."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

import vision_v2_fixture as fixture


sys.path.insert(0, str(fixture.VISION_DIR))
import verify_trainer_sources_v2 as verifier  # noqa: E402


def expect_error(callable_, message: str) -> None:
    try:
        callable_()
    except (OSError, ValueError) as error:
        assert message in str(error), str(error)
    else:
        raise AssertionError(f"expected error containing {message!r}")


def source_text(candidate_id: str, relative_path: str) -> str:
    required = {
        (
            "d-fine-n",
            "configs/dfine/include/dfine_hgnetv2.yml",
        ): "HGNetv2:\n  pretrained: True\n",
        (
            "d-fine-n",
            "src/nn/backbone/hgnetv2.py",
        ): (
            'url = "PPHGNetV2_B0_stage1.pth"\n'
            "torch.hub.load_state_dict_from_url(url)\n"
            "torch.load(path)\n"
        ),
        (
            "d-fine-n",
            "src/solver/_solver.py",
        ): "torch.load(path)\n",
        (
            "d-fine-n",
            "configs/dataset/custom_detection.yml",
        ): "num_classes: 777\nremap_mscoco_category: False\n",
        (
            "yolox-tiny",
            "yolox/exp/yolox_base.py",
        ): "self.num_classes = 80\ntensor.cuda()\n",
        (
            "yolox-tiny",
            "exps/default/yolox_tiny.py",
        ): "self.width = 0.375\n",
        (
            "yolox-tiny",
            "yolox/core/trainer.py",
        ): (
            'self.device = "cuda:{}".format(rank)\n'
            "torch.cuda.set_device(rank)\n"
            "torch.load(path)\n"
        ),
        (
            "yolox-tiny",
            "exps/example/custom/yolox_s.py",
        ): "self.num_classes = 71\n",
    }
    return required.get(
        (candidate_id, relative_path),
        f"synthetic source fixture: {candidate_id}/{relative_path}\n",
    )


def build_sources(root: Path, manifest: dict) -> dict[str, Path]:
    source_roots = {}
    for candidate in manifest["candidates"]:
        candidate_id = candidate["id"]
        source_root = root / candidate_id
        source_root.mkdir()
        for relative_path in candidate["audited_files"]:
            path = source_root / relative_path
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                source_text(candidate_id, relative_path),
                encoding="utf-8",
            )
            candidate["audited_files"][relative_path] = fixture.sha256(path)
        source_roots[candidate_id] = source_root
    return source_roots


def verify(
    source_roots: dict[str, Path],
    manifest_path: Path,
) -> dict:
    return verifier.verify_sources(
        source_roots,
        manifest_path,
        expected_manifest_sha256=fixture.sha256(manifest_path),
    )


def main() -> None:
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        manifest = json.loads(
            verifier.DEFAULT_MANIFEST.read_text(encoding="utf-8")
        )
        source_roots = build_sources(root, manifest)
        manifest_path = root / "trainer-preflight.json"
        fixture.write_json(manifest_path, manifest)

        expect_error(
            lambda: verifier.verify_sources(source_roots, manifest_path),
            "does not match expected digest",
        )

        receipt = verify(source_roots, manifest_path)
        assert receipt["candidate_count"] == 2
        assert receipt["canonical_manifest_bound"] is False
        assert (
            receipt["evidence_kind"]
            == "synthetic-trainer-source-verifier-mechanism-test"
        )
        assert receipt["dependency_installed"] is False
        assert receipt["checkpoint_code_executed"] is False
        assert receipt["trainer_configuration_emitted"] is False
        assert receipt["model_training_performed"] is False
        assert receipt["production_cutover_eligible"] is False
        assert all(
            candidate["trainer_source_imported"] is False
            and candidate["trainer_source_executed"] is False
            for candidate in receipt["candidates"]
        )

        tampered = (
            source_roots["yolox-tiny"] / "exps/default/yolox_tiny.py"
        )
        original = tampered.read_text(encoding="utf-8")
        tampered.write_text(original + "# tampered\n", encoding="utf-8")
        expect_error(
            lambda: verify(source_roots, manifest_path),
            "trainer source hash mismatch",
        )
        tampered.write_text(original, encoding="utf-8")

        symlinked = source_roots["d-fine-n"] / "requirements.txt"
        backup = source_roots["d-fine-n"] / "requirements.backup"
        symlinked.rename(backup)
        os.symlink(backup, symlinked)
        expect_error(
            lambda: verify(source_roots, manifest_path),
            "trainer source must be a regular file",
        )
        symlinked.unlink()
        backup.rename(symlinked)

        accepted = json.loads(json.dumps(manifest))
        accepted["candidates"][0]["checkpoint_accepted"] = True
        accepted_path = root / "accepted-preflight.json"
        fixture.write_json(accepted_path, accepted)
        expect_error(
            lambda: verify(source_roots, accepted_path),
            "candidate boundary is invalid",
        )

    print("Film Room Vision trainer preflight v2: PASS")


if __name__ == "__main__":
    main()
