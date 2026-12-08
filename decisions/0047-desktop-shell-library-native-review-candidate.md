# Decision 0047 — approve Desktop shell and Library for a native review candidate

Status: accepted by the operator on 2026-07-28. This closes the bounded
Desktop shell and Desktop Library prototype gates and authorizes their
integration into a real Tauri review candidate. It does not approve that
production encounter, adopt the candidate for release, approve the unseen
Activity, Settings, or Help interiors, or claim accessibility, native feel,
distribution, or release readiness.

## Context

After the workflow screens were designed independently, the operator asked
for one cross-screen decision about color, typography, global navigation,
scope, utilities, Activity, and compact layout. The shell-only prototype
tested those questions with neutral interior placeholders so that it could
not silently redesign approved screens.

The operator then opened that shell candidate in a browser and reasonably
mistook the Ingest placeholder for a non-working folder chooser. That finding
does not invalidate the shell hierarchy, but it proves that a shell fixture
cannot serve as the next operator encounter. The next review must use the real
Ingest, Review, Deliver, Handoff, Library, Activity, Settings, and Help
surfaces inside the native app.

The operator subsequently inspected the populated Desktop Library candidate,
asked for the remaining plan, and stated:

> “approved. build out the desktop app so we can revew the real thing next.”

## Exact approved design references

Shell approval applies to the candidate served at:

```text
/prototype/desktop-shell/
```

| File | SHA-256 |
| --- | --- |
| `prototype/desktop-shell/index.html` | `d4e80ceb8f826204a1cccd57efb04049948655316f35a429a3ff7f39709011f3` |
| `prototype/desktop-shell/styles.css` | `6c1768f0c5f829dde0278ab23e4b5139258b85ad2220d9f797634e88bc8309aa` |
| `prototype/desktop-shell/app.js` | `f6190a42dfa4c319803ed9bff1d4a240e21d9b3024e17f6eb79154b9b7555063` |
| `prototype/desktop-shell/BRIEF.md` | `baa499e6b6e88c33321df8dab4241f51769f5f73b3f9cd4f60fa5b3ceec7f7f6` |
| `prototype/desktop-shell/README.md` | `aa5b8f0d3753ff0f0b0c95182d3104534fa928bee4c43e756b5512eb4b085043` |
| `prototype/desktop-shell/playwright.config.mjs` | `3d397912371f43f369534426bfde41c16d4d9b7edb0462eb684e84f2dbfb5c90` |
| `prototype/desktop-shell/prototype.spec.mjs` | `d6e72b6a813c3c2ce78b5ecab5a7d1e3bd8b0757a3e91302cd55b2a12cd009bf` |

Library approval applies to the populated candidate served at:

```text
/prototype/desktop-library/?state=ready
```

| File | SHA-256 |
| --- | --- |
| `prototype/desktop-library/index.html` | `650486a5baa63d16d881078bad9db4f66ef6b8a5047dddecaf080c99b605fea5` |
| `prototype/desktop-library/styles.css` | `d9ea8e61266626b8a9afc6f179125c227fe4fb235a970b06fdeb3e65263032f6` |
| `prototype/desktop-library/app.js` | `0e942acdf8c7b3e7c32abe0e567c4fde61554800c0f78b4d383148ba37114661` |
| `prototype/desktop-library/BRIEF.md` | `552bde9a1f01a89843020bdd405bb666cb31baaf4373f3d9b3bf22d9f31aef30` |
| `prototype/desktop-library/README.md` | `4e82773fab1ef118f773aec12e210d92e7ad7ba73065a72274636831287713c2` |
| `prototype/desktop-library/playwright.config.mjs` | `be54185623c01f5d4c95f2afddb35bdb106eed8a4878227448ee5e160160a981` |
| `prototype/desktop-library/prototype.spec.mjs` | `8e5eb8f1546399fd431fd0455f1aee533e729cd444a99e3ea30ebef8d62e3be9` |

## Decision

1. The native candidate uses four ordered workflow destinations: Ingest,
   Review, Deliver, and Handoff.
2. Library is a separate **All events** reference workspace, not a fifth
   workflow step or a smaller Review grid.
3. Review, Deliver, and Handoff share one persistent working event. Ingest,
   Library, Activity, Settings, and Help state their exceptional scope.
4. Keys, Settings, Help, and Activity remain labelled and keyboard-reachable
   without competing with the current task.
5. The visual system uses graphite neutrals, one restrained amber
   interaction/focus accent, native system typography, and mono only for
   keys, time, paths, identifiers, and logs.
6. Operational positive, attention, and danger colors appear only with
   explicit state text. They do not become decorative shell colors or
   editorial decision substitutes.
7. Library implements search or scope, bounded facets, readable aspect-aware
   results, read-only selection and preview, operator-saved searches, missing
   media recovery, and an explicit **Open in Review** boundary.
8. Selecting or playing a Library result does not change the working event or
   Review state. **Open in Review** names the consequence, sets the result's
   event as the working event, and focuses that clip in Review.
9. Activity remains an ambient disclosure outside the event workflow. Its
   current durable jobs API, cancellation, retry, logs, and recovery behavior
   remain authoritative until its interior receives a separate disposition.
10. Settings and Help retain their existing real behavior and contextual
    return. Their unreviewed prototype interiors are not adopted by this
    decision.

## Implementation boundary

This decision authorizes a native **review candidate**, not production
acceptance. The bounded implementation may:

- replace the shared production chrome, tokens, type roles, scope
  presentation, utility entry, Activity disclosure, and compact toolbar;
- implement the approved Library loop against the current local catalog and
  saved-selection substrate;
- preserve and compose the authorized real Ingest, Review, and Deliver
  implementations; and
- retain current production Handoff, Activity, Settings, and Help behavior
  behind the new shell for the operator encounter.

It must not:

- rewrite source, decision, adjustment, job, output, or configuration
  persistence;
- infer approval of the production Ingest or Deliver encounter;
- implement the approved Handoff redesign before its normative contract and
  separate authorization;
- adopt the unreviewed Activity, Settings, or Help prototype interiors; or
- claim native feel, accessibility, distribution, or release readiness from
  mechanical or agent-observed evidence.

The operator must inspect the exact packaged Tauri candidate before production
adoption. Any findings from that encounter supersede synthetic confidence.

## Rollback

Restore the prior shell renderer and Library composition without deleting or
rewriting sources, working-event state, saved searches, Review decisions,
rationale, trims, corrections, confirmed facts, jobs, generated outputs,
settings, or handoff artifacts. A rollback must preserve the explicit
distinction between Library selection and **Open in Review**.
