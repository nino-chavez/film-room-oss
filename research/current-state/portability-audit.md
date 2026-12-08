# Portability audit — the Nino-isms inventory

**2026-07-20** · Current-state research, produced ahead of the commercialization initiative (ADR-0003's midstream run, not yet stamped). Purpose: mechanically inventory every machine-, operator-, platform-, and org-specific coupling in the shipped console, so whichever commercial shape wins, the remediation surface is already known. Every citation grepped from the working tree this session — no item is from memory. This is an inventory, not a redesign.

**Remediation classes**

| Class | Meaning | Cost |
|---|---|---|
| CONFIG | becomes a config value / env var | cheap |
| SEAM | needs a pluggable interface (archive backend, publish destination, brand kit) | the real product work |
| PACKAGING | solved by installer/bundle, not code | per ADR-0003, packaging not capability |
| PLATFORM | macOS-only; needs an alternative or a stated Mac-only decision | Wideframe precedent says Mac-only v1 is defensible |
| CUT | personal feature that doesn't ship in a product v1 | delete from the product build |

## A. Machine-specific (breaks on another Mac, same operator)

1. **launchd plist hardcodes everything** — `ops/com.nino.film-room.plist:21-31`: absolute repo paths for script/cwd/logs, and PATH pins the nvm-versioned node dir. PACKAGING — an installer templates the plist (it already has to, per the nvm-upgrade caveat in the runbook).
2. **Brand overlays point into sibling personal repos** — `pipeline/deliver_album.py:35-36`: `WATERMARK_V` → `apps/letspepper/...`, `CORNER_BUG_H` → `apps/flickdaymedia/...`. SEAM — brand assets become a per-operator kit directory; this is also an org coupling (the co-brand IS letspepper/flickday).
3. **Workbench destination** — `pipeline/workbench.py:31` `DEST_DEFAULT = /Users/operator/Workspace/create/edit`, echoed in UI copy (`pipeline/app.html:343,1049,1280`, `pipeline/mock.html:242`). CONFIG.
4. **Gallery publishing shells into the photography repo** — `pipeline/jobs.py:37` `PHOTOGRAPHY = ~/Workspace/dev/apps/photography`; `gallery_ingest` and `album_publish` run `npx tsx scripts/*.ts` with that repo as cwd (`jobs.py:239,250`), credentials from that repo's `.env.local`. The whole gallery destination is a personal integration. SEAM (pluggable publish destinations) or CUT for v1. `deliver_album.py:230,234` prints those repo paths as next-step instructions — cosmetic, follows this item.

## B. Operator/org-specific (breaks for a second operator even on a cloned machine)

5. **Google Drive as the archive tier, with a personal mount and folder grammar** — `pipeline/drive_copy.py:27-28`, `pipeline/clean_local.py:27-28`, `pipeline/workbench.py:29-30`: mount base `~/Library/CloudStorage/GoogleDrive-operator@example.com/My Drive/Photography/lets-pepper`, folder naming `media-<pepper>-<year>-vids` (`drive_copy.py:12`). Two layers: the mount base + folder template are CONFIG (`clean_local.py:39` already anticipates `Photography/Clients/club-one`); "Drive is the archive" is a SEAM (archive backend). Related substrate note: after `clean_local` repoints `sources.path` at the mount, the DB accumulates machine-absolute mount paths — a migrated DB needs the same mount or a path-rebase pass.
6. **Gallery scope and album grammar are letspepper's** — default scope `lpo` (`jobs.py:251`), album-key rules, the letspepper/ninochavez two-gallery model. SEAM/CUT — same fate as item 4.
7. **Historical picks seed** — `pipeline/filmroom.py:31,215` ingests `picks-2026-06-07.json` (personal 2026-06-07 session) into every DB. CUT.
8. **Camera/device assumption** — ingest globs `C*.MP4` only (runbook + `analyze.sh` usage), and the label-collision guard assumes one Sony-style counter namespace per operator. CONFIG for the glob; but note the product-shaped question underneath: two cameras (or two operators) sharing a substrate collide by design. Single-operator-per-DB is currently load-bearing.

## C. Platform (macOS-only)

9. **launchd** supervision model (`ops/`, runbook §Operating the console). PLATFORM — systemd/Windows-service equivalents, or an explicit Mac-only v1.
10. **Finder/Premiere reveal** — `pipeline/serve.py:204-206` shells `open`, `open -R`, `open -a "Adobe Premiere Pro"`. PLATFORM.
11. **Drive-app precondition via process name** — `pgrep -f "Google Drive"` (`jobs.py:100`, `drive_copy.py:40`, `clean_local.py:51`). PLATFORM, and follows the item-5 seam anyway.
12. **Safari Add-to-Dock as the launcher**. PLATFORM/PACKAGING — the ADR-0003 Tauri wrap replaces it outright.
13. **Performance claims are M-series claims — and the device IS pinned in code** (correction 2026-07-20: the first pass of this audit claimed device auto-selection; grep says otherwise — `pipeline/extract/features.py` and `pipeline/extract/tracks.py` both hardcode `DEVICE = "mps"`; only the exp1b segmenter has a `pick_device()` mps→cpu fallback). PLATFORM for the pin, PACKAGING for the benchmark qualifier. **RESOLVED (pin) 2026-07-24 re-grep:** `pipeline/extract/device.py` now provides `pick_device()` (mps→cpu, `FILMROOM_DEVICE` override) and `features.py:94` / `tracks.py:60` both use it. The PACKAGING residue stands: performance claims stay M-series claims until benchmarked elsewhere — now live as ADR-0010's Windows analyze benchmark (W3).
18. **Job control is POSIX-only** (added 2026-07-24 — the original sweep missed it): every job spawns with `start_new_session=True` (`pipeline/jobs.py:363`) and cancel kills the process group via `os.killpg(os.getpgid(...))` with `SIGTERM`/`SIGKILL` (`jobs.py:406,415`). None of these exist on Windows, and this code ships in the release profile — the one shipped path that hard-breaks off-POSIX; the rest of this section is reveal/launcher convenience. PLATFORM — Windows branch: `CREATE_NEW_PROCESS_GROUP` + `taskkill /T` (or psutil tree-kill). ADR-0010 slice W1.

## D. Toolchain (breaks without this shell setup)

14. **No pinned Python project** — `analyze.sh` materializes deps ad hoc via `uv run --with ultralytics --with opencv-python` (twice); there is no `pyproject.toml`/`requirements.txt` anywhere. PACKAGING — pin and bundle. **RESOLVED 2026-07-20**: root `pyproject.toml` + `uv.lock` (ultralytics 8.4.102, opencv 5.0.0, numpy 2.5.1, CPython 3.12); every extractor stage runs `uv run --project` — including `detectors.py`, which previously imported numpy on bare system python.
15. **ffmpeg/ffprobe assumed on PATH** in 5 files (`deliver_album.py`, `filmroom.py`, `make_thumbs.py`, `jobs.py`, `serve.py`) — homebrew today, plist-PATH-dependent under the agent. PACKAGING — bundle or a boot-time doctor check (the jobs precondition framework is the natural home).
16. **node/npx via nvm-pinned PATH** — follows items 1 and 4.
17. **Production pipeline chains into `experiments/`** — `analyze.sh:23-24` (`exp2-vlm-ranking`, `exp4-action-tagging` scripts + local YOLO weights), `filmroom.py:28-33` (exp-derived defaults). PACKAGING — promote the proven extractors and weights into `pipeline/` (or `models/`) before any distribution; a shipped product can't depend on a directory named experiments. **RESOLVED 2026-07-20** (scripts + weights): five extractors promoted to `pipeline/extract/` (concept names, experiment-era defaults retired, provenance identifiers unchanged), weights to `pipeline/models/`; exp1b segmenter repointed. Remaining: `filmroom.py:28-33` legacy derived-data defaults (data paths, only hit when CLI args omitted — analyze.sh always passes them).

## E. Already portable — the ADR-0001 seams, verified real this session

- `sources.path` stores ROOT-relative when under ROOT (`filmroom.py:103-105`); job args resolve against ROOT, never cwd (`jobs.py` `_abspath`).
- `FILMROOM_DB` env targets alternate DBs; `serve.py --port/--db`; binds 127.0.0.1 only (`serve.py:386`).
- Substrate-knows: file lists and link targets derive from the DB, never from conventional directories (`drive_copy`, `workbench`).
- Every stage is a headless CLI; the server is a view over the same substrate.

Don't break these while remediating the rest — they are the reason a pivot is packaging, not rewrite.

## Map to the three commercial shapes

| Shape | Blocking items | Notes |
|---|---|---|
| Per-team content packages (Nino operates) | none | Item 5's folder template covers client events; everything else is fine as-is |
| Wideframe-shaped paid local app | A + C + D fully; B becomes config/plugins | Mac-only v1 defensible (Wideframe precedent); items 4/6 likely CUT from v1 |
| Club-operated | all of the above + tenancy/auth/consent | Out of this audit's scope by design (ADR-0001 warned this shape re-imports the comparables' cost structure) |

## Encountered evidence — cold walk #1 (2026-07-21, second laptop)

The inventory above was recorded by grep; this section is what a fresh machine
actually hit, in order, running the golden check (issue #1 has the full walk
log; `tests/golden/` the harness). Clone → first wall: 7 minutes.

| Walk finding | Audit item it lands on | What the encounter SHARPENS |
|---|---|---|
| 1. Stock `python3` 3.9.6 dies on `X \| None` annotations at import | 14 (toolchain) | Item 14's uv resolution covers extractor stages only — `deliver_album`/serve-side code runs on bare `python3` with an UNENFORCED >=3.10 floor; the failure message names an operand type, not the version |
| 2. Drive raws unreachable — machine's Drive app signed into a different Google account entirely | 5 (archive tier) | The coupling is not a mount PATH but a personal Google IDENTITY; no config value fixes an account that isn't signed in. The predicted username layer (`nino` vs `nino.chavez`) sat underneath as a second, separate wall. Item 5's path-rebase pass was performed in anger (10 subset rows → local dir) and worked |
| 3. Brew-precondition ffmpeg has no libvidstab — `vidstabdetect` doesn't exist | 15 (ffmpeg on PATH) | Presence isn't capability: the assumption is "ffmpeg WITH libvidstab compiled in". Constrains the packaging bundle choice (stock static builds mostly exclude it). `jobs.py` `_ffmpeg_has` already probes this; nothing user-facing surfaced it pre-render |
| (transport, not pipeline) brand PNGs: letspepper restructure had deleted `watermark-reel.png` under the config pointer | 2 (brand overlays) | Sibling-repo pointers rot without either side noticing — production vertical renders were silently broken on the ORIGIN machine until the golden capture tripped on it |

Cross-cutting principle all four teach: every failure was a **presence check
passing where a capability check didn't exist** — python present/wrong
version, mount present/wrong account, ffmpeg present/wrong build, config
present/dangling target. The first-run doctor (packaging layer) must probe
what the pipeline DOES, not what exists — `jobs.py`'s precondition framework
is the seed of that doctor.

Substrate note, confirmed in anger: the selection contract (116 keeps,
content hashes) passed unchanged on the second machine before any raw was
readable — the DB layer is as portable as §E claimed.

**Walk #1b verdict (same day): PASSED.** After the three interventions, the
golden check's structural contract (dims, durations ±0.15s, mid_luma ±3,
overlay, grade mode, settings, brand-asset hashes, substrate rows) matched
the baseline on all 10 clips — different username, different Python,
different ffmpeg build (8.1.2-full vs 8.0.1), raws from a local dir instead
of the Drive mount. All 10 full-file sha256s differed, as designed
(informational). Clone → verified pass: ~19 minutes, 3 toolchain/config
interventions beyond the documented preconditions. Conclusion the
remediation work can lean on: the pipeline's OUTCOME is already portable —
every wall was install-time environment, none was pipeline logic.
