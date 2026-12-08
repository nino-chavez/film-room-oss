# Desktop Settings, Help, and first-launch utility evidence

Status: mechanically implemented, responsively inspected, rebuilt into the
current unsigned application and DMG, 2026-07-28. Decision
[0049](../../decisions/0049-desktop-settings-help-native-utilities.md)
authorizes this bounded correction.

This record does not establish comprehensive accessibility, human native feel,
successful recovery against irreplaceable operator data, signed distribution,
or release readiness.

## Implemented boundary

The candidate separates three concerns that previously competed in one cramped
page:

- first launch is a four-step prerequisite assistant: **Start**, **Footage**,
  **Finished work**, and **Ready check**;
- recurring Settings is a native secondary window with **Storage & media**,
  **Delivery identity**, **Machine check**, and **Data & recovery**; and
- Help is a separate searchable operator-guide window with task topics,
  contextual entry, and no state-changing recovery controls.

The first-launch assistant asks only for the footage archive, a
default-or-edited camera filename pattern, and the finished-work folder.
Optional verified-copy storage, delivery identity, backup, restore, and
Film Room-owned data removal are deferred to recurring Settings. Add footage
repair may reopen the relevant prerequisite step while preserving source,
transfer choice, and event.

The native shell creates one `Film Room Settings` window and one
`Film Room Help` window. Reopening focuses the existing utility. `Command-,`
opens Settings, `Command-Shift-/` opens Help, and **Done** returns focus to the
main console before destroying only the validated utility window. Browser
development fallbacks reuse the same documents without claiming a native
window boundary.

The application is served from a dynamic trusted loopback origin. Tauri
2.11.1 enforces ACL resolution for custom commands invoked by remote origins,
so the build manifest explicitly registers `open_utility_window` and
`close_utility_window`, and the loopback capability explicitly allows only
those two application commands.

## Exact source candidate

The checkout was already dirty, so the base commit alone does not identify
this candidate. Base Git revision:
`eb3b1e59a13a2b3d9116846af16a87f7a788b881`.

| File | SHA-256 |
| --- | --- |
| `apps/shell/src-tauri/build.rs` | `ad90d57c30d88bc687a5327b68cb430c6ed787b6e02ac967048333e5f0c42838` |
| `apps/shell/src-tauri/src/main.rs` | `3e542fd95df2fc9c0716cb5e807d3b3541004cf0a600fb8fd4f849216908e0ac` |
| `apps/shell/src-tauri/capabilities/console-remote.json` | `f5c964387709c26ef81ae1cf3140328d7f9a2632da02adce35ede2095eb87f13` |
| `pipeline/app.html` | `ed9e03416c9cb3169601ff6d96c6e8fff3e00104478749bddf4883c64d88bff0` |
| `pipeline/setup.html` | `688981962d44db7f2a4c71c294108146614a445ed5a7ca709d7a91c33d5a8220` |
| `pipeline/help.html` | `84df01911ca1e8ec00cdf34dac2ae7b4743237e693476969c7d669093f5e5b3e` |
| `pipeline/release-info.html` | `6e38720e14f630eb24cfea0b8df095139d7bfd67aaba116107930e6cf4a837c6` |
| `tests/capture_first_run_entry.cjs` | `6de5eecc2254bc003f6a373b236a8b22abd23759a73649dafbcc0ff3955f0176` |
| `tests/test_visual_system.py` | `c3a9a2870dfbe6087fd3673adf333ad1331a0437b44879ce2aa6530fd52ba5ae` |
| `tests/test_desktop_deliver_contract.py` | `103d788f5dbd87b9509a25115d5dbbedea622fb24909574f4c721e468f5ec424` |
| `tests/test_ia_implementation.py` | `3b3afdd3a1a94ea89601392a7dd694870409b74f12e2327f4735ecc7504da001` |
| `decisions/0049-desktop-settings-help-native-utilities.md` | `462b7e6f59d8c92f7eafed8a8e10bc30014ada7c647dfe4d454d2b20dcdd9744` |

## Exact packaged candidate

`bash apps/shell/scripts/build-release.sh` passed and produced 44 declared
pipeline files. `bash apps/shell/scripts/build-dmg.sh` produced the current
unsigned DMG.

| Artifact | Exact result |
| --- | --- |
| Release-stage pipeline | 44 files; tree SHA-256 `6cb55ee80c36e19ad96ee23f97c0dc557a35523225e1bb091e4247f2c5b38713` |
| Bundled pipeline | 44 files; byte-for-byte equal; tree SHA-256 `6cb55ee80c36e19ad96ee23f97c0dc557a35523225e1bb091e4247f2c5b38713` |
| Release build manifest | SHA-256 `9918e0efcab60fa3f1e67abf0025258f4f4904e6887a86d29afaad550024b8cc` |
| Unsigned app tree | SHA-256 `edce266ae30ad03db3c67551c0cf922680a359e0fab058643ca83e1fbc741950` |
| Native executable | SHA-256 `23f3b82ae38bc6df071d186d384674edfdee8a6671279612d59035a75ef8bf33` |
| Unsigned DMG | SHA-256 `688a95211f457810c6a070c0a79a1293ef725bfaad4a87da0b9fcdb835db6347` |

The staged and bundled utility documents match byte for byte:

| Packaged document | SHA-256 |
| --- | --- |
| `pipeline/app.html` | `c72e796edca2d4929a5d4e5490f810fab68c03aa32a61fcd9b445d952e4da201` |
| `pipeline/setup.html` | `688981962d44db7f2a4c71c294108146614a445ed5a7ca709d7a91c33d5a8220` |
| `pipeline/help.html` | `84df01911ca1e8ec00cdf34dac2ae7b4743237e693476969c7d669093f5e5b3e` |
| `pipeline/release-info.html` | `6e38720e14f630eb24cfea0b8df095139d7bfd67aaba116107930e6cf4a837c6` |

`app.html` differs from source by the declared release-profile transform.

## Responsive and functional evidence

The exact staged browser documents were inspected at 1440×900,
800×600-equivalent, and 200-percent-zoom-equivalent viewports:

- each first-launch step exposes one bounded decision and one next action;
- the wide flow has no document scroll on the Ready check;
- compact and zoomed flows preserve the task, progress, and next action without
  horizontal overflow;
- recurring Settings changes from a category rail to a compact category strip;
- Help preserves search, current-topic indication, and requested-topic
  alignment at compact size; and
- the full first-run flow saved a valid isolated configuration and continued
  to `/?start=ingest`.

The captured first-run receipt records
`bounded_four_step_setup`, `optional_identity_deferred_to_settings`,
`live_next_action: "Save and continue"`, and successful navigation to Ingest.
It is browser UI-contract evidence, not a human or packaged-native receipt.

## Packaged native encounter

An isolated packaged application encounter confirmed that first launch shows
the four-step assistant and that `Command-,` opens a separate
`Film Room Settings` window without the main workflow shell. The initial
**Done** implementation exposed a real native defect: awaiting a close request
from the same webview did not reliably complete. The command now focuses the
main console and destroys only the validated `settings` or `help` auxiliary
window.

The first operator review of the rebuilt main app then exposed a second native
defect: Settings and Help opened from the macOS menu but not from the visible
webview links. The loopback capability named the windows and plugin
permissions, but did not grant the two custom application commands after the
Tauri remote-origin ACL correction. The build now declares those commands in
the application manifest and the remote capability allows exactly them.

The rebuilt isolated app was exercised through the visible links:

- **Operator guide** opened `Film Room Help` with Ingest return context;
- **Open Data & recovery** opened `Film Room Settings` at the Recovery section;
- Settings **Done** destroyed Settings and returned focus to the main window;
- reopening Help focused the existing Help window; and
- Help **Done** destroyed Help and returned focus to the main window.

The final rebuilt `Film Room.app` was then relaunched against the operator's
existing local state. Its visible Settings link opened
`Film Room Settings`, Settings **Done** returned to Ingest, and its visible
Help link opened `Film Room Help` with the correct Ingest context. No setting,
source, event, decision, output, backup, or local-data control was changed.

## Mechanical verification

The source candidate passed:

- `cargo fmt --check` and four Tauri Rust tests;
- generated application ACL permissions for only
  `open_utility_window` and `close_utility_window`;
- focused IA, first-run, visual-system, lifecycle, onboarding, release-profile,
  and utility-route contracts;
- JavaScript syntax checks;
- exact first-run browser capture;
- release staging, optimized Tauri app build, 44-file bundle verification,
  stage-to-bundle comparison, and DMG creation; and
- scoped patch whitespace verification.

The current whole-application bytes are also bound by the
[Desktop integrated unsigned candidate](desktop-integrated-unsigned-candidate-2026-07-28.md).

## Open gates

The implementation is ready for operator inspection, not release declaration.
Open gates remain: human keyboard-only and assistive-technology review, real
backup/restore and scoped-removal recovery exercises, long-session native-feel
review, signed and notarized distribution, and cold installation on a second
account or Mac.
