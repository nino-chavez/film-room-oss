# Desktop Handoff prototype

Status: standalone, inspectable design candidate. It is not production code,
does not change production Handoff, and is intentionally awaiting operator
review at the end of the current screen sequence.

The prototype organizes Handoff around one material choice:

```text
Continue on this Mac → lightweight source-reference package
Another editor       → verified portable media copy
```

Both modes show one exact package before work starts. Media contains Keep and
Highlight clips; the versioned clip map and edit plan retain every reviewed
decision, including Reject records, without adding rejected media. Opening the
screen performs no work.

From the repository root:

```sh
python3 -m http.server 8807 --bind 127.0.0.1
```

Then open:

```text
http://127.0.0.1:8807/prototype/desktop-handoff/
```

Keyboard:

- Up / Down: move through package targets
- Arrow keys: move through package contents
- Space: preview the selected media group
- Command-Return / Control-Return: activate the current package action
- Tab / Shift-Tab: move through controls
- Escape: close preview or keyboard reference
- `?`: open the Handoff keyboard reference

The footer's **Prototype state** selector is an inspection aid, not a proposed
production control. The prototype performs no file copy, folder build,
download, upload, send, editor launch, or production state change.
