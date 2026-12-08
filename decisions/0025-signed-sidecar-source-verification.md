# Decision 0025 — Signed-sidecar corresponding-source verification

Status: accepted after the first exact notarized candidate

## Context

The unsigned release gate proved the owned FFmpeg/ffprobe hashes against the
pinned source/build receipt before signing. Developer ID signing then replaced
the linker/ad-hoc signature bytes in 202 nested Mach-O files, including both
sidecars. The post-sign bundle verifier incorrectly required the installed
signed bytes to retain their unsigned SHA-256 values and failed even though the
app, sidecars, notarization, staple, and Gatekeeper checks passed.

Removing signatures from disposable copies cannot reconstruct the original
linker signature layout and therefore is not a valid byte-normalization oracle.

## Decision

1. The unsigned source/build gate remains exact and mandatory before signing.
   A source-tree, audit, or unsigned bundle sidecar whose hash differs continues
   to fail closed.
2. Post-sign bundle verification must opt into Developer-ID mode explicitly.
3. That mode is available only inside a built `.app`. A changed sidecar passes
   only when:
   - strict deep verification of the outer app passes;
   - strict verification of the sidecar passes;
   - the outer authority is a Developer ID Application identity;
   - both sidecars have the same non-empty Team ID and authority as the app;
   - hardened runtime is enabled; and
   - architecture, system-only linkage, FFmpeg version, required filters, x264
     encoder, source manifest, recipe, archives, and licenses still pass.
4. The final signed-artifact receipt records both signed sidecar hashes and the
   notarization/Gatekeeper identity. It never relabels signed hashes as the
   unsigned build receipt.

## Evidence boundary

This is technical corresponding-source and release-integrity evidence, not
legal advice or a patent/territory determination.

## Rollback

Revert this decision and the explicit signed-bundle verifier mode. The notarized
artifact, Apple requests, and pre-sign unsigned receipt remain immutable
external evidence.
