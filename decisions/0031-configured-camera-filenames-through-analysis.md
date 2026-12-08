# Decision 0031 — carry configured camera filenames through analysis

Status: accepted for the isolated filename-pattern repair candidate based on
product/evidence parent `822391dd861d408688b6f899e049a7fb94037f0b`.

## Context

On 2026-07-24 a design-partner friend ran a previously distributed Film Room
DMG against four MP4 clips. Proxy creation completed for a Pixel-style
`PXL_…` name, two `att.…` attachment-export names, and one numeric name.
Feature extraction wrote an empty document. Scoring then called `min()` on an
empty list and aborted before catalog, thumbnails, detector tags, or a usable
Review queue.

This is human field evidence about that older, revision-unidentified package.
It is not evidence about this repair candidate and it does not establish a
completed workflow.

Current-source inspection reproduced the causal defect:

- Setup and Analyze preflight accepted operator-configured filename patterns;
- proxy creation ignored those patterns and selected all top-level MP4s;
- features, tracking, detector aggregation, thumbnails, and database ingest
  independently filtered for Sony-style `C*` labels; and
- the scorer had no valid zero-scoreable-corpus result.

The exception was therefore the final symptom of a broken cross-stage filename
contract, not evidence that the friend's source footage was corrupt. The
originals were not modified. The previous run left rebuildable proxies and
analysis intermediates in Film Room's app-data directory.

## Decision

1. The filename patterns saved in Setup are the source-selection authority for
   an in-app Analyze job. The job passes those exact patterns to proxy creation
   and database ingest.
2. Selection is limited to direct-child MP4 files in the chosen camera-card
   folder. Patterns may not traverse folders, recurse, or contain control
   characters. Overlapping patterns deduplicate by resolved file.
3. Once Film Room creates event-scoped proxies, feature extraction, tracking,
   detector aggregation, and thumbnailing operate on every MP4/track in that
   app-owned event directory. They do not reintroduce a camera-brand prefix.
4. A corpus with no scoreable feature records is a valid unranked result:
   scoring writes an empty score document and ingest preserves every selected
   clip as a bare Review item after ranked clips. It does not claim a rank.
5. A fresh Setup and a direct CLI run default to every top-level `*.MP4` and
   `*.mp4` in the explicitly chosen camera-card folder. Operators may narrow
   that boundary by camera naming. The packaged in-app job always supplies the
   saved Setup patterns; beta operators must not need a terminal.
6. Archive-by-event uses the event's recorded source rows without filtering
   their labels. Explicit-folder archive uses the same configured patterns.
7. Setup explains representative Sony, Pixel, and attachment-export patterns
   and states that the same contract continues through analysis, Review, and
   archive.

## Recovery

Install the repaired candidate and rerun Analyze with the same chosen folder and
event name. Existing proxies are reusable; source clips remain external and
untouched. Do not delete the friend's app data or footage to recover. The rerun
must still be observed through Review and an output before the field blocker is
closed.

## Verification

Require synthetic direct-child fixtures shaped like the observed `PXL_…` and
`att.…` names, overlapping-pattern deduplication, unsafe-pattern rejection,
exact job argument propagation, arbitrary-name proxy creation, bare database
ingest, zero-scoreable output, and source contracts for every downstream
prefix filter. Then repeat release staging, pipeline tests, package build,
bundle verification, and disposable packaged-child start/doctor/teardown.

The real friend's files are out of scope for automated verification.

### Exact-package follow-up

The first exact `121f8b1` package rehearsal proved non-Sony proxy creation,
real feature extraction, and the zero-scoreable result, then disproved the
candidate's direct-command path at stage 4. macOS Bash 3.2 treated an optional
empty database-argument array as unbound under `set -u`. The in-app job runner
supplied that argument and did not exercise the failure, but the recipient's
diagnostic command legitimately omitted it.

The repaired direct installed-app path now:

- discovers the bundled Python and FFmpeg without caller-provided variables;
- uses `~/Library/Application Support/com.filmroom.shell` rather than signed
  app resources for mutable data;
- creates a writable Matplotlib cache in that app-data boundary; and
- builds one non-empty Film Room CLI command array with an optional database
  argument, compatible with macOS Bash 3.2.

An exact package test must run the complete installed `analyze.sh` command with
no `FILMROOM_*` environment variables and a disposable `HOME`, then prove all
three arbitrary filenames reach the database, thumbnails, and detector output.
The `121f8b1` failure remains evidence and must not be rewritten as a pass.
The first portable-command build completed all five stages but the new gate
also caught its default database one directory below the desktop shell's
database. Installed-direct analysis therefore uses the shell's same app-data
root, so a successful diagnostic rerun is visible in Review.

## Rollback

Revert this decision and its product/test commit. The change has no schema
migration and does not mutate existing footage, reviews, decisions, or
interchange data. Rebuildable caches created by either version may remain.
