# Decision 0035 — make Film Room read as a native media workstation

Status: accepted by the operator on 2026-07-24 after inspection of the isolated
`codex/film-room-native-visual-prototype` branch. The prototype commit itself
authorizes no production UI bytes; Decision 0036 records the production
adoption boundary.

## Context

Decision 0033 repaired Film Room's information architecture without changing
the selected Cutting Room visual system. The operator's subsequent screenshots
confirmed that the structural work landed and also made the remaining visual
gap explicit: Film Room still reads as a responsive web application inside a
native window.

The source of that impression is not the presence of HTML. It is the product's
composition:

- populated destinations retain page-level headings and explanatory bands;
- controls frequently sit inside rounded card stacks rather than stable tool
  panes;
- Library is a filter form followed by a card grid instead of a collection
  workspace;
- Review has the correct browser / monitor / inspector regions, but those
  regions sit below web-page orientation chrome;
- the pastel action blue with dark bold text differs visibly from the system
  blue and white label shown by the real macOS folder panel;
- spacing and radii remain generous for a sustained-use editor; and
- object identity, current event, and the next meaningful action compete with
  repeated headings and secondary explanation.

The approved IA, native title bar, native menus, native folder panel,
accessibility zoom, shared event context, Practice-loop scoping, Trim & Color,
durable jobs, and output ownership are protected. This decision is a visual
and interaction-composition proposal, not a product-scope expansion.

## Proposed direction

Adopt the inspectable **Studio Graphite** prototype as the visual foundation
for the production app after explicit operator approval.

1. Keep the real macOS title bar and traffic lights. Inside the window, use one
   compact application toolbar rather than a website masthead plus page header.
2. Preserve the four-stage workflow, but render it as a native-style segmented
   destination control. Keep Library, Settings, and Help visually separate.
3. Put current event, selected object, current job, and one primary action in
   stable toolbar or pane locations. Do not repeat a large marketing-style
   heading when a workspace is populated.
4. Use flat adjoining panes with one-pixel separators. Cards remain for
   discrete empty, warning, recovery, or result objects—not as the default
   page-composition primitive.
5. Tighten sustained-use density:
   - 11px metadata and section labels;
   - 13px operational copy and controls;
   - 15px pane titles;
   - 20px only for true empty-state or first-run headings;
   - 28–32px control heights; and
   - 4 / 6 / 8 / 12 / 16px spatial steps.
6. Use saturated macOS action blue with white primary-button text. Reserve
   green, amber, and red for explicit outcome or attention states. Selection
   may use a translucent blue field plus a blue edge.
7. Reduce radii to 5–7px for controls and bounded panels. Persistent workspace
   panes use no decorative radius or shadow.
8. Review offers two user-selectable views over the same working event and
   editorial state:
   - **Grid** scans and compares every clip in the current event with decision
     and analysis context; and
   - **Detail** keeps the clip rail, visually dominant source monitor, attached
     transport, and native-row inspector for decisions and Trim & Color.
   Selection persists when the operator switches views. Grid is not a second
   Library: Review remains current-event editorial work, while Library remains
   the cross-event reference, search, collection, and saved-selection surface.
9. Library becomes a collection workspace: event and saved-selection sources
   on the left, a compact query toolbar above, and edge-to-edge media cells
   whose metadata does not create a second card inside each thumbnail.
10. Ingest uses a source/action workspace beside durable analysis activity.
    Deliver uses an output list with state, ownership, and reveal/open actions.
11. Practice guidance is contextual and compact. It appears only when the
    working event is `Film Room Sample`.
12. Empty, loading, active, interrupted, failed, completed, and missing-media
    states use the same pane geometry so state change does not recompose the
    entire window.

## Protected product boundaries

- No timeline, tracks, effects browser, compositing, keyframes, multicam, or
  creative-grade scope.
- No fake platform chrome or custom traffic-light controls in production.
- No hidden text-only action replaced by an unlabeled icon.
- No removal of accessible names, keyboard routes, visible focus, 200 percent
  zoom, minimum-window reachability, or reduced motion.
- No change to analysis, source-footage safety, event state, output semantics,
  packaging, Blueprint semantics, or receipt history.
- No claim that a browser prototype proves native feel or human comprehension.

## Prototype acceptance

Before production implementation, the operator must be able to inspect:

- Review with a real event and with the sample event;
- selectable Review Grid and Detail views with one selection preserved between
  them;
- Library with multiple events and saved selections;
- Ingest ready, running, interrupted, and completed;
- Deliver ready and completed;
- the current versus proposed composition at 1440×900; and
- a compact-width equivalent without horizontal overflow or hidden primary
  actions.

Approval should answer:

1. Does the proposed window read as a focused desktop media workstation rather
   than a web page?
2. Is the hierarchy calm enough for sustained review while making selection,
   event, job, and next action obvious?
3. Are Library and Review recognizably part of one product?
4. Is the denser treatment still legible?
5. Should Studio Graphite replace the current Cutting Room component treatment
   while retaining its semantic color meanings?
6. Does the Review Grid make whole-event scanning available without obscuring
   the difference between event-scoped Review and cross-event Library?

## Evidence boundary

The prototype may prove layout, state coverage, copy, keyboard reachability,
responsive composition, and asset containment. It cannot prove native feel,
VoiceOver behavior, real mouse/trackpad behavior, packaged rendering, or
uncoached discovery. Those gates belong to the later production candidate.

## Rollback

Delete this decision and the prototype/foundation files. No production source,
stored event, media, package, or evidence receipt changes in the prototype
tranche.
