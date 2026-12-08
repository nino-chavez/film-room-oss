#!/usr/bin/env python3
"""Security and human-boundary tests for the local annotation server."""

from __future__ import annotations

import importlib.util
import json
import tempfile
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "pipeline" / "vision" / "annotation_server.py"


def load_module():
    spec = importlib.util.spec_from_file_location("annotation_server", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(module)
    return module


def write_json(path: Path, document: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


def fixture(root: Path) -> tuple[str, dict]:
    frame_id = "frv-" + "a" * 20
    frame = {
        "frame_id": frame_id,
        "split": "train",
        "event_alias": "event-train-01",
        "clip_id": "CLIP-001",
        "phase": "apex",
        "time_s": 1.0,
        "image_path": f"images/train/{frame_id}.jpg",
        "annotation_path": f"annotations/train/{frame_id}.json",
        "frame_sha256": "b" * 64,
        "width": 720,
        "height": 1280,
    }
    write_json(
        root / "manifest.json",
        {
            "dataset_id": "film-room-owned-court-pilot-v1",
            "production_cutover_eligible": False,
            "frames": [frame],
        },
    )
    image = root / frame["image_path"]
    image.parent.mkdir(parents=True, exist_ok=True)
    image.write_bytes(b"fake-jpeg")
    annotation = {
        "schema_version": 1,
        "dataset_id": "film-room-owned-court-pilot-v1",
        "frame_id": frame_id,
        "revision": 0,
        "split": "train",
        "event_alias": "event-train-01",
        "source": {
            "clip_id": "CLIP-001",
            "phase": "apex",
            "time_s": 1.0,
            "frame_sha256": "b" * 64,
            "width": 720,
            "height": 1280,
        },
        "objects": [],
        "no_volleyball_visible": True,
        "review": {
            "status": "unreviewed",
            "source_use_authorized": True,
            "small_background_people_checked": False,
            "ball_lookalikes_checked": False,
        },
    }
    write_json(root / frame["annotation_path"], annotation)
    return frame_id, annotation


def expect_error(callable_, message: str) -> None:
    try:
        callable_()
    except ValueError as error:
        assert message in str(error), str(error)
    else:
        raise AssertionError(f"expected error containing {message!r}")


def main() -> None:
    module = load_module()
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        frame_id, annotation = fixture(root)
        annotator = module.DatasetStore(root, "annotate", "human-a")
        assert annotator.dataset_payload()["counts"] == {"unreviewed": 1}

        candidate = json.loads(json.dumps(annotation))
        candidate["review"]["status"] = "annotated"
        candidate["review"]["small_background_people_checked"] = True
        candidate["review"]["ball_lookalikes_checked"] = True
        candidate["objects"] = [
            {
                "id": "person-1",
                "label": "person",
                "bbox": {"x": 0.1, "y": 0.1, "width": 0.2, "height": 0.5},
                "provenance": "human",
            }
        ]
        saved = annotator.save(frame_id, candidate)
        assert saved["review"]["status"] == "annotated"
        assert saved["review"]["annotator"] == "human-a"
        assert saved["revision"] == 1

        expect_error(
            lambda: annotator.save(frame_id, candidate),
            "revision is stale",
        )

        verifier_same = module.DatasetStore(root, "verify", "human-a")
        expect_error(
            lambda: verifier_same.save(frame_id, saved),
            "must differ",
        )
        verifier = module.DatasetStore(root, "verify", "human-b")
        verified = verifier.save(frame_id, saved)
        assert verified["review"]["status"] == "verified"
        assert verified["review"]["verifier"] == "human-b"
        assert verified["revision"] == 2
        expect_error(
            lambda: verifier.save(frame_id, verified),
            "read-only",
        )

        invalid = json.loads(json.dumps(saved))
        invalid["objects"][0]["bbox"]["width"] = 1.0
        expect_error(
            lambda: module.validate_annotation(
                invalid,
                saved,
                verifier.frame(frame_id),
                "verify",
                "human-c",
            ),
            "beyond",
        )

        suggestion = json.loads(json.dumps(saved))
        suggestion["objects"][0]["provenance"] = "machine-suggestion"
        expect_error(
            lambda: module.validate_annotation(
                suggestion,
                saved,
                verifier.frame(frame_id),
                "verify",
                "human-c",
            ),
            "cannot be saved",
        )

        escaped = json.loads((root / "manifest.json").read_text())
        escaped["frames"][0]["image_path"] = "../../private.jpg"
        write_json(root / "manifest.json", escaped)
        expect_error(
            lambda: module.DatasetStore(root, "annotate", "human-a"),
            "escapes",
        )

    assert module.same_loopback_origin(
        "127.0.0.1:8766",
        "http://127.0.0.1:8766",
    )
    assert not module.same_loopback_origin(
        "127.0.0.1:8766",
        "http://localhost:8766",
    )
    assert not module.same_loopback_origin("127.0.0.1:8766", None)

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        frame_id, annotation = fixture(root)
        annotation["source"]["clip_id"] = "TAMPERED"
        write_json(
            root / f"annotations/train/{frame_id}.json",
            annotation,
        )
        store = module.DatasetStore(root, "annotate", "human-a")
        expect_error(
            lambda: store.save(frame_id, annotation),
            "private manifest identity",
        )

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        frame_id, annotation = fixture(root)
        candidate = json.loads(json.dumps(annotation))
        candidate["review"]["status"] = "annotated"
        candidate["review"]["small_background_people_checked"] = True
        candidate["review"]["ball_lookalikes_checked"] = True

        class QuietHandler(module.AnnotationHandler):
            def log_message(self, format: str, *args) -> None:
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
        server.store = module.DatasetStore(root, "annotate", "human-a")
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        port = server.server_address[1]
        url = f"http://127.0.0.1:{port}/api/annotation/{frame_id}"

        def put(origin: str | None):
            headers = {"Content-Type": "application/json"}
            if origin:
                headers["Origin"] = origin
            request = urllib.request.Request(
                url,
                method="PUT",
                headers=headers,
                data=json.dumps(candidate).encode(),
            )
            return urllib.request.urlopen(request)

        try:
            for origin in (None, f"http://localhost:{port}"):
                try:
                    put(origin)
                except urllib.error.HTTPError as error:
                    assert error.code == 403
                else:
                    raise AssertionError("cross-origin annotation write was accepted")
            with put(f"http://127.0.0.1:{port}") as response:
                assert response.status == 200
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    print("Film Room Vision annotation server: PASS")


if __name__ == "__main__":
    main()
