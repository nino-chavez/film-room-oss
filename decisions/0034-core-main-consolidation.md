# Decision 0034 — consolidate active product work on one main baseline

Status: accepted by the operator on 2026-07-24 after inspecting the implemented
Decision 0033 candidate and requesting that committed in-flight product work be
merged, obsolete worktrees and branches be removed, and development resume
from one core `main`.

## Context

Film Room accumulated isolated worktrees while launch readiness, native
first-run recovery, analysis compatibility, visual-system closure, information
architecture, the private beta kit, agent collaboration, and Windows packaging
were developed and evidenced independently. Most worktrees were clean points
on one historical line; four retained genuinely divergent work.

The operator's post-implementation screenshots also clarified two things:

1. Decision 0033 is an information-architecture repair, not a reskin. The
   working-event selector, Deliver naming, destination ownership, Settings
   return, and density rules changed while the approved Cutting Room palette,
   typography, spacing, panels, and editor composition were intentionally
   preserved. Therefore the app should look related to the prior candidate.
   It should not be represented as a holistic visual redesign.
2. The Practice loop banner was incorrectly keyed to whether the sample
   existed anywhere in Library. A retained sample therefore labeled a real
   event as practice. Practice guidance belongs only to the working event
   `Film Room Sample`.

## Decision

1. Build one consolidation line from exact IA evidence tip
   `9f479b8d70847e68f9de59086d200ff827561852`.
2. Repair the Practice loop scope and prove in a browser that it is absent for
   a real working event while the sample remains installed, and present when
   the working event is `Film Room Sample`.
3. Preserve visible merge boundaries for:
   - the official Codex collaboration policy and mailbox documentation;
   - the unlisted private beta site, including its later Windows x64 update;
   - the Windows W1/W2 packaging line.
4. Compose Windows changes with the current product rather than taking either
   side wholesale:
   - retain the current macOS icon and shell analysis scripts;
   - add the Windows resources, NSIS configuration, build scripts, and icons;
   - include the Python analysis orchestrator without removing the proven
     shell path;
   - carry configured camera filename patterns through both orchestrators;
   - retain current queued-cancellation, startup-diagnostic, native-menu,
     editor, and IA behavior;
   - use platform-safe process trees, executable paths, PATH composition, file
     manager reveal, and workbench materialization.
5. Preserve the signed analysis-guidance and cold-install receipts as
   historical evidence. Do not merge its superseded visual recapture over the
   newer exact-current IA matrix.
6. Do not merge `codex/film-room-blueprint-observation-acbc2d0` into the new
   product baseline. Its claims are pinned to exact product `acbc2d0`; moving
   them onto a later product would launder candidate-specific evidence.
   Preserve that exact history under an archive tag before removing its
   worktree and branch.
7. After full merged verification, fast-forward remote `main` from its exact
   current revision to the consolidation tip, update local `main`, and remove
   obsolete clean worktrees and branches whose commits are reachable from the
   new baseline. Preserve any non-current historical line with an explicit
   archive tag before branch deletion.

## Baseline meaning

The new `main` is the sole product-development starting point. Historical
package, native-window, signed-distribution, cold-install, and human receipts
retain their exact original product revisions. Reachability from `main` does
not relabel them as evidence for the consolidated candidate.

The baseline is mechanically ready only after the merged source, portal,
desktop runtime, first-run, IA, analysis, packaging, lifecycle, visual,
formatting, and build checks pass. It is not a human declaration that the
visual style feels sufficiently native or that a cold creator understands the
workflow.

## Open design and human work

- holistic native-desktop visual refinement beyond the retained Cutting Room
  system;
- VoiceOver and high-contrast observation;
- uncoached creator comprehension of working event, Deliver versus Handoff,
  and Trim & Color;
- signed/notarized distribution of the consolidated product bytes;
- affected-friend analysis rerun and cold second-operator completion;
- real Windows-machine installation and workflow observation.

## Rollback

The pre-consolidation remote `main`, IA branch, divergent branch tips, and
candidate-specific Blueprint observation are identified by exact commits.
Mechanical rollback is a non-force fast-forward only while ancestry allows;
after promotion, use a normal revert or a new branch from the recorded prior
main. Never rewrite receipt product revisions.
