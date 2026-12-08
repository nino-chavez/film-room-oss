# Decision 0038 — make editor playback keys own a real shuttle contract

Status: accepted for repair after the operator stopped the 2026-07-24 shipment
on the exact `72b7d26` native candidate.

## Observed failure

The Review source monitor advertised `Space`, `J/K/L`, arrow, and `I/O`
playback controls, but the behavior did not match that promise:

- playback at the end of a clip did not reliably restart;
- after clicking a transport button, focus stayed on a button and the document
  shortcut guard ignored subsequent playback keys;
- `J` paused and jumped backward by one second instead of shuttling; and
- `L` started at 2× and toggled between 2× and 1× rather than following the
  standard repeated-key shuttle model.

No signed or uploaded artifact was produced after the report. Distribution
remains stopped until this repair is observed in the native app.

## Decision

1. `Space` toggles normal 1× playback and restarts from zero at the clip end.
2. `K` stops playback or reverse shuttle and resets the next forward play to
   1×.
3. Repeated `L` presses shuttle forward at 1×, 2×, 4×, then 8×.
4. Repeated `J` presses continuously shuttle backward at 1×, 2×, 4×, then 8×.
   Reverse uses a bounded animation-frame clock because WebKit media elements
   do not provide portable negative playback rates.
5. Left and right arrows stop the shuttle and move one 30 fps frame.
6. Transport keys remain active after clicking a transport button. Editable
   fields still own their keystrokes, and Space continues to activate unrelated
   buttons rather than unexpectedly playing video.
7. Moving to another clip stops the previous clip's forward or reverse shuttle.

## Evidence

The high-density editor encounter must exercise the keys while a transport
button owns focus, including end restart, continuous and accelerated reverse,
forward speed progression, `K` stop/reset, Space play/pause, frame stepping,
and existing `I/O` trim behavior.

Browser evidence is a mechanical regression check. The operator's fresh native
encounter remains the release gate.

## Rollback

Revert this decision and the transport state machine. No saved edit, decision,
database, or media migration is involved.
