# Decision 0063 — refresh the beta surface while preserving the signed-candidate hold

Date: 2026-08-10
Status: accepted for the bounded page refresh by the operator's direction to
"do all." Replacement publication of the current signed DMG remains blocked
by the exact license choice below.
Product source revision: `e032fb917a0959d8b22d9c9e5f08fcc6a6ca046a`

## Context

The live private-beta page still represented the July 28–29 product surface
and linked the exact unsigned artifacts authorized by Decision 0055. The
current macOS candidate now includes the approved completed-event cleanup,
the proxy-encoder isolation repair, and the current Review shell. It is
Developer ID signed, Apple-notarized, stapled, installed locally, and accepted
by Gatekeeper on this Mac.

The operator directed Film Room to update the marketing surface and point it
to the current DMG. That direction authorizes the release attempt and the page
refresh. It does not by itself select a software-license regime or establish a
commercial license that has not been produced.

The exact current app still packages Ultralytics 8.4.102 and the
`yolo11n.pt` and `yolo11n-pose.pt` weights. Its installed package metadata says
`AGPL-3.0`. The source repository is private. No repository record or
accessible local credential record reviewed in this attempt established an
Ultralytics Enterprise License for Film Room. Ultralytics' current
[official licensing page](https://www.ultralytics.com/license) states that a
project using its code or models must either publish the entire project under
AGPL-3.0 or obtain an Enterprise License.

Choosing to publish the complete Film Room source under AGPL-3.0 would be a
material and effectively irreversible product-licensing decision. It is not
inferred from "do all." The approved Film Room-owned engine cutover also does
not exist yet.

## Decision

1. Record the exact August 10 signed macOS candidate in
   `docs/provenance/receipts/macos-signed-notarized-2026-08-10.json`.
2. Refresh the private-beta page with the current Review composition and
   current product copy.
3. Use only disposable synthetic media in public page imagery. Do not publish
   the imported `Club One` footage, its paths, frames, or thumbnails.
4. Show the current signed candidate as locally verified and not yet
   downloadable. Keep its exact source, byte count, checksum, signature,
   notarization, and publication state visible.
5. Preserve the two July 29 hash-bound downloads and their warnings. Do not
   overwrite, relabel, or remove their immutable public objects.
6. Deploy the page refresh independently from artifact publication. The page
   may be current even while its published-download set remains unchanged.
7. Do not upload or link the August 10 DMG until one of these exact paths is
   recorded and reviewed:
   - verified Ultralytics Enterprise authority covering Film Room and the
     packaged code and weights;
   - an explicit operator decision to publish the complete corresponding Film
     Room source and required materials under AGPL-3.0, followed by a concrete
     compliance checklist; or
   - the approved Film Room-owned engine cutover with the incumbent code and
     weights absent from the package.
8. After that gate closes, publish under a new version-and-hash-bound R2 key,
   prove absence before upload, refuse overwrite, perform authenticated and
   public full-byte readback, update the page, and append a publication
   receipt.

## Meaning of completion

This slice may prove that the public product explanation and synthetic Review
image match the current app, and that one exact current macOS candidate is
signed and locally verified. It does not make that candidate publicly
downloadable or settle the license choice.

## Recovery

If the refreshed page overstates the available download, roll back the Pages
deployment while preserving both the candidate receipt and the prior immutable
objects. If a license path is selected later, append new authority and
publication evidence; do not rewrite this hold as though it never existed.
