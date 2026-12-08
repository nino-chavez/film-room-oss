#!/usr/bin/env python3
"""Keep the Decision 0035 prototype inspectable and outside production UI."""

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DECISION = ROOT / "decisions/0035-native-workstation-visual-direction.md"
ARCHIVE = ROOT / "docs/provenance/archive/native-workstation-visual-0035"
FOUNDATION = ARCHIVE / "foundation.md"
PROTOTYPE = ARCHIVE / "prototype/index.html"
README = ARCHIVE / "prototype/README.md"


def main() -> None:
    decision = DECISION.read_text(encoding="utf-8")
    foundation = FOUNDATION.read_text(encoding="utf-8")
    prototype = PROTOTYPE.read_text(encoding="utf-8")
    readme = README.read_text(encoding="utf-8")
    compact_decision = " ".join(decision.split())
    compact_readme = " ".join(readme.split())

    assert "Status: accepted by the operator" in decision
    assert "prototype commit itself authorizes no production UI bytes" in compact_decision
    assert "Studio Graphite" in decision
    for protected in (
        "approved IA",
        "Practice-loop scoping",
        "Trim & Color",
        "No timeline",
        "No fake platform chrome",
        "No claim that a browser prototype proves native feel",
    ):
        assert protected.casefold() in decision.casefold(), protected

    for dimension in (
        "Color roles",
        "Type system",
        "Spatial grammar",
        "Component treatment",
        "State invariants",
        "Accessibility and native boundaries",
        "Production-token migration if approved",
    ):
        assert f"## {dimension}" in foundation

    for view in ("review", "library", "ingest", "deliver"):
        assert f'data-review-view="{view}"' in prototype
        assert f"workspace-{view}" in prototype
    for state in ("ready", "running", "interrupted", "done"):
        assert f'value="{state}"' in prototype
        assert f"state-{state}" in prototype

    for review_mode in ("grid", "detail"):
        assert f'data-review-mode-target="{review_mode}"' in prototype
    assert "Current event only" in prototype
    assert "setReviewMode" in prototype
    assert "setSelectedClip" in prototype
    assert "selection stays with Detail" in prototype
    assert "cross-event reference" in foundation

    assert 'data-mode-target="current"' in prototype
    assert 'data-mode-target="proposed"' in prototype
    assert 'body[data-event="sample"] .practice-strip' in prototype
    # The archived prototype keeps its original name on purpose: Decision 0067
    # does not rewrite history to match a later rename.
    assert "Film Room Sample" in prototype
    assert "No production UI changed" in prototype
    assert "production keeps system chrome" in prototype
    assert "http://" not in prototype
    assert "https://" not in prototype
    assert "fonts.googleapis.com" not in prototype

    # The comparison mode's "current" images used to be read out of
    # tests/visual/baselines/, which Decision 0069 deleted and gitignored. They
    # were prototype content as well as gate artifacts, so the four the archive
    # actually renders were copied into the archive and are asserted here. They
    # are not hash-bound; this only checks the prototype has something to show.
    for relative_asset in (
        "pipeline/sample/film-room-sample.mp4",
        "docs/content/assets/review-queue-rally.png",
    ):
        asset = ROOT / relative_asset
        assert asset.is_file() and asset.stat().st_size > 1_000, relative_asset

    for src in re.findall(r'<img data-current-view="[^"]+" src="([^"]+)"', prototype):
        assert not src.startswith(("http", "/", "..")), (
            f"comparison image escapes the archive directory: {src}"
        )
        asset = PROTOTYPE.parent / src
        assert asset.is_file() and asset.stat().st_size > 1_000, src
    assert len(re.findall(r'<img data-current-view=', prototype)) == 4

    assert "python3 -m http.server 8042" in readme
    assert "Practice loop must appear only for the sample" in compact_readme
    assert "switch **Grid** and **Detail**" in compact_readme
    print("native workstation visual prototype source contract: PASS")


if __name__ == "__main__":
    main()
