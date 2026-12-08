# Decision 0049 — make Settings and Help native secondary utilities

Status: accepted for bounded implementation on 2026-07-28. The operator
identified the alternate Settings and Help shells as jarring, asked for the
standard desktop convention, and then explicitly directed the product session
to fix the application rather than stop at analysis.

## Context

The approved application shell owns product identity, the four-step workflow,
Library, working-event scope, and ambient Activity. Settings and Help had
independently evolved into page-like destinations with their own shell
language. Opening either one displaced the operator's current workspace and
made a utility look like another workflow stage.

The desktop convention fits Film Room's product contract more closely:

- recurring Settings is a separate, bounded configuration window;
- Help is a separate, searchable guide window;
- the current production workspace remains visible and unchanged behind both;
- first-run setup remains part of the Add footage encounter because it is
  required to begin work, not a recurring preference; and
- destructive or state-changing controls do not live in ordinary guidance.

The first packaged encounter then exposed a related but distinct problem: the
fresh-state setup page presented every required, optional, diagnostic, and
identity choice in one long document. The operator asked whether first launch
should use a multistep wizard. The bounded prerequisite flow is therefore part
of this correction rather than recurring Settings.

## Decision

1. **Settings** opens as one native secondary window titled
   `Film Room Settings`. It does not reproduce the product brand bar, workflow
   navigation, event selector, or Activity strip.
2. Recurring Settings contains four bounded categories:
   **Storage & media**, **Delivery identity**, **Machine check**, and
   **Data & recovery**.
3. Readable export, restorable backup, Restore, and removal of Film Room-owned
   local state live under **Settings → Data & recovery**. Help may explain and
   link to that category but does not contain the controls.
4. **Help** opens as one native secondary window titled `Film Room Help`. It is
   a searchable, task-oriented operator guide with topic navigation and no
   duplicate workflow shell.
5. Contextual entry names the workspace that remains open and opens the
   relevant category or topic. Reopening an existing Settings window focuses
   it without discarding unsaved values.
6. `Command-,` opens Settings. `Command-Shift-/` opens Help. Existing labelled
   shell controls remain available for operators who do not use shortcuts.
7. **Done** closes the utility and returns focus to the main Film Room window.
8. Browser development fallbacks may use the same documents as normal routes,
   but the packaged Tauri app owns the native window boundary.
9. Utility windows use the shared graphite, amber, type, spacing, control, and
   state language. They are allowed their own compact utility header and
   category/topic navigation; they are not allowed a second application shell.
10. First launch uses four short steps: **Start**, **Footage**,
    **Finished work**, and **Ready check**. The synthetic rehearsal remains an
    optional path from Start.
11. The prerequisite assistant asks only for the archive, the default-or-edited
    camera filename pattern, and the finished-work folder. Optional brand
    identity, verified-copy storage, and Data & recovery remain in recurring
    Settings and appear contextually only when the operator needs them.
12. Add footage repair may reopen the same assistant with the source, transfer
    choice, and event preserved. Opening recurring Settings never restarts
    onboarding or changes the current source, event, Review decision, manifest,
    or output.

## Implementation boundary

This decision authorizes the minimum Tauri window commands, capability scope,
route/context handling, recurring Settings composition, Help composition,
keyboard routing, browser fallback, and regression coverage needed to create
the two utilities.

It does not authorize a new configuration model, a new lifecycle API, a
support service, hosted documentation, automatic recovery, source deletion,
workflow redesign, distribution, signing, or release readiness. Existing
configuration, doctor, export, backup, restore, and scoped-removal contracts
remain authoritative.

## Evidence and adoption boundary

Static contracts, responsive browser inspection, lifecycle tests, bundle
verification, and an isolated packaged-Tauri encounter may establish bounded
implementation conformance. They do not certify comprehensive accessibility,
human native feel, successful recovery against irreplaceable operator data, or
release readiness.

The exact implementation evidence is recorded in
[`docs/provenance/desktop-settings-help-native-utilities-2026-07-28.md`](../docs/provenance/desktop-settings-help-native-utilities-2026-07-28.md).

## Rollback

Rollback may remove the secondary-window routing and restore the previous
documents only if it preserves current configuration, library state, Review
decisions, generated outputs, backups, job history, and source footage.
Rollback must not interpret closing a utility as cancelling or undoing work in
the main application.
