# Desktop Settings redesign brief

Status: working brief for a bounded prototype. The operator asked to continue
through the screen sequence and defer review until the end. Production Settings
is unchanged, and no Desktop Settings composition is approved.

Authority:

- [`../../docs/product-baseline.md`](../../docs/product-baseline.md);
- Decisions
  [`0012`](../../decisions/0012-first-run-real-footage-entry.md),
  [`0014`](../../decisions/0014-operator-config-onboarding.md),
  [`0015`](../../decisions/0015-operator-visible-continuity-and-task-hierarchy.md),
  [`0029`](../../decisions/0029-editor-discoverability-and-native-settings.md),
  [`0033`](../../decisions/0033-shared-event-scope-and-output-ownership.md), and
  [`0044`](../../decisions/0044-desktop-ingest-source-preparation.md);
- [`../../docs/design-system/interaction-contract.md`](../../docs/design-system/interaction-contract.md); and
- current Settings fields, validation, machine checks, contextual return, and
  native menu behavior as capability evidence rather than the design
  foundation.

## Job

Configure the machine-local folders, filename contract, optional delivery
identity, and capability checks Film Room uses. Settings must preserve a direct
return when opened to repair Add footage or Deliver.

Within five seconds, the operator should know:

1. that these settings belong to this Mac;
2. which section is required, optional, or needs attention;
3. what the current section controls;
4. what saving will and will not do;
5. which previous task and event are preserved; and
6. how to save or return without losing that context.

## Information architecture

Settings is one bounded **This Mac** workspace with three sections:

1. **Storage & media** — footage archive, finished-work folder, optional
   verified-originals folder, and required camera filename patterns.
2. **Delivery identity** — an optional transparent vertical club mark and
   horizontal operator wordmark.
3. **Machine check** — live local tool and configured-folder capability.

It does not contain:

- a practice-clip rehearsal or workflow tutorial;
- Review, manifest, output-membership, Activity, or handoff controls;
- publication, cloud-storage, or recipient policy;
- backup, restore, or local-data exit; or
- a dashboard of every readiness fact.

Practice entry belongs with first-run/Add footage. Output-specific blockers stay
visible in Deliver. Backup and destructive data lifecycle remain in Help or a
future bounded Data & recovery document.

## Direct and contextual entry

### Direct Settings

- Header says **Return to Film Room**.
- Storage & media opens first.
- Existing values are visible.
- Saving changes future local work only.

### First run

- No return is fabricated before setup is complete.
- Required local settings precede optional identity and diagnostics.
- Saving offers **Continue to Add footage**.
- Settings does not choose or inspect footage and does not install a practice
  clip.

### Add footage recovery

- Header says **Return to Add footage**.
- The selected source, transfer choice, and event are named as preserved.
- Storage & media opens with the verified-originals field identified when the
  chosen card-copy path requires it.
- Saving focuses the adjacent return action.

### Deliver recovery

- Header says **Return to Deliver**.
- The working event, selected output, and manifest are named as preserved.
- Delivery identity opens first.
- Saving identity never starts output generation.

## Storage contract

- **Footage archive** and **Finished-work folder** are required absolute local
  paths under the current analysis-readiness contract.
- **Verified-originals folder** is optional except when the selected Ingest
  copy path requires it.
- **Camera filename patterns** match filenames in the selected source folder;
  they are non-recursive and cannot contain path traversal.
- Saving records paths and patterns. It does not move, inspect, copy, rename,
  delete, prepare, or generate media.

## Delivery identity contract

- Both transparent PNG roles are set together or both are empty.
- Missing identity does not block Add footage, Review, decisions, Handoff, or
  output modes that do not request those marks.
- Film Room stores local copies for future provenance.
- Replacing identity changes future branded output only; existing generated
  files remain unchanged.

## Machine check

- Verifies local tools and configured-folder reachability.
- States Ready, Optional, Checking, or Action needed in text.
- Names the affected setting and operator-owned fix.
- Never downloads tools, substitutes a folder, changes configuration, or
  starts a durable job.
- Routes configuration problems back to the owning Settings section.

## Validation, save, and failure

- Validate before writing.
- Focus the first invalid field.
- Keep all entered values visible.
- A rejected save leaves the previous settings unchanged.
- Picker failure focuses the typed-path fallback and states that no setting
  changed.
- Successful save presents and focuses a destination-aware return action.

## Keyboard behavior

- Standard Tab, Shift-Tab, text editing, copy, paste, selection, and undo stay
  conventional.
- `Command-,` / `Control-,` opens Settings from the native app menu.
- `Command-S` / `Control-S` saves current values.
- Escape closes a disclosure or the keyboard reference; it does not silently
  discard Settings.
- `?` opens the complete Settings reference.

## Responsive constraints

- At 1440×900, a bounded section rail and one useful Settings editor sit in a
  centered workspace; fields do not stretch across the entire window.
- At 800×600, sections become a compact horizontal rail and the current editor
  receives the remaining height.
- At a 720×450 effective viewport for 200 percent zoom, the task, section,
  fields, save action, validation, and contextual return remain reachable in
  one vertical path with no page-level horizontal overflow.

## Prototype acceptance

The prototype must demonstrate:

1. configured direct entry;
2. first-run setup without footage or rehearsal migration;
3. Add footage recovery with draft preservation;
4. Deliver recovery with manifest preservation;
5. storage paths and camera filename patterns;
6. optional paired delivery identity;
7. live, failed, and recovery machine checks;
8. first-invalid-field validation;
9. picker and save failures that preserve values and prior settings;
10. destination-aware save success and focus;
11. standard keyboard behavior; and
12. 1440×900, 800×600, and 200 percent reflow.

Synthetic checks may challenge containment and state transitions. Operator
review is intentionally deferred and remains the only approval gate.
