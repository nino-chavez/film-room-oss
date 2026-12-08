# Native content-zoom and compact Review receipt

Date: 2026-07-23
Result: PASS for actual 200 percent content zoom in the exact unsigned package
Product base: `463bf0be40cdd55c78cdc0f3bd9d6f8f3d6a4b38`
Branch: `codex/film-room-native-zoom-repair`

## Finding and repair

The authorized native encounter of the exact base passed first-run setup,
synthetic onboarding, keyboard `p → Keep`, and the Publish consequence. Its View
menu had no content-zoom command, so an operator could not perform the required
actual 200 percent check. Window → Zoom was a macOS maximize action, not content
magnification.

The repaired View menu contains **Zoom In**, **Zoom Out**, and **Actual Size**.
The shell applies a bounded 50–300 percent WebView factor table, reaches exact
200 percent after four Zoom In activations from Actual Size, and returns to
100 percent with Actual Size.

The first repaired 200 percent Review encounter then exposed an open fixed
keyboard-reference panel covering editorial content. Review now collapses that
panel on entry to the effective compact layout. The remaining **? keys**
affordance is a named button. A native keyboard walk focused it and Space
reopened the complete current key grammar.

## Exact native observation

The unsigned package was launched directly from:

`apps/shell/src-tauri/target/release/bundle/macos/Film Room.app`

It used a fresh `film-room-native-test-*` profile under the macOS temporary
directory. No Application Support profile, private footage, external operator
folder, or existing Film Room process was used.

The scoped native instrumentation recorded:

- declared minimum: 800×600 logical;
- observed window: 2496×2014 physical / 1248×1007 logical;
- display scale factor: 2;
- command: `zoom-in`;
- factor: 2.00; and
- percent: 200.

At actual 200 percent:

- first-run Setup reflowed into a readable single-column task;
- both **Learn with one sample clip** and **Set up for my footage** remained
  named controls;
- the synthetic lesson opened Review;
- Keep, Highlight, Reject, the video controls, and rationale field remained in
  the macOS accessibility tree;
- the key reference did not obscure the task;
- **? keys** exposed button semantics and the help text “show the key
  reference”; and
- keyboard focus plus Space reopened the reference.

Durable visual and machine-readable evidence:

- `tests/visual/native/setup-200-percent-native.jpg`
- `tests/visual/native/review-200-percent-collapsed-keys-native.jpg`
- `tests/visual/receipts/native-content-zoom.json`

The 720×450 exact-release-stage proxy also passes with zero horizontal overflow,
an initially collapsed key reference, and a named `BUTTON` reopen control.

## Exact package identity

- Executable SHA-256:
  `d317ff5a54398294877575d154d9c6cd11a08ce9e30f1da0342443b843f7d2a8`
- Deterministic sorted file-set content hash:
  `9b3d2d02d955841b12666249daee645674424fd87bc586a8f5aa4db641bcca32`
- Release build-manifest SHA-256:
  `2b8ec6c866ed65259d1638292d9460b1d04fee251204cca9b7694c0a0db194db`
- Bundle inventory: 28,093 files; 34 declared pipeline files.
- Signature: ad hoc/linker-signed only. This is not Developer ID, notarization,
  DMG, stapling, or Gatekeeper evidence.

## Evidence boundary

This closes Film Room's missing native content-zoom affordance, actual packaged
200 percent Setup/Review interaction, and the discovered fixed-overlay defect.
It does not claim VoiceOver or high-contrast perception, founder real-footage
completion, cold second-operator comprehension, signed installation, or support
readiness.

It is Film Room product evidence only. It does not modify or satisfy
`blueprint-native.yml`, relabel any earlier Blueprint receipt, or advance
`main`.
