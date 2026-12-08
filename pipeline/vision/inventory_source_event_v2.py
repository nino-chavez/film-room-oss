#!/usr/bin/env python3
"""Inventory a private source event without admitting it to the dataset.

The receipt intentionally excludes absolute source paths and extracted frames.
It proves source-file identity and proposed split compatibility only. It does
not grant rights, create annotations, mutate a dataset, or authorize training.
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import math
import os
import re
import shutil
import stat
import subprocess
import unicodedata
from collections import Counter
from fractions import Fraction
from pathlib import Path, PurePosixPath
from uuid import uuid4

from annotation_server import within
from prepare_annotation_pilot import require_ignored_output


VALID_SPLITS = ("train", "validation", "test")
CALIBRATION_EVENT_COUNT = 3
EVENT_ALIAS_PATTERN = re.compile(r"^event-(train|validation|test)-[0-9]{2}$")
SOURCE_EXTENSIONS = {".mp4": "video", ".xml": "sidecar"}
ROOT = Path(__file__).resolve().parents[2]
IDENTITY_REGISTRY_PATH = (
    ROOT / "research" / "vision-dataset" / "source-identities-v2.json"
)
SUPPORTED_DATASET_IDS = {
    "film-room-owned-court-pilot-v1",
    "film-room-owned-court-pilot-v2",
}
SHA256_PATTERN = re.compile(r"^[a-f0-9]{64}$")
SOURCE_STABLE_FIELDS = (
    "st_dev",
    "st_ino",
    "st_size",
    "st_mtime_ns",
)


def sha256_fd(file_descriptor: int) -> str:
    digest = hashlib.sha256()
    os.lseek(file_descriptor, 0, os.SEEK_SET)
    while True:
        chunk = os.read(file_descriptor, 1024 * 1024)
        if not chunk:
            break
        digest.update(chunk)
    os.lseek(file_descriptor, 0, os.SEEK_SET)
    return digest.hexdigest()


def canonical_sha256(document: object) -> str:
    encoded = json.dumps(
        document,
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    return hashlib.sha256(encoded).hexdigest()


def read_stable_json(path: Path, description: str) -> tuple[dict, str]:
    lexical_path = path.expanduser().absolute()
    flags = os.O_RDONLY
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        file_descriptor = os.open(lexical_path, flags)
    except OSError as error:
        raise ValueError(f"{description} is not a readable regular file: {path}") from error
    try:
        before = os.fstat(file_descriptor)
        if not stat.S_ISREG(before.st_mode):
            raise ValueError(f"{description} must be a regular file: {path}")
        content = bytearray()
        while True:
            chunk = os.read(file_descriptor, 1024 * 1024)
            if not chunk:
                break
            content.extend(chunk)
        after = os.fstat(file_descriptor)
        if (
            before.st_dev,
            before.st_ino,
            before.st_size,
            before.st_mtime_ns,
        ) != (
            after.st_dev,
            after.st_ino,
            after.st_size,
            after.st_mtime_ns,
        ):
            raise ValueError(f"{description} changed while it was read: {path}")
    finally:
        os.close(file_descriptor)
    try:
        document = json.loads(bytes(content))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError(f"{description} is not valid UTF-8 JSON: {path}") from error
    if not isinstance(document, dict):
        raise ValueError(f"{description} must be an object: {path}")
    return document, hashlib.sha256(content).hexdigest()


def write_new_json(output: Path, document: dict, source_root: Path) -> str:
    output = output.expanduser().absolute()
    source_root = source_root.expanduser().absolute().resolve()
    parent = output.parent
    payload = (
        json.dumps(
            document,
            indent=2,
            allow_nan=False,
        )
        + "\n"
    ).encode()
    flags = os.O_RDONLY
    if hasattr(os, "O_DIRECTORY"):
        flags |= os.O_DIRECTORY
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        directory_fd = os.open(parent, flags)
    except OSError as error:
        raise ValueError(f"output parent cannot be opened safely: {parent}") from error
    temporary_name = f".{output.name}.{uuid4().hex}.tmp"
    temporary_created = False
    output_published = False
    publication_valid = False
    try:
        parent_before = os.fstat(directory_fd)
        if not stat.S_ISDIR(parent_before.st_mode):
            raise ValueError(f"output parent must be a directory: {parent}")
        if hasattr(fcntl, "F_GETPATH"):
            pinned_parent = Path(
                fcntl.fcntl(directory_fd, fcntl.F_GETPATH, bytes(1024))
                .split(b"\0", 1)[0]
                .decode()
            ).resolve()
        else:
            descriptor_path = Path(f"/proc/self/fd/{directory_fd}")
            if not descriptor_path.exists():
                raise ValueError("cannot resolve the pinned output directory")
            pinned_parent = Path(os.readlink(descriptor_path)).resolve()
        require_ignored_output(pinned_parent)
        resolved_output = pinned_parent / output.name
        if within(source_root, resolved_output) or within(
            resolved_output,
            source_root,
        ):
            raise ValueError("output must be outside the private source event")
        create_flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        if hasattr(os, "O_CLOEXEC"):
            create_flags |= os.O_CLOEXEC
        if hasattr(os, "O_NOFOLLOW"):
            create_flags |= os.O_NOFOLLOW
        temporary_fd = os.open(
            temporary_name,
            create_flags,
            0o600,
            dir_fd=directory_fd,
        )
        temporary_created = True
        try:
            view = memoryview(payload)
            while view:
                written = os.write(temporary_fd, view)
                view = view[written:]
            os.fsync(temporary_fd)
            temporary_stat = os.fstat(temporary_fd)
        finally:
            os.close(temporary_fd)
        try:
            os.link(
                temporary_name,
                output.name,
                src_dir_fd=directory_fd,
                dst_dir_fd=directory_fd,
                follow_symlinks=False,
            )
        except FileExistsError as error:
            raise ValueError(f"output already exists and will not be overwritten: {output}") from error
        output_published = True
        output_stat = os.stat(
            output.name,
            dir_fd=directory_fd,
            follow_symlinks=False,
        )
        if (
            output_stat.st_dev,
            output_stat.st_ino,
            output_stat.st_size,
        ) != (
            temporary_stat.st_dev,
            temporary_stat.st_ino,
            temporary_stat.st_size,
        ):
            raise ValueError("new output identity changed during publication")
        os.fsync(directory_fd)
        parent_after = parent.lstat()
        if (
            stat.S_ISLNK(parent_after.st_mode)
            or not stat.S_ISDIR(parent_after.st_mode)
            or (
                parent_before.st_dev,
                parent_before.st_ino,
            )
            != (
                parent_after.st_dev,
                parent_after.st_ino,
            )
        ):
            raise ValueError("output parent changed during publication")
        publication_valid = True
    finally:
        if output_published and not publication_valid:
            try:
                os.unlink(output.name, dir_fd=directory_fd)
            except FileNotFoundError:
                pass
        if temporary_created:
            try:
                os.unlink(temporary_name, dir_fd=directory_fd)
            except FileNotFoundError:
                pass
        os.close(directory_fd)
    return hashlib.sha256(payload).hexdigest()


def normalized_local_name(value: str) -> str:
    return unicodedata.normalize("NFKC", value).casefold().strip()


def validated_local_event_name(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("local event name must be a nonempty string")
    return value.strip()


def validate_event_alias(event_alias: str, split: str) -> None:
    match = EVENT_ALIAS_PATTERN.fullmatch(event_alias)
    if not match:
        raise ValueError(
            "event alias must use event-train-NN, event-validation-NN, "
            "or event-test-NN"
        )
    if split not in VALID_SPLITS:
        raise ValueError(f"unsupported split: {split}")
    if match.group(1) != split:
        raise ValueError(
            f"event alias {event_alias} does not match proposed split {split}"
        )


def source_files(source_root: Path) -> list[Path]:
    lexical_root = source_root.expanduser().absolute()
    if lexical_root.is_symlink():
        raise ValueError(f"source root may not be a symlink: {lexical_root}")
    source_root = lexical_root.resolve()
    if not source_root.is_dir():
        raise ValueError(f"source root is not a directory: {source_root}")
    for path in source_root.rglob("*"):
        if path.is_symlink():
            raise ValueError(
                "source event may not contain symlinks: "
                f"{path.relative_to(source_root)}"
            )
    files = [
        path
        for path in source_root.rglob("*")
        if path.is_file() and path.suffix.casefold() in SOURCE_EXTENSIONS
    ]
    if not any(path.suffix.casefold() == ".mp4" for path in files):
        raise ValueError("source event contains no MP4 video")
    return sorted(
        files,
        key=lambda path: path.relative_to(source_root).as_posix().casefold(),
    )


def stem_key(source_root: Path, path: Path) -> str:
    resolved_path = path.expanduser().absolute().resolve()
    return (
        resolved_path.relative_to(source_root.resolve())
        .with_suffix("")
        .as_posix()
        .casefold()
    )


def sidecar_target_key(
    source_root: Path,
    path: Path,
    video_keys: set[str],
) -> str:
    relative_stem = (
        path.expanduser()
        .absolute()
        .resolve()
        .relative_to(source_root.resolve())
        .with_suffix("")
    )
    exact_key = relative_stem.as_posix().casefold()
    name = relative_stem.name
    if not name.casefold().endswith("m01"):
        return exact_key
    sony_key = relative_stem.with_name(name[:-3]).as_posix().casefold()
    exact_exists = exact_key in video_keys
    sony_exists = sony_key in video_keys
    if exact_exists and sony_exists:
        raise ValueError(
            "Sony M01 sidecar is ambiguous between exact and camera stems: "
            f"{path.relative_to(source_root)}"
        )
    return exact_key if exact_exists else sony_key


def validate_unique_stems(source_root: Path, files: list[Path]) -> None:
    source_root = source_root.expanduser().absolute().resolve()
    for extension in SOURCE_EXTENSIONS:
        seen: dict[str, Path] = {}
        for path in files:
            if path.suffix.casefold() != extension:
                continue
            key = stem_key(source_root, path)
            if key in seen:
                raise ValueError(
                    f"case-insensitive duplicate {extension} stem: "
                    f"{seen[key].name} and {path.name}"
                )
            seen[key] = path


def probe_version(ffprobe: str) -> str:
    try:
        result = subprocess.run(
            [ffprobe, "-version"],
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
    except subprocess.TimeoutExpired as error:
        raise ValueError("ffprobe version check timed out") from error
    if result.returncode or not result.stdout.strip():
        raise ValueError("ffprobe version check failed")
    return result.stdout.splitlines()[0].strip()


def probe_video(ffprobe: str, path: Path, source_fd: int) -> dict:
    try:
        result = subprocess.run(
            [
                ffprobe,
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                (
                    "stream=codec_name,width,height,pix_fmt,color_space,"
                    "r_frame_rate:format=duration,size"
                ),
                "-of",
                "json",
                "-fd",
                str(source_fd),
                "fd:",
            ],
            capture_output=True,
            text=True,
            check=False,
            pass_fds=(source_fd,),
            timeout=30,
        )
    except subprocess.TimeoutExpired as error:
        raise ValueError(f"ffprobe timed out for {path.name}") from error
    if result.returncode:
        raise ValueError(
            f"ffprobe failed for {path.name}: {result.stderr.strip()}"
        )
    try:
        document = json.loads(result.stdout)
        stream = document["streams"][0]
        format_ = document["format"]
        duration = float(format_["duration"])
        byte_size = int(format_["size"])
        width = int(stream["width"])
        height = int(stream["height"])
        frame_rate = Fraction(str(stream["r_frame_rate"]))
    except (KeyError, IndexError, TypeError, ValueError) as error:
        raise ValueError(f"ffprobe returned incomplete video metadata: {path.name}") from error
    if (
        not math.isfinite(duration)
        or duration <= 0
        or byte_size <= 0
        or width <= 0
        or height <= 0
        or frame_rate <= 0
    ):
        raise ValueError(f"ffprobe returned invalid video metadata: {path.name}")
    return {
        "codec": str(stream.get("codec_name") or "unknown"),
        "width": width,
        "height": height,
        "pixel_format": str(stream.get("pix_fmt") or "unknown"),
        "color_space": str(stream.get("color_space") or "unknown"),
        "frame_rate": str(stream["r_frame_rate"]),
        "duration_seconds": round(duration, 6),
        "bytes": byte_size,
    }


def source_file_record(
    source_root: Path,
    path: Path,
    ffprobe: str,
) -> tuple[dict, tuple[int, int, int, int]]:
    relative_path = path.relative_to(source_root).as_posix()
    kind = SOURCE_EXTENSIONS[path.suffix.casefold()]
    flags = os.O_RDONLY
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        source_fd = os.open(path, flags)
    except OSError as error:
        raise ValueError(
            f"source member is not a no-follow regular file: {relative_path}"
        ) from error
    try:
        before = os.fstat(source_fd)
        if not stat.S_ISREG(before.st_mode):
            raise ValueError(f"source member is not a regular file: {relative_path}")
        record = {
            "relative_path": relative_path,
            "kind": kind,
            "bytes": before.st_size,
            "sha256": sha256_fd(source_fd),
        }
        if kind == "video":
            record["video"] = probe_video(ffprobe, path, source_fd)
            if record["video"]["bytes"] != record["bytes"]:
                raise ValueError(
                    f"ffprobe size changed for source video: {relative_path}"
                )
        after_fd = os.fstat(source_fd)
        after_path = path.lstat()
        if (
            stat.S_ISLNK(after_path.st_mode)
            or not stat.S_ISREG(after_path.st_mode)
            or any(
                getattr(before, field) != getattr(after_fd, field)
                or getattr(before, field) != getattr(after_path, field)
                for field in SOURCE_STABLE_FIELDS
            )
        ):
            raise ValueError(f"source file changed during inventory: {relative_path}")
        source_snapshot = tuple(
            getattr(after_path, field) for field in SOURCE_STABLE_FIELDS
        )
        return record, source_snapshot
    finally:
        os.close(source_fd)


def verify_source_file_unchanged(
    path: Path,
    relative_path: str,
    expected_snapshot: tuple[int, int, int, int],
    expected_sha256: str,
) -> None:
    flags = os.O_RDONLY
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        source_fd = os.open(path, flags)
    except OSError as error:
        raise ValueError(
            "source member cannot be reopened safely before event inventory "
            f"completed: {relative_path}"
        ) from error
    try:
        before = os.fstat(source_fd)
        if not stat.S_ISREG(before.st_mode):
            raise ValueError(
                "source member is no longer a regular file before event "
                f"inventory completed: {relative_path}"
            )
        before_snapshot = tuple(
            getattr(before, field) for field in SOURCE_STABLE_FIELDS
        )
        current_sha256 = sha256_fd(source_fd)
        after_fd = os.fstat(source_fd)
        after_path = path.lstat()
        after_fd_snapshot = tuple(
            getattr(after_fd, field) for field in SOURCE_STABLE_FIELDS
        )
        after_path_snapshot = tuple(
            getattr(after_path, field) for field in SOURCE_STABLE_FIELDS
        )
        if (
            stat.S_ISLNK(after_path.st_mode)
            or not stat.S_ISREG(after_path.st_mode)
            or before_snapshot != expected_snapshot
            or after_fd_snapshot != expected_snapshot
            or after_path_snapshot != expected_snapshot
            or current_sha256 != expected_sha256
        ):
            raise ValueError(
                "source file changed before event inventory completed: "
                f"{relative_path}"
            )
    finally:
        os.close(source_fd)


def manifest_events(document: dict) -> list[dict]:
    if document.get("schema_version") not in {1, 2}:
        raise ValueError("existing manifest schema_version must be 1 or 2")
    if document.get("dataset_id") not in SUPPORTED_DATASET_IDS:
        raise ValueError("existing manifest dataset_id is not a supported Vision pilot")
    ledgers = []
    if "events" in document:
        ledgers.append(document["events"])
    if "source_pool" in document:
        source_pool = document["source_pool"]
        if not isinstance(source_pool, dict):
            raise ValueError("existing manifest source_pool must be an object")
        if "events" in source_pool:
            ledgers.append(source_pool["events"])
    if not ledgers:
        raise ValueError("existing manifest has no event assignment ledger")
    if any(not isinstance(ledger, list) or not ledger for ledger in ledgers):
        raise ValueError("existing manifest event assignment ledger must be nonempty")

    events = []
    by_alias = {}
    by_local_name = {}
    for ledger in ledgers:
        for event in ledger:
            if not isinstance(event, dict):
                raise ValueError("each existing event assignment must be an object")
            event_alias = event.get("event_alias")
            split = event.get("split")
            local_name = event.get("local_event_name")
            if not all(
                isinstance(value, str) and value.strip()
                for value in (event_alias, split, local_name)
            ):
                raise ValueError(
                    "existing event assignments require event_alias, split, "
                    "and local_event_name"
                )
            validate_event_alias(event_alias, split)
            normalized_name = normalized_local_name(local_name)
            canonical = {
                "event_alias": event_alias,
                "split": split,
                "local_event_name": local_name,
                "normalized_local_event_name": normalized_name,
            }
            prior_alias = by_alias.get(event_alias)
            prior_name = by_local_name.get(normalized_name)
            if prior_alias and prior_alias != canonical:
                raise ValueError(
                    f"existing manifest reuses event alias {event_alias}"
                )
            if prior_name and prior_name != canonical:
                raise ValueError(
                    "existing manifest reuses one normalized local event "
                    f"name: {local_name}"
                )
            if not prior_alias:
                events.append(canonical)
                by_alias[event_alias] = canonical
                by_local_name[normalized_name] = canonical
    missing_splits = set(VALID_SPLITS) - {event["split"] for event in events}
    if missing_splits:
        raise ValueError(
            "existing manifest must assign every dataset split; "
            f"missing={sorted(missing_splits)}"
        )
    return events


def collect_assignments(manifests: list[dict]) -> list[dict]:
    if not manifests:
        raise ValueError("at least one authoritative existing manifest is required")
    assignments = []
    by_alias = {}
    by_local_name = {}
    for document in manifests:
        for event in manifest_events(document):
            alias = event["event_alias"]
            normalized_name = event["normalized_local_event_name"]
            prior_alias = by_alias.get(alias)
            prior_name = by_local_name.get(normalized_name)
            if prior_alias and prior_alias != event:
                raise ValueError(f"existing manifests disagree on event alias {alias}")
            if prior_name and prior_name != event:
                raise ValueError(
                    "existing manifests disagree on normalized local event "
                    f"name {event['local_event_name']}"
                )
            if not prior_alias:
                assignments.append(event)
                by_alias[alias] = event
                by_local_name[normalized_name] = event
    return assignments


def inspect_assignment(
    event_alias: str,
    split: str,
    local_event_name: str,
    manifests: list[dict],
) -> tuple[str, list[dict]]:
    existing = collect_assignments(manifests)
    normalized_name = normalized_local_name(local_event_name)

    exact = None
    for event in existing:
        if event["event_alias"] == event_alias:
            if (
                event["split"] == split
                and event["normalized_local_event_name"] == normalized_name
            ):
                exact = event
                continue
            raise ValueError(
                f"event alias {event_alias} is already assigned to "
                f"{event['split']}/{event['local_event_name']}"
            )
        if event["normalized_local_event_name"] == normalized_name:
            if event["split"] != split:
                raise ValueError(
                    f"source event {local_event_name} is locked to "
                    f"{event['split']}; proposed split {split} would leak "
                    "one source event across dataset splits"
                )
            raise ValueError(
                f"source event {local_event_name} is already assigned as "
                f"{event['event_alias']}; a second alias is not allowed"
            )
    status = "existing-exact-assignment" if exact else "new-source-candidate"
    return status, existing


def proposed_training_event_capacity(
    assignments: list[dict],
    split: str,
    assignment_status: str,
) -> int:
    identities = {
        event["normalized_local_event_name"]
        for event in assignments
        if event["split"] == "train"
    }
    if split == "train" and assignment_status == "new-source-candidate":
        return len(identities) + 1
    return len(identities)


def source_identity_from_receipt(document: dict, path: Path) -> str:
    source_identity = document["source_identity"]
    if source_identity.get("absolute_source_path_recorded") is not False:
        raise ValueError(
            f"known source receipt does not prove path redaction: {path}"
        )
    files = source_identity.get("files")
    if not isinstance(files, list) or not files:
        raise ValueError(f"known source receipt has no source file ledger: {path}")
    identity_files = []
    seen_paths = set()
    for record in files:
        if not isinstance(record, dict):
            raise ValueError(f"known source receipt file entry is invalid: {path}")
        required = {"relative_path", "kind", "bytes", "sha256"}
        if not required <= set(record):
            raise ValueError(
                f"known source receipt file entry is incomplete: {path}"
            )
        relative_path = record["relative_path"]
        kind = record["kind"]
        byte_size = record["bytes"]
        digest = record["sha256"]
        if not isinstance(relative_path, str) or not relative_path:
            raise ValueError(f"known source receipt path is invalid: {path}")
        parsed_path = PurePosixPath(relative_path)
        if (
            parsed_path.is_absolute()
            or ".." in parsed_path.parts
            or "." in parsed_path.parts
        ):
            raise ValueError(f"known source receipt path escapes its root: {path}")
        normalized_path = unicodedata.normalize(
            "NFKC",
            relative_path,
        ).casefold()
        if normalized_path in seen_paths:
            raise ValueError(
                f"known source receipt reuses a normalized path: {path}"
            )
        seen_paths.add(normalized_path)
        if kind not in {"video", "sidecar"}:
            raise ValueError(f"known source receipt file kind is invalid: {path}")
        expected_kind = SOURCE_EXTENSIONS.get(parsed_path.suffix.casefold())
        if expected_kind != kind:
            raise ValueError(
                f"known source receipt file extension and kind disagree: {path}"
            )
        if isinstance(byte_size, bool) or not isinstance(byte_size, int) or byte_size <= 0:
            raise ValueError(f"known source receipt file size is invalid: {path}")
        if not isinstance(digest, str) or not SHA256_PATTERN.fullmatch(digest):
            raise ValueError(f"known source receipt file hash is invalid: {path}")
        identity_files.append(
            {
                "relative_path": relative_path,
                "kind": kind,
                "bytes": byte_size,
                "sha256": digest,
            }
        )
    if identity_files != sorted(
        identity_files,
        key=lambda item: item["relative_path"].casefold(),
    ):
        raise ValueError(f"known source receipt file ledger is not sorted: {path}")
    recomputed = canonical_sha256(identity_files)
    claimed = source_identity.get("portable_content_map_sha256")
    if recomputed != claimed:
        raise ValueError(
            f"known source receipt content identity does not reproduce: {path}"
        )
    return recomputed


def identity_registry(path: Path) -> tuple[dict[tuple[str, str, str], dict], str]:
    document, registry_sha256 = read_stable_json(
        path,
        "source identity registry",
    )
    if set(document) != {
        "schema_version",
        "dataset_id",
        "registry_kind",
        "identities",
    }:
        raise ValueError("source identity registry fields are invalid")
    if (
        document["schema_version"] != 1
        or document["dataset_id"] != "film-room-owned-court-pilot-v2"
        or document["registry_kind"] != "redacted-private-source-bindings-v2"
        or not isinstance(document["identities"], list)
        or not document["identities"]
    ):
        raise ValueError("source identity registry header is invalid")
    identities = {}
    for item in document["identities"]:
        if not isinstance(item, dict) or set(item) != {
            "event_alias",
            "split",
            "normalized_local_event_name",
            "receipt_sha256",
            "portable_content_map_sha256",
            "status",
        }:
            raise ValueError("source identity registry entry fields are invalid")
        event_alias = item["event_alias"]
        split = item["split"]
        normalized_name = item["normalized_local_event_name"]
        validate_event_alias(event_alias, split)
        if (
            not isinstance(normalized_name, str)
            or normalized_name != normalized_local_name(normalized_name)
            or not SHA256_PATTERN.fullmatch(item["receipt_sha256"])
            or not SHA256_PATTERN.fullmatch(item["portable_content_map_sha256"])
            or item["status"] != "bound-private-receipt"
        ):
            raise ValueError("source identity registry entry is invalid")
        key = (event_alias, split, normalized_name)
        if key in identities:
            raise ValueError("source identity registry entry is duplicated")
        identities[key] = item
    return identities, registry_sha256


def known_source_receipts(
    paths: list[Path],
    assignments: list[dict],
    registry_path: Path = IDENTITY_REGISTRY_PATH,
) -> list[dict]:
    known = []
    if not paths:
        return known
    registry, registry_sha256 = identity_registry(registry_path)
    assignment_keys = {
        (
            event["event_alias"],
            event["split"],
            event["normalized_local_event_name"],
        )
        for event in assignments
    }
    seen_hashes = {}
    for path in paths:
        document, receipt_sha256 = read_stable_json(
            path,
            "known source receipt",
        )
        if (
            document.get("schema_version") != 1
            or document.get("receipt_kind") != "private-source-event-inventory-v2"
            or not isinstance(document.get("event"), dict)
            or not isinstance(document.get("source_identity"), dict)
        ):
            raise ValueError(f"known source receipt is malformed: {path}")
        event = document["event"]
        event_alias = event.get("event_alias")
        split = event.get("proposed_split")
        local_name = event.get("local_event_name")
        content_hash = document["source_identity"].get(
            "portable_content_map_sha256"
        )
        if not all(
            isinstance(value, str) and value.strip()
            for value in (event_alias, split, local_name, content_hash)
        ):
            raise ValueError(f"known source receipt fields are incomplete: {path}")
        validate_event_alias(event_alias, split)
        if event.get("assignment_status") != "existing-exact-assignment":
            raise ValueError(
                f"known source receipt does not bind an exact assignment: {path}"
            )
        if not SHA256_PATTERN.fullmatch(content_hash):
            raise ValueError(f"known source receipt hash is invalid: {path}")
        assignment_key = (
            event_alias,
            split,
            normalized_local_name(local_name),
        )
        if assignment_key not in assignment_keys:
            raise ValueError(
                "known source receipt is not bound to an existing event "
                f"assignment: {event_alias}"
            )
        registry_entry = registry.get(assignment_key)
        if not registry_entry:
            raise ValueError(
                "known source receipt has no tracked identity binding: "
                f"{event_alias}"
            )
        recomputed_content_hash = source_identity_from_receipt(document, path)
        if (
            receipt_sha256 != registry_entry["receipt_sha256"]
            or content_hash
            != registry_entry["portable_content_map_sha256"]
            or recomputed_content_hash != content_hash
        ):
            raise ValueError(
                f"known source receipt does not match its tracked binding: {path}"
            )
        prior = seen_hashes.get(content_hash)
        if prior and prior != assignment_key:
            raise ValueError(
                "known source receipts assign identical source bytes to "
                "different events"
            )
        seen_hashes[content_hash] = assignment_key
        known.append(
            {
                "event_alias": event_alias,
                "split": split,
                "local_event_name": local_name,
                "normalized_local_event_name": assignment_key[2],
                "portable_content_map_sha256": content_hash,
                "receipt_sha256": receipt_sha256,
                "identity_registry_sha256": registry_sha256,
            }
        )
    return known


def require_locked_test_identity_coverage(
    assignments: list[dict],
    known: list[dict],
    split: str,
    assignment_status: str,
) -> None:
    if split != "train" or assignment_status != "new-source-candidate":
        return
    covered = {item["event_alias"] for item in known if item["split"] == "test"}
    required = {
        item["event_alias"] for item in assignments if item["split"] == "test"
    }
    missing = sorted(required - covered)
    if missing:
        raise ValueError(
            "a new training candidate requires known-source receipts for "
            f"every locked-test event; missing={missing}"
        )


def reject_known_source_reuse(
    content_map_sha256: str,
    event_alias: str,
    split: str,
    local_event_name: str,
    known: list[dict],
) -> None:
    normalized_name = normalized_local_name(local_event_name)
    for item in known:
        if item["portable_content_map_sha256"] != content_map_sha256:
            continue
        if (
            item["event_alias"] != event_alias
            or item["split"] != split
            or item["normalized_local_event_name"] != normalized_name
        ):
            raise ValueError(
                "source bytes are already assigned to "
                f"{item['split']}/{item['event_alias']}; proposed "
                f"{split}/{event_alias} would reuse one event"
            )


def inventory(
    source_root: Path,
    event_alias: str,
    split: str,
    existing_manifest_paths: list[Path],
    known_source_receipt_paths: list[Path] | None = None,
    ffprobe: str | None = None,
    identity_registry_path: Path = IDENTITY_REGISTRY_PATH,
    local_event_name: str | None = None,
) -> dict:
    validate_event_alias(event_alias, split)
    files = source_files(source_root)
    source_root = source_root.expanduser().absolute().resolve()
    validate_unique_stems(source_root, files)
    manifest_records = [
        read_stable_json(path, "existing manifest")
        for path in existing_manifest_paths
    ]
    manifests = [document for document, _digest in manifest_records]
    manifest_refs = [
        {
            "sha256": digest,
            "dataset_id": document.get("dataset_id"),
        }
        for document, digest in manifest_records
    ]
    local_event_name = validated_local_event_name(
        source_root.name if local_event_name is None else local_event_name
    )
    assignment_status, assignments = inspect_assignment(
        event_alias,
        split,
        local_event_name,
        manifests,
    )
    known = known_source_receipts(
        known_source_receipt_paths or [],
        assignments,
        identity_registry_path,
    )
    require_locked_test_identity_coverage(
        assignments,
        known,
        split,
        assignment_status,
    )

    ffprobe = ffprobe or shutil.which("ffprobe")
    if not ffprobe:
        raise RuntimeError("ffprobe is required")
    ffprobe_version = probe_version(ffprobe)

    file_records = []
    videos = []
    source_snapshots = {}
    for path in files:
        record, source_snapshot = source_file_record(source_root, path, ffprobe)
        source_snapshots[record["relative_path"]] = source_snapshot
        if record["kind"] == "video":
            videos.append(record)
        file_records.append(record)
    final_files = source_files(source_root)
    initial_members = [
        path.relative_to(source_root).as_posix() for path in files
    ]
    final_members = [
        path.relative_to(source_root).as_posix() for path in final_files
    ]
    if final_members != initial_members:
        raise ValueError("source event membership changed during inventory")
    records_by_path = {
        record["relative_path"]: record
        for record in file_records
    }
    for path in final_files:
        relative_path = path.relative_to(source_root).as_posix()
        verify_source_file_unchanged(
            path,
            relative_path,
            source_snapshots[relative_path],
            records_by_path[relative_path]["sha256"],
        )

    video_by_stem = {
        stem_key(source_root, source_root / record["relative_path"]): record
        for record in videos
    }
    sidecar_by_stem = {}
    for record in file_records:
        if record["kind"] != "sidecar":
            continue
        key = sidecar_target_key(
            source_root,
            source_root / record["relative_path"],
            set(video_by_stem),
        )
        if key in sidecar_by_stem:
            raise ValueError(
                "multiple XML sidecars resolve to one video stem: "
                f"{sidecar_by_stem[key]['relative_path']} and "
                f"{record['relative_path']}"
            )
        sidecar_by_stem[key] = record
    missing_sidecars = sorted(
        record["relative_path"]
        for key, record in video_by_stem.items()
        if key not in sidecar_by_stem
    )
    orphan_sidecars = sorted(
        record["relative_path"]
        for key, record in sidecar_by_stem.items()
        if key not in video_by_stem
    )
    profile_counts = Counter(
        (
            record["video"]["codec"],
            record["video"]["width"],
            record["video"]["height"],
            record["video"]["pixel_format"],
            record["video"]["color_space"],
            record["video"]["frame_rate"],
        )
        for record in videos
    )
    stream_profiles = [
        {
            "codec": profile[0],
            "width": profile[1],
            "height": profile[2],
            "pixel_format": profile[3],
            "color_space": profile[4],
            "frame_rate": profile[5],
            "video_count": count,
        }
        for profile, count in sorted(profile_counts.items())
    ]
    content_identity_files = [
        {
            key: record[key]
            for key in ("relative_path", "kind", "bytes", "sha256")
        }
        for record in file_records
    ]
    content_map_sha256 = canonical_sha256(content_identity_files)
    reject_known_source_reuse(
        content_map_sha256,
        event_alias,
        split,
        local_event_name,
        known,
    )
    proposed_training_events = proposed_training_event_capacity(
        assignments,
        split,
        assignment_status,
    )
    assignment_keys_with_receipts = {
        (
            item["event_alias"],
            item["split"],
            item["normalized_local_event_name"],
        )
        for item in known
    }
    if assignment_status == "existing-exact-assignment":
        assignment_keys_with_receipts.add(
            (
                event_alias,
                split,
                normalized_local_name(local_event_name),
            )
        )
    all_assignment_keys = {
        (
            item["event_alias"],
            item["split"],
            item["normalized_local_event_name"],
        )
        for item in assignments
    }
    locked_test_aliases = {
        item["event_alias"] for item in assignments if item["split"] == "test"
    }
    covered_test_aliases = {
        item["event_alias"] for item in known if item["split"] == "test"
    }
    if assignment_status == "existing-exact-assignment" and split == "test":
        covered_test_aliases.add(event_alias)
    return {
        "schema_version": 1,
        "receipt_kind": "private-source-event-inventory-v2",
        "event": {
            "event_alias": event_alias,
            "proposed_split": split,
            "local_event_name": local_event_name,
            "assignment_status": assignment_status,
        },
        "source_identity": {
            "portable_content_map_sha256": content_map_sha256,
            "files": file_records,
            "absolute_source_path_recorded": False,
        },
        "probe": {
            "implementation": "ffprobe",
            "version": ffprobe_version,
            "metadata_excluded_from_content_identity": True,
        },
        "media_summary": {
            "video_count": len(videos),
            "sidecar_count": len(sidecar_by_stem),
            "paired_video_count": len(videos) - len(missing_sidecars),
            "missing_sidecars": missing_sidecars,
            "orphan_sidecars": orphan_sidecars,
            "video_bytes": sum(record["video"]["bytes"] for record in videos),
            "duration_seconds": round(
                sum(record["video"]["duration_seconds"] for record in videos),
                6,
            ),
            "stream_profiles": stream_profiles,
        },
        "existing_dataset_refs": manifest_refs,
        "known_source_receipt_refs": [
            {
                "event_alias": item["event_alias"],
                "split": item["split"],
                "receipt_sha256": item["receipt_sha256"],
            }
            for item in known
        ],
        "identity_coverage": {
            "existing_assignments": len(all_assignment_keys),
            "assignments_with_source_receipts": len(
                all_assignment_keys & assignment_keys_with_receipts
            ),
            "all_existing_source_identities_covered": (
                all_assignment_keys <= assignment_keys_with_receipts
            ),
            "locked_test_source_identities_covered": (
                locked_test_aliases <= covered_test_aliases
            ),
        },
        "calibration": {
            "required_independent_training_events": CALIBRATION_EVENT_COUNT,
            "existing_training_event_assignments": sum(
                item["split"] == "train" for item in assignments
            ),
            "proposed_training_event_count_if_admitted": proposed_training_events,
            "missing_events_if_admitted": max(
                0,
                CALIBRATION_EVENT_COUNT - proposed_training_events,
            ),
            "candidate_independence_verified": False,
            "calibration_ready": False,
        },
        "claims": {
            "source_inventory_complete": True,
            "source_files_mutated": False,
            "frames_extracted": False,
            "dataset_mutated": False,
            "authorization_granted": False,
            "human_annotation_complete": False,
            "training_started": False,
            "training_eligible": False,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--event-alias", required=True)
    parser.add_argument("--split", choices=VALID_SPLITS, required=True)
    parser.add_argument(
        "--existing-manifest",
        type=Path,
        action="append",
        required=True,
    )
    parser.add_argument(
        "--known-source-receipt",
        type=Path,
        action="append",
        default=[],
    )
    parser.add_argument(
        "--local-event-name",
        help=(
            "stable private event label used by the authoritative manifest; "
            "defaults to the source folder name"
        ),
    )
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    output = args.out.expanduser().absolute()
    receipt = inventory(
        args.source_root,
        args.event_alias,
        args.split,
        args.existing_manifest,
        args.known_source_receipt,
        local_event_name=args.local_event_name,
    )
    receipt_sha256 = write_new_json(output, receipt, args.source_root)
    print(
        json.dumps(
            {
                "event": receipt["event"],
                "media_summary": receipt["media_summary"],
                "calibration": receipt["calibration"],
                "claims": receipt["claims"],
                "out": str(output),
                "receipt_sha256": receipt_sha256,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
