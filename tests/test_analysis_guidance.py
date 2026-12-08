#!/usr/bin/env python3
"""Contract for Film Room's analysis-to-editorial mental model."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT / "pipeline"))
import serve  # noqa: E402

APP = serve.page_text("app.html")
SETUP = serve.page_text("setup.html")
HELP = serve.page_text("help.html")
RELEASE = serve.page_text("release-info.html")
DECISION = ROOT / "decisions/0027-analysis-guidance-and-editorial-affordance.md"
AUDIT = ROOT / "docs/launch/analysis-guidance-audit.md"


def require(source: str, text: str, label: str) -> None:
    assert text in source, f"{label} lost required guidance: {text}"


def test_setup_explains_the_first_value_before_folder_configuration() -> None:
    for phrase in (
        "makes review-ready copies and posters",
        "keeps your clips in capture order",
        "You make every editorial decision",
        "one clip goes from Review to a finished output",
    ):
        require(SETUP, phrase, "Setup")
    # Decision 0070: first-run copy must not promise analysis that no longer exists.
    for retired in ("measures visual and action signals", "analysis queue", "Analysis engine"):
        assert retired not in SETUP, f"Setup revived retired analysis copy: {retired}"


def test_ingest_presents_input_first_pass_output_and_next_action() -> None:
    for phrase in (
        "Footage source",
        f"What {serve.APP_NAME} prepares",
        "Local Review media, thumbnails, and capture order",
        "You make every editorial decision",
        "Copy, verify, and prepare",
        "Open Review",
        "i-open-review",
        "location.assign('/?start=review')",
    ):
        require(APP, phrase, "Ingest")
    stage_block = APP[APP.index("const I_BASE_STAGES") : APP.index("function iStageIndex")]
    for label in (
        "Review copies",
        "Capture order",
        "Library",
        "Thumbnails",
    ):
        require(stage_block, label, "Ingest stages")
    require(APP, "Copy & verify", "Ingest stages")
    for internal_label in ("['proxies'", "['features'", "['scoring'", "['detector tags'"):
        assert internal_label not in stage_block, f"operator stage leaked implementation label: {internal_label}"


def test_review_stays_in_capture_order_and_keeps_editorial_control() -> None:
    for phrase in (
        "Capture order · decisions remain yours",
        "Mark the moment (makes the clip a Highlight)",
        "Capture order stays chronological.",
    ):
        require(APP, phrase, "Review")


def test_help_and_release_information_state_capability_and_limits() -> None:
    combined = HELP + RELEASE
    for phrase in (
        "less time preparing, scrubbing, and re-entering editorial work",
        "Review opens in the order you shot",
        "Nothing scores, ranks, or tags your clips",
        "mark the moment",
        "does not identify athletes",
        "know who won a play",
        "Preparation, Review, and rendering run on this Mac",
        "operator's saved decisions control Deliver and Handoff",
    ):
        require(combined, phrase, "Help/release information")
    # Decision 0070: the retired analysis vocabulary must not come back as copy.
    for retired in ("subject prominence", "celebration energy", "suggested order"):
        assert retired not in combined, f"Help/release information revived retired analysis copy: {retired}"


def test_reader_and_decision_boundaries_are_documented() -> None:
    contract = json.loads((ROOT / "reader-contract.json").read_text(encoding="utf-8"))
    names = {surface["name"] for surface in contract["surfaces"]}
    assert "desktop operator experience" in names
    assert DECISION.is_file()
    assert AUDIT.is_file()
    audit = AUDIT.read_text(encoding="utf-8")
    for finding in ("AG-001", "AG-004", "AG-006", "AG-008", "Open human evidence"):
        require(audit, finding, "analysis-guidance audit")


if __name__ == "__main__":
    test_setup_explains_the_first_value_before_folder_configuration()
    test_ingest_presents_input_first_pass_output_and_next_action()
    test_review_stays_in_capture_order_and_keeps_editorial_control()
    test_help_and_release_information_state_capability_and_limits()
    test_reader_and_decision_boundaries_are_documented()
    print("analysis guidance and editorial affordance: PASS")
