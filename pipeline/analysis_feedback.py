#!/usr/bin/env python3
"""Local-only analysis feedback and immutable correction packages.

Order feedback and exact-frame observation correction candidates are separate
records. Correction stills live inside SQLite so one transaction either saves
the complete hash-bound candidate or saves nothing. Explicit package creation
publishes one ZIP with a hard-link no-overwrite commit, then records immutable
package membership without changing the saved correction rows.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import sqlite3
import stat
import subprocess
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable


ANALYSIS_IDENTITY_FORMAT = "film-room-analysis-identity-v1"
CORRECTION_FORMAT = "film-room-observation-correction-candidate-v1"
PACKAGE_FORMAT = "film-room-analysis-feedback-package-v1"
ORDER_FORMAT = "film-room-order-feedback-v1"
MAX_FRAME_BYTES = 24 * 1024 * 1024
MAX_NOTE_LENGTH = 240
ORDER_REASONS = ("too-early", "too-late", "explanation-mismatch")
ORDER_SCORE_PROVENANCE = "exp2e_score.py@v1 equal-weights"
ORDER_ERROR_TAGS = (
    "service_error", "serve_receive_error", "player_error",
    "point_on_error", "net_violation", "missed_block",
)
ORDER_OVERRIDE_TAGS = ("humor", "celebration", "lowlight")
CORRECTION_KINDS = (
    "person-missed",
    "volleyball-missed-or-misplaced",
    "pose-not-usable",
)


class FeedbackError(ValueError):
    """A feedback request is unsafe, stale, conflicting, or incomplete."""

    def __init__(self, message: str, *, status: int = 400):
        super().__init__(message)
        self.status = status


def _json_bytes(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def _sha(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _is_sha256(value: object) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _attempt_id(value: object, label: str = "attempt_id") -> str:
    try:
        parsed = uuid.UUID(str(value))
    except (ValueError, TypeError, AttributeError) as error:
        raise FeedbackError(f"{label} must be a UUID") from error
    canonical = str(parsed)
    if str(value) != canonical:
        raise FeedbackError(f"{label} must use canonical lowercase UUID text")
    return canonical


def _note(value: object) -> str:
    text = str(value or "").strip()
    if len(text) > MAX_NOTE_LENGTH:
        raise FeedbackError(f"note must be {MAX_NOTE_LENGTH} characters or fewer")
    return text


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def validate_analysis_identity(value: object) -> tuple[str, str]:
    """Return canonical JSON and digest for one exact analysis execution identity."""
    if not isinstance(value, dict) or set(value) != {
        "format", "engine", "models", "runtime", "sampling", "input"
    }:
        raise FeedbackError("analysis identity has an unsupported shape")
    if value.get("format") != ANALYSIS_IDENTITY_FORMAT:
        raise FeedbackError("analysis identity format is not supported")
    engine = value.get("engine")
    if not isinstance(engine, dict) or set(engine) != {"name", "version", "sha256"}:
        raise FeedbackError("analysis engine identity is incomplete")
    if not all(isinstance(engine.get(key), str) and engine[key].strip()
               for key in ("name", "version")) or not _is_sha256(engine.get("sha256")):
        raise FeedbackError("analysis engine identity is invalid")
    models = value.get("models")
    if not isinstance(models, list) or not models:
        raise FeedbackError("analysis identity must name at least one model artifact")
    roles: set[str] = set()
    for model in models:
        if not isinstance(model, dict) or set(model) != {"role", "name", "sha256"}:
            raise FeedbackError("analysis model identity is incomplete")
        if not all(isinstance(model.get(key), str) and model[key].strip()
                   for key in ("role", "name")) or not _is_sha256(model.get("sha256")):
            raise FeedbackError("analysis model identity is invalid")
        if model["role"] in roles:
            raise FeedbackError("analysis model roles must be unique")
        roles.add(model["role"])
    runtime = value.get("runtime")
    if not isinstance(runtime, dict) or not runtime or not all(
        isinstance(key, str) and key and isinstance(item, str) and item
        for key, item in runtime.items()
    ):
        raise FeedbackError("analysis runtime identity is incomplete")
    sampling = value.get("sampling")
    if not isinstance(sampling, dict) or not sampling or not all(
        isinstance(key, str) and key and isinstance(item, (int, float))
        and not isinstance(item, bool) and item > 0
        for key, item in sampling.items()
    ):
        raise FeedbackError("analysis sampling identity is incomplete")
    input_identity = value.get("input")
    if not isinstance(input_identity, dict) or set(input_identity) != {
        "source_sha256", "proxy_sha256", "proxy_name", "clip_start_s",
        "clip_end_s", "proxy_generation",
    }:
        raise FeedbackError("analysis input identity is incomplete")
    if not _is_sha256(input_identity.get("source_sha256")) or not _is_sha256(
        input_identity.get("proxy_sha256")
    ):
        raise FeedbackError("analysis input hashes are invalid")
    if not isinstance(input_identity.get("proxy_name"), str) or not input_identity[
        "proxy_name"
    ].strip():
        raise FeedbackError("analysis proxy identity is invalid")
    start = input_identity.get("clip_start_s")
    end = input_identity.get("clip_end_s")
    if (
        not isinstance(start, (int, float)) or isinstance(start, bool)
        or not isinstance(end, (int, float)) or isinstance(end, bool)
        or start < 0 or end <= start
    ):
        raise FeedbackError("analysis clip bounds are invalid")
    proxy_generation = input_identity.get("proxy_generation")
    if not isinstance(proxy_generation, dict) or set(proxy_generation) != {
        "name", "sha256"
    } or not isinstance(proxy_generation.get("name"), str) or not proxy_generation[
        "name"
    ].strip() or not _is_sha256(proxy_generation.get("sha256")):
        raise FeedbackError("analysis proxy-generation identity is invalid")
    canonical = _json_bytes(value).decode().strip()
    return canonical, _sha(canonical.encode())


def record_analysis_identity(
    con: sqlite3.Connection, clip_id: int, identity: object
) -> dict:
    canonical, digest = validate_analysis_identity(identity)
    prior = con.execute(
        """SELECT id, identity_json, identity_sha256, created_at
           FROM analysis_identities WHERE clip_id = ? ORDER BY id""",
        (clip_id,),
    ).fetchall()
    for row in prior:
        if row["identity_sha256"] == digest:
            return dict(row)
    if prior:
        raise FeedbackError(
            "this clip already has a different exact analysis identity; "
            "versioned reanalysis is not implemented",
            status=409,
        )
    observations = con.execute(
        """SELECT 1 FROM features WHERE clip_id = ?
           UNION ALL
           SELECT 1 FROM events
           WHERE clip_id = ? AND type IN ('apex', 'post_window', 'play_end')
           LIMIT 1""",
        (clip_id, clip_id),
    ).fetchone()
    if observations:
        raise FeedbackError(
            "this clip has production observations without an exact identity; "
            "they were left unchanged and cannot be rebound",
            status=409,
        )
    con.execute(
        """INSERT INTO analysis_identities
             (clip_id, identity_json, identity_sha256)
           VALUES (?, ?, ?)
           ON CONFLICT(clip_id, identity_sha256) DO NOTHING""",
        (clip_id, canonical, digest),
    )
    row = con.execute(
        """SELECT id, identity_json, identity_sha256, created_at
           FROM analysis_identities
           WHERE clip_id = ? AND identity_sha256 = ?""",
        (clip_id, digest),
    ).fetchone()
    return dict(row)


def latest_analysis_identity(con: sqlite3.Connection, clip_id: int) -> dict:
    row = con.execute(
        """SELECT id, identity_json, identity_sha256, created_at
           FROM analysis_identities WHERE clip_id = ? ORDER BY id DESC LIMIT 1""",
        (clip_id,),
    ).fetchone()
    if not row:
        raise FeedbackError(
            "this clip predates exact analysis-version records; frame reports remain "
            "unavailable until a future versioned reanalysis path can bind new "
            "observations without replacing the existing ones",
            status=409,
        )
    return dict(row)


def _clip_row(con: sqlite3.Connection, label: str) -> sqlite3.Row:
    row = con.execute(
        """SELECT c.id AS clip_id, c.label, c.start_s, c.end_s,
                  s.id AS source_id, s.path AS source_path,
                  s.content_hash AS recorded_source_sha256,
                  s.duration_s AS source_duration_s, s.fps AS source_fps,
                  s.width AS source_width, s.height AS source_height,
                  s.event_name
           FROM clips c JOIN sources s ON s.id = c.source_id
           WHERE c.label = ?""",
        (label,),
    ).fetchone()
    if not row:
        raise FeedbackError("unknown clip", status=404)
    if not row["event_name"]:
        raise FeedbackError("clip has no event identity", status=409)
    return row


def _render_source_frame(row: sqlite3.Row, clip_time_s: float) -> dict:
    # Import lazily so filmroom can import this module for ingest without a cycle.
    from filmroom import content_hash, ffprobe, resolve_stored_path

    duration = float(row["end_s"]) - float(row["start_s"])
    if not 0 <= clip_time_s <= duration:
        raise FeedbackError("frame time must stay inside the selected clip")
    source = resolve_stored_path(row["source_path"])
    if not source.is_file():
        raise FeedbackError("the recorded source clip is unavailable", status=409)
    current_source_sha256 = content_hash(source)
    recorded = row["recorded_source_sha256"]
    if recorded and recorded != current_source_sha256:
        raise FeedbackError(
            "the source clip changed after analysis; no correction was saved",
            status=409,
        )
    probe = None
    fps = float(row["source_fps"] or 0)
    source_duration = float(row["source_duration_s"] or 0)
    if fps <= 0 or source_duration <= 0:
        probe = ffprobe(source)
        fps = float(probe.get("fps") or 30.0)
        source_duration = float(probe["duration_s"])
    source_time = float(row["start_s"]) + clip_time_s
    last_index = max(0, int(source_duration * fps) - 1)
    frame_index = max(0, min(last_index, int(round(source_time * fps))))
    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "info", "-i", str(source),
        "-vf", f"select=eq(n\\,{frame_index}),showinfo", "-frames:v", "1",
        "-fps_mode", "vfr", "-f", "image2pipe", "-vcodec", "png", "pipe:1",
    ]
    result = subprocess.run(command, capture_output=True)
    if result.returncode or not result.stdout:
        detail = result.stderr.decode(errors="replace").strip()[-300:]
        raise FeedbackError(
            f"the local video engine could not render this exact frame{': ' + detail if detail else ''}",
            status=503,
        )
    if len(result.stdout) > MAX_FRAME_BYTES:
        raise FeedbackError("the exact frame exceeds the local safety limit", status=413)
    match = re.search(rb"\bpts_time:([-+0-9.eE]+)", result.stderr)
    frame_time = float(match.group(1)) if match else frame_index / fps
    width = int(row["source_width"] or (probe or {}).get("width") or 0)
    height = int(row["source_height"] or (probe or {}).get("height") or 0)
    return {
        "png": result.stdout,
        "frame_sha256": _sha(result.stdout),
        "source_sha256": current_source_sha256,
        "clip_time_s": clip_time_s,
        "source_time_s": source_time,
        "frame_time_s": frame_time,
        "frame_index": frame_index,
        "width": width,
        "height": height,
    }


def prepare_frame(
    con: sqlite3.Connection,
    label: str,
    clip_time_s: object,
    *,
    frame_provider: Callable[[sqlite3.Row, float], dict] = _render_source_frame,
) -> dict:
    try:
        requested = round(float(clip_time_s), 6)
    except (TypeError, ValueError) as error:
        raise FeedbackError("frame time must be a number") from error
    row = _clip_row(con, str(label))
    identity = latest_analysis_identity(con, row["clip_id"])
    frame = frame_provider(row, requested)
    required = {
        "png", "frame_sha256", "source_sha256", "clip_time_s",
        "source_time_s", "frame_time_s", "frame_index", "width", "height",
    }
    if set(frame) != required or not isinstance(frame["png"], bytes):
        raise FeedbackError("exact-frame provider returned an invalid record", status=500)
    if _sha(frame["png"]) != frame["frame_sha256"] or not _is_sha256(
        frame["source_sha256"]
    ):
        raise FeedbackError("exact-frame hash verification failed", status=500)
    return {
        **frame,
        "clip_id": row["clip_id"],
        "label": row["label"],
        "event_name": row["event_name"],
        "analysis_identity_id": identity["id"],
        "analysis_identity": identity["identity_json"],
        "analysis_sha256": identity["identity_sha256"],
        "correction_format": CORRECTION_FORMAT,
    }


def _correction_request(payload: dict) -> tuple[str, str, list[str], str, float, str, str]:
    attempt = _attempt_id(payload.get("attempt_id"))
    label = str(payload.get("label") or "").strip()
    if not label:
        raise FeedbackError("label is required")
    try:
        clip_time = round(float(payload.get("clip_time_s")), 6)
    except (TypeError, ValueError) as error:
        raise FeedbackError("frame time must be a number") from error
    values = payload.get("corrections")
    if not isinstance(values, list) or not values:
        raise FeedbackError("choose at least one correction")
    corrections = sorted(set(values))
    if len(corrections) != len(values) or any(
        value not in CORRECTION_KINDS for value in corrections
    ):
        raise FeedbackError("correction choices are invalid or duplicated")
    note = _note(payload.get("note"))
    frame_sha = str(payload.get("preview_frame_sha256") or "")
    analysis_sha = str(payload.get("preview_analysis_sha256") or "")
    if not _is_sha256(frame_sha) or not _is_sha256(analysis_sha):
        raise FeedbackError("save requires the exact preview frame and analysis hashes")
    request = {
        "format": CORRECTION_FORMAT,
        "label": label,
        "clip_time_s": clip_time,
        "corrections": corrections,
        "note": note,
        "preview_frame_sha256": frame_sha,
        "preview_analysis_sha256": analysis_sha,
    }
    return attempt, label, corrections, note, clip_time, frame_sha, _sha(_json_bytes(request))


def _correction_document(row: sqlite3.Row | dict) -> dict:
    value = dict(row)
    corrections = json.loads(value["corrections_json"])
    return {
        "id": value["id"],
        "attempt_id": value["attempt_id"],
        "format": value["correction_format"],
        "event_name": value["event_name"],
        "clip_label": value["clip_label"],
        "clip_time_s": value["clip_time_s"],
        "source_time_s": value["source_time_s"],
        "frame_index": value["frame_index"],
        "frame_time_s": value["frame_time_s"],
        "frame": {
            "sha256": value["frame_sha256"],
            "width": value["frame_width"],
            "height": value["frame_height"],
        },
        "source_sha256": value["source_sha256"],
        "analysis_identity_sha256": value["analysis_identity_sha256"],
        "analysis_identity": json.loads(value["analysis_identity_json"]),
        "corrections": corrections,
        "note": value["note"] or "",
        "review_status": value["review_status"],
        "request_sha256": value["request_sha256"],
        "created_at": value["created_at"],
    }


def record_correction(
    con: sqlite3.Connection,
    payload: dict,
    *,
    frame_provider: Callable[[sqlite3.Row, float], dict] = _render_source_frame,
) -> dict:
    attempt, label, corrections, note, clip_time, preview_sha, request_sha = (
        _correction_request(payload)
    )
    existing = con.execute(
        "SELECT * FROM analysis_corrections WHERE attempt_id = ?", (attempt,)
    ).fetchone()
    if existing:
        if existing["request_sha256"] != request_sha:
            raise FeedbackError(
                "that correction attempt was already used for different content",
                status=409,
            )
        return _correction_document(existing)

    frame = prepare_frame(con, label, clip_time, frame_provider=frame_provider)
    if frame["frame_sha256"] != preview_sha:
        raise FeedbackError(
            "the exact frame changed after preview; reopen the correction and try again",
            status=409,
        )
    if frame["analysis_sha256"] != payload.get("preview_analysis_sha256"):
        raise FeedbackError(
            "the analysis version changed after preview; reopen the correction and try again",
            status=409,
        )
    try:
        con.execute(
            """INSERT INTO analysis_corrections
                 (attempt_id, clip_id, analysis_identity_id, event_name, clip_label,
                  clip_time_s, source_time_s, frame_index, frame_time_s,
                  frame_width, frame_height, source_sha256, frame_sha256,
                  frame_png, analysis_identity_json, analysis_identity_sha256,
                  correction_format, corrections_json, note, request_sha256)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                attempt, frame["clip_id"], frame["analysis_identity_id"],
                frame["event_name"], frame["label"], frame["clip_time_s"],
                frame["source_time_s"], frame["frame_index"], frame["frame_time_s"],
                frame["width"], frame["height"], frame["source_sha256"],
                frame["frame_sha256"], frame["png"], frame["analysis_identity"],
                frame["analysis_sha256"], CORRECTION_FORMAT,
                json.dumps(corrections, separators=(",", ":")), note, request_sha,
            ),
        )
        con.commit()
    except Exception:
        con.rollback()
        raise
    saved = con.execute(
        "SELECT * FROM analysis_corrections WHERE attempt_id = ?", (attempt,)
    ).fetchone()
    return _correction_document(saved)


def _ordering_identity(con: sqlite3.Connection, clip_id: int) -> tuple[str, str, int]:
    selected = con.execute(
        """SELECT c.id, s.event_name
           FROM clips c JOIN sources s ON s.id = c.source_id
           WHERE c.id = ?""",
        (clip_id,),
    ).fetchone()
    if not selected or not selected["event_name"]:
        raise FeedbackError("this clip has no event ordering identity", status=409)
    clips = list(con.execute(
        """SELECT c.id, c.label
           FROM clips c JOIN sources s ON s.id = c.source_id
           WHERE s.event_name = ? AND c.origin = 'operator-trigger'""",
        (selected["event_name"],),
    ))
    clips.sort(key=lambda clip: clip["label"].encode("utf-8"))
    inputs: list[dict] = []
    sortable: list[tuple[bool, float, bytes, int]] = []
    for clip in clips:
        rank_rows = [dict(row) for row in con.execute(
            """SELECT value, provenance FROM features
               WHERE clip_id = ? AND name = 'rank' ORDER BY provenance""",
            (clip["id"],),
        )]
        active_rank = next(
            (row["value"] for row in rank_rows
             if row["provenance"] == ORDER_SCORE_PROVENANCE),
            None,
        )
        review = con.execute(
            """SELECT id, decision, decided_at FROM reviews
               WHERE clip_id = ? AND queue = 'reel' ORDER BY id DESC LIMIT 1""",
            (clip["id"],),
        ).fetchone()
        current_review = (
            dict(review) if review and review["decision"] != "undecided" else None
        )
        tags: list[dict] = []
        tag_values: set[str] = set()
        for row in con.execute(
            """SELECT payload, provenance FROM events
               WHERE clip_id = ? AND type = 'action_tag' ORDER BY id""",
            (clip["id"],),
        ):
            try:
                payload = json.loads(row["payload"]) if row["payload"] else {}
            except json.JSONDecodeError:
                payload = {}
            tag = payload.get("tag")
            if isinstance(tag, str) and tag:
                tags.append({"tag": tag, "provenance": row["provenance"]})
                tag_values.add(tag)
        deranked = (
            current_review is None or current_review["decision"] != "pick"
        ) and any(tag in tag_values for tag in ORDER_ERROR_TAGS) and not any(
            tag in tag_values for tag in ORDER_OVERRIDE_TAGS
        )
        inputs.append({
            "clip_id": clip["id"],
            "label": clip["label"],
            "label_utf8_key": clip["label"].encode("utf-8").hex(),
            "rank_inputs": rank_rows,
            "active_rank": active_rank,
            "current_review": current_review,
            "action_tags": tags,
            "deranked": deranked,
        })
        sortable.append((
            deranked,
            float(active_rank) if active_rank is not None else float(2**53 - 1),
            clip["label"].encode("utf-8"),
            clip["id"],
        ))
    ordered_ids = [item[3] for item in sorted(sortable)]
    if clip_id not in ordered_ids:
        raise FeedbackError("this clip is outside the suggested-order event", status=409)
    identity = {
        "format": "film-room-ordering-identity-v2",
        "event_name": selected["event_name"],
        "algorithm": {
            "name": "film-room-direct-review-suggested-v1",
            "rank_provenance": ORDER_SCORE_PROVENANCE,
            "error_tags": list(ORDER_ERROR_TAGS),
            "override_tags": list(ORDER_OVERRIDE_TAGS),
            "tie_breakers": ["deranked", "rank", "label-utf8-bytes"],
        },
        "inputs": inputs,
        "ordered_clip_ids": ordered_ids,
    }
    canonical = _json_bytes(identity).decode().strip()
    return canonical, _sha(canonical.encode()), ordered_ids.index(clip_id) + 1


def record_order_feedback(con: sqlite3.Connection, payload: dict) -> dict:
    attempt = _attempt_id(payload.get("attempt_id"))
    label = str(payload.get("label") or "").strip()
    reason = str(payload.get("reason") or "")
    note = _note(payload.get("note"))
    ordering_mode = str(payload.get("ordering_mode") or "")
    grouping_mode = str(payload.get("grouping_mode") or "")
    displayed_labels = payload.get("displayed_labels")
    observed_position = payload.get("observed_position")
    if not label:
        raise FeedbackError("label is required")
    if reason not in ORDER_REASONS:
        raise FeedbackError("choose one order-feedback reason")
    if ordering_mode != "suggested" or grouping_mode != "none":
        raise FeedbackError(
            "order feedback requires Suggested order with grouping off",
            status=409,
        )
    if (
        not isinstance(displayed_labels, list) or not displayed_labels
        or not all(isinstance(item, str) and item for item in displayed_labels)
        or not isinstance(observed_position, int)
        or isinstance(observed_position, bool)
        or observed_position <= 0
    ):
        raise FeedbackError("displayed suggested-order identity is incomplete")
    request = {
        "format": ORDER_FORMAT,
        "label": label,
        "reason": reason,
        "note": note,
        "ordering_mode": ordering_mode,
        "grouping_mode": grouping_mode,
        "displayed_labels": displayed_labels,
        "observed_position": observed_position,
    }
    request_sha = _sha(_json_bytes(request))
    existing = con.execute(
        "SELECT * FROM analysis_order_feedback WHERE attempt_id = ?", (attempt,)
    ).fetchone()
    if existing:
        if existing["request_sha256"] != request_sha:
            raise FeedbackError(
                "that order-feedback attempt was already used for different content",
                status=409,
            )
        return dict(existing)
    clip = _clip_row(con, label)
    identity_json, identity_sha, position = _ordering_identity(con, clip["clip_id"])
    identity = json.loads(identity_json)
    labels_by_id = {
        item["clip_id"]: item["label"] for item in identity["inputs"]
    }
    canonical_labels = [labels_by_id[item] for item in identity["ordered_clip_ids"]]
    if displayed_labels != canonical_labels or observed_position != position:
        raise FeedbackError(
            "the displayed suggested order changed; reopen order feedback and try again",
            status=409,
        )
    con.execute(
        """INSERT INTO analysis_order_feedback
             (attempt_id, clip_id, event_name, reason, note, observed_position,
              ordering_identity_json, ordering_identity_sha256, request_sha256)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (attempt, clip["clip_id"], clip["event_name"], reason, note, position,
         identity_json, identity_sha, request_sha),
    )
    con.commit()
    return dict(con.execute(
        "SELECT * FROM analysis_order_feedback WHERE attempt_id = ?", (attempt,)
    ).fetchone())


def feedback_state(con: sqlite3.Connection, event_name: str) -> dict:
    event = str(event_name or "").strip()
    if not event:
        raise FeedbackError("event is required")
    known = con.execute(
        "SELECT 1 FROM sources WHERE event_name = ? LIMIT 1", (event,)
    ).fetchone()
    if not known:
        raise FeedbackError("unknown event", status=404)
    ready = con.execute(
        """SELECT c.* FROM analysis_corrections c
           WHERE c.event_name = ?
             AND NOT EXISTS (
               SELECT 1 FROM analysis_feedback_package_items i
               WHERE i.correction_id = c.id
             )
           ORDER BY c.id""",
        (event,),
    ).fetchall()
    records = [_correction_document(row) for row in ready]
    return {
        "contract": "film-room-local-analysis-feedback-v1",
        "event_name": event,
        "order_feedback_count": con.execute(
            "SELECT COUNT(*) AS n FROM analysis_order_feedback WHERE event_name = ?",
            (event,),
        ).fetchone()["n"],
        "total_corrections": con.execute(
            "SELECT COUNT(*) AS n FROM analysis_corrections WHERE event_name = ?",
            (event,),
        ).fetchone()["n"],
        "ready_corrections": records,
        "ready_count": len(records),
        "last_package": (
            dict(row) if (row := con.execute(
                """SELECT package_id, package_path, package_sha256, created_at
                   FROM analysis_feedback_packages WHERE event_name = ?
                   ORDER BY id DESC LIMIT 1""",
                (event,),
            ).fetchone()) else None
        ),
        "automatic_transfer": False,
    }


def _safe_event(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")
    return slug[:48] or "event"


def _zip_bytes(entries: dict[str, bytes]) -> bytes:
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, payload in sorted(entries.items()):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100600 << 16
            archive.writestr(info, payload)
    return output.getvalue()


def _package_entries(rows: list[sqlite3.Row], package_id: str, request_id: str,
                     event_name: str, selection_sha256: str, created_at: str) -> tuple[dict, bytes]:
    correction_docs = [_correction_document(row) for row in rows]
    entries: dict[str, bytes] = {
        "corrections.json": _json_bytes({
            "format": "film-room-observation-correction-candidates-v1",
            "records": correction_docs,
        })
    }
    seen: set[str] = set()
    for row in rows:
        digest = row["frame_sha256"]
        if digest in seen:
            continue
        frame = bytes(row["frame_png"])
        if _sha(frame) != digest:
            raise FeedbackError("a saved correction frame failed its hash check", status=500)
        entries[f"frames/{digest}.png"] = frame
        seen.add(digest)
    inventory = [
        {"path": name, "bytes": len(payload), "sha256": _sha(payload)}
        for name, payload in sorted(entries.items())
    ]
    manifest = {
        "format": PACKAGE_FORMAT,
        "version": 1,
        "package_id": package_id,
        "request_id": request_id,
        "event_name": event_name,
        "selection_sha256": selection_sha256,
        "created_at": created_at,
        "correction_ids": [row["id"] for row in rows],
        "correction_count": len(rows),
        "still_count": len(seen),
        "source_video_included": False,
        "review_decisions_included": False,
        "review_rationales_included": False,
        "order_feedback_included": False,
        "validation_or_locked_test_included": False,
        "automatic_transfer": False,
        "review_status": "pending-local-review",
        "files": inventory,
    }
    manifest_bytes = _json_bytes(manifest)
    entries["manifest.json"] = manifest_bytes
    return manifest, _zip_bytes(entries)


def _read_exact_regular(path: Path, expected: bytes, label: str) -> bytes:
    try:
        metadata = path.lstat()
        if not stat.S_ISREG(metadata.st_mode) or path.is_symlink():
            raise FeedbackError(f"{label} is not a regular file", status=409)
        payload = path.read_bytes()
    except FileNotFoundError:
        raise
    except (OSError, FeedbackError) as error:
        if isinstance(error, FeedbackError):
            raise
        raise FeedbackError(f"{label} could not be read", status=409) from error
    if payload != expected:
        raise FeedbackError(
            f"{label} does not match the exact selected correction bytes",
            status=409,
        )
    return payload


def _validate_recoverable_package(
    target: Path, expected_manifest: dict, expected_payload: bytes
) -> tuple[dict, str]:
    payload = _read_exact_regular(target, expected_payload, "existing package file")
    return expected_manifest, _sha(payload)


def _fsync_directory(path: Path) -> None:
    try:
        descriptor = os.open(path, os.O_RDONLY)
    except OSError:
        if os.name == "nt":
            return
        raise
    try:
        try:
            os.fsync(descriptor)
        except OSError:
            if os.name != "nt":
                raise
    finally:
        os.close(descriptor)


def _remove_linked_pending(
    pending: Path, target: Path, expected_payload: bytes
) -> None:
    try:
        _read_exact_regular(pending, expected_payload, "pending package file")
    except FileNotFoundError:
        return
    try:
        if not os.path.samefile(pending, target):
            raise FeedbackError(
                "pending package file is not the published package link",
                status=409,
            )
        pending.unlink()
        _fsync_directory(target.parent)
    except FileNotFoundError:
        return
    except OSError as error:
        raise FeedbackError("pending package link could not be removed", status=409) from error


def _acquire_package_intent(
    con: sqlite3.Connection, *, event_name: str, selection_sha256: str,
    correction_ids: list[int], incoming_request_id: str, destination: Path,
    created_at: str | None,
) -> dict:
    from filmroom import APP_NAME

    ids_json = json.dumps(correction_ids, separators=(",", ":"))
    package_id = f"feedback-{incoming_request_id}"
    # Derived, so a rename moves it — the second persisted-state consequence of
    # Decision 0067 after serve.SAMPLE_EVENT. Safe, and for a different reason
    # than the sample: this name is computed once, here, and stored on the
    # intent. Every later read takes intent["package_path"] rather than
    # recomputing, so packages published before a rename keep resolving under
    # their old directory while new ones land beside them. Nothing is orphaned
    # or overwritten; an operator just sees two folders in the finished-work
    # folder. Keep the read path reading the stored value.
    root = destination.expanduser().resolve() / f"{APP_NAME} Analysis Feedback"
    target = root / (
        f"film-room-analysis-feedback-{_safe_event(event_name)}-"
        f"{incoming_request_id[:8]}.zip"
    )
    stamp = created_at or _now()
    try:
        con.execute("BEGIN IMMEDIATE")
        request_intent = con.execute(
            "SELECT * FROM analysis_feedback_package_intents WHERE request_id = ?",
            (incoming_request_id,),
        ).fetchone()
        if request_intent and request_intent["selection_sha256"] != selection_sha256:
            raise FeedbackError(
                "that package request was already used for another selection",
                status=409,
            )
        intent = con.execute(
            """SELECT * FROM analysis_feedback_package_intents
               WHERE selection_sha256 = ?""",
            (selection_sha256,),
        ).fetchone()
        if intent:
            if (
                intent["event_name"] != event_name
                or intent["correction_ids_json"] != ids_json
                or intent["package_id"] != f"feedback-{intent['request_id']}"
                or Path(intent["package_path"]).name != (
                    f"film-room-analysis-feedback-{_safe_event(event_name)}-"
                    f"{intent['request_id'][:8]}.zip"
                )
            ):
                raise FeedbackError("saved package intent is inconsistent", status=409)
        else:
            con.execute(
                """INSERT INTO analysis_feedback_package_intents
                     (request_id, event_name, selection_sha256,
                      correction_ids_json, package_id, package_path, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (incoming_request_id, event_name, selection_sha256, ids_json,
                 package_id, str(target), stamp),
            )
            intent = con.execute(
                """SELECT * FROM analysis_feedback_package_intents
                   WHERE request_id = ?""",
                (incoming_request_id,),
            ).fetchone()
        con.commit()
        return dict(intent)
    except Exception:
        con.rollback()
        raise


def _record_package(
    con: sqlite3.Connection, *, manifest: dict, target: Path,
    package_sha256: str, manifest_sha256: str, selection_sha256: str,
) -> dict:
    owns_transaction = not con.in_transaction
    try:
        if owns_transaction:
            con.execute("BEGIN IMMEDIATE")
        existing = con.execute(
            "SELECT * FROM analysis_feedback_packages WHERE request_id = ?",
            (manifest["request_id"],),
        ).fetchone()
        if existing:
            expected = {
                "package_id": manifest["package_id"],
                "event_name": manifest["event_name"],
                "package_path": str(target),
                "package_sha256": package_sha256,
                "manifest_sha256": manifest_sha256,
                "selection_sha256": selection_sha256,
                "created_at": manifest["created_at"],
            }
            if any(existing[key] != value for key, value in expected.items()):
                raise FeedbackError("recorded package conflicts with recovery", status=409)
            members = [row["correction_id"] for row in con.execute(
                """SELECT correction_id FROM analysis_feedback_package_items
                   WHERE package_row_id = ? ORDER BY correction_id""",
                (existing["id"],),
            )]
            if members != manifest["correction_ids"]:
                raise FeedbackError("recorded package membership is incomplete", status=409)
            if owns_transaction:
                con.commit()
            return dict(existing)
        cursor = con.execute(
            """INSERT INTO analysis_feedback_packages
                 (package_id, request_id, event_name, package_path,
                  package_sha256, manifest_sha256, selection_sha256, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (manifest["package_id"], manifest["request_id"], manifest["event_name"],
             str(target), package_sha256, manifest_sha256, selection_sha256,
             manifest["created_at"]),
        )
        con.executemany(
            """INSERT INTO analysis_feedback_package_items
                 (package_row_id, correction_id) VALUES (?, ?)""",
            [(cursor.lastrowid, item) for item in manifest["correction_ids"]],
        )
        if owns_transaction:
            con.commit()
    except Exception:
        if owns_transaction:
            con.rollback()
        raise
    return dict(con.execute(
        "SELECT * FROM analysis_feedback_packages WHERE request_id = ?",
        (manifest["request_id"],),
    ).fetchone())


def create_package(
    con: sqlite3.Connection,
    *,
    event_name: str,
    correction_ids: list[object],
    request_id: object,
    destination: Path,
    created_at: str | None = None,
    after_publish: Callable[[Path], None] | None = None,
) -> dict:
    incoming_request = _attempt_id(request_id, "request_id")
    event = str(event_name or "").strip()
    if not event:
        raise FeedbackError("event is required")
    if not isinstance(correction_ids, list) or not correction_ids:
        raise FeedbackError("choose at least one saved correction")
    try:
        ids = [int(value) for value in correction_ids]
    except (TypeError, ValueError) as error:
        raise FeedbackError("correction IDs must be integers") from error
    if len(ids) != len(set(ids)) or any(value <= 0 for value in ids):
        raise FeedbackError("correction IDs must be unique positive integers")
    rows = con.execute(
        f"SELECT * FROM analysis_corrections WHERE id IN ({','.join('?' for _ in ids)}) "
        "ORDER BY id",
        ids,
    ).fetchall()
    if len(rows) != len(ids) or any(row["event_name"] != event for row in rows):
        raise FeedbackError("package selection contains an unknown or different-event correction")
    selection = {
        "event_name": event,
        "corrections": [
            {"id": row["id"], "request_sha256": row["request_sha256"],
             "frame_sha256": row["frame_sha256"]}
            for row in rows
        ],
    }
    selection_sha = _sha(_json_bytes(selection))
    existing = con.execute(
        "SELECT * FROM analysis_feedback_packages WHERE request_id = ?",
        (incoming_request,),
    ).fetchone()
    if existing:
        if existing["event_name"] != event or existing["selection_sha256"] != selection_sha:
            raise FeedbackError("that package request was already used for another selection", status=409)
        target = Path(existing["package_path"])
        if not target.is_file() or _sha(target.read_bytes()) != existing["package_sha256"]:
            raise FeedbackError("the recorded local package is missing or changed", status=409)
        return {**dict(existing), "recovered": True, "automatic_transfer": False}
    intent = _acquire_package_intent(
        con, event_name=event, selection_sha256=selection_sha,
        correction_ids=[row["id"] for row in rows],
        incoming_request_id=incoming_request, destination=destination,
        created_at=created_at,
    )
    request = intent["request_id"]
    target = Path(intent["package_path"])
    root = target.parent
    root.mkdir(parents=True, exist_ok=True)
    manifest, payload = _package_entries(
        rows, intent["package_id"], request, event, selection_sha,
        intent["created_at"],
    )
    package_sha = _sha(payload)
    pending = root / f".{target.name}.{request}.pending"
    recovered_publication = False
    try:
        con.execute("BEGIN IMMEDIATE")
        existing = con.execute(
            "SELECT * FROM analysis_feedback_packages WHERE request_id = ?",
            (request,),
        ).fetchone()
        if existing:
            if (
                existing["event_name"] != event
                or existing["selection_sha256"] != selection_sha
                or existing["package_path"] != str(target)
            ):
                raise FeedbackError("recorded package conflicts with recovery", status=409)
            if not target.is_file() or _sha(target.read_bytes()) != existing["package_sha256"]:
                raise FeedbackError("the recorded local package is missing or changed", status=409)
            con.commit()
            return {**dict(existing), "recovered": True, "automatic_transfer": False}
        packaged = con.execute(
            f"SELECT correction_id FROM analysis_feedback_package_items "
            f"WHERE correction_id IN ({','.join('?' for _ in ids)})",
            ids,
        ).fetchall()
        if packaged:
            raise FeedbackError(
                "one or more selected corrections are already in a package",
                status=409,
            )

        if target.exists():
            manifest, package_sha = _validate_recoverable_package(
                target, manifest, payload
            )
            _remove_linked_pending(pending, target, payload)
            recovered_publication = True
        else:
            pending_owned = False
            if pending.exists() or pending.is_symlink():
                _read_exact_regular(pending, payload, "pending package file")
            else:
                flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
                flags |= getattr(os, "O_NOFOLLOW", 0)
                try:
                    descriptor = os.open(pending, flags, 0o600)
                except FileExistsError:
                    _read_exact_regular(pending, payload, "pending package file")
                else:
                    pending_owned = True
                    with os.fdopen(descriptor, "wb") as handle:
                        handle.write(payload)
                        handle.flush()
                        os.fsync(handle.fileno())
            try:
                _read_exact_regular(pending, payload, "pending package file")
                try:
                    os.link(pending, target)
                except FileExistsError:
                    _validate_recoverable_package(target, manifest, payload)
                    recovered_publication = True
                _fsync_directory(root)
                _validate_recoverable_package(target, manifest, payload)
                if after_publish:
                    after_publish(target)
            finally:
                if target.exists():
                    _remove_linked_pending(pending, target, payload)
                elif pending_owned:
                    pending.unlink(missing_ok=True)
                    _fsync_directory(root)
        manifest_bytes = _json_bytes(manifest)
        saved = _record_package(
            con, manifest=manifest, target=target, package_sha256=package_sha,
            manifest_sha256=_sha(manifest_bytes), selection_sha256=selection_sha,
        )
        con.commit()
        return {
            **saved, "recovered": recovered_publication,
            "automatic_transfer": False,
        }
    except Exception:
        con.rollback()
        raise
