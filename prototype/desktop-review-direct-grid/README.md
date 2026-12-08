# Direct Review Grid prototype

Status: exact Review-board and media-first Inspect design reference approved
for bounded production implementation by Decision 0043.

This is the replacement concept for the rejected Grid / Detail split. The
review board is the complete repetitive loop; Inspect is an optional
frame-accurate workspace that stays open while the operator moves between
clips. The current revision makes selected media primary, reduces Nearby to
seven clips in one bounded rail, caps the control stack, lets portrait media
grow with useful window height, and places I/O markers in the playback timeline
instead of over the footage. It adds no focus modes. See
[`../../docs/product-baseline.md`](../../docs/product-baseline.md) and
[Decision 0043](../../decisions/0043-desktop-review-direct-board-implementation.md).
Approval applies to this fingerprinted design candidate; it is not evidence
that the production or packaged application now conforms.

From the repository root:

```sh
python3 -m http.server 8807 --bind 127.0.0.1
```

Then open:

```text
http://127.0.0.1:8807/prototype/desktop-review-direct-grid/
```

The prototype uses existing local poster frames and proxy media in `data/`.
All decisions and adjustments are temporary browser state.

Keyboard:

- Arrow keys: move spatially through Review
- Up / Down in Inspect: previous / next clip while Inspect stays open
- Left / Right in Inspect: step one frame
- Space: play / pause
- J, K, L: reverse, stop, forward
- P, H, X: Keep, Highlight, Reject and advance
- T: edit the selected clip's optional operator rationale
- U: return selected clip to Undecided
- N: next undecided
- Enter: Inspect
- Escape: return to Review
- I, O: set trim in / out in Inspect
- Command-Z / Control-Z: undo
- ?: keyboard reference

Review organization:

- Order: Suggested or Capture
- Group: None, Capture blocks, or operator-marked Matches
- Reorganizing the board preserves the selected clip and all operator work
- Match marks are edited in Inspect and apply forward in capture order
