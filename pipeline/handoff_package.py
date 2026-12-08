#!/usr/bin/env python3
"""Build the target-aware Desktop Handoff editor package.

The package is deliberately editor-agnostic.  It contains original media
references or verified original-media copies, operator-confirmed organization,
the versioned clip map and edit plan, and a README that states the package
mode and its limits.  Opening Handoff never calls this module; only the
operator's explicit package action launches it.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import sqlite3
import time
import uuid
from pathlib import Path

import export_clipmap
import taxonomy
from filmroom import (DB_DEFAULT, OperatorConfigError, connect, operator_value,
                      resolve_stored_path)


BUILDER_VERSION = "handoff-package-v3"
_TAG_TOKEN = re.compile(r"[a-z0-9]+(?:_[a-z0-9]+)*")


def _safe_name(value: str) -> str:
    """Return a readable, single-directory package name."""
    clean = re.sub(r"[\x00-\x1f/\\\\:]+", "-", value).strip(" .-")
    clean = re.sub(r"\s+", " ", clean)
    if not clean or clean in {".", ".."}:
        raise ValueError("package name must contain a visible letter or number")
    return clean[:120]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _fsync_directory(path: Path) -> None:
    """Persist one directory entry update where the platform supports it."""
    try:
        descriptor = os.open(path, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(descriptor)
    except OSError:
        pass
    finally:
        os.close(descriptor)


def _copy_verified(
    source: Path, destination: Path, expected_source_sha256: str
) -> None:
    """Copy once, verify bytes, then atomically publish the package member."""
    if not source.is_file():
        raise FileNotFoundError(f"source is unavailable: {source}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    pending = destination.with_name(f".{destination.name}.partial")
    pending.unlink(missing_ok=True)
    with source.open("rb") as input_file, pending.open("wb") as output_file:
        shutil.copyfileobj(input_file, output_file, length=1024 * 1024)
        output_file.flush()
        os.fsync(output_file.fileno())
    shutil.copystat(source, pending)
    if (
        source.stat().st_size != pending.stat().st_size
        or _sha256(pending) != expected_source_sha256
    ):
        raise OSError(f"verification failed after copying {source.name}")
    os.replace(pending, destination)
    _fsync_directory(destination.parent)


def _reference(source: Path, destination: Path) -> None:
    """Create an exact source reference; never silently copy in local mode."""
    if not source.is_file():
        raise FileNotFoundError(f"source is unavailable: {source}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.symlink_to(source)
    _fsync_directory(destination.parent)


def match_map(con, event: str) -> dict[str, int]:
    """Derive operator-authored match runs, including between-match group 0."""
    rows = con.execute(
        """SELECT c.label, e.payload FROM clips c
           JOIN sources s ON s.id = c.source_id
           LEFT JOIN events e ON e.id = (
             SELECT MAX(id) FROM events
             WHERE clip_id = c.id AND type = 'match_boundary'
           )
           WHERE s.event_name = ? AND c.origin = 'operator-trigger'
           ORDER BY COALESCE(s.captured_at, ''), c.start_s, c.label""",
        (event,),
    ).fetchall()
    parsed = []
    any_active = False
    for row in rows:
        try:
            payload = json.loads(row["payload"]) if row["payload"] else None
        except json.JSONDecodeError:
            payload = None
        active = bool(payload and payload.get("on"))
        any_active = any_active or active
        parsed.append((row["label"], payload if active else None))
    if not any_active:
        return {}

    out: dict[str, int] = {}
    current, max_seen = 0, 0
    for label, payload in parsed:
        if payload:
            assigned = payload.get("match")
            current = int(assigned) if assigned is not None else max_seen + 1
            max_seen = max(max_seen, current)
        out[label] = current
    return out


def _operator_tags(con, clip_id: int | None) -> set[str]:
    """Only saved operator-authored tags may organize an editor package."""
    if clip_id is None:
        return set()
    tags: set[str] = set()
    for row in con.execute(
        """SELECT payload, provenance FROM events
           WHERE clip_id = ? AND type = 'action_tag'""",
        (clip_id,),
    ):
        provenance = str(row["provenance"] or "")
        if not provenance.startswith("mine_rationales"):
            continue
        try:
            payload = json.loads(row["payload"] or "{}")
        except json.JSONDecodeError:
            continue
        if payload.get("tag"):
            tags.add(str(payload["tag"]))
    return tags


def _organization_tag(value: str) -> str | None:
    """Allow only exact canonical taxonomy tokens to become folder names."""
    return (
        value
        if value in taxonomy.ACTION_TAGS and _TAG_TOKEN.fullmatch(value)
        else None
    )


def handoff_export_rows(con, event: str) -> list[dict]:
    """Render reviewed map rows with only operator-confirmed tag facts."""
    rows = [
        row for row in export_clipmap.export_rows(con, event)
        if row.get("_decision") in {"keep", "pick", "reject"}
    ]
    clip_ids = {
        f"{event}-{str(row['label']).lower()}": row["id"]
        for row in con.execute(
            """SELECT c.id, c.label FROM clips c
               JOIN sources s ON s.id = c.source_id
               WHERE s.event_name = ?""",
            (event,),
        )
    }
    for row in rows:
        clip_id = clip_ids.get(str(row.get("clip_id") or ""))
        confirmed = sorted(_operator_tags(con, clip_id)) if clip_id else []
        row["_internal_clip_id"] = clip_id
        row["_tags"] = confirmed
        row["play_type"] = "rally" if "rally" in confirmed else ""
        notes = [
            part for part in str(row.get("notes") or "").split(" · ")
            if part and not part.startswith("tags: ")
        ]
        if confirmed:
            notes.append(f"tags: {', '.join(confirmed)}")
        row["notes"] = " · ".join(notes)
    return rows


def revision_ids(con, event: str) -> dict[str, list]:
    """Identify every mutable or append-only fact consumed by Handoff maps."""
    clip_scope = """SELECT c.id FROM clips c
                    JOIN sources s ON s.id = c.source_id
                    WHERE s.event_name = ?"""
    return {
        "reviews": [
            row["id"] for row in con.execute(
                f"""SELECT r.id FROM reviews r
                    WHERE r.clip_id IN ({clip_scope})
                      AND r.queue = 'reel'
                      AND r.id = (
                        SELECT MAX(r2.id) FROM reviews r2
                        WHERE r2.clip_id = r.clip_id AND r2.queue = 'reel'
                      )
                    ORDER BY r.id""",
                (event,),
            )
        ],
        "events": [
            row["id"] for row in con.execute(
                f"""SELECT e.id FROM events e
                    WHERE e.clip_id IN ({clip_scope})
                      AND (
                        (e.type = 'action_tag'
                         AND e.provenance LIKE 'mine_rationales%')
                        OR
                        (e.type = 'match_boundary' AND e.id = (
                          SELECT MAX(e2.id) FROM events e2
                          WHERE e2.clip_id = e.clip_id
                            AND e2.type = 'match_boundary'
                        ))
                      )
                    ORDER BY e.id""",
                (event,),
            )
        ],
        "adjustments": [
            f"{row['clip_id']}:{row['updated_at']}" for row in con.execute(
                f"""SELECT clip_id, updated_at FROM clip_adjustments
                    WHERE clip_id IN ({clip_scope})
                    ORDER BY clip_id""",
                (event,),
            )
        ],
        "captions": [
            f"{row['clip_id']}:{row['platform']}:{row['updated_at']}"
            for row in con.execute(
                f"""SELECT clip_id, platform, updated_at FROM captions
                    WHERE clip_id IN ({clip_scope})
                    ORDER BY clip_id, platform""",
                (event,),
            )
        ],
        "roles": [
            row["id"] for row in con.execute(
                f"""SELECT id FROM editorial_roles
                    WHERE clip_id IN ({clip_scope}) ORDER BY id""",
                (event,),
            )
        ],
        "rights": [
            row["id"] for row in con.execute(
                f"""SELECT id FROM clip_rights
                    WHERE clip_id IN ({clip_scope}) ORDER BY id""",
                (event,),
            )
        ],
        "teams": [
            f"{row['clip_id']}:{row['team_id']}" for row in con.execute(
                f"""SELECT clip_id, team_id FROM clip_teams
                    WHERE clip_id IN ({clip_scope})
                    ORDER BY clip_id, team_id""",
                (event,),
            )
        ],
    }


def snapshot_hash(
    con,
    event: str,
    *,
    mode: str | None = None,
    organization: dict | None = None,
    interchange_version: str | None = None,
    builder_version: str | None = None,
) -> str:
    """Fingerprint every fact that can alter package membership or maps."""
    rows = handoff_export_rows(con, event)
    matches = match_map(con, event)
    sources = []
    for row in con.execute(
        """SELECT c.id AS clip_id, c.label, c.source_id, s.path,
                  s.content_hash
           FROM clips c JOIN sources s ON s.id = c.source_id
           WHERE s.event_name = ? AND EXISTS (
             SELECT 1 FROM reviews r
             WHERE r.clip_id = c.id AND r.queue = 'reel'
           )
           ORDER BY c.id""",
        (event,),
    ):
        source = resolve_stored_path(Path(row["path"])).expanduser()
        try:
            stat = source.stat()
            disk = {
                "available": source.is_file(),
                "size_bytes": stat.st_size,
                "mtime_ns": stat.st_mtime_ns,
            }
        except OSError:
            disk = {"available": False, "size_bytes": None, "mtime_ns": None}
        sources.append({
            "clip_id": row["clip_id"],
            "label": row["label"],
            "source_id": row["source_id"],
            "recorded_path": row["path"],
            "resolved_path": str(source.resolve(strict=False)),
            "content_hash": row["content_hash"],
            **disk,
        })
    payload = {
        "event": event,
        "rows": rows,
        "matches": matches,
        "revision_ids": revision_ids(con, event),
        "sources": sources,
        "mode": mode,
        "organization": organization,
        "interchange_version": (
            interchange_version or export_clipmap.CONTRACT_VERSION
        ),
        "builder_version": builder_version or BUILDER_VERSION,
    }
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), default=str
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _write_members(path: Path, members: list[dict]) -> None:
    """Write stable package-relative membership without duplicating media."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=("clip_id", "media_path"), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(
            {
                "clip_id": str(member["clip_id"]),
                "media_path": member["media_path"],
            }
            for member in members
        )
        handle.flush()
        os.fsync(handle.fileno())
    _fsync_directory(path.parent)


def _manifest_digest(manifest: dict) -> str:
    unsigned = {
        key: value for key, value in manifest.items()
        if key not in {"manifest_digest", "available_bytes_at_activation"}
    }
    encoded = json.dumps(
        unsigned, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _source_identity(source_id: int, resolved_path: str) -> str:
    token = hashlib.sha256(
        f"{source_id}\0{resolved_path}".encode("utf-8")
    ).hexdigest()[:10]
    return f"source-{source_id}-{token}"


def _allocate_media_paths(rows: list[dict]) -> dict[int, str]:
    """Preserve unique basenames and isolate only actual basename collisions."""
    by_source: dict[int, dict] = {}
    for row in rows:
        by_source.setdefault(int(row["source_id"]), row)
    basename_counts: dict[str, int] = {}
    for row in by_source.values():
        basename = Path(row["resolved_path"]).name
        basename_counts[basename.casefold()] = (
            basename_counts.get(basename.casefold(), 0) + 1
        )
    result = {}
    for source_id, row in by_source.items():
        basename = Path(row["resolved_path"]).name
        if basename_counts[basename.casefold()] == 1:
            result[source_id] = f"Media/{basename}"
        else:
            identity = _source_identity(source_id, row["resolved_path"])
            result[source_id] = f"Media/{identity}/{basename}"
    return result


def prepare_manifest(
    db: Path | sqlite3.Connection,
    *,
    event: str,
    mode: str,
    destination: Path,
    package_name: str,
    include_highlights: bool = True,
    include_matches: bool = True,
    include_tags: bool = True,
    package_id: str | None = None,
) -> dict:
    """Snapshot every package input before a supervised job row is created."""
    if mode not in {"local", "portable"}:
        raise ValueError("handoff target must be same-Mac or portable")
    destination = destination.expanduser()
    if not destination.is_absolute():
        raise ValueError("handoff destination must be an absolute local path")
    display_name = _safe_name(package_name)

    owns_connection = not isinstance(db, sqlite3.Connection)
    con = connect(db) if owns_connection else db
    try:
        if not con.execute(
            "SELECT 1 FROM sources WHERE event_name = ? LIMIT 1", (event,)
        ).fetchone():
            raise ValueError(f"unknown event {event!r}")
        raw_rows = con.execute(
            """SELECT c.label, c.id AS clip_id, c.source_id, c.start_s,
                      r.id AS review_id, r.decision, r.rationale,
                      r.adjusted_start_s, r.adjusted_end_s, r.decided_at,
                      s.path AS src_path, s.content_hash, s.captured_at
               FROM clips c
               JOIN sources s ON s.id = c.source_id
               JOIN reviews r ON r.id = (
                 SELECT MAX(id) FROM reviews
                 WHERE clip_id = c.id AND queue = 'reel'
               )
               WHERE s.event_name = ? AND r.decision IN ('keep', 'pick')
               ORDER BY COALESCE(s.captured_at, ''), c.start_s, c.label""",
            (event,),
        ).fetchall()
        export_rows = handoff_export_rows(con, event)
        matches = match_map(con, event)
        tags = {
            row["label"]: sorted(_operator_tags(con, row["clip_id"]))
            for row in raw_rows
        }
        revisions = revision_ids(con, event)
        organization = {
            "highlights": bool(include_highlights),
            "matches": bool(include_matches),
            "confirmed_tags": bool(include_tags),
            "detector_only_excluded": True,
        }
        snapshot = snapshot_hash(
            con,
            event,
            mode=mode,
            organization=organization,
            interchange_version=export_clipmap.CONTRACT_VERSION,
            builder_version=BUILDER_VERSION,
        )
        undecided_excluded = con.execute(
            """SELECT COUNT(*) FROM clips c
               JOIN sources s ON s.id = c.source_id
               LEFT JOIN reviews r ON r.id = (
                 SELECT MAX(id) FROM reviews
                 WHERE clip_id = c.id AND queue = 'reel'
               )
               WHERE s.event_name = ?
                 AND (r.id IS NULL OR r.decision = 'undecided')""",
            (event,),
        ).fetchone()[0]
    finally:
        if owns_connection:
            con.close()

    if not raw_rows:
        raise ValueError(f"no Keep or Highlight media for event {event!r}")
    if not export_rows:
        raise ValueError(f"no reviewed decisions for event {event!r}")

    rows: list[dict] = []
    for row in raw_rows:
        source = resolve_stored_path(Path(row["src_path"])).expanduser()
        if not source.is_file():
            raise FileNotFoundError(f"source is unavailable: {source}")
        resolved = source.resolve()
        source_stat = resolved.stat()
        recorded_digest = str(row["content_hash"] or "")
        if not re.fullmatch(r"[0-9a-fA-F]{64}", recorded_digest):
            recorded_digest = _sha256(resolved)
        rows.append({
            "label": row["label"],
            "clip_id": int(row["clip_id"]),
            "source_id": int(row["source_id"]),
            "review_id": int(row["review_id"]),
            "decision": row["decision"],
            "rationale": row["rationale"] or "",
            "adjusted_start_s": row["adjusted_start_s"],
            "adjusted_end_s": row["adjusted_end_s"],
            "decided_at": row["decided_at"],
            "recorded_path": row["src_path"],
            "resolved_path": str(resolved),
            "content_hash": row["content_hash"],
            "size_bytes": source_stat.st_size,
            "mtime_ns": source_stat.st_mtime_ns,
            "sha256": recorded_digest.lower(),
            "captured_at": row["captured_at"] or "",
        })
    media_paths = _allocate_media_paths(rows)
    for row in rows:
        row["media_path"] = media_paths[row["source_id"]]
        row["match"] = matches.get(row["label"]) if matches else None
        row["confirmed_tags"] = tags[row["label"]]
        row["organization_tags"] = [
            tag for tag in row["confirmed_tags"] if _organization_tag(tag)
        ]

    unique_sources: dict[int, dict] = {}
    for row in rows:
        entry = unique_sources.setdefault(
            row["source_id"],
            {
                "source_id": row["source_id"],
                "recorded_path": row["recorded_path"],
                "resolved_path": row["resolved_path"],
                "sha256": row["sha256"],
                "size_bytes": row["size_bytes"],
                "media_path": row["media_path"],
                "clip_ids": [],
            },
        )
        entry["clip_ids"].append(row["clip_id"])
    organization_membership = {
        "highlights": [
            {"clip_id": row["clip_id"], "media_path": row["media_path"]}
            for row in rows if row["decision"] == "pick"
        ],
        "matches": {
            str(match): [
                {"clip_id": row["clip_id"], "media_path": row["media_path"]}
                for row in rows if row["match"] == match
            ]
            for match in sorted(set(matches.values()))
        } if matches else {},
        "confirmed_tags": {
            tag: [
                {"clip_id": row["clip_id"], "media_path": row["media_path"]}
                for row in rows if tag in row["organization_tags"]
            ]
            for tag in sorted({
                tag for row in rows for tag in row["organization_tags"]
            })
        },
    }

    if package_id is not None:
        if not re.fullmatch(r"\d{8}T\d{6}Z-[0-9a-f]{10}", package_id):
            raise ValueError("invalid prepared handoff package ID")
        allocated_stamp = package_id.split("-", 1)[0]
        root_name = f"{display_name}--{package_id}"
        final_path = destination / root_name
        staging_path = destination / f".{display_name}.incomplete-{package_id}"
        if final_path.exists() or staging_path.exists():
            raise FileExistsError(
                "the prepared Handoff package path is no longer available; "
                "inspect a new package before building"
            )
    else:
        while True:
            nonce = uuid.uuid4().hex[:10]
            allocated_stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
            package_id = f"{allocated_stamp}-{nonce}"
            root_name = f"{display_name}--{package_id}"
            final_path = destination / root_name
            staging_path = destination / f".{display_name}.incomplete-{package_id}"
            if not final_path.exists() and not staging_path.exists():
                break
    allocated_at = time.strftime(
        "%Y-%m-%dT%H:%M:%SZ",
        time.strptime(allocated_stamp, "%Y%m%dT%H%M%SZ"),
    )

    review_rows = [
        {
            "clip_id": row.get("_internal_clip_id"),
            "export_clip_id": row.get("clip_id"),
            "decision": row.get("_decision"),
            "rationale": row.get("_rationale"),
        }
        for row in export_rows
    ]
    manifest = {
        "handoff_schema_version": 1,
        "contract": "desktop-handoff-v1",
        "builder_version": BUILDER_VERSION,
        "package_id": package_id,
        "package_name": display_name,
        "mode": mode,
        "destination_parent": str(destination),
        "final_path": str(final_path),
        "staging_path": str(staging_path),
        "event": event,
        "media_entries": rows,
        "unique_sources": [
            unique_sources[source_id] for source_id in sorted(unique_sources)
        ],
        "decision_rows": review_rows,
        "export_rows": export_rows,
        "matches": matches,
        "organization_membership": organization_membership,
        "revision_ids": revisions,
        "required_files": [
            "Media/",
            f"{event}-clip-map-v{export_clipmap.CONTRACT_VERSION}.csv",
            f"{event}-edit-plan-v{export_clipmap.CONTRACT_VERSION}.json",
            "README.txt",
        ],
        "counts": {
            "media_entries": len(rows),
            "unique_sources": len({row["source_id"] for row in rows}),
            "decision_rows": len(export_rows),
            "keep": sum(row["decision"] == "keep" for row in rows),
            "highlight": sum(row["decision"] == "pick" for row in rows),
            "reject": sum(
                row.get("_decision") == "reject" for row in export_rows
            ),
            "undecided_excluded": int(undecided_excluded),
        },
        "organization": organization,
        "interchange_version": export_clipmap.CONTRACT_VERSION,
        "snapshot_hash": snapshot,
        "allocated_at": allocated_at,
    }
    manifest["manifest_digest"] = _manifest_digest(manifest)
    return manifest


def _validated_manifest(raw: str | dict) -> dict:
    manifest = json.loads(raw) if isinstance(raw, str) else json.loads(json.dumps(raw))
    expected = manifest.get("manifest_digest")
    if not expected or _manifest_digest(manifest) != expected:
        raise ValueError("handoff job manifest digest does not match its immutable inputs")
    if manifest.get("contract") != "desktop-handoff-v1":
        raise ValueError("unsupported handoff job manifest")
    if manifest.get("builder_version") != BUILDER_VERSION:
        raise ValueError("unsupported handoff package builder version")
    if manifest.get("mode") not in {"local", "portable"}:
        raise ValueError("unsupported handoff package mode")
    destination = Path(str(manifest.get("destination_parent") or ""))
    final_path = Path(str(manifest.get("final_path") or ""))
    staging_path = Path(str(manifest.get("staging_path") or ""))
    if not destination.is_absolute():
        raise ValueError("handoff manifest destination is not absolute")
    if final_path.parent != destination or staging_path.parent != destination:
        raise ValueError("handoff manifest package paths escape their destination")
    if any(part.casefold().endswith(".app") for part in destination.parts):
        raise ValueError("handoff destination cannot be inside an application bundle")
    media_paths: dict[int, str] = {}
    for entry in manifest.get("media_entries") or []:
        member = Path(str(entry.get("media_path") or ""))
        if (
            member.is_absolute()
            or ".." in member.parts
            or not member.parts
            or member.parts[0] != "Media"
        ):
            raise ValueError("handoff manifest contains an unsafe media path")
        source = Path(str(entry.get("resolved_path") or ""))
        if not source.is_absolute():
            raise ValueError("handoff manifest contains a relative source path")
        source_id = int(entry["source_id"])
        prior = media_paths.setdefault(source_id, member.as_posix())
        if prior != member.as_posix():
            raise ValueError("one source maps to multiple package media paths")
        source_parent = source.parent.resolve(strict=False)
        destination_resolved = destination.resolve(strict=False)
        if (
            destination_resolved == source_parent
            or source_parent in destination_resolved.parents
        ):
            raise ValueError(
                "handoff destination cannot be a selected source folder or "
                "a folder inside one"
            )
    counts = manifest.get("counts") or {}
    if int(counts.get("media_entries", -1)) != len(manifest.get("media_entries") or []):
        raise ValueError("handoff manifest media-entry count is inconsistent")
    if int(counts.get("unique_sources", -1)) != len(media_paths):
        raise ValueError("handoff manifest unique-source count is inconsistent")
    return manifest


def _job_manifest(
    db: Path, job_id: int, expected_digest: str
) -> tuple[dict, int | None]:
    """Read only the immutable manifest already bound to this supervised row."""
    con = connect(db)
    try:
        row = con.execute(
            "SELECT type, args FROM jobs WHERE id = ?", (job_id,)
        ).fetchone()
    finally:
        con.close()
    if not row or row["type"] != "handoff_package":
        raise ValueError(f"handoff job #{job_id} is unavailable")
    try:
        document = json.loads(row["args"] or "{}")
    except json.JSONDecodeError as error:
        raise ValueError(f"handoff job #{job_id} has invalid immutable args") from error
    manifest = _validated_manifest(document.get("manifest") or {})
    if manifest["manifest_digest"] != expected_digest:
        raise ValueError("handoff job row does not match the requested manifest digest")
    retry_of = document.get("retry_of")
    return manifest, int(retry_of) if retry_of is not None else None


def _progress_ledger(
    manifest: dict,
    progress: dict[str, dict],
    attempts: list[dict],
) -> dict:
    return {
        "ledger_version": 1,
        "package_id": manifest["package_id"],
        "manifest_digest": manifest["manifest_digest"],
        "mode": manifest["mode"],
        "attempts": attempts,
        "sources": progress,
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


def _write_json(path: Path, document: dict) -> None:
    """Atomically publish durable worker state on the package filesystem."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.writing-{os.getpid()}")
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(document, handle, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)
    try:
        descriptor = os.open(path.parent, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    _fsync_directory(path.parent)


def _durable_tree(root: Path) -> None:
    """Flush all package files and directories before publishing the root."""
    directories = {root}
    for path in root.rglob("*"):
        directories.add(path.parent)
        if path.is_file() and not path.is_symlink():
            with path.open("rb") as handle:
                os.fsync(handle.fileno())
        if path.is_dir():
            directories.add(path)
    for directory in sorted(directories, key=lambda item: len(item.parts), reverse=True):
        _fsync_directory(directory)


def validate_completed_package(
    root: Path,
    expected_manifest: dict,
    *,
    allow_progress_ledger: bool = False,
    verify_media_hashes: bool = True,
) -> dict:
    """Validate a completed package against its immutable job input."""
    expected = _validated_manifest(expected_manifest)
    if not root.is_dir() or root.is_symlink():
        raise OSError("recorded Handoff package directory is unavailable")
    ledger = root / ".handoff-progress.json"
    if ledger.exists() and not allow_progress_ledger:
        raise OSError("completed Handoff package still contains a progress ledger")
    sidecar = root / "handoff-manifest.json"
    if not sidecar.is_file() or sidecar.is_symlink():
        raise OSError("completed Handoff package manifest is unavailable")
    try:
        final = json.loads(sidecar.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise OSError("completed Handoff package manifest is invalid") from error
    bound = _validated_manifest(final.get("input_manifest") or {})
    if bound != expected:
        raise OSError("completed Handoff package does not match its job manifest")
    for key in ("event", "package_id", "mode", "manifest_digest"):
        if final.get(key) != expected.get(key):
            raise OSError(f"completed Handoff package has a mismatched {key}")

    artifact_digests = final.get("artifact_digests") or {}
    expected_artifacts = {
        str(item)
        for item in expected.get("required_files") or []
        if not str(item).endswith("/")
    }
    membership = expected.get("organization_membership") or {}
    options = expected.get("organization") or {}
    if options.get("highlights") and membership.get("highlights"):
        expected_artifacts.add("Selections/Highlights/members.csv")
    if options.get("matches"):
        for match, members in (membership.get("matches") or {}).items():
            if members:
                name = (
                    "Between matches"
                    if int(match) == 0 else f"Match {int(match):02d}"
                )
                expected_artifacts.add(
                    f"Selections/By match/{name}/members.csv"
                )
    if options.get("confirmed_tags"):
        for tag, members in (membership.get("confirmed_tags") or {}).items():
            if members:
                expected_artifacts.add(
                    f"Selections/Confirmed tags/{tag}/members.csv"
                )
    missing_digests = expected_artifacts - set(artifact_digests)
    if missing_digests:
        raise OSError(
            "completed Handoff package omits artifact validation for: "
            + ", ".join(sorted(missing_digests))
        )
    for relative, digest in artifact_digests.items():
        member = Path(relative)
        if member.is_absolute() or ".." in member.parts:
            raise OSError("completed Handoff package records an unsafe artifact")
        artifact = root / member
        if not artifact.is_file() or artifact.is_symlink():
            raise OSError(f"completed Handoff package artifact is missing: {relative}")
        if _sha256(artifact) != digest:
            raise OSError(f"completed Handoff package artifact changed: {relative}")

    seen_sources: set[int] = set()
    for entry in expected["media_entries"]:
        source_id = int(entry["source_id"])
        if source_id in seen_sources:
            continue
        seen_sources.add(source_id)
        target = root / entry["media_path"]
        if expected["mode"] == "portable":
            if not target.is_file() or target.is_symlink():
                raise OSError("portable Handoff media is unavailable")
            if target.stat().st_size != int(entry["size_bytes"]):
                raise OSError("portable Handoff media size changed")
            if verify_media_hashes and _sha256(target) != entry["sha256"]:
                raise OSError("portable Handoff media hash changed")
        else:
            source = Path(entry["resolved_path"])
            if not target.is_symlink() or target.resolve(strict=False) != source:
                raise OSError("same-Mac Handoff media reference changed")
            if not source.is_file():
                raise OSError("same-Mac Handoff source changed")
            if verify_media_hashes and _sha256(source) != entry["sha256"]:
                raise OSError("same-Mac Handoff source changed")
    if len(seen_sources) != int(expected["counts"]["unique_sources"]):
        raise OSError("completed Handoff package media count is inconsistent")
    return final


def build(args: argparse.Namespace) -> Path:
    job_manifest = getattr(args, "job_manifest", None)
    job_id = getattr(args, "job_id", None)
    retry_of = None
    if job_id is not None:
        manifest, retry_of = _job_manifest(
            args.db, job_id, str(getattr(args, "manifest_digest", "") or "")
        )
    elif job_manifest:
        manifest = _validated_manifest(job_manifest)
    else:
        try:
            destination = (
                args.dest.expanduser()
                if args.dest is not None
                else Path(operator_value("workbench_dest")).expanduser()
            )
            manifest = prepare_manifest(
                args.db,
                event=args.event,
                mode=args.mode,
                destination=destination,
                package_name=args.package_name or f"{args.event} editor handoff",
                include_highlights=args.include_highlights,
                include_matches=args.include_matches,
                include_tags=args.include_tags,
            )
        except (OperatorConfigError, ValueError) as error:
            raise SystemExit(str(error)) from error

    destination = Path(manifest["destination_parent"])
    root = Path(manifest["final_path"])
    pending = Path(manifest["staging_path"])
    if root.exists():
        raise FileExistsError(
            f"allocated handoff package path already exists: {root}"
        )
    destination.mkdir(parents=True, exist_ok=True)
    pending.mkdir(parents=True, exist_ok=True)
    ledger_path = pending / ".handoff-progress.json"
    progress: dict[str, dict] = {}
    attempts: list[dict] = []
    if ledger_path.is_file():
        try:
            prior = json.loads(ledger_path.read_text(encoding="utf-8"))
            if prior.get("manifest_digest") == manifest["manifest_digest"]:
                progress = prior.get("sources") or {}
                attempts = prior.get("attempts") or []
        except (OSError, json.JSONDecodeError):
            progress = {}
            attempts = []
    if job_id is not None and not any(
        attempt.get("job_id") == job_id for attempt in attempts
    ):
        attempts.append({"job_id": job_id, "retry_of": retry_of})
    _write_json(
        ledger_path,
        _progress_ledger(manifest, progress, attempts),
    )

    rows = manifest["media_entries"]
    export_rows = manifest["export_rows"]
    matches = manifest.get("matches") or {}
    options = manifest["organization"]
    source_paths: set[Path] = set()
    try:
        total = len(rows)
        completed_sources: set[str] = set()
        for index, row in enumerate(rows, 1):
            source = Path(row["resolved_path"])
            if not source.is_file():
                raise FileNotFoundError(f"source is unavailable: {source}")
            if source.stat().st_size != row["size_bytes"]:
                raise OSError(
                    f"source changed after package activation: {source}"
                )
            if source.stat().st_mtime_ns != row.get("mtime_ns"):
                raise OSError(
                    f"source changed after package activation: {source}"
                )
            source_key = str(row["source_id"])
            target = pending / row["media_path"]
            if source_key not in completed_sources:
                source_digest = _sha256(source)
                if source_digest != row["sha256"]:
                    raise OSError(
                        f"source changed after package activation: {source}"
                    )
                target.parent.mkdir(parents=True, exist_ok=True)
                if manifest["mode"] == "portable":
                    # A prior interrupted copy may leave its private partial
                    # sibling even when the published target is already
                    # digest-verified and reusable. Clear that non-authoritative
                    # residue before deciding whether the target needs copying;
                    # otherwise final package validation counts it as media.
                    partial = target.with_name(f".{target.name}.partial")
                    partial.unlink(missing_ok=True)
                    recorded = progress.get(source_key) or {}
                    reusable = (
                        recorded.get("state") == "verified"
                        and recorded.get("source_sha256") == row["sha256"]
                        and recorded.get("destination_sha256") == row["sha256"]
                        and recorded.get("media_path") == row["media_path"]
                        and recorded.get("size_bytes") == row["size_bytes"]
                        and target.is_file()
                        and not target.is_symlink()
                        and target.stat().st_size == row["size_bytes"]
                        and _sha256(target) == row["sha256"]
                    )
                    if not reusable:
                        _copy_verified(source, target, row["sha256"])
                    destination_digest = _sha256(target)
                    state = "verified"
                else:
                    if target.exists() or target.is_symlink():
                        target.unlink()
                    _reference(source, target)
                    destination_digest = None
                    state = "linked"
                progress[source_key] = {
                    "source_id": row["source_id"],
                    "recorded_path": row["recorded_path"],
                    "resolved_path": row["resolved_path"],
                    "media_path": row["media_path"],
                    "size_bytes": row["size_bytes"],
                    "source_sha256": row["sha256"],
                    "destination_sha256": destination_digest,
                    "state": state,
                }
                _write_json(
                    ledger_path,
                    _progress_ledger(manifest, progress, attempts),
                )
                completed_sources.add(source_key)
                source_paths.add(source)
            print(f"[{index}/{total}] {row['label']}", flush=True)

        if options["highlights"]:
            highlighted = [
                row for row in rows if row["decision"] == "pick"
            ]
            _write_members(
                pending / "Selections" / "Highlights" / "members.csv",
                highlighted,
            )

        if options["matches"] and matches:
            by_match: dict[int, list[dict]] = {}
            for row in rows:
                by_match.setdefault(int(matches[row["label"]]), []).append(row)
            for match, members in sorted(by_match.items()):
                name = "Between matches" if match == 0 else f"Match {match:02d}"
                _write_members(
                    pending / "Selections" / "By match" / name / "members.csv",
                    members,
                )

        if options["confirmed_tags"]:
            by_tag: dict[str, list[dict]] = {}
            for row in rows:
                for tag in row["organization_tags"]:
                    by_tag.setdefault(tag, []).append(row)
            for tag, members in sorted(by_tag.items()):
                _write_members(
                    pending / "Selections" / "Confirmed tags" / tag / "members.csv",
                    members,
                )

        event = manifest["event"]
        csv_name = f"{event}-clip-map-v{export_clipmap.CONTRACT_VERSION}.csv"
        json_name = f"{event}-edit-plan-v{export_clipmap.CONTRACT_VERSION}.json"
        _write_text(pending / csv_name, export_clipmap.to_csv(export_rows))
        _write_text(
            pending / json_name,
            json.dumps(export_clipmap.to_edit_plan(export_rows, event), indent=2) + "\n",
        )

        keeps = sum(1 for row in rows if row["decision"] == "keep")
        highlights = sum(1 for row in rows if row["decision"] == "pick")
        rejects = sum(1 for row in export_rows if row.get("_decision") == "reject")
        included_groups = [
            name
            for enabled, name in (
                (options["highlights"], "Highlights"),
                (options["matches"] and bool(matches), "By match"),
                (options["confirmed_tags"], "Confirmed tags"),
            )
            if enabled
        ]
        consequence = (
            "Media entries are symbolic references to the recorded source paths. "
            "Those source folders must remain mounted on this Mac."
            if manifest["mode"] == "local"
            else "Media contains verified copies of the original source files."
        )
        readme = (
            f"{event} editor handoff\n\n"
            f"Package ID: {manifest['package_id']}\n"
            f"Completed: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\n"
            f"Mode: {'same-Mac source references' if manifest['mode'] == 'local' else 'portable verified media copy'}\n"
            f"Package path: {root}\n"
            f"{consequence}\n\n"
            f"Media: {len(rows)} ({keeps} Keep + {highlights} Highlight)\n"
            f"Unique original files: {len(progress)}\n"
            f"Decision maps: {len(export_rows)} reviewed rows, including {rejects} Reject records.\n"
            "Reject records do not add rejected media. Undecided clips are absent.\n"
            f"Interchange version: {manifest['interchange_version']}.\n"
            f"Organization: {', '.join(included_groups) if included_groups else 'none'}.\n"
            "Organization members.csv files point to Media and never duplicate source bytes.\n"
            "Confirmed tags are operator-authored only; detector-only hints are excluded.\n\n"
            f"Interchange: {csv_name}, {json_name}, and this README.\n"
            "Recorded sources were not changed. Rebuilds create a new versioned package.\n"
            "This package is not an assembled timeline or an editor project. "
            "Nothing was uploaded, sent, opened by, or received by another editor.\n"
            "\nRecorded source locations:\n"
            + "".join(f"- {path}\n" for path in sorted({p.parent for p in source_paths}))
        )
        _write_text(pending / "README.txt", readme)

        artifact_digests = {
            path.relative_to(pending).as_posix(): _sha256(path)
            for path in sorted(pending.rglob("*"))
            if path.is_file()
            and not path.is_symlink()
            and path.name != ".handoff-progress.json"
            and "Media" not in path.relative_to(pending).parts[:1]
        }

        final_manifest = {
            **manifest,
            "input_manifest": manifest,
            "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "media": {
                "total": len(rows),
                "unique_files": len(progress),
                "keep": keeps,
                "highlight": highlights,
                "verified": manifest["mode"] == "portable",
            },
            "decision_inputs": manifest["decision_rows"],
            "decision_rows": len(export_rows),
            "reject_rows": rejects,
            "files": {"csv": csv_name, "json": json_name, "readme": "README.txt"},
            "progress": progress,
            "artifact_digests": artifact_digests,
        }
        _write_json(pending / "handoff-manifest.json", final_manifest)

        required = [
            pending / "Media",
            pending / csv_name,
            pending / json_name,
            pending / "README.txt",
            pending / "handoff-manifest.json",
        ]
        missing = [str(path) for path in required if not path.exists()]
        if missing:
            raise OSError(
                "handoff package validation failed; missing: " + ", ".join(missing)
            )
        if len([path for path in (pending / "Media").rglob("*")
                if path.is_file() or path.is_symlink()]) != len(progress):
            raise OSError("handoff package media count failed final validation")
        validate_completed_package(
            pending, manifest, allow_progress_ledger=True
        )
        ledger_path.unlink(missing_ok=True)
        _fsync_directory(pending)
        _durable_tree(pending)
        if root.exists():
            raise FileExistsError(
                f"allocated handoff package path already exists: {root}"
            )
        pending.rename(root)
        _fsync_directory(destination)
        validate_completed_package(root, manifest)
    except Exception:
        raise

    print(
        f"handoff -> {root} · {len(rows)} media · {len(export_rows)} decisions",
        flush=True,
    )
    return root


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", type=Path, default=DB_DEFAULT)
    parser.add_argument("--event")
    parser.add_argument("--mode", choices=("local", "portable"), default="local")
    parser.add_argument("--dest", type=Path)
    parser.add_argument("--package-name")
    parser.add_argument("--job-manifest")
    parser.add_argument("--job-id", type=int)
    parser.add_argument("--manifest-digest")
    parser.add_argument("--omit-highlights", dest="include_highlights", action="store_false")
    parser.add_argument("--omit-matches", dest="include_matches", action="store_false")
    parser.add_argument("--omit-tags", dest="include_tags", action="store_false")
    parser.set_defaults(include_highlights=True, include_matches=True, include_tags=True)
    build(parser.parse_args())


if __name__ == "__main__":
    main()
