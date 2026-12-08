from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HELP = (ROOT / "pipeline/help.html").read_text(encoding="utf-8")


def test_help_declares_language_and_current_review_keys():
    assert '<html lang="en">' in HELP
    assert "Grid or Detail" not in HELP
    assert "<kbd>g</kbd>" not in HELP
    assert "<kbd>d</kbd>" not in HELP
    for phrase in (
        "<kbd>Enter</kbd> open Inspect",
        "<kbd>Escape</kbd> return to Review",
        "<kbd>f</kbd> viewer-only fullscreen",
        "<kbd>a</kbd> mark the moment; makes the clip a Highlight if it is not one",
    ):
        assert phrase in HELP


def test_help_describes_current_library_and_handoff_contracts():
    for phrase in (
        "Only <strong>Open in Review</strong> changes the working event",
        "<strong>Continue on this Mac</strong>",
        "<strong>Another editor</strong>",
        "verified portable package",
        "neither creates a timeline or sends files",
    ):
        assert phrase in HELP
