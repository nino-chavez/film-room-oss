# Desktop Library prototype brief

Status: working design candidate. Operator review is intentionally deferred.

## Product question

How should an operator find and reopen clips across events without turning
Library into a second Review workspace or compressing hundreds of clips into an
unreadable contact sheet?

## Authority

- `docs/product-baseline.md`
- Decision 0033, especially Library as the persistent **All events** exception
- `docs/design-system/interaction-contract.md`
- the current search, facet, saved-selection, missing-media, and Review-entry
  behavior in `pipeline/app.html`

## Candidate contract

1. Library answers one job in five seconds: **find clips across events**.
2. Search is the primary entry. Events and operator-saved searches provide
   durable scope; decision, tag, date, and availability are query facets.
3. Results are large enough to recognize. A selected result receives an
   uncropped, bounded Inspect region with event, decision, tags, rationale, and
   media availability.
4. Selecting or previewing a clip is read-only. It does not change the working
   event, the Review decision, the rationale, trim, color, source media, or any
   output.
5. **Open in Review** is the explicit boundary. It names the event that will
   become current before navigation.
6. Saved searches store the operator's current query and facets. They are named
   queries, not editorial collections and not automatic analysis groupings.
7. Missing media retains clip identity, event, decision, rationale, and the
   Review route. The placeholder never implies that editorial work was lost.
8. The first row exposes only the highest-use facets. Less frequent capture,
   lens, and availability controls sit behind **More filters**.

## Keyboard model

- `Command-F`: focus Library search
- Arrow keys: move spatially through visible results
- `Space`: play or pause the selected preview
- `Return`: open the selected clip in Review
- `Escape`: clear search, close a disclosure, or close keyboard help
- `?`: open the complete key reference
- `Tab`: conventional control navigation

Shortcuts do not fire while typing except `Escape` and the conventional
Library `Command-F` command.

## States in scope

- populated All events
- event, decision, tag, date, availability, and free-text filtering
- operator-saved search creation and application
- selected available clip
- selected missing-media clip
- filtered no results
- empty Library
- 1440×900, 800×600, and 720×450 effective 200-percent containment

## Outside this prototype

- production implementation or schema changes
- Review decisions, rationale editing, trim, correction, or analysis guidance
- event creation, source reconnection, output generation, and handoff
- team-resolution design
- global Activity, Settings, Hosted Review, and Public Entry
- automatic editorial collections or identification of athletes
