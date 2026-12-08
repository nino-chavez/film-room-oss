#!/usr/bin/env python3
"""Boundary tests for the pickle-free safe checkpoint bundle."""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

import vision_v2_fixture as fixture


sys.path.insert(0, str(fixture.VISION_DIR))
import safe_checkpoint_v2 as safe  # noqa: E402


class FakeTensor:
    def __init__(self, array) -> None:
        self.array = np.array(array, copy=True)

    def detach(self):
        return self

    def cpu(self):
        return self

    def contiguous(self):
        return self

    def numpy(self):
        return np.array(self.array, copy=True)


class FakeTorch:
    Tensor = FakeTensor

    @staticmethod
    def from_numpy(array):
        return FakeTensor(array)


def write_fixture(root: Path, name: str = "checkpoint.safe"):
    target = root / name
    identity = {
        "source_revision": "exact-source",
        "configuration_sha256": "a" * 64,
        "device": "cpu",
    }
    state = {
        "model": {
            "weight": FakeTensor(
                np.arange(12, dtype=np.float32).reshape(3, 4)
            )
        },
        "optimizer": {
            0: {
                "momentum_buffer": FakeTensor(
                    np.arange(4, dtype=np.float32)
                )
            }
        },
        "rng": (
            3,
            np.arange(8, dtype=np.uint32),
            None,
        ),
        "progress": [4, 1, 0],
        "finite": 0.125,
        "enabled": True,
    }
    receipt = safe.write_bundle(
        target,
        identity,
        state,
        FakeTorch,
        np,
    )
    return target, identity, state, receipt


def require_rejected(callable_, label: str) -> None:
    try:
        callable_()
    except safe.SafeCheckpointError:
        return
    raise AssertionError(f"unsafe checkpoint was accepted: {label}")


def main() -> None:
    source = (
        fixture.VISION_DIR / "safe_checkpoint_v2.py"
    ).read_text(encoding="utf-8")
    for required in (
        'FORMAT = "film-room-safe-trainer-checkpoint-v1"',
        "allow_pickle=False",
        "read_array_header_1_0",
        "os.O_NOFOLLOW",
        "os.O_EXCL",
        "os.fsync",
        "renameatx_np",
        "renameat2",
        "_open_directory_chain",
        "declared_total_tensor_bytes",
        "state_content_sha256",
        '"no_overwrite_publication": True',
        "checkpoint bundle content identity changed",
        "checkpoint bundle has unexpected top-level entries",
    ):
        assert required in source, f"safe checkpoint boundary lost: {required}"
    assert "torch.load" not in source
    assert "torch.save" not in source
    assert "import pickle" not in source

    with tempfile.TemporaryDirectory(
        prefix="film-room-safe-checkpoint-test-"
    ) as temporary:
        root = Path(temporary).resolve(strict=True)
        target, identity, state, receipt = write_fixture(root)
        loaded, loaded_receipt = safe.read_bundle(
            target,
            identity,
            receipt["bundle_content_sha256"],
            FakeTorch,
            np,
        )
        assert loaded_receipt == receipt
        assert loaded["progress"] == state["progress"]
        assert loaded["rng"][0] == 3
        assert np.array_equal(loaded["rng"][1], state["rng"][1])
        assert isinstance(loaded["model"]["weight"], FakeTensor)
        assert np.array_equal(
            loaded["model"]["weight"].array,
            state["model"]["weight"].array,
        )
        assert receipt["atomic_directory_commit"] is True
        assert receipt["no_overwrite_publication"] is True
        assert receipt["pickle_used"] is False
        state_digest = safe.state_content_sha256(
            state,
            FakeTorch,
            np,
        )
        assert (
            safe.state_content_sha256(state, FakeTorch, np)
            == state_digest
        )
        changed_state = dict(state)
        changed_state["progress"] = [5, 1, 0]
        assert (
            safe.state_content_sha256(
                changed_state,
                FakeTorch,
                np,
            )
            != state_digest
        )

        require_rejected(
            lambda: safe.write_bundle(
                target,
                identity,
                state,
                FakeTorch,
                np,
            ),
            "existing target",
        )
        require_rejected(
            lambda: safe.read_bundle(
                target,
                {**identity, "device": "mps"},
                receipt["bundle_content_sha256"],
                FakeTorch,
                np,
            ),
            "identity mismatch",
        )
        require_rejected(
            lambda: safe.read_bundle(
                target,
                identity,
                "0" * 64,
                FakeTorch,
                np,
            ),
            "external digest mismatch",
        )

        extra, extra_identity, _, extra_receipt = write_fixture(
            root,
            "extra.safe",
        )
        (extra / "unexpected.txt").write_text("no\n", encoding="utf-8")
        require_rejected(
            lambda: safe.read_bundle(
                extra,
                extra_identity,
                extra_receipt["bundle_content_sha256"],
                FakeTorch,
                np,
            ),
            "unexpected entry",
        )

        corrupt, corrupt_identity, _, corrupt_receipt = write_fixture(
            root,
            "corrupt.safe",
        )
        artifact = sorted((corrupt / safe.TENSOR_DIRECTORY).iterdir())[0]
        data = bytearray(artifact.read_bytes())
        data[-1] ^= 1
        artifact.write_bytes(data)
        require_rejected(
            lambda: safe.read_bundle(
                corrupt,
                corrupt_identity,
                corrupt_receipt["bundle_content_sha256"],
                FakeTorch,
                np,
            ),
            "corrupt tensor",
        )

        link = root / "link.safe"
        link.symlink_to(target, target_is_directory=True)
        require_rejected(
            lambda: safe.read_bundle(
                link,
                identity,
                receipt["bundle_content_sha256"],
                FakeTorch,
                np,
            ),
            "symlink bundle",
        )

        real_parent = root / "real-parent"
        real_parent.mkdir()
        linked_parent = root / "linked-parent"
        linked_parent.symlink_to(
            real_parent,
            target_is_directory=True,
        )
        require_rejected(
            lambda: safe.write_bundle(
                linked_parent / "blocked.safe",
                identity,
                state,
                FakeTorch,
                np,
            ),
            "symlinked write ancestor",
        )
        assert not (real_parent / "blocked.safe").exists()
        ancestor_bundle = real_parent / "existing.safe"
        shutil.copytree(target, ancestor_bundle)
        require_rejected(
            lambda: safe.read_bundle(
                linked_parent / "existing.safe",
                identity,
                receipt["bundle_content_sha256"],
                FakeTorch,
                np,
            ),
            "symlinked read ancestor",
        )

        race_target = root / "race.safe"
        original_rename = safe._rename_no_replace

        def publish_after_destination_race(
            parent_descriptor,
            source_name,
            target_name,
        ):
            os.mkdir(
                target_name,
                0o700,
                dir_fd=parent_descriptor,
            )
            return original_rename(
                parent_descriptor,
                source_name,
                target_name,
            )

        safe._rename_no_replace = publish_after_destination_race
        try:
            require_rejected(
                lambda: safe.write_bundle(
                    race_target,
                    identity,
                    state,
                    FakeTorch,
                    np,
                ),
                "raced existing target",
            )
        finally:
            safe._rename_no_replace = original_rename
        assert race_target.is_dir()
        assert list(race_target.iterdir()) == []
        race_target.rmdir()
        assert not any(
            path.name.startswith(".race.safe.tmp-")
            for path in root.iterdir()
        )

        original_total_limit = safe.MAX_TOTAL_TENSOR_BYTES
        original_reader = safe._regular_file_bytes_at
        tensor_read_attempted = False

        def reject_tensor_read(
            directory_descriptor,
            name,
            maximum,
            label,
        ):
            nonlocal tensor_read_attempted
            if name.endswith(".npy"):
                tensor_read_attempted = True
                raise AssertionError(
                    "tensor payload read before cumulative preflight"
                )
            return original_reader(
                directory_descriptor,
                name,
                maximum,
                label,
            )

        safe.MAX_TOTAL_TENSOR_BYTES = 1
        safe._regular_file_bytes_at = reject_tensor_read
        try:
            require_rejected(
                lambda: safe.read_bundle(
                    target,
                    identity,
                    receipt["bundle_content_sha256"],
                    FakeTorch,
                    np,
                ),
                "declared cumulative tensor size",
            )
        finally:
            safe._regular_file_bytes_at = original_reader
            safe.MAX_TOTAL_TENSOR_BYTES = original_total_limit
        assert tensor_read_attempted is False

        object_target = root / "object.safe"
        require_rejected(
            lambda: safe.write_bundle(
                object_target,
                identity,
                {"unsafe": np.array([{"code": "no"}], dtype=object)},
                FakeTorch,
                np,
            ),
            "object array",
        )
        assert not object_target.exists()

        copied = root / "copy.safe"
        shutil.copytree(target, copied)
        copied_loaded, _ = safe.read_bundle(
            copied,
            identity,
            receipt["bundle_content_sha256"],
            FakeTorch,
            np,
        )
        assert copied_loaded["progress"] == [4, 1, 0]

    print("Film Room safe checkpoint v2 tests: PASS")


if __name__ == "__main__":
    main()
