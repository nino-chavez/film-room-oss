#!/usr/bin/env python3
"""Fail-closed, pickle-free checkpoint bundles for bounded Trainer probes."""

from __future__ import annotations

import hashlib
import io
import json
import math
import os
import re
import ctypes
import errno
import platform
import secrets
import stat
from pathlib import Path
from typing import Any


FORMAT = "film-room-safe-trainer-checkpoint-v1"
SCHEMA_VERSION = 1
MANIFEST_NAME = "manifest.json"
TENSOR_DIRECTORY = "tensors"
MAX_MANIFEST_BYTES = 8 * 1024 * 1024
MAX_TENSOR_COUNT = 4096
MAX_TENSOR_FILE_BYTES = 256 * 1024 * 1024
MAX_TOTAL_TENSOR_BYTES = 1024 * 1024 * 1024
MAX_TREE_DEPTH = 64
MAX_TREE_ITEMS = 100_000
ARTIFACT_PATTERN = re.compile(r"^tensors/[0-9]{6}\.npy$")
STATE_CONTENT_FORMAT = "film-room-safe-state-content-v1"
RENAME_EXCL = 0x00000004
RENAME_NOREPLACE = 0x00000001


class SafeCheckpointError(ValueError):
    """The checkpoint is incomplete, corrupt, unsafe, or out of contract."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_json(value: Any) -> bytes:
    return (
        json.dumps(
            value,
            ensure_ascii=True,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        + b"\n"
    )


def _directory_open_flags() -> int:
    flags = os.O_RDONLY
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    if hasattr(os, "O_DIRECTORY"):
        flags |= os.O_DIRECTORY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    return flags


def _open_directory_chain(path: Path, label: str) -> int:
    path = Path(path)
    if any(part == ".." for part in path.parts):
        raise SafeCheckpointError(f"{label} may not contain '..'")
    start = "/" if path.is_absolute() else "."
    try:
        descriptor = os.open(start, _directory_open_flags())
    except OSError as error:
        raise SafeCheckpointError(f"{label} root is unavailable") from error
    try:
        for component in path.parts:
            if component in {"", ".", "/"}:
                continue
            try:
                next_descriptor = os.open(
                    component,
                    _directory_open_flags(),
                    dir_fd=descriptor,
                )
            except OSError as error:
                raise SafeCheckpointError(
                    f"{label} contains an unsafe directory component"
                ) from error
            os.close(descriptor)
            descriptor = next_descriptor
        if not stat.S_ISDIR(os.fstat(descriptor).st_mode):
            raise SafeCheckpointError(f"{label} must be a directory")
        return descriptor
    except Exception:
        os.close(descriptor)
        raise


def _regular_file_bytes_at(
    directory_descriptor: int,
    name: str,
    maximum: int,
    label: str,
) -> bytes:
    if "/" in name or name in {"", ".", ".."}:
        raise SafeCheckpointError(f"{label} name is invalid")
    flags = os.O_RDONLY
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        descriptor = os.open(name, flags, dir_fd=directory_descriptor)
    except FileNotFoundError as error:
        raise SafeCheckpointError(f"{label} is missing") from error
    except OSError as error:
        raise SafeCheckpointError(f"{label} is unsafe") from error
    try:
        metadata = os.fstat(descriptor)
        if not stat.S_ISREG(metadata.st_mode):
            raise SafeCheckpointError(f"{label} must be a regular file")
        if metadata.st_size > maximum:
            raise SafeCheckpointError(f"{label} exceeds its size limit")
        chunks = []
        remaining = maximum + 1
        while remaining > 0:
            chunk = os.read(descriptor, min(1024 * 1024, remaining))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        data = b"".join(chunks)
    finally:
        os.close(descriptor)
    if len(data) > maximum:
        raise SafeCheckpointError(f"{label} exceeds its size limit")
    return data


def _write_exclusive_at(
    directory_descriptor: int,
    name: str,
    data: bytes,
) -> None:
    if "/" in name or name in {"", ".", ".."}:
        raise SafeCheckpointError("checkpoint output name is invalid")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    descriptor = os.open(
        name,
        flags,
        0o600,
        dir_fd=directory_descriptor,
    )
    try:
        offset = 0
        while offset < len(data):
            offset += os.write(descriptor, data[offset:])
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _directory_entries(descriptor: int) -> list[str]:
    return sorted(os.listdir(descriptor))


def _target_absent(parent_descriptor: int, name: str) -> None:
    try:
        os.stat(name, dir_fd=parent_descriptor, follow_symlinks=False)
    except FileNotFoundError:
        return
    raise SafeCheckpointError("checkpoint target already exists")


def _make_temporary_directory(
    parent_descriptor: int,
    target_name: str,
) -> tuple[str, int]:
    for _ in range(128):
        name = f".{target_name}.tmp-{secrets.token_hex(12)}"
        try:
            os.mkdir(name, 0o700, dir_fd=parent_descriptor)
        except FileExistsError:
            continue
        try:
            descriptor = os.open(
                name,
                _directory_open_flags(),
                dir_fd=parent_descriptor,
            )
        except Exception:
            os.rmdir(name, dir_fd=parent_descriptor)
            raise
        return name, descriptor
    raise SafeCheckpointError(
        "unable to allocate checkpoint temporary directory"
    )


def _remove_temporary_directory(
    parent_descriptor: int,
    name: str,
) -> None:
    try:
        temporary_descriptor = os.open(
            name,
            _directory_open_flags(),
            dir_fd=parent_descriptor,
        )
    except FileNotFoundError:
        return
    try:
        for entry in _directory_entries(temporary_descriptor):
            if entry == TENSOR_DIRECTORY:
                tensor_descriptor = os.open(
                    entry,
                    _directory_open_flags(),
                    dir_fd=temporary_descriptor,
                )
                try:
                    for tensor_name in _directory_entries(
                        tensor_descriptor
                    ):
                        os.unlink(tensor_name, dir_fd=tensor_descriptor)
                finally:
                    os.close(tensor_descriptor)
                os.rmdir(entry, dir_fd=temporary_descriptor)
            else:
                os.unlink(entry, dir_fd=temporary_descriptor)
    finally:
        os.close(temporary_descriptor)
    os.rmdir(name, dir_fd=parent_descriptor)


def _rename_no_replace(
    parent_descriptor: int,
    source_name: str,
    target_name: str,
) -> None:
    libc = ctypes.CDLL(None, use_errno=True)
    source = os.fsencode(source_name)
    target = os.fsencode(target_name)
    system = platform.system()
    if system == "Darwin" and hasattr(libc, "renameatx_np"):
        result = libc.renameatx_np(
            parent_descriptor,
            ctypes.c_char_p(source),
            parent_descriptor,
            ctypes.c_char_p(target),
            RENAME_EXCL,
        )
    elif system == "Linux" and hasattr(libc, "renameat2"):
        result = libc.renameat2(
            parent_descriptor,
            ctypes.c_char_p(source),
            parent_descriptor,
            ctypes.c_char_p(target),
            RENAME_NOREPLACE,
        )
    else:
        raise SafeCheckpointError(
            "checkpoint publication requires no-replace rename support"
        )
    if result == 0:
        return
    error_number = ctypes.get_errno()
    if error_number in {errno.EEXIST, errno.ENOTEMPTY}:
        raise SafeCheckpointError("checkpoint target already exists")
    raise SafeCheckpointError(
        f"checkpoint publication failed: {os.strerror(error_number)}"
    )


def _key_order(value: Any) -> tuple[int, Any]:
    if isinstance(value, bool):
        raise SafeCheckpointError("boolean dictionary keys are forbidden")
    if isinstance(value, int):
        return (0, value)
    if isinstance(value, str):
        return (1, value)
    raise SafeCheckpointError(
        "checkpoint dictionary keys must be integers or strings"
    )


class _Encoder:
    def __init__(self, torch_module, numpy_module) -> None:
        self.torch = torch_module
        self.np = numpy_module
        self.artifacts: list[dict[str, Any]] = []
        self.artifact_bytes: list[tuple[str, bytes]] = []
        self.total_tensor_bytes = 0
        self.item_count = 0

    def encode(self, value: Any, depth: int = 0) -> dict[str, Any]:
        if depth > MAX_TREE_DEPTH:
            raise SafeCheckpointError("checkpoint state exceeds depth limit")
        self.item_count += 1
        if self.item_count > MAX_TREE_ITEMS:
            raise SafeCheckpointError("checkpoint state exceeds item limit")
        if value is None:
            return {"kind": "none"}
        if isinstance(value, bool):
            return {"kind": "bool", "value": value}
        if isinstance(value, int):
            return {"kind": "int", "value": value}
        if isinstance(value, float):
            if not math.isfinite(value):
                raise SafeCheckpointError(
                    "checkpoint floats must be finite"
                )
            return {"kind": "float", "value": value}
        if isinstance(value, str):
            return {"kind": "str", "value": value}
        if isinstance(value, self.torch.Tensor):
            return self._array(
                value.detach().cpu().contiguous().numpy(),
                "torch",
            )
        if isinstance(value, self.np.ndarray):
            return self._array(
                self.np.ascontiguousarray(value),
                "numpy",
            )
        if isinstance(value, tuple):
            return {
                "kind": "tuple",
                "items": [
                    self.encode(item, depth + 1) for item in value
                ],
            }
        if isinstance(value, list):
            return {
                "kind": "list",
                "items": [
                    self.encode(item, depth + 1) for item in value
                ],
            }
        if isinstance(value, dict):
            items = []
            for key in sorted(value, key=_key_order):
                items.append(
                    [
                        self.encode(key, depth + 1),
                        self.encode(value[key], depth + 1),
                    ]
                )
            return {"kind": "dict", "items": items}
        raise SafeCheckpointError(
            f"checkpoint state type is forbidden: {type(value).__name__}"
        )

    def _array(self, array, source_kind: str) -> dict[str, Any]:
        if len(self.artifacts) >= MAX_TENSOR_COUNT:
            raise SafeCheckpointError("checkpoint has too many tensors")
        if array.dtype.hasobject:
            raise SafeCheckpointError("object arrays are forbidden")
        buffer = io.BytesIO()
        self.np.save(buffer, array, allow_pickle=False)
        data = buffer.getvalue()
        if len(data) > MAX_TENSOR_FILE_BYTES:
            raise SafeCheckpointError("checkpoint tensor exceeds size limit")
        if self.total_tensor_bytes + len(data) > MAX_TOTAL_TENSOR_BYTES:
            raise SafeCheckpointError(
                "checkpoint tensors exceed total size limit"
            )
        self.total_tensor_bytes += len(data)
        relative = f"{TENSOR_DIRECTORY}/{len(self.artifacts):06d}.npy"
        record = {
            "path": relative,
            "sha256": sha256_bytes(data),
            "size": len(data),
            "dtype": str(array.dtype),
            "shape": list(array.shape),
            "source_kind": source_kind,
        }
        self.artifacts.append(record)
        self.artifact_bytes.append((relative, data))
        return {
            "kind": "array",
            "path": relative,
            "source_kind": source_kind,
        }


class _Decoder:
    def __init__(
        self,
        artifacts: dict[str, dict[str, Any]],
        artifact_data: dict[str, bytes],
        torch_module,
        numpy_module,
    ) -> None:
        self.artifacts = artifacts
        self.artifact_data = artifact_data
        self.torch = torch_module
        self.np = numpy_module
        self.used: set[str] = set()
        self.item_count = 0

    def decode(self, node: Any, depth: int = 0) -> Any:
        if depth > MAX_TREE_DEPTH:
            raise SafeCheckpointError("checkpoint state exceeds depth limit")
        self.item_count += 1
        if self.item_count > MAX_TREE_ITEMS:
            raise SafeCheckpointError("checkpoint state exceeds item limit")
        if not isinstance(node, dict) or "kind" not in node:
            raise SafeCheckpointError("checkpoint state node is invalid")
        kind = node["kind"]
        if kind == "none" and set(node) == {"kind"}:
            return None
        if kind == "bool" and set(node) == {"kind", "value"}:
            if type(node["value"]) is not bool:
                raise SafeCheckpointError("checkpoint boolean is invalid")
            return node["value"]
        if kind == "int" and set(node) == {"kind", "value"}:
            if type(node["value"]) is not int:
                raise SafeCheckpointError("checkpoint integer is invalid")
            return node["value"]
        if kind == "float" and set(node) == {"kind", "value"}:
            value = node["value"]
            if (
                not isinstance(value, (int, float))
                or isinstance(value, bool)
                or not math.isfinite(float(value))
            ):
                raise SafeCheckpointError("checkpoint float is invalid")
            return float(value)
        if kind == "str" and set(node) == {"kind", "value"}:
            if not isinstance(node["value"], str):
                raise SafeCheckpointError("checkpoint string is invalid")
            return node["value"]
        if kind in {"list", "tuple"} and set(node) == {"kind", "items"}:
            if not isinstance(node["items"], list):
                raise SafeCheckpointError("checkpoint sequence is invalid")
            values = [
                self.decode(item, depth + 1) for item in node["items"]
            ]
            return tuple(values) if kind == "tuple" else values
        if kind == "dict" and set(node) == {"kind", "items"}:
            if not isinstance(node["items"], list):
                raise SafeCheckpointError("checkpoint mapping is invalid")
            result = {}
            previous = None
            for pair in node["items"]:
                if not isinstance(pair, list) or len(pair) != 2:
                    raise SafeCheckpointError(
                        "checkpoint mapping entry is invalid"
                    )
                key = self.decode(pair[0], depth + 1)
                order = _key_order(key)
                if previous is not None and order <= previous:
                    raise SafeCheckpointError(
                        "checkpoint mapping keys are not canonical"
                    )
                previous = order
                if key in result:
                    raise SafeCheckpointError(
                        "checkpoint mapping key is duplicated"
                    )
                result[key] = self.decode(pair[1], depth + 1)
            return result
        if kind == "array" and set(node) == {
            "kind",
            "path",
            "source_kind",
        }:
            return self._array(node)
        raise SafeCheckpointError(
            f"checkpoint state node kind is invalid: {kind!r}"
        )

    def _array(self, node: dict[str, Any]) -> Any:
        relative = node["path"]
        source_kind = node["source_kind"]
        if (
            not isinstance(relative, str)
            or not ARTIFACT_PATTERN.fullmatch(relative)
            or source_kind not in {"torch", "numpy"}
            or relative in self.used
            or relative not in self.artifacts
        ):
            raise SafeCheckpointError(
                "checkpoint tensor reference is invalid"
            )
        self.used.add(relative)
        record = self.artifacts[relative]
        if source_kind != record["source_kind"]:
            raise SafeCheckpointError(
                "checkpoint tensor source kind changed"
            )
        data = self.artifact_data[relative]
        if (
            len(data) != record["size"]
            or sha256_bytes(data) != record["sha256"]
        ):
            raise SafeCheckpointError(
                f"checkpoint tensor integrity failed: {relative}"
            )
        header = io.BytesIO(data)
        try:
            version = self.np.lib.format.read_magic(header)
            if version == (1, 0):
                shape, fortran_order, dtype = (
                    self.np.lib.format.read_array_header_1_0(header)
                )
            elif version == (2, 0):
                shape, fortran_order, dtype = (
                    self.np.lib.format.read_array_header_2_0(header)
                )
            else:
                raise SafeCheckpointError(
                    f"checkpoint tensor format is unsupported: {relative}"
                )
        except SafeCheckpointError:
            raise
        except Exception as error:
            raise SafeCheckpointError(
                f"checkpoint tensor header is invalid: {relative}"
            ) from error
        element_count = math.prod(shape)
        payload_bytes = element_count * dtype.itemsize
        if (
            fortran_order
            or dtype.hasobject
            or payload_bytes > MAX_TENSOR_FILE_BYTES
            or payload_bytes != len(data) - header.tell()
            or str(dtype) != record["dtype"]
            or list(shape) != record["shape"]
        ):
            raise SafeCheckpointError(
                f"checkpoint tensor header changed: {relative}"
            )
        try:
            array = self.np.load(
                io.BytesIO(data),
                allow_pickle=False,
            )
        except Exception as error:
            raise SafeCheckpointError(
                f"checkpoint tensor is not safe NumPy data: {relative}"
            ) from error
        if (
            not isinstance(array, self.np.ndarray)
            or array.dtype.hasobject
            or str(array.dtype) != record["dtype"]
            or list(array.shape) != record["shape"]
        ):
            raise SafeCheckpointError(
                f"checkpoint tensor metadata changed: {relative}"
            )
        array = self.np.array(array, copy=True, order="C")
        if source_kind == "numpy":
            return array
        return self.torch.from_numpy(array)


def _bundle_content_sha256(
    manifest_data: bytes,
    artifact_data: list[tuple[str, bytes]],
) -> str:
    records = [(MANIFEST_NAME, manifest_data), *artifact_data]
    payload = "".join(
        f"{sha256_bytes(data)}  ./{relative}\n"
        for relative, data in sorted(
            records,
            key=lambda item: item[0].encode("utf-8"),
        )
    ).encode("utf-8")
    return sha256_bytes(payload)


def state_content_sha256(
    state: Any,
    torch_module,
    numpy_module,
) -> str:
    """Return a deterministic digest over safe state structure and bytes."""
    encoder = _Encoder(torch_module, numpy_module)
    encoded_state = encoder.encode(state)
    state_manifest = canonical_json(
        {
            "format": STATE_CONTENT_FORMAT,
            "artifacts": encoder.artifacts,
            "state": encoded_state,
        }
    )
    if len(state_manifest) > MAX_MANIFEST_BYTES:
        raise SafeCheckpointError("state digest manifest exceeds size limit")
    return _bundle_content_sha256(
        state_manifest,
        encoder.artifact_bytes,
    )


def write_bundle(
    target: Path,
    identity: dict[str, Any],
    state: Any,
    torch_module,
    numpy_module,
) -> dict[str, Any]:
    target = Path(target)
    parent = target.parent
    if target.name in {"", ".", ".."}:
        raise SafeCheckpointError("checkpoint target name is invalid")
    encoder = _Encoder(torch_module, numpy_module)
    encoded_state = encoder.encode(state)
    total_tensor_bytes = encoder.total_tensor_bytes
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "format": FORMAT,
        "identity": identity,
        "artifacts": encoder.artifacts,
        "state": encoded_state,
    }
    manifest_data = canonical_json(manifest)
    if len(manifest_data) > MAX_MANIFEST_BYTES:
        raise SafeCheckpointError("checkpoint manifest exceeds size limit")
    bundle_digest = _bundle_content_sha256(
        manifest_data,
        encoder.artifact_bytes,
    )
    parent_descriptor = _open_directory_chain(
        parent,
        "checkpoint parent",
    )
    temporary_name = None
    temporary_descriptor = None
    renamed = False
    try:
        _target_absent(parent_descriptor, target.name)
        temporary_name, temporary_descriptor = (
            _make_temporary_directory(
                parent_descriptor,
                target.name,
            )
        )
        os.mkdir(
            TENSOR_DIRECTORY,
            0o700,
            dir_fd=temporary_descriptor,
        )
        tensor_descriptor = os.open(
            TENSOR_DIRECTORY,
            _directory_open_flags(),
            dir_fd=temporary_descriptor,
        )
        try:
            for relative, data in encoder.artifact_bytes:
                prefix, tensor_name = relative.split("/", 1)
                if prefix != TENSOR_DIRECTORY:
                    raise SafeCheckpointError(
                        "checkpoint tensor output path is invalid"
                    )
                _write_exclusive_at(
                    tensor_descriptor,
                    tensor_name,
                    data,
                )
            os.fsync(tensor_descriptor)
        finally:
            os.close(tensor_descriptor)
        _write_exclusive_at(
            temporary_descriptor,
            MANIFEST_NAME,
            manifest_data,
        )
        os.fsync(temporary_descriptor)
        _rename_no_replace(
            parent_descriptor,
            temporary_name,
            target.name,
        )
        renamed = True
        os.fsync(parent_descriptor)
    finally:
        if temporary_descriptor is not None:
            os.close(temporary_descriptor)
        if temporary_name is not None and not renamed:
            _remove_temporary_directory(
                parent_descriptor,
                temporary_name,
            )
        os.close(parent_descriptor)
    return {
        "format": FORMAT,
        "manifest_sha256": sha256_bytes(manifest_data),
        "bundle_content_sha256": bundle_digest,
        "tensor_count": len(encoder.artifacts),
        "tensor_bytes": total_tensor_bytes,
        "atomic_directory_commit": True,
        "no_overwrite_publication": True,
        "pickle_used": False,
    }


def read_bundle(
    target: Path,
    expected_identity: dict[str, Any],
    expected_bundle_content_sha256: str,
    torch_module,
    numpy_module,
) -> tuple[Any, dict[str, Any]]:
    target = Path(target)
    if target.name in {"", ".", ".."}:
        raise SafeCheckpointError("checkpoint target name is invalid")
    parent_descriptor = _open_directory_chain(
        target.parent,
        "checkpoint parent",
    )
    try:
        try:
            root_descriptor = os.open(
                target.name,
                _directory_open_flags(),
                dir_fd=parent_descriptor,
            )
        except FileNotFoundError as error:
            raise SafeCheckpointError(
                "checkpoint bundle is missing"
            ) from error
        except OSError as error:
            raise SafeCheckpointError(
                "checkpoint bundle must be a regular directory"
            ) from error
        try:
            entries = _directory_entries(root_descriptor)
            if entries != [MANIFEST_NAME, TENSOR_DIRECTORY]:
                raise SafeCheckpointError(
                    "checkpoint bundle has unexpected top-level entries"
                )
            try:
                tensor_descriptor = os.open(
                    TENSOR_DIRECTORY,
                    _directory_open_flags(),
                    dir_fd=root_descriptor,
                )
            except OSError as error:
                raise SafeCheckpointError(
                    "checkpoint tensor root must be a regular directory"
                ) from error
            try:
                manifest_data = _regular_file_bytes_at(
                    root_descriptor,
                    MANIFEST_NAME,
                    MAX_MANIFEST_BYTES,
                    "checkpoint manifest",
                )
                try:
                    manifest = json.loads(manifest_data)
                except (
                    UnicodeDecodeError,
                    json.JSONDecodeError,
                ) as error:
                    raise SafeCheckpointError(
                        "checkpoint manifest is invalid JSON"
                    ) from error
                if canonical_json(manifest) != manifest_data:
                    raise SafeCheckpointError(
                        "checkpoint manifest is not canonical"
                    )
                if set(manifest) != {
                    "schema_version",
                    "format",
                    "identity",
                    "artifacts",
                    "state",
                }:
                    raise SafeCheckpointError(
                        "checkpoint manifest keys are invalid"
                    )
                if (
                    manifest["schema_version"] != SCHEMA_VERSION
                    or manifest["format"] != FORMAT
                    or manifest["identity"] != expected_identity
                    or not isinstance(manifest["artifacts"], list)
                    or len(manifest["artifacts"]) > MAX_TENSOR_COUNT
                ):
                    raise SafeCheckpointError(
                        "checkpoint manifest identity or schema changed"
                    )
                artifacts = {}
                declared_total_tensor_bytes = 0
                previous_path = None
                for record in manifest["artifacts"]:
                    if (
                        not isinstance(record, dict)
                        or set(record)
                        != {
                            "path",
                            "sha256",
                            "size",
                            "dtype",
                            "shape",
                            "source_kind",
                        }
                    ):
                        raise SafeCheckpointError(
                            "checkpoint artifact record is invalid"
                        )
                    relative = record["path"]
                    if (
                        not isinstance(relative, str)
                        or not ARTIFACT_PATTERN.fullmatch(relative)
                        or relative in artifacts
                        or (
                            previous_path is not None
                            and relative.encode("utf-8")
                            <= previous_path.encode("utf-8")
                        )
                        or not isinstance(record["sha256"], str)
                        or not re.fullmatch(
                            r"[0-9a-f]{64}",
                            record["sha256"],
                        )
                        or type(record["size"]) is not int
                        or record["size"] < 0
                        or record["size"] > MAX_TENSOR_FILE_BYTES
                        or not isinstance(record["dtype"], str)
                        or not isinstance(record["shape"], list)
                        or not all(
                            type(dimension) is int and dimension >= 0
                            for dimension in record["shape"]
                        )
                        or record["source_kind"]
                        not in {"torch", "numpy"}
                    ):
                        raise SafeCheckpointError(
                            "checkpoint artifact metadata is invalid"
                        )
                    previous_path = relative
                    declared_total_tensor_bytes += record["size"]
                    if (
                        declared_total_tensor_bytes
                        > MAX_TOTAL_TENSOR_BYTES
                    ):
                        raise SafeCheckpointError(
                            "checkpoint tensors exceed total size limit"
                        )
                    artifacts[relative] = record
                actual_tensor_entries = [
                    f"{TENSOR_DIRECTORY}/{name}"
                    for name in _directory_entries(tensor_descriptor)
                ]
                if actual_tensor_entries != sorted(artifacts):
                    raise SafeCheckpointError(
                        "checkpoint tensor entries do not match manifest"
                    )
                artifact_items = []
                artifact_payloads = {}
                running_total_tensor_bytes = 0
                for relative, record in artifacts.items():
                    _, tensor_name = relative.split("/", 1)
                    if (
                        running_total_tensor_bytes + record["size"]
                        > MAX_TOTAL_TENSOR_BYTES
                    ):
                        raise SafeCheckpointError(
                            "checkpoint tensors exceed total size limit"
                        )
                    data = _regular_file_bytes_at(
                        tensor_descriptor,
                        tensor_name,
                        record["size"],
                        f"checkpoint tensor {relative}",
                    )
                    running_total_tensor_bytes += len(data)
                    if (
                        len(data) != record["size"]
                        or sha256_bytes(data) != record["sha256"]
                    ):
                        raise SafeCheckpointError(
                            "checkpoint tensor integrity failed: "
                            f"{relative}"
                        )
                    artifact_items.append((relative, data))
                    artifact_payloads[relative] = data
                if (
                    running_total_tensor_bytes
                    != declared_total_tensor_bytes
                ):
                    raise SafeCheckpointError(
                        "checkpoint tensor sizes changed"
                    )
                bundle_digest = _bundle_content_sha256(
                    manifest_data,
                    artifact_items,
                )
                if bundle_digest != expected_bundle_content_sha256:
                    raise SafeCheckpointError(
                        "checkpoint bundle content identity changed"
                    )
                decoder = _Decoder(
                    artifacts,
                    artifact_payloads,
                    torch_module,
                    numpy_module,
                )
                state = decoder.decode(manifest["state"])
                if decoder.used != set(artifacts):
                    raise SafeCheckpointError(
                        "checkpoint contains unreferenced tensors"
                    )
            finally:
                os.close(tensor_descriptor)
        finally:
            os.close(root_descriptor)
    finally:
        os.close(parent_descriptor)
    return state, {
        "format": FORMAT,
        "manifest_sha256": sha256_bytes(manifest_data),
        "bundle_content_sha256": bundle_digest,
        "tensor_count": len(artifacts),
        "tensor_bytes": declared_total_tensor_bytes,
        "atomic_directory_commit": True,
        "no_overwrite_publication": True,
        "pickle_used": False,
    }
