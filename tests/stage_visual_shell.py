#!/usr/bin/env python3
"""Stage the transformed release UI for browser audit.

This helper is never package evidence. It reuses the production transformation,
copies the exact release-profile files by default, and writes an unmistakable
non-release marker into the output. ``--omit-sample`` exists only to preserve the
separate sample-omitting packaged-shell audit artifact.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
STAGE_SCRIPT = ROOT / "apps/shell/scripts/stage-release.py"
PROFILE_PATH = ROOT / "apps/shell/release-profile.yml"


def load_stage_module():
    spec = importlib.util.spec_from_file_location("filmroom_stage_release", STAGE_SCRIPT)
    if spec is None or spec.loader is None:
        raise SystemExit(f"could not load {STAGE_SCRIPT}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def stage_visual_shell(destination: Path, *, omit_sample: bool = False) -> dict:
    destination = destination.resolve()
    if destination.exists() and any(destination.iterdir()):
        raise SystemExit(f"visual shell destination must be empty: {destination}")
    destination.mkdir(parents=True, exist_ok=True)

    profile = yaml.safe_load(PROFILE_PATH.read_text(encoding="utf-8"))
    source_root = ROOT / profile["source"]
    release = load_stage_module()
    copied: list[str] = []
    omitted: list[str] = []

    for rel in profile["files"]:
        release.copy_file(source_root / rel, destination / rel)
        copied.append(rel)
    for directory, patterns in profile["directories"].items():
        for pattern in patterns:
            matches = sorted((source_root / directory).glob(pattern))
            if directory == "sample" and omit_sample:
                omitted.append(f"{directory}/{pattern}")
                continue
            if not matches:
                expected = f"{directory}/{pattern}"
                raise SystemExit(f"visual shell missing required release asset: {expected}")
            for source in matches:
                target = destination / directory / source.name
                release.copy_file(source, target)
                copied.append(str(target.relative_to(destination)))
    copied.extend(release.copy_support_files(destination))

    app = (destination / "app.html").read_text(encoding="utf-8")
    assert "FILMROOM_RELEASE_PROFILE = true" in app
    assert release.START not in app and release.END not in app
    # Run the production verifier against this audit tree as well. It checks
    # forbidden paths/text, Python imports, the job allowlist, and release
    # transformation. The audit app may explicitly omit only sample media.
    release.STAGING = destination
    release.verify()
    marker = {
        "status": "AUDIT-ONLY-NOT-A-RELEASE-ARTIFACT",
        "profile": (
            "release-transform-with-explicit-sample-omission"
            if omit_sample else "exact-release-transform"
        ),
        "omitted": omitted,
        "sample_included": not omit_sample,
        "copied_file_count": len(copied),
    }
    (destination / "VISUAL-AUDIT-NOT-RELEASE.json").write_text(
        json.dumps(marker, indent=2) + "\n", encoding="utf-8"
    )
    return marker


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", required=True, type=Path)
    parser.add_argument("--omit-sample", action="store_true",
                        help="omit the sample only for the non-release audit app")
    args = parser.parse_args()
    marker = stage_visual_shell(args.destination, omit_sample=args.omit_sample)
    print(json.dumps(marker, sort_keys=True))


if __name__ == "__main__":
    main()
