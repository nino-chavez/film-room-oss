# Decision 0021 — Exact-package readiness closure

Status: accepted for the isolated package-readiness candidate

## Context

The visual and interaction audit had closed its known P0/P1 product repairs, but
three machine-verifiable acceptance boundaries still depended on earlier staged
or predecessor evidence:

- queued, running, interrupted, resumed, complete, and recovery job states had
  been exercised through the exact release transformation, not through the
  unsigned app's bundled Python runtime and resource tree;
- backup and restore had passed natively on the immediate predecessor, not on
  the byte-exact current product candidate; and
- a copied package with a missing runtime entry opened the recovery window, but
  its diagnostic said only `unknown path` (VS-028).

These are package and supportability questions. They do not require real footage
or permission to reinterpret a human encounter.

## Decision

1. Resolve required release resources from the bundle's resource directory and
   validate the Python executable, pipeline directory, FFmpeg, FFprobe, and
   operator terminology before starting the child service. If the framework
   resource resolver fails, derive the expected `Contents/Resources` directory
   from the running packaged executable rather than collapsing to `unknown path`.
2. Every missing-resource error names the component and its expected resolved
   package path. The operator-facing recovery window, scoped diagnostic
   location, preserved data promise, and ordered reopen/reinstall recovery stay
   unchanged.
3. Re-run the supervised dynamic-state browser matrix with the exact unsigned
   app's bundled Python, pipeline, schema, and FFmpeg path. Synthetic job
   implementations remain test-only; they verify UI timing and supervision
   without claiming real analysis throughput.
4. Exercise backup, invalid-archive refusal, deliberate decision mutation,
   restore, rollback creation, external-source preservation, existing-output
   preservation, and listener teardown through the exact package resources.
5. Fault a copy-on-write audit copy of each required runtime/pipeline/FFmpeg
   resource. Never damage the candidate app, an operator profile, or source
   footage.

## Evidence boundary

The package-process matrix can close machine-verifiable package repetition and
VS-028. It is not a native-window visual, VoiceOver, real-footage, founder,
cold-operator, signed/notarized distribution, performance, or comprehension
receipt. Existing human and credentialed gates remain open.

## Rollback

Revert the product commit containing this decision and the resource-resolution
repair. Generated package evidence is a later, separable evidence commit. App
data and external folders are outside the branch rollback boundary.
