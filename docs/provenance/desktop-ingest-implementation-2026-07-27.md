# Desktop Ingest production implementation evidence

Status: mechanically verified production candidate, 2026-07-27. The
fingerprinted prototype design is operator-approved. The production encounter
has not yet been approved by the operator. An initially supplied live URL was
reported broken and is explicitly invalidated below. This evidence does not
certify native feel, accessibility, distribution, or release readiness.

## Authority and scope

This candidate implements the prototype approved in Decision
[0044](../../decisions/0044-desktop-ingest-source-preparation.md) against the
[Desktop Ingest implementation contract](../content/desktop-ingest-implementation-contract.md).

The bounded change covers **Add footage**, local and removable sources,
source-batch-to-event assignment, verified copy, analyze in place, supervised
preparation and recovery, setup return, completion into Review, and the native
File-menu label. Review, Hosted Review, Public Entry, Library, Deliver,
Handoff, analysis methodology, packaging, and distribution are not redesigned.

## Exact implementation candidate

The checkout was dirty before implementation, so a commit cannot identify the
candidate. These SHA-256 fingerprints identify the current production source
and primary checks:

| File | SHA-256 |
| --- | --- |
| `pipeline/app.html` | `e9e956a92dd330269b34ddf961f8cb35a7ad703e41aff401d5b5473d580c1998` |
| `pipeline/ingest-v2.css` | `0703f58bdcc3124b8a3a829a6ab494ec72169c659f456341c865951b6f23540c` |
| `pipeline/copy_verify.py` | `ac1da402af08e6e708992406dd3af59568725224b6905ae01e93225210c29b94` |
| `pipeline/jobs.py` | `b776f0755f2e61d0e33e4af60392be90c06b9d14fb3c9012949f451c76363004` |
| `pipeline/serve.py` | `02d7b28f036188a25b4b8a9c17122c690da6a8f3c080db44be91bfd76145b1ee` |
| `pipeline/setup.html` | `aacdeb2d0f635fd20b9aa4b66dc3c0136754dc0fed3126406446103b50173830` |
| `pipeline/help.html` | `c567e364fdae30a2ed7c1d7f6376e194d7b602b26f6f01d74590e12c456ac979` |
| `apps/shell/release-profile.yml` | `746864f2b6a52e0c7189bc1c1fbf7451d33a1e224ecd5983eea445b6dc410035` |
| `apps/shell/src-tauri/src/main.rs` | `3832520f279e3dcaf82f1ec7c87cf2b4b8a72f29cd6ae7c60ff66c33d30c975f` |
| `tests/test_desktop_ingest_contract.py` | `7db0d67d35540e65f50be01f4a77f0355429a382750bd5e7b233d039edf1b188` |
| `tests/capture_desktop_ingest_production.cjs` | `ab41b80c446a9d0d907bb2036c0b713b5fd821df46ff614361c61e2475072ba4` |
| `tests/capture_native_ingest_entry.cjs` | `c3645c967e241f858503d4422c4da52f677f542432fa983e90d81b1af11a3eb0` |
| `tests/run_native_ingest_entry.py` | `a14d98e1c70f8c72913a472dd0185fab8bc2cb30f537cf1ae29b86ee401b112f` |
| `tests/smoke.spec.mjs` | `66a6b3ffc01ba8a68a9aed993a7165f819df6817ed07064383e3cfe47ae8dffe` |

## Evidence obtained

The following checks passed on 2026-07-27:

| Check | Result | What it supports |
| --- | --- | --- |
| `python3 tests/test_desktop_ingest_contract.py` | passed | Source immutability, SHA-256 verified copy, atomic temp handling, resumable skip, exact destination reuse, optional originals setup, copy job arguments, named verification failure, and source/markup contracts |
| `python3 tests/run_native_ingest_entry.py` | release profile passed with 38 files and 6 core jobs; native Ingest and staged responsive encounters passed | Default route, native picker success/failure, generic local folder, removable-source choices, existing event, setup required, running copy facts, interruption, completion, Review handoff, 1440×900, 800×600, and 720×450 without horizontal overflow |
| `python3 tests/test_release_profile.py` | release profile and runtime passed | Exact Tauri release stage includes and serves `ingest-v2.css`, includes `copy_verify.py`, and admits only the six declared core job types |
| `npx playwright test tests/smoke.spec.mjs --workers=1 --grep "ingest page"` | 1 passed | Focused production Ingest navigation, source/event task structure, trust boundary, and valid configured/unconfigured primary action |
| `python3 tests/test_operator_config_onboarding.py` | passed | Legacy config remains analysis-ready, optional originals readiness is distinct, and entered work is preserved through setup |
| `python3 tests/test_analysis_guidance.py` | passed | Attention guidance remains separate from editorial decision authority |
| `python3 tests/test_dynamic_job_states.py` | passed | Supervised job, interruption, cancellation, retry, and persistent history contracts |
| `python3 tests/test_runtime_paths.py` | passed | Packaged paths, source-general native menu, date control, rename safety, and CSP token behavior |
| `python3 tests/test_first_run.py` | release profile and first-run activation passed | Cold setup and sample routing remain intact |
| JavaScript parse, Python compile, `git diff --check` | passed | Basic source integrity |

The staged browser encounter uses disposable synthetic paths and jobs. It is
mechanical agent evidence, not an operator outcome or human-comprehension
receipt.

## Invalidated live handoff and corrected encounter

The first live handoff at `127.0.0.1:8765` was not a valid production
encounter. The operator reported a visibly unstyled page with a literal
`{{APP_NAME}}` token and an activity state stuck on **connecting**. Inspection
confirmed that port 8765 was owned by the source-mode launch agent
`com.nino.film-room`, whose Python process had started on 2026-07-24. That old
process read the current `app.html` from disk while retaining its older
in-memory routes, template behavior, and APIs. It therefore combined current
markup with an incompatible server. The earlier claim that this URL was an
exact production candidate is withdrawn.

The obsolete source-mode process was restarted against the current source,
restoring the normal 8765 development service. A separate isolated release
stage was then generated with `apps/shell/scripts/stage-release.py` and served
from `apps/shell/build/pipeline-release` on port 8766 with:

- `FILMROOM_PROFILE=release`;
- a disposable database and operator configuration;
- temporary archive, finished-work, and verified-originals folders; and
- the bundled practice clip as the only media.

Direct HTTP checks returned 200 for the page, `ingest-v2.css`, and the local
API. A fresh controlled-browser encounter showed **Add footage** with
preparation setup **Ready**, the product token resolved, the stylesheet
applied, no horizontal overflow at the available narrow viewport, and no
console warnings or errors. This corrected encounter is still agent-observed
mechanical evidence. The operator has not yet approved it.

## Implementation findings corrected

The checks exposed and corrected these defects before this record:

- an unconfigured removable source initially kept the copy label instead of
  making **Fix setup and return** primary;
- a completed job could fail to preserve a newly created event into Review
  because it was not yet in the page's preloaded event list;
- a local source draft retained the hidden card-copy radio value instead of
  its effective in-place behavior;
- the first copy implementation did not expose destination, verified count,
  remaining space, or safe-removal consequence in the active state;
- generic terminal failure text could overwrite the file-specific verification
  failure; and
- the first source-general copy added hardcoded product-name residue that
  failed rename/CSP regression.

These are agent-observed implementation findings. Their automated checks do
not substitute for operator judgment.

## Packaged native chooser follow-up — 2026-07-28

After the operator reported an Ingest bug from a separate design-review
session, the exact packaged `Film Room.app` candidate was launched against a
guarded disposable `FILMROOM_NATIVE_TEST_ROOT`. No existing operator database,
configuration, source, decision, job, or output was referenced.

The live macOS encounter confirmed that:

- the prominent **Choose footage folder** control opened the native directory
  panel;
- choosing a disposable ordinary local folder returned its canonical path to
  Ingest;
- Ingest inferred the editable event name `source-folder`;
- the source was described as **Local footage folder**;
- **Analyze footage** became enabled with the in-place consequence;
- `Command-O` reopened the same native directory panel; and
- cancelling that second panel preserved the selected source and enabled
  action without showing a false error.

The packaged executable used for the encounter had SHA-256
`57274abac0fa2ab2e307dca5c78029b714e59217b8352cf15c454cac21b1ce1b`.
The source-level Ingest contract, deterministic staged native-picker and
responsive encounter, and four Rust shell tests also passed on 2026-07-28.

The non-working folder control previously encountered at
`/prototype/desktop-shell/` remains an intentionally inert shell-interior
fixture, not the production Ingest implementation. Decision 0047 already
records that the fixture cannot serve as a production encounter. No native
Ingest defect was reproduced, so no production behavior was changed merely to
make the fixture behave like the app.

This follow-up is mechanical and agent-observed evidence. It is not the
operator's production disposition or a human native-feel or accessibility
receipt.

The subsequent operator encounter found spacing, alignment, and wrapping
defects around the otherwise working chooser. The corrected, rebuilt exact
candidate is recorded in the
[Desktop shell and Ingest layout revision](desktop-shell-ingest-layout-revision-2026-07-28.md).
That later record supersedes this file only for the current shell/Ingest visual
source fingerprints; the native chooser behavior and evidence boundary above
remain valid.

## Evidence boundary and remaining gates

The candidate is mechanically implemented, but these gates remain open:

1. operator inspection and approval of the exact production Ingest encounter;
2. the operator's packaged Tauri-window visual/native-feel encounter;
3. VoiceOver and any other human accessibility encounter required by the
   release plan;
4. a real removable-card transfer with representative footage and disk-space
   conditions; and
5. signed distribution, cold install, and broader release evidence.

No operator production approval, real-card outcome, accessibility receipt,
signed package, or release-readiness claim is made here.
