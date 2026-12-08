# Desktop Deliver production implementation evidence

Status: mechanically verified production candidate, 2026-07-27. The
fingerprinted prototype design is operator-approved. The production encounter
has not yet been approved by the operator. This evidence does not certify a
packaged Tauri encounter, human accessibility, representative output quality,
distribution, or release readiness.

## Authority and scope

This candidate implements the prototype approved in Decision
[0045](../../decisions/0045-desktop-deliver-manifest-workspace.md) against the
[Desktop Deliver implementation contract](../content/desktop-deliver-implementation-contract.md).

The bounded change covers the five-output Deliver workspace, exact
event-scoped manifests, per-output exclusions, output-specific settings,
durable local jobs, immutable generation inputs, interruption and retry,
recorded local artifacts, report and caption truth boundaries, keyboard
operation, and responsive behavior. Ingest, Review, Hosted Review, Public
Entry, Library, Handoff, analysis methodology, publishing, storage lifecycle,
packaging, and distribution are not redesigned.

## Exact implementation candidate

The checkout was dirty before implementation, so a commit cannot identify the
candidate. These SHA-256 fingerprints identify the production source and
primary checks opened for inspection:

| File | SHA-256 |
| --- | --- |
| `pipeline/app.html` | `f8865e59c2bdbf2e99e72b06986f6ad74bcdccd4eb9162d19a687d0803155e8c` |
| `pipeline/deliver-v2.css` | `369e44ff2f7de12c5f8fa249797fec83b9e7d4199fafac128bc6f4d589982f7f` |
| `pipeline/deliver-v2.js` | `5044f097809629dc5951b8c868f4413e95c0084a90c8f5080d68536711d634ba` |
| `pipeline/schema.sql` | `7d0f12d436081964f54602cf5e5dea0d8878c677d1de933dfb9b4ef2565a19c7` |
| `pipeline/filmroom.py` | `c1b0d1089b2291909d203e091b6633b3d0535c255827d3266fadf75c841af323` |
| `pipeline/jobs.py` | `3f79eb098c30ed9accdf7dd2d8c6debe63687c4217d196bb019280a92d222f2f` |
| `pipeline/deliver_album.py` | `6de2f2854f2f8a9acd3ab34bb0ad4478f066a769950e5d9b63fc7a270669646e` |
| `pipeline/report.py` | `2895278037e03ebd1f68a7ea6962750ba8afeaeaf6ddceb8cdbfc29d16b5ab6d` |
| `pipeline/serve.py` | `d5368e794db96d90d844243f19549dbc3f0d7686cba11824671e6f4feb59e2fa` |
| `apps/shell/release-profile.yml` | `8649a4205bddbb9343b8c0a03989c8e5ac3eebada422fd312567585e2cd402f2` |
| `tests/test_desktop_deliver_contract.py` | `6194df7390cfadaadf077554c4119ac8240750e08cc2ebf9a0df49119373e763` |
| `tests/test_release_profile.py` | `73e241c2152c61795fe22a398370bfac3e2da99fe45728c1e6b85b110ca5def9` |
| `tests/test_ia_implementation.py` | `d74471d2cf59c92e47b1ec794e8c32e6ae69cd1ad1cb0a90bc07c9f4a5e49e22` |
| `tests/test_visual_system.py` | `92cc4c4bd8567adb9552b2c5059838932c9372a9f3e4255d8236df2294b9c9c8` |
| `tests/smoke.spec.mjs` | `bd2f134079d3d5a812755013a05b0d3e0751bea2015d4e15f0aa5fd074fc944a` |

The exact Tauri release profile transformed and staged this source. The staged
`deliver-v2.css`, `deliver-v2.js`, `schema.sql`, `filmroom.py`,
`deliver_album.py`, and `report.py` hashes match the source hashes above.
Release-only transforms produced these additional fingerprints:

| Staged file | SHA-256 |
| --- | --- |
| `app.html` | `2fef95f6f023a9de79d013a9a3a260bb6e755ba35bf5adb3d8d969492b979760` |
| `jobs.py` | `c90545ec474051d883690ae030f8832ebc19a25d515d16bd3f8ec39f6f74f8bc` |
| `serve.py` | `45006ae88c16c20bd2d852da2a3febd3ec22274ed66181144b48a4cea42afb9c` |

## Evidence obtained

The following checks passed on 2026-07-27:

| Check | Result | What it supports |
| --- | --- | --- |
| `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=pipeline python3 -m pytest -q tests` | 38 passed | Repository contract, migration, backend, IA, visual, runtime, and Deliver behavior |
| `npx playwright test tests/smoke.spec.mjs` | 13 passed | Production navigation and shared-event integration, including the Deliver route |
| `PYTHONDONTWRITEBYTECODE=1 python3 tests/test_release_profile.py` | release profile passed with 40 files and 6 core jobs; runtime passed | Exact Tauri stage contains and serves the new Deliver assets and admits only declared jobs |
| `python3 -m pytest -q tests/test_desktop_deliver_contract.py` | 6 passed | Durable exclusions, immutable job manifests, report snapshots, duplicate activation protection, artifact provenance, and responsive containment |
| JavaScript parse, Python compile, and `git diff --check` | passed | Basic source integrity |

A broader unscoped `pytest -q` invocation also collected tests from bundled
`site-packages` and stopped on third-party collection errors. That discovery
scope is not a product test result. The repository-owned `tests` suite above
is the bounded green result.

## Output integrity implemented

The production substrate now enforces these boundaries rather than relying on
the page alone:

- per-event, per-output clip exclusions persist in schema version 4 and are
  exported with the portable event record;
- activating a generation job snapshots the exact ordered clip membership,
  Review revision, source or proxy reference, trim, adjustment revision,
  output settings, reel windows, and renderer provenance;
- renderers consume that immutable snapshot instead of re-querying mutable
  Review state while a job is running;
- another active job of the same output type and event is rejected
  transactionally;
- reel and report outputs are event-scoped, and report facts are snapshotted;
- completed artifacts become visible only when the recorded job, expected
  files, and matching immutable sidecar all agree;
- album members must exist before the album is represented as usable; and
- Reveal is restricted to the recorded, verified artifact inside the local
  data directory.

These controls protect provenance and local ownership. They do not certify the
editorial or visual quality of any generated media.

## Exact staged browser encounter

The release profile was staged at `apps/shell/build/pipeline-release` and
served at `http://127.0.0.1:8768/?start=deliver` from a disposable application
root and database copy. Real `jpo` thumbnails and read-only proxy references
were used for visual and playback inspection. The original database, Review
decisions, media, exclusions, jobs, and operator configuration were not
changed.

Agent inspection of that exact stage confirmed:

- the 1440×900 encounter retained the three-column output, manifest, and
  utility composition; 116 real manifest clips scrolled inside the bounded
  manifest while the current utility and primary action remained present;
- the 800×600 encounter converted the output list to a horizontal rail,
  bounded the manifest, kept utility and generation reachable by vertical
  scrolling, and introduced no page-level horizontal overflow;
- a 736×460 effective viewport challenged the 200 percent zoom composition
  with the same bounded compact behavior and no page-level horizontal
  overflow;
- `?` opened the complete keyboard reference and `Escape` closed it;
- output-rail arrows, spatial manifest arrows, and `Space` playback operated
  on the current selection;
- the event report exposed recorded progress and its private-frame warning;
- Caption drafts exposed one selected editable draft rather than twelve
  permanent editors;
- Generated files truthfully showed no artifacts and disabled Reveal;
- an isolated incomplete-Review fixture named the reviewed and Undecided
  counts and allowed intentional generation of only the exact reviewed
  manifest;
- isolated queued, cancelled, and failed jobs preserved work, blocked
  duplicates where necessary, and exposed cancel, retry, Activity, and
  diagnostic actions at the point of work; and
- the inspected console contained no warnings or errors.

Synthetic state mutations used only the disposable database. The candidate
was returned to event `jpo`, **Reviewed clips**, with its 116-item manifest.
This encounter is mechanical agent evidence, not operator approval or a
human-comprehension receipt.

## Implementation findings corrected

Exact staging and the real 116-clip event exposed and corrected these defects
before this record:

- the inherited `#chain` flex and maximum-width rules overrode the approved
  desktop Deliver grid;
- a compact 116-clip manifest expanded the utility and primary action more
  than 10,000 pixels below the initial viewport;
- the wide manifest grid could auto-grow the overall composition to a similar
  height instead of scrolling internally;
- new external JavaScript included a hardcoded product name, violating the
  existing rename contract; and
- artifact status could accept a completed job without requiring its immutable
  sidecar to match.

These are agent-observed implementation findings. Their regression checks do
not substitute for operator judgment.

## Evidence boundary and remaining gates

The candidate is mechanically implemented, but these gates remain open:

1. operator inspection and approval of this exact production Deliver
   encounter;
2. an actual packaged Tauri-window visual and native-feel encounter;
3. VoiceOver and any other human accessibility encounter required by the
   release plan;
4. representative real output generation and human inspection of media,
   report, caption, sidecar, recovery, and artifact quality; and
5. signed distribution, cold install, and broader release evidence.

No operator production approval, packaged-shell receipt, representative
renderer outcome, accessibility receipt, signed package, or release-readiness
claim is made here.
