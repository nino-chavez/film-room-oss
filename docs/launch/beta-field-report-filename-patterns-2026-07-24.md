# Beta field report — non-Sony filenames stopped analysis

Status: preserved human field failure from a previous, exact-revision-unknown
DMG; exact unsigned repair verified, signed distribution and human rerun pending

Date received: 2026-07-24

Reporter: design-partner friend on a separate Mac

Evidence type: pasted terminal transcript plus the operator's resulting app
state; no access to the reporter's footage or machine

## Observed encounter

The reporter manually invoked the packaged `pipeline/analyze.sh` from an older
Film Room application. Film Room:

1. created proxies for four MP4 files;
2. printed the one-time Matplotlib font-cache warmup;
3. wrote `features-raw.json`;
4. aborted during corpus scoring with
   `ValueError: min() iterable argument is empty`; and
5. left the app showing generic Library/Review guidance rather than a usable
   result or a filename-specific recovery.

The four observed stems represented one numeric filename, one Pixel-style
`PXL_…` filename, and two `att.…` attachment-export filenames. The reporter's
home and footage paths are deliberately omitted from this durable report.

The Matplotlib message was not the failure. Source inspection showed that
feature extraction ignored all four proxies because it required a `C*` prefix;
the scorer then received an empty corpus and crashed. Other downstream stages
carried the same hard-coded prefix.

## Safety and recovery

- No reported step modified or deleted the original MP4 files.
- The older run created rebuildable app-owned proxies and analysis
  intermediates.
- Do not ask the reporter to remove footage or app data.
- A repaired build should be installed over the application, then Analyze
  should be rerun from the app with patterns matching the actual filenames.
- The rerun is successful only when the reporter can play the clips in Review,
  make a decision, and produce the intended output. A passing synthetic test or
  package build is not that human outcome.

## Product and distribution implications

The previous DMG's Setup implied that camera filename patterns were
configurable, but analysis did not honor that promise. That package must not be
represented as supporting Pixel, attachment-export, numeric, or arbitrary MP4
names. Requiring the reporter to invoke an internal shell script also conflicts
with the assisted-beta install promise; the repaired path is the supervised
in-app **Analyze footage** action with visible Activity and recovery.

Decision 0031 owns the product repair. This report remains the historical human
failure and must not be rewritten as evidence for the repaired candidate.

## Synthetic repair boundary

Exact unsigned product `0e1fa0a` later completed the full installed
`analyze.sh` path with disposable Pixel-shaped, attachment-shaped, and numeric
MP4 fixtures. It used the bundled runtime, survived an all-unscoreable corpus,
and wrote all three clips plus thumbnails and detector output to a disposable
copy of the desktop app's Application Support layout. This removes the known
mechanical blocker but remains synthetic package evidence. Only the reporter's
fresh in-app rerun through playable Review and an intended output can close the
human field failure.
