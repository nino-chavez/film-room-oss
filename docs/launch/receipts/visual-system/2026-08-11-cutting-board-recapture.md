# Cutting Board recapture — partial, not a receipt

Date: 2026-08-11
Result: **NOT A PASS.** Fifteen baselines and three capture receipts were
re-captured against the renamed build at `3e497cd`. The bundle is still unbound,
the operator's visual verdict is still owed, and one capture script is still
blocked. This document records what was captured and what remains; it approves
no artifact and must not be cited as evidence for a shipping decision.

Read [2026-08-11-rename-unbinding.md](2026-08-11-rename-unbinding.md) first. This
discharges item 1 of that document's "what is still owed" list only in part.

## What was captured

Three of the four capture runners completed against the staged release at the
current revision:

| Runner | Result | Artifacts |
|---|---|---|
| `run_dynamic_state_visual.py` | PASS | 9 baselines + `dynamic-work-state-matrix.json` |
| `run_first_run_visual.py` | PASS | 4 baselines + `first-run-sample.json` |
| `run_staged_visual.py` | **partial** | 2 baselines + `library-large-adversarial.json`, then halted |

The renamed chrome is visible in the captures rather than asserted: the header
mark reads `CB`, the wordmark reads `Cutting Board`, and the first-run copy reads
"Cutting Board works locally…". The `FR` monogram the operator caught on
2026-08-11 does not appear.

The three derived user-visible strings were confirmed at runtime, not by reading
the source that defines them:

| Constant | Value |
|---|---|
| `APP_NAME` | `Cutting Board` |
| `CONFIRM_WIPE` | `DELETE LOCAL CUTTING BOARD DATA` |
| `SAMPLE_EVENT` | `Cutting Board Sample` |

`SAMPLE_EVENT` is the fork Decision 0067 priced and took option (b) on. It
derives, so a fresh install of the renamed product no longer shows an event
carrying the old brand.

## No re-hash was performed

The gate still reports **116 unbound artifacts and 3 revision contradictions** —
unchanged by this work, because re-capturing baselines without regenerating the
manifest cannot lower the count, and regenerating the manifest is the thing that
must not happen before a human looks. The rule from
[2026-07-27-evidence-bundle-drift.md](2026-07-27-evidence-bundle-drift.md) holds.

## What blocked the third runner

`tests/capture_look_feel_documents.cjs:85` asserts the help page's `h1` computes
to `30px`. It computes `15px`. The cause is a structural disagreement that the
rename did not create:

- `pipeline/help.html`'s `<main class="doc-page">` contains **no `h1`**. Its only
  `h1` is "Operator guide" inside `.help-window-title`, styled by `--fs-title`
  (`0.9375rem` — the window-chrome scale).
- `--fs-doc-title` (`1.875rem` = 30px) is a separate token. `ui.css` carries a
  `.doc-page h1` rule that currently matches nothing in this file.
- `release-info.html` *does* carry a doc-page `h1`, and the check asserts
  `release.titleFontSize === help.titleFontSize` — so it assumes both pages are
  plain documents.

**The check is the stale side, not the markup.** The assertion was written by
`acbc2d0` ("close look and feel foundation"), when help was a plain document.
`8f29e1f` ("preserve desktop rebuild and beta site") later rebuilt help into a
windowed surface — chrome header, search field, Done button, topics sidebar — and
moved the title into the chrome. The check was never updated to match.

Adding an `h1` to `.doc-page` would repair the assertion and produce two `h1`
elements on one page, duplicating the chrome title. That is an accessibility
regression bought to make a gate green, so it is not done here.

**Not repaired, deliberately.** Relaxing the assertion to `15px` would make the
gate pass while changing what the evidence claims about a shipped surface — the
same error as re-hashing the manifest, one level up. Repair is the operator's
call between:

1. teaching the check that a windowed surface titles itself in chrome, measuring
   the document scale where it actually applies; or
2. deciding help should be a plain document again and restoring its title.

## What is still owed

1. The operator's visual verdict on the fifteen baselines above.
2. The blocked runner, after the decision above.
3. `run_native_visual_prototype.py`, not attempted — it launches the app bundle,
   which was mid-signing throughout this session.
4. The four image alt texts in `docs/launch/private-beta-brief.md`, still naming
   the old product because they describe captures that still show it. Four of
   those captures have now moved; the alt texts have not.
5. The unowned derivation named in the rename-unbinding receipt. Still unowned —
   this session added two more derivation sites (`build-audit-app.sh`,
   `verify-audit-bundle.py`) reading `productName` out of a config, which widens
   the gap rather than closing it.
