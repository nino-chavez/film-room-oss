# Decision 0018 — close the look-and-feel foundation without hiding evidence gaps

Status: accepted for the isolated look-and-feel closure candidate based on the
exact `cafdad586d4b252b08492b27c672750c9a4047a8` product boundary.

## Context

Film Room already had a selected visual direction, generated desktop colors,
shared primitives, responsive layouts, deterministic screenshots, a component
catalog, and comparative workflow evidence. The audit was nevertheless hard to
answer as a product question:

- colors were generated, but production pages still contained a second layer of
  literal media, code, selected-state, and foreground colors;
- the design reference named a five-step operational type scale while production
  CSS still used eleven small numeric sizes;
- Help and Release Information independently restated the same reading layout;
- spacing, density, layout, component, and comparable-product findings were
  distributed across several documents with no single closure status; and
- missing dynamic, assistive, signed-install, and human evidence could be
  confused with unfinished visual-system source work.

## Decision

1. `packages/design-tokens/tokens.json` remains the source of truth for the
   desktop palette, native system font stacks, operational and document type
   scales, spacing, radii, layout widths, control floor, and surface treatment.
2. Production UI source may not introduce raw color or numeric `font-size`
   declarations. Media black, log/code black, on-color foregrounds, and grade
   tint colors are semantic generated tokens rather than an undocumented second
   palette.
3. The operational workspace uses five type roles: micro, body, control, title,
   and page. Help and Release Information use a separate three-step reading
   scale because long-form comprehension is a different density job.
4. Help and Release Information share one `.doc-page` grammar and 780px reading
   width. App, Setup, and document maximum widths are generated layout tokens.
5. Spacing keeps the documented 4/8/12/16/24px base rhythm. Existing 6/10/14/18/
   20/28px values are allowed only as local optical or container geometry; they
   do not create new semantic spacing roles.
6. The exact closure status for color, typography, spacing, layout, density,
   components, motion, iconography, native chrome, accessibility, and comparison
   findings lives in `docs/design-system/look-and-feel-closure.md`.
7. “Implemented,” “verified,” “human-gated,” and “deliberately deferred” remain
   distinct. A source repair is not relabeled as an observed founder, VoiceOver,
   signed-install, dynamic-job, or second-operator result.
8. This tranche changes no media analysis, editorial decision, output,
   publishing, filesystem, Blueprint semantic, or launch-readiness behavior.

## Evidence boundary

The candidate must prove:

- token code generation is reproducible;
- production App, Setup, Help, and Release Information contain no raw color
  literals or numeric `font-size` declarations;
- normal text and selected-control foregrounds retain mechanical contrast;
- exact staged first-run, Settings recovery, sample Review, long/adversarial
  Library, accessibility/zoom proxy, Help, and Release Information captures have
  no horizontal overflow or clipped primary action at the audited sizes;
- visual manifest hashes and lineage match the candidate;
- source, first-run, rendered-data/CSP, release-profile, window, lifecycle, and
  package contracts remain green; and
- an exact unsigned package starts and stops cleanly from a disposable profile.

That evidence does not close VoiceOver, actual 200 percent zoom, signed DMG,
uninterrupted founder real-event completion, cold second-operator comprehension,
or the missing real dynamic-state matrix.

## Rollback

Revert this decision with the token additions, generated CSS, production
tokenization, shared document styles, closure matrix, focused assertions, and
current-candidate captures. Preserve the prior UX, comparable-product, founder,
and Blueprint histories.
