# Cutting Board privacy and data handling

Status: product behavior and exact signed-package lifecycle verified;
cold-operator receipt pending

## Short version

Cutting Board analyzes footage on the operator's Mac. It binds its working service to
loopback, has no product analytics or hidden telemetry, and does not upload or post
footage automatically. The operator explicitly chooses source/archive and
finished-work folders. A cloud-sync provider may transmit files placed in a
provider-managed folder; that transmission is the provider's behavior, not a Film
Room upload.

## What Cutting Board stores

- The local SQLite library: source paths and hashes, clip boundaries, analysis
  features/events, operator decisions and rationales, captions, and job history.
- Machine-local configuration: archive path, finished-work path, filename
  patterns, and paths to optional brand assets.
- App-owned proxies, thumbnails, analysis intermediates, renders, logs, recovery
  backups, and a startup diagnostic if launch fails.
- Generated deliverables and exit packages in the operator-selected
  finished-work folder.

Signed application resources are treated as immutable. Mutable data belongs in
per-user app data or folders the operator explicitly selected.

## What leaves the Mac

Nothing is transmitted by Film Room's core 0.1 workflow. There is no account,
cloud library, advertising identifier, analytics SDK, crash upload, automatic
update request, automatic publishing, or background support upload. Opening a
local path in Finder and downloading an export from the loopback service remain
local operations.

If an operator places sources or outputs inside iCloud Drive, Google Drive,
Dropbox, a NAS, or another synchronized/mounted location, that service can move
the files under its own settings and terms. Cutting Board must not describe that as
an app-managed backup.

## Identity and editorial authority

Cutting Board may detect visual/action hints but does not assign real-world player
identity. Hints remain labeled as analysis and the operator's Keep, Highlight,
Reject, tags, rationales, and caption edits remain authoritative. The product does
not silently delete a Reject or convert a score into an editorial decision.

## Exports, backups, and support diagnostics

- The readable JSON export includes database tables and non-secret configuration,
  including local file paths, rationales, captions, and job details. It does not
  copy source media.
- A restorable backup adds the SQLite database and configuration. It excludes
  source footage, referenced brand PNGs, and rebuildable media.
- Event reports can contain frames from footage and should be shared as private
  recipient material unless the operator has rights to publish them.
- `startup-error.txt` and job logs can contain local paths and error details. The
  operator inspects and shares them manually; Cutting Board never sends them itself.

Treat all exports, backups, reports, and diagnostics as private operator data.
Do not request source footage for support unless reproduction cannot proceed with
the synthetic sample and the operator explicitly chooses to share it.

## Leaving Cutting Board

The exit flow writes and verifies a backup/readable export under the configured
finished-work folder before it deletes known Cutting Board-owned app data. It requires
the typed phrase `DELETE LOCAL CUTTING BOARD DATA`. It does not delete source footage,
archive contents, referenced brand PNGs, or finished-work files.
