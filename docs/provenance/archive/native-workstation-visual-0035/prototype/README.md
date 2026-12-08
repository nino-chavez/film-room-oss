# Studio Graphite native-workstation prototype

Status: historical visual evidence. This inspectable prototype was required by
Decision 0035 and remains runnable from its archive path for reproducibility.
It is not the current Desktop Review design foundation. See
[`../../../../product-baseline.md`](../../../../product-baseline.md).

It changes no production Film Room UI.

From the repository root:

```bash
python3 -m http.server 8042
```

Then open:

`http://127.0.0.1:8042/docs/provenance/archive/native-workstation-visual-0035/prototype/`

Review controls:

1. Toggle **Current** and **Native proposal**.
2. In Review, switch **Grid** and **Detail**. Select a clip in Grid, open it in
   Detail, and confirm the same clip remains selected. `G` and `D` provide
   keyboard routes.
3. Confirm Review Grid says **Current event only** while Library still exposes
   all events, collections, cross-event search, and saved selections.
4. Inspect Library, Ingest, and Deliver.
5. Switch between `jpo` and `Film Room Sample`; the Practice loop must appear
   only for the sample.
6. In Ingest, inspect ready, running, interrupted, and completed.
7. Resize to an 800px-wide viewport; the primary actions must remain reachable
   without horizontal document overflow.

The prototype uses only repository-local synthetic media and screenshots. The
drawn title bar exists only to make the browser review read as a complete
window. Production must retain the real native title bar and menus.
