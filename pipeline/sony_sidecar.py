#!/usr/bin/env python3
"""Sony NonRealTimeMeta sidecar reader (F17) — the capture facts the camera
already wrote down.

  python3 sony_sidecar.py <dir-or-file>        # what the sidecars say

Every Sony clip lands with a `<label>M01.XML` beside it holding the moment of
capture, the body, the lens, and the recording format. The pipeline has been
ingesting the MP4s and dropping that file on the floor since day one, then
paying for it later: shot_date is typed by the operator per event, and nothing
knows which clips came from the same block on the same court.

TWO THINGS THIS FILE REFUSES TO DO:

1. It does not decode the LTC start timecode. The value is BCD-packed and the
   card's own `halfStep` flag makes the frame field ambiguous at 119.88p — a
   decode would be a guess dressed as a fact. The raw values ride in a JSON
   column (the same shape events.payload and jobs.args already use) so a later
   pass can decode them properly against a real camera reference.
2. It does not treat a missing sidecar as a problem. Older cards, other
   cameras, and copies made with an MP4-only filter simply have none — those
   clips keep NULL capture columns, which is the honest record.

FIELD NOTE (2026-07-21): the operator's archive holds selected MP4s only — Sony
XML sidecars stay behind in the card dump. Capture facts therefore have to be
read at INGEST, from the card, or backfilled later by pointing
`filmroom.py backfill-capture` at that dump. Read the sidecar late and it is
already gone.
"""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# Namespaces carry a schema version (…nonRealTimeMeta:ver.2.20) that moves with
# firmware, so every lookup goes by LOCAL tag name — pinning a version string
# would silently stop matching after a camera update.
FIELDS = ("captured_at", "camera_body", "lens", "capture_fps", "capture_timecode")


def _local(tag: str) -> str:
    return tag.rpartition("}")[2]


def sidecar_for(video: Path) -> Path | None:
    """The sidecar Sony writes beside a clip: C2260.MP4 -> C2260M01.XML."""
    for name in (f"{video.stem}M01.XML", f"{video.stem}M01.xml"):
        p = video.with_name(name)
        if p.is_file():
            return p
    return None


def _fps(text: str) -> float | None:
    """'119.88p' / '59.94i' -> float. Anything unrecognized stays None rather
    than guessing a frame rate onto the record."""
    try:
        return float(str(text).rstrip("pPiI"))
    except (TypeError, ValueError):
        return None


def parse(path: Path) -> dict:
    """Capture facts from one sidecar. Missing elements yield None — a partial
    sidecar fills what it has and leaves the rest blank."""
    out = {k: None for k in FIELDS}
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError):
        return out

    tc = {}
    for el in root.iter():
        tag = _local(el.tag)
        if tag == "CreationDate":
            out["captured_at"] = el.get("value") or None
        elif tag == "Device":
            bits = [el.get("manufacturer"), el.get("modelName")]
            out["camera_body"] = " ".join(b for b in bits if b) or None
        elif tag == "Lens":
            out["lens"] = el.get("modelName") or None
        elif tag == "VideoFrame":
            out["capture_fps"] = _fps(el.get("captureFps"))
        elif tag == "LtcChangeTable":
            tc = {"tc_fps": el.get("tcFps"),
                  "half_step": el.get("halfStep") == "true"}
        elif tag == "LtcChange" and el.get("status") == "increment":
            tc.setdefault("start_raw", el.get("value"))
    if tc.get("start_raw"):
        # raw on purpose — see the module docstring's refusal #1
        out["capture_timecode"] = json.dumps(tc, sort_keys=True)
    return out


def read_for(video: Path) -> dict:
    """Capture facts for a video file, or all-None when it has no sidecar."""
    side = sidecar_for(video)
    return parse(side) if side else {k: None for k in FIELDS}


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__.split("\n\n")[1].strip())
        return 2
    target = Path(sys.argv[1]).expanduser()
    files = (sorted(target.glob("*M01.XML")) if target.is_dir() else [target])
    if not files:
        print(f"no Sony sidecars in {target}")
        return 1
    for f in files:
        d = parse(f)
        print(f"{f.stem.replace('M01', ''):10} {d['captured_at'] or '—':30} "
              f"{d['camera_body'] or '—':18} {d['capture_fps'] or '—':>8} "
              f"{d['lens'] or '—'}")
    print(f"{len(files)} sidecars")
    return 0


if __name__ == "__main__":
    sys.exit(main())
