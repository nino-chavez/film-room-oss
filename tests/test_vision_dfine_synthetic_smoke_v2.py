#!/usr/bin/env python3
"""Boundary tests for the executable D-FINE-N synthetic smoke harness."""

from __future__ import annotations

import io
import re
import sys
import tarfile
import tempfile
from types import SimpleNamespace
from unittest import mock
from pathlib import Path

import vision_v2_fixture as fixture


sys.path.insert(0, str(fixture.VISION_DIR))
import smoke_dfine_n_v2 as smoke  # noqa: E402


def expect_error(callable_, message: str) -> None:
    try:
        callable_()
    except (OSError, ValueError) as error:
        assert message in str(error), str(error)
    else:
        raise AssertionError(f"expected error containing {message!r}")


def expect_runtime_error(callable_, message: str) -> None:
    try:
        callable_()
    except RuntimeError as error:
        assert message in str(error), str(error)
    else:
        raise AssertionError(f"expected RuntimeError containing {message!r}")


class FakeDistribution:
    def __init__(self, name: str, version: str) -> None:
        self.metadata = {"Name": name}
        self.version = version


def archive_bytes(member_name: str, *, link: bool = False) -> bytes:
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w:gz") as archive:
        root = tarfile.TarInfo(smoke.SOURCE_TOP_LEVEL)
        root.type = tarfile.DIRTYPE
        archive.addfile(root)
        member = tarfile.TarInfo(member_name)
        if link:
            member.type = tarfile.SYMTYPE
            member.linkname = "/tmp/escape"
            archive.addfile(member)
        else:
            payload = b"synthetic source fixture\n"
            member.size = len(payload)
            archive.addfile(member, io.BytesIO(payload))
    return output.getvalue()


def main() -> None:
    assert smoke.EXPECTED_PYTHON == "3.12.11"
    assert smoke.EXPECTED_SYSTEM == "Darwin"
    assert smoke.EXPECTED_MACHINE == "arm64"
    assert smoke.EXPECTED_TORCH == "2.7.1"
    assert smoke.EXPECTED_TORCHVISION == "0.22.1"
    assert smoke.SEED == 1103
    assert smoke.INPUT_SIZE == 64
    assert smoke.QUERY_COUNT == 10
    smoke.require_target_platform("Darwin", "arm64")
    expect_error(
        lambda: smoke.require_target_platform("Linux", "arm64"),
        "requires Darwin",
    )
    expect_error(
        lambda: smoke.require_target_platform("Darwin", "x86_64"),
        "requires arm64",
    )

    fake_torch = SimpleNamespace(
        load=lambda: None,
        serialization=SimpleNamespace(load=lambda: None),
        jit=SimpleNamespace(load=lambda: None),
        hub=SimpleNamespace(
            load=lambda: None,
            download_url_to_file=lambda: None,
            load_state_dict_from_url=lambda: None,
        ),
    )
    fake_pickle = SimpleNamespace(load=lambda: None, loads=lambda: None)
    fake_safetensors = SimpleNamespace(safe_open=lambda: None)
    fake_safetensors_torch = SimpleNamespace(
        load=lambda: None,
        load_file=lambda: None,
    )
    guards = smoke.RuntimeGuards(
        fake_torch,
        pickle_module=fake_pickle,
        safetensors_module=fake_safetensors,
        safetensors_torch_module=fake_safetensors_torch,
    )
    guards.install_checkpoint_guards()
    guarded_loaders = (
        fake_torch.load,
        fake_torch.serialization.load,
        fake_torch.jit.load,
        fake_pickle.load,
        fake_pickle.loads,
        fake_safetensors.safe_open,
        fake_safetensors_torch.load,
        fake_safetensors_torch.load_file,
    )
    for loader in guarded_loaders:
        expect_runtime_error(loader, "checkpoint loading is forbidden")
    assert len(guards.checkpoint_load_attempts) == len(guarded_loaders)
    guards.audit("unrelated.event", ())
    assert guards.network_attempts == []
    expect_runtime_error(
        lambda: guards.audit("socket.connect", ()),
        "network access is forbidden",
    )
    assert guards.network_attempts == ["blocked"]

    lock_text = smoke.ENVIRONMENT_LOCK.read_text(encoding="utf-8")
    locked = [
        FakeDistribution(name, version)
        for name, version in re.findall(
            r"^([A-Za-z0-9][A-Za-z0-9_.-]*)==([^ \\\\\n]+)",
            lock_text,
            flags=re.MULTILINE,
        )
    ]
    with (
        mock.patch.object(smoke.sys, "prefix", "/tmp/isolated"),
        mock.patch.object(smoke.sys, "base_prefix", "/tmp/base"),
        mock.patch.object(
            smoke.importlib.metadata,
            "distributions",
            return_value=locked,
        ),
    ):
        exact_environment = smoke.require_exact_locked_environment()
    assert len(exact_environment) == 49
    with (
        mock.patch.object(smoke.sys, "prefix", "/tmp/isolated"),
        mock.patch.object(smoke.sys, "base_prefix", "/tmp/base"),
        mock.patch.object(
            smoke.importlib.metadata,
            "distributions",
            return_value=locked[:-1],
        ),
    ):
        expect_error(
            smoke.require_exact_locked_environment,
            "does not exactly match the lock",
        )

    source = Path(smoke.__file__).read_text(encoding="utf-8")
    environment_builder = (
        fixture.ROOT / "scripts" / "vision-dfine-smoke-env.sh"
    ).read_text(encoding="utf-8")
    for boundary in (
        'HGNetv2={"pretrained": False}',
        '"num_denoising": 0',
        '"num_classes": 2',
        'device="cpu"',
        "torch.inference_mode()",
        "torch.load = self.block_checkpoint",
        "socket.socket.connect = self.block_network",
        '"trainer_invoked": False',
        '"training_performed": False',
        '"harness_revision": harness_revision',
        "require_exact_locked_environment()",
        '"all_locked_distribution_versions_matched": True',
        '"checkpoint_loaded": False',
        '"model_quality_measured": False',
        '"production_cutover_eligible": False',
    ):
        assert boundary in source, f"D-FINE smoke boundary lost: {boundary}"
    for boundary in (
        'uv 0.9.21 (Homebrew 2025-12-30)',
        "--python 3.12.11",
        "--managed-python",
        "--no-python-downloads",
        "--require-hashes",
        "--only-binary :all:",
        "Darwin",
        "arm64",
    ):
        assert boundary in environment_builder, (
            f"D-FINE environment builder lost: {boundary}"
        )

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        valid = archive_bytes(
            f"{smoke.SOURCE_TOP_LEVEL}/README.md",
        )
        valid_path = root / "valid.tar.gz"
        valid_path.write_bytes(valid)
        destination = root / "valid-output"
        destination.mkdir()
        extracted = smoke.extract_exact_source(
            valid_path,
            destination,
            expected_sha256=smoke.sha256_bytes(valid),
        )
        assert (extracted / "README.md").read_bytes() == (
            b"synthetic source fixture\n"
        )
        file_count, content_map_sha256 = smoke.source_file_content_map(extracted)
        assert file_count == 1
        fixture_payload = b"synthetic source fixture\n"
        expected_map = (
            f"{smoke.sha256_bytes(fixture_payload)}"
            "  ./README.md\n"
        ).encode("utf-8")
        assert content_map_sha256 == smoke.sha256_bytes(expected_map)

        link = archive_bytes(
            f"{smoke.SOURCE_TOP_LEVEL}/escape",
            link=True,
        )
        link_path = root / "link.tar.gz"
        link_path.write_bytes(link)
        link_output = root / "link-output"
        link_output.mkdir()
        expect_error(
            lambda: smoke.extract_exact_source(
                link_path,
                link_output,
                expected_sha256=smoke.sha256_bytes(link),
            ),
            "link or special file",
        )

        traversal = archive_bytes("../../escape")
        traversal_path = root / "traversal.tar.gz"
        traversal_path.write_bytes(traversal)
        traversal_output = root / "traversal-output"
        traversal_output.mkdir()
        expect_error(
            lambda: smoke.extract_exact_source(
                traversal_path,
                traversal_output,
                expected_sha256=smoke.sha256_bytes(traversal),
            ),
            "unsafe D-FINE archive member",
        )

        absolute = archive_bytes("/etc/escape")
        absolute_path = root / "absolute.tar.gz"
        absolute_path.write_bytes(absolute)
        absolute_output = root / "absolute-output"
        absolute_output.mkdir()
        expect_error(
            lambda: smoke.extract_exact_source(
                absolute_path,
                absolute_output,
                expected_sha256=smoke.sha256_bytes(absolute),
            ),
            "unsafe D-FINE archive member",
        )

        wrong_root = archive_bytes("evil/escape")
        wrong_root_path = root / "wrong-root.tar.gz"
        wrong_root_path.write_bytes(wrong_root)
        wrong_root_output = root / "wrong-root-output"
        wrong_root_output.mkdir()
        expect_error(
            lambda: smoke.extract_exact_source(
                wrong_root_path,
                wrong_root_output,
                expected_sha256=smoke.sha256_bytes(wrong_root),
            ),
            "unsafe D-FINE archive member",
        )

        symlink_path = root / "archive-link.tar.gz"
        symlink_path.symlink_to(valid_path)
        expect_error(
            lambda: smoke.extract_exact_source(
                symlink_path,
                root / "symlink-output",
                expected_sha256=smoke.sha256_bytes(valid),
            ),
            "may not be a symlink",
        )

        expect_error(
            lambda: smoke.extract_exact_source(
                valid_path,
                root / "wrong-digest-output",
            ),
            "source archive digest mismatch",
        )

    print("Film Room Vision D-FINE synthetic smoke boundary: PASS")


if __name__ == "__main__":
    main()
