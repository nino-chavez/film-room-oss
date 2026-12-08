# Decision 0017 — resolve sample thumbnails in packaged and staged profiles

Status: accepted for the semantic task-context candidate after exact native
package inspection.

## Context

The exact rebuilt package installed the approved synthetic sample into its
guarded native-test profile, but Review replaced the media slot with `review
media unavailable — SAMPLE-001`. The copied MP4, generated JPEG, database row,
full media response, and byte-range response were all present and correct.

Packaged profiles store app-owned paths as `proxies/...`; staged browser
profiles store them as `data/proxies/...`. The client thumbnail mapper matched
only the substring `/proxies/`. It therefore transformed the staged path but
left a packaged `proxies/...SAMPLE-001.mp4` unchanged, requested that video path
as an image, and invoked the missing-media fallback when the image decode
failed.

## Decision

The shared thumbnail mapper replaces `proxies/` when it occurs either at the
start of an app-owned path or after a path segment. The remainder of the media
authorization, storage, sample, and missing-media contracts is unchanged.

## Evidence boundary

Automated browser evidence must prove both mappings:

- `proxies/Film Room Sample/SAMPLE-001.mp4` becomes
  `/media/thumbs/Film%20Room%20Sample/SAMPLE-001.jpg`; and
- `data/proxies/Film Room Sample/SAMPLE-001.mp4` becomes
  `/media/data/thumbs/Film%20Room%20Sample/SAMPLE-001.jpg`.

The exact rebuilt native package must then install the synthetic sample and
expose its playable Review media instead of the unavailable fallback. This
evidence uses only the approved bundled sample and a guarded disposable
native-test profile.

## Rollback

Revert this decision with the one thumbnail-path expression and its focused
source/browser assertions. Preserve Decision 0016 and all comparison evidence.
