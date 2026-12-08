-- film-room event-timeline substrate (DP-4: analysis is the substrate; outputs are renderers)
-- Portability seam (ADR-0001): SQLite file + `filmroom.py export` JSON dump.

PRAGMA foreign_keys = ON;

-- Physical media files, both ingestion modes (DP: two modes, one pipeline).
-- content_hash: identity survives renames — the reference dedup pattern is
-- filename-derived and its own ADR wanted a content hash it never got (ADR-0002).
CREATE TABLE IF NOT EXISTS sources (
  id            INTEGER PRIMARY KEY,
  path          TEXT NOT NULL UNIQUE,
  content_hash  TEXT UNIQUE,
  mode          TEXT NOT NULL CHECK (mode IN ('per-play', 'continuous')),
  duration_s  REAL,
  width       INTEGER,
  height      INTEGER,
  fps         REAL,
  shot_date   TEXT,
  venue       TEXT,
  event_name  TEXT,
  -- Capture facts read from the camera's own sidecar (F17, sony_sidecar.py).
  -- All nullable: a clip with no sidecar keeps NULLs, which is the honest
  -- record, never an error. captured_at is the camera's ISO stamp WITH its
  -- offset (shot_date stays the operator's event-level answer); capture_fps is
  -- the recording rate (119.88), not the container's; capture_timecode holds
  -- the RAW LTC values as JSON because decoding them at halfStep would be a
  -- guess (same JSON-in-TEXT shape as events.payload and jobs.args).
  captured_at      TEXT,
  camera_body      TEXT,
  lens             TEXT,
  capture_fps      REAL,
  capture_timecode TEXT,
  created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Reviewable units. Per-play: one clip spanning the whole source (the operator's
-- finger already segmented it). Continuous: spans nominated by the segmenter.
CREATE TABLE IF NOT EXISTS clips (
  id          INTEGER PRIMARY KEY,
  source_id   INTEGER NOT NULL REFERENCES sources(id),
  label       TEXT NOT NULL UNIQUE,
  start_s     REAL NOT NULL,
  end_s       REAL NOT NULL,
  origin      TEXT NOT NULL,     -- 'operator-trigger' | 'exp1b-segmenter' | ...
  proxy_path  TEXT               -- aspect-correct proxy for playback/analysis
);

-- Typed moments/spans on the source timeline. payload = JSON detail.
-- type list mirrors taxonomy.py EVENT_TYPES (drift-checked at init).
CREATE TABLE IF NOT EXISTS events (
  id          INTEGER PRIMARY KEY,
  source_id   INTEGER NOT NULL REFERENCES sources(id),
  clip_id     INTEGER REFERENCES clips(id),
  type        TEXT NOT NULL CHECK (type IN
                ('rally_candidate', 'apex', 'post_window', 'play_end',
                 'action_tag', 'celebration', 'match_boundary', 'moment')),
  start_s     REAL NOT NULL,
  end_s       REAL,
  payload     TEXT,
  provenance  TEXT NOT NULL      -- "<script>@<version>", never blank
);

-- Measured signals per clip. Provenance keeps every number auditable (DP-3).
CREATE TABLE IF NOT EXISTS features (
  id          INTEGER PRIMARY KEY,
  clip_id     INTEGER NOT NULL REFERENCES clips(id),
  name        TEXT NOT NULL,
  value       REAL,
  provenance  TEXT NOT NULL,
  UNIQUE (clip_id, name, provenance)
);

-- Team identity is first-class (operator query: "all clips with the same team").
-- Two-layer identity, adopted from the reference identity model:
-- detectors write SIGHTINGS freely (color/jersey text + confidence, staging);
-- only the operator resolves a sighting to an entity. AI never creates a team
-- or names a player — resolution is human. Subjects are often minors; if player
-- naming ever lands, it arrives behind the same consent gate as identity data.
CREATE TABLE IF NOT EXISTS teams (
  id           INTEGER PRIMARY KEY,
  name         TEXT,
  jersey_desc  TEXT
);

CREATE TABLE IF NOT EXISTS clip_teams (
  clip_id  INTEGER NOT NULL REFERENCES clips(id),
  team_id  INTEGER NOT NULL REFERENCES teams(id),
  PRIMARY KEY (clip_id, team_id)
);

CREATE TABLE IF NOT EXISTS team_sightings (
  id                INTEGER PRIMARY KEY,
  clip_id           INTEGER NOT NULL REFERENCES clips(id),
  team_color        TEXT,
  jersey_text       TEXT,            -- verbatim TEXT: preserves "00", "7A"
  confidence        REAL,
  corpus_cluster    TEXT,            -- detector's corpus-level grouping (e.g. M0):
                                     -- lets the operator resolve once per cluster
                                     -- and propagate to every clip (Exp 3)
  provenance        TEXT NOT NULL,
  resolved_team_id  INTEGER REFERENCES teams(id)   -- written by the operator only
);

-- Operator decisions (DP-3: queue, not verdicts). Corrections accumulate here —
-- this table is the ground truth every ranker gets validated against.
CREATE TABLE IF NOT EXISTS reviews (
  id                INTEGER PRIMARY KEY,
  clip_id           INTEGER NOT NULL REFERENCES clips(id),
  queue             TEXT NOT NULL CHECK (queue IN ('reel', 'rally')),
  decision          TEXT NOT NULL CHECK (decision IN ('pick', 'keep', 'reject', 'undecided', 'accept', 'trim')),
  rationale         TEXT,
  adjusted_start_s  REAL,
  adjusted_end_s    REAL,
  decided_at        TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Bounded nondestructive light edits (Decision 0028). One current row per clip:
-- unlike reviews these are adjustable parameters, not an append-only judgment.
-- NULL trim values mean the detector/source bounds still govern. Neutral color
-- values mean the source image is unchanged. Source footage is never rewritten.
CREATE TABLE IF NOT EXISTS clip_adjustments (
  clip_id       INTEGER PRIMARY KEY REFERENCES clips(id),
  trim_start_s  REAL,
  trim_end_s    REAL,
  exposure      REAL NOT NULL DEFAULT 0.0 CHECK (exposure BETWEEN -2.0 AND 2.0),
  temperature   REAL NOT NULL DEFAULT 6500 CHECK (temperature BETWEEN 3000 AND 10000),
  saturation    REAL NOT NULL DEFAULT 1.0 CHECK (saturation BETWEEN 0.5 AND 1.5),
  contrast      REAL NOT NULL DEFAULT 1.0 CHECK (contrast BETWEEN 0.5 AND 1.5),
  updated_at    TEXT NOT NULL DEFAULT (datetime('now')),
  CHECK (
    (trim_start_s IS NULL AND trim_end_s IS NULL)
    OR
    (trim_start_s IS NOT NULL AND trim_end_s IS NOT NULL
     AND trim_start_s >= 0 AND trim_end_s > trim_start_s)
  )
);

-- Exact analysis execution identities. This schema does not yet version the
-- feature/event observations themselves, so a clip may retain only one exact
-- identity. A different reanalysis fails closed instead of binding new
-- provenance to prior production observations.
CREATE TABLE IF NOT EXISTS analysis_identities (
  id               INTEGER PRIMARY KEY,
  clip_id          INTEGER NOT NULL REFERENCES clips(id),
  identity_json    TEXT NOT NULL,
  identity_sha256  TEXT NOT NULL CHECK (
                     LENGTH(identity_sha256) = 64
                     AND identity_sha256 NOT GLOB '*[^0-9a-f]*'),
  created_at       TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE (clip_id, identity_sha256)
);

-- Suggested-order feedback is append-only and deliberately cannot contain an
-- observation correction. It may inform later ordering research; it is never
-- a person, volleyball, pose, Review, or training-label record.
CREATE TABLE IF NOT EXISTS analysis_order_feedback (
  id                       INTEGER PRIMARY KEY,
  attempt_id               TEXT NOT NULL UNIQUE,
  clip_id                  INTEGER NOT NULL REFERENCES clips(id),
  event_name               TEXT NOT NULL,
  reason                   TEXT NOT NULL CHECK (reason IN
                             ('too-early', 'too-late', 'explanation-mismatch')),
  note                     TEXT,
  observed_position        REAL,
  ordering_identity_json   TEXT NOT NULL,
  ordering_identity_sha256 TEXT NOT NULL CHECK (
                             LENGTH(ordering_identity_sha256) = 64
                             AND ordering_identity_sha256 NOT GLOB '*[^0-9a-f]*'),
  request_sha256           TEXT NOT NULL CHECK (
                             LENGTH(request_sha256) = 64
                             AND request_sha256 NOT GLOB '*[^0-9a-f]*'),
  created_at               TEXT NOT NULL DEFAULT (datetime('now'))
);

-- One append-only candidate correction contains its exact PNG still inside
-- SQLite. The database transaction therefore saves the frame, hashes,
-- provenance, and operator-noticed changes together or saves nothing. These
-- rows are candidates only; no field can mark one training-ready.
CREATE TABLE IF NOT EXISTS analysis_corrections (
  id                       INTEGER PRIMARY KEY,
  attempt_id               TEXT NOT NULL UNIQUE,
  clip_id                  INTEGER NOT NULL REFERENCES clips(id),
  analysis_identity_id     INTEGER NOT NULL REFERENCES analysis_identities(id),
  event_name               TEXT NOT NULL,
  clip_label               TEXT NOT NULL,
  clip_time_s              REAL NOT NULL CHECK (clip_time_s >= 0),
  source_time_s            REAL NOT NULL CHECK (source_time_s >= 0),
  frame_index              INTEGER NOT NULL CHECK (frame_index >= 0),
  frame_time_s             REAL NOT NULL CHECK (frame_time_s >= 0),
  frame_width              INTEGER NOT NULL CHECK (frame_width >= 0),
  frame_height             INTEGER NOT NULL CHECK (frame_height >= 0),
  source_sha256            TEXT NOT NULL CHECK (
                             LENGTH(source_sha256) = 64
                             AND source_sha256 NOT GLOB '*[^0-9a-f]*'),
  frame_sha256             TEXT NOT NULL CHECK (
                             LENGTH(frame_sha256) = 64
                             AND frame_sha256 NOT GLOB '*[^0-9a-f]*'),
  frame_png                BLOB NOT NULL CHECK (LENGTH(frame_png) > 0),
  analysis_identity_json   TEXT NOT NULL,
  analysis_identity_sha256 TEXT NOT NULL CHECK (
                             LENGTH(analysis_identity_sha256) = 64
                             AND analysis_identity_sha256 NOT GLOB '*[^0-9a-f]*'),
  correction_format        TEXT NOT NULL CHECK (
                             correction_format =
                             'film-room-observation-correction-candidate-v1'),
  corrections_json         TEXT NOT NULL,
  note                     TEXT,
  review_status            TEXT NOT NULL DEFAULT 'pending-local-review'
                             CHECK (review_status = 'pending-local-review'),
  request_sha256           TEXT NOT NULL CHECK (
                             LENGTH(request_sha256) = 64
                             AND request_sha256 NOT GLOB '*[^0-9a-f]*'),
  created_at               TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Package rows and membership are immutable append-only facts. Creating a
-- package does not mutate its correction rows and does not perform a transfer.
CREATE TABLE IF NOT EXISTS analysis_feedback_packages (
  id                 INTEGER PRIMARY KEY,
  package_id         TEXT NOT NULL UNIQUE,
  request_id         TEXT NOT NULL UNIQUE,
  event_name         TEXT NOT NULL,
  package_path       TEXT NOT NULL UNIQUE,
  package_sha256     TEXT NOT NULL CHECK (
                       LENGTH(package_sha256) = 64
                       AND package_sha256 NOT GLOB '*[^0-9a-f]*'),
  manifest_sha256    TEXT NOT NULL CHECK (
                       LENGTH(manifest_sha256) = 64
                       AND manifest_sha256 NOT GLOB '*[^0-9a-f]*'),
  selection_sha256   TEXT NOT NULL CHECK (
                       LENGTH(selection_sha256) = 64
                       AND selection_sha256 NOT GLOB '*[^0-9a-f]*'),
  created_at         TEXT NOT NULL
);

-- A durable immutable package intent closes the process-restart gap between
-- ZIP publication and package-membership commit. A new client request for the
-- same exact selection reuses this recorded request, timestamp, and path; it
-- cannot strand an already-published ZIP merely because volatile UI state was
-- lost. Intents remain as append-only recovery provenance after completion.
CREATE TABLE IF NOT EXISTS analysis_feedback_package_intents (
  id                   INTEGER PRIMARY KEY,
  request_id           TEXT NOT NULL UNIQUE,
  event_name           TEXT NOT NULL,
  selection_sha256     TEXT NOT NULL UNIQUE CHECK (
                         LENGTH(selection_sha256) = 64
                         AND selection_sha256 NOT GLOB '*[^0-9a-f]*'),
  correction_ids_json  TEXT NOT NULL,
  package_id           TEXT NOT NULL UNIQUE,
  package_path         TEXT NOT NULL UNIQUE,
  created_at           TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS analysis_feedback_package_items (
  package_row_id  INTEGER NOT NULL REFERENCES analysis_feedback_packages(id),
  correction_id  INTEGER NOT NULL REFERENCES analysis_corrections(id),
  PRIMARY KEY (package_row_id, correction_id),
  UNIQUE (correction_id)
);

CREATE INDEX IF NOT EXISTS idx_analysis_identities_clip
  ON analysis_identities(clip_id);
CREATE INDEX IF NOT EXISTS idx_analysis_order_feedback_event
  ON analysis_order_feedback(event_name, id);
CREATE INDEX IF NOT EXISTS idx_analysis_corrections_event
  ON analysis_corrections(event_name, id);
CREATE INDEX IF NOT EXISTS idx_analysis_feedback_packages_event
  ON analysis_feedback_packages(event_name, id);
CREATE INDEX IF NOT EXISTS idx_analysis_feedback_package_intents_event
  ON analysis_feedback_package_intents(event_name, id);

-- Caption drafts (R6/F9). Drafts regenerate from substrate facts on demand —
-- what persists here is the OPERATOR'S EDIT, which is the thing that ships.
-- Deliberately updated in place rather than append-only: a caption is a draft
-- being worked, not a decision whose history carries audit meaning (contrast
-- reviews, where every correction is kept forever).
-- status (F13 copy gate): 'draft' until approved; any text change resets to
-- 'draft' — approval binds to the exact words approved. status_note records
-- the override rationale when a blocked phrase was approved anyway (the gate
-- flags, the operator decides; nothing auto-rewrites). Enum matches
-- taxonomy.py CAPTION_STATUSES (drift-checked at init).
CREATE TABLE IF NOT EXISTS captions (
  clip_id      INTEGER NOT NULL REFERENCES clips(id),
  platform     TEXT NOT NULL,
  text         TEXT NOT NULL,
  status       TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'approved')),
  status_note  TEXT,
  updated_at   TEXT NOT NULL DEFAULT (datetime('now')),
  PRIMARY KEY (clip_id, platform)
);

-- Deliver-only membership exceptions (Decision 0045). These do not rewrite
-- Review: an included Keep/Highlight can be omitted from one recipient output
-- while retaining its editorial decision, rationale, trim, and membership in
-- every other output. Current-state persistence is intentional here; restoring
-- inclusion deletes only this narrow exception.
CREATE TABLE IF NOT EXISTS output_exclusions (
  event_name    TEXT NOT NULL,
  output_type   TEXT NOT NULL CHECK (output_type IN ('reviewed', 'highlights')),
  clip_id       INTEGER NOT NULL REFERENCES clips(id),
  excluded_at   TEXT NOT NULL DEFAULT (datetime('now')),
  PRIMARY KEY (event_name, output_type, clip_id)
);
CREATE INDEX IF NOT EXISTS idx_output_exclusions_event
  ON output_exclusions(event_name, output_type);

-- Editorial roles (F11, ADR-0008): the operator's edit-planning judgment —
-- what job a clip does in an edit (hero / support / fast-open / ...). Same
-- audit shape as reviews: append-only, corrections are new rows, latest wins.
-- role has NO CHECK on purpose: the vocabulary (taxonomy.py EDITORIAL_ROLES)
-- is open — it grows from operator use, and a CHECK would force a table
-- rebuild per new word. serve.py validates writes against the taxonomy.
CREATE TABLE IF NOT EXISTS editorial_roles (
  id          INTEGER PRIMARY KEY,
  clip_id     INTEGER NOT NULL REFERENCES clips(id),
  role        TEXT NOT NULL,
  decided_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Rights facts (F12, ADR-0008 graft g4): whose camera (footage_credit) and
-- what permission we hold (rights_status) — the two review-time fields; the
-- full rights ledger stays behind ADR-0008 trigger 4. Append-only latest-wins
-- like reviews. 'unknown' is an honest value, never a blocker. Closed enum:
-- CHECK matches taxonomy.py RIGHTS_STATUSES (drift-checked at init).
CREATE TABLE IF NOT EXISTS clip_rights (
  id              INTEGER PRIMARY KEY,
  clip_id         INTEGER NOT NULL REFERENCES clips(id),
  footage_credit  TEXT,
  rights_status   TEXT NOT NULL CHECK (rights_status IN
                    ('own', 'club-license', 'third-party', 'unknown')),
  decided_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Queue-worth judgments (F14, ADR-0008). The QUEUE ITSELF IS NOT STORED: it
-- derives from decisions + delivery jobs, so it cannot rot the way a manifest
-- nobody writes to would (DP-4 — analysis is the substrate; outputs are
-- renderers). Only the human's verdict on a lapsed item lands here, append-only
-- latest-wins like reviews. Enums match taxonomy.py WORTH_* (drift-checked).
-- window_days overrides the club default for this one item (the spec's
-- per-item override); NULL keeps the destination's default.
-- 'retire' takes an item out of the queue permanently, so it cannot be recorded
-- without a reason — the CHECK is the enforcement, not a UI convention.
CREATE TABLE IF NOT EXISTS worth_reviews (
  id           INTEGER PRIMARY KEY,
  clip_id      INTEGER NOT NULL REFERENCES clips(id),
  destination  TEXT NOT NULL CHECK (destination IN ('social', 'album')),
  verdict      TEXT NOT NULL CHECK (verdict IN ('keep', 'rework', 'retire')),
  rationale    TEXT,
  window_days  INTEGER,
  decided_at   TEXT NOT NULL DEFAULT (datetime('now')),
  CHECK (verdict <> 'retire' OR (rationale IS NOT NULL AND TRIM(rationale) <> ''))
);

CREATE INDEX IF NOT EXISTS idx_events_source_type ON events(source_id, type);
CREATE INDEX IF NOT EXISTS idx_features_clip ON features(clip_id);
CREATE INDEX IF NOT EXISTS idx_reviews_clip ON reviews(clip_id);
CREATE INDEX IF NOT EXISTS idx_editorial_roles_clip ON editorial_roles(clip_id);
CREATE INDEX IF NOT EXISTS idx_clip_rights_clip ON clip_rights(clip_id);
CREATE INDEX IF NOT EXISTS idx_worth_reviews_clip ON worth_reviews(clip_id);

-- D2 (ADR-0010 G0 adj. 3, grammar delta 3): a named, reusable Library facet
-- state — "save as selection" was a dead cursor:not-allowed stub since T2.
-- Append-only like reviews/roles/rights: saving under a name already used
-- adds a new row rather than overwriting, so a selection's own history is
-- never lost. `facets` is the JSON the Library filter bar reads/writes
-- directly (event/date/decision/tag/block/lens/q) — no server-side schema
-- of its own, since facet options themselves already live server-side.
CREATE TABLE IF NOT EXISTS selections (
  id         INTEGER PRIMARY KEY,
  name       TEXT NOT NULL CHECK (TRIM(name) <> ''),
  facets     TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_selections_created ON selections(created_at);

-- Job system (P1, console-build-plan.md): supervised invocations of the six
-- proven CLI stages. The runner owns subprocesses; this table is the state
-- of record. Runtime ensure lives in jobs.py (kept in sync with this).
CREATE TABLE IF NOT EXISTS jobs (
  id          INTEGER PRIMARY KEY,
  type        TEXT NOT NULL,
  event       TEXT,
  args        TEXT NOT NULL DEFAULT '{}',
  retry_of    INTEGER,
  status      TEXT NOT NULL DEFAULT 'queued'
              CHECK (status IN ('queued','running','done','partial','failed',
                                'cancelled','orphaned')),
  stage       TEXT,
  detail      TEXT,
  done_n      INTEGER,
  total_n     INTEGER,
  log_path    TEXT,
  created_at  TEXT NOT NULL DEFAULT (datetime('now')),
  started_at  TEXT,
  finished_at TEXT
);

-- Keep in sync with filmroom.SCHEMA_VERSION. This executes inside the same
-- transaction as table creation/rebuild, so a failed migration never advances it.
PRAGMA user_version = 7;
