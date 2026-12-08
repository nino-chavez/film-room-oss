PRAGMA foreign_keys = ON;

CREATE TABLE campaigns (
  id TEXT PRIMARY KEY,
  slug TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  dataset_id TEXT NOT NULL,
  dataset_manifest_sha256 TEXT NOT NULL,
  authorization_id TEXT NOT NULL,
  authorization_sha256 TEXT NOT NULL,
  ontology_sha256 TEXT NOT NULL,
  iaa_policy_sha256 TEXT NOT NULL,
  policy_id TEXT NOT NULL,
  frame_count INTEGER NOT NULL CHECK (frame_count > 0),
  status TEXT NOT NULL DEFAULT 'open'
    CHECK (status IN ('open', 'closed', 'adjudicated')),
  created_at TEXT NOT NULL,
  closed_at TEXT,
  adjudicated_at TEXT
);

CREATE TABLE owner_capabilities (
  id TEXT PRIMARY KEY,
  campaign_id TEXT NOT NULL REFERENCES campaigns(id),
  capability_hash TEXT NOT NULL UNIQUE,
  status TEXT NOT NULL DEFAULT 'active'
    CHECK (status IN ('active', 'revoked')),
  created_at TEXT NOT NULL
);

CREATE TABLE reviewer_seats (
  id TEXT PRIMARY KEY,
  campaign_id TEXT NOT NULL REFERENCES campaigns(id),
  label TEXT NOT NULL,
  display_name TEXT,
  capability_hash TEXT NOT NULL UNIQUE,
  status TEXT NOT NULL DEFAULT 'invited'
    CHECK (status IN ('invited', 'opened', 'complete', 'revoked', 'removed')),
  created_at TEXT NOT NULL,
  opened_at TEXT,
  completed_at TEXT,
  revoked_at TEXT,
  removed_at TEXT,
  UNIQUE (campaign_id, label)
);

CREATE TABLE adjudicator_seats (
  id TEXT PRIMARY KEY,
  campaign_id TEXT NOT NULL REFERENCES campaigns(id),
  label TEXT NOT NULL,
  capability_hash TEXT NOT NULL UNIQUE,
  status TEXT NOT NULL DEFAULT 'invited'
    CHECK (status IN ('invited', 'opened', 'complete', 'revoked')),
  created_at TEXT NOT NULL,
  opened_at TEXT,
  completed_at TEXT,
  revoked_at TEXT
);

CREATE TABLE campaign_frames (
  campaign_id TEXT NOT NULL REFERENCES campaigns(id),
  ordinal INTEGER NOT NULL,
  frame_id TEXT NOT NULL,
  split TEXT NOT NULL,
  event_alias TEXT NOT NULL,
  clip_id TEXT NOT NULL,
  phase TEXT NOT NULL,
  time_s REAL NOT NULL,
  width INTEGER NOT NULL,
  height INTEGER NOT NULL,
  frame_sha256 TEXT NOT NULL,
  r2_key TEXT NOT NULL UNIQUE,
  blind_iaa_required INTEGER NOT NULL CHECK (blind_iaa_required IN (0, 1)),
  PRIMARY KEY (campaign_id, frame_id),
  UNIQUE (campaign_id, ordinal)
);

CREATE TABLE reviewer_drafts (
  campaign_id TEXT NOT NULL REFERENCES campaigns(id),
  seat_id TEXT NOT NULL REFERENCES reviewer_seats(id),
  frame_id TEXT NOT NULL,
  revision INTEGER NOT NULL CHECK (revision >= 1),
  payload_json TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  PRIMARY KEY (campaign_id, seat_id, frame_id),
  FOREIGN KEY (campaign_id, frame_id)
    REFERENCES campaign_frames(campaign_id, frame_id)
);

CREATE TABLE reviewer_attempts (
  id TEXT PRIMARY KEY,
  campaign_id TEXT NOT NULL REFERENCES campaigns(id),
  seat_id TEXT NOT NULL REFERENCES reviewer_seats(id),
  frame_id TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  frame_sha256 TEXT NOT NULL,
  sealed_at TEXT NOT NULL,
  UNIQUE (campaign_id, seat_id, frame_id),
  FOREIGN KEY (campaign_id, frame_id)
    REFERENCES campaign_frames(campaign_id, frame_id)
);

CREATE TABLE reviewer_feedback (
  id TEXT PRIMARY KEY,
  campaign_id TEXT NOT NULL REFERENCES campaigns(id),
  seat_id TEXT NOT NULL REFERENCES reviewer_seats(id),
  rating INTEGER CHECK (rating IS NULL OR rating BETWEEN 1 AND 5),
  confusing_text TEXT,
  improvement_text TEXT,
  created_at TEXT NOT NULL,
  UNIQUE (campaign_id, seat_id)
);

CREATE TABLE pairwise_comparisons (
  id TEXT PRIMARY KEY,
  campaign_id TEXT NOT NULL REFERENCES campaigns(id),
  frame_id TEXT NOT NULL,
  left_seat_id TEXT NOT NULL REFERENCES reviewer_seats(id),
  right_seat_id TEXT NOT NULL REFERENCES reviewer_seats(id),
  agreement INTEGER NOT NULL CHECK (agreement IN (0, 1)),
  details_json TEXT NOT NULL,
  computed_at TEXT NOT NULL,
  UNIQUE (campaign_id, frame_id, left_seat_id, right_seat_id),
  FOREIGN KEY (campaign_id, frame_id)
    REFERENCES campaign_frames(campaign_id, frame_id)
);

CREATE TABLE adjudications (
  id TEXT PRIMARY KEY,
  campaign_id TEXT NOT NULL REFERENCES campaigns(id),
  adjudicator_id TEXT NOT NULL REFERENCES adjudicator_seats(id),
  frame_id TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  frame_sha256 TEXT NOT NULL,
  sealed_at TEXT NOT NULL,
  UNIQUE (campaign_id, frame_id),
  FOREIGN KEY (campaign_id, frame_id)
    REFERENCES campaign_frames(campaign_id, frame_id)
);

CREATE TABLE adjudicator_drafts (
  campaign_id TEXT NOT NULL REFERENCES campaigns(id),
  adjudicator_id TEXT NOT NULL REFERENCES adjudicator_seats(id),
  frame_id TEXT NOT NULL,
  revision INTEGER NOT NULL CHECK (revision >= 1),
  payload_json TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  PRIMARY KEY (campaign_id, adjudicator_id, frame_id),
  FOREIGN KEY (campaign_id, frame_id)
    REFERENCES campaign_frames(campaign_id, frame_id)
);

CREATE TABLE campaign_audit (
  id TEXT PRIMARY KEY,
  campaign_id TEXT NOT NULL REFERENCES campaigns(id),
  actor_scope TEXT NOT NULL
    CHECK (actor_scope IN ('system', 'owner', 'reviewer', 'adjudicator')),
  actor_id TEXT,
  event TEXT NOT NULL,
  details_json TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE rate_windows (
  capability_hash TEXT NOT NULL,
  window_start INTEGER NOT NULL,
  request_count INTEGER NOT NULL,
  PRIMARY KEY (capability_hash, window_start)
);

CREATE INDEX idx_frames_campaign ON campaign_frames(campaign_id, ordinal);
CREATE INDEX idx_attempts_campaign_frame
  ON reviewer_attempts(campaign_id, frame_id);
CREATE INDEX idx_attempts_campaign_seat
  ON reviewer_attempts(campaign_id, seat_id);
CREATE INDEX idx_audit_campaign ON campaign_audit(campaign_id, created_at);
CREATE INDEX idx_comparisons_campaign_frame
  ON pairwise_comparisons(campaign_id, frame_id);
