# Decision 0037 — contain Review Grid cells in the native WebKit window

Status: accepted for repair after the operator observed the exact Studio
Graphite product candidate on 2026-07-24.

## Observed failure

Product revision `b37ce28df03d1ff51f5d5ae5200a7ce89f72a0d5`
opened the new Review Grid against the operator's existing `jpo` event with
138 clips. The native WKWebView rendered clip cells as overlapping vertical
image strips. Most metadata rows disappeared underneath the next visual row,
and the contact sheet no longer afforded discrete selectable clips.

The three-clip Chromium encounter did not reproduce this. It proved the
Grid/Detail state mechanics but underrepresented the real library density and
did not exercise WebKit's sizing of a percentage-height image inside an
aspect-ratio element embedded in a button/grid item.

The operator screenshot is private live-product evidence and is not copied
into the repository. It is not relabeled as support for the repaired
candidate.

## Decision

1. Give the contact grid explicit `max-content` automatic rows.
2. Make each button a block-sized, start-aligned grid item with an explicit
   width and intrinsic height.
3. Keep the media wrapper responsible for the 16:10 aspect ratio.
4. Remove the thumbnail's intrinsic dimensions from layout by positioning it
   absolutely inside that wrapper. `object-fit: cover` remains responsible for
   portrait-versus-landscape cropping.
5. Exercise the browser encounter with at least 90 clips and portrait-shaped
   poster images. Assert stable cell/media geometry, visible metadata,
   non-overlap, vertical overflow, selection continuity, and the existing
   800×600 boundary.
6. Rebuild the exact unsigned package and inspect a derived-bundle native
   window with a dedicated synthetic Application Support profile before
   promotion, signing, or distribution.

## Protected boundaries

- Grid and Detail continue to share selection, decisions, filters, and current
  event.
- Library remains the cross-event collection surface.
- No operator footage, decision, adjustment, output, or configuration may be
  changed by the repair verification.
- The failed `b37ce28` native observation remains failed evidence.
- Browser geometry is regression evidence; it does not replace the repaired
  native-window check.

## Rollback

Revert this decision, the four contact-sheet sizing declarations, and the
high-density fixture/assertions. No data migration or stored-state rollback is
required.
