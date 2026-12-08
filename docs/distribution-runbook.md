# Film Room distribution runbook

Status: exact signed/notarized assisted-beta candidate passes machine trust
gates; clean-install, support-owner, and human-operation gates remain. This
guide is the canonical owner for the app lifecycle. The event-day runbook
begins only after activation succeeds.

The current readiness verdict, journey audit, launch levels, and ordered backlog
are in `docs/launch/readiness-plan.md`. Use
`docs/launch/visual-system-audit-plan.md` for the product-experience gate and
`docs/launch/cold-install-receipt.md` for the second-operator proof.

## Supported first release

- Direct, signed, notarized DMG for Apple-silicon Macs running macOS 12 or later.
- Assisted design-partner beta. Self-service marketing and purchase are deferred
  until a second operator completes the cold-install receipt.
- Core local ingest, review, render, report, and generic handoff. Founder gallery,
  photography-repository, launchd, and browser-wrapper integrations do not ship.
- All mutable state lives in the user's Film Room app-data directory or in folders
  the operator explicitly selects. Signed application resources are read-only.

## Install and trust

The release owner builds the pinned vendor runtime, builds the app, signs nested
code and the outer bundle, notarizes the DMG, staples it, and records Gatekeeper
verification for both the app and DMG. The final installation receipt must come
from a clean macOS account or VM that has no source checkout, Node, Homebrew,
Google Drive, photography repository, or founder configuration.

Film Room now builds the GPL-enabled FFmpeg sidecars from four exact, hashed
source inputs under its own recipe. The generated source bundle includes those
compressed inputs, applicable license texts, the executable recipe, a hash
manifest, and an unsigned-binary receipt; it travels inside the app at
`Contents/Resources/legal/dist/ffmpeg-source`. `scripts/release-check.sh license`
fails closed when that evidence or the sidecars differ. This is a technical source
and build-evidence gate, not legal advice or a determination of codec-patent and
territory-specific obligations. The signed-candidate receipt must still prove the
bundle is present and readable after packaging.

For native diagnostics before a signed candidate is available, maintainers may run
`bash apps/shell/scripts/build-audit-app.sh`. It creates `Film Room Audit.app`
under Tauri's local bundle output with a distinct audit identifier, no sample,
no release manifest, an audit-only marker, and no Developer ID signature. It is
only for native startup/resize/lifecycle validation on this machine. It must not
be distributed, renamed to Film Room, used for Gatekeeper evidence, or counted as
the package gate. The build boundary and hashes are recorded in
`docs/launch/receipts/distribution/2026-07-22-audit-app.md`.

The approved sample-inclusive release app builds and passes the production
bundle verifier. Its unsigned hashes and exact trust boundary are recorded in
`docs/launch/receipts/distribution/2026-07-22-unsigned-sample-package.md`.
Exact `7f099b7` also passes bundled dynamic-state timing, byte-exact
backup/restore, component-specific startup faults, and deep-scroll destination
entry; see
`docs/launch/receipts/visual-system/2026-07-23-destination-entry-closure.md`.
The drag-to-Applications DMG layout can now be built and mounted read-only
without credentials using `scripts/release-check.sh dmg-layout`. Host-level
preflight passes for both the Developer ID Application identity and Apple
notarization API access; see
`docs/launch/receipts/distribution/2026-07-23-apple-credential-preflight.md`.
The exact local-only layout hashes and mounted contents are recorded in
`docs/launch/receipts/distribution/2026-07-23-unsigned-dmg-layout.md`.
Exact product `7cfcd7b` is now Developer-ID signed, notarized, stapled, and
Gatekeeper-assessed as an app and drag-to-Applications DMG. Its Apple request
IDs, final hashes, signed-sidecar identity checks, layout proof, and packaged
child lifecycle are recorded in
`docs/launch/receipts/distribution/2026-07-23-signed-notarized-dmg.md`.
The artifact remains controlled and local until its clean-account install,
support owner, and human-operation gates pass.

## Configure and activate

First launch must open the setup wizard. The operator can rehearse the product's
decision loop with bundled synthetic footage before choosing folders, or configure
an archive location, finished-work folder, camera file patterns, and optional brand
assets to use real footage. Film Room explains warnings in terms of the capability
that is missing and how to fix it. Settings and Help remain available afterward.

Activation is complete only when the operator makes and follows one intentional
decision on the bundled sample in five minutes or less, then reaches useful real
output in 20 active minutes or less with no engineer intervention. A successful
save of settings or an empty home screen is not activation evidence.

Before the second-operator walk, execute the visual and interaction system audit
against the actual release profile.

**This step is no longer mechanically enforced.**
[Decision 0069](../decisions/0069-retire-the-hash-bound-visual-evidence-bundle.md)
retired the hash-bound capture bundle, so `scripts/release-check.sh visual-system`
now runs copy and property contracts only — it will pass whether or not a screen
renders correctly. Generate captures with `tests/run_*_visual.py` and have a person
look at them. Read the absence of a gate as an absence, not as a lighter one.

## Operate

After activation, follow `docs/event-day-runbook.md`. That runbook's launchd and
source-checkout instructions are legacy pilot operation; they are not the app's
distribution model.

## Back up and recover

The Operator guide exposes **Download backup**. Its checksummed ZIP contains the
SQLite substrate (including decisions and captions), operator configuration,
brand path configuration, job history, and a readable JSON export. It explicitly
excludes source footage, referenced brand PNGs, and rebuildable proxies, renders,
thumbnails, handoff links, and logs.

Restore validates ZIP paths, size, inventory hashes, JSON, SQLite integrity, and
required tables before replacing anything. It refuses while work is queued or
running, requires the typed phrase `RESTORE`, replaces each state file atomically,
and writes a pre-restore rollback backup. The operator then quits and reopens the
app. `scripts/release-check.sh backup-restore` proves backup, mutation, restore,
rollback, and source preservation with a disposable release profile. The exact
packaged-window receipt remains required before beta.

## Update and rollback

The first beta may be installed manually. Before a second app release, test an
upgrade from the prior database/config fixtures and a rollback after a failed
migration. Never overwrite the only copy of an operator database during migration.

The schema now has an explicit version. Opening an older database first writes a
verified SQLite recovery copy, then creates/rebuilds schema inside one immediate
transaction. A failed step rolls that transaction back; a database from a newer
Film Room build is refused without modification. The rollback helper validates
the old database, preserves the current migrated state, and atomically restores
the selected pre-migration copy. `scripts/release-check.sh upgrade-rollback`
proves upgrade, injected failure, future-version refusal, and reverse restore
against `tests/fixtures/schema-v0.sql`. The exact second-release candidate must
still repeat this test with a copy of the immediately prior shipped database and
config.

## Export and exit

The Operator guide provides the standalone readable JSON export and a separate
destructive exit flow. Exit first writes and verifies a restorable package under
`<finished-work folder>/Cutting Board Exports/`, outside app data. Only then, after the
operator types `DELETE LOCAL CUTTING BOARD DATA`, it deletes the Cutting Board database,
configuration, proxies, thumbnails, renders, logs, recovery copies, and old startup
diagnostic. It does not recurse over the app-data root, source folder, archive
folder, or finished-work folder.

The endpoint is disabled outside the packaged release profile, refuses unsafe or
workspace-like app-data roots, refuses an export destination inside app data, and
refuses while work is queued or running. `scripts/release-check.sh
export-delete-confirm` tests the confirmation, surviving exit package, and source
sentinel in a disposable profile. Packaged UI observation remains required.

## Release command

Run `scripts/release-check.sh all`. The command fails closed at the first missing
or failing requirement. Individual gates may be run by name while implementing
them: `runtime` proves the locally assembled sidecars/imports, `package` stages
and verifies the complete unsigned app, and `contract` validates the lifecycle
contract. A passing runtime gate is necessary but does not substitute for the
sample-inclusive package receipt.
`scripts/release-check.sh dmg-layout` proves only the mounted installer shape;
it is deliberately available before credentials so layout defects cannot hide
behind signing access.
`scripts/release-check.sh signed-artifact` rechecks an already signed and
stapled app/DMG without rebuilding or contacting Apple's notary service. The
exact signed package receipt now passes; the clean-account cold-install receipt
does not.

### Rust toolchain on a macOS 27 build host

Every Rust build in this repository uses the toolchain pinned in
`rust-toolchain.toml`; rustup selects it automatically. It must stay at 1.98.0
or later. Older compilers strip proc macros and the app executable into a layout
that macOS 27's dyld refuses to load: the build fails with `E0463 can't find
crate`, or worse, an app builds that cannot launch on macOS 27. Do not work
around it with `-no_fixup_chains` or an explicit `--target`;
[Decision 0072](../decisions/0072-pin-rust-for-macos-27-builds.md) records why.

`verify-bundle.py` and `verify-audit-bundle.py` fail if dyld rejects any Mach-O
file in the app. The check sees only what the build host's dyld enforces, so a
pass on a macOS 26 host says nothing about this rule. A signed receipt records the
host SDK version (`xcrun --show-sdk-version`) and linker version (`ld -v`) next to
`rustc`, because the SDK version decides whether dyld applies the rule.
