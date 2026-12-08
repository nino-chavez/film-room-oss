# Desktop Ingest prototype

Status: standalone, inspectable design candidate. It is not production code and
does not authorize changes to production Ingest.

This prototype demonstrates one stateful footage-preparation task:

```text
Choose footage → assign event → choose transfer only when needed
→ prepare locally → recover if needed → open Review
```

It covers an ordinary local folder used in place, a removable camera card with
explicit copy-and-verify versus analyze-in-place paths, new and existing event
assignment, blocking setup repair with preserved inputs, queued and running
work, interruption, recoverable failure, and the completed Review handoff.
The footer’s **Source example** and **Prototype state** selectors are
inspection aids and are not proposed as production controls.

From the repository root:

```sh
python3 -m http.server 8807 --bind 127.0.0.1
```

Then open:

```text
http://127.0.0.1:8807/prototype/desktop-ingest/
```

Keyboard:

- Command-O / Control-O: simulate choosing a footage folder
- Tab / Shift-Tab: move through controls
- Enter: activate the focused action
- Escape: close Setup or the keyboard reference
- ?: open the Ingest keyboard reference

The prototype performs no copying, verification, analysis, file writes,
uploads, or production state changes. **Open Review** hands off to the approved
standalone Desktop Review prototype.
