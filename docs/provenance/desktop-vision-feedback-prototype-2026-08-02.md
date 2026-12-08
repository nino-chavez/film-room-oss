# Desktop incremental Vision feedback prototype evidence

Status: mechanically verified working design candidate, 2026-08-02. Operator
review is pending. This record is not a design approval, production
implementation authorization, human-label receipt, calibration result,
package-write result, transfer authorization, or model-readiness claim.

## What this candidate tests

Decision
[0057](../../decisions/0057-incremental-local-vision-feedback.md) asks whether
Film Room can collect useful corrections during ordinary Inspect work without
turning annotation into a fifth workflow or mixing editorial judgment with
training labels.

Three structures were compared before the candidate was built:

1. always-visible correction controls were fast but crowded Clip Work and made
   a casual gesture resemble a canonical label;
2. a separate improvement inbox supported concentrated annotation but removed
   the frame from Review context and duplicated the internal Vision Lab; and
3. one restrained Inspect entry with a focused correction sheet preserved the
   frame context while keeping the everyday review loop quiet.

The third structure is the candidate. **Order wasn’t useful** records feedback
about suggested order only. **Correct what Film Room saw** opens an exact-frame
sheet for person, volleyball, and pose changes. Review decision, rationale,
trim, and color remain separate.

Saved corrections appear in a local queue. Package review names what would be
included and excluded before the operator acts. The package action says where
the proposed local folder would appear and states that it performs no upload.

## Reader contract

- Reader: a solo Film Room operator already inspecting a clip.
- Job: report an order problem, correct one exact frame, and decide whether to
  prepare a local correction package.
- Assumed knowledge: Review, Inspect, person, volleyball, pose, and local
  files.
- Locked meanings: Review choices are editorial; frame corrections are not
  training-ready; source footage does not change; package creation is explicit;
  nothing uploads automatically.

Every displayed name, frame, observation, record, and hash is generated. The
prototype reads no private footage and does not access `data/vision-*`.

## Exact candidate

These SHA-256 fingerprints identify the mechanically and visually inspected
prototype:

| File | SHA-256 |
| --- | --- |
| `prototype/desktop-vision-feedback/index.html` | `ba304cd5bc5efea69660529ec3eb6bd593e129b84389bc4fd66a14e0b5ad2e65` |
| `prototype/desktop-vision-feedback/styles.css` | `39e025d334b9a71ff2057e26d5c1ed316b3a6afc067a84a5da651d92f1bd717c` |
| `prototype/desktop-vision-feedback/app.js` | `4f33af2731dca98b6d80a167d24d84e7344ad1e46976f2c1218555815977b900` |
| `prototype/desktop-vision-feedback/README.md` | `789691276c5fd1ae80513ada1da4cc3d6afd1c4e6185526a2a0d42d5f13e3f7c` |
| `prototype/desktop-vision-feedback/playwright.config.mjs` | `018288ce3ed65d8917d0b227b08c1472cfb77d1294419aa44e1771b82dc40fe4` |
| `prototype/desktop-vision-feedback/prototype.spec.mjs` | `eea8db04ba0a1b0f5b4dd9b58a12ee1086c3129a823fafd3ee5e7f1d0a53179d` |

## Mechanical evidence

The following checks passed on 2026-08-02:

| Check | Result | What it supports |
| --- | --- | --- |
| `node --check prototype/desktop-vision-feedback/app.js` | passed | JavaScript parse integrity |
| `npx playwright test --config prototype/desktop-vision-feedback/playwright.config.mjs` | 9 passed | Primary Inspect hierarchy, editorial/correction separation, exact-frame correction, local save consequence, failed-save retry with the draft preserved, package inclusions and exclusions, empty queue, and responsive reachability |
| `git diff --check` | passed | Patch whitespace integrity before the final repository verification run |

The responsive checks cover 1440×900, 800×600, and a 720×450 effective
viewport for 200 percent zoom. Each reported no page-level horizontal overflow.
The correction dialog header, first correction choice, and save action remained
in the viewport.

The failed-save state keeps every selected correction, adds no queue record,
states that nothing changed, and recovers through **Try again**. Package
creation sets the ready count to zero but states that the saved local history
remains unchanged. These are in-memory interaction checks, not filesystem or
atomic-write evidence.

## Live visual and copy encounter

The candidate was inspected in a live local browser at 960×900. An isolated
browser then inspected the correction sheet at 1440×900 and 720×450.

The wide composition preserved three readable regions: bounded Nearby clips,
the generated frame as the largest object, and Clip Work. The feedback entry
sat directly after the suggested-order explanation. Its amber treatment made
the action findable without competing with the frame or Review decision.

The first compact composition placed every correction choice below a large
frame with no useful cue. That negative encounter changed the dialog to keep
the frame, all three choices, and the save consequence visible together at
720×450. A second defect allowed the scrolled page position to clip the dialog
header; the final candidate fixes the dialog to the viewport. The repeated
encounter showed the title, all three choices, and footer together with no
horizontal overflow.

The copy encounter also removed the unexplained reader-facing phrases “Vision
label,” “Vision reviewer,” “schema,” and “observer.” The final interface says
“training label,” “separate local review,” “record format,” and “analysis
version.” Technical names remain only where exact record identity requires
them.

This was an agent-observed encounter using generated content. It does not
establish operator comprehension, preference, native feel, accessibility, or
production conformance.

## Boundaries that remain closed

The prototype does not:

- write an order-feedback or correction record;
- copy a still or create a local package;
- upload, synchronize, or send anything;
- collect consent, source rights, or a remote recipient;
- import a correction into the Vision Lab;
- complete an independent human attempt, verification, or adjudication;
- alter the current 30-frame calibration workspace;
- weaken the campaign or training exporter;
- evaluate validation or locked-test material; or
- train, select, convert, package, or cut over an owned model.

## Operator decisions before implementation

Operator review must decide:

1. whether the feedback entry is appropriately visible or too prominent for
   everyday Inspect work;
2. whether order feedback belongs beside frame correction or should remain a
   separate later feature;
3. whether the focused sheet should support direct drawing and dragging rather
   than the prototype’s bounded person, volleyball, and pose actions;
4. whether the local queue belongs in Clip Work or behind a lower-frequency
   data and recovery surface;
5. whether the package contents and exclusions are understandable before the
   action;
6. how often the product may offer a representative sampled frame check in
   addition to operator-noticed errors;
7. which local actor identity and independent-review controls production must
   require; and
8. whether this direction should proceed to a production data contract.

No production implementation should start until the exact candidate receives
an explicit operator disposition. Any remote submission remains a separate
data-authority decision even if this local interaction is approved.
