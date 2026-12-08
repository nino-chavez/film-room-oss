# Desktop Deliver prototype

Status: standalone, inspectable design candidate. It is not production code and
does not authorize changes to production Deliver.

The prototype reorganizes Deliver around one selected recipient output:

```text
Choose output → inspect exact manifest → adjust by exception
→ generate locally → recover if needed → reveal files
```

It covers Reviewed clips, Highlight reel, Event report, Caption drafts,
Generated files, incomplete Review, local generation progress, exact-file
recovery, and completion. The footer's **Prototype state** selector is an
inspection aid, not a proposed production control.

From the repository root:

```sh
python3 -m http.server 8807 --bind 127.0.0.1
```

Then open:

```text
http://127.0.0.1:8807/prototype/desktop-deliver/
```

Keyboard:

- Up / Down: move through outputs while the output rail is focused
- Arrow keys: move through the active media manifest
- Space: play or pause the selected manifest clip
- Command-Return / Control-Return: activate the current primary action
- Tab / Shift-Tab: move through controls
- Escape: close preview or keyboard reference
- `?`: open the Deliver keyboard reference

The prototype performs no rendering, copying, uploading, publishing, file
writes, or production state changes.
