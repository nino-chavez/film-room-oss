# Rename unbinding — not a receipt

Date: 2026-08-11
Result: **NOT A PASS.** This document records that the Decision 0067 rename added
to the already-unbound visual evidence bundle, repairs the gate code that the
rename broke, and names what the rest owes. It records no capture, approves no
artifact, and must not be cited as evidence for a shipping decision.

Read [2026-07-27-evidence-bundle-drift.md](2026-07-27-evidence-bundle-drift.md)
first. That document describes the drift this one adds to.

## What the rename did to the bundle, measured

`scripts/release-check.sh visual-system` was already failing before this work.
Both numbers below come from running `tests/test_visual_system.py` directly:

| Revision | Unbound artifacts |
|---|---|
| `1f6e3c6` — before the sweep | 110 |
| after sweep phases 1–4 | 116 |

The rename added six. Decision 0067 phase 5 predicted exactly this — "this adds
to that batch rather than resolving it" — so the number is the expected outcome,
not a new fault. It is recorded because "already red" is not the same as "red by
the same amount," and only the second is checkable later.

## The 2026-07-26 warrant is void

Three entries in `tests/visual/manifest.yml` carry a field named
`rehashed_2026_07_26_shell`. Its text is the same in all three:

> native-shell display-name extraction; every substitution replaced a literal
> with APP_NAME or a `format!` that evaluates to the same string, and
> `test_runtime_paths` pins `APP_NAME == productName == 'Film Room'`, so the
> native chrome renders identically. Weaker than the pipeline proof (that one
> compared served bytes directly); no screenshot was re-captured.

That is a re-hash justified by a no-op: the substitution was safe to leave
un-recaptured **because the name did not change**. Phase 1 changed it. The
premise is gone, so the warrant no longer covers the three artifacts it blessed:

- `apps/shell/src-tauri/src/main.rs`
- `tests/test_runtime_paths.py`
- `tests/test_visual_system.py`

All three were edited again in this sweep, so they are doubly unbound: the name
that made the original substitution a no-op is different, and the files
themselves have moved.

**The dated entry itself is not edited.** Read as history — "on 2026-07-26 we
re-hashed, and this was the reasoning" — it remains true, and rewriting it to
match a new name is the error Decision 0067 names twice. What expired is the
warrant it provided for today's baselines, which is why that fact is recorded
here rather than inside the manifest.

**No re-hash was performed.** The prior drift document states the rule and it is
restated here because this is precisely the situation that tempts a violation:
re-hashing the manifest against whatever is on disk asserts a capture that never
happened. Repair is a real capture at the current revision.

## What was repaired

The rename broke gate code that compares against strings the app renders. These
are fixed, and fixed by deriving from `productName` rather than by retyping a
name that would break at the next rename:

| Gate | What it pins |
|---|---|
| `test_visual_system.py` | Ingest and Setup picker-recovery copy; startup-error title and quit instruction |
| `test_operator_config_onboarding.py` | "Open Settings in …" incomplete-setup error |
| `test_upgrade_rollback.py` | "newer than this … build" migration error |
| `test_packaged_startup_diagnostics.py` | bundle path, audit-copy name, "… startup failed" diagnostic |
| `test_packaged_lifecycle.py`, `test_unsigned_package_process.py` | bundle path |
| `capture_ia_implementation.cjs` | four page titles, sample-event option label |
| `capture_desktop_ingest_production.cjs` | three sample-event assertions |
| `capture_first_run_entry.cjs`, `capture_native_ingest_entry.cjs`, `capture_operator_config_onboarding.cjs` | rendered operator copy |

Without these the capture run cannot proceed at all — it fails on the assertions
before producing an image.

One pinned literal was replaced rather than derived. `test_visual_system.py` held
`assert serve.CONFIRM_WIPE == "DELETE LOCAL FILM ROOM DATA"`, whose stated job
was to stop the wipe phrase changing without someone re-checking the Help copy.
Deriving it would assert a constant against its own definition — a check that
verifies nothing. It now asserts the property the pin stood for: every wipe
phrase rendered in `setup.html` or `help.html` must equal the phrase the app
accepts. Verified by falsification — injecting the old phrase into the setup
template produces `setup.html tells the operator to type 'DELETE LOCAL FILM ROOM
DATA', but the app accepts only 'DELETE LOCAL CUTTING BOARD DATA'`.

## What is still owed

1. A real capture at the current revision, against a built app. Not started.
2. The operator's visual verdict, which the bundle was already awaiting before
   this sweep.
3. The four image alt texts in `docs/launch/private-beta-brief.md`, deliberately
   left naming the old product because they describe captures that still show
   it. They move with the recapture, not before it.
4. **The derivation itself has no owner.** Reading `productName` out of
   `tauri.conf.json` is now copied into nine Python gates and six capture
   scripts. `test_runtime_paths` pins the three *name sources* equal to each
   other, but nothing pins the *derivation sites*, so a future rename can strand
   one and every gate still reports green — the same shape as the `build.rs`
   blind spot this sweep already found. One shared helper per language, or a
   guard that enumerates the sites, would close it. Not done here: it would mean
   touching every gate again while the bundle is unbound, and the duplication is
   correct today even though it is fragile.

Until 1 and 2 are done, every baseline in the bundle shows an application whose
name is no longer the product's name.
