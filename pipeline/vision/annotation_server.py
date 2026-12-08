#!/usr/bin/env python3
"""Loopback-only server for the private Film Room Vision annotation pilot."""

from __future__ import annotations

import argparse
import fcntl
import json
import mimetypes
import os
import posixpath
import tempfile
from collections import defaultdict
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qs, urlparse


ROOT = Path(__file__).resolve().parents[2]
STATIC_ROOT = ROOT / "research" / "vision-annotation-prototype"
LOOPBACK_HOSTS = {"127.0.0.1", "::1", "localhost"}
VALID_LABELS = {"person", "volleyball"}
VALID_STATUSES = {"unreviewed", "annotated", "verified", "needs-adjudication"}
VALID_ROLES = {"annotate", "verify"}
MAX_BODY_BYTES = 2 * 1024 * 1024


def atomic_json(
    path: Path,
    document: object,
    *,
    overwrite: bool = True,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            json.dump(document, handle, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
            temporary = Path(handle.name)
        if overwrite:
            os.replace(temporary, path)
        else:
            os.link(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def within(root: Path, path: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def require_string(value, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


def same_loopback_origin(host: str, origin: str | None) -> bool:
    if not origin:
        return False
    parsed_host = urlparse(f"//{host}")
    parsed_origin = urlparse(origin)
    return (
        parsed_host.hostname in LOOPBACK_HOSTS
        and parsed_origin.scheme == "http"
        and parsed_origin.hostname == parsed_host.hostname
        and parsed_origin.port == parsed_host.port
    )


def validate_bbox(bbox: object) -> None:
    if not isinstance(bbox, dict):
        raise ValueError("bbox must be an object")
    if set(bbox) != {"x", "y", "width", "height"}:
        raise ValueError("bbox must contain x, y, width, and height")
    values = {}
    for name in ("x", "y", "width", "height"):
        value = bbox[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"bbox.{name} must be numeric")
        values[name] = float(value)
    if not 0 <= values["x"] <= 1 or not 0 <= values["y"] <= 1:
        raise ValueError("bbox origin must be normalized")
    if not 0 < values["width"] <= 1 or not 0 < values["height"] <= 1:
        raise ValueError("bbox size must be positive and normalized")
    if values["x"] + values["width"] > 1.000001:
        raise ValueError("bbox extends beyond the frame width")
    if values["y"] + values["height"] > 1.000001:
        raise ValueError("bbox extends beyond the frame height")


def validate_annotation(
    candidate: object,
    current: dict,
    frame: dict,
    role: str,
    actor: str,
) -> dict:
    if not isinstance(candidate, dict):
        raise ValueError("annotation must be an object")
    if candidate.get("revision") != current.get("revision"):
        raise ValueError("annotation revision is stale; reload before saving")
    immutable = ("schema_version", "dataset_id", "frame_id", "split", "event_alias", "source")
    for name in immutable:
        if candidate.get(name) != current.get(name):
            raise ValueError(f"{name} is immutable")
    expected_identity = {
        "schema_version": frame.get("schema_version"),
        "dataset_id": frame.get("dataset_id"),
        "frame_id": frame["frame_id"],
        "split": frame["split"],
        "event_alias": frame["event_alias"],
        "source": {
            "clip_id": frame["clip_id"],
            "phase": frame["phase"],
            "time_s": frame["time_s"],
            "frame_sha256": frame["frame_sha256"],
            "width": frame["width"],
            "height": frame["height"],
        },
    }
    for name, expected in expected_identity.items():
        if expected is None:
            continue
        if current.get(name) != expected or candidate.get(name) != expected:
            raise ValueError(f"{name} does not match the private manifest identity")
    if current.get("review", {}).get("status") == "verified":
        raise ValueError("verified annotations are read-only")

    objects = candidate.get("objects")
    if not isinstance(objects, list):
        raise ValueError("objects must be an array")
    object_ids: set[str] = set()
    for item in objects:
        if not isinstance(item, dict):
            raise ValueError("each object must be an object")
        if set(item) != {"id", "label", "bbox", "provenance"}:
            raise ValueError(
                "saved human objects may contain only id, label, bbox, and provenance"
            )
        object_id = require_string(item.get("id"), "object.id")
        if object_id in object_ids:
            raise ValueError(f"duplicate object id: {object_id}")
        object_ids.add(object_id)
        if item.get("label") not in VALID_LABELS:
            raise ValueError("object.label must be person or volleyball")
        validate_bbox(item.get("bbox"))
        if item.get("provenance") not in {"human", "machine-suggestion"}:
            raise ValueError("object.provenance is invalid")
        if item.get("provenance") == "machine-suggestion":
            raise ValueError("unreviewed machine suggestions cannot be saved as labels")

    no_ball = candidate.get("no_volleyball_visible")
    if not isinstance(no_ball, bool):
        raise ValueError("no_volleyball_visible must be boolean")
    if no_ball and any(item["label"] == "volleyball" for item in objects):
        raise ValueError("a no-volleyball frame cannot contain a volleyball box")

    review = candidate.get("review")
    if not isinstance(review, dict) or review.get("status") not in VALID_STATUSES:
        raise ValueError("review status is invalid")
    required_checks = (
        "source_use_authorized",
        "small_background_people_checked",
        "ball_lookalikes_checked",
    )
    for name in required_checks:
        if not isinstance(review.get(name), bool):
            raise ValueError(f"review.{name} must be boolean")
    if review["status"] in {"annotated", "verified"} and not all(
        review[name] for name in required_checks
    ):
        raise ValueError("all review checks are required before saving")

    output = json.loads(json.dumps(candidate))
    output["revision"] = int(current["revision"]) + 1
    now = datetime.now(timezone.utc).isoformat()
    if role == "annotate":
        if review["status"] == "verified":
            raise ValueError("annotation mode cannot independently verify a frame")
        output["review"]["status"] = (
            "needs-adjudication"
            if review["status"] == "needs-adjudication"
            else "annotated"
        )
        output["review"]["annotator"] = actor
        output["review"]["annotated_at"] = now
        output["review"].pop("verifier", None)
        output["review"].pop("verified_at", None)
    elif role == "verify":
        annotator = require_string(current.get("review", {}).get("annotator"), "annotator")
        if annotator == actor:
            raise ValueError("independent verifier must differ from the annotator")
        if current.get("review", {}).get("status") not in {
            "annotated",
            "needs-adjudication",
        }:
            raise ValueError("frame must be annotated before independent verification")
        output["review"]["status"] = (
            "needs-adjudication"
            if review["status"] == "needs-adjudication"
            else "verified"
        )
        output["review"]["annotator"] = annotator
        output["review"]["annotated_at"] = current["review"].get("annotated_at")
        output["review"]["verifier"] = actor
        if output["review"]["status"] == "verified":
            output["review"]["verified_at"] = now
        else:
            output["review"].pop("verified_at", None)
    else:
        raise ValueError("invalid server role")

    # Reassert manifest identity even if the annotation stub was tampered with.
    if output["frame_id"] != frame["frame_id"]:
        raise ValueError("frame identity does not match the private manifest")
    return output


class DatasetStore:
    def __init__(self, dataset_root: Path, role: str, actor: str):
        self.root = dataset_root.resolve()
        self.role = role
        self.actor = actor
        self.manifest_path = self.root / "manifest.json"
        self.lock_path = self.root / ".annotation-write.lock"
        self.write_lock = Lock()
        if not self.manifest_path.is_file():
            raise ValueError(f"missing dataset manifest: {self.manifest_path}")
        self.manifest = read_json(self.manifest_path)
        self.frames = {}
        for frame in self.manifest.get("frames", []):
            frame_id = require_string(frame.get("frame_id"), "frame_id")
            if frame_id in self.frames:
                raise ValueError(f"duplicate manifest frame: {frame_id}")
            for path_key in ("image_path", "annotation_path"):
                path = self.root / require_string(frame.get(path_key), path_key)
                if not within(self.root, path):
                    raise ValueError(f"manifest {path_key} escapes dataset root")
            self.frames[frame_id] = frame

    def frame(self, frame_id: str) -> dict:
        try:
            return self.frames[frame_id]
        except KeyError as error:
            raise KeyError(f"unknown frame: {frame_id}") from error

    def image_path(self, frame_id: str) -> Path:
        path = self.root / self.frame(frame_id)["image_path"]
        if not path.is_file() or not within(self.root, path):
            raise FileNotFoundError(frame_id)
        return path

    def annotation_path(self, frame_id: str) -> Path:
        path = self.root / self.frame(frame_id)["annotation_path"]
        if not path.is_file() or not within(self.root, path):
            raise FileNotFoundError(frame_id)
        return path

    def annotation(self, frame_id: str) -> dict:
        return read_json(self.annotation_path(frame_id))

    def save(self, frame_id: str, candidate: object) -> dict:
        with self.write_lock:
            with self.lock_path.open("a+", encoding="utf-8") as lock:
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
                try:
                    frame = dict(self.frame(frame_id))
                    frame["schema_version"] = self.manifest.get("schema_version", 1)
                    frame["dataset_id"] = self.manifest.get("dataset_id")
                    current = self.annotation(frame_id)
                    validated = validate_annotation(
                        candidate,
                        current,
                        frame,
                        self.role,
                        self.actor,
                    )
                    atomic_json(self.annotation_path(frame_id), validated)
                finally:
                    fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
        return validated

    def dataset_payload(self, status: str | None = None, split: str | None = None) -> dict:
        rows = []
        counts = defaultdict(int)
        split_counts = defaultdict(int)
        for frame in self.manifest["frames"]:
            annotation = self.annotation(frame["frame_id"])
            current_status = annotation["review"]["status"]
            counts[current_status] += 1
            split_counts[frame["split"]] += 1
            if status and current_status != status:
                continue
            if split and frame["split"] != split:
                continue
            rows.append(
                {
                    "frame_id": frame["frame_id"],
                    "split": frame["split"],
                    "event_alias": frame["event_alias"],
                    "clip_id": frame["clip_id"],
                    "phase": frame["phase"],
                    "time_s": frame["time_s"],
                    "width": frame["width"],
                    "height": frame["height"],
                    "status": current_status,
                    "object_count": len(annotation["objects"]),
                    "image_url": f"/api/frame/{frame['frame_id']}",
                }
            )
        return {
            "dataset_id": self.manifest["dataset_id"],
            "production_cutover_eligible": False,
            "role": self.role,
            "actor": self.actor,
            "counts": dict(counts),
            "split_counts": dict(split_counts),
            "frames": rows,
        }


class AnnotationHandler(BaseHTTPRequestHandler):
    server_version = "FilmRoomVisionLab/1"

    @property
    def store(self) -> DatasetStore:
        return self.server.store  # type: ignore[attr-defined]

    def log_message(self, format: str, *args) -> None:
        print(f"[vision-lab] {self.address_string()} {format % args}", flush=True)

    def send_json(self, document: object, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = (json.dumps(document, indent=2) + "\n").encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_security_headers()
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path: Path, content_type: str | None = None) -> None:
        body = path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header(
            "Content-Type",
            content_type or mimetypes.guess_type(path.name)[0] or "application/octet-stream",
        )
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_security_headers()
        self.end_headers()
        self.wfile.write(body)

    def send_security_headers(self) -> None:
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'self'; style-src 'self'; "
            "img-src 'self' data:; connect-src 'self'; base-uri 'none'; "
            "frame-ancestors 'none'",
        )

    def send_problem(self, status: HTTPStatus, message: str) -> None:
        self.send_json({"error": message}, status)

    def require_local_request(self, mutation: bool = False) -> bool:
        host = self.headers.get("Host", "")
        parsed_host = urlparse(f"//{host}")
        if parsed_host.hostname not in LOOPBACK_HOSTS:
            self.send_problem(HTTPStatus.MISDIRECTED_REQUEST, "loopback Host required")
            return False
        origin = self.headers.get("Origin")
        if mutation and not same_loopback_origin(host, origin):
            self.send_problem(HTTPStatus.FORBIDDEN, "exact same-origin Origin required")
            return False
        return True

    def do_GET(self) -> None:
        if not self.require_local_request():
            return
        parsed = urlparse(self.path)
        try:
            if parsed.path == "/api/dataset":
                query = parse_qs(parsed.query)
                status = query.get("status", [None])[0]
                split = query.get("split", [None])[0]
                if status and status not in VALID_STATUSES:
                    raise ValueError("invalid status filter")
                if split and split not in {"train", "validation", "test"}:
                    raise ValueError("invalid split filter")
                self.send_json(self.store.dataset_payload(status=status, split=split))
                return
            if parsed.path.startswith("/api/frame/"):
                frame_id = parsed.path.removeprefix("/api/frame/")
                self.send_file(self.store.image_path(frame_id), "image/jpeg")
                return
            if parsed.path.startswith("/api/annotation/"):
                frame_id = parsed.path.removeprefix("/api/annotation/")
                self.send_json(self.store.annotation(frame_id))
                return
            if parsed.path in {"/", "/index.html"}:
                self.send_file(STATIC_ROOT / "index.html", "text/html; charset=utf-8")
                return
            relative = posixpath.normpath(parsed.path.lstrip("/"))
            static_path = STATIC_ROOT / relative
            if not within(STATIC_ROOT, static_path) or not static_path.is_file():
                raise FileNotFoundError(parsed.path)
            self.send_file(static_path)
        except (KeyError, FileNotFoundError) as error:
            self.send_problem(HTTPStatus.NOT_FOUND, str(error))
        except ValueError as error:
            self.send_problem(HTTPStatus.BAD_REQUEST, str(error))

    def do_PUT(self) -> None:
        if not self.require_local_request(mutation=True):
            return
        parsed = urlparse(self.path)
        if not parsed.path.startswith("/api/annotation/"):
            self.send_problem(HTTPStatus.NOT_FOUND, "unknown endpoint")
            return
        frame_id = parsed.path.removeprefix("/api/annotation/")
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_BODY_BYTES:
                raise ValueError("annotation body size is invalid")
            candidate = json.loads(self.rfile.read(length))
            self.send_json(self.store.save(frame_id, candidate))
        except KeyError as error:
            self.send_problem(HTTPStatus.NOT_FOUND, str(error))
        except (ValueError, json.JSONDecodeError) as error:
            self.send_problem(HTTPStatus.BAD_REQUEST, str(error))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--role", choices=sorted(VALID_ROLES), required=True)
    parser.add_argument("--actor", required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8766)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.host not in LOOPBACK_HOSTS:
        raise SystemExit("Film Room Vision Lab may bind only to loopback")
    actor = require_string(args.actor, "actor")
    store = DatasetStore(args.dataset_root, args.role, actor)
    server = ThreadingHTTPServer((args.host, args.port), AnnotationHandler)
    server.store = store  # type: ignore[attr-defined]
    host, port = server.server_address[:2]
    print(
        f"Film Room Vision Lab: http://{host}:{port}/ "
        f"({args.role} as {actor}; {len(store.frames)} frames)",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
