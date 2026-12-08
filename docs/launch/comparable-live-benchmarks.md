# Film Room live comparable-product benchmarks

Status: completed bounded first-task encounters on 2026-07-23
Film Room product boundary:
`4aa74a5ed17110c53fc0acc0f67c746003550729`
Evidence branch parent:
`97729e54839a14f17b8365d1356e2fe056d1a947`

## Evidence boundary

The encounters compared first-use comprehension, source entry, job structure,
interaction semantics, consequence disclosure, learning design, and the
relationship between automation and operator authority. They did not compare
feature volume or final media quality.

Film Room's tracked six-second synthetic practice clip was the only media used:

- source: `pipeline/sample/film-room-sample.mp4`;
- SHA-256:
  `c0022c6c059643f9982c22f8ee5067b3f302edf6881546fb4ae43e02eda124f2`;
- CapCut and DaVinci Resolve imported the clip locally;
- Descript and HeyGen received no file, prompt, generation request, or export;
  and
- Traktor received no media and no library, playback, or layout change.

No founder footage, existing comparison-app project, paid conversion,
generative output, public publish, cloud-storage connection, or export was used.

| Product | Encounter boundary |
|---|---|
| CapCut `8.9.1` | A new local auto-saved draft imported the synthetic clip. Project sync was not invoked and the timeline remained empty. |
| DaVinci Resolve `21.0.3` | A new local project named `Film Room synthetic benchmark` imported the clip, accepted an explicit 30 fps project-setting change, and created a six-second timeline with **Append**. |
| Descript `2.20.0` | A new empty cloud video project opened. No media was uploaded and Underlord was not prompted. |
| HeyGen web app | Existing signed-in Home, Video agent, and Scene by scene entry surfaces were inspected read-only. No setup recording, project, prompt, or generation was started. |
| Traktor Pro `3.11.1` | The existing workspace, Help guidance, and available layout names were inspected read-only. |

The disposable CapCut, DaVinci Resolve, and Descript projects remain in their
respective applications so deletion is not confused with evaluation evidence.

## Encounter findings

### CapCut: consumer activation

CapCut's Home surface makes **Create project** the dominant action and groups
secondary entry points below it. The editing workspace uses a familiar
media-bin, viewer, inspector, and timeline arrangement. Import is visually
prominent, the imported clip previews immediately, and the empty timeline says
to drag material there to begin.

The hierarchy is easy to scan, but most custom controls are effectively absent
from the macOS accessibility tree. Exposed values use internal localization or
automation identifiers such as `HomePageStartProjectName` and
`automationVideoImportBtn`. The imported thumbnail and timeline relationship
were not operable through exposed semantic controls.

**Film Room disposition:** adopt its dominant first action, short path, and
late output choices. Reject its effect-first toolbar pressure and inaccessible
custom-canvas implementation. Film Room's primary actions must be both visually
obvious and semantically named.

### DaVinci Resolve: professional job architecture

Resolve's Project Manager explicitly separates Local, Network, and Cloud before
work begins. Creating a project exposes the media-storage location and explains
what that location owns. Importing the 30 fps clip into a differently configured
project presents a focused choice: **Don't Change** or **Change**, with the exact
consequence stated.

The Cut workspace is dense but spatially stable. Its bottom-level job map keeps
Media, Cut, Edit, Fusion, Color, Fairlight, and Deliver visible. Import and
Append successfully produced a six-second timeline without leaving the current
job page. Unlike the other native custom-canvas apps in this tranche, Resolve
exposed a substantial semantic control tree, including page state, import
actions, edit operations, transport controls, and project identity.

Startup took materially longer than the other comparison apps and the empty Cut
workspace relies on dim instructional copy and icon-heavy actions. It becomes
comprehensible because job location and media state remain stable, not because
every control is beginner-friendly.

**Film Room disposition:** retain a small, persistent job map; state storage and
media consequences at the boundary where they matter; interrupt execution for
real format or destination conflicts; and keep semantic names even in a dense
workspace. Do not inherit Resolve's page count or expert icon density.

### Descript: accessible teaching with competing AI

Descript's project home exposes a skip link, project search, Home/Recents,
workspaces, media tools, account limits, tutorials, goal cards, and clear
Video-project versus Audio-project creation. Its first-use learning copy explains
the editing model in plain language and remains available without blocking work.

An empty video project offers a name, upload, AI speaker, media library, record,
Zoom import, and empty-script path. These are explicit and keyboard-readable.
The same screen also gives Underlord a persistent side panel with **Improve this
video**, prompt templates, model mode, context attachment, and chat history—even
before the project contains media.

**Film Room disposition:** adopt Descript's semantic completeness, contextual
learning, and multiple explicit source routes. Keep the assistant subordinate:
no agent panel should compete with source selection, setup recovery, or the
current Review decision.

### HeyGen: dependency-aware onboarding and separated creation modes

HeyGen's Home surface renders account setup as four dependent steps: digital
twin, voice, look, and first video. Locked steps say what unlocks them. Below
that, outcome cards use customer vocabulary such as Product Launch, Testimonial,
Explainer, and Podcast.

Creation is separated into Video agent, Scene by scene, Single scene, and
Translate. The Video agent keeps Avatar, Voice, and Brand System scope visible
above its prompt and labels its execution mode **Auto-pilot**. Scene by scene
does not masquerade as the same interaction; it opens a structured studio entry
with new-video orientation and categorized templates.

The dependency model is clear, but it is optimized for generated-presenter
creation. It requires identity/voice/brand setup that is unrelated to Film
Room's local-footage preparation job, and Auto-pilot does not itself prove a
plan/approval boundary.

**Film Room disposition:** adopt visible prerequisites, named unlock conditions,
outcome vocabulary, and distinct structured-versus-agentic entry modes. Reject
identity-generation setup and any automatic mode that obscures file or operator
consequences.

### Traktor: spatial confidence under operational pressure

Traktor opens directly into a full dual-deck, mixer, effects, transport, and
track-library workspace. A trained operator can rely on fixed position, strong
deck identity, waveform/time regions, collection hierarchy, and persistent
status. The same first screen is extremely dense for an untrained operator.

Guidance is pull-based: Help contains **Get Started with Traktor**, online
documentation, and **Start Setup Wizard**. View exposes named layouts for
Essential, Extended, Browser, Mixer, Parallel, and Preparation. Those names show
that control density changes with the operator's current job, but the modes are
hidden in a menu and the custom workspace is nearly absent from the macOS
accessibility tree.

**Film Room disposition:** adopt stable spatial memory, persistent collection
context, readiness state, and job-specific density. Keep Film Room's modes in
the visible workflow rather than hiding them as expert layouts, and never depend
on a custom canvas that assistive technology cannot inspect.

## Cross-product design standard

The comparison converges on nine requirements:

1. **Make the current job unmistakable.** A primary action and page title must
   agree; product-wide utilities and AI cannot compete with it.
2. **Keep a stable job map.** Operators tolerate density when Ingest, Review,
   Publish, Handoff, Library, and Activity retain predictable positions.
3. **Change density by state and job.** Empty, preparing, deciding, recovering,
   and delivering states should not expose the same controls.
4. **Show prerequisites and unlock conditions.** Never make an operator infer
   why an action is unavailable or what setup remains.
5. **State media and storage consequences at decision time.** Reference, proxy,
   copied output, cloud transfer, deletion, and format changes need distinct
   language.
6. **Interrupt only for consequential choices.** A conflict prompt should name
   the mismatch, alternatives, and downstream effect.
7. **Teach beside the work.** Contextual guidance and a short practice event are
   stronger than help-only setup; guidance must not block an experienced user.
8. **Keep AI subordinate to operator authority.** Scope and plan belong in the
   selected event; approval is a product state, not prompt etiquette.
9. **Treat accessibility as product structure.** Every visible job, state,
   action, selected object, and status must exist in the native semantic and
   keyboard interaction model.

## Resulting Film Room implementation tranche

The next redesign tranche should not add more global navigation or a global
assistant. It should:

1. make the event identity, selected source, current job, and one next action a
   stable workspace header;
2. retain the visible workflow spine while changing control density for empty,
   ready, running, interrupted, and completed states;
3. add prerequisite/unlock language to setup recovery and every unavailable
   action;
4. render source, generated proxy, finished output, and editor-handoff ownership
   beside the action that creates each artifact;
5. add explicit conflict decisions for source-format and output-destination
   mismatches;
6. keep contextual learning adjacent to the active job and make the practice
   event resumable;
7. require native semantic-name, keyboard, focus, 200 percent zoom, and minimum
   viewport evidence for every redesigned component; and
8. reserve the bounded agentic brief for an event with valid source media, with
   enforced Plan → Revise/Approve → Execute → Inspect states.

## Remaining live comparison work

- Complete a CapCut timeline and local export with direct operator observation;
- observe Resolve's Deliver queue without exporting private media;
- run a synthetic, explicitly approved Descript upload through transcription,
  revision, and export provenance;
- inspect HeyGen's generated-plan and review boundary without spending credits
  until the operator authorizes a bounded generation; and
- compare Traktor's Preparation layout and setup wizard only if changing the
  current application layout is explicitly authorized.
