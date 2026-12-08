-- Prior-version fixture: before corpus_cluster, Keep, match boundaries, and
-- explicit PRAGMA user_version. It contains non-rebuildable editorial state.
PRAGMA foreign_keys = ON;
PRAGMA user_version = 0;

CREATE TABLE sources (
  id INTEGER PRIMARY KEY,
  path TEXT NOT NULL UNIQUE,
  content_hash TEXT UNIQUE,
  mode TEXT NOT NULL CHECK (mode IN ('per-play', 'continuous')),
  duration_s REAL, width INTEGER, height INTEGER, fps REAL,
  shot_date TEXT, venue TEXT, event_name TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE clips (
  id INTEGER PRIMARY KEY,
  source_id INTEGER NOT NULL REFERENCES sources(id),
  label TEXT NOT NULL UNIQUE,
  start_s REAL NOT NULL,
  end_s REAL NOT NULL,
  origin TEXT NOT NULL,
  proxy_path TEXT
);

CREATE TABLE events (
  id INTEGER PRIMARY KEY,
  source_id INTEGER NOT NULL REFERENCES sources(id),
  clip_id INTEGER REFERENCES clips(id),
  type TEXT NOT NULL CHECK (type IN
    ('rally_candidate','apex','post_window','play_end','action_tag','celebration')),
  start_s REAL NOT NULL,
  end_s REAL,
  payload TEXT,
  provenance TEXT NOT NULL
);

CREATE TABLE reviews (
  id INTEGER PRIMARY KEY,
  clip_id INTEGER NOT NULL REFERENCES clips(id),
  queue TEXT NOT NULL CHECK (queue IN ('reel', 'rally')),
  decision TEXT NOT NULL CHECK (decision IN ('pick','reject','accept','trim')),
  rationale TEXT,
  adjusted_start_s REAL,
  adjusted_end_s REAL,
  decided_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE team_sightings (
  id INTEGER PRIMARY KEY,
  clip_id INTEGER NOT NULL REFERENCES clips(id),
  team_color TEXT,
  jersey_text TEXT,
  confidence REAL,
  provenance TEXT NOT NULL,
  resolved_team_id INTEGER
);

INSERT INTO sources
  (id,path,content_hash,mode,duration_s,width,height,fps,shot_date,venue,event_name)
VALUES
  (1,'/Volumes/Archive/Legacy Event/C0001.MP4','legacy-hash','per-play',12,1080,1920,30,
   '2026-06-01','Legacy Court','Legacy Event');
INSERT INTO clips
  (id,source_id,label,start_s,end_s,origin,proxy_path)
VALUES
  (1,1,'LEGACY-0001',0,12,'operator-trigger','data/proxies/Legacy Event/LEGACY-0001.mp4');
INSERT INTO events
  (id,source_id,clip_id,type,start_s,end_s,payload,provenance)
VALUES
  (1,1,1,'apex',6,6.05,'{"source":"legacy"}','legacy-fixture@v0');
INSERT INTO reviews
  (id,clip_id,queue,decision,rationale,decided_at)
VALUES
  (1,1,'reel','pick','legacy editorial decision','2026-06-01 12:00:00');
INSERT INTO team_sightings
  (id,clip_id,team_color,jersey_text,confidence,provenance,resolved_team_id)
VALUES
  (1,1,'navy','07',0.88,'legacy-fixture@v0',NULL);
