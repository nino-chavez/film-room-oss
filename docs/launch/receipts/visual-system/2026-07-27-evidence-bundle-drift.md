# Visual evidence bundle drift — not a receipt

Date: 2026-07-27
Result: **NOT A PASS.** This document records that the visual evidence bundle is
unbound, repairs the part that is mechanically provable, and names what the rest
owes. It records no capture, approves no artifact, and must not be cited as
evidence for a shipping decision.

## What is wrong

`tests/visual/manifest.yml` binds each source file, baseline image, and receipt
to a sha256. That binding is the point of the bundle: it makes the screenshots
evidence for one specific revision rather than pictures of something. Seventeen
of those bindings no longer held across fourteen artifacts, so the bundle
described a build that does not exist.

`scripts/release-check.sh visual-system` had been failing on this since
2026-07-24. Nobody saw it because the failure is invisible from the front door
most work uses — see "Why nobody saw it" below.

## Two generations of drift

**One — a capture that was never bound (`ca40698`, 2026-07-24). Still open.**
`test: record editor controls release evidence` re-captured eleven baselines and
rewrote three receipts at product revision `7948f9e`. It did not touch
`manifest.yml`. The images on disk are a real capture; the manifest still points
at the ones they replaced. The three receipts also record `product_revision:
7948f9e` while the manifest claims the bundle describes `55678e9`, so the bundle
contradicts itself in plain text.

Its receipt, `2026-07-24-editor-controls-candidate.md`, lists exactly these
artifacts under "The current browser/package evidence is captured in:" and cites
"Full Python suite: 26 passed" as verification. Both statements are true, and
neither covers the gate that validates the binding.

**Two — source files changed after their last valid binding (`070cbad`,
2026-07-26, plus this commit). Repaired here.**
The display-name extraction (`51360d3`, `427f114`) did rebind every source it
moved; the manifest was correct at `427f114`, verified by re-deriving all four
hashes at that revision. The follow-up commit `070cbad` then changed
`pipeline/serve.py` and `tests/test_runtime_paths.py` without rebinding — the
same omission as `ca40698`, two days later, in the other direction.

Those two are repaired in this commit because their neutrality is provable
rather than asserted:

- `pipeline/serve.py` — the entire diff since the last valid binding is fourteen
  comment lines above `SAMPLE_EVENT`. `ast.parse` of both versions produces
  identical dumps: zero executable change.
- `tests/test_runtime_paths.py` — test code. The product never loads it.
- `tests/test_visual_system.py` — this commit edited the gate itself; same
  category.

Independently confirmed at the level that actually matters for screenshots:
`serve.page_text()` output for all six pages — `app`, `help`, `mock`, `queue`,
`release-info`, `setup` — is byte-identical to the literal HTML at `ca40698`,
the revision the stale baselines were captured against. Not equivalent. Identical.
No pixel the bundle attests to can have moved.

Three source hashes rebound on that basis. Fourteen artifacts remain unbound —
eleven baselines and three receipts — and all fourteen are the `ca40698`
evidence. The three receipts each drift twice: their bytes moved *and* they name
a different revision than the bundle claims, which is why the gate reports
seventeen findings against fourteen files.

## Why re-hashing the rest is not the repair

The obvious move is to run sha256 over everything on disk and paste the results
in. Do not. The recorded hash is what makes a screenshot evidence for a revision;
rewriting it to match whatever is present asserts a capture that was never
performed. The result passes its own gate and proves nothing — the exact failure
the manifest exists to prevent, achieved through the manifest.

The line between the three sources rebound above and the fourteen left alone is
not "how confident am I." It is what the artifact *is*. A source hash records
what the product was built from, and a proof that the build output is unchanged
discharges it. A baseline or receipt **is** the evidence; nothing discharges it
but taking the picture again.

The eleven `ca40698` baselines are the tempting case, because they *are* a real
capture. They are still not bindable as they stand: they were captured at
`7948f9e` and carry receipts that say so, against a manifest that claims
`55678e9`. Binding them would resolve that contradiction by fiat instead of by
capture.

## The capture is not deterministic, which is why this kept happening

Re-captured at `1dc469a` on maintainer instruction. The images came out fine.
Running the capture a second time did not.

Two consecutive captures of the same build produced six baselines with different
bytes. A sha256 binding cannot survive that: rebinding is undone by the next
capture, so those baselines were never going to stay bound no matter how
carefully anyone maintained the manifest. The July 24 drift now reads less like
an omission and more like the first symptom.

Four separate causes, found by diffing run against run rather than by reading
the capture scripts. Each one was invisible until the one before it was fixed:

**One — a random path rendered into the product. Fixed.**
`run_dynamic_state_visual.py` staged its fixture in
`tempfile.TemporaryDirectory(prefix="filmroom-dynamic-visual-")`, and the Ingest
surface displays the camera-card path. So the baseline contained
`filmroom-dynamic-visual-8b6xvyp7` — a string that is different on every run.
Six baselines carried it. Now a fixed directory name, same disposability, and
the evidence no longer bakes in a random token.

**Two — a CSS transition caught mid-flight. Mostly fixed.**
`.stage .bar i` carries `transition: width .4s`, so a screenshot during the
animation lands the bar at a different sub-pixel position each run. The capture
now settles in-flight animations first, which converges on the same image the
transition was heading toward — already-stable baselines are unchanged. It is
bounded and skips infinite iterations: `.stage.run .bar i` pulses forever, and
an unfiltered await on `getAnimations()` hangs the capture outright rather than
settling it. Residual jitter on running-state bars is a property of that
deliberate animation.

**Three — a video frame captured while playing. Masked, per maintainer decision.**
`native-editor-discoverability-decision-1440x900.jpg` differs across runs by 3%
of its pixels, and the difference is content, not antialiasing: the committed
baseline shows the sample clip's court-line overlay and a fresh capture does
not. The capture waits for `!video.paused && currentTime < 1` — it is
deliberately screenshotting a *playing* video, because playback is what that
evidence is about. Which decoded frame lands in the JPEG is timing.

Masking was chosen, and masking the video alone turned out not to be enough:
the playback *position* leaks into the surface as data rather than pixels. The
trim-in field showed `3.39` one run and `3.38` the next, because `i` marks the
trim at wherever the playhead is; the transport clock kept advancing between the
keystroke and the shutter. Both are now pinned to a fixed `currentTime` — the
playback contract is still proven, by the assertions above running against a
genuinely playing clip, which is where that evidence belongs.

**Four — a half-loaded surface. Fixed, and it was not what it looked like.**

`package-dynamic-handoff-recovery-1440x900.jpg` differed between runs by
content: one capture showed a red `asset missing — READY-02` on the handoff
surface and the next did not. Same build, same fixture, same command. That was
first written up here as a probable product race in the recovery path.

It was not. Handoff and Review tiles carry `<img loading="lazy">` whose onerror
swaps in an `asset missing — LABEL` placeholder (`pipeline/app.html:2858` and
`:3458`). The synthetic fixture ships no real thumbnails, so every one of those
images errors eventually, and the shutter was firing partway through. The
product was behaving correctly and consistently; the capture was photographing
it mid-resolution.

The capture now waits for images to settle. `complete` is true after load or
error, and errored images remove themselves from the DOM, so it settles either
way rather than waiting on success it will never get. Stable across three
consecutive passes.

Worth keeping the wrong first reading visible, because the correction is the
point: a nondeterministic capture does not just fail to bind, it manufactures
plausible bug reports. This one cost an investigation. A binding scheme that
tolerates noise but fails on content would have shown the same two images as
equal and never raised it.

## What is left, and why chasing it further is the wrong move

After the four fixes, repeated full capture passes over 63 baselines leave two
disagreeing: one 8×8 JPEG block at channel delta 1, and a header underline at
delta 9. The first is the encoder's own floor — a single DCT block quantizing
the other way — and no change to the capture reaches it.

The pattern across all of it is the finding. Every fix surfaced another live
surface: a random path, then an animating bar, then a decoding video, then a
playhead written into a form field, then a lazy thumbnail. These screenshots are
of a moving product, and exact-hash binding asserts that a moving thing holds
still. It mostly does, which is why this went unnoticed for so long, and the
residue is not a backlog of bugs — it is the instrument being slightly wrong for
the job.

The next change here should be to the comparison, not the capture: a perceptual
threshold that fails on content and tolerates antialiasing would bind all 63
today and would have caught the July 24 drift on the day it happened. That is a
change to what the evidence claims, so it is recorded rather than made.

## What a rebind owes

1. A re-capture at the revision being bound, through the existing capture
   scripts, not a hash edit.
2. `CANDIDATE_REVISION` in `tests/test_visual_system.py` moved to that revision.
   It is spelled once now; it used to be five literals.
3. Receipt `product_revision` fields regenerated so they agree with it.
4. A maintainer receipt in this directory, shaped like
   `2026-07-24-editor-controls-candidate.md`, stating what a human inspected and
   what remains open. Screenshots are evidence of what the product looked like;
   only the receipt says someone looked.
5. `bash scripts/release-check.sh visual-system` green through the mechanical
   checks, failing only on its designed `pending` for the assistive-tech,
   founder, cold-operator, and signed-package receipts still outstanding.

Step 4 is the one an agent cannot perform. That is why this document exists
instead of a rebind commit.

## Why nobody saw it

`pytest tests/` collected five of twenty-eight test files and reported
"29 passed". The other twenty-three are standalone scripts, invisible to pytest,
reachable only when `scripts/release-check.sh` names them — and twelve were named
by nothing at all. `test_visual_system.py` was in the gated group, so the bundle's
own validator sat outside every routine command while a green pytest run said the
suite was fine.

Two changes close that, both in this commit:

- `scripts/release-check.sh contracts` runs eleven of the twelve previously
  ungated files plus the pytest suite, wired into `all`, in 3.6s. All twelve
  passed on first execution, which is the point: nothing was broken and nothing
  was watching.
  The twelfth, `test_unsigned_package_process.py`, turned out to need a built
  app and moved to `package_readiness()` — it passed in the main checkout only
  because that checkout carries build output no clone has. A clean worktree
  caught it; the main checkout never would have.
- `tests/test_gate_coverage.py` fails when a `tests/test_*.py` is neither
  pytest-collectible nor named in `release-check.sh`, when the gate names a file
  that no longer exists, and when a defined gate has no command of its own.
  Comment lines are stripped first, so a comment mentioning a filename cannot
  make it read as covered.

  The dispatch check took two passes to become real. Matching function names as
  substrings of the whole `case` block was satisfied by the `*)` usage echo,
  which lists every command — eight of eighteen gates were "verified" by an
  error message. `contract` was additionally masked by `contracts`, so deleting
  the `contract` gate outright would have passed every check while
  `validate-launch-contract.py` quietly stopped running. It now tokenizes,
  drops the usage fallback, and excludes the `all` branch so a gate riding
  inside `all` cannot stand in for its own command. All eighteen are probed
  individually, including each of the eight the substring bug had covered.

Accepting "pytest-collectible" as coverage was itself the same hole a level up.
Nothing in this repo runs pytest — no CI config, no Makefile, `release-check.sh`
is the only front door — so five files were certified covered while executing
nowhere under `release-check.sh all`. `contracts` now runs `python3 -m pytest
tests/` itself, which makes the claim true and turns pytest from an ambient
convenience into something a gate needs present. Declared under
`[dependency-groups] dev` for that reason, and deliberately not a project
dependency: it must not reach the packaged app's python runtime. `uv.lock` was
regenerated so `uv sync --locked` still resolves against the declaration rather
than failing on a stale lock.

The collection helper checks its subprocess exit code, so a machine without
pytest gets that stated as the cause instead of a confident, wrong "5 test files
have no runner." Exit 5 is excepted in both the helper and the gate: it means
pytest collected nothing, a legitimate state in a repo with two test shapes, and
treating it as failure would abort the run while blaming a dependency that is
installed.

One gap is pinned rather than fixed. `all` skips three gates:
`package_readiness` runs inside `visual_system`, `signed_artifact` needs a
signed release no local run produces, and `upgrade_rollback` has no such excuse
— it is dispatchable but absent from the full run. That set is asserted, so
narrowing what "all" means takes a deliberate edit and shows up in review.

The drift itself also got harder to under-report. `test_visual_system.py` now
collects every finding into one message instead of dying on the first filename
with a bare `AssertionError` and no text, separating hash mismatches from
revision contradictions because they are repaired differently. The revision
contradiction was previously invisible: the early exit fired before the check
that would have found it.

That report moved to the end of `main()` rather than the point of discovery.
Raising where the drift is found skips the seeded-state and staged-shell blocks
that follow — roughly sixty lines of live verification — for as long as the
bundle stays unbound, which is until a human re-captures it. Leaving it there
would have rebuilt the same fault this document is about: a working check that
never runs because something upstream is red for unrelated reasons.

## Scope

No product behavior changed. No baseline, no receipt, and no baseline hash was
modified. The manifest edit is three source hashes, each discharged by a proof
recorded above. The remaining files touched are the gate, the runner, the new
coverage contract, and this document.
