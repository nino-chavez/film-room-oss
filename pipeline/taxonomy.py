"""Canonical vocabularies — one source shared by schema and runtime.

Every enum-like vocabulary lives HERE. schema.sql's CHECK constraints and any
model prompt must derive from or match these sets; `filmroom.py init` runs a
drift check against the live DB and hard-fails on mismatch. A reference system
learned this the expensive way: three hand-maintained copies of the same
enum drifted (prompt knew 9 sports, data had 13) until a single source + drift
check ended the class of bug (decisions/0002 there; ADR-0002 here).
"""

QUEUES = ("reel", "rally")

# Reel decisions are append-only. `undecided` is an explicit restoration row:
# it clears the current editorial state without deleting the prior judgment.
# `accept` and `trim` remain rally-QA decisions.
DECISIONS = ("pick", "keep", "reject", "undecided", "accept", "trim")

CLIP_ORIGINS = ("operator-trigger", "exp1b-segmenter")

EVENT_TYPES = (
    "rally_candidate",   # segmenter nomination on continuous footage
    "apex",              # peak-action instant (exp2e definition: top-decile motion)
    "post_window",       # aftermath window scanned for celebration signals
    "play_end",          # estimated end of live play within a clip
    "action_tag",        # play classification — vocabulary is ACTION_TAGS below
    "celebration",       # detected celebration span (pose energy / convergence)
    "match_boundary",    # operator: "a new match starts at this clip" (2026-07-19);
                         # matches derive as contiguous label-order runs between
                         # boundaries — payload {"on": bool} (latest wins, append-only)
    "moment",            # operator-marked key action; start_s=end_s, latest wins
)

# Action-tag vocabulary. Source: the operator's own review rationales from the
# 113-clip bell-pepper-2026 pass (2026-07-17) — the human names things, the
# miner (mine_rationales.py) only normalizes spelling. Detector experiments must
# emit these terms; new terms enter here only with operator-rationale evidence.
ACTION_TAGS = (
    # play shape
    "pass_set_kill", "rally", "defensive_play", "solo_block", "block",
    "block_touch", "missed_block", "ace_serve", "sky_ball", "bounce_kill",
    "joust", "setter_play", "one_handed_set", "broken_play",
    # moment / story
    "was_it_in", "humor", "lowlight", "celebration", "team_coverage",
    # errors (reject-side, but queryable)
    "service_error", "serve_receive_error", "player_error", "point_on_error",
    "net_violation",
    # craft / routing
    "clean_camera", "camera_issues", "slow_mo_candidate", "unusable",
    "b_roll", "compilation_cut", "too_short",
)

# Editorial roles (F11, ADR-0008) — what job a clip does in an edit. Starter
# subset of the taxonomy a real editor invented under deadline (the reference
# review kit's suggestedRole had 15 values; start small). OPEN vocabulary:
# it grows from operator use only, never from ML (ranker AUC 0.546/0.552 is the
# standing negative) — so schema.sql carries no CHECK for it; the API validates
# against this list so typos can't land in the substrate.
EDITORIAL_ROLES = ("hero", "support", "fast-open", "reaction", "character-beat")

# Rights facts (F12, ADR-0008 graft g4) — what permission we hold for a clip.
# Two review-time fields, not a ledger (the ledger waits on ADR-0008 trigger 4).
# CLOSED enum: CHECK-constrained in schema.sql and drift-checked at init like
# reviews.decision. 'unknown' is an honest value, never a blocker. The
# interchange boundary maps these to the consumer's clearance vocabulary in
# export_clipmap.py — this list is substrate truth, not the export encoding.
RIGHTS_STATUSES = ("own", "club-license", "third-party", "unknown")

# Caption copy statuses (F13, ADR-0008 graft g3). A caption is 'draft' until
# the operator approves it; any text change resets to 'draft' (approval binds
# to the exact words approved). CHECK-constrained in schema.sql, drift-checked
# at init. The copy gate (copy_gate.py) lints at save/approve/export — a
# blocked phrase cannot reach 'approved' without a recorded override rationale.
CAPTION_STATUSES = ("draft", "approved")

# Queue-worth governance (F14, ADR-0008). Where a decided clip is headed, and
# what the operator says when it has been sitting too long. Both CLOSED enums:
# CHECK-constrained in schema.sql, drift-checked at init.
#   social — a pick intended for one-at-a-time publishing
#   album  — a keep, delivered to the club's gallery as a batch
WORTH_DESTINATIONS = ("social", "album")
#   keep    — still worth doing; the clock re-arms from this decision
#   rework  — worth doing but needs another editing pass first; clock re-arms
#             AND the item stays visibly flagged. film-room never rewrites the
#             operator's review decision on its own, so 'rework' is a note to
#             the operator, not a demotion of the clip.
#   retire  — out of the queue for good; rationale REQUIRED (schema CHECK)
WORTH_VERDICTS = ("keep", "rework", "retire")

# Extraction generation, stamped into feature/event provenance as
# "<script>@<version>" — bump when an extractor's output semantics change so
# stale rows are selectively re-processable by extraction version.
EXTRACTION_VERSION = "v1"


def provenance(script: str, note: str | None = None) -> str:
    base = f"{script}@{EXTRACTION_VERSION}"
    return f"{base} {note}" if note else base
