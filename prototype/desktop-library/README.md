# Desktop Library working prototype

This candidate reorganizes Library around a search-and-preview loop:

1. choose All clips, an event, or an operator-saved search;
2. narrow with search and a small visible facet set;
3. move through readable results;
4. preview the selected clip without side effects; and
5. explicitly open that clip in Review when editorial work should continue.

Run from the repository root:

```sh
python3 -m http.server 8807
```

Then open:

```text
http://127.0.0.1:8807/prototype/desktop-library/
```

Useful states:

```text
?state=ready
?state=missing
?state=no-results
?state=empty
```

Prototype interactions are local to the page. No production data, source
media, review decision, saved selection, or working-event value is changed.
Operator review is deferred until the end of the current screen sequence.
