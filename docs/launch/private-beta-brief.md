# Cutting Board private assisted-beta brief

> **Superseded for distribution posture, 2026-08-11.**
> [Decision 0068](../../decisions/0068-public-alpha-distribution.md) dropped the
> invite gate. The download page is public at
> <https://apps.ninochavez.co/cutting-board>, indexable, and needs no invitation.
> Two statements below are therefore out of date and are kept because this
> document records the bounded **unsigned** test transport that Decision 0055
> authorized, which is a different channel from the signed build now published:
> "not a public release", and the coordination of a first run with the maintainer
> who shared the link.
>
> One statement below was never right and is not merely stale: this brief is not
> "permission to redistribute Cutting Board". Under
> [Decision 0065](../../decisions/0065-no-buyer-posture-and-agpl-publication-path.md)
> the source is published under AGPL-3.0, and that licence grants redistribution
> rights directly. No document here can withhold them.
>
> Everything else — the exact artifact identities, checksums, and open gates —
> stands as written.

Status: exact unsigned macOS and Windows test downloads are available through
public-with-link, checksum-bound paths; compatibility, support, beta readiness,
and release readiness remain open

## The job

**Cutting Board turns a camera-card folder into a human-reviewed queue, local
deliverables, and an editor-ready handoff—on your Mac.**

It is for a solo sports-media operator who already shoots event footage and must
move quickly from a card to usable clips without handing editorial judgment to
an opaque automation.

Cutting Board prepares the work. You decide what is kept, highlighted, or rejected.
It remembers those decisions and uses them to build local outputs.

### What analysis actually does

Analysis makes lightweight review copies and thumbnails, measures visual and
action signals such as subject prominence, ball visibility, background
cleanliness, celebration energy, and player convergence, and orders clips within
that event. It may also add unconfirmed action hints for browsing.

That order is a starting point for faster review, not an editorial verdict.
Cutting Board does not identify athletes, know who won a play, or decide whether a
clip is usable or finished.

## A 75-second walkthrough

This Mac-only sequence is the assisted-demo script and the source of truth for
any future representative-event walkthrough. It shows the intended workflow of
the current unsigned macOS test candidate; it is not evidence of a clean install
or successful event.

### 0–15 seconds — Start an event

Choose the camera-card folder, name the event, and start analysis. Cutting Board
shows the ordered preparation stages, durable progress, and what remains local.
It runs one analysis job at a time and can resume completed stages.

> *Figure — Ingest running in the compact supported window.* Not committed: capture
> bundles were retired by [Decision 0069](../../decisions/0069-retire-the-hash-bound-visual-evidence-bundle.md).
> Regenerate with `python3 tests/run_dynamic_state_visual.py`.

### 15–35 seconds — Make the editorial decisions

Review playable moments and choose **Keep**, **Highlight**, or **Reject**. The
analysis can nominate and explain; the operator's decision remains authoritative.
The bundled synthetic clip teaches this loop before real footage is required.

![Film Room synthetic practice decision in the native app](../../tests/visual/native/review-sample-decision-native.png)

### 35–52 seconds — Build local deliverables

Deliver uses only the event and decisions shown in the current scope. It can
create local reels and a private event report. Nothing is automatically uploaded
or posted.

> *Figure — Deliver ready state.* Not committed; regenerate with
> `python3 tests/run_dynamic_state_visual.py`.

### 52–68 seconds — Hand craft work to an editor

Handoff produces an organized local file tree and clip-map export. It
distinguishes saved decisions, the current CSV, and any folder tree that needs
rebuilding instead of silently claiming they match.

> *Figure — Handoff export-started state.* Not committed; regenerate with
> `python3 tests/run_dynamic_state_visual.py`.

### 68–75 seconds — State the trust boundary

Cutting Board's 0.1 workflow runs locally, binds its service to loopback, contains no
hidden telemetry, and does not upload or post footage automatically. Source
footage stays where the operator chose it. App-owned analysis files and the local
decision database can be backed up, restored, exported, or removed through
explicit flows.

## Concrete proof

- [Synthetic practice event report](assets/synthetic-practice-event-report.html):
  a recipient-safe report rendered from a deterministic synthetic Cutting Board
  substrate. It contains no customer, athlete, founder path, or private media.
- [Compatibility](beta-compatibility.md): the Mac representative-event
  boundary and the separate Windows W3 validation track.
- [Privacy and data handling](privacy-and-data.md): what Cutting Board reads, stores,
  generates, never sends automatically, and deletes only through explicit exit.
- [Known issues and beta limits](known-issues-0.1.md): current release blockers
  and deliberately unsupported workflows.
- [Release notes](release-notes-0.1.0-beta.md): exact 0.1 feature and trust scope.

The screenshots above are release evidence, not performance or customer-outcome
claims. The practice report is synthetic and is not presented as a completed
real event.

## Fit and non-fit

The general assisted-beta instructions remain Mac-only. Cutting Board is a fit for
representative-event testing when one operator works on an Apple-silicon Mac,
receives MP4 event footage in local or mounted folders, wants to retain human
editorial authority, and needs local delivery and editor-handoff artifacts.

It is not a hosted media library, social scheduler, automatic posting service,
multi-user review system, live-capture tool, or autonomous creative director.
Intel Macs, Linux, other containers/codecs, and multiple simultaneous analysis
jobs are outside the intended first-beta test boundary and remain unproven.
Windows is not general beta support: the exact unsigned x64 installer is
available only for the native W3
validation checklist in [Windows build](windows-build.md#on-windows-verification-w3-walk-prerequisite).

## Access

**Use only the exact unsigned test artifact sent by the maintainer.**

The controlled operator receives the Cloudflare Pages kit directly from the
maintainer. The page and R2 objects are public-with-link rather than
authenticated: they stay out of search but are not confidential. Availability
does not establish compatibility, support, beta readiness, or release
readiness.

- The current macOS test DMG is built from
  `310b7be6650e4eb6bc402cf11a2e03ce0b438a5c` and has SHA-256
  `be4c58a8c6e15df75ec20242ad65ceee2ecd448a7f20015732f29cd2e571402e`.
  Its exact public filename is `Film-Room-0.1.0-arm64-unsigned.dmg` and it
  contains 576,186,680 bytes.
  It is unsigned except for the linker-generated ad-hoc signature,
  unnotarized, unstapled, not accepted by Gatekeeper, and has no clean-install
  receipt. A manual-open or security warning is expected and must be recorded.
- The Windows W3 validation installer is built from
  `ff79e4b7d9f9c6fefe516ad2a30fe79e8c6c1fca` and has SHA-256
  `82bf84f2015903b6abb8723086e0e6ea0a2d8bf903161aaf1eaf53f9c9999280`.
  Its exact public filename is `Film-Room-0.1.0-x64-unsigned-setup.exe` and it
  contains 243,150,747 bytes.
  It is unsigned, has only W2 structural evidence, and has never run on
  Windows. W2 means its package structure was checked without executing Windows
  code. SmartScreen behavior, native behavior, compatibility, and support remain
  open.

The two artifacts come from different source revisions. Their availability
does not close the same-revision cross-platform gate.

Decision
[0055](../../decisions/0055-unsigned-cross-platform-beta-test-distribution.md)
authorizes this bounded test transport without converting it into a readiness
claim. This is not a public release or permission to redistribute Cutting Board.
The first run is coordinated with the maintainer who shared the link; the
support contact/schedule and all stated human and native receipts remain open.
