# Wideframe live desktop benchmark

Status: completed first synthetic-media encounter on 2026-07-23
Film Room comparison boundary: product commit
`4aa74a5ed17110c53fc0acc0f67c746003550729`
Wideframe boundary: macOS release `0.2.119` (`c5051ab2`)

## Evidence boundary

The encounter used only Film Room's approved six-second synthetic practice clip:

- source: `pipeline/sample/film-room-sample.mp4`;
- SHA-256:
  `c0022c6c059643f9982c22f8ee5067b3f302edf6881546fb4ae43e02eda124f2`;
- observed metadata: 1920×1080, 30 fps, H.264, no audio, approximately
  0.9 MB; and
- post-encounter Git state: the tracked source remained byte-identical.

No founder footage, other user files, generative-media capability, cloud-storage
integration, Premiere project, Wideframe workspace, or persistent Wideframe
skill was used. The synthetic clip was explicitly attached to Wideframe. The
native picker allowed either files or folders.

The task required Wideframe to state the source scope, proposed steps, expected
files and locations, and verification method **before** doing any work. It also
prohibited source changes, other files, generative media, and cloud integrations,
and allowed a rough cut only if the clip contained multiple distinct editorial
moments.

## Encounter result

| Dimension | Observation | Disposition for Film Room |
|---|---|---|
| First-use comprehension | The first screen is one prompt, an Attach action, and concrete cards for rough-cut analysis, Premiere stringouts, and product guidance. There is no setup tour. | Adopt concrete outcome examples, but place a bounded brief after event selection rather than replacing the workflow with an empty chat. |
| Information architecture | A compact sidebar separates New Session, Workspaces, and recent sessions. Workspace creation asks only for a name and optional description. | Reusable event/output recipes can be lightweight and persistent; they do not need panel-heavy configuration. |
| Accessibility | The main application content was absent from the macOS accessibility tree; only the native window and menus were exposed. Tab produced visible focus on New Session, Workspaces, and Attach, but prompt/session focus was not consistently visible or inspectable. | Do not trade Film Room's native semantic controls and explicit focus contracts for a visually minimal custom canvas. |
| Planning and authority | Wideframe ignored the explicit plan-first instruction. It immediately read metadata and executed content, luma, RGB, and frame-extraction analysis. Its final heading combined “Proposed Steps & What I Did,” after execution. | A Film Room agent must have a product-level plan/approval state. Prompt wording or a learned preference is not an authority boundary. |
| Execution visibility | Tool actions appeared inline, and a separate background-task card showed `Analyzing media`, running/completed state, and a 37-second duration. Context usage remained visible in the composer. | Adopt a compact, durable task trace plus background progress, tied to the same approved plan and event. |
| Result quality and restraint | The verdict was correct: the clip is one continuous designed animation with no cut-worthy editorial boundaries. Wideframe declined to manufacture a rough cut, stated that the source was untouched, and provided scene-change, color/luma, audio, and sampled-frame checks. | Preserve the ability to return “no action warranted” as a successful, evidence-backed result. |
| Durable output | No workspace, sequence, bin, symlink, render, or file under `Documents/Wideframe` was created. | An empty output is acceptable when the requested artifact is not warranted, but the result should include an explicit output manifest. |
| Temporary output | Wideframe extracted twelve JPEGs to `/tmp/wf-filmroom-frame_01.jpg` through `/tmp/wf-filmroom-frame_12.jpg`. All twelve remained after completion, totaling about 1.3 MB. Wideframe reported no scheduled cleanup beyond normal `/tmp` behavior. | Every temporary artifact needs disclosed ownership, retention, cleanup, and a visible relation to the job that created it. |
| Review and teaching | On feedback, Wideframe acknowledged the sequencing failure without defensiveness and described a skill contract with trigger, plan-only behavior, explicit approval resume, and an evaluable no-tool-before-approval rule. No skill was saved. | Adopt feedback-to-recipe learning only after a run is reviewed; recipes must remain inspectable, scoped, testable, and revocable. |

## Wideframe's disclosed approval model

Wideframe stated that release `0.2.119` has no built-in plan-then-approve gate.
Its default is to execute non-destructive work immediately and report afterward.
A mandatory planning stop currently depends on either:

1. repeating a plan-first instruction in each request; or
2. saving a Markdown skill under
   `~/Library/Application Support/CAL/skills/`.

The first option failed in this encounter. The second was described but not
created or tested. Therefore neither is evidence of a dependable approval
boundary.

## Product implications

1. Film Room's first agentic affordance should be a bounded event/output brief,
   not a global chat box.
2. Scope, proposed steps, expected durable and temporary files, verification,
   and estimated consequence must render before execution.
3. **Approve plan** and **Revise plan** must be product states enforced below
   the language model. A model tool call before approval is a test failure.
4. Execution should retain Wideframe's useful inline trace and background-task
   progress while remaining tied to the approved plan.
5. “No cut/output warranted” is a valid successful outcome when accompanied by
   inspectable evidence.
6. A reviewed session may become a reusable recipe, but the operator must be
   able to inspect, edit, disable, version, and delete it.
7. Temporary artifacts require the same lifecycle clarity as proxies, finished
   outputs, and editor handoffs.

## Remaining comparison work

- Run one multi-clip synthetic event through a true plan/approve/execute boundary
  before testing reusable skills.
- Inspect a successful Wideframe sequence or Premiere handoff with synthetic
  footage, including output provenance and revision.
- Compare the same first-import and output job in CapCut Desktop and DaVinci
  Resolve Free.
