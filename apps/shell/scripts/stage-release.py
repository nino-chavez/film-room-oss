#!/usr/bin/env python3
"""Build and verify the only pipeline tree permitted inside the release app."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import yaml


SHELL = Path(__file__).resolve().parent.parent
ROOT = SHELL.parent.parent
PROFILE_PATH = SHELL / "release-profile.yml"
PROFILE = yaml.safe_load(PROFILE_PATH.read_text())
SOURCE = ROOT / PROFILE["source"]
STAGING = ROOT / PROFILE["staging"]
START = "FILMROOM_PILOT_START"
END = "FILMROOM_PILOT_END"
TEXT_SUFFIXES = {".py", ".sh", ".html", ".sql", ".json", ".yml", ".yaml", ".txt"}


def strip_pilot_blocks(text: str, source: Path) -> str:
    out: list[str] = []
    inside = False
    starts = ends = 0
    for line in text.splitlines(keepends=True):
        if START in line:
            if inside:
                raise SystemExit(f"nested pilot marker in {source}")
            inside = True
            starts += 1
            continue
        if END in line:
            if not inside:
                raise SystemExit(f"unmatched pilot end in {source}")
            inside = False
            ends += 1
            continue
        if not inside:
            out.append(line)
    if inside or starts != ends:
        raise SystemExit(f"unbalanced pilot markers in {source}")
    staged = "".join(out)
    if source.name == "app.html":
        needle = "const FILMROOM_RELEASE_PROFILE = false;"
        if needle not in staged:
            raise SystemExit("app.html release-profile switch is missing")
        staged = staged.replace(needle, "const FILMROOM_RELEASE_PROFILE = true;", 1)
        dispatch = "const result = FILMROOM_RELEASE_PROFILE ? drawReleasePublish() : drawPilotPublish();"
        if dispatch not in staged:
            raise SystemExit("app.html publish dispatch is missing")
        staged = staged.replace(dispatch, "const result = drawReleasePublish();", 1)
    return staged


def copy_file(source: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if source.suffix.lower() in TEXT_SUFFIXES:
        dest.write_text(strip_pilot_blocks(source.read_text(), source))
    else:
        shutil.copy2(source, dest)


def copy_support_files(destination: Path) -> list[str]:
    """Copy canonical repo resources needed by the self-contained pipeline."""
    copied: list[str] = []
    for source_rel, destination_rel in PROFILE.get("support_files", {}).items():
        target = destination / destination_rel
        copy_file(ROOT / source_rel, target)
        copied.append(str(target.relative_to(destination)))
    return copied


def stage() -> None:
    if STAGING.exists():
        shutil.rmtree(STAGING)
    STAGING.mkdir(parents=True)
    for rel in PROFILE["files"]:
        copy_file(SOURCE / rel, STAGING / rel)
    for directory, patterns in PROFILE["directories"].items():
        for pattern in patterns:
            matches = sorted((SOURCE / directory).glob(pattern))
            if not matches:
                raise SystemExit(
                    f"release profile: required asset pattern has no matches: "
                    f"{directory}/{pattern}"
                )
            for source in matches:
                copy_file(source, STAGING / directory / source.name)
    copy_support_files(STAGING)


def verify() -> None:
    found = {str(path.relative_to(STAGING)) for path in STAGING.rglob("*") if path.is_file()}
    forbidden_paths = set(PROFILE["forbidden_paths"])
    leaked_paths = sorted(path for path in found if Path(path).name in forbidden_paths)
    if leaked_paths:
        raise SystemExit("release profile: forbidden paths: " + ", ".join(leaked_paths))

    leaks: list[str] = []
    forbidden_text = [token.casefold() for token in PROFILE["forbidden_text"]]
    for path in sorted(p for p in STAGING.rglob("*") if p.is_file()):
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        folded = path.read_text(errors="ignore").casefold()
        for token, raw in zip(forbidden_text, PROFILE["forbidden_text"]):
            if token in folded:
                leaks.append(f"{path.relative_to(STAGING)}: {raw}")
    if leaks:
        raise SystemExit("release profile: forbidden text: " + "; ".join(leaks))

    for path in STAGING.rglob("*.py"):
        compile(path.read_text(), str(path), "exec")

    code = "import jobs; print(','.join(sorted(jobs.JOB_TYPES)))"
    result = subprocess.run(
        [sys.executable, "-B", "-c", code],
        cwd=STAGING,
        env={"PATH": str(Path(sys.executable).parent), "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True,
        text=True,
    )
    if result.returncode:
        raise SystemExit("release profile: staged imports failed: " + result.stderr.strip())
    actual_jobs = result.stdout.strip().split(",") if result.stdout.strip() else []
    expected_jobs = sorted(PROFILE["job_allowlist"])
    if actual_jobs != expected_jobs:
        raise SystemExit(f"release profile: jobs {actual_jobs} != allowlist {expected_jobs}")

    app = (STAGING / "app.html").read_text()
    if ("FILMROOM_RELEASE_PROFILE = true" not in app or START in app or END in app
            or "drawPilotPublish" in app):
        raise SystemExit("release profile: app transform did not complete")
    retired_review_tokens = (
        "REVIEW_LAYOUT_KEY",
        "loadReviewSupersededGridDetail",
        "desktop-review-v1",
        "desktop-review-shell",
        "function reelCard",
        "review-contact",
        "review-workspace",
        "Grid <kbd>",
        "grid / detail view",
    )
    leaked_review = [token for token in retired_review_tokens if token in app]
    if leaked_review:
        raise SystemExit(
            "release profile: superseded Review UI leaked: "
            + ", ".join(leaked_review)
        )
    print(f"release profile: PASS — {len(found)} files, {len(actual_jobs)} core jobs")


def main() -> None:
    stage()
    verify()


if __name__ == "__main__":
    main()
