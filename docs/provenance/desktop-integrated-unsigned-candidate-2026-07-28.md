# Desktop integrated unsigned candidate

Status: exact integrated unsigned candidate, mechanically complete within the
authorized implementation and unsigned-build boundary, 2026-07-28. This record
binds one current whole-app identity across source, release stage, unsigned
macOS app, and DMG. It is not a new product decision, operator approval,
accessibility receipt, real-media or receiving-editor validation,
signed/notarized distribution, or release readiness.

## Authority and unchanged dispositions

This consolidation changes artifact currentness only:

- Desktop Review remains approved for production under Decision
  [0043](../../decisions/0043-desktop-review-direct-board-implementation.md).
- Desktop Ingest, Deliver, and Handoff remain authorized but not
  production-approved. Their exact operator encounters remain open.
- The shared shell and Library remain within Decision
  [0047](../../decisions/0047-desktop-shell-library-native-review-candidate.md)'s
  native-candidate authority.
- Desktop Settings and Help are authorized native secondary utilities under
  Decision
  [0049](../../decisions/0049-desktop-settings-help-native-utilities.md).
  Their exact implementation evidence is recorded separately; the operator
  encounter, accessibility, real-data recovery, and release gates remain open.
- The Desktop Activity prototype interior remains unapproved and was not
  silently adopted.
- The candidate is unsigned, unnotarized, and unstapled.

## Exact candidate identity

The checkout was dirty before this integration pass, so the base commit alone
does not identify the candidate. The source fingerprints below and the
release-stage, app, and DMG identities bind the exact candidate.

Base Git revision:
`eb3b1e59a13a2b3d9116846af16a87f7a788b881`

Primary source fingerprints:

| File | SHA-256 |
| --- | --- |
| `pipeline/app.html` | `ed9e03416c9cb3169601ff6d96c6e8fff3e00104478749bddf4883c64d88bff0` |
| `pipeline/setup.html` | `688981962d44db7f2a4c71c294108146614a445ed5a7ca709d7a91c33d5a8220` |
| `pipeline/help.html` | `84df01911ca1e8ec00cdf34dac2ae7b4743237e693476969c7d669093f5e5b3e` |
| `pipeline/release-info.html` | `6e38720e14f630eb24cfea0b8df095139d7bfd67aaba116107930e6cf4a837c6` |
| `pipeline/review-v2.css` | `4d4778b7522302a027e8c3c6f1c864a25d2df346698862bb911c4f6d98b7878a` |
| `pipeline/ingest-v2.css` | `0f7ae49b224985881ea056f1596e0708a49bc116be6c11edfd0288b5398e38db` |
| `pipeline/deliver-v2.css` | `d215f22f6a576a160aad4e139d29f0598a2052a1fcac05006a30994c69854f10` |
| `pipeline/deliver-v2.js` | `51aaaf60ba384d352cddb07a3f69908c955e5ba96905b7b3d8b133c72950ccf4` |
| `pipeline/handoff-v2.css` | `a4182ad4f3baa036e733ef3426ea79932d0c99f78f658b0ce20ee5eafeadcf9d` |
| `pipeline/handoff-v2.js` | `a8cb6edcb700cf7c49388b7543b39c4b66cf001e95b72e5d7086a02803b32e5c` |
| `pipeline/shell-v2.css` | `b83544875577a089917d949d948754f8182e43902f11d08c655a5a7e52334e40` |
| `pipeline/serve.py` | `59c94bfa14a34c240eaf7ce11cdb064349c55dd01d5f73f2d37505b977120c56` |
| `pipeline/jobs.py` | `a93adb7cde878977584e54f1fc2941d1d5df68c081ea2c558098b9058349219b` |
| `pipeline/handoff_package.py` | `df9f515655832d7e0b5640a478efe597e4c170110b0b1185cfb42ed3fe1405dd` |
| `pipeline/copy_verify.py` | `ac1da402af08e6e708992406dd3af59568725224b6905ae01e93225210c29b94` |
| `apps/shell/scripts/stage-release.py` | `75ae396b387b1b9116e20737845815d2ff61a35e222ac4544a61bf6d36f09e63` |
| `apps/shell/release-profile.yml` | `00ffe4fc7c16b1a327250c3a7d38dbb8698ddb75effd81334013b427c5eee463` |
| `apps/shell/src-tauri/build.rs` | `ad90d57c30d88bc687a5327b68cb430c6ed787b6e02ac967048333e5f0c42838` |
| `apps/shell/src-tauri/src/main.rs` | `3e542fd95df2fc9c0716cb5e807d3b3541004cf0a600fb8fd4f849216908e0ac` |
| `apps/shell/src-tauri/capabilities/console-remote.json` | `f5c964387709c26ef81ae1cf3140328d7f9a2632da02adce35ede2095eb87f13` |

Release and package identity:

| Artifact | Exact result |
| --- | --- |
| Release-stage pipeline | 44 files; tree SHA-256 `6cb55ee80c36e19ad96ee23f97c0dc557a35523225e1bb091e4247f2c5b38713` |
| Bundled pipeline | 44 files; byte-for-byte equal to release stage; tree SHA-256 `6cb55ee80c36e19ad96ee23f97c0dc557a35523225e1bb091e4247f2c5b38713` |
| Release build manifest | stage and bundle equal; SHA-256 `9918e0efcab60fa3f1e67abf0025258f4f4904e6887a86d29afaad550024b8cc` |
| Unsigned app tree | SHA-256 `edce266ae30ad03db3c67551c0cf922680a359e0fab058643ca83e1fbc741950` |
| Native executable | SHA-256 `23f3b82ae38bc6df071d186d384674edfdee8a6671279612d59035a75ef8bf33` |
| Unsigned DMG | SHA-256 `688a95211f457810c6a070c0a79a1293ef725bfaad4a87da0b9fcdb835db6347` |

The application is `Film Room` version `0.1.0`, bundle identifier
`com.filmroom.shell`, minimum macOS `12.0`, arm64. The executable carries only
the linker-generated ad hoc signature. Strict bundle verification fails because
there is no sealed resource signature, and Gatekeeper assessment does not
accept either app or DMG. No notarization submission or staple was attempted.

## Incorporated behavioral corrections

The integrated candidate includes the approved or authorized behavior and the
subsequent bounded corrections:

- one global shell and one full-width task-band architecture across all four
  workflow steps;
- direct aspect-aware Review with optional in-shell Inspect, stable card nodes
  and posters, pane-only reveal, bounded portrait sizing, and timeline I/O
  markers;
- current Review keyboard ownership and decision controls visible in the
  one-clip first-value encounter without page scrolling;
- source-general Ingest with native directory chooser, Command-O and Control-O,
  drag/drop, non-Ingest gating, and chooser recovery;
- exact Deliver manifest-currentness checks over output settings, order,
  decision revisions and contents, trims, and adjustments;
- Handoff media/source count separation, immutable job target, one-shot portable
  destination, unique-source copying, digest-verified staging reuse, stale
  partial cleanup, and auditable retry rows linked to failed, partial,
  cancelled, or orphaned work;
- Library display of operator-confirmed tags only; and
- a four-step prerequisite first-launch assistant plus recurring Settings and
  searchable Help in separate native utility windows, without duplicating the
  application workflow shell; and
- explicit remote-origin ACL grants for only the two custom utility-window
  commands used by the visible Settings and Help links; and
- release quarantine of the superseded peer Grid/Detail implementation and its
  legacy command handlers.

## Mechanical verification

The final exact source and package passed:

| Check | Result |
| --- | --- |
| Release staging and contract gate | 82 pytest checks plus all standalone contract scripts passed |
| Focused Handoff package and UI contracts | 37 passed |
| Integrated Playwright smoke | 13 passed |
| Tauri Rust tests | 4 passed |
| Native Ingest encounter | passed |
| Native Review/Inspect encounter | passed |
| Native Deliver encounter | passed |
| Native Handoff encounter | passed |
| IA, onboarding, responsive, accessibility-proxy, dynamic-state, and first-run runners | passed |
| One-clip first decision | Keep/Highlight/Reject visible without document scrolling; decision persisted |
| Release build | passed; 44 declared pipeline files and 7 core job types |
| Stage-to-bundle comparison | byte-for-byte equal |
| Unsigned package dynamic-state, backup/restore, startup-diagnostic, child-process, and listener-teardown checks | passed |
| DMG layout and checksum | passed |
| Patch whitespace | passed |

The app was also opened as the exact packaged Tauri bundle against a disposable
test root. The first-run sample, direct Review board, and optional Inspect were
inspected mechanically in the native window. Inspect was visibly present with
the shared shell, Nearby list, media-first viewer, rationale, decisions, and
bounded disclosures. The bounded accessibility snapshot enumerated the shared
shell but did not enumerate the Inspect subtree; this is recorded as open
assistive-technology evidence rather than treated as a pass. The process was
stopped after the encounter. No operator library, source media, decision, job,
or output was changed.

## Intentional fail-closed evidence

Two gates correctly remain non-green rather than being rewritten to imply
evidence that does not exist:

1. `tests/test_visual_system.py` completed its current source and stage checks,
   then reported 92 historical manifest hash mismatches and three revision
   contradictions. The current captures are not rebound to the historical
   manifest because that would require a fresh human inspection and maintainer
   receipt.
2. `scripts/release-check.sh launch-info` passed its recipient-report contract,
   then blocked because a real support contact and support schedule have not
   been designated.

These are evidence and owner gates, not hidden product-test failures.

## Open external gates

The mechanical app-build plan is complete at the unsigned candidate boundary.
Completion beyond it requires authority or equipment not available to this
implementation run:

1. operator disposition of the exact integrated Ingest, Deliver, Handoff,
   shell, and Library encounters;
2. human 800×600, 200 percent zoom, VoiceOver, high-contrast, keyboard-only,
   long-session ergonomics, and native-feel review;
3. a representative removable camera card and real-media event;
4. representative real Deliver outputs;
5. a receiving-editor review and the required second-Mac portable-package
   CapCut encounter without original-source access;
6. a real support owner and schedule;
7. Developer ID signing, notarization, stapling, and clean-account Gatekeeper
   installation of this exact candidate; and
8. a second-operator cold encounter and uninterrupted real event.

## Superseded identity versus retained findings

This record supersedes only the current whole-app artifact identity in earlier
implementation and revision records. It does not supersede their operator
observations, bounded approvals, corrective rationale, negative evidence, or
regression requirements. Those remain active within their recorded scope.
