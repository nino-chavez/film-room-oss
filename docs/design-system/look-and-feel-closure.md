# Film Room look-and-feel closure matrix

Status: foundation closure remains valid; holistic desktop-editor composition
and bounded light editing are implemented and mechanically/native-window
verified through exact unsigned product candidate
`fe59311e9e3ebb45e050974f6d02411cb326a0b1`. Editing discoverability and the
native Settings convention are implemented under Decision 0029. Corroborated
native-wrapper leaks are repaired in the Decision 0030 source candidate;
exact-package interaction and uncoached human discovery remain open.
“Accounted for”
means implemented and verified, implemented with a named evidence gate, or
deliberately deferred with a trigger and acceptance condition. It does not mean
all product, release, or human-validation work is complete.

Audit date: 2026-07-23
Decisions: `decisions/0018-look-and-feel-closure.md` and
`decisions/0019-dynamic-work-state-closure.md` and
`decisions/0020-native-content-zoom.md` and
`decisions/0029-editor-discoverability-and-native-settings.md` and
`decisions/0030-native-macos-polish.md`
Blueprint boundary: `blueprint-native.yml` and its receipt history are frozen.

## Interpretation after the approved IA pass

Decision 0033 changes workflow structure and state ownership, not the selected
visual direction. Its working-event selector, Deliver/Handoff separation,
destination-aware recovery, and repeat-use density deliberately reuse the
Cutting Room palette, type, spacing, surface, and editor-component system
below. A screenshot should therefore look recognizably like the previous
candidate. This is not evidence that a holistic native-desktop restyle has
occurred.

The operator's 2026-07-24 screenshots also exposed one real regression: the
Practice loop banner followed the existence of the sample rather than the
working event. Decision 0034 scopes that banner to `Film Room Sample` only.

## Status vocabulary

- **Implemented — verified:** current source plus mechanical/rendered evidence
  passes for this candidate.
- **Implemented — human gate:** the product repair exists, but a named native,
  assistive, clean-install, or cold-human observation remains.
- **Documented — deferred:** intentionally not built in this tranche; a trigger
  and acceptance condition are recorded.
- **Not adopted:** comparative evidence was considered and explicitly rejected
  for Film Room's job.

## Visual foundation

| Dimension | Product rule and current remediation | Status | Evidence or remaining acceptance |
|---|---|---|---|
| Color palette | One generated OKLCH “Cutting Room” palette owns canvas, surfaces, boundaries, text, actions, decisions, warnings, failures, media black, code black, on-color foregrounds, and grade tints. Production pages contain no raw color literals. Status always has text in addition to color. | Implemented — verified | `tokens.json` → `desktop.css`, raw-literal contract, contrast assertions, current captures. VoiceOver/high-contrast perception remains part of the assistive gate. |
| Typography and fonts | Native macOS system UI stack; five named operational sizes (12/14/14/16/22px); separate 15/20/30px reading scale for Help/Release Information; shared mono stack for keys, paths, and logs. Production pages contain no numeric `font-size` declarations. | Implemented — verified | Token generation, source contract, staged screenshots, and actual packaged 200 percent zoom encounter. |
| Spacing rhythm | Semantic base is 4/8/12/16/24px. Tight metadata, control groups, related blocks, and page boundaries have named roles. Local 6/10/14/18/20/28px values remain allowed only for optical/component geometry and are not new semantic tokens. | Implemented — verified | Design reference plus source/layout inspection and both audited sizes. New components must use the base roles before adding a documented optical exception. |
| Layout and widths | Foundation: work surface max 1600px, Setup max 1120px, reading surface max 780px, native minimum 800×600. Populated Review has a persistent clip browser, dominant source monitor, and selected-clip inspector; Decision exposes a compact Trim & Color summary at both supported sizes. | Implemented — human gate | Exact 1440×900 and 800×600 browser evidence plus current native semantic inspection pass on `fe59311`; uncoached spatial comprehension remains open. |
| Density | Empty/recovery and execution-state density remain verified. Populated Review now uses persistent selected-object context and job-specific editing density instead of repeated card documents. | Implemented — human gate | Exact browser/native captures and Traktor/Lightroom comparison pass; cold-human comfort and discovery remain open. |
| Surfaces, borders, radii, shadow | Canvas/surface/raised hierarchy, one boundary token, 6px controls, 10px cards, restrained card shadow, and 2px-offset focus ring are shared. No decorative elevation competes with footage. | Implemented — verified | Generated tokens, shared primitives, current captures. |
| Components | Buttons, fields, cards, context pills, task headers, success panels, empty states, Activity, decision controls, and document cards have shared rules and explicit interaction states. | Implemented — verified | `component-state-catalog.md`; exact-stage dynamic and historical core captures; supervised job-state contracts. Native/human gates remain evidence boundaries, not missing component definitions. |
| Navigation and task hierarchy | Numbered Ingest → Review → Publish → Handoff spine; separated Library/Settings/Help; visible active state; current-job heading; skip link; camera-card-first entry language; selected-clip Decision and Trim & Color jobs. | Implemented — human gate | Source/browser/native tree checks pass. Cold-operator comprehension at both sizes remains open. |
| Motion | Only functional scroll/focus/progress transitions; reduced-motion removes effective animation. No decorative entrance system. | Implemented — verified | CSS reduced-motion contract and Chromium receipt. |
| Iconography | Text labels remain authoritative. FR brand mark, dots, arrows, and cues reinforce but never replace product words or state. | Implemented — verified | Source and accessibility-name inspection. A new icon family is not justified. |
| Native look and chrome | Platform integration remains implemented: standard titlebar/window behavior, macOS folder panel, semantic controls, system typography, no fake traffic lights, and standard **Settings…** at ⌘,. The native-polish candidate also removes browser context menus outside editable text, moves bounded refresh out of View, gives Import ⌘O, and restores conventional File/Window placement. Review adds stable editor composition, owned transport, and a persistent selected inspector. | Implemented — human gate | Source/browser contracts pass; the prior exact unsigned package proves Settings and the native editor. The Decision 0030 package must still prove the new menu/context behavior. Signed distribution, VoiceOver, and fresh human feel/discovery remain open. |
| Long-form Help and trust pages | Help and Release Information share one reading-width layout, hierarchy, card grammar, code treatment, button style, and focus system. | Implemented — verified | `.doc-page` source contract and current-candidate captures. |
| Accessibility appearance | Visible 2px focus ring, text-plus-color state, native controls, labelled regions, reduced motion, reflow, skip links, and native content zoom from 50–300 percent. | Implemented — human gate | Automated AX/keyboard proxy and actual packaged 200 percent interaction pass. VoiceOver and high-contrast perception remain open. |
| Responsive/minimum state | Primary controls stay reachable at 800×600; task headers stack; setup becomes one column; long labels wrap/truncate within components; populated Review retains its clip rail, monitor, transport, and scrollable inspector without horizontal overflow. | Implemented — verified | Exact current 800×600 editor capture plus historical native zoom and dynamic-state evidence pass. |
| Brand/look | Calm dark local workstation, blue action/focus, green positive decision, amber pending/recoverable warning, red failure/reject, restrained violet supporting signal. Footage and decisions remain dominant. | Implemented — verified | Operator-picked D-series direction, exact token lineage, current render review. Public marketing identity is a separate launch project. |

## UX audit closure

| Findings | Disposition |
|---|---|
| UX-001–009 | Implemented: visible Settings return, adjacent accurate success action, separated workflow/utilities, task headers, structured Ingest, distinct practice/setup states, continuous recovery layout, legible hierarchy, and bounded workspaces. Current exact staged evidence exists; cold-human confirmation remains where the findings require comprehension. |
| UX-010–011 | Exact-stage queued/running/interrupted/resumed/done behavior and its visible recovery now pass with supervised synthetic workers. One uninterrupted founder real event and exact-package repetition remain explicit gates. |
| UX-012 | Documented — deferred. Add a bounded event/output brief only after the real-event core is stable. Acceptance: source scope, proposed plan, approval, progress, editable result, and operator authority are visible. |
| UX-013 | Implemented semantic names, skip links, focus, keyboard, native zoom commands, compact key-reference behavior, and actual 200 percent packaged reflow. VoiceOver remains open. |
| UX-014 | Documented — deferred product pattern. Trigger: the first consequential source/output mismatch exposed by a supported workflow. Acceptance: name mismatch, alternatives, preserved work, and downstream consequence before continuing. |
| UX-015–017 | Stable spine plus state-specific density, no global AI panel, adjacent prerequisites, and resumable practice are implemented. The exact-stage dynamic-state matrix now passes; native and human observations remain separate. |

## Comparable-product disposition

| Comparable | Adopted or rejected in Film Room | Remaining bounded comparison work |
|---|---|---|
| Lightroom Classic | Adopted job-specific destinations, persistent Library, explicit source/destination language, dominant selected media, and a durable edit rail. Rejected catalog/module complexity. | Exact-candidate Detail recheck confirms the implemented browser/monitor/inspector direction; cold-human discovery remains open. |
| Premiere Pro | Adopted persistent event context and editor-owned handoff. Rejected customizable panel/workspace management for one operator. | No additional look-and-feel dependency. |
| CapCut Desktop | Adopted dominant first action, direct verbs, and delayed output complexity. Rejected trend/effect-first hierarchy and ambiguous social upload. | Local timeline/export encounter remains optional competitive research, not a Film Room visual-system blocker. |
| DaVinci Resolve | Adopted stable task pages, preparation lesson, durable output-queue grammar, and explicit consequence choices. Rejected NLE-scale page/control volume. | Deliver queue remains optional research. The reusable mismatch pattern is UX-014. |
| Serato | Adopted preparation, durable progress, resumability, missing-media state, and reference-not-copy language. Rejected hardware/DJ metadata hierarchy. | Exact-stage dynamic preparation now passes; exact-package and founder completion remain gates. |
| djay / Traktor | Adopted stable job map, preparation-specific density, persistent library, owned transport, and text-labelled help. Rejected deck/mixer skeuomorphism and configuration volume. | Exact-candidate Traktor recheck confirms Film Room now has the intended spatial confidence at lower task-appropriate density. |
| Descript | Adopted understandable project entry and visible operator/media structure. Rejected a persistent assistant panel competing with the active job. | Upload/transcription/export encounter remains unapproved research; bounded agent work is UX-012. |
| HeyGen | Adopted adjacent prerequisites and progressive disclosure. Rejected credit-consuming generation as audit evidence. | No paid generation is required. |
| Wideframe | Adopted outcome framing, real-footage scope, delegated preparation, review/teach loop, and editable handoff as a product north star. Rejected an unbounded chat box, hidden authority, and claims without observation. | Plan/approve and temp-file lifecycle remain competitive findings; Film Room's bounded brief stays deliberately deferred by UX-012. |

## Work that is still open

These items are documented and intentionally not represented as completed:

1. common consequential mismatch interaction (UX-014);
2. bounded future event/output agent brief (UX-012);
3. VoiceOver and high-contrast perception;
4. uninterrupted founder real-event completion;
5. cold second-operator comprehension, including discovery of Review → Trim & Color;
6. clean-account installation and first launch of the signed/notarized DMG;
7. exact-package native-polish interaction: Command-O, right-click boundary,
   Command-R removal, File Close, date entry, and bounded text editing;
8. app-icon brand direction and light-mode decision;
9. final support owner/channel/schedule; and
10. public marketing-site identity, installer presentation, and store/launch
    materials outside the in-app product surface.

Color, typography, spacing tokens, surfaces, motion, iconography, native chrome,
layout, populated-workspace density, transport, selected-object inspection,
and bounded light-editing controls are implemented and mechanically accounted
for. Their uncoached usability is not closed until Decisions 0028–0030's human
gates pass.
